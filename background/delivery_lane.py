"""LANE 0 — the delivery seat's own decisions, made DRAWABLE.

Design: `docs/design/THE_DELIVERY_SEAT.md` §5b. Read side of the record: `background/direction.py`.

WHY THIS EXISTS, AND IT IS A DEFECT IN WHAT I BUILT YESTERDAY
------------------------------------------------------------
Director, 2026-08-25 (console), lifting a constraint he had imposed himself: *"When I asked for
the delivery seat I said it must decide and write direction rather than code, so it could never
be a second writer on the tree. That was a defence against a problem you have since solved ...
The result was that orienting became autonomous while the actual building stayed gated on my
keypress, which is the opposite of what I wanted."*

MEASURED, the moment it was asked. The seat's first direction record named five focus items. FOUR
OF THEM WERE UNREACHABLE BY ANY DRAW:

    flat-control-credible-average-player   UNREACHABLE
    publish-path-lands                     UNREACHABLE
    EP1_clv_three_horizon                  atom
    expected-cost-collections-term         UNREACHABLE
    harness-lane-prune                     UNREACHABLE

`direction.focus_weights` multiplies the dial weight of an atom the draw was already considering.
A focus id that is not an atom multiplies nothing. So the steering wheel was connected only to
roads already on the map, and the two items that DID get done that day — the baseline and the
publish path — were done by hand, in an interactive session, which is exactly the thing the
director wanted gone.

AND THE MAP HAD RUN OUT OF ROADS, in the supervisor's own words the same evening:

    IDLE DISCOVER/FRAME draw: all 24 idle atom(s) are OVER THE PASS CEILING -- each has been
    investigated repeatedly without its level moving. This is a TRUE empty discovery set, not a
    spin: every one of them is now a decision (promote to build, or close).

    ANTI-LIVELOCK: SITE2_two_sided_wall_exhibit deprioritised after 2 consecutive draws with no
    state change  (three times in thirty-five minutes)

"Every one of them is now a decision" is the machine asking for judgement, and a dial-weighted
draw over a stale map cannot supply it. The seat supplies exactly that and could not reach the
draw. Both halves close with one wire.

WHAT THIS IS NOT
----------------
It is NOT the delivery seat writing code. The seat's write scope is unchanged — three paths, none
of them code — and the property the director liked survives. What changed is that the TICKS, which
have landed real work all day every day (38 spawned invocations and 0 rests on 2026-08-25, several
of them substantial commits), can now be handed the seat's judgement instead of only the map's
weighted chance.

That is the smaller change and the better one: turn-granting is not broken. Its INPUT was.

CLAIMS, SO TWO TICKS DO NOT TAKE THE SAME ITEM, AND SO A STALLED ONE COMES BACK
------------------------------------------------------------------------------
Reuses `background/seat_work_in_hand.py` — built for the same failure one seat over ("is anything
CLAIMED and not moving?") — with its own store and its own deadline. A claim that lands nothing
inside `CLAIM_STALE_SECONDS` is swept back into the pool and paged, exactly as the interactive
seat's are.

DONE IS DERIVED, NOT DECLARED, and this is the part with no new machinery in it. A focus item has
no exit test — that is what makes it direction rather than an atom. The seat RE-ORIENTS every
three hours and rewrites focus from the state of the tree, so an item that is genuinely done stops
appearing. **The seat's next orientation is the acceptance test for its own last decision**, and it
already records `previous_focus_drawn` beside it. Nothing has to be marked complete for the loop
to close; `--release` exists only so a tick that finishes early does not sit on a claim.

PROGRESS IS LATE-BOUND, BECAUSE A DECISION HAS NO FILE_SCOPE AT DRAW TIME
-------------------------------------------------------------------------
Shipped 2026-08-25 claiming every item with `paths=[]`, which made the deadline unconditional:
`seat_work_in_hand._last_commit_time_touching([])` returns `0.0`, so the "this work is moving"
branch was DEAD CODE for this entire store and every claim was swept at 100 minutes no matter
what landed against it. Twelve alarms were filed saying "nothing has landed"; at least five had
subjects sitting in `docs/staging/done/` at HEAD. The machine alarmed on its own record rather
than on its state, and it cost whole ticks re-verifying finished work.

The fix is not to widen the comparison back to HEAD -- that is the 2026-08-21 defect in the
shared module, where four other lanes' twenty commits a day credited every stalled claim, and it
trades a signal that never passes for one that never fails. Nor is it a heartbeat, the tautology
R15 names first.

It is `record_landing`: as each increment lands, the tick binds to its claim the paths THAT
COMMIT actually touched, read out of git. The claimant chooses when to call it and nothing else
-- it cannot name a path (the commit names them), it cannot bind a commit older than its own
claim, and it cannot bind at all without a commit that passed the gate to exist. `claimed_at` is
left alone on purpose, so the deadline is restarted by the commit clock rather than by the call.

A RE-ISSUED CLAIM COULD NEVER BE CREDITED WITH THE WORK THAT ALREADY SATISFIED IT (fixed
2026-08-28)
---------------------------------------------------------------------------------------------
`record_landing` compared the commit against `claimed_at`, and `claimed_at` is rewritten by every
draw. Nothing in this lane marks an item complete -- that is the design above, done is derived --
so a released item is re-offered from the same live focus list until the seat next re-orients,
THREE HOURS later. The moment it is re-drawn, the commit that satisfied it is older than the new
`claimed_at` and is unbindable by anyone, forever.

Measured, twice in one stretch. `wire-the-sourced-acquisition-and-retention-costs` was satisfied
by `0850eadcd` at 19:46:18 UTC on 2026-08-28, control included, and re-drawn 8m39s later; the
household column the same afternoon. `WORKER_FINDING_..._STEER_EFFECTIVENESS_..._2026-08-27`
records the same trap sprung on `the-world-answered-a-28x-price-rise-with-two-churns`, whose
commit subject IS its claim slug and which still had to be `--release`d because `--landed` refused
a commit 8,729s older than the re-draw. The claim then reads `paths: []`, the sweep says NO PATHS
WERE EVER BOUND, and the next tick obeying the brief literally re-implements finished work on top
of itself. The progress reading was zero because the evidence was out of reach of the check --
fail-open pointing the wrong way, and permanent once sprung.

So the comparison instant is now the id's FIRST draw, not this draw. `DRAW_LEDGER_FILE` remembers
it across releases (fix 2 of that finding, which also gives Lane 0 slugs the drawn channel
`focus_was_drawn` never had). Three properties, and the middle one is what keeps this from being
the heartbeat again:

  * a re-drawn id can be credited with the commit that satisfied it -- `record_landing` reaches
    back to the first draw, which is as far as this id has ever been anyone's work;
  * a FIRST draw still refuses everything older than itself, unchanged, because there the older
    commit genuinely is somebody else's;
  * binding an old commit buys the re-issued claim NO time. `last_progress` is
    `max(claimed_at, moved)`, so a commit predating the re-draw hands the deadline a SUBJECT
    without restarting it: the claim is still swept on schedule if this tick lands nothing. What
    changes is that the record can agree with git, not that a stall can hide behind history.
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import os
import re
import subprocess
import sys
import time
from pathlib import Path

from background import direction as direction_mod
from background import seat_continuation
from background import seat_work_in_hand as claims_mod
from tools import maturity_map_store as map_store

PROJECT_DIR = Path(__file__).resolve().parent.parent
MATURITY_MAP = PROJECT_DIR / "docs" / "design" / "maturity_map.yaml"

#: The filename literal stays at module level for the reason `seat_work_in_hand.CLAIMS_FILE`
#: records in full: the alarm census attributes a state file by module-level ASSIGNMENT, and a
#: path built only inside a function drops out of it silently.
CLAIMS_FILE = (seat_continuation.shared_tree_dir() / "docs" / "observability"
               / ".delivery_lane_claims.json")

#: `DIRECTION.yaml` as GIT spells it, for `_direction_history_text`'s walk of its revisions.
#: DERIVED FROM `direction.DIRECTION_PATH` RATHER THAN WRITTEN OUT AGAIN: two spellings of one
#: file is how this leg would go quietly silent the day the record moves, and silent here reads as
#: "the item named no subject", which is the flattering answer.
DIRECTION_RECORD_PATH = direction_mod.DIRECTION_PATH.relative_to(
    direction_mod.PROJECT_DIR).as_posix()


def claims_file(project_dir: Path | None = None) -> Path:
    """Claims on delivery-lane items, in the MAIN worktree whatever tree this process stands in.

    A SEPARATE STORE from the interactive seat's: the two are different subjects with different
    deadlines, and one file holding both would make a sweep of either read as a sweep of the
    other. Same tree as it, though, and for the reason `seat_work_in_hand.claims_file` records --
    this store is the one the executor tells an isolated turn to bind against, and resolving it
    against `PROJECT_DIR` made that binding structurally impossible from the worktree it chose.
    `.gitignore` lists this path, so no commit could carry it either.
    """
    if project_dir is None:
        return CLAIMS_FILE
    return (seat_continuation.shared_tree_dir(project_dir) / "docs" / "observability"
            / CLAIMS_FILE.name)

#: EVERY draw of a Lane 0 id, first and latest, and it OUTLIVES the claim on purpose.
#:
#: `CLAIMS_FILE` is what is in hand; this is what has ever been handed out. Two facts per id, each
#: with exactly one reader:
#:   * `first_drawn_at` -- the instant `record_landing` compares a commit against, so a re-draw
#:     cannot put earlier work out of reach (see the module docstring);
#:   * `last_drawn_at` -- the drawn channel a Lane 0 slug has never had. `focus_was_drawn` reads
#:     `.atom_stall_tracker.json`, which is keyed by MATURITY-MAP ATOM ID, and a Lane 0 id is by
#:     construction not an atom, so it could never appear there and the steer-effectiveness
#:     verdict was carried entirely by the two atoms in every focus list.
#: Same shape and same field name as the atom tracker deliberately: one convention for "when was
#: this last drawn", two key spaces.
DRAW_LEDGER_FILE = CLAIMS_FILE.with_suffix(".draws.json")

#: How many drawn ids the ledger remembers. It is the only store here that is never emptied by a
#: release, so it needs a bound or it grows for the life of the project. ~5 focus items per
#: 3-hourly orientation puts 400 at several weeks, and an id evicted before it is re-drawn simply
#: falls back to the pre-2026-08-28 behaviour -- the first-draw guard, refusing older work -- which
#: is the fail-safe direction: the cost is one wasted verification, not a credited stall.
MAX_REMEMBERED_DRAWS = 400

#: How many consecutive SELF-ISSUED hand-offs the continuation source may win before the focus
#: list is consulted first. Small on purpose: the continuation-before-focus order is right for a
#: FIRST continuation -- a session that just finished a piece knows what comes next better than a
#: three-hour-old re-derivation -- and wrong for the fifth in the same programme, where the
#: "fresher judgement" argument has become a lane feeding itself.
#:
#: MEASURED 2026-09-06, which is why it is 3 and not a bigger number. The draw ledger's last
#: twelve rows were twelve continuations in an unbroken chain, every one written by the tick that
#: had just drawn the one before it, and 94 ledger rows record that no focus id had EVER been
#: drawn. `live()` is walked to exhaustion before `direction_mod.unreachable_focus` is reached at
#: all, so against a lane that refills every turn the second loop was unreachable BY CONSTRUCTION.
#: Three links is roughly one programme's worth of continuation before the seat's own ranked list
#: gets a hearing.
SELF_HANDOFF_CHAIN_LIMIT = 3

#: A delivery-lane claim that has landed NOTHING in this long goes back in the pool. Longer than
#: the interactive seat's 45 minutes because this is the class of work that takes hours — the
#: whole point of the lane — and shorter than the tick's own 2-hour ceiling so a dead invocation
#: cannot hold an item past its own lifetime.
CLAIM_STALE_SECONDS = 100 * 60


def _landing_grace_seconds() -> float:
    """How long AFTER its window closes a commit can still be the claim's OWN landing.

    DERIVED, NEVER PICKED, and the derivation is the whole argument. `tools.surgical_land` is the
    only sanctioned door and `GATE_TIMEOUT_SECONDS` is the worst cost it is permitted to charge
    before the hook chain is killed, so a turn that starts its landing one second before the sweep
    deadline can produce a commit that much after it — and a commit later than that cannot be the
    invocation that held the claim, because the door it had to come through was already dead.

    MEASURED, WHICH IS WHY IT EXISTS AT ALL (2026-09-17, this lane's own ledger).
    `the-gas-tariff-type-read-becomes-the-c1b-roll-now-that-the-18-can-leave` was drawn at
    1789538535; `dcb8c6d10` — its own work, on `simulation/run_phase2b.py`, a path its own prose
    names — committed at 1789545141, **606 seconds after `drawn + CLAIM_STALE_SECONDS`**. The join
    keyed to the window the claim was GIVEN therefore could not see it and the row read `not_done`
    with an empty evidence string. That is not an edge case, it is the CENTRAL one: the claim that
    gets swept is by construction the turn that ran long, and the turn that ran long is exactly the
    one whose commit falls outside the given window. A credit half keyed to the given window can
    only ever find landings that did not need finding.

    IMPORTED AT THE POINT OF USE and never at module level: `surgical_land` registers an
    `atexit` cleanup handler and pulls 124 modules on import, and `delivery_lane` is imported by
    the supervisor, the deadman and every tick. A reader of this ledger must not acquire a
    checkout-cleanup handler as a side effect of asking what landed.

    RETURNS 0.0 WHEN THE DOOR CANNOT BE READ, which restores the pre-2026-09-17 window exactly.
    That is the loud direction: no grace means no credit means the row keeps its unnamed miss, and
    an unavailable check must never be the thing that marks work delivered.
    """
    try:
        from tools import surgical_land
    except Exception:
        return 0.0
    try:
        return float(surgical_land.GATE_TIMEOUT_SECONDS)
    except (AttributeError, TypeError, ValueError):
        return 0.0


#: How far back `drawn_without_landing` looks. A DAY, not a stretch, and that is the whole point of
#: the horizon: a stretch is three hours, so an item drawn at 04:11 and never landed falls out of a
#: stretch-scoped read by the 08:00 orientation and is never mentioned again by anything. Twenty-four
#: hours puts it in front of eight consecutive orientations, which is long enough that ignoring it is
#: a decision somebody made rather than a fact that aged out. Bounded rather than unbounded because
#: the ledger remembers 400 draws across several weeks, and a surface that opens with dozens of
#: ancient never-landed ids is one the reader learns to skip.
DRAWN_WITHOUT_LANDING_HORIZON_SECONDS = 24 * 60 * 60


def _atom_ids() -> set[str]:
    """The map ids the BIASED DRAW CAN REACH: those the supervisor's own classifier
    (`build_atom_hold_reasons`) names, DRAWABLE or held. A focus id outside this set is Lane 0's.

    NOT every id on the map. A focus atom the classifier never names (stage not build, or not
    below target -- the brief's `draw: unclassified` line) multiplies no weight, and Lane 0 skipped
    it because it was an atom: PB8 sat in focus for two stretches reached by neither route, and
    only a line in the brief said so. A HELD atom stays with the draw, which reaches it when its
    gate opens; handing it to Lane 0 as well would be the second route `hand_off_focus` refuses.

    An unreadable map yields an EMPTY set, which makes every focus item look unreachable and
    offers work that may duplicate an atom — noisy, and the safe direction: the opposite error
    would silently hide the seat's decisions whenever the map hiccuped."""
    try:
        from background.supervisor import build_atom_hold_reasons
        atoms = map_store.load_atoms(MATURITY_MAP)
        if not isinstance(atoms, list):
            return set()
        return set(build_atom_hold_reasons(atoms))
    except Exception:
        return set()


def held(path: Path | None = None) -> set[str]:
    """Focus ids some tick already has in hand."""
    return set(claims_mod.held(path=path or CLAIMS_FILE))


def sweep_stale(now: float | None = None, path: Path | None = None) -> list[str]:
    """Return abandoned claims to the pool, ASKING THE TREE FIRST. Never raises into a draw.

    THE SWEEP DECIDED LANDING FROM THE AUTHOR AND NOW DECIDES IT FROM THE TREE. Its message said,
    of every stale claim carrying paths, *"No commit has touched its N claimed path(s) in that
    time"* -- and nothing had asked git. That is the same un-asked claim about state as the
    sentence it replaced in 2026-09-09, one rung further in: a lane that landed correctly and
    never ran `--landed` was swept, alarmed, and re-offered as unstarted work, and the only thing
    wrong was that nobody had told the ledger.

    ONE CHECK, BOTH DIRECTIONS, and `tree_verdict` is where it lives:

      * CREDITED -- a commit inside the claim's window touched its own paths and no other row is
        credited with it. `credit_from_tree` binds it, so the row reads DELIVERED and NAMES THE
        COMMIT. The claim is still released, which is right: the work landed, so the claim has
        nothing left to hold. What changes is that the record now says so.
      * STRANDED -- no such commit, but the bytes are sitting there. Reached two ways and they are
        one verdict because the reader's action is identical: the claim's own named paths hold
        uncommitted bytes older than the window (the 2026-09-17 BLOCKING finding's subject), OR a
        dirty artefact carries this claim's id in its own `Claim id` field, which is the turn
        saying whose work it is and needs no clock at all. It gets its OWN alarm key: it is a
        different instruction to the reader from "this stalled" (the bytes exist and need landing,
        not redoing) and keying it to the ordinary sweep alarm would hide it inside a message that
        fires on every stale claim.
      * STRAND_CANDIDATE -- no commit and the claim's OWN paths are clean, but somewhere in the
        tree uncommitted bytes were written inside its window. Asked only when the named set comes
        back clean, because the named set is a prediction the item made before doing the work and
        it has been wrong by four paths out of four (`_window_attributable_paths`). Its own key and
        its own verb again: LOOK, not land -- the attribution is the clock's, not the item's.

    A CREDITED CLAIM IS STILL ALARMED BY `claims_mod.sweep` AS HAVING MOVED NOTHING, and that is
    the honest reading of a turn that landed and never bound: the lane could not see it at the
    time. Suppressing the alarm on the strength of a credit written seconds earlier would make the
    surface agree with itself by construction -- the tautology shape -- and would remove the only
    signal that the binding step was skipped.

    NEVER RAISES, and the tree reading is wrapped separately from the sweep: an unavailable check
    must not stop abandoned claims returning to the pool, which is this function's actual job.
    """
    store = path or CLAIMS_FILE
    try:
        stale = [wid for wid, _rec, _idle in claims_mod.stale_claims(
            path=store, now=now, stale_after=CLAIM_STALE_SECONDS)]
    except Exception:
        stale = []
    for work_id in stale:
        try:
            _act_on_tree_verdict(work_id, now=now, path=store)
        except Exception:
            continue        # one unreadable claim must not cost the other claims their sweep
    try:
        return claims_mod.sweep(path=store, now=now, stale_after=CLAIM_STALE_SECONDS)
    except Exception:
        return []


def _act_on_tree_verdict(work_id: str, *, now: float | None = None,
                         path: Path | None = None) -> dict | None:
    """Credit or alarm one stale claim from what the tree says. The verdict acted on, or `None`.

    SPLIT OUT OF `sweep_stale` SO THE ACTION IS TESTABLE WITHOUT THE SWEEP, and because the claim
    id and the DRAWN id are not always the same string -- `resolve_claim_id` exists for exactly
    that, and a credit written under the spelling the claims store happens to hold would mint a
    ledger row nothing ever reads again.
    """
    focus_id = resolve_claim_id(work_id, path=path or CLAIMS_FILE) or work_id
    verdict = credit_from_tree(focus_id, now=now, path=path)
    if not verdict:
        return None
    if verdict.get("verdict") == CREDITED and verdict.get("bound"):
        return verdict
    if verdict.get("verdict") == STRANDED:
        from background import alarm_repetition
        alarm_repetition.escalate(
            "[SEAT] {} was claimed, landed NOTHING, and its work is SITTING IN THE SHARED TREE\n"
            "{}\n"
            "These are bytes, not a plan: the work exists and has never been in a commit, so "
            "redoing it would be doing it twice. Land them by the ordinary route "
            "(`python3 -m tools.surgical_land -m \"...\" <paths>`), then "
            "`python3 -m background.delivery_lane --landed {}`.".format(
                focus_id, verdict.get("evidence", ""), focus_id),
            key=f"delivery-lane-stranded:{focus_id}",
            # THE DRAW, not now: `first_ts` is when this episode began, and stamping it with the
            # moment the sweep noticed would restart the clock on every sweep and make a strand
            # that has stood for days read as new each time.
            first_ts=float(verdict.get("drawn_at") or 0.0), now=now)
        return verdict
    if verdict.get("verdict") == STRAND_CANDIDATE:
        from background import alarm_repetition
        # ITS OWN KEY AND ITS OWN INSTRUCTION, and the two differ in the verb. The strand alarm
        # above says LAND THESE, which is only safe because the paths are ones this claim's own
        # prose predicted. Here they are not, so the same sentence would be telling a reader to
        # commit another lane's in-flight bytes under this claim's name -- the failure that would
        # make this reading worse than the silence it replaces. It says LOOK.
        alarm_repetition.escalate(
            "[SEAT] {} was claimed and landed NOTHING, and bytes were written in its window\n"
            "{}\n"
            "This is a CANDIDATE, not a strand: the attribution is the clock's, not the item's. "
            "Open those paths before redoing this work -- if they are this claim's, land them by "
            "the ordinary route and run `python3 -m background.delivery_lane --landed {}`; if they "
            "are another lane's, they are not yours to commit and there is nothing to do.".format(
                focus_id, verdict.get("evidence", ""), focus_id),
            key=f"delivery-lane-strand-candidate:{focus_id}",
            first_ts=float(verdict.get("drawn_at") or 0.0), now=now)
        return verdict
    return verdict


def _git(*args: str, cwd: Path | None = None) -> str | None:
    """`git args...` stdout, or None if git will not answer. The single subprocess seam here.

    `cwd` DEFAULTS TO THIS MODULE'S OWN TREE AND THE STRAND CHECK IS WHY IT CAN BE OVERRIDDEN.
    Every other caller here asks about COMMITS, and a linked worktree shares its object store with
    the main one, so `PROJECT_DIR` answers identically wherever this process stands. `git status`
    does not: it reports the working tree of the checkout it runs in, and the bytes the strand half
    is looking for are on the SHARED disk by definition. Asking the wrong tree there returns a
    clean status and reads as "nothing stranded", which is the flattering answer.

    `None` AND `""` ARE DIFFERENT ANSWERS AND THIS FUNCTION HAS ALWAYS KEPT THEM APART: rc==0
    returns stdout, which is `""` when git ran and matched nothing, and every other outcome --
    rc!=0, a timeout, git missing -- returns `None`. What loses the distinction is the CALLER, and
    `or ""` / `if not out` are how: both collapse "the tree said no" into "the tree was never
    asked" at the point of use. `_git_or_raise` below exists so the collapse cannot be written
    silently, and the residual's third voice (see `_window_hits`) is what it cost when it was.
    """
    try:
        out = subprocess.run(("git",) + args, cwd=cwd or PROJECT_DIR,
                             capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None
    return out.stdout if out.returncode == 0 else None


class GitUnavailable(RuntimeError):
    """git could not be ASKED, as distinct from git answering nothing.

    A distinct type rather than a bare `RuntimeError` so the readers in `_disposition` can say
    which of their two silences they hit, and so a caller cannot catch this by catching its own
    bugs.
    """


class LivenessSurfaceUnreadable(RuntimeError):
    """The publisher's liveness declaration could not be read, so no commit can be judged.

    A distinct type from `GitUnavailable` because it is a DIFFERENT unavailable check and the
    reader has to be told which one: git answering is no help if the thing git's answer must be
    measured against is missing. `_raised` prints the type name into the residual's sentence, so
    the two arrive at `could_not_ask` saying different things about where to look.
    """


#: The ref a landing must be an ancestor of. The REMOTE-TRACKING ref, never a local branch: a local
#: `main` is HEAD in the shared tree, and HEAD can stand behind or ahead of what was published.
PUBLISHED_REF = "refs/remotes/origin/main"


class NoPublishedRef(GitUnavailable):
    """This repo has no `origin/main`, so whether a commit is PUBLISHED cannot be asked.

    A subclass so every `except GitUnavailable` that already turns an unaskable question into
    `could_not_ask` keeps doing so, and a distinct type so the residual names THIS reason rather than
    "git would not answer". The gate extract and a fresh clone without a fetch are both here; falling
    back to HEAD in them is the defect this exists to refuse.
    """


def _published_ref_or_raise(cwd: Path | None = None) -> str:
    """The sha `origin/main` names, or `NoPublishedRef`."""
    sha = (_git("rev-parse", "--verify", "--quiet", PUBLISHED_REF, cwd=cwd) or "").strip()
    # A git that answers nothing at all is not a repo without origin; only name the ref when git ran.
    if not sha and _git("rev-parse", "--git-dir", cwd=cwd) is None:
        raise GitUnavailable("`git rev-parse` would not answer")
    if not sha:
        raise NoPublishedRef("no origin/main in this repo -- whether a commit is published cannot "
                             "be asked, and HEAD is not a substitute")
    return sha


def _liveness_surface_or_raise() -> frozenset[str]:
    """The publisher's OWN declaration of the files it commits as pure liveness. Never empty.

    READ, NOT COPIED, and that is the whole of why this is a function rather than a tuple here.
    `publish_gate_blocking_read.LIVENESS_SURFACE_FILES` is what the publisher actually commits --
    it cannot publish a third liveness file without declaring it there -- so reading it means the
    day one is added this join picks it up untouched. A private copy of today's two filenames
    would be a second hand-typed answer that goes stale in silence, which is this project's
    most-repeated defect and the one the drawn item that asked for this explicitly refused.

    IT IS READ FROM THE LEAF, NOT FROM THE PUBLISHER, AND THE GATE IS WHAT DECIDED THAT. The first
    landing attempt read `process_run_complete` directly and was REFUSED by
    `test_publish_scope::test_the_supervisor_does_not_import_the_publish_path`:
    `supervisor -> delivery_lane -> process_run_complete` puts nearly every `tests/background/**`
    module inside the publish gate, because the supervisor is what they all import. One import of
    a two-element tuple of filenames, by a reader with nothing to do with publishing, and the
    harness self-governance suite blocks publishing -- the identical edge cut on 2026-08-21 and
    again on 2026-09-11, reached a third time from a third direction.

    So the DECLARATION moved to the leaf and the publisher imports it back, which is the remedy
    those two earlier cuts took. The publisher is still its only WRITER and there is still exactly
    one home; what changed is only where that home sits. Note for whoever reads this next: the
    gate caught it, prose did not -- the docstring below was written confidently about the wrong
    module and gated green on `commit_narrative`, which the supervisor does not reach.

    IT READS THE DECLARATION DIRECTLY, AND NOT THROUGH `commit_narrative._liveness_surface`, which
    is the near-identical reader one rung over (deciding whether a commit carried work). The first
    draft of this DID call it, and the commit gate refused: at that time that function existed in
    the shared working tree and in no commit, so the consumer would have landed and the supplier
    would not. The reuse argument was sound and its premise was a measurement of the wrong tree.

    THAT PREMISE EXPIRED IN dc9e27ccd, minutes before this landed, and the sentence above is kept
    in the past tense rather than deleted so the reason this reads the declaration twice is still
    legible. The supplier is now committed, so the reuse argument is live again and the duplication
    is real -- but it is duplication of the READER, not of the DECLARATION, and only the second
    kind is the defect this whole function exists to avoid. Merging the two is now an ordinary
    choice someone can make on its merits; it is deliberately not made here, because a tidy-up
    smuggled into a landing is how a change nobody reviewed acquires a commit message about
    something else. Measured: 0.03s on the first call, nothing after, and no write to the shared
    tree.

    IT RAISES RATHER THAN RETURNING EMPTY. An unreadable declaration means nothing can be SHOWN to
    be liveness-only, and the flattering reading of that is "then nothing is, so credit everything"
    -- which is the fail-open this exists to close, arriving through the check's own failure. The
    raise lands in the `except`s every caller already has and comes out as `could_not_ask`: the row
    is NOT credited and the reader is told which check could not answer (R15).
    """
    try:
        from background import publish_gate_blocking_read as leaf
    except Exception as exc:  # noqa: BLE001 - a reader must not die of a producer's import
        raise LivenessSurfaceUnreadable(
            "`publish_gate_blocking_read` would not import: {}".format(exc)) from exc
    # Read as an ATTRIBUTE, not bound by `from ... import`, so that a test emptying the
    # declaration on the module is emptying what this actually reads. A `from` import would
    # snapshot the tuple at call time and quietly ignore the substitution, which would make the
    # fail-closed leg below untestable -- and an untestable fail-closed leg is a fail-open.
    declared = getattr(leaf, "LIVENESS_SURFACE_FILES", None)
    try:
        surface = frozenset(str(p) for p in declared)
    except TypeError as exc:
        raise LivenessSurfaceUnreadable(
            "`publish_gate_blocking_read.LIVENESS_SURFACE_FILES` is not iterable") from exc
    if not surface:
        raise LivenessSurfaceUnreadable(
            "`publish_gate_blocking_read.LIVENESS_SURFACE_FILES` read back empty")
    return surface


#: The stretch log, the seat's own record beside `direction.WRITE_SCOPE`. It is
#: `delivery_seat.SEAT_WRITTEN`, which is not imported here: `supervisor -> delivery_lane ->
#: delivery_seat` would put the seat inside the publish gate (see `_liveness_surface_or_raise`).
#: A control asserts the two are equal, so this copy cannot drift in silence.
SEAT_WRITTEN_FILES = ("docs/status/SEAT_STRETCH_LOG.md",)


def _seat_record_surface() -> frozenset[str]:
    """The files the orientation seat lands as its RECORD -- direction, decisions, triage, the
    delivery feed, the stretch log. A commit confined to them is the seat writing down what it
    decided, never an item's work landing: on 2026-10-15 the held-estimate fix heading the focus
    list was credited to 1c40d22de, the seat's "direction for the next stretch", because both name
    the stretch log (`the-draw-ledger-credits-an-item-by-path-overlap`). Read from
    `direction.WRITE_SCOPE`, the list the seat's own landing uses, plus the stretch log."""
    return frozenset(direction_mod.WRITE_SCOPE) | frozenset(SEAT_WRITTEN_FILES)


def _is_liveness_only(touched, surface: frozenset[str]) -> bool:
    """Do these paths carry NOTHING but the publisher's declared liveness surface?

    ONE PREDICATE FOR THE READER AND THE WRITER, and that is the whole reason it is a function.
    `_window_hits` asked this of a commit's INTERSECTION with a claim's paths from 2026-09-19;
    `record_landing` -- which is what actually WRITES the credit -- asked it of nothing at all, so
    the rule existed on the side that only describes the ledger and not on the side that fills it
    in. A control pinning the reader is blind to the writer, and this project has a register entry
    for exactly that shape. Two spellings of one rule would drift the day the surface grows.

    `touched and` IS LOAD-BEARING IN BOTH CALLERS and is not defensive tidiness: the empty set is
    vacuously a subset of everything, so without it a commit whose paths could not be listed reads
    as a heartbeat and becomes permanently uncreditable -- a new fail-silent in the direction
    neither caller was aimed at. `_window_hits`' docstring carries the measurement that keeps those
    commits; in `record_landing` an empty list is already refused one line earlier as "unreadable
    or touched no files", so this can only ever see a non-empty set there.
    """
    return bool(touched) and set(touched) <= surface


def _git_or_raise(*args: str) -> str:
    """`_git`, with the unavailable case raised instead of returned. `""` is an ANSWER and is kept.

    THE THIRD VOICE OF THE RESIDUAL, and it is the same conflation `_nothing_answered` was split to
    end, one layer lower (measured 2026-09-18). `_git` reports a failed git as `None` and a git that
    matched nothing as `""`, and every caller that wrote `if not out` threw that apart away — so a
    `git log` that could not run reached the reader as *"asked git ... none. ... this is a genuine
    miss and the work may still be undone"*, the ANSWERED voice, for a question nobody managed to
    ask. The two want opposite actions: a genuine miss says draw it again, a failed join says a
    louder disposition may be TRUE and was lost, so acting on it redoes work that already exists.

    THE DRAWN ITEM SAID THE TWO WERE INDISTINGUISHABLE AT THE WRAPPER — so did the leg that measured
    it — AND THAT WAS WRONG, corrected here beside the claim rather than quietly. `_git` has kept
    them apart since it was written; nothing downstream read the difference. That is why the fix is
    a wrapper that RAISES rather than a new return value: a return value can be dropped by the next
    caller in one falsy test, and this one cannot be ignored without writing the `except` that says
    so. The three `except`s in `_disposition` already turn exactly that into `could_not_ask`.

    NO `cwd`, DELIBERATELY, and it is not an oversight to be tidied up later. `_git`'s override
    exists for exactly one caller, `_stranded_paths`, which asks `git status` of the SHARED tree --
    and there empty is never a finding at all (that function's own docstring says so, and
    `tree_verdict` only ever turns a NON-empty list into a verdict). This distinction is for the
    COMMIT queries, which answer identically from any linked worktree. A knob with no caller is a
    knob whose first caller finds out it was never exercised.
    """
    out = _git(*args)
    if out is None:
        raise GitUnavailable("`git {}` would not answer".format(" ".join(args[:2])))
    return out


def _merge_base_side(commit: str, parents: list[str]) -> tuple[str | None, str]:
    """WHICH parent of a merge was already there. Returns (base, why-not) — never a guess.

    `first-parent` is right for `merge my branch INTO origin` and BACKWARDS for `merge origin/main
    INTO my landing`, which is the shape `tools.surgical_land --merge origin/main` produces and
    therefore the shape EVERY re-gate after an origin move produces. Getting it backwards binds the
    merged-in lane's paths to this claim and prints a plausible count over them; the turn is then
    graded on whether THEIR files moved.

    PUBLICATION IS THE DISCRIMINATOR, taken from the merge's own parents rather than from a moving
    ref: the parent that is already an ancestor of `origin/main` is the side that was there, and
    what the landing DELIVERED is `that..commit`. Measured before it was chosen (2026-09-05) on
    this repo's two real `merge origin/main:` landings.

    AND IT REFUSES RATHER THAN FALLING BACK, in the two cases publication cannot separate:

      * the merge has ITSELF been pushed, so both parents answer ancestor. This is how both real
        merges read today, and it is the state a post-promote re-run is in.
      * `origin/main` is unreadable, so neither parent can be shown published. An unavailable
        discriminator is a failed check (R15), and falling back to first-parent would be silent in
        the one direction that costs a mis-bind.

    A refusal costs one re-run naming `--commit` or `--since`. The guess costs a claim bound to
    another lane's files, which has no symptom at all.
    """
    published = (_git("rev-parse", "--verify", "--quiet", "refs/remotes/origin/main") or "").strip()
    sides = ", ".join(
        f"{side}={(_git('log', '-1', '--format=%h', commit, '--', side) or '?').strip()}"
        for side in sorted(
            {ln.strip() for p in parents
             for ln in (_git("diff", "--no-renames", "--name-only", p, commit) or "").splitlines()
             if ln.strip()})[:6]
    )
    ways_out = ("Re-run naming the side yourself: `--commit <the landing's own sha>`, or "
                "`--since <the ref it was pushed onto>`.")
    if not published:
        return None, (
            f"{commit[:9]} is a MERGE and NEITHER parent can be shown published: "
            "`refs/remotes/origin/main` is unreadable here, and that is the only thing that can "
            f"say which side was already there. Candidates by side: {sides}. {ways_out}")
    unpublished = [p for p in parents
                   if _git("merge-base", "--is-ancestor", p, published) is None]
    if len(unpublished) != 1:
        return None, (
            f"{commit[:9]} is a MERGE and BOTH parents are already ancestors of origin/main "
            f"({published[:9]}), so publication cannot say which side this lane added — which is "
            "the state every merge is in once it has been pushed. Candidates by side: "
            f"{sides}. {ways_out}")
    return [p for p in parents if p not in unpublished][0], ""


def _commit_facts(commit: str, since: str | None = None) -> tuple[float, list[str]]:
    """(commit time as a UTC epoch, repo-relative paths it touched) for `commit`.

    `(0.0, [])` for anything git will not answer — an unknown ref, an empty commit. An
    unreadable commit binds NOTHING, which leaves the claim exactly as it was and lets the
    deadline run: an unavailable check is a failed check (R15), and the safe direction here is
    the work going back in the pool.

    A MERGE IS NOT UNREADABLE, and reading it as if it were is what this function got wrong.
    `git show` prints a combined diff for a merge — files that differ from EVERY parent — so a
    clean merge lists nothing and this returned `(when, [])`, which `record_landing` cannot tell
    from an empty commit. `tools.surgical_land --merge` is the route CLAUDE.md sanctions when a
    dirty shared tree makes `git merge` unsafe, so the sanctioned way to land a divergence
    produced exactly the commits this lane could not see, and the work went back in the pool
    however much had landed. The paths a merge DELIVERED are `first-parent..commit`: what the
    branch gained that it did not already have. Still straight out of git, never the caller's —
    a caller free-typing paths is the 2026-08-21 shared-tree hole and stays closed.

    AND FIRST-PARENT IS THE WRONG SIDE FOR A PROMOTION, which is the other half of the same
    defect. `merge origin/main into my landing` is the shape EVERY re-gate after an origin move
    produces, and there the first parent is MY landing — so `first-parent..commit` answers "what
    did the OTHER lane bring", and binds their paths to my claim while printing a success line.
    `since` names the ref the promotion actually added to (the PRE-PUSH `origin/main`), and
    `since..commit` is that question. It is a REF and not a path list: git still answers, the
    caller only chooses which question, so the 2026-08-21 hole stays closed either way.

    `tools/promote_worktree_landing.py` has passed `since=` since `b06fa3528` and NOTHING HERE
    ACCEPTED IT — every promotion raised `TypeError: record_landing() got an unexpected keyword
    argument 'since'`, was swallowed by the caller's bookkeeping-must-not-cost-a-landing except,
    and printed `bound NOTHING ... the binding could not be attempted`. The push succeeded, the
    binding never happened, and the turn was logged LANDED NOTHING however much had landed.
    """
    parents = _git("rev-list", "--parents", "-n", "1", commit)
    if parents is None or not parents.split():
        return 0.0, []
    stamp = _git("show", "-s", "--format=%ct", commit)
    if stamp is None or not stamp.strip():
        return 0.0, []
    try:
        when = float(stamp.split()[0])
    except ValueError:
        return 0.0, []

    ancestry = parents.split()          # <commit> <parent>...
    if since:                           # a promotion: what it ADDED to the ref it was pushed to
        names = _git("diff", "--no-renames", "--name-only", since, commit)
    elif len(ancestry) > 2:             # a merge: what it added to the side that was ALREADY THERE
        base, _why = _merge_base_side(commit, ancestry[1:])
        if base is None:
            return when, []             # refusal_reason re-derives and names which side it was
        names = _git("diff", "--no-renames", "--name-only", base, commit)
    else:
        names = _git("show", "--no-renames", "--format=", "--name-only", commit)
    if names is None:
        return 0.0, []
    return when, sorted({ln.strip() for ln in names.splitlines() if ln.strip()})


def _ledger_path(store: Path) -> Path:
    """The draw ledger beside a given claims store, so a test store carries its own.

    DERIVED, never a module constant read directly by the functions below: every test in this
    lane passes `path=tmp/claims.json`, and a ledger that ignored that would have the tests
    writing -- and reading -- the live record of what the real seat has drawn.
    """
    return store.with_suffix(".draws.json")


def _continuation_written_at(focus_id: str) -> float | None:
    """When the continuation store recorded this id, or None if it does not hold it.

    None is the answer for a focus id AND for an unreadable store, and that conflation is the safe
    direction here: an unreadable store reads as "not a continuation", which can only SHORTEN a
    chain and hand the focus list a hearing it might not have earned. The opposite error would
    manufacture a chain out of a file it could not open and starve the continuation source.
    """
    try:
        for entry in seat_continuation._load():
            if str(entry.get("id")) == str(focus_id):
                return float(entry.get("written_at") or 0.0)
    except Exception:
        return None
    return None


def _continuation_written_while_holding(focus_id: str) -> list[str]:
    """What the writer of this continuation had in hand, or `[]` if nothing or we cannot tell.

    `seat_continuation.hand_off` stamps this; an entry written before that landed carries no stamp
    and reads `[]`. FAIL-CLOSED IN THE SAME DIRECTION as everything else here: an unstamped or
    unreadable entry reads as "not self-issued", which shortens chains and preserves the
    continuation-first order the director asked for.
    """
    try:
        for entry in seat_continuation._load():
            if str(entry.get("id")) == str(focus_id):
                return [str(h) for h in (entry.get("written_while_holding") or ())]
    except Exception:
        return []
    return []


def _named_by_live_direction(focus_id: str) -> bool:
    """Is this id a row of the LIVE direction record -- i.e. did the seat itself ask for it?

    THE PROPERTY THE CHAIN LIMIT WAS WRITTEN FOR IS "THE LANE MUST NOT FEED ITSELF WHILE A LIVE
    DIRECTION RECORD GOES UNREAD", AND UNTIL 2026-09-16 NOTHING ASKED THE SECOND HALF. Authorship
    alone cannot: `hand_off_focus` and `seat_executor._promote_to_handoff` take a row OUT of
    `DIRECTION.yaml` and write it INTO the continuation store, so the seat's own direction arrives
    at `record_draw` wearing a continuation's clothes, stamped by a session that held a claim, and
    counted as the lane feeding itself. Measured on the live ledger: the two most recent draws
    were `focus[0]` and `focus[1]` taken in the seat's own order by `_focus` -- the swap working
    exactly as designed -- and both were stamped `source: continuation, source_self_issued: True`,
    EXTENDING the chain that the comment at the swap says a focus draw breaks.

    ORIGIN, NOT TRANSPORT. Promotion is how a focus row reaches a tick; it is not where the row
    came from. A row the live record names originated with the seat however it travelled, so it
    breaks the run wherever it sits -- which is the same sentence `_self_issued_chain` already
    uses about a batch written by a session holding nothing, now true of the other class too.

    AN UNREADABLE OR EXPIRED RECORD READS FALSE, AND THAT IS NOT THE FAIL-SAFE DIRECTION THE REST
    OF THIS MODULE CHOOSES -- named here rather than left to be discovered. False lengthens the
    chain and keeps focus consulted FIRST, where every other refusal here shortens it and
    preserves continuation-first. It is right anyway, and for the reason the frame gives: direction
    nobody can read IS direction going unread, and `unreachable_focus` already returns nothing for
    a record past its window for exactly that reason. The cost of the wrong answer is bounded at
    one ordering, and the swap is never a suppression -- whichever source is asked second still
    answers when the first has nothing.
    """
    try:
        return any(str(item.get("id")) == str(focus_id)
                   for item in direction_mod.unreachable_focus(_atom_ids()))
    except Exception:
        return False


def _self_issued_chain(path: Path | None = None) -> int:
    """How many hand-offs in a row this lane has drawn that IT wrote, most recent first.

    THE LINK IS KEYED TO AUTHORSHIP ORDER, NOT TO THE PREVIOUS DRAW, AND THE FIRST VERSION WAS
    KEYED TO THE DRAW (2026-09-07). It read `source_written_at > previous row's last_drawn_at`,
    reasoning that a continuation written after a draw was written by the lane holding that draw.
    That is true of a lane that writes exactly one hand-off per turn and false of a lane working
    through a BACKLOG of its own -- which is what this lane actually does. Measured on the live
    ledger the day after the limit landed: six consecutive continuation draws, every one of them
    self-issued, and this counter returned **1**. `a49-builds` was written at ...744124 and drawn
    at ...747128, after `W1_14-cut` (written ...743284) had been drawn at ...746814 -- so a
    continuation written EARLIER and drawn LATER read as "came from somewhere else", which is
    precisely the signature of a queue the lane fed itself. The swap never armed, and a fix that is
    present and inert is worse than one that is absent.

    NO TEMPORAL TEST REPLACES IT, AND TWO WERE TRIED AND REJECTED WITH THE MEASUREMENT THAT KILLED
    THEM. Keying the link to WRITE ORDER instead (`newer` written after `older` was written) counts
    the backlog correctly and also counts a BATCH -- one interactive session writing four hand-offs
    seconds apart, which is the case the continuation-first order exists for. Adding an anchor
    ("the newest write lands after the run's oldest draw") repairs the batch case only on an EMPTY
    ledger: with history behind it the run reaches back to an ancient draw, the anchor passes, and
    a four-row batch on top of six rows of history counted **9**. That anchor was written, tested
    green against an empty-ledger fixture, and deleted when the production shape was tried -- the
    fixture, not the mechanism, was what passed.

    SO THE TEST IS AUTHORSHIP, STAMPED AT WRITE TIME, because it is not recoverable afterwards.
    A tick holds a delivery-lane claim while it works and the interactive seat holds none, so
    `seat_continuation.hand_off` records whether anything was in hand and `record_draw` copies the
    answer onto the row. A batch written by a session that held nothing breaks the run wherever it
    sits, with or without history behind it, and an interleaved backlog counts however far its
    parent is from the row before it.

    IT IS INERT ON ROWS DRAWN BEFORE THE STAMP EXISTED -- they carry no authorship and read as not
    self-issued, so the chain is 0 until the ledger refills. That is the fail-safe direction (the
    continuation source keeps today's priority) and it self-corrects within
    `SELF_HANDOFF_CHAIN_LIMIT` + 1 draws.

    Counted over LINKS rather than rows, so the oldest row (which has nothing before it) is never
    credited with an authorship nothing can establish.

    NEVER RAISES and an unreadable ledger reads as NO CHAIN, which preserves today's ordering. A
    wrong 0 costs one more continuation before focus is consulted; a wrong large number would
    silently retire the continuation source, which is the mechanism the director named as the
    biggest single drag on the project.
    """
    try:
        ledger = claims_mod._load(_ledger_path(path or CLAIMS_FILE))
        rows = sorted(
            (r for r in ledger.values() if isinstance(r, dict) and r.get("last_drawn_at")),
            key=lambda r: float(r["last_drawn_at"]), reverse=True)
    except Exception:
        return 0
    #
    # NO SEPARATE `source != "continuation"` LEG, AND IT WAS DELETED RATHER THAN KEPT (poison
    # round, 2026-09-06). `record_draw` writes the authorship flag ONLY where it writes
    # `source: continuation`, so a focus row is missing it and breaks the run at exactly the same
    # index. An EQUIVALENCE, established rather than assumed, and it survives the 2026-09-07
    # re-keying for the same reason it held before.
    links = 0
    for newer in rows[:-1]:
        if not newer.get("source_self_issued"):
            break
        links += 1
    return links


def _focus_waited_through(path: Path | None = None) -> int:
    """Continuation draws of ANY author since the last FOCUS draw -- and nothing else ends the run.

    THE SECOND LEG OF THE SWAP (director's focus, 18 Nov). `_self_issued_chain` asks whether the
    lane is feeding ITSELF; it cannot see focus waiting behind other people's continuations -- a
    batch an interactive session wrote, or a tick's backlog interleaved with one -- and none of
    those break its run into an armed state. This asks the seat's side of the same question: how
    many continuation draws has focus sat through since focus was last drawn?

    ONLY A FOCUS DRAW BREAKS THE RUN: a `source: focus` row, or a row whose id the live record
    names however it travelled. Every other row is stepped over uncounted -- `claims_store_only`
    (a premise-spent disposition, not a draw of direction) and the unstamped rows that predate
    `source`. The first version broke on ANY non-continuation row, and one `claims_store_only` row
    (whd-threshold-by-scheme-year, 01:25Z 10 Dec) reset a run that had reached the limit.

    NOT KEYED TO `oriented_at` (10 Dec). The first version counted only draws after the live
    record's orientation, so every three-hourly re-orientation zeroed the wait while the same
    focus, re-stated, was still undrawn -- and two consecutive records' focus reached the draw zero
    times. Re-stating direction is not reading it; only drawing it is.

    A continuation that is date-gated or held on `waits_for` is never drawn, so it never enters this
    count. THE LEDGER HOLDS ONE ROW PER ID, so a continuation re-drawn twice counts once -- an
    under-count, the fail-safe direction.

    NEVER RAISES, and no live record or an unreadable ledger reads 0, keeping continuation-first.
    """
    try:
        record = direction_mod.read_direction()
        if record is None or not record.is_live():
            return 0
        named = set(record.focus_keys())
        ledger = claims_mod._load(_ledger_path(path or CLAIMS_FILE))
        rows = sorted(
            ((k, r) for k, r in ledger.items()
             if isinstance(r, dict) and float(r.get("last_drawn_at") or 0.0) > 0.0),
            key=lambda kv: float(kv[1]["last_drawn_at"]), reverse=True)
    except Exception:
        return 0
    run = 0
    for key, row in rows:
        if row.get("source") == "focus" or key in named:
            break
        if row.get("source") == "continuation":
            run += 1
    return run


def record_draw(focus_id: str, when: float, *, path: Path | None = None,
                text: str | None = None) -> None:
    """Remember that `focus_id` was handed out at `when`. Idempotent on the FIRST draw.

    `first_drawn_at` is written once and never moved -- it is the whole mechanism, and a version
    that refreshed it on every draw would restore the trap exactly. `last_drawn_at` is the one
    that moves.

    `text` IS THE ITEM'S OWN PROSE AND IT IS STAMPED, NOT RE-READ. `_landed_unbound` needs to know
    which paths the item named, and by the time a swept window is being read the item may have
    left `DIRECTION.yaml` and the continuation store both -- `_item_text` is the reach-back for
    the rows that predate this stamp, and it goes quiet exactly when the item does. Written on
    EVERY draw rather than once, unlike `source`: a re-drawn id can be re-drawn against different
    prose, and the paths must describe the window actually being judged. An empty extraction
    leaves the key absent so the reach-back still runs.

    Never raises: this is called from inside `draw()`, which must never take the ladder down.
    """
    try:
        store = _ledger_path(path or CLAIMS_FILE)
        with claims_mod._exclusive(store):
            ledger = claims_mod._load(store)
            row = ledger.get(focus_id)
            if not isinstance(row, dict):
                row = {"first_drawn_at": float(when)}
            row["last_drawn_at"] = float(when)
            # THE STAMP IS CAUGHT SEPARATELY FROM THE ROW, and it is the one place `_tracked_files`'
            # raise had to be stopped rather than let run to the enclosing `except`. That `except`
            # returns, so a git that would not answer `ls-files` would have cost this row its
            # `last_drawn_at` -- the draw would not be REMEMBERED AT ALL, and every window, sweep and
            # disposition downstream keys off that instant. Losing the optional stamp is the whole of
            # what an unavailable git may cost here: the docstring above already says an empty
            # extraction leaves the key absent so the reach-back still runs, so this is a state the
            # design supports rather than a new one invented to swallow the exception.
            try:
                named = _paths_named_in(text) if text else []
            except GitUnavailable:
                named = []
            if named:
                row["named_paths"] = named
            # WHERE THIS ROW CAME FROM, stamped ONCE beside `first_drawn_at` and for the same
            # reason: it is a fact about the draw, and a version that re-derived it later would read
            # a continuation store the drop/expiry has since emptied and call every past draw `focus`.
            # `source_written_at` is what makes the chain measurable at all -- a continuation written
            # AFTER the previous item was drawn was authored by the lane that drew it.
            #
            # IT IS THE ORIGIN AND NOT THE STORE THE ROW TRAVELLED THROUGH (2026-09-16). Asking only
            # "is this id in the continuation store" made `source: focus` unreachable for every focus
            # row the promoter had touched -- which is every focus row a tick ever runs, because
            # `seat_executor._promote_to_handoff` is the route that gets one there. `_named_by_live
            # _direction` is the missing half and its docstring carries the measurement.
            if "source" not in row:
                written = _continuation_written_at(focus_id)
                named = _named_by_live_direction(focus_id)
                row["source"] = "focus" if (named or written is None) else "continuation"
                if written is not None:
                    row["source_written_at"] = written
                    # AUTHORSHIP, copied across at the same instant and for the same reason: the
                    # continuation store is emptied by `drop` and the expiry, so a chain re-derived
                    # later would read every past draw as authorless.
                    #
                    # AND THE SEAT'S OWN ROW IS NOT SELF-ISSUED however it travelled: the whole point
                    # of the limit is to notice the lane feeding itself WHILE DIRECTION GOES UNREAD,
                    # and a row the live record names is direction being read. Recorded as a field
                    # rather than folded silently into the flag so the ledger says WHY the run broke.
                    row["source_named_by_direction"] = named
                    row["source_self_issued"] = (
                        bool(_continuation_written_while_holding(focus_id)) and not named)
            ledger[focus_id] = row
            if len(ledger) > MAX_REMEMBERED_DRAWS:
                keep = sorted(ledger.items(),
                              key=lambda kv: float((kv[1] or {}).get("last_drawn_at") or 0.0),
                              reverse=True)[:MAX_REMEMBERED_DRAWS]
                ledger = dict(keep)
            claims_mod._save(ledger, store)
    except Exception:
        return


def _remember_landing(focus_id: str, when: float, paths: list[str], store: Path) -> None:
    """Keep a landing readable AFTER the claim it informed has been released.

    `claims_mod.release` pops the record, and the bound paths go with it. That is right for the
    claims store -- it holds what is IN HAND -- but it makes the binding unreadable by anything
    that runs after the tick, and the one reader that needs it most runs exactly there:
    `seat_executor` judges, once the turn is over, whether the turn's subject actually moved. A
    tick that landed and then released would be indistinguishable from a tick that landed nothing,
    and the verdict would have to fall back to the exit code -- the defect it exists to remove.

    So the draw ledger, which this module already owns and which survives release, carries the
    tombstone. It is written ONLY on a binding that succeeded, so its presence is evidence rather
    than intent, and `when` is the COMMIT's own timestamp (not now), so a reader comparing it
    against a turn's start instant is comparing two facts about git.

    Never raises: it runs after the binding, and losing the tombstone must not lose the binding.
    """
    try:
        ledger_path = _ledger_path(store)
        with claims_mod._exclusive(ledger_path):
            ledger = claims_mod._load(ledger_path)
            row = ledger.get(focus_id)
            if not isinstance(row, dict):
                row = {"first_drawn_at": float(when)}
            row["last_landing_at"] = float(when)
            row["last_landing_paths"] = sorted(paths)
            ledger[focus_id] = row
            claims_mod._save(ledger, ledger_path)
    except Exception:
        return


def last_landing(focus_id: str, *, path: Path | None = None) -> tuple[float, list[str]]:
    """`(commit time, paths)` of the last landing bound to `focus_id`. `(0.0, [])` if none.

    Survives `--release`, which is the whole reason it is here rather than read off the claim.
    """
    try:
        row = claims_mod._load(_ledger_path(path or CLAIMS_FILE)).get(focus_id)
        if not isinstance(row, dict):
            return 0.0, []
        return (float(row.get("last_landing_at") or 0.0),
                sorted(str(p) for p in (row.get("last_landing_paths") or [])))
    except Exception:
        return 0.0, []


def drawn_since(cutoff: float, *, path: Path | None = None) -> list[str]:
    """Lane 0 ids drawn at or after `cutoff`. The drawn channel for non-atom focus ids.

    Read by `delivery_seat.build_brief` so `direction.focus_was_drawn` has a key space that can
    contain a Lane 0 slug at all. Before this it read only the atom stall tracker, and across 11
    recorded orientations carrying 2-4 Lane 0 ids each, `drawn` contained a Lane 0 slug exactly
    zero times -- every `steered: True` was two perennial atoms the weighted draw was taking
    anyway.
    """
    try:
        ledger = claims_mod._load(_ledger_path(path or CLAIMS_FILE))
    except Exception:
        return []
    return sorted(fid for fid, row in ledger.items()
                  if isinstance(row, dict)
                  and float(row.get("last_drawn_at") or 0.0) >= float(cutoff))


def drawn_without_landing(cutoff: float | None = None, now: float | None = None, *,
                          path: Path | None = None) -> list[dict]:
    """Lane 0 ids handed out inside the horizon whose claim window CLOSED with nothing landed.

    SAY WHAT IT IS BEFORE MEASURING IT. An id qualifies when three things are true together: its
    most recent draw is at or after `cutoff`; that draw is at least `CLAIM_STALE_SECONDS` old, so
    the window it was given has run out and the claim has been swept; and no landing is bound at or
    after that draw. The third clause is keyed to the DRAW, not to `last_landing_at` being null,
    because an id drawn, landed, and drawn again has a populated landing instant that says nothing
    about the second window -- and that is the shape a null test would report as healthy.

    WHY IT EXISTS, AND THE FACT WAS ALREADY ON DISK. On 2026-09-07 two focus items were drawn
    (04:11 and 04:41), done correctly, and left sitting in the working tree: the lane-0 chain
    counter and the DD level collection book's six red controls. `record_draw` had written
    `first_drawn_at` for both and `_remember_landing` never wrote them a `last_landing_at`, so the
    ledger held the whole finding hours before anybody noticed -- and NOTHING READ IT. The
    bottleneck had moved from "never drawn" to "drawn and never landed", and the only surface that
    could have said so was a join nobody had made, exactly as `seat_continuation.expired` was
    before it learned to read `first_drawn_at` from this side.

    THIS IS NOT THE SWEEP AND IT IS NOT A SECOND ONE. `sweep_stale` returns the claim to the pool,
    which is a correct and SILENT act: the item becomes drawable again and the record of its wasted
    window survives only here. This function is the reading, and it takes no action at all.

    NEVER RAISES, and an unreadable ledger reads as NOTHING MISSED. That is the fail-open
    direction, chosen for the same reason every other reader in this module chooses it -- the
    orientation brief this feeds must not lose its other twenty keys to a store that would not
    open -- and it is the reason the control over this lives in a test rather than in a try/except
    that would swallow its own subject.
    """
    stamp = time.time() if now is None else float(now)
    floor = (stamp - DRAWN_WITHOUT_LANDING_HORIZON_SECONDS) if cutoff is None else float(cutoff)
    try:
        ledger = claims_mod._load(_ledger_path(path or CLAIMS_FILE))
    except Exception:
        return []
    out = []
    for fid, row in ledger.items():
        if not isinstance(row, dict):
            continue
        drawn = float(row.get("last_drawn_at") or 0.0)
        if drawn < floor or stamp - drawn < CLAIM_STALE_SECONDS:
            continue
        refused = row.get(TOMBSTONE_REFUSED) or {}
        # A RELEASE THE TOMBSTONE REFUSED IS LISTED EVEN OVER A LEDGER LANDING: that landing is the
        # one `focus_tombstone_refusal` found no commit on origin for. BUT ONLY WHILE IT STILL HOLDS:
        # the refusal is a reading taken at release time and nothing ever clears it, so a worktree
        # landing promoted 20 seconds after its release read `not_done` for good
        # (`the-fabric-homes-summer-swing-against-published-heating-shapes`, e6cdc9af9, 2026-10-17).
        # Re-asked here, so the row leaves the list the moment origin carries its landing.
        if (float(row.get("last_landing_at") or 0.0) >= drawn
                and (float(refused.get("at") or 0.0) < drawn
                     or focus_tombstone_refusal(str(fid), path) is None)):
            continue
        out.append({"id": str(fid), "drawn_at": drawn,
                    "hours_since_draw": round((stamp - drawn) / 3600.0, 1),
                    **({"released": f"{RETIRED_WITHOUT_A_LANDING}: {refused.get('reason', '')}"}
                       if float(refused.get("at") or 0.0) >= drawn else {}),
                    **_disposition(row, drawn, focus_id=str(fid),
                                   bound_at=_bound_by(ledger))})
    return sorted(out, key=lambda r: r["drawn_at"], reverse=True)


#: Top-level directories of this repository, and the ONLY roots a path token in an item's prose is
#: allowed to have. Without this the extractor below matches `a/b` in ordinary English; with it,
#: every candidate is checked against `git ls-files` anyway, so this is the cheap first cut rather
#: than the guard.
_REPO_ROOTS = ("background", "company", "saas", "sim", "simulation", "site", "tools", "tests",
               "docs", "data", "interface", "functions")
_PATH_TOKEN = re.compile(
    r"\b(?:" + "|".join(_REPO_ROOTS) + r")/[A-Za-z0-9_][A-Za-z0-9_./-]*[A-Za-z0-9_]")


def _tracked_files() -> set[str]:
    """Every path git tracks here. RAISES `GitUnavailable` if git will not answer.

    THE FOURTH VOICE, the same conflation as the third one layer further down, and the last of them
    (measured 2026-09-18, the turn after `_git_or_raise` landed in `38a8241f3`). The sentence that
    stood here said an empty set was "the fail-closed direction ... an unavailable check must not
    manufacture the flattering answer". The DIRECTION was right and the READING was wrong, and it
    is corrected beside the claim rather than rewritten over: falling to the residual IS fail-closed
    on the DISPOSITION -- `NOT_DONE` arrives either way -- but the residual then publishes a REASON,
    and the reason this route reached was *"this item's prose names no tracked path (in
    `named_paths` or either store holding its text)"*. That sentence names the ITEM when the fault
    is GIT. A reader who acts on it goes hunting for prose that was never missing, and the one thing
    they are not told is the only thing that was actually wrong.

    A RIGHT VOICE WITH A LYING REASON IS NOT A FAIL-CLOSED CHECK, and that is the whole of why `or
    ""` is a defect here even though the label it produced was the correct label. `could_not_ask`
    was already being published. What was fabricated is the CAUSE. The residual's four branches
    exist precisely so that each one NAMES which silence it is, so a branch reachable by a silence
    other than the one it names undoes the split it was built to make.

    `""` IS STILL AN ANSWER AND IS STILL KEPT: a git that RAN and tracks nothing returns the empty
    set, `_paths_named_in` keeps nothing, and the row falls to the residual's NO-PATHS branch --
    which, after this, is the only way to reach that branch and so is finally true when it speaks.
    """
    return {ln.strip() for ln in _git_or_raise("ls-files").splitlines() if ln.strip()}


def _paths_named_in(text: str) -> list[str]:
    """The repo paths an item's own prose names. `[]` when it names none we can confirm.

    EVERY PATH RETURNED IS ONE GIT TRACKS, which is what keeps this a join and not a guess. The
    prose is written by a seat, not by a form, so it spells the same subject several ways:
    `background/delivery_lane.py`, `background/delivery_lane._disposition`, `tests/background/`.
    The first is a path; the second is a path with a symbol glued on; the third is a directory.
    So each candidate is peeled back one dotted suffix at a time — and `.py` offered at each
    step, because `module._function` is how this project's prose names code — and only spellings
    the tracked set confirms survive.

    A BARE DIRECTORY IS NOT A SUBJECT, and the first draft kept it as a pathspec prefix on the
    reasoning that `git log -- docs/staging` asks the question the prose asked. Measured on the
    live ledger before the reasoning was trusted: the retrospective sweep confirmed a row whose
    only extracted names were `docs/design` and one html file, and `docs/design` is a room EVERY
    lane writes in — the prose that produced it said "file it in docs/design", which names a place
    and not a subject. A pathspec that matches whatever anyone did in a shared room is evidence in
    the flattering direction, which is the exact failure this repair exists to end. Files only.

    IT RAISES `GitUnavailable` RATHER THAN RETURNING `[]` WHEN GIT WILL NOT ANSWER, through
    `_tracked_files`, and the raise belongs at THIS layer rather than in each caller: this is the
    one function every route to a claim's path set passes through, so closing it here closes the
    `_direction_history_text` route in the same stroke. That reach-back reads git too, and an
    unavailable git empties it to `{}` — which would arrive here as empty TEXT and read as prose
    that named nothing. `_tracked_files` is asked BEFORE the text is looked at, so the raise fires
    on that route as well instead of the emptied reach-back being mistaken for a quiet item.

    AN EMPTY `tracked` NOW MEANS ONE THING: git RAN and tracks nothing. That is an answer, it keeps
    the `[]` it always returned, and the row falls to the residual's NO-PATHS branch honestly.

    IT IS THE UNION OF THE TWO ROLES SINCE 2026-09-22 and its answer is unchanged. `_path_roles`
    below is the same walk with the governing verb kept; this stays the whole set because the
    strand half and the residual's "which paths were asked" sentence both want every path the
    prose named, whatever it asked for them.
    """
    to_change, mentioned = _path_roles(text)
    return sorted(set(to_change) | set(mentioned))


def _confirm_path(token: str, tracked: set[str]) -> str | None:
    """The tracked file `token` spells, or None. The peel-back `_paths_named_in` always did.

    Lifted out of that loop unchanged so `_path_roles` can walk the SAME candidates with their
    offsets in hand. Two copies of this peel would be two answers to "does the prose name this
    file", and the roles reading must not be able to confirm a path the set reading cannot.
    """
    head = token
    while True:
        if head in tracked:
            return head
        candidate = head + ".py"
        if candidate in tracked:
            return candidate
        if "." not in head.rsplit("/", 1)[-1]:
            return None
        head = head.rsplit(".", 1)[0]


#: A clause boundary, for the back-scan in `_path_roles`. Deliberately NOT the comma: the prose
#: that caused this repair put its governing verb and its object either side of several
#: (`DERIVING the new one from the four-point curve that landed at ... in <path> and the weekly
#: interval the director named on 2026-09-04 (<path>)`), and a comma-split reads the second path
#: as ungoverned. `:` is excluded for the same reason — `NOT TOUCHED: <path>` is the commonest
#: spelling of the forbidding clause in this repo's commit messages.
_CLAUSE_END = re.compile(r"(?:[.;!?](?=\s)|\n)")

#: The verbs that make a path SOMETHING TO READ OR LEAVE ALONE, and the verbs that make it
#: something to CHANGE. The NEAREST one before the path governs it — not the first, because a
#: single sentence routinely does both (`Move X in <subject> ... DERIVING it from <artefact>`).
#:
#: THE DETECTOR IS ONE-SIDED ON PURPOSE AND THAT IS ITS WHOLE SAFETY ARGUMENT. Neither vocabulary
#: matching leaves the path a SUBJECT, which is what every path was before this existed, so a gap
#: in `_READ_ONLY_GOVERNORS` can only fail to remove an over-credit — it can never invent one. The
#: cost lands the other way: a real subject governed by a read verb (`delete the sentence from
#: <path>`) is dropped and the row is redrawn. That is the direction the ledger must fail in — an
#: under-credit costs one redraw, an over-credit retires live work and publishes evidence for it.
#: (Measured 2026-09-22: `the-settlement-ceiling-can-move-now-that-its-curve-has-landed` was
#: retired `landed_elsewhere` on `edc1b14df`, whose own message says `NOT TOUCHED:
#: simulation/net_new_acquisition.py` in capitals. The match was `background/publish_freshness.py`,
#: which that item named only as a constant to read.)
#: `to` IS IN THE CHANGE LIST AND IT IS A PREPOSITION, NOT A VERB, WHICH IS THE POINT. `Move the
#: liveness refusal from the reader to the writer in <path>` is one of this repo's commonest
#: direction sentences, and without it the `from` that governs the SOURCE ("the reader") is the
#: nearest thing to the DESTINATION's path and drops the row's only subject. Measured over the
#: live ledger (299 rows carrying 771 paths): it recovers four paths and ONE of the seven rows
#: the first draft left with no subject at all, and moves the instance above not at all. The
#: recovered row is `the-landed-binder-defaults-to-head-...`, whose single named path is this
#: very module. It is the one entry here that widens rather
#: than narrows, so it is named separately and its cost is stated: a path whose nearest governor
#: is `compared to` or `according to` stays a subject, which is what it was before any of this.
_CHANGE_GOVERNORS = (
    r"move|rewrite|writes?|adds?|deletes?|removes?|repairs?|fix(?:es)?|"
    r"changes?|edits?|modif(?:y|ies)|makes?|lands?|updates?|gives?|"
    r"teach(?:es)?|wires?|replaces?|extends?|splits?|renames?|sets?|"
    r"builds?|creates?|puts?|restores?|corrects?|touch(?:es)?|to")

#: A NEGATED CHANGE VERB IS A READ GOVERNOR AND MUST BE TRIED FIRST. Without this clause the
#: commonest forbidding sentence in this repo's own direction prose — `READ FIRST, DO NOT
#: REWRITE: the shared tree holds <path>` — matched `rewrite` in the CHANGE vocabulary and made
#: the forbidden path a subject, which is the defect wearing the repair's clothes. Caught by
#: printing the whole live ledger's roles before this shipped (`widen-the-weather-archive-beyond-
#: c1-c4`, three paths it explicitly forbids, all three read as subjects by the first draft).
#: `finditer` is non-overlapping, so a match starting at `DO` consumes the verb after it.
_NEGATED_CHANGE = (r"\b(?:do\s+not|don't|does\s+not|never|must\s+not|cannot|"
                   r"without|rather\s+than|instead\s+of)\s+(?:" + _CHANGE_GOVERNORS + r")\b")
#: `reading` IS NOT HERE AND ITS ABSENCE IS A MEASUREMENT. It was, until the first real sentence
#: run through this classifier — `Rewrite the window reading in <path>` — came back read-only,
#: because the nearest governor to the subject was a NOUN. `reads?` is kept: in direction prose
#: `read` is overwhelmingly the imperative and `reads` the verb, and the residual noun risk costs
#: an under-credit, which is the side this detector is allowed to be wrong on.
_READ_ONLY_GOVERNORS = (
    _NEGATED_CHANGE + r"|not\s+touched|untouched|leave\b|"
    r"read\s+from|reads?\b|see\b|cited\b|citing\b|declared\s+in|named\s+in|from\b")
_GOVERNOR = re.compile(
    r"(?P<read>" + _READ_ONLY_GOVERNORS + r")|(?P<change>\b(?:" + _CHANGE_GOVERNORS + r")\b)",
    re.I)


def _path_roles(text: str, known: set[str] | None = None) -> tuple[list[str], list[str]]:
    """`(to_change, mentioned_only)` — the paths the prose asks to be CHANGED, and the rest.

    THE DEFECT THIS ENDS (measured 2026-09-22 on the live ledger, in the NEW direction). Every
    reader of an item's path set treated every path the prose named as a subject, so a commit
    touching a path the item named only as *a constant to read*, or only inside an explicit
    `DO NOT TOUCH` clause, credited the item. `_landed_by_sibling` retired
    `the-settlement-ceiling-can-move-now-that-its-curve-has-landed` on exactly that: the item's
    subject was `simulation/net_new_acquisition.py`, the commit says in capitals that it did not
    touch it, and the match was on `background/publish_freshness.py` — which the item named once,
    to read a constant out of. An afternoon's fit was dropped and the ledger published evidence
    for the drop that one `git show` contradicts.

    THE DIRECTION FILE IS AN INPUT TO THIS MECHANISM (director, 2026-09-22): the words written in
    an item's `what` become the ledger's path set, so prose that carefully names what NOT to touch
    was supplying the false disposition. Naming a path to protect it made it creditable.

    SAY WHAT THE RULE IS. Each confirmed path occurrence is governed by the NEAREST governing verb
    before it within its own clause (`_CLAUSE_END`). A read/forbid governor makes that occurrence
    a mention; a change governor, or no governor at all, makes it a subject. A path is
    `mentioned_only` when EVERY one of its occurrences is a mention — one unmarked occurrence is
    enough to keep it a subject, because the flattering direction here is to drop it.

    NEAREST, NOT FIRST, AND IT IS A MEASUREMENT NOT A PREFERENCE. `Move <constant> in <subject>
    ... DERIVING the new one from <artefact> and the weekly interval ... (<constant's home>)` is
    one sentence naming one subject and two read-onlys. First-governor-wins reads all three as
    subjects (`Move`); clause-splitting on commas reads the third as ungoverned; nearest-wins
    reads it as the code does. That table was printed over the live ledger's prose before this
    shipped, not after.

    IT NEVER ASKS GIT TWICE, AND A CALLER THAT ALREADY HOLDS THE PATH SET NEED NOT LET IT ASK AT
    ALL. `known` is that set, and it is not an optimisation: `_claim_paths` promises that a row
    carrying the draw-time stamp is answered from the ledger and "stays both free and
    unraisable", and this reading is asked of every swept row on the orientation brief. Passing
    the stamp in keeps that promise — and makes the confirmation STRICTER, since a spelling can
    only resolve to a path the claim already holds. Left to None it asks `_tracked_files`, which
    is the route `_paths_named_in` takes, so the union it returns is unchanged.
    """
    tracked = _tracked_files() if known is None else set(known)
    to_change: set[str] = set()
    mentioned: set[str] = set()
    for path, governor in _path_occurrences(text, tracked):
        (mentioned if governor == "read" else to_change).add(path)
    return sorted(to_change), sorted(mentioned - to_change)


def _path_occurrences(text: str, tracked: set[str]) -> list[tuple[str, str | None]]:
    """Every confirmed path occurrence with its NEAREST governor: "change", "read", or None.

    One walk for both readers. `_path_roles` folds None into the subject side, because the ledger
    must fail by under-crediting; `_paths_asked_to_change` folds it into the context side, because
    the held-work refusal must fail by under-REFUSING. Same occurrences, opposite safe directions.
    """
    if not tracked:
        return []
    body = text or ""
    out: list[tuple[str, str | None]] = []
    for match in _PATH_TOKEN.finditer(body):
        path = _confirm_path(match.group(0), tracked)
        if path is None:
            continue
        prefix = body[:match.start()]
        ends = list(_CLAUSE_END.finditer(prefix))
        clause = prefix[ends[-1].end():] if ends else prefix
        governors = list(_GOVERNOR.finditer(clause))
        out.append((path, governors[-1].lastgroup if governors else None))
    return out


def _paths_asked_to_change(text: str, known: set[str]) -> set[str]:
    """The paths in `known` that some occurrence in `text` puts under an explicit CHANGE verb.

    STRICTER THAN `_path_roles`' subject side, ON PURPOSE. An ungoverned path is a subject to the
    ledger and context to the held-work check: a wrong refusal is silent and repeats on every draw
    (2026-10-09 21:28Z on: `the-seats-direction-record-reaches-origin` named
    `docs/direction/DIRECTION.yaml` once, ungoverned, as the thing that had failed to land; its work
    was in `background/delivery_seat.py`, named under `from`), while a wrong non-refusal is one
    draw beside a holder the doorbell names.
    """
    return {p for p, governor in _path_occurrences(text, set(known)) if governor == "change"}


#: The prose fields a direction/continuation item carries, in the order a reader would read them.
#: One tuple, because three call sites extracting "the same four keys" is how the history leg and
#: the live leg would come to disagree about what an item's prose IS.
_ITEM_PROSE_KEYS = ("what", "why", "done_means", "note")

#: `DIRECTION.yaml`'s whole history, by id, built once per process. `None` until the first call.
#: CACHED BECAUSE THE READER IS A LIST, NOT A ROW: `drawn_without_landing` asks this of every
#: swept row, and the walk costs one `git log` plus one `git show` per revision of the file (72 on
#: 2026-09-16, 0.55s). Per-row that is 0.55s x 58 unstamped rows on the orientation brief; built
#: once it is 0.55s for the brief. A process-lifetime cache is right for a reader whose subject is
#: a committed history — it cannot change under a single brief — and `_reset_direction_history`
#: exists so a test that stubs `_git` is not answered from another test's stub.
_DIRECTION_HISTORY: dict[str, str] | None = None


def _reset_direction_history() -> None:
    """Drop the cached history map. FOR TESTS, and it is not a convenience.

    A module-level cache filled from a monkeypatched `_git` outlives the test that stubbed it and
    answers the next one from a fake — the cross-test fail-open, and the reason this is a named
    function rather than a line each test remembers to write.
    """
    global _DIRECTION_HISTORY
    _DIRECTION_HISTORY = None


def _direction_history_text() -> dict[str, str]:
    """Every focus/not_now item's prose, by id, from the WHOLE COMMITTED HISTORY of DIRECTION.yaml.

    THE REACH WAS THE BINDING CONSTRAINT, NOT THE JOIN (measured 2026-09-16 on the live ledger,
    before this was written). 67 rows had closed a window with nothing landed; `_item_text` could
    give 9 of them a subject and the join ran on those 9. The other 58 were silent for one reason,
    and it was not that their prose never existed: BOTH STORES `_item_text` READS ARE LIVE STORES.
    `DIRECTION.yaml` is rewritten whole at each orientation and the continuation store is emptied
    by `drop` and by the expiry, so an item's prose leaves them within hours while the row it drew
    stays in the ledger for months. Every one of those 58 rows had a doorbell printed for it.

    `DIRECTION.yaml` IS TRACKED AND EVERY ORIENTATION COMMITS IT, so the prose is not gone — it is
    in git, where nothing clears it. Walking its 72 revisions recovers 39 of the 58, taking the
    reach from 9 to 47 of 67.

    THE TWO SOURCES THE INSTRUCTION NAMED CANNOT DO THIS, and both were measured before this one
    was written rather than after:
      * THE SUPERVISOR LOG holds the doorbell text but not the focus id. Three sampled never-landed
        ids occur ZERO times in its 216MB, so there is nothing to key a lookup on; taking the
        doorbell nearest in time would attribute one item's paths to another's window, which is
        evidence in the flattering direction and the exact failure `LANDED_UNBOUND` exists to end.
      * THE CLAIM NOTE is keyed by id, but `release` and `sweep_stale` POP the record, and every
        row this reach-back serves is BY DEFINITION one whose window closed and was swept. It
        reached 0 of the 67 and it would reach 0 of any 67 — a branch that cannot be taken rather
        than a leg that happens to be empty today, so it is not written.

    NEWEST PROSE WINS for an id several revisions carry (`git log` is newest-first). An id redrawn
    against rewritten prose therefore gets prose that may postdate the window being judged. Named
    as a bound rather than closed: the row's own `named_paths` stamp is the exact answer and this
    is only the reach-back for rows that predate it, and the alternative — the revision live at the
    draw instant — reads identically whenever the item was not rewritten, which is nearly always.

    Never raises. Git silent, `yaml` missing, a revision that will not parse: all give `{}` or fewer
    ids, so the row gets no subject and falls to the residual. Fail-closed, which is the direction
    an unavailable check has to fail in (R15) and the one this whole repair needs.
    """
    global _DIRECTION_HISTORY
    if _DIRECTION_HISTORY is not None:
        return _DIRECTION_HISTORY
    found: dict[str, str] = {}
    try:
        import yaml

        revisions = (_git("log", "--all", "--format=%H", "--", DIRECTION_RECORD_PATH) or "").split()
        for sha in revisions:
            blob = _git("show", "{}:{}".format(sha, DIRECTION_RECORD_PATH))
            if not blob:
                continue
            try:
                record = yaml.safe_load(blob)
            except Exception:
                continue
            if not isinstance(record, dict):
                continue
            for section in ("focus", "not_now"):
                rows = record.get(section)
                if not isinstance(rows, list):
                    continue
                for item in rows:
                    if not isinstance(item, dict) or not item.get("id"):
                        continue
                    fid = str(item["id"])
                    if fid in found:
                        continue
                    text = " ".join(str(item.get(k) or "") for k in _ITEM_PROSE_KEYS).strip()
                    if text:
                        found[fid] = text
    except Exception:
        pass
    _DIRECTION_HISTORY = found
    return found


def _item_text(focus_id: str) -> str:
    """Everything we can still read about `focus_id`, for the path extractor. "" if nothing.

    THE ROW'S OWN STAMP IS THE DURABLE SOURCE and this is the reach-back for rows written before
    the stamp existed, or whose draw came through a route that had no text. Both live stores are
    read because a focus row and a hand-off are two spellings of the same item and either may be
    the one still holding it.

    THE HISTORY IS A FALLBACK AND NOT A THIRD VOICE. A row still in a live store is described by
    that store NOW; splicing in prose from a revision that has since been rewritten would add paths
    to a subject whose owner has already narrowed it, and more paths is more chance of a hit, which
    is the flattering direction. So git is asked only when both live stores are silent — which is
    the case the widening was for, and the only one in which it can change an answer.
    """
    parts: list[str] = []
    try:
        for item in direction_mod.unreachable_focus(_atom_ids()):
            if str(item.get("id")) == str(focus_id):
                parts.extend(str(item.get(k) or "") for k in _ITEM_PROSE_KEYS)
    except Exception:
        pass
    try:
        for entry in seat_continuation._load():
            if str(entry.get("id")) == str(focus_id):
                parts.extend(str(entry.get(k) or "") for k in _ITEM_PROSE_KEYS)
    except Exception:
        pass
    live = " ".join(p for p in parts if p).strip()
    return live or _direction_history_text().get(str(focus_id), "")


def _bound_instants(ledger: dict) -> frozenset:
    """Every commit instant the ledger has already bound to SOME row.

    THIS IS WHAT MAKES THE JOIN BELOW SAY "UNBOUND" RATHER THAN "SOMETHING HAPPENED". Several
    lanes commit into this tree every hour and they touch each other's files constantly, so "a
    commit inside the window touched a path this item named" on its own would report the busiest
    files as delivered work forever. A commit another row is already credited with is somebody
    else's landing by the lane's own record, and the only commits left are the ones nothing
    claims — which is precisely the class this repair exists to surface.

    Keyed to the COMMIT'S OWN TIMESTAMP because that is what `_remember_landing` stores (`%ct`,
    the commit's fact, never `now`). A collision between two commits in the same second reads as
    bound and so falls to the residual — the loud direction, not the flattering one.
    """
    return frozenset(_bound_by(ledger))


def _bound_by(ledger: dict) -> dict:
    """The same instants as `_bound_instants`, each mapped to the id that HOLDS it.

    THE NAME WAS ALREADY IN HAND AND WAS BEING THROWN AWAY (measured 2026-09-18 on this ledger).
    `_bound_instants` reduced the ledger to a set of instants, which is all the credit half needs
    -- it only has to know that somebody else owns a commit, not who. But the disposition reader
    needs exactly the discarded half: a commit on this item's own paths, inside its own window,
    owned by ANOTHER ROW, is `LANDED_ELSEWHERE`, and the sibling's id is the whole evidence. The
    residual `not_done` was being printed over a fact one dict comprehension away.

    Keyed to the commit's own instant, exactly as `_bound_instants` is, and for the same reason.
    A collision between two rows credited with the same second resolves to whichever the ledger
    yields last; the ONLY use of the value is naming a sibling in prose, so a tie names one of two
    true holders rather than inventing a third.
    """
    return {float(row["last_landing_at"]): str(fid) for fid, row in ledger.items()
            if isinstance(row, dict) and row.get("last_landing_at")}


def _claim_paths(focus_id: str, row: dict) -> list[str]:
    """The paths this claim is about — ONE set, read by both directions of the tree check.

    The credit half asks whether a commit touched these; the strand half asks whether these hold
    uncommitted bytes. THE SAME LIST OR THE CHECK IS TWO CHECKS: a claim credited against one path
    set and alarmed against another can report both answers about itself, and the pair would
    disagree without either side being wrong.

    `named_paths` is `record_draw`'s stamp — the prose as it stood at THIS draw. `_item_text` is
    the reach-back for rows that predate that stamp, and it goes quiet when the item leaves both
    stores, which is why the callers below treat an empty list as "cannot answer" rather than as
    "nothing to see".

    IT PROPAGATES `GitUnavailable` FROM `_paths_named_in`, and every caller needs an answer for it.
    An empty list and a raise are now DIFFERENT FACTS — "the prose named nothing git tracks" against
    "git could not be asked" — and the whole of the 2026-09-18 repair is that the second stopped
    being published as the first. A caller that swallows this into `Exception` and then reports
    "names no tracked path" has put the conflation back one layer up.

    `named_paths` NEVER ASKS GIT: a row carrying the draw-time stamp is answered from the ledger,
    which is the ordinary path and stays both free and unraisable.
    """
    named = [str(p) for p in (row.get("named_paths") or ())]
    return named or _paths_named_in(_item_text(focus_id))


def _claim_subject_paths(focus_id: str, row: dict) -> list[str]:
    """The subset of `_claim_paths` this item asked to be CHANGED. The credit half's path set.

    WHY THE CREDIT HALF MAY NOT USE `_claim_paths` (measured 2026-09-22, and it is the first time
    this ledger failed towards DONE). `_claim_paths` is every path the prose names, whatever it
    names it for, and both credit readings matched on it — so a commit touching a path the item
    named only to READ, or named only inside a `DO NOT TOUCH` clause, retired the item. See
    `_path_roles` for the instance and the cost. The strand half is deliberately left on the full
    set: it asks whether uncommitted bytes sit on these paths, and bytes on a path the item was
    told not to touch is a thing a reader wants shouted, not filtered.

    THE ROLES ARE DERIVED AT READ TIME AND NOT STAMPED, which is a choice against a second field
    in the ledger that could drift from `named_paths`. The stamp stays the authority on WHICH
    paths (the prose as it stood at this draw); the text is asked only for what the prose asked
    FOR each of them, and the answer is intersected with the stamp. So the reach-back can only
    ever REMOVE paths here — the widening `_item_text` warns about (a later revision naming more)
    cannot reach this set, because a path the stamp does not hold is not in `paths` to begin with.

    A PATH THE STAMP HOLDS THAT TODAY'S PROSE NO LONGER MENTIONS KEEPS ITS SUBJECT ROLE, and so
    does every path when the item has left both stores and the reach-back is silent. That is the
    reading this function replaces, kept exactly where it cannot be improved on: with no prose to
    read there is no role to read, and inventing `mentioned` for an unreadable item would let a
    row be un-creditable for the sole reason that its text expired. The narrowing applies where
    the evidence for it exists and nowhere else.

    AND THAT PARAGRAPH WAS WRONG ABOUT A PATH THE PROSE DOES NOT NAME, corrected beside the claim
    (2026-09-30). The stamp is not only the item's prose: `claim_dispatched` stamps the DOORBELL,
    whose PATH CHECK and alarm lines name files the item never asked for. The row for
    `grade-ab6-pilots-once-runp2-exists` stamped eight paths from a prose that names ONE, and was
    graded `landed_unbound` on a W1_14 weather commit that touched `maturity_map.yaml`. So when
    the prose is readable and confirms any stamped path, the subject set is exactly the paths it
    asks to CHANGE; the stamp is kept whole only when the prose confirms none of them (it has
    left both stores, or was re-worded past recognition) -- there is no evidence to narrow on.
    """
    paths = _claim_paths(focus_id, row)
    if not paths:
        return []
    to_change, mentioned = _path_roles(_item_text(focus_id), known=set(paths))
    if not (to_change or mentioned):
        return paths
    return [p for p in paths if p in set(to_change)]


def _message_names(sha: str, focus_id: str) -> bool:
    """True when commit `sha`'s full message names `focus_id` as a whole id. False if git is silent.

    WHOLE ID, NOT SUBSTRING: `grade-the-ab6-bridge-leg` is a prefix of
    `grade-the-ab6-bridge-leg-once-runb6-exists`, and a commit naming the second binds only it.
    """
    if not sha or not focus_id:
        return False
    body = _git("log", "-1", "--format=%B", sha) or ""
    return re.search(r"(?<![\w-]){}(?![\w-])".format(re.escape(focus_id)), body) is not None


def _binds_item(focus_id: str, sha: str, when: float, bound_by) -> bool:
    """Whether a commit on this item's subject paths inside its window is THIS ITEM'S work.

    A PATH MATCH IS NOT THE WORK (director's direction, 2026-09-30,
    `the-lane-0-ledger-attributes-by-the-item-not-by-a-path`). A commit binds the item only by one
    of three facts: a `--landed` bind to this id, the id in its own message, or -- for a commit NO
    row is bound to -- a diff to a path the item asks to CHANGE, which `_window_hits`' pathspec
    already guarantees. A commit bound to ANOTHER row is that row's work unless its message names
    this id: `grade-the-ab6-bridge-leg` was graded `landed_elsewhere` under `51417dba4`, the commit
    that launched ab6 and wrote the prereg the grade was to append to; the grade itself was
    `504b42a37`. What does not bind is published as `path_touched_by <sha>`, a hint.

    AND THE THIRD FACT WAS A PATH MATCH, NOW WITHDRAWN (director, 2026-10-16,
    `the-draw-ledger-credits-by-the-items-work-not-by-path-overlap`). "A diff to a path the item
    asks to CHANGE" is still a path overlap: `retention-guard-nets-the-companys-own-bad-debt-belief`
    read `landed_unbound` on `81732ffe2`, a heating draw sharing one path of a long list, and a
    strike item was credited with `8a1a7a51a`, the prereg record, for `badd57e8e`'s work. An unowned
    commit now binds only by naming the id, which is what `--landed` and the `NEXT:` trailer write.
    """
    if isinstance(bound_by, dict):
        holder = bound_by.get(when)
    else:                       # a set of instants: owned or not, owner unknown
        holder = "" if when in bound_by else None
    if holder == focus_id:
        return True
    return _message_names(sha, focus_id)


def _window_hits(focus_id: str, row: dict, drawn: float, *,
                 until: float | None = None) -> tuple[list[str], list[tuple], list[tuple]]:
    """`(paths, hits, liveness_only)` — commits on this claim's own paths inside its own window.

    A HEARTBEAT IS NOT A LANDING, and until 2026-09-19 it was (measured on the live ledger, which
    is where this was found rather than reasoned about). The claim
    `the-orientation-brief-misreports-the-machine-it-describes` named six paths, and
    `credit_from_tree` bound it to `851dffdbb` -- an auto-process republish touching 52 files
    whose intersection with those six was exactly `site/data/tick_heartbeat.json`. The row's
    `last_landing_paths` is that one filename, which is how the route was identified: only the
    intersecting writer produces it. The item was marked done and its 379 lines of finished work
    were left in the tree, on the one subject that WAS this blindness.

    SAY WHAT THE RULE IS. A commit's intersection with the claim's named paths is INSUFFICIENT to
    credit a landing when that intersection is non-empty and every path in it is in the publisher's
    declared liveness surface (`_liveness_surface_or_raise`). Such commits come back in the third
    element instead of being dropped, because "twelve heartbeats touched your paths" is a better
    answer for the residual to give than "nothing did", and a reader told the second goes and looks.

    WHY THE DIRECTION MATTERS MORE THAN THE COUNT. A ledger wrong towards "done" is worse than one
    that is silent: a swept row gets redrawn and a credited row never does. Every liveness commit
    touches that file by construction and the publisher makes several an hour, so before this ANY
    claim naming it was one republish away from being closed by a timestamp.

    AN EMPTY PRINTED INTERSECTION IS NOT LIVENESS-ONLY, and this is the one clause that is keyed to
    a measurement rather than to the shape. Under a pathspec `git log` simplifies history, so a
    merge can come back with no filenames printed under it -- and an empty set is vacuously a
    subset of the surface, which would silently make every such commit uncreditable and open a new
    blindness in the other direction. Those are KEPT. The evidence for that being safe rather than
    lucky: across the last 14 days of the record, every `chore(liveness)` and every
    `Auto-process run complete` commit is single-parent, so a commit whose intersection git will
    not print is never one of the publisher's.

    ONE QUERY, TWO READINGS, and it is one mechanism because the discriminating clauses are shared:
    the paths the item's own prose named, and the window the claim was given plus the grace a gated
    landing costs. What the two readings differ on is only which commits they KEEP. `_landed_unbound`
    keeps the ones no row owns, which is creditable work. `_landed_by_sibling` keeps the ones another
    row owns, which is the explanation for why this row has nothing. Splitting the query would let
    the two answers drift apart on a window edge, and a pair of dispositions that disagree about the
    same second is worse than either one being absent.

    `hits` IS UNFILTERED BY OWNERSHIP ON PURPOSE. Each caller applies its own side of that test, so
    neither can be made to agree with the other by accident. The liveness test is NOT of that kind
    and is applied HERE, for the reason the paragraph above gives: ownership is a fact about which
    row may claim a commit, whereas carrying no work is a fact about the commit itself. A landing
    that is not a landing is not one for the sibling reading either, and putting it in one caller
    would be the drift this function was made single to prevent.

    AND AN EMPTY `hits` NOW MEANS ONE THING, WHICH IS THE 2026-09-18 REPAIR. The sentence that stood
    here said an empty list "means git said nothing, which both callers must read as 'cannot
    answer'" — it was right about the danger and wrong about who could act on it, and it is
    corrected beside the claim rather than rewritten over. Both callers read empty as `None`, which
    `_disposition` then reads as the residual, which `_nothing_answered` published in its ANSWERED
    voice: *asked git ... none, a genuine miss*. No caller can recover a distinction this function
    has already thrown away, so it is not thrown away: a git that could not run raises
    `GitUnavailable` (see `_git_or_raise`) and only a git that ANSWERED with no commits returns
    `(paths, [])`. The raise lands in the `except`s `_disposition` already had, and comes out as
    `could_not_ask`.

    AND SO DOES AN EMPTY `paths`, WHICH IS THE 2026-09-18 FOLLOW-ON. The early `return [], []` below
    was the SAME conflation one layer up: `_claim_paths` reached `git ls-files` through
    `_paths_named_in`, and a git that would not answer it emptied the path set exactly as an item
    naming nothing does. Both arrived here as no-paths, both left as `([], [])`, and the residual
    published the one reason it has for that state — *the item's prose names no tracked path* — for
    a question git was never able to be asked. `_tracked_files` now raises, so the early return
    below is reached only when git ANSWERED and the prose genuinely named nothing it tracks.

    AND `paths` IS THE SUBJECT SET, NOT EVERY PATH THE PROSE NAMED (2026-09-22). Both readings
    below say a commit is ABOUT this item, and a commit on a path the item asked only to read is
    not. `_claim_subject_paths` holds the split and `_path_roles` holds the instance that paid
    for it. It is applied HERE rather than in each caller for the reason the paragraph above
    gives about liveness: which paths an item is ABOUT is a fact about the item, so the two
    readings cannot be allowed to hold different answers to it. An empty subject set with a
    non-empty named set is a REAL state now — an item that only reads and forbids — and the
    residual has its own sentence for it rather than borrowing the no-paths one.

    EACH HIT CARRIES THE PATHS THAT ACTUALLY MATCHED, which is the fourth element of the tuple
    and the reason the evidence strings below stopped naming `paths[:3]`. A reader handed the
    item's first three paths cannot tell whether the commit touched any of them; handed the
    intersection, one `git show` settles it. It is already computed — `--name-only` under the
    pathspec prints exactly that — so this is a field that was being thrown away.

    `until` IS THE THIRD READING'S EDGE AND IT IS A PARAMETER RATHER THAN A FORK OF THIS FUNCTION
    (2026-09-24). Both readings above ask about a window that CLOSED, so the upper edge is derived
    from the draw. `landed_since_note` asks the same question on the way IN — between the instant
    this row was last accounted for and NOW — and that edge cannot be derived from `drawn` at all.
    Everything that DISCRIMINATES is shared and unchanged: the subject path set, the liveness
    split, the raise on a git that could not be asked. Copying the query to get a different edge is
    how the pre-draw and post-sweep readings would come to disagree about the same commit, which is
    the drift this function was deliberately made single to prevent.
    """
    paths = _claim_subject_paths(focus_id, row)
    if not paths:
        return [], [], []
    # ASKED BEFORE GIT, so an unreadable declaration costs nothing and cannot be mistaken for a
    # clean window: there is no point holding an answer that cannot be judged.
    surface = _liveness_surface_or_raise() | _seat_record_surface()
    window_ends = (drawn + CLAIM_STALE_SECONDS + _landing_grace_seconds()
                   if until is None else float(until))
    # `--name-only` UNDER THE SAME PATHSPEC IS THE INTERSECTION, FOR FREE. git filters the printed
    # filenames to the pathspec, so this one call answers both "which commits" and "which of the
    # claim's paths did each touch" -- no second query, and no chance of the two drifting.
    # ORIGIN, NOT `--all` (2026-09-30). `--all` credited a commit on ANY ref -- a local HEAD that
    # may yet be reset, a fork branch, a salvage ref -- and a local HEAD behind origin missed
    # nothing only by luck. A landing is a commit on the published trunk; the refusal below names
    # the one state where that cannot be asked, which the gate extract is always in.
    out = _git("log", PUBLISHED_REF, "--no-renames", "--name-only",
               "--format=%H%x1f%ct%x1f%s",
               "--since=@{:.0f}".format(drawn), "--until=@{:.0f}".format(window_ends),
               "--", *paths)
    if out is None:
        if _git("rev-parse", "--git-dir") is not None:
            _published_ref_or_raise()
        raise GitUnavailable("`git log {}` would not answer".format(PUBLISHED_REF))
    if not out:
        return paths, [], []
    # A HEADER LINE IS THE ONE THAT SPLITS IN THREE; filenames carry no \x1f, so the two cannot be
    # confused. A commit git printed no filenames for keeps an EMPTY touched set, which the test
    # below deliberately does not read as liveness-only (see the docstring).
    found: list[tuple[str, str, str, set[str]]] = []
    for line in out.splitlines():
        parts = line.split("\x1f")
        if len(parts) == 3:
            found.append((parts[0], parts[1], parts[2], set()))
        elif line and found:
            found[-1][3].add(line)
    hits, liveness_only = [], []
    for sha, stamp, subject, touched in found:
        try:
            when = float(stamp)
        except ValueError:
            continue
        if not (drawn <= when <= window_ends):
            continue
        (liveness_only if _is_liveness_only(touched, surface) else hits).append(
            (sha, when, subject, sorted(touched)))
    return paths, hits, liveness_only


def _landed_by_sibling(focus_id: str, row: dict, drawn: float, bound_by: dict) -> dict | None:
    """The sibling row that holds the commit this claim's window produced, or None.

    THE FIFTH READING, AND THE FIRST TIME `LANDED_ELSEWHERE` CAN BE REACHED WITHOUT BEING TOLD.
    Measured 2026-09-18: `the-commit-hook-chain-has-grown-five-fold-and-that-is-what-the-publisher-
    keeps-losing-to` was drawn at 20:40 naming `background/process_run_complete.py`; `bfbc2b4e9`
    touched exactly that path 57 minutes later, inside the window; and the row read `not_done` with
    an empty evidence string, because the commit is credited to `decouple-the-early-exit-floor-from-
    the-regime-constant-then-re-date-the-stale-hook-chain-measurement`. `_landed_unbound` is right to
    decline it -- that work is not unbound -- but declining is not the same as having nothing to say,
    and the lane had the sibling's name in the same dict it was testing membership against.

    IT IS THE WEAKER CLAIM OF THE TWO AND IS ASKED SECOND. "A commit on your paths in your window
    belongs to another row" says the SUBJECT was worked, not that THIS item's done-condition was
    met; `--landed-under` run by hand says a person joined the two and outranks it, which is why
    `_disposition` reads the stated fact first and this only when nothing was stated.

    WHY IT CANNOT QUIETLY SWALLOW A REAL MISS. A row reaches here only when no unbound commit
    exists on its paths in its window, so the loud reading has already been offered and refused.
    The sibling must be a DIFFERENT id -- self-credit is `--landed`'s job and would turn this into
    a way for a row to explain itself -- and the commit must still have touched a path the item's
    own prose named. What it replaces is an empty string, never a `not_done` that was carrying
    evidence, so the worst case of a wrong sibling is a named lead the reader can check in one
    `git show`, against a residual that sent them to `git status` with nothing.

    AND THAT DEFENCE WAS FALSE IN THE ONE CASE IT MATTERED, corrected here beside the claim
    rather than rewritten over it (measured 2026-09-22). "What it replaces is an empty string,
    never a `not_done` that was carrying evidence" is true of the FIELD and says nothing about
    the ROW: when the residual would have been a true miss, this reading does not replace an
    empty string — it replaces a live item with a retirement, and the work stops being drawn.
    `the-settlement-ceiling-can-move-now-that-its-curve-has-landed` was retired that way on
    `edc1b14df`, a commit whose own message says `NOT TOUCHED: simulation/net_new_acquisition.py`
    in capitals, because the item had also named `background/publish_freshness.py` — to read a
    constant out of. A wrong sibling is not a cheap lead when the lead is also a disposition.
    The fix is the path set, not this docstring: `_window_hits` now answers on the paths the item
    asked to be CHANGED (`_claim_subject_paths`), so a commit confined to what it asked to read
    or leave alone reaches neither reading.
    """
    paths, hits, _liveness = _window_hits(focus_id, row, drawn)
    # OWNED BY ANOTHER ROW IS NOT ENOUGH (2026-09-30): the commit must also BIND this item, which
    # for a commit another row holds means naming this id in its message. See `_binds_item`.
    owned = [(sha, when, subject, touched, bound_by[when])
             for sha, when, subject, touched in hits
             if bound_by.get(when) and bound_by[when] != focus_id
             and _binds_item(focus_id, sha, when, bound_by)]
    if not owned:
        return None
    sha, _when, subject, touched, holder = owned[0]
    more = " (+{} more)".format(len(owned) - 1) if len(owned) > 1 else ""
    return {"disposition": LANDED_ELSEWHERE,
            "evidence": "landed under {} -- {} {} touched {}{}".format(
                holder, sha[:9], subject.strip()[:80], _matched(touched, paths), more)}


def _landed_unbound(focus_id: str, row: dict, drawn: float, bound_at) -> dict | None:
    """Work that landed on this item's paths inside its window with nothing bound to it, or None.

    THE JOIN THE THREE-WAY READING DID NOT HAVE (director, 2026-09-16). Both of the non-residual
    dispositions require a human to have run `--landed-under` or `--premise-spent` by hand, and
    nobody does, so every swept row read `not_done` with an empty evidence string and the brief
    had to tell every reader to go and check `git status` themselves. That is the fail-silent
    shape: a dial that reports the flattering residual by construction. Git already holds the
    fact, and `_git` already ran `rev-list`/`merge-base`/`diff` twenty lines up.

    SAY WHAT IT IS. A commit counts when all FOUR hold: its committer instant falls inside the
    window below, it touched a path the item's own prose named, that intersection is not confined
    to the publisher's declared liveness surface, and no row of this ledger is credited with it.
    THE THIRD CLAUSE IS THE 2026-09-19 REPAIR and the count above moved with it rather than being
    left to read as three -- a clause list that undercounts itself is how a reader learns the
    docstring is not the code. `_window_hits` holds it, for the reason given there: a heartbeat is
    not a landing for the sibling reading either. The disposition is named `LANDED_UNBOUND` for
    exactly that
    reading and NOT `DELIVERED`: it says work landed on this subject and nothing bound it, which
    is what was measured. Calling it delivered would be inferring the item was finished from the
    fact that its files moved, and the reader can tell the difference only if the label does.

    IT RETURNS None RATHER THAN A GUESS in every case where the join cannot run — git silent, the
    item naming no path git tracks, a row whose prose has left both stores. The residual stays
    loud, which is the direction an unavailable check has to fail in (R15).

    THE WINDOW SAID `[drawn, drawn + CLAIM_STALE_SECONDS]` — "the window the item was actually
    given, not since then" — AND THAT WAS WRONG, corrected here beside the claim rather than
    rewritten over it. The sentence was right about what the claim was given and wrong about when
    its landing can arrive: the landing is a gated commit and the gate takes time, so the window
    the claim was given is not the window its evidence falls in. Measured on this ledger the day
    this was written, the one row the whole credit half exists for missed by 606 seconds. The
    upper edge is therefore the given window PLUS `_landing_grace_seconds()`, which is
    `surgical_land`'s own kill deadline and not a number chosen to make this case pass — see that
    function for why nothing later can be the invocation that held the claim.

    WIDENING AN EDGE IS THE FAIL-OPEN DIRECTION AND THE OTHER TWO CLAUSES ARE WHY IT IS SAFE HERE.
    A wider window on its own would credit this claim with whatever the busiest lane committed next.
    It cannot, because the commit must ALSO have touched a path this item's own prose named and
    ALSO be a commit `_bound_instants` shows no other row is credited with. The edge that moved is
    the one of the three that was measuring the wrong thing; the two that do the discriminating are
    untouched.
    """
    paths, hits, _liveness = _window_hits(focus_id, row, drawn)
    hits = [h for h in hits if h[1] not in bound_at and _binds_item(focus_id, h[0], h[1], bound_at)]
    if not hits:
        return None
    sha, when, subject, touched = hits[0]
    more = " (+{} more)".format(len(hits) - 1) if len(hits) > 1 else ""
    # `commit`/`at`/`paths` are ADDITIVE and exist for `tree_verdict`, which has to bind the thing
    # this function found rather than only describe it. The two keys every existing reader of a
    # disposition uses -- `disposition` and `evidence` -- are unchanged, so nothing downstream has
    # to learn a new shape to keep working.
    return {"disposition": LANDED_UNBOUND, "commit": sha, "at": when, "paths": list(paths),
            "evidence": "{} {} touched {}{}".format(
                sha[:9], subject.strip()[:80], _matched(touched, paths), more)}


def _touched_by_hint(hits: list[tuple]) -> str:
    """`path_touched_by <sha>, ...` for commits that touched an item's paths without binding it."""
    shown = ", ".join("path_touched_by {}".format(h[0][:9]) for h in hits[:3])
    return shown + (" (+{} more)".format(len(hits) - 3) if len(hits) > 3 else "")


def _matched(touched: list[str], paths: list[str]) -> str:
    """The paths a hit ACTUALLY touched, for an evidence string. Falls back to what was asked.

    BOTH EVIDENCE STRINGS NAMED `paths[:3]` UNTIL 2026-09-22 — the item's own first three paths,
    in sorted order, whatever the commit did. On the retirement that caused this repair the
    reader was told the commit `touched simulation/net_new_acquisition.py, ...`, which is the one
    path the commit's message says in capitals it did NOT touch. A sentence that names the
    question instead of the answer is worse than no sentence: it reads as the answer.

    AN EMPTY `touched` IS NOT A MISSING ANSWER AND MUST NOT BE PRINTED AS `` — under a pathspec
    `git log` simplifies history, so a merge can come back with no filenames printed under it,
    and `_window_hits` keeps those commits deliberately (see its docstring). For those the honest
    sentence is the one this replaced: git matched the commit against these paths and would not
    say which, so the reader is given the pathspec and told so.
    """
    shown = touched or paths
    more = " (+{} more)".format(len(shown) - 3) if len(shown) > 3 else ""
    named = ", ".join(shown[:3]) + more
    return named if touched else "{} (git printed no filenames for it)".format(named)


#: The FOUR things a window that closed with no landing of its own can mean.
#: `NOT_DONE` is the residual — it is what is left when no join holds, which is why it is named
#: here rather than left as the absence of the others.
#:
#: "AND CARRIES NO EVIDENCE BY CONSTRUCTION" WAS THE SENTENCE THAT STOOD HERE, and it is now
#: false, corrected beside the claim rather than rewritten over it. It was a description of the
#: code mistaken for a property of the thing: being the residual says nothing about whether a
#: reason exists, and in fact the residual is the ONE disposition every failed route arrives at,
#: so it is where "the tree said no" and "the tree was never asked" most need telling apart.
#: `_nothing_answered` names which of the two it is; nothing here carries an empty reason now,
#: and `tests/background/test_every_disposition_names_what_was_checked.py` asserts that over the
#: WHOLE partition rather than per branch, so a sixth value cannot be added without one.
#: `LANDED_ELSEWHERE` is `note_landing_under`'s; `PREMISE_SPENT` is `note_premise_spent`'s.
#:
#: THIS BLOCK SAID "AND THE ONLY THREE" AND THAT IS NOW FALSE, corrected beside the claim rather
#: than rewritten over it. The three were right about what the ROW can say and wrong about what
#: can be ASKED: both non-residual values are written by a hand-run command and nobody ran one,
#: so in eleven weeks the reading produced `not_done` and an empty string for every swept row
#: alive. `LANDED_UNBOUND` is the fourth and the first that asks git instead of waiting to be
#: told — see `_landed_unbound` for what it means and, more to the point, what it does not.
#:
#: AND "`LANDED_ELSEWHERE` IS `note_landing_under`'S" IS NOW HALF TRUE, corrected here for the same
#: reason. Since 2026-09-18 it has a second writer, `_landed_by_sibling`, which derives it from the
#: join `_bound_by` already computes; the hand-run command still outranks it. The count in the first
#: line is deliberately still FOUR — a fifth *reading* was added, not a fifth *value*, and inflating
#: the vocabulary because a new route reaches an old label is how a partition control stops covering
#: its partition.
#:
#: AND NOW THERE IS A FIFTH VALUE, which is a different thing from that fifth reading and is why the
#: count above moves. `PREMISE_NOT_YET_RIPE` is a CAUSE none of the four can express: a window that
#: closed before the item's own prose said its subject would exist. It is the MIRROR of
#: `PREMISE_SPENT` — spent says the premise had already been consumed, ripe-not-yet says it had not
#: arrived — and collapsing the two would say the opposite of what was measured. Measured on this
#: ledger 2026-09-18: `read-the-next12-twelve-alone-once-the-0358-run-settles` was written at 23:52
#: naming an ETA of 03:58, drawn at 00:07, and its whole 100-minute window plus the landing grace
#: closed at 02:47 — an hour and eleven minutes before the file it exists to read could exist. It
#: read `not_done` with an empty string, which sends a reader to `git status` for a window in which
#: no correct turn could have committed anything.
NOT_DONE = "not_done"
LANDED_ELSEWHERE = "landed_elsewhere"
PREMISE_SPENT = "premise_spent"
LANDED_UNBOUND = "landed_unbound"
PREMISE_NOT_YET_RIPE = "premise_not_yet_ripe"

#: THE SIXTH VALUE, and not a landing: a window whose work a live landing or an owned worktree
#: holds right now (director, 2026-10-16). Read as `not_done` it re-offered work a lander held;
#: read as landed it would retire work that may yet be refused by its gate. See `_mid_landing`.
MID_LANDING = "mid_landing"

#: The two answers `disposition_of` can give that are NOT one of the four, because they are not
#: windows that closed with nothing: the id delivered under its own name, or was never handed out.
#: Kept distinct from `NOT_DONE` on purpose -- collapsing "nobody did it" into "nobody was asked"
#: is the same conflation one rung up, and it is the one that would make the dial read healthy.
DELIVERED = "delivered"
NOT_DRAWN = "not_drawn"

#: The two things asking the TREE about a closed window can find, and they are the same defect seen
#: from its two sides: the lane cannot tell work that EXISTS from work that was merely DESCRIBED.
#: `CREDITED` is work that exists and nobody bound; `STRANDED` is a description nobody landed.
CREDITED = "credited"
STRANDED = "stranded"

#: The same question as `STRANDED` asked of the TREE'S OWN CLOCK instead of the item's prose, and
#: kept a separate value because it is a WEAKER claim and the difference is the whole of its worth.
#: `STRANDED` names bytes on paths this claim itself predicted; this names bytes that merely fell
#: inside its window. Collapsing the two would let a coincidence be read with a strand's authority,
#: and the reader's action differs: land those, but only LOOK at these.
STRAND_CANDIDATE = "strand_candidate"


def _drawn_before_stated_start(focus_id: str, row: dict, drawn: float) -> dict | None:
    """The stated instant this row's whole window closed before, or None. `PREMISE_NOT_YET_RIPE`.

    THE CAUSE THE OTHER FOUR CANNOT SAY, and it is the loudest thing on this lane's own ledger.
    An item that sends a tick to read a long-running run's artefact carries the instant that
    artefact begins to exist, written as prose. When the draw hands it out hours early, the turn
    can do nothing — the file is not there — and the window closes with no commit, no sibling and
    no spent premise. All four existing readings decline, correctly, and the row falls to the
    residual: `not_done`, empty string, and a brief telling its reader to go and check `git status`
    for a window in which no correct turn could have committed anything. That is the fail-SILENT
    direction wearing the residual's clothes, and it is the shape `_landed_unbound` was written to
    end one rung up.

    THE WHOLE WINDOW, INCLUDING THE LANDING GRACE, AND THAT IS THE CLAUSE THAT KEEPS IT HONEST.
    A row drawn five minutes before its subject appears had ninety-five usable minutes and missing
    is an ordinary miss; the stated instant explains nothing there and this must not say it does.
    So the test is `drawn + CLAIM_STALE_SECONDS + _landing_grace_seconds() <= until` — not one
    minute of the window, nor of the grace a gated landing costs, fell on the usable side. Using
    the grace here makes the condition STRICTER, which is the direction a reading that excuses a
    miss has to err in.

    IT IS ASKED LAST, AFTER ALL FOUR, and the order is the argument for why it is safe. A row
    reaches here only when nothing was stated by hand, no unbound commit exists on its paths, and
    no sibling owns one — every louder reading has been offered and has declined. What it replaces
    is therefore an empty string and never a populated one, so the worst case of a misparsed stamp
    is a named instant a reader can check against the item's own prose in one line, against a
    residual that named nothing.

    AND IT NEVER WITHHOLDS WORK, WHICH IS WHY IT READ A SPELLING THE DRAW COULD NOT — until
    2026-09-18, when the draw was given the same reading and this paragraph stopped being true.
    It is kept, corrected in place, because the caution was right and is what the wire had to
    answer: a stamp invented from a loose grammar costs `_embargoed` every invocation in the
    window, while this reading can only ever explain a window that has already closed. What made
    the spelling safe to hand to the draw was not confidence, it was two additions — an anchor that
    is a fixed instant in the past rather than `now`, and `_without_quoted_spans`, without which
    an item DESCRIBING the grammar embargoes itself. The asymmetry survives in the anchor: same
    regex, same resolver, and the draw's copy must earn a stricter reading than this one.

    THIS CALL STAYS `dated_only`. `embargoed_until` now resolves the back-referenced spelling too,
    against the item's own `written_at` — but a disposition explaining a closed window must anchor
    on the DRAW, and the two lines below are that anchor. Letting the shared reader do it here
    would silently swap in the other anchor and make a row's stamp depend on which store it came
    from rather than on its prose.
    """
    text = _item_text(focus_id) or ""
    if not text:
        return None
    until = embargoed_until({"prose": text}, dated_only=True)
    if until is None:
        until = _back_referenced_start(text, drawn)
    if until is None:
        return None
    window_ends = drawn + CLAIM_STALE_SECONDS + _landing_grace_seconds()
    if window_ends > until:
        return None
    return {"disposition": PREMISE_NOT_YET_RIPE,
            "evidence": "the item's own prose puts its subject at {} -- {:.1f}h after this "
                        "window closed, so no turn under this claim could read it".format(
                            datetime.datetime.fromtimestamp(until).strftime("%Y-%m-%d %H:%M"),
                            (until - window_ends) / 3600.0)}


#: A start instant named once and then REFERRED BACK TO, which is the third live spelling of the
#: same instruction and the one `_EMBARGO` cannot see. The seat writes `ETA near 03:58; do not draw
#: this before then` as readily as `DO NOT DRAW BEFORE 10:45 on 2026-09-18`, and the dated grammar
#: above was built from the two spellings that happened to be in front of it. A grammar that only
#: accepts the phrasings used on the day it was written is a guard with a silent off-switch — its
#: own docstring says so, and this is that off-switch found in the wild.
#:
#: THE GAP IS BOUNDED AND THE NEAREST ANTECEDENT WINS, because "then" means the last instant named
#: and not the largest one. `max()` is right for two dated stamps that disagree — an author
#: restating a deadline that moved — and wrong here, where several times in one sentence are one
#: referent and several distractors. The live instance proves it: *"The run exec'd 20:11:48, 13.0
#: min per arm-leg, ETA near 03:58; do not draw this before then"* — taking the largest would read
#: the run's own START as its embargo.
#:
#: IT IS TWO PATTERNS AND NOT ONE, and the first draft's single combined pattern is why. A regex
#: reading left to right anchors on the EARLIEST clock time that can reach the instruction and
#: consumes everything between, so `Ignore the 22:30 checkpoint. ETA near 03:58; do not draw this
#: before then` matched once, at 22:30, and the real antecedent was never offered as a candidate at
#: all. Scanning for the INSTRUCTION and then looking backward is the only order in which "the last
#: instant named before `then`" is a question that can be asked.
_BACKREF_INSTRUCTION = re.compile(
    r"do\s+not\s+(?:draw|start)\b[^\n]{0,24}?before\s+then\b", re.IGNORECASE)

#: `(?<![:\d])` AND `(?![:\d])` ARE WHAT KEEP A DURATION OUT. Without them `20:11:48` offers `11:48`
#: — a well-formed clock time inside a timestamp — which in that same sentence resolves eight hours
#: past the real stamp. Both edges are needed because only one of them rejects it: the leading guard
#: refuses `11:48` for the colon before it, the trailing guard refuses `20:11` for the colon after.
_CLOCK_TIME = re.compile(r"(?<![:\d])(?P<h>\d{1,2}):(?P<m>\d{2})(?![:\d])")

#: How far back of `then` its antecedent may be. A referent is in the same breath as the reference;
#: widening this would start reaching into the previous sentence for any number shaped like a time,
#: and the failure direction of a too-WIDE reach is a stated instant that was never stated.
_BACKREF_REACH = 60

#: AN INSTRUCTION INSIDE QUOTES IS BEING MENTIONED, NOT GIVEN — and without this the very item that
#: asked for the draw to read this spelling embargoes ITSELF. `embargoed_until` says the dated
#: grammar "cannot manufacture a false embargo from rhetoric about the past", and the reason is that
#: a quoted date is absolute and has been and gone. A quoted date-LESS clock has no such protection:
#: it re-resolves into the future against whatever anchor it meets, so a sentence ABOUT the grammar
#: is indistinguishable from the grammar itself. Measured on the live continuation store 2026-09-18
#: — two of 282 entries carry the spelling, and they are the discriminating pair: the burning one
#: (`... ETA near 03:58; do not draw this before then, the file will not exist`) has no quote mark
#: anywhere in its text, while the one quoting it wraps the phrase in `"` and means nothing by it.
#:
#: THE BLANKING PRESERVES OFFSETS because `_back_referenced_start` looks BACKWARD from the
#: instruction by character count; substituting spaces of equal length keeps that reach measuring
#: the same prose it would have measured. A quoted span that swallows the antecedent rather than the
#: instruction leaves no candidate and resolves to None, which is the fail-OPEN side.
#:
#: ONLY BALANCED, SINGLE-LINE SPANS MATCH. An unterminated quote pairs with nothing and blanks
#: nothing, so a stray `"` earlier in an item cannot silently disarm a real instruction later in it.
_QUOTED_SPAN = re.compile(r'"[^"\n]*"|`[^`\n]*`')


def _without_quoted_spans(text: str) -> str:
    """`text` with every quoted or backticked span replaced by spaces of the same length."""
    return _QUOTED_SPAN.sub(lambda m: " " * len(m.group(0)), text or "")


def _back_referenced_start(text: str, anchor: float) -> float | None:
    """A date-less stated start resolved against `anchor`, or None. NEVER RAISES.

    THE DATE IS NOT GUESSED, IT IS DERIVED FROM WHAT AN ETA IS: the first occurrence of that clock
    time at or after the instant the claim was handed out. An ETA written into an item is in that
    item's future by construction — an author does not tell a tick to wait for a moment that has
    been and gone — so "the next 03:58 from here" is the only reading consistent with the sentence,
    and it is bounded by one day without needing a horizon constant to say so.

    THE ANCHOR MUST BE A FIXED INSTANT IN THE PAST, AND `now` IS NOT ONE. The disposition passes
    the draw; `embargoed_until` passes when the prose was WRITTEN. Both are fixed, so the same text
    resolves to the same instant every time it is read. Anchoring on `now` — which is what the
    instruction that asked for this wiring proposed — cannot work in the draw at all: the rule is
    "the first occurrence at or after the anchor", so at 04:30 a stamp of 03:58 re-resolves to
    03:58 TOMORROW, the item is withheld again, and it is withheld again at every draw for ever.
    That is not a missed stamp costing one invocation; it is the silent, permanent withholding of
    work this function's own caller calls the worse failure. Measured before writing the wire.

    THE NEAREST ANTECEDENT WINS WITHIN ONE `then`, AND THE LATEST WINS ACROSS SEVERAL. They are
    different questions and the two rules are not in tension: "then" refers to the last instant
    named before it, so inside one reach the nearest is the only candidate that means anything;
    while two separate instructions that disagree are an author restating a deadline that moved,
    which is exactly the case `embargoed_until` takes `max()` for, and taking the earlier would
    read a stamp that was superseded.
    """
    try:
        stamps = []
        text = _without_quoted_spans(text)
        for instruction in _BACKREF_INSTRUCTION.finditer(text):
            start = max(0, instruction.start() - _BACKREF_REACH)
            candidates = _CLOCK_TIME.findall(text[start:instruction.start()])
            if not candidates:
                continue
            hour, minute = int(candidates[-1][0]), int(candidates[-1][1])
            if not (0 <= hour <= 23 and 0 <= minute <= 59):
                continue
            base = datetime.datetime.fromtimestamp(anchor)
            stated = base.replace(hour=hour, minute=minute, second=0, microsecond=0)
            if stated.timestamp() < anchor:
                stated += datetime.timedelta(days=1)
            stamps.append(stated.timestamp())
        return max(stamps) if stamps else None
    except Exception:
        return None


def _dirty_with_mtimes(paths: list[str] | None) -> list[tuple[str, float]]:
    """`(path, mtime)` for every uncommitted entry on the SHARED tree. NO time filter, on purpose.

    ONE SCAN, TWO DISCRIMINATORS, and they are split here because the two callers below disagree
    about which instants are interesting and must NOT be allowed to disagree about what counts as a
    dirty path. A rename prints its new side, a deletion has no bytes, an untracked file counts:
    those are facts about `git status`, not about either question, and a second copy of this loop
    would be a second chance to get one of them wrong on only one of the two readings.

    `paths=None` MEANS THE WHOLE TREE, and it is a different question rather than a wider one --
    see `_window_attributable_paths`. `paths=[]` would be `git status --` with no pathspec, which
    git reads as the whole tree too, so the empty case is refused at the caller instead of being
    silently promoted here.

    ASKED OF THE SHARED TREE, never of `PROJECT_DIR`, for the reason `_git`'s own docstring gives.

    EMPTY IS NOT A FINDING AND NO CALLER MAY READ IT AS ONE: `[]` comes back both from a clean tree
    and from a git that would not answer, and nothing here can tell them apart. Every caller turns
    only a NON-empty list into a verdict.
    """
    try:
        root = seat_continuation.shared_tree_dir()
    except Exception:
        return []
    args = ["status", "--porcelain", "--untracked-files=all"]
    if paths is not None:
        args += ["--", *paths]
    out = _git(*args, cwd=root)
    if not out:
        return []
    found = []
    for line in out.splitlines():
        rel = line[3:].strip()
        # A rename prints `old -> new`; the bytes on disk are the NEW side, and asking the old
        # side's mtime would stat a path that is gone and drop the row silently.
        if " -> " in rel:
            rel = rel.split(" -> ", 1)[1].strip()
        rel = rel.strip('"')
        if not rel:
            continue
        try:
            found.append((rel, float((root / rel).stat().st_mtime)))
        except OSError:
            continue        # a deletion has no bytes to strand; nothing to say about it
    return found


def _stranded_paths(paths: list[str], window_closed: float,
                    now: float | None = None) -> list[tuple[str, float]]:
    """`(path, mtime)` for claim paths holding uncommitted bytes OLDER than the closed window.

    THE HALF THAT ASKS THE TREE INSTEAD OF THE AUTHOR (the 2026-09-17 BLOCKING finding, whose own
    remedy section asks for exactly this and names a one-leg check as the cheap shape). Two
    consecutive nights, the same nine paths were left as working-tree bytes on the shared disk --
    night one a lane that never ran the landing step, night two a lane that ran it and died inside
    it. A rule aimed at "remember to land" only addresses the first. Asking whether uncommitted
    bytes exist on a claim's own paths addresses both, because it is a question about the tree.

    MTIME IS THE DISCRIMINATOR AND IT IS THE ONLY THING STANDING BETWEEN THIS AND A FALSE ALARM
    EVERY SINGLE SWEEP. Several lanes edit this tree continuously, so "these paths are dirty" is
    true almost always and means nothing. What is NOT ordinary is bytes that have sat unchanged
    since before the window closed: a live lane's repair is being written NOW and its mtime is
    recent, while a dead invocation's leavings stop moving at the instant it died. The comparison
    is therefore `mtime <= window_closed` -- strictly the older side -- and a file touched since
    counts as somebody's live work and is passed over. That direction is deliberate: a missed
    strand costs one more sweep, and alarming on another lane's in-flight repair is how a control
    of this kind gets ignored.

    ASKED OF THE SHARED TREE, never of `PROJECT_DIR`, for the reason `_git`'s own docstring gives.

    EMPTY IS NOT A FINDING HERE AND THE CALLER MUST NOT READ IT AS ONE. `[]` is returned both when
    the tree is clean on these paths and when git would not answer at all, and `tree_verdict`
    handles that by only ever turning a NON-empty list into a verdict -- nothing here ever produces
    a clean bill of health, which is the one reading this could not support.
    """
    if not paths:
        return []
    stamp = time.time() if now is None else float(now)
    return sorted((pair for pair in _dirty_with_mtimes(paths)
                   if pair[1] <= window_closed <= stamp), key=lambda pair: pair[1])


def _window_attributable_paths(drawn: float, window_closed: float,
                               now: float | None = None) -> list[tuple[str, float]]:
    """`(path, mtime)` for uncommitted bytes ANYWHERE in the tree, WRITTEN INSIDE `[drawn, close]`.

    THE SECOND QUESTION, AND IT IS ASKED OF THE TREE BECAUSE THE CLAIM'S PATH LIST IS A PREDICTION.
    `_claim_paths` returns `named_paths` -- the paths a draw stamped from the ITEM'S PROSE, before
    any work was done. Measured on this lane's own ledger, 2026-09-19: the row
    `the-svt-household-has-no-route-back-to-a-fixed-term` was drawn 2026-09-18 19:04:59 naming
    three DOCUMENTS, its window closed 20:44:59, and the work of that turn was sitting at
    `simulation/renewals.py` with an mtime of 19:30:21 -- inside the window, and in none of the
    three names. `_stranded_paths` asked git about the three documents and git answered correctly.
    The strand half was blind to four paths out of four, and "it is built and it is sitting there"
    was structurally unsayable.

    (The item that directed this put that window at 21:00-22:40 and is wrong by about two hours;
    the ledger instants above are the measured ones. The RELATION it rests on -- the mtime falling
    strictly inside the window, and outside every named path -- is what held, and is what this
    function keys on. Corrected here beside the claim rather than over it.)

    THE LOWER BOUND IS THE WHOLE DIFFERENCE FROM `_stranded_paths` AND IT IS WHAT MAKES THIS
    PUBLISHABLE. Dropping the pathspec buys reach at the cost of every other lane's ordinary work,
    so the time band has to do all the discriminating that the names were doing. Measured on the
    live tree over that same window, 2026-09-19: 537 dirty entries, 347 of them satisfy
    `_stranded_paths`' own `mtime <= window_closed` when it is asked of the whole tree, and **4**
    satisfy `drawn <= mtime <= window_closed`. 347 is a wall of noise that would be ignored inside
    a week; 4 is a list a reader can check.

    IT IS A COINCIDENCE UNTIL SOMEBODY LOOKS, and the caller's prose must say so. Bytes written
    during this claim's window by ANOTHER lane satisfy this exactly as well as the claim's own do
    -- nothing here can tell them apart, and this returns candidates, never strands.

    `min(window_closed, stamp)` SO AN OPEN WINDOW CANNOT CLAIM BYTES FROM ITS OWN FUTURE, which is
    the same direction `_stranded_paths` guards with `<= stamp`. `disposition_of` can be asked
    about a row whose window is still running, and a future upper edge there would read every live
    edit in the tree as attributable.
    """
    stamp = time.time() if now is None else float(now)
    upper = min(float(window_closed), stamp)
    return sorted((pair for pair in _dirty_with_mtimes(None)
                   if drawn <= pair[1] <= upper), key=lambda pair: pair[1])


def _attributed_by_time(found: list[tuple[str, float]], drawn: float, window_closed: float) -> str:
    """The one sentence `_window_attributable_paths`' answer is allowed to be published in.

    ONE WRITER, TWO READERS (`tree_verdict`'s alarm and the residual the orientation brief prints),
    because the caveat is the load-bearing half and a second copy of it is a second chance to drop
    it. A reader who takes the list below for a proof will go and land another lane's bytes under
    this claim's name, which is worse than the silence this replaces.

    THE COUNT IS THE STRENGTH OF THE ATTRIBUTION AND THE SENTENCE SAYS SO, measured on the live
    ledger the hour this landed: the settled 2026-09-18 SVT window yields 4 candidates, and two
    just-closed windows on the same tree yield 28 and 57, because three lanes were writing through
    them. Four is a list to open; fifty-seven is a statement that the window was too busy for a
    clock to single anything out. There is no threshold here and no published source for one --
    the reader is given the number and what it means, which is the honest shape when the
    discriminating power is a continuum rather than a test.

    AND THE TRUNCATION IS DECLARED. Printing five of fifty-seven without saying so reads as a
    complete list, and the reader acts on five paths believing they are all of them.
    """
    when = lambda t: datetime.datetime.fromtimestamp(t).strftime("%H:%M")   # noqa: E731
    shown = found[:5]
    return ("{} path(s) elsewhere in the tree hold uncommitted bytes written INSIDE this window "
            "({}-{}) -- ATTRIBUTED BY TIME AND NOT BY NAME: this claim's own named paths are "
            "clean, and nothing here says these bytes are its work rather than another lane's. "
            "The longer this list, the busier the window and the weaker the attribution. "
            "LOOK before redoing anything -- oldest {} of {}: {}".format(
                len(found), when(drawn), when(window_closed), len(shown), len(found),
                ", ".join("{}@{}".format(rel, when(mtime)) for rel, mtime in shown)))


#: The two roots a finished turn's artefacts land under, and the only two this leg reads. Narrow
#: on purpose: the question is "did this claim file something", and every other root in the tree
#: answers it with another lane's noise. `tools/` is here because a turn's deliverable is as often
#: a module as a document, and both carry the same field.
_ARTEFACT_ROOTS = ("docs/staging", "tools")

#: How far into a dirty artefact the `Claim id` field is looked for, in characters. A filed finding
#: writes it in the first six lines and a `tools/` module in its docstring, so this is generous;
#: what it buys is a BOUNDED sweep when several hundred entries are dirty under those two roots
#: (320 on the shared tree the hour this landed). Characters rather than lines because the field
#: WRAPS -- the id routinely sits on the line after its own marker.
#:
#: TRUNCATION FAILS TOWARDS SILENCE, which is the safe direction and the reason a cap is allowed
#: here at all: a field past this point is missed, the row falls through to the weaker
#: time-attributed reading below, and the reader is told less rather than told something false.
_ARTEFACT_HEADER_CHARS = 8192


def _names_claim_in_field(text: str, focus_id: str) -> bool:
    """Is `focus_id` the VALUE of a `Claim id` field in `text`, rather than merely mentioned in it?

    THE WHOLE WORTH OF THIS LEG IS THE DIFFERENCE BETWEEN THOSE TWO, and a bare substring scan
    collapses them into the flattering one. Measured on the shared tree 2026-09-19, on the very id
    this repair was directed under:
    `docs/staging/WORKER_FINDING_REPEATING_ALARM_DELIVERY_LANE_STRANDED_2026-09-18.md` names
    `reconcile-the-fork-and-take-the-repair-that-is-already-on-the-branch` four times -- in its
    title, inside a quoted alarm body, and in a signature line -- and it is an ALARM ABOUT that
    claim, written by `background/alarm_repetition.py` because the claim delivered NOTHING. A
    substring reader would have published it as evidence the work had moved, which is the exact
    opposite of what the document says. The field form cannot be written by accident: it is what a
    turn puts at the top of the finding it filed.

    THE FIELD WRAPS, so the text is flattened before it is matched. `**Filed:** 2026-09-18 ·
    **Claim id:**` ending a line with its id alone on the next is the commonest shape in
    `docs/staging/` today, and a line-by-line reader is blind to every one of them.

    THE TRAILING BOUNDARY IS NOT DECORATION. Ids here share prefixes by construction -- the
    spelling classes `_dispatch_spelling` exists for are literally ids truncated at different
    points -- so `...-the-branch` must not match a field holding `...-the-branch-again`. Without
    it this leg would credit one claim with another's artefact, silently, and only ever in the
    direction of claiming MORE than happened.
    """
    if not focus_id:
        return False
    flat = " ".join(text.split())
    pattern = r"Claim id[*:\s]*`?" + re.escape(focus_id) + r"(?![\w-])"
    return re.search(pattern, flat, re.IGNORECASE) is not None


def _artefacts_naming_claim(focus_id: str) -> list[tuple[str, float]]:
    """`(path, mtime)` for dirty artefacts under `_ARTEFACT_ROOTS` whose `Claim id` field is this.

    THE DISCRIMINATOR THE ARTEFACTS ALREADY CARRIED AND NOTHING READ (director, 2026-09-19). Every
    other reading of a closed window here joins on a PATH or on a CLOCK, and both are inferences:
    `_claim_paths` returns the paths the item's own prose predicted before the work was done, and
    `_window_attributable_paths` returns whatever anybody wrote during the same hours. The id
    written inside the document is neither -- it is the turn saying, in the artefact, which claim
    it was working. Exact, and free, and eleven weeks of swept rows went out with *attributed by
    time and not by name* while it sat in the header.

    NO TIME CLAUSE, AND THAT IS THE POINT RATHER THAN AN OVERSIGHT. `_stranded_paths` needs
    `mtime <= window_closed` because "these paths are dirty" is true of this tree almost always and
    the clock is the only thing standing between it and a false alarm every sweep. Here the name
    does that work: a file whose field names THIS claim is this claim's, whenever it was written.
    Adding an mtime filter would throw away the one property that makes this stronger than the
    reading it sits above.

    IT READS ONLY A BOUNDED PREFIX of each file, and only files `git status` already called dirty.
    Deletions drop out in `_dirty_with_mtimes` (nothing to stat) and unreadable bytes drop out
    here; both leave the row to the weaker reading below, never to a louder one.

    EMPTY IS NOT A FINDING, for the reason `_dirty_with_mtimes`' own docstring gives: `[]` comes
    back from a clean tree and from a git that would not answer alike. The single caller turns only
    a NON-empty list into a verdict.
    """
    if not focus_id:
        return []
    try:
        root = seat_continuation.shared_tree_dir()
    except Exception:
        return []
    found = []
    for rel, mtime in _dirty_with_mtimes(list(_ARTEFACT_ROOTS)):
        try:
            with open(root / rel, encoding="utf-8", errors="ignore") as handle:
                head = handle.read(_ARTEFACT_HEADER_CHARS)
        except OSError:
            continue
        if _names_claim_in_field(head, focus_id):
            found.append((rel, float(mtime)))
    return sorted(found, key=lambda pair: pair[1])


def _attributed_by_name(found: list[tuple[str, float]], focus_id: str) -> str:
    """The one sentence `_artefacts_naming_claim`'s answer is published in.

    IT HAS TO READ AS THE OPPOSITE OF `_attributed_by_time`, because a reader who has spent weeks
    being told *ATTRIBUTED BY TIME AND NOT BY NAME -- LOOK before redoing anything* will skim this
    one the same way and do nothing. The instruction here is different: the artefact says whose
    work it is, so these are bytes to LAND, not candidates to check.

    THE COUNT IS NOT A STRENGTH SIGNAL HERE, and the sentence must not borrow the shape that says
    it is. In the time-attributed reading a longer list means a busier window and a weaker claim;
    here every entry names this id in its own header, so ten hits are ten pieces of this claim's
    work rather than ten guesses. The truncation is still declared for the same reason it is there.
    """
    when = lambda t: datetime.datetime.fromtimestamp(t).strftime("%H:%M")   # noqa: E731
    shown = found[:5]
    return ("{} dirty artefact(s) carry `Claim id: {}` in their own header -- ATTRIBUTED BY NAME: "
            "this is the turn saying which claim it was working, not a path or a clock guessing. "
            "The work MOVED and was never committed. Land these, then bind them -- showing {} of "
            "{}: {}".format(len(found), focus_id, len(shown), len(found),
                            ", ".join("{}@{}".format(rel, when(mtime)) for rel, mtime in shown)))


def tree_verdict(focus_id: str, *, now: float | None = None,
                 path: Path | None = None) -> dict | None:
    """What the TREE says became of `focus_id`'s last window, in both directions. `None` if silent.

    ONE CHECK, NOT TWO, and the item that directed this was explicit that it is one mechanism.
    Both halves read the same claim, the same `_claim_paths` set and the same window; they differ
    only in which question they put to git.

    "THE SAME `_claim_paths` SET AND THE SAME WINDOW" IS NOW FALSE OF ONE OF THE READINGS, and it
    is corrected here beside the claim rather than rewritten over it. `_artefacts_naming_claim`
    (2026-09-19) joins on neither: it asks which dirty artefact carries this claim's id in its own
    `Claim id` field. That is what makes it worth having -- a path set is the item's prediction and
    a window is a clock, and both had been publishing *attributed by time and not by name* over a
    name the artefacts were already carrying. It is still one mechanism and still one function,
    because what it answers is the same question in the same vocabulary: did the work EXIST.

    A claim whose paths carry an unbound commit inside its
    window must be CREDITED. A claim whose paths hold uncommitted bytes older than that window must
    be alarmed as STRANDED. Both are the lane failing to tell work that EXISTS from work that was
    merely DESCRIBED, and splitting them into two registers would have been two mechanisms for one
    defect -- which is the shape this repository has paid for repeatedly and the finding refused.

    ORDER IS NOT ARBITRARY: the credit is asked FIRST because a landed claim whose leftovers are
    still dirty is delivered, not stranded, and alarming on it would page a seat about work that
    is already in a ref. The two verdicts are therefore mutually exclusive by construction rather
    than by a flag somebody has to remember to set.

    IT RETURNS None FOR "THE TREE DID NOT SAY", which is a THIRD answer and not a clean bill: an
    id never drawn, an item naming no tracked path, a git that would not answer, a window still
    open. Callers must not read `None` as "nothing landed and nothing is stranded" -- neither
    question was answered -- and `sweep_stale` below treats it as exactly that: it does nothing,
    and the ordinary swept-claim alarm still fires.
    """
    stamp = time.time() if now is None else float(now)
    store = path or CLAIMS_FILE
    try:
        ledger = claims_mod._load(_ledger_path(store))
    except Exception:
        return None
    row = ledger.get(focus_id) if isinstance(ledger, dict) else None
    if not isinstance(row, dict):
        return None
    drawn = float(row.get("last_drawn_at") or 0.0)
    if drawn <= 0.0 or stamp - drawn < CLAIM_STALE_SECONDS:
        return None             # the window is still open; there is nothing yet to dispose of
    if float(row.get("last_landing_at") or 0.0) >= drawn:
        return None             # already credited under its own name -- nothing for git to add
    # `_claim_paths` CAN NOW RAISE, and the docstring above has always promised `None` covers "a
    # git that would not answer" -- before this the promise was kept by accident, because the
    # unavailable case arrived as an empty list. It is kept on purpose here. `None` is right for
    # THIS reader in a way it is not for the residual: `tree_verdict` has no voice of its own, it
    # returns a verdict or nothing, and `sweep_stale` already treats `None` as "neither question
    # was answered" and leaves the ordinary swept-claim alarm to fire. The residual is where the
    # distinction has to be SPOKEN, and that is where the raise is caught and named.
    try:
        paths = _claim_paths(focus_id, row)
    except GitUnavailable:
        return None
    if not paths:
        return None
    try:
        landed = _landed_unbound(focus_id, row, drawn, _bound_instants(ledger))
    except Exception:
        landed = None
    if landed and landed.get("commit"):
        return {"verdict": CREDITED, "commit": str(landed["commit"]), "at": float(landed["at"]),
                "paths": paths, "drawn_at": drawn, "evidence": landed.get("evidence", "")}
    closed = drawn + CLAIM_STALE_SECONDS
    # "LAND THESE" IS SAID ONLY OF A PATH THE ITEM ASKS TO CHANGE (2026-09-30). The grade item's
    # stamp held two paths another item wrote at 09:55 and never landed; the prose asked for
    # neither, and the strand alarm told the grade's reader to commit them under its name. Bytes
    # on the rest of the named set are still said -- as a hint, in the LOOK voice, below.
    try:
        subject = set(_claim_subject_paths(focus_id, row))
    except GitUnavailable:
        return None
    dirty_named = _stranded_paths(paths, closed, now=stamp)
    stranded = [pair for pair in dirty_named if pair[0] in subject]
    touched_only = [pair for pair in dirty_named if pair[0] not in subject]
    if stranded:
        oldest_rel, oldest_mtime = stranded[0]
        return {"verdict": STRANDED, "paths": [rel for rel, _ in stranded], "drawn_at": drawn,
                "oldest_age_hours": round((stamp - oldest_mtime) / 3600.0, 1),
                "evidence": "{} path(s) hold uncommitted bytes on the shared tree, unchanged "
                            "since before the window closed -- oldest {} at {:.1f}h: {}".format(
                                len(stranded), oldest_rel, (stamp - oldest_mtime) / 3600.0,
                                ", ".join(rel for rel, _ in stranded[:5]))}
    # THEN THE NAME, BEFORE THE CLOCK. `_stranded_paths` has just answered the by-prose question
    # and found nothing, and the only two readings left are "an artefact says this claim did it"
    # and "something moved in the same hours". The first is a fact the turn wrote down and the
    # second is a coincidence until somebody looks, so asking them in the other order would let the
    # weaker one answer first and the stronger one never be reached. It takes the SAME verdict --
    # STRANDED is already "no commit, and the bytes are sitting there", and the attribution route
    # is not a different thing that became of the window. A sixth value for a second route to an
    # existing label is how a partition control stops covering its partition.
    #
    # LIMIT, STATED RATHER THAN HIDDEN: a row whose prose named no tracked path returns `None`
    # above and never reaches this, so the claims most likely to need a by-name answer are still
    # the ones that cannot get one. That is a second change to the early returns, not a second leg,
    # and it is filed rather than smuggled in here.
    by_name = _artefacts_naming_claim(focus_id)
    if by_name:
        return {"verdict": STRANDED, "paths": [rel for rel, _ in by_name], "drawn_at": drawn,
                "named_paths": paths,
                "oldest_age_hours": round((stamp - by_name[0][1]) / 3600.0, 1),
                "evidence": _attributed_by_name(by_name, focus_id)}
    if touched_only:
        return {"verdict": STRAND_CANDIDATE, "paths": [rel for rel, _ in touched_only],
                "drawn_at": drawn, "named_paths": paths,
                "oldest_age_hours": round((stamp - touched_only[0][1]) / 3600.0, 1),
                "evidence": "{} path(s) this row's stamp names hold uncommitted bytes, but its "
                            "prose does not ask to CHANGE them -- path_touched, a hint and not "
                            "this item's work: {}".format(
                                len(touched_only), ", ".join(r for r, _ in touched_only[:5]))}
    # AND ONLY THEN THE SECOND QUESTION. The order is what keeps the strong claim strong: a row
    # whose OWN named paths are dirty is a strand and is said so, and the weaker time-attributed
    # reading is never reached for it. What this adds is the case the named set cannot express --
    # a prose prediction that was wrong about where the work would go -- and by construction it
    # can only ever replace the SILENCE below, never a louder verdict. See
    # `_window_attributable_paths` for the measured case it was built from.
    candidates = _window_attributable_paths(drawn, closed, now=stamp)
    if candidates:
        return {"verdict": STRAND_CANDIDATE, "paths": [rel for rel, _ in candidates],
                "drawn_at": drawn, "named_paths": paths,
                "oldest_age_hours": round((stamp - candidates[0][1]) / 3600.0, 1),
                "evidence": _attributed_by_time(candidates, drawn, closed)}
    return None


def credit_from_tree(focus_id: str, *, now: float | None = None,
                     path: Path | None = None) -> dict | None:
    """Bind the landing the tree found to `focus_id`. The verdict acted on, or `None`.

    THIS IS THE STEP THAT MAKES THE READING A MECHANISM. `_landed_unbound` has been able to NAME a
    landed-but-unbound commit since 2026-09-16 and could do nothing about it: the row kept
    `last_landing_at: null`, so every later reader -- `drawn_without_landing`, the orientation
    brief, `seat_executor`'s did-the-turn-move-anything verdict -- still read the claim as having
    delivered nothing, and each of them re-derived the same miss. A disposition label that no store
    carries is a reading, and the item asked for a sweep that CREDITS.

    IT WRITES THE COMMIT'S OWN INSTANT, through `_remember_landing`, exactly as `--landed` does.
    One writer, one meaning: a row credited here is indistinguishable from a row bound by hand
    because there is no difference worth encoding -- git said the same thing both times. And the
    instant is the COMMIT's, never `now`, so the credit cannot make a stale window look fresh.

    THE PATHS BOUND ARE THE COMMIT'S OWN, INTERSECTED with what the claim named. Binding everything
    the commit touched would credit this claim with whatever else rode along in it; binding
    everything the claim named would credit paths no commit moved. The intersection is the only one
    of the three that is a measured fact about both.

    AND AN EMPTY INTERSECTION WRITES NOTHING. It cannot happen while git is answering -- the commit
    was FOUND by `git log -- <named paths>`, so at least one is in it by construction -- which
    means an empty one says `_commit_facts` went silent, not that the overlap is genuinely zero.
    There is no honest fallback: binding the named paths would assert a movement nothing measured,
    so the row keeps its unnamed miss and the next sweep asks again. The verdict is still returned
    with `bound: []` so the caller can SAY that rather than print a credit that did not happen.
    """
    verdict = tree_verdict(focus_id, now=now, path=path)
    if not verdict or verdict.get("verdict") != CREDITED:
        return verdict
    try:
        _, touched = _commit_facts(str(verdict["commit"]))
    except Exception:
        touched = []
    bound = sorted(set(touched) & set(verdict.get("paths") or ()))
    if not bound:
        return {**verdict, "bound": []}
    _remember_landing(focus_id, float(verdict["at"]), bound, path or CLAIMS_FILE)
    return {**verdict, "bound": bound}


def disposition_of(focus_id: str, *, path: Path | None = None) -> dict:
    """WHICH of the three `focus_id`'s most recent window was. The row-level reader.

    `drawn_without_landing` answers "which windows closed with nothing", and by construction it
    never sees a row settled by `--landed-under`: the credit writes a landing instant and the
    row leaves the list. So that reading can only ever name TWO of the three, and asking it to
    name the third would be a branch that cannot be taken -- the R15 shape this project has
    walked into repeatedly. This is where all three are reachable, because it is asked ABOUT A
    ROW rather than about a list: give it an id and it says what became of the last thing handed
    out under that name, including the credited case.

    ONE DEFINITION OF THE THREE, and `drawn_without_landing` consumes this rather than repeating
    it. A second place deciding what a null means is how the two would drift, and drift between
    two readings of one store is the defect one rung up from the one being fixed.

    `{"disposition": ..., "evidence": ...}`; an id the ledger has never heard of gets `NOT_DRAWN`,
    which is not one of the three because it is not a window at all.
    """
    try:
        ledger = claims_mod._load(_ledger_path(path or CLAIMS_FILE))
    except Exception:
        ledger = {}
    row = ledger.get(focus_id) if isinstance(ledger, dict) else None
    if not isinstance(row, dict):
        # THE TWO NON-WINDOW ANSWERS CARRY REASONS TOO, and they did not until 2026-09-18. The
        # partition this control is keyed to is EVERY disposition this function can return, not
        # just the five that describe a closed window: a caller holding `not_drawn` with an empty
        # string cannot tell "this id was never handed out" from "the ledger would not open",
        # and the `except` five lines up makes both of those reachable through the same return.
        return {"disposition": NOT_DRAWN,
                "evidence": "no row under this id in the draw ledger ({}) -- it was never handed "
                            "out, or the store did not open".format(
                                _ledger_path(path or CLAIMS_FILE).name)}
    drawn = float(row.get("last_drawn_at") or 0.0)
    if float(row.get("last_landing_at") or 0.0) >= drawn and not row.get("landed_under"):
        landed = [str(p) for p in (row.get("last_landing_paths") or [])]
        # A DELIVERED ROW WITH NO PATHS IS NOT A ROW WITH NOTHING TO SAY. `--landed` binds the
        # paths git gives it and can legitimately bind none (a commit whose every path another
        # row already holds), and that case published the identical empty string as `not_done`.
        return {"disposition": DELIVERED,
                "evidence": ", ".join(landed[:4]) if landed else
                            "landed at {} with no paths bound to the claim".format(
                                datetime.datetime.fromtimestamp(
                                    float(row.get("last_landing_at") or 0.0)
                                ).strftime("%Y-%m-%d %H:%M"))}
    # THE WHOLE LEDGER, not just this row, because `_bound_instants` is what separates "landed and
    # nobody bound it" from "another lane's landing on a file we happen to share". Reading one row
    # here and the whole store in `drawn_without_landing` would be two definitions again.
    return _disposition(row, drawn, focus_id=focus_id, bound_at=_bound_by(ledger))


def _raised(what: str, exc: BaseException) -> str:
    """`what` plus the exception's type AND its own sentence, for the `unanswered` list below.

    The three readers used to append the type alone, which told a reader that something broke and
    not what. `GitUnavailable` carries the command git would not run, and that is the actionable
    half: "the unbound-commit join raised GitUnavailable" is one rung above the empty string this
    all started as, and `: \\`git log --all\\` would not answer` is the rung that says where to look.
    Truncated to one line so a stray traceback-shaped message cannot take over the brief.
    """
    detail = str(exc).strip().splitlines()
    first = detail[0][:120] if detail else ""
    return "{} raised {}{}".format(what, type(exc).__name__, ": " + first if first else "")


def _nothing_answered(focus_id: str, row: dict, drawn: float,
                      unanswered: list[str]) -> dict:
    """`NOT_DONE` carrying WHAT WAS ASKED and what came back. The residual, never silent.

    THE DEFECT THIS ENDS, and it is this module's own (measured 2026-09-18 on the live ledger).
    Every reading above learned to name its reason and the one left over still ended
    `{"disposition": NOT_DONE, "evidence": ""}` — a literal computed at read time, not a field
    anything stored, so no backfill could have touched it. Two of the three rows the lane was
    holding that morning read `not_done` with that empty string, and one of them was
    `read-next12-alone-...`, whose clauses two and three DID land as mechanisms and whose first
    clause was waiting on a run. The reader was told nothing and sent to `git status`.

    SILENCE AND "WE LOOKED AND FOUND NOTHING" ARE DIFFERENT ANSWERS AND THE EMPTY STRING WAS
    BOTH. That is the whole repair: the residual is the one disposition reached by every route
    that failed to conclude, so it is the one place where "the tree said no" and "the tree was
    never asked" arrive wearing the same clothes. Each branch below names which of the two it is,
    in the reader's own terms — the paths it queried, the window it queried them over, and the
    count git returned.

    FIVE BRANCHES, AND THE ORDER IS FROM LEAST TO MOST TRUSTWORTHY ANSWER. IT SAID FOUR UNTIL
    2026-09-19 and the count is corrected here rather than left to be inferred: the fifth is the
    liveness-only window below, which before that date was not a residual at all because those
    commits were CREDITED. A branch list that undercounts itself teaches the reader that the
    docstring is decoration, and the paragraph after the list still says "the fourth branch" about
    the last one because that is the branch that split -- it is numbered by what it answers, not by
    its position after an insertion.

      * a join RAISED — `unanswered` is non-empty, so the tree was asked and the asking broke.
        This must be said first and loudest: it is the only branch where a louder disposition may
        have been TRUE and was lost, and a reader who acts on "nothing landed" here may redo work
        that exists. `_disposition` swallows those exceptions on purpose (the residual must stay
        loud rather than take the whole brief down with it) and this is where that swallow stops
        being silent.
      * NO PATHS — the item's prose named no tracked path, in `named_paths` or in either store
        that holds its text. `_claim_paths` returning empty means the query could not be BUILT,
        so git was never asked at all, and calling that "nothing landed" is the fail-open reading
        of an unavailable check. THIS BRANCH'S REASON BECAME TRUE ON 2026-09-18 AND WAS NOT BEFORE:
        `_tracked_files` collapsed an unanswerable `git ls-files` into an empty tracked set, so a
        broken git emptied the path set too and arrived HERE — right voice, `could_not_ask`, and a
        reason that blamed the item's prose for git's silence. It now raises and arrives at the
        FIRST branch instead. The sentence below could not be believed until that landed.
      * paths, and git returned commits — every one of them already bound, or `_landed_unbound`
        would have taken the row. Naming the count is what lets a reader tell this from the empty
        case in one glance.
      * paths, and git returned commits that CARRIED NO WORK — every one's intersection with this
        row's paths confined to the publisher's declared liveness surface. It is above the empty
        case because it is a stronger statement about the same window: the paths were right, the
        window was right, and what arrived on them was a heartbeat. Before the liveness clause
        this branch was unreachable and the row was not here at all — it had been credited.
      * paths, and git returned nothing — the only branch that has actually earned the sentence
        "we looked and found nothing", and it says which paths and over what window so the reader
        can check whether the paths were the right ones.

    THAT LAST BRANCH SPLIT IN THREE ON 2026-09-19, AND THE REASON IS THAT IT WAS ASKING ONLY ABOUT
    THE PATHS THE ITEM PREDICTED. "Genuine miss" is the sentence that sends a reader off to redo
    the work, and it was being published over a window whose hours could perfectly well hold that
    work as uncommitted bytes somewhere the prose never named — which is measured, once, at four
    paths out of four (`_window_attributable_paths`). So it asks the tree a second question first
    and has three ends: bytes found inside the window (the work may be sitting there, attributed
    BY TIME and said so), the scan itself broke (the could-not-ask split again, one question
    later), and nothing found anywhere — which is the only one that still says "genuine miss", and
    now says it having earned the whole of it.

    THE FOURTH BRANCH HAD A THIRD VOICE HIDING IN IT UNTIL 2026-09-18, and it is named here because
    this is where it was published rather than where it was caused. `_window_hits` read a git that
    FAILED and a git that answered NO COMMITS through one falsy test, so a `git log` that never ran
    arrived at the last branch and was published as "a genuine miss and the work may still be
    undone" — the split this function exists to make, undone one layer below it. The fix is at the
    seam (`_git_or_raise`): the unavailable case now raises, lands in `_disposition`'s `except`s,
    and reaches here as `unanswered`, the FIRST branch. Nothing about this function's four branches
    changed; what changed is that the last one can only be reached by a question git answered.

    IT NEVER RAISES, for the reason every reader in this module never raises: `drawn_without_landing`
    feeds the orientation brief and a residual that could throw would cost the brief its other
    twenty keys. A failure to compose the reason falls back to naming THAT, which is still a
    sentence and still not an empty string.
    """
    if unanswered:
        return {"disposition": NOT_DONE,
                "evidence": "CANNOT ANSWER, not 'nothing landed': {} -- a louder disposition may "
                            "be true and was lost, so check the tree before redoing this".format(
                                "; ".join(unanswered))}
    try:
        paths, hits, liveness_only = _window_hits(focus_id, row, drawn)
    except Exception as exc:
        return {"disposition": NOT_DONE,
                "evidence": "CANNOT ANSWER, not 'nothing landed': {}".format(
                    _raised("composing the commit query", exc))}
    if not paths:
        # WHICH SILENCE THIS IS, and the branch split on 2026-09-22 for the same reason every
        # other branch here did. `paths` is the SUBJECT set now, so it empties two ways: the
        # prose named nothing git tracks, or it named paths and asked for none of them to be
        # CHANGED (`_claim_subject_paths`). The second is a real and readable state -- an item
        # whose whole instruction is to read an artefact and leave two files alone -- and
        # publishing it as "names no tracked path" would blame the prose for being precise,
        # which is the fourth-voice defect (`_tracked_files`) one layer further out.
        try:
            named = _claim_paths(focus_id, row)
        except Exception:
            named = []
        if named:
            return {"disposition": NOT_DONE,
                    "evidence": "CANNOT ANSWER, not 'nothing landed': this item's prose names {} "
                                "tracked path(s) -- {} -- but asks for none of them to be "
                                "CHANGED (each is named only to read or not to touch), so no "
                                "commit could credit it and git was never asked".format(
                                    len(named), ", ".join(named[:3]))}
        return {"disposition": NOT_DONE,
                "evidence": "CANNOT ANSWER, not 'nothing landed': this item's prose names no "
                            "tracked path (in `named_paths` or either store holding its text), "
                            "so no commit query could be built and git was never asked"}
    window_ends = drawn + CLAIM_STALE_SECONDS + _landing_grace_seconds()
    named = ", ".join(paths[:3]) + (" (+{} more)".format(len(paths) - 3) if len(paths) > 3 else "")
    asked = "asked git for any commit touching {} between {} and {} (the window plus its landing "
    asked = asked.format(named,
                         datetime.datetime.fromtimestamp(drawn).strftime("%Y-%m-%d %H:%M"),
                         datetime.datetime.fromtimestamp(window_ends).strftime("%H:%M"))
    if hits:
        # Every hit here is already bound to some row, and to THIS row -- an unbound one would have
        # been taken by `_landed_unbound` and another row's by `_landed_by_sibling`, both of which
        # have already declined by the time this is reached. Saying so beats saying nothing: it
        # tells the reader the paths were right and the window was right, which the empty branch
        # below deliberately does not.
        return {"disposition": NOT_DONE,
                "evidence": asked + "grace): {} found, each already bound to another row and none "
                                    "naming this id, so none was creditable to this window -- "
                                    "{} (a hint, not a disposition)".format(
                                        len(hits), _touched_by_hint(hits))}
    if liveness_only:
        # THE ANSWERED VOICE, AND IT HAS EARNED IT. git was asked, on this row's own paths, over
        # this row's own window, and what came back carried no work -- so "workable, draw it
        # again" is the correct instruction and this is not a `CANNOT ANSWER`. Before the
        # liveness clause landed these commits were CREDITED and the row left this list
        # altogether; the point of naming them here rather than dropping them is that a reader
        # told "nothing touched your paths" goes and checks, and would find twelve heartbeats
        # that did.
        #
        # IT DOES NOT NAME THE FILENAMES, deliberately. Spelling them in this sentence would be
        # the hand-typed second copy of the publisher's declaration that the whole repair exists
        # to avoid -- one that goes stale in silence, in prose, where nothing can catch it.
        return {"disposition": NOT_DONE,
                "evidence": asked + "grace): {} commit(s) touched them, and every one's "
                                    "intersection with them was confined to the publisher's "
                                    "declared liveness surface -- so commits carrying work on "
                                    "this subject: none. A heartbeat republish is not a landing; "
                                    "this window is workable and can be drawn again".format(
                                        len(liveness_only))}
    # AND THE LAST BRANCH IS NOT ALLOWED TO SAY "GENUINE MISS" UNTIL THE TREE HAS BEEN ASKED THE
    # SECOND QUESTION. This is the sentence the whole reading is for -- it is what the orientation
    # brief prints and what sends a reader off to do the work again -- and every one of its clauses
    # is about COMMITS on the paths the item's prose NAMED. A window whose named paths are clean
    # and whose own hours hold uncommitted bytes elsewhere in the tree is precisely the case where
    # "the work may still be undone" is the expensive answer to be wrong about, because the work
    # may instead be sitting there finished. The candidate replaces the sentence rather than being
    # appended to it: a reader who is told both will act on the louder one.
    closed = drawn + CLAIM_STALE_SECONDS
    try:
        candidates = _window_attributable_paths(drawn, closed)
    except Exception as exc:    # never raises into the brief; see this function's last paragraph
        # A SCAN THAT BROKE MUST NOT LEAVE THE FLATTERING SENTENCE STANDING. "Genuine miss" now
        # rests on the second question having been ASKED, so a failure to ask it is the same
        # could-not-ask/answered split as the first branch of this function, one question later.
        #
        # AND IT SPEAKS THE VOICE THIS MODULE ALREADY HAS, which is the whole of the correction
        # made here on 2026-09-19 before this landed. The first draft wrote its own sentence --
        # accurate, and a THIRD voice: `tests/background/residual_voices.py` keys `could_not_ask`
        # on the `CANNOT ANSWER` marker and `looked_and_found_nothing` on "asked git ... none.",
        # and a reading that is neither is invisible to every consumer of that split. Minting a
        # third voice to express the same distinction is the defect this function exists to end,
        # arriving one question later and wearing a correct sentence.
        return {"disposition": NOT_DONE,
                "evidence": "CANNOT ANSWER, not 'nothing landed': no commit touched {} in this "
                            "window, but {} -- so whether the work is SITTING UNCOMMITTED in this "
                            "window was never established, and a louder disposition may be true "
                            "and was lost. Check the tree before redoing this".format(
                                named, _raised("the window-attribution scan", exc))}
    if candidates:
        return {"disposition": NOT_DONE,
                "evidence": asked + "grace): none on those paths -- BUT THE WORK MAY BE SITTING "
                                    "THERE. " + _attributed_by_time(candidates, drawn, closed)}
    return {"disposition": NOT_DONE,
            "evidence": asked + "grace): none. Nothing was stated by hand either, and no "
                                "uncommitted bytes anywhere in the tree were written inside this "
                                "window, so this is a genuine miss and the work may still be undone"}


def _stated_at(stated: dict) -> float:
    """WHEN a hand-written disposition was stated, as a float. 0.0 when it will not say.

    THE DIRECTION ON A MISSING `at` IS THE LOUD ONE, and it is the whole reason this is a function
    rather than a `float(... or 0.0)` inline. `note_premise_spent` and `note_landing_under` are the
    only writers and both have stamped `at` since the day the field existed, so every row a producer
    made can answer this. A row that CANNOT is hand-edited or truncated, and for one of those the
    question "which window does this sentence explain?" has no answer -- so it explains NONE of
    them, the credit is refused, and the residual stays loud. Returning `inf` for silence would be
    the fail-open in its purest form: one unparseable field, and the id is excused for ever.
    """
    try:
        return float(stated.get("at") or 0.0)
    except (TypeError, ValueError):
        return 0.0


def landing_predates_this_window(focus_id: str, *, path: Path | None = None) -> str:
    """The sentence `--landed` owes its caller when the bound commit is OLDER than the last draw.

    Empty string when there is nothing to say, so the caller prints it only when it is true.

    THE DEFECT (measured 2026-09-24 on this lane's own ledger). `--landed` writes
    `last_landing_at` as the COMMIT's own timestamp -- deliberately, see `_remember_landing` -- and
    `drawn_without_landing` keys its third clause to THIS draw, also deliberately, so that a stale
    credit cannot settle a new window. Both are right. Together they mean that binding a landing to
    an id which has since been RE-DRAWN cannot clear the row, and `--landed` said so nowhere: it
    printed an unqualified "bound 5 path(s)" and returned 0. That is the fail-silent leg, and it
    lands on exactly the population the bind is most often prescribed for -- an item re-offered
    BECAUSE its landing was never bound, whose every unbound re-draw makes the commit staler
    against the newest window.

    The instance: `the-refuted-bill-stress-knee-is-unbounded-beside-a-saturating-size-term` landed
    at `3b01193a8` on 2026-09-23 17:54, was re-drawn 2026-09-24 11:36, and a seat drew a Lane 0
    item whose whole content was "run --landed on it, finished when the row stops appearing". The
    bind ran, reported success, and the row stayed. Only `--premise-spent` -- the one per-window
    disposition -- could answer that window, and nothing on the success path named it.

    KEYED TO THE PROPERTY, not to today's ledger: it asks whether THIS row's bound instant is older
    than THIS row's latest draw, so it goes quiet the moment a landing of the window's own arrives,
    and it would still fire if the horizon, the stale seconds or the disposition vocabulary moved.
    It also goes quiet once a disposition HAS been stated for this window, because then the caller
    has already done the thing the sentence would ask for.

    Never raises, and an unreadable ledger says NOTHING: this runs after a binding that succeeded,
    and losing the caveat must not turn a successful bind into a traceback.
    """
    try:
        ledger = claims_mod._load(_ledger_path(path or CLAIMS_FILE))
        row = ledger.get(focus_id)
        if not isinstance(row, dict):
            return ""
        landed = float(row.get("last_landing_at") or 0.0)
        drawn = float(row.get("last_drawn_at") or 0.0)
        if not landed or not drawn or landed >= drawn:
            return ""
        stated = row.get("premise_spent")
        if isinstance(stated, dict) and _stated_at(stated) >= drawn:
            return ""
        shown = "{} (the commit) predates {} (this id's latest draw)".format(
            datetime.datetime.fromtimestamp(landed).strftime("%Y-%m-%d %H:%M"),
            datetime.datetime.fromtimestamp(drawn).strftime("%Y-%m-%d %H:%M"))
        return ("BUT IT DOES NOT SETTLE THE CURRENT WINDOW: {}, so `drawn_without_landing` still "
                "counts this row a miss and the seat will be offered it again. If the work is "
                "done, state the disposition: python3 -m background.delivery_lane --premise-spent "
                "{} <commit> '<why there was nothing left to deliver on>'".format(shown, focus_id))
    except Exception:
        return ""


#: One probe serves a whole ledger read: `drawn_without_landing` grades every swept row, and the
#: probe shells out to systemd and to git once per worktree. A minute is shorter than any landing.
_HOLDERS_TTL_SECONDS = 60.0
_HOLDERS_CACHE: list = []


def _holders_for_the_ledger() -> list[dict]:
    """`_live_holders()`, re-probed at most once per `_HOLDERS_TTL_SECONDS`."""
    now = time.monotonic()
    if not _HOLDERS_CACHE or now - _HOLDERS_CACHE[0] > _HOLDERS_TTL_SECONDS:
        _HOLDERS_CACHE[:] = [now, _live_holders()]
    return _HOLDERS_CACHE[1]


def _mid_landing(focus_id: str, row: dict, holders: list[dict] | None = None) -> dict | None:
    """`MID_LANDING` when a live `surgical_land` or an owned worktree holds this item now, or None.

    TWO WAYS A HOLDER HOLDS IT: a landing whose own message names the id (the commit, once made,
    binds it), or the draw's own `held_grade` -- a path the item asks to change, or an identifier
    its diff changes. Read only from the live process table and worktree markers, never from
    origin, so it says nothing about whether the work will land: it is why the row is not a miss.
    """
    if not focus_id:
        return None
    holders = _holders_for_the_ledger() if holders is None else holders
    if not holders:
        return None
    named = re.compile(r"(?<![\w-]){}(?![\w-])".format(re.escape(focus_id)))
    for holder in holders:
        if named.search(str(holder.get("message") or "")):
            return {"disposition": MID_LANDING,
                    "evidence": "{} is landing it now: its message names {}".format(
                        holder["holder"], focus_id)}
    item = {"id": focus_id, "what": _item_text(focus_id)
            or " ".join(str(p) for p in row.get("named_paths") or [])}
    hit, _context = held_grade(item, holders)
    if hit is None:
        return None
    holder, why = hit
    return {"disposition": MID_LANDING, "evidence": "{} {}".format(holder["holder"], why)}


def _disposition(row: dict, drawn: float, *, focus_id: str = "",
                 bound_at: dict | frozenset = frozenset()) -> dict:
    """WHICH of the three a row whose window closed without a landing of its own is.

    THE DEFECT THIS ENDS (director, 2026-09-09, on this lane's own ledger): 61 of 224 rows read
    `last_landing_at: null` and the reading built on them said one thing — "handed out, window
    closed, nothing committed, go and check `git status`" — about three different situations. One
    of them is a real miss. One is work that landed under a name that read better, and the other
    is an item whose premise was already spent before it was drawn. Grading a steer on a figure
    that conflates those is guessing, and the same open error was restated for seven stretches
    partly because the dial could not be read.

    IT IS A READING OF EVIDENCE ALREADY ON THE ROW, never a judgement made here. `landed_under`
    is written only by a join between two ledger rows; `premise_spent` only by a join against git.
    This function chooses between them and falls to `NOT_DONE`, so the residual is the shape with
    NO evidence rather than the shape nobody bothered to classify — the direction that keeps a
    real miss loud when a disposition is missing.

    THE SENTENCE THAT USED TO END THAT PARAGRAPH — "and the reason there is no fourth value" — was
    wrong and is corrected here rather than deleted. Both of the two it chose between are written
    BY HAND, and in the eleven weeks since nobody ran either command, so every swept row this
    lane has ever shown a seat read `not_done` with an empty string and the brief had to send its
    reader to `git status`. A residual that is the only reachable answer is not a residual; it is
    a dial wired to a constant. `_landed_unbound` is the fourth value and the first that ASKS —
    it runs the git-side join this module already had the machinery for, and it still returns
    None rather than a guess whenever the join cannot be made, so the residual stays loud.

    ONE DERIVED ANSWER WAS NOT ENOUGH, AND THE SECOND WAS ONE DICT COMPREHENSION AWAY (measured
    2026-09-18, on the three rows a seat drew this subject over). `_landed_unbound` declines the
    exact case where another row already owns the commit — correctly, that work is not unbound —
    and the reading fell straight back to the empty string, over a ledger that was holding the
    sibling's name at the moment it tested membership against it. `_landed_by_sibling` asks that
    second question and is asked SECOND, so the creditable reading always gets first refusal.

    ORDER IS DELIBERATE: the two hand-written facts outrank the derived one. Somebody who said in
    so many words that this window's premise was spent knows something git cannot be asked, and a
    derived reading that overrode a stated one would make the stating pointless.

    A STALE CREDIT DOES NOT SETTLE A NEW WINDOW. `landed_under` sits on the row forever, so a
    credited id that is DRAWN AGAIN and lands nothing has both the credit and a genuine second
    miss. Reading the old credit as an explanation would let one join silence every future draw
    of the same id -- the across-windows fail-open. The instant is therefore compared against THIS
    draw, exactly as `drawn_without_landing`'s own third clause does.

    AND THAT PARAGRAPH WAS TRUE OF ONE OF THE TWO HAND-WRITTEN DISPOSITIONS, not both (corrected
    2026-09-19, measured on this lane's own ledger). It argued the across-windows fail-open in
    general and then guarded only `landed_under`; `premise_spent`, tested one branch ABOVE it,
    returned on the presence of a commit alone and compared no instant at all. So the fail-open the
    paragraph names existed, in the branch the paragraph sits under, for as long as the paragraph
    has. `measure-whether-the-product-gate-is-the-real-ceiling-on-the-methods-reach` is the
    instance that surfaced it: premise spent and stated at 04:37:43Z, re-drawn 216 SECONDS later at
    04:41:19Z, and the new window inherited the old window's excuse. It is left as a corrected
    sentence rather than a rewritten one because the ORDER of the two branches is the evidence --
    the guard was written once, put on the second of the two, and read ever after as covering both.

    THE COST OF THE GUARD IS THAT A DISPOSITION IS NOW PER-WINDOW, which is the point and not a
    side effect: an id drawn again needs its premise restated against the new window, and a
    sentence nobody was willing to restate was never an explanation of that window in the first
    place.
    """
    spent = row.get("premise_spent")
    if isinstance(spent, dict) and spent.get("commit") and _stated_at(spent) >= drawn:
        return {"disposition": PREMISE_SPENT,
                "evidence": f"{str(spent['commit'])[:9]}: {spent.get('reason') or ''}".strip()}
    other = row.get("landed_under")
    if other and float(row.get("last_landing_at") or 0.0) >= drawn:
        return {"disposition": LANDED_ELSEWHERE, "evidence": f"landed under {other}"}
    # A LANDED RESULT SPENDS ITS PREREG'S GRADING -- the one derived reading that is a fact about
    # the premise rather than about where a commit went, so it is asked first of the derived ones.
    done = prereg_result(" ".join(str(p) for p in row.get("named_paths") or []),
                         float(row.get("source_written_at") or 0.0))
    # Only a result that was ALREADY there when this window opened; one landing inside the window
    # is the window's own work, and the unbound-commit join below is the reading that credits it.
    if done and done["at"] <= drawn:
        return {"disposition": PREMISE_SPENT,
                "evidence": f"{done['commit'][:9]}: result landed for prereg {done['prereg']}"}
    # EACH SWALLOWED EXCEPTION IS NOW A SENTENCE THE RESIDUAL CARRIES. The three `except`s below
    # are right to leave the residual loud, but "the join declined" and "the join crashed" were
    # both reaching the reader as the same empty string -- a DECLARED None and a SILENT None
    # collapsed into the flattering branch. `unanswered` is what tells them apart downstream.
    unanswered: list[str] = []
    try:
        unbound = _landed_unbound(focus_id, row, drawn, bound_at)
    except Exception as exc:    # a join that cannot run leaves the residual loud. Never raises
        unbound = None          # into `drawn_without_landing`, which the orientation brief reads.
        unanswered.append(_raised("the unbound-commit join", exc))
    if unbound:
        return unbound
    # AND THEN THE WEAKER OF THE TWO DERIVED READINGS. Asked only once the loud one has declined,
    # for the reason `_landed_by_sibling` gives: "somebody else owns the commit your window
    # produced" explains a miss, it does not report creditable work, and reading it first would let
    # a sibling's landing hide an unbound one on the same paths.
    try:
        sibling = _landed_by_sibling(focus_id, row, drawn, bound_at)
    except Exception as exc:
        sibling = None
        unanswered.append(_raised("the sibling-owner join", exc))
    if sibling:
        return sibling
    # NOTHING ON ORIGIN, BUT SOMETHING MAY BE ON ITS WAY THERE. Asked after both landing readings,
    # so a landed commit always outranks a holder, and before the two that say there was no work.
    try:
        landing = _mid_landing(focus_id, row)
    except Exception as exc:
        landing = None
        unanswered.append(_raised("the live-holder reading", exc))
    if landing:
        return landing
    # AND LAST OF ALL, THE CAUSE THAT IS NOT ABOUT A COMMIT. The three readings above all ask
    # "where did the work go"; this one asks whether there was any work to be had, and it is asked
    # only once all three have said no. A window that closed before its own subject existed is not
    # a miss, and the residual cannot tell a reader that -- see `_drawn_before_stated_start`.
    try:
        early = _drawn_before_stated_start(focus_id, row, drawn)
    except Exception as exc:
        early = None            # same direction as the two above: the residual stays loud
        unanswered.append(_raised("the stated-start reading", exc))
    if early:
        return early
    return _nothing_answered(focus_id, row, drawn, unanswered)


def note_premise_spent(focus_id: str, commit: str, reason: str, *,
                       path: Path | None = None, continuation_path: Path | None = None) -> str:
    """Record that `focus_id`'s window closed because its premise was already spent. "" on success.

    THE THIRD DISPOSITION, and the one that had no route at all. `--landed` covers work that
    landed under its own name and `--landed-under` covers work that landed under another id, but
    an item drawn against a premise that was ALREADY TRUE has nothing to bind: no commit of this
    tick's delivered it, because there was nothing left to deliver. The lane's own doorbell has
    printed the premise check since 2026-09-05 — *"all N commit id(s) this item cites are ALREADY
    ancestors of origin/main"* — and told the reader to say so in `docs/staging/` and release the
    claim, and the row it came from was then indistinguishable from an abandoned one forever.

    THE JOIN IS AGAINST GIT, NOT AGAINST THE CALLER. `commit` must resolve here AND be an ancestor
    of `origin/main`: a premise is spent only if the thing that spent it is in the published
    record. A caller free-typing a plausible sha would turn the quietest disposition into a way to
    make a real miss disappear, which is the one failure this must not have — so the assertion the
    caller controls is WHICH commit, and whether that commit is in the record is git's answer.

    `reason` is REQUIRED and is not decoration: it is the sentence a reader auditing why an item
    left the missed list has to have, and a disposition with no reason is the null this replaces
    wearing a better name.

    REFUSALS NAME THEMSELVES, and each is a different instruction to the caller:

      * `focus_id` is in NEITHER store — nothing was handed out, so there is no window to dispose
        of. A ledger row is not what makes a draw real: an id the ledger never heard of but the
        CLAIMS store holds live was still handed out, and is disposed of against its `claimed_at`.
        Refusing it stranded the one population this verb exists for — see the body;
      * the row already holds a landing at or after its last draw — it DELIVERED, and recording it
        as premise-spent would overwrite the stronger fact with the weaker one;
      * `reason` is empty — see above;
      * `commit` does not resolve here — the evidence cannot be read, so it is not evidence;
      * `commit` is not an ancestor of `origin/main` — it may yet be reverted or rebased away, and
        an unpublished spender is a claim about the future.

    Fails CLOSED on an unwritable store, for `note_landing_under`'s reason: the caller prints this
    and a silent success over a store that did not change trains the next seat to stop checking.

    A RECORDED DISPOSITION ALSO RETIRES THE CONTINUATION WITH THE SAME ID. Without it the ledger
    said "spent" while `seat_continuation.live()` went on offering the row to every worker tick
    for the rest of its window (`the-box-runs-the-skip-pair-before-another-book`, 2026-11-18).
    A caller passing its own claims `path` and no `continuation_path` retires nothing, so a test
    store can never reach the shared offer.
    """
    try:
        if not (reason or "").strip():
            return ("a disposition with no reason is the null it replaces -- say in one line what "
                    "spent the premise, because that sentence is the whole record")
        ledger_path = _ledger_path(path or CLAIMS_FILE)
        with claims_mod._exclusive(ledger_path):
            ledger = claims_mod._load(ledger_path)
            row = ledger.get(focus_id)
            if not isinstance(row, dict):
                # THE LEDGER IS NOT THE ONLY RECORD OF A DRAW, and "nothing was handed out" is simply
                # false while the CLAIMS store holds a live claim for this id: a live claim IS the
                # thing that was handed out. A draw that writes the claim without reaching the ledger
                # is not hypothetical -- it is how `the-landed-binder-defaults-to-head-and-the-
                # liveness-refusal-never-reaches-it` was handed out at 15:05 on 2026-09-21, 2h14m
                # AFTER f382f8ace had already spent its premise, while the two claims beside it in the
                # same store both had ledger rows.
                #
                # REFUSING COST MORE THAN IT SAVED, and in the one direction that never recovers. This
                # is the only verb for "drawn after the work had already landed", so the refusal left
                # exactly the population it exists for unable to reach it -- and the claim is not held
                # by the refusal, it is swept at 100 minutes and redrawn. The seat re-orients every
                # three hours, so the row goes back out before it can be dropped and buys another
                # whole invocation re-deriving an answer that is already in origin/main. That is the
                # third mint of this one subject.
                #
                # `_binding_instant` below already takes exactly this fallback for exactly this case
                # ("falls back to `claimed_at` when the ledger has never heard of the id"), so this is
                # the file's established reading of the two stores rather than a new one. Keyed to the
                # PROPERTY -- was this id handed out? -- not to which store happened to record it.
                #
                # STILL FAILS CLOSED, and this is the branch that keeps the guard honest: an id in
                # NEITHER store is refused exactly as before. A disposition that fired on every string
                # would be a free eraser over the seat's most urgent list, which is the one thing
                # `note_landing_under` says this family must never become.
                claim = claims_mod._load(path or CLAIMS_FILE).get(focus_id)
                claimed_at = float(claim.get("claimed_at") or 0.0) if isinstance(claim, dict) else 0.0
                if claimed_at <= 0.0:
                    return (f"{focus_id} was never drawn -- neither the ledger nor the claims store "
                            f"has heard of it, so there is no window for a spent premise to explain")
                # NO `last_landing_at`: this row has never landed, which is the whole premise of the
                # disposition being recorded, and the DELIVERED guard below reads it as such.
                row = {"first_drawn_at": claimed_at, "last_drawn_at": claimed_at,
                       "source": "claims_store_only"}
            drawn = float(row.get("last_drawn_at") or 0.0)
            if float(row.get("last_landing_at") or 0.0) >= drawn > 0.0:
                return (f"{focus_id} already holds a landing at or after its last draw -- it "
                        f"DELIVERED, and premise-spent is the weaker fact; nothing to record")
            resolved = (_git("rev-parse", "--verify", "--quiet", commit + "^{commit}") or "").strip()
            if not resolved:
                return (f"{commit} does not resolve to a commit here -- evidence that cannot be read "
                        f"is not evidence, so the row keeps its unnamed window")
            if _git("merge-base", "--is-ancestor", resolved, "origin/main") is None:
                return (f"{resolved[:9]} is NOT an ancestor of origin/main -- an unpublished spender "
                        f"is a claim about the future, and it may still be rebased away")
            row["premise_spent"] = {"commit": resolved, "reason": reason.strip(),
                                    "at": time.time()}
            ledger[focus_id] = row
            claims_mod._save(ledger, ledger_path)
        if path is None or continuation_path is not None:
            seat_continuation.retire(focus_id, orientation=current_orientation(),
                                     path=continuation_path,
                                     premise_spent=row["premise_spent"])
        return ""
    except Exception as exc:  # noqa: BLE001 - the caller prints this; a silent success is worse
        return f"the draw ledger could not be written: {exc}"


def _binding_instant(focus_id: str, rec: dict, store: Path) -> float:
    """The instant `record_landing` compares a commit against: this id's FIRST draw.

    Falls back to `claimed_at` when the ledger has never heard of the id -- an unreadable or
    evicted ledger leaves the original guard in force rather than opening it, which is the
    direction an unavailable check has to fail in (R15).
    """
    claimed_at = float(rec.get("claimed_at", 0))
    try:
        row = claims_mod._load(_ledger_path(store)).get(focus_id)
    except Exception:
        return claimed_at
    first = float(row.get("first_drawn_at") or 0.0) if isinstance(row, dict) else 0.0
    return first if 0.0 < first < claimed_at else claimed_at


def _store_is_worktree_local(store: Path) -> bool:
    """Is `store` this LINKED WORKTREE's private copy rather than the shared tree's?

    Both refusals below need this and neither may guess it. Since `claims_file` resolves across,
    the answer is normally False even in a worktree -- so the clause fires only when the
    resolution genuinely did not happen: `shared_tree_dir` fell back closed (an unreadable `.git`
    pointer, a resolved tree that does not look like this project), or a caller passed a
    worktree-local `path`. Asserting "you are in a worktree, therefore your store is local" is
    what the pre-repair message did, and after the repair that sentence is simply false.

    A `.git` DIRECTORY means a main checkout, which IS the shared tree; a `.git` FILE is the
    shape `git worktree add` produces. Never raises -- it runs inside refusal paths.
    """
    try:
        if not (PROJECT_DIR / ".git").is_file():
            return False
        store.relative_to(PROJECT_DIR)
    except (OSError, ValueError):
        return False
    return True


def _spelling_class(focus_id: str, keys) -> list[str]:
    """The store keys that are the SAME PIECE OF WORK as `focus_id`, sorted shortest first.

    Same piece of work means BOTH of: the two spellings agree up to the first character the
    dispatch capture could not hold (see `_TRUNCATED_SPELLING`), AND one is a prefix of the other.
    Truncation is the only way one item ever got two rows, and truncation always leaves a prefix --
    so the second clause costs nothing on the real population and is what stops `a-2.45-percent`
    reaching a claim on `a-2.99-other`, which shares the first test and is different work.

    An id with no dot in it has exactly one spelling and can only ever match itself, which is why
    this cannot quietly merge two unrelated focus items that merely share a hyphenated prefix.
    """
    spell = _dispatch_spelling(focus_id)
    if not spell:
        return []
    return sorted((k for k in keys
                   if isinstance(k, str) and _dispatch_spelling(k) == spell
                   and (k.startswith(focus_id) or focus_id.startswith(k))),
                  key=lambda k: (len(k), k))


def _dispatch_spelling(focus_id: str) -> str:
    match = _TRUNCATED_SPELLING.match(focus_id or "")
    return match.group(0) if match else ""


def resolve_claim_id(focus_id: str, *, path: Path | None = None) -> str | None:
    """The id the STORE actually holds for `focus_id`, or None if it holds none unambiguously.

    THE REPAIR THE 2026-09-11 FINDING ASKED FOR, and it is the half that could be made keyed to the
    property rather than to today's answer. Its first remedy -- "quote the truncated id in future
    items" -- was refused there for the right reason; its second, "resolve the id the way the draw
    did", is this. `--landed`/`--release` accept EITHER spelling and reach the one claim.

    THE EARLIEST ROW WINS when the store holds both, and that is the load-bearing choice. The two
    rows are not two claims: one is the claim the draw made and the other was minted minutes later
    by the route that spelt it differently. The deadline that will actually sweep the work belongs
    to the first, so binding to the newer one would leave the real claim empty -- which is the
    finding's consequence 1, reproduced by the fix meant to end it. Ties cannot happen (dict keys
    are unique) and a row with no `claimed_at` sorts first, which is the conservative direction:
    an unstamped row is older than anything stamped.

    REFUSES, returning None, when the store holds nothing in the class -- `--landed` then binds
    nothing and MINTS NOTHING, which it already did not do (the finding believed otherwise; see
    the correction filed beside it) and which now has a control saying so.

    Never raises: every caller is already on a path that declines to.
    """
    store = path or CLAIMS_FILE
    try:
        rows = claims_mod._load(store)
    except Exception:
        return None
    family = _spelling_class(focus_id, list(rows))
    if not family:
        return None
    return min(family, key=lambda k: float((rows.get(k) or {}).get("claimed_at") or 0.0))


def near_claim_ids(focus_id: str, *, path: Path | None = None) -> list[str]:
    """Store keys that LOOK like `focus_id`. For refusals only -- never for deciding a bind.

    Deliberately WIDER than `_spelling_class`: it drops the prefix clause and asks only whether the
    two ids agree up to the first character the dispatch capture could not hold. So the population
    it names is exactly the one `resolve_claim_id` looked at and would not act on, which is what a
    reader staring at "it is NOT CLAIMED" needs to see. Naming a candidate is free; binding to one
    is not, and the two questions get two predicates on purpose.
    """
    spell = _dispatch_spelling(focus_id)
    if not spell:
        return []
    try:
        keys = list(claims_mod._load(path or CLAIMS_FILE))
    except Exception:
        return []
    return sorted(k for k in keys
                  if isinstance(k, str) and k != focus_id and _dispatch_spelling(k) == spell)


def refusal_reason(focus_id: str, *, commit: str = "HEAD", path: Path | None = None,
                   since: str | None = None) -> str:
    """WHICH of `record_landing`'s refusals fired. Called only after one did.

    The refusal used to recite all its causes at once, which is the same as naming none: the
    caller reads "not claimed, or unreadable, or empty, or older than the first draw" and still
    has to open the store to find out which. Two of those mean STOP AND LOOK (an unreadable
    commit, an unclaimed id) and one is ordinary (an id already released after finishing). A
    refusal that cannot separate them cannot be acted on -- and on the run that motivated this,
    disambiguating `wire-the-sourced-acquisition-and-retention-costs` by hand is what it cost.

    Never raises: it runs on the failure path of something that already declines to raise, and a
    reason that blew up would lose the refusal it exists to explain.
    """
    try:
        store = path or CLAIMS_FILE
        # READS THE ROW THE BIND READ. `record_landing` resolves the spelling before it looks, so a
        # reason derived from the unresolved id would explain a different row from the one that
        # refused -- and on the commonest shape (resolved fine, commit too old) it would report
        # "not claimed" about a claim that is right there.
        focus_id = resolve_claim_id(focus_id, path=store) or focus_id
        rec = claims_mod._load(store).get(focus_id)
        if not isinstance(rec, dict):
            near = near_claim_ids(focus_id, path=store)
            if near:
                # THE CAUSE THE 2026-09-11 FINDING WATCHED A SEAT MISREAD. An id whose only
                # difference from a live claim is where its spelling stops is not an unclaimed id
                # and not another lane's work, and both of the readings below would send the
                # reader somewhere there is nothing to find. Name the row that IS there.
                return ("it is NOT CLAIMED under that spelling, but the store holds "
                        f"{', '.join(near)} -- the same id spelt to a different stopping point. "
                        "Nothing was minted for the id you gave. Bind the one the store holds; "
                        "if it is genuinely different work, the store has no claim for yours")
            if _store_is_worktree_local(store):
                # THE CAUSE THIS REFUSAL COULD NOT NAME (2026-09-05). It offered exactly two
                # readings, both about the CLAIM's state, and the true one -- "I am reading a
                # different store from the one you claimed in" -- was not in its vocabulary. The
                # seat believed the sweep reading and nearly filed a claim-expiry finding.
                return (f"it is not in {store} -- but that is THIS WORKTREE's copy, not the "
                        f"shared tree's, so a claim made anywhere else was never visible here "
                        f"and nothing about the claim's state can be read from this. The store "
                        f"is meant to resolve to the main worktree; that it did not is itself "
                        f"the defect to look at")
            return ("it is NOT CLAIMED -- nothing holds a deadline for it, so there is nothing "
                    "to inform. If you just finished it, this is the expected reading after a "
                    "--release; if you did not, the claim was swept and you are working "
                    "unclaimed")
        when, paths = _commit_facts(commit, since)
        if not paths:
            # A MERGE THAT PLAINLY TOUCHED FILES MUST NOT BE REPORTED AS TOUCHING NONE. That was
            # the cause-naming failure this function exists to end: the empty list came back from
            # a refusal to guess which side was ours, and "unreadable" sends the reader to look at
            # the wrong thing entirely. Ask the same question again and print its own answer.
            ancestry = (_git("rev-list", "--parents", "-n", "1", commit) or "").split()
            if since:
                return (f"{commit} adds NOTHING to {since} -- the base you named already contains "
                        "everything this commit has, so there is nothing for it to have delivered")
            if len(ancestry) > 2:
                return _merge_base_side(commit, ancestry[1:])[1]
            return f"{commit} is UNREADABLE or touched no files -- there are no paths to bind"
        # THE REFUSAL HAS TO SAY *HEARTBEAT*, because the caller's next move depends on it and the
        # two available misreadings are both expensive. Read as "the lane is broken" it gets the
        # bind retried against the same republish; read as "my work did not land" it gets the work
        # redone. What it actually means is: you landed real work and then bound the wrong commit,
        # so name that commit and the bind will take. The `--commit` spelling is printed because
        # this refusal is overwhelmingly reached from the bare `--landed <id>` form, whose HEAD
        # default is the whole mechanism of the defect, and a reader who has never passed
        # `--commit` has no reason to know it exists.
        if _is_liveness_only(paths, _liveness_surface_or_raise()):
            return (f"{commit} is a HEARTBEAT, not a landing -- everything it touched "
                    f"({', '.join(paths)}) is in the publisher's declared liveness surface, so it "
                    f"carries no work any claim can be credited with. This is what the `--commit` "
                    f"default of HEAD binds when a liveness republish lands between your commit "
                    f"and this call: re-run it as `--landed {focus_id} --commit <your own sha>`")
        # `record_landing` also refuses a commit confined to the SEAT'S RECORD. Without this leg
        # that refusal fell through to "the claims store refused the write" (2026-10-21: a
        # direction item whose whole deliverable was a stretch-log entry), which names no cause.
        # IT USED TO SAY "--release the claim" AND THAT WAS WRONG (24 Nov): with no bind, the
        # release frees the claim but `focus_tombstone_refusal` keeps the item offered, and once
        # the claim is gone `--premise-spent` cannot see the draw either. The premise-spent
        # disposition is the retirement, and it must be recorded WHILE the claim is live.
        if _is_liveness_only(paths, _liveness_surface_or_raise() | _seat_record_surface()):
            return (f"{commit} touched only the SEAT'S RECORD ({', '.join(paths)}), which is the "
                    f"seat writing down what it decided and never credited as an item's work. If "
                    f"recording was the whole deliverable, a --release ALONE does not retire it: "
                    f"once {commit} is on origin/main, record `--premise-spent {focus_id} "
                    f"{commit} <reason>` FIRST, while this claim is still live (after the release "
                    f"the disposition cannot see the draw), then --release")
        # NOT `since`: that is now the REF parameter above, and a float landing on top of it
        # would read as the same quantity twice.
        first_drawn = _binding_instant(focus_id, rec, store)
        if when <= first_drawn:
            return (f"{commit} is OLDER than this id was FIRST drawn ({when:.0f} <= "
                    f"{first_drawn:.0f}) "
                    f"-- not merely older than the current claim, which a re-draw no longer "
                    f"puts out of reach. An older commit here is genuinely somebody else's work")
        return "the claims store refused the write"
    except Exception as exc:
        # NAMES the class rather than saying "could not be derived": an unnamed failure here is
        # the same non-answer this function replaced. Covered -- the control monkeypatches a
        # raise, because nothing in the read path raises on its own (`_load` swallows corrupt
        # JSON), and a guard whose subject is unreachable reports a constant verdict.
        return f"the reason could not be derived ({exc.__class__.__name__}: {exc})"


def release_refusal_reason(focus_id: str, *, path: Path | None = None) -> str:
    """WHY `--release` removed nothing. Called only after it did.

    THE TWO CAUSES ARE NOT THE SAME NEWS and separating them is the whole value, exactly as in
    `refusal_reason` above. "Already released" is ordinary and ends the matter. "Claimed in the
    OTHER store" is the matched pair of
    `SEAT_FINDING_THE_EXECUTORS_DISCHARGE_ASKS_A_STORE_ITS_OWN_CLAIM_NEVER_REACHES_2026-09-02`
    §9.1 -- `draw()` claims with `path=CLAIMS_FILE` and `run_once` claims without it, so the store
    a claim lands in depends on the ROUTE it arrived by, and a promoted item is claimed somewhere
    `--release` never looks. Telling those apart is the difference between "fine" and "the verdict
    on this route is a constant".

    THE WORKTREE CLAUSE IS THE §6 TRAP and it is checked SECOND, because it is a property of where
    this process is standing rather than of the id: a child running `--release` with its cwd in the
    executor's worktree imports the worktree's module, writes the worktree's store, and
    `ensure_worktree` resets it next turn -- so the shared store never hears the release and the
    message said "released" anyway.

    Never raises, for `refusal_reason`'s reason: it runs on a failure path and a reason that blew
    up would lose the refusal it exists to explain.
    """
    try:
        store = path or CLAIMS_FILE
        if focus_id in claims_mod.held(path=claims_mod.CLAIMS_FILE) and \
                store != claims_mod.CLAIMS_FILE:
            return (f"it is NOT in the delivery-lane store, but IS held in "
                    f"{claims_mod.CLAIMS_FILE.name} -- the two stores are the matched pair of "
                    f"the 2026-09-02 finding: a PROMOTED item is claimed there and released "
                    f"here, so this release could never have found it. The work is still in "
                    f"hand; nothing has been let go")
        if _store_is_worktree_local(store):
            return (f"this is a LINKED WORKTREE and {store} is the worktree's own copy, so the "
                    f"shared tree's store never heard the release. Since 2026-09-05 the store "
                    f"RESOLVES to the main worktree, so reaching this line means the resolution "
                    f"fell back closed or a worktree-local path was passed in -- look there "
                    f"before believing anything about the claim itself")
        return ("it is NOT CLAIMED here -- nothing holds it, so nothing was let go. If the tick "
                "already released it, this is the expected reading; if it never claimed, the "
                "work was done unclaimed and the lane could not see it move")
    except Exception as exc:  # noqa: BLE001
        return f"the reason could not be derived ({exc.__class__.__name__}: {exc})"


def _origin_bound_commits(focus_id: str, ledger: dict) -> list[str]:
    """Every commit ON ORIGIN/MAIN that `_binds_item` credits to `focus_id`, oldest candidate first.

    `_binds_item` decides what binds (a `--landed` bind to this id, or the id in the message); this
    asks it only of commits already published, so a landing bound from a worktree whose promotion
    never ran is not a finished row. Candidates are the commits at the bound instant and the
    commits whose message names the id -- the only two shapes `_binds_item` can say yes to.
    """
    row = ledger.get(focus_id) or {}
    when = float(row.get("last_landing_at") or 0.0)
    # THIS ROW'S OWN BIND, restated: `_bound_by` keeps one holder per instant, so a commit that
    # finished two rows reads as the other row's (measured: `99b9517f3`, on origin, bound to two).
    bound_by = {**_bound_by(ledger), **({when: focus_id} if when > 0.0 else {})}
    candidates = []
    if when > 0.0:
        stamp = str(int(when))
        candidates += (_git("log", PUBLISHED_REF, "--format=%H %ct", f"--since=@{stamp}",
                            f"--until=@{stamp}") or "").splitlines()
    candidates += (_git("log", PUBLISHED_REF, "--format=%H %ct", "-F", f"--grep={focus_id}")
                   or "").splitlines()
    out = []
    for line in candidates:
        sha, _, ct = line.strip().partition(" ")
        if sha and ct and sha not in out and _binds_item(focus_id, sha, float(ct), bound_by):
            out.append(sha)
    return out


def _origin_binding_commit(focus_id: str, ledger: dict) -> str:
    """The sha of a commit on origin/main that binds `focus_id` AND carries work, or "" when none
    does. A bound commit carrying only disposition records is not the work -- see below."""
    return next((s for s in _origin_bound_commits(focus_id, ledger) if not _disposition_only(s)), "")


# A DISPOSITION RECORD SAYS WHERE THE WORK IS; IT IS NOT THE WORK (12 Nov 2026). A second tick drew
# `n29-set-off-netted-in-the-debt-legs-walk` while a worker held the build, landed
# `SEAT_DISPOSITION_N29_WALK_BUILD_IS_IN_FLIGHT_UNDER_A_WORKER...` as 0367c57375 bound to the id, and
# released. That commit was on origin and bound the id, so the continuation retired. The worker died,
# and the finished build survived only in salvage 696aa94034. A commit binds as the work only when it
# touches some path that is not a disposition record. An empty commit is not a disposition record,
# so it is not refused here.
_DISPOSITION_RECORD = re.compile(r"^docs/staging/(?:[^/]+/)*[A-Z]+_DISPOSITION_[^/]*$")


def _commit_paths(sha: str) -> list[str] | None:
    """The paths `sha` touches against its first parent, or None when git will not say."""
    out = _git("diff-tree", "-r", "--root", "--no-commit-id", "--name-only", "-m",
               "--first-parent", sha)
    return None if out is None else [p for p in out.splitlines() if p.strip()]


def _disposition_only(sha: str) -> bool:
    """Whether `sha` touches paths and every one is a disposition record. A commit whose paths git
    cannot list reads as disposition-only, because a probe that cannot answer holds."""
    paths = _commit_paths(sha)
    if paths is None:
        return True
    return bool(paths) and all(_DISPOSITION_RECORD.match(p) for p in paths)


def _disposition_only_binding(focus_id: str, ledger: dict) -> str:
    """`sha (paths)` of a bound commit on origin that carries only disposition records, or ""."""
    for sha in _origin_bound_commits(focus_id, ledger):
        if _disposition_only(sha):
            return f"{sha[:10]} ({', '.join(_commit_paths(sha) or ['paths unreadable'])})"
    return ""


def focus_tombstone_refusal(focus_id: str, path: Path | None = None) -> str | None:
    """Why a focus row may NOT be tombstoned yet, or None when its DONE has evidence.

    A tombstone retires a focus row on the releasing tick's word alone, and nothing asked whether
    the row's DONE was met (`a-tombstone-retires-a-row-without-checking-its-done`, listed 16 times).
    A focus row states its DONE in prose, so the evidence asked for is a commit ON ORIGIN that binds
    the id (`_origin_binding_commit`), or a premise recorded spent (`--premise-spent`, which already
    refuses an unpublished spender). Without either, the release still frees the claim, but the row
    stays offerable, so a row released on a belief is drawn again rather than silently retired.

    A LEDGER LANDING IS NOT ENOUGH (corrected 2026-10-16, beside the 2026-10-15 version that took
    `last_landing_at`): `--landed` binds a commit made in a worktree before it is promoted, so the
    ledger can carry a landing origin never received."""
    try:
        ledger = claims_mod._load(_ledger_path(path or CLAIMS_FILE)) or {}
    except Exception as exc:  # noqa: BLE001 -- an unreadable ledger is not evidence
        return f"the draw ledger could not be read ({exc}), so nothing shows its DONE is met"
    row = ledger.get(focus_id) or {}
    if row.get(PREMISE_SPENT) or _origin_binding_commit(focus_id, ledger):
        return None
    record = _disposition_only_binding(focus_id, ledger)
    if record:
        return (f"the only commit on origin/main that binds {focus_id} is {record}, which carries "
                f"only a disposition record: it says where the work is, not the work, so its DONE "
                f"is not shown met. Land the work under the id, or record --premise-spent "
                f"{focus_id} <commit> <reason> if nothing is left to do, then release")
    if row.get("last_landing_at"):
        return ("a landing is bound to it in the ledger but no commit on origin/main binds it, so "
                f"its DONE is not shown met. Promote the landing (promote_worktree_landing "
                f"--work-id {focus_id}), then release")
    return ("no landing is bound to it and no spent premise is recorded, so nothing shows its DONE "
            f"is met. Bind the landing first (--landed {focus_id} --commit <sha>) or record "
            f"--premise-spent {focus_id} <commit> <reason>, then release")


def _remember_tombstone_refusal(focus_id: str, reason: str, path: Path | None = None) -> None:
    """Put a refused tombstone on the ledger row, so the brief can say the row was retired without
    a landing rather than list it as one more silent miss. Never raises."""
    try:
        ledger_path = _ledger_path(path or CLAIMS_FILE)
        with claims_mod._exclusive(ledger_path):
            ledger = claims_mod._load(ledger_path)
            row = ledger.get(focus_id)
            if isinstance(row, dict):
                row[TOMBSTONE_REFUSED] = {"at": time.time(), "reason": reason}
                claims_mod._save(ledger, ledger_path)
    except Exception:  # noqa: BLE001
        return


#: The ledger key a refused tombstone writes, and the brief's word for it.
TOMBSTONE_REFUSED = "tombstone_refused"
RETIRED_WITHOUT_A_LANDING = "retired without a landing"


def retire_continuation(focus_id: str, *, path: Path | None = None) -> bool:
    """Take a finished id OUT OF THE OFFER. Returns whether a live continuation was retired.

    TWO STORES HOLD ONE ID AND ONLY ONE OF THEM WAS BEING DISCHARGED. `CLAIMS_FILE` holds what is
    IN HAND; `seat_continuation.STORE` holds what is OFFERED, and `next_item` reads the second
    ahead of `focus` (see its continuation loop). `--release` freed the claim and never touched the
    offer, so a continuation whose work was finished stayed offerable for the rest of its six-hour
    window. The claim is not the brake either: the continuation loop skips ids in `taken`, so the
    item is hidden only while a claim is alive, and `CLAIM_STALE_SECONDS` is 100 minutes against a
    360-minute continuation window -- the sweep hands the finished item straight back to the pool.

    MEASURED ON THIS FUNCTION'S OWN OCCASION (2026-09-05).
    `reconcile-watch-recovery-page-fail-direction-2026-09-05` was written at 07:57:15Z, drawn and
    claimed, swept at 100 minutes, satisfied in full by `83beb429d` (11:18:17+01:00) and
    `0f64b3a7e` -- every clause of its `done_means`, controls included, on origin/main -- and was
    handed to a fresh tick at 10:41Z as unprocessed work. That tick spent its whole invocation
    re-deriving that the repair was already there. It is the same class the seat recorded this
    morning in `DIRECTION.yaml` focus item 3 ("a refuted instruction handed to every tick is worse
    than an empty queue"). READING THE ITEM CANNOT CATCH IT, which is why the cure is a discharge:
    this item's prose cites no commit id and names no artefact whose absence would give it away --
    its premise was spent by work landing under the id ITSELF, so the only party that can know is
    the tick that finished it, at the moment it says so.

    IT IS WIRED TO `--release` AND DELIBERATELY NOT TO `--landed`. `--release` is the one place a
    tick states a JUDGEMENT that the work is finished; `--landed` is called after each increment
    and an increment is not the end. Abandonment does not come through here at all -- it goes to
    `--sweep`, which returns the claim to the pool and leaves the offer standing, which is right.

    NEVER RAISES, and an unreachable store reads as NOTHING RETIRED. That is the fail-safe
    direction for this one: the cost is the re-offer we already have, where a swallowed exception
    that reported success would retire the offer in the caller's message and not on disk.

    IT MARKS RATHER THAN DELETES, AND DELETING IS WHAT UNDID IT (2026-09-06). This called
    `seat_continuation.drop`, and a dropped entry is simply ABSENT -- which is the one state
    `seat_executor._promote_to_handoff` reads as "not yet handed over". So the discharge above was
    real and lasted about an hour: the executor re-derived the same focus row, promoted it again
    with a fresh `written_at`, and the next tick drew the same instruction. `seat_continuation.
    retire` records the finish against the `oriented_at` it happened under, and `hand_off_focus`
    refuses the re-promotion until the seat has oriented again -- which is the acceptance test the
    seat itself named, rather than a second timer laid over the first.
    """
    try:
        orientation = current_orientation()
        if seat_continuation.retire(focus_id, orientation=orientation, path=path):
            return True
        # HELD, NOT FINISHED: the continuation names an artefact that does not exist yet or a job
        # still running (`seat_continuation.retirement_hold`). It stays offered, and the focus-row
        # tombstone below must not retire by the other door what the store just refused to.
        hold = seat_continuation.held_reason(focus_id, path=path)
        if hold:
            print(f"did NOT retire the continuation {focus_id}: {hold}; it stays offered")
            return False
        # THE OTHER HALF OF THE SAME DISCHARGE, and the limit `_retired_ids` names as its own.
        # `_focus` reads `DIRECTION.yaml` DIRECTLY, so a focus row can be drawn without ever
        # passing the promoter and therefore without an entry for `retire` to mark. Measured
        # 2026-09-15: that is not an edge, it is FOUR of the four offerable rows, and it cost two
        # whole invocations re-deriving one already-landed item. The tombstone says what it is
        # rather than claiming a continuation was retired -- see `retire_focus_row`.
        #
        # ONLY FOR AN ID `DIRECTION.yaml` ACTUALLY NAMES, and this narrowing is not tidiness --
        # the first draft omitted it and was refused by the gate. Without it, `--release` on a
        # TYPO writes a tombstone and reports success, so the one message that means "the lane
        # cannot see your work" would fire for nothing and train the next tick to ignore it. That
        # is `test_release_discharges_the_offer_and_the_claim_over_the_whole_partition`'s row 4,
        # and it was right: a discharge that fires on everything passes every test of a discharge.
        # The offerable focus list is exactly the population that can be RE-DRAWN, which is the
        # only population a tombstone can save anything for.
        if any(i.get("id") == focus_id for i in direction_mod.unreachable_focus(_atom_ids())):
            refusal = focus_tombstone_refusal(focus_id)
            if refusal:
                _remember_tombstone_refusal(focus_id, refusal)
                return False
            return seat_continuation.retire_focus_row(
                focus_id, orientation=orientation, path=path)
        return False
    except Exception:  # noqa: BLE001 - a handoff store must never cost a tick its release
        return False


def orientation_path(project_dir: Path | None = None) -> Path:
    """The DIRECTION.yaml whose `oriented_at` a retirement is keyed to: the shared tree's."""
    return seat_continuation.shared_tree_dir(project_dir) / "docs" / "direction" / "DIRECTION.yaml"


def current_orientation(path: Path | None = None) -> str | None:
    """The `oriented_at` of the direction record as it stands, or None if it cannot be read.

    A STRING, NOT A DATETIME, because it is stored and compared for EQUALITY and nothing here ever
    does arithmetic on it. What is being asked is "has the seat oriented again since?", and that is
    an identity question about a record, not a duration.

    NEVER RAISES and None is the answer to every uncertainty -- a missing file, a malformed record,
    an expired one. Every caller treats None as "do not refuse", so the worst case is the re-offer
    behaviour that already exists rather than a promotion route wedged shut by a file it could not
    parse. See `seat_continuation.retire` on why fail-open is right for this one specifically.

    THE SHARED TREE'S RECORD, NOT THIS CHECKOUT'S (2026-09-29). The orienting seat writes
    DIRECTION.yaml in the shared tree and leaves it staged for hours. An isolated executor
    worktree holds HEAD's older copy. Before this default, a `--release` from a worktree stamped
    its retirement 11:21:09Z while the executor's guard compared it against 17:22:34Z. The guard
    never fired, and the next promotion's `hand_off` deleted the retired entry.
    `a-long-job-that-dies-is-shown-dead-in-the-brief` was redrawn twice after landing that way.
    The retirement and the guard must read one record, so this default resolves the way
    `seat_continuation.STORE` does. See `orientation_path`.

    THE STAMP, NOT THE VALIDATED RECORD (2026-10-04). The shared tree's daemons can run code many
    commits behind the worktree's, and the orienting seat writes the record with its own code's
    schema. On 2026-10-04 origin's `validate` refused the shared record (an older `for_the_director`
    row shape), so every worktree `--release` stamped None, `hand_off_focus` read None as "do not
    refuse", and `bind-the-two-landed-unbound-lane-0-rows` was re-promoted and redrawn three times
    after it landed. Whether a record satisfies THIS checkout's schema says nothing about which
    orientation it is, so a record `read_direction` refuses still yields its `oriented_at`.
    """
    target = orientation_path() if path is None else path
    try:
        record = direction_mod.read_direction(target)
        if record is not None:
            return record.oriented_at.isoformat()
        import yaml
        raw = yaml.safe_load(target.read_text(encoding="utf-8"))
        stamp = direction_mod._iso(raw.get("oriented_at")) if isinstance(raw, dict) else None
        return stamp.isoformat() if stamp is not None else None
    except Exception:  # noqa: BLE001 - the draw must never go down for want of a timestamp
        return None


def _subject_named(text: str) -> list[str]:
    """The paths `text` asks to be CHANGED, counting files the prose names that git does not track.

    UNTRACKED IS THE COMMON CASE FOR THE SUBJECT, NOT AN EDGE: an item that asks for a new module
    names a file no tree holds yet, and `_path_roles` confirms only against `git ls-files`. So a
    prose token whose last segment carries a suffix is admitted as a path in its own right. A
    junk token admitted this way can only make the subject LARGER, and a larger subject can only
    turn a `prerequisite` back into `landed` -- the old reading -- never the reverse.
    """
    tokens = {tok.rstrip(".,;:)]}-`'\"") for tok in _NAMED_PATH.findall(text or "")}
    if not tokens:
        return []  # no path-shaped token, so nothing to confirm and no reason to ask git
    files = {t for t in tokens if "." in t.rsplit("/", 1)[-1].strip(".")}
    to_change, _mentioned = _path_roles(text or "", known=_tracked_files() | files)
    return to_change


def landing_event(focus_id: str, paths, text: str | None = None) -> str:
    """`"landed"`, or `"prerequisite"` when the commit touches NONE of the paths the item asks to
    be changed.

    THE DEFECT (2026-12-11). The tick that drew `ep5-driver-in-the-tree-and-the-next-pair-queued`
    landed a prerequisite -- `0694921c7`, the coupled gap ledger refill the driver's landing
    attempt needed -- and `--landed` recorded it as the item's landing, while the driver itself
    (`tools/ep5_value_pair.py`) sat refused and untracked. The ledger read the item as done and the
    thesis test lost a stretch. A commit is a landing OF THIS ITEM only if it touches something the
    item asked to be changed.

    NO EVIDENCE, NO NARROWING: prose that cannot be read, or that asks to change nothing this can
    resolve, keeps the old answer, `"landed"`. The demotion happens only where the prose names a
    subject and the commit provably missed all of it.
    """
    try:
        body = _item_text(focus_id) if text is None else text
        subject = set(_subject_named(body))
        if subject and not (subject & {str(p) for p in (paths or [])}):
            return "prerequisite"
    except Exception:
        pass
    return "landed"


def record_landing(focus_id: str, *, commit: str = "HEAD", path: Path | None = None,
                   claimed_at: float | None = None, since: str | None = None) -> list[str]:
    """Bind the paths a LANDED COMMIT touched to a Lane 0 claim. Returns the claim's full scope.

    This is what makes the delivery lane's deadline conditional instead of a timer. Call it
    immediately after each increment lands:

        python3 -m background.delivery_lane --landed <focus-id>

    WHAT THE CALLER CONTROLS IS ONLY *WHEN*. The paths come out of `git show`, so a tick cannot
    name a broad directory and be credited with four other lanes' commits — the 2026-08-21 hole.
    `claimed_at` is left untouched, so the deadline restarts from the commit's own timestamp via
    `seat_work_in_hand.last_progress`, not from the moment this was called.

    REFUSES, returning `[]` and writing nothing, when:
      * `focus_id` is not claimed — there is no deadline to inform;
      * the commit is unreadable or touched no files;
      * the commit is a HEARTBEAT — everything it touched is in the publisher's declared liveness
        surface, so it carries no work any claim could be credited with. See below;
      * the commit is NOT NEWER than the id's FIRST DRAW. On a first draw that is `claimed_at`
        and the rule is unchanged: an older commit is somebody else's work. On a RE-ISSUED claim
        it reaches back to when this id first became somebody's work, because the commit that
        satisfied it landed under the previous claim and is otherwise unbindable forever. It is
        still not a heartbeat: binding a commit older than `claimed_at` gives the deadline a
        subject without restarting it (`seat_work_in_hand.last_progress` takes the max), so the
        claim is swept on schedule anyway if this tick lands nothing of its own.

    THE COMMIT IS IMPLICIT AND THAT IS WHY THE HEARTBEAT REFUSAL BELONGS HERE (2026-09-21). Every
    documented call is the bare `--landed <id>` above, whose `--commit` default is `HEAD` -- so
    what gets bound is whatever HEAD happens to be at the instant the tick remembers to run it,
    and 28 of the last 200 HEADs on this record are pure liveness republishes. A tick that lands
    real work, then runs this one republish later, binds the republish's paths and restarts its
    deadline from the republish's timestamp: a claim credited for work it did not do, in the one
    direction that never recovers, because a swept row is redrawn and a credited row is not.

    REFUSING THE IMPLICIT COMMIT OUTRIGHT WAS THE OTHER CANDIDATE AND IS REJECTED. `HEAD` is the
    only spelling the executor's own instructions to an isolated turn give, and `--landed` with no
    commit is what every tick in the machine runs; making that a refusal would silence the ledger
    for every caller in order to close a hole that only the heartbeat class actually walks through.
    The heartbeat rule is narrower, keyed to the property (does this commit carry work?) rather
    than to how the caller spelt it, and catches the explicit `--commit <a-republish-sha>` too.

    IT IS THE SAME RULE THE READER HAS HAD SINCE 2026-09-19, through the same predicate
    (`_is_liveness_only`) and the same declaration. What it is NOT is the same QUESTION: the reader
    judges a commit's INTERSECTION with the claim's named paths, because there it is choosing among
    commits that already touched them. Here there is no intersection to take -- the caller has
    named a commit, not a claim's paths -- so it judges the whole commit, which is the stricter and
    safer side: a republish is refused, and a 52-file commit that happens to include the heartbeat
    is still a landing.

    AN UNREADABLE DECLARATION REFUSES THE BIND, via the `except` below. That is deliberate and is
    the same three-valued discipline the reader takes: nothing can be SHOWN to carry work, and the
    flattering reading -- "then nothing is liveness, so credit it" -- is the fail-open arriving
    through the check's own failure. The cost is one unbound increment and a sweep; the cost the
    other way is a permanent false credit.

    Never raises: it is called from a tick that has just committed, and losing the binding is a
    false alarm 100 minutes later, while raising would lose the tick.
    """
    try:
        store = path or CLAIMS_FILE
        # EITHER SPELLING REACHES THE ONE CLAIM (2026-09-16). The id printed in the doorbell's own
        # bind instruction and the id the dispatch registered were not always the same string, so
        # this resolves before it reads. It can only ever return a row the store already holds:
        # binding still refuses on an unknown id, and still writes nothing.
        focus_id = resolve_claim_id(focus_id, path=store) or focus_id
        rec = claims_mod._load(store).get(focus_id)
        if not isinstance(rec, dict):
            return []
        when, paths = _commit_facts(commit, since)
        if not paths:
            return []
        if _is_liveness_only(paths, _liveness_surface_or_raise() | _seat_record_surface()):
            return []
        if claimed_at is None:
            # Pin a claim the ledger predates (it was drawn before this ledger existed, or by a
            # path other than `draw`) at its own `claimed_at`, so it is treated as a first draw
            # now and can be credited normally when it is re-issued.
            record_draw(focus_id, float(rec.get("claimed_at", 0)), path=store)
            first_drawn = _binding_instant(focus_id, rec, store)
        else:
            first_drawn = float(claimed_at)
        if when <= first_drawn:
            return []
        bound = claims_mod.bind_paths(focus_id, paths, path=store)
        # AN ESTABLISHED EQUIVALENCE, NOT A LOAD-BEARING GUARD, and it is recorded as one because
        # the flattering reading was available: mutating `if bound:` to `if True:` does not fail
        # any control, and the reason is that every way `bind_paths` can answer `[]` is already
        # refused above (unclaimed id, unreadable commit, no paths, commit older than the first
        # draw). It is kept as the structural coupling -- evidence is written by the write that
        # succeeded, never beside it -- so a future refusal added INSIDE `bind_paths` cannot leave
        # a tombstone for a binding that did not happen.
        if bound:
            # A PREREQUISITE KEEPS THE CLAIM ALIVE AND LEAVES NO LANDING TOMBSTONE. The binding
            # above restarts the deadline -- the tick is working -- but the tombstone is what every
            # later reader takes for "this item landed", so a commit that missed the item's whole
            # subject must not write it. See `landing_event`.
            event = landing_event(focus_id, paths)
            # THIS COMMIT's paths, not the claim's accumulated scope. The tombstone answers "what
            # moved on this landing", and the accumulated scope would answer "what has ever moved",
            # which is the across-turns fail-open a per-turn reader must not inherit.
            if event == "landed":
                _remember_landing(focus_id, when, paths, store)
            try:
                from tools import work_cost_estimate as cost
                cost.record({"event": event, "id": focus_id, "at": when, "commit": commit},
                            _cost_ledger(store))
            except Exception:
                pass
        return bound
    except Exception:
        return []


def note_landing_under(focus_id: str, other_id: str, *, path: Path | None = None) -> str:
    """Credit `focus_id`'s draw with the landing already bound to `other_id`. "" on success.

    THE DEFECT, measured 2026-09-07 on the live ledger. Two items were drawn separately, worked
    together, and landed in ONE commit under a THIRD id --
    `two-of-three-drawn-focus-items-were-finished-and-never-left-the-working-tree`. `ee3498cc0`
    carried both repairs and reached origin. The two rows that were actually DRAWN still read
    `first_drawn_at` populated, `last_landing_at` null, so `drawn_without_landing` named them to
    every orientation as work nobody had done, under a heading that tells the next seat to check
    `git status` before starting anything new. There was no route to say otherwise:
    `record_landing` refuses an id whose claim was swept, and by 100 minutes after the draw every
    such id's claim HAS been swept, so the one shape that produces this -- finish late, land under
    a name that reads better -- is the one shape that can never be recorded.

    TWO STORES, AND THE REFUSAL BELONGED TO ONLY ONE OF THEM. "It is NOT CLAIMED" is correct about
    the CLAIMS store: there is no deadline left to inform, and inventing one would be a heartbeat.
    It is not correct about the DRAW LEDGER, which is a record of what was handed out and what
    came of it, survives release by construction (`_remember_landing`), and is the store the
    orientation actually reads. This writes only the second one, and deliberately takes no claim,
    restarts no deadline, and returns nothing to the pool.

    IT IS NOT A FREE ERASER, and the guards are the whole reason it can be trusted to remove a row
    from the seat's most urgent list. Each refuses and NAMES ITSELF:

      * `focus_id` was never drawn -- there is no row, so there is nothing this could be about;
      * `other_id` is `focus_id` -- self-credit is `--landed`'s job and the fail-open shape here;
      * `other_id` holds no landing -- a row cannot lend what it does not have, which is what
        makes this a JOIN between two facts on disk rather than an assertion by the caller;
      * that landing is not NEWER than `focus_id`'s first draw -- older work is somebody else's,
        the same rule and the same reason as `record_landing`.

    The caller therefore controls only WHICH pair, and both halves must already be true in the
    ledger. `landed_under` is written beside the credited instant, so the row carries the one-line
    reason it has no landing of its own and a reader can always get back to the commit.

    Never raises, and an unwritable ledger reads as a refusal rather than a success: the caller is
    about to print this, and a silent success over a store that did not change is the one answer
    that would train the next seat to stop checking.
    """
    try:
        ledger_path = _ledger_path(path or CLAIMS_FILE)
        with claims_mod._exclusive(ledger_path):
            ledger = claims_mod._load(ledger_path)
            row = ledger.get(focus_id)
            if not isinstance(row, dict):
                return (f"{focus_id} was never drawn -- the ledger has no row for it, so there is no "
                        f"draw for a landing to reach")
            if other_id == focus_id:
                return ("an id cannot lend itself a landing -- use `--landed` for work that landed "
                        "under this id's own name")
            lender = ledger.get(other_id)
            if not isinstance(lender, dict):
                return f"{other_id} was never drawn -- the ledger has no row for it to lend from"
            when = float(lender.get("last_landing_at") or 0.0)
            if when <= 0.0:
                return (f"{other_id} holds NO landing to lend -- nothing is bound to it, so there is "
                        f"no commit this row could be credited with")
            first_drawn = float(row.get("first_drawn_at") or 0.0)
            if when <= first_drawn:
                return (f"{other_id}'s landing is not newer than {focus_id}'s first draw -- work that "
                        f"predates the draw is somebody else's, the same rule as `--landed`")
            row["last_landing_at"] = when
            row["last_landing_paths"] = sorted(str(p) for p in (lender.get("last_landing_paths") or []))
            # THE ONE-LINE REASON, ON THE ROW. Without it the credited row is indistinguishable from a
            # row that landed under its own name, and the next reader auditing why an item vanished
            # from the missed list has nothing to follow. It is written by the write that succeeded,
            # never beside it.
            row["landed_under"] = str(other_id)
            ledger[focus_id] = row
            claims_mod._save(ledger, ledger_path)
        return ""
    except Exception as exc:  # noqa: BLE001 - the caller prints this; a silent success is worse
        return f"the draw ledger could not be written: {exc}"


#: A commit id cited in a focus item's prose. Seven is the short-hash floor this project's messages
#: use; forty is a full sha. The pattern is deliberately loose because it is only a CANDIDATE
#: filter -- every token it catches must then resolve to a real commit in `_cited_commits`, so an
#: ordinary hex-looking word ("deadbeef", a tree id, a hash inside a filename) costs one cheap
#: `cat-file` and is dropped.
_CITED_COMMIT = re.compile(r"\b[0-9a-f]{7,40}\b")


def _cited_commits(text: str) -> list[str]:
    """The tokens in `text` git confirms are commits here, in first-seen order, deduplicated.

    `_git` returns the empty string on success and None on failure, so the test is `is not None`.
    Truthiness would be wrong in the flattering direction: `cat-file -e` prints nothing when the
    object EXISTS, so `if _git(...)` reads every real commit as absent and this whole check would
    silently never fire.
    """
    out = []
    for tok in dict.fromkeys(_CITED_COMMIT.findall(text or "")):
        if _git("cat-file", "-e", tok + "^{commit}") is not None:
            out.append(tok)
    return out


def premise_note(item: dict) -> str:
    """A line for the doorbell when every commit an item cites has already reached origin, else "".

    THE DEFECT (2026-09-05, measured on this lane's own draw). An item was handed over saying *"Five
    commits of real work -- 88d493ac9, 7b3134f86, 5b4e5602e, f459f9895, aab6fb990 -- are stuck
    behind it and publishing stays wedged"*. Merge `f81333756` closed that fork at 06:03:34; the
    draw was at ~09:05. All five were ancestors of `origin/main` three hours before the tick read
    the sentence, and nothing said so. It is the third instance of the class in three days -- see
    the 09-03 re-offered reconciliation and the 09-05 "both reasons had expired" finding -- and each
    one spent a seat turn re-deriving that the work was already done.

    IT ANNOTATES AND NEVER SUPPRESSES, and that is the whole design. A cited commit is not always a
    premise: items also cite commits as CONTEXT ("the repair landed in `abc123`, now extend it"),
    where being on origin is expected rather than spent. A filter would drop that work silently,
    which is `draw`'s six-day walkover again. A note costs one line and leaves the judgement where
    it belongs.

    ONLY WHEN **ALL** OF THEM HAVE ARRIVED, which is keyed to the property and not to today's five:
    the property is "nothing this item points at is still outstanding". A mixture of landed and
    unlanded ids is exactly the context-citation shape above, and is not a spent premise.

    IT READS `what + why` AND NOT `_ITEM_PROSE_KEYS`, AND THAT IS DELIBERATE -- do not "finish"
    the 2026-09-22 widening by copying it here. `path_note` was widened to the canonical tuple that
    day because 54 live entries named a tracked PATH in `done_means`/`note` and nowhere else. The
    same change here is wrong, and it was measured rather than argued: `what`/`why` is where an item
    states what it DEPENDS ON, while `done_means`/`note` is where it states CRITERIA, ANCHORS and
    COMPLETION MARKERS. All eleven live entries citing a sha only in those fields cite one of those
    three -- *"Parts TWO and THREE are DISCHARGED in commit 96ec173c0"*, *"closed in 37138c44f"*,
    *"12 unjudged strings at 9e9f4d994"*, *"producing_commit must read a178b56d6"*.

    A COMPLETION MARKER HAS ARRIVED BY DEFINITION, so folding it into `all arrived` makes the
    condition trivially true and publishes "the work may have landed already, release the claim"
    over an item whose work has not started -- the exact false positive the paragraph above
    designs against, hitting hardest on the six live entries that cite nothing in `what`/`why` and
    are correctly silent today. The flip count says the opposite (6 gained against 1 lost) and it
    is the wrong ruler: those are verdict FLIPS, not correct verdicts, and all six gains are false.
    Guarded by `test_PREMISE_NOTE_STAYS_ON_WHAT_AND_WHY_AND_MUST_NOT_BE_WIDENED_WITH_THE_PATH_DOORS`.

    NEVER RAISES, and an unanswerable git yields "" -- no note, i.e. the behaviour before this
    existed. That is the fail-OPEN direction and it is chosen for the reason `_retired_ids` gives:
    a missing annotation is visible to the tick that then does the work anyway, where an item
    withheld because git hiccuped is visible to nobody. `merge-base --is-ancestor` cannot
    distinguish "not an ancestor" from "git errored" -- both are None -- and both land here as
    NOT-arrived, which keeps the silence on the same side.
    """
    try:
        text = "{} {}".format(item.get("what") or "", item.get("why") or "")
        cited = _cited_commits(text)
        if not cited:
            return ""
        arrived = [s for s in cited
                   if _git("merge-base", "--is-ancestor", s, "origin/main") is not None]
        if len(arrived) != len(cited):
            return ""
        return (
            "PREMISE CHECK (git, run at draw time): all {n} commit id(s) this item cites -- {ids} "
            "-- are ALREADY ancestors of origin/main. The work may have landed by another route "
            "since the item was written. RE-MEASURE THE PREMISE BEFORE STARTING; if it is spent, "
            "say so in docs/staging/ and release the claim rather than doing the work twice. "
        ).format(n=len(cited), ids=", ".join(cited))
    except Exception:
        return ""


#: A pre-registration a work item names, captured as its SUBJECT STEM -- the words between the
#: prefix and the trailing date. The stem is what a result shares with its prereg; the dates differ
#: whenever the run finishes the day after it was registered, which is the ordinary case.
_PREREG_NAME = re.compile(r"SEAT_PREREG_([A-Z0-9_]+?)_\d{4}-\d{2}-\d{2}\.md")


def prereg_result(text: str, written_at: float = 0.0) -> dict | None:
    """`{"commit", "path", "prereg"}` when a prereg `text` names already has its result on origin.

    THE DEFECT (2026-09-28). Every prereg-then-result arc names the PREREG, and the prereg is the
    one file that does not change when the work is done -- the result lands beside it under a new
    name. So `premise_note` (which reads cited shas) and `landed_since_note` (which reads this
    row's paths) are both blind to it, and the draw re-issues finished grading.
    `grade-the-balance-rule-two-state-diff-against-the-cefd2c04a-baseline` was written 22:48,
    its `SEAT_RESULT_THE_TWO_STATE_DIFF_RERUN_...` landed in `7dc8f150d` at 03:57, and it was
    handed to a worker tick at 04:27.

    THE JOIN IS THE SUBJECT STEM, EXACTLY, ANY DATE, AND ONLY ON ORIGIN. Many results are named
    for their OUTCOME rather than their question, and those do not match -- that is the direction
    that keeps an item handed out, so a miss costs a tick and never silences work. The commit
    named is the one that FIRST put a result at that stem on origin/main.

    A RESULT OLDER THAN THE ITEM IS CONTEXT, NOT A SPENT PREMISE. An item written after the result
    landed was written with the result in view -- "the prereg's bet was refuted, now repair X" --
    and suppressing it would be the context-citation false positive `premise_note` designs
    against. With no written instant the result alone decides.

    NEVER RAISES; an unanswerable git is None, i.e. the item is handed out as before.
    """
    try:
        for stem in dict.fromkeys(_PREREG_NAME.findall(text or "")):
            out = _git("log", "--format=%H %ct", "origin/main", "--",
                       f"docs/staging/*SEAT_RESULT_{stem}_*.md")
            lines = (out or "").strip().splitlines()
            if not lines:
                continue
            sha, when = lines[-1].split()
            if written_at and float(when) < float(written_at):
                continue
            names = _git("show", "--name-only", "--format=", sha) or ""
            path = next((p for p in names.splitlines() if f"SEAT_RESULT_{stem}_" in p), "")
            return {"commit": sha, "path": path, "prereg": stem, "at": float(when)}
    except Exception:
        return None
    return None


def _landed_result(stem: str) -> tuple[str, str] | None:
    """(path, commit) of the OLDEST commit on origin/main that added a `SEAT_RESULT_<stem>_*.md`
    anywhere under docs/staging, or None. Any date, any room: results are archived to `done/`, and
    the archive move is itself an add, which is why the OLDEST add is the one named."""
    out = _git("log", "origin/main", "--reverse", "--diff-filter=A", "--format=%x00%H",
               "--name-only", "--",
               f":(glob)docs/staging/**/SEAT_RESULT_{stem}_[0-9]*.md")
    if not out:
        return None
    for chunk in out.split("\0"):
        lines = [ln.strip() for ln in chunk.splitlines() if ln.strip()]
        if len(lines) >= 2:
            return lines[1], lines[0][:9]
    return None


def result_note(item: dict) -> str:
    """A line for the doorbell when a pre-registration this item names already has its RESULT on
    origin/main, else "". Names the result's commit, which is the evidence `--premise-spent` wants.

    THE DEFECT (2026-09-28). `grade-the-balance-rule-two-state-diff-against-the-cefd2c04a-baseline`
    was handed out at 04:27; `7dc8f150d` had landed its graded result,
    `SEAT_RESULT_THE_TWO_STATE_DIFF_RERUN_UNDER_THE_BALANCE_AT_CLOSE_RULE_2026-09-28.md`, at 02:57.
    Every prereg-then-result arc names the PREREG, and the prereg is the one file that does not
    change when the grading is done -- so `landed_since_note` sees nothing on the item's paths,
    `premise_note` sees only context shas, and a worker tick is spent re-deriving a finished grade.

    IT ANNOTATES AND DOES NOT WITHHOLD, AND THE COUNTER-EXAMPLE WAS IN THE SAME STORE THAT DAY. The
    item asking for this said "treat it as premise_spent". But
    `the-stranded-balance-rule-run-graded-and-the-c1-bracket-run-at-one-commit` names the SAME
    prereg and asks for the grading AND a three-run C1 bracket after it; a draw-time filter keyed
    to "the result landed" would have swallowed the bracket, which is the thesis step. The grading
    half of an item is spent by the result; whether the rest is, only a reader can say. So this is
    the strongest voice the note can carry -- a named commit and the exact disposition command --
    and never a filter, for `premise_note`'s reason.

    WHAT/WHY ONLY, for `premise_note`'s reason: `done_means` is where an item names its own OUTPUT,
    and "a SEAT_RESULT_ beside SEAT_PREREG_X" there is a completion marker, not a dependency.

    NEVER RAISES; an unanswerable git is "" (no note), the fail-open direction every note here takes.
    """
    try:
        text = "{} {}".format(item.get("what") or "", item.get("why") or "")
        hits = []
        for stem in dict.fromkeys(_PREREG_NAME.findall(text)):
            found = _landed_result(stem)
            if found:
                hits.append((stem, found[0], found[1]))
        if not hits:
            return ""
        shown = "; ".join(f"SEAT_PREREG_{stem} has its result `{rpath}` on origin/main in {sha}"
                          for stem, rpath, sha in hits)
        return (
            "RESULT CHECK (git, run at draw time): {shown}. A pre-registration does not change when "
            "its grading is done, so nothing else here can see this. IF THIS ITEM'S WORK IS THAT "
            "GRADING, IT IS SPENT: python3 -m background.delivery_lane --premise-spent {fid} {sha} "
            "'<the result that graded it>' and release the claim. If it asks for more than the "
            "grading, do only the rest. "
        ).format(shown=shown, fid=item.get("id") or "<id>", sha=hits[0][2])
    except Exception:
        return ""


def landed_since_note(item: dict, *, now: float | None = None,
                      path: Path | None = None) -> str:
    """A line for the doorbell when git shows work on this item's own paths since it was last
    accounted for, else "". The `_landed_unbound` join, asked on the way IN.

    THE OTHER HALF OF THE 2026-09-24 DEFECT. `_landed_unbound` already runs rev-list/diff over a
    row's named paths to answer *"work landed here and nothing bound it"* — but only on the way
    OUT, over a CLOSED window, in `_disposition`. Nothing asked it on the way in, so the cost of a
    row whose work is already in a ref is a WHOLE WORKER TICK, and the truth arrives afterwards.
    `8379e8e0e` made `--landed` admit when a bind cannot settle its window; that tells the truth
    after the waste. This is the waste itself.

    MEASURED, NOT ARGUED. `the-refuted-bill-stress-knee-is-unbounded-beside-a-saturating-size-term`
    landed at `3b01193a8` on 2026-09-23 17:54 — bound, in the ledger, `last_landing_at` written
    from the commit's own `%ct` — and was handed to a fresh worker tick at 2026-09-24 11:36:32,
    17.7 hours later, with no check of any kind. `premise_note` could not see it: that reading
    re-measures commit ids the item's PROSE cites, and this item's prose cited no sha. The fact was
    in git and in this module's own ledger the whole time, and the only reader that asks for it
    runs 100 minutes after the tick it would have saved.

    TWO VOICES, AND THEY ARE NOT EQUALS. The CREDITED landing — a hit at exactly the instant this
    row's own `last_landing_at` holds — is the strong one: this lane recorded that commit against
    this id itself, so the claim that it is about this item needs no inference at all. It is the
    measured instance, and the reference IS that instant, so the landing is the FIRST hit rather
    than an excluded one. Everything else is reported as MOVEMENT with a count: these files changed
    under you, newest first, go and look.

    IT DOES NOT SPLIT THE MOVEMENT BY OWNERSHIP, AND THAT IS A REFUSAL RATHER THAN AN OMISSION —
    do not "finish" this by reaching for `_bound_by` the way the closed-window readings do. It was
    written that way first and the numbers killed it. `_bound_instants` only knows commits THIS
    LANE bound to one of its own rows, which is a few hundred out of every commit in the tree, so
    over a multi-hour reference span `unbound` is not "loose work nobody owns" — it is very nearly
    "a commit". Measured 2026-09-24 over the live ledger's 336 rows with a landing inside git's
    14-day horizon: 222 fired, and `unbound` appeared in 200 of them. A label that is true of
    almost every hit discriminates nothing and reads as though it discriminates a great deal, which
    is this project's most expensive recurring shape. The split is SOUND where `_landed_unbound`
    applies it — a ~100-minute window on the claim's own subject paths, where a commit really is
    likely to be the claim's work — and it does not survive being carried to this window.

    IT ANNOTATES AND NEVER REFUSES, and the item that asked for it said so in those words. A false
    positive here silences real work, and this join fires on paths several lanes commit into every
    hour — `background/delivery_lane.py` is its own most-worked file. So it is fail-open like every
    other reader in this module: a note the tick re-measures first, exactly the shape the PREMISE
    CHECK block already has, and never a filter. The measured cost of being wrong in the other
    direction is `draw`'s six-day walkover.

    NO LEDGER ROW MEANS NO NOTE AND NO GIT, which is not an optimisation but the honest answer: a
    FIRST draw cannot have been wasted on finished work, because nothing has happened to this item
    yet. It also keeps the supervisor's ~2-minute `draw(claim=False)` read free of a `git log` for
    the common case.

    ONE SHA PER VOICE. The reference can be days old on a row drawn repeatedly without landing, and
    a doorbell that lists thirty commits is one a tick skips. Each voice names its newest hit and
    counts the rest, which is enough for one `git show` to settle it.

    NEVER RAISES, and an unanswerable git yields "" — the behaviour before this existed, and the
    same direction `premise_note` argues for at length: a missing annotation is visible to the tick
    that then does the work anyway, where an item withheld because git hiccuped is visible to
    nobody.
    """
    try:
        focus_id = str(item.get("id") or "")
        if not focus_id:
            return ""
        store = path or CLAIMS_FILE
        ledger = claims_mod._load(_ledger_path(store))
        row = ledger.get(focus_id)
        if not isinstance(row, dict):
            return ""
        # THE REFERENCE IS THE LAST INSTANT THIS ROW WAS ACCOUNTED FOR. A landing is that instant
        # when there is one -- and it is INCLUSIVE, so the landing itself is the first hit, which
        # is the whole measured instance. With nothing bound, the item has been accounted for only
        # by being handed out, so the first draw is the edge. Only 22 of 400 live rows take that
        # second branch, so the fallback is the rare case and not the one the note is shaped by.
        landed_at = float(row.get("last_landing_at") or 0.0)
        since = landed_at or float(row.get("first_drawn_at") or 0.0)
        if since <= 0.0:
            return ""
        _paths, hits, _liveness = _window_hits(focus_id, row, since,
                                               until=float(now if now is not None else time.time()))
        if not hits:
            return ""
        # THE CREDITED LANDING IS IDENTIFIED BY ITS INSTANT AND NOT THROUGH `_bound_by`.
        # `_remember_landing` stores the commit's own `%ct`, which is the same field `_window_hits`
        # reads back, so this equality IS the binding -- no whole-ledger scan, and nothing that can
        # drift from the row it is about. Guarded by `landed_at` so a row with no landing cannot
        # match its own `first_drawn_at` against a commit that merely shares the second.
        credited = [h for h in hits if landed_at and h[1] == landed_at]
        moved = [h for h in hits if not (landed_at and h[1] == landed_at)]
        # A VOICE IS BUILT ONLY WHEN IT HAS MEMBERS. `_hit_phrase` takes the `max` of what it is
        # given and an empty voice is the COMMON case -- most rows reach one of the two. Formatting
        # both up front and filtering afterwards raises on every ordinary note, and this function's
        # own `except` would have swallowed it into permanent silence.
        said = [voice.format(_hit_phrase(group)) for voice, group in (
            ("THIS ITEM IS ALREADY CREDITED WITH A LANDING -- {}", credited),
            ("its subject paths have moved since: {}", moved),
        ) if group]
        return (
            "LANDING CHECK (git, run at draw time): measured against this row's own reference of "
            "{when} -- {said}. RE-MEASURE BEFORE YOU BUILD: read those commits first and decide "
            "whether what you are being asked for still needs doing. If it is done, take the "
            "disposition rather than the work -- `--premise-spent {key} <sha> <reason>` then "
            "`--release {key}` -- and say so in docs/staging/. If it is genuinely still owed, "
            "carry on: this is a note, not a refusal. "
        ).format(when=_stamp(since), said="; ".join(said), key=focus_id)
    except Exception:
        return ""


def _hit_phrase(hits: list[tuple]) -> str:
    """`<sha> "<subject>" at <stamp>` for the NEWEST hit of a voice, plus a count of the rest.

    NEWEST RATHER THAN FIRST, and that is the opposite of `_landed_unbound`'s choice on purpose.
    That reading looks backwards at a closed window and takes the earliest landing as the one the
    claim produced. This one looks at everything between the reference and now, and the commit a
    reader wants to open first is the most recent state of the subject, not the oldest.
    """
    sha, when, subject, _touched = max(hits, key=lambda h: h[1])
    more = " (+{} more)".format(len(hits) - 1) if len(hits) > 1 else ""
    return "{} \"{}\" at {}{}".format(sha[:9], subject.strip()[:80], _stamp(when), more)


def _stamp(when: float) -> str:
    """A local `YYYY-MM-DD HH:MM` for a commit instant, or the bare epoch if it will not format.

    The reader is comparing this against a draw they can see the clock for, so a bare epoch is a
    fact they cannot use. The fallback keeps the note rather than losing it to a formatting error.
    """
    try:
        return datetime.datetime.fromtimestamp(float(when)).strftime("%Y-%m-%d %H:%M")
    except (ValueError, OSError, OverflowError):
        return "@{:.0f}".format(when)


#: A token in a work id. Two characters minimum: a single character is never distinctive and the
#: decimal in `...-p6s-2.45-percent` would otherwise contribute a bare `2` to every comparison.
_SUBJECT_TOKEN = re.compile(r"[a-z0-9]{2,}")

#: How much of the draw ledger may use a token before it stops being evidence of a shared subject,
#: as a SHARE of the remembered draws rather than a count -- the vocabulary grows with the ledger,
#: so a fixed count would slowly turn every ordinary word into a rival signal.
#:
#: ORIGIN: measured 2026-09-17 over the live ledger's 357 ids, all 63,546 pairs. At 1% (a ceiling
#: of 3 ids) the rule fires on 31 pairs -- 0.049% -- and the 2026-09-17 collision this exists for
#: is one of them, sharing `23`, `era5` and `pull`. Reading the 31: every one names work a reader
#: would call the same subject. It is not tuned to that pair; it is the point where "words almost
#: nothing else here uses" stops meaning anything.
_DISTINCTIVE_SHARE = 0.01

#: The ceiling never falls below this, or a young ledger would call every token distinctive. Two
#: is the floor that still admits the shape being looked for: both ids are usually IN the ledger,
#: so a token they share already has a count of two before anything else uses it.
_DISTINCTIVE_FLOOR = 2

#: How many distinctive tokens two ids must share. Measured 2026-09-17 over the same live ledger as
#: `_DISTINCTIVE_SHARE`: one token fires on 456 of the 63,903 pairs (0.714%), two on 31 (0.049%),
#: three on 10. One is a coincidence at fifteen times the volume, and volume is what trains a reader
#: to skip the line; two is the smallest number that says the ids agree about more than their topic.
#:
#: IT DOES NOT EXCLUDE EVERY SAME-SUBJECT PAIR, and an earlier draft of this comment claimed it did
#: -- it named the 09-05 `resume-the-era5-pull-for-the-last-31-weather-cells` as work two would let
#: through, and two does not: that id shares `era5` AND `pull` with both 09-17 ids and fires against
#: each. Corrected here beside the constant rather than quietly, because the flattering reading is
#: the one that gets believed. The firing is right anyway for `rival_note`'s reason -- this
#: annotates and never refuses, and a reader with both claims' prose can tell those three apart in
#: a sentence. A threshold that had to be RIGHT about which is the one this deliberately is not.
_RIVAL_TOKEN_COUNT = 2

#: Below this many remembered draws, "rare across the ledger" is not established and the subject
#: leg returns nothing. An empty or truncated ledger gives EVERY token a count of zero, which
#: would make every pair of ids rivals -- the noise direction, and the one that trains a reader to
#: skip the line. The path leg is unaffected and still runs.
_VOCABULARY_FLOOR = 40


def _subject_tokens(text: str) -> set[str]:
    """The lowercase word-and-number tokens of `text`. Set, because repetition is not evidence."""
    return set(_SUBJECT_TOKEN.findall((text or "").lower()))


def _ledger_vocabulary(path: Path | None = None) -> tuple[dict[str, int], int]:
    """`({token: how many drawn ids use it}, how many ids were counted)`, or `({}, 0)`.

    COUNTED OVER IDS AND NOT OVER THE ITEMS' PROSE, deliberately. The rarity ceiling below is
    applied to tokens of an id, so the population it is measured against has to be ids too. Mixing
    in `what`/`why` would count a word once per sentence that uses it and compare that against a
    ceiling derived from a per-id count -- two different quantities either side of one `<=`, which
    is the "before dividing two numbers, say what each one counts" shape.
    """
    try:
        ledger = claims_mod._load(_ledger_path(path or CLAIMS_FILE))
    except Exception:  # noqa: BLE001 - an unreadable ledger must not take the draw down
        return ({}, 0)
    if not isinstance(ledger, dict):
        return ({}, 0)
    ids = [k for k in ledger if isinstance(k, str)]
    counts: dict[str, int] = {}
    for work_id in ids:
        for token in _subject_tokens(work_id):
            counts[token] = counts.get(token, 0) + 1
    return (counts, len(ids))


def _distinctive_shared(left: str, right: str, counts: dict[str, int], population: int) -> list[str]:
    """The tokens two ids share that almost nothing else in the ledger uses. Sorted, possibly []."""
    if population < _VOCABULARY_FLOOR:
        return []
    ceiling = max(_DISTINCTIVE_FLOOR, int(population * _DISTINCTIVE_SHARE))
    return sorted(t for t in _subject_tokens(left) & _subject_tokens(right)
                  if counts.get(t, 0) <= ceiling)


def _item_prose(item: dict) -> str:
    """The item's own words, for path extraction. NOT the composed doorbell — `doorbell` calls the
    rival check, so reading the doorbell here would be a cycle."""
    return " ".join(str(item.get(k) or "")
                    for k in ("id", "what", "why", "done_means", "note"))


def claim_stores() -> list[tuple[Path, float]]:
    """Every claim store with its own deadline. BOTH, for `overlapping_claims`' reason: the two
    writers claim in different files, and the pair that collided on 2026-08-31 was one item held by
    a tick and the other by a session.

    THIS LANE'S OWN STORE IS FIRST and two readers depend on the order -- `rival_claims` takes its
    rarity vocabulary from it, and takes it as the store the draw claimed in.

    PUBLIC SINCE 2026-09-18, because the pairing gained a second module's caller. It was private
    while only `rival_claims` read it, and in that time `seat_work_in_hand.overlapping_claims` read
    the same two stores with ONE deadline -- this lane's claims released on the interactive seat's
    clock. Two copies of "which stores exist", one of them carrying the deadlines and one not, is
    how a constant gets to be decorative; there is now one copy and it carries them.
    """
    return [(CLAIMS_FILE, float(CLAIM_STALE_SECONDS)),
            (claims_mod.CLAIMS_FILE, float(claims_mod.STALE_AFTER_SECONDS))]


def rival_claims(item: dict, *, now: float | None = None,
                 stores: list[tuple[Path, float]] | None = None) -> dict[str, list[str]]:
    """`{another live claim's id: why it may be this item under another name}`. `{}` when none.

    TWO LEGS, AND THEY ANSWER AT DIFFERENT AGES OF A CLAIM.

      * SUBJECT. Two ids that share two or more words almost nothing else in the draw ledger uses.
        This is the leg that works at the moment of the collision, when NEITHER claim has landed
        anything and so neither has a path bound to it.
      * PATHS. A file this item's prose names that another live claim already holds — either bound
        by a landing (`paths`) or extracted from its own prose at its draw (`named_paths`).
        Shared-by-design rooms are dropped by `claims_mod._informative`: `docs/staging/` overlap is
        traffic, and reporting it would train every reader to skip this line.

    NEITHER LEG SWEEPS. `claims_mod.overlapping_claims` is the nearest existing organ and it does
    one thing this must not: it calls `sweep()`, which releases claims and files escalations. A
    read taken to compose a doorbell must not change what is claimed; a stale claim is instead
    excluded by reading `stale_claims`, which is the same measurement without the write. It also
    reads only `paths`, and at draw time the interesting half is `named_paths`.

    THE ITEM'S OWN CLAIM IS NOT A RIVAL, and both spellings of it are excluded — `draw()` claims
    before it composes, so by the time this runs the item is already in the store, and an id
    carrying a decimal still has a truncated twin in the store from before 2026-09-16.

    BUT ONLY IN THE STORE THE DRAW CLAIMED IN, which is the first (2026-09-18). `draw()` writes its
    claim into THIS lane's store and nowhere else, so a row under the same id in the OTHER store
    was put there by somebody else — and "somebody else is holding this exact piece of work" is the
    strongest rival statement this function can make, not the one case it should stay quiet about.
    It was the one case it stayed quiet about. The hole is not symmetric with `next_item`'s: that
    filters `held()` on this lane's store ALONE, so an interactive seat or a live `seat_executor`
    turn holding the id in `seat_work_in_hand`'s store is invisible to the draw, and this was the
    only instrument left that could have said so. Excluding by id across every store made the
    check blind exactly where the draw already was, which is the one place a second opinion is
    worth composing.
    """
    focus_id = str(item.get("id") or "")
    mine = {focus_id}
    truncated = _TRUNCATED_SPELLING.match(focus_id)
    if truncated:
        mine.add(truncated.group(0))

    others: dict[str, set[str]] = {}
    held_elsewhere: dict[str, list[str]] = {}
    paired = stores if stores is not None else claim_stores()
    own_store = paired[0][0] if paired else None
    for store, deadline in paired:
        try:
            rows = claims_mod._load(store)
            stale = {w for w, _rec, _idle in
                     claims_mod.stale_claims(path=store, now=now, stale_after=deadline)}
            ledger = claims_mod._load(_ledger_path(store))
        except Exception:  # noqa: BLE001 - one unreadable store must not blind the other
            continue
        if not isinstance(rows, dict):
            continue
        for work_id, rec in rows.items():
            if work_id in stale or not isinstance(rec, dict):
                continue
            if work_id in mine:
                # THE SAME ID, IN A STORE THIS DRAW DID NOT WRITE. Reported by NAME and not by the
                # word/path legs below: those two ask "might these be the same work", and this one
                # already knows they are. It carries the STORE rather than a pid because a claim
                # record has no holder field -- what is established is that the row exists and is
                # not stale, and the store says which writer puts rows there.
                if own_store is not None and store != own_store:
                    held_elsewhere.setdefault(work_id, []).append(
                        f"is ALREADY HELD under this very id in {store.name}, which this draw "
                        "does not write -- another writer has it in hand right now")
                continue
            known = set(rec.get("paths") or ())
            row = ledger.get(work_id) if isinstance(ledger, dict) else None
            if isinstance(row, dict):
                known |= set(row.get("named_paths") or ())
            others.setdefault(work_id, set()).update(str(p) for p in known)
    if not others:
        # THE SHORT CIRCUIT IS LOAD-BEARING, not a micro-optimisation: `_paths_named_in` shells out
        # to `git ls-files`, and `doorbell` is composed two or three times per draw. Nothing to
        # compare against means nothing to pay for, which is the ordinary case.
        #
        # `held_elsewhere` is returned THROUGH it: a same-id holder needs no vocabulary and no
        # `git ls-files`, and the commonest way to have one is to have nothing else to compare
        # against. Short-circuiting past it would have made the new leg unreachable in its own
        # ordinary case, which is this file's own R15 shape.
        return {k: sorted(v) for k, v in held_elsewhere.items()}

    # THE VOCABULARY COMES FROM THE FIRST STORE'S LEDGER, which is this lane's own. It is the
    # population the rarity ceiling was measured against, and passing `stores` has to move it too:
    # a check whose evidence store is swappable but whose vocabulary is not would grade synthetic
    # ids against the live ledger and call every one of them distinctive.
    vocabulary_store = paired[0][0]
    counts, population = _ledger_vocabulary(vocabulary_store)
    my_paths = {p for p in _paths_named_in(_item_prose(item)) if claims_mod._informative(p)}

    found: dict[str, list[str]] = {k: sorted(v) for k, v in held_elsewhere.items()}
    for work_id, their_paths in sorted(others.items()):
        reasons = []
        shared_words = _distinctive_shared(focus_id, work_id, counts, population)
        if len(shared_words) >= _RIVAL_TOKEN_COUNT:
            reasons.append("shares the distinctive words " + ", ".join(shared_words))
        shared_paths = sorted(my_paths & {p for p in their_paths
                                          if claims_mod._informative(p)})
        if shared_paths:
            reasons.append("already holds " + ", ".join(shared_paths)
                           + ", which this item names")
        if reasons:
            found.setdefault(work_id, []).extend(reasons)
    return found


def rival_note(item: dict, *, now: float | None = None,
               stores: list[tuple[Path, float]] | None = None) -> str:
    """A line for the doorbell when another LIVE claim may be this item under another name, else "".

    THE DEFECT (2026-09-17, measured on this lane's own two draws). `era5-pull-the-last-23-cells-
    in-two-passes-an-hour-apart` and `era5-pull-the-last-23-in-book-weather-cells-after-the-quota-
    resets` were drawn concurrently against the same 23 cells. The rival landed `7d9eabe49` at
    07:24 and this seat re-derived the same premise from a two-commit-stale worktree minutes later.
    Two full seat turns on one piece of work, and it happened twice in two days.

    THE DISPOSITION HALF ALREADY WORKED. `--landed-under` credits one id with another's landing,
    and it correctly REFUSED here because the rival landed BEFORE the draw. Nothing looked at the
    DRAW, where it was still cheap: both items cited commits that were genuine ancestors, so
    `premise_note` had no question that would catch it. The tell that actually caught it was `ps`,
    read for an unrelated reason, which is not a mechanism.

    IT ANNOTATES AND NEVER REFUSES, for `premise_note`'s reason and one more of its own. Two live
    claims on one subject are often correct — a finding and its repair, a floor and the promotion
    waiting on it — and this lane's own history is a list of items that legitimately share a
    topic. A refusal would have to be right about which; a note only has to be worth reading, and
    it leaves the judgement with the reader who can see both claims' prose.

    NEVER RAISES, and an unanswerable store yields "" — no note, i.e. the behaviour before this
    existed. Same direction and same argument as `premise_note`: a missing annotation is visible
    to the tick that then does the work anyway, where a suppressed item is visible to nobody.
    """
    try:
        rivals = rival_claims(item, now=now, stores=stores)
        if not rivals:
            return ""
        named = "; ".join("`{}` ({})".format(work_id, " and ".join(reasons))
                          for work_id, reasons in sorted(rivals.items()))
        return (
            "DUPLICATE-WORK CHECK (live claims, run at draw time): {n} other live claim(s) may be "
            "this work under another name -- {named}. TWO IDS FOR ONE PIECE OF WORK COST TWO "
            "TURNS. BEFORE YOU BUILD, read that claim and decide whether it is this item: if it "
            "is, take the DISPOSITION instead of the work -- `--landed-under <this id> <that id>` "
            "when it has already landed, else `--release <this id>` -- and say which in "
            "docs/staging/. If it is genuinely different work on the same subject, carry on: this "
            "is a note, not a refusal. "
        ).format(n=len(rivals), named=named)
    except Exception:
        return ""


def successor_note(item: dict) -> str:
    """A line for the doorbell when THIS ITEM'S OWN TICK already wrote its continuation, else "".

    THE THIRD STORE, AND THE ONE THE OTHER TWO CANNOT SEE. `premise_note` asks git whether the
    work is already landed; `rival_note` asks the claims file whether somebody ELSE is doing it.
    Neither can answer the question that cost 2026-09-18's 16:43 draw: whether the tick that held
    this item has already done the part that mattered and written down what remains. That fact
    lives only in the continuation store, as `written_while_holding` -- see
    `seat_continuation.undeclared_successors` for the measurement and the near-miss.

    WHY THE PREDECESSOR IS THE DANGEROUS ONE. A continuation that launches a long detached job
    splits into two texts: the launcher ("re-run the floor NOW") and the reader ("the run is in
    flight; read it when it lands"). The reader gets the `DO NOT DRAW BEFORE` stamp, because the
    author is thinking about when the artefact exists. The LAUNCHER gets nothing -- and drawing the
    launcher a second time relaunches the job. `claim_dispatched` names two earlier instances of a
    detached multi-hour runner re-drawn inside its own shadow; this is the third, and the first
    where the claim machinery worked and the continuation store leaked instead.

    IT ANNOTATES AND NEVER REFUSES, for `rival_note`'s reason exactly: a tick may hand off
    genuinely new work while its own item stays worth doing, and only the two texts side by side
    can tell that from a continuation. The note carries both dispositions because the honest answer
    is usually `--release`, and a note that names no action gets read as commentary.

    NEVER RAISES, and an unanswerable store yields "" -- the behaviour before this existed. Same
    direction and same argument as its two siblings.
    """
    try:
        successors = seat_continuation.undeclared_successors(item.get("id"))
        if not successors:
            return ""
        named = "; ".join(
            "`{}` (\"{}\")".format(s.get("id"), str(s.get("what") or "").strip()[:220])
            for s in successors
        )
        return (
            "CONTINUATION CHECK (this item's own store, run at draw time): {n} live "
            "continuation(s) were written BY A TICK HOLDING THIS ITEM and do not declare they "
            "replace it -- {named}. READ THE SUCCESSOR BEFORE YOU BUILD. If it describes the rest "
            "of THIS work, the part you are being asked for is already done and its remainder is "
            "under that other id: take the disposition, not the work -- `--release {key}` -- and "
            "record in docs/staging/ that the successor now carries it. THIS MATTERS MOST WHEN "
            "THE WORK IS A LONG JOB: a successor saying a run is IN FLIGHT means re-running it "
            "launches a second copy over the same seeds. If it is genuinely separate work, carry "
            "on: this is a note, not a refusal. "
        ).format(n=len(successors), named=named, key=item.get("id"))
    except Exception:
        return ""


#: A path-shaped token in an item's prose. At least one `/`, because that is the one thing that
#: separates a repository path from a DOTTED MODULE NAME -- every item here carries
#: `python3 -m tools.surgical_land`, and a reader that took `tools.surgical_land` as a path would
#: grade the wrong half of this lane's own vocabulary. The class deliberately excludes the
#: backtick, comma, quote and bracket that wrap a path in prose; a trailing `.` or `)` that
#: survives is stripped by `_named_paths`, because a path ending a sentence must not eat its
#: full stop and then resolve to nothing.
_NAMED_PATH = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.-]*(?:/[A-Za-z0-9_.-]+)+")

#: How many named paths one note will grade. A bound is needed -- the doorbell is a prompt and an
#: item naming sixty paths would bury the work it is asking for -- and the count of what was
#: DROPPED is printed with the rows, never silently truncated: a table that stops at twenty and
#: says nothing reads as "those were all of them", which is the same fail-silent shape this whole
#: note exists to close.
_MAX_GRADED_PATHS = 24


#: The tag a path equal to origin/main carries when NO landing is bound to the item naming it.
UNCHANGED_FROM_ORIGIN = "unchanged from origin"


def _landing_bound(item_id) -> bool:
    """True when the draw ledger holds a landing bound to `item_id`. False on any doubt."""
    try:
        return bool(item_id) and last_landing(str(item_id))[0] > 0.0
    except Exception:
        return False


def _origin_tag(tag: str, detail: str, landing_bound: bool) -> tuple[str, str]:
    """`already landed` only when a landing is bound; else `unchanged from origin`.

    EQUAL TO ORIGIN IS NOT EVIDENCE OF WORK DONE (2026-12-11). A path an item asks to be BUILT is
    equal to origin/main before anyone has built it, and the draw told the worker "the item's ask
    for it is spent" -- on b8-renewal-correction-level-remedy, whose remedy did not exist. The byte
    comparison cannot tell the two apart; the ledger can, so the spent reading is kept only where a
    landing is bound to the item, and every other equal-to-origin path says it is untouched.
    """
    if tag != "already landed" or landing_bound:
        return tag, detail
    return (UNCHANGED_FROM_ORIGIN,
            "identical to origin/main and no landing is bound to this item -- if this item asks "
            "you to build here, nothing has been built yet")


def _path_verdict(root: Path, path: str):
    """One path's state in `root`'s working tree, as (tag, one-line detail). Never raises.

    THE THREE TAGS THE ITEM THAT COMMISSIONED THIS ASKED FOR, and one more it did not. `already
    landed`, `predates landing` and `holder work` are the categories
    `land-the-weather-hdd-pile-written-twice-and-committed-never` got wrong in all three; the fourth,
    `dirty`, is the honest residue and it is NOT folded into holder work. A file that differs from
    HEAD and reverts nothing is ordinary uncommitted work, and whose it is -- the reader's, another
    lane's -- is a question git cannot answer from a path alone. Calling it holder work would be
    this project's commonest publishing error: a category nobody defined, differenced, and then
    treated as a driver. It says `dirty` and says what it does not know.

    THE CLASSIFICATION IS THE LANDING DOOR'S, NOT A SECOND ONE. `judge` for the suffixes it can
    read, `clock_judge` for the rest -- the same pair `stale_copy_refusal.census` runs, called on
    one path instead of the whole tree. Re-deriving "is this a revert" here would put two answers
    in the tree and the draw's would be the one nobody maintains.
    """
    try:
        from tools import stale_copy_refusal as door  # deferred: `tools` is not a draw dependency
    except Exception:
        return ("ungraded", "the landing door's classifier could not be imported")
    try:
        # A DIRECTORY IS NOT A FILE AND `blob_at` CANNOT TELL YOU SO -- it is `git show tree:path`,
        # which succeeds on a TREE and hands back its listing, so `is not None` reads every
        # directory as a tracked blob. Measured on the live record the first time this ran:
        # `docs/staging`, `docs/staging/done` and `site/data` all came back
        # "tracked at HEAD and NOT on disk -- a deletion", because `is_file()` is False for a
        # directory and the HEAD side vouched for it. Three false deletion alarms on three live
        # focus items, in the loudest category this note has. The object TYPE is what separates
        # them and nothing cheaper does.
        head_kind = (_git("cat-file", "-t", "HEAD:{}".format(path), cwd=root) or "").strip()
        on_disk = (root / path).is_file()
        if head_kind == "tree" or (root / path).is_dir():
            return ("directory", "a directory, not a file -- this door grades files and has no "
                                 "opinion about a whole tree")
        in_head = head_kind == "blob"
        if not on_disk and not in_head:
            return ("unresolved", "no file on disk and no blob at HEAD under this name")
        if not on_disk:
            return ("deleted", "tracked at HEAD and NOT on disk -- a deletion, not a pile")
        if not in_head:
            return ("untracked", "on disk and at no HEAD blob -- wholly new, nothing to revert")
        head_text = door.blob_at(root, "HEAD", path)
        work = (root / path).read_text(encoding="utf-8", errors="replace")
        if work == head_text:
            # LANDED MEANS PUBLISHED (2026-09-30). Equal to a HEAD that stands behind origin is a
            # copy the trunk has moved past, and "nothing to land" there reads as a spent ask.
            try:
                _published_ref_or_raise(cwd=root)
            except NoPublishedRef as exc:
                return ("ungraded", "identical to HEAD, but {} -- NOT a clean verdict".format(exc))
            if door.blob_at(root, PUBLISHED_REF, path) != work:
                return ("behind origin", "identical to HEAD, but origin/main carries a different "
                                         "copy -- HEAD is behind the trunk on this path; advance "
                                         "the base before judging whether the ask is spent")
            return ("already landed", "identical to origin/main -- the working tree has NOTHING "
                                      "to land")
        # THE OTHER DIRECTION: a copy that differs from a stale HEAD but IS origin's has landed.
        if (_git("rev-parse", "--verify", "--quiet", PUBLISHED_REF, cwd=root)
                and door.blob_at(root, PUBLISHED_REF, path) == work):
            return ("already landed", "identical to origin/main, which HEAD is behind -- the "
                                      "working tree has NOTHING to land")
        readable = Path(path).suffix in door.READABLE
        loss = (door.judge(root, path, head_text, work) if readable
                else door.clock_judge(root, path, head_text, work))
        if loss is None:
            return ("dirty", "differs from HEAD and reverts no landing; WHOSE work it is, this "
                             "cannot say" if readable else
                             "differs from HEAD; no reader for this suffix and the clock declined "
                             "-- NOT a clean verdict")
        if loss.novel:
            return ("holder work", "supplies {} name(s) HEAD lacks ({}) AND would revert {} -- "
                                   "land by hunk, never whole".format(
                                       len(loss.novel), ", ".join(loss.novel[:3]),
                                       (loss.commit or "a landing")[:9]))
        return ("predates landing", "[{}] would REVERT {} -- this copy supplies nothing HEAD "
                                    "lacks".format(loss.rule, (loss.commit or "a landing")[:9]))
    except Exception as exc:
        return ("ungraded", "the classifier raised on this path: {}".format(str(exc)[:120]))


def path_note(item: dict) -> str:
    """The per-path state of every file an item NAMES, run through the landing door, else "".

    THE DEFECT (2026-09-22, measured on this lane's own draw, three invocations deep). The item
    `land-the-weather-hdd-pile-written-twice-and-committed-never` named ten paths and called them a
    pile to land. **Its composition was wrong in every category**: five were already on origin, three
    were pure reverts of the ERA5 hourly-limit fix, and two were another lane's. Its prescribed
    remedy -- `isolate_hunks` then `surgical_land --content` -- separates hunks by AUTHOR and not by
    AGE, so applied as written it would have faithfully landed the reverting hunks over the landing
    they reverted. The classifier that says so already existed and had shipped
    (`stale_copy_refusal.judge`, `028ab23d9`), its census named 19 such paths tree-wide that
    morning, and **the draw that commissions the work never asked it**. Three seat turns went on
    re-deriving the same split by hand.

    IT IS THE SAME SHAPE AS ITS THREE SIBLINGS, ASKED OF A FOURTH STORE. `premise_note` asks git
    whether the commits are landed; `rival_note` asks the claims file who else is on it;
    `successor_note` asks the continuation store what this item's own tick already did. None of
    them can answer the question the pile items get wrong, because it is not about commits or
    claims -- it is about BYTES ON DISK, and the only thing here with an opinion about those is the
    landing door.

    IT GRADES THE SHARED TREE AND SAYS SO ON ITS FACE. The draw composes in the main worktree and a
    worker may be dispatched into an isolated one, where every working copy is HEAD's and every row
    below would read `already landed` -- a true statement about the wrong tree. `shared_tree_dir()`
    is where the contested bytes are by definition, which is the argument `_git`'s own `cwd`
    override records one layer down; the note names the tree it measured so a reader in a worktree
    can tell the two apart.

    IT ANNOTATES AND NEVER REFUSES, for `premise_note`'s reason exactly. An item naming a file that
    predates a landing is often still the right work -- restoring that very revert is focus item 1
    on this record -- so a filter would suppress the item written to fix the thing it detected.

    IT READS `_ITEM_PROSE_KEYS` AND NOT `what + why`, and that was its own second defect (measured
    2026-09-22 on the live continuation store, 360 entries). 54 of them named a tracked path in
    `done_means` or `note` that appeared in NEITHER `what` nor `why` -- 68 such paths -- and this
    note could see none of them. The blind field is the worst one to be blind in: `done_means` is
    where "done means the row is in `docs/design/maturity_map.yaml`" lives, so the path the tick
    must actually touch is exactly the path the note dropped. Of the three doors asking this
    question, two -- the orientation door and the hand-off door -- already went through
    `direction_path_check._item_text`, which reads the canonical tuple; this one was the last
    hand-rolled field list, and three call sites extracting "the same four keys" differently is
    precisely what that tuple exists to prevent.

    THE WIDENING MADE THE NOTE CLEANER, NOT NOISIER, AND I PREDICTED THE OPPOSITE. The expectation
    filed before measuring was that `done_means`/`note` prose -- full of `docs/staging/` and dotted
    module names -- would add more UNRESOLVED tokens than resolvable paths, making the "N further
    path-shaped token(s)" sentence the loudest part of the change. Refuted on the 54 affected
    entries: median +1 resolvable path against median +0 unresolved, means +1.26 against +0.48.

    `_MAX_GRADED_PATHS` DOES NOT NEED RAISING FOR THIS and the measurement is why the constant was
    not touched: the widest item on the live store resolves 12 paths, unchanged by the widening,
    against a bound of 24. The bound is not near, and if it ever is the note prints what it
    dropped rather than truncating in silence.

    NEVER RAISES, and an unanswerable tree yields "" -- the behaviour before this existed. Same
    fail-open direction and same argument as its three siblings: a missing annotation is visible to
    the tick that then does the work anyway, where an item withheld because git hiccuped is visible
    to nobody. The one thing that is NOT silent is a classifier that ran and could not decide: that
    reaches the reader as `ungraded`, because "we could not tell" is a result and belongs on the
    surface rather than collapsed into the flattering `dirty`.
    """
    try:
        from tools import stale_copy_refusal as door  # deferred: see `_path_verdict`
    except Exception:
        return ""
    try:
        root = seat_continuation.shared_tree_dir()
        text = " ".join(str(item.get(key) or "") for key in _ITEM_PROSE_KEYS)
        found = list(dict.fromkeys(tok.rstrip(".,;:)]}-")
                                   for tok in _NAMED_PATH.findall(text)))
        if not found:
            return ""
        dropped = max(0, len(found) - _MAX_GRADED_PATHS)
        bound = _landing_bound(item.get("id"))
        graded = [(p,) + _origin_tag(*_path_verdict(root, p), bound)
                  for p in found[:_MAX_GRADED_PATHS]]
        # AN UNRESOLVED TOKEN IS NOT A PATH AND MUST NOT BE COUNTED AS ONE. Prose is full of
        # `and/or` and `docs/staging/` -- a directory and a slash-joined pair of words both match
        # the pattern and neither is a file. They are reported as a COUNT, never dropped in
        # silence, because a token that names nothing is sometimes a path that has been renamed.
        real = [row for row in graded if row[1] != "unresolved"]
        if not real:
            return ""
        counts: dict[str, int] = {}
        for _p, tag, _d in real:
            counts[tag] = counts.get(tag, 0) + 1
        rows = "".join("\n  * `{}` -- [{}] {}".format(p, tag, detail) for p, tag, detail in real)
        caveat = door.base_caveat(root)
        return (
            "PATH CHECK (the landing door's own classifier, run at draw time over the SHARED tree "
            "{root}): this item names {n} resolvable path(s) and the door grades them {summary}. "
            "DO NOT TRUST THE ITEM'S OWN WORD FOR WHAT THE PILE IS -- these are the bytes, read "
            "just now:{rows}\n"
            "READ THE TAGS BEFORE YOU PICK A DOOR. `already landed` means a landing is BOUND to "
            "this item and the path is identical to ORIGIN/MAIN: nothing to land there, and the "
            "item's ask for it is spent. `unchanged from origin` means identical to origin/main "
            "with NO landing bound to this item: if this item asks you to build here, nothing has "
            "been built yet. "
            "`behind origin` means the copy equals a HEAD the trunk has moved past on that path, "
            "so the ask is NOT shown spent. `predates landing` means the copy is OLDER "
            "than the last commit to its own path and landing it REVERTS that commit -- "
            "`isolate_hunks` separates hunks by AUTHOR, not by AGE, so it will not save you; the "
            "door is `python3 -m tools.refresh_to_head <path>`. `holder work` is the only tag "
            "`isolate_hunks --survey` + `surgical_land --content` is licensed for. `dirty` means "
            "the door read it and found no revert; it does NOT establish whose work it is. "
            "`ungraded` means the check could not run and is NOT a clean verdict. "
            "{unresolved}{dropped}IF YOU ARE RUNNING IN AN ISOLATED WORKTREE, YOUR OWN COPIES ARE "
            "HEAD'S AND THESE VERDICTS DESCRIBE THE SHARED TREE, NOT YOURS. "
            "{caveat}"
        ).format(
            root=root, n=len(real),
            summary=", ".join("{} {}".format(v, k) for k, v in sorted(counts.items())),
            rows=rows,
            unresolved=("{} further path-shaped token(s) in the prose resolve to no file on disk "
                        "and no blob at HEAD -- a renamed or deleted subject, or not a path at "
                        "all. ".format(len(graded) - len(real)) if len(graded) > len(real) else ""),
            dropped=("{} MORE NAMED PATH(S) WERE NOT GRADED -- this note stops at {}, so the rows "
                     "above are a sample and not the whole pile. ".format(
                         dropped, _MAX_GRADED_PATHS) if dropped else ""),
            caveat=("THE DOOR'S OWN BASE CAVEAT APPLIES AND INVERTS THE HOLDER-WORK READING: {} "
                    .format(" ".join(caveat.split())) if caveat else ""),
        )
    except Exception:
        return ""


def _drift_note(item: dict) -> str:
    """`direction_path_check.drift_note`, deferred and fail-soft. "" for anything it cannot answer.

    IMPORTED INSIDE THE CALL for `_path_verdict`'s reason: `direction_path_check` imports back from
    this module, and a top-level import here would make the pair circular at load time."""
    try:
        from background import direction_path_check
        return direction_path_check.drift_note(item)
    except Exception:
        return ""


def doorbell(item: dict) -> str:
    """What the tick reads. It has to carry the WORK, the REASON, and — because a focus item has
    no exit test — what to do about that.

    `premise_note`, `landed_since_note`, `rival_note`, `successor_note` and `path_note` go FIRST,
    ahead of the standing preamble, because a tick that reads the work before it reads the checks
    has already started. They are the same shape asked of five different stores: has this item's
    premise already been spent, has GIT already moved its own subject paths, is somebody else
    spending it right now, did THIS ITEM'S OWN TICK already spend it and write down what was left
    -- and, last because it is the only one about bytes rather than bookkeeping, what state are
    the FILES this item names actually in.

    `landed_since_note` SITS SECOND, BESIDE `premise_note` AND NOT ELSEWHERE, because the two are
    one question asked of two different evidences: has this work already been done? `premise_note`
    asks it of the shas the item's PROSE cites, which is nothing at all when the prose cites none
    -- the 2026-09-24 waste in full. This one asks it of the item's own PATHS, which every item
    has. Prose-first, then paths: the cited sha is the author's own claim about what this depends
    on and outranks a path join that several lanes commit into.

    `path_note` COMES AFTER THE OTHER FOUR AND NOT BEFORE. The first four can retire the item
    outright, and a reader who has just been told to take a disposition should not first walk a
    per-path table for work they are not going to do. It is also the longest of the five, and the
    four that can end the turn in one line have to be readable above it."""
    return _cost_flag(item) + premise_note(item) + result_note(item) + landed_since_note(item) + rival_note(item) + successor_note(
        item) + path_note(item) + (
        # DRIFT COMES LAST OF THE FIVE AND IMMEDIATELY AFTER THE TABLE IT REFERS TO. It is the only
        # row here that is not answerable from the tree in front of the reader: a hand-off carries
        # the landing door's reading from the moment it was WRITTEN, and the difference between
        # that and `path_note`'s fresh tags says who has been working in these files while the
        # item waited. It says nothing at all when the two readings agree, because `path_note` has
        # just said it freshly -- and nothing on a focus item, which carries no stored reading.
        _drift_note(item)
    ) + (
        "LANE 0 DELIVERY -- the delivery seat's own decision, drawn AHEAD of the dial-weighted "
        "lanes because a judgement about what matters beats a weighted coin over a map whose "
        "idle atoms are all over their pass ceiling. WORK: {what} WHY: {why} "
        "THIS IS DIRECTION, NOT AN ATOM: no exit test is written for it, so decide what done "
        "means, do the work, and LAND it by the ordinary route (tree_lock + pathspec commit, or "
        "`python3 -m tools.surgical_land`). If it is bigger than one turn, land the part you "
        "finished -- a landed increment is what proves the claim is moving. IMMEDIATELY AFTER "
        "EACH COMMIT, run `python3 -m background.delivery_lane --landed {key}`: that binds the "
        "paths that commit touched to your claim, and it is the ONLY way this lane can see your "
        "work moving. Skip it and the claim is swept back into the pool in {sweep_minutes} "
        "minutes however much you landed. When you judge it finished: "
        "`python3 -m background.delivery_lane --release {key}`, and DO NOT LEAVE IT: the sweep "
        "fires at {sweep_minutes} minutes but the seat only re-orients every three hours, so a "
        "finished item you leave claimed goes back into the pool and is drawn again BEFORE the "
        "seat can drop it -- a whole invocation spent re-deriving that the work was already done."
    ).format(what=str(item.get("what") or item.get("id") or "").strip(),
             why=str(item.get("why") or "").strip(),
             key=item.get("id"),
             sweep_minutes=CLAIM_STALE_SECONDS // 60)


#: The id a composed doorbell was built for, recovered from the `--landed` instruction it carries.
#: That instruction is the ONLY place the id survives into the dispatched text, which is the same
#: reason it is the tell the 2026-09-05 finding named: an instruction that cannot succeed is worse
#: than none. Anchored on the literal flag rather than on a bare slug so a hyphenated word anywhere
#: else in a multi-lane message cannot be mistaken for an id.
#:
#: A DOT IS PART OF AN ID, and it was not until 2026-09-16. The class was `[a-z0-9-]`, so an id
#: carrying a decimal -- `...-in-p6s-2.45-percent` -- was captured as `...-in-p6s-2`, and the
#: dispatch minted its claim under a spelling THE DOORBELL NEVER PRINTED. Two routes then held two
#: rows for one item: this one (truncated) and `seat_executor.run_once`/`draw` (the id as written
#: in `DIRECTION.yaml`), so the worker's own `--landed` instruction bound nothing, the real claim
#: kept `paths: []` and was swept, and the other row sat there looking like a fresher rival.
#: Trailing `.` and `-` stay out of the capture so an id ending a sentence does not eat its
#: full stop.
_DISPATCHED_ID = re.compile(r"--landed ([a-z0-9](?:[a-z0-9.-]*[a-z0-9])?)")

#: THE DOORBELL'S OWN INSTRUCTION, preferred over any bare match (2026-10-16). An item's prose can
#: quote the flag: `the-draw-ledger-credits-by-the-items-work-not-by-path-overlap` says "the same
#: binding delivery_lane --landed writes", the first match won, and the dispatch claimed `writes`.
_DISPATCHED_INSTRUCTION = re.compile(
    r"`python3 -m background\.delivery_lane --landed ([a-z0-9](?:[a-z0-9.-]*[a-z0-9])?)`")


def _dispatched_id(reason: str) -> str | None:
    """The id a dispatched text names: its `--landed` instruction's, else the first bare flag's."""
    match = _DISPATCHED_INSTRUCTION.search(reason or "") or _DISPATCHED_ID.search(reason or "")
    return match.group(1) if match else None

#: What the OLD capture above would have made of an id: everything up to the first character it
#: could not spell. It is kept -- as the definition of the equivalence, not as a parser -- because
#: the store still holds rows written under it, and because it is exactly the relation "these two
#: spellings are one piece of work". `resolve_claim_id` is the only reader.
_TRUNCATED_SPELLING = re.compile(r"[a-z0-9][a-z0-9-]*")


def claim_dispatched(reason: str, *, now: float | None = None,
                     path: Path | None = None) -> str | None:
    """DISPATCH IS THE CLAIM. Claim the Lane 0 id a doorbell names, at the instant it is handed to
    a worker. Returns the id claimed, or None if the text names none.

    WHY THIS IS NOT IN `draw()`, WHICH IS WHERE IT LOOKS LIKE IT BELONGS. `draw(claim=False)` is
    the escalation watchdog's read and MUST NOT claim -- that is the six-day walkover recorded at
    length in `draw`'s own docstring, 68 items claimed and zero doorbells emitted. But the fix
    separated the two callers by INTENT, not by call: `supervisor.find_work()` composes the
    doorbell under `claim=False`, and `worker_tick` then DISPATCHES that same composed text as a
    real invocation prompt. So the only production route that hands a Lane 0 item to anybody
    reaches it through the read that is forbidden to claim, and every item delivered by it arrives
    unclaimed. Compose is shared; dispatch is not. **The claim has to attach where the two stop
    being the same act**, which is the spawn.

    WHAT AN UNCLAIMED DISPATCH COSTS, measured twice now. The worker runs the `--landed` its own
    doorbell gave it and is told `bound NOTHING ... it is NOT CLAIMED`, which is indistinguishable
    from the ordinary post-`--release` reading, so the lane cannot see the work move. Worse, a
    claim is the only thing that hides an item from the next draw: an unclaimed item stays
    drawable WHILE ITS RUNNER IS STILL RUNNING, and both times this bit, the runner was a
    deliberately-detached multi-hour job (a HadUK-Grid pull on 2026-09-05, a mutation battery on
    2026-09-06) that every 30-minute tick in its shadow was free to re-draw and re-launch.

    NEVER RAISES, and a failure claims nothing. This sits on `worker_tick`'s spawn path: losing a
    claim costs the bookkeeping this repairs, while raising would cost the tick itself, and the
    tick is the thing that does the work.
    """
    try:
        focus_id = _dispatched_id(reason)
        if not focus_id:
            return None
        store = path or CLAIMS_FILE
        # ADOPT A LIVE CLAIM UNDER THE OTHER SPELLING RATHER THAN MINTING A SECOND ROW. The widened
        # capture above means this lane no longer produces the two spellings, but the store still
        # holds rows written before it did, and a dispatch is exactly where the rival used to
        # appear. Resolving to `None` leaves `focus_id` as written, so an id nothing holds is
        # claimed normally -- this narrows nothing and mints nothing new.
        focus_id = resolve_claim_id(focus_id, path=store) or focus_id
        if focus_id in claims_mod.held(path=store):
            # Already in hand -- a re-dispatch of a live claim must not restart its deadline, or
            # the sweep that catches a stalled item becomes a timer the dispatcher keeps resetting.
            return focus_id
        claims_mod.claim(focus_id, note=reason[:200], paths=[], path=store, now=now)
        # AFTER the claim and with the claim's own instant, exactly as `draw` does it: the ledger
        # records what was handed out, so a dispatch that failed to claim must not appear in it.
        rec = claims_mod._load(store).get(focus_id) or {}
        record_draw(focus_id, float(rec.get("claimed_at") or 0.0), path=store, text=reason)
        return focus_id
    except Exception:
        return None


def held_at_dispatch(reason: str, *, now: float | None = None,
                     stores: list[tuple[Path, float]] | None = None) -> str | None:
    """The live claim already holding the Lane 0 id this doorbell names, as `"<id> in <store>"`,
    or None. Asked by `worker_tick` BEFORE `claim_dispatched`; a hit means do not spawn.

    WHY A HELD ID AT DISPATCH IS ALWAYS SOMEBODY ELSE'S. The compose (`draw(claim=False)`) walks
    past every id in this lane's store, so an id held here at dispatch was claimed in the gap
    between compose and spawn -- and nothing in the tick claims in that gap. `claim_dispatched`
    reads the same row as "a re-dispatch of a live claim" and returns it as taken, which is right
    for its deadline and wrong for the spawn. Measured 2026-10-01: `seat_executor` picked
    `retake-the-renewal-feedback-attribution-without-the-look-ahead` at 19:12 UTC, claimed it at
    19:14:49 after building its worktree, and the worker tick dispatched the same id at 19:15:34
    and logged "claim taken" over the executor's row. Two Opus turns on one measurement.

    BOTH STORES, stale rows excluded: the executor and the interactive seat claim in
    `seat_work_in_hand`'s store too, and a swept-in-waiting row must not hold an item forever.
    NEVER RAISES; an unreadable store answers None, which dispatches as before.
    """
    try:
        named = _dispatched_id(reason)
        if not named:
            return None
        paired = stores if stores is not None else claim_stores()
        for store, deadline in paired:
            try:
                rows = claims_mod._load(store)
                stale = {w for w, _rec, _idle in
                         claims_mod.stale_claims(path=store, now=now, stale_after=deadline)}
            except Exception:  # noqa: BLE001 - one unreadable store must not blind the other
                continue
            focus_id = resolve_claim_id(named, path=store) or named
            if isinstance(rows, dict) and focus_id in rows and focus_id not in stale:
                return f"{focus_id} in {store.name}"
        return None
    except Exception:
        return None


#: A draw-time embargo, as the seat actually writes it. Both verbs are live: the SAME item has
#: been written `DO NOT START BEFORE 12:45 on 2026-09-18` and `DO NOT DRAW BEFORE 10:45 on
#: 2026-09-18` across successive re-drawings, so anchoring on one spelling would have honoured the
#: stamp on some turns and not others -- which is worse than honouring none, because it is
#: unpredictable. Both orderings of instant and date are accepted for the same reason: the author
#: is writing prose for a reader, and a grammar that only accepts the phrasing used on the day it
#: was written is a guard with a silent off-switch.
_EMBARGO = re.compile(
    r"do\s+not\s+(?:draw|start)\s+before\s+\*{0,2}(?:"
    r"(?P<h1>\d{1,2}):(?P<m1>\d{2})\*{0,2}\s+on\s+\*{0,2}(?P<y1>\d{4})-(?P<mo1>\d{2})-(?P<d1>\d{2})"
    r"|"
    r"(?P<y2>\d{4})-(?P<mo2>\d{2})-(?P<d2>\d{2})\*{0,2}[T\s]+\*{0,2}(?P<h2>\d{1,2}):(?P<m2>\d{2})"
    r")",
    re.IGNORECASE)


def _prose_anchor(item: dict) -> float | None:
    """When this item's prose was WRITTEN, for resolving a date-less stated instant. Or None.

    A date-less clock time is unresolvable without a reference instant, and the only honest one is
    when the author typed it: an ETA written into an item is in that item's future by construction.
    Both stores the draw reads can answer. A continuation entry carries `written_at` outright; a
    focus row does not, but it is re-derived wholesale at each orientation, so the direction
    record's own `oriented_at` is when its prose was written — and `unreachable_focus` already
    returns nothing once that record goes stale, so an anchor read here is never older than the row.

    NEVER RAISES, AND NO ANCHOR MEANS NO BACK-REFERENCED EMBARGO. That is the fail-OPEN direction
    `embargoed_until` chose and the argument is the same: a stamp this cannot resolve costs one
    invocation and is visible to the tick that reads it; an empty lane is visible to nobody.
    """
    written = item.get("written_at")
    if isinstance(written, (int, float)) and not isinstance(written, bool) and written > 0:
        return float(written)
    try:
        direction = direction_mod.read_direction()
        if direction is None or not direction.is_live():
            return None
        return direction.oriented_at.timestamp()
    except Exception:
        return None


def embargoed_until(item: dict, *, dated_only: bool = False) -> float | None:
    """The instant before which this item must not be handed to a tick, or None.

    WHY THIS EXISTS, AND IT IS FOUR INVOCATIONS OF EVIDENCE, NOT A HYPOTHETICAL. A focus item that
    sends a tick to read a long-running run's artefact carries the instant that artefact starts
    existing. That instant was written as prose inside the work description, **nothing read it**,
    and the draw handed the item out at 00:37, 02:35 and 03:12 on 2026-09-18 -- each time hours
    before the file could exist, each time costing a whole invocation that could do nothing but
    re-measure the ETA and hand the item straight back. Three of those turns filed a finding saying
    so. A precondition that has failed every time it mattered is worse than no precondition,
    because each failure reads as a seat error rather than as the missing wire it is.

    THE LATEST STAMP WINS when an item carries several. Two stamps that disagree are an author
    restating a deadline that moved, and the conservative reading of "not before X" and "not before
    Y" is `max(X, Y)` -- honouring the earlier one would draw into exactly the window the later one
    was written to close.

    EVERY STRING FIELD IS SCANNED, not the one field today's instance happens to use. An embargo is
    an instruction wherever it is written, and keying to `what` would mean a seat that put the line
    in `done_means` got no guard and no warning. This cannot manufacture a false embargo from
    rhetoric about the past: only a stamp whose instant is still in the FUTURE defers anything, so
    a sentence quoting a date that has been and gone is inert by construction.

    NEVER RAISES, and an unparseable or absent stamp means NOT EMBARGOED. That is the fail-OPEN
    direction, it is the same one `_retired_ids` takes, and the asymmetry is the argument: a stamp
    this misses costs ONE invocation, which is the status quo and is visible to the tick that reads
    it; a stamp this invents withholds work silently, and a lane that quietly stops delivering is
    the six-day walkover `draw` was written around. An empty lane is visible to nobody.

    AND THE DATED GRAMMAR WAS ONLY TWO OF THE THREE LIVE SPELLINGS, WHICH COST A WHOLE WINDOW
    (2026-09-18). `_back_referenced_start` — an instant named once and then referred back to, as in
    *"ETA near 03:58; do not draw this before then"* — existed, was tested, and was wired only to
    the disposition that explains the loss AFTER the window closes. So the lane could say precisely
    why `read-the-next12-twelve-alone-once-the-0358-run-settles` was hopeless from the moment it was
    handed out, and could not decline to hand it out. Both spellings are read here now; the list
    they share is why the LATEST STAMP rule above holds across them and not merely within one.

    IT IS THE SAME RESOLVER AND DELIBERATELY NOT THE SAME ANCHOR. `_prose_anchor` gives when the
    prose was written, never `now` — see `_back_referenced_start` for why anchoring the draw on
    `now` withholds the item for ever rather than until its subject exists. `dated_only` is the
    opt-out for the one caller that must anchor on the draw instead, and there is exactly one.
    """
    try:
        text = " ".join(v for v in item.values() if isinstance(v, str))
        stamps = []
        if not dated_only:
            anchor = _prose_anchor(item)
            back_referenced = (None if anchor is None
                               else _back_referenced_start(text, anchor))
            if back_referenced is not None:
                stamps.append(back_referenced)
        for m in _EMBARGO.finditer(text):
            g = m.groupdict()
            suffix = "1" if g["h1"] is not None else "2"
            stamps.append(datetime.datetime(
                int(g["y" + suffix]), int(g["mo" + suffix]), int(g["d" + suffix]),
                int(g["h" + suffix]), int(g["m" + suffix])).timestamp())
        return max(stamps) if stamps else None
    except Exception:
        return None


#: The second embargo form: `DO NOT DRAW BEFORE /abs/path EXISTS`. A time stamp is a guess about
#: how long a run takes; the file a grade reads is the premise itself. Four grade continuations in
#: two days (2026-10-20/21) were handed out before their arms finished. Absolute paths only -- a
#: relative one resolves against whichever cwd the draw happens to run in.
_EMBARGO_PATH = re.compile(
    r"do\s+not\s+(?:draw|start)\s+before\s+\*{0,2}(?P<path>/[^\s`*]+?)\*{0,2}\s+exists\b",
    re.IGNORECASE)


def held_paths(item: dict) -> list[str]:
    """Every absolute path this item says it must not be drawn before, present or not.

    `awaited_paths` is this list less the files that exist. The continuation store needs the
    whole list: a file hold's offer window opens when its file APPEARS, so once the file is
    there the store still has to know which file to date the window from
    (`seat_continuation._window_opens`). Same exclusions, same fail-open: quoted, templated and
    producer-declared-dead paths are not holds.
    """
    try:
        text = " ".join(v for v in item.values() if isinstance(v, str))
        dead = item.get("awaits_unwritten_run")
        dead_path = dead.get("path") if isinstance(dead, dict) else None
        held = []
        for m in _EMBARGO_PATH.finditer(text):
            if m.start() > 0 and text[m.start() - 1] == "`":
                continue
            path = m.group("path").rstrip(".,;:)")
            if "<" in path or "{" in path or path == dead_path:
                continue
            if path not in held:
                held.append(path)
        return held
    except Exception:
        return []


def awaited_paths(item: dict) -> list[str]:
    """The absolute paths this item says it must not be drawn before, that do not exist yet.

    A phrase opened by a backtick is QUOTED, not given: an item describing this grammar (the one
    that built it did) would otherwise hold itself until its example path appeared -- and unlike a
    quoted past date, a quoted path that never appears is not inert. The dated grammar can afford
    to read quotations; this one cannot.

    NEVER RAISES, and an unreadable item awaits nothing -- `embargoed_until`'s fail-open argument.
    A path that never appears does not hold the work for ever: the continuation store keeps a
    file-held row live until its file appears, but only up to `seat_continuation.FILE_HOLD_LIMIT_SECONDS`
    after it was written, and then `expired()` reports it as "held on <path>, never appeared".

    A PLACEHOLDER IS AN INSTRUCTION, NOT A PATH (2026-11-22). The re-arm rule tells the tick to
    re-hand the row off "with DO NOT DRAW BEFORE /…/docs/reports/<name> EXISTS" once the book's
    name is known; read as given, `<name>` held three grade rows until expiry. A path carrying
    `<` or `{` is a template and awaits nothing.

    A PATH ITS PRODUCER HAS DECLARED UNWRITTEN IS NOT AWAITED (2026-11-22): sim-runner records
    `awaits_unwritten_run` on a row whose book died (`seat_continuation.flag_waiters_on_unwritten_run`),
    so the row is drawn to be re-armed instead of waiting out its window on a file that will never
    exist.
    """
    try:
        return [p for p in held_paths(item) if not os.path.exists(p)]
    except Exception:
        return []


#: `until` as well as `before`: `grade-the-first-book-built-after-level-dd-step-2b` (8 Nov) said
#: `DO NOT DRAW until origin/main carries the landing of <id> AND ...`, a condition no grammar reads,
#: and was drawn at 06:45 with neither condition met -- the second early draw of that grade that day.
_EMBARGO_PHRASE = re.compile(r"do\s+not\s+(?:draw|start)\s+(?:before|until)\b", re.IGNORECASE)


#: A dated clause hung off another embargo: `grade-the-second-cut-over-window-on-15-dec` (8 Dec)
#: said `DO NOT DRAW BEFORE /var/tmp/...sha EXISTS, and not before 2026-12-15T12:00Z`. Only the path
#: was read, so it was drawn seven days early the minute the sha appeared, and nothing flagged it.
_EMBARGO_TAIL = re.compile(r"\bnot\s+before\s+\*{0,2}(?:\d{4}-\d{2}-\d{2}|\d{1,2}:\d{2})",
                           re.IGNORECASE)


def unresolved_embargoes(text: str) -> list[str]:
    """Each `DO NOT DRAW BEFORE ...` phrase in `text` that neither grammar above can read.

    The draw fails OPEN on these, by design, so the only place an unreadable embargo can be caught
    is where it is written. `grade-c30-across-seeds-after-r2-arms` (2026-10-24) said `DO NOT DRAW
    BEFORE /var/tmp/c30-seeds-out/{A,B,C}_6110{1,2,3}.json ALL EXIST`: a brace glob, not a path,
    so it was drawn at 07:56 with none of its nine artefacts on disk. A phrase opened by a backtick
    is quoted, not given, as in `awaited_paths`.
    """
    readable = {m.start() for g in (_EMBARGO, _EMBARGO_PATH) for m in g.finditer(text)}
    dated = [m.span() for m in _EMBARGO.finditer(text)]
    phrases = [m.start() for m in _EMBARGO_PHRASE.finditer(text) if m.start() not in readable]
    phrases += [m.start() for m in _EMBARGO_TAIL.finditer(text)
                if not any(a <= m.start() < b for a, b in dated)]
    return [text[i:i + 90] for i in sorted(phrases)
            if not (i > 0 and text[i - 1] == "`")]


def _embargoed(item: dict, now: float | None) -> bool:
    """True while `item` is inside its own stated embargo -- a time not yet reached, OR a path not
    yet on disk. Both forms in one item must BOTH be met.

    Split out from `embargoed_until` so the draw asks a QUESTION rather than repeating a
    comparison, and so the instant itself stays readable by `--embargoed` for a human asking why
    an item was not offered. A skip nothing can interrogate is the same shape as no skip at all.
    """
    if awaited_paths(item):
        return True
    until = embargoed_until(item)
    if until is None:
        return False
    return (time.time() if now is None else now) < until


def _retired_ids() -> set[str]:
    """Ids some continuation declares it replaced, for filtering the OTHER store that holds them.

    NOT keyed to the clock, because `seat_continuation._superseded_ids` is not: "once superseded,
    always superseded". A `focus` twin outlives its correction's window by design -- `focus` is
    re-derived every three hours -- so an expiring correction must not resurrect the instruction it
    refuted here either.

    NEVER RAISES, and an unreadable store reads as NOTHING RETIRED. That is the fail-OPEN direction
    and it is chosen deliberately: the conservative direction would be to offer no focus work at
    all, and a lane that silently stops delivering is the defect this module was built around
    (`draw`'s six-day walkover). A re-offered stale item is visible to the tick that reads it; an
    empty lane is visible to nobody.

    A FINISH IS THE SAME KIND OF FACT AND IT BELONGS HERE TOO (2026-09-06). Retiring the OFFER was
    only half the door: `_focus` reads `DIRECTION.yaml` directly, and a focus row does not vanish
    because a tick finished it -- so `--release` drained the continuation store and `next_item`
    handed the identical id straight back from the other source, measured on this repair's own turn
    a minute after it landed. `seat_continuation.retire` records WHICH ORIENTATION the finish
    happened under, and it is spent as soon as the seat orients again and still names the row,
    which is the acceptance test the seat itself stated.

    ITS ONE LIMIT, NAMED RATHER THAN LEFT TO BE DISCOVERED: the retirement is a mark on a
    continuation ENTRY, so a focus id that was never handed over carries none, and `--release` on
    one of those still leaves it offerable. Every id that reaches Lane 0 through the promoter has
    an entry, so the live population is covered; a tombstone for the rest would have to say
    "retired the continuation" about an id no continuation ever held, and a discharge that reports
    work it did not do is the failure this whole route exists to stop.
    """
    try:
        # Read once: it re-reads and validates the direction record, and inside the comprehension
        # it ran once per retired entry (847 on 2026-10-08 -- 431s for one draw).
        orientation = current_orientation()
        finished = {
            str(i.get("id")) for i in seat_continuation.retired()
            if i.get("id") and i.get("retired_at_orientation")
            and str(i["retired_at_orientation"]) == orientation
        }
        return finished | {
            str(i.get("id")) for i in seat_continuation.superseded() if i.get("id")
        }
    except Exception:
        return set()


def _result_landed(item: dict) -> bool:
    """True when an item names a prereg whose result is already on origin -- see `prereg_result`.

    IT SKIPS, like an embargo, and never stops the walk. Unlike `premise_note` this one withholds
    rather than annotates, because the evidence is not an inference from a cited sha: a result
    file at the prereg's own stem is the work's own output, landed after the item was written.
    """
    return prereg_result(_item_prose(item), float(item.get("written_at") or 0.0)) is not None


def finished_on_origin(item: dict, *, path: Path | None = None) -> str | None:
    """The origin/main sha that already FINISHED this item, or None. Read by both draw loops.

    F5, THE OLDEST OPEN MACHINE ERROR: an item drawn after its own delivery. The heartbeat item,
    the QEP item and `a-site-control-stops-rewriting-a-tracked-feed` (finished at `0df1dc405`) each
    cost a tick and a non-act note, because the focus row outlives its finish -- the seat re-orients
    every three hours and still names it. Retire-on-NAMING was refuted for continuations
    (`8dbb82c53`): a message naming an id is a hand-off, a progress note or a rival as often as a
    finish. Two signals here are narrower than naming, and each is a statement that the work is
    done, written by the tick that did it:

      * a `NEXT: none -- direction item <id>, finished` trailer on an origin/main commit -- the
        shape the `NEXT:` gate makes every Lane 0 landing state, so it costs no tick anything new;
      * a `--premise-spent` disposition on this id's ledger row, whose commit is on origin/main.

    `--landed` IS NOT ONE OF THEM: the doorbell tells a tick to run it after EVERY increment, so a
    bound landing says the work moved, never that it ended. `--landed-under` is not read either:
    its row names a sibling id, not a commit, so there is nothing to ask origin about.

    ORIGIN ONLY. A finishing commit on a local ref may still be refused by its gate or stranded in a
    worktree, and withholding the item on its word is how finished-looking work goes undelivered.

    THE WINDOW IS THIS INCARNATION'S. A continuation carries its own `written_at`, so a finish older
    than the entry belongs to an earlier use of the id and does not count. A focus row has no such
    stamp -- it is re-derived wholesale, which is the defect -- so the ledger's `first_drawn_at` is
    the edge. Neither means the id was never drawn and nothing can have finished it: None.

    NEVER RAISES, and an unanswerable git is None: a skip that fires on a hiccup is an idle lane.
    """
    try:
        focus_id = str(item.get("id") or "")
        if not focus_id:
            return None
        row = claims_mod._load(_ledger_path(path or CLAIMS_FILE)).get(focus_id)
        row = row if isinstance(row, dict) else {}
        written = item.get("written_at")
        if isinstance(written, (int, float)) and not isinstance(written, bool) and written > 0:
            since = float(written)
        else:
            since = float(row.get("first_drawn_at") or 0.0)
        if since <= 0.0:
            return None
        spent = row.get("premise_spent")
        if (isinstance(spent, dict) and spent.get("commit") and _stated_at(spent) >= since
                and _git("merge-base", "--is-ancestor", str(spent["commit"]),
                         PUBLISHED_REF) is not None):
            return str(spent["commit"])
        out = _git("log", PUBLISHED_REF, f"--since=@{int(since)}", "-F",
                   f"--grep=direction item {focus_id}", "--format=%H%x1f%B%x1e")
        trailer = re.compile(r"^NEXT:\s*none\s*--\s*direction item\s+" + re.escape(focus_id)
                             + r"\s*,\s*finished\b", re.MULTILINE)
        for record in (out or "").split("\x1e"):
            sha, _, body = record.strip().partition("\x1f")
            if sha and trailer.search(body):
                return sha
        return None
    except Exception:
        return None


def finished_note(skipped: list[tuple[dict, str]]) -> str:
    """The doorbell line naming every item the draw walked past because origin already finished it."""
    if not skipped:
        return ""
    named = "; ".join(f"`{item.get('id')}` at {sha[:9]}" for item, sha in skipped)
    return ("FINISHED CHECK (origin/main, run at draw time): the draw REFUSED "
            f"{len(skipped)} item(s) whose finish is already published -- {named}. If one is NOT "
            "finished, say so in docs/staging/ and hand it off under a new id. ")


#: The (item, sha) pairs the last `next_item` walk refused as finished. Read by `draw`.
LAST_FINISHED_SKIPS: list[tuple[dict, str]] = []


def _stretch_refusals() -> dict:
    """The correctness stretch's held atoms, read where the BUILD draw reads them. {} on any error:
    this runs inside `draw`, which never raises."""
    try:
        from background.supervisor import (
            correctness_stretch_feature_share,
            correctness_stretch_refusals,
        )
        # With a feature share set (11 Nov ruling), the seat's own focus is where it spends the
        # share, so Lane 0 does not refuse what the seat chose; the weekly review measures it.
        if correctness_stretch_feature_share() > 0:
            return {}
        return correctness_stretch_refusals()
    except Exception:
        return {}


def stretch_note(skipped: list[tuple[dict, str]]) -> str:
    """The doorbell line naming every focus atom the draw refused for the correctness stretch."""
    if not skipped:
        return ""
    named = "; ".join(f"`{item.get('id')}`" for item, _why in skipped)
    return (f"CORRECTNESS STRETCH: the draw REFUSED {len(skipped)} focus atom(s) -- {named} -- "
            f"{skipped[0][1]}. ")


#: The (item, reason) pairs the last `next_item` walk refused for the correctness stretch.
LAST_STRETCH_SKIPS: list[tuple[dict, str]] = []


# W1'S STOP CONDITION, BUILT IN (THE_LEARNING_LOOP_ON_HOW_WE_WORK.md §7 and §9). Applied by hand for
# level-dd; built in when repayment-posting fired second. An area whose last seven days carry three
# misses from our model of our own code or of the reader (`learning_loop.measures`) has its fixes
# refused until `docs/design/<AREA>_AREA_MAP*.md` is on origin, and the area's map item takes the
# first refused fix's place in the walk -- ahead of that area's fixes, never ahead of other work.
#
# MEMBERSHIP IS READ FROM THE ITEM'S OWN WORDS, so it is only as good as the item's naming: an item
# belongs to an area when its id/what/why/done_means names the area slug (any of `-`, `_` or space
# between its words) or it carries `area: <slug>`. A fix that never names its area is not refused;
# that leak is stated here rather than hidden behind a fuzzier match that would refuse strangers.
_AREA_MAP_ITEM = re.compile(r"area[ _-]?map", re.I)


def _area_pattern(area: str) -> re.Pattern:
    words = [re.escape(w) for w in re.split(r"[-_ ]+", area) if w]
    return re.compile(r"(?<![a-z0-9])" + r"[-_ ]".join(words) + r"(?![a-z0-9])", re.I)


def _map_on_origin(area: str, rev: str = "origin/main") -> str | None:
    """The area map's path on `rev`, or None. Spelled as both landed maps are:
    `docs/design/LEVEL_DD_AREA_MAP_2026-11-11.md`, `REPAYMENT_POSTING_AREA_MAP_2026-11-14.md`."""
    stem = "docs/design/" + re.sub(r"[-_ ]+", "_", area).upper() + "_AREA_MAP"
    listing = _git("ls-tree", "--name-only", rev, "docs/design/") or ""
    for name in listing.splitlines():
        if name.startswith(stem) and name.endswith(".md"):
            return name
    return None


def _area_stops() -> dict[str, str]:
    """{area: reason} for every area whose stop condition is met and whose map is not on origin.
    {} on any error: this runs inside `draw`, which never raises -- and an unreadable loop is
    said in the seat's brief (`_render_learning_loop`), not here."""
    try:
        from background import learning_loop
        reading = learning_loop.measures()
        rev = reading.get("rev") or "origin/main"
        stops = {}
        for area, a in (reading.get("by_area") or {}).items():
            if a.get("stop_condition_met") and _map_on_origin(area, rev) is None:
                stops[area] = (f"W1 stop condition: {a.get('code_or_reader')} code-or-reader "
                               f"misses in {area} over {reading.get('window_days')} days and no "
                               f"docs/design/{re.sub(r'[-_ ]+', '_', area).upper()}_AREA_MAP*.md "
                               f"on {rev}, so the area's map comes before its next fix")
        return stops
    except Exception:
        return {}


def item_area(item: dict, areas) -> str | None:
    """The first of `areas` this item names (its `area` field first), or None."""
    declared = str(item.get("area") or "").strip().lower()
    if declared in areas:
        return declared
    text = " ".join(str(item.get(k) or "") for k in ("id", "what", "why", "done_means"))
    for area in sorted(areas):
        if _area_pattern(area).search(text):
            return area
    return None


def is_map_item(item: dict, area: str) -> bool:
    head = " ".join(str(item.get(k) or "") for k in ("id", "what"))
    return bool(_AREA_MAP_ITEM.search(head)) and item_area(item, [area]) == area


def area_map_item(area: str, reason: str) -> dict:
    """The map item the draw offers when no queued item maps the area. W1's wording of the map."""
    upper = re.sub(r"[-_ ]+", "_", area).upper()
    return {
        "id": f"{area}-area-map",
        "area": area,
        "what": (f"Write docs/design/{upper}_AREA_MAP_<date>.md in the shape of "
                 f"docs/design/LEVEL_DD_AREA_MAP_2026-11-11.md: the {area} area's states, and the "
                 f"code and every reader that decides each, traced on a real household"),
        "why": reason,
        "done_means": (f"docs/design/{upper}_AREA_MAP_*.md is on origin/main; the draw then "
                       f"offers {area} fixes again"),
    }


def area_stop_note(skipped: list[tuple[dict, str]]) -> str:
    """The doorbell line naming every fix the draw refused under W1's stop condition."""
    if not skipped:
        return ""
    named = "; ".join(f"`{item.get('id')}`" for item, _why in skipped)
    return (f"AREA STOP: the draw REFUSED {len(skipped)} fix item(s) -- {named} -- "
            f"{skipped[0][1]}. ")


#: The (item, reason) pairs the last `next_item` walk refused under W1's stop condition.
LAST_AREA_STOP_SKIPS: list[tuple[dict, str]] = []


#: A code identifier in an item's prose: lower snake case with at least one underscore, eight
#: characters or more. The underscore is what separates a symbol from an English word, and the
#: floor drops `to_dict`-sized names that half the diffs on the machine touch.
_IDENTIFIER = re.compile(r"(?<![\w./-])_?[a-z][a-z0-9]*(?:_[a-z0-9]+)+(?![\w./-])")
_MIN_IDENTIFIER = 8


def _identifiers(text: str) -> set[str]:
    """Symbols `text` names, excluding dotted module references and path segments.

    `python3 -m tools.surgical_land` is in half the items here as an instruction, not a subject;
    the `.` before it is what says so, and the look-behind drops it. A path segment is graded by
    the path leg, so `/` and `.` on either side drop those too.
    """
    return {m.group(0) for m in _IDENTIFIER.finditer(text) if len(m.group(0)) >= _MIN_IDENTIFIER}


def _worktree_subject(root: Path, copies: dict | None = None) -> tuple[set[str], set[str]]:
    """(paths, identifiers) a worktree holds: its dirty and untracked paths, and the identifiers on
    the changed lines of its dirty `.py` files. Empty sets if git cannot answer.

    `copies`, when given, is filled with each held path's grade for `_stale_copy`: whether the copy
    is untracked, whether origin/main tracks that path, and the copy's mtime (None if deleted).
    """
    paths: set[str] = set()
    idents: set[str] = set()
    untracked: list[str] = []
    status = _git("status", "--porcelain", "--untracked-files=all", cwd=root)
    for line in (status or "").splitlines():
        rel = line[3:].split(" -> ")[-1].strip().strip('"')
        if rel and rel != ".se_worktree_owner":
            paths.add(rel)
            paths.add(str(root / rel))
            if copies is not None:
                try:
                    stat = (root / rel).stat()
                    mtime: float | None = stat.st_mtime
                    size: int | None = stat.st_size
                except OSError:
                    mtime = size = None
                grade = {"untracked": line[:2] == "??", "origin_tracks": False, "mtime": mtime,
                         "size": size}
                copies[rel] = copies[str(root / rel)] = grade
                if grade["untracked"]:
                    untracked.append(rel)
    if copies is not None and untracked:
        tracked = _git("ls-tree", "-r", "--name-only", "origin/main", "--", *untracked, cwd=root)
        for rel in (tracked or "").splitlines():
            if rel in copies:
                copies[rel]["origin_tracks"] = True
    diff = _git("diff", "-U0", "HEAD", "--", "*.py", cwd=root)
    for line in (diff or "").splitlines():
        if line[:1] in "+-" and not line.startswith(("+++", "---")):
            idents |= _identifiers(line[1:])
    return paths, idents


def _live_holders() -> list[dict]:
    """Everything holding work right now that the claim stores cannot see. NEVER RAISES.

    THE DEFECT (2026-10-01). The PB4 swap landing was drawn four times while its work was held.
    The 2d3b87a6b lock stopped LOST claims; it cannot stop a RE-MINTED one. The fourth draw came
    under a new id (`run-pb4s-swap-with-the-read-error-named-on-the-hazard`) while
    `longjob-pb4-floor-d-s123` ran from `/home/rich/wt-pb4-land`, whose session had exited. No claim
    named it, so the only facts that could were systemd and the worktree.

    TWO KINDS OF HOLDER. A RUNNING `longjob-*` unit, with its register record's artefact and log,
    plus the subject of the worktree its artefact is being written into. And a worktree whose
    `.se_worktree_owner` names a live pid inside `seat_executor.OWNER_LEASE_SECONDS`.

    `names` are the holder's own names -- unit, job, worktree root. An item that names one of those
    KNOWS about the holder: it is the holder's hand-off (`promote-pb4-world-d-value-arms-...` names
    both the worktree and `pb4-floor-d-s123`, and is meant to be drawn while the floor runs).

    FAIL-OPEN: an unreadable probe yields no holders, so the draw offers what it offered before
    this existed. The same direction and argument as `_retired_ids`: a re-offered held item costs
    one turn and is visible to it; an idle lane is visible to nobody.
    """
    try:
        from background import launch_liveness
        from background.seat_executor import (
            OWNER_LEASE_SECONDS,
            OWNER_MARKER,
            _claim_age_seconds,
            pid_is_alive,
        )
    except Exception:
        return []

    def _owned(root: Path) -> bool:
        # THE MARKER LEG ONLY, NOT `worktree_is_live`. Its git-lock leg is right for the reaper --
        # a lock is a claim no death invalidates -- and wrong here for the same reason: measured
        # 2026-10-01, eleven locked worktrees from as far back as 09-10 read live, one with 172
        # dirty paths, and every item touching any of them would have been refused for good.
        marker = root / OWNER_MARKER
        age = _claim_age_seconds(marker)
        return (age is not None and age < OWNER_LEASE_SECONDS
                and pid_is_alive(int(marker.read_text().strip())))
    worktrees: list[Path] = []
    try:
        listing = _git("worktree", "list", "--porcelain") or ""
        worktrees = [Path(line.split(" ", 1)[1]) for line in listing.splitlines()
                     if line.startswith("worktree ")]
    except Exception:
        worktrees = []
    # THE SHARED TREE AND THIS PROCESS'S OWN TREE ARE NEVER HOLDERS. The shared tree is dirty with
    # every lane's traffic by design, so its subject would match everything; this tree is the
    # drawer's own, and a draw refusing its own work in hand is the wrong way round.
    try:
        own = {PROJECT_DIR.resolve(), Path(seat_continuation.shared_tree_dir()).resolve()}
    except Exception:
        own = {PROJECT_DIR}
    worktrees = [w for w in worktrees if w.resolve() not in own]
    subjects: dict[Path, tuple[set[str], set[str]]] = {}
    copies: dict[Path, dict] = {}

    def _subject(root: Path) -> tuple[set[str], set[str]]:
        if root not in subjects:
            copies[root] = {}
            try:
                subjects[root] = _worktree_subject(root, copies[root])
            except Exception:
                subjects[root] = (set(), set())
        return subjects[root]

    holders: list[dict] = []
    try:
        units = launch_liveness.live_units() or []
        records = launch_liveness.load()
    except Exception:
        units, records = [], []
    for unit in units:
        bare = unit.removesuffix(".service")
        rec = next((r for r in reversed(records)
                    if str(r.get("unit") or "").removesuffix(".service") == bare), {}) or {}
        artefact = str(rec.get("artefact") or "")
        names = {bare, str(rec.get("job") or "")} - {""}
        paths = {p for p in (artefact, str(rec.get("log") or "")) if p}
        idents: set[str] = set()
        home = next((w for w in worktrees if artefact.startswith(str(w) + "/")), None)
        if home is not None:
            names.add(str(home))
            more_paths, idents = _subject(home)
            paths |= more_paths
        holders.append({"holder": unit, "artefact": artefact or "(none recorded)",
                        "names": names, "paths": paths, "identifiers": idents,
                        "copies": copies.get(home, {}) if home is not None else {}})
    cwds: list[tuple[int, Path]] | None = None
    previous: dict[str, str] | None = None
    for root in worktrees:
        try:
            if not _owned(root):
                continue
        except Exception:
            continue
        paths, idents = _subject(root)
        if cwds is None:
            cwds, previous = _process_cwds(), _last_refused_digests()
        digest = _diff_digest(copies.get(root, {}))
        why = editing_now(root, copies.get(root, {}), digest, previous or {}, cwds)
        if not why:
            continue
        holders.append({"holder": f"live worktree {root}", "artefact": str(root),
                        "names": {str(root)}, "paths": paths, "identifiers": idents,
                        "copies": copies.get(root, {}), "diff_digest": digest,
                        "editing": why})
    try:
        holders.extend(_live_landings())
    except Exception:
        pass
    return holders


#: The `surgical_land` options whose value is a repo path the landing writes, split on `=` where
#: the value is `REPOPATH=SRCFILE`. The other valued options carry no path this landing writes.
_LANDING_PATH_OPTIONS = ("--content", "--content-remove", "--resolve", "--drops")
_LANDING_VALUE_OPTIONS = ("-m", "--message", "--verify", "--attempts", "--merge")


def _landing_argv(argv: list[str]) -> tuple[str, set[str]] | None:
    """(message, paths) a `surgical_land` command line lands, or None if it is not one."""
    at = next((i for i, a in enumerate(argv)
               if a == "tools.surgical_land" or a.endswith("tools/surgical_land.py")), None)
    if at is None:
        return None
    message, paths = "", set()
    rest = argv[at + 1:]
    i = 0
    while i < len(rest):
        arg = rest[i]
        key, eq, inline = arg.partition("=")
        if key in _LANDING_PATH_OPTIONS + _LANDING_VALUE_OPTIONS:
            value = inline if eq else (rest[i + 1] if i + 1 < len(rest) else "")
            i += 1 if eq else 2
            if key in ("-m", "--message"):
                message = value
            elif key in _LANDING_PATH_OPTIONS and value:
                paths.add(value.split("=", 1)[0])
            continue
        if not arg.startswith("-"):
            paths.add(arg)
        i += 1
    return message, paths


def _ancestor_pids() -> set[int]:
    """This process and every ancestor of it, read from `/proc/<pid>/stat`. NEVER RAISES."""
    pids, pid = set(), os.getpid()
    while pid > 1 and pid not in pids:
        pids.add(pid)
        try:
            stat = (Path("/proc") / str(pid) / "stat").read_text()
            pid = int(stat.rsplit(")", 1)[1].split()[1])
        except (OSError, ValueError, IndexError):
            break
    return pids


def _live_landings() -> list[dict]:
    """A holder for every `surgical_land` running now, from `/proc`. NEVER RAISES.

    THE THIRD KIND OF HOLDER (director, 2026-10-16). A gated landing runs for up to
    `_landing_grace_seconds()`, and for all of it origin has nothing: the draw re-offered
    b7-slice-3 with its `surgical_land` running (2026-10-06) and weighted-per-win-envelope under pid
    2895736 (2026-10-07), and the ledger read both `not_done`. The landing's own argv names the
    paths it writes and its message, which is everything `held_grade` and `_mid_landing` ask.
    """
    out: list[dict] = []
    try:
        entries = list(Path("/proc").iterdir())
    except OSError:
        return out
    # THIS PROCESS'S OWN LANDING IS NEVER A HOLDER, for the reason the shared tree is not one in
    # `_live_holders`: a ledger read from inside a gate would otherwise find the landing being gated
    # holding the very paths it lands (measured 2026-10-16: the gate red on its own landing).
    mine = _ancestor_pids()
    for entry in entries:
        if not entry.name.isdigit() or int(entry.name) in mine:
            continue
        try:
            argv = [a.decode("utf-8", "replace")
                    for a in (entry / "cmdline").read_bytes().split(b"\0") if a]
        except OSError:
            continue
        landing = _landing_argv(argv)
        if landing is None:
            continue
        message, paths = landing
        out.append({"holder": f"surgical_land pid {entry.name}", "artefact": "(a gated landing)",
                    "names": {f"surgical_land pid {entry.name}"}, "paths": paths,
                    "identifiers": set(), "copies": {}, "message": message})
    return out


def _diff_digest(copies: dict) -> str:
    """One string for a worktree's uncommitted diff: each held path with its mtime and size.

    The owner marker is not in it (`_worktree_subject` drops it), so restamping the marker leaves
    the digest alone and any write to the diff moves it."""
    rows = sorted((rel, c.get("mtime"), c.get("size")) for rel, c in copies.items()
                  if not rel.startswith("/"))
    return hashlib.sha1(repr(rows).encode()).hexdigest()


def _process_cwds() -> list[tuple[int, Path]]:
    """(pid, resolved cwd) for every process this user can read, except this one. NEVER RAISES."""
    out: list[tuple[int, Path]] = []
    try:
        entries = list(Path("/proc").iterdir())
    except OSError:
        return out
    for entry in entries:
        if not entry.name.isdigit() or int(entry.name) == os.getpid():
            continue
        try:
            out.append((int(entry.name), Path(os.readlink(entry / "cwd")).resolve()))
        except OSError:
            continue
    return out


def _last_refused_digests(path: Path | None = None) -> dict[str, str]:
    """Worktree root -> the diff digest recorded at that worktree's latest held-work refusal."""
    try:
        rows = claims_mod._load(_refusals_path(path or CLAIMS_FILE))
    except Exception:
        return {}
    latest: dict[str, tuple[float, str]] = {}
    for row in (rows if isinstance(rows, dict) else {}).values():
        if not isinstance(row, dict) or not row.get("diff_digest"):
            continue
        root, when = str(row.get("artefact") or ""), float(row.get("last_refused_at") or 0.0)
        if root and when >= latest.get(root, (-1.0, ""))[0]:
            latest[root] = (when, str(row["diff_digest"]))
    return {root: digest for root, (_when, digest) in latest.items()}


def editing_now(root: Path, copies: dict, digest: str, previous: dict[str, str],
                cwds: list[tuple[int, Path]], now: float | None = None) -> str:
    """Why someone is editing in `root` now, or "" -- the evidence a live marker alone is not.

    THE DEFECT (2026-10-10). `considered-renewals-falling-from-53-to-3-is-explained` was refused
    128 times by drafts nobody had written to since 2026-10-03. Their markers were fresh because a
    session's renewer (`renew_claims.sh`, a scratchpad loop under pid 2197437) touches every marker
    naming that session every ten minutes for as long as the session lives -- about 105 worktrees,
    restamped together. A lease answers "may the reaper take this tree", not "is anyone working
    in it", and the draw was asking the second question of the first answer.

    THREE LEGS, ANY ONE HOLDS. A live process whose cwd is inside the worktree. A write to the diff
    inside this lane's own claim window (`CLAIM_STALE_SECONDS`) -- the same "moving" test a claim is
    held to, and what keeps a fresh edit held when a watchdog read already recorded its refusal. A
    diff that changed since this worktree's previous refusal (`previous`, by `_diff_digest`). With
    none, the worktree is an untouched draft: its subject is not a reason to refuse.
    """
    resolved = root.resolve()
    for pid, cwd in cwds:
        if cwd == resolved or resolved in cwd.parents:
            return f"pid {pid} is working inside it"
    when = time.time() if now is None else float(now)
    newest = max((c.get("mtime") or 0.0 for rel, c in copies.items() if not rel.startswith("/")),
                 default=0.0)
    if newest >= when - CLAIM_STALE_SECONDS:
        return "its diff was written inside the claim window"
    before = previous.get(str(root))
    if before is not None and before != digest:
        return "its diff changed since its previous refusal"
    return ""


def held_in_other_stores(own: Path, now: float | None = None,
                         stores: list[tuple[Path, float]] | None = None) -> set[str]:
    """Ids held and not stale in every claim store except `own`, each on its own deadline.

    Reads, never sweeps -- `rival_claims`' reason: a draw must not change what another writer holds.
    """
    out: set[str] = set()
    for other, deadline in (stores if stores is not None else claim_stores()):
        if other == own:
            continue
        try:
            rows = claims_mod._load(other)
            stale = {w for w, _rec, _idle in
                     claims_mod.stale_claims(path=other, now=now, stale_after=deadline)}
        except Exception:  # noqa: BLE001 - an unreadable store must not stop the draw
            continue
        if isinstance(rows, dict):
            out |= {w for w, rec in rows.items() if isinstance(rec, dict) and w not in stale}
    return out


def held_by(item: dict, holders: list[dict], *, now: float | None = None,
            vocabulary: tuple[dict[str, int], int] | None = None) -> tuple[dict, str] | None:
    """(holder, reason) when a live holder already holds `item`'s subject, else None."""
    return held_grade(item, holders, now=now, vocabulary=vocabulary)[0]


def _stale_copy(holder: dict, path: str, item: dict) -> str:
    """Why the holder's copy of `path` is a STALE SIBLING rather than work in hand, or "".

    A LIVE LEASE IS NOT LIVE WORK ON EVERY PATH (2026-10-10). `the-arrears-like-for-like-is-a-
    tracked-tool` was refused 58 times by `.claude/worktrees/agent-a5cc99fa24f34feed`, whose marker
    a renewer kept fresh while its untracked copy of `docs/market_research/debt_and_collections.md`
    had no write since 2026-10-05 -- a file origin had tracked for days. Two shapes are stale:
    an UNTRACKED copy of a path origin/main tracks (the worktree's base predates the file, so the
    copy is a snapshot, not an edit), and a copy with no write since the item was written (the
    holder cannot be working toward an item it last touched before the item existed). Focus rows
    carry `written_at` from `delivery_seat.stamp_focus_written_at`, kept while a row is unchanged;
    a row it could not date has none, and only the first shape reaches it. An ungraded copy returns "" and
    refuses as before: this leg only ever releases a refusal it can name the reason for.
    """
    copy = (holder.get("copies") or {}).get(path)
    if not copy:
        return ""
    if copy.get("untracked") and copy.get("origin_tracks"):
        return "an untracked copy of a path origin/main tracks"
    mtime = copy.get("mtime")
    written = float(item.get("written_at") or 0.0)
    if mtime is not None and written and mtime < written:
        stamp = datetime.datetime.fromtimestamp(mtime, datetime.timezone.utc).strftime(
            "%Y-%m-%dT%H:%MZ")
        return f"no write since {stamp}, before the item was written"
    return ""


def _new_files_naming(item: dict, holder: dict, now: float,
                      vocabulary: tuple[dict[str, int], int]) -> list[tuple[str, list[str]]]:
    """(path, shared tokens) for each file the holder CREATED and is still writing whose name
    shares `_RIVAL_TOKEN_COUNT` ledger-rare tokens with the item's id.

    THE DEFECT (2026-10-10). Home-mover retention was drawn three times while `/var/tmp/se-mover`
    built it. The item named one path the holder did not hold and one identifier its diff did not
    change, so neither leg above saw it; the holder's own new files said it outright --
    `simulation/move_out_notice_feed.py`, `interface/contracts/move_out_notice_seam.py`. A file a
    worktree created is what it is building; a modified file is often only what it touches.

    CREATED: untracked, and not a path origin/main tracks (that is `_stale_copy`'s snapshot shape).
    NOT A SHARED ROOM (`claims_mod._informative`) and NOT A DATE: measured over 406 ids on
    2026-10-10, the only other refusals were a `docs/staging/` finding sharing `2026` and `10`, or
    `finding` and `settled`, with ids it was not building.
    STILL WRITING: written inside this lane's own claim deadline, and after the item was written.
    An idle agent worktree whose lease a renewer keeps fresh holds new files for days; the window
    is the one a claim is held on, so a holder is held to the same "moving" test a claim is.
    """
    counts, population = vocabulary
    since = max(float(item.get("written_at") or 0.0), now - CLAIM_STALE_SECONDS)
    focus_id = str(item.get("id") or "")
    hits = []
    for path, copy in sorted((holder.get("copies") or {}).items()):
        if (path.startswith("/") or not copy.get("untracked") or copy.get("origin_tracks")
                or (copy.get("mtime") or 0.0) < since or not claims_mod._informative(path)):
            continue
        shared = [t for t in _distinctive_shared(focus_id, Path(path).stem, counts, population)
                  if not t.isdigit()]
        if len(shared) >= _RIVAL_TOKEN_COUNT:
            hits.append((path, shared))
    return hits


def held_grade(item: dict, holders: list[dict], *, now: float | None = None,
               vocabulary: tuple[dict[str, int], int] | None = None
               ) -> tuple[tuple[dict, str] | None, list[tuple[dict, str]]]:
    """(refusal, context): the refusal `held_by` returns, and every holder the item only MENTIONS.

    KEYED ON THE SUBJECT, NOT THE ID. The id is exactly what a re-mint changes. The fourth PB4 draw
    named no path the job held; it named `_bill_shock_base`, which the held worktree's diff changes
    on thirteen lines. So two legs: a path the item names that the holder holds, and an identifier
    the item names that the holder's diff changes.

    THE PATH LEG REFUSES ONLY ON A PATH THE ITEM ASKS TO CHANGE (`_paths_asked_to_change`). A held
    path the prose names as context -- under a read verb, or under no verb -- is returned in
    `context` and drawn anyway, so the doorbell can name the holder beside the work. The identifier
    leg is unchanged: a name the holder's diff changes is a subject whatever verb the prose uses.

    A HELD PATH WHOSE COPY IS STALE (`_stale_copy`) DOES NOT REFUSE. It goes to `context` with its
    reason, so the doorbell names the stray copy beside the drawn work.

    A THIRD LEG, ON THE NAMES OF FILES THE HOLDER CREATED (`_new_files_naming`), for the item that
    names neither a held path nor a changed identifier. `vocabulary` is `_ledger_vocabulary`'s pair,
    read from this lane's live ledger when not given.

    AND ONE LEG ON THE ID, FOR A LANDING IN FLIGHT ONLY (2026-10-25). A running `surgical_land`
    whose `-m` names this id is landing work on it now, so a second lane drawing it collides
    whether that landing finishes the item or not. `_mid_landing` already read this for the ledger
    and the draw did not. It is NOT widened to origin commits that name the id: replayed over 7
    days, that leg fired on 62 of 238 continuations, nearly all on the hand-off commit that created
    them (`SEAT_FINDING_A_COMMIT_NAMING_A_CONTINUATION_IS_NOT_ITS_FINISH_REPLAYED_AGAIN_2026-10-25`).
    The same hand-off shape costs this leg only the landing's own minutes.
    """
    when = time.time() if now is None else float(now)
    prose = _item_prose(item)
    named_paths = {m.group(0).rstrip(".)") for m in _NAMED_PATH.finditer(prose)}
    idents = _identifiers(prose)
    context: list[tuple[dict, str]] = []
    item_id = str(item.get("id") or "")
    named_id = (re.compile(r"(?<![\w-]){}(?![\w-])".format(re.escape(item_id)))
                if item_id else None)
    for holder in holders:
        if any(n and n in prose for n in holder.get("names") or ()):
            continue
        if named_id and named_id.search(str(holder.get("message") or "")):
            return (holder, f"is landing it now: its message names {item_id}"), context
        reasons = []
        shared_paths = sorted(p for p in named_paths & set(holder.get("paths") or ())
                              if claims_mod._informative(p))
        asked = _paths_asked_to_change(prose, set(shared_paths)) if shared_paths else set()
        stale = {p: why for p in sorted(asked) if (why := _stale_copy(holder, p, item))}
        asked -= set(stale)
        if asked:
            reasons.append("holds " + ", ".join(sorted(asked)))
        shared_idents = sorted(idents & set(holder.get("identifiers") or ()))
        if shared_idents:
            reasons.append("its uncommitted diff changes " + ", ".join(shared_idents))
        if not reasons and holder.get("copies"):
            if vocabulary is None:
                vocabulary = _ledger_vocabulary(CLAIMS_FILE)
            created = _new_files_naming(item, holder, when, vocabulary)
            if created:
                reasons.append("is building " + ", ".join(p for p, _w in created[:3])
                               + " (new files sharing " + ", ".join(created[0][1])
                               + " with this id)")
        if reasons:
            return (holder, " and ".join(reasons)), context
        if stale:
            context.append((holder, "holds a STALE copy of " + "; ".join(
                f"{p} ({why})" for p, why in stale.items())))
        elif shared_paths:
            context.append((holder, "holds " + ", ".join(shared_paths)))
    return None, context


def held_note(skipped: list[tuple[dict, dict, str]],
              context: list[tuple[dict, dict, str]] | None = None) -> str:
    """The doorbell line naming every item the draw walked past because a live holder has it, and
    every drawn-anyway item whose prose names a held path only as context."""
    out = ""
    if skipped:
        named = "; ".join(f"`{item.get('id')}` -- {holder['holder']} (artefact "
                          f"{holder['artefact']}"
                          + (f"; {holder['editing']}" if holder.get("editing") else "")
                          + f") {reason}" for item, holder, reason in skipped)
        out += ("HELD-WORK CHECK (systemd and live worktrees, run at draw time): the draw REFUSED "
                f"{len(skipped)} item(s) because a running job or a live worktree already holds "
                f"the subject each asks to change -- {named}. Nothing was claimed for them and "
                "nothing was released. If one is NOT the held work, say so in docs/staging/ and "
                "name the holder; do not re-mint it. ")
    if context:
        named = "; ".join(f"`{item.get('id')}` -- {holder['holder']} {reason}"
                          for item, holder, reason in context)
        out += ("HELD-WORK CHECK, CONTEXT ONLY, NOT REFUSED: these items name a held path but no "
                f"change verb governs it, so they stay drawable -- {named}. Read the holder's diff "
                "before you edit that path. ")
    return out


#: The (item, holder, reason) triples the last `next_item` walk refused as held. Read by `draw`.
LAST_HELD_SKIPS: list[tuple[dict, dict, str]] = []
#: The (item, holder, reason) triples the last walk ANNOTATED: a held path named as context only.
LAST_HELD_CONTEXT: list[tuple[dict, dict, str]] = []

#: Every held-work refusal by id, first and latest, for `delivery_seat`'s brief. A refusal that
#: reached only the supervisor journal is how a focus item looked, in the brief, exactly like one
#: the draw chose not to take: 2026-10-09 21:28Z on, every tick, and nothing the seat read said so.
HELD_REFUSALS_FILE = CLAIMS_FILE.with_suffix(".refusals.json")
#: Rows older than this are dropped at write: the brief reads one stretch, and this store is never
#: emptied by a release, so it needs a bound. A week is two days of orientations past any stretch.
HELD_REFUSALS_KEEP_SECONDS = 7 * 86400


def _refusals_path(store: Path) -> Path:
    """The refusals store beside a given claims store, for `_ledger_path`'s reason."""
    return store.with_suffix(".refusals.json")


def record_held_refusals(skipped: list[tuple[dict, dict, str]], *, now: float | None = None,
                         path: Path | None = None) -> None:
    """Write each refused id with its holder, artefact and contested subject. Never raises."""
    if not skipped:
        return
    when = time.time() if now is None else float(now)
    target = _refusals_path(path or CLAIMS_FILE)
    try:
        with claims_mod._exclusive(target):
            rows = claims_mod._load(target)
            rows = {k: v for k, v in (rows if isinstance(rows, dict) else {}).items()
                    if isinstance(v, dict)
                    and when - float(v.get("last_refused_at") or 0.0) < HELD_REFUSALS_KEEP_SECONDS}
            for item, holder, reason in skipped:
                fid = str(item.get("id") or "")
                if not fid:
                    continue
                prev = rows.get(fid) or {}
                rows[fid] = {"first_refused_at": float(prev.get("first_refused_at") or when),
                             "last_refused_at": when,
                             "times": int(prev.get("times") or 0) + 1,
                             "holder": holder.get("holder"), "artefact": holder.get("artefact"),
                             "contested": reason, "diff_digest": holder.get("diff_digest")}
            claims_mod._save(rows, target)
    except Exception:  # noqa: BLE001 - `draw` never raises, and this sits inside it
        return


def held_refusals_since(cutoff: float, *, path: Path | None = None) -> list[dict]:
    """Every id the held-work check refused at or after `cutoff`, newest first, with its holder."""
    try:
        rows = claims_mod._load(_refusals_path(path or CLAIMS_FILE))
    except Exception:
        return []
    out = [dict(row, id=fid) for fid, row in (rows if isinstance(rows, dict) else {}).items()
           if isinstance(row, dict) and float(row.get("last_refused_at") or 0.0) >= float(cutoff)]
    return sorted(out, key=lambda r: -float(r.get("last_refused_at") or 0.0))


def empty_turn_note(skipped: list[tuple[dict, str]]) -> str:
    """The doorbell line naming every item the draw skipped after its empty turns."""
    if not skipped:
        return ""
    named = "; ".join(f"`{item.get('id')}` ({why})" for item, why in skipped)
    return (f"EMPTY-TURN STOP: the draw skipped {len(skipped)} item(s) -- {named}. Rewrite the row "
            "or land against it to offer it again. ")


#: Items `next_item` skipped on its last walk because they came back empty too often, with why.
LAST_EMPTY_TURN_SKIPS: list[tuple[dict, str]] = []


def _empty_turn_runs(path: Path | None) -> dict:
    """The executor log's empty-turn runs, on the production call only. Never raises.

    An explicit `path` is a test's isolated claim store and must not read the live log, the same
    rule `held_in_other_stores` follows; a test that wants runs patches this function.
    """
    if path is not None:
        return {}
    try:
        from background import seat_executor

        return seat_executor.empty_streaks()
    except Exception:  # noqa: BLE001 - fail open: a lane that offers nothing is the worse silence
        return {}


def next_item(now: float | None = None, path: Path | None = None, *,
              admit=None) -> dict | None:
    """The highest-ranked focus item that is not an atom and not already claimed, or None.

    `admit`, when given, is a predicate an item must also pass -- the director's tick mode uses it
    (background/tick_mode.py) to walk past machinery to the next product item. It SKIPS, like an
    embargo, and never stops the walk.

    ORDER IS THE SEAT'S ORDER. `focus` is ordered and its first entry is what it judged mattered
    most; this walks that order and takes the first free one, so a claimed head does not block the
    tail and the tail never jumps the head.
    """
    store = path or CLAIMS_FILE
    sweep_stale(now=now, path=store)
    taken = held(store)
    # AN ID HELD IN THE OTHER STORE IS TAKEN TOO (2026-10-03). `rival_claims` already said so in
    # the doorbell, but only AFTER the draw, so the executor drew
    # `build-the-supplier-dd-stopping-rule` twice in one afternoon while a scheduled worker held it
    # in `.seat_work_in_hand.json` -- and `run_once` then claimed the same id into that store,
    # overwriting the holder's row with its own and releasing it at hand-back. Only on the
    # production call: an explicit `path` is a test's isolated store, and it must not read live.
    if path is None:
        taken |= held_in_other_stores(store, now=now)
    # SUPERSESSION IS A FACT ABOUT THE INSTRUCTION, AND IT IS HELD IN TWO STORES (2026-09-03).
    # `live()` retires a refuted continuation, so the loop below inherits the filter for free. The
    # `focus` loop does NOT: `seat_executor` promotes a continuation into `focus` at derivation, so
    # a retired entry survives there as a twin that never learned it was refuted, and `focus` is
    # walked precisely when the continuation loop declines.
    #
    # THE CLAIM IS WHAT UNMASKS IT, WHICH IS WHY IT READ AS FIXED. While the correction is
    # unclaimed it is returned by the first loop and the twin is unreachable. The moment a seat
    # CLAIMS the correction -- i.e. for exactly as long as the real work is in flight -- the first
    # loop skips it, the second returns the refuted twin, and every tick is handed the instruction
    # the seat already disproved. Measured: at 17:59 this returned
    # `land-the-live-world-undecomposed-floor-leg`, whose own text says to `git add` a file deleted
    # four hours earlier, while the relaunched measurement was running.
    retired = _retired_ids()
    # THE INTERACTIVE SEAT'S OWN CONTINUATION FIRST, AND ONLY WHILE IT IS FRESH (2026-08-31).
    # The periodic seat RE-DERIVES focus from the state of the tree every three hours; it does not
    # inherit what a session that just did four hours of work already knew. That judgement used to
    # die at the turn boundary and the director restarted it by hand -- which he named as the
    # biggest single drag on the project. It is offered ahead of `focus` because it is strictly
    # fresher: a continuation is minutes old and written by a session holding the whole context,
    # where a focus item is up to three hours old and re-derived from the tree.
    #
    # `live()` drops anything past its window, so a continuation cannot outlive the tree it
    # reasoned about -- see `seat_continuation`'s note on why that expiry is load-bearing and not
    # tidying. Wrapped because `draw` documents that a lane which can throw takes every other lane
    # down with it, and a handoff store must never cost the machine a tick.
    #
    # AND THE ORDER IS NOT UNCONDITIONAL, because the freshness argument above expires with use
    # (2026-09-06). It holds for a FIRST continuation and fails for the fifth in one programme:
    # once the lane is writing its own next item every turn, "fresher than focus" describes a
    # lane feeding itself, and `live()` is walked to exhaustion before the `focus` loop is reached
    # at all. Measured: twelve consecutive continuation draws, 94 ledger rows, and not one focus
    # id ever drawn -- the second loop was unreachable by construction, not by ranking.
    #
    # So after `SELF_HANDOFF_CHAIN_LIMIT` self-issued hand-offs the sources SWAP and focus is
    # consulted first. It is a swap and never a suppression: whichever source is asked second
    # still answers when the first has nothing, so a chained lane with an empty focus list keeps
    # its continuation and no turn is spent idle. Drawing a focus item stamps `source: focus` on
    # the ledger's newest row, which breaks the chain and restores the ordinary order -- the
    # reset needs no separate state and cannot drift out of step with the draw it describes.
    #
    # THAT RESET WAS LATCHED OFF FOR TEN DAYS AND THE SWAP NEVER SWAPPED BACK (fixed 2026-09-16).
    # The sentence above is true of a focus row the promoter never touched and false of every one
    # it did -- `record_draw` read the CONTINUATION STORE to decide `source`, and a promoted focus
    # row is in it, so the draw that was supposed to break the chain EXTENDED it. Measured: the
    # 16:00 and 16:31 draws on 2026-09-16 were `focus[0]` and `focus[1]` in the seat's own order,
    # taken by `_focus` with the swap armed, both stamped `continuation`/`self_issued: True`, and
    # the chain stood at 5. The failure is the mirror of the one the limit was written for -- the
    # continuation source permanently second, which is the mechanism the director named as the
    # biggest single drag on the project -- and the tests could not see it because their fixture
    # writes focus rows the promoter has not touched. `_named_by_live_direction` is the repair.
    # AN EMBARGO SKIPS THE ITEM AND NEVER STOPS THE WALK (2026-09-18). Both loops `continue` past
    # an embargoed row rather than returning None, and the distinction is the whole mechanism: an
    # item that cannot be started for nine hours must not hold the lane shut for nine hours behind
    # it. Returning None here would convert a stale instruction into an IDLE MACHINE, trading one
    # wasted invocation for every invocation in the window -- strictly worse than the defect being
    # repaired, and the failure `draw`'s own six-day walkover already paid for once.
    # A HELD ITEM IS SKIPPED, LIKE AN EMBARGO, and the walk goes on (see `held_by`). Asked LAST in
    # each filter and probed at most once per walk, because it shells out to systemd and git and
    # the ordinary walk ends at the first unclaimed row. The skips are kept so `draw` can name the
    # holder: a refusal that does not say why is how a wrong refusal stays invisible.
    LAST_HELD_SKIPS.clear()
    LAST_HELD_CONTEXT.clear()
    LAST_FINISHED_SKIPS.clear()
    LAST_STRETCH_SKIPS.clear()
    LAST_AREA_STOP_SKIPS.clear()
    LAST_EMPTY_TURN_SKIPS.clear()
    # THREE EMPTY TURNS STOP AN ID (director, 20 Nov; `seat_executor.EMPTY_TURNS_BEFORE_STOP`).
    # A skip like an embargo, asked in BOTH sources, so dropping one copy cannot bring it back.
    empty_runs = _empty_turn_runs(path)

    def _emptied(item) -> bool:
        if not empty_runs or item.get("id") not in empty_runs:
            return False
        from background import seat_executor

        why = seat_executor.stopped_after_empty_turns(
            item, empty_runs, landed_at=last_landing(item["id"], path=store)[0])
        if why:
            LAST_EMPTY_TURN_SKIPS.append((item, why))
        return bool(why)

    probed: list[list[dict]] = []
    vocabulary: list[tuple[dict[str, int], int]] = []

    def _finished(item) -> bool:
        sha = finished_on_origin(item, path=store)
        if sha:
            LAST_FINISHED_SKIPS.append((item, sha))
        return sha is not None

    def _held(item) -> bool:
        if not probed:
            probed.append(_live_holders())
            vocabulary.append(_ledger_vocabulary(store))
        hit, context = held_grade(item, probed[0], now=now, vocabulary=vocabulary[0])
        if hit is not None:
            LAST_HELD_SKIPS.append((item, hit[0], hit[1]))
        else:
            LAST_HELD_CONTEXT.extend((item, holder, why) for holder, why in context)
        return hit is not None

    def _continuation():
        # Wrapped because `draw` documents that a lane which can throw takes every other lane
        # down with it, and a handoff store must never cost the machine a tick.
        try:
            for item in seat_continuation.live(now=now):
                if (item.get("id") and item["id"] not in taken and not _embargoed(item, now)
                        and not _stretched(item)
                        and (admit is None or admit(item)) and not _result_landed(item)
                        and not _finished(item) and not _emptied(item)
                        and not _held(item)):
                    return item
        except Exception:
            return None
        return None

    # AN EMBARGO IS ON THE WORK, NOT ON ONE STORE'S COPY OF IT (2026-10-02). A focus row and a
    # continuation can carry the same id; when only the continuation states the embargo, the focus
    # row drew straight past it -- `restore-the-journey-decision-for-an-svt-conversion` was handed
    # to a tick at 07:27 while its own continuation said not before 11:30, a retake was on the box,
    # and only the item's prose stopped a second long run being launched beside it.
    def _continuation_embargoes() -> set:
        try:
            return {c["id"] for c in seat_continuation.live(now=now)
                    if c.get("id") and _embargoed(c, now)}
        except Exception:
            return set()

    # THE CORRECTNESS STRETCH (director, 26 Oct): a focus row naming a held atom is the same feature
    # work the BUILD draw refuses, reached by the other route. A claimed one is `taken`, not here,
    # so work already under way is not revoked.
    refused = _stretch_refusals()

    def _stretched(item) -> bool:
        why = refused.get(item.get("id"))
        if why:
            LAST_STRETCH_SKIPS.append((item, why))
        return bool(why)

    def _focus():
        held_ids = _continuation_embargoes()
        for item in direction_mod.unreachable_focus(_atom_ids()):
            if (item.get("id") and item["id"] not in taken and not _stretched(item)
                    and item["id"] not in retired and not _embargoed(item, now)
                    and item["id"] not in held_ids
                    and (admit is None or admit(item)) and not _result_landed(item)
                    and not _finished(item) and not _emptied(item)
                    and not _held(item)):
                return item
        return None

    # W1's stop condition: a fix in a stopped area is refused and its area's map item is offered
    # in its place -- the queued one if either store has it, else the one W1 words.
    stops = _area_stops()

    def _queued_map(area: str):
        try:
            pool = list(seat_continuation.live(now=now))
        except Exception:
            pool = []
        pool += list(direction_mod.unreachable_focus(_atom_ids()))
        return next((c for c in pool if c.get("id") and is_map_item(c, area)), None)

    def _area_stopped(item):
        """None to take `item`; a map item to take instead; False to skip it."""
        if not stops:
            return None
        area = item_area(item, stops)
        if area is None or is_map_item(item, area):
            return None
        LAST_AREA_STOP_SKIPS.append((item, stops[area]))
        sub = _queued_map(area) or area_map_item(area, stops[area])
        if (sub["id"] in taken or sub["id"] in retired or _embargoed(sub, now)
                or _finished(sub) or _emptied(sub) or _held(sub)):
            return False
        return sub

    def _stop_filtered(source):
        def walk():
            item = source()
            while item is not None:
                verdict = _area_stopped(item)
                if verdict is None:
                    return item
                if verdict:
                    return verdict
                taken.add(item["id"])  # this walk only: skip it and ask the source again
                item = source()
            return None
        return walk

    # Two legs: the lane feeding itself, or the live record's focus waiting through a run of
    # continuations of any author since focus was last drawn (`_focus_waited_through`).
    chained = (_self_issued_chain(store) >= SELF_HANDOFF_CHAIN_LIMIT
               or _focus_waited_through(store) >= SELF_HANDOFF_CHAIN_LIMIT)
    for source in (_focus, _continuation) if chained else (_continuation, _focus):
        item = _stop_filtered(source)()
        if item is not None:
            return item
    return None


def why_no_focus_item(now: float | None = None, *, direction_path: Path | None = None,
                      stores: list[tuple[Path, float]] | None = None) -> str:
    """Why `next_item` returned no focus item, item by item, naming each claim and its holder.
    Read straight after a `None` from `next_item`, whose skip lists it reuses.

    WHY (22 Nov): the executor stood down every tick from 13:25Z to 15:26Z with "no unclaimed focus
    item" while origin's focus held four unclaimed items. The cause was not a claim: the seat's
    12:23Z record was refused by `direction.validate` and left on disk, so `read_direction` read
    NO direction at all -- and the stand-down line said the same words either way.
    """
    try:
        record_path = direction_path or direction_mod.DIRECTION_PATH
        direction = direction_mod.read_direction(direction_path)
        if direction is None:
            try:
                import yaml
                problems = direction_mod.validate(
                    yaml.safe_load(Path(record_path).read_text(encoding="utf-8")))
            except Exception as exc:  # noqa: BLE001 - named, never swallowed
                problems = [f"unreadable: {exc!r}"]
            return (f" -- there is NO DIRECTION: {record_path} is read as no record, so no focus "
                    f"item exists to draw ({'; '.join(problems[:2]) or 'no oriented_at'})")
        if not direction.is_live(None if now is None else datetime.datetime.fromtimestamp(
                now, datetime.timezone.utc)):
            return (f" -- the direction record oriented at {direction.oriented_at.isoformat()} has "
                    f"EXPIRED ({direction_mod.FOCUS_MAX_AGE_HOURS:g} h), so its focus is not drawn")
        atoms = _atom_ids()
        rows: dict[str, tuple[str, dict]] = {}
        for store, _deadline in (stores if stores is not None else claim_stores()):
            try:
                for wid, rec in (claims_mod._load(store) or {}).items():
                    if isinstance(rec, dict):
                        rows.setdefault(wid, (store.name, rec))
            except Exception:  # noqa: BLE001 - an unreadable store names nothing
                continue
        skips = {it.get("id"): why for lst in (LAST_FINISHED_SKIPS, LAST_STRETCH_SKIPS,
                                               LAST_AREA_STOP_SKIPS, LAST_EMPTY_TURN_SKIPS)
                 for it, why in lst}
        skips.update({it.get("id"): f"held by {holder}: {why}"
                      for it, holder, why in LAST_HELD_SKIPS})
        clock = time.time() if now is None else now
        out = []
        for item in direction.focus:
            fid = item.get("id")
            if not fid:
                continue
            if fid in rows:
                store_name, rec = rows[fid]
                age = (clock - float(rec.get("claimed_at") or clock)) / 60
                why = (f"CLAIMED in {store_name} {age:.0f} min ago by "
                       f"{str(rec.get('note') or 'a holder that left no note')[:120]!r}")
            elif fid in atoms:
                why = "an atom id, which the atom draw reaches and this lane does not"
            elif fid in skips:
                why = f"skipped: {str(skips[fid])[:160]}"
            else:
                why = ("skipped by an embargo, a retirement, tick mode or a landed result "
                       "(none of which is recorded by name)")
            out.append(f"{fid}: {why}")
        return (" -- " + " | ".join(out)) if out else " -- the live direction has an empty focus"
    except Exception as exc:  # noqa: BLE001 - a reason that cannot be built must not cost the tick
        return f" -- (why could not be read: {exc!r})"


def draw(now: float | None = None, path: Path | None = None, *, claim: bool = True) -> str | None:
    """Return the next delivery item's doorbell, or None. Claims it only if `claim`.

    WHY `claim` EXISTS, AND IT IS THE DEFECT THAT MADE THIS LANE DELIVER NOTHING FOR SIX DAYS.

    Measured 2026-08-31 over the whole supervisor log: the line this lane's DRAW writes
    (`"LANE 0 DELIVERY:"`) appears **68** times; the DOORBELL text it produces
    (`"LANE 0 DELIVERY --"`) appears **zero** times, here or in any other ledger. Sixty-eight items
    claimed, none delivered, every one of them swept back into the pool 100 minutes later as an
    abandoned claim.

    The cause is that `find_work()` has TWO callers with different powers:

      * `background/supervisor.py` polls it every ~2 minutes as an INDEPENDENT ESCALATION WATCHDOG.
        Its own `grant_turn` docstring says it "performs ZERO pane writes" -- it draws for the
        alarm signal and THROWS THE REASON AWAY.
      * `.claude/hooks/pull_next_work.py`, the Stop hook, calls the same draw at a turn boundary
        and is the only thing that actually feeds work to a session.

    Claiming inside `draw()` meant the watchdog took the item first -- ~2-minute polling against a
    turn boundary is not a race, it is a walkover -- and by the time the transport asked, the item
    was `held()` and `next_item` skipped it. **A DRAW IS NOT A DELIVERY, and this lane counted one
    as the other.** It also logged the claim as a success, which is why it failed quietly for six
    days across two separate sessions looking directly at it.

    So the claim now belongs to the caller that can deliver. `claim=False` is the watchdog's read:
    it sees exactly what would be handed out, and hands out nothing.

    NEVER RAISES. This sits inside `supervisor._self_refill_draw`, and a lane that can throw takes
    every other lane down with it -- an empty feasible set is a defect in the dials (Rule 0), and
    a crashing lane is the worst way to produce one.
    """
    try:
        item = next_item(now=now, path=path)
        record_held_refusals(list(LAST_HELD_SKIPS), now=now, path=path)
        held = (held_note(list(LAST_HELD_SKIPS), list(LAST_HELD_CONTEXT))
                + finished_note(list(LAST_FINISHED_SKIPS))
                + stretch_note(list(LAST_STRETCH_SKIPS))
                + area_stop_note(list(LAST_AREA_STOP_SKIPS))
                + empty_turn_note(list(LAST_EMPTY_TURN_SKIPS)))
        if item is None:
            return None
        if not claim:
            return doorbell(item) + held
        store = path or CLAIMS_FILE
        claims_mod.claim(item["id"], note=str(item.get("what") or "")[:200], paths=[],
                         path=store, now=now)
        # AFTER the claim and with the claim's own instant: the ledger records what was handed
        # out, so a draw that failed to claim must not appear in it.
        #
        # THE WHOLE DOORBELL IS THE TEXT, not `item["what"]`: the claim's note is truncated at 200
        # characters and the paths an item names are as often in `done_means` as in `what` -- this
        # very repair's own item named `background/delivery_lane._disposition` in its first line
        # and `tools/surgical_land` in its last.
        rec = claims_mod._load(store).get(item["id"]) or {}
        record_draw(item["id"], float(rec.get("claimed_at") or 0.0), path=store,
                    text=doorbell(item))
        _record_estimate(item, float(rec.get("claimed_at") or 0.0), store)
        return doorbell(item) + held
    except Exception:
        return None


def _cost_text(item: dict) -> str:
    return " ".join(str(item.get(k) or "") for k in ("what", "why", "done_means"))


def _cost_ledger(store: Path) -> Path:
    """Beside the claims store, so a test store carries its own (see `_ledger_path`)."""
    return store.with_suffix(".costs.jsonl")


def _record_estimate(item: dict, when: float, store: Path) -> None:
    """THE ESTIMATE, written when the item is handed out and before any of it is spent, so the
    miss is measurable (director, 24 Oct: "When an item lands, record its actual cost beside its
    estimate"). The actual is read later by `tools.work_cost_estimate` from the sessions that bound
    a landing to this id. Never raises: it runs inside `draw()`."""
    try:
        from tools import work_cost_estimate as cost
        est = cost.estimate(cost.item_class(_cost_text(item)), cost.load_fit())
        cost.record({"event": "drawn", "id": item["id"], "at": when, "estimate": est},
                    _cost_ledger(store))
    except Exception:
        return


def _cost_flag(item: dict) -> str:
    try:
        from tools import work_cost_estimate as cost
        return cost.flag_note(_cost_text(item))
    except Exception:
        return ""


def hand_off_focus(focus_id: str, done_means: str, now: float | None = None) -> dict:
    """Turn a FOCUS ITEM into a CONTINUATION a tick can actually take.

    THE HALF THAT WAS MISSING, and it is why zero of three focus items were ever drawn by the
    executor. `seat_executor.run_once` stands down on a re-derived focus item while an interactive
    seat is live -- correctly: nobody handed it over, and the live seat may be part-way through it
    with nothing claimed, which the path guard cannot see. A handed-off continuation runs. So the
    stand-down was never the defect; the defect was that NOTHING turned the first into the second,
    and the mechanism sat with a full queue on one side and an empty store on the other.

    IT WAS "A DELIBERATE ACT ONLY", AND THAT WAS WRONG -- corrected 2026-09-01, beside the claim.
    This docstring said auto-promoting "would defeat the stand-down it exists beside and hand an
    unattended writer work a live seat is mid-way through". The first half was refuted by
    measurement: `seat_executor._interactive_seat_is_live` is true whenever ANY session is running
    and one always is, so there was no stand-down left to defeat -- the log recorded thirty-two
    consecutive declines across five work ids and not one turn. A refusal whose condition is never
    false protects nothing. The second half was real and is now answered by ORDERING rather than by
    never promoting: `seat_executor._promote_to_handoff` writes the handoff on the tick that
    DECLINES the work, so a live seat mid-way through keeps the rest of the cycle to land something
    the path guard can see, and only the tick after that takes it.

    So this remains the seat's own command AND is now the executor's promotion route, with the
    same refusal in both mouths. What it removed first was the FRICTION, which is what stopped the
    seat doing it by hand: three long prose fields it had already written into `DIRECTION.yaml`.

    `done_means` IS SUPPLIED BY THE CALLER, BECAUSE A FOCUS ITEM DOES NOT HAVE ONE. The direction
    that asked for this wiring said `--hand-off` "takes exactly the fields a focus item has"; it
    does not. `direction.unreachable_focus` yields `id`, `what` and `why` -- three of the four --
    and `seat_continuation.hand_off` REFUSES without the fourth, for a reason worth keeping: "a
    tick handed a topic writes a restatement of it". Where a focus item states done-ness at all it
    is prose inside `what`, and scraping it out by marker would manufacture the field rather than
    carry it. So the one field that cannot be inherited is the one the caller types, and it is
    also the one carrying the judgement.
    """
    for item in direction_mod.unreachable_focus(_atom_ids()):
        if item.get("id") == focus_id:
            # A FINISH SURVIVES THE RE-DERIVATION THAT PRODUCED THIS ROW (2026-09-06). The focus
            # list is a standing document; it does not change because a tick finished something,
            # and `seat_executor._promote_to_handoff` runs on every stand-down. So without this,
            # `--release` bought about an hour and the same prose came back with a fresh clock --
            # measured on this repair's own doorbell, promoted again seventeen minutes after the
            # commit that satisfied it. Both mouths carry it, and the check is against the
            # ORIENTATION rather than a timer: the seat restating the row is what spends the
            # retirement, exactly as the promotion's own `done_means` already told the reader.
            retired_under = seat_continuation.retirement_orientation(focus_id)
            if retired_under is not None and retired_under == current_orientation():
                raise ValueError(
                    f"{focus_id!r} was RETIRED as finished under the orientation still in force "
                    f"({retired_under}). Re-promoting it would hand a spent instruction to the "
                    "next tick with a fresh six-hour window on prose nobody has re-read. It "
                    "becomes promotable again when the seat orients and still names it. A session "
                    "that means to re-issue it with NEW words can, through "
                    "`seat_continuation --hand-off`, which is the route that carries a judgement "
                    "rather than a re-derivation.")
            return seat_continuation.hand_off(
                focus_id, item.get("what") or "", item.get("why") or "", done_means,
                lane=item.get("lane"), now=now)
    raise KeyError(
        f"{focus_id!r} is not a live, draw-unreachable focus item. Handing off something the "
        "draw can already reach would create a second route to the same work, which is the "
        "duplication the path-keyed guard exists to refuse.")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--release", metavar="FOCUS_ID",
                    help="mark a delivery-lane item finished and free its claim")
    ap.add_argument("--hand-off", nargs=2, metavar=("FOCUS_ID", "DONE_MEANS"),
                    help="promote a focus item to a continuation a tick can take, carrying its "
                         "what/why across and taking the done-means it does not have")
    ap.add_argument("--landed", metavar="FOCUS_ID",
                    help="bind the paths of a just-landed commit to a claim, restarting its "
                         "deadline from that commit's own timestamp")
    ap.add_argument("--landed-under", nargs=2, metavar=("FOCUS_ID", "OTHER_FOCUS_ID"),
                    help="credit a DRAWN id with the landing already bound to another id, for "
                         "work that landed under a different name; writes the draw ledger only, "
                         "takes no claim and restarts no deadline")
    ap.add_argument("--premise-spent", nargs=3, metavar=("FOCUS_ID", "COMMIT", "REASON"),
                    help="record that this drawn id's window closed because COMMIT had already "
                         "spent its premise -- the third disposition, for work there was nothing "
                         "left to deliver on. COMMIT must be an ancestor of origin/main.")
    ap.add_argument("--commit", default="HEAD",
                    help="which commit --landed reads its paths from (default: HEAD)")
    ap.add_argument("--since", default=None, metavar="REF",
                    help="read --landed's paths as what the commit ADDED to REF, instead of "
                         "letting publication decide. The escape an ambiguous merge's refusal "
                         "names: on an already-pushed merge both parents are ancestors of "
                         "origin/main, so nothing can say which side this lane added")
    ap.add_argument("--sweep", action="store_true",
                    help="return abandoned claims to the pool")
    ap.add_argument("--embargoed", action="store_true",
                    help="which live items state a draw-time embargo, and until when")
    args = ap.parse_args(argv)
    if args.embargoed:
        # THE SKIP HAS TO BE INTERROGABLE, or it is the same shape as no skip. `next_item` walks
        # past an embargoed row in silence -- correctly, since it has work to hand out -- so this
        # is the only place a human asking "why was that not offered?" gets an answer, and it
        # prints BOTH sides of the partition so an empty list reads as "nothing embargoed" rather
        # than as "the reader is broken".
        #
        # BOTH STORES, AND THE FIRST DRAFT READ ONLY ONE -- caught by running it against the live
        # record rather than against the fixture. `next_item` filters two sources, and on
        # 2026-09-18 the only embargoed item in the machine was a CONTINUATION: the focus-only
        # version printed "nothing embargoed" while the stamp it was written for sat in the other
        # store, held until 12:45. A reader that answers confidently about the store it happens to
        # know is worse than one that refuses, and it is the same fail-silent shape as the missing
        # guard itself.
        rows = []
        path_holds = 0
        try:
            live_items = list(seat_continuation.live())
        except Exception:
            live_items = []
        for item in list(direction_mod.unreachable_focus(_atom_ids())) + live_items:
            until = embargoed_until(item)
            if until is not None:
                rows.append((item.get("id"), until))
            for path in awaited_paths(item):
                path_holds += 1
                print(f"{item.get('id')}: not before {path} exists -- HELD")
        if not rows and not path_holds:
            # BOTH SPELLINGS ARE NAMED, because this line is where a seat whose stamp went unread
            # finds out which grammars are actually honoured. Printing only the dated one told a
            # reader that the back-referenced form was not a stamp at all, which is how it went
            # unwired for as long as it did.
            print("no live item states a draw-time embargo "
                  "(`DO NOT DRAW BEFORE <HH:MM> on <YYYY-MM-DD>`, `... <HH:MM>; "
                  "do not draw this before then`, or `DO NOT DRAW BEFORE /abs/path EXISTS`)")
            return 0
        for focus_id, until in rows:
            when = datetime.datetime.fromtimestamp(until).strftime("%Y-%m-%d %H:%M")
            state = "HELD" if time.time() < until else "expired, drawable"
            print(f"{focus_id}: not before {when} -- {state}")
        return 0
    if args.release:
        # BOTH STORES, AND THE OFFER FIRST. `retire_continuation` explains why one discharge was
        # never enough; it runs BEFORE the claim check because the commonest finished-continuation
        # shape is exactly the one the claim check refuses -- claimed at draw, swept at 100
        # minutes, finished afterwards -- and an early `return 1` there left the offer standing.
        retired = retire_continuation(args.release)
        tomb_refusal = None if retired else focus_tombstone_refusal(args.release)
        if tomb_refusal and any(i.get("id") == args.release
                                for i in direction_mod.unreachable_focus(_atom_ids())):
            print(f"did NOT tombstone the focus row {args.release}: {tomb_refusal}")
        if retired:
            # THE MESSAGE SAYS WHICH DISCHARGE HAPPENED, because the two are not the same fact and
            # `_retired_ids` objects to this repair on exactly that ground: a tombstone for a focus
            # row must not report that a continuation was retired, because no continuation ever
            # held it. Reading the flag back off the store rather than re-deriving it here keeps
            # the sentence tied to the record it describes.
            if seat_continuation.retirement_is_focus_row_tombstone(args.release):
                print(f"retired the FOCUS ROW {args.release}: it was never handed over as a "
                      f"continuation, so this is a tombstone; it will not be offered again until "
                      f"the seat re-orients and still names it")
            else:
                print(f"retired the continuation {args.release}: it will not be offered again")
        # NON-ZERO ON A REFUSAL, matching --landed directly below: the caller believes it finished
        # and the lane disagrees, which it needs to hear NOW. Printing success either way is what
        # let a turn be told "bound NOTHING: it is NOT CLAIMED" and "released" about one id.
        #
        # A RETIREMENT IS NOT A REFUSAL, though, and that is why `retired` gates the exit code: an
        # id handed over as a continuation and finished after its claim was swept holds no claim by
        # construction, and reporting that as a failure would train the next tick to ignore the one
        # message that does mean "the lane cannot see your work".
        # THE SAME RESOLUTION `--landed` USES, and it is here rather than only there because a
        # release that misses is the more expensive miss: the bind can be repeated next commit,
        # while a claim left standing under the other spelling is re-offered to a later tick as
        # unstarted work. Falls back to what was typed, so an id the store has never held still
        # reaches `release_refusal_reason` and gets its own reading.
        release_id = resolve_claim_id(args.release, path=CLAIMS_FILE) or args.release
        if not claims_mod.release(release_id, path=CLAIMS_FILE):
            print(f"released NO CLAIM for {args.release}: "
                  f"{release_refusal_reason(release_id)}")
            return 1 if not retired else 0
        print(f"released {args.release}"
              + (f" (the claim the store held for it: {release_id})"
                 if release_id != args.release else ""))
        return 0
    if args.landed:
        bound_id = resolve_claim_id(args.landed) or args.landed
        scope = record_landing(args.landed, commit=args.commit, since=args.since)
        if not scope:
            # Non-zero: the caller believes it landed something and the lane disagrees, which it
            # needs to hear NOW rather than as a false alarm in 100 minutes.
            print(f"bound NOTHING to {args.landed}: "
                  f"{refusal_reason(args.landed, commit=args.commit, since=args.since)}")
            return 1
        print("bound {} path(s) to {}: {}".format(len(scope), bound_id, ", ".join(scope[:8]))
              + (f" [the id you gave, {args.landed}, is the same claim spelt differently]"
                 if bound_id != args.landed else ""))
        try:
            _when, touched = _commit_facts(args.commit, args.since)
            if landing_event(bound_id, touched) == "prerequisite":
                print("RECORDED AS A PREREQUISITE, NOT A LANDING: this commit touches none of the "
                      "paths {} asks to be changed ({}). The claim stays alive; the item is NOT "
                      "shown landed until a commit touches its subject.".format(
                          bound_id, ", ".join(_subject_named(_item_text(bound_id))[:6])))
        except Exception:
            pass
        # AND WHETHER THE BIND ACTUALLY SETTLES ANYTHING, which success alone does not say. See
        # `landing_predates_this_window`: a commit older than this id's latest draw is bound, and
        # correctly bound, and the row stays on the seat's missed list regardless. Exit stays 0 --
        # the binding DID happen and the caller should not retry it; what is owed is a sentence,
        # not a failure.
        caveat = landing_predates_this_window(bound_id)
        if caveat:
            print(caveat)
        return 0
    if args.landed_under:
        focus_id, other_id = args.landed_under
        refusal = note_landing_under(focus_id, other_id)
        if refusal:
            # NON-ZERO, matching --landed and --release above: the caller believes the row is
            # settled and the lane disagrees, so the row is still on the seat's missed list and
            # the caller needs to hear it now rather than read it in the next orientation.
            print(f"credited NOTHING to {focus_id}: {refusal}")
            return 1
        paths = last_landing(focus_id)[1]
        print("credited {} with {}'s landing ({} path(s)): {}".format(
            focus_id, other_id, len(paths), ", ".join(paths[:8])))
        return 0
    if args.premise_spent:
        focus_id, commit, reason = args.premise_spent
        refusal = note_premise_spent(focus_id, commit, reason)
        if refusal:
            # NON-ZERO, matching --landed and --landed-under: the caller believes the window is
            # explained and the lane disagrees, so the row is still an unnamed miss on the seat's
            # list and the caller needs to hear it now rather than in the next orientation.
            print(f"recorded NOTHING for {focus_id}: {refusal}")
            return 1
        print(f"{focus_id}'s window is disposed as premise-spent by {commit}: {reason}")
        return 0
    if args.hand_off:
        focus_id, done_means = args.hand_off
        try:
            item = hand_off_focus(focus_id, done_means)
        except (KeyError, ValueError) as exc:
            print(str(exc).strip('"'))
            return 1
        print(f"handed off {item['id']} -- a tick can now take it even with a seat live")
        return 0
    if args.sweep:
        freed = sweep_stale()
        print("released {} stale claim(s): {}".format(len(freed), ", ".join(freed) or "none"))
        return 0
    item = next_item()
    print("held: {}".format(", ".join(sorted(held())) or "none"))
    print("next: {}".format(item.get("id") if item else "nothing drawable"))
    return 0


if __name__ == "__main__":
    from background._seat import refuse_if_foreign

    refuse_if_foreign("delivery_lane")
    sys.exit(main())

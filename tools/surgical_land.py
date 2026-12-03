"""Surgical landing: commit exactly-named paths with the gate run against the tree the
commit WOULD create (atom OPS4, DIRECTOR_RULING_HOOK_BYPASS_IS_A_WALL_2026-08-09).

WHY THIS EXISTS -- A MISSING TOOL, NOT A DISCIPLINE FAILURE
-----------------------------------------------------------
Landing an orphan lane's residue on 2026-08-09, the acting seat faced two sins and no legal
move: `git merge` would have swept 35 paths of OTHER lanes' staged work out of the shared
index into an unreviewed commit, and a `git commit-tree` construction bypassed the pre-commit
hook. It chose the second, disclosed it, and asked for the rule. The ruling: **bypass is a
wall, never a judgment call** -- and the class closes by MECHANISM, because a rule that leaves
no legal move evaporates (MAKE_IT_STICK: every rule that decayed here was an exhortation;
every rule that held was a mechanism).

This is that mechanism. With it, "bypass" stops being a concept anyone has to weigh: the
check always runs, even when the shared index is full of other lanes' work.

THE SECOND DEFECT IT CLOSES, IN THE SAME MOVE
---------------------------------------------
`tools/pre_commit_test_gate.py` SELECTS tests from the index (`git diff --cached`) and RUNS
them in the WORKING TREE. Those scopes are equal except in exactly one case -- a partial
commit -- which is the routine case on this shared tree, because CLAUDE.md's own recommended
discipline is to stage a precise pathspec. On 2026-08-09 that produced HEAD asserting an
epistemic wall that HEAD's own code violated: the working tree was green, the commit was not,
and the publish gate wedged for ~112 minutes
(WORKER_FINDING_THE_PRECOMMIT_GATE_VALIDATES_THE_TREE_NOT_THE_COMMIT_2026-08-09.md).

So the subject of the gate here is neither the index nor the working tree. It is a CLEAN
EXTRACT OF THE RESULTING TREE: the tree `HEAD` would become if exactly the named paths were
committed. Selection and execution finally share one scope.

HOW
---
1.  A THROWAWAY INDEX (`GIT_INDEX_FILE`), seeded `read-tree HEAD`, then `git add -A` for the
    named paths only. The caller's real index is never opened. A path may instead be given its
    bytes directly (`--content REPOPATH=SRCFILE`, or `content={path: bytes|None}` in-process),
    in which case the working tree copy is never read -- see THE CONTENT SOURCE below.
2.  `git write-tree` on it -> the resulting tree sha. This is the thing being judged.
3.  A STANDALONE extract of that tree in a tmpdir: `git archive | tar -x`, then `git init` +
    an `objects/info/alternates` line lending the real object store READ-ONLY, `.git/HEAD` set
    to the PARENT sha, `read-tree` of the parent, and `git add -A` of the named paths. The
    result is a repo where `git diff --cached` is exactly this commit and the working tree is
    exactly the resulting tree. (Technique ported, not invented: `process_run_complete.py::
    _head_checkout` proved it. `git worktree add` is deliberately NOT used -- it registers
    state in the real repo that survives a SIGKILL.)
4.  THE REPO'S OWN `tools/git-hooks/commit-msg`, run in that extract against the message this
    landing is about to commit -- THE CHEAP CHAIN FIRST, because it refuses in seconds and its
    sibling below takes minutes. Wired 2026-09-25 behind a census: until that day this tool ran
    `pre-commit` and nothing else, and because it commits with `commit-tree` git never invoked
    `commit-msg` either, so `write_time_gate` (the REUSE record `CLAUDE.md` names as enforced)
    and `next_step_gate` (the `NEXT:` trailer) had NEVER fired on the door that carried 156 of
    the last 200 trunk commits. See `run_message_gate` for what the census found and what the
    judged bytes are.
5.  THE REPO'S OWN `tools/git-hooks/pre-commit`, run in that extract with `GIT_*` scrubbed.
    Not a re-implementation and not a subset: the same test gate, level-promotion gate,
    site-lane gate, coherence gate, archive-question gate, consolidation rhythm and size
    ratchet a `git commit` would face -- against the right tree this time.
6.  On green, under `tree_lock`, a compare-and-swap: refuse if HEAD moved since step 2,
    else `commit-tree` + `update-ref HEAD <new> <parent>`, then refresh the real index for
    EXACTLY the landed paths (the same post-state `git commit -- <paths>` leaves; every other
    entry, including another lane's staged work, is byte-identical).
7.  A RECEIPT in the commit message naming the parent, the tree, the path list and the gate
    command -- checkable afterwards with `--verify`, so a commit CLAIMING a gate run can be
    falsified rather than believed.

THE CONTENT SOURCE (2026-08-19, R3 redesign,
WORKER_FINDING_THREE_CONSECUTIVE_PASSES_RECORDED_A_LANDING_THAT_IS_IN_NO_COMMIT)
--------------------------------------------------------------------------------
Step 1 read the WORKING TREE, so a file carrying two lanes could only be landed by swapping the
SHARED copy to HEAD-plus-my-hunks and restoring it under a `trap`. That procedure has two exits
that are BYTE-IDENTICAL on disk -- committed-then-restored, and died-then-restored -- so a
landing that never happened leaves a tree indistinguishable from one that did. Three
consecutive passes read that tree, believed their predecessor's record, and each wrote a new
record asserting a landing that is in no commit; the detector worked every time and was only
ever pointed backwards. That is R3 (a third false completion claim on one component means
REDESIGN, not a fourth patch), and this is the redesign.

Pass the bytes instead. There is then no swap, no trap and no restore, so the only evidence of
a landing is the commit -- which is the property the whole failure turned on. It also closes
the retry hazard: `land()` re-reads its content source on every `BaseMoved` retry, and a
mapping does not change under it the way a shared worktree does. `None` commits a deletion
without removing the file from disk. Overrides must be named in the pathspec, the parent's file
mode is preserved, and the receipt names the content-sourced paths so a later reader can tell
"disk differs on purpose" from "the landing failed". R15-proven in
`tests/tools/test_surgical_land.py` -- ignoring the mapping reds six tests, hardcoding the mode
reds one, and printing the receipt line unconditionally reds its null control.

FAIL-CLOSED, EVERYWHERE (R15: an unavailable check is a FAILED check)
---------------------------------------------------------------------
No commit is created if: EITHER hook script is missing or unreadable; the extract cannot be
built or cannot be made a real repo; tmp has less free space than the extract needs; either hook
exits non-zero; HEAD moved under us; or the resulting tree is identical to HEAD's. Every one
of those is a REFUSAL, never a silent pass -- the failure direction that matters, because the
whole point is that this tool is the legal move and a legal move that quietly skips its check
is worse than the bypass it replaces.

THE REFUSAL IN STEP 5 NEEDED A MOVE THAT TERMINATES (2026-08-13,
WORKER_FINDING_THE_LANDING_GATE_CANNOT_WIN_THE_RACE_AGAINST_HEAD)
------------------------------------------------------------------
The compare-and-swap is correct and is not weakened here. But on this box it was also
UNSATISFIABLE for expensive work: the gate ran ~9m24s while HEAD moved every 3.5-10 minutes
(publisher and daemon commits -- `chore(provenance)`, `Auto-process run complete`,
`chore(liveness)`), so three consecutive attempts were refused, NONE of them for a red test.
A rule that leaves no legal move evaporates, and the observed consequence was the finished
work sitting uncommitted in the shared tree -- the landing control MANUFACTURING the
orphaned-work class one tick at a time.

So `land()` now retries, and the retry is honest: each attempt re-reads HEAD, rebuilds the
resulting tree against the NEW parent (so the mover's commits are kept, never overwritten)
and RE-RUNS THE FULL GATE. No verdict is ever carried across a HEAD move; the wall is
untouched. Only `BaseMoved` is retried -- a GATE RED is terminal on the first attempt, because
retrying a red tree until a flaky test flips green is exactly the laundering this tool exists
to prevent. Exhausting the attempts is a REFUSAL that commits nothing, never a bypass.

R15 mutation-proven both ways in `tests/tools/test_surgical_land.py`.
Design note: `docs/design/SURGICAL_LANDING.md`.
"""
from __future__ import annotations

import argparse
import atexit
import functools
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable, Mapping
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Run as a SCRIPT (`python3 tools/surgical_land.py ...` -- the form the usage string shows and the
# only form a seat actually types), sys.path[0] is tools/, not the repo root, so `background` is
# unimportable. Every test here calls land() IN-PROCESS from pytest, whose rootdir is the repo, so
# the whole suite was green while the entry point could not reach the one module it defers to.
# That is the "guard unreachable from its only caller" shape, and it failed in the worst place:
# _write_lock is the LAST step, so the crash landed after the full gate had already run, leaving
# the legal move unavailable exactly when someone reaches for it -- which is the pressure toward
# bypass this tool exists to remove. Bypass is a wall; the wall needs the door to open.
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from background import child_diagnostics, staging_root_resurrection_watch  # noqa: E402
from background.tree_lock import (  # noqa: E402  (needs the path insert above)
    TreeLockTimeout,
    tree_lock,
)
from tools import (  # noqa: E402  (needs the path insert)
    live_hook_drift,
    pre_commit_test_gate,
    stale_copy_refusal,
)

# The gate is the repo's OWN hook, named in ONE place. Running a hand-picked subset here would
# recreate the accretion the ruling forbids: the tool must face what `git commit` faces.
#
# THAT LAST CLAUSE IS PART-WRONG AND ITS CORRECTION LIVES BESIDE IT (2026-09-25). This path is
# resolved inside the EXTRACT, so the chain this tool runs is the trunk's. `git commit` resolves
# `core.hooksPath`, which is the shared tree's WORKING COPY of this same directory, and the two
# were measurably different chains on the day this was written. The tool faces the hook the
# COMMIT WOULD DECLARE, which is the stronger of the two and the right one to gate on -- it does
# not face what `git commit` currently faces. `_say_which_hook_chain_the_other_door_runs` below
# says so out loud on every landing rather than letting the line above keep reading as a promise.
HOOK_REL = "tools/git-hooks/pre-commit"

#: The MESSAGE chain, resolved in the extract for exactly the reasons above. Named separately
#: because it is a separate chain that this tool did not run until 2026-09-25 and that git cannot
#: run for it: `commit-tree` never invokes `commit-msg`, so the two gates inside this file --
#: `write_time_gate` and `next_step_gate` -- were unreachable from the sanctioned landing door.
MSG_HOOK_REL = "tools/git-hooks/commit-msg"

#: Per-renderer budget for the re-derive pass. Generous: the class registers walk the whole
#: staging tree. A renderer that overruns is skipped and the gate reds on the unrepaired state,
#: which is the honest outcome -- never a landing taken down by its own repair.
RENDER_TIMEOUT_S = 300

# The extract is a full tree copy. Below this, refuse -- a gate that cannot be materialised has
# not run (the publish gate's own floor, same reasoning).
MIN_FREE_MB = 500

# WORKER_FINDING_THE_ONLY_LEGAL_LANDING_MOVE_LEAKS_150MB_A_KILL_2026-08-14: every checkout is
# marked with its owning PID the instant it exists, so a sweep can tell a live extract (leave it)
# from an abandoned one (a kill that skipped `finally:`, or a dir with no marker at all -- every
# extract before this fix). The marker lives INSIDE the checkout, not beside it, so `rmtree`
# removes both in one call and there is nothing to leak twice.
OWNER_MARKER = ".owner-pid"

# WHERE AN EXTRACT LIVES -- ON DISK, NOT IN RAM (2026-08-14). This MIRRORS
# `process_run_complete.HEAD_CHECKOUT_ROOT` deliberately and for the identical reason: on this box
# `tempfile.gettempdir()` is `/tmp`, a tmpfs backed by the same 15.9G of RAM the suites need, while
# `/var/tmp` is ext4 with ~886G free. The publish gate was moved off the tmpfs on 2026-08-11; this
# tool -- the only sanctioned way to LAND that gate's own repairs -- was left behind, which is the
# sibling-half shape (`feedback_audit_sibling_half_for_hardened_class`).
#
# Its cost lands on the RECOVERY path, which is why it is worth a constant rather than a habit: a
# full tmpfs refuses EVERY commit on a dirty tree, including the commit that unwedges publishing,
# with a message that correctly says DISK and correctly says nothing failed -- observed 2026-08-14
# ("REFUSED on DISK: 352MB free where the extract needs ~500MB") at exactly the moment a tick was
# hunting the wedge's red test. Same env-var shape as the gate's, so the two agree by construction
# and can be pointed elsewhere together.
EXTRACT_ROOT = Path(os.environ.get("SE_LAND_EXTRACT_ROOT", "/var/tmp"))

# Untracked DATA the suite reads (a ~291MB Elexon/NESO cache, the npm tree). `git archive` cannot
# contain them, and a checkout without them fails ~85 tests for reasons that have nothing to do
# with whether the commit is sound. Symlinked, never copied; a named list, never "everything
# gitignored" (which would sweep .venv and reintroduce working-tree coupling).
UNTRACKED_DATA_OVERLAY = ("sim/cache", "node_modules")

RECEIPT_HEADER = "[surgical-land receipt]"
_NULL_SHA = "0" * 40


class LandingRefused(Exception):
    """Raised for every refusal. Carrying one exception type keeps the fail-CLOSED contract
    provable: `land()` either returns a commit sha or raises, and never returns None."""


class BehindOrigin(LandingRefused):
    """The strand guard: the primary checkout is behind origin/main, so NOTHING was gated. A
    caller can re-ask this one of git once the checkout catches up, which it cannot do for a red.
    Typed, not matched on its text, because the publisher filed it as an unnamed non-test refusal
    (30 Nov 21:50Z), and the re-arm that answers `behind_origin` never saw the clean run again."""


class IndexNotRefreshed(LandingRefused):
    """THE COMMIT LANDED. Only the shared index was left disagreeing with it.

    This is a subclass rather than a plain `LandingRefused` because the two mean opposite things
    to a caller and the word REFUSED was being used for both. Observed 2026-09-01: a landing
    printed `REFUSED: the commit LANDED but refreshing the index for its paths failed` -- honest
    and self-contradictory in one sentence -- while its commit sat on HEAD. A daemon keying on the
    exception type concludes the work is unlanded, and either re-lands it (a duplicate commit of
    a tree that is already the parent) or reports failure for work that shipped.

    The window is not narrow. The lock is held by another lane's `git commit`, and a commit here
    is ten to fifteen minutes of gate, so this failure is available for a quarter of an hour every
    time any lane commits. `_refresh_with_retry` now outlasts the holder, and this type exists so
    that if it ever still fires, the ONE thing a caller must not do -- conclude the landing failed
    -- is impossible to do by accident.

    `sha` carries the landed commit, so a caller that catches this can record the truth.
    """

    def __init__(self, message: str, sha: str = ""):
        super().__init__(message)
        self.sha = sha


class NothingToLand(LandingRefused):
    """The named paths are already at HEAD, so there is no commit to make.

    A subclass so a caller can tell the expected steady state (a banner byte-identical to the
    committed copy) from a refusal by TYPE rather than by matching the wording. Still a
    `LandingRefused`: no commit was created, and every existing catch keeps catching it."""


class BaseMoved(LandingRefused):
    """The ONE refusal that is retryable: HEAD moved under the gate, so the verdict describes a
    tree that is no longer the one this commit would create.

    A SUBCLASS, not a flag and not a string match on the message. The retry loop must be able to
    ask "was this the race, or was it the tree?" and get an answer that cannot drift when someone
    rewords the refusal -- and every existing caller catching `LandingRefused` still catches it.
    Nothing else inherits from this: a red gate, a missing hook, a full disk and a no-op pathspec
    are all terminal, because retrying any of them is retrying until the world agrees with you."""

    def __init__(self, message: str, parent: str, observed: str, green: str = ""):
        super().__init__(message)
        self.parent = parent
        self.observed = observed
        #: The unreferenced commit of the tree the gate passed GREEN, on `parent`, or "" when the
        #: race was lost before any verdict existed. Handed to the next attempt as the other
        #: side of a combined diff -- see `land`, REGATING ONLY WHAT THE MOVE BROUGHT.
        self.green = green


#: Default attempts for a landing. NOT 1: a terminating move that must be opted into with a flag
#: is prose, not mechanism (MAKE_IT_STICK), and the finding this closes was three losses in a row
#: at the DEFAULT invocation. The cost of the extra attempts is CPU, paid only when the race is
#: actually lost; the cost of not having them was measured in orphaned work.
DEFAULT_ATTEMPTS = 3


def _git(root: Path, *args: str, env: dict | None = None,
         stdin: bytes | None = None, timeout: int = 300) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=str(root), capture_output=True,
                          input=stdin, env=env, timeout=timeout)


def _git_text(root: Path, *args: str, env: dict | None = None) -> str:
    r = _git(root, *args, env=env)
    if r.returncode != 0:
        raise LandingRefused(
            "git {} failed rc={}: {}".format(
                " ".join(args), r.returncode, r.stderr.decode("utf-8", "replace").strip()[-400:]))
    return r.stdout.decode("utf-8", "replace").strip()


def _gitless_env(env: dict | None = None) -> dict:
    """Strip every GIT_* key. Same reasoning as the pre-commit gate's own scrub (H24): a leaked
    GIT_INDEX_FILE / GIT_DIR points at the REAL worktree and has already been observed corrupting
    it. Here it would also silently make the extract's git commands operate on the real repo,
    which would defeat the entire point of extracting."""
    src = os.environ if env is None else env
    return {k: v for k, v in src.items() if not k.startswith("GIT_")}


def _free_mb(path: str) -> int | None:
    try:
        return shutil.disk_usage(path).free // (1024 * 1024)
    except OSError:
        return None


def _dir_size_mb(path: Path) -> int:
    total = 0
    for dirpath, _dirnames, filenames in os.walk(path):
        for name in filenames:
            try:
                total += (Path(dirpath) / name).stat().st_size
            except OSError:
                pass
    return total // (1024 * 1024)


def sweep_stale_extracts(base: str | None = None) -> tuple[int, int]:
    """Remove abandoned `surgical-land-*` checkout directories and return (count, mb_freed).

    Every checkout this tool creates (`_land_once`, `tempfile.mkdtemp(prefix="surgical-land-")`)
    is stamped with `OWNER_MARKER` -- its creating PID -- before anything else touches it. A
    directory whose marker is missing, unreadable, or names a PID that is no longer alive was
    abandoned: `finally:` never ran for it, because `SIGTERM`/`SIGKILL` take no Python cleanup
    path (the routine outcome when a landing outruns a caller's timeout against the ~9.5-minute
    gate). Every extract created before this fix has no marker at all, so it sweeps too -- that
    is the 24-directory, ~3.6GB backlog this was written against.

    R15, fail-dangerous direction: a directory whose marker names a LIVE pid is left standing,
    even mid-run, even if this process cannot see why it is slow -- a sweep that deletes the tree
    a concurrent lane is being gated in is strictly worse than the leak it replaces.
    `test_a_live_extract_survives_the_sweep` pins this; `test_sweep_removes_a_dead_extract` and
    `test_sweep_removes_a_markerless_legacy_extract` pin the other direction.
    """
    # BOTH ROOTS when no explicit base is given (2026-08-14). Extracts moved from the tmpfs to
    # `EXTRACT_ROOT`, but every directory leaked BEFORE that move is still sitting in
    # `gettempdir()` -- and those are the ones filling the tmpfs that made the move necessary. A
    # sweeper that only looks where new extracts land can never reclaim the backlog that caused
    # the incident, so it looks in both and de-duplicates when they are the same path.
    if base:
        bases = [Path(base)]
    else:
        bases = [EXTRACT_ROOT]
        legacy = Path(tempfile.gettempdir())
        if legacy.resolve() != EXTRACT_ROOT.resolve():
            bases.append(legacy)
    removed = 0
    freed_mb = 0
    candidates: list[Path] = []
    for base_dir in bases:
        try:
            candidates.extend(sorted(base_dir.glob("surgical-land-*")))
        except OSError:
            continue
    for path in candidates:
        if not path.is_dir():
            # `build_resulting_tree`'s index tempfile shares the "surgical-land-index-" prefix
            # but is a FILE, unlinked immediately at creation -- never a leak source.
            continue
        pid = None
        try:
            pid = int((path / OWNER_MARKER).read_text().strip())
        except (FileNotFoundError, ValueError, OSError):
            pid = None
        alive = False
        if pid is not None:
            try:
                os.kill(pid, 0)
                alive = True
            except ProcessLookupError:
                alive = False
            except OSError:
                alive = True  # exists under another user, or unclear -- conservative: leave it
        if alive:
            continue
        freed_mb += _dir_size_mb(path)
        shutil.rmtree(path, ignore_errors=True)
        if not path.exists():
            removed += 1
    return removed, freed_mb


# Extracts belonging to THIS process, so a SIGTERM/SIGINT (not SIGKILL -- no handler catches
# that) can still clean up its own checkout even though `finally:` in `_land_once` is skipped.
# `sweep_stale_extracts` above is the other half, for the signal this can't catch.
_ACTIVE_CHECKOUTS: set[Path] = set()
_SIGNAL_HANDLERS_INSTALLED = False


def _cleanup_active_checkouts() -> None:
    for path in list(_ACTIVE_CHECKOUTS):
        shutil.rmtree(path, ignore_errors=True)
        _ACTIVE_CHECKOUTS.discard(path)


atexit.register(_cleanup_active_checkouts)


def _install_signal_handlers() -> None:
    global _SIGNAL_HANDLERS_INSTALLED
    if _SIGNAL_HANDLERS_INSTALLED:
        return

    def _handler(signum: int, _frame: object) -> None:
        _cleanup_active_checkouts()
        signal.signal(signum, signal.SIG_DFL)
        os.kill(os.getpid(), signum)

    for sig in (signal.SIGTERM, signal.SIGINT):
        try:
            signal.signal(sig, _handler)
        except (ValueError, OSError):
            pass  # not the main thread, or platform doesn't support it -- atexit still covers
                  # normal exceptional exit; sweep_stale_extracts covers SIGKILL either way
    _SIGNAL_HANDLERS_INSTALLED = True


# ---------------------------------------------------------------------------------------------
# Step 1-2: the resulting tree, built without opening the caller's index.
# ---------------------------------------------------------------------------------------------

def _mode_at(root: Path, parent: str, path: str) -> str:
    """The file mode `path` has in `parent`, or the regular-file default when it is new there.

    Read from the PARENT COMMIT and never from the filesystem: a content-sourced landing exists
    precisely because the working-tree copy is somebody else's, so its permission bits are
    somebody else's too. Preserving the parent's mode is what keeps a content landing of a
    committed executable (a hook, a script) from silently de-executing it."""
    out = _git_text(root, "ls-tree", parent, "--", path)
    return out.split(" ", 1)[0] if out else "100644"


def build_resulting_tree(root: Path, paths: list[str], parent: str,
                         content: Mapping[str, bytes | None] | None = None) -> str:
    """Return the tree sha `HEAD` would have if exactly `paths` were committed from the working
    tree. The caller's index is not read, not written, and not locked.

    `content` OVERRIDES THE CONTENT SOURCE for the paths it names: each key is committed with
    exactly the given bytes (or, for a `None` value, committed as a DELETION), and its working
    tree copy is never read. Every other path in `paths` still comes from the working tree.

    This parameter is the R3 redesign of 2026-08-19
    (`WORKER_FINDING_THREE_CONSECUTIVE_PASSES_RECORDED_A_LANDING_THAT_IS_IN_NO_COMMIT`). Before
    it, a file carrying two lanes could only be landed by swapping the SHARED worktree copy to
    HEAD-plus-my-hunks and restoring it under a `trap` -- which gave the procedure two exits that
    are byte-identical on disk (committed-then-restored, and died-then-restored), so a landing
    that never happened left a tree indistinguishable from one that did. Three consecutive passes
    read that tree, believed their predecessor, and recorded a landing that is in no commit. With
    the bytes passed in, there is no swap, no trap, and no restore, so the only evidence of a
    landing is the commit itself. It also removes the retry hazard: `land()` re-reads its content
    source on each `BaseMoved` retry, and a mapping does not change under it the way a shared
    worktree does.

    Keys must be named verbatim in `paths`. A content override outside the pathspec would be a
    change the receipt does not account for, which is the property the whole tool exists to keep.
    """
    content = dict(content or {})
    stray = sorted(k for k in content if k not in set(paths))
    if stray:
        raise LandingRefused(
            "content given for path(s) not named in the pathspec: {}. A content override is "
            "still a landed change, so it must be named like every other one.".format(
                ", ".join(stray)))
    fd, idx = tempfile.mkstemp(prefix="surgical-land-index-")
    os.close(fd)
    os.unlink(idx)  # git wants to create it itself
    env = _gitless_env()
    env["GIT_INDEX_FILE"] = idx
    try:
        _git_text(root, "read-tree", parent, env=env)
        # A DELETION must land as a deletion: a tool that could only add would leave the
        # deleting half of a two-part change silently uncommitted, which is the wedge shape in
        # the other direction. `-A` is EXPLICIT, not load-bearing -- a pathspec'd `git add` has
        # covered removals since git 2.0, and dropping it changes nothing (measured; the
        # deletion test survives the edit). It is written so a later reader narrowing this to
        # `--update` or `--ignore-removal` has to notice they are changing the contract.
        from_worktree = [p for p in paths if p not in content]
        if from_worktree:
            _git_text(root, "add", "-A", "--", *from_worktree, env=env)
        for path, blob in content.items():
            if blob is None:
                _git_text(root, "update-index", "--force-remove", "--", path, env=env)
                continue
            r = _git(root, "hash-object", "-w", "--stdin", "--path", path, env=env, stdin=blob)
            if r.returncode != 0:
                raise LandingRefused("hashing the content for {} failed rc={}: {}".format(
                    path, r.returncode, r.stderr.decode("utf-8", "replace").strip()[-300:]))
            sha = r.stdout.decode("ascii").strip()
            _git_text(root, "update-index", "--add", "--cacheinfo",
                      "{},{},{}".format(_mode_at(root, parent, path), sha, path), env=env)
        return _git_text(root, "write-tree", env=env)
    finally:
        for leftover in (idx, idx + ".lock"):
            try:
                os.unlink(leftover)
            except OSError:
                pass


def rederive_in(root: Path, checkout: Path, result_tree: str) -> tuple[str, list[str]]:
    """Re-derive the tree's derived artefacts INSIDE the extract, and fold the result back in.

    Returns (tree_sha, [relpath...]) -- the tree with the re-derivations in it, and what changed.

    WHY THIS EXISTS, and it is a CLASS not an instance. A derived file whose header carries a
    COUNT of its own list is written by two lanes on the same day: each adds one row. Git merges
    the two lists cleanly -- different lines, no conflict -- and takes the header from one side,
    so the merged tree says "printed 12, list holds 13" and the consolidation gate refuses it.
    Correctly: a register disagreeing with its own list is how a member goes missing unnoticed.

    That deadlocks, and the deadlock is total. There is no `--resolve` route, because
    `build_merge_tree` rule 1 refuses a resolution for a path that did not conflict -- rightly,
    since that rule is the only thing stopping `--merge --content` becoming a smuggling door. And
    neither side can fix it alone: this seat's tree cannot name origin's member without origin's
    member FILE, which arrives with the merge, and whose own `**Advances:**` line names a test
    that arrives with it too. Measured 2026-09-05: origin sat still for 88 minutes with every lane
    behind the same refusal. Any derived count merged from two sides will do this again.

    THE BYTES ARE THE TOOL'S OWN, WHICH IS WHY THIS IS NOT RULE 1's HOLE. A resolution is caller
    input and must be fenced. This runs the renderer the repo already ships, on the merged tree,
    in the extract that is about to be gated, and commits what it produces. There is no caller
    input to smuggle: the same tree in yields the same bytes out, and if the renderer's output
    still fails the gate the landing is still refused.

    The extract is where it runs for the reason `derived_artefact_register` gives at length: a
    projection rendered from the WORKING tree is a projection of uncommitted sources, and the
    gate -- re-deriving from committed truth -- would then red on it. Here the extract IS the
    tree the commit creates, so what is rendered is what the gate re-derives.
    """
    from background import derived_artefact_register as dar

    before = {}
    for rel in dar.rendered_paths():
        f = checkout / rel
        before[rel] = f.read_bytes() if f.is_file() else None

    for module, flag in dar.renderers():
        try:
            subprocess.run([sys.executable, "-m", module, flag], cwd=str(checkout),
                           env=_gitless_env(), capture_output=True, timeout=RENDER_TIMEOUT_S)
        except (OSError, subprocess.SubprocessError):
            # A renderer that cannot run leaves its artefact as the merge left it, and the gate
            # then reds on the true state. Never take a landing down over a repair.
            continue

    changed: dict[str, bytes] = {}
    for rel in dar.rendered_paths():
        f = checkout / rel
        now = f.read_bytes() if f.is_file() else None
        if now is not None and now != before.get(rel):
            changed[rel] = now
    if not changed:
        return result_tree, []

    fd, idx = tempfile.mkstemp(prefix="surgical-land-rederive-")
    os.close(fd)
    os.unlink(idx)
    env = _gitless_env()
    env["GIT_INDEX_FILE"] = idx
    try:
        _git_text(root, "read-tree", result_tree, env=env)
        for rel, blob in sorted(changed.items()):
            r = _git(root, "hash-object", "-w", "--stdin", "--path", rel, env=env, stdin=blob)
            if r.returncode != 0:
                raise LandingRefused(
                    "re-deriving {} produced bytes git would not hash (rc={}): {}".format(
                        rel, r.returncode, r.stderr.decode("utf-8", "replace").strip()[-200:]))
            sha = r.stdout.decode("ascii").strip()
            _git_text(root, "update-index", "--add", "--cacheinfo",
                      "100644,{},{}".format(sha, rel), env=env)
        return _git_text(root, "write-tree", env=env), sorted(changed)
    finally:
        for leftover in (idx, idx + ".lock"):
            try:
                os.unlink(leftover)
            except OSError:
                pass


def _conflicted_paths(lines: list[str]) -> list[str]:
    """The conflicted PATHS from `merge-tree --write-tree --name-only` output.

    The format is: the tree sha, then one path per line, then a BLANK LINE, then git's
    informational messages ("Auto-merging x", "CONFLICT (content): Merge conflict in x").

    THE BLANK LINE IS THE WHOLE POINT, and the refusal that predates this function did not stop
    at it — it took everything after the tree sha, so a ONE-file conflict was reported as
    **"4 conflicted path(s)"** with `Auto-merging ...` listed as if it were a filename. Harmless
    while the number was only prose in a refusal; load-bearing the moment a resolution has to be
    matched against the set, because a caller resolving the one real path would be told two
    informational lines were still unresolved.
    """
    paths: list[str] = []
    for raw in lines[1:]:
        if not raw.strip():
            break
        paths.append(raw.strip())
    return paths


def _overlay_on_tree(root: Path, base_tree: str, content: Mapping[str, bytes]) -> str:
    """`base_tree` with `content`'s bytes written over the paths it names. Returns the new tree.

    The same plumbing `build_resulting_tree` uses -- a scratch index, never the caller's -- so the
    shared index is not opened here either. Split out because two callers now need it and a second
    copy of index handling is how the two would drift.
    """
    fd, idx = tempfile.mkstemp(prefix="surgical-land-index-")
    os.close(fd)
    os.unlink(idx)
    env = _gitless_env()
    env["GIT_INDEX_FILE"] = idx
    try:
        _git_text(root, "read-tree", base_tree, env=env)
        for path, blob in content.items():
            r = _git(root, "hash-object", "-w", "--stdin", "--path", path, env=env, stdin=blob)
            if r.returncode != 0:
                raise LandingRefused("hashing the resolution for {} failed rc={}: {}".format(
                    path, r.returncode, r.stderr.decode("utf-8", "replace").strip()[-300:]))
            sha = r.stdout.decode("ascii").strip()
            _git_text(root, "update-index", "--add", "--cacheinfo",
                      "{},{},{}".format(_mode_at(root, base_tree, path), sha, path), env=env)
        return _git_text(root, "write-tree", env=env)
    finally:
        for leftover in (idx, idx + ".lock"):
            try:
                os.unlink(leftover)
            except OSError:
                pass


def build_merge_tree(root: Path, parent: str, other: str,
                     resolutions: Mapping[str, bytes] | None = None) -> str:
    """Return the tree a merge of `other` into `parent` would produce. Refuses on conflict.

    WHY THIS EXISTS (2026-09-01, the Lane 0 reconciliation). `git merge` commits THE SHARED
    INDEX. On this tree that index routinely holds another lane's staged work -- 40 paths of the
    gap-ledger lane's, the morning this was written -- so a `git merge` here does the exact thing
    the wall forbids and `land()` was built to avoid: it sweeps work nobody reviewed into a
    commit. Git's own answer is to refuse the merge outright, which leaves the two histories
    diverged and every "uncommitted work" alarm on this machine reading a stale base.

    So the merge needs the same treatment a partial commit already gets: compute the tree
    WITHOUT opening the caller's index, then gate THAT tree and commit it. `--write-tree` does
    exactly that -- it reads the two commits and writes a tree to the object store, touching
    neither the index nor the working tree. Writing loose objects that no ref yet reaches is not
    a mutation of anything a reader can see; only `_commit_and_swap` moves a ref.

    THIS IS NOT THE BYPASS THE WALL NAMES. The forbidden shape is a HAND-BUILT merge whose commit
    never faces the hook. Here the merged tree goes through `materialise` + `run_gate` like every
    other resulting tree, and a red gate refuses it. The tree is built by plumbing for the same
    reason `build_resulting_tree` is: so the shared index is never opened.

    A CONFLICT IS A REFUSAL UNLESS THE CALLER RESOLVES IT BY NAME, and until 2026-09-02 there was
    no way to resolve one at all. That was a wall with a hole in it (director's words): the only
    sanctioned merge door refused on conflict, `git merge` is forbidden on a shared tree whose
    index holds other lanes' work, and hook-bypass is a wall — so a conflicting reconciliation had
    NO legal route and had to be done by hand in a worktree. Hit twice in one morning on one file,
    both times blocking every landing and the publish path behind it.

    `resolutions` closes it, under four rules that keep it a RESOLUTION and not a smuggling route:

      1. **Only a path that actually conflicted may be resolved.** This is the load-bearing one.
         Without it, `--merge --content` becomes a way to put arbitrary bytes into a merge commit
         under the cover of resolving something, and the receipt would say "merge" while the tree
         said otherwise.
      2. **Every conflicted path must be resolved, or it refuses.** A partial resolution leaves
         git's conflict markers in the committed tree — a broken file that passed a gate.
      3. **The bytes come from OUTSIDE the repo**, exactly as `--content` already requires, so the
         shared worktree is never swapped and the two-exits hazard of the 2026-08-19 finding
         cannot return.
      4. **The gate still runs on the resulting tree**, unchanged. Resolving a conflict does not
         buy an exemption from anything; it only makes the tree expressible.

    WHAT THIS DOES NOT DO: choose. The caller supplies the bytes, because which side wins is a
    judgement about two lanes' intent that belongs to a person reading both. `origin_reconcile`
    therefore still refuses on conflict and always will — an automatic reconciler must not pick.
    """
    resolutions = dict(resolutions or {})
    r = _git(root, "merge-tree", "--write-tree", "--name-only", parent, other)
    out = r.stdout.decode("utf-8", "replace").strip().splitlines()
    if r.returncode == 1:
        conflicted = _conflicted_paths(out)
        if not resolutions:
            raise LandingRefused(
                "MERGE CONFLICT between {} and {} -- {} conflicted path(s), nothing was committed:\n"
                "  {}\nA conflict is two lanes disagreeing about one file; resolve it by reading "
                "both sides, not by re-running this. To land a resolution, pass the chosen bytes "
                "with --resolve <path>=<file-outside-the-repo> for EVERY path above.".format(
                    parent[:9], other[:9], len(conflicted),
                    "\n  ".join(conflicted) if conflicted else "(git named none)"))
        stray = sorted(k for k in resolutions if k not in set(conflicted))
        if stray:
            raise LandingRefused(
                "resolution given for path(s) that did NOT conflict: {}. A resolution may only "
                "settle a real disagreement -- allowing one anywhere else would make --resolve a "
                "way to put arbitrary bytes into a merge commit whose receipt says 'merge'.".format(
                    ", ".join(stray)))
        missing = sorted(set(conflicted) - set(resolutions))
        if missing:
            raise LandingRefused(
                "{} conflicted path(s) left unresolved: {}. A partial resolution commits git's "
                "conflict markers into the tree -- a broken file that passed a gate.".format(
                    len(missing), ", ".join(missing)))
        if not out or not out[0].strip():
            raise LandingRefused(
                "`merge-tree` reported a conflict but wrote no tree to resolve against.")
        return _overlay_on_tree(root, out[0].strip(), resolutions)
    if resolutions:
        raise LandingRefused(
            "resolutions given but the merge of {} into {} has NO conflict. A resolution with "
            "nothing to resolve is a content change wearing a merge's receipt.".format(
                other[:9], parent[:9]))
    if r.returncode != 0 or not out:
        raise LandingRefused(
            "`git merge-tree --write-tree {} {}` failed rc={}: {}".format(
                parent[:9], other[:9], r.returncode,
                r.stderr.decode("utf-8", "replace").strip()[-400:]))
    return out[0].strip()


def changed_paths(root: Path, parent_tree: str, result_tree: str) -> list[str]:
    """The files this commit actually changes -- expanded from the pathspec by git, not by us,
    so a directory argument is accounted for file by file in the receipt."""
    out = _git_text(root, "diff", "--name-only", parent_tree, result_tree)
    return [ln for ln in out.splitlines() if ln.strip()]


# ---------------------------------------------------------------------------------------------
# Step 3: the clean extract.
# ---------------------------------------------------------------------------------------------

def _object_store(root: Path) -> Path:
    """The repo's real object directory, ASKED FOR rather than assumed to be `root/.git/objects`.

    WHY THIS IS A FUNCTION AND NOT A PATH JOIN (2026-08-31). It was the join, and it made this
    whole door unusable from a `git worktree`: a linked worktree's `.git` is a FILE containing
    `gitdir: <path>`, not a directory, so `root/.git/objects` does not exist and the alternates
    line written from it sent git looking for the parent commit in a directory that was never
    there:

        error: unable to normalize alternate object path: <worktree>/.git/objects
        fatal: failed to unpack tree object <sha>

    It refused rather than mis-committing, which is the right failure -- but it made two of this
    project's own rules mutually exclusive. Hook-bypass is a wall and this is the only legal door;
    the shared working tree is a known collision surface and `git worktree` is the standard remedy.
    Any writer that isolated itself therefore had no way to commit at all, which is why the
    delivery seat could not be given its own tree.

    `git rev-parse --git-common-dir` answers for BOTH layouts, and the COMMON dir is the right one
    rather than `--git-dir`: a worktree's own gitdir (`.git/worktrees/<name>`) holds its HEAD and
    index and NOT the objects, which live once in the shared store. Lending the per-worktree dir
    would produce the same missing-objects failure one directory down.

    It returns `.git` (relative) in a normal repo and an absolute path from a worktree.
    `Path(root, common)` is correct for both -- an absolute right-hand side wins, a relative one
    joins -- so the normal path is byte-identical to what it was before.
    """
    common = _git_text(root, "rev-parse", "--git-common-dir", env=_gitless_env())
    return (Path(root, common) / "objects").resolve()


def _make_standalone_repo(root: Path, checkout: Path, parent: str) -> None:
    """Turn an extracted tree into a real standalone repo whose HEAD is the PARENT commit.

    A checkout with no history is not a checkout (R10 closure already paid for once in the
    publish gate): tests that ask git a question -- blame, rev-parse, is-this-tree-clean -- die
    with `fatal: not a git repository` rather than saying anything about the code. HEAD is the
    parent and the index is read from it, so `git diff --cached` in step 4 reads as THIS COMMIT."""
    env = _gitless_env()
    _git_text(checkout, "init", "-q", env=env)
    alternates = checkout / ".git" / "objects" / "info" / "alternates"
    alternates.parent.mkdir(parents=True, exist_ok=True)
    alternates.write_text(str(_object_store(root)) + "\n")
    (checkout / ".git" / "HEAD").write_text(parent + "\n")
    _git_text(checkout, "read-tree", parent, env=env)


def _machine_data_dir(root: Path) -> Path:
    """The MAIN worktree, where the machine's untracked data actually lives. Never `root` itself
    when `root` is a linked worktree.

    THE SAME DEFECT AS `process_run_complete._machine_data_dir`, FIXED IN BOTH PLACES IN ONE GO
    (2026-09-02). This module keeps its own copy of `UNTRACKED_DATA_OVERLAY` and its own overlay,
    so it had its own copy of the bug: landing from a worktree symlinked THAT worktree's
    `sim/cache` into the gate's checkout. Measured on this box -- the shared tree holds twelve
    Elexon/NESO cache files and a worktree held one, which is 25 tests failing on an absent
    `elexon_demand_full.json` inside a gate that would report them as the landing's fault.

    One rule with two implementations and a fix applied to only one of them is this project's
    most expensive recurring shape; the second leg is landed here rather than filed.

    Falls back to `root` whenever git cannot answer, which is exactly the previous behaviour, so
    a non-worktree caller is unchanged by construction.
    """
    try:
        proc = subprocess.run(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
                              cwd=str(root), capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return root
    common = (proc.stdout or "").strip()
    if proc.returncode != 0 or not common:
        return root
    main_worktree = Path(common).parent
    return main_worktree if main_worktree.is_dir() else root


def _overlay_untracked_data(root: Path, checkout: Path) -> None:
    """Symlink the machine's untracked DATA in. Never raises: a missing overlay makes tests fail
    loudly inside the gate, which is a better failure than the gate refusing to run at all.

    The source is the MACHINE's data, not `root`'s -- see `_machine_data_dir`."""
    source = _machine_data_dir(root)
    for rel in UNTRACKED_DATA_OVERLAY:
        src, dst = source / rel, checkout / rel
        if not src.exists() or dst.exists():
            continue
        try:
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.symlink_to(src.resolve(), target_is_directory=src.is_dir())
        except OSError:
            pass


def materialise(root: Path, checkout: Path, result_tree: str, parent: str,
                paths: list[str], swept: tuple[int, int] = (0, 0)) -> None:
    """Extract `result_tree` into `checkout` and stage exactly `paths` against `parent`.

    `swept` is (count, mb_freed) from this call's own `sweep_stale_extracts()`, run by the
    caller just before this. It is folded into the disk-refusal message so a refusal names what
    it found, not just the symptom (WORKER_FINDING_THE_ONLY_LEGAL_LANDING_MOVE_LEAKS_150MB_A_
    KILL_2026-08-14, point 4 -- the refusal that sent that finding looking at the wrong thing
    first)."""
    free = _free_mb(str(checkout))
    if free is not None and free < MIN_FREE_MB:
        swept_count, swept_mb = swept
        raise LandingRefused(
            "REFUSED on DISK, not on code: {}MB free where the extract needs ~{}MB, so the gate "
            "could not be materialised. Nothing here says a test failed. Swept {} stale "
            "surgical-land extract(s) first, reclaiming {}MB -- still short. Reclaim more space "
            "and re-run.".format(free, MIN_FREE_MB, swept_count, swept_mb))
    archive = _git(root, "archive", result_tree)
    if archive.returncode != 0:
        raise LandingRefused("`git archive {}` failed rc={}: {}".format(
            result_tree[:9], archive.returncode,
            archive.stderr.decode("utf-8", "replace").strip()[-400:]))
    untar = subprocess.run(["tar", "-x", "-C", str(checkout)], input=archive.stdout,
                           capture_output=True, timeout=600)
    if untar.returncode != 0:
        raise LandingRefused("extracting the resulting tree failed rc={}: {}".format(
            untar.returncode, untar.stderr.decode("utf-8", "replace").strip()[-400:]))
    _make_standalone_repo(root, checkout, parent)
    # ORDER IS LOAD-BEARING: stage FIRST, overlay SECOND. The extract's working tree is the
    # resulting tree and its index is the parent, so the staged set comes out equal to this
    # commit either way -- but symlinking a 291MB cache and node_modules in BEFORE the `add`
    # would stage the whole overlay and hand every staging-aware gate a fabricated scope. (The
    # `-- *paths` pathspec is belt-and-braces on the same property; it is the ORDER that a
    # mutation can actually break, so that is what `test_the_untracked_overlay_is_symlinked_
    # AFTER_staging` pins.)
    _git_text(checkout, "add", "-A", "--", *paths, env=_gitless_env())
    _overlay_untracked_data(root, checkout)


# ---------------------------------------------------------------------------------------------
# Step 4: the gate, against the extract.
# ---------------------------------------------------------------------------------------------

#: How long the gate may run before the hook chain is KILLED. Named rather than inline since
#: 2026-09-08, because the PUBLISH commit now comes through this door and a control has to be
#: able to compare this deadline against the one the liveness/banner commit runs under. An
#: asymmetry in that pair is the mechanism that lets a site keep saying "I am alive" while its
#: figures cannot publish at all -- eighteen hours of it on 2026-08-13, found by eye.
GATE_TIMEOUT_SECONDS = 3600


def run_gate(checkout: Path, hook_rel: str = HOOK_REL,
             gated_tree: str | None = None,
             merge_parent: str | None = None,
             prior_green: str | None = None,
             label: str = "") -> tuple[int, str, str]:
    """Run the repo's own pre-commit hook inside the extract. Returns (rc, stdout, stderr).

    ONE LANDING GATE RUNS AT A TIME: the hook runs inside `pre_commit_test_gate.LandingGateLock`
    and `GATE_TIMEOUT_SECONDS` starts only once it is held, so a gate queued behind another is
    not killed for the other's hour. `label` (the landing's first message line) is what a
    waiter prints about this holder.

    `gated_tree` IS THE TREE THIS TOOL HAS ALREADY JUDGED with `stale_copy_refusal.violations`,
    handed to the hook so its own `--staged` leg does not ask the same question a second time
    WITHOUT this landing's `--drops`. Passing the sha rather than a boolean is what keeps that from
    being a bypass: the hook re-derives the tree from the index it is about to commit and ignores a
    token naming anything else. Omitting it is safe and merely costs the duplicate ask -- but a
    landing that legitimately declared `--drops` would then be refused at the only legal door.

    `prior_green` is the commit of the tree an EARLIER attempt of this same landing gated green
    on a base that has since moved. It travels through the same variable as `merge_parent` and
    is read the same way -- the attempt's tree is the merge of that green tree with the new
    base, so selection keys on what differs from BOTH. It is never a parent of the commit; see
    `land`, REGATING ONLY WHAT THE MOVE BROUGHT. A real merge keeps its own token and full say.

    `merge_parent` is handed over for the same kind of reason: the extract has no `MERGE_HEAD`, so
    without it `pre_commit_test_gate` cannot tell a merge from a commit that authored everything
    the other side brought, and selects tests for all of it. With it, selection keys on the
    merge's combined diff (`pre_commit_test_gate.selection_paths`); the gate re-derives the
    parent and ignores a token that is not a commit outside HEAD's history.

    THE TWO STREAMS ARE KEPT APART, and that is load-bearing rather than tidy (2026-08-24,
    WORKER_FINDING_THE_GATES_REFUSAL_QUOTES_SIX_GREEN_LINES_WHEN_A_NON_PYTEST_GATE_REDS). This
    returned `stdout + stderr` for a year. The hook is a `cmd || exit 1` chain of twelve gates,
    so it stops at the first failure and whichever gate reds writes the END of stdout -- which
    makes the tail of STDOUT the one read that names the refusing gate without needing to know
    twelve vocabularies. Concatenating stderr onto it destroyed exactly that property: the tail
    of the joined stream is import-time SyntaxWarnings, every time, and the refusal that
    reached a reader was six green ticks under the word REFUSED.

    FAIL-CLOSED: a hook that is missing, unreadable or un-runnable raises rather than returning
    0. This is the branch that decides whether the tool is a gate or a rubber stamp.

    THE CHAIN IS HEAD'S, NOT THE CHANGE'S (GAP-2 of
    `docs/market_research/gates_judged_from_the_base_2026-11-20.md`, closed 27 Nov). The hook run
    is the BASE's blob of `hook_rel` (`_base_hook`), so a change that deletes a line of the chain
    -- the base-judged enforce line above all -- is still judged by that line on its own landing.
    The resulting tree must ALSO carry the hook (the `git commit` door runs the working copy), so
    a change deleting it is refused either way. A non-repo `checkout` (unit tests driving a bare
    `hook.sh`) has no base and runs the file on disk."""
    hook = checkout / hook_rel
    if not hook.is_file():
        raise LandingRefused(
            "the gate is UNAVAILABLE: {} does not exist in the resulting tree. An unavailable "
            "check is a FAILED check (R15) -- refusing rather than landing ungated.".format(
                hook_rel))
    with _base_hook(checkout, hook_rel) as argv_hook:
        return _run_gate_hook(checkout, argv_hook, gated_tree, merge_parent, prior_green, label)


@contextmanager
def _base_hook(checkout: Path, hook_rel: str):
    """Yield the path `sh` should run: HEAD's blob of `hook_rel`, written to a temp file OUTSIDE
    the checkout (inside it, it would be an untracked file every tree-reading gate could see), or
    `hook_rel` itself when `checkout` is not a repo or HEAD is unborn (a root commit has no base
    to read the chain from). It is a FILE and not `sh`'s stdin because the gates inherit stdin.

    REFUSES when HEAD exists and has no such blob: the base carries no chain, so there is nothing
    to judge this change by, and running the change's own copy instead is exactly the hole."""
    if not (checkout / ".git").exists():
        yield hook_rel
        return
    env = _gitless_env()
    head = _git(checkout, "rev-parse", "--verify", "-q", "HEAD^{commit}", env=env)
    if head.returncode != 0:
        yield hook_rel
        return
    blob = _git(checkout, "show", "HEAD:" + hook_rel, env=env)
    if blob.returncode != 0:
        raise LandingRefused(
            "the gate is UNAVAILABLE: the base {} has no {} to judge this change by ({}). The "
            "chain is read from HEAD, never from the change (GAP-2) -- refusing rather than "
            "running the change's own copy.".format(
                head.stdout.decode().strip()[:9], hook_rel,
                blob.stderr.decode("utf-8", "replace").strip()[-200:]))
    fd, tmp = tempfile.mkstemp(prefix="surgical_land_base_", suffix="_" + Path(hook_rel).name)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(blob.stdout)
        yield tmp
    finally:
        try:
            os.unlink(tmp)
        except OSError:
            pass


def _run_gate_hook(checkout: Path, hook_argv: str, gated_tree: str | None,
                   merge_parent: str | None, prior_green: str | None,
                   label: str) -> tuple[int, str, str]:
    env = _gitless_env()
    if gated_tree:
        env[stale_copy_refusal.ALREADY_GATED_ENV] = gated_tree
    if merge_parent:
        env[pre_commit_test_gate.MERGE_PARENT_ENV] = merge_parent
    elif prior_green:
        env[pre_commit_test_gate.MERGE_PARENT_ENV] = prior_green
    try:
        with pre_commit_test_gate.LandingGateLock(label or str(checkout)) as held:
            env[pre_commit_test_gate.LANDING_GATE_HELD_ENV] = held.held_env_value()
            r = _run_killing_the_tree(["sh", hook_argv], checkout, env, GATE_TIMEOUT_SECONDS)
    except (OSError, subprocess.SubprocessError) as exc:
        raise LandingRefused(
            "the gate could not be EXECUTED ({}) -- refusing rather than landing ungated.{}".format(
                exc, _what_the_gate_was_doing(exc))) from exc
    return r.returncode, (r.stdout or ""), (r.stderr or "")


#: Lines of the killed hook's stdout quoted in the refusal. Not a domain constant: it bounds a message.
KILLED_GATE_TAIL_LINES = 12


def _run_killing_the_tree(argv: list[str], checkout: Path, env: dict,
                          timeout: float) -> subprocess.CompletedProcess:
    """`subprocess.run(..., timeout=)` with two differences, both from the 16 Nov D5 landing
    (`docs/staging/SEAT_FINDING_THE_COMMIT_GATE_HOUR_IS_ONE_SERIAL_PYTEST_AND_ITS_KILL_LEFT_NO_RECORD_2026-11-17.md`).

    `run` kills only `sh`; the gate's python and its pytest are grandchildren and live on, holding
    their box reservation, until a write to the dead pipe happens to kill them. Here the hook gets
    its own session and the WHOLE group is killed. And `run` raises with the captured bytes on the
    exception, which the caller then dropped -- so the hour that timed out left no record of which
    gate it was in. The partial output rides on the raised `TimeoutExpired` for the refusal."""
    p = subprocess.Popen(argv, cwd=str(checkout), env=env, stdout=subprocess.PIPE,
                         stderr=subprocess.PIPE, text=True, start_new_session=True)
    try:
        out, err = p.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass
        out, err = p.communicate()
        raise subprocess.TimeoutExpired(argv, timeout, output=out, stderr=err) from None
    return subprocess.CompletedProcess(argv, p.returncode, out, err)


def _what_the_gate_was_doing(exc: BaseException) -> str:
    """The tail of a killed hook's stdout, so a timeout names the gate that spent the deadline.
    Empty when there is nothing to quote -- the refusal is the same refusal either way."""
    out = getattr(exc, "output", None) or ""
    if isinstance(out, bytes):
        out = out.decode("utf-8", "replace")
    lines = [ln for ln in out.splitlines() if ln.strip()][-KILLED_GATE_TAIL_LINES:]
    if not lines:
        return ""
    return "\nThe hook's last output before it was killed:\n" + "\n".join(lines)


#: The message chain is a handful of regex passes over one file. Generous against an import-heavy
#: `maturity_map_store` load on a cold cache, and still two orders of magnitude under
#: `GATE_TIMEOUT_SECONDS` -- which is the point: this chain runs FIRST because it is the cheap one.
MESSAGE_GATE_TIMEOUT_SECONDS = 300


def run_message_gate(checkout: Path, message: str, msg_hook_rel: str = MSG_HOOK_REL,
                     merge_parent: str | None = None) -> tuple[int, str, str]:
    """Run the repo's own `commit-msg` hook inside the extract. Returns (rc, stdout, stderr).

    WHY THIS EXISTS, WITH THE NUMBER IT WAS WIRED BEHIND. `commit-tree` does not invoke hooks, so
    from this door's first day until 2026-09-25 the `commit-msg` chain ran nowhere: `git commit`
    ran it, and `git commit` was not how anything landed. Censused over the last 200 first-parent
    commits of `origin/main` that day (`docs/staging/records/
    PREREG_HOW_MANY_LIVE_LANDINGS_THE_TWO_COMMIT_MSG_GATES_WOULD_REFUSE_2026-09-25.md`):
    156 came through this door, 5 added a capability module the REUSE gate asks about, and the
    whole chain would have refused **2 of the 200 (1.0%)** -- one for a malformed `CLASS:` field,
    one for a missing `NEXT:` trailer. That is the blast radius, and it is why this is wired in
    rather than filed again.

    THE CHEAP CHAIN RUNS FIRST, and the ordering is the load-bearing part rather than a tidiness
    preference. `pre-commit` is ~9 minutes on this box and HEAD moves every 3.5-10 minutes, so a
    refusal discovered AFTER it costs a full cycle and can lose the compare-and-swap race on the
    re-run. A missing REUSE record is knowable in under a second.

    WHAT IS JUDGED IS THE AUTHOR'S MESSAGE, NOT THE COMMITTED BYTES, and that gap is real and is
    bounded by a control rather than by an assurance. The receipt is appended AFTER the gate (it
    quotes the gate's own rc), so the committed message is `message + receipt`. Both gates in the
    chain read only structured records -- a `REUSE:` block and a `NEXT:` line -- and the receipt
    contains neither, so the verdict is the same either way. `tests/tools/test_surgical_land.py::
    test_the_receipt_appended_after_the_message_gate_cannot_change_either_verdict` is what holds
    that equivalence: if the receipt format ever grows a line that either gate would parse, that
    control reds instead of a landing silently being graded on bytes it does not carry.

    A MERGE IS DECLARED AS A MERGE. `write_time_gate.staged_additions` subtracts the paths another
    parent already carried, and it is keyed to `MERGE_HEAD` -- which the extract has not got,
    because the extract was built by `archive`+`init`, not by `git merge`. Without this the gate
    would ask a merge landing to re-justify every module the other side authored and recorded,
    which is the exact wedge its own docstring records (a diverged shared checkout that can only
    advance by merging, refused at the only legal door). The file is removed again before
    `run_gate` runs, so the EXPENSIVE chain faces byte-for-byte what it faced before this was
    wired: `pre-commit` does not run on a real merge at all, and nothing here changes that.

    ANY MESSAGE EDIT THE CHAIN MAKES IS DISCARDED, deliberately. The chain's last line is
    `hook_gate_mark --stamp`, which promotes `pre-commit`'s record to a trailer -- a discriminator
    for commits that have no receipt. This door writes a receipt, `promote_worktree_landing`
    accepts either, and adopting both would leave two independent claims about one gate run where
    one is checkable (`--verify` re-derives the receipt's three shas from the object store). So the
    commit is made from the message the caller gave.

    FAIL-CLOSED, exactly as `run_gate`: a missing or un-runnable chain raises rather than
    returning 0. An unavailable check is a failed check.

    THE CHAIN IS HEAD'S, NOT THE CHANGE'S, as in `run_gate` (GAP-2 of
    `docs/market_research/gates_judged_from_the_base_2026-11-20.md`, message chain closed 27 Nov):
    `sh` runs the base's blob via `_base_hook`, so a change deleting its own REUSE or NEXT line is
    asked by that line. A base with HEAD but no blob refuses. The resulting tree must still carry
    the file (check below). A checkout whose `.git` is not a repo with a HEAD runs the file on disk.
    The gate MODULES the hook calls are still read from the extract; the pre-commit chain's
    base-judged enforce leg is what holds those."""
    hook = checkout / msg_hook_rel
    if not hook.is_file():
        raise LandingRefused(
            "the MESSAGE gate is UNAVAILABLE: {} does not exist in the resulting tree. An "
            "unavailable check is a FAILED check (R15) -- refusing rather than landing with the "
            "REUSE and NEXT records unasked.".format(msg_hook_rel))
    git_dir = checkout / ".git"
    if not git_dir.is_dir():
        raise LandingRefused(
            "the MESSAGE gate cannot be run: {} has no .git directory, so there is nowhere to put "
            "the message file the hook is handed -- refusing rather than skipping it.".format(
                checkout))
    merge_head = git_dir / "MERGE_HEAD"
    msg_file = git_dir / "COMMIT_EDITMSG"
    msg_file.write_text(message, encoding="utf-8")
    if merge_parent:
        merge_head.write_text(merge_parent + "\n", encoding="utf-8")
    env = _gitless_env()
    try:
        with _base_hook(checkout, msg_hook_rel) as argv_hook:
            r = subprocess.run(["sh", argv_hook, ".git/COMMIT_EDITMSG"], cwd=str(checkout),
                               env=env, capture_output=True, text=True,
                               timeout=MESSAGE_GATE_TIMEOUT_SECONDS)
    except (OSError, subprocess.SubprocessError) as exc:
        raise LandingRefused(
            "the MESSAGE gate could not be EXECUTED ({}) -- refusing rather than landing with the "
            "REUSE and NEXT records unasked.".format(exc)) from exc
    finally:
        # UNCONDITIONALLY, including on the refusal paths above: `pre-commit` must face the same
        # extract it faced before this chain was wired.
        merge_head.unlink(missing_ok=True)
    return r.returncode, (r.stdout or ""), (r.stderr or "")


_PYTEST_SUMMARY = child_diagnostics.PYTEST_SUMMARY


#: What each pytest-running step prints immediately before it hands over to pytest. Neither
#: present means the chain ran no pytest at all -- the common case for a merge whose combined diff
#: is empty -- and the receipt says so rather than 'not parsed', which reads as a parser fault.
_PYTEST_LAUNCH = re.compile(r"^\[test-gate\] \d+ test file\(s\):|^\[site-lane\] running ",
                            re.MULTILINE)


def _test_summary(output: str) -> str:
    """Best-effort one-line count from the gate's own pytest output, for the receipt. Purely
    descriptive -- nothing branches on it, so a parse miss degrades to 'not parsed', never to a
    wrong pass/fail claim (the receipt's falsifiable fields are the shas and the path list)."""
    hits = _PYTEST_SUMMARY.findall(output)
    if hits:
        return hits[-1].strip()
    return "not parsed" if _PYTEST_LAUNCH.search(output) else "no tests selected"


# THE SELECTOR MOVED (2026-08-24), and the move IS the class fix (R10). This refusal header
# and the publisher's refusal header in `background_worker` had the SAME defect for the SAME
# reason -- an excerpt chosen by POSITION out of a stream whose tail is written by whatever the
# runtime did last -- and only this one was repaired. Fixing the sibling by copying this
# function would have left two vocabularies to keep in step, so the predicate and the budgeting
# now live once, in `background.child_diagnostics`, and both refusal headers call it. The names
# below stay as this module's own handles on that shared implementation.
_VERDICT_TRUNCATED = child_diagnostics.VERDICT_TRUNCATED
_NO_OUTPUT = child_diagnostics.NO_OUTPUT
_is_verdict_line = child_diagnostics.is_verdict_line

#: The markers that make a stream the one carrying a REFUSAL, as opposed to a stream that
#: happens to be non-empty. A gate prints a ✓ per check it clears, so "stdout is non-empty"
#: says only that some check passed -- and sizing the stderr budget off that starves the
#: diagnostic in proportion to how much of the gate WORKED.
_VERDICT_MARKERS = ("❌", "✗", "FAILED", "REFUSED", "BREACH", "Traceback", "ERROR")


def _carries_a_verdict(text: str) -> bool:
    """Does this stream name a failure, or has it only reported successes?

    Deliberately a fixed marker list rather than "anything that is not a ✓": a gate is free
    to print prose, and prose that happens to lack a tick is not a verdict. Adding a new
    refusal shape to a gate means adding its marker here, and
    `test_a_new_refusal_shape_that_is_not_in_the_marker_list_is_caught_by_the_fallback`
    pins the safe direction -- an unrecognised refusal falls back to giving stderr the FULL
    budget, never to hiding it.
    """
    return any(marker in text for marker in _VERDICT_MARKERS)


def _verdict_excerpt(stdout: str, stderr: str = "", limit: int = 4000) -> str:
    """Why a red gate refused, from BOTH of its streams, labelled.

    Each stream is excerpted on its own: the tail (which, for a `cmd || exit 1` chain, is
    written by whichever gate went red) plus any earlier verdict lines that tail would lose
    (the individual FAILED nodes of a pytest run that printed 200 lines after them). The
    reasoning, and both incidents that produced it, are documented once on
    `child_diagnostics.verdict_excerpt`.

    STDERR IS SHOWN, NOT DROPPED, and gets the smaller share. It is where a gate that died on
    a traceback says so, and a refusal that hid that would be the mirror of the defect this
    replaced -- but it is also where the library warnings live, so it must never be able to
    crowd out stdout's verdict. Hence the split budget rather than a preference.

    Character-budgeted rather than line-budgeted because a refusal MESSAGE has a size; the
    publisher's log header wants lines. That is the whole difference between the two callers,
    and it is a parameter rather than a fork of the code."""
    reserve = max(400, limit // 5)
    out_text, _ = child_diagnostics.verdict_excerpt(
        stdout, max_chars=limit - reserve, empty_marker=child_diagnostics.NO_OUTPUT)
    parts = ["  gate stdout (the verdict, and the tail the refusing gate wrote):", out_text]
    # STDERR NEVER OUTWEIGHS THE STREAM THAT CARRIES THE VERDICT. A fixed reserve is wrong at
    # both ends: a gate that refuses in three lines would be buried under 400 characters of
    # SyntaxWarning -- visually the same defect as the one this replaced -- while a gate that
    # dies on a traceback and says nothing on stdout needs the whole budget over here. So the
    # cap is the size of the stdout section, except when that section carries no verdict.
    #
    # "NO STDOUT SECTION" WAS THE WRONG TEST, and it cost a refusal that named nothing
    # (2026-08-26, landing 416 archived findings). The gate had printed exactly one line
    # before dying -- `[test-gate] ✓ finding-class consolidation holds`, a check that
    # PASSED -- so `said_nothing` was False, the stderr budget collapsed to the 45
    # characters of that tick, and the ❌ block naming the real refusal was truncated to a
    # fragment of its own elision notice. A passing tick is not a verdict. Sizing the
    # diagnostic off stdout's LENGTH rather than its CONTENT means the more checks a gate
    # clears before failing, the less of the failure a reader is shown -- the control
    # degrading exactly as the thing it watches gets closer to working, which is the same
    # class as `child_diagnostics._elide_long` earlier the same day.
    said_nothing = (out_text.strip() in ("", child_diagnostics.NO_OUTPUT)
                    or not _carries_a_verdict(out_text))
    err_budget = limit if said_nothing else min(reserve, len(out_text))
    err_text, _ = child_diagnostics.verdict_excerpt(stderr, max_chars=err_budget,
                                                    empty_marker="")
    if err_text.strip():
        parts += ["  gate stderr (usually library noise -- read it when stdout names nothing):",
                  err_text]
    return "\n".join(parts)


# ---------------------------------------------------------------------------------------------
# Step 5-6: the compare-and-swap landing, and the receipt.
# ---------------------------------------------------------------------------------------------

def build_receipt(parent: str, result_tree: str, files: list[str], gate_rc: int,
                  tests: str, hook_rel: str = HOOK_REL,
                  content_sourced: list[str] | None = None,
                  merge_parent: str | None = None,
                  resolved: list[str] | None = None,
                  rederived: list[str] | None = None,
                  msg_hook_rel: str | None = None, msg_gate_rc: int | None = None,
                  prior_green: str | None = None) -> str:
    lines = [
        RECEIPT_HEADER,
        "tool: tools/surgical_land.py",
        "parent: {}".format(parent),
    ]
    if merge_parent:
        # `verify` re-derives `parent` as `<commit>^`, which is the FIRST parent, so it keeps
        # working on a merge unchanged. This line is what tells a reader the second one exists --
        # a receipt naming one parent on a two-parent commit would understate the scope.
        lines.append("merge-parent: {}".format(merge_parent))
    lines += [
        "tree: {}".format(result_tree),
        "gate: sh {} (run in a clean extract of tree {})".format(hook_rel, result_tree[:9]),
        "gate-rc: {}".format(gate_rc),
        "tests: {}".format(tests),
    ]
    if msg_hook_rel is not None:
        # THE RECEIPT MUST NOT UNDERSTATE WHAT GATED THE COMMIT. Two chains run from 2026-09-25 and
        # a receipt naming one of them would let the next census of trunk commits reach the same
        # wrong answer this wiring was filed over -- that `commit-msg` never ran here. Descriptive,
        # like `gate:`: `parse_receipt` keys nothing on it, so a landing cannot be refused by it.
        lines.append("message-gate: sh {} (rc {})".format(msg_hook_rel, msg_gate_rc))
    if prior_green:
        # THE NARROWED RE-GATE SAYS SO. `tests:` above describes only this attempt's selection,
        # which keys on what differs from both this base and the tree an earlier attempt gated
        # green -- this is that tree's commit, so a reader can re-run the full selection on it.
        lines.append("prior-green: {} (tests selected on the combined diff with it)".format(
            prior_green))
    if content_sourced:
        # Named because these are exactly the paths whose committed bytes are NOT the working
        # tree's, so a later reader diffing the tree against disk must not read the difference
        # as a failed landing. Emitted ABOVE the `paths:` block so it cannot be mistaken for a
        # path entry by `parse_receipt` (which keys the path set on the "- " prefix).
        lines.append("content-sourced: {}".format(", ".join(sorted(content_sourced))))
    if resolved:
        # A RESOLVED MERGE SAYS SO, BY NAME. These paths conflicted and a person chose the bytes,
        # so the tree at them is neither side's -- and a reader diffing this merge against either
        # parent will find a difference that is neither a mistake nor a third lane. Recording it
        # here is what makes "somebody decided" part of the record rather than folklore, and it is
        # the difference between a resolution and a smuggled change.
        lines.append("conflicts-resolved: {}".format(", ".join(sorted(resolved))))
    if rederived:
        # Named on the receipt because these paths are in the commit and NOBODY ASKED FOR
        # THEM. A landing that quietly carries files the caller did not name is the shape
        # this whole tool exists to prevent; the difference here is that the bytes are the
        # repo's own renderer output, and saying so is what keeps that difference visible.
        lines.append("re-derived: {}".format(", ".join(sorted(rederived))))
    lines.append("paths: {}".format(len(files)))
    lines += ["  - {}".format(p) for p in files]
    return "\n".join(lines)


def merge_dispositions(root: Path, files: list[str]) -> tuple[list[str], list[str]]:
    """Split a merge's changed paths by what the SHARED working tree is already doing with them.

    Returns (index_refreshable, worktree_writable).

    A pathspec landing changes only paths its caller named, so its post-state is simple. A merge
    changes whatever the other history changed -- here, 97 paths across three lanes' live work --
    and the shared tree has an opinion about some of them. Three cases, and the difference
    between them is whose bytes get destroyed:

    STAGED BY ANOTHER LANE (index differs from HEAD): refresh neither index nor working tree.
      Their staged bytes are a decision they have not committed yet; overwriting the index entry
      would delete it with no reflog and no diff to find it in. Left alone, `git status` reports
      it as a staged modification against the new HEAD -- which is exactly what it now is.
    MODIFIED IN THE WORKING TREE (unstaged): refresh the index, leave the file.
      The index must move or `git status` would read the whole merge as a staged REVERT and the
      next commit would undo 23 commits of other lanes' work. The file must NOT move: those
      bytes are someone's uncommitted edit, and this is the `git checkout <path>` that the wall
      forbids for exactly that reason.
    CLEAN: refresh the index and write the file.
      This is the only case where the working tree can safely be moved to the merged content,
      and it is what makes the merge visible on disk rather than only in the history.

    Untracked ('??') counts as modified, not clean: a merge that adds a path someone is already
    holding untracked bytes for must not overwrite them.
    """
    if not files:
        return [], []
    r = _git(root, "status", "--porcelain", "-z", "--no-renames", "--", *files)
    if r.returncode != 0:
        raise LandingRefused(
            "could not read the working tree's disposition for the merge's {} path(s) rc={}: {}. "
            "Refusing rather than guessing -- guessing here overwrites another lane's "
            "uncommitted work.".format(
                len(files), r.returncode, r.stderr.decode("utf-8", "replace").strip()[-300:]))
    staged, modified = set(), set()
    for entry in r.stdout.decode("utf-8", "replace").split("\0"):
        if len(entry) < 4:
            continue
        x, y, path = entry[0], entry[1], entry[3:]
        if x not in " ?":
            staged.add(path)
        if y != " ":
            modified.add(path)
    refreshable = [f for f in files if f not in staged]
    writable = [f for f in refreshable if f not in modified]
    return refreshable, writable


def _write_worktree_from_tree(root: Path, result_tree: str, paths: list[str]) -> None:
    """Put `paths` on disk as `result_tree` has them, via a THROWAWAY index.

    `git checkout-index` is the only plumbing that writes tracked content to the working tree
    without an opinion about HEAD, and pointing it at a scratch index keeps the real one shut --
    the same discipline as `build_resulting_tree`. The caller has already established that every
    path here is clean, so nothing being overwritten is anybody's uncommitted work."""
    if not paths:
        return
    fd, idx = tempfile.mkstemp(prefix="surgical-land-merge-index-")
    os.close(fd)
    os.unlink(idx)
    env = _gitless_env()
    env["GIT_INDEX_FILE"] = idx
    try:
        _git_text(root, "read-tree", result_tree, env=env)
        listing = _git_text(root, "ls-tree", "-r", "--name-only", "--full-name", result_tree,
                            "--", *paths, env=env)
        present = {ln for ln in listing.splitlines() if ln.strip()}
        write = [p for p in paths if p in present]
        if write:
            _git_text(root, "checkout-index", "-f", "--", *write, env=env)
        # The merge's deletions. A path the other history removed has to leave the disk too, or
        # the next `git add -A` in this tree resurrects it as a new file.
        for gone in (p for p in paths if p not in present):
            try:
                (root / gone).unlink()
            except OSError:
                pass
    finally:
        for leftover in (idx, idx + ".lock"):
            try:
                os.unlink(leftover)
            except OSError:
                pass


def _refresh_index_for(root: Path, result_tree: str, files: list[str], sha: str = "") -> None:
    """Bring the REAL index into line for exactly the landed paths -- the same post-state
    `git commit -- <paths>` produces.

    Not doing this is not "leaving the index alone", it is corrupting it: the index would still
    hold the PARENT's content for those paths, so `git status` would show the landing as a
    staged REVERT and the next commit would undo it. Every entry outside `files` -- including
    another lane's staged work -- is untouched, which is the property the tool exists to
    protect and which its own test asserts byte-for-byte."""
    if not files:
        return
    listing = _git_text(root, "ls-tree", "-r", "--full-name", result_tree, "--", *files)
    present = {}
    for ln in listing.splitlines():
        meta, _, path = ln.partition("\t")
        mode, _, rest = meta.partition(" ")
        _, _, sha = rest.partition(" ")
        present[path] = (mode, sha.strip())
    payload = "".join(
        "{} {}\t{}\n".format(*present[f], f) if f in present
        else "0 {}\t{}\n".format(_NULL_SHA, f)
        for f in files
    )
    r = _refresh_with_retry(root, payload.encode())
    if r.returncode != 0:
        raise IndexNotRefreshed(
            "THE COMMIT LANDED as {}. Only the index refresh failed, rc={}: {}. The index now "
            "disagrees with HEAD for those paths -- run `git reset -- <paths>`. Do NOT re-land: "
            "the work is on HEAD.".format(sha or "(sha unavailable)", r.returncode,
                                          r.stderr.decode("utf-8", "replace").strip()[-300:]),
            sha=sha)


#: HOW LONG TO WAIT FOR `.git/index.lock`, and why waiting is the right answer rather than a
#: bigger refusal. The lock is held by another lane's `git commit`, and on this repo a commit is
#: ten to fifteen minutes of gate. So the window in which this call fails is not a rare race -- it
#: is open for a quarter of an hour every time any lane commits, which is most of the day. The
#: holder is a process that WILL finish and release; the only thing worth doing is to outlast it.
#:
#: Bounded, and the bound is a deadline the caller cannot outlive rather than a retry count: this
#: runs AFTER the commit is already on HEAD, so a long wait costs nothing anybody is waiting on,
#: and an unbounded one would hang a daemon behind a crashed git.
_INDEX_LOCK_DEADLINE_S = 1200.0
_INDEX_LOCK_POLL_S = 5.0


def _refresh_with_retry(root: Path, payload: bytes):
    """`update-index --index-info`, retried while the failure is a held lock.

    Only a LOCK failure is retried, and it is identified from git's own message rather than from
    the return code, because rc=128 covers everything from a held lock to a corrupt object. Any
    other failure returns immediately -- retrying a genuine error would turn one bad landing into
    twenty minutes of silence.
    """
    deadline = time.monotonic() + _INDEX_LOCK_DEADLINE_S
    while True:
        r = _git(root, "update-index", "--index-info", stdin=payload)
        if r.returncode == 0:
            return r
        stderr = r.stderr.decode("utf-8", "replace")
        if "index.lock" not in stderr and "File exists" not in stderr:
            return r
        if time.monotonic() >= deadline:
            return r
        time.sleep(_INDEX_LOCK_POLL_S)


#: How long the commit-and-swap waits for the tree lock, and why it is not `tree_lock`'s own
#: 60s default. By the time we reach the swap the gate has ALREADY PASSED -- on this repo that
#: is ten to fifteen minutes of tests -- and the swap itself is three git plumbing calls, so
#: milliseconds. Failing the whole landing because a publisher happened to hold the lock for a
#: minute discards a green verdict that cost more than the wait ever could, and it is not a
#: safety trade: `BaseMoved` still refuses if HEAD actually moved, whether we waited or not.
#: Observed twice on 2026-08-24, both times with the gate green and the daemons mid-publish.
#: Kept FINITE rather than blocking forever so a genuinely wedged lock still surfaces.
COMMIT_SWAP_LOCK_TIMEOUT_SECONDS = 900.0


@contextmanager
def _write_lock(root: Path):
    if root.resolve() != ROOT:
        yield
        return
    # `held` is what keeps this `except` honest: the body below the yield is `_commit_and_swap`'s
    # git plumbing, and if IT ever raised TreeLockTimeout we would report "could not acquire" for
    # something that had already acquired. Only a timeout raised before the lock was ever held
    # gets the friendly refusal; anything after it propagates as itself.
    held = False
    try:
        with tree_lock(timeout=COMMIT_SWAP_LOCK_TIMEOUT_SECONDS):
            held = True
            yield
    except TreeLockTimeout as exc:
        if held:
            raise
        # NOT a bare traceback. This refusal is the one that says "your change is fine" -- the
        # gate passed and nothing about the commit is wrong -- and a stack trace ending in
        # `fcntl.flock` says the opposite to whoever reads it next.
        raise LandingRefused(
            "the gate PASSED and the commit was NOT made: another writer held the tree lock for "
            "the whole {:.0f}s wait ({}). Nothing is wrong with the change. Find the holder "
            "(`ps aux | grep python3`, the publisher and sim_runner are the usual two), let it "
            "finish, and re-run the same command -- the gate will simply run again.".format(
                COMMIT_SWAP_LOCK_TIMEOUT_SECONDS, exc)) from exc


def _swap_head(root: Path, new: str, parent: str) -> None:
    """`update-ref HEAD new parent`, classifying GIT'S OWN compare-and-swap failure as `BaseMoved`.

    THE RACE HAS TWO DOORS AND ONLY ONE WAS CLASSIFIED. `_commit_and_swap` reads HEAD and refuses
    if it moved -- but the read, `commit-tree` and the ref update are three commands, and the tree
    lock only serialises writers that TAKE it. A lane committing by ordinary `git commit` moves
    HEAD without it, and when it lands in that window git's own CAS refuses:

        fatal: cannot lock ref 'HEAD': is at 5469f7b92 but expected dba27b77d

    That went through `_git_text`, which raises a plain `LandingRefused` -- and `land()`'s loop is
    deliberately over `BaseMoved` ALONE, so the identical race that is retried when this module
    detects it was TERMINAL when git detected it. Observed 2026-09-09 02:19Z: the liveness
    heartbeat died on exactly that line with the gate GREEN, one of the 32 consecutive publish
    failures, and it burned none of its remaining attempts.

    THE CONDITION IS RE-ESTABLISHED, NEVER STRING-MATCHED. Matching "cannot lock ref" would make
    the retry/terminal split depend on git's wording, which is the drift the `BaseMoved` docstring
    argues a subclass exists to prevent -- so re-read HEAD and let the SAME predicate the
    pre-check uses decide. HEAD != parent is proof the base moved, established by git rather than
    by us. HEAD == parent means the ref update failed for some other reason -- a stale
    `.git/HEAD.lock`, a full disk, a permission -- and that stays TERMINAL, because retrying it is
    retrying until the world agrees with you and it would spin through every attempt.

    The unreferenced commit `commit-tree` already wrote is left for gc, which is what it is for.
    """
    r = _git(root, "update-ref", "-m", "surgical-land", "HEAD", new, parent)
    if r.returncode == 0:
        return
    stderr = r.stderr.decode("utf-8", "replace").strip()[-400:]
    now = _git_text(root, "rev-parse", "HEAD")
    if now != parent:
        raise BaseMoved(
            "HEAD moved from {} to {} between the pre-check and the ref update, so git's own "
            "compare-and-swap refused it and the gated tree is no longer the tree this commit "
            "would create. Nothing was committed; re-run and it will gate the new base. "
            "git said: {}".format(parent[:9], now[:9], stderr), parent, now)
    raise LandingRefused(
        "the gate PASSED and the ref update failed with HEAD still at {} -- so this is NOT the "
        "base-moved race and retrying it would spin. Nothing was committed. git said: {}".format(
            parent[:9], stderr))


def _commit_and_swap(root: Path, result_tree: str, parent: str, message: str,
                     files: list[str], merge_parent: str | None = None,
                     expected: str | None = None, moved: list[str] | None = None) -> str:
    """commit-tree + a compare-and-swap ref update, under the tree lock.

    The CAS is what makes the gate's verdict still true at the moment of landing: on this shared
    tree a concurrent writer can move HEAD while the gate runs, and a commit whose parent moved
    was gated against a tree that no longer exists. Refuse, don't guess.

    The lock is taken only for the REAL shared tree. `tree_lock` exists to serialise the several
    daemons that write THIS working tree; a scratch repo has no other writers, and taking the
    live lock from a test would block on whatever publisher happens to hold it.

    `expected` and `moved` are the REPLAY's (see `replay`): the new commit's parent is the moved
    origin, but HEAD is still the landing being replaced, so the swap compares against that, and
    the paths the origin move brought are brought into the index and working tree the way a
    merge's are."""
    expected = expected or parent
    with _write_lock(root):
        now = _git_text(root, "rev-parse", "HEAD")
        if now != expected:
            # The verdict is GREEN and about the wrong tree. Its commit object is written anyway,
            # unreferenced (left for gc like the one `_swap_head` strands), so the next attempt
            # can name the tree that passed -- see `land`, REGATING ONLY WHAT THE MOVE BROUGHT.
            extra = ["-p", merge_parent] if merge_parent else []
            green = _git_text(root, "commit-tree", result_tree, "-p", parent, *extra,
                              "-m", message)
            raise BaseMoved(
                "HEAD moved from {} to {} while the gate ran, so the gated tree is no longer the "
                "tree this commit would create. Nothing was committed; re-run and it will gate "
                "the new base.".format(expected[:9], now[:9]), expected, now, green=green)
        # ASKED AGAIN AT THE SWAP, not only before the gate. The gate takes minutes and origin
        # moves on a median of minutes, so a landing that started level can finish behind -- and
        # then the pre-gate answer lands it anyway and forks the shared branch. 30 Nov 21:49:48
        # origin moved, db96ae61b landed on the primary at 21:50:29 one-ahead-two-behind, and the
        # publisher's landing behind it was refused as behind (`commit_refused`) until a
        # reconcile closed the fork.
        _refuse_a_landing_a_behind_checkout_would_strand(root, parent, merge_parent)
        # READ THE DISPOSITIONS BEFORE THE REF MOVES, and that ordering is the whole correctness
        # of it. `git status` answers against HEAD; once HEAD is the merge commit every path the
        # merge changed reports as a STAGED difference (the index still holds the parent's), so
        # asking afterwards classifies all of them as another lane's staged work and the merge
        # lands with an index and a working tree that were never moved. Both of this module's
        # merge post-state tests fail on that mistake, which is how it was found.
        dispositions = (merge_dispositions(root, files) if merge_parent
                        else merge_dispositions(root, moved) if moved else None)
        extra = ["-p", merge_parent] if merge_parent else []
        new = _git_text(root, "commit-tree", result_tree, "-p", parent, *extra, "-m", message)
        try:
            _swap_head(root, new, expected)
        except BaseMoved as exc:
            exc.green = new
            raise
        if dispositions is not None:
            # A merge moves paths this caller never named, so unlike a pathspec landing it has to
            # ask the shared tree what it is holding before touching anything. See
            # `merge_dispositions` for why the two lists differ and what each one protects.
            refreshable, writable = dispositions
            _refresh_index_for(root, result_tree, refreshable, sha=new)
            _write_worktree_from_tree(root, result_tree, writable)
            # A replay's own paths need nothing: the index already holds the landing's blobs.
        else:
            _refresh_index_for(root, result_tree, files, sha=new)
        return new


def _say_which_hook_chain_the_other_door_runs(root: Path) -> None:
    """Print, before any gate output, whether `git commit` here would run the SAME chain this
    tool is about to run. Never raises and never blocks the landing.

    WHY THIS IS HERE AND NOT ONLY IN THE HOOK (2026-09-25). This repository has TWO doors and
    they resolve the hook from two different places. `run_gate` above runs
    `checkout / tools/git-hooks/pre-commit` -- the chain from the EXTRACT of the tree being
    committed, which is always current by construction. An ordinary `git commit` runs
    `core.hooksPath`, which resolves to the shared tree's WORKING COPY of the same directory. On
    the day this was written those two chains differed: the working copy was 49 commits behind,
    and `hook_gate_mark --record` -- landed into the trunk chain the day before -- ran nowhere.
    A gate that does not exist does not fail; it returns green with everything else.

    So the loud line belongs at a surface read from the COMMITTING tree, which this module is and
    the hook is not. A check wired only into `tools/git-hooks/pre-commit` would have been read
    from the stale copy it exists to grade, and would have been silent on the one day it
    mattered -- the liveness signal delivered through the channel it monitors.

    IT DOES NOT REFUSE, and that is deliberate rather than timid: the remedy is the reconciler
    advancing the shared checkout, which no lane can do from inside its own commit. A control
    that reds every lane for a state its reader cannot act on gets switched off, and the gap goes
    back to being invisible. `live_hook_drift --gate` is there for a caller that wants the
    refusal; this one wants the reader.
    """
    try:
        verdict = live_hook_drift.drift(root)
        # `needs_reader`, not `clean`: a working copy hand-patched from the trunk IS clean by
        # construction (it is the trunk's bytes), and asking `clean` here silenced the report in
        # the one condition it was written for. See `Drift.needs_reader`.
        if not verdict.needs_reader:
            return
        print(live_hook_drift.report(verdict), flush=True)
    except Exception as exc:  # noqa: BLE001 -- a diagnostic may never cost a landing
        print("[live-hook] could not compare the live hook chain to the trunk: {}".format(exc),
              flush=True)


def land(root: Path, paths: list[str], message: str, hook_rel: str = HOOK_REL,
         attempts: int = DEFAULT_ATTEMPTS, on_lost: Callable[[int, BaseMoved], None] | None = None,
         content: Mapping[str, bytes | None] | None = None,
         merge: str | None = None,
         resolutions: Mapping[str, bytes] | None = None,
         drops: frozenset[str] = frozenset()) -> str:
    """Land exactly `paths`, re-gating against the new base when the race is lost.

    Returns the new commit sha, or raises LandingRefused. `attempts` bounds the loop; `on_lost`
    is called with (attempt_number, exc) after each lost race, which is how the CLI reports the
    cadence the finding had to reconstruct by hand from `git log`.

    THE LOOP IS ONLY OVER `BaseMoved`. Every other refusal propagates on the first attempt --
    including, especially, GATE RED. That asymmetry is the whole safety argument: a lost race
    means the verdict was about the wrong tree and must be recomputed, while a red gate means the
    verdict was about the right tree and was NO. Retrying the second is how a flaky test becomes
    a landed regression, so the code must not be able to confuse them (hence a subclass rather
    than a message match).

    Each pass through `_land_once` re-reads HEAD, so the new attempt's parent IS the mover's
    commit and its resulting tree is built by overlaying only `paths` onto that new parent --
    the mover's work is preserved, not reverted, and every gate in the chain runs again.

    REGATING ONLY WHAT THE MOVE BROUGHT (2026-11-22, SEAT_FINDING_THE_COMMIT_GATE_LOSES_ITS_HOUR).
    The re-run used to repeat the whole PYTEST SELECTION too, and that made the race unwinnable
    for a large change: reg 6C's gate took ~50 minutes, the trunk moved every 15-30, and each
    lost race bought another 50 minutes on a tree differing from the green one only in paths the
    mover had brought -- each of them gated when the mover landed. The new attempt's tree IS
    the merge of the green tree with the new base, so it is gated the way the hook already gates
    a merge (`pre_commit_test_gate.selection_paths`): every structural check reads the full staged
    set, and the test selection keys on the paths that differ from BOTH sides. Disjoint moves
    select no tests; a path both sides touched selects its tests again. What this gives up is
    the merge rule's own stated cost -- a union of two green sides can be red -- and nothing more.
    The green tree is named on the receipt (`prior-green:`). A `--merge` landing keeps its own
    token and is re-gated as before.

    `content` (see `build_resulting_tree`) is passed to every attempt unchanged, which is what
    makes the retry safe for a two-lane file: a worktree-sourced retry re-reads whatever the
    other lane has since written, a content-sourced one commits the same bytes it was given.

    `drops` exempts named paths from `tools.stale_copy_refusal` -- the declaration that a deletion
    is YOURS and deliberate. It is passed to every attempt and PRINTED on the successful one, so a
    landing that used it says so out loud; an exemption nobody can see is not an exemption."""
    if attempts < 1:
        raise LandingRefused(
            "attempts={} would run no gate at all; a landing with no gate is the bypass this "
            "tool replaces.".format(attempts))
    _say_which_hook_chain_the_other_door_runs(root)
    lost: list[BaseMoved] = []
    prior_green: str | None = None
    for attempt in range(1, attempts + 1):
        try:
            sha = _land_once(root, paths, message, hook_rel, content, merge, resolutions, drops,
                             prior_green=prior_green)
            _refuse_a_landing_no_ref_holds(root, sha)
            announce_landing(sha, message, paths, merge=merge)
            return sha
        except BaseMoved as exc:
            lost.append(exc)
            # Only a GREEN verdict is carried forward, and only as a selection key: a race lost
            # before the gate ran (git's own CAS with no commit written) leaves the last one.
            if exc.green and merge is None:
                prior_green = exc.green
            if on_lost is not None:
                on_lost(attempt, exc)
    raise LandingRefused(
        "HEAD moved under the gate on all {} attempt(s), so no verdict ever described the tree "
        "it would have committed. Nothing was committed.\n{}\n"
        "The gate is longer than the gap between commits on this tree, which is a defect in the "
        "GATE'S COST, not in the refusal -- raise --attempts to spend more CPU on the race, or "
        "cut what the gate selects.".format(
            len(lost),
            "\n".join("  attempt {}: {} -> {}".format(i + 1, e.parent[:9], e.observed[:9])
                      for i, e in enumerate(lost))))


class NotReplayable(LandingRefused):
    """The landing cannot be replayed onto the new base as itself; a `--merge` decides instead.

    Not terminal for the caller that asked: it names why the cheap route does not apply, and the
    caller falls back to the merge, which lets git's three-way rules settle what both sides did."""


def replay(root: Path, onto: str, hook_rel: str = HOOK_REL) -> str:
    """Re-land HEAD's own landing on `onto` as one commit whose parent is `onto`, gated again.

    WHY (2026-11-23, direction `a-promotion-that-loses-its-race-is-one-job-not-three-died-ones`).
    A worktree landing that lost the promotion race used to be folded under origin with
    `--merge origin/main`: f68028b7f, 755536805 and 965a59053 each authored nothing, and each was
    a separate job the launch register read as DIED. When the move is DISJOINT from the landing,
    the same bytes on the new base are the same change, so it lands as itself: the paths HEAD
    changed against its parent, with HEAD's bytes, over `onto`.

    GATED, NOT COPIED. The tree is new, so the whole chain runs on it; tests select only on what
    differs from both it and the landing that already passed (`prior_green`, the rule of
    5a354ebcb), which for a disjoint move is nothing. Refuses (NotReplayable) when HEAD is a
    merge, when `onto` does not contain HEAD's parent, or when both sides touched a path --
    an overlay there would overwrite the mover's bytes, and a merge is what settles that.
    NothingToLand when `onto` already carries the landing's content.

    `onto` IS RE-READ ONCE THE LOCK IS HELD: a holder that landed while this replay queued moved
    `UPSTREAM_REF` past it, and building on the stale `onto` loses the promotion to that holder
    the moment the gate ends -- see `_land_once`."""
    with pre_commit_test_gate.LandingGateLock("replay onto {}".format(onto)):
        return _replay_holding_the_lock(root, onto, hook_rel)


def _upstream_past(root: Path, target: str) -> str:
    """`UPSTREAM_REF` when it is a strict descendant of `target`, else `target` itself."""
    r = _git(root, "rev-parse", "-q", "--verify", UPSTREAM_REF + "^{commit}")
    upstream = r.stdout.decode().strip() if r.returncode == 0 else ""
    if not upstream or upstream == target:
        return target
    if _git(root, "merge-base", "--is-ancestor", target, upstream).returncode != 0:
        return target
    print("[surgical-land] {} moved {} -> {} while this landing waited for the gate lock; "
          "building on {} before the gate's clock starts.".format(
              UPSTREAM_REF, target[:9], upstream[:9], upstream[:9]), flush=True)
    return upstream


def _replay_holding_the_lock(root: Path, onto: str, hook_rel: str) -> str:
    landed = _git_text(root, "rev-parse", "HEAD")
    target = _upstream_past(root, _git_text(root, "rev-parse", "{}^{{commit}}".format(onto)))
    parents = _git_text(root, "rev-list", "--parents", "-n", "1", landed).split()[1:]
    if len(parents) != 1:
        raise NotReplayable("HEAD {} has {} parents; only a single-parent landing replays as "
                            "itself.".format(landed[:9], len(parents)))
    base = parents[0]
    if _git(root, "merge-base", "--is-ancestor", landed, target).returncode == 0:
        raise NothingToLand("{} already contains {}: the landing is there.".format(
            target[:9], landed[:9]))
    if _git(root, "merge-base", "--is-ancestor", base, target).returncode != 0:
        raise NotReplayable("{} does not descend from the landing's parent {}, so what moved "
                            "is not a list of paths.".format(target[:9], base[:9]))
    # --no-renames: a rename is two paths, and the overlay needs the deleted one named too.
    mine, theirs = ([ln for ln in _git_text(root, "diff", "--no-renames", "--name-only", base,
                                            side).splitlines() if ln.strip()]
                    for side in (landed, target))
    if all(_git(root, "rev-parse", "-q", "--verify", "{}:{}".format(side, path)).stdout
           == _git(root, "rev-parse", "-q", "--verify", "{}:{}".format(landed, path)).stdout
           for path in mine for side in (target,)):
        raise NothingToLand("{} already carries the bytes {} changed ({} path(s)).".format(
            target[:9], landed[:9], len(mine)))
    shared = sorted(set(mine) & set(theirs))
    if shared:
        raise NotReplayable("both the landing and the move changed {}; a merge settles a path "
                            "both sides touched.".format(", ".join(shared[:8])))
    present = set(_git_text(root, "ls-tree", "-r", "--name-only", "--full-name", landed, "--",
                            *mine).splitlines())
    content: dict[str, bytes | None] = {
        p: (_git(root, "cat-file", "blob", "{}:{}".format(landed, p)).stdout
            if p in present else None) for p in mine}
    message = _git_text(root, "log", "-1", "--format=%B", landed)
    message = message.split("\n\n" + RECEIPT_HEADER)[0].split(RECEIPT_HEADER)[0].rstrip()
    sha = _land_once(root, mine, message, hook_rel, content, prior_green=landed,
                     onto=target, moved=theirs)
    _refuse_a_landing_no_ref_holds(root, sha)
    announce_landing(sha, message, mine)
    return sha


#: The trunk a landing on the PRIMARY checkout must already contain. Read from the local
#: remote-tracking ref, never fetched here: the reconciler fetches on its five-minute cadence,
#: and a landing that opened a socket to decide would make the gate depend on the network.
UPSTREAM_REF = "refs/remotes/origin/main"


def _refuse_a_landing_a_behind_checkout_would_strand(root: Path, parent: str,
                                                     merge_parent: str | None) -> None:
    """Refuse a commit on the primary checkout whose parents do not contain origin/main.

    WHY (2026-10-15, docs/staging/SEAT_FINDING_ONE_ITEM_LANDS_TWICE_AND_THE_SHARED_HEAD_FORKS_
    FROM_ORIGIN_2026-10-07.md). A landing here moves the shared branch. When that branch is level
    with origin, the reconciler pushes the commit as a fast-forward and origin receives the SAME
    sha. When it is behind, the commit can reach origin only as a merge the reconciler may never
    make, so it strands -- and the lane, seeing its work absent from origin, lands it again from a
    worktree under another sha. Measured over the shared reflog 2026-10-13..15: every one of 15
    landings made at 0 behind is on origin under its own sha; all 9 made while 29-97 behind
    stranded, eight for ~19h until merge 1610b2640, and bb5276856 was landed a second time as
    068928f47, whose later edit then made the stranded copy a conflict no reconciler cycle could
    settle. So this checkout is NOT TOUCHED rather than forked.

    A linked worktree is exempt: its HEAD is detached, it moves no shared branch, and
    `promote_worktree_landing` re-gates it on the new base. A repo with no origin ref has no trunk
    to fork from. A `--merge` whose other side contains origin passes, because that commit is what
    closes the gap."""
    git_dir = _git(root, "rev-parse", "--path-format=absolute", "--git-dir")
    common = _git(root, "rev-parse", "--path-format=absolute", "--git-common-dir")
    if git_dir.returncode != 0 or git_dir.stdout != common.stdout:
        return
    upstream = _git(root, "rev-parse", "--verify", "-q", UPSTREAM_REF + "^{commit}")
    if upstream.returncode != 0:
        return
    up = upstream.stdout.decode().strip()
    for side in (parent, merge_parent):
        if side and _git(root, "merge-base", "--is-ancestor", up, side).returncode == 0:
            return
    behind = _git_text(root, "rev-list", "--count", "{}..{}".format(parent, up))
    raise BehindOrigin(
        "this is the PRIMARY checkout and its HEAD {} is {} commit(s) behind origin/main ({}). "
        "A commit here would advance the shared branch on a base origin has moved past, so it "
        "cannot reach origin as itself: it strands until someone merges it, and a second landing "
        "of the same work from a worktree arrives on origin under another sha (the land-twice "
        "class). Nothing was gated or committed. Land from a worktree on the trunk instead: "
        "`git worktree add --detach <dir> origin/main`, copy the paths there, run "
        "`python3 -m tools.surgical_land` in it, then `python3 -m tools.promote_worktree_landing "
        "<dir>`. The shared checkout catches up when the reconciler fast-forwards it.".format(
            parent[:9], behind, up[:9]))


def _refuse_a_landing_no_ref_holds(root: Path, sha: str) -> None:
    """Refuse -- after the fact, but before anything announces it -- a commit that no ref holds.

    WHY (2026-09-30). `--merge origin/main` printed "landed MERGE 1918a0820" and exited 0, and
    the shared tree's HEAD reflog has no entry for it: whatever checkout it was written into, no
    ref there held it by the time anyone looked. The compare-and-swap in `_swap_head` proves HEAD
    was `sha` at the instant of the swap and says nothing afterwards -- a writer that skips the
    tree lock (`git reset`, `git commit`, a salvage) can move HEAD between the swap and here, and
    then "landed" names a commit that exists only until gc. A moved ORIGIN is not this case: it
    makes the landing a non-fast-forward to push, which the reconciler reports, not an orphan.

    HEAD counts as a ref, so a landing on a linked worktree's detached HEAD passes -- it is held
    for as long as that worktree is. Asked after the swap, not re-derived from the swap's success.
    """
    held_by_head = _git(root, "merge-base", "--is-ancestor", sha, "HEAD").returncode == 0
    if held_by_head:
        return
    holders = _git_text(root, "for-each-ref", "--contains", sha, "--format=%(refname)")
    if holders:
        return
    raise LandingRefused(
        "the gate passed and commit {} was written, but NO REF contains it now: HEAD is at {}, "
        "which does not descend from it, and no branch or remote-tracking ref does either. "
        "Something moved HEAD after the compare-and-swap without taking the tree lock, so this "
        "is NOT a landing -- the commit will be garbage-collected. Recover it with "
        "`git branch rescue/{} {}` before re-running.".format(
            sha[:9], _git_text(root, "rev-parse", "--short", "HEAD"), sha[:9], sha))


def announce_landing(sha: str, message: str, paths: list[str], *,
                     merge: str | None = None, _notify=None) -> str | None:
    """Tell the channel that a piece of work LANDED. Never raises.

    WHY A LANDING HAD NEVER REACHED THE CHANNEL (2026-09-01, director: *"the channel under-reports
    you. Eight commits this evening produced no message, while divergence and publishing alarms
    filled the mirror. I've read that as a stall twice today when you were working normally."*).

    Measured, from the outbound mirror and the digest queue on the day he wrote it: 64 messages, of
    which 27 were one tree-divergence condition and 20 were publishing. Landings: **zero**, out of
    nineteen commits. Not batched-and-delayed -- `routine_landing` had no producer at all, in three
    weeks, anywhere. The channel carried what was WRONG and nothing of what was DONE, so working
    normally and being stuck looked identical from his phone.

    HERE, BECAUSE THIS IS THE ONE DOOR. `--no-verify` is a wall and `surgical_land` is the only
    legal move, so every landing this project makes passes through this function -- a producer
    anywhere else would report the landings that particular caller happened to make. It is placed
    after the compare-and-swap succeeded, so it announces a commit that EXISTS.

    BATCHED, NOT PAGED. `routine_landing` is one of the director's own four deferrable categories
    (2026-08-12: *"batch and summarise everything that isn't action-needed"*), and a landing is not
    action-needed. It rides the digest, which now leads with what was done rather than burying it
    behind whatever was filed.

    NEVER RAISES, and the reason is the whole safety argument: a landing has already happened when
    this runs, so an exception here could only turn a successful commit into a caller-visible
    failure -- a notifier that can fail a landing is a defect, not an observer.

    BUT IT NEVER FAILS QUIETLY EITHER, and the first version of this function did, within minutes of
    shipping. `background/ntfy_utils` raises at IMPORT time when `SE_NTFY_TOPIC` is unset -- so
    `background.notify` is not importable outside a daemon's environment, including for a DEFERRED
    notification that never touches the wire. This tool is run by hand, by every lane, from ordinary
    shells that never sourced `start_worker.sh`. The very commit that added the producer therefore
    landed and announced nothing, and the `except` below swallowed the reason.

    A producer that is structurally unable to produce AND structurally unable to say so is the exact
    shape this function was written to report, arriving inside the reporting of it. So: the topic is
    loaded from the file the daemons already read (topic ONLY -- `load_secret_env` refuses the
    signing key whatever a caller asks for), and any remaining failure goes to STDERR beside the
    landing line, where the operator is already looking.
    """
    try:
        if _notify is None:
            from background.secrets_location import load_secret_env
            load_secret_env()          # topic only; no-op when the environment already has it
            from background.notify import notify as _notify
        from background import notification_digest
        subject = str(message or "").strip().splitlines()
        scope = ("merge {}".format(merge) if merge
                 else "{} path(s)".format(len(paths)))
        return _notify(
            "[LANDED] {} — {} ({})".format(sha[:9], (subject[0] if subject else "")[:140], scope),
            kind="work_done", topic_class=notification_digest.ROUTINE_LANDING,
            # No transition key. Every landing is a distinct event and must never be suppressed as
            # a repeat of another one -- see the `work_done` note in `background/notify.py` for why
            # `real_alarm`'s auto-keying would have done exactly that.
        )
    except Exception as exc:  # noqa: BLE001 -- see NEVER RAISES above
        sys.stderr.write(
            "[surgical-land] LANDED {} but could NOT announce it: {}: {}\n"
            "[surgical-land] The commit is fine. The CHANNEL did not hear about it, which is the "
            "defect this producer exists to fix -- say so rather than swallow it.\n".format(
                sha[:9], type(exc).__name__, str(exc).strip()[:200]))
        sys.stderr.flush()
        return None


def _holding_the_landing_gate_lock(fn):
    """Run `fn(root, paths, message, ...)` holding `LandingGateLock`, labelled by `message`.

    THE BASE IS READ UNDER THE LANDING-GATE LOCK, and held through the swap (2026-11-25,
    direction `a-landing-re-gates-on-the-base-it-holds-the-lock-for`). It used to be read first
    and the lock taken only round the hook, so a landing that queued gated a base the holder was
    about to move, then lost the swap to it: land-se-seat-executor-1795590119 re-gated on
    8d11dcab8, waited 1,185 s on c355db288's gate, lost to c355db288 and was registered DIED.
    Held from the read to the ref move, the base a waiter reads is the one its holder left.
    A decorator, not a wrapper function, so `_land_once`'s body stays one scope for the
    substring-scan census's same-module taint walk."""
    @functools.wraps(fn)
    def held(root, paths, message, *args, **kwargs):
        label = message.splitlines()[0][:120] if message else "surgical-land"
        with pre_commit_test_gate.LandingGateLock(label):
            return fn(root, paths, message, *args, **kwargs)
    return held


@_holding_the_landing_gate_lock
def _land_once(root: Path, paths: list[str], message: str, hook_rel: str = HOOK_REL,
               content: Mapping[str, bytes | None] | None = None,
               merge: str | None = None,
               resolutions: Mapping[str, bytes] | None = None,
               drops: frozenset[str] = frozenset(),
               prior_green: str | None = None,
               onto: str | None = None, moved: list[str] | None = None) -> str:
    """ONE attempt: read HEAD, build the resulting tree, gate it, compare-and-swap. The base is
    read with the landing-gate lock held -- see `_holding_the_landing_gate_lock`.

    `prior_green` is an earlier attempt's green commit -- see `land`. `onto` builds on that commit
    instead of HEAD and swaps HEAD to the result -- see `replay`."""
    if merge is None and not paths:
        raise LandingRefused("no paths given -- a surgical landing names its paths explicitly.")
    expected = _git_text(root, "rev-parse", "HEAD")
    parent = onto or expected
    parent_tree = _git_text(root, "rev-parse", parent + "^{tree}")
    merge_parent = None
    if merge is not None:
        if paths or content:
            raise LandingRefused(
                "--merge takes no pathspec and no content override: a merge lands whatever the "
                "other history changed, so a pathspec here would claim a scope the commit does "
                "not have and the receipt would be a lie. To settle a CONFLICT, use --resolve, "
                "which may only name paths git itself reports as conflicted.")
        merge_parent = _git_text(root, "rev-parse", "{}^{{commit}}".format(merge))
        if _git(root, "merge-base", "--is-ancestor", merge_parent, parent).returncode == 0:
            raise LandingRefused(
                "{} ({}) is already an ancestor of HEAD -- there is nothing to merge.".format(
                    merge, merge_parent[:9]))
        result_tree = build_merge_tree(root, parent, merge_parent, resolutions)
        paths = changed_paths(root, parent_tree, result_tree)
    elif resolutions:
        raise LandingRefused(
            "--resolve is only meaningful with --merge: outside a merge there is no conflict to "
            "settle, and the bytes would just be an unnamed content change.")
    else:
        result_tree = build_resulting_tree(root, paths, parent, content)
    _refuse_a_landing_a_behind_checkout_would_strand(root, parent, merge_parent)
    if result_tree == parent_tree:
        # For a merge this is the already-up-to-date case that `--is-ancestor` did not catch:
        # the other history's content is all here, but its COMMITS are not, so the merge is
        # still worth making. Only a pathspec landing has nothing to do.
        if merge_parent is None:
            raise NothingToLand(
                "the named paths are already at HEAD -- the resulting tree is identical, so "
                "there is nothing to land. (If you expected a change, check the pathspec.)")
    files = changed_paths(root, parent_tree, result_tree)
    # BEFORE THE EXTRACT, because this refusal is about the tree and not about the tests, and the
    # extract is the expensive step. A stale copy passes every gate below it -- the tree it reverts
    # to was valid an hour ago -- so no amount of running the suite can find this, and running it
    # first would only spend a full cycle to arrive at the same refusal.
    # THE MERGE REF IS THREADED, and it is what stops this refusal firing on the other history's
    # own landed, declared work. Without it the guard cannot tell that deletion from this lane's
    # stale working copy, so it refused both -- and the only route through was `--drops`, which
    # then attributes the other lane's deletion to THIS landing. See `adopted_from_merge`.
    adopted = (stale_copy_refusal.adopted_from_merge(root, parent, merge_parent, files)
               if merge_parent is not None else frozenset())
    # A REPLAY'S PATHS WERE JUDGED ON THE LANDING IT REPLAYS: `replay` refuses unless the move
    # left every one of them untouched, so the last commit to each is one that landing already
    # stood on. Asking again would re-litigate it without the `--drops` it was landed with.
    reverts = [] if onto else stale_copy_refusal.violations(
        root, parent, result_tree, files, allow=drops, merge_ref=merge_parent)
    if reverts:
        raise LandingRefused(stale_copy_refusal.refusal_text(reverts, merge_ref=merge_parent))
    # THE TREE THAT WAS ACTUALLY JUDGED, pinned here rather than read again at the gate. A merge
    # re-derive below REBINDS `result_tree`, and handing the hook that later sha would tell it a
    # verdict exists for a tree no verdict describes -- the fail-open direction, and the one this
    # whole module exists to refuse. Pinned, the mismatch simply makes the hook ask for itself.
    gated_tree = result_tree
    if adopted:
        # NAMED for the same reason `--drops` is: this is an exemption, and an exemption nobody can
        # see is a hole. The difference is WHOSE it is -- a drop is a deletion this landing chose,
        # this is one the other history already made and declared, adopted by a side that never
        # touched the path.
        shown = sorted(adopted)
        print("[stale-copy] {} path(s) adopted from {} unchanged on this side since the "
              "merge-base, so not this lane's loss: {}{}".format(
                  len(shown), "{} ({})".format(merge, merge_parent[:9]), ", ".join(shown[:8]),
                  "" if len(shown) <= 8 else " (+{} more)".format(len(shown) - 8)))
    if drops:
        # NAMED, never silent. An exemption nobody can see is a hole, and this is the line that
        # makes a deliberate deletion attributable to the landing that chose it.
        print("[stale-copy] symbol/landing loss DECLARED by --drops for: {}".format(
            ", ".join(sorted(drops))))
    EXTRACT_ROOT.mkdir(parents=True, exist_ok=True)
    checkout = Path(tempfile.mkdtemp(prefix="surgical-land-", dir=str(EXTRACT_ROOT)))
    # Marker written FIRST, before anything else can fail or take long: this is what makes the
    # sweep below (and any concurrent lane's sweep) leave THIS checkout alone.
    (checkout / OWNER_MARKER).write_text(str(os.getpid()))
    _install_signal_handlers()
    _ACTIVE_CHECKOUTS.add(checkout)
    swept = sweep_stale_extracts()
    try:
        materialise(root, checkout, result_tree, parent, paths, swept=swept)
        # RE-DERIVE BEFORE GATING. A derived file merged from two sides can end up internally
        # inconsistent with no conflict for anyone to resolve -- see `rederive_in`. The renderer
        # runs on the extract, which IS the tree the commit creates, and anything it changes is
        # folded back into that tree so the gated bytes and the committed bytes stay identical.
        # MERGES ONLY, and the restriction is the point. On an ordinary pathspec landing the
        # author chose what to commit, and a stale derived artefact is a real defect the gate
        # should make them fix -- re-deriving it silently would smooth over exactly the staleness
        # the consolidation gate exists to surface. A MERGE is different: nobody authored the
        # combination, git did, and the inconsistency it produces has no author to send it back to.
        rederived: list[str] = []
        if merge_parent is not None:
            result_tree, rederived = rederive_in(root, checkout, result_tree)
        if rederived:
            # THE RECEIPT MUST NOT UNDERSTATE THE COMMIT. `files` was computed against the tree
            # BEFORE the re-derive, so leaving it would ship a receipt naming fewer paths than
            # the commit carries -- and `--verify` re-derives that list, so it would red on every
            # landing that repaired anything. Recomputed against the tree actually being committed.
            files = changed_paths(root, parent_tree, result_tree)
            print("[surgical-land] re-derived on merge: {}".format(", ".join(rederived)))
        # THE MESSAGE CHAIN, BEFORE the expensive one. Ordering, not preference: see
        # `run_message_gate`. A landing whose message owes a REUSE record or a `NEXT:` trailer is
        # refused in under a second rather than after a nine-minute chain it was always going to
        # fail at the end of -- and on this box nine minutes is long enough to lose the
        # compare-and-swap race, so the late refusal would cost the re-run as well as the cycle.
        mrc, msg_out, msg_err = run_message_gate(checkout, message, merge_parent=merge_parent)
        if mrc != 0:
            raise LandingRefused(
                "MESSAGE GATE RED (rc={}). This is the `commit-msg` chain -- the REUSE record and "
                "the `NEXT:` trailer -- and NOTHING here says a test failed: the tree was not "
                "even gated yet. Fix the message and re-run; `python3 tools/write_time_gate.py "
                "--explain <new module>` prints the record block with the live index matches "
                "already in it.\n{}".format(mrc, _verdict_excerpt(msg_out, msg_err)))
        # The gate is the window archived run markers have been observed returning to the staging
        # root inside (WORKER_FINDING_ARCHIVED_RUN_MARKERS_RETURN_TO_THE_STAGING_ROOT..._2026-08-20:
        # ten files, one shared mtime, forty seconds before this tool's own reflog entry). This
        # bracket does not prevent that and does not claim a cause; it records the reappearance
        # against THIS landing so the next occurrence names its own window. It cannot fail the
        # landing -- every error inside it is swallowed and the body's exceptions pass through.
        with staging_root_resurrection_watch.bracket(
                root, "surgical-land gate: " + message.splitlines()[0][:80]):
            if prior_green and merge_parent is None:
                print("[surgical-land] re-gating on {}: tests select on what differs from both "
                      "it and the tree gated green as {}; every other check reads the whole "
                      "change.".format(parent[:9], prior_green[:9]), flush=True)
            rc, gate_out, gate_err = run_gate(checkout, hook_rel, gated_tree=gated_tree,
                                              merge_parent=merge_parent,
                                              prior_green=prior_green,
                                              label=message.splitlines()[0][:120])
        tests = _test_summary(gate_out + gate_err)
        if rc != 0:
            raise LandingRefused(
                "GATE RED on the resulting tree (rc={}). This is the tree the commit WOULD "
                "create, not the working tree -- a working tree that passes here means the "
                "unstaged half is what makes it pass.\n{}".format(
                    rc, _verdict_excerpt(gate_out, gate_err)))
    finally:
        shutil.rmtree(checkout, ignore_errors=True)
        _ACTIVE_CHECKOUTS.discard(checkout)
    receipt = build_receipt(parent, result_tree, files, rc, tests, hook_rel,
                            content_sourced=sorted(content or ()), merge_parent=merge_parent,
                            resolved=sorted(resolutions or ()), rederived=rederived,
                            msg_hook_rel=MSG_HOOK_REL, msg_gate_rc=mrc,
                            prior_green=prior_green if merge_parent is None else None)
    return _commit_and_swap(root, result_tree, parent, message + "\n\n" + receipt, files,
                            merge_parent=merge_parent, expected=expected, moved=moved)


# ---------------------------------------------------------------------------------------------
# --verify: the receipt is falsifiable, or it is decoration.
# ---------------------------------------------------------------------------------------------

def parse_receipt(message: str) -> dict | None:
    if RECEIPT_HEADER not in message:
        return None
    block = message.split(RECEIPT_HEADER, 1)[1]
    out: dict = {"paths": []}
    for raw in block.splitlines():
        ln = raw.strip()
        if ln.startswith("- "):
            out["paths"].append(ln[2:].strip())
            continue
        key, _, val = ln.partition(":")
        if key.strip() == "conflicts-resolved":
            out["conflicts_resolved"] = [x.strip() for x in val.split(",") if x.strip()]
            continue
        if key.strip() in ("parent", "tree", "gate-rc", "tests"):
            out[key.strip()] = val.strip()
    return out


def verify(root: Path, commit: str) -> tuple[int, str]:
    """Check a commit against its own receipt. rc 0 consistent, 1 FALSIFIED, 2 no receipt.

    What this can actually catch: a receipt hand-written onto a commit it does not describe.
    The three claims are all independently re-derivable from the object store -- the tree sha,
    the parent sha, and the exact set of files the commit changes -- so a receipt asserting a
    gate run over a different tree or a different path set cannot survive. It does NOT prove the
    gate was green at the time (nothing can, after the fact); it proves the receipt is ABOUT
    this commit, which is what makes the claim falsifiable rather than merely present."""
    message = _git_text(root, "log", "-1", "--format=%B", commit)
    receipt = parse_receipt(message)
    if receipt is None:
        return 2, "no surgical-land receipt on {}".format(commit)
    problems = []
    actual_tree = _git_text(root, "rev-parse", "{}^{{tree}}".format(commit))
    if receipt.get("tree") != actual_tree:
        problems.append("receipt tree {} != actual {}".format(receipt.get("tree"), actual_tree))
    actual_parent = _git_text(root, "rev-parse", "{}^".format(commit))
    if receipt.get("parent") != actual_parent:
        problems.append("receipt parent {} != actual {}".format(
            receipt.get("parent"), actual_parent))
    actual_files = set(changed_paths(root, actual_parent, actual_tree))
    if set(receipt["paths"]) != actual_files:
        problems.append("receipt path set != the {} file(s) the commit changes ({})".format(
            len(actual_files),
            ", ".join(sorted(set(receipt["paths"]) ^ actual_files))[:300]))
    if problems:
        return 1, "RECEIPT FALSIFIED for {}:\n  - {}".format(commit, "\n  - ".join(problems))
    return 0, "receipt consistent for {}: tree {}, {} path(s), gate-rc {}".format(
        commit, actual_tree[:9], len(actual_files), receipt.get("gate-rc"))


def name_the_contested_paths(paths, supplied=None, root=None, out=None) -> list[str]:
    """A refusal on a file another lane is editing IN PLACE looks exactly like a refusal on your
    own bug, and the difference cost two full gate cycles on 2026-09-04 before anyone looked.

    A pathspec stages the WORKING-TREE copy, so their unfinished work is inside the extract that
    was just judged. This says so at the moment of the refusal, because a route nobody is
    pointed at is a route nobody takes -- `--content` was here the whole time and the seat waited
    hours for the other lane instead.

    Advisory only, and swallows everything: a diagnostic that can raise turns a refusal with a
    reason into a traceback without one.
    """
    root = ROOT if root is None else root
    out = sys.stderr if out is None else out
    named = []
    try:
        from tools import isolate_hunks
    except Exception:  # noqa: BLE001
        return named
    for path in paths:
        if supplied and path in supplied:
            continue  # already landed by supplied bytes; not contested by definition
        try:
            base = isolate_hunks.head_lines(path, root=root)
            work = (root / path).read_text().splitlines(keepends=True)
            _ops, groups = isolate_hunks.group_opcodes(base, work)
        except (Exception, SystemExit):  # SystemExit too: head_lines is a CLI helper and raises it
            continue
        if len(groups) > 1:
            named.append(path)
            out.write(
                "[surgical-land] {} carries {} separate hunks against HEAD. If any is another "
                "lane's, it is in the tree that was just gated:\n"
                "    python3 -m tools.isolate_hunks --survey {}\n".format(
                    path, len(groups), path))
    out.flush()
    return named


def build_parser() -> argparse.ArgumentParser:
    """The door's argv, ONE parser: `bounded_landing.dry_run_message_gate` reads a landing's
    message and paths with it before the unit is armed, so the two cannot disagree on the argv."""
    ap = argparse.ArgumentParser(
        prog="surgical_land",
        description="Commit exactly-named paths with the pre-commit gate run against the tree "
                    "the commit would create. Bypass is a wall; this is the legal move.")
    ap.add_argument("-m", "--message", help="commit message (the receipt is appended)")
    ap.add_argument("--verify", metavar="COMMIT",
                    help="check a commit against its own receipt and exit")
    ap.add_argument("--attempts", type=int, default=DEFAULT_ATTEMPTS, metavar="N",
                    help="re-gate against the new base up to N times when HEAD moves under the "
                         "gate (default {}). A RED gate is never retried.".format(
                             DEFAULT_ATTEMPTS))
    ap.add_argument("--content", action="append", default=[], metavar="REPOPATH=SRCFILE",
                    help="commit REPOPATH with the bytes of SRCFILE instead of its working-tree "
                         "copy (repeatable). This is how a file carrying two lanes is landed "
                         "WITHOUT swapping the shared worktree: keep SRCFILE outside the repo. "
                         "REPOPATH must also appear in the positional paths.")
    ap.add_argument("--content-remove", action="append", default=[], metavar="REPOPATH",
                    help="commit REPOPATH as a DELETION without removing it from the working "
                         "tree (repeatable). The mapping's None case.")
    ap.add_argument("--merge", metavar="REF",
                    help="land a MERGE of REF into HEAD instead of a pathspec. The merged tree "
                         "is computed by plumbing (the shared index is never opened, so another "
                         "lane's staged work cannot be swept into it), gated like any other "
                         "resulting tree, and committed with REF as a second parent. Refuses on "
                         "conflict unless every conflicted path is settled with --resolve. Takes "
                         "no paths and no --content.")
    ap.add_argument("--resolve", action="append", default=[], metavar="REPOPATH=SRCFILE",
                    help="settle a CONFLICTED path in a --merge with the bytes of SRCFILE "
                         "(repeatable). Only with --merge, only for paths git itself reports as "
                         "conflicted, and EVERY conflicted path must be given or the merge is "
                         "refused. Keep SRCFILE outside the repo, as with --content: the shared "
                         "worktree is never swapped. The gate still runs on the resulting tree.")
    ap.add_argument("--drops", action="append", default=[], metavar="REPOPATH",
                    help="declare that this landing DELIBERATELY deletes work in REPOPATH, "
                         "exempting it from the stale-copy refusal. Printed on the landing, "
                         "because an exemption nobody can see is a hole rather than a decision.")
    ap.add_argument("paths", nargs="*", help="the exact paths to land")
    return ap


def main(argv: list[str] | None = None) -> int:
    ap = build_parser()
    args = ap.parse_args(argv)
    if args.verify:
        rc, text = verify(ROOT, args.verify)
        print(text)
        return rc
    if not args.message:
        ap.error("-m/--message is required when landing")
    # A LANDING STARTED INSIDE A BOUNDED EXECUTOR TURN RUNS IN A UNIT OF ITS OWN, or the turn's
    # teardown SIGKILLs it mid-gate (22 Nov, twice). None outside a turn: nothing changes.
    from background import bounded_landing
    handed = bounded_landing.hand_off(sys.argv[1:] if argv is None else list(argv))
    if handed is not None:
        return handed

    content: dict[str, bytes | None] = {}
    for spec in args.content:
        repo_path, sep, src = spec.partition("=")
        if not sep or not repo_path or not src:
            ap.error("--content wants REPOPATH=SRCFILE, got {!r}".format(spec))
        try:
            content[repo_path] = Path(src).read_bytes()
        except OSError as exc:
            ap.error("--content source unreadable: {}".format(exc))
    for repo_path in args.content_remove:
        content[repo_path] = None

    resolutions: dict[str, bytes] = {}
    for spec in args.resolve:
        repo_path, sep, src = spec.partition("=")
        if not sep or not repo_path or not src:
            ap.error("--resolve wants REPOPATH=SRCFILE, got {!r}".format(spec))
        # OUTSIDE THE REPO, refused here rather than trusted: a resolution read from inside the
        # working tree reintroduces the swap-and-restore hazard `--content` was built to remove,
        # where a landing that never happened leaves a tree indistinguishable from one that did.
        try:
            resolved = Path(src).resolve()
            resolved.relative_to(ROOT.resolve())
        except ValueError:
            pass
        except OSError as exc:
            ap.error("--resolve source unreadable: {}".format(exc))
        else:
            ap.error("--resolve source {} is INSIDE the repository. Keep the chosen bytes outside "
                     "it, so the shared worktree is never swapped and the only evidence of a "
                     "landing is the commit.".format(src))
        try:
            resolutions[repo_path] = resolved.read_bytes()
        except OSError as exc:
            ap.error("--resolve source unreadable: {}".format(exc))

    def report_lost(attempt: int, exc: BaseMoved) -> None:
        # stderr and FLUSHED: this is the diagnostic that had to be reconstructed from `git log`
        # last time, and a block-buffered pipe is where it would be lost again.
        sys.stderr.write(
            "[surgical-land] attempt {}/{} lost the race: HEAD {} -> {}; re-gating the new "
            "base.\n".format(attempt, args.attempts, exc.parent[:9], exc.observed[:9]))
        sys.stderr.flush()

    try:
        sha = land(ROOT, args.paths, args.message, attempts=args.attempts, on_lost=report_lost,
                   content=content or None, merge=args.merge,
                   resolutions=resolutions or None, drops=frozenset(args.drops))
    except LandingRefused as exc:
        sys.stderr.write("[surgical-land] REFUSED: {}\n".format(exc))
        name_the_contested_paths(args.paths, content)
        return 1
    if args.merge:
        print("[surgical-land] landed MERGE {} ({} into HEAD)".format(sha[:9], args.merge))
    else:
        print("[surgical-land] landed {} ({} path(s))".format(sha[:9], len(args.paths)))
    print("[surgical-land] verify with: python3 -m tools.surgical_land --verify {}".format(
        sha[:9]))
    return 0


if __name__ == "__main__":
    sys.exit(main())

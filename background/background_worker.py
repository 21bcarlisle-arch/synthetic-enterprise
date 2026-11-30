#!/usr/bin/env python3
"""
Synthetic Enterprise — Background Worker
Every 30 minutes: the resource and formation observers, then the leftover
run_complete-marker sweep, then a liveness beat.
Logs all activity to docs/observability/background-worker-log.md

It was also the Qwen task queue (docs/instructions/background-tasks.md run through
`ollama run`) and paused for UK peak hours on the model's account. Both went on
2026-09-27: qwen3:14b was evicted 2026-08-10, and the queue had been empty since.
"""

import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

# Stdlib-only helper (H30) -- safe at module scope, unlike the publish pipeline.
from background import publisher_budget  # noqa: E402
from background.child_diagnostics import child_output_excerpt  # noqa: E402
from background.episode_monotonic import guard_episode  # noqa: E402  (PW4)
from background.episode_prior import load_episode_prior, prior_unreadable  # noqa: E402
from background.live_ledger_guard import guard_live_ledger_write  # noqa: E402

CHECK_INTERVAL_MINUTES = 30
# Mirrors background.process_run_complete.EXIT_LOCK_SKIPPED. Duplicated as a
# literal (rather than imported at module scope) because importing the
# publish pipeline at worker import time drags in the whole reporting stack;
# tests/background/test_background_worker.py pins the two values equal so the
# mirror can never silently drift back into "a skip looks like a success".
EXIT_LOCK_SKIPPED = 75
# Same mirror, same pin, same reason (2026-08-12): a marker another publisher archived between
# this sweep's glob and the subprocess opening it was published by NOBODY here, so it must not
# reach the rc==0 branch below -- that branch logs "Processed" and calls
# _record_marker_published(), PW4's one evidenced close of the zero-progress episode.
EXIT_NOTHING_PUBLISHED = 76
NOT_PUBLISHED_BY_THIS_SWEEP = (EXIT_LOCK_SKIPPED, EXIT_NOTHING_PUBLISHED)
# Same mirror, same pin: the book breached domain invariants no exception covers.
EXIT_DOMAIN_INVARIANT_REFUSED = 82
LOG_FILE = Path("docs/observability/background-worker-log.md")
def log(message: str):
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    entry = f"\n- [{timestamp}] {message}"
    with open(LOG_FILE, "a") as f:
        f.write(entry)
    print(entry)

STAGING_DIR = Path("docs/staging")
DONE_DIR = STAGING_DIR / "done"
# Persistent sweep state (oldest-marker stall counter). Module-level so tests
# can redirect it -- a new real-disk flag that tests do NOT pin leaks into
# every unpinned loader and starts alarming off other tests' fixtures.
SWEEP_STATE_FILE = Path("docs/observability/.run_marker_sweep_state.json")
# Consecutive sweeps with the SAME oldest marker still sitting in staging/
# before the zero-progress alarm fires. The worker loop is 30 min, so this is
# ~1.5h of a retry loop that is provably not retrying.
STALL_ALARM_CYCLES = 3


def _marker_stamp(name: str) -> str | None:
    """`run_complete_20260803T064304Z.md` -> `20260803T064304Z`.

    Returns None for anything that does not parse. FAIL-SAFE DIRECTION (R15):
    an unparseable name is treated as PENDING by every caller, never as
    superseded -- the failure mode of a bad parse must be "we tried to publish
    something we didn't need to", never "we retired a marker nobody published".
    """
    stem = Path(name).stem
    if not stem.startswith("run_complete_"):
        return None
    stamp = stem[len("run_complete_"):]
    return stamp or None


def _newest_published_stamp(done_dir: Path) -> str | None:
    """The newest run that actually PUBLISHED. This is the supersession frontier:
    any marker older than it describes a snapshot already overtaken on every
    published surface.

    IT ASKED THE WRONG QUESTION UNTIL 2026-09-24, and the answer was load-bearing.
    This used to read "the latest run stamp that REACHED THE ARCHIVE", on the
    assumption that a marker only reaches done/ at the end of a completed publish.
    It does not: `process_run_complete` archives the marker BEFORE it commits, on
    purpose, so the archive lands in the same commit as the run it documents. Every
    refused, timed-out and behind-origin publish therefore archives its marker too,
    and the frontier read those as publications. On 2026-09-24 that retired a queued
    snapshot behind run 064310Z -- which was rc=77 `commit_did_not_land` -- and wrote
    into the retired file that a later run "had already completed its publish
    pipeline". The sixty-hour outage's own instrument was agreeing the outage was over.
    So a marker now STATES its outcome and this reads the statement:
    `staging_archive_policy.publish_did_not_land` is the reader, and its docstring
    carries why an UNSTAMPED marker still counts as published (the corpus predates
    the tag, and reading absence as failure reopens the livelock).

    Reads the UNION of done/ and the exhaust tree (AO10 moved ~4,300 markers
    out of done/ into docs/staging/exhaust/<YYYY-MM>/). Globbing done/ alone
    would now return nothing, and a frontier of None classifies every leftover
    marker as PENDING -- republishing a stale snapshot over current figures,
    the exact fidelity regression classify_markers() exists to prevent."""
    from background import staging_archive_policy
    stamps = [
        s for s in (
            _marker_stamp(p.name)
            for p in staging_archive_policy.iter_marker_paths("run_complete_", done_dir=done_dir)
            if not staging_archive_policy.publish_did_not_land(p)
        ) if s
    ]
    return max(stamps) if stamps else None


def classify_markers(markers, newest_published):
    """Split leftover markers into (superseded, pending).

    SUPERSEDED == a strictly LATER run has already been published. Re-running
    the pipeline on such a marker does not "catch up" -- it regenerates
    ANNUAL_REPORT.md, LATEST.md and the whole site FROM A STALE SNAPSHOT,
    overwriting current figures with older ones. That is a fidelity
    regression (R11/R14: every published figure carries its clock; this would
    silently wind the clock backwards), so supersession is a TERMINAL state,
    not a retry state.

    Ordering is lexicographic on the fixed-width UTC stamp, which for this
    format is chronological. Unparseable names sort as pending (see
    _marker_stamp)."""
    superseded, pending = [], []
    for marker in markers:
        stamp = _marker_stamp(marker.name)
        if newest_published and stamp and stamp < newest_published:
            superseded.append(marker)
        else:
            pending.append(marker)
    return superseded, pending


PUBLISH_GATE_STATE_FILE = Path("docs/observability/.publish_gate_state.json")
RUN_OUTPUT_LATEST = Path("docs/reports/run_output_latest.json")
# Avoids every string in staging_archive_policy.RECORD_MARKERS, as the did-not-land note does.
PUBLISH_REARMED_TAG = "<!-- publish-rearmed:"

#: The refusal cause that names a GIT condition, not a red test, so git can re-ask it.
BEHIND_ORIGIN_CAUSE = "behind_origin"


def _origin_is_merged_into_head() -> bool:
    """True only when git says origin/main is an ancestor of HEAD. Any failure reads False."""
    try:
        rc = subprocess.run(["git", "merge-base", "--is-ancestor", "origin/main", "HEAD"],
                            cwd=Path(__file__).resolve().parent.parent,
                            capture_output=True, timeout=30).returncode
    except (OSError, subprocess.SubprocessError):
        return False
    return rc == 0


def refused_marker_to_rearm(done_dir: Path, newest_published: str | None,
                            gate_state: dict | None = None,
                            latest_output: Path | None = None,
                            origin_merged=None) -> tuple[Path | None, str]:
    """`(marker, reason)`: the ONE refused publish this sweep may re-attempt, or `(None, why not)`.

    A refused publish archives its marker into done/ before the commit, so a glob of staging/
    never sees it again. When the red that refused it is later answered at HEAD, nothing
    re-attempted it (13 Oct, 19 Oct: both re-driven by hand). Design and each guard's reason:
    docs/design/PUBLISH_DECOUPLING.md "A REFUSED PUBLISH WHOSE RED IS LATER ANSWERED"."""
    import filecmp

    from background import staging_archive_policy
    if gate_state is None:
        try:
            gate_state = json.loads(PUBLISH_GATE_STATE_FILE.read_text())
        except (OSError, ValueError) as exc:
            return None, f"publish gate state unreadable ({exc})"
    failures = (gate_state or {}).get("failures") or []
    # THE RUN FIRST, THEN ITS OWN REFUSAL. Only a done/ marker whose JSON is still the latest
    # output can be re-attempted, so the refusal that matters is that run's newest one, not
    # whichever run failed last. Keyed to `failures[-1]`, a clean run stayed unpublished while an
    # older, overtaken book kept failing after it (30 Nov: 372beda92f behind 4456eac706).
    latest = latest_output if latest_output is not None else RUN_OUTPUT_LATEST
    candidates = []
    for path in sorted(Path(done_dir).glob("run_complete_*.md"), key=lambda p: p.name,
                       reverse=True):
        try:
            text = path.read_text(errors="replace")
        except OSError:
            continue
        if "\nGit: " not in text or not staging_archive_policy.publish_did_not_land(path):
            continue
        candidates.append((path, text))
    if not candidates:
        return None, "no did-not-land marker is archived in done/"
    marker = text = None
    for path, body in candidates:
        run_json = next((Path(line[6:].strip()) for line in body.splitlines()
                         if line.startswith("JSON: ")), None)
        try:
            if run_json and filecmp.cmp(run_json, latest, shallow=False):
                marker, text = path, body
                break
        except OSError:
            continue
    if marker is None:
        return None, (f"{latest.name} is no longer any did-not-land marker's run output, so "
                      f"a re-attempt would publish a mix of two runs")
    git_hash = next(line[5:].strip() for line in text.splitlines() if line.startswith("Git: "))
    own = [f for f in failures if f.get("git_hash") == git_hash]
    # The gate state keeps one hour of refusals, so an hour on it no longer names this run however
    # clean it is (30 Nov 23:10Z, 372beda92f). The marker's own newest stamp outlives the window.
    last = own[-1] if own else _marker_refusal(text)
    if last is None:
        return None, (f"no recorded refusal names {git_hash}, {marker.name}'s run, and its "
                      f"own stamp is unreadable")
    # A `behind_origin` refusal cites no test, so its citation can never read 'dead' and a clean
    # run refused only for the fork stayed unpublished after the fork closed (30 Nov: 372beda92f
    # held while the sweep retried an older run the store fix could not rescue). Git re-asks it.
    behind_answered = (last.get("cause") == BEHIND_ORIGIN_CAUSE
                       and (origin_merged or _origin_is_merged_into_head)())
    if last.get("citation_at_head") != "dead" and not behind_answered:
        return None, (f"the last refusal's citation reads {last.get('citation_at_head')!r} at "
                      f"HEAD, not 'dead' -- its red is not shown answered"
                      + (" (it was behind origin, and HEAD still does not carry origin/main)"
                         if last.get("cause") == BEHIND_ORIGIN_CAUSE else ""))
    landed, failed_at = gate_state.get("last_landed_publish"), last.get("ts")
    if landed is not None and (failed_at is None or float(landed) >= float(failed_at)):
        return None, "a publish has landed since the last refusal, so nothing is owed"
    stamp = _marker_stamp(marker.name)
    if not stamp or (newest_published and stamp <= newest_published):
        return None, f"{marker.name} is overtaken by published run {newest_published}"
    # ONCE PER REFUSAL, not once per marker. A re-attempt that fails records a newer refusal,
    # which must itself be answered before this passes again, so the livelock stays closed.
    if any(_rearm_time(line) >= float(failed_at or 0)
           for line in text.splitlines() if line.startswith(PUBLISH_REARMED_TAG)):
        return None, f"{marker.name} was already re-attempted once since its last refusal"
    return marker, f"{marker.name}'s refusal (git {git_hash}) now reads dead at HEAD"


PUBLISH_OFFERED_TAG = "<!-- publish-offered-at-window:"


def held_marker_to_offer(done_dir: Path, window: dict | None = None,
                         latest_output: Path | None = None) -> tuple[Path | None, str]:
    """`(marker, reason)`: the HELD run to offer the publisher now the window is open, or None.

    A run finishing mid-week is held and archived, and nothing offered it again at Mon 04:00:
    all four 904a091f7b runs of 24-25 Oct. Called only when staging/ holds no marker. Design:
    docs/design/PUBLISH_DECOUPLING.md "A HELD RUN WHEN THE WEEKLY WINDOW OPENS"."""
    import filecmp

    from background import staging_archive_policy
    # done/ alone, as the re-arm reads it: the hold archives there. The exhaust sweep is a hand-run
    # CLI with no age rule, so a held marker it moved before the window would not be offered.
    names = {p.name: p for p in Path(done_dir).glob("run_complete_*.md")}
    if not names:
        return None, "no run_complete marker is archived in done/"
    marker = names[max(names)]
    if not staging_archive_policy.publish_was_held(marker):
        return None, f"the newest marker {marker.name} was not held by the weekly window"
    try:
        text = marker.read_text(errors="replace")
    except OSError as exc:
        return None, f"{marker.name} unreadable ({exc})"
    if PUBLISH_OFFERED_TAG in text:
        return None, f"{marker.name} was already offered once at the window"
    if window is None:
        from background import publish_freshness
        window = publish_freshness.content_publish_window()
    if not window.get("open"):
        return None, f"the weekly window is closed: {window.get('reason')}"
    run_json = next((Path(line[6:].strip()) for line in text.splitlines()
                     if line.startswith("JSON: ")), None)
    latest = latest_output if latest_output is not None else RUN_OUTPUT_LATEST
    try:
        same = bool(run_json) and filecmp.cmp(run_json, latest, shallow=False)
    except OSError:
        same = False
    if not same:
        return None, (f"{latest.name} is no longer {marker.name}'s run output ({run_json}), so "
                      f"offering it would publish a mix of two runs")
    return marker, f"{marker.name} was held mid-week and the window is open: {window.get('reason')}"


def _stamp_offered(marker: Path) -> None:
    with open(marker, "a") as fh:
        fh.write(f"\n{PUBLISH_OFFERED_TAG} at={datetime.now(timezone.utc).isoformat()} -->\n"
                 "Offered once by background_worker.process_leftover_run_markers when the "
                 "weekly window opened with no marker pending.\n")


def _marker_refusal(text: str) -> dict | None:
    """The marker's newest did-not-land stamp, read as a gate-state refusal row, or None.

    It carries no citation, so only a cause git can re-ask (`behind_origin`) can pass on it."""
    from background.staging_archive_policy import PUBLISH_DID_NOT_LAND_TAG
    stamps = [line for line in text.splitlines() if line.startswith(PUBLISH_DID_NOT_LAND_TAG)]
    if not stamps:
        return None
    reason = stamps[-1].split("reason=", 1)[-1].split()[0] if "reason=" in stamps[-1] else None
    at = _rearm_time(stamps[-1])
    if at == float("inf"):
        return None
    return {"cause": reason, "ts": at, "citation_at_head": "not_established"}


def _rearm_time(tag_line: str) -> float:
    """Epoch seconds of a re-arm tag; an unreadable stamp reads as the far future (fail closed)."""
    try:
        return datetime.fromisoformat(tag_line.split("at=", 1)[1].split()[0]).timestamp()
    except (IndexError, ValueError):
        return float("inf")


def _stamp_rearmed(marker: Path) -> None:
    with open(marker, "a") as fh:
        fh.write(f"\n{PUBLISH_REARMED_TAG} at={datetime.now(timezone.utc).isoformat()} -->\n"
                 "Re-attempted once by background_worker.process_leftover_run_markers, because "
                 "the red that refused it read dead at HEAD.\n")


#: A REFUSED BOOK IS REGRADED ONLY WHEN SOMETHING ITS GRADE READS HAS CHANGED (2026-11-17,
#: docs/staging/done/WORKER_FINDING_A_DOMAIN_INVARIANT_REFUSED_BOOK_IS_REGRADED_EVERY_CYCLE_...).
#: The book's run output never changes; its grade can move only through the code that derives the
#: ledger and customer pages from it, the runner, the invariants or the exceptions register. The
#: f7e17b1316 book was regraded 40 times in a day on unchanged inputs, each a ~14-minute regen and
#: each counted as a new wedge failure. A path missed here would hold a fixable book back, so the
#: list is broad, and REGRADE_AT_LEAST_EVERY_SECONDS bounds what a miss can cost.
DOMAIN_INVARIANT_REFUSED_TAG = "<!-- domain-invariant-refused:"
GRADER_INPUT_PATHS = ("company", "saas", "simulation", "sim", "tools",
                      "background/process_run_complete.py",
                      "docs/design/DOMAIN_INVARIANTS.yaml",
                      "docs/design/DOMAIN_INVARIANT_EXCEPTIONS.yaml")
#: Ops cadence, not a domain value: four regrades a day at most on unchanged inputs.
REGRADE_AT_LEAST_EVERY_SECONDS = 6 * 3600


def grader_input_fingerprint(repo: Path | None = None) -> str | None:
    """A hash of the committed trees, uncommitted edits and untracked names under
    GRADER_INPUT_PATHS, or None when git cannot say (None never matches, so the book is regraded)."""
    import hashlib
    repo = repo or Path(__file__).resolve().parent.parent
    digest = hashlib.sha256()
    for argv in (["git", "rev-parse", *(f"HEAD:{p}" for p in GRADER_INPUT_PATHS)],
                 ["git", "diff", "HEAD", "--", *GRADER_INPUT_PATHS],
                 ["git", "ls-files", "--others", "--exclude-standard", "--", *GRADER_INPUT_PATHS]):
        try:
            out = subprocess.run(argv, cwd=str(repo), capture_output=True, timeout=120, check=True)
            digest.update(out.stdout)
        except Exception:  # noqa: BLE001 -- a fingerprint not taken only costs a regrade
            return None
    return digest.hexdigest()[:16]


def _stamp_domain_invariant_refused(marker: Path, fingerprint: str | None) -> None:
    if fingerprint is None:
        return
    try:
        with open(marker, "a") as fh:
            fh.write(f"\n{DOMAIN_INVARIANT_REFUSED_TAG} fingerprint={fingerprint} "
                     f"at={datetime.now(timezone.utc).isoformat()} -->\n")
    except OSError as exc:
        log(f"Could not stamp the refusal on {marker.name} ({exc}); it will be regraded")


def unchanged_refusal(marker: Path, fingerprint: str | None,
                      now: datetime | None = None) -> str | None:
    """Why this marker's book need not be regraded, or None when it must be."""
    if fingerprint is None:
        return None
    try:
        text = marker.read_text()
    except OSError:
        return None
    at = text.rfind(DOMAIN_INVARIANT_REFUSED_TAG)
    if at < 0:
        return None
    fields = {}
    for token in text[at + len(DOMAIN_INVARIANT_REFUSED_TAG):].split("-->", 1)[0].split():
        key, sep, value = token.partition("=")
        if sep:
            fields[key] = value
    if fields.get("fingerprint") != fingerprint:
        return None
    try:
        refused_at = datetime.fromisoformat(fields["at"])
    except (KeyError, ValueError):
        return None
    age = ((now or datetime.now(timezone.utc)) - refused_at).total_seconds()
    if age >= REGRADE_AT_LEAST_EVERY_SECONDS:
        return None
    return (f"its book was refused by the domain-invariant gate {age / 60:.0f} min ago and "
            f"nothing the grade reads has changed since (grader inputs {fingerprint}); "
            f"regraded when they change, or after {REGRADE_AT_LEAST_EVERY_SECONDS // 3600}h")


def overtaken_refused_book(marker: Path, done_dir: Path,
                           latest_output: Path | None = None) -> str | None:
    """The newer run that overtakes this domain-invariant-refused book, or None.

    classify_markers retires a marker only behind a PUBLISHED run, so a refused book stayed queued
    after a newer run became the latest output, and was regraded and refused on every tools/ commit
    (30 Nov: 4456eac706, after 372beda92f carried the weather store its legs lacked). The queue is
    a stack, so the newer run dominates however its own publish went; the older book is not owed."""
    import filecmp
    stamp = _marker_stamp(marker.name)
    try:
        text = marker.read_text(errors="replace")
    except OSError:
        return None
    if not stamp or DOMAIN_INVARIANT_REFUSED_TAG not in text:
        return None
    latest = latest_output if latest_output is not None else RUN_OUTPUT_LATEST
    for newer in sorted(Path(done_dir).glob("run_complete_*.md"), key=lambda p: p.name,
                        reverse=True):
        newer_stamp = _marker_stamp(newer.name)
        if not newer_stamp or newer_stamp <= stamp:
            break
        try:
            run_json = next((Path(line[6:].strip()) for line in newer.read_text(
                errors="replace").splitlines() if line.startswith("JSON: ")), None)
            if run_json and filecmp.cmp(run_json, latest, shallow=False):
                return newer.name
        except OSError:
            continue
    return None


def retire_overtaken_refused_book(marker: Path, newer: str, done_dir: Path) -> bool:
    try:
        done_dir.mkdir(parents=True, exist_ok=True)
        with open(marker, "a") as fh:
            fh.write("\n\n## Overtaken while refused (not published)\n\n"
                     f"Retired by background_worker.process_leftover_run_markers() at "
                     f"{datetime.now(timezone.utc).isoformat()}. The domain-invariant gate refused "
                     f"this book, and a newer run ({newer}) is now the latest run output, so the "
                     f"newer run is the one owed a publish. No publish was performed.\n")
        marker.rename(done_dir / marker.name)
        return True
    except OSError as exc:
        log(f"Could not retire overtaken refused marker {marker.name}: {exc}")
        return False


def retire_superseded_marker(marker: Path, newest_published: str, done_dir: Path) -> bool:
    """Move a superseded marker to done/ with the reason RECORDED IN THE FILE.

    R10 forbids closing the backlog defect by DELETING the backlog. This does
    not delete: the marker keeps its content and gains an explicit
    superseded-by stamp, so an auditor reading done/ can see exactly why this
    run was never published and which run overtook it."""
    try:
        done_dir.mkdir(parents=True, exist_ok=True)
        note = (
            "\n\n## Superseded (not published)\n\n"
            f"Retired by background_worker.process_leftover_run_markers() at "
            f"{datetime.now(timezone.utc).isoformat()}.\n"
            f"A strictly later run ({newest_published}) had already completed its publish "
            f"pipeline, so this snapshot was overtaken on every published surface before "
            f"this marker could be processed. Re-running the pipeline here would have "
            f"republished stale figures over current ones. No publish was performed.\n"
        )
        with open(marker, "a") as fh:
            fh.write(note)
        marker.rename(done_dir / marker.name)
        return True
    except Exception as exc:
        log(f"Could not retire superseded marker {marker.name}: {exc}")
        return False


def _load_sweep_state() -> dict:
    return _load_sweep_state_classified()[0]


def _load_sweep_state_classified() -> tuple[dict, str]:
    """`(state, verdict)` -- ABSENT and UNREADABLE are opposite facts (background/episode_prior.py).

    The bare `except Exception: return {}` here answered a truncated state file exactly as it
    answered no state file, so an eight-cycle zero-progress episode restarted at 1 whenever this
    file could not be read; and `null`/`[1, 2, 3]` PARSE, so they left through a `-> dict`
    annotation and raised AttributeError at `state.get("cycles")` below."""
    return load_episode_prior(SWEEP_STATE_FILE)


def _save_sweep_state(state: dict):
    try:
        SWEEP_STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
        guard_live_ledger_write(SWEEP_STATE_FILE, writer="background_worker._save_sweep_state").write_text(json.dumps(state, indent=2))
    except Exception as exc:
        log(f"Could not persist run-marker sweep state: {exc}")


def _remember_oldest_outcome(name: str, rc: int) -> None:
    """Persist the last publisher outcome for the OLDEST pending marker (EPISODE4 item 2).

    Kept deliberately small and defensive: this only feeds an alarm's wording, so a failure to
    record it must never disturb the sweep it is observing."""
    label = {0: "rc=0 (published)",
             EXIT_LOCK_SKIPPED: f"rc={EXIT_LOCK_SKIPPED} (lock-skipped, not attempted)",
             # Without its own entry a duplicate fell into the default below and was reported to
             # the alarm as "publisher ran and FAILED", which is the opposite of what happened.
             EXIT_NOTHING_PUBLISHED: f"rc={EXIT_NOTHING_PUBLISHED} (nothing published — a "
                                     "duplicate, or held for the weekly Monday window)",
             }.get(rc, f"rc={rc} (publisher ran and FAILED — a red publish gate "
                       "looks exactly like this)")
    try:
        state = _load_sweep_state()
        state["last_outcome"] = f"{label} at {datetime.now(timezone.utc):%H:%M}Z"
        state["last_outcome_marker"] = name
        _save_sweep_state(state)
    except Exception as exc:  # noqa: BLE001 -- an observer must never break the observed
        log(f"Could not record sweep outcome for {name}: {exc}")


SWEEP_STREAK_FIELDS = ("cycles",)   # PW4 -- the zero-progress episode counter


def _record_marker_published(name: str) -> None:
    """PW4 -- THE CLOSE CONDITION for the sweep's zero-progress episode: a marker was PUBLISHED.

    `cycles` counts consecutive zero-progress sweeps and `_check_zero_progress` writes the
    counter its own alarm reads, so the census flags it as self-clearing. Its close used to be
    implicit and wrong: "the oldest marker's NAME changed". A superseded marker is retired by a
    rename that needs no run lock and cannot be lock-skipped -- it drains the queue whether or
    not the publish path works -- so a retirement changed `oldest` and silently reset the count
    on a stall that was still running.

    THE CONDITION: a publisher invocation returned rc == 0. That is the return code of a
    subprocess, read at the one site that sees it, and is independent of
    `.run_marker_sweep_state.json` by construction (R15 anti-tautology).

    This is the ONLY close besides an empty queue. It is deliberately narrower than "the backlog
    shrank": the alarm's claim is that the PUBLISH PATH is not moving, and only a publish
    refutes it."""
    try:
        state = _load_sweep_state()
        if not state.get("cycles") and not state.get("stalled_on"):
            return                      # no open episode to close
        closed = guard_episode(state, dict(state, cycles=0, oldest=None, stalled_on=None),
                               streak_fields=SWEEP_STREAK_FIELDS, episode_closed=True)
        _save_sweep_state(closed)
        log(f"Run-marker sweep: zero-progress episode CLOSED — {name} published (rc=0)")
    except Exception as exc:  # noqa: BLE001 -- an observer must never break the observed
        log(f"Could not close the sweep zero-progress episode for {name}: {exc}")


def _check_zero_progress(pending):
    """A retry loop that has NEVER succeeded is an ALARM, not a log line.

    THE DEFECT THIS CLOSES (2026-08-03, atom OPS_run_marker_sweep_livelock):
    the sweep logged `Lock-skipped ... will retry next cycle` 404 times per
    cycle, for days. That is the vocabulary of a healthy transient queue, and
    it is indistinguishable in the log from progress -- so a permanent total
    failure read as a working retry. FAIL-SILENT, exactly the R15 pattern.

    The signal is the OLDEST pending marker: if the same marker is still the
    oldest N sweeps running, nothing is draining, whatever the per-marker log
    lines say. R5: fires ONCE on the transition into the stalled state and
    stays quiet until the oldest marker actually changes."""
    state, prior = _load_sweep_state_classified()
    lost = prior_unreadable(prior)
    oldest = pending[0].name if pending else None
    if oldest is None:
        if state.get("stalled_on"):
            log("Run-marker sweep: backlog cleared — zero-progress alarm reset")
        # PW4: an EMPTY queue is an evidenced close -- the same independent signal the publish
        # gate's own episode uses (pending_run_complete_markers() == 0). The thing the alarm
        # measures no longer exists, so there is no episode left to shorten.
        _save_sweep_state({})
        return False
    # PW4: the episode does NOT close because `oldest` changed. A superseded marker being
    # RETIRED (a rename to done/, which needs no run lock and so happens whether or not
    # publishing works at all) changes `oldest` without a single marker having been published --
    # and that reset the counter this alarm reads, so a persistent publish stall paged as a
    # first occurrence. The ONLY close is _record_marker_published(), written at the site that
    # sees rc == 0.
    cycles = int(state.get("cycles", 0)) + 1
    guarded = guard_episode(state, {"cycles": cycles}, streak_fields=SWEEP_STREAK_FIELDS,
                            episode_closed=False)
    cycles = guarded["cycles"]
    # R5 keyed on the EPISODE, not on the oldest marker's name: once alarmed, stay quiet until
    # the episode genuinely closes. Keying on `oldest` meant a retirement -- which does not close
    # the episode -- would re-fire the page on an unchanged status.
    already_alarmed = bool(state.get("stalled_on"))
    fire = cycles >= STALL_ALARM_CYCLES and not already_alarmed
    # PRESERVE the observed outcome across the save. This used to replace the whole state dict,
    # which silently dropped `last_outcome`/`last_outcome_marker` every cycle -- the alarm only
    # still read them because it holds the pre-save `state`. That fragility is a defect in its
    # own right (it made the retry property untestable), so the fields are carried explicitly.
    _save_sweep_state({
        "oldest": oldest, "cycles": cycles,
        "stalled_on": oldest if (fire or already_alarmed) else None,
        "last_outcome": state.get("last_outcome"),
        "last_outcome_marker": state.get("last_outcome_marker"),
        # ABSENT vs PRESENT-BUT-UNREADABLE (2026-09-04). Both used to arrive here as `{}` and both
        # wrote `cycles: 1`. They are opposite facts: with no file on disk nothing was ever
        # recorded and 1 is the truth; with a truncated one an episode of unknown length just lost
        # its memory and 1 is a FLOOR. The counter cannot be recovered -- but the alarm reading it
        # for severity can at least be told the difference, which it could not before.
        "prior_unreadable": lost,
    })
    if fire:
        # R9 APPLIED TO A CONTROL (EPISODE4 item 2, 2026-08-09). This alarm used to end
        # "The publish retry loop is not retrying — treat 'will retry next cycle' as FALSE."
        # That is an INFERENCE, and on 2026-08-09 it was measurably WRONG: the oldest marker
        # was attempted at 14:01 (rc=1) and again at 14:54 (rc=1), straddling this alarm's own
        # 14:48 firing. The loop retried exactly as promised; the retries FAILED, because the
        # publish gate was red on a stale derived artefact. Zero progress and "not retrying"
        # are different claims, and this detector can only observe the first.
        #
        # The cost of asserting the wrong one is not cosmetic: it sent the diagnosis at a
        # retry-loop bug that does not exist while the real cause sat one line above in the
        # same log, as `rc=1`. So the alarm now reports WHAT IT SAW (no progress, and the last
        # recorded publisher outcome, which it does have) and names the gate as where to look.
        # Same defect class as the ghost-pusher tripwire: a verdict that is an inference rather
        # than an observation.
        last = state.get("last_outcome") or _load_sweep_state().get("last_outcome")
        cause = (f" Last publisher outcome for it: {last}." if last
                 else " No publisher outcome recorded yet for it.")
        msg = (
            f"[ACTION NEEDED] Run-marker sweep has made ZERO progress for {cycles} "
            f"consecutive cycles: {oldest} is still the oldest of {len(pending)} pending "
            f"run_complete marker(s).{cause} The sweep IS re-attempting every pending marker "
            f"each cycle (unconditional glob) — so this is the publish path failing, not the "
            f"retry loop stopping. Look at the publish gate's blocking test in "
            f"docs/observability/sim-runner-log.md, not at the sweep."
        )
        log(msg)
        try:
            # Pages through the ONE contract (G-N2: an untyped page is forbidden).
            # No transition_key: this call site already owns its own transition
            # suppression via the `stalled_on`/`already_alarmed` sweep state above,
            # and keying it again would suppress the retry that block depends on.
            from background.notify import notify
            notify(msg, kind="real_alarm")
        except Exception as exc:
            # An unavailable checker is a FAILED check, not a passed one (R15
            # FAIL-SILENT). The alarm still lands in the worker log above, and
            # we do NOT record it as alarmed, so the next cycle retries the send.
            log(f"Zero-progress alarm NTFY failed (alarm stands, will re-send): {exc}")
            state = _load_sweep_state()
            state["stalled_on"] = None
            _save_sweep_state(state)
    return fire


def beat_liveness() -> bool:
    """Publish the liveness surface, whether or not any content published. Returns True iff a
    fresh liveness commit reached origin.

    LIVENESS IS NOW ITS OWN JOB, AND THIS LANDS BEFORE THE CADENCE SLOWS. Director, 2026-09-04:
    *"The publish path has been our best liveness signal — when the site stops we know something is
    wrong — so give that job to something else before you slow it down."* The site is moving to a
    WEEKLY content cadence, and the moment it does, "the site stopped" stops meaning anything: six
    days in seven it is correct.

    THE MECHANISM ALREADY EXISTED AND WAS WIRED TO THE WRONG THING. `process_run_complete.
    _refresh_published_liveness_on_skip` publishes ONLY `LIVENESS_SURFACE_FILES` — a heartbeat and
    the agent status, no figures — and was built for exactly this separation (Fault#1, 2026-07-25:
    "an unchanged-output night froze the live-site heartbeat ~4h though the machine was healthy").
    But it could only ever run INSIDE a publish cycle, so it inherited the cadence it exists to be
    independent of. Here it runs every worker cycle (~30 min) with no content publish required.

    Cheap by construction: two small files, its own `_liveness_due()` throttle, and since
    2026-10-04 no commit on main at all -- it writes the private ops repo and the public `liveness`
    branch (see `process_run_complete.LIVENESS_BRANCH`). Wrapped, because a liveness beat may never
    take the sweep down — it is a passenger.
    """
    try:
        from background import process_run_complete as _prc
        if _prc._refresh_published_liveness_on_skip(_prc._head_sha() or "unknown"):
            log("Liveness heartbeat published (content cadence is weekly; this is the signal that "
                "the machine is alive between publishes)")
            return True
    except Exception as exc:  # noqa: BLE001 -- a passenger, never a gate on the sweep
        log(f"Liveness heartbeat skipped (non-fatal): {exc}")
    return False


def process_leftover_run_markers():
    """Process any run_complete_*.md markers that process_run_complete.py left behind.

    UNDOCUMENTED COUPLING, now documented (2026-07-13, director-flagged): this
    function is the ENTIRE real safety net for a marker that
    `background/sim_runner.py` itself skipped -- sim_runner.py only ever
    passes process_run_complete.py the ONE marker it just wrote each
    iteration, and process_run_complete.py's own lock-skip path returns
    EXIT_LOCK_SKIPPED (75) without touching the marker, so a marker
    left behind because another instance was already running is NEVER
    retried by sim_runner.py itself. This function's own unconditional glob
    of every `run_complete_*.md` still in staging/ -- called at the TOP of
    background_worker.py's main loop, every cycle, "regardless of peak
    hours" per that call site's own comment -- is what actually keeps the
    promise the skip-path's own log line makes ("will be picked up... next
    cycle"). If this function is ever removed, disabled, or made
    conditional, a lock-skipped marker becomes permanently orphaned with no
    other mechanism to rescue it -- see tests/background/
    test_background_worker.py's own test asserting this glob is genuinely
    unconditional (not gated behind queue state, peak-hours, or any other
    check) for the regression guard on this exact property."""
    markers = sorted(STAGING_DIR.glob("run_complete_*.md"))
    done_dir = STAGING_DIR / "done"
    newest_published = _newest_published_stamp(done_dir)
    # The refused publish whose red was later answered sits in done/, out of the glob above.
    # It joins the population as a done/ path, which the publisher accepts as it is.
    rearm, why = refused_marker_to_rearm(done_dir, newest_published)
    if rearm is not None:
        log(f"Re-arming a refused publish: {why}")
        markers = sorted(markers + [rearm], key=lambda p: p.name)
    offer = None
    if not markers:
        offer, why = held_marker_to_offer(done_dir)
        if offer is not None:
            log(f"Offering a held run at the weekly window: {why}")
            markers = [offer]
    if not markers:
        _check_zero_progress([])
        return

    # THE GLOB STAYS UNCONDITIONAL (see docstring above) -- every leftover
    # marker is still collected and still DISPOSED every cycle. What changed
    # (2026-08-03, OPS_run_marker_sweep_livelock) is that disposal now has a
    # terminal state other than "published": a marker a later published run
    # has already overtaken is RETIRED, not retried forever. Retiring is a
    # rename, not a pipeline run, so it needs no run lock and cannot be
    # lock-skipped -- which is what turned this sweep into a livelock.
    superseded, pending = classify_markers(markers, newest_published)

    if superseded:
        retired = sum(
            1 for m in superseded
            if retire_superseded_marker(m, newest_published, done_dir)
        )
        log(f"Retired {retired}/{len(superseded)} superseded run_complete marker(s) "
            f"— overtaken by published run {newest_published}, not republished")

    for marker in [m for m in pending if m.parent == STAGING_DIR]:
        newer = overtaken_refused_book(marker, done_dir)
        if newer and retire_overtaken_refused_book(marker, newer, done_dir):
            log(f"Retired {marker.name}: its book was refused by the domain invariants and "
                f"{newer} is now the latest run output")
            pending.remove(marker)

    _check_zero_progress(pending)

    if not pending:
        return
    # DRAIN-SUPERSESSION (OPS3, 2026-08-14). `pending` is ascending and this loop used to walk
    # it OLDEST-FIRST. That is the fidelity regression classify_markers() exists to prevent,
    # reached from the other side: supersession was only ever computed against what had ALREADY
    # published, never against the marker about to publish, so a marker that no completed run
    # had yet overtaken was "pending" however stale it was. With one publisher cycle costing up
    # to _publisher_deadline_seconds() against a sim_runner minting a marker every ~10 min, the
    # queue GROWS, and the snapshot the pipeline publishes is the one at the BACK of it —
    # measured 2026-08-14 19:22Z: 102 pending, publisher chewing 20260814T090117Z while
    # 20260814T183636Z sat unpublished, i.e. the figures about to be published were 9.5h stale.
    # Publishing that overwrites current figures with older ones — winding the clock backwards,
    # which classify_markers' own docstring calls a fidelity regression under R11/R14.
    #
    # The queue is a STACK, not a FIFO: every marker describes the SAME thing (the state of the
    # world after a run), so the newest strictly dominates and the older ones carry nothing it
    # lacks. Publish the newest; the rest are superseded BY IT, retired naming it.
    order = list(reversed(pending))
    log(f"Found {len(pending)} leftover run_complete marker(s) — processing newest-first "
        f"({order[0].name} first of {len(order)})")
    processor = Path(__file__).parent / "process_run_complete.py"
    for position, marker in enumerate(order):
        if marker == rearm:
            _stamp_rearmed(marker)   # before the call: a re-attempt that fails is not re-queued
        elif marker == offer:
            _stamp_offered(marker)   # the same once-only rule
        fingerprint = grader_input_fingerprint()
        unchanged = unchanged_refusal(marker, fingerprint)
        if unchanged is not None:
            # Not attempted, so no gate outcome is recorded and the backlog stays as it is. The
            # sweep stops as it does after a failed frontier: walking on publishes staler books.
            log(f"Not regrading {marker.name}: {unchanged}")
            return
        try:
            result = subprocess.run(
                [sys.executable, str(processor), str(marker)],
                cwd=str(Path(__file__).resolve().parent.parent),
                # NOT A NUMBER OF OUR OWN (2026-08-10). This was an independent `timeout=900`
                # and it drifted below the budget of the very process it wraps: the publisher's
                # gate alone may legitimately run to GATE_SUITE_TIMEOUT_SECONDS (2600s, derived
                # against the cold HEAD-checkout subject), so every cold cycle was killed here
                # at 900s before the gate could return a verdict. Observed 17:44Z on 2026-08-10:
                # 95 markers pending, 142 recorded "failures", and the blocking test they were
                # blamed on passing at HEAD. A wrapper bound below the work it wraps decides the
                # inner gate's verdict by stopwatch. Importing the publisher's own declared
                # budget is what stops the pair drifting again -- re-deriving the gate's bound
                # now moves this one with it, which no comment could guarantee.
                timeout=_publisher_deadline_seconds(),
                # H30 (2026-08-08): this sweep is the SAFETY NET for every skipped
                # marker, so "Failed to process (rc=N)" with no payload is the one
                # log line a backlog diagnosis starts from. Capture what the
                # publisher actually said.
                #
                # BOTH STREAMS (2026-08-21). This captured stderr ALONE for thirteen
                # days, and the publisher does not refuse on stderr: every verdict
                # `process_run_complete.log()` issues goes to **stdout**. So all 46
                # refusals across the 32-hour wedge of 2026-08-20/21 logged the same
                # four lines of pytensor/SyntaxWarning noise and never once named the
                # cause -- which was, in the end, one line the publisher had printed
                # every cycle ("Fast test suite timed out"). The comment above claimed
                # this capture existed; only half of it did.
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
        except subprocess.TimeoutExpired as exc:
            # UNCAUGHT, THIS ABORTED THE WHOLE SWEEP -- the identical defect this project
            # already fixed one layer DOWN, for the same reason, in the same words
            # (process_run_complete.git_commit_push's own TimeoutExpired handler, and
            # CLAUDE.md's standing learning "sim_runner TimeoutExpired must be caught").
            # The exception propagated out of this loop to main()'s catch-all, so ONE slow
            # marker abandoned all 94 behind it, and -- worse -- skipped the three lines
            # below it: the oldest-outcome memory, the failure log, and the wedge detector.
            # A kill therefore reached the detector as NOTHING, while the detector's own
            # docstring claims it sees "OOM SIGKILL rc=-9". It sees return codes; a timeout
            # kill has none. Fail-silent (R15), and it is why a 27h wedge kept naming a test
            # that passes.
            log(f"TIMED OUT processing {marker.name} after {_publisher_deadline_seconds()}s "
                f"— the publisher outran the deadline this sweep puts on it. NOT a test "
                f"failure: the gate it was running never returned a verdict. Marker left "
                f"pending; continuing to the next one. What it had written before the kill:\n"
                + child_output_excerpt(getattr(exc, "stdout", None),
                                       getattr(exc, "stderr", None)))
            if position == 0:
                _remember_oldest_outcome(marker.name, None)
            # rc=None, kind stated: a deadline kill produces no return code, and inventing
            # one would launder a stopwatch into evidence about the tests.
            _record_publish_gate_outcome(marker, None, kind="deadline_kill")
            continue
        # EPISODE4 item 2: remember what actually happened to the OLDEST pending marker, so the
        # zero-progress alarm can report an observed cause instead of inferring one. Written
        # here (not in the alarm) because this is the only place that sees the return code.
        if position == 0:
            _remember_oldest_outcome(marker.name, result.returncode)
        if result.returncode == EXIT_DOMAIN_INVARIANT_REFUSED:
            # The inputs as they stood when this grade began: an edit landing mid-run differs.
            _stamp_domain_invariant_refused(marker, fingerprint)
        if result.returncode == EXIT_LOCK_SKIPPED:
            # NOT processed -- another instance holds the run lock and the
            # marker is untouched. Saying "Processed" here was a false claim in
            # the worker log (it is what a reader sees first when diagnosing a
            # backlog) as well as a false success to the wedge detector.
            log(f"Lock-skipped {marker.name} (another instance holds the run "
                f"lock) — still pending, will retry next cycle")
        elif result.returncode == EXIT_NOTHING_PUBLISHED:
            # NOT published by this sweep -- a concurrent publisher had already archived it.
            # Visible in the log (a silent outcome would be its own defect) but NOT progress:
            # the marker leaving the backlog is somebody else's act, not evidence that this
            # sweep is moving, so it must not close the zero-progress episode.
            log(f"Nothing published for {marker.name} by this sweep — already archived by "
                f"another publisher, or held for the weekly Monday publish window")
        elif result.returncode == 0:
            log(f"Processed {marker.name}")
            # PW4: the ONE evidenced close of the zero-progress episode (see
            # _record_marker_published) -- written here because this is the only place that sees
            # a publish actually succeed.
            _record_marker_published(marker.name)
            # DRAIN-SUPERSESSION (OPS3). This marker just completed its publish pipeline, so
            # every marker still queued behind it is -- by the ordering above -- STRICTLY OLDER
            # and now genuinely overtaken on every published surface. That is the same terminal
            # state classify_markers() assigns, on the same evidence (a later run published);
            # the only thing that was missing is that the frontier is read once at the TOP of
            # the sweep, so a run published by THIS sweep never retired anything until the next
            # one. Retiring them here is what makes the backlog drain in one cycle instead of
            # one-marker-per-cycle against an arrival rate that outruns it.
            #
            # NOT a bulk-archive (R10): each is retired through the same audited path, keeping
            # its content and gaining a note naming the run that superseded it.
            drained = [m for m in order[position + 1:] if m.exists()]
            if drained:
                stamp = _marker_stamp(marker.name)
                retired = sum(
                    1 for m in drained
                    if retire_superseded_marker(m, stamp, done_dir)
                )
                log(f"Drain-superseded {retired}/{len(drained)} older run_complete marker(s) "
                    f"— overtaken by {marker.name}, which published in this sweep")
            _record_publish_gate_outcome(marker, result.returncode)
            # Publishing an older snapshot AFTER a newer one has published is the clock-rewind
            # this ordering exists to stop, so the sweep ends here rather than walking on.
            return
        elif position == 0:
            # THE FRONTIER FAILED, AND THE SWEEP USED TO WALK BACKWARDS FROM HERE. Observed live
            # 2026-09-04 10:35: `run_complete_20260904T085811Z` refused (commit_refused), and the
            # next thing the sweep started was `...T084511Z` — an OLDER marker, at a full
            # expensive cycle, publishing a progressively older snapshot. That is precisely the
            # clock-rewind the success branch above ends the sweep to prevent, reached through
            # the failure branch, and it is why the queue grew (15 -> 17) while every individual
            # log line said "will retry next cycle".
            #
            # NOTHING IS RETIRED HERE, AND THE FIRST DRAFT OF THIS BRANCH GOT THAT WRONG. Retiring
            # the queue behind a FAILED frontier was caught by three controls that already exist —
            # `test_a_red_gate_retires_nothing_and_keeps_the_whole_backlog`,
            # `..._a_crashed_publisher_is_not_a_publish_and_retires_nothing`,
            # `..._a_lock_skipped_newest_does_not_retire_the_queue_behind_it` — and they are right:
            # retirement is justified by a marker having PUBLISHED, and a red gate that ate its own
            # queue would leave the wedge detector reading an empty backlog as health. The depth of
            # this queue IS the evidence that publishing is stuck, and it must survive.
            #
            # WHAT IS FIXED IS THE WALK, WHICH IS SEPARABLE FROM THE RETENTION. Every marker stays
            # pending, exactly as those controls require; the sweep simply stops instead of
            # attempting each older one in turn. The next sweep re-globs and starts from the newest
            # marker on disk, which at a marker every 13.3 minutes is newer than the one that just
            # failed. Walking on could only ever publish something staler than what already
            # refused, at a full expensive cycle each.
            _record_publish_gate_outcome(marker, result.returncode)
            # THROUGH `child_output_excerpt`, NOT A RAW TAIL (2026-09-04). This branch is new in
            # 3d369242c and it hand-rolled its own rendering, which silently undid three landed
            # repairs at once: the lowercase stream LABEL (2026-08-21 — a reader cannot tell the
            # publisher's verdict from whatever the runtime warned about last), BOTH streams rather
            # than stdout alone (2026-08-21 — a child that dies on an uncaught traceback says
            # nothing on stdout), and `verdict_excerpt` SELECTION rather than a positional tail
            # (2026-08-24 — a publish prints ~100 "Generated site/data/*.json" lines AFTER the
            # sentence naming its refusal, so the tail renders forty things that went right).
            # Only the label was under a control, so only the label went red; the sibling that
            # checks for the cause phrase passed on luck, because the raw tail happened to still
            # contain it. The excerpt helper is the one place all three live.
            log(f"Failed to process {marker.name} (rc={result.returncode}) — the sweep ends here "
                f"and the NEXT one retries from the newest marker on disk. The publisher's own "
                f"verdict is on STDOUT:\n"
                + child_output_excerpt(getattr(result, "stdout", None),
                                       getattr(result, "stderr", None)))
            return
        else:
            log(f"Failed to process {marker.name} (rc={result.returncode}) — will retry next "
                f"cycle. The publisher's own verdict is on STDOUT:\n"
                + child_output_excerpt(getattr(result, "stdout", None),
                                       getattr(result, "stderr", None)))
        # H15_publish_gate_failure_alert: feed every processing outcome into the
        # publish-gate wedge detector. This sweep is the recurring caller that
        # actually manifests a silent wedge -- process_run_complete returns
        # rc!=0 every cycle (test-fail / OOM SIGKILL rc=-9 / report-regen fail)
        # and leaves the marker in staging, so N consecutive failures here == a
        # stalled pipeline that must raise ONE [ACTION NEEDED] alert.
        _record_publish_gate_outcome(marker, result.returncode)


def _publisher_deadline_seconds():
    """The deadline this sweep puts on ONE publisher run — the publisher's OWN declared
    budget, never a number of ours, and never one this process cached earlier.

    READ FROM DISK, NOT FROM `sys.modules` (2026-08-22). This used to be a lazy
    `from background import process_run_complete`, with a docstring claiming that importing
    at CALL time kept the number current. It does not: a lazy import is still a one-time
    import, so the constant was whatever was on disk when THIS DAEMON first published. This
    sweep ran for ten hours on a 4300s deadline it had frozen at 17:28:59 on 2026-08-21
    while the publisher declared 4700 — and `sim_runner`, started inside a 78-minute window
    when the gate bound was transiently 300, froze 1200 and killed four consecutive publish
    cycles on a stopwatch. `background.publisher_budget` asks the file every time.

    FAIL-LONG, not fail-short. A too-long deadline delays one diagnosis; a too-short one
    decides the inner gate's verdict by stopwatch, which is the whole defect."""
    try:
        return publisher_budget.declared_publisher_budget_seconds()
    except Exception as exc:
        log(f"publisher deadline falling back (publisher would not declare it: {exc})")
        return publisher_budget.FALLBACK_SECONDS


def _record_publish_gate_outcome(marker, rc, *, kind=None):
    """H15: route a run-complete processing return code into the publish-gate
    failure detector (background/process_run_complete.py). Defensive by
    construction -- a monitoring failure must never break the marker sweep or
    the loop that calls it.

    THREE outcomes, not two (fail-open closed 2026-07-29). A lock-skip
    (EXIT_LOCK_SKIPPED) means this sweep did NOT publish the marker -- it is
    evidence of NOTHING about the gate's health, so it records NEITHER a
    success NOR a failure and leaves the streak exactly as it found it.
    Recording it as a success (the old behaviour, when the skip path returned
    0) actively DISARMED the detector: `record_publish_gate_success` clears the
    failure list, re-arms the alarm, and auto-resolves the open [ACTION NEEDED]
    item with "a run published cleanly" -- for a marker nobody published.
    Observed 2026-07-29 16:53Z: both backed-up markers recorded successes one
    minute before the lock holder itself failed the gate at 16:54Z, wiping the
    streak that was supposed to raise the alert.

    DELEGATES (2026-08-03): the three-outcome logic now lives ONCE in
    `process_run_complete.record_publish_gate_outcome` so that EVERY publish
    path feeds the same detector. This sweep was the only caller, which left
    the detector blind to sim_runner.py -- the path that actually publishes in
    the steady state -- for ~4 days. This wrapper stays because it is the name
    tests/background/test_background_worker.py pins.

    AND THE ROUTE ITSELF NOW LIVES ONCE TOO (2026-09-04). `sim_runner` carried a byte-for-byte
    twin of the body below, and the torn-import loss observed at 15:48Z happened in THAT one. A
    repair written here would have read as done and left the observed instance live -- the exact
    shape CLAUDE.md names as this project's most expensive. See
    `background/publish_outcome_route.py` for the incident and why the retry is bounded at two."""
    try:
        from background.publish_outcome_route import route
        route(marker, rc, kind=kind,
              log=lambda m: log(f"{m} (marker {marker.name})"))
    except Exception as exc:  # noqa: BLE001 -- a monitoring failure may never break the sweep
        # The last resort, for the vanishing case where the ROUTE is the file being written. It
        # is a leaf module importing only `time`, so this is much narrower than what it replaced.
        log(f"publish-gate outcome LOST for {marker.name} (the route could not be reached): {exc}")


def main():
    from background.agent_status import update_agent_status
    log("Background worker started")
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    update_agent_status(
        "background-worker", status="idle",
        last_action="Worker started",
        role="Resource/formation observers + leftover run_complete-marker sweep, every 30 min",
        produces="docs/observability/background-worker-log.md",
    )

    while True:
        # RESOURCE HOUSEKEEPING, EVERY CYCLE, BEFORE ANY WORK (director ruling 2026-08-19:
        # "bounded lifetimes, alarms before exhaustion rather than after, and no reliance on
        # anyone noticing"). This is the WIRING, and the wiring is the whole point: the RAM
        # governor was built on 2026-08-10 after 64 oom-kills and had NEVER RUN -- no caller,
        # no unit, no state file -- so the machine ran out of memory once and out of disk once
        # with a governor for each sitting in the tree. Both are called here, in the one loop
        # that is actually a running daemon, ahead of the work so pressure is known before
        # anything allocates.
        #
        # Never fatal: a governor that can crash the worker is a worse outage than the one it
        # prevents. It logs and the cycle continues.
        # STATIC imports, not `__import__(name)`. The first draft used a dynamic import in a
        # loop, and the orphan ratchet refused the commit -- correctly: a module reached only
        # by a runtime string is invisible to static caller analysis, so it reads as having no
        # caller at all. That is precisely the blindness that let `resource_headroom` sit
        # unwired since 2026-08-10, and wiring it in a way no tool can see would have
        # reproduced the defect while looking like the fix.
        from background import disk_headroom, resource_headroom, staging_two_rooms_repair
        from tools import console_instruction_record, lane_formation

        # The formation measure is a DIAGNOSTIC (R12) and is wired here for one reason: the
        # orphan ratchet refused it as a module nothing runs, and it was right. A shape nobody
        # computes is a shape nobody sees, which is the state the 2026-08-19 ruling describes.
        # It reports and alarms on TRANSITION (R5). It does not weight the draw -- see the
        # module docstring for why a lane quota would be gamed by the thing it measures.
        # Two of these five LOSE something when they do not run, which is why they are here
        # rather than in a gate: a gate fires when someone commits, and nobody committing is
        # exactly when the director's words scroll out of the pane and a duplicate sits
        # refusing every commit in the tree.
        for _tag, _observer in (("disk-headroom", disk_headroom),
                                ("memory-headroom", resource_headroom),
                                ("lane-formation", lane_formation),
                                ("console-record", console_instruction_record),
                                ("two-rooms-repair", staging_two_rooms_repair)):
            try:
                _reading = _observer.observe()
                if _reading.get("alarm"):
                    log(f"[{_tag}] {_reading['alarm']}")
                if _reading.get("shadow_alarm"):
                    log(f"[{_tag}] {_reading['shadow_alarm']}")
                elif _reading.get("changed"):
                    # The two governors recover to a BAND; the formation measure recovers to a
                    # VERDICT. Naming the tag rather than assuming a shared vocabulary, because
                    # the first draft logged "[formation-headroom] recovered to ?" -- a message
                    # that is wrong twice over and would have been read as a broken governor.
                    _to = _reading.get("band") or _reading.get("verdict") or "?"
                    log(f"[{_tag}] recovered to {_to}")
            except Exception as exc:  # noqa: BLE001
                log(f"[{_tag}] failed to run: {exc}")

        # Always check for leftover run_complete markers first, regardless of peak hours
        try:
            process_leftover_run_markers()
        except Exception as exc:
            log(f"process_leftover_run_markers error: {exc}")

        beat_liveness()

        update_agent_status("background-worker", status="idle", last_action="Sweep complete — sleeping", is_heartbeat=True)
        time.sleep(60 * CHECK_INTERVAL_MINUTES)

if __name__ == "__main__":
    try:  # seat guard, FIRST act -- refuse to start on foreign soil (background/_seat.py)
        from background._seat import refuse_if_foreign
    except ModuleNotFoundError:  # launched as `python3 background/background_worker.py`
        from _seat import refuse_if_foreign
    refuse_if_foreign("background_worker")
    main()

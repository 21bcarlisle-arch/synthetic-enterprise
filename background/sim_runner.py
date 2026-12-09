#!/usr/bin/env python3
"""Continuous simulation runner — keeps the GPU busy between Claude sessions.

Runs the full 9.5-year simulation in a loop, saving each result to a
timestamped JSON and report file. Writes a run_complete_*.md staging marker
so Claude picks up new results on its next autonomous or interactive turn.

Output files are timestamped so successive runs don't overwrite each other.
run_output_latest.json IS updated so Claude always has fresh data available.
ANNUAL_REPORT.md is NOT overwritten — Claude regenerates that explicitly
when it processes the run_complete marker (preserving manual fixes like
Phase 9a reconciliation).

Runs continuously 24/7 — token budget takes priority over electricity cost.
"""

import json
import os
import resource
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
LOG_FILE = PROJECT_DIR / "docs" / "observability" / "sim-runner-log.md"
STAGING_DIR = PROJECT_DIR / "docs" / "staging"
REPORTS_DIR = PROJECT_DIR / "docs" / "reports"
HOLD_FLAG = PROJECT_DIR / "docs" / "review_gates" / ".sim_runner_hold"
FORCE_REPUBLISH_FLAG = PROJECT_DIR / "docs" / "review_gates" / ".force_republish_once"

#: PRODUCER HEALTH, the state file behind supervisor RUNG 1d (2026-08-17).
#:
#: WHY IT EXISTS. On 2026-08-17 this runner failed NINE consecutive times over 70
#: minutes on one KeyError, and nothing drew the fix. Every response was narration:
#: a line in sim-runner-log.md, an ntfy per failure, and an `agent_status` anomaly
#: field that no draw rung reads. The publisher, whose outage has the SAME
#: consequence -- nothing new reaches the live site -- has had a priority-zero draw
#: rung since 2026-07-23, because the same 2h17m of alarm-into-silence happened to
#: IT twice and got mechanised. The producer had the alarm and not the mechanism.
#:
#: Worse, the three watchers that could have seen it each could not:
#:   * the publish-gate wedge detector keys on publish FAILURES, and nine failed
#:     runs produce ZERO publish attempts -- an empty failure list is
#:     indistinguishable from a healthy gate (fail-open on empty, R15);
#:   * the operational-layer signal keys on `pytest -m operational` -- daemon
#:     lifecycle and IaC reconcile -- and this daemon was alive the whole time. It
#:     read GREEN, consecutive_green=6, at 16:54Z with eight failures behind it,
#:     because it measures LIVENESS and the broken thing was the OUTPUT;
#:   * the content-freshness clocks key on commit/publish recency by ANY writer,
#:     and a concurrent SITE lane kept committing and publishing, so `published_
#:     age_seconds` read 1.9h against a real producer outage of 3.0h. That is
#:     `publish_freshness.py`'s own "content moving by luck is not a healthy
#:     pipeline" defect, one level up.
#:
#: CONTRACT (the ONE place the write rule is stated -- supervisor reads this file
#: and never writes it, per its module doctrine):
#:   * every terminal run outcome writes it: success CLEARS, failure/timeout/crash
#:     INCREMENTS. A run that never reaches a terminal outcome leaves it alone.
#:   * `consecutive_failures` counts terminal non-successes since the last success.
#:   * `first_failure_ts` is the START of the current failure streak and is NOT
#:     re-stamped by later failures -- the detector measures the outage from it.
#:   * a hold is NOT a failure: `_check_hold` skipping a run does not touch it.
#:   * the DIAGNOSED limb (>=3 failures sustained >30min) is the sharp instrument and is what
#:     catches an outage of the 2026-08-17 shape; the detector's artefact-age limb is a 3h
#:     backstop for a runner that writes no counter at all, sized off the measured gap
#:     distribution rather than a guess (see supervisor.PRODUCER_ARTEFACT_STALE_SECONDS).
#:   * writing is best-effort and NEVER fatal. A runner that dies because its own
#:     bookkeeping failed is a worse outcome than an unwritten counter, and the
#:     detector's artefact-age limb does not depend on this file at all.
PRODUCER_STATE_FILE = PROJECT_DIR / "docs" / "observability" / ".sim_producer_state.json"

#: THE PRODUCER MUST NOT OUTRUN THE CONSUMER (measured 2026-09-04, lane 0 throughput).
#:
#: A 60-second pause meant "run flat out", and it made the run_complete queue structurally
#: undrainable: markers arrived every 13.2 min (median) while a publish cycle that actually
#: published completed every 88.9 min, so ~3.9 markers accumulated per hour and `pending == 0`
#: was never observed. The episode that watches for a drained queue therefore could never close,
#: and the alarm on it read a working publisher as a five-hour outage.
#:
#: The two figures below are MEASURED, not chosen, and the pause is DERIVED from them rather
#: than picked -- so when either side moves, the derivation moves with it and the control below
#: is what notices.
#:
#: THE COST OF THE OLD CADENCE WAS ALREADY BEING PAID AND THROWN AWAY. Of 272 markers minted
#: since 2026-08-28, 152 (55.9%) were retired `## Superseded (not published)` -- overtaken
#: before the publisher could reach them; all-time it is 972/1504 (64.6%). Those runs cost full
#: simulation compute and reached no reader. Slowing the producer to the consumer's measured
#: rate does not cost the reader one published figure: it returns the compute that was being
#: discarded, on a machine where OOM kills have already destroyed a published bound.
#:
#: NOT a fix for a slow publisher. This closes the gap from the producer's side because the
#: consumer's cycle is floored by controls that must not be removed (a 616s scoped gate and a
#: ~110s commit hook are only 12 min of it). Shortening the gate -- the candidate this direction
#: named as "the only lever with headroom" -- was measured and REFUSED: it can return at most
#: ~5 min of a ~90-min cycle and cannot bridge 4.55/h arrivals against 0.66/h service.
#:
#: CORRECTION, recorded beside the claim it replaces. The first derivation here used the median
#: gap over 2026-09-04 alone (39 min) and produced a 1608s pause at exactly rho = 1.0 -- parity,
#: which is not drainage: a queue at rho = 1 random-walks and never reliably empties. That
#: median was skewed by a run of FAILING cycles, which abort early and cost ~27 min. Separating
#: by outcome over two days is what the number had to be: a cycle following a PASSING gate costs
#: 88.9 min (p50, n=22), so the real oversupply was 6.8x, not the 3x first stated.
#: Gap between publish-gate completions FOLLOWING A PASS -- the cycle a real publish actually
#: costs -- docs/observability/publish_gate_duration.jsonl, n=22 over 2026-09-03..04.
#: p90 rather than p50 DELIBERATELY: the distribution is tight (p50 88.9, p90 90.3 min), so p90
#: buys a real margin for ~1.5 min and makes nine cycles in ten finish strictly inside one
#: producer period. That margin is what leaves a window in which `pending == 0` is observable,
#: rather than a queue that merely stops growing.
PUBLISHER_CYCLE_P90_SECONDS = 5417
#: Median marker interarrival (13.2 min) less the 60s pause that produced it -- i.e. how long a
#: simulation run itself takes, from docs/staging/ marker stamps, 28 runs since 06:00Z.
SIM_RUN_DURATION_P50_SECONDS = 732
#: Derived: the pause that makes one producer period cover one consumer cycle. The `max` floor
#: keeps a degenerate measurement from producing a busy-loop; it is NOT what binds today (see
#: the reachability control in tests/background/test_sim_runner.py).
#: THE CADENCE IS NOW DECLARED, NOT DERIVED FROM THE CONSUMER (2026-09-04). Director: *"The site
#: publishes numbers and runs once a week, thoroughly and robustly, not every half hour ... The
#: reason is cost. Three of the last five days had multi-hour publish outages, and fixing them has
#: taken more of your time than the content ever has ... Nearly all of it exists to sustain a
#: cadence nobody reads at."*
#:
#: Everything above this line stays true and stays load-bearing -- it is why the pause exists at all
#: and why it is persisted across restarts. What changes is which term SETS it. The old derivation
#: chased the publisher's measured cycle, which is the right answer to "how fast may the producer
#: run before the queue stops draining" and the wrong answer to "how often should the site publish".
#: The cadence is now the director's declaration, read from its single source of truth
#: (`publish_freshness.PUBLISH_CADENCE_SECONDS`), and the publisher's cycle survives as a FLOOR: the
#: period may never fall below what the consumer measurably costs, whatever anyone declares.
#:
#: So the three terms are ordered, largest wins, and each is named:
#:   1. the declared cadence  -- what the director asked for
#:   2. the consumer's cycle  -- the queue-drainage property the old derivation protected
#:   3. the 60s busy-loop floor -- a degenerate-measurement guard, never what binds
def _declared_cadence_seconds() -> float:
    """The publishing cadence, imported rather than copied. Falls back to the consumer-derived
    period if the freshness module cannot be read -- the direction that keeps the OLD, faster
    behaviour rather than silently pausing a producer for a week on an import error."""
    try:
        from background.publish_freshness import PUBLISH_CADENCE_SECONDS
        return float(PUBLISH_CADENCE_SECONDS)
    except Exception:  # noqa: BLE001
        return float(PUBLISHER_CYCLE_P90_SECONDS)


def pause_for_cadence(cadence_seconds: float) -> int:
    """The pause a given declared cadence implies, as a PURE function of it.

    Extracted so the floor is testable at a cadence other than today's. At a weekly declaration the
    consumer limb cannot bind, so a control written against the live value cannot tell whether the
    floor is enforced or merely unreachable -- which is the survived-mutation shape this repo keeps
    paying for. This makes the floor exercisable directly.
    """
    return max(
        60,
        PUBLISHER_CYCLE_P90_SECONDS - SIM_RUN_DURATION_P50_SECONDS,
        int(cadence_seconds) - SIM_RUN_DURATION_P50_SECONDS,
    )


BETWEEN_RUN_PAUSE_SECONDS = pause_for_cadence(_declared_cadence_seconds())

#: THE PAUSE IS NOW LONGER THAN THIS DAEMON LIVES, so it has to outlive the process.
#:
#: Measured 2026-09-04, and it is why landing the pause above changed almost nothing. `sim-runner`
#: is restarted by `background/deploy_restart.py` whenever it holds code that moved, and in a tree
#: with several lanes committing that fires far more often than once per 78-minute pause. Every
#: simulation run between 13:22Z and 15:18Z began at a restart instant -- 5 of 5, journalctl's
#: `Started sim-runner.service` stamps matching the `run_complete_*.md` marker names to the second
#: -- so `time.sleep(4685)` was entered five times and served for as little as 1.7 minutes before
#: SIGTERM. Marker interarrival stayed at ~30 min against a derived period of 78.
#:
#: The restart is CORRECT and is not what changes: it is the deployment step, and a daemon serving
#: stale code is the defect it exists to prevent. What was wrong is that the pause lived only in a
#: process's own stack, so a restart silently reset it to zero. Persisting the deadline makes the
#: producer's period a property of the SCHEDULE rather than of process lifetime, and any pause
#: longer than the restart interval is otherwise unreachable by construction -- a constant nobody
#: could ever observe being honoured.
NEXT_RUN_FILE = PROJECT_DIR / "docs" / "observability" / ".sim_next_run_not_before.json"

sys.path.insert(0, str(PROJECT_DIR))
from background import publisher_budget, resource_headroom  # noqa: E402
from background.agent_protocol import AgentMessage  # noqa: E402
from background.agent_status import update_agent_status  # noqa: E402
from background.child_diagnostics import (  # noqa: E402
    STDERR_TAIL_LINES,
    child_output_excerpt,
    failure_detail,
    stderr_tail,
)
from background.episode_monotonic import guard_episode, recorded_instant_seconds  # noqa: E402
from background.episode_prior import ABSENT, load_episode_prior, prior_unreadable  # noqa: E402
from background.live_ledger_guard import guard_live_ledger_write  # noqa: E402
from background.notify import notify  # noqa: E402

#: The episode-scoped fields of PRODUCER_STATE_FILE, declared for `guard_episode`. A field added
#: here without being declared is exactly the "wired it in but it is a no-op" gap the guard's own
#: docstring warns about.
PRODUCER_SINCE_FIELDS = ("first_failure_ts",)     # LOW-water: an open episode's start only moves earlier
PRODUCER_STREAK_FIELDS = ("consecutive_failures",)  # HIGH-water: an open counter only goes up

# The publisher's no-publish exit codes, mirrored as LITERALS for the same reason
# background_worker mirrors them: this module must not take an import-time dependency on the
# publish stack. A mirror without a drift pin is what wedged publishing for 4772 min on
# 2026-08-12 -- a sibling test held the number 0 as a proxy for "a duplicate is not an error"
# and nobody updated it when the duplicate path was given its own code. The number is not the
# property; `test_the_runner_mirror_constants_cannot_drift` is what keeps this copy honest.
EXIT_LOCK_SKIPPED = 75          # process_run_complete.EXIT_LOCK_SKIPPED
EXIT_NOTHING_PUBLISHED = 76     # process_run_complete.EXIT_NOTHING_PUBLISHED
EXIT_PUBLISH_DID_NOT_LAND = 77  # process_run_complete.EXIT_PUBLISH_DID_NOT_LAND


def log(msg: str) -> None:
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    entry = f"\n- [{ts}] {msg}"
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(LOG_FILE, "a") as f:
        f.write(entry)
    print(entry, flush=True)


def record_run_outcome(
    ok: bool,
    *,
    detail: str | None = None,
    head: str | None = None,
    elapsed: float | None = None,
    state_path=None,
    now: float | None = None,
) -> dict | None:
    """Record one TERMINAL run outcome to PRODUCER_STATE_FILE. See its contract.

    Returns the written state (for tests), or None if the write failed -- which is
    logged and never raised, because the runner's job is to run the simulation and
    a failed counter must not stop it.
    """
    import json

    path = Path(state_path) if state_path is not None else PRODUCER_STATE_FILE
    stamp = time.time() if now is None else now
    # ABSENT vs PRESENT-BUT-UNREADABLE (2026-09-04). This block used to answer both with `{}`, and
    # the guard comment below claims protection against "a truncated read" -- measured, it had
    # none, because the truncated read never reached the guard AS a prior. It arrived as an absent
    # one, so `first_failure_ts` re-stamped at now and `consecutive_failures` reset to 1: a
    # ten-hour outage read as a fresh failure, which is the 2026-08-09 shape the census exists to
    # enumerate. The guard's own argued degrade door was unreachable from this call site.
    previous, _prior = load_episode_prior(path)
    _prior_lost = prior_unreadable(_prior)

    if ok:
        state = {
            "last_result": "ok",
            "consecutive_failures": 0,
            "first_failure_ts": None,
            "last_failure_ts": previous.get("last_failure_ts"),
            "last_success_ts": stamp,
            "detail": None,
            "git": head,
            "elapsed_s": round(elapsed) if elapsed is not None else None,
            "last_success_elapsed_s": round(elapsed) if elapsed is not None else previous.get("last_success_elapsed_s"),
        }
    else:
        try:
            streak = int(previous.get("consecutive_failures") or 0)
        except (TypeError, ValueError):
            streak = 0
        # The streak START is preserved across failures -- the detector measures the
        # outage from it, so re-stamping it every failure would keep the measured age
        # pinned near zero and the rung would never reach its threshold. That is the
        # fail-silent shape this whole mechanism exists to remove, so it is spelled out
        # here and pinned by `test_the_streak_start_is_not_restamped_by_later_failures`.
        # ...and the adoption test ASKS the carrier's own module rather than re-implementing it
        # (2026-09-04). `isinstance(first, (int, float))` waved through the two values that are not
        # start times: `0` (a truncated or half-written state file) and `True` (an int in Python).
        # Both were then adopted, persisted, and read by RUNG 1d's `outage` as an outage of 496,815
        # hours -- which clears the 30-minute bar on its own, so a producer that had failed three
        # times in two minutes paged as a PRIORITY ZERO starvation. Measured, before this line
        # changed. `recorded_instant_seconds` is the one definition; a fourth hand-roll here is how
        # four copies of one question came to give three different answers.
        first = previous.get("first_failure_ts") if streak else None
        state = {
            "last_result": "failed",
            "consecutive_failures": streak + 1,
            "first_failure_ts": first if recorded_instant_seconds(first) is not None else stamp,
            "last_failure_ts": stamp,
            "last_success_ts": previous.get("last_success_ts"),
            "detail": detail,
            "git": head,
            "elapsed_s": round(elapsed) if elapsed is not None else None,
            # Carried, never overwritten by a failure: it is what run_budget_seconds() reads, and a
            # timeout's elapsed is the old bound, not a duration the run achieved.
            "last_success_elapsed_s": previous.get("last_success_elapsed_s"),
            # RUNG 1d reads `first_failure_ts` and `consecutive_failures` for SEVERITY. When the
            # prior was unreadable both are floors, not the episode, and the rung can now be told
            # so instead of being handed a fresh outage it has no evidence for.
            "prior_unreadable": _prior_lost,
        }

    # EPISODE GUARD (PW2 self-clearing-alarm census, 2026-08-17). This file carries BOTH shapes
    # the census calls `real`: an episode START (`first_failure_ts`) and an episode COUNTER
    # (`consecutive_failures`), and RUNG 1d reads both for severity. Unguarded, any failure write
    # that lost its prior -- a concurrent writer, a truncated read, a hand edit -- would reset the
    # streak to 1 and re-stamp the start at now, silently shortening the outage and dropping the
    # rung back below its 30-minute bar. That is the same shape as the 10h26m publish outage that
    # paged as a fresh 14 minutes on 2026-08-09, which is why the class has a register.
    #
    # THE CLOSE CONDITION IS NAMED AND INDEPENDENT (R15 anti-tautology): the episode ends when a
    # run reaches TERMINAL SUCCESS -- `ok`, which is set by `run_simulation` only after the child
    # exited 0 AND wrote its `run_output_*.json`. The evidence is the child's artefact, not this
    # file's own counter, so the guard cannot be satisfied by the thing it guards.
    state = guard_episode(
        previous or None, state,
        since_fields=PRODUCER_SINCE_FIELDS,
        streak_fields=PRODUCER_STREAK_FIELDS,
        episode_closed=ok,
    )

    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        guard_live_ledger_write(path, writer="sim_runner.record_run_outcome")
        path.write_text(json.dumps(state, indent=2, sort_keys=True) + "\n")
    except OSError as exc:
        log(f"producer-health state write failed (non-fatal): {exc}")
        return None
    return state


#: The fixed bound the run used to get. It stays the floor, so the new budget can only be looser.
LEGACY_RUN_TIMEOUT_S = 7200


def run_budget_seconds(state_path=None) -> int:
    """How long the child may run before it is treated as hung: twice the last SUCCESSFUL run.

    A fixed 7200s was a constant the run grew into: 4273s on 2026-10-11, 5119s on 2026-10-12, and
    the 2026-10-13 11:24Z run was killed at 7200s eight minutes into writing its report, after the
    simulation had finished. Only a success moves the reference, so repeated timeouts cannot
    escalate it. With no recorded success, the reference is the legacy bound itself.
    """
    import json

    path = Path(state_path) if state_path is not None else PRODUCER_STATE_FILE
    try:
        last = json.loads(path.read_text()).get("last_success_elapsed_s")
    except (OSError, ValueError, AttributeError):
        last = None
    reference = last if isinstance(last, (int, float)) and not isinstance(last, bool) and last > 0 \
        else LEGACY_RUN_TIMEOUT_S
    return max(LEGACY_RUN_TIMEOUT_S, int(2 * reference))


def _git_head() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=str(PROJECT_DIR), text=True, timeout=5,
        ).strip()
    except Exception:
        return "unknown"


#: The run's entry file, whose import closure is the code a publish run executes.
RUN_ENTRY = "tools/run_annual_report.py"


def imports_off_commit_at_launch(head: str, root: Path | None = None) -> dict:
    """Which files the run imports are not `head`'s bytes in `root`, read just before launch. Never
    raises: a reading that cannot be taken says why, with `paths` None, and the publisher refuses it."""
    try:
        from background import code_closure
        return code_closure.imports_off_commit(RUN_ENTRY, head, root or PROJECT_DIR)
    except Exception as exc:  # noqa: BLE001 -- the run must still launch; the publisher refuses
        return {"commit": head, "paths": None,
                "unavailable_because": f"the reading raised {type(exc).__name__}: {exc}"}


def commit_on_origin(commit: str, root: Path | None = None) -> bool | None:
    """True when `commit` is an ancestor of origin/main, False when it is not, None when git cannot
    say (an unknown commit, no origin ref). Reads the ref as it stands; the reconciler fetches."""
    try:
        rc = subprocess.run(["git", "merge-base", "--is-ancestor", commit, "origin/main"],
                            cwd=str(root or PROJECT_DIR), capture_output=True, timeout=30).returncode
    except Exception:  # noqa: BLE001 -- cannot tell is its own answer
        return None
    return True if rc == 0 else False if rc == 1 else None


#: The book's own checkout: a detached linked worktree at the origin commit the cycle admits, owned
#: by this daemon alone. From 21 Nov 00:55Z to 22 Nov 05:05Z every cycle whose landing queue had
#: just cleared was refused here, because the SHARED tree carried another lane's uncommitted hunks
#: in an imported file, and the next landing took the slot (the journal shows it at 00:55, 01:25,
#: 02:15, 03:05, 04:00, 04:50). The shared tree is almost never clean, so a run built there waited
#: on every other writer at once. Built here, the code is origin's by construction. The machine's
#: untracked data is still found: `sim.cache_store.shared_cache_dir` resolves a linked worktree to
#: the main one.
BOOK_WORKTREE = Path("/var/tmp/se-sim-runner-book")


def origin_commit(root: Path | None = None) -> str | None:
    """origin/main's short sha as the ref stands (the reconciler fetches), or None."""
    try:
        out = subprocess.run(["git", "rev-parse", "--short", "origin/main"], cwd=str(root or PROJECT_DIR),
                             capture_output=True, text=True, timeout=30)
    except Exception:  # noqa: BLE001 -- cannot tell is its own answer
        return None
    return (out.stdout.strip() or None) if out.returncode == 0 else None


def book_checkout(commit: str | None = None, *, path: Path | None = None, root: Path | None = None,
                  runner=subprocess.run) -> dict:
    """Put the book's worktree at `commit` (default origin/main), creating it on first use.

    Returns {"commit", "root", "reason"}; `root` is None, with the reason, when it cannot be made.
    A directory at `path` that is not a linked worktree of this repository is never touched. The
    worktree is this daemon's own, so a forced checkout and `clean -fd` there move nobody's work;
    `clean` without `-x` keeps the ignored `__pycache__`.
    """
    path = Path(path or BOOK_WORKTREE)
    root = root or PROJECT_DIR
    commit = commit or origin_commit(root)
    if not commit:
        return {"commit": None, "root": None, "reason": "origin/main does not resolve"}

    def git(*args, cwd):
        r = runner(["git", *args], cwd=str(cwd), capture_output=True, text=True, timeout=600)
        if r.returncode != 0:
            raise RuntimeError(f"git {' '.join(args)}: {(r.stderr or '').strip()[-300:]}")
        return (r.stdout or "").strip()

    try:
        if path.exists() and not (path / ".git").is_file():
            return {"commit": commit, "root": None, "reason": (
                f"{path} exists and is not a linked worktree, so the book will not build in it")}
        if path.exists():
            git("checkout", "-q", "--detach", "--force", commit, cwd=path)
            git("clean", "-qfd", cwd=path)
        else:
            git("worktree", "prune", cwd=root)
            git("worktree", "add", "-q", "--detach", str(path), commit, cwd=root)
        at = git("rev-parse", "--short", "HEAD", cwd=path)
    except Exception as exc:  # noqa: BLE001 -- a refusal with its reason, never a dead loop
        return {"commit": commit, "root": None, "reason": f"the book's worktree could not be made: {exc}"}
    return {"commit": at, "root": path, "reason": None}


def code_admission(head: str | None = None, *, root: Path | None = None, off_commit: dict | None = None,
                   on_origin: bool | None = ...) -> dict:
    """May a run start on the code this tree would import? Only if that code is origin's.

    c701d8605 made the publisher refuse a run whose imported bytes were not its stamped commit's,
    but the run still ran, and a stamp can be clean against a commit origin never received: on
    2026-10-15 the shared HEAD carried eight local commits origin lacked, so every run imported
    code that is on no published history while reading clean against its own stamp. So the
    cycle defers, naming why, until the shared tree's code is origin's -- the same yield as
    `cycle_admission`, never a failed run. Prose-only differences (unchanged AST) still pass.
    """
    head = head or _git_head()
    off = off_commit if off_commit is not None else imports_off_commit_at_launch(head, root)
    verdict = commit_on_origin(head) if on_origin is ... else on_origin
    reasons = []
    if off.get("paths"):
        reasons.append("{} imported file(s) are not {}'s bytes: {}".format(
            len(off["paths"]), head, ", ".join(off["paths"])))
    elif off.get("paths") is None:
        reasons.append("the import closure could not be read against {} ({})".format(
            head, off.get("unavailable_because") or "no reason given"))
    if verdict is False:
        reasons.append("{} is not on origin/main -- the shared tree holds commits origin lacks".format(head))
    elif verdict is None:
        reasons.append("cannot tell whether {} is on origin/main".format(head))
    if reasons:
        log("DEFERRED this cycle -- the code a run would import is not origin's: " + "; ".join(reasons))
        return {"admitted": False, "reason": "; ".join(reasons)}
    return {"admitted": True, "reason": None}


#: The fixes the next book must carry, declared as data so a row can be filled or deleted without a
#: code change. Absent file: no requirement (the behaviour before 2026-11-16).
NEXT_BOOK_REQUIRES = PROJECT_DIR / "background" / "next_book_requires.yaml"


def queued_long_jobs(runner=subprocess.run) -> list[str] | None:
    """The `longjob-*-queued` units still waiting for room, or None when systemd cannot say. A job
    waits in that unit only while `resource_headroom` refuses it, so while one exists the box does
    not admit both it and a book."""
    try:
        out = runner(["systemctl", "--user", "list-units", "--plain", "--no-legend",
                      "--state=active,activating", "longjob-*-queued*"],
                     capture_output=True, text=True, timeout=30)
    except Exception:  # noqa: BLE001 -- cannot tell is its own answer
        return None
    if out.returncode != 0:
        return None
    from background.launch_long_job import unmet_awaits
    units = sorted(line.split()[0] for line in out.stdout.splitlines() if line.strip())
    # A queue still awaiting an artefact is not waiting for room: yielding to it deferred the very
    # book its artefact descends from (24 Nov, A4). Unreadable reads as waiting for room.
    return [u for u in units if not unmet_awaits(u, runner=runner)]


#: The publisher's wedge record: `wedge_since` is set while a publish episode is open.
PUBLISH_GATE_STATE_FILE = PROJECT_DIR / "docs" / "observability" / ".publish_gate_state.json"


def publish_episode_open(path: Path | None = None) -> bool:
    """True while the publisher's record shows a wedge episode with no clean publish inside it.
    Unreadable reads as closed, so the yield below stays the default when the record cannot say."""
    try:
        since = json.loads(Path(path or PUBLISH_GATE_STATE_FILE).read_text()).get("wedge_since")
    except (OSError, ValueError, AttributeError):
        return False
    return isinstance(since, (int, float)) and not isinstance(since, bool) and since > 0


def book_admission(head: str | None = None, *, spec_path: Path | None = None, today=None,
                   carries=None, queued=..., wedged=...) -> dict:
    """May the next book be built on this commit? Only if it carries every fix the declaration
    names, and only if no long job is queued for room.

    At 07:05Z on 16 Nov a book built on f7e17b1316 carried the fix for none of the rows that had
    refused the last book, ran for 6,728 s, and held the value-test twin in its queue throughout.
    Then it was refused on the same rows. `code_admission` asks whether the code is origin's. This
    asks whether the book could change a refusing row, and whether a thesis run is waiting.
    Past the declaration's `expires`, the requirement lapses, with a log line saying so.

    While a publish episode is open the book does NOT yield to a queued long job. Publishing is
    priority zero (UNWEDGE_PUBLISH_PRIORITY_ZERO), and only a new book can close the episode. From
    8 to 9 Dec, after the fix for the refusing row (35f24e2010) had landed, queued experiments held
    the book for about 30 h: each retries every 60 s against this 300 s cycle, so each wins the
    room the last one frees. `cycle_admission`'s measured budget still applies, so a book never
    starts into memory a running job needs. The fix-carrying rows above still apply too.
    """
    import yaml

    head = head or _git_head()
    today = today or datetime.now(timezone.utc).date().isoformat()
    carries = carries or (lambda c: subprocess.run(
        ["git", "merge-base", "--is-ancestor", c, head], cwd=str(PROJECT_DIR),
        capture_output=True, timeout=30).returncode == 0)
    path = spec_path or NEXT_BOOK_REQUIRES
    reasons = []
    spec = yaml.safe_load(path.read_text()) if path.exists() else None
    if spec and str(spec.get("expires") or "") < today:
        log(f"next-book requirements in {path.name} lapsed on {spec.get('expires')}; not applied")
    elif spec:
        for row in spec.get("requires") or ():
            owner = f", owner {row['owner']}" if row.get("owner") else ""
            if not row.get("commit"):
                reasons.append(f"{row['what']} has not landed{owner}")
            elif not carries(str(row["commit"])):
                reasons.append(f"{head} does not carry {row['commit']} ({row['what']}{owner})")
    waiting = queued_long_jobs() if queued is ... else queued
    if (publish_episode_open() if wedged is ... else wedged) and waiting != []:
        log("PRIORITY ZERO -- the publish episode is open, so the book does not yield to a queued "
            "long job ({}); the measured cycle budget still applies".format(
                ", ".join(waiting) if waiting else "queue unreadable"))
        waiting = []
    if waiting is None:
        reasons.append("cannot tell whether a long job is queued for room (systemctl gave no answer)")
    elif waiting:
        reasons.append("a long job is queued for room ({}), so the box does not admit it and a book "
                       "together".format(", ".join(waiting)))
    if reasons:
        log("DEFERRED this cycle -- the next book could not change what refused the last one, or would "
            "displace a waiting run: " + "; ".join(reasons))
        return {"admitted": False, "reason": "; ".join(reasons)}
    return {"admitted": True, "reason": None}


def flag_continuations_on_unwritten_run(out_json: Path, reason: str) -> list[str]:
    """Name, in this log, every seat continuation embargoed on `out_json`, and flag each in the store.

    A run that ends without writing its book strands every grade embargoed on that file name
    (d48, 22 Nov: twice in one day). The store marks the rows so the draw re-arms them; the log
    line is what a reader of sim-runner-log.md sees. Never raises.
    """
    try:
        from background import seat_continuation
        ids = seat_continuation.flag_waiters_on_unwritten_run(out_json, reason)
    except Exception as exc:  # noqa: BLE001 -- bookkeeping must not mask the run's own failure
        log(f"Could not ask the continuation store who waits on {out_json.name}: {exc}")
        return []
    for cid in ids:
        log(f"CONTINUATION ORPHANED -- {cid} waits on {out_json.name}, which this run did not "
            f"write; flagged in the store for re-arming on the next book")
    return ids


def run_simulation(head: str | None = None, root: Path | None = None) -> bool:
    """Run one full simulation of the code at `root` (the book's worktree; default this tree).
    Returns True on success. Outputs are written to this tree's `docs/reports` either way."""
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    root = Path(root or PROJECT_DIR)
    head = head or _git_head()
    out_json = REPORTS_DIR / f"run_output_{head}_{ts}.json"
    out_md = REPORTS_DIR / f"ANNUAL_REPORT_{ts}.md"

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    log(f"Starting run — git={head}, json={out_json.name}")
    update_agent_status(
        "sim-runner", status="running",
        last_action=f"Sim started — git={head}",
        role="Runs full 10-year simulation in a loop; writes run_complete markers",
        produces="docs/reports/run_output_*.json, docs/staging/run_complete_*.md",
    )

    off_commit = imports_off_commit_at_launch(head, root)
    if off_commit["paths"]:
        log(f"Run launches with {len(off_commit['paths'])} imported file(s) that are not "
            f"{head}'s bytes, so the publisher will refuse it: {', '.join(off_commit['paths'])}")
    elif off_commit["paths"] is None:
        log(f"Run launches UNMEASURED against {head} ({off_commit['unavailable_because']}), "
            f"so the publisher will refuse it")

    budget = run_budget_seconds()
    t0 = time.monotonic()
    try:
        # H30 (2026-08-08): stderr is CAPTURED, not inherited. When this runner
        # is started by a daemon, fd 2 points at a socket nobody reads, so every
        # traceback the child wrote was discarded -- eight consecutive failures
        # reported `rc=1` and nothing else. stdout stays inherited on purpose:
        # it is the child's progress output, it is large, and it is not what
        # identifies a failure.
        result = subprocess.run(
            [
                # KNIFE pass 1 (2026-08-09): the RUN entry point moved out of
                # saas/ to the composition root above both layers. The report
                # module is render-only now and no longer imports simulation.
                sys.executable, "-m", "tools.run_annual_report",
                "--save-json", str(out_json),
                "--output", str(out_md),
                "--imports-off-commit", json.dumps(off_commit),
            ],
            cwd=str(root),
            env={**os.environ, "PYTHONPATH": str(root)},
            timeout=budget,
            stderr=subprocess.PIPE,
            text=True,
        )
    except subprocess.TimeoutExpired as exc:
        elapsed = time.monotonic() - t0
        # A timed-out child still wrote to stderr before it was killed, and
        # TimeoutExpired carries what was read so far. That partial output is
        # usually where it got stuck.
        tail = stderr_tail(exc.stderr)
        log(f"Run TIMED OUT after {elapsed:.0f}s (budget {budget}s) — killing subprocess and retrying"
            + (f"\n  child stderr (last lines before kill):\n{tail}" if tail
               else "\n  child stderr: nothing captured before the kill"))
        notify(f"[SIM] Run timed out after {elapsed:.0f}s — {failure_detail(exc.stderr)} "
               f"(full tail in sim-runner-log.md)", kind="real_alarm")
        update_agent_status("sim-runner", status="error", last_action=f"Run timed out after {elapsed:.0f}s", anomaly=f"TimeoutExpired after {elapsed:.0f}s: {failure_detail(exc.stderr)}")
        # PRODUCER HEALTH (RUNG 1d): a timeout is a terminal non-success like any other.
        record_run_outcome(False, detail=f"timeout after {elapsed:.0f}s: {failure_detail(exc.stderr)}", head=head, elapsed=elapsed)
        flag_continuations_on_unwritten_run(out_json, f"timed out after {elapsed:.0f}s")
        return False
    elapsed = time.monotonic() - t0

    if result.returncode != 0 or not out_json.exists():
        tail = stderr_tail(getattr(result, "stderr", None))
        log(f"Run FAILED (rc={result.returncode}) after {elapsed:.0f}s"
            + (f"\n  child stderr (last {STDERR_TAIL_LINES} lines):\n{tail}" if tail
               else "\n  child stderr: EMPTY — the child died without writing a diagnostic"))
        notify(f"[SIM] Run FAILED after {elapsed:.0f}s — {failure_detail(getattr(result, 'stderr', None))} "
               f"(full tail in sim-runner-log.md)", kind="real_alarm")
        update_agent_status("sim-runner", status="error", last_action=f"Run FAILED (rc={result.returncode}) after {elapsed:.0f}s", anomaly=f"Exit code {result.returncode}: {failure_detail(getattr(result, 'stderr', None))}")
        # PRODUCER HEALTH (RUNG 1d): this is the write that turns a repeating alarm into
        # drawable work. The 2026-08-17 outage failed here nine times and left nothing the
        # draw ladder could read.
        record_run_outcome(False, detail=failure_detail(getattr(result, "stderr", None)), head=head, elapsed=elapsed)
        flag_continuations_on_unwritten_run(
            out_json, f"rc={result.returncode}: {failure_detail(getattr(result, 'stderr', None))}")
        return False

    size_kb = out_json.stat().st_size / 1024
    log(f"Run complete — {elapsed:.0f}s, {size_kb:.0f} KB ({out_json.name})")
    # The one output the run writes relative to its working folder (`annual_report.LEDGER_LATEST_PATH`).
    stray = root / "docs" / "reports" / "ledger_latest.json"
    if root != PROJECT_DIR and stray.exists():
        shutil.move(str(stray), str(REPORTS_DIR / stray.name))
    # THE RUN'S OWN PEAK, which the unit's cgroup `memory peak` stopped being on 2026-10-10
    # (38f3a565f): the trace build's forked workers now fill whatever memory is free above the
    # floor, so the cgroup peak measures the box, not the run. The settlement ceiling's memory
    # curve prices the run's largest process, and `ru_maxrss` over reaped children is exactly that
    # (Linux: the largest single descendant, in KB). It is a maximum over this runner's lifetime,
    # so a reader attributes it to every run the lifetime held, as it does the cgroup peak.
    # Read by tests/simulation/test_net_new_acquisition.py's journal leg.
    log(f"Run largest process peak — git={head}, "
        f"{resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss / 1024:.1f} MB")
    update_agent_status("sim-runner", status="idle", last_action=f"Run complete in {elapsed:.0f}s — {size_kb:.0f} KB ({out_json.name})")
    # PRODUCER HEALTH (RUNG 1d): a success CLEARS the streak, so the rung stops drawing
    # without anyone editing state by hand.
    record_run_outcome(True, head=head, elapsed=elapsed)
    # Stage 4: emit structured AgentMessage for run_complete (first live usage of protocol)
    _msg = AgentMessage(
        sender="sim-runner",
        receiver="broadcast",
        intent="run_complete",
        payload={"elapsed_s": round(elapsed), "size_kb": round(size_kb), "json": out_json.name},
    )
    log(f"[protocol] run_complete message: {_msg.to_json()}")

    marker = promote_run(out_json, head, out_md=out_md, ts=ts,
                         duration=f"{elapsed:.0f}s | Size: {size_kb:.0f} KB")

    auto_process_marker(marker)

    return True


def promote_run(out_json, head, *, out_md, duration, ts=None, note="", reports_dir=None,
                staging_dir=None):
    """Put `out_json` on run_output_latest.json AND write its run_complete marker, together.

    The ONE writer of latest. On 25 Oct a hand-launched full run (longjob-mondays-run-b2bc3d8da5)
    was copied onto latest by hand and no marker named it, so the publisher never saw it and the
    held-run offer and the re-arm both refused (each requires latest to equal a marker's JSON).
    A run made outside this loop is promoted with `python3 -m background.sim_runner --promote`,
    which calls this, so latest never holds a run no marker names. Returns the marker."""
    reports_dir = Path(reports_dir) if reports_dir is not None else REPORTS_DIR
    staging_dir = Path(staging_dir) if staging_dir is not None else STAGING_DIR
    # A BYTE copy, so the published file is exactly as compact as `run_annual_report.dump_run_output`
    # wrote it -- re-encoding here would be a second writer whose format could drift (2026-10-10).
    (reports_dir / "run_output_latest.json").write_bytes(Path(out_json).read_bytes())
    staging_dir.mkdir(parents=True, exist_ok=True)
    # The loop passes its run's START stamp: the journal's `Started sim-runner.service` lines are
    # matched to marker names by it (see the stamp note above).
    ts = ts or datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    marker = staging_dir / f"run_complete_{ts}.md"
    marker.write_text(
        f"# Simulation Run Complete\n\n"
        f"Finished: {datetime.now(timezone.utc).isoformat()}\n"
        f"Git: {head}\n"
        f"JSON: {out_json}\n"
        f"Draft report: {out_md}\n"
        f"Duration: {duration}\n\n"
        + (f"{note}\n\n" if note else "")
        + "## Action required\n\n"
        "1. Regenerate docs/reports/ANNUAL_REPORT.md from this run's data:\n"
        "   `python3 -m saas.reporting.annual_report`\n"
        "2. Update docs/status/LATEST.md with key figures.\n"
        "3. Run tests, commit (include report + LATEST.md), push.\n"
        "4. NTFY Rich with headline net margin, gross margin, enterprise value.\n"
    )
    return marker


def promote_by_hand(run_json, *, reports_dir=None, staging_dir=None):
    """Promote a run made OUTSIDE this loop (a `launch_long_job` full run). Refuses by name a file
    that is not a run output in reports/ or carries no producing commit -- the marker's `Git:` line
    is what the publisher's code-admission reads, and a guessed one would publish under a wrong sha."""
    reports_dir = Path(reports_dir) if reports_dir is not None else REPORTS_DIR
    run_json = Path(run_json).resolve()
    if run_json.parent != reports_dir.resolve() or not run_json.name.startswith("run_output_") \
            or run_json.name == "run_output_latest.json":
        raise SystemExit(f"refused: {run_json} is not a timestamped run_output_*.json in {reports_dir}")
    with open(run_json, "rb") as fh:
        head_bytes = fh.read(4096).decode("utf-8", errors="replace")
    import re
    found = re.search(r'"producing_commit":\{"commit":"([0-9a-f]{7,40})"', head_bytes)
    if not found:
        raise SystemExit(f"refused: {run_json.name} names no producing_commit in its header")
    return promote_run(
        run_json, found.group(1), out_md="none (promoted by hand)",
        duration="run made outside the sim-runner loop",
        note=("Promoted by hand with `python3 -m background.sim_runner --promote`; the run was made "
              "outside the runner loop."),
        reports_dir=reports_dir, staging_dir=staging_dir)


def auto_process_marker(marker):
    """Publish ONE just-written run-complete marker, and report the outcome to
    the publish-gate wedge detector.

    Extracted from run_simulation() (2026-08-03) so the wedge-detector wiring
    below sits on a seam a test can actually DRIVE. It previously lived inline
    in a function that shells out to the whole simulation, so the only
    reachable test was one that called the recorder directly -- which is a
    TAUTOLOGY (R15): it passes whether or not this path is wired up at all.
    Returns the return code seen (124 for a timeout), for callers and tests.

    UNDOCUMENTED COUPLING, now documented (2026-07-13, director-flagged):
    this call passes ONLY the marker just written by the caller -- the run loop
    never re-scans staging/ for a DIFFERENT, earlier marker this exact process
    may have skipped on a prior iteration. process_run_complete.py's own
    `main()` used to return 0 both when it genuinely processed a marker AND
    when its own lock was already held by a concurrent instance -- so rc==0
    did NOT distinguish "processed" from "someone else was already running,
    this marker was left untouched." Since 2026-07-29 a lock-skip returns
    EXIT_LOCK_SKIPPED (75) and is logged as such below, but that only makes
    the skip VISIBLE here: there is still no retry of a skipped marker
    anywhere in this file. The real safety net is entirely external:
    background/background_worker.py::process_leftover_run_markers()
    unconditionally re-globs every run_complete_*.md in staging/ at the
    top of its own loop, every cycle -- it, not this function, is what
    actually guarantees a lock-skipped marker still gets processed."""
    processor = Path(__file__).parent / 'process_run_complete.py'
    try:
        proc_result = subprocess.run(
            [sys.executable, str(processor), str(marker)],
            cwd=str(PROJECT_DIR),
            # NOT A NUMBER OF OUR OWN -- the SIBLING HALF of the wrapper-deadline defect
            # (2026-08-10, the wedge that outlived the fix aimed at it). `background_worker`'s
            # independent `timeout=900` was replaced that morning by a derivation from the
            # publisher's own budget, and `test_publisher_deadline_exceeds_its_gate.py` pinned
            # it -- for THAT caller. This one, the path that publishes in the STEADY STATE
            # every ~10 min, kept its own literal 1200s and a comment citing a 600s internal
            # test timeout that has since been re-derived 600 -> 1800 -> 2600s against the cold
            # HEAD-checkout subject. So the class was closed on one half and left open on the
            # half that runs most often, and the wedge continued for another 3 hours after the
            # "fix" landed.
            #
            # OBSERVED, not inferred (docs/observability/sim-runner-log.md, 2026-08-10 18:51Z):
            #   Auto-process timed out after 1200s -- marker left for background_worker
            # recorded against the wedge detector as rc=124 / `test_regression`, at a HEAD
            # whose gate was never allowed to return a verdict.
            #
            # AND IT DID NOT ONLY MISREPORT -- IT CORRUPTED THE NEXT CYCLE. The SIGKILL reaches
            # this direct child only; the gate's pytest grandchild keeps running inside
            # /tmp/publish-gate-head-reused while the dead parent's flock is released. The next
            # cycle then takes that lock and refreshes the directory under the live orphan,
            # which is the other half of what the log shows: `ModuleNotFoundError: No module
            # named 'tools.test_execution_metric'` at 18:25Z and `FileNotFoundError:
            # '/tmp/publish-gate-head-reused'` at 18:51Z -- two reds that say nothing about any
            # test. `process_run_complete._reused_checkout_is_in_use` closes that second half.
            timeout=_publisher_deadline_seconds(),
            # BOTH STREAMS (2026-08-21) -- and this is the SIBLING HALF again, in the
            # same file that already records losing three hours to closing this class on
            # `background_worker` and not on the path that publishes in the steady state.
            # The publisher refuses on STDOUT (`process_run_complete.log()`); stderr
            # carries only library warnings. The EXIT_PUBLISH_DID_NOT_LAND branch below
            # tells the reader "the refusing gate is named in the publisher log tail",
            # which was structurally false for as long as that tail was stderr-only.
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,  # H30: same defect as run_simulation's, same file
            text=True,
        )
        rc = proc_result.returncode
        if rc == EXIT_LOCK_SKIPPED:
            log('Auto-process lock-skipped the marker (another instance holds '
                'the run lock) -- marker untouched, left for background_worker')
        elif rc == EXIT_NOTHING_PUBLISHED:
            # Not a failure and not a publish. Before this code existed it fell into the else
            # branch below and this path logged "Auto-process failed (rc=76)" for a marker that
            # was already safely published by somebody else -- a false red in the first log a
            # reader opens when diagnosing a wedge.
            # Since 2026-09-27 the same code also means HELD FOR THE WEEKLY WINDOW: figures publish
            # from Monday 04:00, and a mid-week run archives its marker without publishing.
            log('Auto-process published nothing by this cycle -- the marker was already '
                'archived (duplicate) or held for the weekly Monday publish window; the '
                "publisher's own log line says which")
        elif rc == EXIT_PUBLISH_DID_NOT_LAND:
            # NOT "marker left for background_worker", which is what the generic else branch
            # below would have said and would have been false: the publisher archived this
            # marker before attempting the commit, so no sweep will ever see it again. The
            # retry is the NEXT cycle's marker, and it happens because the publisher withheld
            # this cycle's fingerprint. Said plainly here because the wrong sentence sends a
            # reader looking for a pending marker that does not exist.
            log('Auto-process published NOTHING -- the commit did not land (refused, timed '
                'out, or never reached origin). Marker already archived; the live site keeps '
                'serving the older snapshot and the next cycle re-attempts. The refusing gate '
                'is named in the publisher log tail; recorded as a publish-gate FAILURE.')
        elif rc == 0:
            log('Auto-processed run complete marker')
        else:
            log('Auto-process failed (rc={}) -- marker left for background_worker. '
                "The publisher's own verdict is on STDOUT:\n{}".format(
                    rc, child_output_excerpt(getattr(proc_result, 'stdout', None),
                                             getattr(proc_result, 'stderr', None))))
        # H15 (2026-08-03): feed THIS path's outcome into the publish-gate wedge
        # detector too. This is the path that actually publishes in the steady
        # state, and it fed the detector NOTHING -- only
        # background_worker's leftover sweep did, and that sweep by
        # construction chews the STALE backlog. So a healthy pipeline
        # publishing cleanly every ~10 min could never clear a wedge streak the
        # sweep kept growing: the alarm stayed armed ~5960 min against a
        # working publisher (2026-07-30..08-03). The router itself is
        # defensive and treats rc=75 as evidence of nothing.
        _record_publish_gate_outcome(marker, rc)
        return rc
    except subprocess.TimeoutExpired as exc:
        log('Auto-process timed out after {}s -- the publisher outran the deadline this loop '
            'puts on it. NOT a test failure: the gate it was running never returned a verdict. '
            'Marker left for background_worker. What it had written before the kill:\n{}'.format(
                _publisher_deadline_seconds(),
                child_output_excerpt(getattr(exc, 'stdout', None),
                                     getattr(exc, 'stderr', None))))
        # A timeout IS a publish failure (the marker stays unpublished), and it is exactly how
        # the 4-day 2026-07-25 blackout presented -- so it must reach the detector rather than
        # being swallowed. But it is NOT evidence about the tests, and rc=124 WAS: the
        # classifier maps any rc>0 to `test_regression`, which is how a stopwatch became
        # 145 recorded test failures and sent the RUNG-1 draw after a gate that was never
        # judged. `kind="deadline_kill"` with no invented return code is the same contract
        # background_worker's sweep already states (test_publisher_deadline_exceeds_its_gate).
        _record_publish_gate_outcome(marker, None, kind='deadline_kill')
        return 124


def _publisher_deadline_seconds():
    """The deadline this loop puts on ONE publisher run -- the publisher's OWN declared
    budget, never a number of ours, and never one this process cached earlier.

    READ FROM DISK, NOT FROM `sys.modules` (2026-08-22, and this loop is where it was
    OBSERVED). The old body was a lazy `from background import process_run_complete` under a
    docstring claiming a call-time import kept the number current. A lazy import is still a
    one-time import. This daemon started at 16:45:22 on 2026-08-21, inside the 78 minutes
    when `GATE_SUITE_TIMEOUT_SECONDS` was transiently 300 (commit 8d6f4a2b4), and cached
    1200. The constant was corrected to 3400 at 17:28 and 3800 at 18:32; this loop went on
    killing every publish at 1200s for ten hours, four cycles in a row, each recorded as
    `deadline_kill` against a gate with `total_red: 0` and `blocking_tests: []`. The last of
    them was killed with a GREEN gate behind it, mid-`git commit`.

    FAIL-LONG, not fail-short. A too-long deadline delays one diagnosis; a too-short one
    decides the inner gate's verdict by stopwatch, which is the whole defect."""
    try:
        return publisher_budget.declared_publisher_budget_seconds()
    except Exception as exc:
        log('publisher deadline falling back (publisher would not declare it: {})'.format(exc))
        return publisher_budget.FALLBACK_SECONDS


def _record_publish_gate_outcome(marker, rc, *, kind=None):
    """Report this publisher's outcome to the shared publish-gate wedge
    detector (`process_run_complete.record_publish_gate_outcome`).

    Imported lazily, not at module scope, for the same reason
    background_worker.py does: importing the publish pipeline at sim_runner
    import time drags in the whole reporting stack. Swallows everything -- a
    monitoring failure must never break the run loop it monitors.

    AND THIS IS WHERE THE OUTCOME WAS OBSERVED BEING LOST (2026-09-04 15:48Z). The lazy import
    opens files from a tree three lanes write concurrently and caught one mid-write:
    *"publish-gate outcome recording failed (non-fatal): cannot import name
    `recorded_instant_seconds` from `background.episode_monotonic`"*. Non-fatal was true of this
    loop and false of the measurement -- the failure being routed never reached the detector, so
    the episode read one failure short of what happened. `background/publish_outcome_route.py`
    carries the incident, the bounded retry, and the reason it is one module rather than a twin of
    this body in `background_worker`."""
    try:
        from background.publish_outcome_route import route
        return route(marker, rc, kind=kind, log=log)
    except Exception as exc:  # noqa: BLE001 -- the last resort if the ROUTE is what is torn
        log('publish-gate outcome LOST (the route could not be reached): {}'.format(exc))
        return None


def _check_hold(was_held: bool) -> tuple[bool, bool]:
    """Check HOLD_FLAG and update hold state; returns (new_was_held, should_skip_run).

    No-orphan-transitions fix (2026-07-10, CLAIM_EQUALS_PIXEL.md/
    END_TO_END_VERIFICATION.md): a hold release must itself trigger
    republication -- releasing this hold previously did nothing on its own
    if the fixed code's headline figures looked "identical" to the pre-fix
    run's fingerprint, leaving the live site stale for hours despite the
    gate being closed. On the held->cleared transition, this touches
    FORCE_REPUBLISH_FLAG, which forces background/process_run_complete.py's
    next _process() call through regardless of fingerprint match, consumed
    exactly once."""
    if HOLD_FLAG.exists():
        if not was_held:
            log("HELD: {} present -- skipping new runs until it is removed "
                "(director hold on publishing new results)".format(HOLD_FLAG.name))
        return True, True
    if was_held:
        log("Hold cleared -- resuming normal runs, forcing next publish through")
        FORCE_REPUBLISH_FLAG.parent.mkdir(parents=True, exist_ok=True)
        FORCE_REPUBLISH_FLAG.touch()
    return False, False


def record_next_run_not_before(deadline: float, *, path=None) -> None:
    """Persist the instant before which no new simulation may start.

    Best-effort and NEVER fatal, for the same reason `record_run_outcome` is: a producer that
    dies because its own bookkeeping failed is worse than an unwritten deadline. An unwritten
    deadline degrades to the OLD behaviour (run immediately on restart), which is a throughput
    loss and not a correctness one.
    """
    import json

    p = Path(path) if path is not None else NEXT_RUN_FILE
    try:
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps({"next_run_not_before": float(deadline)}, indent=2) + "\n")
    except OSError as exc:  # pragma: no cover - defensive, mirrors record_run_outcome
        log(f"Could not record the next-run deadline (non-fatal): {exc}")


def pause_owed_from_a_previous_process(*, now=None, path=None) -> tuple[float, str]:
    """Seconds of a previous process's between-run pause still owed, and WHY that is the answer.

    Returns `(0.0, reason)` when a run may start immediately. The reason is returned rather than
    logged in here so the caller can put it in the log line beside the number -- a refusal to run
    that does not say why is how an idle producer gets mistaken for a dead one.

    THE INSTANT IS VALIDATED BY `recorded_instant_seconds`, the one definition, and not by
    `isinstance(x, (int, float))`. That hand-roll is what waved `0` and `True` through into
    `first_failure_ts` and produced a 496,815-hour outage on the director's own surface
    (see `record_run_outcome`). A `0` here would read as a deadline in 1970, i.e. "run now" --
    which is the same wrong answer the old code gave, arrived at silently.

    FAILS TOWARD RUNNING, deliberately and in every direction: no file, unreadable file, corrupt
    JSON, a non-instant, or a deadline already passed all yield 0.0. The cost of a wrong 0.0 is
    one early run; the cost of a wrong large number is a producer that never runs again, and
    those are not symmetric. The clamp below is the same argument applied to the upper end -- a
    far-future deadline (a clock step, a hand edit, a half-written file) can delay one run by at
    most one whole pause, never park the producer indefinitely.

    "IN EVERY DIRECTION" WAS FALSE FOR TWO OF THEM UNTIL 2026-09-04, and the reason it was false is
    the reason this file had no census row: the parse was hand-rolled here. `json.loads` ACCEPTS
    `null` and `[1, 2, 3]`, a list is truthy, so `(raw or {}).get(...)` reached `.get` on a list
    and raised `AttributeError`. That call is the FIRST statement of `main()` and is outside every
    `try` in this module, so a one-line non-mapping in this file did not cost one early run -- it
    stopped the producer daemon from starting at all. Measured across the partition, before:

        missing file      -> (0.0, 'no deadline was recorded by a previous process')
        corrupt/truncated -> (0.0, 'the recorded deadline file is not readable JSON')
        [1, 2, 3]         -> AttributeError: 'list' object has no attribute 'get'
        present, unreadable (a directory, a permission error)
                          -> (0.0, 'no deadline was recorded by a previous process')   <- FALSE

    The last one is the conflation this sweep is about, and it is in the sentence an operator
    reads. The decision is genuinely the same for both -- that asymmetry argument stands -- but a
    present file reported as "no deadline was recorded" tells them the cadence file is missing when
    it is sitting there unreadable. Same answer, and now actually separate reasons.
    """
    p = Path(path) if path is not None else NEXT_RUN_FILE
    when = time.time() if now is None else now
    state, verdict = load_episode_prior(p)
    if verdict == ABSENT:
        return 0.0, "no deadline was recorded by a previous process"
    if prior_unreadable(verdict):
        return 0.0, "the recorded deadline file is present and cannot be read"
    deadline = recorded_instant_seconds(state.get("next_run_not_before"))
    if deadline is None:
        return 0.0, "the recorded deadline is not an instant"
    owed = deadline - when
    if owed <= 0:
        return 0.0, "the recorded deadline has already passed"
    if owed > BETWEEN_RUN_PAUSE_SECONDS:
        return float(BETWEEN_RUN_PAUSE_SECONDS), (
            f"the recorded deadline is {owed:.0f}s away, longer than one whole pause "
            f"({BETWEEN_RUN_PAUSE_SECONDS}s) -- clamped rather than trusted")
    return float(owed), "resuming the between-run pause a previous process had begun"


#: A deferred cycle re-asks after the same wait as a failed run. The long job it yields to runs for
#: hours, so asking sooner buys nothing but deferral receipts.
DEFERRAL_RETRY_SECONDS = 300


#: The margin a cycle beside a long job leaves for a resident that arrives after it starts. ORIGIN:
#: the 19:07Z oom-kill (commit 38ee201e60): a third, undeclared 5.2 GiB worker (5.2 x 1024 = 5,325
#: MB) arrived beside a cycle and a declared long job. The largest late arrival on record.
LATE_ARRIVAL_MB = 5325


def cycle_admission(**admit_kwargs) -> dict:
    """Ask `resource_headroom.admit` whether a cycle may start beside what is running now.

    A cycle peaks at ~6 GiB, and at 19:07Z one arrived beside a long job that had launched alone
    and was still growing toward its declared 10,445 MB; the kernel killed the job. The launcher
    refuses to start a job beside residents, but this daemon never launches through it -- so the
    cycle asks here, and a long job's declared peak counts before it has been reached.

    Beside a resident long job a cycle runs only if MEASURED room still holds, after the cycle's
    weight and each long job's growth still to come (declared peak less its PSS now, the honest
    worst case: A4's RSS rose and fell 6.1 -> 10.4 -> 7.3 GB, so a high-water mark under-counts),
    one more late arrival the size of 19:07Z's plus the floor. 19:07Z died on a third, undeclared
    5.2 GiB worker that arrived AFTER the cycle started (MemAvailable read 18,000 MB at the start),
    so no start-time reading sees it: the margin has to be left for it. Until 2026-11-25 this was
    an unconditional yield, which a serial driver of 75-minute long jobs (etarms, twelve arms)
    turned into a ~24-hour hold on a box with 19 GB free -- a cycle is cheap to defer ONCE.

    A refusal is logged with its reason (the units and pids it yields to) and receipted in the
    deferral log. The caller skips the cycle and asks again later; nothing is cancelled.
    """
    try:
        decision = resource_headroom.admit("sim_run", **admit_kwargs)
    except Exception as exc:  # noqa: BLE001 -- a governor that raises defers; it never kills the loop
        decision = {"job_class": "sim_run", "admitted": False,
                    "reason": f"the admission check raised {type(exc).__name__}: {exc}"}
    if decision["admitted"] and decision.get("long_jobs"):
        jobs = decision["long_jobs"]
        named = "; ".join(
            f"{j['unit']} declared {j['peak_mb']:.0f} MB, holds {j.get('resident_mb', 0):.0f} MB, "
            f"pid(s) {', '.join(str(p) for p in j['pids'])}{resource_headroom._overrun_note(j)}"
            for j in jobs)
        growth = sum(max(0.0, j["peak_mb"] - float(j.get("resident_mb") or 0)) for j in jobs)
        left = decision["available_mb"] - growth - decision["weight_mb"] - LATE_ARRIVAL_MB
        sums = (f"{decision['available_mb']:.0f} MB available - {growth:.0f} MB long-job growth "
                f"still to come - {decision['weight_mb']:.0f} MB cycle - {LATE_ARRIVAL_MB} MB "
                f"late arrival = {left:.0f} MB")
        if left < resource_headroom.RESERVE_FOR_UNDECLARED_MB:
            decision = {**decision, "admitted": False, "reason": (
                f"yielding to a resident long job ({named}): {sums}, under the "
                f"{resource_headroom.RESERVE_FOR_UNDECLARED_MB} MB floor")}
        else:
            decision = {**decision, "reason": (
                f"{decision['reason']}; beside a resident long job ({named}): {sums}, over the "
                f"{resource_headroom.RESERVE_FOR_UNDECLARED_MB} MB floor")}
    if decision["admitted"]:
        # FIRST IN, FIRST OUT: refused by the hold, the runner takes its place in the landings
        # register, and landings that register after it wait behind it (2026-11-08: a stream of
        # overlapping landings had held every cycle from 03:59 UTC).
        hold = resource_headroom.landing_hold_reason(wait_as="sim-runner")
        if hold:
            decision = {**decision, "admitted": False, "reason": hold}
    else:
        # Not waiting on landings, so it must not hold them while memory or a long job refuses it.
        resource_headroom.withdraw_waiter()
    if not decision["admitted"]:
        log(f"DEFERRED this cycle -- {decision['reason']}")
        resource_headroom.record_deferral(decision)
    return decision


def main() -> None:
    log("Simulation runner started")
    # A RESTART MUST NOT RESET THE PAUSE. See NEXT_RUN_FILE: this daemon is restarted on
    # deployment far more often than once per pause, and without this the derived cadence is
    # unreachable however the constant is set. Once at start-up only -- inside one process
    # lifetime the `time.sleep` at the foot of the loop is what holds the period.
    owed, why = pause_owed_from_a_previous_process()
    if owed > 0:
        log(f"Holding {owed:.0f}s before the first run — {why}")
        time.sleep(owed)
    was_held = False
    while True:
        was_held, should_skip = _check_hold(was_held)
        if should_skip:
            time.sleep(120)
            continue
        # The landing hold is asked LAST. A refusal after the queue clears hands the slot to the
        # next landing, so every other refusal is taken while the runner is still waiting.
        # A refusal here is not a wait on landings, so the runner gives up its place rather than
        # hold every landing behind a book that could not start anyway.
        book = book_checkout()
        if book["root"] is None:
            log(f"DEFERRED this cycle -- {book['reason']}")
        if (book["root"] is None
                or not code_admission(book["commit"], root=book["root"])["admitted"]
                or not book_admission(book["commit"])["admitted"]):
            resource_headroom.withdraw_waiter()
            time.sleep(DEFERRAL_RETRY_SECONDS)
            continue
        if not cycle_admission()["admitted"]:
            time.sleep(DEFERRAL_RETRY_SECONDS)
            continue
        try:
            # Held for the whole cycle, so the box's one ledger counts it (director, 2026-10-08);
            # the child run sees ADMITTED_ENV and does not queue against its own reservation.
            with resource_headroom.reservation("sim_run"):
                os.environ[resource_headroom.ADMITTED_ENV] = "sim_run"
                try:
                    success = run_simulation(book["commit"], root=book["root"])
                finally:
                    os.environ.pop(resource_headroom.ADMITTED_ENV, None)
        except Exception as exc:
            log(f"Unexpected error in run_simulation: {type(exc).__name__}: {exc}")
            notify(f"[SIM] Unexpected crash: {type(exc).__name__}: {exc}", kind="real_alarm")
            # PRODUCER HEALTH (RUNG 1d): a crash INSIDE run_simulation never reached the
            # terminal writes above, so it is recorded here -- otherwise the one failure
            # mode that skips the bookkeeping is the one that leaves no counter.
            record_run_outcome(False, detail=f"{type(exc).__name__}: {exc}")
            success = False
        wait = BETWEEN_RUN_PAUSE_SECONDS if success else 300
        # Recorded BEFORE the sleep, not after it: the whole failure being closed is this process
        # not surviving to the other side of the sleep.
        record_next_run_not_before(time.time() + wait)
        log(f"Waiting {wait}s before next run...")
        time.sleep(wait)


if __name__ == "__main__":
    try:  # seat guard, FIRST act -- refuse to start on foreign soil (background/_seat.py)
        from background._seat import refuse_if_foreign
    except ModuleNotFoundError:  # launched as `python3 background/sim_runner.py`
        from _seat import refuse_if_foreign
    refuse_if_foreign("sim_runner")
    if sys.argv[1:2] == ["--promote"] and len(sys.argv) == 3:
        print(f"wrote {promote_by_hand(sys.argv[2])}; background_worker's sweep offers it to the publisher")
    else:
        main()

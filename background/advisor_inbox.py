"""The advisor's inbox: the advisor pushes signed commits to `advisor/inbox`, and the machine lands
them on `main` through its own gates.

Director, Mon 7 Dec 07:58 GMT: "Yes fix it." -- to the advisor's proposal after every advisor relay
had been committed with the hooks off (`core.hooksPath=/dev/null`) and pushed straight to `main`,
which CLAUDE.md names a wall, and after his phone began holding those pushes for his approval, which
puts a gate on his path (docs/staging/advisor/done/DIRECTOR_STEER_THE_ADVISOR_PUSHES_TO_AN_INBOX_
BRANCH_AND_THE_MACHINE_LANDS_IT_THROUGH_ITS_GATES_2026-12-07.md).

THE ROUTE. Each supervisor cycle calls `tick()`: one `git ls-remote` for the inbox tip, nothing more
when it has already been judged. A new tip is fetched and judged (`judge`): every commit on it that
`origin/main` lacks must verify against the advisor's pinned key (the same `allowedSignersFile` the
channel's `provenance` uses), must not be a merge, and must touch only `docs/staging/advisor/`.
A refused tip is recorded with its reasons; an accepted one is landed by a detached unit running
`tools.surgical_land --merge <sha>` -- the full pre-commit and commit-msg chain against the tree the
merge would create. The landing is a MERGE on purpose: the advisor's signed commit stays in `main`'s
history as the commit that last touched each file, so `advisor_channel.provenance` grants it his
voice unchanged. A squash or a content landing would make every relay read as unsigned.

THE RECORD IS TRACKED (`STATE_REL`) so a refusal reaches origin, where the advisor reads: a refused
tip, or a landing the gates refused, lands the record itself. The first successful landing also
appends a stretch-log entry, so the advisor can see the cut-over has happened.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from background.advisor_channel import ADVISOR_DIR_REL, ALLOWED_SIGNERS  # noqa: E402

INBOX_BRANCH = "advisor/inbox"
INBOX_TRACKING_REF = "refs/remotes/origin/advisor/inbox"
STATE_REL = "docs/observability/advisor_inbox.json"
JOB = "advisor-inbox-land"
NEXT_TRAILER = "NEXT: none -- an advisor relay, landed from the inbox; the drawn file is the work"


def _git(root: Path, *args: str, timeout: int = 60) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-c", f"gpg.ssh.allowedSignersFile={ALLOWED_SIGNERS}", *args],
                          cwd=str(root), capture_output=True, text=True, timeout=timeout)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def read_state(root: Path) -> dict:
    try:
        return json.loads((root / STATE_REL).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def write_state(root: Path, state: dict) -> None:
    from background.live_ledger_guard import guard_live_ledger_write
    guard_live_ledger_write(root / STATE_REL, writer="advisor_inbox.write_state")
    (root / STATE_REL).write_text(json.dumps(state, indent=2, sort_keys=True) + "\n",
                                  encoding="utf-8")


def remote_tip(root: Path) -> str | None:
    """The inbox tip on origin, by one `ls-remote`, or None when there is no inbox branch."""
    out = _git(root, "ls-remote", "origin", f"refs/heads/{INBOX_BRANCH}", timeout=30)
    if out.returncode != 0 or not out.stdout.strip():
        return None
    return out.stdout.split()[0]


def judge(root: Path, tip: str, base: str = "origin/main") -> tuple[list[str], list[str]]:
    """(the commits `base` lacks, every reason they may not land). Empty reasons = landable."""
    listed = _git(root, "rev-list", "--reverse", tip, "--not", base)
    if listed.returncode != 0:
        return [], [f"the inbox tip {tip[:10]} could not be listed against {base}: "
                    f"{listed.stderr.strip()[:200]}"]
    commits = listed.stdout.split()
    reasons: list[str] = []
    prefix = ADVISOR_DIR_REL.rstrip("/") + "/"
    for sha in commits:
        parents = _git(root, "rev-list", "--parents", "-n", "1", sha).stdout.split()[1:]
        if len(parents) != 1:
            reasons.append(f"{sha[:10]} has {len(parents)} parents: the inbox takes plain commits "
                           "on main's history, not merges or a new root")
            continue
        if _git(root, "verify-commit", sha).returncode != 0:
            reasons.append(f"{sha[:10]} is not signed by the advisor's pinned key "
                           f"(tools/{ALLOWED_SIGNERS.name})")
        paths = _git(root, "diff-tree", "--no-commit-id", "--name-only", "-r", "--no-renames",
                     sha).stdout.split("\n")
        outside = sorted(p for p in paths if p and not p.startswith(prefix))
        if outside:
            reasons.append(f"{sha[:10]} touches {len(outside)} path(s) outside {prefix}: "
                           + ", ".join(outside[:5]) + ("..." if len(outside) > 5 else ""))
    return commits, reasons


def _landing_message(tip: str, commits: list[str], root: Path) -> str:
    subjects = [_git(root, "log", "-1", "--format=%s", c).stdout.strip() for c in commits]
    return (f"advisor: land the inbox at {tip[:10]} ({len(commits)} signed commit(s))\n\n"
            + "\n".join(f"- {s}" for s in subjects)
            + "\n\nLanded by background/advisor_inbox.py through the full gates; the advisor's "
              "signed commits stay in history, so the channel's provenance check reads them.\n\n"
            + NEXT_TRAILER + "\n")


def _launch(root: Path, tip: str) -> str:
    from background import launch_long_job
    try:
        launch_long_job.launch(JOB, [sys.executable, "-m", "background.advisor_inbox", "--land", tip],
                               artefact=str(root / STATE_REL), workdir=str(root),
                               description=f"land advisor inbox {tip[:10]}")
    except launch_long_job.LaunchRefused as exc:
        return f"landing not launched: {exc}"
    return f"landing launched for {tip[:10]}"


def _first_landing(root: Path, state: dict, tip: str) -> list[str]:
    """Record the first inbox landing once, in the state and the stretch log; the paths to land."""
    if state.get("first_landed"):
        return []
    state["first_landed"] = {"tip": tip, "at": _now()}
    from tools import stretch_log
    stretch_log.append(
        "advisor inbox: the first relay landed from advisor/inbox through the gates",
        f"The advisor's inbox branch landed on main at {tip[:10]} through `tools.surgical_land "
        "--merge`, hooks on. From here the advisor pushes to `advisor/inbox` only, never to "
        "`main` (director, 7 Dec 07:58 GMT: \"Yes fix it.\").")
    return [str(stretch_log.LOG.relative_to(REPO_ROOT))]


def tick(root: Path = REPO_ROOT, *, launch=_launch) -> str:
    """One supervisor cycle's look at the inbox. Returns a log line; never raises for a git miss."""
    tip = remote_tip(root)
    if tip is None:
        return "advisor inbox: no inbox branch on origin"
    state = read_state(root)
    if state.get("tip") == tip and state.get("verdict") in ("landed", "refused"):
        return f"advisor inbox: {tip[:10]} already {state['verdict']}"
    from background import launch_long_job
    if state.get("tip") == tip and state.get("verdict") == "landing" and \
            launch_long_job.name_is_held(launch_long_job.unit_name(JOB)):
        return f"advisor inbox: {tip[:10]} landing in flight"
    _git(root, "fetch", "-q", "origin", f"+refs/heads/{INBOX_BRANCH}:{INBOX_TRACKING_REF}",
         "main", timeout=120)
    commits, reasons = judge(root, tip)
    if not commits:
        state.update(tip=tip, verdict="landed", reasons=[], at=_now())
        write_state(root, state)
        return f"advisor inbox: {tip[:10]} is already on main"
    if reasons:
        state.update(tip=tip, verdict="refused", reasons=reasons, at=_now())
        write_state(root, state)
        return f"advisor inbox: {tip[:10]} REFUSED -- " + "; ".join(reasons)
    state.update(tip=tip, verdict="landing", reasons=[], at=_now())
    write_state(root, state)
    return "advisor inbox: " + launch(root, tip)


def land(root: Path, tip: str, *, runner=subprocess.run) -> int:
    """The detached unit's body: gate and land the merge, then record the outcome."""
    state = read_state(root)
    commits, reasons = judge(root, tip)
    rc = 1
    if not reasons and commits:
        argv = [sys.executable, "-u", "-m", "tools.surgical_land", "--merge", tip,
                "-m", _landing_message(tip, commits, root)]
        done = runner(argv, cwd=str(root), capture_output=True, text=True)
        rc = done.returncode
        print(done.stdout[-4000:], done.stderr[-4000:], sep="\n")
        if rc != 0:
            tail = [ln for ln in (done.stdout + done.stderr).splitlines() if ln.strip()][-6:]
            reasons = [f"the gates refused the merge of {tip[:10]} (surgical_land rc {rc}): "
                       + " | ".join(tail)]
    elif not commits:
        rc = 0
    record = [STATE_REL]
    if rc == 0:
        state.update(tip=tip, verdict="landed", reasons=[], at=_now())
        record += _first_landing(root, state, tip)
    else:
        state.update(tip=tip, verdict="refused", reasons=reasons, at=_now())
    write_state(root, state)
    if rc == 0 and len(record) == 1:
        return 0      # an ordinary landing is visible on origin as the merge itself
    msg = (f"advisor inbox: {state['verdict']} {tip[:10]}"
           + ("" if rc == 0 else " -- " + "; ".join(reasons))[:300]
           + "\n\nThe record the advisor reads on origin (background/advisor_inbox.py).\n\n"
           + NEXT_TRAILER + "\n")
    runner([sys.executable, "-u", "-m", "tools.surgical_land", "-m", msg, *record],
           cwd=str(root))
    return rc


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    act = ap.add_mutually_exclusive_group(required=True)
    act.add_argument("--tick", action="store_true", help="one supervisor cycle's look")
    act.add_argument("--land", metavar="SHA", help="(the detached unit) gate and land this tip")
    act.add_argument("--judge", metavar="REF", help="print the verdict on REF without landing")
    args = ap.parse_args(argv)
    if args.tick:
        print(tick())
        return 0
    if args.land:
        return land(REPO_ROOT, args.land)
    commits, reasons = judge(REPO_ROOT, args.judge)
    print(f"{len(commits)} commit(s) main lacks; " + ("; ".join(reasons) or "landable"))
    return 1 if reasons else 0


if __name__ == "__main__":
    # SEAT GUARD, FIRST ACT: this lands on the shared tree's main, so never on a foreign tree.
    from background._seat import refuse_if_foreign

    refuse_if_foreign("advisor_inbox")
    raise SystemExit(main())

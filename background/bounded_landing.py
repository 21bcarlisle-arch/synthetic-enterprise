"""A landing started inside a bounded executor turn runs in a unit of its own, so the turn's teardown
cannot kill it.

THE DEFECT. `seat-executor.service` is `Type=oneshot` with `KillMode=control-group`: when the turn
returns, systemd SIGKILLs everything left in its cgroup. A `surgical_land` takes 10-30 minutes of
gates, so one started late in a 5400 s turn is still running at teardown and dies there. It happened
twice on 22 Nov, and `doomed_at_teardown` logged each one by name the moment before the kill:

  * 01:10Z and 02:45Z, the GSOP turn: `tools.surgical_land --drops simulation/gain_registration.py`
    (pids 2309122, 3176409), killed mid-pre-commit. The work was redone and landed as 20a58061f.
  * 07:15Z, the reg 6C turn: pid 945604, killed mid-pre-commit; 08:56Z, its retry (pid 2268653),
    the same way. Five turns in a row that day ran to 5400 s and landed nothing.

THE ROUTE. `tools/surgical_land.main` calls `hand_off` before it gates anything. Outside an executor
turn (`SE_SEAT_EXECUTOR` unset) it returns None and nothing changes. Inside one, it re-runs the same
argv in a transient `longjob-land-*` unit through `background/launch_long_job` (the one launcher:
`systemd_run_argv`, `verify_detached`, and a liveness record that `holds` the worktree, so the next
turn's salvage-and-reset leaves it alone -- see `seat_executor.worktree_is_live`). Once the unit is
verified running it RETURNS AT ONCE with `DETACHED_RC` and a line telling the turn to end; it used
to follow the unit to its exit, and that wait was most of every timed-out turn (see `hand_off`).
The executor reads the in-flight record as LANDING IN FLIGHT and settles the claim when the unit
exits (`seat_executor.settle_landing_in_flight`). When the landing succeeds and the executor named
the claim (`SE_WORK_ID`), the unit also promotes it, because a landed commit that never reaches
origin is lost at the next turn's reset just as surely as a killed one. A promotion that loses the
race to a moved origin is re-landed and promoted again inside the same unit (`promote_until_landed`),
so one landing is one register row whose exit says whether its content reached origin. The unit then
writes the landed sha to the turn's `SE_LANDED_SIGNAL`, or to `default_signal(work_id)` when it set
none, so a continuation held
on this landing is released even when the turn that armed it has already ended.

THE MESSAGE IS ASKED BEFORE THE UNIT IS ARMED (`dry_run_message_gate`, 2026-12-03). A detached
unit refuses a message the turn can no longer fix: on 3 Dec seven landings died at the `NEXT:`
gate after their turns had ended (`/var/tmp/longjob-land-se-seat-executor-{1796269644,...,
1796288816}.log`), one taking a record no ref kept (D48, 06:47Z) and two the EP1 admission
dispositions. The `commit-msg` chain reads only the message and the staged tree and takes seconds,
so it runs in the turn, against the tree the landing would create, and a red is printed here and
nothing is armed.

IF THE HAND-OFF CANNOT BE MADE (no systemd, a refusal), the landing runs in place only when the turn
has longer left than `LANDING_WINDOW_SECONDS`. Inside that window it is REFUSED BY NAME and the
diff is saved to a `refs/salvage/bounded-landing/*` ref, so the work outlives the refusal.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

#: Set by `seat_executor.run_once` on the turn's environment.
TURN_ENV = "SE_SEAT_EXECUTOR"
DEADLINE_ENV = "SE_TURN_DEADLINE"
WORK_ID_ENV = "SE_WORK_ID"
#: Set by a TURN that holds a continuation on its own landing (`DO NOT DRAW BEFORE <path> EXISTS`):
#: an absolute path the landing unit writes the landed sha to once the content is on origin. WHY
#: (2026-11-25): MSC increment A landed in its unit after its turn had ended, so nothing wrote the
#: file B was held on and B waited until a human wrote it by hand
#: (docs/staging/SEAT_FINDING_A_LANDING_FINISHED_BY_ITS_OWN_UNIT_HANDS_NOTHING_ON_2026-11-25.md).
#: The unit is the only process alive when such a landing finishes, so the unit writes it.
LANDED_SIGNAL_ENV = "SE_LANDED_SIGNAL"
#: Set inside the landing unit, so the landing it runs does not hand off a second time.
IN_UNIT_ENV = "SE_DETACHED_LANDING"

#: How long before the turn's kill a landing can no longer be trusted to finish in place. Not a
#: domain constant: `launch_long_job.LANDING_HOLD_SECONDS` records that "a landing's gate takes
#: 10-30 minutes", and the reg 6C landing (pid 945604) was still in pre-commit when the 07:15Z
#: teardown killed it. The top of that range is the window.
LANDING_WINDOW_SECONDS = 30 * 60

SALVAGE_REF_PREFIX = "refs/salvage/bounded-landing/"


def seconds_left(env=None, now: float | None = None) -> float | None:
    """Seconds until the turn is killed, or None when the executor did not say."""
    env = os.environ if env is None else env
    try:
        return float(env[DEADLINE_ENV]) - (time.time() if now is None else now)
    except (KeyError, ValueError):
        return None


def in_bounded_turn(env=None) -> bool:
    env = os.environ if env is None else env
    return env.get(TURN_ENV) == "1" and not env.get(IN_UNIT_ENV)


def save_salvage_ref(cwd: str, *, now: float | None = None, runner=subprocess.run) -> str | None:
    """Save the worktree's whole diff against HEAD (untracked files included) as a blob under a
    salvage ref, and return the ref. Uses a throwaway index, so the worktree's own index, HEAD and
    files are untouched. None when git refuses; the caller says so."""
    stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime(now))
    ref = f"{SALVAGE_REF_PREFIX}{Path(cwd).resolve().name}-{stamp}"
    index = Path("/tmp") / f"se-bounded-landing-index-{os.getpid()}"
    env = dict(os.environ, GIT_INDEX_FILE=str(index))
    try:
        for args in (["read-tree", "HEAD"], ["add", "--all", "--", "."]):
            if runner(["git", *args], cwd=cwd, env=env, capture_output=True,
                      timeout=300).returncode != 0:
                return None
        diff = runner(["git", "diff", "--cached", "--binary", "HEAD"], cwd=cwd, env=env,
                      capture_output=True, timeout=300)
        if diff.returncode != 0:
            return None
        blob = runner(["git", "hash-object", "-w", "--stdin"], cwd=cwd, input=diff.stdout,
                      capture_output=True, timeout=60)
        sha = (blob.stdout or b"").decode().strip()
        if blob.returncode != 0 or not sha:
            return None
        if runner(["git", "update-ref", ref, sha], cwd=cwd, capture_output=True,
                  timeout=60).returncode != 0:
            return None
        return ref
    except (OSError, subprocess.SubprocessError):
        return None
    finally:
        index.unlink(missing_ok=True)


def unit_environment(env, cwd: str, unit: str) -> dict:
    """What the landing unit is given of the turn's environment: its claim, and the file to write
    when it lands. A relative signal path is resolved against the worktree, which is the unit's own
    working directory too, so both name the same file."""
    unit_env = {IN_UNIT_ENV: unit, "PYTHONPATH": cwd}
    if env.get(WORK_ID_ENV):
        unit_env[WORK_ID_ENV] = env[WORK_ID_ENV]
    if env.get(LANDED_SIGNAL_ENV):
        unit_env[LANDED_SIGNAL_ENV] = str(Path(cwd, env[LANDED_SIGNAL_ENV]))
    elif env.get(WORK_ID_ENV):
        # A DETACHED LANDING ALWAYS HAS A SIGNAL: the turn ends before it lands, so the file is
        # the only thing a continuation can be held on (`default_signal`).
        unit_env[LANDED_SIGNAL_ENV] = default_signal(env[WORK_ID_ENV])
    return unit_env


def default_signal(work_id: str) -> str:
    """The landed-signal file of a detached landing whose turn set none."""
    safe = "".join(c if c.isalnum() or c in "-_." else "-" for c in work_id)[:120]
    return f"/var/tmp/se-landed-{safe}.sha"


#: Where `hand_off` leaves the record of a landing it detached, one file per unit, so the executor
#: can tell a turn whose landing is IN FLIGHT from a turn that landed nothing
#: (`seat_executor.landing_in_flight`). An env override, read at call time, so tests never touch
#: the live records.
IN_FLIGHT_DIR_ENV = "SE_LANDING_IN_FLIGHT_DIR"


def in_flight_dir() -> Path:
    return Path(os.environ.get(IN_FLIGHT_DIR_ENV) or "/var/tmp")


def in_flight_record(unit: str) -> Path:
    return in_flight_dir() / f"{unit}.inflight.json"


def in_flight_records() -> list:
    """Every readable in-flight record; an unreadable one is skipped, never raised."""
    out = []
    for f in sorted(in_flight_dir().glob("longjob-land-*.inflight.json")):
        try:
            out.append(json.loads(f.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            continue
    return out


def _write_in_flight(unit: str, log: str, cwd: str, env, now: float | None) -> dict:
    rec = {"unit": unit, "log": log, "worktree": cwd, "work_id": env.get(WORK_ID_ENV) or "",
           "signal": unit_environment(env, cwd, unit).get(LANDED_SIGNAL_ENV) or "",
           "detached_at": time.time() if now is None else now}
    try:
        in_flight_record(unit).write_text(json.dumps(rec), encoding="utf-8")
    except OSError as exc:
        rec["unwritten"] = str(exc)
    return rec


def _unit_is_running(unit: str) -> bool:
    from background import launch_long_job as llj

    return llj.name_is_held(unit)


def signal_holder(signal: str, *, running=None) -> dict | None:
    """The in-flight record of a landing unit STILL RUNNING that will write `signal`, or None.

    WHY (2026-12-03). Two landings from one turn inherit one `SE_WORK_ID`, so both get one
    signal: 48adef227 (unit -1796284213) and the unrelated front-page re-land c2f230698 (unit
    -1796284281) each wrote /var/tmp/se-landed-ep1-held-out-replication-can-be-admitted-by-the-box.sha.
    The order held by luck of the lock; had the first been refused, the second would have released
    what was held on the first, on a base lacking what it waits for."""
    running = running or _unit_is_running
    want = os.path.normpath(signal)
    for rec in in_flight_records():
        held = rec.get("signal") or ""
        if held and os.path.normpath(held) == want and rec.get("unit") and running(rec["unit"]):
            return rec
    return None


def write_landed_signal(path: str, worktree: Path, *, runner=subprocess.run) -> str | None:
    """Write the worktree's HEAD sha (the commit the promotion put on origin) to `path`, whole or
    not at all: a temporary file renamed into place, so a waiter never reads a half-written file.
    Returns the sha, or None with the reason printed when it could not."""
    try:
        res = runner(["git", "rev-parse", "HEAD"], cwd=str(worktree), capture_output=True,
                     text=True, timeout=60)
        sha = (res.stdout or "").strip()
        if res.returncode != 0 or not sha:
            raise OSError(f"git rev-parse HEAD said rc={res.returncode}: {res.stderr!r}")
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp = target.with_name(f".{target.name}.{os.getpid()}.tmp")
        tmp.write_text(sha + "\n", encoding="utf-8")
        os.replace(tmp, target)
    except (OSError, subprocess.SubprocessError) as exc:
        print(f"LANDED, but the signal file {path} could NOT be written ({exc}); whatever is held "
              "on it waits until it is written by hand.", flush=True)
        return None
    print(f"landed signal written: {path} holds {sha[:9]}", flush=True)
    return sha


def _launch(argv: list, cwd: str, env, *, runner=subprocess.run) -> tuple[str, str]:
    """Start the landing in its own unit and record it. Returns `(unit, log)`; raises
    `launch_long_job.LaunchRefused` with the reason when it cannot."""
    from background import launch_liveness
    from background import launch_long_job as llj

    job = f"land-{Path(cwd).name}-{int(time.time())}"
    unit = llj.unit_name(job)
    log = f"/var/tmp/{unit}.log"
    unit_env = unit_environment(env, cwd, unit)
    # THE ARGV GOES BY FILE, NOT ON THE COMMAND LINE: systemd expands `${VAR}` in a unit's
    # ExecStart (measured on systemd 259), so a commit message would be rewritten in transit.
    argv_file = Path(f"/var/tmp/{unit}.argv.json")
    argv_file.write_text(json.dumps(list(argv)), encoding="utf-8")
    command = [sys.executable, "-m", "background.bounded_landing", "--run-file", str(argv_file)]
    run = llj.systemd_run_argv(unit, command, workdir=cwd, log=log, env=unit_env,
                               description=f"surgical_land from a bounded turn in {cwd} "
                                           "(background.bounded_landing)")
    try:
        res = runner(run, capture_output=True, text=True, timeout=120)
    except (OSError, subprocess.SubprocessError) as exc:
        raise llj.LaunchRefused(f"`systemd-run` could not be run: {exc}") from exc
    if res.returncode != 0:
        raise llj.LaunchRefused(f"`systemd-run` refused with rc={res.returncode}: "
                                f"{(res.stderr or res.stdout or '').strip()[:300]}")
    detached, why = llj.verify_detached(unit, runner=runner)
    if detached is False:
        llj.stop(unit, runner=runner)
        raise llj.LaunchRefused(f"the detach did not hold: {why}")
    try:
        launch_liveness.record(job, unit, log, log=log, workdir=cwd, holds=[cwd])
    except Exception as exc:  # noqa: BLE001 - unrecorded must not stay running (launch_long_job)
        llj.stop(unit, runner=runner)
        raise llj.LaunchRefused(f"its liveness record could not be written ({exc})") from exc
    return unit, log


def _follow(unit: str, log: str, left: float | None, *, out) -> int:
    from background import launch_long_job as llj

    deadline = llj.FOLLOW_DEADLINE_SECONDS if left is None else max(left, 60.0)
    llj.follow_unit(unit, log, deadline_seconds=deadline, poll_seconds=10.0,
                    say=lambda line: print(line, file=out))
    try:
        print(Path(log).read_text(errors="replace"), file=out)
    except OSError as exc:
        print(f"(the landing's log {log} could not be read: {exc})", file=out)
    if llj.name_is_held(unit):
        print(f"the landing is STILL RUNNING in {unit}; it will finish and promote without this "
              "turn. Ask it: `systemctl --user status " + unit + "`.", file=out)
        return 75  # EX_TEMPFAIL: not a result yet
    fields = llj._show(unit, "ExecMainStatus") or {}
    try:
        return int(fields.get("ExecMainStatus") or 1)
    except ValueError:
        return 1


#: `hand_off`'s exit status for a landing DETACHED to its unit: EX_TEMPFAIL, not a result yet.
DETACHED_RC = 75
#: `hand_off`'s exit status when the landing's message is refused by its `commit-msg` chain.
MESSAGE_RED_RC = 5
MSG_HOOK_REL = "tools/git-hooks/commit-msg"
#: Not a domain constant: the chain is four short Python gates (`MESSAGE_GATE_TIMEOUT_SECONDS` in
#: `tools/surgical_land` bounds the same chain inside the unit); a hung dry run must not eat the turn.
DRY_RUN_TIMEOUT_SECONDS = 300


def _landing_tree(args, root: Path) -> tuple[str, str]:
    """(HEAD, the tree this landing would create), built the way the unit's extract builds it."""
    from tools import surgical_land as sl

    content: dict = {k: None for k in args.content_remove}
    for spec in args.content:
        repo_path, _, src = spec.partition("=")
        content[repo_path] = Path(src).read_bytes()
    parent = sl._git_text(root, "rev-parse", "HEAD")
    return parent, sl.build_resulting_tree(root, list(args.paths), parent, content)


def dry_run_message_gate(argv: list, cwd: str, *, runner=subprocess.run) -> tuple[int | None, str]:
    """Run HEAD's `commit-msg` chain on this landing's message, with a throwaway index holding the
    tree the landing would create, so the level-move and REUSE legs read the same staged change
    the unit's extract would show them. Returns `(rc, gate output)`, or `(None, why)` when the dry
    run did not run.

    NOT RUN IS NOT GREEN, AND IT IS NOT A REFUSAL EITHER: the unit still runs the real chain, so a
    dry run that cannot run costs only the early warning, and it says so by name. A `--merge` is not
    dry-run: its REUSE leg subtracts the other parent's modules by `MERGE_HEAD`, which only the
    extract carries, so a dry run here would ask the merge to justify the trunk's own modules."""
    from tools import surgical_land as sl

    try:
        args, _ = sl.build_parser().parse_known_args(list(argv))
    except SystemExit:
        return None, "its argv did not parse; surgical_land will say why"
    if args.verify or not args.message:
        return None, "it is not a landing"
    if args.merge:
        return None, "a --merge landing's REUSE leg needs MERGE_HEAD, which only the extract has"
    root = Path(cwd)
    try:
        parent, tree = _landing_tree(args, root)
        hook = runner(["git", "show", f"{parent}:{MSG_HOOK_REL}"], cwd=cwd, capture_output=True,
                      timeout=60)
        if hook.returncode != 0:
            return None, f"HEAD has no {MSG_HOOK_REL}"
        with tempfile.TemporaryDirectory(prefix="se-msg-dry-run-") as tmp:
            index, msg, chain = (Path(tmp, n) for n in ("index", "COMMIT_EDITMSG", "commit-msg"))
            chain.write_bytes(hook.stdout)
            msg.write_text(args.message, encoding="utf-8")
            env = dict(os.environ, GIT_INDEX_FILE=str(index))
            if runner(["git", "read-tree", tree], cwd=cwd, env=env, capture_output=True,
                      timeout=60).returncode != 0:
                return None, f"the landing's tree {tree[:9]} could not be read into an index"
            r = runner(["sh", str(chain), str(msg)], cwd=cwd, env=env, capture_output=True,
                       text=True, timeout=DRY_RUN_TIMEOUT_SECONDS)
    except Exception as exc:  # noqa: BLE001 - named in the output; the unit still gates
        return None, f"{type(exc).__name__}: {exc}"
    return r.returncode, (r.stdout or "") + (r.stderr or "")


#: `hand_off`'s exit status when a cheap pre-commit gate is red on the tree the landing would create.
CHEAP_GATE_RED_RC = 6


def cheap_gates_in_index() -> tuple[int, str]:
    """The pre-commit gates that refused six executor landings on 7-8 Dec, run against the index in
    `GIT_INDEX_FILE` (the tree a landing would create) with HEAD as its parent: the staging branch of
    `pre_commit_test_gate.main` (landed claims, severity header, room, chain to the map), the
    store-record check, `level_promotion_gate`, and the ruff shrink-only ratchet
    (`test_no_changed_file_gains_a_ruff_violation`) on each staged Python file. Each red is named by
    its gate. These are the gates' own functions, not copies; the unit still runs the whole chain.

    NOT `_class_consolidation_check` (`finding_classes --check`): it reads the WORKING tree, so in a
    shared tree it reds on other lanes' unlanded documents -- measured on its first probe, 8 Dec:
    three TWO ROOMS lines this landing did not write. A false refusal here costs more than the
    death it saves, because nothing is armed at all."""
    from tools import pre_commit_test_gate as g

    staged = g.staged_files()
    checks = [("_record_landing_claim_check", g._record_landing_claim_check)]
    if any(p.startswith(g.STAGING_ROOM_PREFIX) for p in staged):
        checks = [("_landed_manifest_check", g._landed_manifest_check),
                  ("_staging_severity_check", g._staging_severity_check),
                  ("_staging_room_check", g._staging_room_check),
                  ("_staging_chain_check", g._staging_chain_check)] + checks
    reds = []
    for name, check in checks:
        ok, detail = check(staged)
        if not ok:
            reds.append(f"pre_commit_test_gate.{name}: {detail}")
    level = subprocess.run([sys.executable, "tools/level_promotion_gate.py"], capture_output=True,
                           text=True, timeout=DRY_RUN_TIMEOUT_SECONDS)
    if level.returncode != 0:
        reds.append(f"tools/level_promotion_gate.py (rc={level.returncode}): "
                    + (level.stderr or level.stdout).strip())
    for rel in (p for p in staged if p.endswith(".py")):
        before = _ruff_counts(f"HEAD:{rel}", rel)
        after = _ruff_counts(f":{rel}", rel)
        rose = {k: (before.get(k, 0), v) for k, v in after.items() if v > before.get(k, 0)}
        if rose:
            reds.append("tests/architecture/test_static_quality_ratchet.py::test_no_changed_file_"
                        f"gains_a_ruff_violation: {rel} gained "
                        + ", ".join(f"{k} {b}->{a}" for k, (b, a) in sorted(rose.items())))
    return (1 if reds else 0), "\n".join(reds)


def _ruff_counts(spec: str, rel: str) -> dict:
    """Ruff violation counts by code for the blob `spec`, linted as if it lived at `rel`; a blob
    that does not exist (a new file's HEAD side) counts nothing."""
    blob = subprocess.run(["git", "show", spec], capture_output=True, text=True, timeout=60)
    if blob.returncode != 0:
        return {}
    r = subprocess.run([sys.executable, "-m", "ruff", "check", "--output-format=json",
                        "--stdin-filename", rel, "-"], input=blob.stdout, capture_output=True,
                       text=True, timeout=120)
    if r.returncode not in (0, 1):
        raise RuntimeError(f"ruff exit {r.returncode}: {r.stderr.strip()[-200:]}")
    counts: dict = {}
    for item in json.loads(r.stdout or "[]"):
        code = item.get("code") or "invalid-syntax"
        counts[code] = counts.get(code, 0) + 1
    return counts


def dry_run_cheap_gates(argv: list, cwd: str, *, runner=subprocess.run) -> tuple[int | None, str]:
    """`cheap_gates_in_index` on the tree this landing would create, in a child process holding a
    throwaway index of that tree. `(rc, what was red)`, or `(None, why)` when it did not run --
    which, as for the message dry run, arms the landing: the unit still runs every gate."""
    from tools import surgical_land as sl

    try:
        args, _ = sl.build_parser().parse_known_args(list(argv))
    except SystemExit:
        return None, "its argv did not parse; surgical_land will say why"
    if args.verify or not args.message:
        return None, "it is not a landing"
    if args.merge:
        return None, "a --merge landing's change set is the other parent's, which only the extract has"
    try:
        _, tree = _landing_tree(args, Path(cwd))
        with tempfile.TemporaryDirectory(prefix="se-cheap-gates-") as tmp:
            env = dict(os.environ, GIT_INDEX_FILE=str(Path(tmp, "index")))
            if runner(["git", "read-tree", tree], cwd=cwd, env=env, capture_output=True,
                      timeout=60).returncode != 0:
                return None, f"the landing's tree {tree[:9]} could not be read into an index"
            r = runner([sys.executable, "-c", "import sys; from background.bounded_landing import "
                        "cheap_gates_in_index as c; rc, said = c(); print(said); sys.exit(rc)"],
                       cwd=cwd, env=env, capture_output=True, text=True,
                       timeout=DRY_RUN_TIMEOUT_SECONDS)
    except Exception as exc:  # noqa: BLE001 - named in the output; the unit still gates
        return None, f"{type(exc).__name__}: {exc}"
    if r.returncode not in (0, 1):
        return None, f"the dry run itself failed (rc={r.returncode}): {r.stderr.strip()[-400:]}"
    return r.returncode, (r.stdout or "").strip()


def hand_off(argv: list, *, cwd: str | None = None, env=None, launch=None, follow=None,
             salvage=None, now: float | None = None, out=None, running=None,
             message_gate=None, cheap_gates=None) -> int | None:
    """None: land in place. An int: the landing was handled here, and this is its exit status --
    `DETACHED_RC` when it is still running in its own unit and the turn should end, 4 when its
    landed signal is one a running unit already holds (`signal_holder`).

    IT NO LONGER FOLLOWS A RUNNING UNIT (2026-12-02). Following it to its exit was 503 of the 900
    minutes the week's ten timed-out turns spent, and four of those turns had set
    `SE_LANDED_SIGNAL`, so knowing the door did not stop the wait
    (docs/staging/SEAT_FINDING_THE_NO_WAITING_CHARTER_STOPPED_BOOK_WAITS_BUT_TICKS_STILL_TIME_OUT_
    WAITING_ON_THEIR_OWN_LANDING_2026-11-25.md). The unit lands, promotes under `SE_WORK_ID` and
    writes the signal; the executor reads the in-flight record and settles the claim when the unit
    exits. Only a unit that is NOT running once launched (it finished, or never started) is
    followed, which then returns at once with its real status.

    `MESSAGE_RED_RC` when the landing's message is refused by `dry_run_message_gate`: nothing is
    armed, and the gate's own words are printed while the turn can still fix the message.
    `CHEAP_GATE_RED_RC` when `dry_run_cheap_gates` finds a cheap pre-commit gate red: likewise.
    Message first: it is the cheaper question."""
    env = os.environ if env is None else env
    out = out or sys.stdout
    if not in_bounded_turn(env):
        return None
    cwd = str(Path(cwd or os.getcwd()).resolve())
    launch = launch or _launch
    follow = follow or _follow
    running = running or _unit_is_running
    salvage = salvage or save_salvage_ref
    left = seconds_left(env, now)
    signal = unit_environment(env, cwd, "").get(LANDED_SIGNAL_ENV)
    holder = signal_holder(signal, running=running) if signal else None
    if holder:
        print(f"REFUSED: this landing would write the landed signal {signal}, which "
              f"{holder['unit']} (log {holder.get('log', '?')}) is still running to write. One "
              "signal file releases what is held on ONE landing; a second writer releases it on "
              "whichever lands, refused or not. Name this landing's own signal and re-run: "
              f"`{LANDED_SIGNAL_ENV}=/var/tmp/se-landed-<what-this-lands>.sha python3 -m "
              "tools.surgical_land ...`. Nothing was gated or changed.", file=out)
        return 4
    mrc, said = (message_gate or dry_run_message_gate)(list(argv), cwd)
    if mrc is None:
        print(f"MESSAGE DRY RUN NOT RUN ({said}); the unit still runs the real chain.", file=out)
    elif mrc != 0:
        print(f"REFUSED BEFORE ARMING: the `commit-msg` chain is RED (rc={mrc}) on this landing's "
              "message. A unit armed with it dies at this gate after the turn has ended, with "
              "nobody left to fix it. Fix the message and re-run; nothing was armed or changed. "
              f"The gate said:\n{said.rstrip()}", file=out)
        return MESSAGE_RED_RC
    grc, said = (cheap_gates or dry_run_cheap_gates)(list(argv), cwd)
    if grc is None:
        print(f"CHEAP-GATE DRY RUN NOT RUN ({said}); the unit still runs every gate.", file=out)
    elif grc != 0:
        print("REFUSED BEFORE ARMING: a cheap pre-commit gate is RED on the tree this landing "
              "would create. A unit armed with it holds the landing-gate lock, then dies at that "
              "gate after the turn has ended. Fix it and re-run; nothing was armed or changed. "
              f"Red:\n{said.rstrip()}", file=out)
        return CHEAP_GATE_RED_RC
    try:
        unit, log = launch(list(argv), cwd, env)
    except Exception as exc:  # noqa: BLE001 - every refusal is named below
        reason = str(exc) or repr(exc)
        if left is not None and left > LANDING_WINDOW_SECONDS:
            print(f"HAND-OFF FAILED ({reason}); {int(left)} s are left in this turn, more than the "
                  f"{LANDING_WINDOW_SECONDS} s landing window, so landing in place.", file=out)
            return None
        ref = salvage(cwd, now=now)
        when = "the executor did not say" if left is None else f"{int(left)} s"
        print(f"REFUSED: an in-cgroup surgical_land from a bounded turn with {when} left, inside "
              f"its {LANDING_WINDOW_SECONDS} s landing window, would be SIGKILLed at teardown, and "
              f"the hand-off to its own unit failed: {reason}. "
              + (f"The diff is saved: `git cat-file -p {ref} | git apply`." if ref else
                 "The diff could NOT be saved to a salvage ref; the next turn's fork_salvage "
                 "commit is the only copy."), file=out)
        return 3
    if running(unit):
        rec = _write_in_flight(unit, log, cwd, env, now)
        print(f"LANDING DETACHED to {unit}: the unit gates, lands, promotes under "
              f"{rec['work_id'] or '(no claim named)'} and writes {rec['signal'] or '(no signal)'} "
              f"once the content is on origin. Log: {log}. Do NOT run promote_worktree_landing or "
              "wait for it: hand on anything that needs this landing with "
              f"`DO NOT DRAW BEFORE {rec['signal']} EXISTS`, release nothing, and END THE TURN. "
              "The executor reads this landing as IN FLIGHT and settles the claim when the unit "
              "exits." + (f" (The in-flight record could NOT be written: {rec['unwritten']}; the "
                          "executor will read this turn as LANDED NOTHING.)"
                          if rec.get("unwritten") else ""), file=out)
        return DETACHED_RC
    print(f"HANDED OFF to {unit}, which is not running any more; reading its result. Log: {log}.",
          file=out)
    return follow(unit, log, left, out=out)


def _run_in_unit(argv: list) -> int:
    """What the unit runs: the landing, then, if it landed and a claim was named, the promotion."""
    from tools import pre_commit_test_gate, surgical_land

    work_id = os.environ.get(WORK_ID_ENV)
    # ONE HOLD from the landing's base read to its push: a waiter that re-reads origin on
    # acquiring the lock then sees this push, not the base before it (see `promote_until_landed`).
    with pre_commit_test_gate.LandingGateLock("land and promote {}".format(work_id or "")):
        rc = surgical_land.main(argv)
        if rc == 0 and work_id:
            rc = promote_until_landed(Path("."), work_id)
        signal = os.environ.get(LANDED_SIGNAL_ENV)
        if rc == 0 and signal:
            write_landed_signal(signal, Path("."))
    return rc


def promote_until_landed(worktree: Path, work_id: str, *, attempts: int | None = None,
                         say=None) -> int:
    """Promote the worktree's landing; when origin moved under it, re-land on the new origin and
    promote again, INSIDE THIS JOB. 0 once the landing's content is on origin, 2 otherwise.

    WHY (2026-11-23). This used to promote once and exit 2 on a lost race. The next turn then ran
    `surgical_land --merge origin/main` as a new job, which could lose the race again: 01:14-01:21Z,
    land-se-seat-executor-1795394035, -1795396520 and -1795396769 were registered DIED with their
    work reaching origin through three merges that authored nothing (f68028b7f, 755536805,
    965a59053). Every orientation reads that register to decide whether work was lost.

    A lost race is answered by `surgical_land.replay`: the same change as one commit on the new
    origin, gated again with tests selected only on what both sides touched. A merge is made only
    when replay says it does not apply (a path both sides changed, a merge landing). Any other
    refusal, and a red gate above all, ends the job refused on the first sight of it.
    """
    from tools import pre_commit_test_gate
    from tools import promote_worktree_landing as pwl
    from tools import surgical_land as sl

    say = say or (lambda line: print(line, flush=True))
    attempts = attempts or sl.DEFAULT_ATTEMPTS
    # THE PUSH IS INSIDE THE LANDING-GATE LOCK (2026-11-25). The replay re-reads origin once it
    # holds the lock; that only helps if a holder's landing has REACHED origin before it lets go.
    # Released at its gate's end, c355db288 pushed seconds after the waiter had already read the
    # base it was about to move.
    with pre_commit_test_gate.LandingGateLock("promote {}".format(work_id)):
        return _promote_holding_the_lock(worktree, work_id, attempts, say, pwl, sl)


def _promote_holding_the_lock(worktree, work_id, attempts, say, pwl, sl) -> int:
    for attempt in range(1, attempts + 1):
        say(f"landed; promoting for {work_id} (attempt {attempt} of {attempts})")
        try:
            result = pwl.promote(worktree, work_id=work_id)
        except pwl.AlreadyOnOrigin as exc:
            say(f"ON ORIGIN already, so nothing was lost: {exc}")
            return 0
        except pwl.NotFastForward as exc:
            moved_to = exc.remote_head
            say(f"lost the promotion race: {exc}")
        except pwl.PromotionRefused as exc:
            say(f"promotion for {work_id} REFUSED: {exc}")
            return 2
        else:
            say(f"promoted {result['commit'][:9]} -> origin/main ({len(result['paths'])} "
                f"path(s), from {result['from'][:9]})")
            say(result["binding"])
            return 0
        if attempt == attempts:
            break
        try:
            sha = sl.replay(worktree, moved_to)
            on = sl._git_text(worktree, "rev-parse", sha + "^")
            say(f"replayed as {sha[:9]} on {on[:9]}")
        except sl.NothingToLand as exc:
            say(f"ON ORIGIN already, so nothing was lost: {exc}")
            return 0
        except sl.NotReplayable as why:
            say(f"not replayable ({why}); merging {moved_to[:9]} instead")
            try:
                sha = sl.land(worktree, [], f"merge origin/main: fold {moved_to[:9]} under the "
                              "landing that lost its promotion race", merge=moved_to)
                say(f"landed MERGE {sha[:9]}")
            except sl.LandingRefused as exc:
                say(f"the merge onto {moved_to[:9]} was REFUSED: {exc}")
                return 2
        except sl.LandingRefused as exc:
            say(f"the replay onto {moved_to[:9]} was REFUSED: {exc}")
            return 2
    say(f"promotion for {work_id} REFUSED: origin moved under all {attempts} attempt(s); the "
        "landing is committed in this worktree and not on origin")
    return 2


if __name__ == "__main__":  # pragma: no cover - the unit's entry point
    from background._seat import refuse_if_foreign  # seat guard, FIRST act

    refuse_if_foreign("bounded_landing")
    if len(sys.argv) == 3 and sys.argv[1] == "--run-file":
        raise SystemExit(_run_in_unit(json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))))
    print("usage: python3 -m background.bounded_landing --run-file <json list of surgical_land argv>")
    raise SystemExit(2)

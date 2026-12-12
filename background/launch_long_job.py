"""The one way a long job is launched: a transient user unit, and its liveness record, in one call.

THE DEFECT THIS EXISTS FOR. Five launches of one measurement, three deaths, one cause:

    $ cat /proc/self/cgroup                       # inside a bounded tick, or this seat
    0::/user.slice/user-1000.slice/user@1000.service/app.slice/seat-executor.service
    $ systemctl --user show worker-tick.service -p KillMode
    KillMode=control-group

`setsid` changes the SESSION and the PROCESS GROUP. A cgroup is neither, so a textbook POSIX
detach is irrelevant to the actual killer: when the launching service's oneshot finishes, systemd
SIGKILLs every process in its cgroup, `setsid` child included. The 2026-08-28 run recorded
`pid==pgid==sess` -- the detach demonstrably HELD -- and died anyway. So did the 09-07 relaunch.
So did the 09-08 one.

`systemd-run --user` reparents the job to the user manager, so it lives in a cgroup of its own and
the tick's teardown cannot reach it. That remedy has been known since 2026-08-29 and was
rediscovered by dying twice since, because it was banked inside ONE tool as a private
`_systemd_run_argv` bound to a single measurement's unit name -- the publish-gate subject-cost
harness, whose module the reuse index will name -- while every other long job hand-rolled its own
launch in a throwaway `/var/tmp/*.sh`. THAT MODULE IS DELIBERATELY NOT SPELLED AS A PATH HERE: the
capability index reads a path in prose as a caller edge, so citing it would have made an unrelated
orphan read as reachable and quietly deleted its row from the ratchet's floor.

Five of those throwaway scripts existed when this was written. Each had learned a different subset
of the same lesson -- one had `-u`, one had both streams in one file, one had the transient unit
and no log at all -- and the newest still had to rediscover the rest.

THE RECORD IS NOT A SEPARATE STEP, AND THAT IS THE POINT. `background/launch_liveness.py` holds a
launch claim a later reader can RE-ASK, and `deadmans_switch._check_launch_liveness` re-asks every
one of them on a timer. But nothing PERFORMED a launch, so writing the record stayed a thing the
launcher had to remember -- and the live floor leg went unrecorded for 35 minutes after the
mechanism existed, which is the vacuity this closes. Here there is no launch without a record:
`launch()` writes one, and A JOB WHOSE RECORD COULD NOT BE WRITTEN IS STOPPED (see `launch`). An
unrecorded long job is invisible to everything downstream, and invisible is the state that cost
four launches; a relaunch costs one command.

WHAT THIS DELIBERATELY DOES NOT DO.

  * **No rc file.** The 09-07 script wrote one precisely so "gone" could be told from "gone with
    rc=137", and it could not: a group SIGKILL takes the wrapper that would have written it, so the
    file is absent in exactly the case it was built to describe. An exit status written by the
    process being killed cannot report its own kill. systemd holds an exit record the job had no
    part in writing, and that is what `launch_liveness.reask()` asks first.
  * **No `--collect`, ever.** `--collect` garbage-collects the unit on exit and takes the exit
    record with it, turning a diagnosable death into `UNKNOWN`. That is the one systemd-run flag
    this module must never grow; `tests/background/test_launch_long_job.py` says so.
  * **No shell wrapper.** `StandardOutput=append:` and `StandardError=append:` point BOTH streams
    at one file, in order, and `PYTHONUNBUFFERED=1` stops python block-buffering stdout into a
    buffer a kill discards. The 09-07 launch left a 240-byte log holding one import warning and not
    one byte of stdout, and nobody could say what command produced it. Those were three separate
    hand-rolled fixes across three scripts; here they are properties of the unit.
"""
from __future__ import annotations

import argparse
import os
import re
import shlex
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from background import launch_liveness

_HERE = Path(__file__).resolve().parent
_REPO = _HERE.parent

#: Every unit this module starts carries it, so `systemctl --user list-units 'longjob-*'` is the
#: census of what this seat has in flight -- and a job's unit name is derivable from its job name
#: by anyone reading a record, rather than being a string only the launcher knew.
UNIT_PREFIX = "longjob-"

#: The ActiveStates that mean a name is held by something still alive. Kept in step with
#: `launch_liveness._STILL_GOING` on purpose: the two modules must agree on what "not finished yet"
#: means, or a launch refuses a name the re-ask has already settled.
_HOLDING = ("active", "activating", "reloading", "deactivating")


class LaunchRefused(RuntimeError):
    """A launch that did not happen, carrying WHY in its message.

    Never raised for "we could not look" -- see `verify_detached`. A refusal that names its reason
    is how you find out the refusal itself was wrong.
    """


class NoRoom(LaunchRefused):
    """A refusal that waiting can cure: the box has no room yet, or a landing holds it. The command
    line QUEUES on this one (retrying until the job fits) unless told not to, so a job asked for is
    a job that eventually runs and is followed -- never one that someone must remember to relaunch."""


def unit_name(job: str) -> str:
    """The FIXED unit name for `job`. Fixed is load-bearing, not cosmetic.

    systemd refuses to start a second unit under a name already active, so double-launch refusal
    becomes a fact asserted by init rather than a command line this harness parses and could
    misread -- six launches got past a `pgrep` guard on 2026-08-10 because each previous child had
    already died, and the guard could only see the live ones.
    """
    slug = re.sub(r"[^a-z0-9]+", "-", job.strip().lower()).strip("-")
    if not slug:
        raise LaunchRefused(
            f"job name {job!r} slugs to nothing, so its unit could not be named -- and a unit "
            "nobody can name is a job nobody can ask systemd about")
    return f"{UNIT_PREFIX}{slug}"


#: Names a job inherits from the launcher BY NAME (`--setenv=NAME`), so a value never sits in argv.
#: The publisher imports `ntfy_utils`, which raises at import without the topic, and a unit does not
#: inherit the launcher's environment: the 6af7fd0bfd re-drive died there. The topic only -- never
#: the whole secrets file (`secrets_location.load_secret_env`'s allowlist, for the same reason).
INHERITED_BY_NAME = ("SE_NTFY_TOPIC",)


def systemd_run_argv(unit: str, command: list, *, workdir: str, log: str,
                     description: str, env: dict | None = None,
                     inherit: dict | None = None, stop_post=()) -> list:
    """The launch argv. Built here so a test can assert its shape without running anything.

    Every property on it is a death this project already paid for; the docstring at the top of this
    module says which. `--collect` is absent by construction and must stay absent.
    """
    argv = [
        "systemd-run", "--user", f"--unit={unit}",
        f"--description={description}",
        f"--property=WorkingDirectory={workdir}",
        "--property=Type=simple",
        f"--property=StandardOutput=append:{log}",
        f"--property=StandardError=append:{log}",
        "--setenv=PYTHONUNBUFFERED=1",
    ]
    argv += [f"--property=ExecStopPost={line}" for line in stop_post]
    for key, value in (env or {}).items():
        argv.append(f"--setenv={key}={value}")
    inherit = os.environ if inherit is None else inherit
    for key in INHERITED_BY_NAME:
        if key not in (env or {}) and inherit.get(key):
            argv.append(f"--setenv={key}")
    return argv + list(command)


def resident_census(proc_root: Path | None = None) -> list[dict]:
    """Every process on the box with its resident MB, its cgroup's unit and the head of its argv.

    EVERY process, daemons included, and that is a deliberate departure from the rule this
    replaces ("nothing over 2 GB other than the permanent daemons"). `sim-runner.service` IS a
    permanent daemon, its cycles peak at ~6 GiB by its own unit summaries, and it restarted
    minutes before the 19:07Z kill -- a census that exempted daemons would have exempted the
    likeliest neighbour. The small ones cost a few hundred MB between them; counting them is
    cheaper than a classifier that can be wrong.
    """
    root = proc_root or Path("/proc")
    rows = []
    for entry in root.iterdir():
        if not entry.name.isdigit():
            continue
        try:
            status = (entry / "status").read_text(encoding="utf-8", errors="replace")
            cgroup = (entry / "cgroup").read_text(encoding="utf-8", errors="replace")
            argv = (entry / "cmdline").read_bytes()
        except OSError:
            continue  # gone between listdir and read, or not ours to read
        rss_kb = next((int(line.split()[1]) for line in status.splitlines()
                       if line.startswith("VmRSS:")), 0)  # kernel threads have no VmRSS
        if not rss_kb:
            continue
        # PSS, NOT RSS, WHEN THE KERNEL OFFERS IT (2026-10-08). Forked trace workers
        # (simulation/fork_map.py, 9288dea24) share most of their pages with their parent, and RSS
        # counts a shared page once per process: on 2026-10-08 the census summed 75,648 MB on a
        # 24,032 MB guest and the door refused everything. Proportional set size splits each
        # shared page across its sharers, so the sum is what the box actually holds.
        try:
            rollup = (entry / "smaps_rollup").read_text(encoding="utf-8", errors="replace")
            pss_kb = next((int(line.split()[1]) for line in rollup.splitlines()
                           if line.startswith("Pss:")), None)
            if pss_kb is not None:
                rss_kb = pss_kb
        except OSError:
            pass  # not ours to read: RSS, the over-count, is the fail-closed side
        leaf = cgroup.strip().splitlines()[-1].rsplit("/", 1)[-1] if cgroup.strip() else ""
        rows.append({"pid": int(entry.name), "rss_mb": round(rss_kb / 1024, 1), "unit": leaf,
                     "command": argv.replace(b"\0", b" ").decode(errors="replace").strip()[:100]})
    return rows


def declared_peaks(records_path: Path | None = None) -> dict:
    """{unit: peak_mb} for every `live` launch record that declared one.

    THIS IS THE LEG THAT WOULD HAVE MATTERED AT 19:07Z. A long job is launched small and grows:
    the 22222 leg was 3.7 GiB an hour into a run that peaked at 10.2 GiB. Counted at its current
    RSS, a job still climbing reads as room, and a second one would be admitted beside it.

    Keyed as the CENSUS names the unit -- its cgroup leaf, `<unit>.service` -- because the record
    stores the name `systemd-run --unit=` was given, without the suffix. Keyed the record's way,
    `co_residence` matched no resident and every live declaration was silently ignored; its test
    passed only because the fixture typed the suffix the real record never carries.
    """
    try:
        records = launch_liveness.load(records_path)
    except Exception:  # noqa: BLE001 -- no register means no declarations, not no launch
        return {}
    return {_as_cgroup_leaf(r["unit"]): float(r["peak_mb"]) for r in records
            if r.get("claim") == launch_liveness.LIVE and r.get("unit") and r.get("peak_mb")
            and not still_waiting(r)}


def still_waiting(record: dict) -> bool:
    """A live job marked `waiting_until` a path that does not exist yet is in its wait phase: it
    holds a shell and a sleep, and counting its peak defers the very artefact it waits for
    (24 Nov: land10's 6000 MB, waiting on the owed book, held that book out). Once the path exists
    it counts again, before it can grow. `--awaits` is the door for a NEW launch; this is for a
    job already running whose wait cannot be stopped without breaking a chain keyed on its unit."""
    until = record.get("waiting_until")
    return bool(until) and not Path(until).exists()


def mark_waiting(job: str, until: str, *, records_path: Path | None = None) -> dict:
    """Mark the live record of `job` as waiting until `until` exists. Refuses without one."""
    records = launch_liveness.load(records_path)
    live = [r for r in records if r.get("job") == job and r.get("claim") == launch_liveness.LIVE]
    if len(live) != 1:
        raise LaunchRefused(f"`{job}` has {len(live)} live launch record(s); marking needs exactly one")
    if not Path(until).is_absolute():
        raise LaunchRefused(f"{until!r} is not absolute, so its existence depends on who asks")
    live[0]["waiting_until"] = until
    launch_liveness.save(records, records_path)
    return live[0]


def declared_durations(records_path: Path | None = None) -> dict:
    """{unit: (launched_at, expect_minutes)} for every `live` launch record that declared minutes.

    Read beside `declared_peaks` so a neighbour that yields to a long job can say how long it has
    been yielding against what the job promised. Nothing compared them: longjob-save-eight was
    declared at 50 minutes and held the box for 4h46m while sim-runner deferred every cycle.
    """
    try:
        records = launch_liveness.load(records_path)
    except Exception:  # noqa: BLE001 -- no register means no declarations
        return {}
    return {_as_cgroup_leaf(r["unit"]): (r.get("launched_at"), float(r["expect_minutes"]))
            for r in records
            if r.get("claim") == launch_liveness.LIVE and r.get("unit") and r.get("expect_minutes")}


def _as_cgroup_leaf(unit: str) -> str:
    return unit if unit.endswith(".service") else f"{unit}.service"


#: How long a live, declared unit with NO process in the census is still counted at its full
#: declared peak. Inside the window it is a launch whose process the census has not caught yet;
#: past it, a job that has already ended and awaits the deadman's settle, which holds no memory
#: and must not refuse its neighbours for ever (see `running_long_jobs`). A launch shows its
#: process within seconds of `systemd-run` returning, so five minutes errs on the strict side.
STARTING_GRACE_SECONDS = 300


def declared_starting(records_path: Path | None = None, now: datetime | None = None) -> dict:
    """{unit: peak_mb} for declared live records launched within `STARTING_GRACE_SECONDS`."""
    try:
        records = launch_liveness.load(records_path)
    except Exception:  # noqa: BLE001 -- no register means nothing starting
        return {}
    now = now or datetime.now(timezone.utc)
    starting = {}
    for r in records:
        if (r.get("claim") != launch_liveness.LIVE or not r.get("unit") or not r.get("peak_mb")
                or still_waiting(r)):
            continue
        try:
            at = datetime.fromisoformat(str(r.get("launched_at")).replace("Z", "+00:00"))
        except ValueError:
            continue
        if 0 <= (now - at).total_seconds() <= STARTING_GRACE_SECONDS:
            starting[_as_cgroup_leaf(r["unit"])] = float(r["peak_mb"])
    return starting


#: A RUN OVER AN HOUR STATES ITS CASE BEFORE IT STARTS (director, 2026-10-08): *"Every run should
#: answer a stated question with the smallest run that can answer it ... Any run over an hour
#: records its question before launch, and says why the minutes tier can't answer it and what
#: result would change what we do."* The census that prompted it: 27 runs over an hour in the week
#: to 2026-10-08, 86.5 box-hours, 21 of them decision-rule comparisons the decision probe answers
#: in minutes, and not one that would have passed. The hour is the director's line, not a fit.
RUN_CASE_ABOVE_MINUTES = 60
RUN_CASE_FIELDS = ("question", "why_not_minutes", "would_change")


def run_case_refusal(expect_minutes, run_case) -> str | None:
    """Why a launch may not start for want of a stated case, or None when it may."""
    if expect_minutes is None:
        return ("undeclared duration: the job did not say how long it will run (--expect-minutes). "
                "A run over an hour must state its question first, and a launch that cannot say "
                "its length cannot be checked against that rule. Take it from the job's own last "
                "run, as the peak is")
    if float(expect_minutes) <= RUN_CASE_ABOVE_MINUTES:
        return None
    missing = [f for f in RUN_CASE_FIELDS
               if not isinstance((run_case or {}).get(f), str) or not run_case[f].strip()]
    if missing:
        return ("a run expected to take {:.0f} min is over the {}-minute line, so it must state "
                "its case before it starts, and {} is missing: --question (what this run "
                "answers), --why-not-minutes (why the probe, the decision set or a few hundred "
                "homes over a year or two cannot answer it), --would-change (what result would "
                "change what we do). A full book is for rare events that need many "
                "customer-years, book-level money, or the periodic end-to-end check".format(
                    float(expect_minutes), RUN_CASE_ABOVE_MINUTES, ", ".join(missing)))
    return None


def co_residence(peak_mb, residents: list, total_mb, *, declared: dict | None = None,
                 wait_for_pid: int | None = None, reserved: dict | None = None,
                 starting: dict | None = None) -> dict:
    """May a job declaring `peak_mb` start beside `residents` on a guest of `total_mb`?

    The sum is resident MB plus the declared peak, against the guest's total less
    `resource_headroom.RESERVE_FOR_UNDECLARED_MB` -- the kernel, tmpfs, and the growth of every
    resident counted at today's size rather than its peak. A resident unit that declared a peak
    is counted at the larger of the two.

    On a refusal, `blockers` is the SMALLEST set of the largest residents whose exit would let
    the job fit: the pids worth waiting on, not the sixty that were counted. `wait_for_pid`
    takes that pid out of the sum -- the job will not start until it is gone -- and admits only
    if what is left then fits.
    """
    from background.resource_headroom import RESERVE_FOR_UNDECLARED_MB

    verdict = {"admitted": False, "peak_mb": peak_mb, "total_mb": total_mb,
               "wait_for_pid": wait_for_pid, "blockers": [], "residents": []}
    if peak_mb is None or float(peak_mb) <= 0:
        verdict["reason"] = (
            "undeclared peak: the job did not say how much memory it will hold (--peak-mb). A "
            "launch that cannot say its size cannot be checked against its neighbours, and a "
            "number picked for it here would be read as measured. Take it from the job's own "
            "last run -- `systemctl --user status longjob-<job>` reports `Memory: ... (peak ...)`")
        return verdict
    if total_mb is None:
        verdict["reason"] = ("unmeasurable: /proc/meminfo gave no MemTotal, so there is no guest "
                             "to fit the job into. Refusing rather than assuming room")
        return verdict

    counted = [dict(r, counted_mb=float(r["rss_mb"])) for r in residents]
    for unit, peak in (declared or {}).items():
        members = [r for r in counted if r["unit"] == unit]
        if members:
            uplift = max(0.0, peak - sum(r["counted_mb"] for r in members))
            biggest = max(members, key=lambda r: r["counted_mb"])
            biggest["counted_mb"] += uplift
            biggest["declared_peak_mb"] = peak
    # A DECLARED UNIT WITH NO PROCESS YET IS NOT ROOM (14 Oct: two legs launched a fraction of a
    # second apart each printed the same admission sum, neither counting the other). `starting`
    # is the declared units launched inside the grace window; one the census has no member for
    # yet is counted whole, as a row of its own.
    present = {r["unit"] for r in counted}
    for unit, peak in sorted((starting or {}).items()):
        if unit not in present:
            counted.append({"pid": None, "rss_mb": 0.0, "unit": unit, "counted_mb": float(peak),
                            "declared_peak_mb": float(peak),
                            "command": "(launched, no process in the census yet)"})
    # THE BOX'S ONE LEDGER (director, 2026-10-08): a commit gate, a direct run or a sim-runner cycle
    # holding a `resource_headroom` reservation counts at the larger of its RSS and its reserved
    # weight, as a long job counts at its declared peak -- so a long job queues behind a gate that
    # has not yet grown, and the gate behind the job (it asks `resource_headroom.queued`).
    for r in counted:
        weight = (reserved or {}).get(r["pid"])
        if weight and weight > r["counted_mb"]:
            r["counted_mb"] = float(weight)
            r["reserved_mb"] = float(weight)
    waited = [r for r in counted if wait_for_pid is not None and r["pid"] == wait_for_pid]
    counted = sorted((r for r in counted if r not in waited),
                     key=lambda r: r["counted_mb"], reverse=True)

    budget = total_mb - RESERVE_FOR_UNDECLARED_MB
    resident = sum(r["counted_mb"] for r in counted)
    need = resident + float(peak_mb)
    verdict.update(budget_mb=round(budget, 1), resident_mb=round(resident, 1),
                   residents=counted, waited=waited)
    sums = (f"{resident:.0f} MB resident across {len(counted)} process(es) + {float(peak_mb):.0f}"
            f" MB declared peak = {need:.0f} MB, against {budget:.0f} MB (guest {total_mb:.0f} MB"
            f" less {RESERVE_FOR_UNDECLARED_MB} MB reserved)")
    wait_note = (f"; waiting on pid {wait_for_pid} "
                 f"({sum(r['counted_mb'] for r in waited):.0f} MB) first" if wait_for_pid else "")
    if need <= budget:
        verdict["admitted"] = True
        verdict["reason"] = f"admitted: {sums}{wait_note}"
        return verdict
    if float(peak_mb) > budget:
        verdict["reason"] = (f"the declared peak alone exceeds the guest: {sums}. No neighbour "
                             "leaving makes room; the job has to get smaller")
        return verdict
    freed = 0.0
    for r in counted:
        verdict["blockers"].append(r)
        freed += r["counted_mb"]
        if need - freed <= budget:
            break
    named = ", ".join(
        f"pid {r['pid']} {r['counted_mb']:.0f} MB"
        + (f" (declared peak {r['declared_peak_mb']:.0f})" if "declared_peak_mb" in r else "")
        + f" [{r['unit']}] `{r['command'][:60]}`" for r in verdict["blockers"])
    verdict["reason"] = (
        f"co-resident: {sums}{wait_note}. It fits only once these have gone: {named}. Launch "
        "after them, or pass --wait-for-pid <pid> to start the job the moment one exits")
    return verdict


def wait_then(command: list, pid: int, *, repo: str | None = None) -> list:
    """`command`, started only after `pid` exits -- through `tools.wait_for`, never a hand loop.

    The deadline is `wait_for`'s own ceiling. A wait that hits it exits non-zero WITHOUT running
    the job, and the unit's exit record then says so -- starting it anyway would be the
    co-residence this exists to refuse, arriving six hours late.
    """
    waiter = (f"cd {shlex.quote(repo or str(_REPO))} && {shlex.quote(sys.executable)} -m "
              f"tools.wait_for --pid {int(pid)} --deadline 21600 --heartbeat 3600 "
              f"--subject {shlex.quote(f'pid {pid}, which this long job may not share memory with')}")
    # 0 = it exited, 2 = it was already gone: both mean the memory is free. 1 (deadline) and 3
    # (could not look) mean it may still hold it, so the job does not start.
    script = f'({waiter}); rc=$?; case $rc in 0|2) exec "$@";; *) exit $rc;; esac'
    return ["/bin/sh", "-c", script, "wait-then", *command]


def _show(unit: str, *properties: str, runner=subprocess.run) -> dict | None:
    """What the user manager holds about `unit`, or None if the probe could not be RUN.

    None is "we could not look" and is NOT an empty answer. Conflating them is how a control
    reports a state it never observed -- the same distinction `launch_liveness.systemd_probe`
    keeps, for the same reason.

    THE FLAG FORM IS LOAD-BEARING AND THE FIRST DRAFT HAD IT WRONG. `-p=ActiveState` is not a
    parse error: `systemctl show` accepts it, prints NOTHING, and exits 0. So every property read
    came back empty with a healthy rc, `name_is_held` read the empty answer as "the name is free",
    and the launcher would have started a second copy of a job beside a live one -- the exact
    fail-open the fixed unit name exists to make impossible. Nine tests against a fake runner
    were green; the real-launch door test at the bottom of the suite caught it on its first run.
    """
    try:
        res = runner(["systemctl", "--user", "show", "--timestamp=utc", unit,
                      *[arg for p in properties for arg in ("-p", p)]],
                     capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None
    fields = {}
    for line in (res.stdout or "").splitlines():
        if "=" in line:
            key, _, value = line.partition("=")
            fields[key.strip()] = value.strip()
    return fields


def liveness_probe(runner=subprocess.run):
    """`launch_liveness.reask()`'s probe, asked through THIS launcher's runner.

    The properties are exactly the ones `launch_liveness.systemd_probe` asks for, and they have to
    stay exactly those: `reask()` reads `Result` and `ExecMainStatus` to tell a death from a
    collection, and a probe that answered fewer would return UNKNOWN for every death it was handed
    -- a settle that settles nothing, wearing a working probe's clothes. `ExecMainExitTimestamp`
    is WHEN it ended, which the settle clock is not.
    """
    def probe(unit: str) -> dict | None:
        return _show(unit, "ActiveState", "Result", "ExecMainStatus", "LoadState",
                     "ExecMainExitTimestamp", "WorkingDirectory", runner=runner)
    return probe


def name_is_held(unit: str, *, runner=subprocess.run) -> bool:
    """True if something alive holds this name. UNKNOWN READS AS HELD.

    The safe direction is the refusing one: a systemctl we cannot interrogate must not be taken as
    permission to start a second copy of a job beside a live one. That is the opposite of
    `verify_detached`'s direction below, and the difference is which way the mistake hurts --
    here a wrong "free" starts a duplicate long run, there a wrong "not detached" kills a good one.
    """
    fields = _show(unit, "ActiveState", runner=runner)
    if fields is None:
        return True
    return (fields.get("ActiveState") or "") in _HOLDING


def clear_a_corpse(unit: str, *, runner=subprocess.run) -> bool:
    """Reset the unit ONLY if nothing alive holds the name. Never raises: a convenience, not a
    control.

    A FAILED unit stays loaded, and the refusal it produces is word-for-word the one a LIVE unit
    produces (`Unit ... was already loaded or has a fragment file`). Without this, one dead run
    blocks every future launch of that job forever. Never a blanket reset: that would delete a
    RUNNING measurement's own registration and hand a second one the name.
    """
    if name_is_held(unit, runner=runner):
        return False
    try:
        res = runner(["systemctl", "--user", "reset-failed", unit],
                     capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return False
    return res.returncode == 0


def own_cgroup(path: Path | None = None) -> str:
    """This process's cgroup path, or "" if it could not be read."""
    try:
        text = (path or Path("/proc/self/cgroup")).read_text(encoding="utf-8")
    except OSError:
        return ""
    for line in text.splitlines():
        # cgroup v2 lines are `0::/user.slice/.../app.slice/seat-executor.service`.
        parts = line.split(":", 2)
        if len(parts) == 3 and parts[0] == "0":
            return parts[2].strip()
    return ""


def verify_detached(unit: str, *, runner=subprocess.run, launcher_cgroup: str | None = None
                    ) -> tuple[bool | None, str]:
    """Did the job land in a cgroup the launcher's teardown cannot reach?

    KEYED TO THE PROPERTY, NEVER TO A PID BEING BRIEFLY ALIVE. The 09-07 launch was verified live
    at five minutes by a waiter and was dead by the next tick; "the pid exists" is true of every
    job that is about to be killed, so it cannot be the check. What matters is whose cgroup owns
    it, and that answer does not change between now and the teardown.

    Returns `(True|False|None, why)`. **None is UNREADABLE and is not a failure**: `systemd-run`
    returning 0 IS the reparenting, so a probe we could not run is missing corroboration, not
    evidence of a bad launch. Stopping a healthy long run because we could not look would make
    this worse than the hand-rolled launches it replaces.
    """
    mine = own_cgroup() if launcher_cgroup is None else launcher_cgroup
    fields = _show(unit, "ControlGroup", runner=runner)
    if fields is None:
        return None, (f"`systemctl --user show {unit} -p ControlGroup` could not be run, so the "
                      "detach is UNVERIFIED. That is not the same as unsafe: systemd-run returning "
                      "0 is itself the reparenting.")
    theirs = (fields.get("ControlGroup") or "").strip()
    if not theirs:
        return None, (f"the user manager reports no ControlGroup for {unit}, so the detach is "
                      "UNVERIFIED -- most likely the unit has already exited and been collected.")
    if not mine:
        return None, (f"{unit} is in `{theirs}`, but this process could not read its own cgroup, "
                      "so there is nothing to compare it against.")
    if theirs == mine or theirs.startswith(mine.rstrip("/") + "/"):
        return False, (f"{unit} landed in `{theirs}`, which IS the launcher's own cgroup "
                       f"(`{mine}`). A KillMode=control-group teardown of the launcher takes it "
                       "too -- this is the exact death that killed three launches of one job.")
    return True, (f"{unit} is in `{theirs}`, a cgroup of its own; the launcher lives in `{mine}` "
                  "and its teardown cannot reach it.")


def stop(unit: str, *, runner=subprocess.run) -> None:
    """Best-effort teardown of a unit we have decided must not be left running."""
    try:
        runner(["systemctl", "--user", "stop", unit], capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        pass


# A QUEUED JOB'S --holds TREES ARE LOCKED WHILE IT WAITS. A waiting job writes no liveness record
# (see `launch`), so `seat_executor.worktree_is_live` cannot see its holds, and on 3 Dec salvage
# committed into two queued re-grades' trees; the hand reset that repaired them discarded rankq's
# pinned uncommitted patch and killed its run at the pin check. `fork_salvage.salvage_all` already
# skips a locked tree, so the queue locks each one and the job's units unlock it on exit. Only a
# lock carrying THIS job's reason is ever released: a hand lock is left exactly as it was found.

def hold_reason(job: str) -> str:
    return f"held by queued long job {unit_name(job)} (launch_long_job --holds); unlocked when it exits"


def worktree_lock_reason(tree, *, runner=subprocess.run):
    """The lock reason git holds for `tree`: a string, "" when locked without one, None when not
    locked or not a linked worktree git can name."""
    want = Path(tree).resolve()
    try:
        res = runner(["git", "-C", str(want), "worktree", "list", "--porcelain"],
                     capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None
    if res.returncode != 0:
        return None
    current = None
    for line in res.stdout.splitlines():
        if line.startswith("worktree "):
            current = Path(line[len("worktree "):].strip()).resolve()
        elif current == want and (line == "locked" or line.startswith("locked ")):
            return line[len("locked"):].strip()
    return None


def lock_held_trees(job: str, trees, *, runner=subprocess.run, say=print) -> list[str]:
    """Lock every `--holds` tree for `job`. Returns the trees now locked under this job's reason.
    A tree already locked by anyone else is left alone and named; one git refuses to lock is
    named too, because an unprotected hold must not read as a protected one."""
    reason, ours = hold_reason(job), []
    for tree in trees:
        path = str(Path(tree).resolve())
        found = worktree_lock_reason(path, runner=runner)
        if found == reason:
            ours.append(path)
            continue
        if found is not None:
            say(f"  . {path} is already locked ({found or 'no reason given'}): left as found, and "
                "this job will not unlock it")
            continue
        try:
            res = runner(["git", "-C", path, "worktree", "lock", "--reason", reason, path],
                         capture_output=True, text=True, timeout=30)
            ok, why = res.returncode == 0, (res.stderr or res.stdout or "").strip()[:300]
        except (OSError, subprocess.SubprocessError) as exc:
            ok, why = False, str(exc)
        if ok:
            ours.append(path)
            say(f"  . locked {path} while {job} waits")
        else:
            say(f"  ! could NOT lock {path} ({why}): salvage can still commit into it while "
                f"{job} waits")
    return ours


def release_held_trees(job: str, trees, *, unless_live: str | None = None,
                       runner=subprocess.run, held=None) -> list[str]:
    """Unlock each tree still locked under `job`'s own reason. With `unless_live`, do nothing
    while that unit is held: the queue unit exits the moment the job starts, and the job's unit
    then owns the lock until its own exit."""
    if unless_live and (held or name_is_held)(unless_live, runner=runner):
        return []
    reason, released = hold_reason(job), []
    for tree in trees:
        path = str(Path(tree).resolve())
        if worktree_lock_reason(path, runner=runner) != reason:
            continue
        try:
            res = runner(["git", "-C", path, "worktree", "unlock", path],
                         capture_output=True, text=True, timeout=30)
        except (OSError, subprocess.SubprocessError):
            continue
        if res.returncode == 0:
            released.append(path)
    return released


RELEASE_HOLDS_FLAG = "--release-holds"


def release_stop_post(job: str, trees, *, unless_live: str | None = None) -> str:
    """The ExecStopPost line that releases `job`'s locks whatever the unit's result. Run from this
    repo (`env -C`): a unit's own workdir may be a scratch tree pinned to an older base."""
    argv = [shutil.which("env") or "/usr/bin/env", "-C", str(_REPO), sys.executable, "-m",
            "background.launch_long_job", RELEASE_HOLDS_FLAG, job]
    if unless_live:
        argv += ["--unless-live", unless_live]
    argv += ["--", *(str(Path(t).resolve()) for t in trees)]
    return "-" + shlex.join(argv)


#: How long a new long job waits for a pending landing before it gives up with the reason. Not a
#: domain constant: a landing's gate takes 10-30 minutes, so this covers two back to back.
LANDING_HOLD_SECONDS = 90 * 60


def _wait_for_pending_landings(say, deadline_seconds: float | None = None, sleep=None,
                               reason_fn=None, wait_as: str = "launch_long_job") -> str | None:
    """Landings come before experiments (director, 2026-10-09): a new launch waits while a landing
    that was pending when it arrived is still pending, then proceeds; landings registering after it
    wait behind it (first in, first out). Past the deadline it gives up its place and returns the
    reason to refuse with."""
    import time as _time

    from background.resource_headroom import landing_hold_reason, withdraw_waiter
    if reason_fn is None:
        def reason_fn():
            return landing_hold_reason(wait_as=wait_as)
    else:
        def withdraw_waiter():
            return None
    sleep = sleep or _time.sleep
    deadline = LANDING_HOLD_SECONDS if deadline_seconds is None else deadline_seconds
    start = _time.monotonic()
    told = False
    while True:
        reason = reason_fn()
        if reason is None:
            return None
        if not told:
            say(f"  . HELD: {reason}")
            told = True
        if _time.monotonic() - start >= deadline:
            withdraw_waiter()
            return f"held for {deadline:.0f}s and the landing has not finished: {reason}"
        sleep(30)


def _live_reserved_by_pid() -> dict:
    """`{pid: reserved MB}` for every live holder in the box's one ledger. Unreadable is empty:
    the residents' measured RSS still counts, so this can only make the door stricter."""
    try:
        from background.resource_headroom import live_reservations
        return {r["pid"]: float(r.get("weight_mb") or 0) for r in live_reservations()}
    except Exception:  # noqa: BLE001
        return {}


def launch(job: str, command: list, *, artefact: str, workdir: str | None = None,
           log: str | None = None, description: str | None = None,
           asserted_live_by=(), env: dict | None = None,
           records_path: Path | None = None, runner=subprocess.run,
           launched_at: str | None = None, out=None, peak_mb=None,
           wait_for_pid: int | None = None, residents=resident_census,
           guest_total_mb=None, expect_minutes=None, run_case: dict | None = None,
           landing_deadline_seconds: float | None = None, holds=(), awaits=(),
           front: str | None = None) -> dict:
    """Start `command` in a transient user unit AND write its liveness record. One call, both.

    THE ORDER IS THE ARGUMENT, and it is the opposite of the obvious one. The record is written
    AFTER the launch, because a record written first for a launch that is then refused is a `live`
    claim for a job that never existed -- and `launch_liveness.check()` settles that to UNKNOWN,
    which by design does not clear the claim. A false "in flight" that nothing can ever settle is
    strictly worse than the silence this module replaces.

    AND A JOB WHOSE RECORD COULD NOT BE WRITTEN IS STOPPED. That is a deliberate, costly choice:
    it can kill a long run that had started fine, over a failed JSON write. It is still right.
    The state this module exists to abolish is "running and unrecorded" -- invisible to the
    deadman, to `--check`, and to every document that says it is in flight -- and it is the state
    that let the floor leg run unrecorded for 35 minutes. A relaunch is one command; an
    unattributable death costs a day.

    AND THE PREVIOUS RUN IS SETTLED BEFORE ITS CORPSE IS CLEARED. `name_is_held()` refuses a
    relaunch over a live UNIT; nothing refused one over an unsettled CLAIM, and a relaunch is the
    single likeliest event to fall inside the window between a death and the deadman cycle that
    would have contradicted it. Two independent paths destroyed the evidence there: `reset-failed`
    below takes systemd's exit record, and `launch_liveness.record` used to drop the `live` row by
    job name. Both are closed, and the ordering here is the half that cannot be fixed in the
    register alone -- no writer can preserve a verdict that was erased before it was asked for.

    AND IT REFUSES TO SHARE THE BOX. `peak_mb` is the job's declared size and `co_residence`
    weighs it against everything resident; over the guest, the launch is refused with the pids
    that would have to go, or -- with `wait_for_pid` -- starts the moment that pid exits. Three
    long jobs died of memory or neighbours on 2026-09-29, each under an exclusivity rule written
    as prose and keyed to the flag of the previous death. `residents` and `guest_total_mb` are
    seams for the controls; production reads /proc and `resource_headroom.sample()`.

    Returns the launch record, with `unit`, `detached`, `detach_why` and `co_residence` added.
    """
    def say(line: str) -> None:
        print(line, file=out or sys.stdout)

    if not command:
        raise LaunchRefused("no command to launch")
    if shutil.which("systemd-run") is None:
        raise LaunchRefused(
            "`systemd-run` is not on PATH, so there is no way to launch this job into a cgroup of "
            "its own. Refusing rather than falling back to setsid: a setsid launch looks "
            "identical to a good one and dies at the next teardown, which is precisely how this "
            "job has been lost three times.")

    unit = unit_name(job)
    workdir = str(Path(workdir).resolve()) if workdir else str(_REPO)
    # Asked BEFORE the artefact mkdir below, which would otherwise create an empty workdir for a
    # relative artefact and run the job in it. And asked on every queue retry, because the queue
    # can outlive the workdir: red-census-18 waited 4h42m for room on 2026-10-14 while its scratch
    # worktree was deleted, then died at systemd's CHDIR step with its record still reading live.
    if not Path(workdir).is_dir():
        raise LaunchRefused(
            f"the workdir {workdir} is not a directory, so the unit would die at systemd's CHDIR "
            "step with nothing run. A scratch worktree can be deleted while a launch waits for "
            "room -- recreate it (and `git worktree lock` it) and launch again.")
    log = str(Path(log).resolve()) if log else f"/var/tmp/{unit}.log"
    Path(log).parent.mkdir(parents=True, exist_ok=True)
    (Path(workdir) / artefact).parent.mkdir(parents=True, exist_ok=True)

    if name_is_held(unit, runner=runner):
        raise LaunchRefused(
            f"a live unit already holds `{unit}` -- this job is ALREADY RUNNING, and starting a "
            "second copy is how one measurement became six on 2026-08-10. Ask it: "
            f"`systemctl --user show {unit} -p ActiveState`, or "
            "`python3 -m background.launch_liveness --check`.")
    case_refusal = run_case_refusal(expect_minutes, run_case)
    if case_refusal:
        raise LaunchRefused(case_refusal)
    # A JOB THAT IS ONLY WAITING IS NOT STARTED, SO IT DECLARES NOTHING. On 24 Nov the A4 arm
    # (12000 MB) and land10 (6000 MB) were launched, declared, and then slept on files that only
    # the owed book could produce; sim-runner deferred that book every cycle against their
    # 18000 MB. Refused as NoRoom, the wait goes to the queue unit, which holds no launch record
    # and so no peak, and admission is asked again when the file exists -- at fire time, not now.
    missing = [a for a in awaits if not Path(a).exists()]
    if missing:
        raise NoRoom(f"awaiting {', '.join(missing)}: not started, so not declared, until it exists")
    landing_wait = _wait_for_pending_landings(say, deadline_seconds=landing_deadline_seconds,
                                              wait_as=f"launch {job}")
    if landing_wait:
        raise NoRoom(landing_wait)
    if guest_total_mb is None:
        from background.resource_headroom import sample
        guest_total_mb = sample()["total_mb"]
    # ASKING, STARTING AND RECORDING ARE ONE STEP, under the box ledger's own lock -- the lock
    # `resource_headroom.queued` takes for the same reason. Without it, two launches a fraction of
    # a second apart each read a census without the other and both were admitted (14 Oct,
    # dvn480-seeds-a and -b: 24,479 MB declared against a 23,008 MB budget). Held through
    # `systemd-run` and the record write, so the next asker sees this job's record.
    from background.resource_headroom import _ledger_lock
    with _ledger_lock(records_path):
        me = os.getpid()
        verdict = co_residence(
            peak_mb, [r for r in residents() if r["pid"] != me], guest_total_mb,
            declared=declared_peaks(records_path), wait_for_pid=wait_for_pid,
            reserved=_live_reserved_by_pid(),
            starting={**queued_ahead(job, runner=runner, front=bool(front)),
                      **declared_starting(records_path)})
        if not verdict["admitted"]:
            raise NoRoom(verdict["reason"])
        say(f"  . {verdict['reason']}")
        if front:
            say(f"  . FRONT of the queue (ahead of every waiter without {FRONT_FLAG}): {front}")
        if wait_for_pid is not None:
            command = wait_then(command, wait_for_pid)
        # SETTLE THE PREVIOUS RUN BEFORE THE CORPSE IS CLEARED, AND THE ORDER IS THE WHOLE SUBSTANCE.
        # `clear_a_corpse` runs `systemctl --user reset-failed`, which makes the user manager forget
        # the unit's exit record -- and that record is the one thing `reask()` will accept as evidence
        # of a death, precisely because the job had no part in writing it. Run the other way round,
        # the re-ask finds no `Result` to read, returns UNKNOWN, and `check()` by design does not
        # settle on UNKNOWN: the death becomes unsettleable by the act of relaunching after it.
        # Narrowed to `only=job`: starting one job is no reason to probe another's unit.
        try:
            _, settle_lines, settled = launch_liveness.check(
                path=records_path, probe=liveness_probe(runner), only=job, notice=True)
        except Exception as exc:  # noqa: BLE001 -- a broken register must not block a launch
            settle_lines, settled = [
                f"the previous run of `{job}` could NOT be re-asked ({exc}), so if it died that death "
                "is now unsettleable. Proceeding with the launch: refusing here would make a damaged "
                "register able to stop all work, which is worse than an unattributed death."], []
        for line in settle_lines:
            say(f"  . previous run: {line}")
        if settled:
            say(f"  . settled {len(settled)} record(s) of a previous `{job}` against systemd's exit "
                "record, while that record still existed")

        if clear_a_corpse(unit, runner=runner):
            say(f"  . cleared the corpse of a previous `{unit}` -- it was not active, so its name was "
                "blocking every future launch of this job rather than protecting a live one")

        # Work inside the unit is already counted at the unit's declared peak, so a run it starts does
        # not queue against itself in `resource_headroom.queued`.
        from background.resource_headroom import ADMITTED_ENV
        env = {**(env or {}), ADMITTED_ENV: f"longjob:{unit}"}
        argv = systemd_run_argv(
            unit, command, workdir=workdir, log=log,
            description=description or f"long job {job} (launched by background.launch_long_job)",
            env=env, stop_post=[release_stop_post(job, holds)] if holds else ())
        try:
            res = runner(argv, capture_output=True, text=True, timeout=120)
        except (OSError, subprocess.SubprocessError) as exc:
            raise LaunchRefused(f"`systemd-run` could not be run: {exc}") from exc
        if res.returncode != 0:
            raise LaunchRefused(
                f"`systemd-run` refused with rc={res.returncode}: "
                f"{(res.stderr or res.stdout or '').strip()[:500]}")

        detached, why = verify_detached(unit, runner=runner)
        if detached is False:
            stop(unit, runner=runner)
            raise LaunchRefused(
                f"the launch was STOPPED because the detach did not hold: {why}")

        try:
            entry = launch_liveness.record(
                job, unit, artefact, log=log, asserted_live_by=list(asserted_live_by),
                launched_at=launched_at, path=records_path, peak_mb=peak_mb, workdir=workdir,
                expect_minutes=expect_minutes, run_case=run_case, holds=holds)
        except Exception as exc:  # noqa: BLE001 -- see the docstring: unrecorded must not stay running
            stop(unit, runner=runner)
            raise LaunchRefused(
                f"the job started and its liveness record could NOT be written ({exc}), so the unit "
                "was stopped. A running job nothing has recorded is invisible to the deadman and to "
                "every reader of a document claiming it is in flight, and that invisibility is what "
                "this launcher exists to abolish. Fix the record path and relaunch.") from exc

        entry = dict(entry, unit=unit, detached=detached, detach_why=why,
                     co_residence=verdict["reason"])
    say(f"launched {job} -> unit {unit}")
    say(f"  cgroup:   {'VERIFIED' if detached else 'UNVERIFIED'} -- {why}")
    say(f"  log:      {log}")
    say(f"  artefact: {artefact}")
    say(f"  recorded: claim={entry['claim']} at {entry['launched_at']}; re-ask it with "
        "`python3 -m background.launch_liveness --check`")
    return entry


#: How often a queued launch re-asks the box for room.
QUEUE_RETRY_SECONDS = 60

#: How long `follow_unit` waits by default before it gives up and says so: a day. A long job that
#: outlives it is reported as still running, never as finished.
FOLLOW_DEADLINE_SECONDS = 24 * 3600


def follow_unit(unit: str, artefact: str | None, *, deadline_seconds: float = FOLLOW_DEADLINE_SECONDS,
                poll_seconds: float = 15.0, heartbeat_seconds: float = 1800.0,
                held=name_is_held, show=_show, sleep=None, clock=None, say=print) -> int:
    """Block until `unit` ends -- through any queue, landing hold and the run itself -- then say how.

    WHY (director, 2026-10-10): *"Every job you queue must wake you when it finishes. Last night a
    finished measurement sat unread for about five hours. Fix that pattern, not just this
    instance."* The launcher returned the moment the unit was SCHEDULED; queued behind
    `--wait-for-pid` the unit is a wrapper that waits and then runs, and the session that launched
    it had nothing that would end when the JOB did. Run this command in the background and its
    end IS the job's end, so the session is woken exactly then.

    Returns 0 when the unit ended with `Result=success` and the artefact exists; 1 for any other
    ending (a failure, a missing artefact); 2 when the deadline passed with the unit still held --
    which is reported as still running, never as finished.
    """
    import time as _time

    sleep = sleep or _time.sleep
    clock = clock or _time.monotonic
    start = clock()
    last_beat = start
    while held(unit):
        now = clock()
        if now - start >= deadline_seconds:
            say(f"FOLLOW DEADLINE: {unit} is still held after {int(now - start)}s -- not finished; "
                f"re-follow with `python3 -m background.launch_long_job --follow-only {unit}`")
            return 2
        if now - last_beat >= heartbeat_seconds:
            say(f"following {unit}: still held after {int(now - start)}s")
            last_beat = now
        sleep(poll_seconds)
    fields = show(unit, "Result", "ExecMainStatus") or {}
    result = fields.get("Result") or "unknown (the unit was collected)"
    exists = bool(artefact) and Path(artefact).exists()
    say(f"FINISHED {unit} after {int(clock() - start)}s: Result={result} "
        f"ExecMainStatus={fields.get('ExecMainStatus', '?')}; artefact "
        f"{artefact} {'EXISTS' if exists else 'MISSING'}")
    return 0 if exists and fields.get("Result") in ("success", None, "") else 1


#: The internal flag a handed-off queue runs under, so it waits in place instead of handing off
#: again. Not for callers: a launcher that is not already in a unit of its own must never wait.
IN_QUEUE_UNIT_FLAG = "--in-queue-unit"


def queue_unit_name(job: str) -> str:
    """The unit a queued launch waits in: the job's own unit name, suffixed, so the
    `longjob-*` census shows a job that is waiting as well as one that is running."""
    return f"{unit_name(job)}-queued"


def unmet_awaits(unit: str, *, runner=subprocess.run) -> list[str] | None:
    """The `--awaits` paths a queue unit is still waiting on that do not exist yet, read off its
    ExecStart; None when systemd cannot say. A queue with an unmet await is waiting on an
    ARTEFACT, not on room, and a reader that yields to queued jobs must not yield to it -- on
    24 Nov the A4 queue waited for a file the owed book's readers make, and sim-runner deferred
    that book for it."""
    tokens = _exec_tokens(unit, runner)
    if tokens is None:
        return None
    return [a for a in _awaited(tokens) if not Path(a).exists()]


def _exec_tokens(unit: str, runner) -> list[str] | None:
    """A unit's ExecStart argv, read off systemd; None when it cannot say."""
    try:
        res = runner(["systemctl", "--user", "show", unit, "-p", "ExecStart"],
                     capture_output=True, text=True, timeout=30)
    except Exception:  # noqa: BLE001 -- cannot tell is its own answer
        return None
    if res.returncode != 0 or "argv[]=" not in (res.stdout or ""):
        return None
    return res.stdout.split("argv[]=", 1)[1].split(" ; ", 1)[0].split()


def _awaited(tokens: list[str]) -> list[str]:
    return [tokens[i + 1] for i, t in enumerate(tokens[:-1]) if t == "--awaits"]


FRONT_FLAG = "--front"


def _is_front(tokens: list[str]) -> bool:
    """Whether a queue unit's argv asked for the front. Read before `--` only: the job's own
    command may carry any token at all."""
    head = tokens[:tokens.index("--")] if "--" in tokens else tokens
    return any(t == FRONT_FLAG or t.startswith(FRONT_FLAG + "=") for t in head)


def queued_ahead(job: str, *, runner=subprocess.run, front: bool = False) -> dict:
    """{job unit leaf: declared peak MB} for every queue unit that began waiting BEFORE `job`'s own.

    FRONT (9 Dec, the advisor's steer under the director's delegation). A waiter launched with
    `--front <reason>` is ahead of every waiter without it, whenever it entered; front waiters
    keep first-come order among themselves. It moves the job's place in the QUEUE only: resident
    admission is unchanged, so a front job still waits for real room. The case: the weather-store
    build lost its place to an Open-Meteo hourly limit and would otherwise have re-queued behind
    33 GB of books while every fabric-path landing stayed refused.

    THE DEFECT (7-8 Dec). Every queue unit re-asked for room every 60 s and the first to fit won,
    so a book queued at 02:37Z could take the room a thesis pair had waited in since 23:33Z -- and
    the pair had already lost it once, to a book launched two hours after it. Counting each
    earlier waiter at its declared peak, as `co_residence` counts a job just starting, makes the
    room an earlier waiter needs unavailable to a later one, and leaves a later job free to start
    in whatever room is left over. A launch with no queue unit of its own entered NOW, so every
    live queue is ahead of it. A queue still awaiting an artefact is not waiting for room and is
    skipped (24 Nov, A4); one that declared no peak cannot be admitted and holds nothing. Cannot
    tell is no queue: the order this restores is lost, the room is not invented.
    """
    try:
        res = runner(["systemctl", "--user", "list-units", "--plain", "--no-legend",
                      "--state=active,activating", "longjob-*-queued*"],
                     capture_output=True, text=True, timeout=30)
    except Exception:  # noqa: BLE001 -- cannot tell is its own answer
        return {}
    if res.returncode != 0:
        return {}
    units = [line.split()[0] for line in (res.stdout or "").splitlines() if line.strip()]
    mine = queue_unit_name(job)

    def entered(unit):
        try:
            out = runner(["systemctl", "--user", "show", unit, "-p",
                          "ActiveEnterTimestampMonotonic"], capture_output=True, text=True,
                         timeout=30).stdout or ""
            value = int(out.strip().split("=", 1)[1])
        except Exception:  # noqa: BLE001
            return None
        return value or None

    own = next((entered(u) for u in units if u.removesuffix(".service") == mine), None)
    ahead = {}
    for unit in units:
        name = unit.removesuffix(".service")
        if not name.endswith("-queued"):
            continue
        if name == mine:
            continue
        tokens = _exec_tokens(unit, runner)
        if not tokens or [a for a in _awaited(tokens) if not Path(a).exists()]:
            continue
        theirs = _is_front(tokens)
        if front and not theirs:
            continue
        at = entered(unit)
        if not theirs or front:
            if own is not None and (at is None or at >= own):
                continue
        flat = [x for t in tokens for x in (t.split("=", 1) if t.startswith("--peak-mb=") else [t])]
        try:
            peak = float(flat[flat.index("--peak-mb") + 1])
        except (ValueError, IndexError):
            continue
        if peak > 0:
            ahead[_as_cgroup_leaf(name.removesuffix("-queued"))] = peak
    return ahead


def queued_writers(*, runner=subprocess.run) -> dict:
    """{artefact path: queue unit} for every ACTIVE `longjob-*-queued` unit, read off its argv.

    A queued launch has no launch-register row until it is admitted, so a reader keyed on the
    register sees its artefact as having no writer at all (10 Dec: about half the continuation
    queue read UNWATCHED for three days while their writers sat here). Only `--artefact` before
    `--` counts: the job's own command may carry any token. A failed or exited queue unit is not
    listed, so it writes nothing; cannot tell is an empty census, never an invented writer.
    """
    try:
        res = runner(["systemctl", "--user", "list-units", "--plain", "--no-legend",
                      "--state=active,activating", "longjob-*-queued*"],
                     capture_output=True, text=True, timeout=30)
    except Exception:  # noqa: BLE001 -- cannot tell is its own answer
        return {}
    if res.returncode != 0:
        return {}
    out = {}
    for line in (res.stdout or "").splitlines():
        if not line.strip():
            continue
        unit = line.split()[0]
        artefact = _launcher_option(_exec_tokens(unit, runner) or [], "--artefact")
        if artefact:
            out[artefact] = unit.removesuffix(".service")
    return out


def _launcher_option(tokens: list, flag: str) -> str | None:
    """The value of the launcher's own `flag`, read only before `--`: the job's command may carry
    any token."""
    head = tokens[:tokens.index("--")] if "--" in tokens else tokens
    for i, t in enumerate(head):
        if t == flag and i + 1 < len(head):
            return head[i + 1]
        if t.startswith(flag + "="):
            return t.split("=", 1)[1]
    return None


def hand_off_queue(argv: list, job: str, *, cwd: str | None = None, runner=subprocess.run,
                   launcher_cgroup: str | None = None, holds=(),
                   records_path: Path | None = None) -> str:
    """Move a launch that has to WAIT into a transient unit of its own, and return that unit.

    THE DEFECT. `launch` gives the ADMITTED job a cgroup of its own; the wait for admission ran in
    the caller's. Started from a bounded tick, the queued launcher was therefore the one process
    the tick's KillMode=control-group teardown could still reach, and on 2026-10-21 two supplier
    arms died that way while queued -- no process, no unit and no record, because the record is
    written at launch and they never got there (be60ad914). The only defence left was a seat
    noticing that a job it believed queued had no process, so every queued launch after that was
    hand-wrapped in a driver unit. This is that wrapper, made the launcher's own behaviour.

    The queue re-runs this module with the caller's own argv, plus `--detach` (its job ends at the
    launch; the caller follows the job) and `IN_QUEUE_UNIT_FLAG` (so it waits in place rather than
    handing off again). Run from the caller's cwd, so relative paths mean what they meant.
    """
    unit = queue_unit_name(job)
    if name_is_held(unit, runner=runner):
        raise LaunchRefused(
            f"`{unit}` is live, so `{job}` is ALREADY QUEUED -- a second queue would launch it "
            f"twice. Ask it: `systemctl --user status {unit}`.")
    clear_a_corpse(unit, runner=runner)
    log = f"/var/tmp/{unit}.log"
    command = [sys.executable, "-m", "background.launch_long_job", IN_QUEUE_UNIT_FLAG, "--detach",
               *argv]
    run = systemd_run_argv(unit, command, workdir=cwd or os.getcwd(), log=log,
                           description=f"queued launch of {job} (background.launch_long_job)",
                           env={"PYTHONPATH": str(_REPO)},
                           stop_post=[release_stop_post(job, holds, unless_live=unit_name(job))]
                           if holds else ())
    try:
        res = runner(run, capture_output=True, text=True, timeout=120)
    except (OSError, subprocess.SubprocessError) as exc:
        raise LaunchRefused(f"the queue could not be handed to `{unit}`: {exc}") from exc
    if res.returncode != 0:
        raise LaunchRefused(
            f"the queue could not be handed to `{unit}`: systemd-run rc={res.returncode}: "
            f"{(res.stderr or res.stdout or '').strip()[:500]}")
    detached, why = verify_detached(unit, runner=runner, launcher_cgroup=launcher_cgroup)
    if detached is False:
        stop(unit, runner=runner)
        raise LaunchRefused(f"the queue was STOPPED because its detach did not hold: {why}")
    # UNDER WHICH BOOT IT WAITS, so a restart that takes the queue unit is read as a death and not
    # as an awaited file nobody is writing. Best-effort: a queue that is waiting is not stopped
    # because its book could not be written; the cost is the old UNWATCHED reading, said here.
    workdir = _launcher_option(argv, "--workdir") or cwd or os.getcwd()
    try:
        launch_liveness.record_queued(job, unit, _launcher_option(argv, "--artefact"),
                                      log=log, workdir=str(Path(workdir).resolve()),
                                      path=records_path)
    except Exception as exc:  # noqa: BLE001 -- see the comment above
        print(f"  . the queue book could not record {unit} ({exc}); a guest restart will read "
              "its artefact as UNWATCHED, not DIED", file=sys.stderr)
    return unit


def main(argv: list | None = None) -> int:
    if argv is None:
        argv = sys.argv[1:]
    if argv[:1] == ["--follow-only"]:
        # RE-ATTACH to a unit launched earlier (or detached): the same wait, nothing launched.
        if len(argv) < 2:
            print("usage: --follow-only <unit> [<artefact>]")
            return 2
        return follow_unit(argv[1], argv[2] if len(argv) > 2 else None)
    if argv[:1] == ["--mark-waiting"]:
        # A running job's wait phase, declared: its peak stops counting until the path exists.
        if len(argv) != 3:
            print("usage: --mark-waiting <job> <absolute path it waits for>")
            return 2
        entry = mark_waiting(argv[1], argv[2])
        print(f"{entry['unit']}: peak {entry.get('peak_mb')} MB not counted until {argv[2]} exists")
        return 0
    if argv[:1] == [RELEASE_HOLDS_FLAG]:
        # A unit's ExecStopPost: <job> [--unless-live <unit>] -- <tree>...
        rest = argv[1:]
        if not rest or "--" not in rest:
            print(f"usage: {RELEASE_HOLDS_FLAG} <job> [--unless-live <unit>] -- <tree>...")
            return 2
        head, trees = rest[:rest.index("--")], rest[rest.index("--") + 1:]
        unless = head[head.index("--unless-live") + 1] if "--unless-live" in head[:-1] else None
        for tree in release_held_trees(head[0], trees, unless_live=unless):
            print(f"unlocked {tree}: {head[0]} no longer holds it")
        return 0
    from background.secrets_location import load_secret_env
    load_secret_env(only=INHERITED_BY_NAME)      # never overwrites a topic the caller already has
    parser = argparse.ArgumentParser(
        description="Launch a long job into a transient user unit and record its liveness.",
        epilog="Everything after `--` is the command to run.")
    parser.add_argument("--job", required=True,
                        help="the job's name; its unit is longjob-<slug> and its record is keyed "
                             "on this")
    parser.add_argument("--artefact", required=True,
                        help="the path the job writes on success -- a record without one cannot "
                             "be re-asked")
    parser.add_argument("--workdir", help="working directory for the unit (default: this repo)")
    parser.add_argument("--holds", action="append", default=[], metavar="WORKTREE",
                        help="a worktree this job will act on without a process inside it "
                             "(repeatable); salvage and the reaper treat it as live while the "
                             "unit is active, and a queued launch git-locks it until it exits")
    parser.add_argument("--log", help="one file for BOTH streams (default: /var/tmp/<unit>.log)")
    parser.add_argument("--description")
    parser.add_argument("--setenv", action="append", default=[], metavar="K=V")
    parser.add_argument("--asserted-live-by", action="append", default=[], metavar="DOC",
                        help="a document that will state this run is in flight (repeatable); it "
                             "is what turns a stale claim into an address")
    parser.add_argument("--peak-mb", type=float, required=True,
                        help="the most memory the job will hold, from its own last run. The "
                             "launch refuses when this plus everything resident exceeds the guest")
    parser.add_argument("--expect-minutes", type=float,
                        help="how long the job will run, from its own last run. Over {} min it "
                             "must also state --question, --why-not-minutes and "
                             "--would-change".format(RUN_CASE_ABOVE_MINUTES))
    parser.add_argument("--question", help="what this run answers")
    parser.add_argument("--why-not-minutes",
                        help="why the minutes tier (the probe, the decision set, a few hundred "
                             "homes over a year or two) cannot answer it")
    parser.add_argument("--would-change", help="what result would change what we do")
    parser.add_argument("--awaits", action="append", default=[], metavar="PATH",
                        help="do not start (or declare a peak) until this path exists; the wait "
                             "queues in a unit of its own. Pair with --follow-deadline-hours")
    parser.add_argument("--wait-for-pid", type=int,
                        help="instead of refusing over this resident, start the job when it exits")
    parser.add_argument("--detach", action="store_true",
                        help="return as soon as the unit is scheduled. The DEFAULT is to follow it "
                             "to its end (`follow_unit`), so a session that runs this in the "
                             "background is woken when the JOB finishes, not when it was queued")
    parser.add_argument("--follow-deadline-hours", type=float, default=FOLLOW_DEADLINE_SECONDS / 3600)
    parser.add_argument("--no-queue", action="store_true",
                        help="refuse at once when the box has no room. The DEFAULT is to queue: "
                             "retry until the job fits, then launch and follow it")
    parser.add_argument(FRONT_FLAG, metavar="REASON",
                        help="wait ahead of every queued job launched without it (queue order "
                             "only; resident admission is unchanged). Name why: it is printed")
    parser.add_argument("--dry-run", action="store_true",
                        help="print the launch argv and exit, launching and recording nothing")
    parser.add_argument(IN_QUEUE_UNIT_FLAG, dest="in_queue_unit", action="store_true",
                        help=argparse.SUPPRESS)  # suppression-lint: not-a-suppression SUPPRESS -- argparse hides an internal flag from --help; nothing is silenced
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args(argv)

    command = [a for a in args.command if a != "--"] if args.command[:1] == ["--"] \
        else list(args.command)
    if not command:
        print("nothing to launch: put the command after `--`")
        return 2
    env = dict(kv.split("=", 1) for kv in args.setenv if "=" in kv)

    run_case = {"question": args.question, "why_not_minutes": args.why_not_minutes,
                "would_change": args.would_change}
    if args.dry_run:
        refusal = run_case_refusal(args.expect_minutes, run_case)
        if refusal:
            print(f"WOULD REFUSE: {refusal}")
        unit = unit_name(args.job)
        print(" ".join(systemd_run_argv(
            unit, command, workdir=args.workdir or str(_REPO),
            log=args.log or f"/var/tmp/{unit}.log",
            description=args.description or f"long job {args.job}", env=env)))
        from background.resource_headroom import sample
        verdict = co_residence(args.peak_mb, [r for r in resident_census()
                                              if r["pid"] != os.getpid()],
                               sample()["total_mb"], declared=declared_peaks(),
                               wait_for_pid=args.wait_for_pid, starting=declared_starting())
        print(verdict["reason"] if verdict["admitted"] else f"WOULD REFUSE: {verdict['reason']}")
        return 0

    import time as _time

    # A launcher that is not in a unit of its own asks for room ONCE, landing hold included, and
    # hands any wait to `hand_off_queue`: a wait here dies with whatever cgroup started us.
    hands_off = not (args.no_queue or args.in_queue_unit)
    queued_since = None
    last_cause = None
    while True:
        try:
            launch(args.job, command, artefact=args.artefact, workdir=args.workdir, log=args.log,
                   description=args.description, asserted_live_by=args.asserted_live_by, env=env,
                   peak_mb=args.peak_mb, wait_for_pid=args.wait_for_pid,
                   expect_minutes=args.expect_minutes, run_case=run_case,
                   landing_deadline_seconds=0 if hands_off else None, holds=args.holds,
                   awaits=args.awaits, front=args.front)
            break
        except NoRoom as exc:
            if args.no_queue:
                print(f"REFUSED: {exc}")
                return 1
            if hands_off:
                locked = lock_held_trees(args.job, args.holds)
                try:
                    queue = hand_off_queue(argv, args.job, holds=args.holds)
                except LaunchRefused as refused:
                    release_held_trees(args.job, locked)
                    print(f"REFUSED: {refused}")
                    return 1
                print(f"QUEUED in unit {queue} (no room yet: {exc}). The wait survives this "
                      f"process; its log is /var/tmp/{queue}.log", flush=True)
                if args.detach:
                    return 0
                if follow_unit(queue, None, deadline_seconds=args.follow_deadline_hours * 3600) == 2:
                    return 2
                break
            now = _time.monotonic()
            cause = str(exc).split(":", 1)[0]
            if queued_since is None:
                queued_since = now
                print(f"QUEUED (no room yet; retrying every {QUEUE_RETRY_SECONDS}s): {exc}",
                      flush=True)
            elif cause != last_cause:
                # A cause printed once and never again hid a memory hold for three hours on
                # 2026-10-29: the log showed only the landing hold's lines, read as starvation.
                print(f"STILL QUEUED, now because: {exc}", flush=True)
            last_cause = cause
            if now - queued_since >= args.follow_deadline_hours * 3600:
                print(f"QUEUE DEADLINE: still no room after {int(now - queued_since)}s -- NOT "
                      f"launched: {exc}")
                return 2
            _time.sleep(QUEUE_RETRY_SECONDS)
        except LaunchRefused as exc:
            print(f"REFUSED: {exc}")
            return 1
    if args.detach:
        print(f"DETACHED: nothing here will end when {unit_name(args.job)} does -- follow it with "
              f"`python3 -m background.launch_long_job --follow-only {unit_name(args.job)}`")
        return 0
    print(f"FOLLOWING {unit_name(args.job)} to its end (pass --detach not to)", flush=True)
    return follow_unit(unit_name(args.job), args.artefact,
                       deadline_seconds=args.follow_deadline_hours * 3600)


if __name__ == "__main__":
    try:  # seat guard, FIRST act -- refuse to start on foreign soil (background/_seat.py)
        from background._seat import refuse_if_foreign
    except ModuleNotFoundError:  # launched as `python3 background/launch_long_job.py`
        from _seat import refuse_if_foreign
    refuse_if_foreign("launch_long_job")
    sys.exit(main())

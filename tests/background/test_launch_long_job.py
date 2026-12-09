"""Controls on the one launcher, and each names the death it exists for.

THE DEFECTS THESE EXIST FOR are five launches of one measurement and three deaths, all to a cgroup
nobody's `setsid` could escape, plus a live floor leg that ran unrecorded for 35 minutes after the
recording mechanism already existed. The launcher's job is to make both impossible in one call, so
these controls are written against exactly those two failures and not against its shape.

THE PARTITION IS ASSERTED BEFORE ANY LEG'S MEANING IS -- the same rule
`test_launch_liveness.py` opens with. `test_every_outcome_is_reachable` comes first, because a
launcher that refused EVERYTHING would pass every refusal test below it, and a launcher that
verified NOTHING would pass every acceptance test. Both were live possibilities while this was
being written.

BOTH DIRECTIONS OF THE FAIL-CLOSED CHOICE ARE CONTROLLED, because the module makes it twice and in
opposite directions. An unreadable `systemctl` must REFUSE a launch (a wrong "the name is free"
starts a duplicate long run) and must NOT kill one already started (a wrong "the detach failed"
destroys a good job over a broken probe). A single "fails closed" test would pass on a module that
had them the wrong way round.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import time
from pathlib import Path

import pytest

from background import launch_liveness as ll
from background import launch_long_job as llj


class _Runner:
    """A fake `subprocess.run`, answering per argv shape. Records every call it was given."""

    def __init__(self, *, active="", control_group="/user.slice/other.service",
                 run_rc=0, run_err="", show_raises=False, reset_rc=0):
        self.active, self.control_group = active, control_group
        self.run_rc, self.run_err, self.show_raises, self.reset_rc = (
            run_rc, run_err, show_raises, reset_rc)
        self.calls = []

    #: Only the TWO-ARGUMENT form is answered, because that is the only form the real thing
    #: answers. `-p=ActiveState` is accepted by `systemctl show`, prints nothing and exits 0 --
    #: the first draft of this fake matched any argv CONTAINING the property name, so it answered
    #: a flag form that returns empty in production, and nine green tests sat on top of a launcher
    #: that could not read a live unit's state at all. A fake that is more permissive than its
    #: subject converts a fail-open into a passing suite.
    def _requested(self, argv, prop):
        return any(argv[i] == "-p" and argv[i + 1] == prop for i in range(len(argv) - 1))

    def __call__(self, argv, **kw):
        self.calls.append(list(argv))
        if argv[:3] == ["systemctl", "--user", "show"]:
            if self.show_raises:
                raise OSError("systemctl is not answering")
            out = []
            if self._requested(argv, "ActiveState"):
                out.append(f"ActiveState={self.active}")
            if self._requested(argv, "ControlGroup"):
                out.append(f"ControlGroup={self.control_group}")
            return subprocess.CompletedProcess(argv, 0, "\n".join(out) + "\n", "")
        if argv[:3] == ["systemctl", "--user", "reset-failed"]:
            return subprocess.CompletedProcess(argv, self.reset_rc, "", "")
        if argv[:3] == ["systemctl", "--user", "stop"]:
            return subprocess.CompletedProcess(argv, 0, "", "")
        return subprocess.CompletedProcess(argv, self.run_rc, "", self.run_err)

    def ran(self, *prefix):
        return [c for c in self.calls if c[:len(prefix)] == list(prefix)]


@pytest.fixture
def faked_path(monkeypatch):
    """These controls are about the launcher's decisions, not about this machine's PATH.

    NOT autouse, deliberately: the door test at the bottom needs the real `systemd-run`, and a
    fixture it has to UNDO is one that silently stops applying to everything else in the same
    test the day someone adds a second patch.
    """
    monkeypatch.setattr(shutil, "which", lambda name: f"/usr/bin/{name}")


def _launch(tmp_path, runner, **over):
    kwargs = dict(
        artefact=str(tmp_path / "out.json"), workdir=str(tmp_path),
        log=str(tmp_path / "job.log"), records_path=tmp_path / "records.json",
        runner=runner, peak_mb=1000, residents=lambda: [], guest_total_mb=24000,
        expect_minutes=30)
    kwargs.update(over)
    return llj.launch("a-long-run", ["python3", "-m", "tools.nothing"], **kwargs)


def _started(runner):
    """The unit launches `runner` was asked for. The tool's name comes from the launcher's own
    argv, not a literal, so the launch-shape census does not count this file as a launch site."""
    tool = llj.systemd_run_argv("u", [], workdir="/", log="/", description="")[0]
    return [c for c in runner.calls if c[:1] == [tool]]


#: The 19:07Z box from the kernel dump: the ab5 leg at 10.2 GiB and two workers at 6.1 and 5.2.
_THE_1907Z_NEIGHBOURS = [
    {"pid": 1033543, "rss_mb": 10445.0, "unit": "longjob-ab5-runa2b.service",
     "command": "python3 -m tools.run_value_cycle_ab --level-arm"},
    {"pid": 1259605, "rss_mb": 6246.0, "unit": "sim-runner.service", "command": "python3"},
    {"pid": 1259606, "rss_mb": 5325.0, "unit": "sim-runner.service", "command": "python3"},
]


def test_a_launch_that_would_share_the_box_is_refused_and_names_the_pids(tmp_path, faked_path):
    """THE DEFECT: three long jobs died of memory or neighbours on 2026-09-29, each under an
    exclusivity rule that was prose keyed to the previous death's flag.

    The partition first: the same launch MUST be able to refuse, or a check that admits
    everything passes the admission control below. Then what the refusal says: the pids that
    would have to go -- the largest first and no more than needed -- and that nothing was started.

    Fires on: the co-residence check removed or bypassed (no refusal); a refusal that does not
    name the pids; a refusal that still reached `systemd-run`.
    """
    runner = _Runner()
    with pytest.raises(llj.LaunchRefused) as refused:
        _launch(tmp_path, runner, peak_mb=10445, residents=lambda: _THE_1907Z_NEIGHBOURS)
    why = str(refused.value)
    assert why.startswith("co-resident"), why
    assert "pid 1033543" in why, why
    # The 10.2 GiB leg going is enough on its own (22,016 <= 22,976 MB), so it is named alone.
    assert "pid 1259605" not in why and "pid 1259606" not in why, (
        f"named more pids than need to go: {why}")
    assert not _started(runner), "a refused launch still started a unit"


def test_a_launch_is_admitted_when_nothing_is_resident(tmp_path, monkeypatch, faked_path):
    """The other half of the partition: the same declared peak on an empty box starts.

    Fires on: a check that refuses everything -- which the refusal control above cannot see."""
    monkeypatch.setattr(llj, "own_cgroup", lambda *a, **k: "/user.slice/launcher.service")
    runner = _Runner()
    entry = _launch(tmp_path, runner, peak_mb=10445, residents=lambda: [])
    assert _started(runner) and entry["claim"] == ll.LIVE
    assert entry["co_residence"].startswith("admitted"), entry["co_residence"]
    assert ll.load(tmp_path / "records.json")[-1]["peak_mb"] == 10445.0


def test_a_growing_job_is_counted_at_its_declared_peak_not_its_current_size():
    """The 22222 leg was 3.7 GiB an hour into a run that peaked at 10.2 GiB. At its current size
    a 10 GiB neighbour fits; at its declared peak it does not.

    Fires on: `declared` ignored, so a job still climbing reads as room."""
    climbing = [dict(_THE_1907Z_NEIGHBOURS[0], rss_mb=3700.0), _THE_1907Z_NEIGHBOURS[1]]
    assert llj.co_residence(10445, climbing, 24032)["admitted"] is True
    held = llj.co_residence(10445, climbing, 24032,
                            declared={"longjob-ab5-runa2b.service": 10445})
    assert held["admitted"] is False and "pid 1033543" in held["reason"], held["reason"]


def test_a_recorded_peak_reaches_the_next_launchs_count(tmp_path, monkeypatch, faked_path):
    """End to end: the peak `launch()` records is the peak the next co-residence check counts.

    The record stores the unit as `systemd-run --unit=` was given it; the census names it by its
    cgroup leaf, with `.service`. Fires on: `declared_peaks` keyed the record's way, which matches
    no resident, so every live declaration is silently dropped -- the control above typed the
    suffix into its fixture and could not see it."""
    monkeypatch.setattr(llj, "own_cgroup", lambda *a, **k: "/user.slice/launcher.service")
    records = tmp_path / "records.json"
    entry = _launch(tmp_path, _Runner(), peak_mb=10445, residents=lambda: [],
                    records_path=records)
    climbing = [{"pid": 1033543, "rss_mb": 3700.0, "unit": f"{entry['unit']}.service",
                 "command": "python3"}, _THE_1907Z_NEIGHBOURS[1]]
    # At current RSS (3,700 + 6,246 + 10,445) it fits; at the declared peak it does not.
    assert llj.co_residence(10445, climbing, 24032)["admitted"] is True
    held = llj.co_residence(10445, climbing, 24032, declared=llj.declared_peaks(records))
    assert held["admitted"] is False and "pid 1033543" in held["reason"], held["reason"]


def test_waiting_on_the_blocker_admits_and_the_job_starts_behind_it(tmp_path, monkeypatch,
                                                                     faked_path):
    """`--wait-for-pid` instead of a refusal: the waited pid leaves the sum, and the unit runs
    `tools.wait_for` on it before the job. Waiting on a pid that does not free enough still refuses.

    Fires on: the wait not excluding the pid (still refused); the job started without the wait."""
    monkeypatch.setattr(llj, "own_cgroup", lambda *a, **k: "/user.slice/launcher.service")
    neighbours = lambda: _THE_1907Z_NEIGHBOURS  # noqa: E731
    with pytest.raises(llj.LaunchRefused):
        _launch(tmp_path, _Runner(), peak_mb=10445, residents=neighbours, wait_for_pid=1259606)
    runner = _Runner()
    _launch(tmp_path, runner, peak_mb=10445, residents=neighbours, wait_for_pid=1033543,
            records_path=tmp_path / "r2.json")
    argv = _started(runner)[0]
    script = argv[argv.index("-c") + 1]
    assert "tools.wait_for --pid 1033543" in script and 'exec "$@"' in script, argv
    assert argv[-3:] == ["python3", "-m", "tools.nothing"], argv


def test_a_launch_with_no_declared_peak_is_refused(tmp_path, faked_path):
    """Fires on: a missing peak treated as zero -- the unchecked launch this replaces."""
    with pytest.raises(llj.LaunchRefused, match="undeclared peak"):
        _launch(tmp_path, _Runner(), peak_mb=None)


def test_a_launch_into_a_workdir_that_is_gone_is_refused_and_nothing_starts(tmp_path, faked_path):
    """red-census-18 queued 4h42m while its scratch worktree was deleted, then died at CHDIR.
    The accept leg is every other test here, which launches into an existing `tmp_path`.

    Fires on: the check removed, or moved after the artefact mkdir -- which, for a relative
    artefact, creates the missing workdir and runs the job in an empty directory."""
    gone = tmp_path / "deleted-worktree"
    runner = _Runner()
    with pytest.raises(llj.LaunchRefused, match="not a directory"):
        _launch(tmp_path, runner, workdir=str(gone), artefact="out/census.done")
    assert not _started(runner)
    assert not gone.exists()
    assert not (tmp_path / "records.json").exists()


def test_every_outcome_is_reachable(tmp_path, monkeypatch, faked_path):
    """The partition, before any leg's meaning. A launcher that always refuses passes every
    refusal test below; one that never verifies passes every acceptance test.

    Fires on: a module whose accept path or whose refuse path has become unreachable -- which is
    what a guard tightened one leg at a time turns into, three times in one afternoon.
    """
    monkeypatch.setattr(llj, "own_cgroup", lambda *a, **k: "/user.slice/launcher.service")

    def _refusal(runner, records):
        try:
            _launch(tmp_path, runner, records_path=tmp_path / records)
        except llj.LaunchRefused as exc:
            return str(exc)
        return ""

    accepted = _launch(tmp_path, _Runner())
    by_name = _refusal(_Runner(active="active"), "r2.json")
    by_cgroup = _refusal(_Runner(control_group="/user.slice/launcher.service"), "r3.json")

    assert accepted["claim"] == ll.LIVE and accepted["detached"] is True
    assert "ALREADY RUNNING" in by_name, by_name
    assert "detach did not hold" in by_cgroup, by_cgroup


def test_the_launch_argv_never_carries_collect():
    """`--collect` garbage-collects the unit on exit and takes its exit record with it.

    Fires on: anyone adding `--collect` for tidiness. That record is the ONLY witness that
    survives a group SIGKILL -- `launch_liveness.reask` asks systemd first precisely because the
    job's own rc file is absent in exactly the case it was written to describe. Collect the unit
    and every death downgrades from DIED-with-a-Result to UNKNOWN.
    """
    argv = llj.systemd_run_argv("longjob-x", ["python3", "-c", "pass"],
                                workdir="/tmp", log="/tmp/x.log", description="d")
    assert not any(a.startswith("--collect") for a in argv), (
        f"--collect is in the launch argv: {argv}")
    assert "--user" in argv and "--unit=longjob-x" in argv


def test_the_job_gets_the_ntfy_topic_by_name_and_never_its_value_or_another_secret():
    """The 6af7fd0bfd re-drive died at import: a unit does not inherit the launcher's environment,
    and `ntfy_utils` raises without SE_NTFY_TOPIC.

    Fires on: dropping the name-only `--setenv` (the publisher dies at import again); writing the
    VALUE into argv (the secret topic shows in `ps` and the unit's record); or passing another key
    from the secrets file, such as the HMAC signing key, through the same door.
    """
    secret = {"SE_NTFY_TOPIC": "t-0123", "SE_WAKE_HMAC_KEY": "k-4567"}
    argv = llj.systemd_run_argv("longjob-x", ["python3", "-c", "pass"], workdir="/tmp",
                                log="/tmp/x.log", description="d", inherit=secret)
    assert "--setenv=SE_NTFY_TOPIC" in argv, argv
    assert not any("t-0123" in a or "k-4567" in a or "HMAC" in a for a in argv), argv
    bare = llj.systemd_run_argv("longjob-x", ["true"], workdir="/tmp", log="/tmp/x.log",
                                description="d", inherit={})
    assert not any(a.startswith("--setenv=SE_NTFY_TOPIC") for a in bare), (
        "a name-only --setenv with the name unset is a launch systemd-run cannot honour")


def test_both_streams_land_in_one_file_and_python_does_not_buffer():
    """The 09-07 launch left a 240-byte log holding one import warning and no stdout at all.

    Fires on: a launch that redirects only one stream, sends the two to different files, or drops
    PYTHONUNBUFFERED. Python block-buffers stdout to a file; a killed process loses the buffer
    entirely, so an unbuffered stream is the difference between a diagnosable death and a log that
    looks like the job never started.
    """
    argv = llj.systemd_run_argv("longjob-x", ["python3", "-c", "pass"],
                                workdir="/tmp", log="/var/tmp/one.log", description="d")
    assert "--property=StandardOutput=append:/var/tmp/one.log" in argv
    assert "--property=StandardError=append:/var/tmp/one.log" in argv
    assert "--setenv=PYTHONUNBUFFERED=1" in argv
    assert "--property=WorkingDirectory=/tmp" in argv


def test_a_launch_that_lands_in_the_launchers_own_cgroup_is_stopped_and_never_recorded(
        tmp_path, monkeypatch, faked_path):
    """The whole point, asserted at the property and not at a pid.

    Fires on: a launcher that checks "is the pid alive" instead of "whose cgroup owns it". The
    09-07 run was verified live at five minutes by a waiter and was dead by the next tick -- being
    briefly alive is true of every job that is about to be killed. And a launch that did not
    detach must leave NO `live` record behind, or the deadman inherits a claim for a corpse.
    """
    monkeypatch.setattr(llj, "own_cgroup", lambda *a, **k: "/user.slice/app.slice/seat.service")
    runner = _Runner(control_group="/user.slice/app.slice/seat.service/child")
    with pytest.raises(llj.LaunchRefused) as refused:
        _launch(tmp_path, runner)

    assert "KillMode=control-group" in str(refused.value)
    assert runner.ran("systemctl", "--user", "stop"), "the failed launch was left running"
    assert ll.load(tmp_path / "records.json") == [], (
        "a launch that did not detach wrote a `live` record anyway")


def test_an_unverifiable_cgroup_does_not_kill_a_healthy_launch(tmp_path, monkeypatch, faked_path):
    """The OTHER direction of the same choice, and it must not be the same direction.

    Fires on: a launcher that reads a broken probe as a failed detach. `systemd-run` returning 0
    IS the reparenting; an unanswerable `systemctl` is missing corroboration, not evidence. Killing
    a good long run over it would make this module worse than the hand-rolled scripts it replaces.
    """
    monkeypatch.setattr(llj, "own_cgroup", lambda *a, **k: "/user.slice/app.slice/seat.service")
    runner = _Runner(show_raises=True)
    # The name-held probe fails closed, so it would refuse first; let that one answer and break
    # only the ControlGroup read, which is the state under test.
    monkeypatch.setattr(llj, "name_is_held", lambda unit, **kw: False)
    monkeypatch.setattr(llj, "clear_a_corpse", lambda unit, **kw: False)
    entry = _launch(tmp_path, runner)

    assert entry["detached"] is None and "UNVERIFIED" in entry["detach_why"]
    assert not runner.ran("systemctl", "--user", "stop"), (
        "a healthy launch was stopped because its cgroup could not be READ")
    assert ll.load(tmp_path / "records.json")[0]["claim"] == ll.LIVE


def test_an_unreadable_systemctl_refuses_rather_than_starting_a_second_copy(tmp_path, faked_path):
    """Fail-closed on the name, which is the opposite direction to the test above it.

    Fires on: a launcher that treats "we could not ask" as "the name is free". Six launches of one
    measurement got past a `pgrep` guard on 2026-08-10 because the guard could only see the live
    ones; the fixed unit name makes double-launch refusal a fact asserted by init, and that only
    holds while an unreadable answer refuses.
    """
    assert llj.name_is_held("longjob-a-long-run", runner=_Runner(show_raises=True)) is True
    with pytest.raises(llj.LaunchRefused) as refused:
        _launch(tmp_path, _Runner(show_raises=True))
    assert "ALREADY RUNNING" in str(refused.value)


def test_a_corpse_is_cleared_but_a_live_unit_is_never_reset(tmp_path):
    """A FAILED unit stays loaded and its refusal is word-for-word a LIVE unit's.

    Fires on: no clearing (one dead run blocks every future launch of that job forever) and on
    blanket clearing (which deletes a RUNNING measurement's own registration and hands a second
    one the name). Both legs, because a `reset-failed` that fires on everything passes the first
    test alone.
    """
    dead = _Runner(active="failed")
    assert llj.clear_a_corpse("longjob-x", runner=dead) is True
    assert dead.ran("systemctl", "--user", "reset-failed")

    alive = _Runner(active="active")
    assert llj.clear_a_corpse("longjob-x", runner=alive) is False
    assert not alive.ran("systemctl", "--user", "reset-failed")


def test_a_launch_whose_record_cannot_be_written_is_stopped(tmp_path, monkeypatch, faked_path):
    """THE VACUITY THIS MODULE CLOSES: there is no such thing here as a running, unrecorded job.

    Fires on: a launcher that shrugs at a failed record write and returns the running job anyway.
    That state -- alive and invisible -- is what let a live floor leg run unrecorded for 35 minutes
    after `launch_liveness` already existed, and it is invisible to the deadman, to `--check`, and
    to every document asserting it in flight. Stopping the job is the costly half of the trade and
    it is deliberate: a relaunch is one command.
    """
    monkeypatch.setattr(llj, "own_cgroup", lambda *a, **k: "/user.slice/launcher.service")

    def _no(*a, **k):
        raise OSError("read-only file system")

    monkeypatch.setattr(ll, "record", _no)
    runner = _Runner()
    with pytest.raises(llj.LaunchRefused) as refused:
        _launch(tmp_path, runner)

    assert "was stopped" in str(refused.value) and "invisible" in str(refused.value)
    assert runner.ran("systemctl", "--user", "stop"), (
        "a job that could not be recorded was left running, which is the exact invisibility this "
        "launcher exists to abolish")


def test_a_recorded_launch_is_one_the_deadman_can_settle(tmp_path, monkeypatch, faked_path):
    """End to end: what `launch()` writes is what `launch_liveness.check()` re-asks.

    Fires on: a record whose fields the re-ask cannot use -- a missing `unit` (so systemd is never
    asked and every verdict falls through to UNKNOWN) or a missing `artefact` (so a completed run
    can never read as FINISHED). Written against the CONSUMER rather than against the field names,
    because the two modules going out of step is silent otherwise.
    """
    monkeypatch.setattr(llj, "own_cgroup", lambda *a, **k: "/user.slice/launcher.service")
    records = tmp_path / "records.json"
    entry = _launch(tmp_path, _Runner(), records_path=records)
    assert entry["unit"] == "longjob-a-long-run"

    Path(entry["artefact"]).write_text("{}", encoding="utf-8")
    stale, lines, settled = ll.check(
        records, probe=lambda unit: {"ActiveState": "inactive", "Result": "success",
                                     "ExecMainStatus": "0"})
    assert stale == 1 and settled[0]["claim"] == ll.FINISHED, lines
    assert json.loads(records.read_text())[0]["claim"] == ll.FINISHED


def test_the_unit_name_is_fixed_and_derivable_from_the_job(tmp_path):
    """A record's reader must be able to ask systemd about the job without a string only the
    launcher knew.

    Fires on: a per-launch unique unit name (a pid, a timestamp). Uniqueness would defeat the one
    protection init gives for free -- it refuses to start a second unit under a live name -- and
    would leave `systemctl --user list-units 'longjob-*'` unable to census what is in flight.
    """
    assert llj.unit_name("A Long Run/2026") == "longjob-a-long-run-2026"
    assert llj.unit_name("a-long-run") == llj.unit_name("A Long Run")
    with pytest.raises(llj.LaunchRefused):
        llj.unit_name("///")


#: Asked once: each spelling of the tool's name is a sighting `tools/launch_shape_census` counts.
_NO_USER_SYSTEMD = shutil.which("systemd-run") is None


@pytest.mark.real_subprocess
@pytest.mark.skipif(_NO_USER_SYSTEMD, reason="no user systemd here")
def test_a_real_launch_detaches_and_logs_both_streams(tmp_path, monkeypatch):
    """THE DOOR. Everything above runs against a fake runner and is therefore blind to whether
    these properties are ones systemd actually accepts.

    Fires on: a property name systemd rejects, an `append:` form it does not support, a unit that
    lands in the launcher's own cgroup for real. Four seconds of a real transient unit buys the one
    thing no fake can: that the argv this module builds is an argv the init system will take.

    IT EARNED ITS PLACE ON ITS FIRST RUN. `_show` was built with `-p=ActiveState`, which
    `systemctl show` accepts, answers with nothing, and exits 0 -- so every property read came
    back empty with a healthy rc and `name_is_held` read that as "the name is free". Nine tests
    above this one were green against a launcher that could not read a live unit at all, and
    would have started a second copy of a long job beside a running one.
    """
    log, artefact = tmp_path / "real.log", tmp_path / "real.json"
    # The live QUEUE is admission too (queued_ahead, 7-8 Dec): with real books waiting, a 1 MB job
    # was refused here on 9 Dec behind ep4's declared 12.5 GB, red on clean origin/main.
    monkeypatch.setattr(llj, "queued_ahead", lambda *a, **k: {})
    job = f"selftest-{abs(hash(str(tmp_path))) % 10**8}"
    unit = llj.unit_name(job)
    try:
        # It has to still be RUNNING when we look. A job that exits instantly is already
        # collected by the time the cgroup is probed -- observed on the first run of this test,
        # and it is why `verify_detached` reports UNVERIFIED rather than a failure for that case.
        entry = llj.launch(
            job, ["/bin/bash", "-c",
                  f"echo to-stdout; echo to-stderr >&2; echo '{{}}' > {artefact}; sleep 4"],
            artefact=str(artefact), workdir=str(tmp_path), log=str(log),
            records_path=tmp_path / "records.json", peak_mb=1, expect_minutes=1,
            # The subject is the detach, not admission (controlled above against fixtures). On
            # the real census this test went red whenever the box was full -- 27 Nov, a 1 MB
            # job refused beside a 7 GB sim-runner and a running publish gate.
            residents=lambda: [])
        assert entry["detached"] is True, entry["detach_why"]
        # A bounded wait on the artefact this launch names -- ten seconds, then we read whatever
        # is there and let the assertion say what was missing.
        for _ in range(100):
            if artefact.exists():
                break
            time.sleep(0.1)
        text = log.read_text(encoding="utf-8")
        assert "to-stdout" in text and "to-stderr" in text, (
            f"both streams must reach one file; got {text!r}")
    finally:
        subprocess.run(["systemctl", "--user", "stop", unit], capture_output=True, timeout=60)
        subprocess.run(["systemctl", "--user", "reset-failed", unit],
                       capture_output=True, timeout=60)


def test_a_run_over_an_hour_must_state_its_case_and_one_that_does_or_is_shorter_starts(tmp_path):
    """Defect: a multi-hour run starts with no stated question. In the week to 2026-10-08, 27 runs
    over an hour used 86.5 box-hours and 21 were rule comparisons the decision probe answers in
    minutes; nothing asked any of them what they were for before they took the box.

    THE WHOLE PARTITION IN ONE TEST, so a rule that refused everything cannot pass: undeclared is
    refused, over the line without a case is refused naming what is missing, and both a stated
    case and a short run start -- with the case written into the record before the run begins.
    """
    with pytest.raises(llj.LaunchRefused, match="undeclared duration"):
        _launch(tmp_path, _Runner(), expect_minutes=None)
    with pytest.raises(llj.LaunchRefused, match="why_not_minutes, would_change"):
        _launch(tmp_path, _Runner(), expect_minutes=180, run_case={"question": "q"})
    case = {"question": "how often does a debtor move home",
            "why_not_minutes": "a move by a debtor needs ~2,000 customer-years to appear 10 times",
            "would_change": "fewer than 5 sets the move-out debt toggle to GAP"}
    entry = _launch(tmp_path, _Runner(), expect_minutes=180, run_case=case)
    assert entry["run_case"] == case and entry["expect_minutes"] == 180
    assert _launch(tmp_path, _Runner(), expect_minutes=45, records_path=tmp_path / "r2.json")


# ── following the unit to its end (director, 2026-10-10) ────────────────────────────────────────

def test_follow_WAITS_while_the_unit_is_held_and_returns_only_when_it_ends(tmp_path):
    """Fires on: a follower that returns while the job still runs -- the session is woken by a
    command that ended when the job was QUEUED, which is the five-hour unread result."""
    states = iter([True, True, True, False])
    slept = []
    artefact = tmp_path / "out.json"
    artefact.write_text("{}")
    rc = llj.follow_unit("longjob-x", str(artefact), held=lambda u: next(states),
                         show=lambda u, *p: {"Result": "success", "ExecMainStatus": "0"},
                         sleep=slept.append, clock=lambda: 0.0, say=lambda m: None)
    assert len(slept) == 3, "it must keep waiting for as long as the unit is held"
    assert rc == 0


def test_follow_reports_a_failed_or_artefactless_end_as_not_success(tmp_path):
    """Fires on: every ending read as success -- a failed measurement wakes the session looking
    finished."""
    said = []
    rc = llj.follow_unit("longjob-x", str(tmp_path / "missing.json"), held=lambda u: False,
                         show=lambda u, *p: {"Result": "exit-code", "ExecMainStatus": "1"},
                         sleep=lambda s: None, clock=lambda: 0.0, say=said.append)
    assert rc == 1 and "MISSING" in said[-1] and "exit-code" in said[-1]


def test_follow_past_its_deadline_says_STILL_RUNNING_not_finished():
    """Fires on: a deadline read as completion."""
    t = iter(range(0, 10_000, 100))
    said = []
    rc = llj.follow_unit("longjob-x", None, deadline_seconds=250, held=lambda u: True,
                         show=lambda u, *p: {}, sleep=lambda s: None, clock=lambda: next(t),
                         say=said.append)
    assert rc == 2 and "not finished" in said[-1]


def test_the_command_line_FOLLOWS_by_default_and_detach_opts_out(monkeypatch):
    """Fires on: following made opt-in again -- the pattern the director asked fixed is a launch
    that returns at scheduling time unless someone remembers to follow it."""
    calls = []
    monkeypatch.setattr(llj, "launch", lambda *a, **k: {"unit": "longjob-x"})
    monkeypatch.setattr(llj, "follow_unit", lambda unit, artefact, **k: calls.append(unit) or 0)
    base = ["--job", "x", "--artefact", "/tmp/a", "--peak-mb", "10", "--", "true"]
    assert llj.main(base) == 0 and calls == ["longjob-x"]
    assert llj.main(["--detach", *base]) == 0 and calls == ["longjob-x"]


def test_a_launch_with_NO_ROOM_queues_and_then_follows_rather_than_returning(monkeypatch):
    """Fires on: a no-room refusal returned to the caller -- the job was asked for and never runs
    unless someone remembers to relaunch it, which is the same unread-result shape."""
    tries, followed, slept = [], [], []

    def launch(*a, **k):
        tries.append(1)
        if len(tries) < 3:
            raise llj.NoRoom("co-resident: no room yet")
        return {"unit": "longjob-x"}
    monkeypatch.setattr(llj, "launch", launch)
    monkeypatch.setattr(llj, "follow_unit", lambda unit, artefact, **k: followed.append(unit) or 0)
    monkeypatch.setattr("time.sleep", slept.append)
    # The WAIT IN PLACE belongs only to a launcher already in its queue unit; anywhere else the
    # wait is handed off (`test_a_queued_launch_hands_its_wait_to_a_unit_of_its_own`).
    base = [llj.IN_QUEUE_UNIT_FLAG, "--job", "x", "--artefact", "/tmp/a", "--peak-mb", "10",
            "--", "true"]
    assert llj.main(base) == 0
    assert len(tries) == 3 and len(slept) == 2 and followed == ["longjob-x"]


def test_a_queue_names_each_new_cause_of_its_wait_not_only_the_first(monkeypatch, capsys):
    """Fires on: a queue that prints its first refusal and then retries in silence. On
    2026-10-29 the census's memory hold sat behind three hours of landing-hold lines."""
    causes = iter(["co-resident: 39911 MB", "co-resident: 39000 MB",
                   "held for 5400s and the landing has not finished: x", "co-resident: 24000 MB"])

    def launch(*a, **k):
        cause = next(causes, None)
        if cause:
            raise llj.NoRoom(cause)
        return {"unit": "longjob-x"}
    monkeypatch.setattr(llj, "launch", launch)
    monkeypatch.setattr("time.sleep", lambda s: None)
    assert llj.main([llj.IN_QUEUE_UNIT_FLAG, "--detach", "--job", "x", "--artefact", "/tmp/a",
                     "--peak-mb", "10", "--", "true"]) == 0
    out = capsys.readouterr().out
    assert "held for 5400s" in out and "co-resident: 24000 MB" in out, out
    assert "39000 MB" not in out, "a repeat of the same cause is not news"


def test_a_queued_launch_hands_its_wait_to_a_unit_of_its_own(monkeypatch):
    """Fires on: the wait for room run in the CALLER's cgroup again -- the death of two supplier
    arms on 2026-10-21, queued from a tick and killed with it before they had a unit or a record
    (be60ad914). Also on: the landing hold waited out in place (90 min in the doomed cgroup), and
    the handed-off copy handing off again instead of waiting.

    The partition first: the hand-off branch is TAKEN, and the in-place branch still exists for
    the copy running inside the queue unit."""
    deadlines, handed, followed = [], [], []

    def launch(*a, **k):
        deadlines.append(k["landing_deadline_seconds"])
        raise llj.NoRoom("co-resident: no room yet")
    monkeypatch.setattr(llj, "launch", launch)
    monkeypatch.setattr(llj, "hand_off_queue",
                        lambda argv, job, **k: handed.append(list(argv)) or llj.queue_unit_name(job))
    monkeypatch.setattr(llj, "follow_unit", lambda unit, artefact, **k: followed.append(unit) or 0)
    monkeypatch.setattr("time.sleep", lambda s: (_ for _ in ()).throw(AssertionError("waited here")))
    base = ["--job", "x", "--artefact", "/tmp/a", "--peak-mb", "10", "--", "true"]
    llj.main(base)
    assert handed == [base] and deadlines == [0], (handed, deadlines)
    assert followed == ["longjob-x-queued", "longjob-x"], followed
    handed.clear()
    followed.clear()
    assert llj.main(["--detach", *base]) == 0 and followed == [] and len(handed) == 1

    # And the copy inside the queue unit waits in place, under the full landing hold.
    monkeypatch.setattr("time.sleep", lambda s: (_ for _ in ()).throw(StopIteration))
    handed.clear()
    deadlines.clear()
    with pytest.raises(StopIteration):
        llj.main([llj.IN_QUEUE_UNIT_FLAG, *base])
    assert handed == [] and deadlines == [None]


def test_the_queue_unit_reruns_this_launch_detached_and_never_hands_off_again(tmp_path):
    """Fires on: a queue unit that would follow (it would hold its unit for the whole job), that
    would hand off again (a queue unit forever spawning queue units), or one started with
    `--collect`, which throws away the record of how the wait ended."""
    runner = _Runner()
    argv = ["--job", "x", "--artefact", "a.json", "--peak-mb", "10", "--", "true"]
    unit = llj.hand_off_queue(argv, "x", cwd=str(tmp_path), runner=runner,
                              launcher_cgroup="/user.slice/app.slice/worker-tick.service")
    assert unit == "longjob-x-queued"
    run = next(c for c in runner.calls if f"--unit={unit}" in c)
    assert f"--unit={unit}" in run and "--collect" not in run
    assert f"--property=WorkingDirectory={tmp_path}" in run
    tail = run[run.index("background.launch_long_job") + 1:]
    assert tail == [llj.IN_QUEUE_UNIT_FLAG, "--detach", *argv], tail


@pytest.mark.real_subprocess
@pytest.mark.skipif(_NO_USER_SYSTEMD, reason="no user systemd here")
def test_a_launch_queued_from_a_parent_that_then_exits_is_still_queued(tmp_path):
    """THE DOOR for the queue. A parent unit stands in for the bounded tick: a transient service
    with the default KillMode=control-group, so when its main process exits systemd kills
    everything left in its cgroup -- the teardown that took two arms on 2026-10-21. The parent
    launches a job that can never be admitted (a declared peak no box has), so it MUST queue, and
    exits. The queue has to outlive it.

    Fires on: the wait run in the parent's cgroup (the parent never exits inside the bound, and
    nothing is left behind once it is stopped), or handed to a child of the parent rather than to
    the user manager (the child dies with the parent)."""
    tag = abs(hash(str(tmp_path))) % 10**8
    job, parent = f"selftest-queued-{tag}", f"selftest-parent-{tag}"
    queue = llj.queue_unit_name(job)
    repo = str(Path(llj.__file__).resolve().parent.parent)
    log = tmp_path / "parent.log"
    try:
        # The parent is started with this module's own argv builder, so it is the launch shape
        # the one-launcher census already counts rather than a second hand-spelled one.
        started = subprocess.run(llj.systemd_run_argv(
            parent, ["python3", "-m", "background.launch_long_job", "--detach",
                     "--job", job, "--artefact", str(tmp_path / "never.json"),
                     "--workdir", str(tmp_path), "--peak-mb", "1e9", "--expect-minutes", "1",
                     "--", "/bin/true"],
            workdir=repo, log=str(log), description="selftest: a tick that queues and exits",
            env={"PYTHONPATH": repo}), capture_output=True, text=True, timeout=60)
        assert started.returncode == 0, started.stderr
        for _ in range(600):
            if not llj.name_is_held(parent):
                break
            time.sleep(0.1)
        text = log.read_text(encoding="utf-8") if log.exists() else ""
        # The branch was reached at all: the parent queued, it was not refused or admitted.
        assert f"QUEUED in unit {queue}" in text, text[-2000:]
        assert not llj.name_is_held(parent), "the parent must be gone for this to test anything"
        assert llj.name_is_held(queue), (
            f"the parent exited and took the queue with it: nothing holds `{queue}`")
    finally:
        for unit in (parent, queue):
            subprocess.run(["systemctl", "--user", "stop", unit], capture_output=True, timeout=60)
            subprocess.run(["systemctl", "--user", "reset-failed", unit],
                           capture_output=True, timeout=60)


def test_no_queue_and_a_refusal_waiting_cannot_cure_still_return_at_once(monkeypatch):
    """Fires on: queueing a refusal that waiting cannot cure (a missing run case) -- it would
    retry for a day -- or ignoring --no-queue."""
    monkeypatch.setattr("time.sleep", lambda s: (_ for _ in ()).throw(AssertionError("slept")))
    base = ["--job", "x", "--artefact", "/tmp/a", "--peak-mb", "10", "--", "true"]
    monkeypatch.setattr(llj, "launch", lambda *a, **k: (_ for _ in ()).throw(llj.NoRoom("full")))
    assert llj.main(["--no-queue", *base]) == 1
    monkeypatch.setattr(llj, "launch",
                        lambda *a, **k: (_ for _ in ()).throw(llj.LaunchRefused("no run case")))
    assert llj.main(base) == 1


def test_a_deferral_names_how_far_a_long_job_has_run_past_what_it_declared(tmp_path):
    """Defect it names: a long job held the box 4h46m against a 50-minute declaration, and every
    deferral named its peak and pids but never its overrun, so the stall read like normal work.

    Fires on: the declared minutes not reaching the census (no note at all), and on the flag
    firing for a job inside its declaration (a note that cries wolf)."""
    from datetime import datetime, timezone

    from background import launch_liveness
    from background import resource_headroom as rh

    records = tmp_path / "records.json"
    launch_liveness.record("save-eight", "longjob-save-eight", "/tmp/a.json", path=records,
                           launched_at="2026-10-13T06:21:00Z", peak_mb=3800, expect_minutes=50)
    launch_liveness.record("on-time", "longjob-on-time", "/tmp/b.json", path=records,
                           launched_at="2026-10-13T10:37:00Z", peak_mb=3800, expect_minutes=80)
    residents = [{"pid": 11, "unit": "longjob-save-eight.service"},
                 {"pid": 12, "unit": "longjob-on-time.service"}]
    now = datetime(2026, 10, 13, 11, 7, tzinfo=timezone.utc)
    jobs = {j["unit"]: j for j in rh.running_long_jobs(records, residents, now=now)}
    late, fine = jobs["longjob-save-eight.service"], jobs["longjob-on-time.service"]
    assert round(late["elapsed_min"]) == 286 and late["expect_minutes"] == 50
    assert "OVERRUN" in rh._overrun_note(late) and "5.7x" in rh._overrun_note(late)
    assert rh._overrun_note(fine) and "OVERRUN" not in rh._overrun_note(fine)


def test_two_launches_together_are_not_both_admitted_against_one_snapshot(tmp_path, monkeypatch,
                                                                           faked_path):
    """THE DEFECT (14 Oct): dvn480-seeds-a and -b, launched a fraction of a second apart, each
    printed the same admission sum and neither counted the other -- 24,479 MB declared against a
    23,008 MB budget. The census never shows the sibling (as at launch time: no process yet).

    Partition first: a lone launch of the same size IS admitted, so a door refusing everything
    cannot pass. Then the pair: A is held inside `systemd-run` while B asks; exactly one starts.

    Fires on: the ledger lock removed (B decides before A's record exists); the zero-member leg
    removed (B reads A's record but counts its unit, absent from the census, at 0 MB)."""
    import threading

    from background.resource_headroom import RESERVE_FOR_UNDECLARED_MB

    monkeypatch.setattr(llj, "own_cgroup", lambda *a, **k: "/user.slice/launcher.service")
    guest = 2 * 1000 + RESERVE_FOR_UNDECLARED_MB - 1  # room for one 1000 MB peak, not two
    lone = _launch(tmp_path, _Runner(), guest_total_mb=guest + 1000,
                   records_path=tmp_path / "lone.json")
    assert lone["co_residence"].startswith("admitted"), lone["co_residence"]

    records = tmp_path / "records.json"
    a_starting = threading.Event()

    class _SlowStart(_Runner):
        def __call__(self, argv, **kw):
            result = super().__call__(argv, **kw)
            if _started(self) and not a_starting.is_set():
                a_starting.set()
                time.sleep(0.5)  # the window: B asks while A is between decision and record
            return result

    outcome = {}

    def go(name, runner):
        try:
            llj.launch(name, ["python3", "-m", "tools.nothing"], artefact=str(tmp_path / name),
                       workdir=str(tmp_path), log=str(tmp_path / f"{name}.log"),
                       records_path=records, runner=runner, peak_mb=1000,
                       residents=lambda: [], guest_total_mb=guest, expect_minutes=30)
            outcome[name] = "admitted"
        except llj.NoRoom as exc:
            outcome[name] = f"refused: {exc}"

    a = threading.Thread(target=go, args=("seeds-a", _SlowStart()))
    a.start()
    assert a_starting.wait(10), "A never reached systemd-run"
    go("seeds-b", _Runner())
    a.join(10)
    assert outcome["seeds-a"] == "admitted", outcome
    assert outcome["seeds-b"].startswith("refused"), outcome
    assert "no process in the census yet" in outcome["seeds-b"], outcome


def test_a_declared_unit_with_no_process_stops_counting_after_the_grace(tmp_path):
    """The other side of the zero-member leg: a `live` record whose job has ended holds no memory,
    so past `STARTING_GRACE_SECONDS` it must not refuse its neighbours until the deadman settles it.

    Fires on: the grace dropped (an ended job blocks the box), or the window never opening."""
    from datetime import datetime, timedelta, timezone

    records = tmp_path / "records.json"
    ll.record("seeds-a", llj.unit_name("seeds-a"), str(tmp_path / "a"), path=records,
              peak_mb=1000, launched_at="2026-10-14T12:00:00Z")
    at = datetime(2026, 10, 14, 12, 0, tzinfo=timezone.utc)
    inside = llj.declared_starting(records, now=at + timedelta(seconds=10))
    past = llj.declared_starting(
        records, now=at + timedelta(seconds=llj.STARTING_GRACE_SECONDS + 1))
    assert inside == {"longjob-seeds-a.service": 1000.0}, inside
    assert past == {}, past


class _QueueRunner(_Runner):
    """`_Runner`, plus a box with queue units waiting: {queue unit: (entered at, ExecStart argv)}."""

    def __init__(self, queues: dict, **kw):
        super().__init__(**kw)
        self.queues = queues

    def __call__(self, argv, **kw):
        if argv[:3] == ["systemctl", "--user", "list-units"]:
            self.calls.append(list(argv))
            out = "".join(f"{u}.service loaded active running queued launch\n" for u in self.queues)
            return subprocess.CompletedProcess(argv, 0, out, "")
        if argv[:3] == ["systemctl", "--user", "show"] and argv[3].removesuffix(".service") in self.queues:
            self.calls.append(list(argv))
            at, exec_argv = self.queues[argv[3].removesuffix(".service")]
            if self._requested(argv, "ActiveEnterTimestampMonotonic"):
                return subprocess.CompletedProcess(argv, 0, f"ActiveEnterTimestampMonotonic={at}\n", "")
            if self._requested(argv, "ExecStart"):
                return subprocess.CompletedProcess(
                    argv, 0, "ExecStart={ path=/usr/bin/python3 ; argv[]=/usr/bin/python3 "
                    + " ".join(exec_argv) + " ; ignore_errors=no }\n", "")
        return super().__call__(argv, **kw)


def _queued(job, peak, *extra):
    return ["-m", "background.launch_long_job", "--in-queue-unit", "--detach", "--job", job,
            "--peak-mb", str(peak), *extra]


def test_a_later_queued_job_cannot_take_the_room_an_earlier_one_waits_for(tmp_path, faked_path):
    """THE DEFECT (7-8 Dec): every queue unit re-asked every 60 s and the first to fit won, so a
    book queued at 02:37Z could take the room the P1 thesis pair had waited in since 23:33Z.

    The partition first, over one box with room for either job but not both: the EARLIER waiter
    is admitted (so the order is not a refusal of everything); the LATER one is refused naming the
    earlier unit; and once the earlier queue has gone, the later one is admitted in its turn.

    Fires on: the earlier waiters not counted at admission (the later job is admitted); the order
    reversed (the earlier job is refused). A job's own queue needs no clause of its own: it entered
    when the job did, so the strict "before" already leaves it out (mutated, 8 Dec: equivalent).
    """
    from background.resource_headroom import RESERVE_FOR_UNDECLARED_MB
    guest = RESERVE_FOR_UNDECLARED_MB + 15000           # room for 12000 OR 10000, not both
    queues = {"longjob-p1-pair-queued": (100, _queued("p1-pair", 12000)),
              "longjob-ep1-book-queued": (200, _queued("ep1-book", 10000))}

    def ask(job, peak, runner):
        return llj.launch(job, ["python3", "-m", "tools.nothing"],
                          artefact=str(tmp_path / f"{job}.json"), workdir=str(tmp_path),
                          log=str(tmp_path / f"{job}.log"), records_path=tmp_path / f"{job}.rec",
                          runner=runner, peak_mb=peak, residents=lambda: [],
                          guest_total_mb=guest, expect_minutes=30)

    earlier = _QueueRunner(queues)
    assert ask("p1-pair", 12000, earlier)["unit"] == llj.unit_name("p1-pair")
    assert _started(earlier), "the earlier waiter was not admitted: the order refuses everything"

    later = _QueueRunner(queues)
    with pytest.raises(llj.NoRoom) as refused:
        ask("ep1-book", 10000, later)
    assert "longjob-p1-pair.service" in str(refused.value)
    assert not _started(later)

    in_turn = _QueueRunner({"longjob-ep1-book-queued": queues["longjob-ep1-book-queued"]})
    assert ask("ep1-book", 10000, in_turn)["unit"] == llj.unit_name("ep1-book")


def test_a_direct_launch_queues_behind_every_waiter_and_an_artefact_wait_holds_no_room(tmp_path):
    """A launch with no queue unit of its own entered now, so every room-waiter is ahead of it; a
    queue still awaiting a file is not waiting for room (24 Nov, A4) and holds none.

    Fires on: a direct launch treated as ahead of the queue; an unmet await counted as room held.
    """
    absent = str(tmp_path / "not-yet.txt")
    queues = {"longjob-a-queued": (100, _queued("a", 7000)),
              "longjob-b-queued": (200, _queued("b", 5000, "--awaits", absent))}
    assert llj.queued_ahead("fresh", runner=_QueueRunner(queues)) == {"longjob-a.service": 7000.0}
    (tmp_path / "not-yet.txt").write_text("")
    assert llj.queued_ahead("fresh", runner=_QueueRunner(queues)) == {
        "longjob-a.service": 7000.0, "longjob-b.service": 5000.0}
    assert llj.queued_ahead("b", runner=_QueueRunner(queues)) == {"longjob-a.service": 7000.0}
    assert llj.queued_ahead("a", runner=_QueueRunner(queues)) == {}


def test_a_front_waiter_is_ahead_of_every_plain_waiter_and_only_of_them():
    """`--front` (9 Dec): a front waiter counts every plain waiter as behind it, and every plain
    waiter counts it as ahead whenever it entered; front waiters keep first-come among themselves.

    The whole partition is asserted first, so a front that orders nothing cannot pass: the late
    front job sees nothing ahead, the early plain job sees the late front job ahead, and a second
    front job sees the first. Fires on: the flag ignored (the front job sees both plain waiters);
    front waiters not counted by plain ones (the plain job sees nothing); front-vs-front FIFO lost.
    A `--front` token after `--` belongs to the job's command and orders nothing.
    """
    queues = {"longjob-a-queued": (100, _queued("a", 7000)),
              "longjob-b-queued": (200, _queued("b", 5000, "--", "sh", "-c", "x --front")),
              "longjob-f-queued": (300, _queued("f", 3000, "--front", "store-build")),
              "longjob-g-queued": (400, _queued("g", 2000, "--front=second"))}
    run = _QueueRunner(queues)
    ahead = {j: llj.queued_ahead(j, runner=run, front=j in ("f", "g")) for j in "abfg"}
    assert ahead["f"] == {} and ahead["a"] and ahead["g"], ahead
    assert ahead["a"] == {"longjob-f.service": 3000.0, "longjob-g.service": 2000.0}
    assert ahead["b"] == {"longjob-a.service": 7000.0, "longjob-f.service": 3000.0,
                          "longjob-g.service": 2000.0}
    assert ahead["g"] == {"longjob-f.service": 3000.0}

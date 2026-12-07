"""The advisor's inbox lands only signed commits that touch only the advisor folder, and the merge
keeps the advisor's signature where the channel's provenance check reads it (director, 7 Dec)."""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from background import advisor_channel as ac
from background import advisor_inbox as ai

STEER = "a steer\n"


def _git(cwd, *a):
    return subprocess.run(["git", *a], cwd=str(cwd), check=True, capture_output=True, text=True)


@pytest.fixture()
def world(tmp_path, monkeypatch):
    key = tmp_path / "key"
    subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(key)], check=True)
    signers = tmp_path / "allowed_signers"
    signers.write_text("advisor " + (tmp_path / "key.pub").read_text())
    monkeypatch.setattr(ai, "ALLOWED_SIGNERS", signers)
    monkeypatch.setattr(ac, "ALLOWED_SIGNERS", signers)
    origin, advisor, machine = tmp_path / "origin.git", tmp_path / "advisor", tmp_path / "machine"
    _git(tmp_path, "init", "-q", "--bare", "-b", "main", str(origin))
    _git(tmp_path, "clone", "-q", str(origin), str(advisor))
    for repo in (advisor,):
        _git(repo, "config", "user.name", "advisor")
        _git(repo, "config", "user.email", "a@a")
    (advisor / "README").write_text("main\n")
    _git(advisor, "add", "-A")
    _git(advisor, "commit", "-q", "-m", "root")
    _git(advisor, "push", "-q", "origin", "HEAD:main")
    _git(tmp_path, "clone", "-q", str(origin), str(machine))
    _git(machine, "config", "user.name", "machine")
    _git(machine, "config", "user.email", "m@m")
    (machine / "docs/observability").mkdir(parents=True)

    def push(path: str, body: str, *, signed: bool = True) -> str:
        f = advisor / path
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(body)
        _git(advisor, "add", "-A")
        sign = (["-c", "gpg.format=ssh", "-c", f"user.signingkey={key}", "commit", "-S"]
                if signed else ["commit"])
        _git(advisor, *sign, "-q", "-m", f"advisor: {path}")
        _git(advisor, "push", "-q", "-f", "origin", f"HEAD:refs/heads/{ai.INBOX_BRANCH}")
        return _git(advisor, "rev-parse", "HEAD").stdout.strip()

    return machine, push


def _verdict(machine, tip):
    _git(machine, "fetch", "-q", "origin", f"+refs/heads/{ai.INBOX_BRANCH}:{ai.INBOX_TRACKING_REF}",
         "main")
    return ai.judge(machine, tip)


GOOD = f"{ac.ADVISOR_DIR_REL}/DIRECTOR_STEER_X.md"


@pytest.mark.parametrize("path, signed, refused_for", [
    (GOOD, True, None),                                          # the landing branch
    (GOOD, False, "not signed by the advisor's pinned key"),
    ("company/pricing.py", True, "outside docs/staging/advisor/"),
    ("docs/staging/advisor_not_really/X.md", True, "outside docs/staging/advisor/"),
])
def test_the_inbox_lands_only_signed_commits_inside_the_advisor_folder(world, path, signed,
                                                                      refused_for):
    machine, push = world
    tip = push(path, STEER, signed=signed)
    commits, reasons = _verdict(machine, tip)
    assert commits == [tip]
    if refused_for is None:
        assert reasons == []
    else:
        assert any(refused_for in r for r in reasons), reasons


def test_both_verdicts_are_reachable_and_tick_launches_only_the_landable_one(world, monkeypatch):
    machine, push = world
    launched = []
    fake = lambda root, tip: launched.append(tip) or "launched"  # noqa: E731
    bad = push("company/x.py", STEER)
    line = ai.tick(machine, launch=fake)
    assert "REFUSED" in line and "outside" in line and launched == []
    assert ai.read_state(machine)["verdict"] == "refused"
    assert ai.tick(machine, launch=fake).endswith("already refused"), "a judged tip is re-judged"
    _git(machine.parent / "advisor", "reset", "-q", "--hard", "HEAD~1")
    good = push(GOOD, STEER)
    assert good != bad
    monkeypatch.setattr("background.launch_long_job.name_is_held", lambda unit: False)
    assert "launched" in ai.tick(machine, launch=fake)
    assert launched == [good] and ai.read_state(machine)["verdict"] == "landing"


def test_the_merge_keeps_the_advisors_signature_where_provenance_reads_it(world):
    """Why the landing is a merge: a content landing would make every relay read as unsigned."""
    machine, push = world
    (machine / "OTHER").write_text("machine work\n")
    _git(machine, "add", "OTHER")
    _git(machine, "commit", "-q", "-m", "machine moves main on")
    _git(machine, "push", "-q", "origin", "HEAD:main")
    tip = push(GOOD, STEER)
    commits, reasons = _verdict(machine, tip)
    assert commits == [tip] and reasons == []
    _git(machine, "merge", "-q", "--no-ff", "-m", "advisor: land the inbox", tip)
    _git(machine, "push", "-q", "origin", "HEAD:main")
    _git(machine, "fetch", "-q", "origin")
    assert ac.provenance(machine, Path(GOOD).name, STEER.encode()) is None
    assert ai.judge(machine, tip) == ([], []), "a landed tip is listed again"


class _Done:
    def __init__(self, rc, out=""):
        self.returncode, self.stdout, self.stderr = rc, out, ""


@pytest.mark.parametrize("rc, verdict, records_stretch", [(0, "landed", True),
                                                          (1, "refused", False)])
def test_the_landing_records_its_outcome_and_a_refusal_reaches_origin(world, monkeypatch, rc,
                                                                      verdict, records_stretch):
    machine, push = world
    tip = push(GOOD, STEER)
    _verdict(machine, tip)
    appended = []
    monkeypatch.setattr("tools.stretch_log.append", lambda s, b, **k: appended.append(s))
    calls = []

    def runner(argv, **kw):
        calls.append(argv)
        return _Done(rc if len(calls) == 1 else 0, "REFUSED: the test gate said no")
    assert ai.land(machine, tip, runner=runner) == rc
    state = ai.read_state(machine)
    assert state["verdict"] == verdict and state["tip"] == tip
    assert "--merge" in calls[0] and tip in calls[0]
    assert len(calls) == 2, "the outcome record was not landed for the advisor to read"
    assert ai.STATE_REL in calls[1]
    assert bool(appended) == records_stretch
    if rc:
        assert "the test gate said no" in state["reasons"][0]

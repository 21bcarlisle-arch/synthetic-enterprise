"""A landing a bounded executor turn starts runs in a unit of its own, so teardown cannot kill it.

Evidence: on 22 Nov `surgical_land` was SIGKILLed with the seat-executor cgroup at teardown four
times (pids 2309122, 3176409, 945604, 2268653), each logged DOOMED-AT-TEARDOWN a moment before the
kill. See `background/bounded_landing.py`.
"""
from __future__ import annotations

import io
import json
import subprocess
from pathlib import Path

import pytest

from background import bounded_landing as bl
from background import seat_executor
from tools import next_step_gate, surgical_land

TURN = {bl.TURN_ENV: "1", bl.DEADLINE_ENV: "10000", bl.WORK_ID_ENV: "some-claim"}


def _route(env, *, launch_ok=True, now=0.0, running=False):
    calls = {"launch": [], "follow": [], "salvage": []}

    def launch(argv, cwd, env_):
        calls["launch"].append(argv)
        if not launch_ok:
            raise RuntimeError("systemd-run refused")
        return "longjob-land-x", "/tmp/x.log"

    def follow(unit, log, left, *, out):
        calls["follow"].append((unit, left))
        return 0

    def salvage(cwd, *, now=None):
        calls["salvage"].append(cwd)
        return "refs/salvage/bounded-landing/x"

    out = io.StringIO()
    rc = bl.hand_off(["-m", "msg", "a.py"], cwd="/tmp", env=env, launch=launch, follow=follow,
                     salvage=salvage, now=now, out=out, running=lambda unit: running,
                     message_gate=lambda argv, cwd: (0, ""))
    return rc, calls, out.getvalue()


def test_every_branch_of_the_hand_off_can_be_taken():
    """One control over the partition: outside a turn nothing changes; inside one the landing is
    handed off, and DETACHED (no follow, the turn told to end) while its unit runs, followed only
    once it has exited; a failed hand-off lands in place with time to spare and is REFUSED,
    with its diff salvaged, inside the landing window; and inside the unit it never hands off twice.

    MUTATION (must fire): make `in_bounded_turn` return False (row 2 lands in place), drop the
    window comparison (row 3 or row 4 takes the other leg), or restore the unconditional follow
    (the detached row follows)."""
    outside = _route({})
    handed = _route(TURN)                                                # unit already exited
    detached = _route(TURN, running=True)
    early = _route(TURN, launch_ok=False, now=0.0)                       # 10000 s left
    late = _route(TURN, launch_ok=False, now=10000 - bl.LANDING_WINDOW_SECONDS + 1)
    in_unit = _route(dict(TURN, **{bl.IN_UNIT_ENV: "longjob-land-x"}))

    assert outside[0] is None and not outside[1]["launch"]
    assert handed[0] == 0 and handed[1]["follow"] == [("longjob-land-x", 10000.0)]
    assert "HANDED OFF" in handed[2]
    assert detached[0] == bl.DETACHED_RC and detached[1]["follow"] == []
    assert "LANDING DETACHED to longjob-land-x" in detached[2] and "END THE TURN" in detached[2]
    assert bl.default_signal("some-claim") in detached[2]
    assert (bl.in_flight_dir() / "longjob-land-x.inflight.json").exists()
    assert early[0] is None and not early[1]["salvage"] and "landing in place" in early[2]
    assert late[0] == 3 and late[1]["salvage"] == ["/tmp"]
    assert "REFUSED" in late[2] and "systemd-run refused" in late[2]
    assert "refs/salvage/bounded-landing/x" in late[2]
    assert in_unit[0] is None and not in_unit[1]["launch"]


def test_surgical_land_hands_off_before_it_gates_anything(monkeypatch):
    """The wire itself: `surgical_land.main`, inside a turn, returns the hand-off's status and never
    reaches its own landing.

    MUTATION (must fire): delete the `bounded_landing.hand_off` call in `surgical_land.main`."""
    seen = []

    def fake_hand_off(argv, **kw):
        seen.append(argv)
        return 0

    monkeypatch.setattr(bl, "hand_off", fake_hand_off)
    monkeypatch.setattr(surgical_land, "land",
                        lambda *a, **k: pytest.fail("landed in the turn's own cgroup"))
    assert surgical_land.main(["-m", "a message", "some/path.py"]) == 0
    assert seen == [["-m", "a message", "some/path.py"]]


def test_the_turn_environment_names_the_turn_its_deadline_and_its_claim():
    """MUTATION (must fire): drop any of the three keys from `turn_env`."""
    env = seat_executor.turn_env("the-claim", 1000.0, base={})
    assert env[bl.TURN_ENV] == "1"
    assert float(env[bl.DEADLINE_ENV]) == 1000.0 + seat_executor.SESSION_TIMEOUT_SECONDS
    assert env[bl.WORK_ID_ENV] == "the-claim"
    assert bl.in_bounded_turn(env) and bl.seconds_left(env, now=1000.0) > bl.LANDING_WINDOW_SECONDS


def test_teardown_waits_for_a_landing_in_its_cgroup_and_never_for_scratch():
    """Never warn DOOMED and then return into the kill over a landing. Both legs: a landing is
    waited for until it leaves; a stray probe is not waited for at all; the unit's bound ends the
    wait and says so.

    MUTATION (must fire): drop the `surgical_land` match (row 1 returns at once), or drop the
    bound (row 3 never ends)."""
    landing = {"pid": 7, "cmdline": "python3 -m tools.surgical_land -m x a.py"}
    probe = {"pid": 8, "cmdline": "python3 /tmp/probe.py"}
    clock = [0.0]

    def sleep(s):
        clock[0] += s

    samples = iter([[landing, probe], [landing, probe], [probe]])
    left = seat_executor.wait_for_landings_in_cgroup(
        0.0, doomed=lambda: next(samples), sleep=sleep, clock=lambda: clock[0])
    assert left == [] and clock[0] == 30.0

    clock[0] = 0.0
    assert seat_executor.wait_for_landings_in_cgroup(
        0.0, doomed=lambda: [probe], sleep=sleep, clock=lambda: clock[0]) == []
    assert clock[0] == 0.0

    lines = []
    stuck = seat_executor.wait_for_landings_in_cgroup(
        0.0, doomed=lambda: [landing], sleep=sleep, clock=lambda: clock[0], log=lines.append)
    assert stuck == [landing] and "EXHAUSTED" in lines[-1]
    assert clock[0] <= seat_executor.UNIT_TIMEOUT_SECONDS


def test_a_refused_landing_leaves_its_diff_on_a_salvage_ref(tmp_path):
    """The refusal's promise is that the work outlives it. A real repo: a tracked edit and an
    untracked file come back from the ref, and the worktree's own index is untouched."""
    tmp_path = tmp_path / "repo"
    tmp_path.mkdir()

    def git(*a):
        return subprocess.run(["git", *a], cwd=tmp_path, check=True, capture_output=True)

    git("init", "-q")
    git("config", "user.email", "t@t")
    git("config", "user.name", "t")
    (tmp_path / "a.txt").write_text("one\n")
    git("add", "a.txt")
    git("commit", "-qm", "base")
    (tmp_path / "a.txt").write_text("two\n")
    (tmp_path / "new.txt").write_text("fresh\n")

    ref = bl.save_salvage_ref(str(tmp_path), now=0.0)
    assert ref and ref.startswith(bl.SALVAGE_REF_PREFIX)
    patch = git("cat-file", "-p", ref).stdout.decode()
    assert "+two" in patch and "+fresh" in patch
    assert git("status", "--porcelain").stdout.decode().splitlines() == [" M a.txt", "?? new.txt"]


def test_a_stand_down_names_why_each_focus_item_was_not_drawn(tmp_path):
    """Defect (22 Nov, 13:25Z-15:26Z): "no unclaimed focus item" every tick, and the words were the
    same whether the record was unreadable or an item was claimed. Both legs: a record the reader
    refuses says NO DIRECTION with the reason; a claimed item names its store and holder's note.

    MUTATION (must fire): drop the `direction is None` leg (row 1 names nothing), or the claim
    lookup (row 2 reads as an unrecorded skip)."""
    import json
    import time
    from datetime import datetime, timezone

    import yaml

    from background import delivery_lane

    record = {"version": 1, "oriented_at": datetime.now(timezone.utc).isoformat(),
              "thesis_read": "reading", "not_now": [{"what": "x", "why": "y"}], "wrong": [],
              "for_the_director": [],
              "focus": [{"id": "not-an-atom-one", "why": "because", "side": "supplier"},
                        {"id": "not-an-atom-two", "why": "because", "side": "supplier"}]}
    store = tmp_path / ".claims.json"
    now = time.time()
    store.write_text(json.dumps({"not-an-atom-two": {"claimed_at": now - 600,
                                                     "note": "the gas lane",
                                                     "paths": []}}))
    for lst in (delivery_lane.LAST_FINISHED_SKIPS, delivery_lane.LAST_STRETCH_SKIPS,
                delivery_lane.LAST_AREA_STOP_SKIPS, delivery_lane.LAST_EMPTY_TURN_SKIPS,
                delivery_lane.LAST_HELD_SKIPS):
        lst.clear()

    bad = tmp_path / "bad.yaml"
    bad.write_text(yaml.safe_dump(dict(record, focus=[
        {"id": "x", "why": "see the item above", "side": "supplier"}])))
    note = delivery_lane.why_no_focus_item(direction_path=bad, stores=[(store, 6000.0)])
    assert "NO DIRECTION" in note and "TWO homes" in note

    good = tmp_path / "good.yaml"
    good.write_text(yaml.safe_dump(record))
    note = delivery_lane.why_no_focus_item(now=now, direction_path=good,
                                           stores=[(store, 6000.0)])
    assert "not-an-atom-two: CLAIMED in .claims.json 10 min ago by 'the gas lane'" in note
    assert "not-an-atom-one: skipped by" in note


def _git_repo(path):
    subprocess.run(["git", "init", "-q", str(path)], check=True)
    (path / "f").write_text("x")
    for args in (["add", "f"], ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "c"]):
        subprocess.run(["git", *args], cwd=path, check=True)
    return subprocess.run(["git", "rev-parse", "HEAD"], cwd=path, check=True, capture_output=True,
                          text=True).stdout.strip()


@pytest.mark.parametrize("promoted", [0, 2])
def test_a_landing_unit_writes_its_own_landed_signal(tmp_path, monkeypatch, promoted):
    """A landing that finishes in its unit after its turn has ended still releases what is held on
    it: the turn's `SE_LANDED_SIGNAL` reaches the unit, and once the promotion returns 0 the unit
    writes the landed sha there. A promotion that did not reach origin writes nothing.

    Evidence: MSC increment A landed in its unit after its turn ended and nothing wrote the file B
    was held on (docs/staging/SEAT_FINDING_A_LANDING_FINISHED_BY_ITS_OWN_UNIT_HANDS_NOTHING_ON_
    2026-11-25.md).

    MUTATION (must fire): drop the `write_landed_signal` call from `_run_in_unit` (the file is
    absent at rc 0), drop its `rc == 0` guard (the file exists at rc 2), or drop the forward in
    `unit_environment` (the unit is never given the path)."""
    repo = tmp_path / "wt"
    repo.mkdir()
    sha = _git_repo(repo)
    signal = tmp_path / "held" / "landed"

    unit_env = bl.unit_environment(dict(TURN, **{bl.LANDED_SIGNAL_ENV: str(signal)}), str(repo),
                                   "longjob-land-x")
    assert unit_env[bl.LANDED_SIGNAL_ENV] == str(signal)
    # A turn that set none still gets one, because a detached landing outlives its turn.
    assert (bl.unit_environment(TURN, str(repo), "longjob-land-x")[bl.LANDED_SIGNAL_ENV]
            == bl.default_signal("some-claim") == "/var/tmp/se-landed-some-claim.sha")
    assert bl.LANDED_SIGNAL_ENV not in bl.unit_environment({bl.TURN_ENV: "1"}, str(repo), "u")

    monkeypatch.chdir(repo)
    monkeypatch.setenv(bl.WORK_ID_ENV, "some-claim")
    monkeypatch.setenv(bl.LANDED_SIGNAL_ENV, unit_env[bl.LANDED_SIGNAL_ENV])
    monkeypatch.setattr(surgical_land, "main", lambda argv: 0)
    monkeypatch.setattr(bl, "promote_until_landed", lambda worktree, work_id: promoted)

    assert bl._run_in_unit(["-m", "msg", "f"]) == promoted
    if promoted == 0:
        assert signal.read_text().strip() == sha
    else:
        assert not signal.exists()


def test_a_second_landing_may_not_write_a_signal_a_running_unit_already_holds():
    """On 3 Dec two landings from one turn both wrote
    /var/tmp/se-landed-ep1-held-out-replication-can-be-admitted-by-the-box.sha (units -1796284213
    and -1796284281): one signal, two writers, so whichever landed released what was held on the
    other. Over the partition: a held signal is REFUSED before launch; the same claim with its own
    signal, and a holder whose unit has exited, both still hand off.

    MUTATION (must fire): drop the `running(...)` test in `signal_holder` (the exited row refuses),
    or the `if holder:` refusal (the held row launches)."""
    first = _route(TURN, running=True)                                   # writes the record
    assert first[0] == bl.DETACHED_RC
    held = _route(TURN, running=True)
    exited = _route(TURN, running=False)       # BEFORE `own`: the fake unit name is reused, so
    own = _route(dict(TURN, **{bl.LANDED_SIGNAL_ENV: "/var/tmp/se-landed-front-page.sha"}),
                 running=True)                 # its record overwrites the first one's
    assert held[0] == 4 and not held[1]["launch"] and "REFUSED" in held[2]
    assert bl.default_signal("some-claim") in held[2] and "longjob-land-x" in held[2]
    assert own[0] == bl.DETACHED_RC and own[1]["launch"]
    assert exited[0] == 0 and exited[1]["launch"]


ROOT = Path(__file__).resolve().parents[2]
#: The seven landings that died at the `NEXT:` gate inside their detached units on 3 Dec, after
#: their turns had ended: the messages verbatim from
#: /var/tmp/longjob-land-se-seat-executor-<n>.argv.json, keyed by <n>.
DEAD_AT_THE_NEXT_GATE = json.loads(
    (ROOT / "tests/background/fixtures/"
            "messages_the_next_gate_refused_in_a_detached_unit_2026-12-03.json").read_text())


def _still_advancing(message: str) -> str:
    """The real message, still asking the property: an atom it names may since have closed, and a
    case about a closed atom asks nothing. Then one open atom is named beside the real text."""
    open_ids = next_step_gate.open_atom_ids()
    if next_step_gate.atoms_named_in(message, open_ids):
        return message
    return message + "\n\nAlso advances {}.".format(sorted(open_ids)[0])


def _arm(message: str):
    armed = []
    out = io.StringIO()
    rc = bl.hand_off(["-m", message, "background/bounded_landing.py"], cwd=str(ROOT), env=TURN,
                     launch=lambda argv, cwd, env: armed.append(argv) or ("longjob-land-x", "/x"),
                     follow=lambda *a, **k: 0, out=out, running=lambda unit: False)
    return rc, armed, out.getvalue()


@pytest.mark.parametrize("unit", sorted(DEAD_AT_THE_NEXT_GATE))
def test_a_message_that_advances_an_open_atom_with_no_next_line_is_never_armed(unit):
    """The seven real deaths: each is refused in the turn, with the gate's own words printed, and
    no unit is armed. The same message with a `NEXT:` line IS armed, so the refusal is the gate's
    verdict and not a dry run that refuses everything.

    MUTATION (must fire): delete the `dry_run_message_gate` call in `hand_off` (every case arms),
    or have it return `(None, ...)` always (every case arms with a NOT RUN line)."""
    message = _still_advancing(DEAD_AT_THE_NEXT_GATE[unit])
    rc, armed, said = _arm(message)
    passed = _arm(message + "\n\nNEXT: none -- a control's own case, nothing follows")

    assert passed[0] == 0 and passed[1], passed[2]
    assert rc == bl.MESSAGE_RED_RC and armed == [], said
    assert "REFUSED BEFORE ARMING" in said and "[next-step-gate] COMMIT REFUSED" in said


def test_a_dry_run_that_cannot_run_still_arms_and_says_so():
    """Not run is neither green nor a refusal: the unit runs the real chain, so the landing is armed
    and the turn is told the early warning is missing.

    MUTATION (must fire): treat `None` as a refusal (nothing arms), or drop the NOT RUN line."""
    out = io.StringIO()
    armed = []
    rc = bl.hand_off(["-m", "m", "a.py"], cwd="/tmp", env=TURN, out=out,
                     launch=lambda argv, cwd, env: armed.append(argv) or ("u", "/x"),
                     follow=lambda *a, **k: 0, running=lambda unit: False,
                     message_gate=lambda argv, cwd: (None, "no repo here"))
    assert rc == 0 and armed
    assert "MESSAGE DRY RUN NOT RUN (no repo here)" in out.getvalue()


def _arm_content(tmp_path, repo_path: str, text: str):
    src = tmp_path / Path(repo_path).name
    src.write_text(text, encoding="utf-8")
    armed = []
    out = io.StringIO()
    rc = bl.hand_off(["-m", "m", "--content", f"{repo_path}={src}", repo_path], cwd=str(ROOT),
                     env=TURN, out=out, running=lambda unit: False, follow=lambda *a, **k: 0,
                     launch=lambda argv, cwd, env: armed.append(argv) or ("longjob-land-x", "/x"),
                     message_gate=lambda argv, cwd: (0, ""))
    return rc, armed, out.getvalue()


def test_a_change_set_a_cheap_gate_reds_is_never_armed_and_a_clean_one_is(tmp_path):
    """Six executor landings died on cheap gates on 7-8 Dec, each after holding the landing-gate
    lock: three on a work item with no chain to the map (1796682095, 1796684055, 1796689987), one
    on a staging document with no severity header (1796691979), one at the level gate (1796684414)
    and one on the ruff ratchet (1796695377). Over the partition, against the tree each landing
    would create: a file gaining a ruff violation and an unheadered staging document are refused
    before arming, naming the gate; the same file with a harmless comment IS armed.

    MUTATION (must fire): delete the `dry_run_cheap_gates` call in `hand_off` (both reds arm), have
    `cheap_gates_in_index` return 0 always (both reds arm), or 1 always (the clean set refuses)."""
    head = subprocess.run(["git", "show", "HEAD:background/bounded_landing.py"], cwd=str(ROOT),
                          capture_output=True, text=True, check=True).stdout
    clean = _arm_content(tmp_path, "background/bounded_landing.py", head + "# a harmless note\n")
    ruff = _arm_content(tmp_path, "background/bounded_landing.py",
                        head + "import os as _never_used\n")
    doc = _arm_content(tmp_path, "docs/staging/CHEAP_GATE_PROBE_2026-12-08.md",
                       "# A probe\n\nNo header.\n")

    assert clean[0] == 0 and clean[1], clean[2]
    assert ruff[0] == bl.CHEAP_GATE_RED_RC and ruff[1] == [], ruff[2]
    assert "test_no_changed_file_gains_a_ruff_violation" in ruff[2] and "F401 0->1" in ruff[2]
    assert doc[0] == bl.CHEAP_GATE_RED_RC and doc[1] == [], doc[2]
    assert "_staging_severity_check" in doc[2] and "_staging_chain_check" in doc[2]


def test_a_cheap_gate_dry_run_that_cannot_run_still_arms_and_says_so():
    """MUTATION (must fire): treat `None` as a refusal (nothing arms), or drop the NOT RUN line."""
    out = io.StringIO()
    armed = []
    rc = bl.hand_off(["-m", "m", "a.py"], cwd="/tmp", env=TURN, out=out,
                     launch=lambda argv, cwd, env: armed.append(argv) or ("u", "/x"),
                     follow=lambda *a, **k: 0, running=lambda unit: False,
                     message_gate=lambda argv, cwd: (0, ""),
                     cheap_gates=lambda argv, cwd: (None, "no repo here"))
    assert rc == 0 and armed
    assert "CHEAP-GATE DRY RUN NOT RUN (no repo here)" in out.getvalue()

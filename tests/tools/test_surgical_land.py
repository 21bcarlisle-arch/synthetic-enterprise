"""R15 contract for the surgical-landing tool (atom OPS4).

WHY THESE TESTS AND NOT OTHERS. The tool's whole claim is that it makes "bypass" unnecessary,
so the only interesting question is whether it can FAIL. A landing tool that quietly commits
when its gate is missing, or when the gate is red, is strictly worse than the bypass it
replaces -- it launders an ungated commit as a gated one. So every check here fires on the
tool's OWN named defect (R15 doctrine: TAUTOLOGY / FAIL-OPEN / FAIL-SILENT), and the
happy-path test exists mainly to prove the failing tests are not vacuously passing.

The fixture is a real throwaway git repo with its own `tools/git-hooks/pre-commit`, because
every property under test is a property of git's actual behaviour (index isolation, tree
construction, ref compare-and-swap) and a mocked git would prove nothing about any of them.

THE DEFECT THIS TOOL EXISTS TO CATCH is reproduced literally in
`test_a_partial_landing_is_gated_on_the_commit_not_the_working_tree`: a two-part change whose
committed half is red and whose working tree is green. That is the 2026-08-09 wedge in
miniature, and it is the one test that would still pass if the tool merely shelled out to
`git commit -- <paths>`, so it is written to distinguish the two.
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path

import pytest

from tools import surgical_land as sl

# A hook that reads a marker file IN THE TREE IT IS RUN AGAINST. That indirection is the whole
# point: it lets a test make the working tree green and the resulting tree red at the same time,
# which no gate reading only the working tree can distinguish.
HOOK = textwrap.dedent(
    """\
    #!/bin/sh
    if [ -n "$SL_TEST_WITNESS" ]; then
        echo "pre-commit" >> "$SL_TEST_WITNESS.calls"
    fi
    if [ -f gate_verdict ] && [ "$(cat gate_verdict)" = "red" ]; then
        echo "1 failed, 0 passed"
        exit 1
    fi
    echo "3 passed in 0.01s"
    exit 0
    """
)

# THE SECOND CHAIN, and the fixture needs it because the tool is FAIL-CLOSED on it: from
# 2026-09-25 a landing runs `tools/git-hooks/commit-msg` as well, so a fixture repo without one
# is a repo where nothing can land (which is what `test_a_missing_MESSAGE_chain_refuses...`
# turns into a control rather than leaving as a fixture accident).
#
# It witnesses OUTSIDE the extract, through `$SL_TEST_WITNESS`, and that indirection is
# load-bearing: the extract is `rmtree`'d in a `finally` before `land()` returns, so a witness
# written into the tree is a witness the test can never read. (The first draft did exactly that
# and read as "the chain never ran".) `_gitless_env` strips only `GIT_*`, so the variable
# survives into the hook.
MSG_HOOK = textwrap.dedent(
    """\
    #!/bin/sh
    if [ -n "$SL_TEST_WITNESS" ]; then
        cp "$1" "$SL_TEST_WITNESS.message"
        echo "commit-msg" >> "$SL_TEST_WITNESS.calls"
        if [ -f .git/MERGE_HEAD ]; then
            cp .git/MERGE_HEAD "$SL_TEST_WITNESS.merge_head"
        fi
    fi
    printf '\\n[fixture message chain] a trailer the real chain would stamp\\n' >> "$1"
    if [ -n "$SL_TEST_WITNESS" ]; then
        cp "$1" "$SL_TEST_WITNESS.message_after"
    fi
    if grep -q REFUSE_THIS_MESSAGE "$1"; then
        echo "the fixture message chain REFUSES: REFUSE_THIS_MESSAGE"
        exit 1
    fi
    exit 0
    """
)


def _run(repo: Path, *args: str, stdin: str | None = None) -> subprocess.CompletedProcess:
    r = subprocess.run(args, cwd=str(repo), capture_output=True, text=True, input=stdin)
    assert r.returncode == 0, "{} failed: {}".format(args, r.stderr)
    return r


@pytest.fixture()
def repo(tmp_path: Path) -> Path:
    r = tmp_path / "repo"
    (r / "tools" / "git-hooks").mkdir(parents=True)
    _run(r.parent, "git", "init", "-q", "-b", "main", str(r))
    _run(r, "git", "config", "user.email", "t@example.com")
    _run(r, "git", "config", "user.name", "T")
    (r / "tools" / "git-hooks" / "pre-commit").write_text(HOOK)
    (r / "tools" / "git-hooks" / "commit-msg").write_text(MSG_HOOK)
    (r / "gate_verdict").write_text("green")
    (r / "code.py").write_text("VALUE = 1\n")
    (r / "other_lane.txt").write_text("another lane's work\n")
    _run(r, "git", "add", "-A")
    _run(r, "git", "commit", "-q", "-m", "base")
    return r


def _head(repo: Path) -> str:
    return _run(repo, "git", "rev-parse", "HEAD").stdout.strip()


def _index_blob(repo: Path, path: str) -> str:
    """The sha the REAL index holds for `path` -- the byte-level thing a landing must not move
    for anyone else's file."""
    out = _run(repo, "git", "ls-files", "-s", "--", path).stdout.strip()
    return out.split()[1] if out else ""


# --------------------------------------------------------------------------------------------
# It works at all (so the refusal tests below are not vacuous).
# --------------------------------------------------------------------------------------------

def test_a_green_landing_commits_exactly_the_named_paths(repo: Path):
    (repo / "code.py").write_text("VALUE = 2\n")
    (repo / "unrelated.py").write_text("NOT PART OF THIS LANDING\n")
    before = _head(repo)

    sha = sl.land(repo, ["code.py"], "land the code change")

    assert sha != before
    changed = _run(repo, "git", "diff", "--name-only", before, sha).stdout.split()
    assert changed == ["code.py"], "the landing swept in something it was not asked to commit"
    assert "NOT PART" not in _run(repo, "git", "show", sha + ":code.py").stdout
    assert (repo / "unrelated.py").read_text() == "NOT PART OF THIS LANDING\n", \
        "the working tree was mutated"


def test_the_landed_paths_are_clean_afterwards_so_the_next_commit_does_not_revert_them(
        repo: Path):
    """Leaving the index at the PARENT for a landed path is not neutrality -- it stages a
    revert, and the next commit undoes the landing. Same post-state as `git commit -- <paths>`."""
    (repo / "code.py").write_text("VALUE = 2\n")
    sl.land(repo, ["code.py"], "land it")

    status = _run(repo, "git", "status", "--porcelain", "--", "code.py").stdout
    assert status.strip() == "", "code.py is not clean after landing: {!r}".format(status)


# --------------------------------------------------------------------------------------------
# THE DEFECT THE TOOL EXISTS FOR: gate the commit, not the tree.
# --------------------------------------------------------------------------------------------

def test_a_partial_landing_is_gated_on_the_commit_not_the_working_tree(repo: Path):
    """The 2026-08-09 wedge in miniature. `code.py` and `gate_verdict` are two halves of one
    change; landing only the half that makes the gate red must REFUSE, even though the working
    tree -- which contains both halves -- is green."""
    # HEAD carries the red marker; the fix for it sits UNSTAGED in the working tree.
    (repo / "gate_verdict").write_text("red")
    _run(repo, "git", "add", "gate_verdict")
    _run(repo, "git", "commit", "-q", "--no-verify", "-m", "HEAD is red")
    before = _head(repo)
    (repo / "gate_verdict").write_text("green")   # the unstaged half that makes the TREE green
    (repo / "code.py").write_text("VALUE = 2\n")  # the half about to be landed alone

    # The premise, asserted rather than assumed: a tree-scoped gate would admit this commit.
    assert subprocess.run(["sh", "tools/git-hooks/pre-commit"], cwd=str(repo),
                          capture_output=True).returncode == 0, \
        "premise broken -- the working tree must be GREEN for this test to mean anything"

    with pytest.raises(sl.LandingRefused, match="GATE RED"):
        sl.land(repo, ["code.py"], "land only the half that leaves HEAD red")
    assert _head(repo) == before, "a red resulting tree still produced a commit"


def test_it_refuses_and_commits_nothing_when_the_gate_is_red(repo: Path):
    (repo / "gate_verdict").write_text("red")
    (repo / "code.py").write_text("VALUE = 2\n")
    before = _head(repo)

    with pytest.raises(sl.LandingRefused, match="GATE RED"):
        sl.land(repo, ["code.py", "gate_verdict"], "should not land")

    assert _head(repo) == before


# --------------------------------------------------------------------------------------------
# FAIL-CLOSED: an unavailable check is a FAILED check.
# --------------------------------------------------------------------------------------------

def test_a_missing_gate_refuses_rather_than_landing_ungated(repo: Path):
    """The FAIL-SILENT direction. If this returned 0 the tool would launder ungated commits as
    gated ones -- strictly worse than the bypass it replaces."""
    (repo / "code.py").write_text("VALUE = 2\n")
    before = _head(repo)

    with pytest.raises(sl.LandingRefused, match="UNAVAILABLE"):
        sl.land(repo, ["code.py"], "no hook", hook_rel="tools/git-hooks/does-not-exist")

    assert _head(repo) == before


def test_deleting_the_hook_IN_THE_LANDING_is_caught_because_the_gate_runs_on_the_result(
        repo: Path):
    """A landing that removes the gate is judged by the tree it creates, where the gate is
    already gone -- so it refuses. A tool gating the WORKING TREE (which still has the hook)
    would happily commit away its own check."""
    (repo / "tools" / "git-hooks" / "pre-commit").unlink()
    before = _head(repo)

    with pytest.raises(sl.LandingRefused, match="UNAVAILABLE"):
        sl.land(repo, ["tools/git-hooks/pre-commit"], "remove the gate")

    assert _head(repo) == before


def test_it_refuses_a_no_op_rather_than_writing_an_empty_commit(repo: Path):
    with pytest.raises(sl.LandingRefused, match="nothing to land"):
        sl.land(repo, ["code.py"], "no change")


def test_it_refuses_an_empty_pathspec(repo: Path):
    with pytest.raises(sl.LandingRefused, match="names its paths explicitly"):
        sl.land(repo, [], "nothing named")


def _racing_gate(repo: Path, lose_until: int, calls: list[int]):
    """A gate that lands a colleague's commit from inside the gate call -- exactly when a real
    concurrent writer's commit arrives -- for the first `lose_until` attempts, then runs clean.

    Each colleague commit writes a DISTINCT file, so attempt N+1's race is a genuinely new HEAD
    move rather than an empty commit that git would refuse."""
    real_run_gate = sl.run_gate

    def gate(checkout, hook_rel=sl.HOOK_REL, gated_tree=None, merge_parent=None,
             prior_green=None, label=''):
        calls.append(len(calls) + 1)
        rc, out, err = real_run_gate(checkout, hook_rel, gated_tree, merge_parent, prior_green)
        if len(calls) <= lose_until:
            name = "colleague_{}.txt".format(len(calls))
            (repo / name).write_text("landed mid-gate\n")
            _run(repo, "git", "add", name)
            _run(repo, "git", "commit", "-q", "--no-verify", "-m", "colleague {}".format(
                len(calls)))
        return rc, out, err

    return gate


def test_head_moving_under_the_gate_refuses_instead_of_landing_a_stale_verdict(
        repo: Path, monkeypatch: pytest.MonkeyPatch):
    """The shared-tree race: a concurrent writer moves HEAD while the gate runs, so the gated
    tree is no longer the tree this commit would create. Simulated by moving HEAD from inside
    the gate call, which is exactly when a real colleague's commit would land.

    Pinned at `attempts=1` deliberately: this is the property of the compare-and-swap ITSELF,
    and it must stay assertable independently of how many times the retry loop above it spends."""
    (repo / "code.py").write_text("VALUE = 2\n")
    calls: list[int] = []
    monkeypatch.setattr(sl, "run_gate", _racing_gate(repo, lose_until=99, calls=calls))
    with pytest.raises(sl.LandingRefused, match="HEAD moved"):
        sl.land(repo, ["code.py"], "stale base", attempts=1)
    assert _run(repo, "git", "log", "-1", "--format=%s").stdout.strip() == "colleague 1", \
        "the stale-base landing overwrote the colleague's commit"
    assert calls == [1], "attempts=1 must run the gate exactly once"


# --------------------------------------------------------------------------------------------
# THE REFUSAL NEEDED A MOVE THAT TERMINATES
# (WORKER_FINDING_THE_LANDING_GATE_CANNOT_WIN_THE_RACE_AGAINST_HEAD_2026-08-13: three
# consecutive refusals, none for a red test, gate ~9m24s against a 3.5-10min HEAD cadence.)
#
# The retry is only defensible because of what it does NOT retry, so both halves are pinned:
# a lost race is recomputed, a red gate is final, and exhaustion commits nothing.
# --------------------------------------------------------------------------------------------

def test_a_lost_race_is_re_gated_against_the_new_base_and_lands(
        repo: Path, monkeypatch: pytest.MonkeyPatch):
    """The finding's own shape: HEAD moves under the first two gates, the third wins.

    The assertions that make this a repair rather than a loop: the gate ran ONCE PER ATTEMPT (no
    verdict was carried across a HEAD move), and the landed commit's parent is the COLLEAGUE'S
    commit -- so the mover's work is preserved by the retry, not reverted by it."""
    (repo / "code.py").write_text("VALUE = 2\n")
    calls: list[int] = []
    monkeypatch.setattr(sl, "run_gate", _racing_gate(repo, lose_until=2, calls=calls))

    sha = sl.land(repo, ["code.py"], "lands on the third", attempts=3)

    assert len(calls) == 3, "the gate must re-run per attempt, not be reused across a HEAD move"
    parent = _run(repo, "git", "rev-parse", sha + "^").stdout.strip()
    assert _run(repo, "git", "log", "-1", "--format=%s", parent).stdout.strip() == "colleague 2", \
        "the retry did not rebase onto the mover's commit"
    for n in (1, 2):
        assert (repo / "colleague_{}.txt".format(n)).exists(), "the retry reverted the mover"
        assert _run(repo, "git", "cat-file", "-e",
                    "{}:colleague_{}.txt".format(sha, n)).returncode == 0, \
            "the colleague's file is missing from the landed tree"
    assert _run(repo, "git", "show", sha + ":code.py").stdout == "VALUE = 2\n"


def test_a_RED_gate_is_never_retried_however_many_attempts_are_allowed(
        repo: Path, monkeypatch: pytest.MonkeyPatch):
    """THE SAFETY HALF, and the reason `BaseMoved` is a subclass rather than a message match.

    Retrying a red tree until a flaky test flips green is the laundering this whole tool exists
    to prevent, so a red gate must be terminal on attempt ONE even with attempts=5."""
    (repo / "gate_verdict").write_text("red")
    (repo / "code.py").write_text("VALUE = 2\n")
    before = _head(repo)
    real_run_gate = sl.run_gate
    calls: list[int] = []

    def counting_gate(checkout, hook_rel=sl.HOOK_REL, gated_tree=None, merge_parent=None,
             prior_green=None, label=''):
        calls.append(len(calls) + 1)
        return real_run_gate(checkout, hook_rel, gated_tree, merge_parent, prior_green)

    monkeypatch.setattr(sl, "run_gate", counting_gate)
    with pytest.raises(sl.LandingRefused, match="GATE RED"):
        # BOTH paths, so the RESULTING tree carries the red marker -- landing `code.py` alone
        # would leave HEAD's green `gate_verdict` in the tree under judgement and pass.
        sl.land(repo, ["code.py", "gate_verdict"], "red tree", attempts=5)
    assert calls == [1], "a red gate was retried: {} gate runs".format(len(calls))
    assert _head(repo) == before


def test_exhausting_the_attempts_refuses_and_commits_nothing(
        repo: Path, monkeypatch: pytest.MonkeyPatch):
    """The bound must be a REFUSAL, never a bypass -- and the message must name every lost base,
    because reconstructing the cadence from `git log` by hand is what the finding had to do."""
    (repo / "code.py").write_text("VALUE = 2\n")
    calls: list[int] = []
    monkeypatch.setattr(sl, "run_gate", _racing_gate(repo, lose_until=99, calls=calls))
    seen: list[tuple[int, str]] = []

    with pytest.raises(sl.LandingRefused, match="on all 3 attempt") as caught:
        sl.land(repo, ["code.py"], "never wins", attempts=3,
                on_lost=lambda n, exc: seen.append((n, exc.observed)))

    assert calls == [1, 2, 3]
    assert [n for n, _ in seen] == [1, 2, 3], "the lost attempts were not reported as they lost"
    assert str(caught.value).count("attempt ") >= 3, str(caught.value)
    assert _run(repo, "git", "log", "-1", "--format=%s").stdout.strip() == "colleague 3", \
        "an exhausted landing committed anyway"
    assert "code.py" not in _run(repo, "git", "show", "--name-only", "--format=",
                                 "HEAD").stdout


def test_zero_attempts_refuses_rather_than_landing_ungated(repo: Path):
    """The fail-open corner of the new knob: `--attempts 0` must not become a landing that skipped
    the gate. An unrun gate is a FAILED gate (R15)."""
    (repo / "code.py").write_text("VALUE = 2\n")
    before = _head(repo)
    with pytest.raises(sl.LandingRefused, match="no gate at all"):
        sl.land(repo, ["code.py"], "ungated", attempts=0)
    assert _head(repo) == before


# --------------------------------------------------------------------------------------------
# It must not touch anyone else's staged work -- the property that makes it the legal move.
# --------------------------------------------------------------------------------------------

def test_another_lanes_staged_work_is_byte_identical_after_a_landing(repo: Path):
    """The originating incident: `git merge` refused because 35 paths of other lanes' staged
    work sat in the shared index, and sweeping them in was the alternative sin."""
    (repo / "other_lane.txt").write_text("another lane's UNCOMMITTED, STAGED work\n")
    _run(repo, "git", "add", "other_lane.txt")
    staged_before = _index_blob(repo, "other_lane.txt")
    (repo / "code.py").write_text("VALUE = 2\n")
    before = _head(repo)

    sha = sl.land(repo, ["code.py"], "land mine only")

    assert _index_blob(repo, "other_lane.txt") == staged_before, \
        "the other lane's staged entry moved"
    assert "other_lane.txt" not in _run(
        repo, "git", "diff", "--name-only", before, sha).stdout, \
        "the other lane's work was swept into the commit"
    assert (repo / "other_lane.txt").read_text().endswith("STAGED work\n")


def test_a_refused_landing_leaves_the_index_untouched_too(repo: Path):
    (repo / "other_lane.txt").write_text("staged elsewhere\n")
    _run(repo, "git", "add", "other_lane.txt")
    staged_before = _index_blob(repo, "other_lane.txt")
    (repo / "gate_verdict").write_text("red")
    (repo / "code.py").write_text("VALUE = 2\n")

    with pytest.raises(sl.LandingRefused):
        sl.land(repo, ["code.py", "gate_verdict"], "refused")

    assert _index_blob(repo, "other_lane.txt") == staged_before


def test_a_deletion_lands_as_a_deletion(repo: Path):
    """A tool that could only ADD would leave the deleting half of a two-part change silently
    uncommitted -- the shape of the wedge, in the other direction."""
    (repo / "other_lane.txt").unlink()
    before = _head(repo)

    sha = sl.land(repo, ["other_lane.txt"], "delete it")

    assert _run(repo, "git", "diff", "--name-status", before, sha).stdout.split()[0] == "D"
    assert _run(repo, "git", "status", "--porcelain", "--", "other_lane.txt").stdout.strip() == ""


# --------------------------------------------------------------------------------------------
# THE CONTENT SOURCE -- the R3 redesign of 2026-08-19
# (WORKER_FINDING_THREE_CONSECUTIVE_PASSES_RECORDED_A_LANDING_THAT_IS_IN_NO_COMMIT).
#
# The defect being designed out: landing a file that carries TWO LANES used to require swapping
# the SHARED worktree copy to HEAD-plus-my-hunks and restoring it under a `trap`. That gives the
# procedure two exits that are byte-identical on disk -- committed-then-restored, and
# died-then-restored -- so a landing that never happened leaves a tree indistinguishable from one
# that did. Three consecutive passes read that tree, believed their predecessor's record, and
# recorded a landing that is in no commit.
#
# What must therefore be assertable here: the bytes come from the CALLER, the working tree is
# neither read nor written for those paths, and the retry does not re-read anything that a
# concurrent lane can move under it. Each test below is written to fire on one of those.
# --------------------------------------------------------------------------------------------

# Lane A's hunk (the one being landed) and lane B's (the one that must survive, uncommitted, in
# the shared worktree). Distinct strings so no assertion below can pass on the wrong one.
LANE_A = b"VALUE = 2  # lane A, the hunk being landed\n"
LANE_B = "VALUE = 3  # lane B, uncommitted and not mine\n"


def test_a_content_sourced_landing_commits_the_callers_bytes_and_leaves_the_worktree_alone(
        repo: Path):
    """THE POINT OF THE WHOLE FEATURE, and the mutation that kills it: source the content from
    the working tree instead of the mapping and the commit carries LANE_B, so the first assert
    fires; keep the swap-and-restore and the third assert is the one that fires."""
    (repo / "code.py").write_text(LANE_B)   # the other lane's uncommitted work, on disk
    before = _head(repo)

    sha = sl.land(repo, ["code.py"], "land lane A only", content={"code.py": LANE_A})

    assert _run(repo, "git", "show", sha + ":code.py").stdout == LANE_A.decode(), \
        "the commit carries the working tree's bytes, not the ones the caller passed"
    assert _run(repo, "git", "diff", "--name-only", before, sha).stdout.split() == ["code.py"]
    assert (repo / "code.py").read_text() == LANE_B, \
        "the shared working tree was mutated -- the swap this feature exists to delete is back"


def test_a_content_sourced_landing_does_not_read_the_working_tree_copy_at_all(repo: Path):
    """FAIL-OPEN killer, and the independence check the first test cannot make on its own.

    The path is DELETED from disk. A `git add -A` fallback -- the old content source -- would
    stage that as a removal and land a deletion; a mapping cannot notice the file is gone. So a
    green here proves the mapping is the sole source rather than merely agreeing with disk."""
    (repo / "code.py").unlink()

    sha = sl.land(repo, ["code.py"], "land from bytes with nothing on disk",
                  content={"code.py": LANE_A})

    assert _run(repo, "git", "show", sha + ":code.py").stdout == LANE_A.decode(), \
        "the landing fell through to the working tree and committed its absence"


def test_a_content_sourced_deletion_lands_without_removing_the_file_from_disk(repo: Path):
    """The mapping's `None` case. Deleting on disk to express a deletion would be a worktree
    mutation -- the exact thing the feature removes -- so the None value must carry it."""
    before = _head(repo)

    sha = sl.land(repo, ["other_lane.txt"], "delete in the commit only",
                  content={"other_lane.txt": None})

    assert _run(repo, "git", "diff", "--name-status", before, sha).stdout.split()[0] == "D"
    assert (repo / "other_lane.txt").exists(), "the working tree copy was deleted too"


def test_a_content_override_outside_the_pathspec_is_refused(repo: Path):
    """A content key the pathspec does not name would be a landed change the receipt does not
    account for -- silently, since the receipt's path list is derived from the tree diff."""
    before = _head(repo)
    with pytest.raises(sl.LandingRefused, match="not named in the pathspec"):
        sl.land(repo, ["code.py"], "sneak one in",
                content={"code.py": LANE_A, "other_lane.txt": b"unnamed\n"})
    assert _head(repo) == before, "the refusal still committed"


def test_a_content_landing_preserves_the_parents_file_mode(repo: Path):
    """An executable at HEAD must stay executable. The mode cannot come from the filesystem --
    a content landing exists because the worktree copy is somebody else's -- so it is read from
    the parent commit, and hardcoding 100644 instead fires this."""
    script = repo / "runme.sh"
    script.write_text("#!/bin/sh\necho one\n")
    script.chmod(0o755)
    _run(repo, "git", "add", "runme.sh")
    _run(repo, "git", "commit", "-q", "--no-verify", "-m", "an executable at HEAD")
    assert _run(repo, "git", "ls-tree", "HEAD", "--", "runme.sh").stdout.startswith("100755"), \
        "premise broken -- the subject is not +x at HEAD"

    sha = sl.land(repo, ["runme.sh"], "reword the script",
                  content={"runme.sh": b"#!/bin/sh\necho two\n"})

    assert _run(repo, "git", "ls-tree", sha, "--", "runme.sh").stdout.startswith("100755"), \
        "the landing de-executed a committed script"


def test_a_content_sourced_retry_commits_the_same_bytes_the_caller_gave(
        repo: Path, monkeypatch: pytest.MonkeyPatch):
    """THE RETRY HAZARD the finding names as `inferred`, made observable.

    `land()` re-reads its content source on every `BaseMoved` retry. With the worktree as that
    source, a concurrent lane rewriting the file between attempts silently changes what gets
    committed -- which is how a certified site can revert. Here the colleague rewrites `code.py`
    from inside the gate; the landed bytes must still be the caller's."""
    (repo / "code.py").write_text(LANE_B)
    calls: list[int] = []
    racing = _racing_gate(repo, lose_until=1, calls=calls)

    def gate(checkout, hook_rel=sl.HOOK_REL, gated_tree=None, merge_parent=None,
             prior_green=None, label=''):
        rc, out, err = racing(checkout, hook_rel, gated_tree, merge_parent, prior_green)
        (repo / "code.py").write_text("VALUE = 99  # the mover rewrote it mid-gate\n")
        return rc, out, err

    monkeypatch.setattr(sl, "run_gate", gate)

    sha = sl.land(repo, ["code.py"], "land through a race", attempts=3,
                  content={"code.py": LANE_A})

    assert len(calls) == 2, "premise broken -- the race was not actually lost once"
    assert _run(repo, "git", "show", sha + ":code.py").stdout == LANE_A.decode(), \
        "the retry re-read the working tree and committed the mover's rewrite"


def test_the_receipt_names_the_content_sourced_paths_and_still_verifies(repo: Path):
    """Recommendation 4 of the finding: a later reader diffing the landed tree against disk must
    be able to tell "content-sourced, so disk differs on purpose" from "the landing failed".

    The second half is the regression guard: `parse_receipt` keys its path set on the `- `
    prefix, so a new receipt line must not be parseable as a path or `--verify` starts
    falsifying every content landing."""
    (repo / "code.py").write_text(LANE_B)
    sha = sl.land(repo, ["code.py"], "land lane A only", content={"code.py": LANE_A})

    message = _run(repo, "git", "log", "-1", "--format=%B", sha).stdout
    assert "content-sourced: code.py" in message, \
        "the receipt does not say the committed bytes are not the working tree's"
    assert sl.parse_receipt(message)["paths"] == ["code.py"]
    rc, text = sl.verify(repo, sha)
    assert rc == 0, text


def test_a_worktree_sourced_landing_carries_no_content_sourced_line(repo: Path):
    """The NULL CONTROL for the line above: if it were printed unconditionally it would carry no
    information, and the reader it exists for could not use it to tell the two landings apart."""
    (repo / "code.py").write_text("VALUE = 2\n")
    sha = sl.land(repo, ["code.py"], "ordinary landing")

    assert "content-sourced" not in _run(repo, "git", "log", "-1", "--format=%B", sha).stdout


# --------------------------------------------------------------------------------------------
# The receipt has to be falsifiable, or it is decoration.
# --------------------------------------------------------------------------------------------

def test_the_receipt_names_the_tree_the_parent_and_every_path(repo: Path):
    (repo / "code.py").write_text("VALUE = 2\n")
    parent = _head(repo)
    sha = sl.land(repo, ["code.py"], "land it")

    receipt = sl.parse_receipt(_run(repo, "git", "log", "-1", "--format=%B", sha).stdout)
    assert receipt["parent"] == parent
    assert receipt["tree"] == _run(repo, "git", "rev-parse", sha + "^{tree}").stdout.strip()
    assert receipt["paths"] == ["code.py"]
    assert receipt["gate-rc"] == "0"
    assert "passed" in receipt["tests"], "the receipt carries no evidence the gate ran tests"


def test_verify_accepts_a_real_landing(repo: Path):
    (repo / "code.py").write_text("VALUE = 2\n")
    sha = sl.land(repo, ["code.py"], "land it")
    rc, text = sl.verify(repo, sha)
    assert rc == 0, text


def test_verify_FALSIFIES_a_receipt_copied_onto_a_different_commit(repo: Path):
    """The attack the receipt must survive: a hand-rolled commit wearing a real receipt to claim
    a gate run it never had."""
    (repo / "code.py").write_text("VALUE = 2\n")
    sha = sl.land(repo, ["code.py"], "land it")
    stolen = _run(repo, "git", "log", "-1", "--format=%B", sha).stdout

    (repo / "code.py").write_text("VALUE = 999  # ungated\n")
    _run(repo, "git", "add", "code.py")
    _run(repo, "git", "commit", "-q", "--no-verify", "-m", stolen)

    rc, text = sl.verify(repo, "HEAD")
    assert rc == 1, "a stolen receipt was accepted: {}".format(text)
    assert "FALSIFIED" in text


def _forge(repo: Path, tree: str | None = None, paths: list[str] | None = None) -> None:
    """Put a receipt on HEAD that is TRUE in every field except the one under test.

    `--amend` preserves the tree and the parent and rewrites only the message, so the receipt
    can name the commit's real shas while lying about exactly one thing. Without this, a forgery
    that gets several fields wrong is caught by whichever check runs first, and the others are
    never exercised -- which is how two of these checks initially survived mutation.
    """
    real_parent = _run(repo, "git", "rev-parse", "HEAD^").stdout.strip()
    real_tree = _run(repo, "git", "rev-parse", "HEAD^{tree}").stdout.strip()
    real_paths = _run(repo, "git", "diff", "--name-only", "HEAD^", "HEAD").stdout.split()
    receipt = sl.build_receipt(real_parent, tree or real_tree,
                               paths if paths is not None else real_paths,
                               0, "3 passed", sl.HOOK_REL)
    _run(repo, "git", "commit", "-q", "--amend", "--no-verify", "-m", "claimed gated\n\n" + receipt)


def test_verify_FALSIFIES_a_receipt_whose_only_lie_is_the_TREE(repo: Path):
    """Isolates the tree check. Parent and path set are true; only the tree sha is wrong -- the
    shape of a receipt copied from a sibling commit that touched the same files."""
    (repo / "code.py").write_text("VALUE = 999  # ungated\n")
    _run(repo, "git", "add", "code.py")
    _run(repo, "git", "commit", "-q", "--no-verify", "-m", "ungated")
    _forge(repo, tree="0" * 40)

    rc, text = sl.verify(repo, "HEAD")
    assert rc == 1, "a receipt naming the wrong tree was accepted: {}".format(text)
    assert "tree" in text


def test_verify_FALSIFIES_a_receipt_whose_only_lie_is_the_PATH_SET(repo: Path):
    """Isolates the path-set check, and it is the likelier forgery: a receipt whose shas are all
    genuine on a commit that quietly carries MORE than the receipt names."""
    (repo / "code.py").write_text("VALUE = 999\n")
    (repo / "other_lane.txt").write_text("swept in without being named\n")
    _run(repo, "git", "add", "code.py", "other_lane.txt")
    _run(repo, "git", "commit", "-q", "--no-verify", "-m", "ungated")
    _forge(repo, paths=["code.py"])

    rc, text = sl.verify(repo, "HEAD")
    assert rc == 1, "a receipt understating what it committed was accepted: {}".format(text)
    assert "other_lane.txt" in text


def test_verify_FALSIFIES_a_receipt_whose_only_lie_is_the_PARENT(repo: Path):
    """Isolates the parent check -- the field that makes 'gated against THIS base' meaningful."""
    (repo / "code.py").write_text("VALUE = 999\n")
    _run(repo, "git", "add", "code.py")
    _run(repo, "git", "commit", "-q", "--no-verify", "-m", "ungated")
    real_tree = _run(repo, "git", "rev-parse", "HEAD^{tree}").stdout.strip()
    receipt = sl.build_receipt("0" * 40, real_tree, ["code.py"], 0, "3 passed", sl.HOOK_REL)
    _run(repo, "git", "commit", "-q", "--amend", "--no-verify", "-m", "claimed\n\n" + receipt)

    rc, text = sl.verify(repo, "HEAD")
    assert rc == 1, "a receipt naming the wrong base was accepted: {}".format(text)
    assert "parent" in text


def test_verify_reports_no_receipt_distinctly_from_a_falsified_one(repo: Path):
    """Two different facts -- "not made with the tool" and "lying about it" -- must not collapse
    into one exit code, or the check cannot be acted on."""
    rc, text = sl.verify(repo, "HEAD")
    assert rc == 2
    assert "no surgical-land receipt" in text


# --------------------------------------------------------------------------------------------
# The extract really is a repo (the R10 lesson already paid for once in the publish gate).
# --------------------------------------------------------------------------------------------

def test_the_gate_runs_in_a_real_repo_so_git_asking_tests_do_not_die(repo: Path):
    """A checkout with no `.git` fails every history-reading test with `fatal: not a git
    repository` -- a failure about the harness, not the code, which is indistinguishable from a
    real red at the exit code. Proven by a hook that asks git a question."""
    (repo / "tools" / "git-hooks" / "pre-commit").write_text(
        "#!/bin/sh\ngit rev-parse HEAD >/dev/null || exit 1\n"
        "git diff --cached --name-only | grep -qx code.py || exit 1\n"
        "echo '1 passed'\n"
    )
    _run(repo, "git", "add", "-A")
    _run(repo, "git", "commit", "-q", "--no-verify", "-m", "git-asking hook")
    (repo / "code.py").write_text("VALUE = 2\n")

    sha = sl.land(repo, ["code.py"], "land under a git-asking gate")
    assert sha != ""


def test_the_extract_stages_exactly_this_commit_so_staging_aware_gates_see_it(repo: Path):
    """Several real gates (size ratchet, level surface, mint hygiene) are staging-aware: they
    read `git diff --cached` and pay nothing for an out-of-scope commit. If the extract staged
    everything, every landing would drag every gate in and the tool would be unusable."""
    (repo / "tools" / "git-hooks" / "pre-commit").write_text(
        "#!/bin/sh\n[ \"$(git diff --cached --name-only)\" = 'code.py' ] || {\n"
        "  echo \"staged set was: $(git diff --cached --name-only | tr '\\n' ' ')\"; exit 1; }\n"
        "echo '1 passed'\n"
    )
    _run(repo, "git", "add", "-A")
    _run(repo, "git", "commit", "-q", "--no-verify", "-m", "staged-set hook")
    (repo / "code.py").write_text("VALUE = 2\n")
    (repo / "other_lane.txt").write_text("not mine\n")

    assert sl.land(repo, ["code.py"], "one path only") != ""


def test_the_untracked_overlay_is_symlinked_AFTER_staging_not_before(
        repo: Path, monkeypatch: pytest.MonkeyPatch):
    """On the real tree the overlay is a ~291MB Elexon/NESO cache and `node_modules`. Symlinking
    it in BEFORE the extract's `git add` would stage the whole thing and hand every staging-aware
    gate a fabricated scope -- so the ORDER, not the pathspec, is what has to hold. (The pathspec
    alone is behaviourally equivalent here and is documented as such rather than claimed as a
    control.)"""
    (repo / "sim" / "cache").mkdir(parents=True)
    (repo / "sim" / "cache" / "big.json").write_text("{}\n")
    (repo / ".gitignore").write_text("sim/cache/\n")
    _run(repo, "git", "add", ".gitignore")
    (repo / "tools" / "git-hooks" / "pre-commit").write_text(
        "#!/bin/sh\n"
        "git diff --cached --name-only | grep -q 'sim/cache' && {\n"
        "  echo 'the overlay was staged'; exit 1; }\n"
        "test -e sim/cache/big.json || { echo 'overlay missing entirely'; exit 1; }\n"
        "echo '1 passed'\n"
    )
    _run(repo, "git", "add", "-A")
    _run(repo, "git", "commit", "-q", "--no-verify", "-m", "overlay-checking hook")
    monkeypatch.setattr(sl, "UNTRACKED_DATA_OVERLAY", ("sim/cache",))
    (repo / "code.py").write_text("VALUE = 2\n")

    assert sl.land(repo, ["code.py"], "land with an overlay present") != ""


def test_the_script_entrypoint_can_reach_the_repo_packages_it_defers_to():
    """The one caller no other test here exercises: the tool run as a SCRIPT.

    Every test above calls `sl.land()` in-process, where pytest has already put the repo root on
    `sys.path` -- so `background.tree_lock`, which `_write_lock` reaches for, resolves for free.
    Run the way the usage string shows (`python3 tools/surgical_land.py ...`), `sys.path[0]` is
    `tools/` and that import raises `ModuleNotFoundError`. The suite was green through the whole
    of it, because the defect lives strictly between the entry point and the code under test.

    Where it bit is what makes it worth a test rather than a fix: `_write_lock` is the LAST step
    of `land()`, so the crash arrived AFTER the full pre-commit gate had run against the extract
    -- minutes of work, nothing landed, and the legal move unavailable at the exact moment a seat
    reaches for it. That is the pressure toward `--no-verify` that this tool exists to remove.

    R15: this fires ALONE on its own defect -- delete the `sys.path.insert` in surgical_land.py
    and this reds while every other test in the file stays green. `cwd` is a foreign directory and
    PYTHONPATH is cleared so the repo root cannot arrive by either accident.
    """
    import os
    import sys

    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    script = Path(sl.__file__).resolve()
    r = subprocess.run([sys.executable, str(script), "--help"],
                       cwd=str(script.parent.parent.parent), capture_output=True, text=True,
                       env=env)
    assert r.returncode == 0, (
        "the tool cannot even print its usage when run as a script: {}".format(r.stderr.strip()))
    assert "ModuleNotFoundError" not in r.stderr


# --------------------------------------------------------------------------------------------
# WORKER_FINDING_THE_ONLY_LEGAL_LANDING_MOVE_LEAKS_150MB_A_KILL_2026-08-14: `sweep_stale_
# extracts` is what turns "no live process held any of them" into "removed". Each test below
# points `base=` at a scratch `tmp_path` dir, never the real system tempdir -- sweeping the
# actual box's `/tmp` from a test would risk deleting a concurrent lane's live extract, which is
# exactly the property direction 2 (`test_a_live_extract_survives_the_sweep`) exists to protect.
# --------------------------------------------------------------------------------------------

def _make_extract(base: Path, name: str, marker: str | None) -> Path:
    d = base / name
    d.mkdir(parents=True)
    (d / "some_extracted_file.txt").write_text("x" * 1024)  # gives freed_mb something to count
    if marker is not None:
        (d / sl.OWNER_MARKER).write_text(marker)
    return d


def test_sweep_removes_a_markerless_legacy_extract(tmp_path: Path):
    """Every extract made before this fix has no marker at all -- the 24-directory backlog the
    finding measured. R15 direction 1: plant exactly that shape and confirm the sweep fires."""
    d = _make_extract(tmp_path, "surgical-land-abc123", marker=None)

    removed, freed_mb = sl.sweep_stale_extracts(base=str(tmp_path))

    assert removed == 1
    assert freed_mb >= 0
    assert not d.exists()


def test_sweep_removes_a_dead_extract(tmp_path: Path):
    """A marker naming a PID that is provably not alive -- spawn a subprocess, wait for it to
    exit, use its now-dead PID. R15 direction 1, the case the marker mechanism was built for."""
    proc = subprocess.Popen([sys.executable, "-c", "pass"])
    dead_pid = proc.pid
    assert proc.wait() == 0
    # Confirm it is actually gone before trusting the test.
    with pytest.raises(ProcessLookupError):
        os.kill(dead_pid, 0)
    d = _make_extract(tmp_path, "surgical-land-dead", marker=str(dead_pid))

    removed, freed_mb = sl.sweep_stale_extracts(base=str(tmp_path))

    assert removed == 1
    assert freed_mb >= 0
    assert not d.exists()


def test_a_live_extract_survives_the_sweep(tmp_path: Path):
    """R15 direction 2, the fail-dangerous one: a marker naming THIS test process's own PID
    (guaranteed alive for the duration of the call) must not be removed, even though it matches
    the same glob and sits in the same directory as the dead ones above."""
    live = _make_extract(tmp_path, "surgical-land-live", marker=str(os.getpid()))
    proc = subprocess.Popen([sys.executable, "-c", "pass"])
    dead_pid = proc.pid
    assert proc.wait() == 0
    _make_extract(tmp_path, "surgical-land-dead", marker=str(dead_pid))

    removed, freed_mb = sl.sweep_stale_extracts(base=str(tmp_path))

    assert live.exists(), "a live extract was deleted out from under its own process"
    assert removed == 1  # only the dead one
    assert freed_mb >= 0


def test_sweep_ignores_the_index_tempfile_and_unrelated_directories(tmp_path: Path):
    """The index tempfile prefix (`surgical-land-index-`) overlaps the checkout prefix by name
    but is a FILE (unlinked immediately in `build_resulting_tree`) -- confirm the glob's `is_dir`
    guard actually excludes it rather than the file simply never existing in this fixture."""
    (tmp_path / "surgical-land-index-xyz").write_text("not a directory")
    unrelated = tmp_path / "not-ours-at-all"
    unrelated.mkdir()

    removed, freed_mb = sl.sweep_stale_extracts(base=str(tmp_path))

    assert removed == 0
    assert freed_mb == 0
    assert (tmp_path / "surgical-land-index-xyz").exists()
    assert unrelated.exists()


def test_a_landing_writes_the_owner_marker_before_anything_else_can_fail(repo: Path):
    """Every checkout `_land_once` creates must be self-identifying from the instant it exists --
    that ordering is what lets a concurrent sweep (this process's own next attempt, or another
    lane's) tell it apart from an abandoned one. Assert the CONTRACT (materialise receives real
    swept-stats, not a placeholder) by checking a real landing still succeeds with the sweep
    wired in ahead of it -- the integration point `test_sweep_removes_a_dead_extract` et al.
    exercise in isolation."""
    (repo / "code.py").write_text("VALUE = 2\n")
    sha = sl.land(repo, ["code.py"], "land with the sweep wired in")
    assert sha != ""
    # No leftover checkout for THIS run either -- the marker did not prevent its own cleanup.
    leftovers = list(Path(tempfile.gettempdir()).glob("surgical-land-*"))
    ours = [p for p in leftovers if p.is_dir() and (p / sl.OWNER_MARKER).exists()
            and (p / sl.OWNER_MARKER).read_text().strip() == str(os.getpid())]
    assert ours == []


def test_a_disk_refusal_names_what_the_sweep_found(repo: Path, monkeypatch: pytest.MonkeyPatch):
    """WORKER_FINDING point 4: a refusal that names only the symptom (bytes free) sent that
    finding looking at the wrong thing first. Force the free-space refusal and confirm the
    message states the swept count/MB rather than silently discarding it."""
    (repo / "code.py").write_text("VALUE = 2\n")
    monkeypatch.setattr(sl, "MIN_FREE_MB", 10**9)  # unreachable -- forces the refusal path

    with pytest.raises(sl.LandingRefused, match=r"Swept \d+ stale surgical-land extract"):
        sl.land(repo, ["code.py"], "should refuse on disk")


# ===========================================================================
# WHERE AN EXTRACT MATERIALISES (2026-08-14).
#
# The landing tool extracted into `tempfile.gettempdir()` -- `/tmp`, a tmpfs on this box, backed
# by the same RAM the gated suites need -- while the publish gate had been moved to `/var/tmp`
# (ext4) on 2026-08-11 for exactly that reason. One half of a class was hardened and its sibling
# was not, and the sibling is the one on the RECOVERY path: a full tmpfs refuses EVERY commit on
# a dirty tree, including the commit that unwedges publishing.
#
# These are R15 tests, so each must fail on its own named defect: reverting EXTRACT_ROOT to
# `gettempdir()` reds the first two, and dropping the legacy root from the sweeper reds the third.
# ===========================================================================
def test_the_extract_root_agrees_with_the_publish_gates_checkout_root():
    """TAUTOLOGY guard: assert against the GATE's constant, not against a literal repeated here.

    A test that hard-codes "/var/tmp" passes even if the gate later moves somewhere else and the
    two silently diverge again -- which is the whole defect. Comparing the two constants is what
    makes divergence, not a particular path, the thing that reds.
    """
    import background.process_run_complete as prc

    assert sl.EXTRACT_ROOT == prc.HEAD_CHECKOUT_ROOT, (
        "the landing tool and the publish gate must materialise checkouts in the SAME place; "
        f"landing tool says {sl.EXTRACT_ROOT}, gate says {prc.HEAD_CHECKOUT_ROOT}"
    )


def test_an_extract_is_not_created_under_the_tmpfs():
    """FAIL-OPEN guard: the root must not be the default temp dir while that dir is a tmpfs.

    Skips rather than passes where /tmp is not a tmpfs -- an inapplicable check is not a passing
    one, and saying so out loud is cheaper than a green that means nothing.
    """
    legacy = Path(tempfile.gettempdir())
    fstype = subprocess.run(
        ["stat", "-f", "-c", "%T", str(legacy)], capture_output=True, text=True,
    ).stdout.strip()
    if fstype != "tmpfs":
        pytest.skip(f"{legacy} is {fstype!r}, not tmpfs -- this box cannot exhibit the defect")
    assert sl.EXTRACT_ROOT.resolve() != legacy.resolve(), (
        f"repo-sized extracts would materialise in RAM ({legacy} is tmpfs)"
    )


def test_the_sweeper_still_reclaims_the_legacy_tmpfs_backlog(tmp_path: Path, monkeypatch):
    """Moving where extracts LAND must not orphan the ones already leaked where they used to.

    The backlog in the old root is precisely what filled the tmpfs; a sweeper that only looks at
    the new root can never reclaim it. Fails if the legacy base is dropped from the default sweep.
    """
    new_root, legacy_root = tmp_path / "var", tmp_path / "tmp"
    new_root.mkdir()
    legacy_root.mkdir()
    proc = subprocess.Popen([sys.executable, "-c", "pass"])
    dead_pid = proc.pid
    assert proc.wait() == 0
    with pytest.raises(ProcessLookupError):
        os.kill(dead_pid, 0)

    stranded = _make_extract(legacy_root, "surgical-land-legacy", marker=str(dead_pid))
    fresh = _make_extract(new_root, "surgical-land-new", marker=str(dead_pid))

    monkeypatch.setattr(sl, "EXTRACT_ROOT", new_root)
    monkeypatch.setattr(sl.tempfile, "gettempdir", lambda: str(legacy_root))

    removed, _ = sl.sweep_stale_extracts()

    assert not fresh.exists(), "the new root is not being swept at all"
    assert not stranded.exists(), (
        "the pre-move backlog in the legacy temp root was left behind -- it is the backlog that "
        "filled the tmpfs in the first place"
    )
    assert removed == 2


# --------------------------------------------------------------------------------------------
# The refusal has to SAY WHY IT FIRED (2026-08-20, WORKER_FINDING_THE_GATES_REFUSAL_TAIL_IS_
# FOUR_THOUSAND_CHARACTERS_OF_ONE_WARNING).
#
# R15 note on the SHAPE of this defect: the control was never fail-open here -- it correctly
# refused a genuinely red tree. What failed was the control's ACCOUNT OF ITSELF, and the doctrine
# reason that matters is that a refusal which cannot say why it fired is one an operator learns
# to bypass. So these tests are written against the excerpt, not against the verdict.
# --------------------------------------------------------------------------------------------

#: The 2026-08-20 incident's STDOUT: pytest's verdict, then 200 lines of progress after it.
def _incident_stdout() -> str:
    return "\n".join(
        ["[test-gate] 22 test file(s): tests/tools/test_wall_channel_census.py ..."]
        + ["FAILED tests/tools/test_wall_channel_census.py::test_channel_{}".format(i)
           for i in range(5)]
        + ["5 failed, 2600 passed, 12 warnings in 118.4s"]
        + ["[test-gate] cleaning up scratch checkout {}".format(i) for i in range(200)]
    )


#: Its STDERR: an unbounded import-time warning, every byte of it noise. Kept as its own stream
#: because `run_gate` stopped concatenating the two on 2026-08-24 -- see the finding referenced
#: in `run_gate`'s docstring; joining them is what put this noise where the verdict should be.
def _incident_stderr() -> str:
    return "\n".join(
        'saas/reporting/annual_report.py:7952: SyntaxWarning: "\\_" is an invalid escape '
        'sequence. Such sequences will not work in the future.\n'
        '  f"Shadow discount: assumes P(accept) = (1 - churn\\_estimate)",\n'
        "   ^^^^^^^^^^^^^^^^\n"
        "  warnings.warn(msg)"
        for _ in range(60)
    )


def test_the_refusal_names_the_failed_nodes_the_tail_would_have_lost():
    """THE 2026-08-20 defect. The verdict sits 200 lines before the end of stdout, so a tail
    alone loses every FAILED node; the excerpt has to carry them forward."""
    stdout = _incident_stdout()

    # The fixture genuinely reproduces the incident, or this test proves nothing.
    assert "FAILED " not in "\n".join(stdout.splitlines()[-40:]), (
        "fixture no longer reproduces the incident -- the tail can still see the verdict, so "
        "this test would pass without the selection it exists to prove"
    )

    excerpt = sl._verdict_excerpt(stdout, _incident_stderr())

    for i in range(5):
        assert "test_channel_{}".format(i) in excerpt, (
            "the refusal dropped a FAILED node -- reconstructing it is what cost a whole extra "
            "gate cycle"
        )
    assert "5 failed, 2600 passed" in excerpt, "the count decides whether the list is whole"
    assert "[test-gate] 22 test file(s)" in excerpt, "the selection line says WHAT was run"


def test_the_warning_noise_is_shown_as_STDERR_and_never_as_the_verdict():
    """The 2026-08-20 fix was "do not let stderr's tail masquerade as the verdict", NOT "hide
    stderr". A gate that dies on a traceback says so there and nowhere else, so the repair is
    LABELLING and a budget, not suppression -- and the label is what stops a reader mistaking
    a SyntaxWarning for the reason their commit was refused."""
    excerpt = sl._verdict_excerpt(_incident_stdout(), _incident_stderr())

    head, _, err_section = excerpt.partition("gate stderr")
    assert "SyntaxWarning" not in head, (
        "library noise appeared in the stdout section, where a reader looks for the verdict"
    )
    assert "SyntaxWarning" in err_section, "stderr was dropped entirely, not merely demoted"
    assert len(err_section) < len(head), (
        "stderr is outweighing the stream that carries the verdict"
    )


def test_a_gate_that_dies_on_stderr_alone_gets_the_whole_budget():
    """The mirror fail-open of demoting stderr. A hook that dies before any gate prints —
    `sh: 1: python3: not found`, an OOM, an import that blew up — says nothing on stdout and
    everything on stderr. Capping stderr against the size of a stdout section that does not
    exist would leave the refusal with no diagnostic at all, which is the state this whole
    control exists to make impossible."""
    traceback = "\n".join([
        "Traceback (most recent call last):",
        '  File "tools/orphan_ratchet.py", line 12, in <module>',
        "    from background.schedule import committed_entrypoints",
        "ModuleNotFoundError: No module named 'background.schedule'",
    ])

    excerpt = sl._verdict_excerpt("", traceback)

    assert "ModuleNotFoundError: No module named 'background.schedule'" in excerpt
    assert sl._NO_OUTPUT in excerpt, (
        "the empty stdout must SAY it was empty -- 'the gate printed nothing' and 'nobody "
        "looked' are different defects and a reader must not have to guess which"
    )


def test_a_verdict_already_in_the_tail_is_still_printed():
    """NULL CONTROL, required by the 2026-08-20 finding: a refusal whose tail DOES contain the
    verdict must still print it. Without this, a 'fix' that merely stripped warnings would
    score as a pass while having rewritten the noise rather than selected the signal."""
    stdout = "\n".join(
        ["some incidental chatter"]
        + ["FAILED tests/background/test_publish_scope.py::test_the_scope_is_the_publish_path"]
        + ["1 failed, 40 passed in 3.2s"]
    )

    excerpt = sl._verdict_excerpt(stdout)

    assert "test_the_scope_is_the_publish_path" in excerpt
    assert "1 failed, 40 passed" in excerpt


# ── the 2026-08-24 defect: a selection that was WRONG rather than EMPTY ──────────────────────
#
# WORKER_FINDING_THE_GATES_REFUSAL_QUOTES_SIX_GREEN_LINES_WHEN_A_NON_PYTEST_GATE_REDS. The hook
# runs TWELVE gates; the verdict vocabulary knows three. When the pytest gate PASSES and the
# tenth gate reds, the pass's own green `[test-gate] ✓` lines are recognised vocabulary -- so
# the old `if not verdict:` fallback could not fire, and the refusal printed six green ticks
# under the word REFUSED. Worse than an empty excerpt, which at least admits it knows nothing.
#
# The falsifier and null control below are the ones that finding specified, verbatim.

_GREEN_TEST_GATE = "\n".join([
    "578 passed, 14 warnings in 123.75s (0:02:03)",
    "[test-gate] ✓ wall crossings reconcile at the tree this commit creates (6 live, 91 ruled)",
    "[test-gate] ✓ the wall's four walker-invisible channels have not grown",
    "[test-gate] ✓ every first-party reference resolves in the tree this commit creates",
    "[test-gate] 18 test file(s): tests/tools/test_orphan_ratchet.py ...",
    "[test-gate] ✓ all targeted tests green",
])

_RED_ORPHAN_RATCHET = "\n".join([
    "orphan-ratchet: THIS COMMIT ADDS WORK THAT NOTHING RUNS.",
    "  tools.settlement_footprint_probe",
    "Nothing imports these, and no committed systemd unit, timer or git hook runs them.",
    "Wire it to something that runs, or -- if it is deliberately dormant -- say so by adding",
    "it with `python3 tools/orphan_ratchet.py --freeze` in the SAME commit.",
])


def test_a_NON_PYTEST_gate_that_reds_after_a_green_pytest_gate_is_named():
    """THE FALSIFIER the finding asked for. Not one character of the orphan-ratchet block
    survived into the real refusal; reconstructing it cost a hand-written script and a second
    gate cycle."""
    excerpt = sl._verdict_excerpt(_GREEN_TEST_GATE + "\n" + _RED_ORPHAN_RATCHET,
                                  _incident_stderr())

    assert "orphan-ratchet: THIS COMMIT ADDS WORK" in excerpt, (
        "the refusal names none of the gate that actually red. `orphan-ratchet:` is not in the "
        "verdict vocabulary and never should be -- nine of the twelve gates are not, and "
        "naming them one at a time is an instance fix for a class defect (R10)"
    )
    assert "tools.settlement_footprint_probe" in excerpt, "the subject was dropped"
    assert "--freeze" in excerpt, "the repair command was dropped"


def test_MUTATION_a_green_chain_still_shows_its_green_lines_and_claims_no_refusal():
    """The finding's own null control: the same stream with the red block removed must still
    excerpt the green lines and must not report a refusal, or the fix has moved the blind spot
    rather than closed it."""
    excerpt = sl._verdict_excerpt(_GREEN_TEST_GATE)

    assert "all targeted tests green" in excerpt
    assert "orphan-ratchet" not in excerpt
    assert "REFUS" not in excerpt, "the excerpt invented a refusal on a green chain"


def test_the_tail_is_the_FLOOR_and_not_the_fallback():
    """The structural property that closes the class: whatever a `cmd || exit 1` chain wrote
    LAST is always present, whether or not anything in the stream is recognised vocabulary.
    That is what makes the twelve gates' twelve vocabularies stop mattering."""
    stdout = _GREEN_TEST_GATE + "\nsome twelfth gate nobody has a marker for said NO"

    excerpt = sl._verdict_excerpt(stdout)

    assert "some twelfth gate nobody has a marker for said NO" in excerpt


def test_a_stream_with_no_recognisable_verdict_still_shows_its_bounded_tail():
    """FAIL-CLOSED, not fail-open: an unrecognised stream degrades to a bounded tail, never to
    an empty excerpt. A selector that printed nothing when it recognised nothing would be
    strictly worse than the slice it replaced."""
    stdout = "\n".join("a segfault, or some gate that is not pytest at all" for _ in range(50))

    excerpt = sl._verdict_excerpt(stdout)

    assert "a segfault, or some gate that is not pytest at all" in excerpt
    assert len(excerpt) <= 4200, "the excerpt is no longer bounded"


def test_an_empty_gate_stream_says_so_rather_than_refusing_with_nothing():
    for empty in ("", "   \n\n  "):
        excerpt = sl._verdict_excerpt(empty)
        assert excerpt.strip(), "a refusal with a literally empty diagnostic"
        assert sl._NO_OUTPUT in excerpt


def test_the_excerpt_stays_bounded_and_keeps_the_count_when_the_verdict_itself_is_huge():
    """The signal is bounded in the happy case but not in principle -- 900 red nodes must not
    blow the budget, and the line that says HOW MANY there were is the one that must survive."""
    stdout = "\n".join(
        ["FAILED tests/some/very/long/path/test_module_{}.py::test_a_named_case".format(i)
         for i in range(900)]
        + ["900 failed, 12 passed in 240.0s"]
    )

    excerpt = sl._verdict_excerpt(stdout)

    assert len(excerpt) <= 4200, "the excerpt is no longer bounded"
    assert "900 failed, 12 passed" in excerpt, (
        "truncation dropped the count -- the operator cannot tell a truncated list from a "
        "complete one"
    )
    assert sl._VERDICT_TRUNCATED in excerpt, "truncation happened silently (no silent caps)"
    assert "test_module_0.py" in excerpt, "the earliest red nodes are the ones you act on first"


def test_a_red_landing_refuses_with_the_failed_node_in_the_message(repo: Path):
    """End-to-end, through the real hook and real subprocess streams. Worth proving here and
    not only on a hand-built string, because the property depends on `run_gate` keeping the two
    streams APART -- a regression to concatenation would put 400 lines of stderr where the
    verdict is and pass every string-level test above."""
    noisy_hook = textwrap.dedent(
        """\
        #!/bin/sh
        echo "FAILED tests/company/test_the_real_red.py::test_the_named_case"
        echo "1 failed, 9 passed in 2.0s"
        i=0
        while [ $i -lt 400 ]; do
            echo 'x.py:1: SyntaxWarning: "\\_" is an invalid escape sequence' >&2
            i=$((i+1))
        done
        exit 1
        """
    )
    (repo / "tools" / "git-hooks" / "pre-commit").write_text(noisy_hook)
    _run(repo, "git", "add", "-A")
    _run(repo, "git", "commit", "-q", "-m", "noisy gate")
    (repo / "code.py").write_text("VALUE = 99\n")
    before = _head(repo)

    with pytest.raises(sl.LandingRefused) as excinfo:
        sl.land(repo, ["code.py"], "msg")

    message = str(excinfo.value)
    assert "test_the_named_case" in message, (
        "the refusal still cannot name the node it fired on"
    )
    assert "1 failed, 9 passed" in message
    # The noise is DEMOTED, not deleted: it must not be in the section a reader consults for
    # the verdict, and it must not outweigh that section. Deleting stderr outright would blind
    # the refusal to a gate that dies on a traceback, which is the mirror defect.
    verdict_section, _, err_section = message.partition("gate stderr")
    assert "SyntaxWarning" not in verdict_section, (
        "the noise came back into the section that carries the verdict"
    )
    assert len(err_section) < len(verdict_section), "stderr is crowding out stdout"
    assert _head(repo) == before, "a red gate must commit nothing"


# ===========================================================================
# The tree lock at the commit-and-swap (2026-08-24).
#
# THE DEFECT THESE FIRE ON. Two landings in a row passed a fifteen-minute gate and then
# threw the whole verdict away because a publisher held the tree lock for longer than
# `tree_lock`'s 60s default -- and the CLI reported it as a raw traceback ending in
# `fcntl.flock`, which reads exactly like "your change is broken" and is the opposite of
# what happened. Both halves are tested: the wait is long enough to be worth having, and
# the refusal when it is not says which of the two things went wrong.
#
# NOT a retry. Retrying is `BaseMoved`'s alone and that asymmetry is the tool's safety
# argument (see `land`'s docstring); a lock wait is a wait, and HEAD is still re-checked
# under the lock afterwards, so waiting cannot launder a stale gate.
# ===========================================================================


def _lock_stub(raise_timeout: bool, seen: dict):
    """A stand-in for `background.tree_lock.tree_lock` that records the timeout it was given."""
    import contextlib

    @contextlib.contextmanager
    def _stub(timeout: float = 60.0):
        seen["timeout"] = timeout
        if raise_timeout:
            raise sl.TreeLockTimeout(
                "Could not acquire tree lock (/x/.tree.lock) within {}s".format(timeout))
        yield

    return _stub


def test_the_commit_swap_waits_far_longer_for_the_lock_than_the_daemon_default(
    repo: Path, monkeypatch: pytest.MonkeyPatch
):
    """The constant must actually REACH `tree_lock`, or it is decoration.

    This is the FAIL-OPEN shape for this change: a named constant that nothing passes is
    indistinguishable from the 60s default that caused the incident, and every other test
    here would still be green.
    """
    seen: dict = {}
    monkeypatch.setattr(sl, "ROOT", repo.resolve())
    monkeypatch.setattr(sl, "tree_lock", _lock_stub(False, seen))
    (repo / "code.py").write_text("VALUE = 7\n")

    sl.land(repo, ["code.py"], "msg")

    assert seen["timeout"] == sl.COMMIT_SWAP_LOCK_TIMEOUT_SECONDS, (
        "the swap is still waiting on tree_lock's own default, so the constant is decorative"
    )
    assert seen["timeout"] >= 600.0, (
        "a wait shorter than the gate it is protecting cannot do the job it was added for"
    )


def test_a_lock_that_never_frees_refuses_by_saying_the_CHANGE_IS_FINE(
    repo: Path, monkeypatch: pytest.MonkeyPatch
):
    """The diagnostic, which is the whole point -- and that nothing was committed."""
    seen: dict = {}
    monkeypatch.setattr(sl, "ROOT", repo.resolve())
    monkeypatch.setattr(sl, "tree_lock", _lock_stub(True, seen))
    (repo / "code.py").write_text("VALUE = 8\n")
    before = _head(repo)

    with pytest.raises(sl.LandingRefused) as excinfo:
        sl.land(repo, ["code.py"], "msg")

    message = str(excinfo.value)
    assert "gate PASSED" in message, "the refusal does not say the gate was green"
    assert "Nothing is wrong with the change" in message
    assert "re-run" in message, "the refusal does not say what to do about it"
    assert _head(repo) == before, "a lock timeout must commit nothing"


def test_MUTATION_a_lock_that_frees_lands_normally(
    repo: Path, monkeypatch: pytest.MonkeyPatch
):
    """Proves the two tests above are not passing because landing is broken outright."""
    seen: dict = {}
    monkeypatch.setattr(sl, "ROOT", repo.resolve())
    monkeypatch.setattr(sl, "tree_lock", _lock_stub(False, seen))
    (repo / "code.py").write_text("VALUE = 42\n")
    before = _head(repo)

    sha = sl.land(repo, ["code.py"], "msg")

    assert _head(repo) == sha != before
    assert _run(repo, "git", "show", sha + ":code.py").stdout == "VALUE = 42\n"


def test_a_timeout_raised_AFTER_the_lock_was_held_is_not_dressed_up_as_contention(
    repo: Path, monkeypatch: pytest.MonkeyPatch
):
    """FAIL-SILENT guard: the friendly message is only true for a lock never acquired.

    If the swap itself ever raised `TreeLockTimeout` from inside the held lock -- a nested
    lock, a helper that takes its own -- reporting "another writer held the lock" would be a
    fabricated diagnosis of a real bug. It must propagate as itself.
    """
    import contextlib

    @contextlib.contextmanager
    def _acquires_fine(timeout: float = 60.0):
        yield

    def _explode(*a, **k):
        raise sl.TreeLockTimeout("a DIFFERENT lock, taken while this one was already held")

    monkeypatch.setattr(sl, "ROOT", repo.resolve())
    monkeypatch.setattr(sl, "tree_lock", _acquires_fine)
    monkeypatch.setattr(sl, "_refresh_index_for", _explode)
    (repo / "code.py").write_text("VALUE = 9\n")

    with pytest.raises(sl.TreeLockTimeout) as excinfo:
        sl.land(repo, ["code.py"], "msg")

    assert "a DIFFERENT lock" in str(excinfo.value)
    assert "Nothing is wrong with the change" not in str(excinfo.value), (
        "a real bug inside the lock was reported as ordinary contention"
    )


# ---------------------------------------------------------------------------
# the refusal has to name its own cause (2026-08-26)
# ---------------------------------------------------------------------------

_PASSING_TICK = "[test-gate] ✓ finding-class consolidation holds"
_REAL_REFUSAL = ("\n[test-gate] ❌ A STAGING DOCUMENT THIS COMMIT WRITES HAS NO PARSEABLE "
                 "SEVERITY HEADER -- COMMIT REFUSED.\n" + "detail line\n" * 20)


def test_a_stdout_of_only_passing_ticks_does_not_starve_the_stderr_verdict():
    """THE DEFECT, MEASURED. Landing 416 archived findings was refused and the message named
    nothing: the gate had printed one line before dying — a check that PASSED — so
    `said_nothing` was False, the stderr budget collapsed to that line's 45 characters, and
    the ❌ block was truncated to a fragment of its own elision notice.

    Sizing the diagnostic off stdout's LENGTH rather than its CONTENT means the more checks
    a gate clears before failing, the less of the failure a reader is shown."""
    excerpt = sl._verdict_excerpt(_PASSING_TICK, _REAL_REFUSAL, limit=1200)
    assert "NO PARSEABLE SEVERITY HEADER" in excerpt
    assert "COMMIT REFUSED" in excerpt


def test_a_stdout_that_DOES_carry_the_verdict_still_caps_stderr():
    """The partner, and the property the original reserve existed to protect: a gate that
    refuses on stdout must not have its verdict buried under library warnings."""
    noise = "SyntaxWarning: invalid escape sequence\n" * 200
    stdout = _PASSING_TICK + "\n[test-gate] ❌ TESTS FAILED -- COMMIT REFUSED.\n"
    excerpt = sl._verdict_excerpt(stdout, noise, limit=1200)
    assert "TESTS FAILED" in excerpt
    assert excerpt.count("SyntaxWarning") < 20


def test_an_empty_stdout_still_gives_stderr_the_whole_budget():
    """The case the original code got right, kept: a gate that dies on a traceback and says
    nothing on stdout needs the full budget over there."""
    excerpt = sl._verdict_excerpt("", _REAL_REFUSAL, limit=1200)
    assert "NO PARSEABLE SEVERITY HEADER" in excerpt


@pytest.mark.parametrize("marker", ["❌", "✗", "FAILED", "REFUSED", "BREACH", "Traceback"])
def test_every_refusal_marker_is_recognised_as_a_verdict(marker):
    assert sl._carries_a_verdict(f"[test-gate] {marker} something")


def test_a_new_refusal_shape_that_is_not_in_the_marker_list_is_caught_by_the_fallback():
    """R15, the SAFE DIRECTION. An unrecognised refusal shape must fall back to giving
    stderr the FULL budget, never to hiding it — a marker list that silently swallowed a
    new refusal would rebuild the defect this fixes."""
    unknown = "[test-gate] the gate is unhappy in a way nobody has spelled yet"
    assert sl._carries_a_verdict(unknown) is False
    excerpt = sl._verdict_excerpt(unknown, _REAL_REFUSAL, limit=1200)
    assert "NO PARSEABLE SEVERITY HEADER" in excerpt


def test_the_budget_no_longer_shrinks_as_the_gate_clears_more_checks():
    """The class, stated as a property: a gate that clears twenty checks before failing must
    show a reader NO LESS of the failure than one that clears one."""
    one_tick = sl._verdict_excerpt(_PASSING_TICK, _REAL_REFUSAL, limit=1200)
    twenty = sl._verdict_excerpt("\n".join([_PASSING_TICK] * 20),
                                            _REAL_REFUSAL, limit=1200)
    assert "NO PARSEABLE SEVERITY HEADER" in one_tick
    assert "NO PARSEABLE SEVERITY HEADER" in twenty


# --------------------------------------------------------------------------------------------
# --merge: reconciling two histories without opening the shared index.
#
# The defect these were written against (2026-09-01): local `main` and `origin/main` ran as two
# histories for ten hours, every "uncommitted work" alarm on the machine read the shorter one,
# and a whole tick was spent rebuilding work that was already on the trunk. `git merge` was not
# available to fix it -- it commits the SHARED INDEX, which held 40 paths of another lane's
# staged work -- so the merge had to become a gated, index-free operation like every other
# landing here.
# --------------------------------------------------------------------------------------------

def _fork(repo: Path) -> str:
    """A second history: one commit on a side branch touching a file `main` does not."""
    base = _head(repo)
    _run(repo, "git", "checkout", "-q", "-b", "side")
    (repo / "from_upstream.py").write_text("UPSTREAM = 1\n")
    _run(repo, "git", "add", "-A")
    _run(repo, "git", "commit", "-q", "-m", "upstream work")
    side = _head(repo)
    _run(repo, "git", "checkout", "-q", "main")
    assert _head(repo) == base
    return side


def test_a_merge_lands_one_history_with_both_parents(repo: Path):
    side = _fork(repo)
    (repo / "code.py").write_text("VALUE = 2\n")
    _run(repo, "git", "commit", "-q", "-am", "local work")
    local = _head(repo)

    sha = sl.land(repo, [], "reconcile", merge="side")

    parents = _run(repo, "git", "rev-list", "--parents", "-n", "1", sha).stdout.split()[1:]
    assert parents == [local, side], "a merge must record BOTH histories, got {}".format(parents)
    assert _run(repo, "git", "rev-list", "--count", "{}..HEAD".format(side)).stdout.strip() != "0"
    assert _run(repo, "git", "rev-list", "--count", "HEAD..{}".format(side)).stdout.strip() == "0"


def test_a_merge_puts_the_other_historys_file_on_disk(repo: Path):
    _fork(repo)
    (repo / "code.py").write_text("VALUE = 2\n")
    _run(repo, "git", "commit", "-q", "-am", "local work")

    sl.land(repo, [], "reconcile", merge="side")

    assert (repo / "from_upstream.py").read_text() == "UPSTREAM = 1\n", (
        "a merge that only moves the ref leaves the trunk's work invisible on disk, and the "
        "next `git add -A` in this tree commits its deletion")
    assert _run(repo, "git", "status", "--porcelain").stdout.strip() == ""


def test_a_merge_does_NOT_sweep_another_lanes_STAGED_work(repo: Path):
    """The defect that made `git merge` illegal here. `git merge` commits the shared index, so
    another lane's staged bytes land in a commit nobody reviewed -- and the index refresh
    afterwards would destroy them even if the commit did not."""
    side = _fork(repo)
    _run(repo, "git", "checkout", "-q", "side")
    (repo / "other_lane.txt").write_text("UPSTREAM edited this too\n")
    _run(repo, "git", "commit", "-q", "-am", "upstream touches the contested file")
    side = _head(repo)
    _run(repo, "git", "checkout", "-q", "main")

    (repo / "other_lane.txt").write_text("another lane's UNCOMMITTED staged bytes\n")
    _run(repo, "git", "add", "other_lane.txt")
    staged_before = _index_blob(repo, "other_lane.txt")
    (repo / "code.py").write_text("VALUE = 2\n")
    _run(repo, "git", "commit", "-q", "-m", "local", "--", "code.py")

    sha = sl.land(repo, [], "reconcile", merge=side)

    assert _index_blob(repo, "other_lane.txt") == staged_before, (
        "the merge overwrote another lane's STAGED entry -- those bytes are in no commit and no "
        "reflog, so they are simply gone")
    assert (repo / "other_lane.txt").read_text() == "another lane's UNCOMMITTED staged bytes\n"
    committed = _run(repo, "git", "show", "{}:other_lane.txt".format(sha)).stdout
    assert "UNCOMMITTED staged bytes" not in committed, (
        "the merge SWEPT another lane's staged work into its commit")


def test_a_merge_does_NOT_overwrite_an_unstaged_local_edit(repo: Path):
    """The `git checkout <path>` the wall forbids: uncommitted bytes with no reflog behind them."""
    _run(repo, "git", "checkout", "-q", "-b", "side")
    (repo / "other_lane.txt").write_text("upstream's version\n")
    _run(repo, "git", "commit", "-q", "-am", "upstream edits it")
    _run(repo, "git", "checkout", "-q", "main")
    (repo / "code.py").write_text("VALUE = 2\n")
    _run(repo, "git", "commit", "-q", "-am", "local work")
    (repo / "other_lane.txt").write_text("a lane's UNSAVED edit\n")

    sl.land(repo, [], "reconcile", merge="side")

    assert (repo / "other_lane.txt").read_text() == "a lane's UNSAVED edit\n", (
        "the merge destroyed an uncommitted working-tree edit")
    # The index must still have MOVED, or the merge reads as a staged revert of the trunk.
    assert _run(repo, "git", "diff", "--cached", "--name-only").stdout.strip() == "", (
        "the index was left at the old base, so `git status` shows the whole merge as a staged "
        "REVERT and the next commit undoes the other history")


def test_a_conflicting_merge_is_REFUSED_and_commits_nothing(repo: Path):
    _run(repo, "git", "checkout", "-q", "-b", "side")
    (repo / "code.py").write_text("VALUE = 'upstream'\n")
    _run(repo, "git", "commit", "-q", "-am", "upstream")
    _run(repo, "git", "checkout", "-q", "main")
    (repo / "code.py").write_text("VALUE = 'local'\n")
    _run(repo, "git", "commit", "-q", "-am", "local")
    before = _head(repo)

    with pytest.raises(sl.LandingRefused) as exc:
        sl.land(repo, [], "reconcile", merge="side")

    assert "CONFLICT" in str(exc.value)
    assert "code.py" in str(exc.value), "a conflict refusal must name what to go and read"
    assert _head(repo) == before


def test_a_merge_whose_resulting_tree_is_RED_is_refused(repo: Path):
    """The whole reason the tree is built by plumbing rather than committed by `git merge`: it
    still has to face the gate."""
    _run(repo, "git", "checkout", "-q", "-b", "side")
    (repo / "gate_verdict").write_text("red")
    _run(repo, "git", "commit", "-q", "-am", "upstream reds the gate")
    _run(repo, "git", "checkout", "-q", "main")
    (repo / "code.py").write_text("VALUE = 2\n")
    _run(repo, "git", "commit", "-q", "-am", "local work")
    before = _head(repo)

    with pytest.raises(sl.LandingRefused) as exc:
        sl.land(repo, [], "reconcile", merge="side")

    assert "GATE RED" in str(exc.value)
    assert _head(repo) == before


def test_a_merge_refuses_a_pathspec_because_it_cannot_honour_one(repo: Path):
    _fork(repo)
    (repo / "code.py").write_text("VALUE = 2\n")
    _run(repo, "git", "commit", "-q", "-am", "local work")
    with pytest.raises(sl.LandingRefused) as exc:
        sl.land(repo, ["code.py"], "reconcile", merge="side")
    assert "no pathspec" in str(exc.value)


def test_merging_an_ancestor_is_refused_rather_than_writing_an_empty_merge(repo: Path):
    base = _head(repo)
    (repo / "code.py").write_text("VALUE = 2\n")
    _run(repo, "git", "commit", "-q", "-am", "local work")
    with pytest.raises(sl.LandingRefused) as exc:
        sl.land(repo, [], "reconcile", merge=base)
    assert "already an ancestor" in str(exc.value)


def test_the_merge_receipt_names_the_second_parent_and_still_verifies(repo: Path):
    side = _fork(repo)
    (repo / "code.py").write_text("VALUE = 2\n")
    _run(repo, "git", "commit", "-q", "-am", "local work")
    sha = sl.land(repo, [], "reconcile", merge="side")
    message = _run(repo, "git", "log", "-1", "--format=%B", sha).stdout
    assert "merge-parent: {}".format(side) in message, (
        "a receipt naming one parent on a two-parent commit understates the commit's scope")
    rc, text = sl.verify(repo, sha)
    assert rc == 0, text


# ── the overlay's SOURCE, when the landing tree is a linked WORKTREE ──────────────────────────


def _worktree_pair_for_overlay(tmp_path):
    """A repo holding the machine's cache, plus a linked worktree holding a stray fragment.

    `full.json` lives only in the main worktree, exactly as the 291MB Elexon cache lives only in
    the shared tree; `sim/cache` is gitignored, so no checkout can obtain it from git."""
    main = tmp_path / "main"
    main.mkdir()
    for args in (("init", "-q", "-b", "main"), ("config", "user.email", "t@t"),
                 ("config", "user.name", "t")):
        subprocess.run(["git", *args], cwd=str(main), capture_output=True, timeout=120)
    (main / ".gitignore").write_text("sim/cache/\n")
    (main / "sim" / "cache").mkdir(parents=True)
    (main / "sim" / "cache" / "full.json").write_text('{"machine": true}')
    subprocess.run(["git", "add", "-A"], cwd=str(main), capture_output=True, timeout=120)
    subprocess.run(["git", "commit", "-qm", "base"], cwd=str(main), capture_output=True,
                   timeout=120)

    linked = tmp_path / "linked"
    add = subprocess.run(["git", "worktree", "add", "--detach", str(linked), "HEAD"],
                         cwd=str(main), capture_output=True, text=True, timeout=120)
    assert add.returncode == 0, "fixture could not build a linked worktree: " + add.stderr
    (linked / "sim" / "cache").mkdir(parents=True)
    (linked / "sim" / "cache" / "partial.json").write_text('{"stray": true}')
    return main, linked


def test_landing_from_a_worktree_overlays_the_MACHINES_cache_not_the_worktrees(tmp_path,
                                                                              monkeypatch):
    """FAIL-SILENT (R15): the gate's checkout must see the machine's data, not the landing tree's.

    THE SAME DEFECT AS `process_run_complete._machine_data_dir`, and this module had its own copy
    of it because it keeps its own `UNTRACKED_DATA_OVERLAY` and its own overlay. Landing from a
    worktree symlinked THAT worktree's `sim/cache` into the gate's checkout -- on this box, one
    of twelve cache files -- so the gate would run the suite against a subject missing the data
    and report the resulting `FileNotFoundError`s as the landing's fault. A landing tool that
    reds for a reason that has nothing to do with what is being landed is the pressure toward
    `--no-verify` this tool exists to remove.

    Every unattended seat runs in a linked worktree, so this is the ordinary path, not an edge."""
    main, linked = _worktree_pair_for_overlay(tmp_path)
    monkeypatch.setattr(sl, "UNTRACKED_DATA_OVERLAY", ("sim/cache",))

    checkout = tmp_path / "subject"
    checkout.mkdir()
    sl._overlay_untracked_data(linked, checkout)

    names = sorted(p.name for p in (checkout / "sim" / "cache").iterdir())
    assert "full.json" in names, (
        "landing from a worktree gave the gate the WORKTREE's cache, so the gate is judging a "
        "subject that has no data. Saw: {}".format(names))


def test_mutation_resolving_the_landing_overlay_from_the_landing_tree_reds(tmp_path, monkeypatch):
    """MUTATION (R15): restore the pre-fix resolution and the control above must fail.

    Otherwise `_machine_data_dir` could be reduced to `return root` and stay green on every box
    that never lands from a worktree -- which is how this survived in two modules at once."""
    main, linked = _worktree_pair_for_overlay(tmp_path)
    monkeypatch.setattr(sl, "UNTRACKED_DATA_OVERLAY", ("sim/cache",))
    monkeypatch.setattr(sl, "_machine_data_dir", lambda root: root)

    checkout = tmp_path / "subject"
    checkout.mkdir()
    sl._overlay_untracked_data(linked, checkout)

    names = sorted(p.name for p in (checkout / "sim" / "cache").iterdir())
    assert names == ["partial.json"], (
        "the pre-fix resolution no longer reproduces the defect, so the control above is not "
        "pinned by anything. Saw: {}".format(names))


def test_the_landing_overlay_falls_back_when_git_cannot_answer(tmp_path):
    """A non-repo must return `root`, not raise: the overlay's contract is that it never raises."""
    not_a_repo = tmp_path / "bare"
    not_a_repo.mkdir()
    assert sl._machine_data_dir(not_a_repo) == not_a_repo


def test_the_hook_can_re_derive_the_gated_tree_from_inside_the_extract(repo: Path, monkeypatch):
    """THE ASSUMPTION THE PAIRED SKIP RESTS ON, measured rather than reasoned about.

    `stale_copy_refusal.staged()` skips only when `git write-tree` INSIDE the extract equals the
    token this tool set. That is an empirical claim about `materialise` -- the extract is a fresh
    `git init` with the object store lent read-only, its HEAD set to the parent and the named paths
    `git add`ed -- and if it were false the skip would never fire, every landing would silently
    re-ask the question WITHOUT this landing's `--drops`, and a declared deletion would be refused
    at the only legal door. That failure is invisible from the outside: the landing still goes
    green. So the hook here reports what it sees and the test compares it to what was handed over.

    Cheap on purpose (the real hook runs a full suite): the subject is the TREE IDENTITY, not the
    gates, and a real-hook version of this would cost a full cycle to measure the same equality."""
    (repo / "tools" / "git-hooks" / "pre-commit").write_text(
        '#!/bin/sh\n'
        'echo "TOKEN=${STALE_COPY_ALREADY_GATED_TREE:-unset}"\n'
        'echo "INDEX=$(git write-tree)"\n'
        'test "$(cat gate_verdict)" = green\n')
    _run(repo, "git", "add", "-A")
    _run(repo, "git", "commit", "-q", "-m", "an observing hook")

    seen: dict[str, str] = {}
    real_run_gate = sl.run_gate

    def gate(checkout, hook_rel=sl.HOOK_REL, gated_tree=None, merge_parent=None,
             prior_green=None, label=''):
        rc, out, err = real_run_gate(checkout, hook_rel, gated_tree, merge_parent, prior_green)
        for line in out.splitlines():
            if "=" in line:
                key, _, value = line.partition("=")
                seen[key.strip()] = value.strip()
        return rc, out, err

    monkeypatch.setattr(sl, "run_gate", gate)
    (repo / "code.py").write_text("VALUE = 7\n")
    sl.land(repo, ["code.py"], "land with an observing hook")

    assert seen.get("TOKEN") not in (None, "unset"), (
        "the token never reached the hook, so the skip can never fire and every landing re-asks "
        "the stale-copy question without its --drops")
    assert seen["INDEX"] == seen["TOKEN"], (
        "the extract's index writes out as {} but the tool handed over {} -- the skip is keyed to "
        "a sha that never matches, which makes it dead code that looks alive".format(
            seen["INDEX"][:9], seen["TOKEN"][:9]))


# --------------------------------------------------------------------------------------------
# The base-moved race has TWO doors: this module's own pre-check, and git's compare-and-swap on
# `update-ref`. Only the first was classified, so the SAME race was retryable through one door
# and terminal through the other (observed 2026-09-09 02:19Z on the liveness heartbeat, gate
# GREEN, none of its attempts spent).
# --------------------------------------------------------------------------------------------

def _mover_between_precheck_and_swap(repo: Path, filename: str):
    """A writer that moves HEAD in the window `_commit_and_swap` cannot hold: after the pre-check
    read and before `update-ref`. Hooked onto `commit-tree` because that is the one command that
    runs between them. It takes NO tree lock, which is the whole point -- an ordinary `git commit`
    in another lane is not obliged to."""
    real = sl._git_text
    fired: list[str] = []

    def hooked(root, *args, **kwargs):
        out = real(root, *args, **kwargs)
        if args and args[0] == "commit-tree" and not fired:
            fired.append("yes")
            (repo / filename).write_text("a lane that does not take the tree lock\n")
            _run(repo, "git", "add", "--", filename)
            _run(repo, "git", "commit", "-q", "-m", "the mover")
        return out

    return hooked, fired


def test_gits_own_compare_and_swap_refusal_IS_the_base_moved_race_and_is_retried(
        repo: Path, monkeypatch: pytest.MonkeyPatch):
    """REACHABILITY FIRST: prove the window is real and git -- not our pre-check -- is what
    refuses, then prove the landing survives it.

    Before the fix this raised a bare `LandingRefused` out of `_git_text` ("git update-ref failed
    rc=128: fatal: cannot lock ref 'HEAD'"), which `land()`'s loop does not retry, so a green gate
    committed NOTHING and burned none of its remaining attempts."""
    hooked, fired = _mover_between_precheck_and_swap(repo, "mover.txt")
    monkeypatch.setattr(sl, "_git_text", hooked)
    (repo / "code.py").write_text("VALUE = 2\n")

    sha = sl.land(repo, ["code.py"], "land against a lane that moved HEAD mid-swap", attempts=3)

    assert fired, "the mover never ran, so this test proves nothing about the window"
    assert _head(repo) == sha
    assert _run(repo, "git", "show", sha + ":code.py").stdout == "VALUE = 2\n"
    assert (repo / "mover.txt").exists(), "the retry reverted the mover's working tree"
    assert _run(repo, "git", "cat-file", "-e", sha + ":mover.txt").returncode == 0, \
        "the mover's commit is not an ancestor of the landing -- its work was dropped"


def test_a_ref_update_that_fails_with_HEAD_UNMOVED_stays_terminal(
        repo: Path, monkeypatch: pytest.MonkeyPatch):
    """THE DISCRIMINATION, and the reason the fix re-establishes the CONDITION instead of matching
    git's wording.

    This failure carries git's exact "cannot lock ref 'HEAD'" text while HEAD has NOT moved -- a
    stale `HEAD.lock`, a full disk, a permission. Retrying that spins through every attempt and
    commits nothing, so it must be terminal. An implementation that decided by string match would
    retry it, which is precisely what this test refuses."""
    real_git = sl._git
    swaps: list[int] = []

    def failing_update_ref(root, *args, **kwargs):
        if args and args[0] == "update-ref":
            swaps.append(len(swaps) + 1)
            return subprocess.CompletedProcess(
                args=["git", *args], returncode=128, stdout=b"",
                stderr=b"fatal: cannot lock ref 'HEAD': unable to create lock file "
                       b".git/HEAD.lock: File exists\n")
        return real_git(root, *args, **kwargs)

    monkeypatch.setattr(sl, "_git", failing_update_ref)
    (repo / "code.py").write_text("VALUE = 2\n")
    before = _head(repo)

    with pytest.raises(sl.LandingRefused) as caught:
        sl.land(repo, ["code.py"], "a ref lock that is not the race", attempts=3)

    assert not isinstance(caught.value, sl.BaseMoved), (
        "a ref-update failure with HEAD UNMOVED was classified as the base-moved race, so it "
        "will be retried until the attempts run out")
    assert swaps == [1], "a non-race ref failure was retried: {} swap(s)".format(len(swaps))
    assert _head(repo) == before


# --------------------------------------------------------------------------------------------
# THE MESSAGE CHAIN (wired 2026-09-25). Until that day `commit-tree` meant `commit-msg` ran
# NOWHERE for 156 of the last 200 trunk commits, so `write_time_gate` (the REUSE record
# `CLAUDE.md` names as enforced) and `next_step_gate` (the `NEXT:` trailer) were unreachable from
# the one door the rules tell a session to use. Each control below names the defect it catches.
# --------------------------------------------------------------------------------------------

@pytest.fixture()
def witness(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Where the fixture hooks record what they saw, OUTSIDE the extract that gets `rmtree`'d."""
    w = tmp_path / "witness"
    monkeypatch.setenv("SL_TEST_WITNESS", str(w))
    return w


def test_the_message_chain_is_REACHED_by_a_landing_and_is_handed_this_commits_message(
        repo: Path, witness: Path):
    """THE DEFECT, in one line: the chain existed, the gates inside it were tested, and NOTHING
    ran them on the door that carries the traffic. A control on the gates themselves stays green
    in exactly that state -- so this one asks the production path whether it reaches them."""
    (repo / "code.py").write_text("VALUE = 2\n")

    sl.land(repo, ["code.py"], "land the code change")

    seen = witness.with_suffix(".message")
    assert seen.exists(), "the landing did not run the commit-msg chain at all"
    assert seen.read_text().startswith("land the code change"), \
        "the chain was handed something other than this commit's message: {!r}".format(
            seen.read_text()[:120])


def test_the_MESSAGE_chain_runs_BEFORE_the_expensive_one_so_a_bad_record_costs_seconds(
        repo: Path, witness: Path):
    """ORDERING, and it is worth a control because it is worth nine minutes. `pre-commit` is ~9
    minutes on this box while HEAD moves every 3.5-10, so a message refusal discovered after it
    costs the cycle AND can lose the compare-and-swap race on the re-run. Keyed to the observed
    call order, which is the property -- not to a line number in `_land_once`."""
    (repo / "code.py").write_text("VALUE = 2\n")

    sl.land(repo, ["code.py"], "land the code change")

    calls = witness.with_suffix(".calls").read_text().split()
    assert calls == ["commit-msg", "pre-commit"], \
        "the two chains ran in the order {} -- the cheap one must go first".format(calls)


def test_a_RED_message_chain_refuses_and_says_it_was_the_MESSAGE_not_a_TEST(repo: Path):
    """A refusal that does not name its reason sends the reader to the test suite, which is green,
    and the next move after that is `--no-verify`, which is a wall. The refusal must be
    self-diagnosing -- and it must commit nothing."""
    (repo / "code.py").write_text("VALUE = 2\n")
    before = _head(repo)

    with pytest.raises(sl.LandingRefused) as caught:
        sl.land(repo, ["code.py"], "a message the chain REFUSE_THIS_MESSAGE rejects")

    assert "MESSAGE GATE RED" in str(caught.value)
    assert "NOTHING here says a test failed" in str(caught.value), \
        "the refusal does not tell the reader the suite is not the subject"
    assert "REFUSE_THIS_MESSAGE" in str(caught.value), \
        "the refusal does not quote the chain's own verdict, so it names no cause"
    assert _head(repo) == before


def test_a_RED_message_chain_is_never_RETRIED_however_many_attempts_are_allowed(
        repo: Path, witness: Path):
    """The retry exists for a MOVING BASE. A message the chain rejects is rejected identically on
    every base, so retrying it spends the extract N times to reach the same refusal -- and on a
    box where the gate is slower than the commit cadence that is how a terminal refusal turns
    into an outage. (Its sibling for the test chain is
    `test_a_RED_gate_is_never_retried_however_many_attempts_are_allowed`.)"""
    (repo / "code.py").write_text("VALUE = 2\n")

    with pytest.raises(sl.LandingRefused):
        sl.land(repo, ["code.py"], "REFUSE_THIS_MESSAGE", attempts=3)

    ran = witness.with_suffix(".calls").read_text().split()
    assert ran == ["commit-msg"], \
        "a terminal message refusal was retried, or the test chain ran after it: {}".format(ran)


def test_a_missing_MESSAGE_chain_refuses_rather_than_landing_with_the_records_UNASKED(
        repo: Path):
    """The FAIL-OPEN direction, and the one this whole wiring is about. A landing that cannot run
    the message chain must refuse: returning 0 is exactly the state the tool was in before
    2026-09-25, where every landing passed a gate nobody ran."""
    (repo / "code.py").write_text("VALUE = 2\n")
    before = _head(repo)

    with pytest.raises(sl.LandingRefused, match="MESSAGE gate is UNAVAILABLE"):
        sl.run_message_gate(repo, "m", msg_hook_rel="tools/git-hooks/does-not-exist")

    (repo / "tools" / "git-hooks" / "commit-msg").unlink()
    with pytest.raises(sl.LandingRefused, match="MESSAGE gate is UNAVAILABLE"):
        sl.land(repo, ["tools/git-hooks/commit-msg"], "delete the message chain")

    assert _head(repo) == before, \
        "a landing that DELETES the message chain was judged by the tree that still had it"


def test_an_UNRUNNABLE_message_chain_refuses_too(repo: Path, monkeypatch: pytest.MonkeyPatch):
    """The branch a missing FILE cannot reach: the hook is present and `sh` will not run it (a
    kill, a timeout, a fork failure). `run_gate`'s equivalent branch was the one that decided
    whether that tool is a gate or a rubber stamp, and this chain needs its own."""
    real = sl.subprocess.run

    def refuse_to_exec(cmd, *a, **kw):
        if cmd[:1] == ["sh"] and "commit-msg" in " ".join(cmd):
            raise subprocess.TimeoutExpired(cmd=cmd, timeout=1)
        return real(cmd, *a, **kw)

    monkeypatch.setattr(sl.subprocess, "run", refuse_to_exec)
    (repo / "code.py").write_text("VALUE = 2\n")
    before = _head(repo)

    with pytest.raises(sl.LandingRefused, match="could not be EXECUTED"):
        sl.land(repo, ["code.py"], "the chain cannot be run")

    assert _head(repo) == before


def test_a_MERGE_declares_its_other_parent_to_the_chain_and_withdraws_it_before_the_test_chain(
        repo: Path, witness: Path, tmp_path: Path):
    """TWO defects in one control, and they pull in opposite directions.

    (1) `write_time_gate.staged_additions` subtracts what another parent already carried, keyed to
    `.git/MERGE_HEAD`. The extract is built by `archive`+`init`, so it has none -- and without
    one a merge landing is asked to re-justify every module the OTHER side authored and recorded.
    That is not a false positive, it is the wrong question, and its consequence was measured: a
    diverged shared checkout can only advance by merging, so the refusal wedges the checkout and
    the live hook chain goes on being a version the trunk has moved past.

    (2) The file must be GONE again before `pre-commit` runs, because `git merge` never runs
    `pre-commit` at all -- so leaving it would hand the expensive chain a state no real commit
    ever shows it, in the name of fixing the cheap one."""
    extract = tmp_path / "fake-extract"
    (extract / "tools" / "git-hooks").mkdir(parents=True)
    (extract / "tools" / "git-hooks" / "commit-msg").write_text(MSG_HOOK)
    (extract / ".git").mkdir()

    rc, _, _ = sl.run_message_gate(extract, "a merge", merge_parent="c" * 40)

    assert rc == 0
    assert witness.with_suffix(".merge_head").read_text().strip() == "c" * 40, \
        "the chain could not see which other parent this landing is merging"
    assert not (extract / ".git" / "MERGE_HEAD").exists(), \
        "MERGE_HEAD was left behind, so the expensive chain faces a state no real commit shows it"


def test_the_MERGE_declaration_is_withdrawn_even_when_the_chain_REFUSES(
        repo: Path, witness: Path, tmp_path: Path):
    """The cleanup is in a `finally` and this is the leg that says so. A refusal that leaks
    `MERGE_HEAD` would change what the NEXT attempt's expensive chain sees -- and `land()`
    retries, so that state is reachable within one call."""
    extract = tmp_path / "fake-extract-red"
    (extract / "tools" / "git-hooks").mkdir(parents=True)
    (extract / "tools" / "git-hooks" / "commit-msg").write_text(MSG_HOOK)
    (extract / ".git").mkdir()

    rc, _, _ = sl.run_message_gate(extract, "REFUSE_THIS_MESSAGE", merge_parent="d" * 40)

    assert rc == 1, "the fixture chain was supposed to refuse -- this control is vacuous otherwise"
    assert not (extract / ".git" / "MERGE_HEAD").exists()


def test_the_message_chains_own_EDITS_are_discarded_so_the_receipt_stays_the_only_claim(
        repo: Path, witness: Path):
    """The real chain's last line is `hook_gate_mark --stamp`, which EDITS the message to promote
    `pre-commit`'s record to a trailer. This door already writes a receipt whose three shas
    `--verify` re-derives from the object store; adopting the mark as well would put two
    independent claims about one gate run on one commit, one of them uncheckable. So the commit is
    made from the message the caller gave -- and the fixture chain appends a trailer precisely so
    that this control fails if the edit is ever adopted.

    Lands a `.txt`, not the fixture's `code.py`, and that is not cosmetic: this is the one control
    here that reads a FILE's text and asserts a substring of it, and a `.py` path literal in the
    same scope makes `substring_source_scan_census` grade the whole test as a control reading
    Python source as text. It is not one -- the text is a shell hook's witness in `tmp_path` -- and
    the honest fix is to stop the scope claiming a Python subject it has not got, rather than to
    freeze a row saying the detector is wrong."""
    (repo / "notes.txt").write_text("a landed note\n")

    sha = sl.land(repo, ["notes.txt"], "land the note")

    committed = _run(repo, "git", "log", "-1", "--format=%B", sha).stdout
    assert "[fixture message chain]" in witness.with_suffix(".message_after").read_text(), \
        "the fixture chain did not edit the message, so this control proves nothing"
    assert "[fixture message chain]" not in committed, \
        "the chain's edit reached the commit -- the message is no longer the caller's"
    assert sl.RECEIPT_HEADER in committed


def test_the_receipt_appended_after_the_message_gate_cannot_change_either_verdict():
    """THE GAP THIS CONTROL BOUNDS. The chain judges the AUTHOR's message; the commit carries
    `message + receipt`, because the receipt quotes the gate's own rc and cannot exist before it
    runs. That is only sound while the receipt is invisible to both gates, and "it is obviously
    invisible" is exactly the assurance this project has paid for. So the equivalence is asserted
    against the gates' OWN predicates, at a message each one REFUSES and a message each one
    passes: if the receipt format ever grows a line either parser reads, this reds instead of a
    landing being silently graded on bytes it does not carry."""
    from tools import next_step_gate, write_time_gate

    receipt = "\n\n" + sl.build_receipt("p" * 40, "t" * 40, ["tools/new_thing.py"], 0, "3 passed")
    known = {"C5_key_moment_conversion"}
    refused_msg = "advance C5_key_moment_conversion"
    passing_msg = refused_msg + "\nNEXT: none -- nothing follows\n"
    owed = ["tools/new_thing.py"]
    record = ('REUSE: tools/new_thing.py\nCLASS: CUSTOM\n'
              'INDEX: searched "new thing", "thing" -- nothing close.\n')

    # NEXT-STEP GATE: same verdict with and without the receipt, on BOTH sides of the branch.
    assert next_step_gate.verdict(refused_msg, known)[0] is False
    assert next_step_gate.verdict(refused_msg + receipt, known)[0] is False, \
        "the receipt turned a refused message into a passing one"
    assert next_step_gate.verdict(passing_msg, known)[0] is True
    assert next_step_gate.verdict(passing_msg + receipt, known)[0] is True, \
        "the receipt turned a passing message into a refused one"

    # REUSE GATE: the same, through its own pure predicate.
    rows: list[dict] = []
    assert write_time_gate.evaluate(owed, "no record here", rows)["status"] == "REJECT"
    assert write_time_gate.evaluate(owed, "no record here" + receipt, rows)["status"] == "REJECT", \
        "the receipt satisfied the REUSE gate"
    assert write_time_gate.evaluate(owed, record, rows)["status"] == "OK"
    assert write_time_gate.evaluate(owed, record + receipt, rows)["status"] == "OK", \
        "the receipt broke a valid REUSE record"

    # DIRECTOR-DOCUMENT GATE: the third gate in the chain, the same equivalence.
    from tools import director_document_gate as ddg
    changed = ["M docs/design/DIRECTOR_CANON.md"]
    marked = "fix\n\nDirector-doc: correction -- the date was wrong; the console says 10-01\n"
    assert ddg.verdict("fix" + receipt, changed)[0] is False, "the receipt satisfied the gate"
    assert ddg.verdict(marked + receipt, changed)[0] is True, "the receipt broke a valid trailer"


def test_a_REAL_merge_landing_is_the_thing_that_declares_its_other_parent(
        repo: Path, witness: Path):
    """THE PRODUCTION LEG, and its absence is this project's most reliable way to hold a green
    control over dead code: `run_message_gate` accepts `merge_parent`, its unit control proves the
    file is written, and every one of those stays green while `_land_once` passes `None`. So this
    asks the door itself -- a real `--merge` landing -- what the chain saw."""
    side = _fork(repo)
    (repo / "code.py").write_text("VALUE = 2\n")
    _run(repo, "git", "commit", "-q", "-am", "local work")

    sl.land(repo, [], "reconcile", merge="side")

    assert witness.with_suffix(".merge_head").read_text().strip() == side, \
        "the landing did not tell the message chain it was a merge, so the REUSE gate will ask " \
        "it to re-justify every module the other history authored"


def test_an_ORDINARY_landing_declares_NO_merge_parent(repo: Path, witness: Path):
    """The null control the leg above needs. A `MERGE_HEAD` written unconditionally would pass it
    while telling the REUSE gate to subtract a parent this commit has not got -- which is the
    fail-OPEN direction: additions the gate would then never see."""
    (repo / "code.py").write_text("VALUE = 2\n")

    sl.land(repo, ["code.py"], "an ordinary landing")

    assert not witness.with_suffix(".merge_head").exists(), \
        "a non-merge landing declared a merge parent, so the REUSE gate subtracts a tree it " \
        "should be comparing against"


def test_the_receipt_names_the_MESSAGE_chain_as_WELL_AS_the_test_chain(repo: Path):
    """A receipt that names one of two chains is how the next reader reaches the wrong answer this
    whole wiring was filed over -- the 2026-09-25 census read trunk receipts and concluded, RIGHTLY
    at the time, that `commit-msg` never ran at this door. Both chains ran; both are on the record.
    Descriptive, like `gate:`, so it cannot refuse a landing: the null leg is that `parse_receipt`
    still reads the same falsifiable fields and `--verify` still passes."""
    (repo / "code.py").write_text("VALUE = 2\n")

    sha = sl.land(repo, ["code.py"], "land the code change")
    message = _run(repo, "git", "log", "-1", "--format=%B", sha).stdout

    assert "gate: sh tools/git-hooks/pre-commit" in message
    assert "message-gate: sh tools/git-hooks/commit-msg (rc 0)" in message, \
        "the receipt does not say the message chain ran, so the record understates what gated it"
    assert sl.verify(repo, sha)[0] == 0, "the new line broke the receipt's own falsifiability"


# --------------------------------------------------------------------------------------------
# A LANDING NO REF HOLDS IS NOT A LANDING (2026-09-30: "landed MERGE 1918a0820", rc 0, and no
# HEAD reflog entry for it in the shared tree). The CAS proves HEAD was the new commit at the
# swap; these pin that the door asks again afterwards, and that the ask can pass.
# --------------------------------------------------------------------------------------------

def _head_reset_after_the_swap(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A lock-free writer (a `git reset`, a salvage) moving HEAD back between the ref swap and
    the post-swap refresh -- the one window the compare-and-swap cannot see. A move during the
    gate is the `BaseMoved` race above, refused before anything is written."""
    real_refresh = sl._refresh_index_for

    def refresh_then_lose_head(root, result_tree, files, sha=""):
        real_refresh(root, result_tree, files, sha=sha)
        _run(repo, "git", "update-ref", "HEAD", sha + "^")

    monkeypatch.setattr(sl, "_refresh_index_for", refresh_then_lose_head)


def test_a_landing_that_no_ref_holds_exits_non_zero_and_says_why(
        repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture):
    (repo / "code.py").write_text("VALUE = 2\n")
    before = _head(repo)
    _head_reset_after_the_swap(repo, monkeypatch)
    real_land = sl.land
    # main() lands at ROOT; route it to the scratch repo without patching ROOT, which would make
    # `_write_lock` take the live tree lock.
    monkeypatch.setattr(sl, "land", lambda _root, *a, **k: real_land(repo, *a, **k))

    rc = sl.main(["-m", "orphaned", "code.py"])

    assert rc != 0, "a commit no ref holds was reported as landed"
    err = capsys.readouterr().err
    assert "NO REF contains it" in err and "rescue/" in err, err
    assert _head(repo) == before


def test_the_no_ref_check_passes_an_ordinary_landing_and_a_detached_head_one(repo: Path):
    """The partition control: the refusal above must not be the check refusing everything."""
    (repo / "code.py").write_text("VALUE = 2\n")
    on_branch = sl.land(repo, ["code.py"], "on a branch")
    _run(repo, "git", "checkout", "-q", "--detach")
    (repo / "detached.py").write_text("VALUE = 3\n")
    detached = sl.land(repo, ["detached.py"], "on a detached HEAD")
    assert _head(repo) == detached and on_branch != detached


# --------------------------------------------------------------------------------------------
# The land-twice class (docs/staging/SEAT_FINDING_ONE_ITEM_LANDS_TWICE_AND_THE_SHARED_HEAD_
# FORKS_FROM_ORIGIN_2026-10-07.md). bb5276856 was landed on the shared checkout while it sat 97
# behind origin, stranded, and was landed again as 068928f47. The fixture's `side` branch plays
# origin: `refs/remotes/origin/main` is pointed at a commit the checkout does not contain.
# --------------------------------------------------------------------------------------------

def _origin_ahead(repo: Path) -> str:
    side = _fork(repo)
    _run(repo, "git", "update-ref", sl.UPSTREAM_REF, side)
    return side


def test_a_pathspec_landing_on_a_primary_checkout_behind_origin_is_refused(repo: Path):
    _origin_ahead(repo)
    (repo / "code.py").write_text("VALUE = 2\n")
    before = _head(repo)

    with pytest.raises(sl.BehindOrigin) as exc:
        sl.land(repo, ["code.py"], "would strand")

    assert _head(repo) == before, "a landing behind origin moved the shared branch"
    said = str(exc.value)
    assert "1 commit(s) behind origin/main" in said and "promote_worktree_landing" in said, said


def test_origin_moving_while_the_gate_runs_is_refused_at_the_swap(repo: Path, monkeypatch):
    """Reds if the behind-origin question is asked only before the gate: origin moves mid-gate
    and the landing forks the shared branch (db96ae61b, 30 Nov 21:50, one ahead two behind)."""
    real_run_gate = sl.run_gate

    def gate(checkout, hook_rel=sl.HOOK_REL, gated_tree=None, merge_parent=None,
             prior_green=None, label=''):
        result = real_run_gate(checkout, hook_rel, gated_tree, merge_parent, prior_green)
        # Origin gains a commit the checkout lacks; the working tree and HEAD are not touched.
        head = _head(repo)
        moved = _run(repo, "git", "commit-tree", head + "^{tree}", "-p", head, "-m", "upstream")
        _run(repo, "git", "update-ref", sl.UPSTREAM_REF, moved.stdout.strip())
        return result

    monkeypatch.setattr(sl, "run_gate", gate)
    (repo / "code.py").write_text("VALUE = 2\n")
    before = _head(repo)
    # Typed, so the publisher files it as `behind_origin`, which its re-arm re-asks of git.
    # MUTATION: raise plain LandingRefused at the swap -> red.
    with pytest.raises(sl.BehindOrigin) as exc:
        sl.land(repo, ["code.py"], "origin moves mid-gate")
    assert _head(repo) == before, "a landing that fell behind during its gate moved the branch"
    assert "behind origin/main" in str(exc.value)


def test_the_behind_origin_refusal_leaves_every_other_landing_route_open(repo: Path,
                                                                         tmp_path: Path):
    """The partition control: a guard that refused EVERY landing would pass the test above."""
    side = _origin_ahead(repo)
    # A linked worktree behind origin moves no shared branch; promotion re-gates it.
    wt = tmp_path / "wt"
    _run(repo, "git", "worktree", "add", "-q", "--detach", str(wt), "HEAD")
    (wt / "code.py").write_text("VALUE = 3\n")
    in_worktree = sl.land(wt, ["code.py"], "from a linked worktree")
    # A merge whose other side IS origin is the commit that closes the gap.
    merged = sl.land(repo, [], "catch up", merge=sl.UPSTREAM_REF)
    # Level with origin, an ordinary pathspec landing goes through as before.
    (repo / "code.py").write_text("VALUE = 2\n")
    level = sl.land(repo, ["code.py"], "level with origin")
    assert in_worktree and merged and level
    assert _run(repo, "git", "merge-base", "--is-ancestor", side, level).returncode == 0


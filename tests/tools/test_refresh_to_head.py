"""The defect: a rival working copy HEAD strictly supersedes had NO legal repair, so the pressure
pointed at `git checkout <path>`, which is the wall.

The danger in the fix is the mirror image -- a tool that writes HEAD over a working copy is
`git checkout` unless its refusals hold, so every test here names a way the refusals could be
useless rather than exercising the happy path twice.
"""
from __future__ import annotations

import inspect
import os
import subprocess
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

from tools import refresh_to_head as rth
from tools import stale_copy_refusal as scr
from tools.stale_copy_refusal import judge


def _run(root: Path, *args: str) -> str:
    out = subprocess.run(["git", *args], cwd=str(root), capture_output=True, text=True, check=True)
    return out.stdout


LANDED = (
    "def alpha():\n    return 1\n\n\n"
    "def freshly_landed_helper(argument):\n"
    '    """A distinctive line that appears exactly once in this file."""\n'
    "    return argument * 41 + 7\n"
)

#: A PUBLICATION WHITELIST the base already binds, so a copy that adds a key to it supplies no
#: SYMBOL. `test_a_publication_whitelist_key_is_not_a_symbol_...` owns the argument; these two exist
#: so the partition control below can reach `WHITELIST_GAIN` and prove it has not collapsed onto
#: `REFRESHABLE`, which is the neighbour it is one dict key away from.
W_LANDED = (
    "def alpha():\n    return 1\n\n\n"
    "def freshly_landed_helper(argument):\n"
    '    """A distinctive line that appears exactly once in this file."""\n'
    "    return argument * 41 + 7\n\n\n"
    "def extract():\n"
    '    return {"landed_key": 1}\n'
)

W_RIVAL_ADDS_A_KEY = (
    "def alpha():\n"
    '    """an alternative wording of exactly the same behaviour"""\n'
    "    return 1\n\n\n"
    "def extract():\n"
    '    return {"landed_key": 1, "key_bound_in_no_commit": 2}\n'
)

#: KIND A -- the shape with no legal move before this tool. Another lane wrote the same file
#: independently, worded it differently, and never pulled the landing: it supplies NO name HEAD
#: lacks, so `isolate_hunks` has nothing legitimate to select and refuses both ways round.
RIVAL_KIND_A = (
    "def alpha():\n"
    '    """an alternative wording of exactly the same behaviour, and nothing else"""\n'
    "    return 1\n"
)

#: KIND B AS THIS FILE FIRST WROTE IT, and it was MIS-SPECIFIED -- kept under its own name because
#: the correction is the finding. It was labelled "carries a name of its own, the drawn remedy
#: applies to this one", and the drawn remedy (`isolate_hunks --keep N`, then `--content`) has NO
#: legal application to it: it REPLACES `freshly_landed_helper` in a single indivisible hunk, so
#: every selection that takes `my_own_unlanded_function` also deletes landed work. That is
#: `SEAT_FINDING_THE_HOLDER_WORK_RULE_COUNTS_NAMES_SO_A_RENAMED_DRAFT_READS_AS_WORK_TO_LAND`'s
#: whole point, standing in this suite's own fixture for nine days: at the level of a symbol SET a
#: replacement and an addition are identical, so the fixture that was supposed to prove the Kind-B
#: branch was an instance of the defect instead.
RIVAL_KIND_B = (
    "def alpha():\n    return 1\n\n\n"
    "def my_own_unlanded_function():\n"
    "    return 'work that only exists in this lane and nowhere else'\n"
)

#: GENUINE HOLDER WORK, which is what `RIVAL_KIND_B` was believed to be: it ADDS and deletes
#: nothing, so `--keep` has a selection and the land-it door is the right one to be sent to.
HOLDER_APPENDS = LANDED + (
    "\n\ndef my_own_unlanded_function():\n"
    "    return 'work that only exists in this lane and nowhere else'\n"
)

#: An ORDINARY EDIT on top of the landing: it has the distinctive line, and its symbol set is
#: HEAD's exactly. Nothing is stale about it.
ORDINARY_EDIT = LANDED.replace("return argument * 41 + 7", "return argument * 41 + 8")

#: A REPLACEMENT WRITTEN ON TOP OF THE LANDING, which is the shape `--base-wins` must not touch.
#: It renames `alpha` in one indivisible hunk, so `--keep` has no selection and the verdict is
#: `REPLACEMENT` exactly as for `RIVAL_KIND_B` -- and it carries every distinctive line of the
#: landing, so the stale-copy control has NO complaint about it. The verdict is the same and the
#: clock's answer is the opposite, which is the only thing separating the flag from `git checkout`.
REPLACEMENT_ON_TOP_OF_THE_LANDING = LANDED.replace("def alpha():", "def beta():")

#: THE MIDDLE OF THE CLOCK'S THREE ANSWERS, and the one `--base-wins` must not take. It keeps ONE
#: of the landing's distinctive lines and rewords the rest under its own name, so it is a
#: REPLACEMENT by the hunk test and `predates_landing_carrying_some` by the clock: older than the
#: commit, but holding part of it, so it may be that commit edited rather than a draft that
#: preceded it. The test that uses it backdates its mtime, which is the other half of `PARTIAL`.
PARTIAL_CARRY_REPLACEMENT = (
    "def alpha():\n    return 1\n\n\n"
    "def my_own_helper(argument):\n"
    '    """this lane\'s own wording for the same thing"""\n'
    "    return argument * 41 + 7\n"
)

#: `k.py` exists for ONE leg: a copy that is stale by the clock AND still has a landable hunk. The
#: padding is load-bearing rather than decorative -- `isolate_hunks.group_opcodes` merges changes
#: within its context window, so without it the deletion of the landed helper and the addition of
#: the lane's own function group into a single hunk and the file grades `REPLACEMENT` again,
#: testing nothing. Six fillers put them in separate hunks, which is what gives `--keep` a
#: selection and this copy a door.
_FILLER = "".join("def filler_{}():\n    return {}\n\n\n".format(i, i) for i in range(6))
K_BASE = "def alpha():\n    return 1\n\n\n" + _FILLER + "def gamma():\n    return 3\n"
K_LANDED = ("def alpha():\n    return 1\n\n\n"
            "def freshly_landed_helper(argument):\n"
            '    """A distinctive line that appears exactly once in this file."""\n'
            "    return argument * 41 + 7\n\n\n" + _FILLER + "def gamma():\n    return 3\n")
#: Older than the landing (it has not one of the landing's lines) and it APPENDS its own work in a
#: hunk of its own. The clock refuses it; `isolate_hunks --keep` can still save the work.
K_STALE_BUT_LANDABLE = K_BASE + (
    "\n\ndef my_own_unlanded_function():\n"
    "    return 'work that only exists in this lane and nowhere else'\n")


# ------------------------------------------------- the API that MOVED, which is the r1 instance
#
# `SEAT_FINDING_THE_R1_COPYS_MISSING_PARTNER_IS_IN_A_SALVAGE_COMMIT_AND_HEAD_SUPERSEDED_IT_UNDER_
# NEW_NAMES_2026-09-08`, reduced to two modules and two commits. A lane drafted controls against
# `honest_point_estimate`; the landing that followed replaced that estimator with a different one
# under a different name, and renamed the controls to match. The lane's working copy survives,
# supplies names HEAD lacks, and is worth nothing: run it and every one of those names raises
# `AttributeError`. The old name still EXISTS in the first commit, which is the correction the
# finding itself is -- three documents read "absent from HEAD" as "exists nowhere" because they
# asked branches rather than `git log --all -S`.

DEP_BEFORE = (
    "def honest_point_estimate(book):\n"
    '    """the estimator the first design shipped"""\n'
    "    return sum(book) / len(book)\n"
)
DEP_AFTER = (
    "def three_way_estimate(book):\n"
    '    """the estimator that replaced it -- a different design, not a rename"""\n'
    "    return sorted(book)[len(book) // 2]\n"
)

#: The shared ancestor both sides keep. It matters that this EXISTS and that the landing MODIFIED
#: `d.py` rather than creating it: `distinctive_lines` is "what this commit ADDED", so on a file a
#: commit creates, the draft's own import line is evidence of the landing and rule 2 never fires.
#: A control file a landing creates outright is not the population either finding is about.
D_BASELINE = (
    "import dep\n\n\n"
    "def test_the_module_is_importable():\n"
    "    assert dep is not None\n"
)
#: The lane's stale working copy of the control file: written against the dead API.
DEAD_DRAFT = D_BASELINE + (
    "\n\ndef test_the_reported_maximum_is_biased_up_on_an_empty_book():\n"
    "    assert dep.honest_point_estimate([1, 2, 3]) == 2\n"
)
#: What HEAD carries for the same property, under the new name.
D_LANDED = D_BASELINE + (
    "\n\ndef test_the_three_way_estimate_recovers_a_target_that_is_really_there():\n"
    "    assert dep.three_way_estimate([1, 2, 3]) == 2\n"
)
#: The dangerous neighbour: a dead draft with ONE genuinely live name beside it. Overwriting this
#: destroys unlanded work, so the dead names must never license a write for the whole file.
DEAD_DRAFT_PLUS_LIVE = DEAD_DRAFT + (
    "\n\ndef test_a_control_that_runs_perfectly_well_today():\n"
    "    assert dep.three_way_estimate([1, 2, 3]) == 2\n"
)
#: THE FALSE POSITIVE DEADNESS CANNOT RULE OUT, appended to what HEAD landed: a lane writing the
#: control BEFORE the module it will grade. Every static and every dynamic reading of this is the
#: same as the dead draft's -- an attribute that is not there. What separates them is that the base
#: has no complaint about this copy, which is rule 2 and is why rule 2 survives the flag.
TEST_FIRST_APPEND = (
    "\n\ndef test_the_estimator_i_am_about_to_write():\n"
    "    assert dep.not_written_yet([1, 2, 3]) == 2\n"
)


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    """A real git repo. The subject is git trees, refs and a throwaway index; a fake would be
    `a fake more permissive than its subject`, which is how a fail-open goes green."""
    root = tmp_path / "r"
    root.mkdir()
    _run(root, "init", "-q", "-b", "main")
    _run(root, "config", "user.email", "t@t")
    _run(root, "config", "user.name", "t")
    (root / "m.py").write_text("def alpha():\n    return 1\n")
    (root / "notes.md").write_text("# notes\n\nprose\n")
    (root / "dep.py").write_text(DEP_BEFORE)
    (root / "d.py").write_text(D_BASELINE)
    (root / "k.py").write_text(K_BASE)
    (root / "w.py").write_text("def alpha():\n    return 1\n")
    _run(root, "add", "m.py", "notes.md", "dep.py", "d.py", "k.py", "w.py")
    _run(root, "commit", "-qm", "base")
    (root / "w.py").write_text(W_LANDED)
    (root / "m.py").write_text(LANDED)
    (root / "dep.py").write_text(DEP_AFTER)
    (root / "k.py").write_text(K_LANDED)
    # THE DRAFT'S NAMES ARE COMMITTED BY NOBODY, and that is the whole difference between this
    # class and the one `cut_of` already closed. `d.py` gains the three-way control here and never
    # held the `honest_point_estimate` one, so `git log -S` finds no deletion to attribute and the
    # lane's copy reads as holder work. Committing the draft first would make its names CUTS --
    # which the 2026-09-16 door already admits -- and the fixture would grade green with the
    # defect still in.
    (root / "d.py").write_text(D_LANDED)
    _run(root, "add", "m.py", "dep.py", "d.py", "k.py", "w.py")
    _run(root, "commit", "-qm", "lane B lands a helper, and dep's API moves under it")
    return root


# ------------------------------------------------------ the permissive branch must be REACHABLE


def test_a_kind_a_rival_copy_is_refreshed_and_the_bytes_on_disk_become_heads(repo: Path) -> None:
    """REACHABILITY FIRST. Every other test here asserts a refusal, and a tool that refuses
    EVERYTHING passes all of them while repairing none of the eight copies it was built for."""
    (repo / "m.py").write_text(RIVAL_KIND_A)
    rc, text = rth.refresh(repo, ["m.py"], "kind-a", write=True)
    assert rc == 0, text
    assert (repo / "m.py").read_text() == LANDED, (
        "the working copy was not replaced by HEAD's bytes, so the one move this tool exists to "
        "make did not happen")


def test_the_discarded_bytes_come_back_through_the_advertised_git_log_all_dash_s(repo: Path) -> None:
    """THE PRESERVATION IS THE LICENCE. If `git log --all -S` cannot find the bytes, this tool is
    `git checkout` and the refusals were decoration. Run the search, do not print it."""
    (repo / "m.py").write_text(RIVAL_KIND_A)
    rc, _ = rth.refresh(repo, ["m.py"], "kind-a", write=True)
    assert rc == 0
    probe = "an alternative wording of exactly the same behaviour"
    found = _run(repo, "log", "--all", "--format=%H", "-S", probe, "--", "m.py").split()
    assert found, "the preserved bytes are not reachable by the recovery route the tool advertises"
    assert _run(repo, "show", "{}:m.py".format(found[0])) == RIVAL_KIND_A


def test_the_preserved_commit_is_on_no_branch(repo: Path) -> None:
    """It must not enter anyone's history. A preservation that advances a branch is a landing that
    faced no gate, and that is the hook-bypass wall wearing a helpful name."""
    (repo / "m.py").write_text(RIVAL_KIND_A)
    rth.refresh(repo, ["m.py"], "kind-a", write=True)
    assert _run(repo, "rev-parse", "HEAD").strip() == _run(repo, "rev-parse", "main").strip()
    assert _run(repo, "show", "main:m.py") == LANDED
    refs = _run(repo, "for-each-ref", "--format=%(refname)").split()
    assert rth.PRESERVED_PREFIX + "kind-a" in refs


# ----------------------------------------------------------------------------- the refusals


def test_a_copy_supplying_a_name_head_lacks_is_refused_and_not_touched(repo: Path) -> None:
    """THE REFUSAL THAT STOPS THIS BEING `git checkout`. A Kind-B copy is holder work; writing
    HEAD over it destroys a lane's unlanded function, which is the exact harm the prohibition on
    `git checkout <path>` exists to prevent."""
    (repo / "m.py").write_text(HOLDER_APPENDS)
    rc, text = rth.refresh(repo, ["m.py"], "kind-b", write=True)
    assert rc == 1 and rth.SUPPLIES_NEW in text
    assert "my_own_unlanded_function" in text, "the refusal did not name what it was protecting"
    assert (repo / "m.py").read_text() == HOLDER_APPENDS, "a refused path was written anyway"
    assert "isolate_hunks" in text, "a refusal with no next move is where a bypass comes from"


def test_an_ordinary_edit_the_stale_copy_control_does_not_refuse_is_refused_here(repo: Path) -> None:
    """WITHOUT THIS LEG THE TOOL REVERTS ANYTHING. The symbol test alone passes an ordinary edit
    that only changes a value -- same names, no new ones -- and reverting that is `git checkout`."""
    (repo / "m.py").write_text(ORDINARY_EDIT)
    verdict = rth.judge_copy(repo, "m.py")
    assert verdict.state == rth.NOT_SUPERSEDED, (
        "an edit HEAD does not supersede was licensed for refresh; the tool is a revert button")
    assert not verdict.gains, "the symbol test alone cannot see this one -- that is why leg 2 exists"


#: Carries every distinctive line of the landing, declares exactly the names HEAD declares, adds
#: none, and differs from HEAD only in a value the landing never touched. So it reaches
#: `NOT_SUPERSEDED` by every leg -- which makes it the one fixture that can be aged without changing
#: its verdict, and therefore the only one that can ask both of that verdict's two sentences.
UNREMARKABLE_EDIT = LANDED.replace("    return 1\n", "    return 2\n")


def test_the_no_complaint_verdict_does_not_claim_a_reading_it_never_made(repo: Path) -> None:
    """MUTATION: drop the `unread` branch in `judge_copy`'s `NOT_SUPERSEDED` arm and this FIRES.

    THE DEFECT, and it is this tool's half of
    SEAT_FINDING_NO_RULE_IN_THE_STALE_COPY_MODULE_CAN_SEE_A_COPY_WHOSE_ONLY_LOSS_IS_A_LANDED_COMMENT
    (2026-09-24). This branch said "it does not predate the last landing there and it deletes no name.
    Refreshing it would discard an ordinary edit" -- every clause true, the sentence false. `judge`'s
    rule 1 filters comments out of its evidence set, so a copy whose ONLY loss was a six-line comment
    block landed twelve minutes earlier arrived here and was vouched for by a reading nobody had made.
    The operator acting on that sentence discards bytes.

    BOTH SENTENCES ARE ASKED OF ONE TREE, AND ASSERTED DISTINCT. A repair that printed the cautious
    text unconditionally would pass a test of the cautious text alone while destroying the tool's
    ability to say "everything I can read, I read" -- and a refusal that can never be cleared is a
    footnote, not a reading. `unread_populations` is keyed to the CLOCK, so the same bytes at two
    mtimes are the whole partition."""
    (repo / "m.py").write_text(UNREMARKABLE_EDIT)
    landed_at = scr.committed_at(repo, scr.last_commit_touching(repo, "m.py"))

    os.utime(repo / "m.py", (landed_at + 60,) * 2)
    fresh = rth.judge_copy(repo, "m.py")

    os.utime(repo / "m.py", (landed_at - 60,) * 2)
    aged = rth.judge_copy(repo, "m.py")

    assert fresh.state == aged.state == rth.NOT_SUPERSEDED, (
        "the clock moved the VERDICT, not just its wording -- this fixture no longer isolates the "
        "sentence and the assertions below are about something else: {} / {}".format(
            fresh.state, aged.state))
    assert fresh.reason != aged.reason, (
        "one sentence for both states, so the tool cannot distinguish 'no complaint' from 'the "
        "question was not asked' -- which is the defect, unrepaired")
    assert "NOT READ" in fresh.reason and "COMMENT BLOCK" in fresh.reason, (
        "rule 1b is gated on the clock and did not run for this fresh copy, and the verdict does not "
        "say so -- it is making a positive claim about prose it never read")
    assert "would discard an ordinary edit" not in fresh.reason, (
        "the verdict still asserts 'an ordinary edit' where a population went unread: that is the "
        "exact sentence the finding is about, and it is what an operator acts on")
    assert "Every reading this control has was made" in aged.reason, (
        "the honest all-clear is unreachable, so this branch can only ever caution -- a door that "
        "always hedges gets read as noise and the next lane stops reading it")
    assert "reverts no comment block" in aged.reason, (
        "the cleared verdict does not name the comment reading it now makes, so a reader cannot tell "
        "this sentence from the one that was wrong")


def test_a_suffix_with_no_symbol_reader_is_refused_rather_than_waved_through(repo: Path) -> None:
    """FAIL-CLOSED. 'Supplies nothing HEAD lacks' is UNESTABLISHED for a suffix nothing reads, and
    an unestablished precondition is a failed one -- folding it to 'no names either side' would
    make every such file eligible while looking checked.

    THE EXAMPLE MOVED OFF `.md` ON 2026-09-23 AND THE RULE DID NOT. Prose acquired a line reader
    (`stale_copy_refusal.PROSE_SUFFIXES`) because this verdict was the ONLY one `.md` and `.yaml`
    could ever get, and the census was naming this tool as the remedy for 7 of its 18 rows: an
    honest refusal that refuses everything is still a door nobody can walk through. So the state
    is still reachable and still fail-closed -- `.csv` and `.rst` carry it now -- and what changed
    is that a suffix leaves this class by GAINING A READER rather than by being excused."""
    (repo / "notes.csv").write_text("subject,count\nthis lane's rewrite,1\n")
    verdict = rth.judge_copy(repo, "notes.csv")
    assert verdict.state == rth.NO_READER
    rc, _ = rth.refresh(repo, ["notes.csv"], "data", write=True)
    assert rc == 1 and "this lane's rewrite" in (repo / "notes.csv").read_text()


def test_a_prose_copy_gets_a_verdict_the_reader_can_act_on_rather_than_no_reader(
        repo: Path) -> None:
    """THE DEFECT THIS OWNS, and it is the one the 2026-09-22 door grader measured and did not
    close. `stale_copy_refusal`'s census names THIS TOOL as the remedy for every clock-stale
    prose row, and this tool's first act was to answer `refused_no_reader` for `.md`/`.yaml` --
    by construction, and it could never answer anything else. Measured on the shared tree
    2026-09-23, before this: 7 of 18 census rows, all of them `.md` or `.yaml`.

    THE THREE ANSWERS ASSERTED TOGETHER, because the repair is faked by refusing all three with a
    prettier word. A prose copy that supplies nothing is REFRESHABLE; one that supplies a line no
    hunk can take without the revert is a REPLACEMENT that `--base-wins` enacts; and a suffix
    nothing reads is still NO_READER. Each is a different door, and `refused_no_reader` is not
    among the first two."""
    landed = "# notes\n\nprose\nthe line as minted, long enough to be evidence on its own.\n"
    (repo / "notes.md").write_text(landed)
    _run(repo, "add", "notes.md")
    _run(repo, "commit", "-qm", "the note gains a paragraph")
    (repo / "notes.md").write_text(
        landed + "\nCORRECTED: the bound is 1.09x and not 4.5x at all.\n")
    _run(repo, "add", "notes.md")
    _run(repo, "commit", "-qm", "lane B lands a correction")

    sha = _run(repo, "rev-parse", "HEAD").strip()
    landed_at = int(_run(repo, "log", "-1", "--format=%ct", sha).strip())

    (repo / "notes.md").write_text(landed)  # a pure revert: supplies nothing, drops the correction

    # THE CLOCK IS STILL THE TRIGGER, AND THIS ASSERTION IS WHY THE READER IS NOT `git checkout`.
    # Outside `READABLE` the line evidence alone would refuse an ordinary edit -- prose changes by
    # being rewritten, so "contains not one line of the landing" is not by itself a complaint.
    # With a mtime NEWER than the landing this exact copy must be refused, and only backdating it
    # makes the door open. Drop `taken_before` from `clock_judge` and this leg reds.
    assert rth.judge_copy(repo, "notes.md").state == rth.NOT_SUPERSEDED, (
        "a prose copy written AFTER the landing was judged stale on its content alone, which "
        "makes this tool `git checkout <path>` for every `.md` in the tree")

    os.utime(repo / "notes.md", (landed_at - 60, landed_at - 60))
    rival = rth.judge_copy(repo, "notes.md")
    assert rival.state == rth.REFRESHABLE, (
        "a prose copy that supplies NOTHING and drops a landed line is the exact shape this tool "
        "was built for, and it still could not say so: {} {}".format(rival.state, rival.reason))

    # The copy holds a line HEAD lacks AND drops one HEAD has, in one hunk -- so `--keep` has no
    # selection that takes the work without the revert. That is `REPLACEMENT`, and on a prose file
    # it was unreachable: the suffix gate returned before `landable_hunks` was ever asked.
    (repo / "notes.md").write_text(
        landed + "\nThe older draft of that sentence, which the correction replaced.\n")
    os.utime(repo / "notes.md", (landed_at - 60, landed_at - 60))
    replacement = rth.judge_copy(repo, "notes.md")
    assert replacement.state in (rth.REPLACEMENT, rth.SUPPLIES_NEW), (
        "a prose copy holding a line HEAD lacks got {}, so the reader is told nothing about "
        "WHICH door: {}".format(replacement.state, replacement.reason))
    assert replacement.state != rth.NO_READER


def test_a_path_the_holder_has_staged_is_refused(repo: Path) -> None:
    """A commit makes the tree from the INDEX. Refreshing the working copy under a staged revert
    leaves the revert armed and the census clean -- repaired-looking and not repaired."""
    (repo / "m.py").write_text(RIVAL_KIND_A)
    _run(repo, "add", "m.py")
    verdict = rth.judge_copy(repo, "m.py")
    assert verdict.state == rth.STAGED, (
        "a staged rival copy was treated as refreshable; the commit it feeds still reverts")


def test_a_file_head_does_not_have_is_refused(repo: Path) -> None:
    """A wholly new file is not contested and there is no HEAD version to supersede it with."""
    (repo / "brand_new.py").write_text("def novel():\n    return 'mine alone'\n")
    assert rth.judge_copy(repo, "brand_new.py").state == rth.NO_BASE


# --------------------------------------------------------------- ordering and all-or-nothing


def test_nothing_is_written_when_the_preservation_cannot_be_verified(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """THE ORDER IS THE SAFETY. Preserve, PROVE the bytes come back, then destroy. If the proof
    can fail after the write this tool is a data-loss machine with a reassuring log line."""
    (repo / "m.py").write_text(RIVAL_KIND_A)

    def _fails(*_args, **_kwargs):
        raise rth.RefreshError("the recovery route does not reach it")

    monkeypatch.setattr(rth, "verify_recoverable", _fails)
    with pytest.raises(rth.RefreshError):
        rth.refresh(repo, ["m.py"], "kind-a", write=True)
    assert (repo / "m.py").read_text() == RIVAL_KIND_A, (
        "the working copy was destroyed although the preservation was never proven recoverable")


def test_verify_refuses_a_preserved_commit_no_ref_reaches(repo: Path) -> None:
    """THE `-S` LEG, EXERCISED. `git log --all` walks REFS. A preservation commit that exists as a
    loose object and nothing points at it is unfindable by the advertised route and collectable by
    gc -- and its `git show <sha>` identity leg passes happily, so identity alone is not the check.
    Without this the second leg is a control that cannot fail."""
    (repo / "m.py").write_text(RIVAL_KIND_A)
    work = (repo / "m.py").read_bytes()
    _ref, commit = rth.preserve(repo, ["m.py"], "orphaned", "preserved")
    _run(repo, "update-ref", "-d", rth.PRESERVED_PREFIX + "orphaned")
    probe = "an alternative wording of exactly the same behaviour"
    with pytest.raises(rth.RefreshError, match="does not find"):
        rth.verify_recoverable(repo, commit, "m.py", work, probe)


def test_verify_refuses_when_the_preserved_blob_is_not_the_bytes_on_disk(repo: Path) -> None:
    """THE IDENTITY LEG. A preservation of the WRONG bytes is worse than none: the log line says
    the work is safe and the recovery hands back something else."""
    (repo / "m.py").write_text(RIVAL_KIND_A)
    _ref, commit = rth.preserve(repo, ["m.py"], "identity", "preserved")
    with pytest.raises(rth.RefreshError, match="PRESERVATION FAILED"):
        rth.verify_recoverable(repo, commit, "m.py", b"not what was on disk", None)


def test_a_readable_suffix_whose_reader_returns_nothing_still_fails_closed(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """TWO MODULES MUST AGREE AND NOTHING MAKES THEM. `READABLE` and `symbols()` both come from
    `stale_copy_refusal`, and this tool trusts their agreement: a suffix added to the first without
    a reader in the second would reach the symbol comparison with `None` on one side. Today that
    branch is unreachable -- established, not assumed -- so it is pinned as the DIVERGENCE guard it
    is, rather than deleted and re-learned the day the two lists part."""
    (repo / "m.py").write_text(RIVAL_KIND_A)
    monkeypatch.setattr(rth, "symbols", lambda text, path: None)
    verdict = rth.judge_copy(repo, "m.py")
    assert verdict.state == rth.NO_READER, (
        "an unreadable copy was licensed for refresh because one of the two lists moved")


def test_one_refused_path_stops_the_whole_run(repo: Path) -> None:
    """A lane's work is not path-shaped. Half-applying a multi-path refresh leaves a tree neither
    lane wrote, and the refusal that stopped it would be buried under a success line."""
    (repo / "m.py").write_text(RIVAL_KIND_A)
    (repo / "notes.md").write_text("# notes\n\nrewritten\n")
    rc, text = rth.refresh(repo, ["m.py", "notes.md"], "mixed", write=True)
    assert rc == 1
    assert (repo / "m.py").read_text() == RIVAL_KIND_A, "the refreshable half was applied anyway"
    assert "nothing written" in text


def test_survey_is_the_default_and_writes_nothing(repo: Path) -> None:
    """The line-level losses are what a symbol test cannot see, so they are printed BEFORE any
    byte moves. A tool whose survey mode writes has no survey mode."""
    (repo / "m.py").write_text(RIVAL_KIND_A)
    rc, text = rth.refresh(repo, ["m.py"], None, write=False)
    assert rc == 0 and "SURVEY ONLY" in text
    assert (repo / "m.py").read_text() == RIVAL_KIND_A
    assert "alternative wording" in text, (
        "the survey did not print the lines that would be discarded, so signing it off is blind")


def test_the_holders_own_index_is_not_touched_by_the_preservation(repo: Path) -> None:
    """`preserve` builds its tree through a THROWAWAY index. Writing HEAD+bytes into the real one
    would stage the preserved copy into the holder's next commit -- landing the revert this whole
    class exists to stop, out of the repair for it."""
    (repo / "m.py").write_text(RIVAL_KIND_A)
    (repo / "other.py").write_text("def unrelated():\n    return 0\n")
    _run(repo, "add", "other.py")
    before = _run(repo, "diff", "--cached", "--name-only").split()
    rth.refresh(repo, ["m.py"], "kind-a", write=True)
    assert _run(repo, "diff", "--cached", "--name-only").split() == before == ["other.py"]


def test_write_without_a_slug_is_refused(repo: Path) -> None:
    """The ref name is how a lane finds its own bytes again without already knowing the string to
    search for. An unnamed preservation is recoverable only by someone who does not need it."""
    (repo / "m.py").write_text(RIVAL_KIND_A)
    rc, text = rth.refresh(repo, ["m.py"], None, write=True)
    assert rc == 1 and "--slug" in text
    assert (repo / "m.py").read_text() == RIVAL_KIND_A


def test_every_verdict_in_the_partition_is_reachable(repo: Path) -> None:
    """ONE CONTROL OVER THE WHOLE PARTITION. Each leg above proves its own branch; this proves no
    later edit can collapse them onto one another -- a tool that answers REFUSED to every shape
    passes every refusal test in this file."""
    # `.csv` AND NOT `.md`, since 2026-09-23: prose has a line reader now, so a `.md` file can no
    # longer reach NO_READER and using one here would have quietly dropped a state from the
    # partition while the assertion below still listed it.
    (repo / "notes.csv").write_text("subject,count\nrewritten,1\n")
    (repo / "brand_new.py").write_text("def novel():\n    return 1\n")
    states = set()
    for content, state in ((RIVAL_KIND_A, rth.REFRESHABLE), (HOLDER_APPENDS, rth.SUPPLIES_NEW),
                           (RIVAL_KIND_B, rth.REPLACEMENT),
                           (ORDINARY_EDIT, rth.NOT_SUPERSEDED), (LANDED, rth.AT_HEAD)):
        (repo / "m.py").write_text(content)
        got = rth.judge_copy(repo, "m.py").state
        assert got == state, "{} was judged {}, not {}".format(state, got, state)
        states.add(got)
    states.add(rth.judge_copy(repo, "notes.csv").state)
    states.add(rth.judge_copy(repo, "brand_new.py").state)
    (repo / "d.py").write_text(DEAD_DRAFT)
    states.add(rth.judge_copy(repo, "d.py").state)
    # WHITELIST_GAIN JOINS THE PARTITION HERE AND NOT ONLY IN ITS OWN SUITE. It is a withdrawal of
    # REFRESHABLE, so the shape that reaches it is one dict key from the shape that reaches the
    # permissive branch above -- exactly the pair a later edit collapses without noticing. Both
    # must appear in `states` or this equality goes red. `w.py` and not `m.py`: the base must
    # ALREADY bind the whitelist, or adding the function to hold it supplies a symbol and the copy
    # grades SUPPLIES_NEW -- which is how the first draft of this leg passed nothing.
    (repo / "w.py").write_text(W_RIVAL_ADDS_A_KEY)
    states.add(rth.judge_copy(repo, "w.py").state)
    # PROSE_GAIN JOINS FOR THE SAME REASON AND IS ONE COMMENT BLOCK, not one dict key, from the
    # permissive branch -- `PROSE_RIVAL` is `RIVAL_KIND_A` plus two lines of writing. Both grades
    # withdraw REFRESHABLE on a population `symbols()` cannot see, so they are the pair most likely
    # to be collapsed onto each other or onto REFRESHABLE by a later edit.
    (repo / "m.py").write_text(PROSE_RIVAL)
    states.add(rth.judge_copy(repo, "m.py").state)
    assert states == {rth.REFRESHABLE, rth.SUPPLIES_NEW, rth.REPLACEMENT, rth.SUPERSEDED_DEAD,
                      rth.NOT_SUPERSEDED, rth.AT_HEAD, rth.NO_READER, rth.NO_BASE,
                      rth.WHITELIST_GAIN, rth.PROSE_GAIN}


# --------------------------------------- rule 1 asks NEVER BOUND, not merely ABSENT (2026-09-16)
#
# The defect, banked as THE_HOLDER_WORK_VERDICT_NAMED_A_FORBIDDEN_IMPORT_AS_WORK_TO_LAND: a name
# HEAD DELETED on purpose is not holder work, and reading it as holder work shut this door against
# exactly the copies the census sends here -- the census named the refresh, the refresh answered
# `refused_supplies_names_head_lacks`, and the only remaining route was the land-it door that puts
# the deletion back. Measured live on `tests/simulation/test_the_tariff_type_read_has_one_home.py`.

#: HEAD DELETED this helper on purpose -- a test that went red as designed, an import cut for a
#: measured outage. The copy still carrying it supplies a name HEAD lacks and is not holder work.
CUT_BY_HEAD = (
    "def alpha():\n    return 1\n\n\n"
    "def helper_head_deleted_on_purpose():\n    return 'the decision HEAD recorded'\n"
)


def _head_deletes_the_helper(repo: Path) -> None:
    """Bind the helper, then DELETE it in the landing HEAD now holds."""
    for text, message in ((CUT_BY_HEAD, "the helper is written"),
                          (LANDED, "the helper is deleted on purpose")):
        (repo / "m.py").write_text(text)
        _run(repo, "add", "m.py")
        _run(repo, "commit", "-qm", message)


def test_a_copy_whose_only_new_name_head_deleted_is_refreshable(repo: Path) -> None:
    """THE DOOR THE CENSUS NAMES MUST BE OPEN. This is the finding's own instance: the census sends
    a copy here precisely because its 'new' name is a re-creation of a deletion, and until this
    asked NEVER BOUND rather than ABSENT the tool refused it for being what it was sent for."""
    _head_deletes_the_helper(repo)
    (repo / "m.py").write_text(CUT_BY_HEAD)
    verdict = rth.judge_copy(repo, "m.py")
    assert verdict.state == rth.REFRESHABLE, (
        "the door the stale-copy census names for a cut is still shut: [{}] {}".format(
            verdict.state, verdict.reason))
    assert "CUT ON PURPOSE" in verdict.reason, (
        "the refresh is licensed by a deletion the reader cannot see, so the write is silent about "
        "the one fact that licenses it")


def test_a_copy_carrying_a_cut_AND_an_unlanded_name_is_still_refused(repo: Path) -> None:
    """THE DIRECTION THAT DESTROYS WORK, and the whole reason the widening is per name rather than
    per copy. This tool OVERWRITES BYTES: one genuinely new name beside the cut must still refuse,
    or the repair for losing a lane's work becomes the way it is lost."""
    _head_deletes_the_helper(repo)
    (repo / "m.py").write_text(CUT_BY_HEAD + "\n\ndef my_own_unlanded_function():\n    return 2\n")
    verdict = rth.judge_copy(repo, "m.py")
    # KEYED TO THE PROPERTY, NOT TO THE STATE STRING. This used to assert `SUPPLIES_NEW`, and the
    # copy it builds REPLACES `freshly_landed_helper`, so it is a REPLACEMENT on the 2026-09-17
    # split -- a strictly narrower refusal. Pinning the leg to the old string would have made it go
    # red for the code becoming more honest, which is backwards. What this leg is FOR is that the
    # unlanded name is never overwritten and is named on the way out; both states satisfy that and
    # `REFRESHABLE` is the one that must never appear.
    assert verdict.refused, (
        "a copy holding unlanded work was cleared for overwriting because a CUT sat beside it")
    assert verdict.gains == ("my_own_unlanded_function",), (
        "the refusal must name the unlanded work and not the cut: {}".format(verdict.gains))


# ------------------------------------------- the third and fourth states (2026-09-17)
#
# THE DEFECT, and it is one defect that two 2026-09-08 findings each saw half of. Rule 1 asked
# "does this copy supply a name the base lacks", and answered YES for three different copies that
# need three different answers: genuine unlanded work, a REPLACEMENT whose every hunk deletes
# landed work, and a DRAFT AGAINST A DEAD API that cannot run at all. Both doors were keyed to that
# one count, so they failed in the same direction on the same input -- `isolate_hunks` offered to
# land dead-API tests and `refresh_to_head` refused to discard them. The two findings BLOCKED lane
# `H_harness` for nine days, which is how `SITE4_ia_register_and_nav` and `H47_the_orientation_
# header_states_a_figure_it_computes` sat at level 0 with every control they name passing.
#
# Every test below names the way its own branch could be useless, because the permissive one of the
# four OVERWRITES A LANE'S BYTES and the restrictive ones are what stop it.


def test_a_draft_against_a_dead_api_is_refused_until_the_flag_is_typed(repo: Path) -> None:
    """THE DEFAULT MUST STAY SHUT. A lane writing the control BEFORE the module it grades produces
    a byte-identical file to this one -- the difference is intent and intent is not on disk. So
    deadness may inform a person and must never, by itself, license the write."""
    (repo / "d.py").write_text(DEAD_DRAFT)
    verdict = rth.judge_copy(repo, "d.py")
    assert verdict.state == rth.SUPERSEDED_DEAD, (
        "a draft against an API no committed tree defines was graded [{}]".format(verdict.state))
    rc, text = rth.refresh(repo, ["d.py"], "dead", write=True)
    assert rc == 1 and (repo / "d.py").read_text() == DEAD_DRAFT, (
        "the copy was overwritten without anyone typing --superseded")
    assert "--superseded" in text, "a refusal with no next move is where a bypass comes from"


def test_the_flag_actually_opens_the_door_and_heads_bytes_land_on_disk(repo: Path) -> None:
    """REACHABILITY. Every other leg here asserts a refusal, and a door that refuses even when the
    flag is typed passes all of them while repairing none of the copies it was built for -- which
    is exactly the state the r1 copy sat in: no `--content` route and no `refresh` route either."""
    (repo / "d.py").write_text(DEAD_DRAFT)
    rc, text = rth.refresh(repo, ["d.py"], "dead", write=True, superseded=True)
    assert rc == 0, text
    assert (repo / "d.py").read_text() == D_LANDED, (
        "the flag was typed and the copy was still not replaced by HEAD's bytes")
    found = _run(repo, "log", "--all", "--format=%H", "-S", "honest_point_estimate", "--",
                 "d.py").split()
    assert any(_run(repo, "show", "{}:d.py".format(sha)) == DEAD_DRAFT for sha in found), (
        "the discarded draft is not reachable by the recovery route this tool advertises")


def test_one_live_name_beside_the_dead_ones_shuts_the_door_even_with_the_flag(repo: Path) -> None:
    """THE DIRECTION THAT DESTROYS WORK. `--superseded` admits a copy whose names are ALL dead; a
    single name that runs is unlanded work, and a flag that waved the file through because most of
    it was dead would make the repair for losing a lane's work the way it is lost."""
    (repo / "d.py").write_text(DEAD_DRAFT_PLUS_LIVE)
    verdict = rth.judge_copy(repo, "d.py", superseded=True)
    assert verdict.state != rth.REFRESHABLE, (
        "a copy carrying a LIVE unlanded control was cleared for overwriting because dead drafts "
        "sat beside it: [{}]".format(verdict.state))
    assert "test_a_control_that_runs_perfectly_well_today" in verdict.gains, (
        "the refusal must name the live work it is protecting, not the dead drafts: {}".format(
            verdict.gains))


def test_the_flag_does_not_relax_the_base_must_supersede_it_rule(repo: Path) -> None:
    """RULES 2 AND 3 ARE UNTOUCHED, and without this leg `--superseded` is `git checkout` with a
    longer name. A draft against a dead API that the base has NO complaint about is an ordinary
    edit someone is mid-way through, and reverting it is the wall."""
    (repo / "d.py").write_text(D_LANDED + TEST_FIRST_APPEND)
    verdict = rth.judge_copy(repo, "d.py", superseded=True)
    assert verdict.state == rth.NOT_SUPERSEDED, (
        "the flag reverted a copy the stale-copy control has no complaint about, which is "
        "`git checkout <path>` wearing this tool's name: [{}]".format(verdict.state))


def test_the_missing_attribute_and_the_commit_that_did_bind_it_reach_the_reader(
        repo: Path) -> None:
    """THE SURFACE IS THE LICENCE, and the second half is the finding's own correction. Three
    documents called the r1 copy's missing partner non-existent because they asked branches; it was
    in a salvage commit all along and `git log --all -S` found it in one command. A reader deciding
    whether the module is worth reviving needs that commit named, and an exemption nobody can see
    is a hole."""
    (repo / "d.py").write_text(DEAD_DRAFT)
    verdict = rth.judge_copy(repo, "d.py")
    assert [(d.module, d.attr) for d in verdict.dead] == [("dep.py", "honest_point_estimate")], (
        "the verdict does not say WHICH attribute is missing from WHICH module: {}".format(
            verdict.dead))
    assert verdict.dead[0].elsewhere, (
        "the commit that DID bind the attribute was not looked up, so the reader is told the name "
        "is missing and not that it is recoverable -- which is the error the finding corrects")
    rendered = verdict.render()
    assert "honest_point_estimate" in rendered and "dep" in rendered, (
        "the dead names are not printed, so the one fact licensing the write is invisible")


def test_a_copy_whose_every_hunk_deletes_landed_work_is_not_called_holder_work(
        repo: Path) -> None:
    """THE VERDICT THAT COST MOST: it said LAND THIS, of a copy whose landing is a revert. The
    remedy it printed -- `isolate_hunks --keep N` -- has no legal selection here, because the
    addition and the deletion are ONE hunk. Naming the state is the repair; picking a side is a
    judgement neither door may make."""
    (repo / "m.py").write_text(RIVAL_KIND_B)
    verdict = rth.judge_copy(repo, "m.py")
    assert verdict.state == rth.REPLACEMENT, (
        "a copy with no landable hunk was graded [{}] and sent to a door that lands a "
        "revert".format(verdict.state))
    assert "freshly_landed_helper" in verdict.drops, (
        "the refusal must name the LANDED work the copy would delete: {}".format(verdict.drops))
    assert "isolate_hunks" not in verdict.reason, (
        "the replacement verdict still prints the `--keep` remedy, and there is no `--keep` "
        "selection here -- a remedy that cannot be performed is the pressure toward bypass")


def test_a_copy_that_appends_without_deleting_is_still_holder_work(repo: Path) -> None:
    """THE OTHER SIDE OF THE SPLIT, and the reason the clause is per HUNK and not per FILE. A
    file-level 'does it drop any landed name' test would swallow this one too and strand a lane's
    real work behind a refusal with no door -- refusing everything is not the safe direction when
    the alternative move is `git checkout`."""
    (repo / "m.py").write_text(HOLDER_APPENDS)
    verdict = rth.judge_copy(repo, "m.py")
    assert verdict.state == rth.SUPPLIES_NEW, (
        "genuine holder work was graded [{}], so the lane has no door at all".format(
            verdict.state))
    assert "isolate_hunks" in verdict.reason, "holder work must be sent to the land-it door"


def test_the_holder_work_verdict_names_a_hunk_the_landing_tool_agrees_with(repo: Path) -> None:
    """A CITED INDEX THAT THE TOOL DOES NOT AGREE WITH IS WORSE THAN NO INDEX. The verdict now
    prints which hunks `--keep` should take, and it earns that only by numbering them the way
    `isolate_hunks --survey` does -- so this asserts the selection it names actually reconstructs
    HEAD plus the unlanded work and nothing else.

    THIS LEG ASKS `reconstruct`, WHICH IS THE 0-BASED SIDE, and on its own it is the flattering
    half of the question -- it proved the cited indices agree with the internal API they came out
    of, which they did while the reader-facing ones were shifted by one for the function's whole
    life. Kept because it is still the check that the selection does not LOSE work; the numbering
    claim in the name is carried by
    `test_the_cited_hunks_are_selectable_by_the_tool_the_refusal_names` below, which types them at
    `--keep`. Feeding `landable` here needs the same `- 1` `--keep` applies, for the same reason."""
    from tools.isolate_hunks import group_opcodes, reconstruct
    from tools.stale_copy_refusal import landable_hunks

    (repo / "m.py").write_text(HOLDER_APPENDS)
    landable = landable_hunks(LANDED, HOLDER_APPENDS, "m.py")
    assert landable, "no hunk was called landable, so the cited remedy names nothing"
    assert all(str(gid) in rth.judge_copy(repo, "m.py").reason for gid in landable), (
        "the verdict cites a hunk selection the reader cannot find in `--survey`")
    base, work = LANDED.splitlines(keepends=True), HOLDER_APPENDS.splitlines(keepends=True)
    ops, groups = group_opcodes(base, work)
    built = "".join(reconstruct(base, work, ops, groups, {gid - 1 for gid in landable}))
    assert "freshly_landed_helper" in built and "my_own_unlanded_function" in built, (
        "the selection this verdict names does not build HEAD-plus-the-holder's-work, so the "
        "remedy sends a lane to a landing that loses something")


def test_the_cited_hunks_are_selectable_by_the_tool_the_refusal_names(
        repo: Path, tmp_path: Path) -> None:
    """THE INDEX IS TYPED AT `--keep`, WHICH IS THE ONLY SURFACE A READER HAS, and for the whole
    life of `landable_hunks` nothing asked it there. The sibling above fed the cited indices to
    `reconstruct` -- the 0-based internal the numbers came out of -- so it answered "do these agree
    with themselves" and passed while the refusal printed indices `--keep` rejects outright.

    The defect this names, measured on the real tree before the fix: `refresh_to_head` refused
    `simulation/premise_population.py` with *"land hunk(s) 0, 1"*, and
    `isolate_hunks --keep 0 --keep 1` answered *"REFUSED: hunk 0 does not exist (4 in this file)"*.
    A reader who dropped the impossible 0 and ran `--keep 1` alone would have landed ONE of the two
    hunks and believed they had both -- the silent half, and the worse one.

    So this runs `isolate_hunks.build` with exactly the digits the refusal prints. It reds if
    `landable_hunks` returns `gid` instead of `gid + 1`, and it reds the other way too: shift it by
    two and the selection stops reproducing the holder's work."""
    (repo / "m.py").write_text(HOLDER_APPENDS)
    verdict = rth.judge_copy(repo, "m.py")
    assert verdict.state == rth.SUPPLIES_NEW, verdict.state
    from tools.stale_copy_refusal import landable_hunks
    cited = landable_hunks(LANDED, HOLDER_APPENDS, "m.py")
    assert cited, "no hunk was called landable, so there is no cited index to type"

    # `isolate_hunks` reads the path from ITS OWN repo root, so the fixture has to be the one it
    # sees. Monkeypatching the module global is the seam -- reaching for the real tree here would
    # make the control's subject whatever the shared worktree happens to hold.
    import tools.isolate_hunks as iso
    out = tmp_path / "isolated.py"
    saved_repo, saved_head = iso._REPO, iso.head_lines
    try:
        iso._REPO = repo
        iso.head_lines = lambda path: LANDED.splitlines(keepends=True)
        rc = iso.build("m.py", [str(gid) for gid in cited], out)
    finally:
        iso._REPO, iso.head_lines = saved_repo, saved_head
    assert rc == 0, "the tool the refusal names REFUSED the selection the refusal printed"
    # AS CODE, NOT AS TEXT. The names below are `def`s in the fixture, and the isolated bytes also
    # carry the docstrings that NAME them -- so a raw `in` over the source would be satisfied by a
    # hunk that landed the prose describing the helper and not the helper, which is the same
    # flattering reading this whole test exists to close one level up.
    from tools.python_code_text import searchable
    built = searchable(out.read_text())
    assert "my_own_unlanded_function" in built, (
        "the cited selection, typed at `--keep`, did not take the holder's work -- the refusal "
        "names an index that silently lands less than it promises")
    assert "freshly_landed_helper" in built, (
        "the cited selection reverted landed work, which is the thing `--keep` exists to avoid")


# ------------------------------------------------------------------- `--base-wins`, and its edge
#
# THE STATE WITH NO EXIT. `REPLACEMENT` names a judgement and hands it to a person, which was the
# repair. But only ONE of the two answers a person can give was enactable: "the copy wins" is a
# landing, and "the base wins" is a discard that nothing legal here performed -- so a REPLACEMENT
# resolved for the base sat in the shared tree permanently, with the stale-copy door refusing every
# landing over it. `WORKER_RESULT_THE_THREE_CLEARABLE_REVERTS_ARE_GONE_AND_THE_TWO_LEFT_NEED_A_DOOR
# _THAT_ENACTS_THE_BASE_WINNING_2026-09-22` is two live files in that state.


def test_base_wins_refreshes_a_replacement_the_clock_says_predates_its_landing(repo: Path) -> None:
    """REACHABILITY FIRST, and stated against the DEFAULT in the same test. A flag that refuses
    every copy passes every refusal leg below while clearing none of the files it was built for,
    and asserting the default refusal beside it is what proves the flag is the thing that moved."""
    (repo / "m.py").write_text(RIVAL_KIND_B)
    assert rth.judge_copy(repo, "m.py").state == rth.REPLACEMENT, (
        "the fixture is not in the state the flag is about, so this proves nothing about it")
    rc, text = rth.refresh(repo, ["m.py"], "base-wins", write=True, base_wins=True)
    assert rc == 0, text
    assert (repo / "m.py").read_text() == LANDED, (
        "the REPLACEMENT was not discarded, so the state the finding calls unexitable still has "
        "no exit: {}".format(text))
    assert rth.PREDATES in text, "the verdict does not say which clock rule licensed the write"


def test_the_line_level_surface_this_branch_destroys_reaches_the_reader_and_the_probe(
        repo: Path) -> None:
    """`discarded` IS NOT DECORATION ON THIS BRANCH, and without a probe `verify_recoverable` takes
    its no-probe route and never RUNS the `git log --all -S` lookup the tool advertises. A
    preservation that is only claimed is the whole thing rule 3 exists to stop. Asserted on the
    field and not on the rendered text, because the supplied NAMES are printed beside it and would
    answer a text search for the same string -- the flattering reading.

    CORRECTION, 2026-09-24, kept beside the claim it replaces: this docstring used to say
    `discarded` IS "the input to `_probe`", and that was the defect stated as a fact. `discarded`
    is computed against `base`; `preserve` parents on HEAD unconditionally; on a checkout behind the
    trunk those are different trees and the probe was being read from the wrong one. `_probe` now
    reads HEAD directly -- see
    `test_a_probe_line_head_already_carries_fails_a_sound_preservation`. This test still holds
    because it never passes `--base`: at `base="HEAD"` the two readings coincide, which is exactly
    why a suite of default-base fixtures could not see the defect."""
    (repo / "m.py").write_text(RIVAL_KIND_B)
    verdict = rth.judge_copy(repo, "m.py", base_wins=True)
    assert verdict.state == rth.REFRESHABLE
    assert any("my_own_unlanded_function" in line for line in verdict.discarded), (
        "the lines this branch is about to destroy were not collected: {}".format(
            verdict.discarded))
    assert rth._probe(repo, "m.py", (repo / "m.py").read_bytes()) is not None, (
        "there is no probe, so the advertised recovery search is skipped and the preservation is "
        "asserted rather than verified on the branch that destroys the most")


def test_base_wins_refuses_a_copy_that_carries_SOME_of_its_landing(repo: Path) -> None:
    """THE RULE SET IS NARROWER THAN 'the control has a complaint', and the gap is this copy.
    `PARTIAL` says it holds some of the landing's own lines, so it MAY have been written on top of
    it and edited -- the clock has not established it is the older draft, only that it is older
    than the commit. Widening `BASE_WINS_RULES` to any complaint at all discards a lane's edit to
    a landed file, and every other leg here stays green while it does.

    AND IT IS STILL TRUE OF CODE AFTER 2026-09-23, when `PARTIAL` was admitted for DATA. The licence
    is `refresh_to_head.base_wins_rules`, asked here BY PATH rather than read off the raw tuple, so
    a widening applied to the wrong suffix class reds this leg instead of sliding past it."""
    (repo / "m.py").write_text(PARTIAL_CARRY_REPLACEMENT)
    os.utime(repo / "m.py", (time.time() - 99_999, time.time() - 99_999))
    loss = judge(repo, "m.py", LANDED, PARTIAL_CARRY_REPLACEMENT)
    assert loss is not None and loss.rule not in rth.base_wins_rules("m.py"), (
        "the fixture is not in the PARTIAL state, so the narrowing is not exercised: {}".format(
            None if loss is None else loss.rule))
    verdict = rth.judge_copy(repo, "m.py", base_wins=True)
    assert verdict.state == rth.REPLACEMENT, (
        "a copy carrying part of its own landing was discarded under `--base-wins`, so the flag "
        "admits any complaint rather than the clock's own two: [{}]".format(verdict.state))


def test_base_wins_still_refuses_a_replacement_the_clock_has_no_complaint_about(
        repo: Path) -> None:
    """THE LEG THAT STOPS THIS BEING `git checkout <path>`. A REPLACEMENT written ON TOP of the
    landing is an ordinary rename someone is mid-way through: same verdict, opposite clock. If the
    flag keyed on the verdict alone it would discard a lane's live work and read as correct."""
    (repo / "m.py").write_text(REPLACEMENT_ON_TOP_OF_THE_LANDING)
    verdict = rth.judge_copy(repo, "m.py", base_wins=True)
    assert verdict.state == rth.REPLACEMENT, (
        "a copy the stale-copy control has NO complaint about was cleared for overwriting under "
        "`--base-wins`, so the flag is a revert button: [{}]".format(verdict.state))
    assert "no complaint" in verdict.reason, (
        "the refusal does not say WHY the flag did not reach it, so the next reader cannot tell "
        "a missing precondition from a tool that ignores its own flag")
    rc, _ = rth.refresh(repo, ["m.py"], "base-wins", write=True, base_wins=True)
    assert rc == 1 and (repo / "m.py").read_text() == REPLACEMENT_ON_TOP_OF_THE_LANDING, (
        "a refused path was written anyway")


def test_base_wins_does_not_reach_a_stale_copy_that_still_has_a_landable_hunk(
        repo: Path) -> None:
    """THE EXCLUSION THE FINDING'S OWN PROPOSAL DID NOT MAKE, and it is the difference between
    'no door applies' and 'I prefer the base'. This copy IS older than its landing -- the same
    clock evidence that licenses the leg above -- and `isolate_hunks --keep` can lift its work out
    without the revert. Admitting it would destroy recoverable work where a route existed, which
    is the harm the prohibition on `git checkout <path>` is for."""
    (repo / "k.py").write_text(K_STALE_BUT_LANDABLE)
    plain = rth.judge_copy(repo, "k.py")
    assert plain.state == rth.SUPPLIES_NEW and rth.landable_hunks(
        K_LANDED, K_STALE_BUT_LANDABLE, "k.py"), (
        "the fixture has no landable hunk, so the exclusion this test is about is not exercised")
    verdict = rth.judge_copy(repo, "k.py", base_wins=True)
    assert verdict.state == rth.SUPPLIES_NEW, (
        "`--base-wins` discarded a copy whose work a landing door could have saved: [{}]".format(
            verdict.state))
    assert "isolate_hunks" in verdict.reason, "the door that does apply was not named"
    assert (repo / "k.py").read_text() == K_STALE_BUT_LANDABLE


#: The disclosure clause's own opening words. The two legs below are told apart by THIS and not by
#: the word "predates": a clause printed unconditionally still renders the rule name it was given,
#: so "no complaint" appears where a predates verdict would and the anti-tautology arm reads green.
_DISCLOSURE_MARK = "AND THE CLOCK DISAGREES WITH THE DOOR ABOVE"


def test_a_holder_work_grade_discloses_the_clock_that_disagrees_with_the_door_it_names(
        repo: Path) -> None:
    """MUTATION: delete the `_clock_disclosure(clock, base)` argument from `judge_copy`'s
    `SUPPLIES_NEW` return and the first arm below FIRES.

    THE DEFECT, measured on the live shared tree 2026-09-24. `SUPPLIES_NEW` prints a door --
    "land hunk(s) 1, 3, 4, 7 over HEAD" -- and until now said nothing about the clock even when
    `clock.rule` was sitting in scope at `predates_landing`. Four working copies stamped 15:02:31
    against landings at 16:30, 17:10, 17:10 and 18:24: two of them were handed that door, and
    taking it writes the older draft's bytes over the newer commit. The delivery lane's own PATH
    CHECK reads this grade and reported "differs from HEAD and reverts no landing" about a copy
    its own clock calls older, so the silence had already reached the instructions a session acts
    on before it reads any code.

    A DISCLOSURE AND NOT A RE-GRADE, WHICH IS WHY THE STATE IS ASSERTED UNCHANGED IN BOTH ARMS.
    `--keep` genuinely has a selection here, so the copy is not a REPLACEMENT and `--base-wins`
    correctly does not reach it (the test above). Re-grading would destroy work a door could have
    saved. The contradiction is real and belongs to the operator; what was wrong was that only one
    of the two controls spoke.

    TWO ARMS, AND THE SECOND IS WHAT STOPS THIS PASSING ON A SENTENCE PRINTED UNCONDITIONALLY.
    Both copies reach `SUPPLIES_NEW`; they differ ONLY in what the clock says about them. A repair
    that appended the clause to every holder-work grade would pass arm one and destroy the
    tool's ability to distinguish the two, which is the same shape as
    `test_the_no_complaint_verdict_does_not_claim_a_reading_it_never_made`."""
    (repo / "k.py").write_text(K_STALE_BUT_LANDABLE)
    (repo / "m.py").write_text(HOLDER_APPENDS)
    stale, fresh = rth.judge_copy(repo, "k.py"), rth.judge_copy(repo, "m.py")

    assert stale.state == fresh.state == rth.SUPPLIES_NEW, (
        "the two arms are not in one state, so the assertions below are a comparison of two "
        "different verdicts rather than of one verdict's two clock readings: {} / {}".format(
            stale.state, fresh.state))
    stale_rule = scr.opinion(repo, "k.py", rth.blob_at(repo, "HEAD", "k.py"),
                             K_STALE_BUT_LANDABLE, parent="HEAD").rule
    assert stale_rule.startswith(rth.PREDATES), (
        "the stale arm's clock no longer says the copy predates its landing [{}], so this "
        "fixture cannot exercise the disclosure at all".format(stale_rule))

    assert "isolate_hunks" in stale.reason and "isolate_hunks" in fresh.reason, (
        "the door is not named in both arms, so a missing disclosure below could be the door "
        "being absent rather than the clock being silent")
    assert stale_rule in stale.reason, (
        "the holder-work grade names a landing door on a copy its own clock calls the older "
        "draft, and does not say so -- the operator takes the door and reverts the landing")
    # KEYED TO THE CLAUSE'S OWN SIGNATURE, NOT TO THE WORD "predates". Written the second way this
    # leg passed a mutation that returned the disclosure UNCONDITIONALLY -- the clause then renders
    # as "the verdict on this copy is [no complaint]", which contains no such word, and the arm
    # written to catch exactly that defect went green while a sibling test caught it instead.
    assert _DISCLOSURE_MARK not in fresh.reason, (
        "the clause is printed for a copy the clock has NO complaint about, so it carries no "
        "information and the two states are indistinguishable to a reader")
    assert _DISCLOSURE_MARK in stale.reason, (
        "the stale arm carries the rule name but not the clause, so the two arms are being told "
        "apart by something other than the disclosure this test is about")


def test_the_disclosure_reaches_every_member_of_the_predates_family(repo: Path) -> None:
    """KEYED TO THE STEM, NOT TO TODAY'S THREE RULES. `predates_landing`,
    `predates_landing_by_clock` and `predates_landing_carrying_some` are one family and a fourth
    is a normal thing to add. Written against a tuple of the three, a new member would be
    silently undisclosed and nothing would go red -- the failure direction this project has paid
    for repeatedly. The live tree carries one copy of each of the three right now.

    MUTATION: narrow `_clock_disclosure`'s test from `rule.startswith(PREDATES)` to
    `rule == PREDATES` and the two non-bare members below FIRE."""
    for rule in (scr.PREDATES, scr.CLOCK, scr.PARTIAL):
        clock = SimpleNamespace(rule=rule, loss=SimpleNamespace(commit="0123456789abcdef"))
        clause = rth._clock_disclosure(clock, "origin/main")
        assert rule in clause and "012345678" in clause, (
            "[{}] is a predates-landing verdict and the grade would not disclose it".format(rule))
    for quiet in ("no complaint", "", None):
        assert rth._clock_disclosure(SimpleNamespace(rule=quiet, loss=None), "origin/main") == "", (
            "a clock with nothing to say produced a disclosure: [{}]".format(quiet))


def test_the_bytes_a_base_wins_refresh_discards_come_back_by_the_advertised_search(
        repo: Path) -> None:
    """RULE 3 IS UNCHANGED, and it has to be asserted on THIS branch rather than inferred from the
    Kind-A one: the whole point of the state is that the copy supplies names, so it destroys MORE
    than a Kind-A refresh does and the preservation matters more, not less."""
    (repo / "m.py").write_text(RIVAL_KIND_B)
    rc, _ = rth.refresh(repo, ["m.py"], "base-wins", write=True, base_wins=True)
    assert rc == 0
    probe = "work that only exists in this lane and nowhere else"
    found = _run(repo, "log", "--all", "--format=%H", "-S", probe, "--", "m.py").split()
    assert found, "the discarded work is not reachable by the route the tool advertises"
    assert _run(repo, "show", "{}:m.py".format(found[0])) == RIVAL_KIND_B


def test_the_flag_is_off_by_default_everywhere_the_tool_is_called(repo: Path) -> None:
    """A RELAXATION THAT DEFAULTS ON IS NOT A RELAXATION, it is the new behaviour. `judge_copy`
    and `refresh` are both called by other modules (`background.origin_reconcile` among them) with
    no opinion about this flag, and each must still get the refusal."""
    (repo / "m.py").write_text(RIVAL_KIND_B)
    assert rth.judge_copy(repo, "m.py").state == rth.REPLACEMENT
    rc, text = rth.refresh(repo, ["m.py"], "base-wins", write=True)
    assert rc == 1 and rth.REPLACEMENT in text
    assert (repo / "m.py").read_text() == RIVAL_KIND_B
    assert "--base-wins" not in text, (
        "the default refusal advertises the flag, so every reader of an ordinary REPLACEMENT is "
        "pointed at the one door that must stay a deliberate choice")


# ------------------------------------------- `--base-wins` on a DATA path, where it never reached
#
# THE FLAG WAS SHUT FOR THE WHOLE POPULATION IT WAS BUILT FOR, in two independent ways, and every
# leg above stayed green while it was: they are all `.py`. Measured 2026-09-23 on the three feed
# inputs of the capabilities publisher (`svt_drift_belief_grade.json` and two
# `ladder_churn_factors*.json`), which is the live instance.
#
#   1. `judge_copy`'s DATA_SUFFIXES branch returned on `supplies` several screens ABOVE the
#      `base_wins` consultation, so a `.json` path never reached the flag at all. And a JSON leaf
#      name carries its own VALUE, so a regenerated artefact -- same schema, every figure moved --
#      "supplies" every leaf it holds by construction. A stale regeneration is precisely what
#      `--base-wins` exists to discard and was the one copy that could never get to it.
#
#   2. The Python branch gates on `judge`, whose first line is
#      `Path(path).suffix not in READABLE -> None`, and READABLE is `.html/.js/.py`. `judge` is
#      STRUCTURALLY UNABLE to have a complaint about a `.json`, so gating a data path on it agrees
#      with every answer by returning None to all of them. Simply routing data paths to the same
#      gate would have restored an equally unreachable branch. The module docstring says the flag
#      "is gated on the CLOCK (`base_wins_rules`)", and `clock_judge` is the oracle that name
#      refers to -- it reads all three live files as predates_landing_by_clock /
#      predates_landing_carrying_some where `judge` reads all three as no complaint.


def _data_repo_with_a_stale_regeneration(repo: Path, carries_some: bool) -> Path:
    """A committed JSON report, then a landing that moves every value, then a working copy that
    PREDATES the landing -- the live shape. `carries_some` keeps one of the landing's own lines so
    the clock reads PARTIAL rather than CLOCK, which is the other side of the partition."""
    (repo / "report.json").write_text('{\n  "alpha": 1,\n  "beta": 2\n}\n')
    _run(repo, "add", "report.json")
    _run(repo, "commit", "-qm", "the report is first published")
    (repo / "report.json").write_text('{\n  "alpha": 10,\n  "beta": 20,\n  "gamma": 30\n}\n')
    _run(repo, "add", "report.json")
    _run(repo, "commit", "-qm", "the report is regenerated and every figure moves")
    # The rival: an OLDER run's output. Same schema, different values -- so it "supplies" leaves by
    # value alone. mtime is forced behind the landing, which is what the clock reads.
    stale = ('{\n  "alpha": 10,\n  "beta": 7\n}\n' if carries_some
             else '{\n  "alpha": 3,\n  "beta": 7\n}\n')
    (repo / "report.json").write_text(stale)
    old = time.time() - 86400
    os.utime(repo / "report.json", (old, old))
    return repo


def test_base_wins_reaches_a_DATA_replacement_the_clock_says_predates_its_landing(
        repo: Path) -> None:
    """REACHABILITY FIRST, and against the DEFAULT in the same test, exactly as the `.py` leg does.

    This is the leg that did not exist, and its absence is why the flag could be shut for every
    `.json` in the tree while the whole file above passed. Without `--base-wins` the copy must
    still be refused -- otherwise this proves the door is open, not that the flag opened it."""
    _data_repo_with_a_stale_regeneration(repo, carries_some=False)
    # THE FIXTURE'S OWN STATE, and it is `RIVAL_VALUES` and not `SUPPLIES_NEW` since 2026-09-23:
    # a stale regeneration binds no key path the base lacks, and the two used to be one verdict.
    # Asserting the narrower one is the point -- it is the state `--base-wins` has to reach for
    # the flag to mean anything for the population it was built for.
    assert rth.judge_copy(repo, "report.json").state == rth.RIVAL_VALUES, (
        "the fixture is not in the state the flag is about, so this proves nothing about it")
    verdict = rth.judge_copy(repo, "report.json", base_wins=True)
    assert verdict.state == rth.REFRESHABLE, (
        "`--base-wins` did not reach a data path the clock says predates its own landing, so the "
        "flag is still shut for the population it was built for: [{}] {}".format(
            verdict.state, verdict.reason))
    rc, text = rth.refresh(repo, ["report.json"], "base-wins-data", write=True, base_wins=True)
    assert rc == 0, text
    assert '"gamma": 30' in (repo / "report.json").read_text(), (
        "the stale regeneration was not discarded, so the base still cannot win on a data "
        "artefact: {}".format(text))
    assert rth.CLOCK in text, "the verdict does not say which clock rule licensed the write"


def test_base_wins_on_a_DATA_path_ADMITS_a_copy_that_carries_SOME_of_its_landing(
        repo: Path) -> None:
    """THE QUESTION THIS FILE LEFT OPEN ON 2026-09-23, NOW MEASURED AND ANSWERED THE OTHER WAY.

    The version of this test it replaces asserted the opposite and said why: `BASE_WINS_RULES` was
    deliberately NOT widened to PARTIAL for data, because whether "carries some of the landing's
    distinctive lines" means anything about a document where a line is a VALUE and not a statement
    was a real question, and answering it silently inside a door that DISCARDS bytes is how a
    lane's work gets destroyed. It was filed rather than assumed. It has now been measured -- see
    `refresh_to_head.base_wins_rules` for the numbers and the pre-registration that fixed them
    before the answer was known -- and the carry is coincidence: on the two live files this was
    commissioned for, 57 of 57 and 1032 of 1060 carried lines appear verbatim in a sibling report
    that cannot have been derived from the landing. The prediction is kept beside the result rather
    than the test quietly flipped.

    THE CLOCK GUARD IS WHAT THIS DOES NOT RELAX, and `test_base_wins_on_a_DATA_path_still_refuses_
    a_copy_the_clock_has_NO_complaint_about` is the leg that says so."""
    _data_repo_with_a_stale_regeneration(repo, carries_some=True)
    head_text = _run(repo, "show", "HEAD:report.json")
    work_text = (repo / "report.json").read_text()
    clock = scr.clock_judge(repo, "report.json", head_text, work_text)
    assert clock is not None and clock.rule == scr.PARTIAL, (
        "the fixture is not in the PARTIAL state, so the widening this test is about is not "
        "exercised at all: {}".format(None if clock is None else clock.rule))
    assert scr.PARTIAL not in rth.base_wins_rules("m.py"), (
        "PARTIAL was admitted for CODE too, where a distinctive line is a statement and a share is "
        "evidence of derivation -- the measurement licenses this for data and for nothing else")
    verdict = rth.judge_copy(repo, "report.json", base_wins=True)
    assert verdict.state == rth.REFRESHABLE, (
        "a data copy the clock says predates its own landing, whose entire carry is the figures "
        "that did not move, is still refused -- so the two `ladder_churn_factors` copies this was "
        "commissioned for cannot be cleared: [{}] {}".format(verdict.state, verdict.reason))
    assert scr.PARTIAL in verdict.reason, (
        "the verdict does not name the clock rule that licensed the write, so a reader cannot tell "
        "which of the three admitted it: {}".format(verdict.reason))


def test_base_wins_on_a_DATA_path_still_refuses_a_copy_the_clock_has_NO_complaint_about(
        repo: Path) -> None:
    """THE LEG THAT STOPS THE WIDENING ABOVE BEING `git checkout <path>` FOR EVERY `.json`.

    Admitting PARTIAL removes one vouch; it must not remove the clock. This copy is a regeneration
    written AFTER its landing -- an ordinary edit someone is mid-way through, same leaf arithmetic,
    opposite clock -- and if the flag keyed on the suffix rather than on `taken_before` it would
    discard live work and read as correct."""
    _data_repo_with_a_stale_regeneration(repo, carries_some=True)
    now = time.time()
    os.utime(repo / "report.json", (now, now))  # NEWER than the landing: the clock says nothing
    head_text = _run(repo, "show", "HEAD:report.json")
    work_text = (repo / "report.json").read_text()
    assert scr.clock_judge(repo, "report.json", head_text, work_text) is None, (
        "the clock still complains about a copy newer than its landing, so this fixture cannot "
        "show that the clock is what the flag rests on")
    verdict = rth.judge_copy(repo, "report.json", base_wins=True)
    assert verdict.state == rth.RIVAL_VALUES, (
        "a data copy the clock has NO complaint about was discarded under `--base-wins`, so "
        "widening the rule set turned the flag into a revert button for any stale-looking JSON: "
        "[{}]".format(verdict.state))
    assert "no complaint" in verdict.reason, (
        "the refusal does not say WHY the flag did not reach it, so the operator cannot tell a "
        "missing precondition from a tool ignoring its own flag: {}".format(verdict.reason))


def test_no_caller_in_this_module_asks_the_oracle_that_is_BLIND_to_the_suffix_it_holds(
        repo: Path) -> None:
    """THE ORDERING INVARIANT NOTHING PINNED, and it is the second defect of 2026-09-23 wearing a
    later date.

    `judge` opens with `Path(path).suffix not in READABLE -> None`, so it is STRUCTURALLY UNABLE to
    have a complaint about a `.json` -- and a field unable to answer a question agrees with every
    answer to it. `judge_copy`'s `judge` calls were safe for data ONLY because the `DATA_SUFFIXES`
    branch returned several screens above them. That is an ordering fact about one function, not a
    guard: move the branch, or add a suffix to `DATA_SUFFIXES` without moving it, and the blindness
    comes back silently -- exactly as it arrived the first time.

    THE SPY MOVED TO THE ORACLE ITSELF (2026-09-23) AND THE PROPERTY DID NOT. `judge_copy` no
    longer imports `judge` at all: it asks `scr.opinion`, whose suffix dispatch is
    `scr.judgement_for` -- the same one `violations()` uses, called rather than re-cut, which is
    what removed the second copy of this conditional that got it wrong in the first place. Watching
    `rth.judge` after that change would be watching a name nothing binds, and a spy on a name
    nobody calls records zero calls and passes this test *perfectly* however blind the tool got.
    So the subject is `scr.judge`, which is the thing the claim is actually about and is reachable
    from whichever caller routes to it.

    A SPY AND NOT AN AST READ, because the claim is about which calls RUN and a source scan would
    grade a call in dead code the same as one on the live path. And the spy is PROVEN ABLE TO FIRE
    on the `.py` fixture in this same test, because a spy that records nothing satisfies a
    zero-calls assertion perfectly while measuring nothing at all."""
    seen: list[str] = []
    real = scr.judge

    def spy(root, path, head_text, new_text, parent="HEAD"):
        seen.append(path)
        return real(root, path, head_text, new_text, parent=parent)

    _data_repo_with_a_stale_regeneration(repo, carries_some=True)
    (repo / "m.py").write_text(RIVAL_KIND_B)
    scr.judge = spy
    try:
        # Every `.json` state that reaches a decision: the flag off, the flag on, and the
        # leaf-subset branch with nothing supplied. One state per door the data branch has.
        rth.judge_copy(repo, "report.json")
        rth.judge_copy(repo, "report.json", base_wins=True)
        data_calls = list(seen)
        rth.judge_copy(repo, "m.py", base_wins=True)
        code_calls = seen[len(data_calls):]
    finally:
        scr.judge = real
    assert code_calls, (
        "the spy recorded NOTHING even on a `.py` copy, so it is not on the path it claims to "
        "watch and the zero-calls assertion below would pass however blind the tool got")
    assert not data_calls, (
        "`judge_copy` asked `judge` about {}, and `judge` returns None for every suffix outside "
        "READABLE ({}) -- so that gate agrees with every answer and whatever it guards is "
        "unreachable. Route the data path to `clock_judge`.".format(
            data_calls, "/".join(scr.READABLE)))


def test_base_wins_on_a_DATA_path_is_not_gated_on_an_oracle_that_cannot_ANSWER(repo: Path) -> None:
    """THE SECOND DEFECT, named directly, because fixing only the first restores an equally dead
    branch and every other leg here would still pass.

    `judge` returns None for a `.json` by construction -- `.json` is not in READABLE. A field
    structurally unable to answer a question agrees with every answer to it, so a `--base-wins`
    gated on `judge` refuses every data path no matter what the clock says. This asserts the two
    oracles actually DISAGREE on the fixture, which is what makes the choice between them
    load-bearing rather than cosmetic."""
    _data_repo_with_a_stale_regeneration(repo, carries_some=False)
    head_text = _run(repo, "show", "HEAD:report.json")
    work_text = (repo / "report.json").read_text()
    assert scr.judge(repo, "report.json", head_text, work_text) is None, (
        "`judge` now has a complaint about a data path; if READABLE has grown to include `.json` "
        "this test's premise is gone and the gate choice should be revisited, not this assertion "
        "relaxed")
    clock = scr.clock_judge(repo, "report.json", head_text, work_text)
    assert clock is not None and clock.rule in rth.BASE_WINS_RULES, (
        "the clock does not complain about the fixture either, so this file proves nothing about "
        "which oracle the gate should ask: {}".format(clock))


# ------------------------- the probe's tree is the PARENT's, not the judgement base's (2026-09-24)


def test_a_probe_line_head_already_carries_fails_a_sound_preservation(repo: Path) -> None:
    """THE DEFECT: `_probe` read `verdict.discarded`, which `judge_copy` computes against `base` --
    and `preserve` parents its commit on HEAD, unconditionally. On the exact tree `--base` exists
    for (a checkout BEHIND the trunk) those are different trees, so the probe could be a line the
    trunk dropped and HEAD still carries. `git log -S` reports a commit only where the probe's
    occurrence COUNT CHANGED against the parent; count 1 on both sides is no change, so the search
    finds nothing and `verify_recoverable` calls a correct preservation FAILED.

    The failure is the flattering shape: nothing is destroyed, nothing moves, and the refusal reads
    exactly like the safety catch doing its job. On the shared tree 2026-09-24 it was the whole
    reason three of the five blocking residue paths had no working door.

    WHAT THIS ASSERTS IN ORDER, because each leg alone has a way of passing while the bug lives:
      1. the probe the OLD wiring would pick IS present at HEAD -- otherwise the fixture does not
         reproduce the shape and everything below is vacuous;
      2. `verify_recoverable` handed that probe RAISES -- the defect, demonstrated, not described;
      3. the new `_probe` picks a line HEAD does NOT have;
      4. the same preservation, same commit, same bytes, VERIFIES with it.

    Leg 2 is what makes leg 4 evidence rather than a happy path run twice: without it, a `_probe`
    that returned `None` for everything would satisfy 3 and 4 and switch the `-S` leg off entirely,
    which is the fail-open this tool cannot afford."""
    a = "def alpha():\n    return 1\n"
    # LONGER than the lane's own line, because `_probe` picks `max(..., key=len)`. If the trunk-
    # dropped line were the shorter of the two the old wiring would pick the other one by accident
    # and the fixture would go green with the defect untouched.
    trunk_dropped = (
        "    THE_LINE_THE_TRUNK_LATER_DROPPED = 'and this checkout, being behind, still has it'\n")
    lane_own = "    my_own_unlanded_line = 'shorter'\n"

    (repo / "m.py").write_text(a + trunk_dropped)
    _run(repo, "add", "m.py")
    _run(repo, "commit", "-qm", "the line lands, and this commit is what HEAD stays at")

    # The trunk moves PAST this checkout and rewords that line away. `--base trunk` is the whole
    # point of the flag: HEAD is itself a stale base, so it cannot be the judge.
    _run(repo, "checkout", "-q", "-b", "trunk")
    (repo / "m.py").write_text(a + "    RENAMED = 'the trunk wording'\n")
    _run(repo, "add", "m.py")
    _run(repo, "commit", "-qm", "the trunk rewords it")
    _run(repo, "checkout", "-q", "main")

    work = (a + trunk_dropped + lane_own).encode()
    (repo / "m.py").write_bytes(work)

    verdict = rth.judge_copy(repo, "m.py", base="trunk")
    head_text = rth._blob_bytes(repo, "HEAD", "m.py").decode()
    stale_probe = max((ln for ln in verdict.discarded if not rth._trivial(ln)), key=len)
    assert stale_probe in head_text, (
        "the fixture does not reproduce the shape -- the base-relative probe is NOT a line HEAD "
        "carries, so `git log -S` would find the preservation and there is no defect to close")

    ref, commit = rth.preserve(repo, ["m.py"], "probe-tree", "preserved")
    assert _run(repo, "rev-parse", commit + "^").strip() == _run(repo, "rev-parse", "HEAD").strip()

    with pytest.raises(rth.RefreshError, match="PRESERVATION FAILED"):
        rth.verify_recoverable(repo, commit, "m.py", work, stale_probe)

    probe = rth._probe(repo, "m.py", work)
    assert probe is not None, (
        "`_probe` returned None on a copy that genuinely adds a line against HEAD -- that silences "
        "the `-S` leg altogether, which is the fail-open, not the repair")
    assert probe not in head_text, (
        "the repaired probe is STILL a line HEAD carries, so `git log -S` cannot report the "
        "preserved commit and nothing is fixed: {!r}".format(probe))
    route = rth.verify_recoverable(repo, commit, "m.py", work, probe)
    assert commit[:9] in _run(repo, "log", "--all", "--format=%H", "-S", probe, "--", "m.py")
    assert "git log --all -S" in route and ref


def test_a_moved_line_is_not_a_probe_because_its_count_does_not_change(repo: Path) -> None:
    """THE DEFECT (2026-11-13, shared tree, background/origin_reconcile.py): the copy MOVED a long
    line into a new helper. difflib calls it added, `-S` sees one occurrence on both sides of the
    edge, so the longest-line probe found nothing and a sound preservation was refused. Leg 2 shows
    the old pick fails; leg 3 shows the new pick is searchable and still not None (fail-open)."""
    moved = "    result = compute_the_long_thing_from_the_original_place(argument)\n"
    tail = "\n\ndef beta():\n    return 2\n"
    (repo / "m.py").write_text("def alpha():\n    x = 1\n" + moved + "    return result\n" + tail)
    _run(repo, "add", "m.py")
    _run(repo, "commit", "-qm", "the line sits in alpha")
    work = ("def alpha():\n    x = 1\n    return _helper(1)\n" + tail
            + "\n\ndef _helper(argument):\n" + moved + "    return result\n").encode()
    (repo / "m.py").write_bytes(work)

    head_text = rth._blob_bytes(repo, "HEAD", "m.py").decode()
    old_pick = max((ln for ln in rth._discarded_lines(head_text, work.decode())
                    if not rth._trivial(ln)), key=len)
    assert old_pick == moved.strip(), "fixture no longer makes the moved line the longest '+' line"

    _ref, commit = rth.preserve(repo, ["m.py"], "moved-line", "preserved")
    with pytest.raises(rth.RefreshError, match="PRESERVATION FAILED"):
        rth.verify_recoverable(repo, commit, "m.py", work, old_pick)

    probe = rth._probe(repo, "m.py", work)
    assert probe is not None and probe != old_pick, probe
    assert "git log --all -S" in rth.verify_recoverable(repo, commit, "m.py", work, probe)



def test_a_taken_slug_is_reused_for_the_same_bytes_and_refused_for_different_ones(
        repo: Path) -> None:
    """THE DEFECT (2026-11-13, shared tree): a rerun under the 22:24Z slug moved its ref onto a
    commit holding HEAD's bytes, leaving the draft reachable from nothing until it was re-pinned
    by hand. The partition is three answers -- create, reuse, refuse -- and all three are taken
    here before any is graded, so a preserve that refuses every existing slug cannot pass."""
    (repo / "m.py").write_text(RIVAL_KIND_A)
    ref, first = rth.preserve(repo, ["m.py"], "taken", "preserved")
    _ref, again = rth.preserve(repo, ["m.py"], "taken", "preserved")
    assert again == first, "the same bytes under the same slug must reuse the commit, not refuse"

    (repo / "m.py").write_text(LANDED + "\n# a different draft\n")
    with pytest.raises(rth.RefreshError, match="already exists and preserves different bytes"):
        rth.preserve(repo, ["m.py"], "taken", "preserved")
    assert _run(repo, "rev-parse", ref).strip() == first, "the refused run still moved the ref"
    assert _run(repo, "show", "{}:m.py".format(ref)) == RIVAL_KIND_A


def test_a_refused_slug_writes_nothing_to_disk_through_the_cli_path(repo: Path, capsys) -> None:
    """The refusal must come from the SLUG: RIVAL_KIND_A is a copy this tool refreshes on a fresh
    slug (the reachability test above), so a 1 here is the taken slug and nothing else."""
    (repo / "m.py").write_text(LANDED + "\n# an earlier draft, already preserved\n")
    rth.preserve(repo, ["m.py"], "taken", "an earlier, different preservation")
    (repo / "m.py").write_text(RIVAL_KIND_A)
    capsys.readouterr()
    assert rth.main(["--root", str(repo), "--write", "--slug", "taken", "m.py"]) == 1
    # The recoverability check downstream also refuses this input: only the slug's own reason
    # proves the slug refused it.
    out = capsys.readouterr()
    assert "already exists and preserves different bytes" in out.out + out.err
    assert (repo / "m.py").read_text() == RIVAL_KIND_A, "HEAD's bytes landed over the draft"
    assert rth.main(["--root", str(repo), "--write", "--slug", "fresh", "m.py"]) == 0


# ------------------------------------- the STAGED state had no exit at all (`--staged-too`, 2026-09-22)
#
# The defect, measured live: `site/test_the_baseline_comparison_reaches_the_reader.py` and
# `site/test_the_selection_legs_bias_size_reaches_the_reader.py` sat in the shared tree as older
# drafts that were ALSO STAGED. The site lane was red for every lane in the tree, and no door
# reached them -- `isolate_hunks` separates by author not by age, `surgical_land --content` would
# have landed the revert, and this tool returned STAGED before the judgement ran, so no flag could
# reach the copy either. The refusal's own reasoning names the missing half: a commit makes the
# tree from the INDEX, so the repair has to write the index too.


def test_staged_too_clears_the_index_entry_as_well_as_the_working_copy(repo: Path) -> None:
    """REACHABILITY FIRST for this branch: everything else here asserts a refusal, and a flag that
    opens nothing passes all of them while the two wedged files stay wedged."""
    (repo / "m.py").write_text(RIVAL_KIND_A)
    _run(repo, "add", "m.py")
    assert _run(repo, "rev-parse", ":m.py").strip() != _run(repo, "rev-parse", "HEAD:m.py").strip(), (
        "the fixture has no staged revert, so this proves nothing about the state the flag is for")
    rc, text = rth.refresh(repo, ["m.py"], "staged-too", write=True, staged_too=True)
    assert rc == 0, text
    assert (repo / "m.py").read_text() == LANDED
    assert _run(repo, "rev-parse", ":m.py").strip() == _run(repo, "rev-parse", "HEAD:m.py").strip(), (
        "the working copy was refreshed and the INDEX still holds the rival, which is exactly the "
        "repaired-looking-but-not-repaired state the STAGED refusal exists to prevent")


def test_the_commit_that_index_would_make_no_longer_carries_the_revert(repo: Path) -> None:
    """THE PROPERTY, NOT THE BLOB ID. The STAGED refusal's claim is about a COMMIT -- `a commit from
    that index makes the tree from the INDEX copy`. So make one and read what it carries."""
    (repo / "m.py").write_text(RIVAL_KIND_A)
    _run(repo, "add", "m.py")
    rc, text = rth.refresh(repo, ["m.py"], "staged-too", write=True, staged_too=True)
    assert rc == 0, text
    # `--allow-empty` because the repaired index has nothing left to commit -- which is the point,
    # and it keeps the leg readable under the mutation where the index is NOT cleared and the
    # commit is a real one carrying the revert.
    _run(repo, "commit", "-q", "--allow-empty", "-m", "whatever this index held")
    assert _run(repo, "show", "HEAD:m.py") == LANDED, (
        "a commit taken straight after the refresh put the older draft back, so the refresh cleared "
        "the census and not the defect")


def test_staged_too_refuses_when_the_index_and_the_worktree_are_different_rivals(repo: Path) -> None:
    """ONE PRESERVATION, ONE JUDGEMENT, ONE SET OF BYTES. When the two disagree there are two
    rivals and only the working one has been read; discarding the other is a write nothing judged."""
    (repo / "m.py").write_text(RIVAL_KIND_A)
    _run(repo, "add", "m.py")
    (repo / "m.py").write_text(RIVAL_KIND_A + "\n\n# a later thought, in the worktree only\n")
    verdict = rth.judge_copy(repo, "m.py", staged_too=True)
    assert verdict.state == rth.STAGED_DISAGREES, (
        "the index copy and the working copy are different bytes and the flag judged them as one")
    rc, _ = rth.refresh(repo, ["m.py"], "staged-too", write=True, staged_too=True)
    assert rc == 1
    assert _run(repo, "rev-parse", ":m.py").strip() != _run(repo, "rev-parse", "HEAD:m.py").strip(), (
        "the index entry was cleared under a refusal")


def test_staged_too_relaxes_the_staged_state_and_not_one_other_rule(repo: Path) -> None:
    """THE FLAG IS NOT A WIDENING. A staged copy that SUPPLIES a name HEAD lacks is holder work
    whether it is staged or not, and the flag must leave every such copy exactly where it was."""
    (repo / "m.py").write_text(HOLDER_APPENDS)
    _run(repo, "add", "m.py")
    assert rth.judge_copy(repo, "m.py", staged_too=True).state == rth.SUPPLIES_NEW, (
        "the flag walked a staged copy past rule 1, so it is a licence to discard holder work")
    (repo / "m.py").write_text(ORDINARY_EDIT)
    _run(repo, "add", "m.py")
    assert rth.judge_copy(repo, "m.py", staged_too=True).state == rth.NOT_SUPERSEDED, (
        "the flag walked a staged ORDINARY EDIT through, which is `git checkout <path>` with a "
        "longer name")


def test_the_staged_partition_stays_three_distinct_answers(repo: Path) -> None:
    """ONE CONTROL OVER THE WHOLE STAGED PARTITION, so no later edit can collapse the three onto
    one another -- the shape that makes every refusal test above pass with the door welded shut."""
    states = []
    (repo / "m.py").write_text(RIVAL_KIND_A)
    _run(repo, "add", "m.py")
    states.append(rth.judge_copy(repo, "m.py").state)                      # flag off
    states.append(rth.judge_copy(repo, "m.py", staged_too=True).state)     # flag on, agreeing
    (repo / "m.py").write_text(RIVAL_KIND_A + "\n\n# worktree only\n")
    states.append(rth.judge_copy(repo, "m.py", staged_too=True).state)     # flag on, disagreeing
    assert states == [rth.STAGED, rth.REFRESHABLE, rth.STAGED_DISAGREES], (
        "the three staged answers are not three: {}".format(states))


def test_the_staged_refusal_names_the_door_out_of_it(repo: Path) -> None:
    """A REFUSAL WITH NO EXIT IS A WEDGE. This one had none for two files for a day, and the reason
    it stayed invisible is that the refusal read like a complete answer."""
    (repo / "m.py").write_text(RIVAL_KIND_A)
    _run(repo, "add", "m.py")
    assert "--staged-too" in rth.judge_copy(repo, "m.py").reason, (
        "a reader hitting this refusal is told the copy is unreachable and not that a door exists")


def test_staged_too_is_off_by_default_in_refresh_and_in_judge(repo: Path) -> None:
    """`background.origin_reconcile` and every other caller pass no opinion, and each must still
    get the refusal -- a relaxation that defaults on is the new behaviour, not a relaxation."""
    (repo / "m.py").write_text(RIVAL_KIND_A)
    _run(repo, "add", "m.py")
    assert rth.judge_copy(repo, "m.py").state == rth.STAGED
    rc, text = rth.refresh(repo, ["m.py"], "staged-too", write=True)
    assert rc == 1 and rth.STAGED in text
    assert (repo / "m.py").read_text() == RIVAL_KIND_A
    assert _run(repo, "rev-parse", ":m.py").strip() != _run(repo, "rev-parse", "HEAD:m.py").strip()


# ------------- "it deletes no name" was false one population to the left (2026-09-24)
#
# The defect, banked as SEAT_FINDING_THE_SAME_KEY_IS_NOT_A_SYMBOL_BLIND_SPOT_NOW_REFUSES_TO_CLEAN_A_
# REVERT_IT_ONCE_OFFERED_TO_CREATE_2026-09-24 (`db1c8460e`): this door's two `NOT_SUPERSEDED`
# sentences both asserted "it deletes no name", and `judge` reads SYMBOLS -- so a copy deleting two
# entries from a publication whitelist satisfied every word of a claim that was false of the
# artefact. Live instance while it was written: `saas/reporting/annual_report.py`, dropping
# `gas_shape_provider_by_customer` and `gas_shape_refusals`.
#
# WHY THE REPAIR IS A SENTENCE HERE AND NOT A `judge` LOSS FOR THIS SHAPE. That copy also supplies
# six comment lines the base lacks. ANY loss makes this door answer `REFRESHABLE`, and
# `background.origin_reconcile` acts on that grade with nobody reading the discard list -- so
# turning this into a verdict would have had a daemon destroy the writing on the first application.
# `stale_copy_refusal.judge`'s KEY_SUBSET leg owns the copies that supply nothing at all; this owns
# the ones where the honest answer is a refusal that says what it found.

#: DROPS a key the base binds, and writes prose the base lacks -- so `judge` is silent by design and
#: this door is the only thing standing between the copy and a claim that it deletes no name.
W_RIVAL_DROPS_A_KEY = (
    "def alpha():\n    return 1\n\n\n"
    "def freshly_landed_helper(argument):\n"
    '    """A distinctive line that appears exactly once in this file."""\n'
    "    return argument * 41 + 7\n\n\n"
    "# WHY THE KEY IS GOING: a line of writing that exists in no commit anywhere.\n"
    "def extract():\n"
    "    return {}\n"
)


def test_a_copy_deleting_a_whitelist_key_is_not_told_it_deletes_no_name(repo: Path) -> None:
    """THE FALSE SENTENCE ITSELF. Three true clauses making one untrue claim, for the second time in
    this module -- the first was prose, this is a dict key, and both were reported to an operator
    about to discard bytes.

    The verdict STAYS a refusal: the repair is what the refusal says, not which state it reaches.
    A copy supplying prose is not one the base supersedes, and flipping it to `REFRESHABLE` would
    hand `origin_reconcile` a licence to overwrite the writing."""
    (repo / "w.py").write_text(W_RIVAL_DROPS_A_KEY)
    verdict = rth.judge_copy(repo, "w.py")

    assert verdict.state == rth.NOT_SUPERSEDED, (
        "the key reading has turned a refusal into a grade that lets a daemon overwrite this "
        "copy: {} -- {}".format(verdict.state, verdict.reason))
    assert "landed_key" in verdict.reason, (
        "the refusal does not name the key it read, so the operator is told only that something "
        "is wrong: {}".format(verdict.reason))
    assert "it deletes no name." not in verdict.reason, (
        "the sentence that was false is still being printed about a copy deleting a whitelist "
        "key: {}".format(verdict.reason))

    # THE ANTI-TAUTOLOGY ARM, AND IT IS A DIFFERENT COPY RATHER THAN A MISSING WORD. An ordinary
    # edit must still be told, in terms, that it deletes no name -- a door mutated to print the key
    # clause unconditionally passes every assertion above and fails here.
    (repo / "w.py").write_text(W_LANDED.replace("return argument * 41 + 7",
                                                "return argument * 41 + 8"))
    clean = rth.judge_copy(repo, "w.py")
    assert clean.state == rth.NOT_SUPERSEDED and "deletes no name" in clean.reason, (
        "an ordinary edit no longer gets the clean-bill sentence: {} -- {}".format(
            clean.state, clean.reason))
    assert "DELETES" not in clean.reason, (
        "the key clause prints for a copy that drops no key, so it says nothing about the copy")


# ------------------------------- the same sentence one population left again: PROSE (2026-09-25)
#
# `SEAT_FINDING_THE_LAST_RESIDUE_PATH...`'s door landed rule 1b in `stale_copy_refusal`, so a copy
# whose only loss is a landed comment block is now REFUSED there -- and in this tool ANY loss from
# `judge` is what licenses `REFRESHABLE`, so making the control honest handed the destroying door a
# new population rather than closing one. MEASURED on the shared tree, 662 dirty paths, 2026-09-25:
# exactly TWO copies graded `REFRESHABLE` and BOTH held comment lines HEAD does not have -- 19 of
# them a hand-written ratchet log entry on `tests/architecture/test_static_quality_ratchet.py`
# recording a measured I001 census move, 4 of them a test's note on what a stub's tuple elements are.
# `background.origin_reconcile` acts on that grade with nobody in the loop.

#: Supplies no SYMBOL the base lacks and carries none of the landing's distinctive lines, so `judge`
#: refuses it and every reading in this tool calls it a copy the base strictly supersedes -- while it
#: holds two lines of writing that exist in no commit. `RIVAL_KIND_A` plus prose, deliberately: that
#: fixture is the one the partition control uses to reach `REFRESHABLE`, so the ONLY difference
#: between the permissive grade and this refusal is the comment block.
PROSE_RIVAL = (
    "def alpha():\n"
    "    # WHY 1 AND NOT 0 HERE: a line of reasoning that exists in no commit anywhere, and the\n"
    "    # next lane to read this function needs it to avoid the mistake it was written about.\n"
    '    """an alternative wording of exactly the same behaviour, and nothing else"""\n'
    "    return 1\n"
)


def test_a_copy_holding_prose_the_base_lacks_is_not_refreshable(repo: Path) -> None:
    """MUTATION: delete the `PROSE_GAIN` branch in `judge_copy` and this FIRES.

    THE PERMISSIVE NEIGHBOUR IS ASSERTED FIRST AND ON THE SAME PATH, because without it this test
    does not measure its own subject: a refusal arriving by rule 1, by a symbol gain or by the clock
    would be the right answer for the wrong reason and would go on passing after the branch was
    deleted. `RIVAL_KIND_A` is `PROSE_RIVAL` minus the two comment lines and nothing else, so the
    pair isolates the one variable."""
    (repo / "m.py").write_text(RIVAL_KIND_A)
    baseline = rth.judge_copy(repo, "m.py")
    assert baseline.state == rth.REFRESHABLE, (
        "the prose-free twin of this fixture does not reach the permissive grade, so whatever the "
        "next assertion sees is not the comment block: {} -- {}".format(
            baseline.state, baseline.reason))

    (repo / "m.py").write_text(PROSE_RIVAL)
    verdict = rth.judge_copy(repo, "m.py")
    assert verdict.state == rth.PROSE_GAIN, (
        "a copy holding two lines of writing the base does not have was handed the one grade in "
        "this tool that overwrites bytes, and `origin_reconcile` acts on it with no person in the "
        "loop: {} -- {}".format(verdict.state, verdict.reason))
    assert len(verdict.prose) == 2, (
        "the verdict does not carry the lines themselves, so the operator deciding whether to "
        "discard writing is reading a COUNT -- which is the defect one layer up: {}".format(
            verdict.prose))
    assert "WHY 1 AND NOT 0 HERE" in verdict.render(), (
        "the prose is not on the SURFACE. A refusal whose subject the reader cannot check is how "
        "this module discovered its last three false sentences")
    assert "--discard-prose" in verdict.reason and "surgical_land" in verdict.reason, (
        "the refusal names no door. Both exist -- keep BOTH by hand, or say the writing is "
        "superseded -- and a refusal with no legal move evaporates: {}".format(verdict.reason))


def test_only_the_flag_admits_it_and_it_admits_nothing_else(repo: Path) -> None:
    """MUTATION: drop `and not discard_prose` and the first leg FIRES; make the flag return
    `verdict` unconditionally and the second FIRES.

    TWO WAYS FOR THIS GUARD TO BE WORTHLESS AND THEY PULL OPPOSITE WAYS. A guard that refuses
    whatever the operator types is a refusal with no exit, which is what `--base-wins` was written
    to end; a flag that admits anything is `git checkout <path>` with a longer name. Both arms are
    needed and neither implies the other."""
    (repo / "m.py").write_text(PROSE_RIVAL)
    assert rth.judge_copy(repo, "m.py", discard_prose=True).state == rth.REFRESHABLE, (
        "the flag does not reach the state it exists for, so the prose guard is a refusal with no "
        "exit and the copy has no door at all")

    # AND IT REACHES NOTHING ELSE. Holder work under the flag must still be holder work: the writing
    # question is not a licence over the name question, and a flag that collapsed the two would
    # destroy a copy `isolate_hunks` can save.
    (repo / "m.py").write_text(HOLDER_APPENDS + "\n# and a line of prose the base has never held\n")
    still = rth.judge_copy(repo, "m.py", discard_prose=True)
    assert still.state == rth.SUPPLIES_NEW, (
        "`--discard-prose` admitted a copy that supplies a NAME the base lacks -- it has become a "
        "general override, and the door that saves that work is now unreachable: {} -- {}".format(
            still.state, still.reason))


def test_the_daemon_has_no_route_to_the_flag(repo: Path) -> None:
    """MUTATION: default `discard_prose=True` anywhere on the chain and this FIRES.

    THE CHAIN AND NOT THE RULE, because the whole reason `PROSE_GAIN` exists is that
    `background.origin_reconcile` refreshes on `REFRESHABLE` with no person in the loop -- so a
    guard proven at `judge_copy` and bypassed by the caller that matters would be green and useless.
    Asked through `refresh` itself, which is the function that daemon calls, and against the default
    argument rather than a named one: a mutation on an optional argument's default goes green when
    every test names the argument."""
    (repo / "m.py").write_text(PROSE_RIVAL)
    rc, text = rth.refresh(repo, ["m.py"], slug=None, write=True)
    assert rc == 1 and rth.PROSE_GAIN in text, (
        "an unattended `--write` over a copy holding writing the base lacks was licensed: rc={} "
        "{}".format(rc, text[:400]))
    assert (repo / "m.py").read_text() == PROSE_RIVAL, (
        "the bytes MOVED under a refusal -- the write is not gated on the verdict at all")
    # AND THE DEFAULT IS ASKED OF THE SIGNATURES, which is where the mutation lands. The leg above
    # proves the refusal on today's chain; this one says the chain cannot be loosened by a keyword
    # default three calls away from the daemon, which is how the guard would go green and useless.
    for fn in (rth.judge_copy, rth.refresh):
        assert inspect.signature(fn).parameters["discard_prose"].default is False, (
            "{} defaults `discard_prose` to something other than False, so every caller that does "
            "not mention it -- `origin_reconcile` included -- now discards prose".format(fn.__name__))


# -------------------------------------------- and rule 2's population, which is where it was ASKED
#
# The staged item asked for the prose guard INSIDE `stale_copy_refusal.judge`, beside rule 2, as the
# `KEY_SUBSET` leg carries one. It is here instead, and the reason is that `judge` has TWO consumers
# whose polarity is OPPOSITE: `tools/git-hooks/pre-commit` runs `--staged` and a Loss there is a
# REFUSAL TO LAND A REVERT, while this tool turns the same Loss into `REFRESHABLE`. A prose clause
# inside rule 2 repairs the second by WEAKENING the first -- "add a comment and the revert gate lets
# you past" -- on the one control whose whole subject is a revert. `KEY_SUBSET` could afford that
# clause because it was a new leg firing zero times; rule 2 is the old one.
#
# So the claim that has to be controlled is not "rule 2 has a clause" but "rule 2's population
# cannot reach the destroying grade while the commit gate still refuses it". Both halves below.

#: A STRICT SYMBOL SUBSET of HEAD: it drops `alpha` and adds no name, while CARRYING the landing's
#: distinctive lines so rule 1 has nothing to say and rule 2 is the leg that answers. Measured at
#: HEAD on 2026-09-25 this copy graded `refreshable`, which is the item's claim reproduced.
SUBSET_RIVAL = (
    "def freshly_landed_helper(argument):\n"
    '    """A distinctive line that appears exactly once in this file."""\n'
    "    return argument * 41 + 7\n"
)

#: The same copy plus two lines of writing that exist in no commit. The ONLY variable.
SUBSET_RIVAL_WITH_PROSE = (
    "def freshly_landed_helper(argument):\n"
    "    # WHY alpha WENT: a line of reasoning that is in no commit anywhere, and the next lane\n"
    "    # to read this function needs it to avoid the mistake it was written about.\n"
    '    """A distinctive line that appears exactly once in this file."""\n'
    "    return argument * 41 + 7\n"
)


def test_a_strict_symbol_subset_holding_prose_is_not_refreshable_either(repo: Path) -> None:
    """MUTATION: delete the `PROSE_GAIN` branch in `judge_copy` and this FIRES.

    IT FIRES UNDER THE RIVAL DESIGN BELOW TOO, and that is said here rather than left for a reader
    to discover, because it is the thing this test does NOT prove: both arrangements close the
    destroying grade, so nothing in this test can tell them apart. The leg that can is the next one.

    THE POPULATION IS ASSERTED, NOT ASSUMED. `test_a_copy_holding_prose_the_base_lacks_is_not_
    refreshable` reaches the same grade through rule 1, so without the first assertion here this
    test would be a second copy of that one and the leg the item actually asked about -- rule 2 --
    would still have no control. The prose-free twin is asserted for the reason that one gives:
    a refusal arriving by any other route is the right answer for the wrong reason."""
    (repo / "m.py").write_text(SUBSET_RIVAL)
    loss = judge(repo, "m.py", scr.blob_at(repo, "HEAD", "m.py"), SUBSET_RIVAL)
    assert loss is not None and loss.rule == scr.SUBSET, (
        "this fixture is not in rule 2's population, so whatever the rest of this test measures is "
        "not the leg the item asked about: {}".format(loss and loss.rule))
    assert rth.judge_copy(repo, "m.py").state == rth.REFRESHABLE, (
        "the prose-free twin does not reach the permissive grade, so the next assertion is not "
        "about the comment block")

    (repo / "m.py").write_text(SUBSET_RIVAL_WITH_PROSE)
    verdict = rth.judge_copy(repo, "m.py")
    assert verdict.state != rth.REFRESHABLE, (
        "a copy that deletes a name HEAD has and holds two lines of writing HEAD does not was "
        "handed the grade `origin_reconcile` destroys bytes on, with no person in the loop: "
        "{} -- {}".format(verdict.state, verdict.reason))
    assert verdict.state == rth.PROSE_GAIN and "WHY alpha WENT" in verdict.render(), (
        "the refusal above is not ABOUT the writing -- the operator is told the copy is stale and "
        "never shown the two lines that exist in no commit: {} -- {}".format(
            verdict.state, verdict.reason))


def test_the_guard_did_not_buy_its_honesty_from_the_commit_gate(repo: Path) -> None:
    """MUTATION: move the prose guard into `stale_copy_refusal.judge`'s rule 2 -- the shape the
    staged item asked for -- and this FIRES.

    THE PREDICTION FILED BEFORE THAT MUTATION RAN WAS "this fires while the test above stays
    green", AND IT WAS REFUTED: measured 2026-09-25, both fire. A clause in rule 2 makes `judge`
    silent about the copy, so it never reaches the grade this tool's leg withdraws and the leg
    never runs. The wrong prediction is kept beside the answer because it is the evidence this pair
    was designed before the result was known -- and because what it got wrong is exactly the point.
    Both arrangements close the destroying grade, so a suite that only asked `judge_copy` would
    pass on either and the choice between them would be a matter of taste. It is not: `judge` is also the pre-commit gate, where this Loss is what stops
    a copy deleting a landed name from being committed. A clause inside rule 2 would make a comment
    block a way THROUGH that gate, and nothing else in this repository would notice."""
    (repo / "m.py").write_text(SUBSET_RIVAL_WITH_PROSE)
    loss = judge(repo, "m.py", scr.blob_at(repo, "HEAD", "m.py"), SUBSET_RIVAL_WITH_PROSE)
    assert loss is not None and loss.rule == scr.SUBSET, (
        "adding a comment block silenced the LANDING gate for a copy that deletes a name HEAD "
        "has. The prose guard belongs to the door that overwrites bytes, not to the rule that "
        "refuses a revert: {}".format(loss and loss.rule))
    assert loss.detail == ("alpha",), (
        "rule 2 no longer names the symbol the copy would delete, so the refusal the commit gate "
        "prints cannot be checked by the reader it is printed for: {}".format(loss.detail))


# ------------------------------- the copy's DIFF is already in the base (2026-10-24, the gas floor)
#
# The shared tree sat behind origin holding the gas floor's own drafts after 1c65267f8 landed them,
# and every rule here compares the copy with the base as two whole files: against origin the draft
# still lacks what OTHER lanes landed beside it, so it read as an ordinary edit or a replacement and
# the fast-forward stayed refused. What the fast-forward destroys is the copy's diff against HEAD.

HELD_LANE_BLOCK = (
    "\n\ndef gas_floor_days():\n"
    "    # Xoserve's AQ floor: an advance shorter than nine months is not annualised.\n"
    "    return 273\n"
)


def _trunk_lands_the_lane_and_moves_on(repo: Path) -> None:
    """`trunk` = HEAD + the lane's block, then a second lane rewords a value HEAD carries."""
    _run(repo, "checkout", "-q", "-b", "trunk")
    (repo / "m.py").write_text(LANDED + HELD_LANE_BLOCK)
    _run(repo, "commit", "-qam", "the lane's block lands")
    (repo / "m.py").write_text(LANDED.replace("return 1\n", "return 10\n") + HELD_LANE_BLOCK)
    _run(repo, "commit", "-qam", "another lane rewords a value beside it")
    _run(repo, "checkout", "-q", "main")


def test_a_copy_whose_whole_diff_the_base_holds_is_refreshable(repo: Path) -> None:
    """REACHABILITY, and the defect: before this leg the copy was `NOT_SUPERSEDED` -- against the
    trunk it lacks the other lane's `return 10`, so it reads as an ordinary edit."""
    _trunk_lands_the_lane_and_moves_on(repo)
    (repo / "m.py").write_text(LANDED + HELD_LANE_BLOCK)
    verdict = rth.judge_copy(repo, "m.py", base="trunk")
    assert verdict.state == rth.REFRESHABLE and verdict.contained, (
        "a copy the trunk holds line for line is still refused: [{}] {}".format(
            verdict.state, verdict.reason))
    assert rth.diff_held(LANDED, LANDED + HELD_LANE_BLOCK, LANDED)[1], (
        "the reading holds a block against a base that lacks it -- it would hold everything")


@pytest.mark.parametrize("copy, defect", [
    (LANDED + HELD_LANE_BLOCK + "\n\ndef lane_work_the_trunk_never_saw():\n    return 2\n",
     "one added block the trunk lacks"),
    (LANDED.replace('    """A distinctive line that appears exactly once in this file."""\n', "")
     + HELD_LANE_BLOCK, "a deletion the trunk did not make"),
    (LANDED + HELD_LANE_BLOCK + "\n\n" + LANDED[LANDED.index("def freshly"):],
     "a repeat of a run HEAD and the trunk both carry once, which counting presence holds"),
    (LANDED + "\n\n\n", "a blank-lines-only diff, of which nothing was read"),
])
def test_a_copy_holding_anything_the_base_does_not_is_not_graded_held(repo: Path, copy: str,
                                                                       defect: str) -> None:
    _trunk_lands_the_lane_and_moves_on(repo)
    (repo / "m.py").write_text(copy)
    verdict = rth.judge_copy(repo, "m.py", base="trunk")
    assert not verdict.contained, "graded held with {}: {}".format(defect, verdict.reason)


def test_head_never_holds_a_diff_against_itself(repo: Path) -> None:
    """At `base="HEAD"` the leg must not fire, or every copy that repeats HEAD's lines is held."""
    (repo / "m.py").write_text(LANDED + "\n\ndef alpha():\n    return 1\n")
    assert not rth.judge_copy(repo, "m.py").contained


def test_a_held_copy_is_not_refused_for_prose_that_is_heads_and_not_its_own(repo: Path) -> None:
    """THE WHOLE-FILE GUARDS ARE SKIPPED FOR A HELD COPY, and this is why. `PROSE_GAIN` reads the
    copy against the base, so a comment HEAD carries and the trunk later reworded reads as the
    copy's writing. Measured on `company/policy/decision_policy.py`, 2026-10-24: refused for three
    of HEAD's own lines. MUTATION: apply the guards to `contained` verdicts and this FIRES."""
    head = "# the rule as HEAD words it\nVALUE = 1\n"
    (repo / "c.py").write_text(head)
    _run(repo, "add", "c.py")
    _run(repo, "commit", "-qm", "c")
    block = "\n\n# the lane's own reason for the floor\nFLOOR = 273\n"
    _run(repo, "checkout", "-q", "-b", "trunk")
    (repo / "c.py").write_text(head + block)
    _run(repo, "commit", "-qam", "the lane lands")
    (repo / "c.py").write_text(head.replace("as HEAD words it", "as the trunk rewords it") + block)
    _run(repo, "commit", "-qam", "another lane rewords HEAD's comment")
    _run(repo, "checkout", "-q", "main")
    (repo / "c.py").write_text(head + block)
    verdict = rth.judge_copy(repo, "c.py", base="trunk")
    assert verdict.state == rth.REFRESHABLE and verdict.contained, (
        "[{}] {}".format(verdict.state, verdict.reason))

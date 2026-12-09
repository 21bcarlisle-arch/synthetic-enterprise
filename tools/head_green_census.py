"""Is HEAD actually green? Measure it, instead of inferring it from a scoped gate.

WHY THIS EXISTS
---------------
On 2026-08-12 a full unscoped run of the publish-gate marker expression found EIGHT failing
tests among 24,204, all pre-existing, none of which any routine control was shaped to see:

  * `pre_commit_test_gate` / `surgical_land` select tests by NAME STEM from the changed paths,
    so a change to `background/finding_severity.py` can never reach a census in `tests/design/`.
  * the operational-layer check runs `-m "operational or join_report_only or scale_report_only"`
    -- the exact complement of the set those eight lived in.
  * `process_run_complete`'s publish gate carries `-x`, so it stops at the first failure. That
    day it stopped on an unrelated seat-guard red and left 1,121 tests unrun, reporting one name
    and hiding six.

So "HEAD is green" had never been measured. What was measured was "the tests name-adjacent to
the last diff are green", which is a much weaker claim wearing the same words.

WHAT THIS DOES, AND THE TWO DESIGN CHOICES THAT MATTER
------------------------------------------------------
1. **No `-x`.** Fail-fast is right for a commit gate and wrong for a health measurement. The
   whole value here is the COMPLETE list; stopping at the first red reproduces the defect.

2. **Alarm on the DELTA, not the absolute count.** A standing red set that nobody has
   dispositioned becomes wallpaper within a week, and then the control is decoration. NEW reds
   -- tests failing now that were not in the committed baseline -- are the signal. Tests that
   have started passing are reported too, because a baseline nobody prunes rots into a licence
   to stay red.

The baseline is a COMMITTED file, not a self-updating one. Nothing here writes it: a control
that quietly absorbs its own new failures into its baseline cannot fail, which is the whole
R15 anti-pattern. Updating it is a human act with a commit message attached.

DELIBERATELY NOT A COMMIT GATE. Do not wire this into the pre-commit path: a 25-minute gate
gets bypassed, and hook-bypass is a wall. The per-commit gate being scoped is a legitimate
design; the defect was that nothing else was unscoped.
"""

from __future__ import annotations

import argparse
import contextlib
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from background.head_red_baseline import BASELINE_PATH, load_baseline
from tools.head_census_progress import FIRST_ENV, MEMORY_ENV, PROGRESS_ENV

PROJECT_DIR = Path(__file__).resolve().parent.parent

# The acceptance list is READ from a leaf that cannot write it, and that is the whole point of
# the indirection: `background/head_red_register` needs the same reader, and reaching it through
# THIS module put `process_run_complete` -- a publish-path source -- on the supervisor's import
# graph, wedging every publish. Re-exported rather than moved outright because this module's own
# four uses below, and `test_head_green_census.py`, address it as `head_green_census.load_baseline`
# -- so the NAME stays where its callers already look and the DEFINITION has one home.

# The publish gate's own marker expression, so the DESELECTIONS match -- not a set of our own
# choosing that could drift away from it.
#
# THIS IS NO LONGER THE SAME POPULATION AS THE GATE, and that inversion is deliberate as of
# 2026-08-21. The publish gate now runs `process_run_complete.PUBLISH_GATE_SCOPE` -- roughly
# 1,180 tests that verify the published OUTPUT, in ~39s -- rather than the whole tree, because a
# 21-to-75-minute gate on a repo that changes every 15 minutes reports on the past instead of
# verifying the present.
#
# So this census is now the WIDER of the two, and that is precisely its job: it is the backstop
# that catches whatever the narrowing gets wrong. It runs unscoped, nightly, with no `-x`. If
# the scope split ever drops something that matters, this is what says so -- which is why it
# must keep running `tests/` and must NEVER be narrowed to match the gate. The two populations
# being different is the design, not drift.
MARKER_EXPR = "not operational and not join_report_only and not scale_report_only"

# The heavy modules the publish gate ignores. Kept in step with
# process_run_complete.PUBLISH_GATE_HEAVY_IGNORES deliberately: measuring a DIFFERENT population
# from the gate would make the two incomparable, and the point is to cover the gate's blind spot,
# not to invent a third scope.
HEAVY_IGNORES = (
    "tests/simulation/test_run_phase2b.py",
    "tests/simulation/test_run_phase2b_event_log.py",
    "tests/simulation/test_run_phase4c_on_phase2b.py",
    "tests/simulation/test_phase40b_gas_pass_through.py",
    "tests/simulation/test_phase24a_ic_customer.py",
    "tests/simulation/test_phase40a_pass_through.py",
    "tests/simulation/test_phase40c_deemed_rate.py",
    "tests/simulation/test_phase41a_flex.py",
)

_FAILED_RE = re.compile(r"^FAILED\s+(\S+)", re.MULTILINE)
_SUMMARY_RE = re.compile(r"(\d+)\s+passed")

# THE CAUSE, not just the name (2026-08-22). `--tb=line` already prints one line per failure
# ending in the exception type, and the census threw it away -- so a page said "12 newly failing
# test(s)" and twelve node ids, and the reader had to re-run the suite to learn whether that was
# twelve unrelated bugs or one guard firing twelve times. Director, 2026-08-21: *"Producing a
# number without pinning what produced it is the shared failure."*
#
# A HISTOGRAM, not a per-node map, and deliberately so: `--tb=line` prints the SOURCE location of
# the raise, not the node id, so any per-node attribution would have to be inferred by pairing
# ordered lists -- correct until one failure prints two lines, and silently wrong afterwards. The
# count per cause is the number that answers "is this one class or twelve", which is the question,
# and it is read directly rather than reconstructed.
#
# IT UNDERCOUNTS, KNOWINGLY. A bare `assert x == y` prints as `assert 1 == 2` with no type name, so
# it contributes to no bucket. The histogram is therefore a floor on named causes and NEVER a
# partition of the reds: `ProductionWriteRefused x2` against 3 reds does not license "so 1 red had
# another cause". Verified against real `--tb=line` output on 2026-08-22, not against a fixture
# string -- the fixture would have agreed with whatever the regex did.
_CAUSE_RE = re.compile(r"^\S+\.py:\d+: ([A-Za-z_][\w.]*(?:Error|Exception|Refused|Failed))",
                       re.MULTILINE)


#: Named here rather than imported, so this module keeps working if the register module is
#: unavailable -- the census's own verdict must not depend on the artefact it feeds.
HEAD_RED_REGISTER_NAME = "HEAD_RED_REGISTER.md"


def parse_failures(output: str) -> list[str]:
    """Every `FAILED <nodeid>` line, deduped, in a stable order."""
    return sorted(set(_FAILED_RE.findall(output or "")))


def parse_causes(output: str) -> dict:
    """`{exception type: count}` over the run's own tracebacks, commonest first.

    Empty when the run printed no parseable cause -- which is a fact about the log, never a claim
    that the failures had no cause, so callers report the names they do have and say nothing more.
    """
    counts = {}
    for name in _CAUSE_RE.findall(output or ""):
        counts[name] = counts.get(name, 0) + 1
    return dict(sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])))


def summarise_causes(causes: dict) -> str:
    """One line: `ProductionWriteRefused x12, AssertionError x1`. Empty string when unknown."""
    return ", ".join("{} x{}".format(n.rsplit(".", 1)[-1], c) for n, c in causes.items())


def parse_passed_count(output: str):
    """How many tests PASSED, or None if the summary line is unreadable.

    None and 0 are opposite facts and are kept apart: 0 means the run demonstrably passed
    nothing, None means we cannot tell -- and only one of those is compatible with a green.
    """
    matches = _SUMMARY_RE.findall(output or "")
    return int(matches[-1]) if matches else None


def durations_table(output: str) -> list[str]:
    """The `--durations` rows of a run's output, slowest first, or `[]` when it printed none.

    `[]` is a fact about the log -- a timed-out run's output is "" -- never a claim the suite has
    no slow tests.

    A FLOOR ROW IN `substring_source_scan_baseline.json`, beside its three `parse_*` siblings and
    for their reason: `--from-log` hands it file text, so the census taints it, but the text is a
    pytest log and never Python source.
    """
    block = _DURATIONS_BLOCK_RE.search(output or "")
    return _DURATION_ROW_RE.findall(block.group(1)) if block else []


def diff_against_baseline(failures, baseline) -> dict:
    """New reds, fixed reds, and still-red -- the whole verdict, from two sets."""
    failures, baseline = set(failures), set(baseline)
    return {
        "new_red": sorted(failures - baseline),
        "fixed": sorted(baseline - failures),
        "still_red": sorted(failures & baseline),
    }


def verdict(delta: dict, passed_count) -> tuple[str, str]:
    """GREEN / NEW_RED / UNPROVEN, with the reason.

    A run that passed NOTHING, or whose summary could not be read, is UNPROVEN rather than
    green: pytest exits 0 when every selected test is skipped or deselected, so "no failures"
    on its own is satisfied by a run that did nothing at all -- the fail-open shape R15 names.
    """
    if passed_count is None:
        return "UNPROVEN", "no pytest summary line -- the run's own output is unreadable"
    if passed_count == 0:
        return "UNPROVEN", "the run passed ZERO tests -- it selected nothing, so it proved nothing"
    if delta["new_red"]:
        # SAY BOTH NUMBERS AND NAME EACH POPULATION (2026-09-02). "830 test(s) newly failing"
        # was false, and had been false in every message this control ever sent: the acceptance
        # list has been `known_red: []` since 2026-08-12, so "not on the list" means "red", and
        # `newly` means nothing at all. The director read four of these messages -- 12, 17, 33,
        # 830 -- as a rising delta when they were absolute counts wearing a delta's word.
        #
        # A count with no subject is also not actionable, so the message now points at the
        # register that names every one of them rather than trying to fit ten into a page.
        #
        # AND IT STATES `passed` (2026-09-02, same day, second finding). This was the ONLY branch
        # of the three that did not, and the omission cost a whole observation. The 04:30 run
        # COMPLETED -- 58:57 wall, exit 1, all 830 names printed -- but its store row was
        # backfilled by hand three hours later from this very string, and the string does not
        # carry the passed count, so the row went in as `"passed": null`. A null there reads as
        # UNPROVEN downstream (`_record_observation` refuses such a run on purpose), so a
        # completed census was permanently indistinguishable from a truncated one.
        #
        # The red count is a NUMERATOR. Published without the denominator that proves the run
        # reached the end of the suite, it cannot be told apart from a partial list -- which is
        # the same defect the `-x` publish gate had, one level up.
        return "NEW_RED", (
            "{owed} test(s) red at HEAD and neither fixed nor accepted "
            "({accepted} more are red but accepted by name, {passed} passed). Every subject is "
            "named in docs/staging/reference/{register}, which is DRAWN as work while this is "
            "non-zero. First few: {sample}".format(
                owed=len(delta["new_red"]), accepted=len(delta["still_red"]),
                passed=passed_count, register=HEAD_RED_REGISTER_NAME,
                sample=", ".join(delta["new_red"][:5])))
    if delta["still_red"]:
        return "GREEN", "no new failures ({} known-red still failing, {} passed)".format(
            len(delta["still_red"]), passed_count)
    return "GREEN", "no failures at all ({} passed)".format(passed_count)


#: The suite's slowest tests, printed to the journal by every complete run (2026-10-01). The bound
#: above is moved by hand to a MEASURED run and the cheapest way to lower it is to trim whatever tops
#: this table -- and until now no nightly run kept one: the output was captured, parsed for its
#: reds and thrown away, so every trim began with a separate multi-hour timing run outside the unit.
DURATIONS_SHOWN = 80
_DURATIONS_BLOCK_RE = re.compile(r"^=+ slowest \d+ durations =+\n(.*?)(?=^=|\Z)",
                                 re.MULTILINE | re.DOTALL)
_DURATION_ROW_RE = re.compile(r"^\d+(?:\.\d+)?s[ \t]+\w+[ \t]+\S+$", re.MULTILINE)


#: THE PROGRESS STREAM (2026-11-16): `tools/head_census_progress.py`, loaded with `-p`. A
#: separate module because pytest refuses this one as a plugin -- it validates every `pytest_*`
#: name as a hook and `pytest_argv` is not one. `FIRST_ENV`/`PROGRESS_ENV` are imported from it.


def parse_progress(text: str) -> dict:
    """{"failures", "passed", "reached", "crash"} from a progress stream -- what a run DID observe.

    `crash` is `{node: first crash line}` for the reds whose stream row carried one; a red without
    one is simply absent (an older stream, or a report with no crash), never an empty string.

    A test is red if ANY of its phases failed (setup and teardown errors are what `FAILED`/`ERROR`
    lines report too), green only if its call phase passed and nothing failed.
    """
    outcome: dict[str, str] = {}
    crash: dict[str, str] = {}
    for line in text.splitlines():
        parts = line.split("\t", 3)
        if len(parts) not in (3, 4):
            continue
        when, result, node = parts[:3]
        if result == "failed":
            outcome[node] = "failed"
            # The FIRST failing phase's line: a setup error is the cause, a teardown after it is not.
            if len(parts) == 4 and parts[3] and node not in crash:
                crash[node] = parts[3]
        elif when == "call" and outcome.get(node) != "failed":
            outcome[node] = result
        else:
            outcome.setdefault(node, result)
    return {"failures": sorted(n for n, o in outcome.items() if o == "failed"),
            "passed": sum(1 for o in outcome.values() if o == "passed"),
            "reached": sorted(outcome), "crash": crash}


def memory_by_directory(text: str) -> dict:
    """{top-level tests/ dir: {"entry", "peak", "rise"}} in cgroup MB, from the memory stream.

    `entry` is the cgroup's `current` after the module BEFORE the directory began (0 for the
    first), `peak` the highest `current` read after any of its modules, `rise` = peak - entry: an
    estimate of what that directory alone adds to a process. The finding of 2026-10-21 is refuted
    if a directory's `rise` alone exceeds the room beside an arm and a sim-runner cycle.
    A reading is taken between tests, so a peak inside one test is not seen: `peak` is a floor.
    """
    out: dict[str, dict] = {}
    previous = 0
    for line in text.splitlines():
        parts = line.split("\t")
        if len(parts) not in (4, 5):
            continue
        try:
            current = int(parts[3])
        except ValueError:
            continue
        top = "/".join(parts[0].split("/")[:2])
        row = out.setdefault(top, {"entry": previous, "peak": current})
        row["peak"] = max(row["peak"], current)
        previous = current
    for row in out.values():
        row["rise"] = row["peak"] - row["entry"]
    return out


def high_water_steps(text: str, shown: int = 3) -> list:
    """[(module, MB)] where the cgroup's memory.peak rose most during that module, largest first.

    The step is credited to the module whose reading first shows it, which is the module that ran
    while it happened. Rows without the fifth column (streams before 2026-12-09) contribute none.
    """
    steps, previous = [], None
    for line in text.splitlines():
        parts = line.split("\t")
        if len(parts) != 5 or not parts[4].strip().isdigit():
            continue
        peak = int(parts[4])
        if previous is not None and peak > previous:
            steps.append((parts[0], peak - previous))
        previous = peak
    return sorted(steps, key=lambda s: -s[1])[:shown]


def memory_stream_path(root: Path) -> Path:
    """Outside the throwaway checkout, so it outlives the run; one per UTC day AND runner pid.

    The pid is load-bearing. This module's own tests call `run_suite` from inside the census, with
    the census's TMPDIR, and `_run_admitted_suite` unlinks its stream before starting. Keyed by
    day alone, that unlink deleted the live census's stream at `tests/tools/test_head_green_
    census.py`: the 4-6 Dec streams hold tests/tools rows only, on exactly the nights whose
    15-20 GB peaks the stream existed to attribute.
    """
    return root / "head_census_memory_{}_{}.tsv".format(
        datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d"), os.getpid())


def first_modules() -> list[str]:
    """Modules of every test the register currently holds red, to run first."""
    try:
        from background import head_red_register as reg
        tests = reg.load_observed().get("tests") or {}
        return sorted({n.split("::", 1)[0] for n, r in tests.items() if r.get("currently_red")})
    except Exception:  # noqa: BLE001 -- an ordering hint must never stop the census
        return []


def pytest_argv() -> list:
    argv = [sys.executable, "-m", "pytest", "tests/", "-q", "--tb=line", "-m", MARKER_EXPR,
            "--durations={}".format(DURATIONS_SHOWN), "-p", "tools.head_census_progress"]
    argv += ["--ignore=" + i for i in HEAVY_IGNORES]
    return argv


# THE CENSUS'S SUBJECT IS A CLEAN CHECKOUT OF HEAD (2026-08-22), for the same reason the publish
# gate's is -- DIRECTOR_RULING_PUBLISH_GATE_SUBJECT_2026-08-09, *"publishing tests committed truth
# only; the working tree belongs to the lanes."*
#
# THE DEFECT THIS CLOSES. Everything about this control said HEAD -- the module name, the opening
# line "Is HEAD actually green?", the unit Description, the page it sends ("[HEAD-GREEN] N newly
# failing test(s) at HEAD") -- and `run_suite` ran `cwd=PROJECT_DIR`, the live shared working tree.
# So the nightly verdict was "the tree happened to be green while N lanes were mid-edit", which is
# a much weaker claim wearing the same words. It is the exact substitution this module's own
# docstring was written to name, one level up: the gate measured name-adjacency and called it HEAD;
# this measured the working tree and called it HEAD. Observed 2026-08-22 01:40Z, while drawing the
# sink guard's blast radius: 214 modified TRACKED paths sat in the tree, so any NEW_RED the 03:30 run
# reported could have been authored by any lane and the page would have named the test, never the
# cause. The director on 2026-08-21: *"Producing a number without pinning what produced it is the
# shared failure."*
#
# NO SILENT FALLBACK. A checkout that cannot be built returns None and the caller reads UNPROVEN.
# Falling back to `cwd=PROJECT_DIR` would restore the defect precisely when the machinery for
# avoiding it is broken -- the fail-open shape R15 names, and worse than never having moved.
CENSUS_SUBJECT_PREFIX = "head-green-census-"


@contextlib.contextmanager
def head_subject_checkout():
    """Yield a clean checkout of HEAD, or None if one cannot be built.

    Built by the publisher's OWN helpers rather than a second implementation, so the census and
    the gate cannot drift apart about what "a checkout of HEAD" means. Its directory prefix is
    deliberately its own: `_sweep_stale_head_checkouts` owns the publisher's prefix, and a census
    tree inside that namespace could be swept by a concurrent publisher mid-run.
    """
    if str(PROJECT_DIR) not in sys.path:
        sys.path.insert(0, str(PROJECT_DIR))
    from background import process_run_complete as prc

    head_sha = prc._head_sha()
    if head_sha is None:
        yield None
        return
    # `prc.HEAD_CHECKOUT_ROOT` (/var/tmp), NOT the default temp dir. On this box `/tmp` is a
    # 3.9G tmpfs at 51% -- a ~130MB / 10,432-file checkout there is RAM, and the publisher chose
    # /var/tmp (885G free, real disk) for exactly that reason. Measured 2026-08-22, after writing
    # it the wrong way first.
    tmp = Path(tempfile.mkdtemp(prefix=CENSUS_SUBJECT_PREFIX, dir=str(prc.HEAD_CHECKOUT_ROOT)))
    try:
        if not prc._materialise_head_into(tmp, head_sha):
            yield None
            return
        # The suite contains tests whose subject is a git repo, so the checkout has to be one.
        prc._make_checkout_a_repo(tmp, head_sha)
        prc._overlay_untracked_data(tmp)
        yield tmp
    finally:
        shutil.rmtree(str(tmp), ignore_errors=True)


def overlay_shortfall(subject) -> list[str]:
    """What the SUBJECT cannot see of the machine's untracked data. `[]` means it sees all of it.

    LEG 2 OF `SEAT_FINDING_THE_CENSUS_OVERLAYS_ITS_LAUNCH_TREES_DATA_2026-09-02`, and the leg that
    makes the class un-recurrable rather than the instance fixed. Leg 1 corrected WHERE the overlay
    reads from (`prc._machine_data_dir`); nothing checked that it ARRIVED. `_overlay_untracked_data`
    is documented to never raise -- *"a missing overlay makes tests fail loudly"* -- and loudly is
    precisely the problem here, because a loud failure inside the subject is indistinguishable from
    a real red. Run 2 of 2026-09-02 reported 49 reds of which at least 29 were one absent cache
    file, and `bc57c8e30`'s route carried them into the draw as work HEAD does not owe.

    A census that cannot see the machine's data has not measured HEAD, so the answer is UNPROVEN --
    which this control already knows how to give and which records nothing.

    THE TWO FAILURES IT CATCHES, and it claims no more than these:

      * ABSENT -- the symlink was never made. `_overlay_untracked_data` skips silently when the
        source is missing and swallows `OSError` when the link cannot be created, so both of its
        own failure paths land here.
      * FOREIGN -- the subject's entry resolves somewhere other than the machine's data. Reachable
        because the overlay skips any `dst` that already exists: a REUSED checkout carries the link
        an earlier process made, from that process's idea of where the data lived.

    THE FAILURE IT CANNOT CATCH, said plainly because a control whose scope is wider than its claim
    fails later against a passer-by: if `_machine_data_dir()` itself names the wrong tree, this
    agrees with it. Two reads of one derivation can only agree. That is leg 1's subject and is held
    by leg 1's own test; this is not a second opinion on it.

    Nothing here is keyed to today's twelve cache files. A control pinned to the current contents
    would go red when the machine's data legitimately changed and stay green when the overlay broke.
    """
    from background import process_run_complete as prc

    if subject is None:
        return []
    source = prc._machine_data_dir()
    missing = []
    for rel in prc.UNTRACKED_DATA_OVERLAY:
        src = source / rel
        if not src.is_dir():
            # The machine does not have it either, so the subject is not missing anything the
            # overlay was ever able to supply. Not a shortfall, and calling it one would make the
            # census refuse to run on a box that has simply never populated the cache.
            continue
        dst = Path(subject) / rel
        if not dst.exists():
            missing.append("{}: absent from the subject -- the overlay did not arrive".format(rel))
            continue
        try:
            landed, wanted = dst.resolve(), src.resolve()
        except OSError as exc:
            missing.append("{}: unreadable in the subject ({})".format(rel, exc))
            continue
        if landed != wanted:
            missing.append(
                "{}: resolves to {}, not the machine's {}".format(rel, landed, wanted))
    return missing


#: THE SUITE'S OWN TIMEOUT, and it must be COMFORTABLY LESS than systemd's `TimeoutStartSec`.
#:
#: MEASURED 2026-09-02: the nightly run took **58:57** against a 3600s unit limit — sixty-three
#: seconds of margin, 1.7%. And this timeout was ALSO 3600, so it could never fire first: systemd
#: SIGTERMs the whole unit at the same instant, which kills the census before
#: `subprocess.TimeoutExpired` can be caught and reported. A slow night therefore produced no
#: verdict at all, and no verdict is SILENT — the one failure mode this control cannot afford,
#: because its whole purpose is to be the thing that notices.
#:
#: Observed directly: a reproduction run under ordinary contention hit exactly this and died
#: with nothing to show for an hour of CPU.
#:
#: THE ORDERING WAS FIXED AND THE HEADROOM WAS SPENT PAYING FOR IT (2026-09-02, same day). 3300
#: put the suite's timeout below systemd's, which is the property this constant exists to hold --
#: and below **3537s, the duration of the run being described one paragraph up**. A bound under
#: the worst duration actually observed does not measure a hang; it aborts a healthy slow night
#: and reports the same silence the reordering was meant to end. The two halves of that finding
#: are one edit apart and only one of them landed.
#:
#: 7200s is this repo's own rule for a suite bound applied to the number in this comment:
#: `bound > 2 x worst measured` (`test_process_run_complete.py`, for GATE_SUITE_TIMEOUT_SECONDS),
#: which against 3537s demands at least 7074s. `TimeoutStartSec=7500` in the unit keeps the same
#: five minutes for the checkout, the teardown and the report, so the suite's own timeout still
#: fires first and the census says UNPROVEN instead of vanishing. The timer fires once every 24h,
#: so 7500s cannot reach the next firing.
#:
#: THE SAME RULE, RE-APPLIED 2026-09-30, BECAUSE THE WORST RUN MOVED AND THIS CONSTANT DID NOT.
#: systemd's journal records the unit's wall clock for every night: the last COMPLETE runs took
#: 1h52m49s (09-22) and **1h59m31s = 7171s (09-23)** -- 29s under this bound -- and every night
#: from 09-24 to 09-30 was killed by it at 2h00m and reported UNPROVEN. CPU time tracks wall time
#: on each of them (2h05m CPU over 2h02m), so the suite is compute-bound and slow, not hung. The
#: bound was already under 2x the worst run on 09-22 and nothing compared them, because
#: `WORST_OBSERVED_SUITE_SECONDS` below is moved by hand and was never moved. Against 7171s the
#: rule demands more than 14342s; the unit keeps its 300s for the checkout and the report. 14400s
#: from the 03:30 timer ends by 07:35, inside the night and nowhere near the next firing.
#:
#: AND AGAIN THE SAME EVENING, ON A MEASUREMENT RATHER THAN A JOURNAL LINE. One unscoped run of
#: `pytest_argv()` in a clean HEAD checkout (`aebaaa344`), outside the unit, no timeout, other
#: lanes co-resident: **8647s wall (8627s in pytest), 28 failed / 36151 passed** -- inside the
#: 7300-9500s band pre-registered before it ended. The rule demands more than 17293s; 17400s
#: from the 03:30 timer ends by 08:20, far from the next firing. The slowest four tests are 1231s
#: of it (`--durations=80` in the finding), which is where the suite gets cheaper -- not here.
#:
#: THIS IS AN ALLOWANCE FOR HOW LONG THE RUN TAKES AND NOTHING ELSE. It forgives no red, it moves
#: no baseline, and raising it can never turn a verdict green -- the only outcome it changes is
#: UNPROVEN into a real answer. `test_the_census_timeout_clears_the_duration_it_has_observed`
#: holds both directions against the unit file, because until it existed the relationship was
#: asserted in this comment and true only by luck.
SUITE_TIMEOUT_SECONDS = 17400

#: The worst COMPLETE census duration on record -- the 2026-09-30 timing run's wall clock, suite
#: plus interpreter start, measured outside the unit -- transcribed so the control can
#: compare against it. Moved by hand when a slower run is observed -- a bound that
#: re-derived itself from the latest run would ratchet upward on its own, which is how a ceiling
#: stops being a decision anyone made.
WORST_OBSERVED_SUITE_SECONDS = 8646.7

#: HOW OFTEN A REFUSED CENSUS ASKS THE GOVERNOR AGAIN. The direction that set it (19 Nov) said
#: "re-ask every 30 min"; it bounds how late after room appears the suite starts, nothing else.
ADMISSION_POLL_SECONDS = 1800

#: HOW LONG A REFUSED CENSUS KEEPS ASKING. Until 19 Nov it asked ONCE: 7 of 12 nights 8-19 Nov a
#: value-test long job held ~11.8 GB at 03:30, the census deferred, and nothing asked again for
#: 24h -- so no census completed after 4 Nov. Derived, not chosen: the whole unit must end before
#: the next 03:30 firing, so this is a day less the timer's 600s randomised delay, one poll that
#: can overshoot the deadline, the suite's own bound and the unit's 300s for checkout and report.
#: `test_a_census_that_waits_for_room_still_ends_before_the_next_firing` holds the unit to it.
TIMER_PERIOD_SECONDS = 24 * 3600
TIMER_RANDOMIZED_DELAY_SECONDS = 600
UNIT_REPORT_MARGIN_SECONDS = 300
ADMISSION_DEADLINE_SECONDS = (TIMER_PERIOD_SECONDS - TIMER_RANDOMIZED_DELAY_SECONDS
                              - ADMISSION_POLL_SECONDS - SUITE_TIMEOUT_SECONDS
                              - UNIT_REPORT_MARGIN_SECONDS)


def _admission_sleep(seconds: float) -> None:
    """The queue's sleep, a module seam so a test can count re-asks without waiting."""
    import time
    time.sleep(seconds)


@contextlib.contextmanager
def _queued_for_room(observed: dict | None):
    """Wait for the memory governor, then hold the census's reservation; yield False if refused.

    QUEUES rather than deferring once: `resource_headroom.queued` re-asks every
    `ADMISSION_POLL_SECONDS` until `ADMISSION_DEADLINE_SECONDS`. It pauses and reschedules
    nothing else -- a running value-test job keeps its memory and the census waits behind it. A
    governor that raises, or a deadline that passes, is a deferral with its reason on `observed`,
    never an admission (the fail-closed direction `resource_headroom.admitted` had).
    """
    from background import resource_headroom
    stack = contextlib.ExitStack()
    try:
        stack.enter_context(resource_headroom.queued(
            "head_green_census", deadline_seconds=ADMISSION_DEADLINE_SECONDS,
            poll_seconds=ADMISSION_POLL_SECONDS, sleep=_admission_sleep,
            log=lambda m: (sys.stderr.write("[head-green-census] {}\n".format(m)),
                           sys.stderr.flush())))
    except resource_headroom.QueueTimeout as exc:
        reason = str(exc)
    except Exception as exc:  # noqa: BLE001 -- an unreadable governor is a deferral, not a pass
        reason = "the admission check raised {}: {}".format(type(exc).__name__, exc)
    else:
        with stack:
            yield True
        return
    if observed is not None:
        observed["deferred"] = reason
    sys.stderr.write("[head-green-census] DEFERRED by resource_headroom, suite not run -- "
                     "UNPROVEN. {}\n".format(reason))
    sys.stderr.flush()
    yield False


def subject_head_sha(subject) -> str | None:
    """The commit the SUBJECT CHECKOUT actually holds, or None if it cannot be read.

    Read back OUT of the tree that was measured rather than taken from the variable that built it:
    the two can only agree, so this cannot drift, and it also catches a checkout that materialised
    something other than what was asked for. None rather than a fallback to the live HEAD -- an
    unattributable measurement must stay unattributable, because a plausible sha is read as
    established and a None cannot be.
    """
    if subject is None:
        return None
    try:
        proc = subprocess.run(["git", "rev-parse", "HEAD"], cwd=str(subject),
                              capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None
    sha = (proc.stdout or "").strip()
    return sha or None


def run_suite(timeout: int = SUITE_TIMEOUT_SECONDS, observed: dict | None = None) -> str:
    """Run the unscoped suite against a clean checkout of HEAD.

    Returns the run's output, or "" when no subject could be built -- and "" carries no pytest
    summary line, so `verdict()` reads it as UNPROVEN. The absence of a subject is therefore
    expressed through the existing fail-safe rather than through a new branch that could be
    got wrong.

    `observed`, when given, receives `subject_head`: THE COMMIT THIS RUN MEASURED. It is an
    out-parameter rather than a second return value only so that every existing caller keeps
    working; what it carries is not optional detail.

    WHY IT EXISTS (2026-09-02). `_head_sha()` was called TWICE -- once here to build the subject,
    once in `_record_observation` to label the row -- with the whole suite in between. On this box
    that gap is an hour, on a tree five other lanes land into. Observed live the same day: the
    census that started 12:52:44 held `f5b19b43f` in its own subject checkout while the shared
    HEAD had moved on through six commits to `2a84aec8e`, so the row it was about to write would
    have named a commit its suite never ran a single test against. Every downstream comparison --
    "is this red new?", "did the fix work?" -- is keyed to that field, and this census is what
    certifies every other claim here.
    """
    from background import process_run_complete as prc
    # QUEUE FOR ROOM BEFORE BUILDING THE SUBJECT, so the commit measured is HEAD when the suite
    # starts, not HEAD up to `ADMISSION_DEADLINE_SECONDS` earlier.
    with _queued_for_room(observed) as admitted:
        if not admitted:
            return ""
        return _run_subject_suite(prc, timeout, observed)


def _run_subject_suite(prc, timeout, observed):
    with head_subject_checkout() as subject:
        if observed is not None:
            observed["subject_head"] = subject_head_sha(subject)
        if subject is None:
            return ""
        # A SUBJECT THAT CANNOT SEE THE MACHINE'S DATA IS NOT A CHECKOUT OF HEAD, so the suite is
        # not run against it at all -- see `overlay_shortfall`. Returning "" routes it through the
        # UNPROVEN fail-safe that already exists, so nothing is recorded and no manufactured red
        # reaches the register. The reason travels on `observed` to the census's own surface,
        # because an UNPROVEN whose cause is not stated is the silence this control exists to end.
        shortfall = overlay_shortfall(subject)
        if shortfall:
            if observed is not None:
                observed["overlay_shortfall"] = shortfall
            sys.stderr.write(
                "[head-green-census] the subject checkout cannot see the machine's untracked "
                "data, so it is not a checkout of HEAD -- UNPROVEN, suite not run. {}\n".format(
                    "; ".join(shortfall)))
            sys.stderr.flush()
            return ""
        # PYTEST'S TEMP ROOTS GO ON REAL DISK, not on the tmpfs (2026-09-02).
        #
        # This function already puts its SUBJECT on `/var/tmp` and says why: *"on this box `/tmp`
        # is a tmpfs -- a ~130MB / 10,432-file checkout there is RAM"*. The same argument applies
        # with more force to pytest's own scratch, and nothing was making it: `tmp_path` resolves
        # under `tempfile.gettempdir()`, which is `/tmp`, so an unscoped run of ~24,000 tests wrote
        # its every temp directory into RAM.
        #
        # AND THIS DIRECTORY IS WHERE IT LANDS HARDEST. `tests/background/conftest.py` has four
        # autouse fixtures and every one takes `tmp_path`, so every test there allocates one
        # unconditionally -- which is why 820 of the 830 reds on 2026-09-02 were in that one
        # directory, all failing at fixture SETUP. A whole directory dying on an environmental
        # limit reads, in the census's own message, as 820 defects.
        #
        # Measured the same morning: `/tmp` is a 12GB tmpfs on a 24GB box, and `pytest-of-rich`
        # grew 1.67GB -> 3.36GB in one hour under three concurrent runs.
        env = dict(os.environ)
        env.setdefault("TMPDIR", str(prc.HEAD_CHECKOUT_ROOT))
        # Already admitted and reserved by `run_suite` (`_queued_for_room`), at ~11 GB.
        return _run_admitted_suite(subject, env, timeout, observed)


#: Lines of an early-exiting suite's output kept in the journal: enough for a traceback or an
#: INTERNALERROR block, short enough not to flood it. A display length, not a domain value.
EARLY_EXIT_TAIL_LINES = 40


def _run_admitted_suite(subject, env, timeout, observed: dict | None = None) -> str:
    progress = Path(tempfile.mkstemp(prefix="head_census_progress_", suffix=".tsv",
                                     dir=env.get("TMPDIR") or None)[1])
    env = dict(env)
    env[PROGRESS_ENV] = str(progress)
    memory = memory_stream_path(Path(env.get("TMPDIR") or tempfile.gettempdir()))
    with contextlib.suppress(OSError):
        memory.unlink()
    env[MEMORY_ENV] = str(memory)
    env[FIRST_ENV] = "\n".join(first_modules())
    try:
        proc = subprocess.run(pytest_argv(), cwd=str(subject), env=env,
                              capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        # "" CARRIES NO PYTEST SUMMARY, so `verdict()` still reads the run as UNPROVEN: the
        # suite as a whole was not measured and the verdict, the page and the exit code say so.
        #
        # THE STDOUT IS STILL DISCARDED -- a FAILED-line list with no "reached" set beside it
        # would be read as complete. What survives is the progress stream, which names every
        # test the run executed, so `record(reached=...)` can clear only those.
        partial = parse_progress(_read(progress))
        if observed is not None and partial["reached"]:
            observed["partial"] = partial
        sys.stderr.write(
            "[head-green-census] the suite did not finish inside {}s -- UNPROVEN. Reached {} "
            "test(s) ({} red); recorded as a PARTIAL run, unreached reds keep their state.\n"
            .format(timeout, len(partial["reached"]), len(partial["failures"])))
        sys.stderr.flush()
        return ""
    else:
        output = (proc.stdout or "") + (proc.stderr or "")
        if parse_passed_count(output) is None:
            # A SUITE THAT EXITED WITHOUT A SUMMARY IS A KILLED ONE BY ANOTHER ROUTE (2026-11-17:
            # rc unknown, 1h21m, nothing reached the journal). Before this, its output and its
            # progress stream were both thrown away, so the cause could not be found and the reds
            # it had re-observed could not be recorded. Keep both, as the timeout path does.
            partial = parse_progress(_read(progress))
            if observed is not None:
                if partial["reached"]:
                    observed["partial"] = partial
                observed["exited_early"] = "pytest exited rc={} with no summary line".format(
                    proc.returncode)
            tail = "\n".join(output.rstrip().splitlines()[-EARLY_EXIT_TAIL_LINES:])
            sys.stderr.write(
                "[head-green-census] pytest exited rc={} with no summary line -- UNPROVEN. "
                "Reached {} test(s) ({} red); recorded as a PARTIAL run. Last {} line(s) of its "
                "output:\n{}\n".format(proc.returncode, len(partial["reached"]),
                                        len(partial["failures"]), EARLY_EXIT_TAIL_LINES, tail))
            sys.stderr.flush()
            # "" for the reason the timeout path gives: a FAILED-line list with no "reached"
            # set beside it would be read as complete.
            return ""
        if observed is not None:
            # A COMPLETE run's reds are read from stdout; their crash lines only exist here.
            observed["crash"] = parse_progress(_read(progress))["crash"]
        return output
    finally:
        with contextlib.suppress(OSError):
            progress.unlink()
        _report_memory(memory)


def _report_memory(memory: Path) -> None:
    text = _read(memory)
    by_dir = memory_by_directory(text)
    if by_dir:
        sys.stderr.write("[head-green-census] cgroup MB by directory (entry/peak/rise), stream {}: "
                         "{}\n".format(memory, "; ".join(
                             "{} {}/{}/{}".format(d, r["entry"], r["peak"], r["rise"])
                             for d, r in by_dir.items())))
        steps = high_water_steps(text)
        if steps:
            sys.stderr.write("[head-green-census] cgroup high-water steps (MB): {}\n".format(
                "; ".join("{} +{}".format(m, mb) for m, mb in steps)))
        sys.stderr.flush()


def _read(path: Path) -> str:
    try:
        return path.read_text(errors="replace")
    except OSError:
        return ""


def evaluate(output: str, baseline_path: Path = BASELINE_PATH) -> dict:
    failures = parse_failures(output)
    passed = parse_passed_count(output)
    causes = parse_causes(output)
    delta = diff_against_baseline(failures, load_baseline(baseline_path))
    status, reason = verdict(delta, passed)
    if status == "NEW_RED" and causes:
        reason += " [causes: {}]".format(summarise_causes(causes))
    return {"status": status, "reason": reason, "passed": passed,
            "failures": failures, "causes": causes, **delta}


def _record_observation(result: dict) -> str:
    """Fold this run into the HEAD-red register and re-render it. Returns a one-line note.

    NEVER RAISES INTO THE CENSUS. The census's job is to measure and to page; the register is a
    downstream artefact, and a control that could not publish its own artefact must still deliver
    its verdict. The failure is REPORTED rather than swallowed -- the whole reason this register
    exists is that the census's output went to a journal nobody reads, and a silent failure here
    would recreate that one layer down.

    An UNPROVEN run records nothing. A run whose suite did not execute has observed no test to be
    green, so folding its empty failure list in would mark every standing red as fixed -- a
    control absorbing its own outage as progress, which is precisely the shape the acceptance
    list is kept human to prevent.
    """
    partial = result.get("partial")
    if result.get("status") == "UNPROVEN" and not partial:
        # NO TEST IS RECORDED -- but the ATTEMPT is, so the register can say it is stale and the
        # draw stops offering a count no fix can move (`head_red_register.stale_attempts`).
        try:
            from background import head_red_register as reg
            store = reg.record_attempt(reg.load_observed(), reason=result.get("reason") or "",
                                       head_sha=result.get("subject_head"))
            reg.save_observed(store)
            reg.write_register(store, load_baseline())
            return ("register not updated: the run proved nothing, so it observed nothing "
                    "(attempt recorded; the register reads STALE and is not drawn)")
        except Exception as exc:  # noqa: BLE001 -- see NEVER RAISES above
            return ("register not updated: the run proved nothing, so it observed nothing (and "
                    "the attempt could not be recorded: {}: {})".format(type(exc).__name__, str(exc).strip()[:160]))
    if partial:
        try:
            from background import head_red_register as reg
            store = reg.record(partial["failures"], head_sha=result.get("subject_head"),
                               passed=partial["passed"], reached=partial["reached"],
                               crash=partial.get("crash"))
            reg.save_observed(store)
            path = reg.write_register(store, load_baseline())
            return "register: PARTIAL run, {} reached, {} owed, written to {}".format(
                len(partial["reached"]), len(reg.owed(store, load_baseline())), path)
        except Exception as exc:  # noqa: BLE001 -- see NEVER RAISES above
            return "register NOT updated ({}: {}) -- the verdict below still stands".format(
                type(exc).__name__, str(exc).strip()[:160])
    try:
        from background import head_red_register as reg
        # THE SUBJECT'S SHA, NOT TODAY'S HEAD. Re-reading `prc._head_sha()` here labelled the row
        # with whatever the shared tree had advanced to by the time the suite finished -- see
        # `run_suite`'s note for the run that was live when this was found. `None` when the run
        # cannot name its subject (`--from-log`, or an unreadable checkout): an unattributed
        # observation is a fact about what we can say, and inventing a sha for it is the defect.
        store = reg.record(result.get("failures") or [], head_sha=result.get("subject_head"),
                           passed=result.get("passed"), causes=result.get("causes"),
                           crash=result.get("crash"))
        reg.save_observed(store)
        path = reg.write_register(store, load_baseline())
        return "register: {} owed, written to {}".format(
            len(reg.owed(store, load_baseline())), path)
    except Exception as exc:  # noqa: BLE001 -- see NEVER RAISES above
        return "register NOT updated ({}: {}) -- the verdict below still stands".format(
            type(exc).__name__, str(exc).strip()[:160])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--from-log", type=Path,
                    help="parse an existing pytest log instead of running the suite")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--notify", action="store_true",
                    help="send one NTFY when the verdict is NEW_RED (transition payload, R5)")
    args = ap.parse_args(argv)

    observed: dict = {}
    output = (args.from_log.read_text(errors="replace") if args.from_log
              else run_suite(observed=observed))
    result = evaluate(output)
    result["durations"] = durations_table(output)
    # Stays absent for `--from-log`: a log parsed after the fact cannot name the commit that
    # produced it, and that is exactly how this store's first row came to claim one.
    result["subject_head"] = observed.get("subject_head")
    # THE REASON, ON THE SURFACE, BEFORE ANYTHING READS IT. `verdict()` can only say "no pytest
    # summary" -- true, and useless to whoever has to act on it. Composed here rather than
    # hand-authored a second time downstream, for the reason the notify payload records: one claim
    # with two authors is how "newly failing" survived its own correction.
    shortfall = observed.get("overlay_shortfall") or []
    if shortfall:
        result["overlay_shortfall"] = shortfall
        result["reason"] = (
            "the subject checkout could not see the machine's untracked data, so it was not a "
            "checkout of HEAD and the suite was not run -- {}".format("; ".join(shortfall)))
    if observed.get("partial"):
        result["partial"] = observed["partial"]
    if observed.get("crash") is not None:
        result["crash"] = observed["crash"]
    if observed.get("exited_early"):
        result["reason"] = observed["exited_early"]
    if observed.get("deferred"):
        result["deferred"] = observed["deferred"]
        result["reason"] = ("the memory governor deferred the census, so the suite was not run -- "
                            "{}".format(observed["deferred"]))
    register = _record_observation(result)

    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print("{}: {}".format(result["status"], result["reason"]))
        print("  " + register)
        if result.get("causes"):
            print("  causes   " + summarise_causes(result["causes"]))
        crash = result.get("crash") or {}
        for name in result["new_red"]:
            print("  NEW RED  " + name + ("   -- " + crash[name] if crash.get(name) else ""))
        for name in result["fixed"]:
            print("  FIXED    " + name + "   (prune it from the baseline)")
        for row in result["durations"]:
            print("  SLOW     " + row)

    if args.notify and result["status"] == "NEW_RED":
        try:
            from background.notify import notify
            # THE ALARM SENDS THE VERDICT'S OWN SENTENCE, and that is the whole point of this
            # line (2026-09-02). `bc57c8e30` abolished "newly failing" -- the word that made four
            # absolute counts read to the director as a rising delta -- and mechanised the repair
            # in `verdict()` only. This payload was a SECOND, hand-authored copy of the same
            # claim, so it went on saying "830 newly failing test(s) at HEAD" on the one channel
            # he actually reads, while the test pinning the correction passed. One correction,
            # two surfaces, one edited.
            #
            # Composing the payload FROM `result["reason"]` is what stops that recurring: the
            # numbers, their populations and the causes now have exactly one author, so the two
            # surfaces cannot disagree again without the verdict itself being wrong.
            # AND IT CARRIES THE FATE OF ITS OWN OBSERVATION (2026-09-02, third finding of the
            # day on this control). `_record_observation` NEVER RAISES -- right, a downstream
            # artefact must not eat the verdict -- but its note went only to stdout, and this
            # process's stdout is a systemd journal. So the alarm said "830 red" and said nothing
            # about whether those 830 had actually been STORED, which is the one thing that
            # decides whether the hour the census just spent produced an observation or nothing.
            #
            # This is the register's own founding complaint one level up: the census's output
            # went to a journal nobody reads. A fail-closed verdict composed into an artefact no
            # published surface reads is not a control, and `register` is exactly that artefact.
            notify(
                "[HEAD-GREEN] {}\n  {}\n  {}".format(
                    result["reason"], register, "\n  ".join(result["new_red"][:12])),
                kind="real_alarm",
                headers={"X-Tags": "rotating_light", "X-Priority": "high"},
            )
        except Exception as exc:  # noqa: BLE001 -- a dead channel must not eat the verdict
            print("  ! notify failed: {}".format(type(exc).__name__), file=sys.stderr)

    return 1 if result["status"] == "NEW_RED" else 0


if __name__ == "__main__":
    sys.exit(main())

"""Tests for background/health_check.py."""

import ast
import re
import subprocess
import sys
from pathlib import Path

import pytest

from background import health_check
from tools import python_code_text


def _mock_panes(names: list[str]):
    return {n: "python3" for n in names}


class TestCheckStaleDependencies:
    """Idle-hole #8 (ADVISOR_STEER_OVERNIGHT.md, 2026-07-11): a real
    hot-lane-designated atom (D3) sat unselected for ~90 minutes because its
    depends_on required an atom at its full target level while that
    dependency was correctly, deliberately parked below target for an
    unrelated, deferred reason. This check surfaces (does not assert as bugs)
    every non-idle atom blocked by an idle dependency."""

    def test_returns_none_for_empty_map(self, tmp_path, monkeypatch):
        map_path = tmp_path / "maturity_map.yaml"
        map_path.write_text("[]\n")
        monkeypatch.setattr(health_check, "PROJECT_DIR", tmp_path)
        assert health_check._check_stale_dependencies() is None

    def test_flags_build_atom_blocked_by_idle_dependency(self, tmp_path, monkeypatch):
        map_path = tmp_path / "docs" / "design"
        map_path.mkdir(parents=True)
        (map_path / "maturity_map.yaml").write_text("""
- id: hot_lane_atom
  level_current: 0
  level_target: 3
  loop_stage: build
  depends_on: [blocker_atom]
- id: blocker_atom
  level_current: 2
  level_target: 3
  loop_stage: idle
""")
        monkeypatch.setattr(health_check, "PROJECT_DIR", tmp_path)
        result = health_check._check_stale_dependencies()
        assert result is not None
        assert "hot_lane_atom" in result
        assert "blocker_atom" in result

    def test_does_not_flag_atom_blocked_by_a_non_idle_dependency(self, tmp_path, monkeypatch):
        map_path = tmp_path / "docs" / "design"
        map_path.mkdir(parents=True)
        (map_path / "maturity_map.yaml").write_text("""
- id: hot_lane_atom
  level_current: 0
  level_target: 3
  loop_stage: build
  depends_on: [blocker_atom]
- id: blocker_atom
  level_current: 0
  level_target: 3
  loop_stage: build
""")
        monkeypatch.setattr(health_check, "PROJECT_DIR", tmp_path)
        assert health_check._check_stale_dependencies() is None

    def test_does_not_flag_atom_with_no_real_gap(self, tmp_path, monkeypatch):
        map_path = tmp_path / "docs" / "design"
        map_path.mkdir(parents=True)
        (map_path / "maturity_map.yaml").write_text("""
- id: already_done_atom
  level_current: 3
  level_target: 3
  loop_stage: build
  depends_on: [blocker_atom]
- id: blocker_atom
  level_current: 0
  level_target: 3
  loop_stage: idle
""")
        monkeypatch.setattr(health_check, "PROJECT_DIR", tmp_path)
        assert health_check._check_stale_dependencies() is None

    def test_does_not_flag_idle_atom_itself(self, tmp_path, monkeypatch):
        map_path = tmp_path / "docs" / "design"
        map_path.mkdir(parents=True)
        (map_path / "maturity_map.yaml").write_text("""
- id: idle_atom
  level_current: 0
  level_target: 3
  loop_stage: idle
  depends_on: [blocker_atom]
- id: blocker_atom
  level_current: 0
  level_target: 3
  loop_stage: idle
""")
        monkeypatch.setattr(health_check, "PROJECT_DIR", tmp_path)
        assert health_check._check_stale_dependencies() is None

    def test_flags_missing_dependency_id(self, tmp_path, monkeypatch):
        map_path = tmp_path / "docs" / "design"
        map_path.mkdir(parents=True)
        (map_path / "maturity_map.yaml").write_text("""
- id: hot_lane_atom
  level_current: 0
  level_target: 3
  loop_stage: build
  depends_on: [nonexistent_atom]
""")
        monkeypatch.setattr(health_check, "PROJECT_DIR", tmp_path)
        result = health_check._check_stale_dependencies()
        assert result is not None
        assert "nonexistent_atom" in result

    def test_real_maturity_map_e2_not_flagged_as_stale(self):
        """E2_revenue_reconciliation is a real, deliberate depends_on block
        (documented in its own simplifications) -- confirm the real map
        either doesn't flag it, or (if flagged) it's clearly not a false
        'all clear' claim. This is a live-data smoke test, not asserting a
        specific outcome, since the real map legitimately changes over time."""
        result = health_check._check_stale_dependencies()
        # Just confirm the check runs cleanly against the real map (no crash).
        assert result is None or isinstance(result, str)


class TestCheckPixelVerificationCapability:
    """ADVISOR_STEER_BROWSER_REGRESSION.md (2026-07-11): pixel-verification
    capability is a standing harness invariant -- if it breaks, it must be an
    alarmed health-check failure, not a silently-reasoned-around caveat."""

    def test_returns_none_when_playwright_available(self):
        # Real invocation, not a mock: this machine genuinely has Playwright in
        # the main worktree's `node_modules/` (`npx --no-install playwright
        # --version` -> `Version 1.62.0`, re-proven 2026-09-17).
        #
        # The comment this replaces cited a 2026-07-11 live pixel check as the
        # standing proof, and by 2026-09-17 that was a two-month-old claim about
        # the world being re-asserted on every run. It went red -- truthfully,
        # on its own terms -- the first time it was run from a linked worktree,
        # and the red said "the machine has lost Playwright" when the machine
        # had lost nothing. See the cwd-independence control below: THAT is the
        # leg which grades the anchoring, and this one is now only asking
        # whether the dependency is installed at all.
        assert health_check._check_pixel_verification_capability() is None

    def test_the_answer_does_not_depend_on_the_callers_cwd(self, tmp_path, monkeypatch):
        """R15 defect: the probe answered "does THIS CHECKOUT have node_modules"
        while claiming a property of the MACHINE.

        `npx --no-install` resolves by walking UP from its cwd, and
        `node_modules/` is gitignored -- so it exists only in the main worktree.
        Called from a linked worktree (or any other directory), the pre-fix
        probe reported the capability LOST while the identical probe returned
        `Version 1.62.0` from the main tree. A whole Lane 0 delivery item was
        spent establishing that nothing was broken.

        Keyed to the PROPERTY (the answer is the same from everywhere), not to
        today's answer, so it stays honest if the machine really does lose
        Playwright -- then this and the test above go red TOGETHER, which is the
        true reading.

        MUTATION-PROVEN: drop the `cwd=` argument from the `subprocess.run` call
        in `_check_pixel_verification_capability` and this reds, because
        `tmp_path` has no `node_modules` at or above it. The three mocked tests
        below CANNOT catch that mutation -- they stub `subprocess.run` with
        `lambda *a, **k`, which swallows `cwd` without grading it -- so this is
        the only leg holding the anchoring.
        """
        monkeypatch.chdir(tmp_path)
        # Teeth: prove the cwd really is a place where a cwd-relative probe
        # would fail, so a pass here cannot be an accident of the sandbox.
        assert not (tmp_path / "node_modules").exists()
        assert not any((p / "node_modules").exists() for p in tmp_path.parents)

        assert health_check._check_pixel_verification_capability() is None

    def test_the_root_it_probes_is_the_tree_that_holds_the_dependency(self):
        """The resolver must name the MAIN worktree -- the one checkout where a
        gitignored `node_modules/` can live -- from whichever tree this runs in.

        Separate from the control above because they fail for different reasons
        and a reader deserves to know which: that one says "the answer moved
        with my cwd", this one says "the anchor points at the wrong tree".
        """
        root = health_check._pixel_verification_root()
        assert (root / "package.json").is_file(), f"{root} is not a checkout"
        # The shared `.git` lives in the main tree, and `common_git_dir` is the
        # one resolver for it -- so the anchor is the main tree by construction,
        # not by a path string this test would have to hand-maintain.
        assert (root / ".git").exists(), f"{root} is not the MAIN worktree"

    def test_it_sees_a_missing_browser_binary_and_not_only_a_missing_package(
        self, tmp_path, monkeypatch
    ):
        """R15 FAIL-OPEN: `playwright --version` answers from the npm PACKAGE.

        Empty `~/.cache/ms-playwright` and the pre-fix probe still reported
        "available" while every real pixel check failed -- in a control
        CLAUDE.md treats as load-bearing ("done means the rendered value
        changed"). The npm package being installed is not the browser being
        installed, and only the second one renders a pixel.

        ONE CONTROL OVER THE WHOLE PARTITION, because a guard that refuses
        EVERYTHING passes the missing leg on its own -- and this probe's whole
        history is false reds (a linked-worktree artefact cost a full Lane 0
        item on 2026-09-17). The available leg is what stops the fix becoming
        the previous defect wearing new clothes.

        Both legs are driven for real, not mocked: `PLAYWRIGHT_BROWSERS_PATH`
        relocates the cache Playwright resolves against, so leg 1 is a genuine
        end-to-end run against a cache that genuinely lacks the binary.

        MUTATION-PROVEN: revert the invocation to `["npx", "--no-install",
        "playwright", "--version"]` and leg 1 reds -- the version check answers
        `Version 1.62.0` no matter what the cache holds.
        """
        # LEG 1 -- the rare branch, asserted REACHABLE before asserting what it
        # says. Teeth: the cache is real, empty, and not the machine's own.
        empty_cache = tmp_path / "ms-playwright"
        empty_cache.mkdir()
        assert not any(empty_cache.iterdir())
        monkeypatch.setenv("PLAYWRIGHT_BROWSERS_PATH", str(empty_cache))

        missing = health_check._check_pixel_verification_capability()
        assert missing is not None, (
            "probe reported pixel verification available against a cache holding no "
            "browser at all -- this is the fail-open, still open"
        )
        # It must fail for the RIGHT reason. These two assertions are what
        # separate "saw the missing binary" from "npx broke and everything
        # reds": the package still resolved, and the refusal names the browser
        # and the path it looked in.
        assert "not installed at" in missing, missing
        assert "chromium-headless-shell" in missing, missing
        assert str(empty_cache) in missing, missing

        # LEG 2 -- the real cache on this machine. Keyed to the property, not to
        # today's answer: if the machine genuinely loses the headless shell,
        # THIS is the leg that should red, and it should red truthfully.
        monkeypatch.delenv("PLAYWRIGHT_BROWSERS_PATH", raising=False)
        assert health_check._check_pixel_verification_capability() is None, (
            "probe reports unavailable on a machine where a headless chromium "
            "launch renders (verified 2026-09-17) -- a fail-closed red on a "
            "correct machine is the defect this probe already paid for once"
        )

    def test_the_required_browsers_are_all_names_playwright_still_uses(self):
        """FAIL-CLOSED needs a reachability leg of its own.

        `REQUIRED_PIXEL_BROWSERS` holds Playwright's own browser names, and the
        probe refuses when one is absent from `install --dry-run`. That refusal
        is correct when Playwright drops a browser -- and indistinguishable
        from a TYPO, or from Playwright renaming one, either of which would
        wedge the health check permanently red for a reason no reader could
        act on.

        So: parse the REAL dry-run output and assert every required name is a
        name Playwright still answers about. This grades the parser against
        Playwright's actual format too -- a format change breaks it here, where
        the message says so, rather than as a standing alarm elsewhere.
        """
        result = subprocess.run(
            ["npx", "--no-install", "playwright", "install", "--dry-run"],
            cwd=str(health_check._pixel_verification_root()),
            capture_output=True, text=True, timeout=30,
        )
        assert result.returncode == 0, result.stderr[:400]

        locations = health_check._playwright_install_locations(result.stdout)
        assert locations, (
            "parsed no install locations from real `playwright install --dry-run` "
            "output -- the format changed and the probe now fails closed on every run"
        )
        for name in health_check.REQUIRED_PIXEL_BROWSERS:
            assert name in locations, (
                f"{name!r} is not a browser Playwright reports on; it knows about "
                f"{sorted(locations)}"
            )

    def test_returns_warning_on_nonzero_exit(self, monkeypatch):
        class _FakeResult:
            returncode = 1
            stderr = "some npx error"

        monkeypatch.setattr(
            health_check.subprocess, "run", lambda *a, **k: _FakeResult()
        )
        result = health_check._check_pixel_verification_capability()
        assert result is not None
        assert "unavailable" in result.lower()

    def test_returns_warning_on_file_not_found(self, monkeypatch):
        def _raise(*a, **k):
            raise FileNotFoundError("npx not found")

        monkeypatch.setattr(health_check.subprocess, "run", _raise)
        result = health_check._check_pixel_verification_capability()
        assert result is not None
        assert "npx not found" in result

    def test_returns_warning_on_timeout(self, monkeypatch):
        import subprocess as _subprocess

        def _raise(*a, **k):
            raise _subprocess.TimeoutExpired(cmd="npx", timeout=15)

        monkeypatch.setattr(health_check.subprocess, "run", _raise)
        result = health_check._check_pixel_verification_capability()
        assert result is not None
        assert "timed out" in result.lower()

    def test_the_requirement_tracks_what_the_tree_launches_in_both_directions(
        self, tmp_path
    ):
        """`REQUIRED_PIXEL_BROWSERS` omits `chromium` because nothing here
        launches the full binary. That was a SENTENCE IN A COMMENT until
        2026-09-17, which is to say nothing decided when it stopped being true.

        This is that decision, and it grades BOTH directions, because both have
        already cost this lane a Lane 0 item:

        - a consumer appears and the requirement does not follow  -> the probe
          reports a capability green while the thing that needs it fails;
        - the requirement is asserted with no consumer             -> the false
          red of alarming on a capability no door uses.

        Keyed to the property, not to today's answer: `chromium-1234` is on
        this machine as of 2026-09-17, and the leg below still refuses to
        require it, because "it happens to be on disk" is not a consumer.
        """
        # LEG 1 -- the detector can SEE a consumer. A guard that finds nothing
        # passes the live leg on its own, so prove the partition is reachable
        # before asserting which side the tree is on. All four shapes in one
        # fixture tree: two that must be found, two that must not.
        (tmp_path / "headed.py").write_text(
            "from playwright.sync_api import sync_playwright\n"
            "def shot(p):\n"
            "    return p.chromium.launch(headless=False)\n"
        )
        (tmp_path / "accurate.mjs").write_text(
            'import { chromium } from "playwright";\n'
            'const b = await chromium.launch({ channel: "chromium" });\n'
        )
        (tmp_path / "headless.py").write_text(
            "def shot(p):\n"
            "    # headless=False would need the full binary; we do not do that\n"
            '    return p.chromium.launch(headless=True, channel="chrome")\n'
        )
        (tmp_path / "prose.py").write_text(
            '"""Explains that headless=False needs chromium-1234."""\n'
            "HEADED_IS_UNAVAILABLE = True\n"
        )
        found = _full_chromium_consumers(tmp_path)
        assert found == {"accurate.mjs", "headed.py"}, (
            f"detector must find the two real consumers and neither the headless "
            f"launch nor the prose that merely NAMES one; it found {sorted(found)}. "
            f"A grep would have flagged prose.py -- that is why this parses."
        )

        # LEG 2 -- the live tree, in whichever direction it is actually in.
        repo_root = Path(__file__).resolve().parents[2]
        live = _full_chromium_consumers(repo_root)
        if live:
            assert "chromium" in health_check.REQUIRED_PIXEL_BROWSERS, (
                f"{sorted(live)} launch the full chromium binary, but "
                f"REQUIRED_PIXEL_BROWSERS={health_check.REQUIRED_PIXEL_BROWSERS} "
                f"does not require it -- so the health check reports pixel "
                f"verification available on a machine where that launch fails. "
                f"Remedy: add 'chromium' to the constant; "
                f"`npx playwright install chromium` fixes a machine that lacks it. "
                f"A HEADED launch needs a display as well as the binary -- see "
                f"docs/design/PIXEL_VERIFICATION_ON_THIS_MACHINE.md."
            )
        else:
            assert "chromium" not in health_check.REQUIRED_PIXEL_BROWSERS, (
                "REQUIRED_PIXEL_BROWSERS requires 'chromium' while nothing in "
                "the tree launches it. That is the false red this lane has paid "
                "for twice: an alarm on a capability no door consumes. Being "
                "installed is not a reason to require it."
            )


# The trigger above needs to tell a real launch from a sentence about one, so it
# PARSES rather than greps: `background/health_check.py` and this file both
# discuss `headless=False` at length and neither launches anything.
_FULL_CHROMIUM_ARG = re.compile(
    r"""(?: headless \s* [:=] \s* false            # an explicit non-headless launch
          | channel  \s* [:=] \s* ["']chromium["'] # or Playwright's full-binary channel
        )""",
    re.VERBOSE | re.IGNORECASE,
)
_FULL_CHROMIUM_JS_CALL = re.compile(
    r"""\.launch (?:PersistentContext)? \s* \( [^)]{0,400}?""" + _FULL_CHROMIUM_ARG.pattern,
    re.VERBOSE | re.IGNORECASE,
)
# `node_modules/` is Playwright's OWN source -- it launches browsers every way
# there is, and it is not our tree. It is gitignored, so this is the same set
# `git ls-files` would give; the walk is used instead so the control still has a
# subject in a clean extract, which has no `.git` to ask.
_NOT_OUR_TREE = {".git", "node_modules", "__pycache__", ".venv", "venv", ".pytest_cache"}
# Linked worktrees under `.claude/worktrees/` are other lanes' copies of the tree, gitignored here
# too. Walking them made this test read and parse ~23 copies of the repo -- 70,721 of 74,118 `.py`
# files on 2026-10-14 -- and its cost rose and fell with how many lanes had one open, which is
# what timed out the operational-layer signal between green runs.
_LINKED_WORKTREES = (".claude", "worktrees")


def _full_chromium_consumers(root: Path) -> set[str]:
    """Paths under `root`, relative and posix, that launch the FULL chromium
    binary -- headed, or `channel="chromium"` for accurate headless rendering.

    BOTH of those need `chromium-<rev>`, which is why this is one detector and
    not two: measured 2026-09-17 with the binary absent, `headless=False` AND
    `channel="chromium", headless=True` failed with the identical
    "Executable doesn't exist at .../chromium-1234/chrome-linux64/chrome".
    Calling the gap "headed" was therefore wrong in the expensive direction --
    it reads as "we only ever render headless here, so this cannot matter",
    when what was actually unavailable was a HEADLESS mode.

    The two languages are walked by SEPARATE globs rather than one walk with a
    suffix branch, so that the text scan below provably never receives Python:
    a `.js` read and a `.py` read are different statements here, and only the
    Python one goes through `python_code_text`. That is the distinction
    `tests/architecture/test_a_control_reads_python_as_code.py` grades, and a
    branch inside one walk does not make it -- it refused the first draft.
    """
    found: set[str] = set()
    for path in sorted(root.rglob("*.py")):
        if _skip_not_our_tree(path, root):
            continue
        if _py_launches_full_chromium(_read(path)):
            found.add(path.relative_to(root).as_posix())
    for pattern in ("*.js", "*.mjs", "*.cjs"):
        for path in sorted(root.rglob(pattern)):
            if _skip_not_our_tree(path, root):
                continue
            if _FULL_CHROMIUM_JS_CALL.search(_read(path)):
                found.add(path.relative_to(root).as_posix())
    return found


def _skip_not_our_tree(path: Path, root: Path) -> bool:
    parts = path.relative_to(root).parts
    return (parts[:2] == _LINKED_WORKTREES or bool(_NOT_OUR_TREE & set(parts))
            or not path.is_file())


def _read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def _py_launches_full_chromium(source: str) -> bool:
    """True if any `*.launch(...)` call in `source` selects the full binary.

    Every read of the source here goes through `python_code_text.searchable`,
    never the raw bytes: this module's own subject is `headless=False`, and it
    and `background/health_check.py` say so in prose repeatedly. A control that
    could not tell a launch from a sentence about one would fire on its own
    documentation -- which is the class `tests/architecture/
    test_a_control_reads_python_as_code.py` exists to refuse, and it refused
    this function's first draft.

    An unparseable file falls back to the text scan rather than being read as
    innocent: another lane's syntax error must not be able to switch this
    control off, and a file we cannot parse is precisely where we know least.
    `searchable` fails closed the same way, returning the original text when it
    cannot parse -- so the fallback's reading is today's, never narrower.
    """
    searchable = python_code_text.searchable(source)
    if ".launch" not in searchable:
        return False
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return bool(_FULL_CHROMIUM_JS_CALL.search(searchable))
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Attribute):
            continue
        if node.func.attr not in ("launch", "launch_persistent_context"):
            continue
        for kw in node.keywords:
            if not isinstance(kw.value, ast.Constant):
                continue
            if kw.arg == "headless" and kw.value.value is False:
                return True
            if kw.arg == "channel" and kw.value.value == "chromium":
                return True
    return False


def test_all_processes_running_reports_ok(monkeypatch):
    from background import retro_cadence_check
    monkeypatch.setattr(health_check, "_tmux_panes", lambda: _mock_panes(list(health_check.EXPECTED_PANES.keys())))
    monkeypatch.setattr(health_check, "_running_scripts", lambda: [])
    monkeypatch.setattr(health_check, "_check_staging_age", lambda: None)
    monkeypatch.setattr(health_check, "_check_pixel_verification_capability", lambda: None)
    monkeypatch.setattr(health_check, "_check_stale_dependencies", lambda: None)
    monkeypatch.setattr(health_check, "_check_stale_running_code", lambda: None)
    # A1_learn_loop_chair L3 added a 5th always-present ok-line (retro cadence);
    # mock it too so this asserts the pane/check logic, not live retro state.
    monkeypatch.setattr(retro_cadence_check, "check_retro_staleness", lambda: None)
    # 6th always-present ok-line: exactly-one-interactive-session (2026-07-16).
    monkeypatch.setattr(health_check, "_check_single_interactive_session", lambda: None)
    # 7th always-present line: pull-loop transport health (OPS1_transport_failure_must_be_loud,
    # §9). Mock it healthy so this asserts the pane/check logic, not live transport state.
    from background import process_reconciler
    monkeypatch.setattr(process_reconciler, "evaluate_pull_loop",
                        lambda: {"status": "HEALTHY_IDLE", "alarm": False, "detail": "idle"})
    # 8th always-present line: booted-SHA deployment drift (OPS1 sub-step 5). Mock clean so this
    # asserts the pane/check logic, not live deployment state.
    monkeypatch.setattr(process_reconciler, "evaluate_boot_sha_drift",
                        lambda: {"head": "abc", "stale": []})

    all_ok, ok_lines, problem_lines = health_check.run_health_check()

    assert all_ok
    assert len(problem_lines) == 0
    # +staging +pixel +stale-code +stale-deps +retro-cadence +single-session +pull-loop +boot-sha
    assert len(ok_lines) == len(health_check.EXPECTED_PANES) + 8


def _mock_health_host_state_clean(monkeypatch):
    """Mock every host-state-dependent sub-check so run_health_check() exercises
    only the requested logic, not whatever the live host looks like. Mirrors the
    full mock set in test_all_processes_running_reports_ok, MINUS the retro
    check (the caller supplies that)."""
    monkeypatch.setattr(health_check, "_tmux_panes", lambda: _mock_panes(list(health_check.EXPECTED_PANES.keys())))
    monkeypatch.setattr(health_check, "_running_scripts", lambda: [])
    monkeypatch.setattr(health_check, "_check_staging_age", lambda: None)
    monkeypatch.setattr(health_check, "_check_pixel_verification_capability", lambda: None)
    monkeypatch.setattr(health_check, "_check_stale_dependencies", lambda: None)
    monkeypatch.setattr(health_check, "_check_stale_running_code", lambda: None)
    monkeypatch.setattr(health_check, "_check_single_interactive_session", lambda: None)
    from background import process_reconciler
    monkeypatch.setattr(process_reconciler, "evaluate_pull_loop",
                        lambda: {"status": "HEALTHY_IDLE", "alarm": False, "detail": "idle"})
    monkeypatch.setattr(process_reconciler, "evaluate_boot_sha_drift",
                        lambda: {"head": "abc", "stale": []})


def test_retro_cadence_nudge_is_live_in_health_check(monkeypatch):
    """A1_learn_loop_chair L3 ABSORPTION guard (R15 / consumed!=absorbed): the
    retro-cadence staleness check must actually be WIRED INTO run_health_check,
    not merely exist as a standalone module. Every other health_check test mocks
    check_retro_staleness away to None, so ALL of them would stay green if the
    integration block (background/health_check.py, "A1_learn_loop_chair L3") were
    deleted -- leaving the live trigger silently un-guarded. This test fails on
    that exact mutation: it proves a stale warning reaches ok_lines verbatim, and
    that a fresh state emits the 'current' line, so the nudge cannot be dropped
    from the daemon loop without turning a test red."""
    from background import retro_cadence_check
    _mock_health_host_state_clean(monkeypatch)

    # STALE: the exact warning string must surface as an informational ok-line,
    # NEVER a problem-line (a stale retro is a nudge, not a broken system), and
    # must not flip all_ok.
    sentinel = "Retro cadence STALE: sentinel-wiring-probe"
    monkeypatch.setattr(retro_cadence_check, "check_retro_staleness", lambda: sentinel)
    all_ok, ok_lines, problem_lines = health_check.run_health_check()
    assert any(sentinel in line for line in ok_lines), (
        "retro-cadence nudge is NOT wired into run_health_check -- the live "
        "trigger has been dropped from the health-check loop"
    )
    assert not any(sentinel in line for line in problem_lines), (
        "a stale retro must be informational, never a hard problem-line"
    )
    assert all_ok, f"stale retro must not flip all_ok: {problem_lines}"

    # FRESH: the 'current' confirmation line must appear.
    monkeypatch.setattr(retro_cadence_check, "check_retro_staleness", lambda: None)
    _all_ok, ok_lines_fresh, _p = health_check.run_health_check()
    assert any("retrospective cadence current" in line for line in ok_lines_fresh)


def test_missing_process_reported_as_problem(monkeypatch):
    present = {k: "python3" for k in health_check.EXPECTED_PANES if k != "staging-watcher"}
    monkeypatch.setattr(health_check, "_tmux_panes", lambda: present)
    monkeypatch.setattr(health_check, "_running_scripts", lambda: [])
    monkeypatch.setattr(health_check, "_check_staging_age", lambda: None)

    all_ok, ok_lines, problem_lines = health_check.run_health_check()

    assert not all_ok
    assert any("staging-watcher" in line for line in problem_lines)


def test_process_running_without_tmux_pane_still_passes(monkeypatch):
    from background import retro_cadence_check
    present = {k: "python3" for k in health_check.EXPECTED_PANES if k != "staging-watcher"}
    monkeypatch.setattr(health_check, "_tmux_panes", lambda: present)
    monkeypatch.setattr(health_check, "_running_scripts", lambda: ["python3 background/staging_watcher.py"])
    monkeypatch.setattr(health_check, "_check_staging_age", lambda: None)
    # Mock the machine-state-dependent checks so this asserts the intended
    # pane/process logic, not whatever the live host happens to look like
    # (a genuinely-stale real daemon would otherwise flip all_ok here).
    monkeypatch.setattr(health_check, "_check_pixel_verification_capability", lambda: None)
    monkeypatch.setattr(health_check, "_check_stale_dependencies", lambda: None)
    monkeypatch.setattr(health_check, "_check_stale_running_code", lambda: None)
    # _check_single_interactive_session and the retro-cadence check are ALSO
    # host-state reads (real `claude` process count; real retro file mtimes) —
    # mock them too, exactly as test_all_processes_running_reports_ok does.
    # Omitting the interactive-session mock made this test flip red whenever a
    # duplicate/ghost `claude` session happened to be alive on the host, which
    # wedged the publish gate (rc=1) with no code regression at all
    # (2026-07-16). A unit test must not depend on live host process state.
    monkeypatch.setattr(health_check, "_check_single_interactive_session", lambda: None)
    monkeypatch.setattr(retro_cadence_check, "check_retro_staleness", lambda: None)

    all_ok, ok_lines, problem_lines = health_check.run_health_check()

    assert all_ok, f"unexpected problems: {problem_lines}"


def test_stale_staging_message_reported_as_problem(monkeypatch):
    monkeypatch.setattr(health_check, "_tmux_panes", lambda: _mock_panes(list(health_check.EXPECTED_PANES.keys())))
    monkeypatch.setattr(health_check, "_running_scripts", lambda: [])
    monkeypatch.setattr(health_check, "_check_staging_age", lambda: "Unactioned messages: from_rich_001.md (3.5h old)")

    all_ok, ok_lines, problem_lines = health_check.run_health_check()

    assert not all_ok
    assert any("from_rich_001.md" in line for line in problem_lines)


def test_main_returns_0_when_all_ok(monkeypatch, tmp_path):
    monkeypatch.setattr(health_check, "_tmux_panes", lambda: _mock_panes(list(health_check.EXPECTED_PANES.keys())))
    monkeypatch.setattr(health_check, "_running_scripts", lambda: [])
    monkeypatch.setattr(health_check, "_check_staging_age", lambda: None)
    # Mock machine-state-dependent checks -- otherwise a genuinely-stale real
    # daemon (or a broken Playwright) on the host running the suite would make
    # this "all ok" test fail for reasons unrelated to main()'s own logic.
    monkeypatch.setattr(health_check, "_check_pixel_verification_capability", lambda: None)
    monkeypatch.setattr(health_check, "_check_stale_dependencies", lambda: None)
    monkeypatch.setattr(health_check, "_check_stale_running_code", lambda: None)
    monkeypatch.setattr(health_check, "LOG_FILE", tmp_path / "health.md")
    monkeypatch.setattr(health_check, "notify", lambda *a, **k: None)
    monkeypatch.setattr(sys, "argv", ["health_check.py"])

    rc = health_check.main()
    assert rc == 0


def test_main_returns_1_and_sends_ntfy_on_failure(monkeypatch, tmp_path):
    present = {k: "python3" for k in health_check.EXPECTED_PANES if k != "staging-watcher"}
    monkeypatch.setattr(health_check, "_tmux_panes", lambda: present)
    monkeypatch.setattr(health_check, "_running_scripts", lambda: [])
    monkeypatch.setattr(health_check, "_check_staging_age", lambda: None)
    monkeypatch.setattr(health_check, "LOG_FILE", tmp_path / "health.md")
    monkeypatch.setattr(sys, "argv", ["health_check.py"])

    sent = []
    monkeypatch.setattr(health_check, "notify", lambda msg, **k: sent.append(msg))

    rc = health_check.main()
    assert rc == 1
    assert len(sent) == 1
    assert "DEGRADED" in sent[0]


def test_all_expected_panes_are_checked():
    assert "staging-watcher" in health_check.EXPECTED_PANES
    assert "dispatcher" not in health_check.EXPECTED_PANES   # retired 2026-10-15 (NTFY mothball)
    assert "sim-runner" in health_check.EXPECTED_PANES


def test_ok_lines_include_staging_check_when_clean(monkeypatch):
    monkeypatch.setattr(health_check, "_tmux_panes", lambda: _mock_panes(list(health_check.EXPECTED_PANES.keys())))
    monkeypatch.setattr(health_check, "_running_scripts", lambda: [])
    monkeypatch.setattr(health_check, "_check_staging_age", lambda: None)

    all_ok, ok_lines, _ = health_check.run_health_check()
    assert any("staging" in line.lower() or "Staging" in line for line in ok_lines)


def test_multiple_missing_panes_reported(monkeypatch):
    monkeypatch.setattr(health_check, "_tmux_panes", lambda: {})
    monkeypatch.setattr(health_check, "_running_scripts", lambda: [])
    monkeypatch.setattr(health_check, "_check_staging_age", lambda: None)

    all_ok, _, problem_lines = health_check.run_health_check()

    assert not all_ok
    assert len(problem_lines) >= len(health_check.EXPECTED_PANES)


def test_main_writes_to_log_file(monkeypatch, tmp_path):
    monkeypatch.setattr(health_check, "_tmux_panes", lambda: _mock_panes(list(health_check.EXPECTED_PANES.keys())))
    monkeypatch.setattr(health_check, "_running_scripts", lambda: [])
    monkeypatch.setattr(health_check, "_check_staging_age", lambda: None)
    log = tmp_path / "health.md"
    monkeypatch.setattr(health_check, "LOG_FILE", log)
    monkeypatch.setattr(health_check, "notify", lambda *a, **k: None)
    monkeypatch.setattr(__import__("sys"), "argv", ["health_check.py"])

    health_check.main()

    assert log.exists()


def test_expected_panes_count_is_nonzero():
    assert len(health_check.EXPECTED_PANES) > 0


def test_run_health_check_returns_three_values(monkeypatch):
    monkeypatch.setattr(health_check, "_tmux_panes", lambda: _mock_panes(list(health_check.EXPECTED_PANES.keys())))
    monkeypatch.setattr(health_check, "_running_scripts", lambda: [])
    monkeypatch.setattr(health_check, "_check_staging_age", lambda: None)
    result = health_check.run_health_check()
    assert len(result) == 3


def test_ok_lines_are_all_strings(monkeypatch):
    monkeypatch.setattr(health_check, "_tmux_panes", lambda: _mock_panes(list(health_check.EXPECTED_PANES.keys())))
    monkeypatch.setattr(health_check, "_running_scripts", lambda: [])
    monkeypatch.setattr(health_check, "_check_staging_age", lambda: None)
    all_ok, ok_lines, problem_lines = health_check.run_health_check()
    assert all(isinstance(line, str) for line in ok_lines)
    assert all(isinstance(line, str) for line in problem_lines)


# ── _check_stale_running_code() (2026-07-13, R3 two-strike redesign -- the
# same "committed != running" incident already found once for sim_runner.py
# ("stale pre-fix code loaded since 14:14") recurred a second time
# (ANTI_LIVELOCK_AND_WIDTH.md's own fix sat committed for 17 real minutes
# while the live process kept running the pre-fix code) -- a manual
# restart is no longer sufficient the second time; this is the mechanism.) ──

def _fake_ps_lstart_output(entries):
    """entries: list of (lstart_str, args_str). Mimics `ps -eo lstart,args`'s
    real fixed-width output (24-char lstart column + a space + args)."""
    header = "                  STARTED CMD\n"
    lines = [f"{lstart:<24} {args}" for lstart, args in entries]
    return header + "\n".join(lines)


class TestCheckStaleRunningCode:
    def test_no_processes_running_returns_none(self, monkeypatch):
        monkeypatch.setattr(health_check.subprocess, "check_output", lambda *a, **k: _fake_ps_lstart_output([]))
        assert health_check._check_stale_running_code() is None

    def test_process_started_after_script_modified_is_clean(self, monkeypatch, tmp_path):
        script_dir = tmp_path / "background"
        script_dir.mkdir()
        script = script_dir / "sim_runner.py"
        script.write_text("# v1")
        monkeypatch.setattr(health_check, "PROJECT_DIR", tmp_path)
        # ps reports a start time comfortably AFTER the file's own mtime
        from datetime import datetime, timedelta
        mtime_dt = datetime.fromtimestamp(script.stat().st_mtime)
        started = (mtime_dt + timedelta(minutes=5)).strftime("%a %b %d %H:%M:%S %Y")
        monkeypatch.setattr(
            health_check.subprocess, "check_output",
            lambda *a, **k: _fake_ps_lstart_output([(started, "python3 background/sim_runner.py")]),
        )
        assert health_check._check_stale_running_code() is None

    def test_process_started_before_script_modified_is_flagged(self, monkeypatch, tmp_path):
        script_dir = tmp_path / "background"
        script_dir.mkdir()
        script = script_dir / "sim_runner.py"
        script.write_text("# v1")
        monkeypatch.setattr(health_check, "PROJECT_DIR", tmp_path)
        from datetime import datetime, timedelta
        mtime_dt = datetime.fromtimestamp(script.stat().st_mtime)
        started = (mtime_dt - timedelta(minutes=17)).strftime("%a %b %d %H:%M:%S %Y")
        monkeypatch.setattr(
            health_check.subprocess, "check_output",
            lambda *a, **k: _fake_ps_lstart_output([(started, "python3 background/sim_runner.py")]),
        )
        result = health_check._check_stale_running_code()
        assert result is not None
        assert "sim-runner" in result
        assert "17min" in result or "18min" in result  # rounding tolerance

    def test_process_not_found_at_all_is_not_flagged_here(self, monkeypatch, tmp_path):
        """A genuinely-not-running daemon is the EXISTING pane/process
        check's job (a real problem, reported separately) -- this function
        only judges staleness for processes it can actually find running."""
        monkeypatch.setattr(health_check, "PROJECT_DIR", tmp_path)
        monkeypatch.setattr(health_check.subprocess, "check_output", lambda *a, **k: _fake_ps_lstart_output([]))
        assert health_check._check_stale_running_code() is None

    def test_tmux_launcher_line_does_not_masquerade_as_the_daemon(self, monkeypatch, tmp_path):
        """2026-07-13 precision-fix regression guard (found live): a lingering
        `tmux new-session ... python3 background/X.py` launcher process, alive
        since the ORIGINAL session creation, names the script as an ARGUMENT.
        The previous 'script in args' match picked up its ancient start time
        and reported a FRESHLY-RESTARTED daemon as stale. The launcher's own
        executable is `tmux`, not python, so it must be ignored; the real,
        newer `python3 background/X.py` process is the one that counts."""
        script_dir = tmp_path / "background"
        script_dir.mkdir()
        script = script_dir / "sim_runner.py"
        script.write_text("# v2")
        monkeypatch.setattr(health_check, "PROJECT_DIR", tmp_path)
        from datetime import datetime, timedelta
        mtime_dt = datetime.fromtimestamp(script.stat().st_mtime)
        ancient = (mtime_dt - timedelta(days=10)).strftime("%a %b %d %H:%M:%S %Y")   # the tmux launcher
        fresh = (mtime_dt + timedelta(minutes=3)).strftime("%a %b %d %H:%M:%S %Y")    # the real restarted daemon
        monkeypatch.setattr(
            health_check.subprocess, "check_output",
            lambda *a, **k: _fake_ps_lstart_output([
                (ancient, "tmux new-session -d -s sim-runner -c /home/rich/synthetic-enterprise python3 background/sim_runner.py"),
                (ancient, "sh -c python3 background/sim_runner.py"),   # the wrapper shell -- also not the daemon
                (fresh, "python3 background/sim_runner.py"),           # the real, fresh daemon
            ]),
        )
        # Fresh daemon started AFTER the script's mtime -> not stale, despite
        # the ancient tmux/sh lines naming the same script.
        assert health_check._check_stale_running_code() is None

    def test_latest_python_process_wins_over_an_older_orphan(self, monkeypatch, tmp_path):
        """If a restart briefly leaves an old python orphan alongside the new
        process, the authoritative (latest-started) one decides staleness --
        a completed restart must read green even before the orphan exits."""
        script_dir = tmp_path / "background"
        script_dir.mkdir()
        script = script_dir / "sim_runner.py"
        script.write_text("# v2")
        monkeypatch.setattr(health_check, "PROJECT_DIR", tmp_path)
        from datetime import datetime, timedelta
        mtime_dt = datetime.fromtimestamp(script.stat().st_mtime)
        old = (mtime_dt - timedelta(minutes=30)).strftime("%a %b %d %H:%M:%S %Y")
        new = (mtime_dt + timedelta(minutes=2)).strftime("%a %b %d %H:%M:%S %Y")
        monkeypatch.setattr(
            health_check.subprocess, "check_output",
            lambda *a, **k: _fake_ps_lstart_output([
                (old, "python3 background/sim_runner.py"),
                (new, "python3 background/sim_runner.py"),
            ]),
        )
        assert health_check._check_stale_running_code() is None

    def test_ps_failure_degrades_gracefully(self, monkeypatch):
        def _boom(*a, **k):
            raise OSError("ps unavailable")
        monkeypatch.setattr(health_check.subprocess, "check_output", _boom)
        assert health_check._check_stale_running_code() is None

    # ── stale_daemon_sessions() -- the ACTION half (2026-07-16, Item 3 "a restart
    #    must deploy current HEAD"). start_worker.sh kills exactly these before its
    #    start block, so a re-run stops leaving stale code running. ────────────────
    def test_stale_session_is_named_for_restart(self, monkeypatch, tmp_path):
        """A daemon running code OLDER than its committed script is returned by NAME,
        so start_worker.sh can kill+respawn it onto current HEAD. This is the whole
        point of Item 3: detection existed, action did not."""
        script_dir = tmp_path / "background"
        script_dir.mkdir()
        (script_dir / "sim_runner.py").write_text("# v2")
        monkeypatch.setattr(health_check, "PROJECT_DIR", tmp_path)
        from datetime import datetime, timedelta
        mtime_dt = datetime.fromtimestamp((script_dir / "sim_runner.py").stat().st_mtime)
        started = (mtime_dt - timedelta(minutes=17)).strftime("%a %b %d %H:%M:%S %Y")
        monkeypatch.setattr(
            health_check.subprocess, "check_output",
            lambda *a, **k: _fake_ps_lstart_output([(started, "python3 background/sim_runner.py")]),
        )
        assert health_check.stale_daemon_sessions() == ["sim-runner"]

    def test_fresh_session_is_not_named(self, monkeypatch, tmp_path):
        """R15 mutation counterpart: a daemon started AFTER its script's mtime is NOT
        returned -- start_worker must not needlessly kill a daemon already on HEAD
        (that would churn state every re-run and defeat 'safe to re-run')."""
        script_dir = tmp_path / "background"
        script_dir.mkdir()
        (script_dir / "sim_runner.py").write_text("# v2")
        monkeypatch.setattr(health_check, "PROJECT_DIR", tmp_path)
        from datetime import datetime, timedelta
        mtime_dt = datetime.fromtimestamp((script_dir / "sim_runner.py").stat().st_mtime)
        started = (mtime_dt + timedelta(minutes=5)).strftime("%a %b %d %H:%M:%S %Y")
        monkeypatch.setattr(
            health_check.subprocess, "check_output",
            lambda *a, **k: _fake_ps_lstart_output([(started, "python3 background/sim_runner.py")]),
        )
        assert health_check.stale_daemon_sessions() == []

    def test_not_running_session_is_not_named(self, monkeypatch, tmp_path):
        """A daemon that isn't running at all is _start_session's job to start fresh --
        stale_daemon_sessions only names LIVE-but-stale processes to kill."""
        # The scripts exist, so the missing-script guard cannot be what keeps the list empty.
        (tmp_path / "background").mkdir()
        for script in health_check.EXPECTED_PANES.values():
            (tmp_path / "background" / script).write_text("# on disk")
        monkeypatch.setattr(health_check, "PROJECT_DIR", tmp_path)
        monkeypatch.setattr(health_check.subprocess, "check_output", lambda *a, **k: _fake_ps_lstart_output([]))
        assert health_check.stale_daemon_sessions() == []

    def test_run_health_check_surfaces_stale_code_as_a_problem(self, monkeypatch, tmp_path):
        monkeypatch.setattr(health_check, "_tmux_panes", lambda: _mock_panes(list(health_check.EXPECTED_PANES.keys())))
        monkeypatch.setattr(health_check, "_running_scripts", lambda: [])
        monkeypatch.setattr(health_check, "_check_staging_age", lambda: None)
        monkeypatch.setattr(health_check, "_check_pixel_verification_capability", lambda: None)
        monkeypatch.setattr(health_check, "_check_stale_dependencies", lambda: None)
        monkeypatch.setattr(
            health_check, "_check_stale_running_code",
            lambda: "Stale running code (restart to pick up committed changes): sim-runner (sim_runner.py): running since 2026-07-12 20:29, own script modified 2026-07-13 05:35 (546min of drift)",
        )

        all_ok, ok_lines, problem_lines = health_check.run_health_check()

        assert not all_ok
        assert any("sim-runner" in line and "Stale running code" in line for line in problem_lines)


@pytest.mark.real_subprocess  # exercises the REAL tmux-backed console classification (G-T1 opt-in)
def test_multiple_interactive_sessions_is_a_problem(monkeypatch):
    """2026-07-16: >1 interactive Claude session (a ghost/duplicate) must alarm within a
    health cycle -- the Jul-15 ghost spammed for a full day undetected. One or zero is OK.

    Mocks interactive_claude_pids but lets _check_single_interactive_session reach the real
    tmux pane map for console classification -- so it opts out of the G-T1 no-spawn guard
    (OPS1 sub-step 7). The sibling TestDirectorConsoleExclusion class injects a fake pane map
    instead; this one asserts the raw-count path end to end."""
    from background import interactive_session_probe as session_watchdog
    monkeypatch.setattr(session_watchdog, "interactive_claude_pids", lambda: [111, 222])
    assert health_check._check_single_interactive_session() is not None  # alarms on 2
    monkeypatch.setattr(session_watchdog, "interactive_claude_pids", lambda: [111])
    assert health_check._check_single_interactive_session() is None      # one is fine
    monkeypatch.setattr(session_watchdog, "interactive_claude_pids", lambda: [])
    assert health_check._check_single_interactive_session() is None      # zero is fine


class TestDirectorConsoleExclusion:
    """2026-07-17: a director console open ALONGSIDE the managed session must NOT
    false-page 'MULTIPLE sessions' -- the console is a `claude
    --dangerously-skip-permissions` process too, but it lives in the director's OWN
    tmux session, not the managed one. R15 mutation coverage: prove the alarm still
    FIRES on a genuine ghost/duplicate (not merely disabled to kill the false
    positive). Synthetic pids/panes via the injection params; a fake ppid chain
    stands in for the ancestor walk so a shell-wrapped console pane is resolved."""

    # 7001 = console claude, shell-wrapped: its pane_pid is 7000 (session "work").
    # 8001/8002 = managed sessions, pane-backed directly in "claude".
    # 9001 = orphan ghost: no live pane, ppid walk terminates at 1.
    _PPID = {7001: 7000, 7000: 1, 7002: 7000, 8001: 1, 8002: 1, 9001: 1}

    def _patch_ppid(self, monkeypatch):
        from background import interactive_session_probe as session_watchdog
        monkeypatch.setattr(session_watchdog, "_ppid_of", lambda p: self._PPID.get(p))

    def test_console_plus_managed_does_not_page(self, monkeypatch):
        self._patch_ppid(monkeypatch)
        r = health_check._check_single_interactive_session(
            _pids=[7001, 8001], _pane_session={7000: "work", 8001: "claude"})
        assert r is None  # console excluded -> only the managed session counts

    def test_two_director_consoles_do_not_page(self, monkeypatch):
        self._patch_ppid(monkeypatch)
        r = health_check._check_single_interactive_session(
            _pids=[7001, 7002], _pane_session={7000: "work"})
        assert r is None  # the director may open as many of his own consoles as he likes

    def test_managed_plus_ghost_still_pages(self, monkeypatch):
        self._patch_ppid(monkeypatch)
        r = health_check._check_single_interactive_session(
            _pids=[8001, 9001], _pane_session={8001: "claude"})
        assert r is not None  # MUTATION: a real orphan ghost must still alarm

    def test_two_managed_sessions_still_page(self, monkeypatch):
        self._patch_ppid(monkeypatch)
        r = health_check._check_single_interactive_session(
            _pids=[8001, 8002], _pane_session={8001: "claude", 8002: "claude"})
        assert r is not None  # a genuine double-spawn must still alarm

    def test_empty_pane_map_never_silences(self, monkeypatch):
        self._patch_ppid(monkeypatch)
        r = health_check._check_single_interactive_session(
            _pids=[8001, 9001], _pane_session={})
        assert r is not None  # no classification possible -> fail toward the raw >1 alarm

# ── Publish-gate scope (R10, 2026-07-18): DAEMON-LIFECYCLE test module ──────────
# Validates pipeline MACHINERY (process/session lifecycle, scheduling, notify transport,
# reconciliation), never a published business surface -- so it must never wedge the live
# publish. The gate runs `-m 'not operational'`. See tests/conftest.py for the marker.
import pytest  # noqa: E402,F811
pytestmark = pytest.mark.operational

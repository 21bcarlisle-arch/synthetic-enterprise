import importlib.util as _il
import os
import pathlib
import sys

# background.ntfy_utils raises at import time if SE_NTFY_TOPIC isn't set
# (2026-07-08 topic rotation, docs/staging/NTFY_CHANNEL_HARDENING.md — no
# committed default topic any more). setdefault so a real background/.env.ntfy
# already sourced in the shell (e.g. this session's own tmux env) still wins;
# this is only a harmless fallback so collection doesn't fail for a dev/CI
# shell that hasn't loaded it. Must run before any test module imports
# background.ntfy_utils, so it lives here at conftest.py's top level, not
# inside a fixture (fixtures run too late for collection-time imports).
#
# PRESENT-BUT-EMPTY IS NOT SET, and `setdefault` cannot tell the difference. Measured 2026-09-04:
# this seat's own tmux environment exports `SE_WAKE_HMAC_KEY=` (empty), which is exactly what a
# partially-loaded `.env.ntfy` leaves behind. `setdefault` saw the name present, did nothing, and
# `ntfy_utils` captured `''` at import — falsy, so `sign_wake_message` raised and four tests failed.
#
# THE COST: every `surgical_land --merge` in the tree was refused for hours, and the publisher's
# commit with it, so nothing reached the site. It hid because a path-scoped commit never selects
# `tests/background/test_ntfy_utils.py` — only a MERGE runs the whole suite — so it read as "merges
# are broken" rather than "an empty secret is not a secret".
#
# So the fallback is keyed to USABILITY, not to presence. `or` also covers the absent case, so this
# strictly replaces `setdefault` rather than sitting beside it.
os.environ["SE_NTFY_TOPIC"] = (
    os.environ.get("SE_NTFY_TOPIC") or "pytest-fallback-topic-not-a-real-secret")
os.environ["SE_WAKE_HMAC_KEY"] = (
    os.environ.get("SE_WAKE_HMAC_KEY") or "pytest-fallback-hmac-key-not-a-real-secret")

import numpy as np
import pandas as pd
import pytest

# The sink guard's body, factored out 2026-08-21 so its coverage is inspectable rather than a
# closure inside a fixture. Loaded by explicit file location: `tests/` is not a package, and
# putting it on sys.path SHADOWS the repo root -- which broke `tools.*` resolution the first
# time I tried it, in this very file's sessionfinish hook.
_guard_spec = _il.spec_from_file_location(
    "production_surface_guard",
    pathlib.Path(__file__).resolve().parent / "production_surface_guard.py",
)
production_surface_guard = _il.module_from_spec(_guard_spec)
_guard_spec.loader.exec_module(production_surface_guard)


def pytest_configure(config):
    config.addinivalue_line(
        "markers",
        "real_ntfy: test exercises the REAL send_ntfy POST/parse internals (curl is "
        "mocked, so still no network) -- exempt from the global no-send autouse guard.",
    )
    config.addinivalue_line(
        "markers",
        "real_subprocess: test genuinely needs to spawn a tmux/claude/systemctl process "
        "-- exempt from the G-T1 no-real-session-spawn guard (OPS1 sub-step 7).",
    )
    config.addinivalue_line(
        "markers",
        "real_state_write: test genuinely needs to write a production state path "
        "-- exempt from the G-T2 no-real-state-write guard (OPS1 sub-step 7).",
    )
    config.addinivalue_line(
        "markers",
        "operational: this test validates pipeline MACHINERY (daemon/session/process "
        "lifecycle, scheduling, notification transport, reconciliation) -- NOT a published "
        "business surface. The publish gate runs `-m 'not operational'`, so a red operational "
        "test can ALARM (health_check / independent sweep) but can never wedge the live-site "
        "publish (R10 close of the 2026-07-16 overnight-wedge class). A test that asserts on / "
        "generates a published surface (LATEST.md, dashboard, report, site data, atom levels), "
        "or enforces a safety WALL, must NOT carry this marker -- it must stay blocking.",
    )
    config.addinivalue_line(
        "markers",
        "join_report_only: AO3_join_test_tier -- a SYSTEM/join test (tests/system/**) "
        "watching one of the five chain seams. The director pre-ruled the first landing "
        "REPORT-ONLY: join tests may be brittle at first and a red one would otherwise "
        "block publish, so the publish gate runs `-m 'not operational and not "
        "join_report_only'` and a red join test can ALARM but never wedge the live site. "
        "CONTAINED to tests/system/ -- this marker must never appear on a module outside "
        "that tier (it would silence a blocking content test), enforced by "
        "tests/system/test_report_only_landing.py. Removed from the gate's marker "
        "expression once the tier has run a stable week -- see docs/design/JOIN_TEST_TIER.md.",
    )
    config.addinivalue_line(
        "markers",
        "scale_report_only: AO4_scale_constraints_executable -- a standing check for one "
        "of the five production-readiness scale constraints C-S1..C-S5 (tests/system/**). "
        "Same report-only landing as the join tier and for a sharper reason: these checks "
        "MEASURE the tree as it is, and two are red on arrival by design (the "
        "money-in-duplicate drift the director cites by name, and C-S3's same-step "
        "residual). Softening a check because it went red would be R12, so the publish "
        "gate deselects them instead: `-m 'not operational and not join_report_only and "
        "not scale_report_only'`. The COMPLEMENT expression runs them, so a red still "
        "alarms. CONTAINED to tests/system/ -- enforced by "
        "tests/system/test_report_only_landing.py. Its own marker, not the join tier's, "
        "so the two promote on their own stable weeks. See "
        "docs/design/SCALE_CONSTRAINT_CHECKS.md.",
    )


# ── OPS1 sub-step 7 — test/isolation boundary (§2.4): test code CANNOT touch production ──────
# The NTFY guard above closes one channel; these close the other two the design names (G-T1
# session spawn, G-T2 state writes), each by CONSTRUCTION (an autouse guard) rather than by every
# test remembering to stub -- MAKE_IT_STICK: mechanism, not discipline. The leak that already bit
# (a test wrote the REAL .pull_loop_health.json) is exactly the G-T2 class.
_BLOCKED_SPAWN = {"tmux", "claude", "systemctl"}
# G-T2's PATH SET LIVES WITH THE SINK, NOT HERE (2026-08-21). It used to be a `_PROTECTED_WRITE_PATHS`
# tuple at this spot, and when the guard body moved to `tests/production_surface_guard.py` the tuple
# stayed behind with no consumer: adding a path to it protected nothing, and `test_isolation_guards.py`
# still instructed its R15 mutation against it -- a mutation that could no longer turn any test red.
# A guard with two path lists, one of them dead, is the FAIL-SILENT shape R15 names. There is one now:
# `production_surface_guard.PROTECTED_FILES` (individually-listed files) and `PROTECTED_SURFACES`
# (whole directories), both carrying the incident record for each entry.
#
# What it still deliberately does NOT protect: derived-artifact generators (site/data/**,
# agent_status.json, docs/reports/**). ~40 tests legitimately regenerate those in-process and a
# daemon/generator overwrites them anyway, so that is cosmetic isolation-debt to remediate
# incrementally — tracked, not rushed. `site/data/publish_provenance.json` is the named exception.


@pytest.fixture(autouse=True)
def _no_real_session_spawn(request, monkeypatch):
    """G-T1: a test may NOT spawn a real session/lifecycle process (tmux / claude / systemctl).
    subprocess.run/call/check_output all go through subprocess.Popen; patching Popen catches every
    spawn. Ordinary tools (git, python3, curl-already-mocked) pass. Opt in with @real_subprocess."""
    if request.node.get_closest_marker("real_subprocess"):
        return
    import subprocess as _sp
    real_popen = _sp.Popen

    def guarded_popen(args, *a, **k):
        if isinstance(args, str):
            first = args.split()[0] if args.split() else ""
        elif isinstance(args, (list, tuple)) and args:
            first = str(args[0])
        else:
            first = ""
        base = os.path.basename(first)
        if base in _BLOCKED_SPAWN:
            raise RuntimeError(
                f"TEST ISOLATION (G-T1): a test tried to spawn a real '{base}' process. "
                "Stub it, or mark @pytest.mark.real_subprocess if you genuinely need it."
            )
        return real_popen(args, *a, **k)

    monkeypatch.setattr(_sp, "Popen", guarded_popen)


@pytest.fixture(autouse=True)
def _no_real_landing_in_flight_records(monkeypatch, tmp_path_factory):
    """`seat_executor.run_once` settles a landing recorded in flight before it draws; a test must
    never read, settle or delete the live record in /var/tmp (`background/bounded_landing`)."""
    monkeypatch.setenv("SE_LANDING_IN_FLIGHT_DIR", str(tmp_path_factory.mktemp("in_flight")))


@pytest.fixture(autouse=True)
def _no_real_landing_gate_lock(monkeypatch):
    """A test that calls the real `surgical_land.run_gate` must not take the box-wide landing-gate
    lock: inside a landing's own gate that lock is HELD by the landing, so the test would wait on
    its own grandparent for the whole hour."""
    import tempfile
    monkeypatch.setenv("SE_LANDING_GATE_LOCK", str(
        pathlib.Path(tempfile.gettempdir()) / f"se_landing_gate_tests_{os.getpid()}.lock"))
    monkeypatch.delenv("SE_LANDING_GATE_LOCK_HELD", raising=False)


@pytest.fixture(autouse=True)
def _no_real_tick_mode(monkeypatch):
    """The director's tick mode lives in ~/.config and its spawn stamps in ~/.cache, outside the
    repo, so neither guard above sees them: without this, `off` on the box reds every route's tests
    and a test that reaches a spawn stamps the real clock the next `slow` is measured from."""
    import tempfile
    import uuid

    from background import tick_mode
    scratch = pathlib.Path(tempfile.gettempdir()) / "tick_mode_tests" / uuid.uuid4().hex
    monkeypatch.setattr(tick_mode, "MODE_FILE", scratch / "tick_mode.json")
    monkeypatch.setattr(tick_mode, "SPAWN_FILE", scratch / "spawns.json")
    monkeypatch.setattr(tick_mode, "HISTORY_FILE", scratch / "history.jsonl")
    # The guest's boot record is the box's too: a real outage inside a test's real-clock window
    # would otherwise keep a row live that the test expects expired (8 Dec, the 7 Dec outage).
    from background import seat_continuation
    monkeypatch.setattr(seat_continuation, "guest_down_spans", lambda: [])


@pytest.fixture(autouse=True)
def _advisor_provenance_stubbed(monkeypatch):
    """The advisor channel's authority check needs a signed commit on a git origin, so every test
    that judges a file in a scratch folder would read as forged. Accepted here; the real check is
    proven against a throwaway signed and unsigned origin in tests/background/test_advisor_channel.py."""
    from background import advisor_channel
    monkeypatch.setattr(advisor_channel, "verify_provenance", lambda root, name, data: None)


@pytest.fixture(autouse=True)
def _no_real_state_write(request, monkeypatch):
    """G-T2: a test may NOT write a production surface, WHATEVER PRIMITIVE IT USES.

    The body moved to `tests/production_surface_guard.py` on 2026-08-21 so its coverage is a
    testable surface rather than a closure, and so the two proven holes could be closed there
    with the evidence beside them: `builtins.open` walked past the old guard even for the
    explicitly-listed files, and `docs/staging/` -- the director's draw queue -- was not
    covered at all.

    Reads pass. tmp_path passes (it resolves under /tmp). Opt out with @real_state_write.
    """
    if request.node.get_closest_marker("real_state_write"):
        return
    production_surface_guard.install(monkeypatch)


@pytest.fixture(autouse=True)
def _no_real_ntfy_from_tests(request, monkeypatch):
    """GLOBAL, AUTOUSE (2026-07-16, director: "my phone is spamming with test messages").
    NO test run -- the publish gate's, an auto-resumed session's recovery checklist, a
    ghost's, or an interactive `pytest` -- may POST a real NTFY to the director's phone.
    Every test gets send_ntfy replaced by a recording no-op. This is THE class fix (a
    forgotten mock previously buzzed the phone with synthetic 'fake reason' / 'atom X'
    content). Belt-and-suspenders with send_ntfy's own PYTEST_CURRENT_TEST guard. Tests
    that intentionally exercise send_ntfy's real internals mark themselves
    @pytest.mark.real_ntfy (curl mocked there, so still no network)."""
    if request.node.get_closest_marker("real_ntfy"):
        # These exercise the POST/parse internals (curl mocked), which the 2026-10-15 mothball
        # bypasses; tests/background/test_ntfy_mothball.py sets it back on to prove the bypass.
        import background.ntfy_utils as _nu
        monkeypatch.setattr(_nu, "PHONE_PUSH_MOTHBALLED", False)
        return
    import background.ntfy_utils as _nu
    monkeypatch.setattr(_nu, "send_ntfy", lambda *a, **k: "conftest-suppressed")


@pytest.fixture
def sample_customer():
    return {
        "customer_id": "C1",
        "eac_kwh": 3500,
        "acquisition_date": "2016-01-01",
        "commodity": "electricity",
        "segment": "resi",
        "hedge_fraction": 0.5,
        "contract_type": "fixed_1yr",
    }


@pytest.fixture
def sample_ssp_series():
    rng = np.random.default_rng(42)
    ssp_values = rng.uniform(30, 80, 48)
    index = range(1, 49)
    return pd.Series(ssp_values, index=index)


@pytest.fixture
def sample_date_range():
    return ("2016-01-01", "2016-03-31")

def resolve_through_delegation(fn, module):
    """The function that actually holds `fn`'s BODY, following thin wrappers that only delegate.

    THE DEFECT THIS SERVES, and it cost the publisher a wedge. Four controls over the publish path
    each did `inspect.getsource(process_run_complete.generate_dashboard_json)` and asked something
    of the text: that it constructs the step ledger, that it wraps four named generator steps, that
    the test-process guard is the FIRST statement, and that the function ends by returning the
    accumulated verdict rather than a literal. Every one of those properties is real and every one
    of them is still true. `cc5cc0032` wrapped the entry point so the refusal it installs can be
    lifted again on the way out, moving the body to `_generate_dashboard_json` and leaving

        def generate_dashboard_json(json_path, git_hash="unknown"):
            with refuse_stale_producers():
                return _generate_dashboard_json(json_path, git_hash=git_hash)

    behind it. All four controls then read four lines that contain none of what they check, and all
    four went red AT HEAD -- graded in a clean extract of `c50ea7f0b`, 2026-09-23. That red is what
    `.publish_gate_state.json` carried as `episode_clean_publishes: 0` across 26 failures: one
    refactor, four blind controls, and a publisher that could not publish.

    SO THE SUBJECT IS RESOLVED, NOT NAMED. Re-pointing the four at `_generate_dashboard_json` would
    fix today and re-arm the identical trap for the next seat that has a good reason to wrap the
    entry point again -- and there was a good reason this time. This asks the question the controls
    mean: whatever `generate_dashboard_json` ULTIMATELY RUNS.

    A delegation is recognised narrowly, so that a function doing real work is never mistaken for a
    wrapper and silently skipped: the whole body, docstring aside, must be ONE statement, and it
    must contain exactly one `return <same-module function>(...)`. `with` blocks count, which is
    the shape above; a body with two statements, a bare call, or a return of anything else stops
    the walk. Stopping is the FAIL-CLOSED direction -- the caller then reads the wrapper, finds the
    property absent and reds, which is what happened here. Following too far is the dangerous one,
    and the narrowness is aimed at that.
    """
    import ast
    import inspect
    import textwrap
    import types

    seen = set()
    while True:
        try:
            tree = ast.parse(textwrap.dedent(inspect.getsource(fn))).body[0]
        except (OSError, TypeError, SyntaxError, IndexError):
            return fn
        body = [n for n in tree.body
                if not (isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant)
                        and isinstance(n.value.value, str))]
        if len(body) != 1:
            return fn
        returns = [n for n in ast.walk(body[0]) if isinstance(n, ast.Return)]
        if len(returns) != 1 or not isinstance(returns[0].value, ast.Call):
            return fn
        called = returns[0].value.func
        if not isinstance(called, ast.Name):
            return fn
        nxt = getattr(module, called.id, None)
        if not isinstance(nxt, types.FunctionType) or nxt is fn or nxt in seen:
            return fn
        seen.add(fn)
        fn = nxt


@pytest.fixture
def publish_path_body():
    """`process_run_complete`'s publish path, resolved past its wrapper.

    The subject of every source-shape control over the publish path. See
    `resolve_through_delegation` for the wedge that produced it.
    """
    from background import process_run_complete as prc

    return resolve_through_delegation(prc.generate_dashboard_json, prc)


@pytest.fixture(autouse=True, scope="session")
def fast_mode():
    """Set SIM_FAST_MODE=1 for all tests by default (session-level).

    Session scope ensures this is set before any module-scoped fixtures
    (like sim_result_2017) run and call the simulation.
    Tests that need the real Ollama-backed risk committee use:
      monkeypatch.delenv("SIM_FAST_MODE", raising=False)
    """
    import os
    os.environ["SIM_FAST_MODE"] = "1"
    yield
    os.environ.pop("SIM_FAST_MODE", None)


@pytest.fixture(autouse=True, scope="session")
def _not_inside_a_bounded_turn():
    """A suite run FROM an executor turn inherits the turn's marker, and every in-process
    `surgical_land.main` then hands off to a real systemd unit (`background/bounded_landing`): on
    22 Nov one did, from `tests/tools/test_surgical_land.py`. The turn is the process's, not the
    test's, so it is removed for the session and tests that need it set it themselves."""
    import os

    from background import bounded_landing as bl

    keys = (bl.TURN_ENV, bl.DEADLINE_ENV, bl.WORK_ID_ENV, bl.IN_UNIT_ENV)
    saved = {k: os.environ.pop(k) for k in keys if k in os.environ}
    yield
    os.environ.update(saved)


@pytest.fixture(autouse=True)
def _phase2b_book_is_put_back():
    """Every test after an in-process `run_phase2b.main` reads the book import drew (H50 L2).

    `main` rewrites fabric premises' registry EACs in the shared roster dicts and appends its wins
    to `ACQUIRED_CUSTOMERS`, and leaves both there on purpose: phase 4c sizes DD openings from the
    rewrite after `main` returns. So the reset is the caller's, and about twenty test files call
    `main` in-process (grep, 2026-10-07). Doing it here rather than in each covers the next one
    too. ~10us a call.
    """
    yield
    p2b = sys.modules.get("simulation.run_phase2b")
    # A test that stubbed the module (the book-seed refusal tests stand an `object()` in for an
    # already-imported run) drew no book, so there is none to put back; and this teardown can run
    # before that test's monkeypatch is undone. Red on origin from 5941e47a9 (2026-10-07) whenever
    # the gate selected the seed tests.
    if p2b is not None and hasattr(p2b, "start_from_the_drawn_book"):
        p2b.start_from_the_drawn_book()


@pytest.fixture(scope="session")
def phase2b_2016_2018_run(tmp_path_factory):
    """One 2016-2018 run of `run_phase2b.main`, shared by every file that reads its logs.

    In the root conftest, not tests/simulation's, so a file outside that directory can read it:
    the flat-supplier test's current arm did its own 2016-2017 run, ~830 s, in the same gate.

    Session-scoped because the gate runs its selection in one serial process: two files that each
    ran their own window cost two whole runs (test_run_phase2b_event_log.py's 2016-2017 run was 534 s
    of a 55-minute gate, SEAT_FINDING_THE_COMMIT_GATE_LOSES_ITS_HOUR_2026-11-22.md). 2016-2018
    because the world's earliest retention offer lands on 2018-02-09: a 2016-2017 window holds none,
    so every test that loops over the retention log passes on nothing there.

    `gap_ledger_path` is load-bearing: the run publishes its coupled payment gap at the end, and
    `live_ledger_guard` refuses a test process writing to the live ledger. Tests read this dict and
    must never mutate it.

    Returned with `run_phase2b.book_after_the_run()` beside it, taken before any teardown puts
    the drawn book back, so phase 4c can read this run instead of repeating it (its own run was
    1,097 s of the MSC landing's 4,604 s gate, 23 Nov). Most tests want `phase2b_2016_2018`.
    """
    from simulation.run_phase2b import book_after_the_run, main

    result = main(
        report_end="2018-12-31",
        gap_ledger_path=tmp_path_factory.mktemp("gap") / "coupled_gap_ledger.json",
    )
    return result, book_after_the_run()


@pytest.fixture(scope="session")
def phase2b_2016_2018(phase2b_2016_2018_run):
    """The shared 2016-2018 run's result dict (see `phase2b_2016_2018_run`)."""
    return phase2b_2016_2018_run[0]


# Cumulative tests EXECUTED metric (2026-07-10, director page comment:
# "Don't we want cumulative tests run, not the growth in the standard test
# set"). Forward-only instrumentation -- see tools/test_execution_metric.py
# module docstring for the full rationale (no historical log exists,
# fabricating one would violate the Anchored-noise/R-A no-fabrication rule).
def pytest_sessionfinish(session, exitstatus):
    from tools.test_execution_metric import record_execution

    reporter = session.config.pluginmanager.get_plugin("terminalreporter")
    if reporter is None:
        return
    record_execution(reporter.stats)

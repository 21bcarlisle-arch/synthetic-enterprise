"""Composition root — run the simulated world, then report on it.

WHY THIS FILE EXISTS (KNIFE pass 1, atom `KNIFE1_reporting_cycle`, 2026-08-09)
-----------------------------------------------------------------------------
`saas/reporting/annual_report.py` used to import
`simulation.run_phase4c_on_phase2b.main` at module level so that its CLI could
run the world before rendering it. That was a class-(a) crossing — the
strictly-forbidden direction of the epistemic wall (CLAUDE.md, "Architectural
Laws"): the business layer reaching into the simulated world's run harness. It
also closed a mutual-import cycle, because `run_phase4c_on_phase2b` reached
back for `annual_report.extract_report_data` to reduce its own output.

The coupling was never a *reporting* need. `extract_report_data()` and
`generate_annual_report()` are pure functions over a run-output dict, and the
report module's own docstring has said "this module does not run the
simulation" since Phase 5a. What actually needed both layers was the
COMPOSITION — "produce a world, then describe it" — and a composition root
belongs ABOVE both layers, not inside one of them.

`tools/` is that place. It is neither a company-side nor a SIM-side package
(`tests/architecture/test_epistemic_wall_ratchet.py::WALL_DIRS` walks only
`company/`, `saas/`, `sim/`, `simulation/`), and `tools/run_frozen_baseline.py`
already established the pattern of a harness script importing the run entry
point directly.

Note the shape of the fix, because it is the reusable part: the cut is NOT a
lazy import or an indirection that hides the same edge from the AST walker.
Both reporting modules genuinely no longer name `simulation` at all — importing
`saas.reporting.annual_report` no longer imports the simulation, in a script
context or any other. Laundering an edge through a module the walker does not
walk would have moved the measurement, not the dependency.

WHAT MOVED HERE
---------------
  * `annual_report.main()`'s simulation-running branch (this file's `main()`).
  * `annual_report._run_and_extract()`.
  * `run_phase4c_on_phase2b.save_run_output_json()` and its `_git_commit_hash`
    helper, plus the `RUN_OUTPUT_*` paths they write — the return edge. Saving
    the *reduced report data* is a reporting concern that the run module had
    absorbed; it is the reason the cycle existed at all.

WHAT STAYED
-----------
`python3 -m saas.reporting.annual_report` is still the RENDER-only CLI
(`--from-json` / cached data → markdown), unchanged, because that path never
needed the simulation. Only the run path moved:

    python3 -m tools.run_annual_report [--fast] [--end-year YYYY]
                                       [--save-json PATH] [--output PATH]
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from saas.reporting.annual_report import (
    DEFAULT_REPORT_DATA_PATH,
    DEFAULT_REPORT_PATH,
    LEDGER_LATEST_PATH,
    extract_report_data,
    generate_annual_report,
)
from sim.risk_committee_agent import FAST_MODE_ENV, fast_mode_enabled
from simulation.departure_level_anchor import world_level_identity
from simulation.live_population import settlement_weights_by_household
from simulation.meter_reads import SMART_METER_EXCHANGE_ENV, smart_meter_exchange_in_force
from simulation.run_phase2b import effective_report_end
from simulation.run_phase4c_on_phase2b import main as run_phase4c_on_phase2b
from simulation.settlement_clocks import reconcile_published_run_output
from tools.closing_estimate_run_money import settlement_view

#: NO CALLER SAID WHAT WINDOW IT RAN, which is a different answer from "it ran the full window"
#: and must not be able to be mistaken for one. `None` is already a live value on this parameter
#: and means UNTRUNCATED -- `main()` passes it for every run without `--end-year` -- so the
#: unstated case needs a value of its own or the fail-closed leg is unreachable. See
#: `_simulation_window`.
_WINDOW_NOT_STATED = object()

# Where a run persists its reduced report data. Moved here from
# `simulation/run_phase4c_on_phase2b.py` with `save_run_output_json()`.
RUN_OUTPUT_LATEST_PATH = Path("docs/reports/run_output_latest.json")

#: THE RUN IS WRITTEN COMPACT, and the published copy is a byte copy of it (2026-10-10). The
#: publish commits `run_output_latest.json`, and GitHub refuses any blob over 100 MiB at push:
#: the single-levy run was 123.5 MB at indent=2 and 91.5 MB compact. Every reader goes through
#: `json.load`, so the whitespace was read by nobody. This is the STOPGAP -- 8% headroom on a
#: book that grew 4.6x in a week -- and the size refusal in
#: `process_run_complete._files_over_push_limit` is what makes the next growth loud. See
#: docs/staging/SEAT_FINDING_THE_PUBLISHED_RUN_OUTGREW_GITHUBS_FILE_LIMIT_2026-10-10.md.
RUN_OUTPUT_SEPARATORS = (",", ":")


def dump_run_output(data: dict) -> str:
    """The run output as the bytes every run file on disk carries -- compact, see above."""
    return json.dumps(data, separators=RUN_OUTPUT_SEPARATORS)


#: World truth the run builds and the run output never carries. `extract_report_data` keeps a
#: whitelist of `saas/` keys, and these are the world's, so they are written here, beside the
#: run, where only harness readers look. The D5 grade of 17 Nov found that none of the three
#: reached any file, so no book could name the walk a lump crossed behind
#: (SEAT_FINDING_D5_SWITCH_ON_PRE_REGISTRATION_ROWS_4_AND_7_2026-11-17.md).
#: `prepayment_supply_events` (19 Nov): every prepayment meter's supply losses, over 3 hours
#: separately -- the floor test's first world input (energy_vulnerability_observables s.7a).
WORLD_WALK_TRUTH_KEYS = ("settlements_behind_the_walk", "later_settlements", "final_month_nets",
                         "prepayment_supply_events", "credits_behind_the_walk")


def world_walk_truth_path(run_output_path: Path) -> Path:
    """`world_walk_truth_<head>_<ts>.json` beside `run_output_<head>_<ts>.json`. It must not
    match `run_output_*.json`: about thirty readers glob that pattern for runs."""
    name = Path(run_output_path).name
    stem = name[len("run_output_"):] if name.startswith("run_output_") else name
    return Path(run_output_path).with_name("world_walk_truth_" + stem)


def write_world_walk_truth(raw_output: dict, run_output_path: Path) -> Path:
    """Write the three keys from the run's phase 2b result. A key the run did not build is
    named under `missing`, not written as an empty value."""
    phase2b = raw_output.get("phase2b") or {}
    truth = {key: phase2b[key] for key in WORLD_WALK_TRUTH_KEYS if key in phase2b}
    truth["missing"] = [key for key in WORLD_WALK_TRUTH_KEYS if key not in phase2b]
    truth["run_output"] = Path(run_output_path).name
    path = world_walk_truth_path(run_output_path)
    path.write_text(json.dumps(truth, separators=RUN_OUTPUT_SEPARATORS, default=str))
    return path
RUN_OUTPUT_VERSIONED_DIR = Path("docs/reports")


def _git_commit_hash() -> str:
    try:
        return subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            capture_output=True, text=True, check=True,
        ).stdout.strip()
    except Exception:
        return "unknown"


def _send_run_complete_ntfy(data: dict, report_path: Path) -> None:
    # Removed: per-run NTFYs from the report run are spam (one run every ~17min).
    # Claude picks up results via run_complete_*.md staging markers instead.
    pass


def write_json_list_indented(path: Path, items: list) -> None:
    """Write `json.dumps(items, indent=2)` to `path` without ever holding that whole string.

    WHY (2026-10-09). The ledger dump below was the PEAK of a production run: sampled every 15 s
    over a 400-founder `sim-runner` run, the process sat on a ~3.3 GB plateau through the
    simulation and spiked to 3,751 MB for one sample at this write -- the indent=2 text of every
    ledger event, built in memory before a byte reached disk. Element by element, each through the
    C encoder, the file is BYTE-IDENTICAL: a JSON string cannot hold a raw newline, so shifting
    each element's own indent=2 lines right by two spaces is exactly the nesting `dumps` writes.
    """
    with open(path, "w", encoding="utf-8") as handle:
        if not items:
            handle.write("[]")
            return
        handle.write("[\n")
        for index, item in enumerate(items):
            if index:
                handle.write(",\n")
            handle.write("\n".join("  " + line for line in json.dumps(item, indent=2).split("\n")))
        handle.write("\n]")


def _run_and_extract(report_end: str | None = None) -> dict:
    run_output = run_phase4c_on_phase2b(report_end=report_end)
    return extract_report_data(run_output)


def reconcile_and_stamp(
    data: dict, code_commit: str | None = None, report_end: object = _WINDOW_NOT_STATED,
    imports_off_commit: dict | None = None, code_commit_at: datetime | None = None,
) -> dict:
    """Refuse a run output that does not add up, then stamp WHICH COMMIT and WHICH WORLD made it.

    `code_commit` IS THE COMMIT THE RUN'S CODE WAS LOADED AT, captured by the caller BEFORE the
    run starts. It is a parameter and not a call to `_git_commit_hash()` here because this
    function executes at the END of a run, and HEAD at the end of a run is a different fact from
    HEAD at the start of one -- see the 2026-09-04 note below. When it is None the old
    end-of-run reading is used, which is correct only for a caller that has not run anything.

    `report_end` IS THE WINDOW BOUNDARY THE CALLER HANDED THE RUN, and it is a parameter for the
    same reason `code_commit` is: this function cannot see the arguments the simulation was
    invoked with, and re-deriving them from the environment or from a second read of `sys.argv`
    would be a copy rather than the fact. The caller must pass THE SAME LOCAL it passed to
    `run_phase4c_on_phase2b`, so the stamp and the run cannot name different windows. Defaulting
    to `_WINDOW_NOT_STATED` rather than to None is the fail-closed leg -- see `_simulation_window`.

    ONE FUNCTION BECAUSE THERE ARE TWO WRITERS AND ONLY ONE OF THEM WAS DOING ANY OF THIS
    (2026-09-04). Everything below used to live inside `save_run_output_json()`, whose only
    caller is `tools/run_phase4c_pipeline.py`. The path a PUBLISHED run actually takes is
    `background/sim_runner.py` -> `python3 -m tools.run_annual_report --save-json ...` ->
    `main()`, and `main()` wrote the reduced dict straight to disk. So:

      * the reconciliation refusal below -- which "RAISES rather than warning" because "the
        failure mode this replaces was two silent days" -- had never once run on a published
        run output; and
      * `_cache_meta` was absent from all 131 September run outputs, so its three consumers
        (`tools/generate_dashboard_data`, `tools/generate_customer_sample`,
        `saas/reporting/annual_report`) had been silently taking their fallback branch for as
        long as those fallbacks have existed.

    The dashboard one is not benign. `generate_dashboard_data` reads
    `cache_meta.get("git_commit") or _git_head()`, so with the first branch dead the site's
    published provenance names the commit HEAD happened to be at when the DASHBOARD was
    generated -- not the commit the RUN executed at. On 2026-09-04 the page said
    `git_commit = cbbeb99d3` and no simulation run has ever been produced at that commit. The
    comment guarding that line says "Real HEAD, or the honest string 'unknown' -- never a
    filename fragment dressed as a SHA"; it closed one fail-open and the dead branch above it
    opened a quieter one, because a real SHA that belongs to a different thing satisfies every
    presence check exactly as well as a fake one did.

    NO INSTANCE OF THE RECONCILIATION FAILING WAS FOUND. All 131 September artefacts pass the
    identity when it is applied to them retrospectively. This is a control that could not fire,
    not a defect it failed to catch, and it is recorded as the former.

    WHY THE WORLD IDENTITY IS HERE AND NOT ONLY ON THE VALUE-ARMS PAGE. `world_level_identity()`
    was built (`dda5a27b2`) for exactly the question a run output could not answer -- "is this
    figure from the same world as the last one?" -- and was wired to `/capabilities/` alone. The
    headline figures never got it, and the cost is concrete: net margin fell GBP 149,156 ->
    GBP 138,153 across the 2026-09-03 outage because the departure anchor was re-fitted twice
    underneath it, and nothing on the publish path could say so. A commit hash cannot answer it
    (it moves for every reason) and a timestamp cannot answer it (two runs an hour apart either
    side of a re-fit are different worlds). The digest answers it about the quantity.
    """
    # THE PAGE MUST ADD UP BEFORE IT IS WRITTEN (2026-08-28, class
    # `figures_on_a_superseded_clock`, R14). `run_output_latest.json` is what
    # `site/data/supplier.json` and `site/data/agent_status.json` are built from, so a figure on
    # a superseded clock leaving this function reaches a reader who can check it with a
    # calculator -- which is exactly what happened: the file published
    # `starting_treasury_gbp + total_net_gbp` GBP 39,962.17 above its own `final_treasury_gbp`
    # for two days. The check lives HERE and not in `saas/reporting/annual_report.py` because
    # `saas/` never imports `simulation/`, and it reads the artefact's own published figures --
    # never the phase2b scalars that produced them, which would be R15's tautology.
    #
    # It RAISES rather than warning. A run that cannot state a consistent treasury has nothing
    # publishable to say about its own solvency, and the failure mode this replaces was two
    # silent days.
    unreconciled = reconcile_published_run_output(data)
    if unreconciled:
        raise ValueError(
            "refusing to publish a run output whose own figures do not reconcile:\n  - "
            + "\n  - ".join(unreconciled)
        )

    # THE STAMP NAMES THE CODE THAT RAN, NOT HEAD WHEN THE STAMPING HAPPENED (2026-09-04).
    #
    # This line read `_git_commit_hash()`, evaluated here -- after the simulation. The versioned
    # filename beside it is minted by `background/sim_runner.run_simulation()` from
    # `git rev-parse --short HEAD` at the moment the run STARTS. A full run takes ~13 minutes and
    # several lanes land commits into this tree every hour, so the two disagreed on any run that
    # spanned a commit. Measured, on the artefacts on disk:
    #
    #   run_output_fbd2970c6_20260904T060810Z.json   _cache_meta.git_commit = b83ec58ec
    #   run_output_b83ec58ec_20260904T062230Z.json   _cache_meta.git_commit = e94442a37
    #
    # One artefact, two commits, and `tools/generate_dashboard_data` believes the stamp over the
    # filename -- so the published page named a commit whose code had not been loaded when the
    # numbers were computed. That is the SAME defect the tier system was built to close on
    # 2026-09-04 ("the page named the commit the GENERATOR ran at"), arriving one layer down and
    # with a 13-minute window instead of a 12-hour one. A real SHA belonging to a different
    # instant satisfies every presence check exactly as well as the literal "latest" did.
    #
    # The code that produced these numbers is the code the process IMPORTED, so the answer is
    # HEAD at launch, which is precisely what the caller already captured to build the filename.
    #
    # RESOLVED ONCE, WRITTEN TWICE, AND THAT IS THE POINT. `_cache_meta` below and the header
    # `_run_identity_header` builds are the SAME three facts in two slots, and they come from
    # these three locals so they cannot drift apart. Two copies of a fact that are computed
    # separately are two facts; two copies bound to one local are one fact with two readers.
    stamped_at = datetime.now(timezone.utc)
    commit = code_commit or _git_commit_hash()
    world = _world_level_or_reason()
    mode = _execution_mode(report_end, data)

    # Beside gross and net, never inside them: what settlement at a leaver's estimated closing
    # read takes off each (K6 leg (b), `unbilled_energy_and_revenue_assurance.md`).
    data["cos_read_settlement"] = settlement_view(data)
    # THE SAMPLE'S WEIGHTS, PER SETTLED HOUSEHOLD, and the book they represent. Published so a
    # pair that moves the quote is read on the book the company won without re-resolving each
    # arm's campaign (losses record 2026-12-02, section 5).
    sample = settlement_weights_by_household()
    data["settlement_weight_by_household"] = sample["weights"]
    data["represented_book"] = represented_book(data, sample)
    data["_cache_meta"] = {
        "git_commit": commit,
        "generated_at_utc": stamped_at.strftime("%Y%m%dT%H%M%SZ"),
        # Fail-closed and NAMED. A run output that cannot say which world it ran in must say
        # that, in the slot a reader looks in -- an absent key reads as "nobody asked".
        "world_level": world,
    }
    return _run_identity_header(
        data, stamped_at, commit, world, mode, from_launch=bool(code_commit),
        imports_off_commit=_imports_off_commit_record(imports_off_commit, commit),
        resolved_at=code_commit_at if code_commit else None,
    )


def _household_of(account_id: str, weights: dict) -> str | None:
    """The settled campaign household an account belongs to, or None for an account the
    ceiling never sampled (founders, trickle, the replacement path). A gas leg carries a `g`
    suffix and a later occupant of a won premise an `_n` one; both inherit the household's
    weight, because the sample chose the premise and the premise is what they are supplied at."""
    if account_id in weights:
        return account_id
    base = account_id.split("_")[0]
    if base in weights:
        return base
    if base.endswith("g") and base[:-1] in weights:
        return base[:-1]
    return None


def represented_book(data: dict, sample: dict) -> dict:
    """Net and electricity accounts at end on the book the company WON, beside the settled sample.

    The settled sample is what this machine's customer-year ceiling let it settle: a near-fixed
    size whatever the campaign wins, so its account counts cannot show customers falling and its
    net overstates a pair that wins fewer, dearer customers (losses record 2026-12-02, sections
    2-3: settled +GBP 14.6k and +2% accounts, represented +GBP 7.5k and -7%). Each settled
    campaign account counts `weight` times; every other account once.

    `weights` None is "we cannot tell", published with its reason, never a settled figure under
    the represented name.
    """
    weights = sample.get("weights")
    pcl = data.get("per_customer_lifetime") or {}
    years = data.get("years")
    years = years if isinstance(years, dict) else {}
    last = max(years) if years else None
    active = ((years.get(last) or {}).get("active_customer_ids") or []) if last else []
    elec_active = [c for c in active if (pcl.get(c) or {}).get("commodity") == "electricity"]
    settled_net = data.get("total_net_gbp")
    out = {
        "basis": "settled campaign accounts weighted by the commercial wins each stands for; "
                 "every other account once",
        "selection": sample.get("selection"),
        "sample_rate": sample.get("sample_rate"),
        "settled_net_gbp": settled_net,
        "settled_electricity_accounts_at_end": len(elec_active),
        "as_of_year": last,
        "represented_net_gbp": None,
        "represented_electricity_accounts_at_end": None,
        "reason": sample.get("reason"),
    }
    if weights is None or settled_net is None:
        out["reason"] = out["reason"] or "total_net_gbp absent"
        return out
    unmatched = sorted(c for c in pcl if c.startswith("PROS-") and _household_of(c, weights) is None)
    extra_net = 0.0
    for cid, row in pcl.items():
        hh = _household_of(cid, weights)
        if hh is not None:
            extra_net += (weights[hh] - 1.0) * row["net_gbp"]
    elec = sum(weights[h] if (h := _household_of(c, weights)) is not None else 1.0
               for c in elec_active)
    out.update({
        # `total_net_gbp` plus each weighted account's (w - 1) share, so accounts outside the
        # sample are counted exactly as the settled figure counts them.
        "represented_net_gbp": round(settled_net + extra_net, 2),
        "represented_electricity_accounts_at_end": round(elec, 1),
        "settled_households": len(weights),
        "represented_campaign_wins": round(sum(weights.values()), 1),
        "campaign_accounts_unmatched": unmatched,
    })
    return out


def _imports_off_commit_at_start(commit: str | None) -> dict | None:
    """This process's own reading of which imported files are not `commit`'s bytes, for a run no
    launcher measured (a grader's arm, a hand run). Taken before the run, beside the commit, so a
    direct run stamps its dirty paths instead of reading unmeasured. Never raises: None falls
    through to the unmeasured record, which the publisher and the arm check both refuse."""
    try:
        from background import code_closure
        return code_closure.imports_off_commit("tools/run_annual_report.py", commit or "")
    except Exception:  # noqa: BLE001 -- an unmeasured run is refused downstream, never crashed
        return None


def _imports_off_commit_record(reading: dict | None, commit: str | None) -> dict:
    """The launcher's reading of which imported files were not `commit`'s bytes, checked against
    the commit this process stamped. `paths` is None (unmeasured, reason beside it) unless the
    reading exists AND was taken against the same commit; the publisher refuses on None and on a
    non-empty list, so only a measured-clean run reaches the page."""
    if not reading:
        return {"commit": commit, "paths": None, "unavailable_because": (
            "this run was not handed a reading by its launcher (`background/sim_runner.py` "
            "takes it), so nothing says whether the code that ran was this commit's")}
    measured = str(reading.get("commit") or "")
    stamped = str(commit or "")
    if not measured or not stamped or not (
            measured.startswith(stamped) or stamped.startswith(measured)):
        return {"commit": commit, "paths": None, "unavailable_because": (
            "the reading was taken against {!r} and this run is stamped {!r}, so it does not "
            "describe this run's code".format(measured or None, stamped or None))}
    return {"commit": commit, "paths": reading.get("paths"),
            "unavailable_because": reading.get("unavailable_because")}


def _execution_mode(report_end: object, data: dict) -> dict:
    """WHICH COMMITTEE RAN AND OVER WHAT WINDOW, said by the process that ran it.

    WHY A RUN OUTPUT NEEDS THIS AT ALL (2026-09-15). The commit says which code, the digest says
    which world, and between them they still do not say which of two materially different
    machines drew the figures. `SIM_FAST_MODE=1` replaces the local-LLM risk committee with
    `sim.risk_committee_agent._call_mock`, a deterministic always-increase policy: every hedge
    decision in the run comes out of a different process. Two runs at one commit in one world,
    one fast and one not, are not comparable, and until this block nothing in the artefact could
    tell them apart.

    THE MEASUREMENT THAT MADE IT A DEFECT RATHER THAN AN OMISSION. The five arms of the blind
    envelope (`docs/design/blind_envelope_arms_2026-09-11.json`) rest entirely on the claim that
    all five ran `SIM_FAST_MODE=1`, identically. Grepping a filed run output for `fast_mode`,
    `SIM_FAST_MODE`, `mock` and `risk_committee_mode` returns nothing: the claim was unfalsifiable
    from the artefacts it is a claim about, in exactly the way the world digest was unfalsifiable
    before `dda5a27b2`.

    READ FROM THE ENVIRONMENT, NOT FROM `--fast`, and through the committee's own predicate rather
    than a second copy of it — see `sim.risk_committee_agent.fast_mode_enabled`. The launch shape
    this has to survive is `SIM_FAST_MODE=1 python3 -m tools.run_annual_report ...` with no flag,
    which is how the arm runs and `tools/tournament_runner` start their children.

    THE THIRD LEG, THREADED 2026-09-15 AND NO LONGER A GAP IN THIS DOCSTRING. `--end-year`
    truncates the simulation window and is equally fatal to comparability: two runs at one commit,
    in one world, on one committee, stopped at different years are not comparable and until now
    nothing in the artefact could say so. It reaches this function as `report_end` -- the caller's
    own local, not a second reading of the flag -- and is stamped by `_simulation_window`.
    """
    fast = fast_mode_enabled()
    return {
        # THE WINDOW SITS INSIDE `execution_mode` AND NOT BESIDE IT because it answers the same
        # reader's question as `risk_committee` does -- "may I put these two figures side by
        # side?" -- and a precondition filed somewhere else is a precondition nobody checks.
        "window": _simulation_window(report_end, data),
        # The raw string, because `fast` below is the committee's `== "1"` reading of it and a
        # reader who finds `SIM_FAST_MODE=true` with `fast: false` needs to see both to believe
        # it. Published, never declared as run identity -- see `run_identity_fields`.
        "sim_fast_mode": os.environ.get(FAST_MODE_ENV),
        "fast": fast,
        "risk_committee": (
            "deterministic mock -- `sim.risk_committee_agent._call_mock`, no LLM call, every "
            "wake-up increases every hedge fraction by the minimum +0.10"
            if fast else
            "live -- `sim.risk_committee_agent._call_local`, which REFUSES since 2026-09-27: its "
            "local model is retired, so a breach in this run raised"
        ),
        "read_from": (
            "`{}` in the environment of the process that ran the world, at stamping time, via "
            "the same predicate `sim.risk_committee_agent.invoke` branched on".format(
                FAST_MODE_ENV)
        ),
        # WHETHER A METER ON SUPPLY IS EVER EXCHANGED FOR A SMART ONE (D48's flip pair). The off and
        # on books share a commit and a seed and differ in this one switch, so it is read through the
        # predicate every `SimulatedReadFeed` in the run asked, and named as a word, not a bool,
        # because the census drops a bool and the declaration would then say nothing.
        "smart_meter_exchange": "on" if smart_meter_exchange_in_force() else "off",
        "sim_smart_meter_exchange": os.environ.get(SMART_METER_EXCHANGE_ENV),
    }


def _simulation_window(report_end: object, data: dict) -> dict:
    """HOW LONG THE WORLD RAN FOR, which is the third precondition for comparing two runs.

    WHY IT IS A DEFECT AND NOT A NICETY. `--end-year 2020` stops the simulation at 2020-12-31.
    Every headline figure in the artefact -- treasury, net margin, bad debt -- is an accumulation
    over the window, so a five-year run and a ten-year run disagree on all of them for a reason
    that has nothing to do with the company. The blind envelope published on origin rests on its
    arms being comparable, and comparability had exactly two stamped legs (`world_identity.digest`
    plus `home_digest` for the world, `execution_mode.risk_committee` for the machine). This is
    the third, and it was inferable only from counting the keys of `years` -- which is to say, not
    stated anywhere a reader or a control looks.

    RESOLVED THROUGH THE SIMULATION'S OWN PREDICATE. `simulation.run_phase2b.effective_report_end`
    is the function `_main` itself uses to turn the caller's argument into the day the world
    stops, so the stamp and the run give one answer by construction. The full-window boundary is
    asked for the same way -- `effective_report_end(None)`, which is what an untruncated run
    passes -- rather than by importing `REPORT_END`, because `from ... import REPORT_END` binds a
    copy at import time that would go on agreeing after the constant moved.

    `years_covered` IS THE DELIVERED FACT BESIDE THE REQUESTED ONE, and the pair is the point: the
    boundary says what the run was ASKED for and the span says what it PRODUCED. They are two
    facts, in the way `sim_fast_mode` and `fast` above are, and a reader who finds them disagreeing
    has found something. Read from `years`, which is a dict keyed by year, so it is available even
    when the caller stated no window at all.

    FAIL CLOSED WHEN NOBODY SAID. `save_run_output_json()` reduces a `run_output` it was handed and
    cannot know what window produced it; `None` already means UNTRUNCATED on this parameter, so
    reusing it there would publish "full 2016-2025 window" about a run that may have been stopped
    in 2020. `_WINDOW_NOT_STATED` publishes nulls with a named reason instead -- the same shape as
    `producing_commit.unavailable_because`, and for the same reason: a consumer that cannot tell
    "no answer" from "some answer" is the fail-open these blocks exist to close.

    NOT DECLARED AS RUN IDENTITY, and that is forced rather than chosen. `report_end` is a date
    INSIDE THE SIMULATED WORLD; declared, `2020-12-31` would go through the census's `_RUN_IDENTITY`
    regex and a sentence claiming "the 2020-12-31 run" of this target would grade as SUPPORTED
    against a truncation boundary. That is the exact defect `_artefact_dates` was narrowed to its
    declaration list to close on 2026-09-09, and `tools/run_value_cycle_ab._RUN_IDENTITY_FIELDS`
    already excludes `report_end` by name for it. Undeclared, these fields are inert to the census
    and legible to the reader, which is what they are for.
    """
    stated = report_end is not _WINDOW_NOT_STATED
    full = effective_report_end(None)
    effective = effective_report_end(report_end) if stated else None
    years = data.get("years")
    covered = sorted(years) if isinstance(years, dict) and years else []
    return {
        "report_end": effective,
        "full_window_end": full,
        # The property, not today's answer: truncated iff the day this run stopped is not the day
        # an untruncated run stops. Moving `REPORT_END` moves both sides together.
        "truncated": (effective != full) if stated else None,
        "years_covered": [covered[0], covered[-1]] if covered else None,
        "unavailable_because": (
            None if stated else
            "this caller did not state the simulation window it ran, so this artefact cannot say "
            "whether it covers the full 2016-2025 record or a truncated one, and no figure in it "
            "may be compared with a figure from another run on the strength of the window"
        ),
        "read_from": (
            "the `report_end` the caller passed to `simulation.run_phase4c_on_phase2b`, resolved "
            "by `simulation.run_phase2b.effective_report_end` -- the same predicate the run "
            "itself resolves its window with, never a second reading of `--end-year`"
        ),
    }


def _world_level_or_reason() -> dict:
    try:
        return dict(world_level_identity(), unavailable_because=None)
    except Exception as exc:  # noqa: BLE001 -- the reason is the payload
        return {
            "digest": None,
            "unavailable_because": (
                "`simulation.departure_level_anchor.world_level_identity()` raised "
                "{!r}, so this run cannot say which departure world it executed in and no "
                "figure in it may be compared with a figure from another run".format(exc)
            ),
        }


#: The wall-clock shape a run identity is published in, and it is NOT `_cache_meta`'s.
#: `%Y%m%dT%H%M%SZ` exists to make a FILENAME; this exists to be READ -- by a person opening a
#: 27MB artefact, and by `tools/promoted_artefact_claim_census`, whose `_RUN_IDENTITY` regex
#: matches a dated token only at a word boundary and so cannot see `20260904T060810Z` at all.
#: The same shape the other four promote-by-copy targets already publish.
_GENERATED_AT_FORMAT = "%Y-%m-%dT%H:%M:%SZ"


def _run_identity_header(
    data: dict, stamped_at, commit: str | None, world: dict, mode: dict, *, from_launch: bool,
    imports_off_commit: dict | None = None, resolved_at=None,
) -> dict:
    """Put WHICH RUN THIS IS at the top of the artefact, in the shape every other promote target
    already uses -- `generated_at`, `producing_commit`, `world_identity`.

    WHY THIS EXISTS AT ALL, GIVEN `_cache_meta` HAS THE SAME THREE FACTS. `run_output_latest.json`
    is a promote-by-copy target: bytes are copied onto that name and nothing else changes. Eighteen
    modules bind the path, and until this header none of them could check WHICH RUN was sitting
    there -- the truth was establishable only from `git log`. `_cache_meta` did not answer it, for
    three reasons that are each about reachability rather than content:

      * its stamp is `20260901T054223Z`, and the census that grades run claims cannot match a
        compact stamp (see `_GENERATED_AT_FORMAT`);
      * its world digest sits at `_cache_meta.world_level.digest`, one level deeper than the
        census walks, because run identity is supposed to live in SHALLOW metadata; and
      * it was absent from every artefact written before 2026-09-04 anyway.

    MEASURED ON THE ARTEFACT THIS REPLACES (2026-09-09). Graded by
    `promoted_artefact_claim_census._artefact_dates`, `docs/reports/run_output_latest.json`
    yielded 17 run-identity tokens and NOT ONE of them was this run's identity: twelve are
    simulation-world dates (`clv_snapshot_as_of` 2016-12-31..2025-06-07, a portfolio mark date, a
    successor activation) and the other five belong to `scenario_analysis`, which
    `saas/reporting/annual_report._load_scenario_analysis` READS OFF DISK from a different
    producer. So a sentence claiming "the 2021-12-31 run" graded as SUPPORTED against a stress
    test's mark date. The census's own docstring records that this target "goes to none, which is
    the correct answer" -- true when written, false since, and the reason the leg that should have
    said "we cannot tell" reported nothing at all.

    THE HEADER GOES FIRST, and that is not cosmetic on a 27MB file: a reader who has to find out
    which run they are holding must not have to parse the whole artefact to do it.

    `commit` MAY BE THE STRING `"unknown"`, which is `_git_commit_hash`'s failure sentinel and is
    truthy. `_cache_meta` publishes it as-is on purpose (`tools/generate_dashboard_data` wants the
    honest word). A `producing_commit` block may not: every consumer of that shape in this tree
    keys on `commit` being None and reads `unavailable_because` for the reason, and a placeholder
    that satisfies a presence check is the fail-open the block exists to close.
    """
    resolvable = commit and commit != "unknown"
    header = {
        "generated_at": stamped_at.strftime(_GENERATED_AT_FORMAT),
        "producing_commit": {
            "commit": commit if resolvable else None,
            # WHEN THE COMMIT WAS READ, which on the launch path is the process start. Writing the
            # stamping time here contradicted `resolved_when` on every published run (2026-10-13:
            # resolved_at 15:39:51Z on a run the journal starts at 13:44:47Z).
            "resolved_at": (resolved_at or stamped_at).strftime(_GENERATED_AT_FORMAT),
            "resolved_when": (
                "at process start, before the world ran -- this is the commit whose code drew "
                "every figure below"
                if from_launch else
                "AT STAMPING TIME, AFTER THE RUN. This caller did not capture HEAD at launch, so "
                "this names the tree the artefact was assembled in, which is not necessarily the "
                "tree that produced the figures -- a full run takes ~13 minutes and several lanes "
                "land commits into this tree every hour"
            ),
            "unavailable_because": (
                None if resolvable else
                "`git rev-parse --short HEAD` did not answer in this process, so this run cannot "
                "name the code that produced it"
            ),
            "why_this_is_here": (
                "`docs/reports/run_output_latest.json` is a promote-by-copy target: a newer run's "
                "bytes are copied onto this name and no source file changes. Without a stamp in "
                "the payload, no reader of it can tell which run they are holding, and no claim "
                "any of its eighteen binders makes about which run sits here can be checked "
                "against anything but `git log`."
            ),
            # A HEAD SHA DOES NOT NAME THE CODE IN A DIRTY TREE. Which imported files held bytes
            # that are not `commit`'s when the run launched; the publisher refuses unless this
            # is a measured empty list. See `background.code_closure.imports_off_commit`.
            "imports_off_commit": imports_off_commit or _imports_off_commit_record(None, commit),
        },
        # THE SAME OBJECT `_cache_meta.world_level` HOLDS, not a second computation of it. A
        # commit moves for every reason and a timestamp cannot see a re-fit; the digest is the
        # only one of the three that answers "are these two figures from the same world".
        # Published at the top level as well because the census reads shallow metadata only, and
        # under `_cache_meta` this digest is one level too deep to be read at all.
        "world_identity": world,
        # BESIDE THE WORLD AND FOR THE SAME REASON. The digest answers "same world?"; this answers
        # "same machine?". Both are preconditions for comparing two figures and neither implies
        # the other -- the five blind-envelope arms share a world and a commit, and what nothing
        # could check was whether they shared a committee. See `_execution_mode`.
        "execution_mode": mode,
        # WHICH OF THESE FIELDS IS THE RUN IDENTITY, SAID BY THE PRODUCER, because no consumer-side
        # rule can work it out. This artefact carries twelve dates INSIDE THE SIMULATED WORLD --
        # `clv_snapshot_as_of` 2016-12-31..2025-06-07, `wholesale_credit_exposure.mark_date`,
        # `mc2_collateral_death_test.stressed_date` -- and they are the same English, at the same
        # depth, as the three stamps above. `tools/promoted_artefact_claim_census` graded claims
        # about this file against those twelve until 2026-09-09; it now reads THIS LIST and
        # nothing else, and reports "we cannot tell" for any target that omits it.
        #
        # `producing_commit.commit` is named although a 40-char SHA matches no run-identity token
        # today: the declaration says what IS the identity, not what a particular reader can
        # currently parse out of it. `world_identity.digest` is named and `world_identity` is not,
        # because the block also holds per-year anchors, which are world DATA.
        #
        # `execution_mode.risk_committee` AND NOT THE OTHER TWO FIELDS OF THAT BLOCK, and the
        # choice is forced by what the census does with a declaration rather than by taste.
        # `_resolve_declared_field` returns None for a bool, so declaring `execution_mode.fast`
        # would be a declaration that contributes nothing and says nothing about contributing
        # nothing. `execution_mode.sim_fast_mode` is worse: it is an arbitrary environment string
        # put through `_RUN_IDENTITY`, so `SIM_FAST_MODE=2026-09-15` would inject a run-identity
        # token this run does not have. `risk_committee` is one of exactly two sentences this
        # producer writes, neither containing a date or a SHA, so it can declare the mode without
        # being able to forge an identity.
        "run_identity_fields": [
            "generated_at",
            "producing_commit.commit",
            "producing_commit.resolved_at",
            "world_identity.digest",
            "execution_mode.risk_committee",
            "execution_mode.smart_meter_exchange",
        ],
    }
    return {**header, **{k: v for k, v in data.items() if k not in header}}


def save_run_output_json(run_output: dict) -> tuple[Path, Path]:
    """Reduce `run_output` via `annual_report.extract_report_data()` and
    persist it to `docs/reports/run_output_latest.json` plus a versioned
    copy stamped with the current git commit hash and UTC timestamp.

    Returns (latest_path, versioned_path).
    """
    data = reconcile_and_stamp(extract_report_data(run_output))
    commit_hash = data["_cache_meta"]["git_commit"]
    timestamp = data["_cache_meta"]["generated_at_utc"]

    RUN_OUTPUT_VERSIONED_DIR.mkdir(parents=True, exist_ok=True)
    payload = dump_run_output(data)

    RUN_OUTPUT_LATEST_PATH.write_text(payload)
    versioned_path = RUN_OUTPUT_VERSIONED_DIR / f"run_output_{commit_hash}_{timestamp}.json"
    versioned_path.write_text(payload)

    return RUN_OUTPUT_LATEST_PATH, versioned_path


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run the simulation and generate the annual report from it"
    )
    parser.add_argument("--save-json", type=Path, default=DEFAULT_REPORT_DATA_PATH)
    parser.add_argument("--output", type=Path, default=DEFAULT_REPORT_PATH)
    parser.add_argument(
        "--end-year",
        type=int,
        default=None,
        metavar="YYYY",
        help="Truncate the simulation window at Dec 31 of this year (e.g. 2020). "
        "Useful for fast iteration on early years without running the full window.",
    )
    parser.add_argument(
        "--imports-off-commit",
        type=json.loads,
        default=None,
        metavar="JSON",
        help="The launcher's `code_closure.imports_off_commit` reading, taken at launch.",
    )
    parser.add_argument(
        "--fast",
        action="store_true",
        help="Set SIM_FAST_MODE=1: use the deterministic mock risk committee "
        "(no LLM calls). Cuts per-run time from ~hours to ~minutes.",
    )
    parser.add_argument(
        "--smart-meter-exchange",
        choices=("0", "1"),
        default=None,
        help="Set {}: 1 exchanges a traditional meter on supply for a smart one at the DESNZ "
        "hazard, 0 never does; unset keeps the module default "
        "(`simulation.meter_reads.SMART_METER_EXCHANGE`).".format(SMART_METER_EXCHANGE_ENV),
    )
    args = parser.parse_args()

    if args.smart_meter_exchange is not None:
        os.environ[SMART_METER_EXCHANGE_ENV] = args.smart_meter_exchange
    # Read once before the world runs, so a malformed value refuses here and not 13 minutes in.
    print(f"[WORLD] smart_meter_exchange={'on' if smart_meter_exchange_in_force() else 'off'}")

    if args.fast:
        os.environ["SIM_FAST_MODE"] = "1"
        print("[FAST MODE] SIM_FAST_MODE=1 — deterministic mock committee, no LLM calls.")

    report_end = f"{args.end_year}-12-31" if args.end_year else None
    if report_end:
        print(f"[TRUNCATED] Simulation window truncated to {report_end}.")

    # CAPTURED BEFORE THE RUN, because this is the commit whose code the process imported and
    # therefore the commit that produces every number below. Reading it after the run reads a
    # different fact -- see the stamping block in `reconcile_and_stamp`.
    code_commit = _git_commit_hash()
    code_commit_at = datetime.now(timezone.utc)
    imports_off_commit = args.imports_off_commit or _imports_off_commit_at_start(code_commit)

    raw_output = run_phase4c_on_phase2b(report_end=report_end)
    # THE SAME DISCIPLINE AS `save_run_output_json`, AND THIS IS THE PATH THAT PUBLISHES.
    # It raises before anything is written, so a run that does not add up leaves no artefact
    # for the publisher to pick up -- see `reconcile_and_stamp` for what used to happen here.
    #
    # `report_end=report_end` IS THE SAME LOCAL THE LINE ABOVE RAN THE WORLD WITH, deliberately,
    # and not `f"{args.end_year}-12-31"` written a second time. Two copies of a fact computed
    # separately are two facts -- the stamp would then be a claim about a window it never saw.
    data = reconcile_and_stamp(
        extract_report_data(raw_output), code_commit=code_commit, report_end=report_end,
        imports_off_commit=imports_off_commit, code_commit_at=code_commit_at,
    )
    args.save_json.parent.mkdir(parents=True, exist_ok=True)
    args.save_json.write_text(dump_run_output(data))
    truth_path = write_world_walk_truth(raw_output, args.save_json)
    print(f"Wrote {truth_path}")

    fresh_full_run = not args.fast and not report_end
    if fresh_full_run:
        ledger_events = raw_output.get("ledger_events", [])
        if ledger_events:
            LEDGER_LATEST_PATH.parent.mkdir(parents=True, exist_ok=True)
            write_json_list_indented(LEDGER_LATEST_PATH, ledger_events)
            print(f"Wrote {LEDGER_LATEST_PATH} ({len(ledger_events):,} events)")
        _send_run_complete_ntfy(data, args.output)

    report = generate_annual_report(data)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(report)
    print(f"Wrote {args.output} ({len(report)} chars, {len(data['years'])} years)")


if __name__ == "__main__":
    main()

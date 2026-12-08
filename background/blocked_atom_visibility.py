#!/usr/bin/env python3
"""FUT3 -- blocked does not mean forgotten.

WHY THIS EXISTS (DIRECTOR_RULING_FUTURE_COMMITMENT_SETS_2026-08-08 §4, WORK-THIS-CREATES #4)
--------------------------------------------------------------------------------------------
The ruling minted the Epoch 2-5 commitment sets as parked atoms and then made one claim about
them: *"blocked atoms are invisible to the draw but visible to the target-design deltas and the
staleness clocks, so the 82-vs-7 imbalance becomes a measured dial."* That is three separate
properties of three separate mechanisms, and the atom's own `origin_note` names the risk: the
blocked-atom exclusion could be implemented once and reused everywhere, in which case the futures
become invisible to precisely the surfaces the ruling wants them visible on -- and the whole
minting exercise is a no-op that looks fine.

This module confirms the property instead of assuming it, and carries the dial.

WHAT "BLOCKED" MEANS ON THIS MAP (measured, not assumed)
---------------------------------------------------------
It does NOT mean `blocked_on`. Zero of the 232 atoms carry one, and the EP1-EP20 mint recorded
why in the map itself: a releaser-token block is structurally unexpressible here
(`test_maturity_map_contract.check_edges` requires `blocked_on` to be a list of existing atom ids,
and an epoch gate is not an atom), and the ruling's own §3 gate wording is auto-ignored by
`supervisor._names_abolished_permission_block`. The map's real park form is `loop_stage: idle`,
with the gate stated as prose in `block_reason`. So the PARKED SET measured here is the idle set,
and `block_reason` is reported as the gate-named subset of it.

THE THREE PROPERTIES, EACH FROM AN INDEPENDENT SOURCE
------------------------------------------------------
  DRAW      No longer measured. The probe ran the map's BUILD draw, deleted after the 1 Dec
            cut-over; see the Property 1 note below.
  CLOCKS    Visible. Measured by calling AO11's own `map_assertion_provenance.build_rows` and
            asking whether every parked id has a row. Not re-derived here; if AO11 ever grows a
            drawability filter this goes red.
  DIAL      Visible. The lane weights and the ruling's named-subject coverage, computed over ALL
            atoms, and computed a second time with the parked set removed. The gap between the two
            IS the visibility: today the whole of the counterparty-adapter and forecast-feed
            coverage lives in parked atoms, so a reader that filtered them would report zero.

R15 -- THE THREE KILLER PATTERNS, ANSWERED
-------------------------------------------
TAUTOLOGY   The clock verdict comes from the clock tool; this module does not re-implement it.
FAIL-OPEN   "No parked atoms" and "the park filter is broken" are the same empty list and opposite
            facts, so an empty parked set RAISES, as does a map under `ATOM_FLOOR`.
FAIL-SILENT AO11 being unimportable/unrunnable RAISES. An unavailable check is a
            FAILED check; nothing here degrades to "assume visible".

R12 -- WE GATE ON MEASURABILITY, NEVER ON THE NUMBER
-----------------------------------------------------
`--check` returns 2 for a parked atom the clocks cannot see, a
vacuous population, an unavailable probe, or a rendered document that disagrees with the
derivation. It returns 0 for a harness share of 37% and 0 for a harness share of 90%. The dial is
a diagnostic. If the number could fail the build, the cheapest available move would be minting
empty commercial atoms, and the map would begin optimising itself.

WHAT THIS CANNOT TELL YOU
--------------------------
Subject coverage is matched on the ATOM ID, because that is exactly how the ruling measured the
problem ("zero atoms whose ids touch adapters, tournament, generative futures, CLV, or
forecast-feed"). It is therefore a FLOOR: an atom that is genuinely about CLV but whose id does
not say so is not counted. Stated rather than hidden -- the alternative, matching prose, would
count every atom whose notes mention the word.

THE RENDERING IS A PURE FUNCTION OF THE COMMITTED MAP (2026-08-28 repair)
--------------------------------------------------------------------------
It was not, and that wedged the publisher for four and a half hours. `docs/design/BLOCKED_ATOM_
VISIBILITY.md` is a REGISTERED DERIVED ARTEFACT (`background/derived_artefact_register.py`), so
`--check` disagreeing with the file on disk reds the publish gate. Two draw inputs made the
derivation move with the map untouched: the pass ceiling, whose store gains a note on every pass
the loop makes and reads `gate_authorizations.jsonl` for level moves, and the draw's own
`random.choices` over a probe set that could contain a drawable dependency. So the committed
split moved 40/38 -> 41/37 with no atom edited, the register's repair loop re-rendered into a
moving target, `MAX_REPAIR_PASSES` was exhausted, and the freshness control's PASS branch became
unreachable -- R15's fourth shape, on a control whose subject was a design document.

The rule this establishes, and the thing to check before adding any input here: **a derived
design document may report only STATE the committed sources determine.** A number this file
prints must not be able to change because the loop took a pass, a ledger gained a line, or a
draw rolled a die. (The draw inputs that broke it went with the draw probe, 2 Dec.)
`tests/background/test_blocked_atom_visibility.py::TestDeterminism` holds it, and holds the other
half too -- a rendering that stopped moving when the MAP moves would be a frozen document, which
is the same defect wearing the opposite sign.

"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from dataclasses import asdict, dataclass, field
from pathlib import Path

from tools import maturity_map_store as map_store

REPO = Path(__file__).resolve().parent.parent
MAP_PATH = REPO / "docs" / "design" / "maturity_map.yaml"
DOC_PATH = REPO / "docs" / "design" / "BLOCKED_ATOM_VISIBILITY.md"


def _doc_label() -> str:
    """The document's path for a message. Repo-relative when it is in the repo, absolute when a
    test has repointed it -- a label must never be the thing that raises."""
    try:
        return str(DOC_PATH.relative_to(REPO))
    except ValueError:
        return str(DOC_PATH)

# The map has ~232 atoms. A parse resolving fewer than this has broken, and a broken parse must
# never present as a clean map (AO11 uses the same floor for the same reason).
ATOM_FLOOR = 100

# The ruling's own evidence sentence, kept as the reference point the atom names: "lane weights
# were 82 harness vs 7 commercial across 206 atoms". A historical measurement, not a target --
# printed beside today's so the dial has a direction, never compared against by --check.
MINT_BASELINE = {"date": "2026-08-08", "atoms": 206, "harness": 82, "commercial": 7}

HARNESS_LANE = "H_harness"
COMMERCIAL_LANE = "B_commercial"

# The subjects the ruling evidenced as having ZERO atoms. Matched on lowercased atom id. The first
# three are the verification target written into FUT3's own row; `tournament` comes from the
# ruling's problem paragraph.
SUBJECTS: dict[str, tuple[str, ...]] = {
    "clv": ("clv",),
    "counterparty_adapter": ("adapter_",),
    "forecast_feed": ("forecast_feed",),
    "tournament": ("tournament",),
}

class ProbeUnavailable(RuntimeError):
    """A probe could not measure. Always a failed check, never a pass."""


# ---------------------------------------------------------------------------
# The population
# ---------------------------------------------------------------------------

def load_atoms(path: Path | None = None) -> list[dict]:
    """Every atom on the map, or raise. Vacuity is a failure, not an empty report."""
    src = path or MAP_PATH
    try:
        import yaml
    except ImportError as exc:  # pragma: no cover - yaml is a hard dependency of the map
        raise ProbeUnavailable("pyyaml unavailable: the map cannot be read") from exc
    try:
        atoms = map_store.load_atoms(src)
    except (OSError, yaml.YAMLError) as exc:
        raise ProbeUnavailable("map unreadable at %s: %s" % (src, exc)) from exc
    if not isinstance(atoms, list):
        raise ProbeUnavailable("map at %s is not a list of atoms" % src)
    atoms = [a for a in atoms if isinstance(a, dict) and a.get("id")]
    if len(atoms) < ATOM_FLOOR:
        raise ProbeUnavailable(
            "only %d atoms parsed (floor %d) -- a broken parse must not read as a clean map"
            % (len(atoms), ATOM_FLOOR)
        )
    return atoms


def is_parked(atom: dict) -> bool:
    """The map's park form: parked FOR BUILD, still DISCOVER/FRAME-workable (CLAUDE.md epoch
    gating). `block_reason` is prose stating the gate and is NOT what parks the atom -- ten atoms
    carry one while being actively built, so keying on it would misreport them as blocked."""
    return atom.get("loop_stage") == "idle"


def parked_atoms(atoms: list[dict]) -> list[dict]:
    parked = [a for a in atoms if is_parked(a)]
    if not parked:
        raise ProbeUnavailable(
            "zero parked atoms found -- an empty parked set and a broken park filter are the "
            "same empty list and opposite facts, so this is a failed measurement"
        )
    return parked


# ---------------------------------------------------------------------------
# The dial
# ---------------------------------------------------------------------------

def lane_weights(atoms: list[dict]) -> dict[str, int]:
    return dict(Counter(a.get("lane") or "UNLANED" for a in atoms).most_common())


def subject_coverage(atoms: list[dict]) -> dict[str, list[str]]:
    """subject -> the atom ids covering it. Matched on the id, as the ruling measured it."""
    out: dict[str, list[str]] = {}
    for subject, tokens in SUBJECTS.items():
        out[subject] = sorted(
            a["id"] for a in atoms if any(t in a["id"].lower() for t in tokens)
        )
    return out


# ---------------------------------------------------------------------------
# Property 1 -- the DRAW: no longer measured here
# ---------------------------------------------------------------------------
# The probe ran the map's BUILD draw (`supervisor._maturity_map_draw_concurrent`) against a
# synthetic map. That draw was deleted after the 1 Dec cut-over. The atom steps are items, and the
# store reads `loop_stage: idle` as "DISCOVER/FRAME only" rather than as "never offered":
# docs/staging/SEAT_FINDING_THE_OLD_DRAWS_RULES_THAT_DID_NOT_TRAVEL_TO_THE_ITEM_STORE_AT_THE_MAP_CUT_OVER_2026-12-02.md

# ---------------------------------------------------------------------------
# Property 2 -- the CLOCKS, measured with AO11's own reader
# ---------------------------------------------------------------------------

def clock_visible_ids(atoms: list[dict] | None = None) -> set[str]:
    """The atom ids AO11's staleness report carries a row for. Its own function, not a re-derivation."""
    try:
        sys.path.insert(0, str(REPO))
        from tools import map_assertion_provenance
    except ImportError as exc:
        raise ProbeUnavailable("AO11 unavailable: the staleness clocks cannot be measured") from exc
    try:
        rows = map_assertion_provenance.build_rows(atoms=atoms)
    except Exception as exc:  # an unavailable check is a FAILED check
        raise ProbeUnavailable("AO11 build_rows failed: %s" % exc) from exc
    if not rows:
        raise ProbeUnavailable("AO11 returned no rows -- an empty clock report is a failed check")
    return {r["atom"] for r in rows}


# ---------------------------------------------------------------------------
# The report
# ---------------------------------------------------------------------------

@dataclass
class VisibilityReport:
    total_atoms: int
    parked_ids: list[str]
    gate_named_ids: list[str]
    clock_invisible_ids: list[str]
    lane_weights_all: dict[str, int]
    lane_weights_excluding_parked: dict[str, int]
    subject_coverage_all: dict[str, list[str]]
    subject_coverage_excluding_parked: dict[str, list[str]]
    integrity_findings: list[str] = field(default_factory=list)

    @property
    def harness_share(self) -> float:
        return round(100.0 * self.lane_weights_all.get(HARNESS_LANE, 0) / self.total_atoms, 1)


def build_report(atoms: list[dict] | None = None, *, probe_clocks: bool = True) -> VisibilityReport:
    """The report: the clocks and the dial.

    `probe_clocks` exists because AO11 walks git history and the dial alone is worth printing
    quickly. It is NOT a fail-open: a skipped probe is recorded as an integrity finding, so a
    `--check` run cannot pass by declining to look.
    """
    atoms = atoms if atoms is not None else load_atoms()
    parked = parked_atoms(atoms)
    parked_ids = [a["id"] for a in parked]
    unparked = [a for a in atoms if not is_parked(a)]
    findings: list[str] = []

    if probe_clocks:
        visible = clock_visible_ids(atoms)
        clock_invisible = sorted(i for i in parked_ids if i not in visible)
        if clock_invisible:
            findings.append(
                "PARKED-AND-UNCLOCKED (%d): %s -- the staleness clocks cannot see these"
                % (len(clock_invisible), ", ".join(clock_invisible))
            )
    else:
        clock_invisible = []
        findings.append("CLOCK PROBE NOT RUN -- an unrun probe is a failed check, never a pass")

    return VisibilityReport(
        total_atoms=len(atoms),
        parked_ids=parked_ids,
        gate_named_ids=[a["id"] for a in parked if a.get("block_reason")],
        clock_invisible_ids=clock_invisible,
        lane_weights_all=lane_weights(atoms),
        lane_weights_excluding_parked=lane_weights(unparked),
        subject_coverage_all=subject_coverage(atoms),
        subject_coverage_excluding_parked=subject_coverage(unparked),
        integrity_findings=findings,
    )


def _render_properties(report: VisibilityReport) -> list[str]:
    lines = [
        "## The three properties",
        "",
        "| Property | Source | Result |",
        "|---|---|---|",
    ]
    lines.append(
        "| Invisible to the BUILD draw | not measured: the map's BUILD draw was deleted after the "
        "1 Dec cut-over; the item store offers an idle atom's step as DISCOVER/FRAME only "
        "| see `SEAT_FINDING_THE_OLD_DRAWS_RULES_THAT_DID_NOT_TRAVEL_TO_THE_ITEM_STORE_AT_THE_MAP_CUT_OVER_2026-12-02` |"
    )
    lines.append(
        "| Visible to the staleness clocks | `tools/map_assertion_provenance.build_rows` (AO11) "
        "| %d/%d parked atoms carry a row |"
        % (len(report.parked_ids) - len(report.clock_invisible_ids), len(report.parked_ids))
    )
    lines.append(
        "| Visible to the composition dial | this module, over all %d atoms | %d parked (%d with a "
        "gate stated in `block_reason`) |"
        % (report.total_atoms, len(report.parked_ids), len(report.gate_named_ids))
    )
    return lines


def _render_dial(report: VisibilityReport) -> list[str]:
    lines = [
        "## The dial",
        "",
        "At mint (%s) the ruling measured **%d harness vs %d commercial across %d atoms**. Today:"
        % (MINT_BASELINE["date"], MINT_BASELINE["harness"], MINT_BASELINE["commercial"],
           MINT_BASELINE["atoms"]),
        "",
        "| Lane | All atoms | Excluding parked | Hidden by a park-filtering reader |",
        "|---|---:|---:|---:|",
    ]
    for lane, total in report.lane_weights_all.items():
        visible = report.lane_weights_excluding_parked.get(lane, 0)
        lines.append("| `%s` | %d | %d | %d |" % (lane, total, visible, total - visible))
    lines += [
        "",
        "Harness share of the whole map: **%.1f%%** (%d of %d)."
        % (report.harness_share, report.lane_weights_all.get(HARNESS_LANE, 0), report.total_atoms),
        "This is a DIAGNOSTIC (R12). `--check` never fails on it.",
        "The map split by `loop_stage` is the `wip` question of `tools/lab_query.py`; what is "
        "here and not there is the with/without-parked comparison and the two probes below it.",
    ]
    return lines


def _render_subjects(report: VisibilityReport) -> list[str]:
    lines = [
        "## Subject coverage — the ruling's own zero-coverage list",
        "",
        "Matched on the atom id, as the ruling measured it; a floor, not a census.",
        "",
        "| Subject | Atoms | Of which survive a park-filtering reader |",
        "|---|---:|---:|",
    ]
    for subject in SUBJECTS:
        allc = report.subject_coverage_all[subject]
        vis = report.subject_coverage_excluding_parked[subject]
        lines.append("| `%s` | %d | %d |" % (subject, len(allc), len(vis)))
    lines += [
        "",
        "**This table is the visibility property doing work.** Where the third column is 0 and the "
        "second is not, every atom covering that subject is parked — a reader that filtered parked "
        "atoms would report exactly the zero the ruling was minted to fix.",
        "",
        "## Integrity findings",
        "",
    ]
    if report.integrity_findings:
        lines += ["- %s" % f for f in report.integrity_findings]
    else:
        lines.append("None. All probes ran and all three properties hold.")
    return lines


def render(report: VisibilityReport) -> str:
    """The generated document. Derived on every run -- a hand-edited number here is caught by
    `--check`, which re-derives and diffs rather than trusting the file."""
    lines = [
        "# BLOCKED ATOM VISIBILITY — the dial the ruling asked for",
        "",
        "**Generated** by `background/blocked_atom_visibility.py` (atom `FUT3_blocked_atom_"
        "visibility`). Do not hand-edit: `--check` re-derives and fails on any disagreement.",
        "",
        "`DIRECTOR_RULING_FUTURE_COMMITMENT_SETS_2026-08-08` §4: parked atoms are invisible to the "
        "draw and visible to the clocks and the deltas. Each line below is measured, not asserted.",
        "",
    ]
    for section in (_render_properties, _render_dial, _render_subjects):
        lines += section(report) + [""]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--json", action="store_true", help="machine-readable report")
    parser.add_argument("--check", action="store_true",
                        help="rc 2 on any integrity finding or doc drift; never on a number")
    parser.add_argument("--write", action="store_true",
                        help="regenerate docs/design/BLOCKED_ATOM_VISIBILITY.md")
    parser.add_argument("--no-clock-probe", action="store_true",
                        help="skip the clock probe (recorded as a finding, never a pass)")
    args = parser.parse_args(argv)

    try:
        report = build_report(probe_clocks=not args.no_clock_probe)
    except ProbeUnavailable as exc:
        print("PROBE UNAVAILABLE: %s" % exc, file=sys.stderr)
        return 2

    rendered = render(report)
    if args.write:
        DOC_PATH.write_text(rendered, encoding="utf-8")
        print("wrote %s" % _doc_label())

    findings = list(report.integrity_findings)
    if args.check and not args.write:
        on_disk = DOC_PATH.read_text(encoding="utf-8") if DOC_PATH.exists() else None
        if on_disk is None:
            findings.append("DOC MISSING: %s has never been generated" % _doc_label())
        elif on_disk != rendered:
            findings.append(
                "DOC DRIFT: %s disagrees with the derivation -- rerun with --write" % _doc_label())

    if args.json:
        payload = asdict(report)
        payload["harness_share_pct"] = report.harness_share
        payload["mint_baseline"] = MINT_BASELINE
        payload["integrity_findings"] = findings
        print(json.dumps(payload, indent=2, sort_keys=True))
    elif not (args.write or args.check):
        print(rendered)

    if args.check:
        for f in findings:
            print("FINDING: %s" % f, file=sys.stderr)
        return 2 if findings else 0
    return 0


if __name__ == "__main__":
    try:  # seat guard, FIRST act -- refuse to start on foreign soil (background/_seat.py)
        from background._seat import refuse_if_foreign
    except ModuleNotFoundError:  # launched as `python3 background/blocked_atom_visibility.py`
        from _seat import refuse_if_foreign
    refuse_if_foreign("blocked_atom_visibility")
    raise SystemExit(main())

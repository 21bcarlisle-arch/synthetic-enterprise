"""ONE reconciliation for the whole couple_*/gap-tool FAMILY — declared vs actual, report-only.

PURPOSE
    `H_GAP_fabric_belief_truth_gap` has registered the same residual on three consecutive ticks:
    *"THE RUNNER IS STILL MANUAL ... nothing re-runs tools/couple_fabric.py, so these rows go
    stale unless a tick re-runs them, and the durable fix remains ONE reconciliation for the whole
    couple_*/gap-tool family (eleven tools, none with a production caller) rather than a patch to
    this one."* This is that reconciliation. It is deliberately NOT a patch to one tool, and it is
    deliberately NOT a runner: it makes the family's staleness OBSERVABLE, which is the half that
    generalises. Which surface should re-run a gap tool (publish path vs archive path) is the
    design pass `WORKER_FINDING_DERIVED_ARTEFACT_STALENESS_IS_A_WEDGE_CLASS_2026-08-09` explicitly
    refuses to guess at, and guessing it here would be the accretion
    `OPERATIONAL_COHERENCE_DESIGN_PASS` forbids.

WHY STALENESS IS THE MEASURABLE HALF
    A gap ledger row is a NUMBER ON A PUBLIC DOOR (site/data/proof.json renders every pair). The
    row records the commit it was measured at. So there is a mechanical, non-arbitrary question
    with a yes/no answer: **has the code that produced this number changed since?** If it has, the
    door is showing a reading taken by a program we no longer run. That is not a judgement call, a
    threshold, or a score (R12) — it is a fact about git, and it is the same fact for all thirteen
    rows, which is what makes one reconciliation possible where eleven patches were not.

GUARANTEES
    - REPORT-ONLY, like `process_reconciler` (G-R3). It reconciles and reports; it runs no gap
      tool, rewrites no ledger, and has no repair path by construction.
    - FAIL-CLOSED (R15). A row whose `run_git_commit` is missing, malformed, or unknown to git is
      DRIFT (`unattributable`) — never silently `current`. An unavailable check is a failed check.
    - DISCOVERED, NOT HAND-LISTED. Producers are found by reading source: a file that both
      performs a ledger WRITE and names the atom. A twelfth couple tool inherits this for free;
      an index that had to be edited would be fail-open (`feedback_index_is_a_fail_open_control`).
    - NO SECOND LIST. The declared pair set comes from `background.coupled_triad.build_coupling`,
      the coupling authority that already exists.

WIRING
    `background/reconcile_watch.py` (reconcile-watch.timer, committed IaC) folds this into the
    drift signature it already pages on, so the family's staleness reaches a human on a TRANSITION
    (R5) rather than sitting in a file nobody opens — which is the very failure mode being fixed.
"""
from __future__ import annotations

import ast
import json
import re
import subprocess
import sys
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_DIR))

from tools.python_code_text import searchable  # noqa: E402

LEDGER_PATH = PROJECT_DIR / "docs" / "observability" / "coupled_gap_ledger.json"

# Directories scanned for gap-ledger WRITERS. Both, because the family is not only `tools/`:
# `background/fabric_gap_ledger.py` and `background/weather_*_triad.py` write rows too, and a
# scan that missed them would attribute their rows to nothing and call that "no producer".
_WRITER_DIRS = ("tools", "background")

# The FAMILY named in the residual: the couple_* tools. Discovered by glob, so a new one joins
# automatically. Used only for the `never_landed` check below -- attribution uses _WRITER_DIRS.
_FAMILY_GLOB = "couple_*.py"

# A WRITE, not a mention. `background/coupled_triad.py` names half these atoms in its coupling
# table and `tools/generate_premise_demand_data.py` reads the ledger for the site -- neither
# produces a row, and attributing a row to its reader would make staleness meaningless.
_WRITE_MARKER = re.compile(r"write_gap_entry\s*\(|write_fabric_gap_entries\s*\(|--write-ledger")

CURRENT = "current"

# A family tool whose write is GATED on the map declaring its pair (`coupling_is_declared(`), at a
# time the map does not. `never_landed` would hand the rung `--write-ledger`, and the run measures
# and then refuses -- drawn four times on 2026-12-01/02 for tools/couple_value_based_pricing.py,
# whose twin B4 is not a C-atom, so `coupled_triad.build_coupling` can never declare it. Drift,
# not refreshable. Keyed to the tool's own guard and the map's state, so it reverts to
# `never_landed` the moment the map couples the pair.
GATED_UNDECLARED = "gated_on_undeclared_pair"
_GATED_ON_DECLARED_PAIR = re.compile(r"coupling_is_declared\s*\(")

# A writer whose write site names its atom in a form the resolver cannot read. NOT refreshable
# and given no command: the repair is to bind the id, not to re-run anything. See the attribution
# block below.
ATTRIBUTION_UNRESOLVED = "attribution_unresolved"

# A row re-measured on disk and never committed. Drift (the door still shows the old number), but
# NOT `stale`: the repair is to land the measurement, not to take it again. See `landed_ledger`.
MEASURED_NOT_LANDED = "measured_not_landed"

# ── SUPPORT: WHAT THE NUMBER WAS MEASURED OVER ─────────────────────────────────────────────────
# WORKER_FINDING_THE_REFRESH_COMMAND_CAN_CHANGE_THE_POPULATION_2026-08-10 (BLOCKING, H_harness).
#
# Everything above this line grades WHO measured -- which commit produced the number. Nothing
# graded WHAT IT WAS MEASURED OVER. RUNG 4b drew `W2_11_payment_behaviour_source` as stale and
# offered its base invocation; the tool ran rc=0 against its OWN CLI defaults, the gap moved
# 0.0859 -> 0.0131 and `universe_size` moved 1557 -> 12000. The row did not get re-taken. A
# DIFFERENT measurement got written to the same name, and every existing status called it a
# refresh: freshness was genuinely satisfied (the code at HEAD produced it) while the quantity
# underneath had been replaced. "A control that verifies provenance and ignores support will
# call a replaced quantity a refreshed one every time."
#
# `SUPPORT_CHANGED` is that fact given its own status, per the finding's own close design --
# "not `stale`, not `current`, but *this row's population moved between measurements*, which is
# a fact about the row and wants a human reading rather than a silent republish". It is
# therefore NOT in `REFRESHABLE_STATUSES` and NOT given the `surgical_land` command that
# `MEASURED_NOT_LANDED` gets: the drain's job here is to STOP, not to publish faster. That
# refusal is the release this status exists for, and it is asserted at `refresh_work`, not in
# the parser.
SUPPORT_CHANGED = "support_changed"

# The same question asked of a row that cannot answer it. An unavailable check is a FAILED check
# (R15 fail-silent), so a second measurement of a row carrying NO support descriptor may not read
# `measured_not_landed` and be landed on the strength of it -- the population may have moved and
# nothing here could see. It names the row and the keys it would have needed, which is what makes
# the missing-descriptor list real rather than a silent pass.
SUPPORT_UNGRADEABLE = "support_ungradeable"

# WHICH component keys ARE the support, declared per metric family and never inferred from the
# name. The rule-based version of this was tried on paper first and is wrong: `n_false_flags`,
# `n_excluded`, `n_wrong` and `caught` all match any `n_*`/count-shaped rule and are OUTCOMES,
# so a naming rule would cry "the population moved" on every honest re-measurement of the same
# population. Support vs outcome is a fact about each metric, so each metric declares it.
#
# CANDIDATES, not requirements: the support is whichever declared keys the row actually carries
# (`WORLD_recontracting_relationship_start` records `n` and not `premises`; `W1_11` records
# both). A row carrying NONE of its family's candidates is `SUPPORT_UNGRADEABLE` -- as, today,
# are `W1_5`, `W1_6`, `W2_4` and `W2_6`, whose components record no population size at all. That
# is not a defect this register invents; it is the blindness the finding names, made loud at the
# only moment it can cause harm (a second measurement about to be published).
SUPPORT_DECLARATIONS = {
    "detection": ("universe_size", "truth_size"),
    "prediction": ("premises", "n", "n_accounts"),
    "attribution": ("n_dd", "n_non_dd"),
    # `n_scored_market_decided` / `n_years_in_record` added 2026-08-30: the belief family had only
    # the customer-shaped keys, and `PB3_book_growth_as_earned_outcome` — whose population is
    # CAMPAIGN YEARS, not customers — therefore carried none of its own family's candidates and
    # graded `support_ungradeable` on every re-measurement, permanently. That is the wrong side of
    # this register to be blind on: PB3 is the one live belief row whose population is KNOWN to
    # have moved (the settlement ceiling took the scored partition to {2016} and the uniform-sample
    # repair of 2026-08-29 took it back to ten years), which is exactly the SUPPORT_CHANGED signal,
    # and the register could not see it because the key was not declared. Both are support and
    # neither is an outcome: `n_years_in_record` is the campaign's own length and
    # `n_scored_market_decided` is the denominator the mean is taken over — the measurement does
    # not move either, the run does.
    "belief": ("n_customers", "n_cells_total",
               "n_scored_market_decided", "n_years_in_record"),
    "classification": ("n_arrears",),
    "misapplication": ("n",),
}


# THE GRADER IS NOT A PRODUCER, and excluding it is not cosmetic (2026-08-11).
# This module quotes `--write-ledger` (in `_RUNNER_MARKER` and in the commands it prints), so it
# matches `_WRITE_MARKER` and has ALWAYS been discovered as a ledger writer. That was latent only
# because its text happened to name no atom id: `producers_for` attributes a row to any writer
# whose SOURCE CONTAINS THE ATOM ID, so the first comment, docstring or evidence note here that
# mentions one silently makes this module a "producer" of that row -- and every commit to the
# GRADER then marks the row it grades as stale. That is the module's own stated tautology
# ("attributing a row to its READER would make freshness true by construction") pointing at
# itself, and it fails in the direction that manufactures work rather than hiding it.
# Caught the same tick it was armed, by reading the producer list in the module's own output.
_SELF = "background/gap_ledger_reconciler.py"


def discover_writers(project_dir: Path | None = None) -> dict:
    """{repo-relative path: source text} for every module that WRITES the gap ledger.

    Excludes this module itself -- see `_SELF`. A grader that can appear in its own producer set
    grades its own commits, which is not a fact about any measurement.
    """
    root = Path(project_dir or PROJECT_DIR)
    found = {}
    for d in _WRITER_DIRS:
        for p in sorted((root / d).glob("*.py")):
            rel = str(p.relative_to(root))
            if rel == _SELF:
                continue
            try:
                text = p.read_text(errors="ignore")
            except OSError:
                continue
            # THE MARKER IS ASKED OF CODE, NOT OF BYTES (2026-09-08). `background/live_ledger_guard.py`
            # explains in its module docstring that `tools/couple_*.py --write-ledger` mains are the
            # class it leaves open, and that sentence made the GUARD a ledger writer -- 21 writers
            # where 20 write. `write_site_attribution` gave it no rows, so the harm was confined to
            # the count, but the shape is `_SELF` above one degree removed: a module that DESCRIBES
            # the write is not one that performs it. The stored text stays raw; only the discovery
            # question is asked of code, because attribution downstream parses it anyway.
            if _WRITE_MARKER.search(searchable(text)):
                found[rel] = text
    return found


def family_members(project_dir: Path | None = None) -> list:
    """The couple_* tool family, by glob (repo-relative, sorted)."""
    root = Path(project_dir or PROJECT_DIR)
    return sorted(str(p.relative_to(root)) for p in (root / "tools").glob(_FAMILY_GLOB))


# ── ATTRIBUTION IS A WRITE SITE, NOT A MENTION ────────────────────────────────────────────────
# WORKER_FINDING_A_GAP_ROW_IS_ATTRIBUTED_TO_ANY_WRITER_THAT_MERELY_NAMES_IT_2026-08-19
# (BLOCKING, H_harness). `producers_for` used to return every writer whose WHOLE FILE TEXT
# contained the atom id, comments and docstrings included. `_WRITE_MARKER` above already holds
# the correct doctrine -- "a WRITE, not a mention" -- but it only ever decided WHICH FILES are
# writers at all; inside the writer set, attribution was by substring. Measured harm, both
# directions, from ONE comment in `tools/couple_clv.py` citing a naming precedent:
#
#   * FALSE PRODUCER. The file was attributed to `WORLD_recontracting_relationship_start`, a row
#     it has never computed, so every future commit to it would mark that row `stale`.
#   * SUPPRESSED ALARM. `never_landed` ("family gap tool whose output appears in no ledger row")
#     did not fire on that very file, whose own row was in no commit, because the mention made
#     it look like a producer of a row that HAD landed. The control was blind to its own subject.
#
# The rule now: an atom id is attributed to a writer when it is REACHABLE FROM A WRITE SITE by
# name resolution -- a literal argument to `write_gap_entry`/`write_fabric_gap_entries`, or a
# module-level constant that flows into one, resolved through this file's own bindings, through
# `from M import NAME`, and through `alias.NAME`. Bindings, not text: the same discipline
# `unregistered_clv_modules` already uses one module away.
#
# FAIL-CLOSED, because the dangerous direction reversed. A missed producer makes a row look
# FRESHER than it is, so a write site whose ids do not resolve may not be silently dropped: it
# is reported as `attribution_unresolved` work, and an unresolved write site is a FAILED
# resolution, never an empty one (R15 fail-silent).
_WRITE_CALLS = ("write_gap_entry", "write_fabric_gap_entries")


def _module_constants(tree: ast.Module) -> dict:
    """Module-level `NAME = "literal"` bindings. Only string literals, only at module scope --
    a name rebound inside a function is not a constant this resolver may trust."""
    out = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant) \
                and isinstance(node.value.value, str):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    out[target.id] = node.value.value
        elif isinstance(node, ast.AnnAssign) and isinstance(node.value, ast.Constant) \
                and isinstance(node.value.value, str) and isinstance(node.target, ast.Name):
            out[node.target.id] = node.value.value
    return out


def _module_path(dotted: str, root: Path):
    """`background.gap_metric` -> `background/gap_metric.py`, if it exists in this repo."""
    if not dotted:
        return None
    candidate = root.joinpath(*dotted.split(".")).with_suffix(".py")
    return candidate if candidate.is_file() else None


def _source_of(dotted: str, root: Path, cache: dict):
    """Parsed module body for a dotted in-repo module. `None` for anything outside the repo."""
    if dotted in cache:
        return cache[dotted]
    path = _module_path(dotted, root)
    tree = None
    if path is not None:
        try:
            tree = ast.parse(path.read_text(errors="ignore"))
        except (OSError, SyntaxError):
            tree = None
    cache[dotted] = tree
    return tree


def _bindings(tree: ast.Module) -> tuple:
    """Two maps built from this module's imports:

    `imported_names` -- local name -> dotted module it was imported FROM (`from M import NAME`).
    `module_aliases` -- local alias -> dotted module it names (`import M as a`, `from P import M`).

    Both are needed because atom ids reach write sites by all three routes in this repo:
    a local constant (`tools/couple_clv.py`), an imported constant
    (`background/live_payment_triad.py`), and an attribute on an aliased module
    (`tools/couple_fabric.py`).
    """
    imported_names, module_aliases = {}, {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                module_aliases[alias.asname or alias.name.split(".")[0]] = alias.name
        elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
            for alias in node.names:
                local = alias.asname or alias.name
                imported_names[local] = node.module
                module_aliases[local] = f"{node.module}.{alias.name}"
    return imported_names, module_aliases


def _resolve(node, consts: dict, imported_names: dict, module_aliases: dict,
             root: Path, cache: dict):
    """One argument node -> the string it denotes, or None. Resolution never falls back to text."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.Name):
        if node.id in consts:
            return consts[node.id]
        tree = _source_of(imported_names.get(node.id, ""), root, cache)
        if tree is not None:
            return _module_constants(tree).get(node.id)
        return None
    if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
        tree = _source_of(module_aliases.get(node.value.id, ""), root, cache)
        if tree is not None:
            return _module_constants(tree).get(node.attr)
    return None


def _write_call_name(call: ast.Call):
    func = call.func
    name = func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", None)
    return name if name in _WRITE_CALLS else None


def _delegate_module(call: ast.Call, imported_names: dict, module_aliases: dict) -> str:
    """The module a write call was DELEGATED to, when the call itself names no id.

    `tools/couple_fabric.py` calls `fgl.write_fabric_gap_entries(observations, ...)`: the ids are
    fixed inside the callee, so the caller genuinely produces those rows and a rule that could
    not see it would drop a real producer -- the fail-open direction. ONE level, deliberately:
    a second hop is not resolved and surfaces as `attribution_unresolved` rather than as silence.
    """
    func = call.func
    if isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name):
        return module_aliases.get(func.value.id, "")
    if isinstance(func, ast.Name):
        return imported_names.get(func.id, "")
    return ""


def _ids_at_write_sites(tree: ast.Module, root: Path, cache: dict, delegate: bool = True) -> tuple:
    """`(ids, unresolved)` for one module: every string reachable from its write sites, and the
    write-site line numbers that resolved nothing at all."""
    consts = _module_constants(tree)
    imported_names, module_aliases = _bindings(tree)
    ids, unresolved = set(), []
    for node in ast.walk(tree):
        # `ledger[W1_14] = {...}` is a write too: tools/couple_d48_billing_gap.py writes its
        # gap-less W1_14 row that way, and a rule blind to it left the row with no producer.
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if (isinstance(target, ast.Subscript) and isinstance(target.value, ast.Name)
                        and target.value.id == "ledger"):
                    key = _resolve(target.slice, consts, imported_names, module_aliases, root, cache)
                    if key is not None:
                        ids.add(key)
            continue
        if not isinstance(node, ast.Call) or _write_call_name(node) is None:
            continue
        found = set()
        for arg in list(node.args) + [kw.value for kw in node.keywords]:
            value = _resolve(arg, consts, imported_names, module_aliases, root, cache)
            if value is not None:
                found.add(value)
        if not found and delegate:
            callee = _source_of(_delegate_module(node, imported_names, module_aliases), root, cache)
            if callee is not None:
                found, _ = _ids_at_write_sites(callee, root, cache, delegate=False)
        if found:
            ids |= found
        else:
            unresolved.append(node.lineno)
    return ids, unresolved


def write_site_attribution(writers: dict, project_dir: Path | None = None) -> dict:
    """{writer path: set of strings reachable from its write sites}. The attribution index.

    A writer that matched `_WRITE_MARKER` on prose alone (`background/gap_metric.py` and
    `background/live_ledger_guard.py` quote `--write-ledger` in help text) has NO write site and
    so produces nothing -- which is the correct answer, not a miss.
    """
    root = Path(project_dir or PROJECT_DIR)
    cache: dict = {}
    out = {}
    for path, text in writers.items():
        try:
            tree = ast.parse(text)
        except SyntaxError:
            out[path] = set()
            continue
        out[path], _ = _ids_at_write_sites(tree, root, cache)
    return out


def unresolved_write_sites(writers: dict, project_dir: Path | None = None) -> dict:
    """{writer path: [line numbers]} for write sites whose ids this resolver could not read.

    The fail-closed half. Empty today; a writer that starts computing its key at runtime lands
    here rather than quietly losing its rows' staleness signal.
    """
    root = Path(project_dir or PROJECT_DIR)
    cache: dict = {}
    out = {}
    for path, text in writers.items():
        try:
            tree = ast.parse(text)
        except SyntaxError:
            out[path] = [0]
            continue
        _, unresolved = _ids_at_write_sites(tree, root, cache)
        if unresolved:
            out[path] = unresolved
    return out


def producers_for(atom_id: str, writers: dict, attribution: dict | None = None,
                  project_dir: Path | None = None) -> list:
    """Every ledger-writing module that WRITES this atom's row. Sorted; possibly empty.

    `attribution` is the index from `write_site_attribution`, passed in by `reconcile` so the
    repo is parsed once rather than once per row. Computed on demand when omitted.
    """
    if not atom_id:
        return []
    index = write_site_attribution(writers, project_dir) if attribution is None else attribution
    return sorted(path for path, ids in index.items() if atom_id in ids)


def commits_since(sha: str, paths: list, project_dir: Path | None = None):
    """Number of commits touching `paths` since `sha`. None => CANNOT TELL (unknown sha, no
    paths, git unavailable) -- the caller must treat None as drift, never as clean."""
    if not sha or not paths:
        return None
    root = str(project_dir or PROJECT_DIR)
    try:
        proc = subprocess.run(["git", "-C", root, "log", "--format=%H", f"{sha}..HEAD", "--"]
                              + list(paths), capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0:
        return None
    return len([ln for ln in proc.stdout.splitlines() if ln.strip()])


def ledger_is_readable(path=None) -> bool:
    """Whether the ledger FILE could be read and parsed at all.

    Separate from "the ledger has no rows", and the distinction is load-bearing (2026-08-10).
    `load_ledger` fails open to `{}` for a file that is absent or malformed, and every verdict
    downstream is then computed as though the ledger legitimately held nothing: every declared
    pair reads `never_measured` and every family tool reads `never_landed`. Those are not eleven
    orphaned tools, they are ONE missing file, and reporting them per-item would be an artefact of
    the read failing rather than a fact about any tool (feedback_population_defined_at_as_of_is_an
    _artefact). Caught by tests/background/test_rest_ladder_isolation.py, which pins the path at an
    absent file and got eleven work items back.
    """
    try:
        json.loads(Path(path or LEDGER_PATH).read_text())
    except (OSError, ValueError):
        return False
    return True


def load_ledger(path=None) -> dict:
    try:
        data = json.loads(Path(path or LEDGER_PATH).read_text())
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


# --- THE GRADED SUBJECT IS THE COMMITTED LEDGER, NOT THE ONE ON DISK ---------------------------
# 2026-08-11. This module graded `LEDGER_PATH` -- the WORKING TREE file -- and that made it
# fail-open in the exact dimension it exists to watch. The door renders a COMMITTED artefact:
# `site/data/proof.json` is built from the ledger and both are committed and pushed. So a re-run
# that updates the file on disk and is never committed moves the checked value while leaving the
# published one untouched, and this control then reports `clean` over a stale public number.
#
# Observed, with evidence (2026-08-11, worker tick, the draw that found it):
#     working tree  -> [GAP-LEDGER] clean -- all 14 gap rows measured by current code.
#     HEAD          -> [GAP-LEDGER] DRIFT -- 1 of 14: W2_11_payment_behaviour_source,
#                      6 commit(s) touched tools/couple_w2_11_d5.py since e6402d536
# `site/data/proof.json` carries a `W2_11_payment_behaviour_source` entry, so the stale reading
# was on the door while the control read clean. This is the working-tree-subject class the repo
# already has memory of (feedback_capability_index_reads_the_working_tree,
# feedback_gate_lints_working_tree_so_uncommitted_wedges_everyone) landing on a gap control.
#
# It is also why RUNG 4b could not have drawn the work: `_is_drained_and_gated` mirrors this
# module so rest cannot be declared over a stale published number, and an uncommitted re-run
# silenced exactly that guarantee.
#
# The fix is NOT "read HEAD and stop there". A row can be stale at HEAD because the measurement
# was taken and not committed -- and there the work is to LAND it, not to take it again. Re-taking
# is not free: this atom's own record spent a paragraph on a 4th-decimal move it declined to
# attribute, and re-running republishes a changed public figure. So the two cases get two statuses
# and two commands.


def _repo_relative(path) -> str | None:
    """`path` as a repo-relative string, or None when it is outside the repo (test fixtures)."""
    try:
        return str(Path(path).resolve().relative_to(PROJECT_DIR))
    except (ValueError, OSError):
        return None


def landed_ledger(path=None, project_dir: Path | None = None):
    """The ledger AS COMMITTED AT HEAD -- the version the public door renders from.

    Returns the parsed dict, or None when it cannot be read at HEAD for ANY reason (path outside
    the repo, path untracked, malformed blob, git unavailable). None is NOT an empty ledger and
    the caller must never treat it as one: an unavailable check is a FAILED check (R15).
    """
    rel = _repo_relative(path or LEDGER_PATH)
    if rel is None:
        return None
    root = str(project_dir or PROJECT_DIR)
    try:
        proc = subprocess.run(["git", "-C", root, "show", f"HEAD:{rel}"],
                              capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0:
        return None
    try:
        data = json.loads(proc.stdout)
    except ValueError:
        return None
    return data if isinstance(data, dict) else None


def row_support(row) -> tuple:
    """`({key: size}, None)` for a gradeable row, `(None, why)` for one that cannot answer.

    The support descriptor is read from a first-class `support` field when a writer sets one,
    and otherwise from the declared candidates in `components` -- in that order, so promoting
    the descriptor to a written field (the finding's close item 1) is a strict upgrade that
    needs no change here and no re-grading of the rows already carrying it inside `components`.

    Non-integer and boolean values are NOT support. A population size that arrived as a float
    or a flag is a descriptor this cannot compare, and reading it anyway would be the fail-open.
    """
    if not isinstance(row, dict):
        return None, "row is not an object"
    metric = row.get("metric")
    declared = SUPPORT_DECLARATIONS.get(metric)
    if declared is None:
        return None, (f"metric {metric!r} declares no support keys in SUPPORT_DECLARATIONS -- "
                      "what this row was measured over is not a question this can ask")
    written = row.get("support")
    source = written if isinstance(written, dict) else row.get("components")
    if not isinstance(source, dict):
        return None, "row carries neither a `support` field nor a components object"
    found = {k: source[k] for k in declared
             if isinstance(source.get(k), int) and not isinstance(source.get(k), bool)}
    if not found:
        return None, (f"row records none of its family's support keys ({', '.join(declared)}) -- "
                      "the size of the population behind this number is not recorded anywhere "
                      "in it")
    return found, None


def support_change(head_row, disk_row) -> tuple:
    """Compare the support of TWO measurements of one row. `(None, None)` when they agree.

    The comparison is across TIME (the committed measurement vs the one on disk), never across
    two readings of the same object -- so it is not the tautology shape: nothing here re-derives
    a support from the same source it checks it against.
    """
    head, head_why = row_support(head_row)
    disk, disk_why = row_support(disk_row)
    if head is None or disk is None:
        which = "the committed row" if head is None else "the re-measured row"
        return SUPPORT_UNGRADEABLE, (
            f"this row was measured a second time and the two measurements cannot be compared: "
            f"{which} {head_why or disk_why}. Whether the population moved is unknown, and an "
            "unavailable check is a failed check -- record a support descriptor before landing")
    if head == disk:
        return None, None
    moved = []
    for key in sorted(set(head) | set(disk)):
        before = head.get(key, "absent")
        after = disk.get(key, "absent")
        if before != after:
            moved.append(f"{key} {before} -> {after}")
    return SUPPORT_CHANGED, (
        "this row's population moved between measurements (" + "; ".join(moved) + ") -- the "
        "re-measurement is NOT a refresh of the published number, it is a different measurement "
        "written to the same name, and the two are not comparable. Not landed automatically: "
        "decide whether the new population IS this row's population")


def _row_status(atom_id: str, row, writers: dict, since_fn, attribution=None) -> dict:
    """Reconcile ONE ledger row. Every non-`current` branch is a fact about the row or about
    git, never an inference about intent (R9)."""
    out = {"item": atom_id, "kind": "row", "producers": []}
    if not isinstance(row, dict):
        return {**out, "status": "unattributable", "detail": "row is not an object"}
    producers = producers_for(atom_id, writers, attribution)
    out["producers"] = producers
    if not producers:
        return {**out, "status": "no_producer",
                "detail": "no ledger-writing module names this atom -- nothing can refresh it"}
    sha = row.get("run_git_commit")
    if not isinstance(sha, str) or not sha.strip():
        return {**out, "status": "unattributable", "detail": "row carries no run_git_commit"}
    if not isinstance(row.get("measured_at"), str) or not row["measured_at"].strip():
        return {**out, "status": "unattributable", "detail": "row carries no measured_at"}
    n = since_fn(sha, producers)
    if n is None:
        return {**out, "status": "unattributable",
                "detail": f"run_git_commit {sha[:9]} is unknown to git -- freshness ungradeable"}
    if n > 0:
        return {**out, "status": "stale",
                "detail": (f"{n} commit(s) touched {', '.join(producers)} since {sha[:9]}; "
                           "the published number was produced by code that has changed")}
    return {**out, "status": CURRENT, "detail": f"producers unchanged since {sha[:9]}"}


def reconcile(ledger=None, writers=None, declared=None, family=None, since_fn=None,
              unlanded=None) -> list:
    """DECLARED (the coupling authority + the discovered family) vs ACTUAL (the COMMITTED ledger).

    The graded subject is the ledger at HEAD, because that is what the public door renders -- see
    the block above `landed_ledger`. `unlanded` is the working-tree ledger, used ONLY to tell a
    row that was never re-measured from one that was re-measured and never committed.

    Every argument is injectable so tests pin their own world and never read live disk.
    """
    if ledger is None:
        # An UNREADABLE ledger is one defect, not one per declared pair and one per family tool.
        # Reported as itself and nothing else -- see `ledger_is_readable`. It is drift (an
        # unavailable check is a FAILED check, R15), and it is not refreshable: no gap tool
        # re-run repairs a file that cannot be read.
        if not ledger_is_readable():
            return [{"item": str(LEDGER_PATH), "kind": "ledger", "producers": [],
                     "status": "ledger_unreadable",
                     "detail": "the gap ledger is absent or malformed -- no row, pair or tool "
                               "verdict can be graded until it reads"}]
        ledger = landed_ledger()
        if ledger is None:
            # The file reads on disk but NOT at HEAD. Distinct from unreadable, and distinct from
            # stale: nothing about the numbers is known to be wrong, but nothing about them is
            # PUBLISHED either, so no row verdict here would describe the door. Drift, and not
            # refreshable by a gap tool -- the repair is to commit the ledger.
            return [{"item": str(LEDGER_PATH), "kind": "ledger", "producers": [],
                     "status": "ledger_not_committed",
                     "detail": "the gap ledger reads on disk but not at HEAD -- the published "
                               "door renders a committed ledger, so no row can be graded"}]
        if unlanded is None:
            unlanded = load_ledger()
    writers = discover_writers() if writers is None else writers
    family = family_members() if family is None else family
    if since_fn is None:
        def since_fn(sha, paths):
            return commits_since(sha, paths)
    if declared is None:
        declared = _declared_pairs()

    # Parsed ONCE for the whole reconcile: attribution is now an AST resolution, not a substring
    # test, so re-deriving it per row would parse the repo fourteen times over.
    attribution = write_site_attribution(writers)
    results = [_row_status(atom_id, row, writers, since_fn, attribution)
               for atom_id, row in sorted(ledger.items())]
    # A row that is not current AT HEAD may still have been re-measured on disk. That is a
    # different defect with a different repair, so it gets its own status rather than being
    # folded into `stale` (which would send a tick to re-run a tool whose measurement already
    # exists, republishing a figure that can move) or into `current` (the fail-open being fixed).
    if unlanded:
        for r in results:
            if r.get("kind") != "row" or r.get("status") in (CURRENT, "no_producer"):
                continue
            disk_row = unlanded.get(r["item"])
            if disk_row is None:
                continue
            if _row_status(r["item"], disk_row, writers, since_fn,
                           attribution).get("status") == CURRENT:
                r["status"] = MEASURED_NOT_LANDED
                r["detail"] = (
                    f"HEAD's row is not current ({r['detail']}), but the working-tree ledger "
                    "holds a measurement taken by current code -- the number was re-taken and "
                    "never committed, so the door still shows the old one")
    # SUPPORT, and it deliberately runs over rows the pass above SKIPPED (2026-08-12).
    # That pass ignores `current` rows, which is exactly where this defect hides: a re-run on
    # unchanged code makes the disk row current, so a population swap on an already-current row
    # was graded `current` by every branch here and read as "nothing to see". Freshness and
    # support are independent questions and the answer to one may not stand in for the other.
    #
    # It runs ONLY where a SECOND measurement exists (the committed row and the disk row differ).
    # Identical rows are one measurement, so there is no comparison to make and no verdict to
    # give -- without that condition the four rows carrying no support descriptor would report
    # SUPPORT_UNGRADEABLE on every clean reconcile forever, which is an alarm no act can clear
    # and this project has a standing census of those.
    #
    # It OVERRIDES whatever the row read before, `current` and `measured_not_landed` alike,
    # because the repair differs at the root: those say "land it", this says do not land it yet.
    if unlanded:
        for r in results:
            if r.get("kind") != "row":
                continue
            head_row = ledger.get(r["item"])
            disk_row = unlanded.get(r["item"])
            if disk_row is None or head_row is None or disk_row == head_row:
                continue
            status, detail = support_change(head_row, disk_row)
            if status is not None:
                r["status"] = status
                r["detail"] = detail
    for world_id in sorted(declared):
        if world_id not in ledger:
            results.append({"item": world_id, "kind": "pair", "producers": [],
                            "status": "never_measured",
                            "detail": "coupled pair declared in the map with no ledger row"})
    for path in family:
        if not any(path in r["producers"] for r in results):
            if (_GATED_ON_DECLARED_PAIR.search(writers.get(path, "") or "")
                    and not ((attribution.get(path) or set()) & declared)):
                results.append({"item": path, "kind": "tool", "producers": [path],
                                "status": GATED_UNDECLARED,
                                "detail": "family gap tool that refuses its own write until the "
                                          "map couples its pair, and the map does not -- a re-run "
                                          "measures and prints 'ledger NOT written'"})
                continue
            results.append({"item": path, "kind": "tool", "producers": [path],
                            "status": "never_landed",
                            "detail": "family gap tool whose output appears in no ledger row"})
    # THE FAIL-CLOSED HALF of the write-site repair. Attribution got STRICTER, so its failure
    # mode reversed: a missed producer no longer manufactures work, it makes a row look fresher
    # than it is. A write site this resolver cannot read is therefore reported as drift rather
    # than resolving to the empty set in silence -- an unavailable check is a failed check (R15).
    for path, lines in sorted(unresolved_write_sites(writers).items()):
        results.append({"item": path, "kind": "writer", "producers": [path],
                        "status": ATTRIBUTION_UNRESOLVED,
                        "detail": "ledger write site(s) at line(s) "
                                  + ", ".join(str(n) for n in lines)
                                  + " name their atom in a form this resolver cannot read, so "
                                    "any row they write has no producer and would read as fresh "
                                    "forever -- bind the id to a module-level constant"})
    return results


def _declared_pairs() -> set:
    """World atoms the map says are coupled. Import failure => empty (this reconcile then reports
    only what the ledger itself shows), never a crash that would take the whole watch down."""
    try:
        from background.coupled_triad import _load_map_atoms, build_coupling
        return set(build_coupling(_load_map_atoms()).keys())
    except Exception:
        return set()


def drift(results: list) -> list:
    """The rows that diverge. Clean == []."""
    return [r for r in results if r.get("status") != CURRENT]


def summary_lines(results: list) -> list:
    d = drift(results)
    if not d:
        return [f"[GAP-LEDGER] clean -- all {len(results)} gap rows measured by current code."]
    lines = [f"[GAP-LEDGER] DRIFT -- {len(d)} of {len(results)} gap entries diverge:"]
    lines += [f"    x [{r['status']}] {r['item']}: {r['detail']}" for r in d]
    return lines


# --- THE WORK LIST -----------------------------------------------------------------------------
# The reconcile above says WHICH rows are stale. This says WHICH OF THOSE A RE-RUN COULD CLEAR,
# and by running what. It is the drain the drift set needs: a ratchet with no drain is a cleanup,
# not a control (feedback_a_ratchet_with_no_drain_is_a_cleanup_not_a_control), and a drift set no
# lane can act on is the shape that let a red operational signal page for 13 hours with no draw
# rung behind it. Ownership of the re-run is decided in docs/design/GAP_TOOL_RERUN_OWNERSHIP.md:
# the DRAW LADDER owns it, not this module and not the watcher -- so this stays REPORT-ONLY by
# construction (G-R3). It prints commands; it has never run one.

# A row is refreshable iff RE-MEASURING IT would change its verdict. `stale` and `unattributable`
# both describe a row whose recorded measurement is not gradeable against current code, and both
# are cleared by taking the measurement again.
#
# `never_landed` JOINED THEM on 2026-08-10, and the reason the first cut got it wrong is worth
# keeping. The original exclusion read "no re-run clears a row that does not exist" and swept
# `never_measured` and `never_landed` into one sentence. They are not the same fact:
#
#   never_measured -- a pair the MAP declares with no ledger row and no producer to point at.
#                     There is nothing to run. Genuinely un-drainable; still excluded.
#   never_landed   -- a tool that EXISTS, on disk, in the discovered family. If it is invocable
#                     it can be run right now and the run is exactly what lands the row.
#
# `tools/couple_cohort.py` was reported never_landed for two days as a permanent member of a
# drift set no rung could act on -- and `python3 -m tools.couple_cohort` runs clean in seconds.
# The exclusion was not protecting the ladder from a wedge, it was hiding the one item on the
# list that a single command would have closed (feedback_a_ratchet_with_no_drain_is_a_cleanup).
#
# The wedge concern was real, and it survives as a NARROWER rule below rather than as a status
# ban: a never_landed tool with no invocable runner is still excluded from the work list, because
# there the ITEM IS THE TOOL and no command exists that could ever land its row.
REFRESHABLE_STATUSES = ("stale", "unattributable", "never_landed")

# The two support verdicts, which are the opposite of refreshable: a re-run does not clear them,
# it is what CAUSED them. Named as a set so the refusal in `refresh_work` cannot be regressed by
# adding a status to `REFRESHABLE_STATUSES` and not noticing this one.
_SUPPORT_STATUSES = (SUPPORT_CHANGED, SUPPORT_UNGRADEABLE)

# Statuses whose item is a TOOL (the thing to run) rather than a ROW (a number on a public door).
# The distinction decides what happens when nothing is invocable -- see `refresh_work`.
_TOOL_ITEM_STATUSES = ("never_landed",)

# An INVOCABLE producer: it writes the ledger (already true of every producer) AND can be run as a
# program with the write flag. `background/fabric_gap_ledger.py` writes rows through a function and
# has no `__main__` -- it is a producer but not a runner, and offering it as the refresh command
# would be a command that cannot be typed. The runner for its rows is the tool that imports it.
_RUNNER_MARKER = re.compile(r"--write-ledger")
_INVOCABLE_MARKER = re.compile(r"__main__")


def runners_for(producers: list, writers: dict) -> list:
    """The producers of this row that can actually be RUN to re-take its measurement."""
    return sorted(
        p for p in producers
        if _RUNNER_MARKER.search(writers.get(p, "") or "")
        and _INVOCABLE_MARKER.search(writers.get(p, "") or "")
    )


def in_run_producers(producers: list, project_dir: Path | None = None) -> list:
    """The producers of this row that the simulation run loop IMPORTS -- they write it in-run.

    Such a row is the run's measurement of the run's own population, so no `--write-ledger`
    tool re-takes it: the offline tool measures its own frozen population and overwrites the
    live figure. 2026-12-01: the RUNG 4b doorbell handed `tools.couple_w2_11_d5 --write-ledger`
    for the stale W2_11 row, and running it replaced a 468-account live book (gap 0.0584, with
    its remittance attribution) by the 4000-customer offline scenario (gap 0.0061) -- a 9.6x
    move that was a change of population, not of measurement. Derived from imports, never listed.
    """
    root = Path(project_dir or PROJECT_DIR)
    imported = set()
    for p in sorted((root / "simulation").glob("*.py")):
        try:
            tree = ast.parse(p.read_text(errors="ignore"))
        except (OSError, SyntaxError, ValueError):
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported.update(a.name for a in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imported.add(node.module)
                imported.update(f"{node.module}.{a.name}" for a in node.names)
    return sorted(p for p in producers
                  if p.endswith(".py") and p[:-3].replace("/", ".") in imported)


_SAFE_REFRESH_ARG = re.compile(r"^(--[a-z][a-z0-9-]*|-?\d+(\.\d+)?)$")


def safe_refresh_args(recorded) -> list[str]:
    """The subset of a row's declared `refresh_args` that may be put into a command line.

    THE LEDGER IS DATA AND THIS OUTPUT IS RUN. A row declares how to reproduce itself, and a
    tick pastes that string into a shell -- so the row must not be able to say anything except
    "a flag" or "a number". Anything else (a path, a quote, a semicolon, a `--flag=value` pair,
    an env assignment) is dropped and the caller falls back to the base invocation, which is
    the behaviour that existed before rows declared anything at all. Fail-safe, not fail-open:
    the worst case is the pre-existing wrong-population refresh, never an arbitrary command.
    """
    if not isinstance(recorded, (list, tuple)):
        return []
    args = [str(a) for a in recorded]
    return args if all(_SAFE_REFRESH_ARG.match(a) for a in args) else []


def refresh_command(runners: list, recorded_args=None) -> str | None:
    """The command a tick would run to re-measure the row. None when nothing is invocable.

    `-m dotted.module`, NOT `python3 path/to/tool.py`: every one of these tools imports
    `simulation.*` / `background.*`, so the path form dies on `ModuleNotFoundError` before it
    measures anything. Found by RUNNING one rather than reading it -- `python3
    tools/couple_w2_4_c6.py --write-ledger` failed in 0.2s, `python3 -m tools.couple_w2_4_c6
    --write-ledger` wrote the row in 0.5s.

    Deliberately the BASE invocation and nothing cleverer: some tools take an optional
    `--population`, and inventing arguments here would be a second, drifting copy of each tool's
    CLI. The acceptance test for the re-run is NOT that this exact string ran -- it is that the
    row reads CURRENT afterwards, which `reconcile()` decides independently of this string.

    THAT ACCEPTANCE TEST WAS THE HOLE, and `--population` was the exact example (2026-08-11,
    H_GAP_fabric_belief_truth_gap Expert Hour). "The row reads CURRENT afterwards" is satisfied
    by a re-run that measures a DIFFERENT POPULATION and writes it to the same row: freshness is
    genuinely restored and the quantity is silently replaced. Filed as a class on 2026-08-10
    (WORKER_FINDING_THE_REFRESH_COMMAND_CAN_CHANGE_THE_POPULATION) against `W2_11`, where a live
    in-run writer reclaimed the row within six minutes. `W1_11_fabric_physics_core` is the
    variant that finding flagged as unprotected -- no in-run writer, so nothing reclaims it --
    and there the base invocation measures 15 AUTHORED premises over a row measured on 200 DRAWN
    ones, flipping `inference_improvement` from +0.0227 to -0.0440. A drain-issued refresh would
    have inverted a published claim about whether inference beats the register.

    So the row now DECLARES its own arguments (`refresh_args`, written by the tool that took the
    measurement) and this function reads them back. That is not the drifting CLI copy the
    paragraph above rejects -- nothing here knows what `--population` means; it concatenates
    what the run recorded. Rows with no declaration behave exactly as before.
    """
    if not runners:
        return None
    module = runners[0][:-3].replace("/", ".") if runners[0].endswith(".py") else runners[0]
    extra = safe_refresh_args(recorded_args)
    return f"python3 -m {module} --write-ledger{''.join(' ' + a for a in extra)}"


def refresh_work(results: list, writers=None, ledger=None) -> list:
    """[{item, status, runners, command, detail}] for every row a re-run could clear.

    FAIL-CLOSED FOR A ROW: a refreshable ROW whose producers are all un-invocable stays IN this
    list with `command: None` and `no_runner: True`. It is a worse defect than a stale row (a
    published number with no way to re-take it), so it must not be the one entry that silently
    vanishes -- that is the exclusion-shaped fail-open this project already has memory of
    (feedback_coverage_derived_from_exclusion_source_is_failopen).

    THE ASYMMETRY, and it is deliberate: a `never_landed` item is a TOOL, not a row. Nothing is
    published, so there is no number anyone could act on wrongly, and no command exists that
    could ever land one -- listing it would make the rung permanently non-empty, which is the
    wedge (feedback_control_that_can_only_fail_wedges). It stays in the DRIFT set, where it is
    reported and visible; it is only kept off the WORK list. A row hides a live public figure
    behind its absence; a dead tool hides nothing.
    """
    writers = discover_writers() if writers is None else writers
    # The COMMITTED ledger, for the same reason `reconcile` grades it: the command must
    # reproduce the row the door renders, not an uncommitted one on this disk. A ledger that
    # cannot be read here costs the declarations, never the work list -- every row simply
    # falls back to its base invocation.
    if ledger is None:
        ledger = landed_ledger() or {}
    work = []
    for r in results:
        status = r.get("status")
        if status in _SUPPORT_STATUSES:
            # THE REFUSAL, stated where it acts rather than left to fall through the bottom of
            # this loop. A support-changed row would otherwise have read `measured_not_landed`
            # and been handed the `surgical_land` command directly below -- the drain would
            # publish a replaced quantity as a refresh, automatically, which is the finding.
            # There is no command for this: re-running reproduces the replacement, and landing
            # it is the act that needs deciding. It stays in `drift()`, reported and visible.
            continue
        if status == MEASURED_NOT_LANDED:
            # The measurement exists; the command is to LAND it, not to re-take it. Re-running
            # here would be the worst of both: it republishes a figure that can move, to fix a
            # problem that was only ever that the existing figure was never committed.
            work.append({
                "item": r["item"], "status": status, "runners": [],
                "command": (f"python3 -m tools.surgical_land -m 'chore(gap-ledger): land the "
                            f"{r['item']} measurement' -- {_repo_relative(LEDGER_PATH)}"),
                "no_runner": False, "detail": r.get("detail", ""),
            })
            continue
        if status not in REFRESHABLE_STATUSES:
            continue
        if in_run_producers(r.get("producers") or []):
            # Re-taken by the next simulation run, never by a command: see `in_run_producers`.
            # It stays in `drift()`, reported and visible; only the wrong command is withheld.
            continue
        runners = runners_for(r.get("producers") or [], writers)
        if not runners and status in _TOOL_ITEM_STATUSES:
            continue
        row = ledger.get(r["item"]) if isinstance(ledger, dict) else None
        declared = (row or {}).get("components", {}).get("refresh_args")
        work.append({
            "item": r["item"],
            "status": r["status"],
            "runners": runners,
            "command": refresh_command(runners, declared),
            "no_runner": not runners,
            "detail": r.get("detail", ""),
        })
    return work


def refresh_lines(work: list) -> list:
    if not work:
        return ["[GAP-LEDGER] no refreshable rows -- nothing a re-run would clear."]
    lines = [f"[GAP-LEDGER] {len(work)} row(s) a re-run would clear:"]
    for w in work:
        how = w["command"] or "NO INVOCABLE PRODUCER -- this row cannot be re-taken (defect)"
        lines.append(f"    -> {w['item']} [{w['status']}]: {how}")
    return lines


def main(argv: list) -> int:
    results = reconcile()
    print("\n".join(summary_lines(results)))
    if "--refresh-work" in (argv or []):
        print("\n".join(refresh_lines(refresh_work(results))))
    return 0


if __name__ == "__main__":
    try:  # seat guard, FIRST act -- refuse to start on foreign soil (background/_seat.py)
        from background._seat import refuse_if_foreign
    except ModuleNotFoundError:  # launched as `python3 background/gap_ledger_reconciler.py`
        from _seat import refuse_if_foreign
    refuse_if_foreign("gap_ledger_reconciler")
    raise SystemExit(main(sys.argv))

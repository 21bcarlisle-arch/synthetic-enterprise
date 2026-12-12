"""COUPLED-TRIAD draw-coupling gate -- binding rule 1 of THE_COUPLED_TRIAD as
ENFORCED CODE (director P1, MAKE_IT_STICK: "convert policy to mechanism, or
accept it will evaporate").

Binding rule 1: "No SIM/world atom reaches L3 ('fails like reality') until the
company has been tested against it and the belief-vs-truth GAP has been
measured." Mechanised here as a BUILD-lane draw gate: a WORLD atom may not be
drawn for BUILD toward L3 unless (a) its coupled company twin exists in the map
with level_current >= 2, AND (b) a non-null gap measurement exists for the pair
in the gap ledger.

This is HARNESS/orchestration code. It reads the maturity map (atom levels +
depends_on) and the gap ledger only. It NEVER reads SIM internals -- the
epistemic wall is intact.

Design source: docs/design/COUPLED_TRIAD_DESIGN.md (esp. section 4.1, the
L3-ceiling gate). The gap-ledger contract is GIVEN by the task, not redesigned
here:

    docs/observability/coupled_gap_ledger.json
    { "<world_atom_id>": {"twin_atom_id": "<C_id>", "gap": <float 0..1 | null>,
                          "measured_at": "<iso8601>", "run_git_commit": "<sha>",
                          "baseline": "<g0 desc>", "note": "..."}, ... }

An entry with a non-null numeric `gap` means "company faced this world, gap
measured." Absent OR null gap means NOT measured -> block L3.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from tools import maturity_map_store as map_store

PROJECT_DIR = Path(__file__).resolve().parent.parent
GAP_LEDGER_PATH = PROJECT_DIR / "docs" / "observability" / "coupled_gap_ledger.json"
MATURITY_MAP_PATH = PROJECT_DIR / "docs" / "design" / "maturity_map.yaml"

# A world atom is identified by lane/id prefix W1_/W2_ (matches how
# supervisor.py names the SIM/world lanes: lane="W2_customer_generator",
# id="W2_7_willingness_classification").
WORLD_PREFIXES = ("W1_", "W2_")

# Authoritative coupling (world short-id -> twin short-id), from
# THE_COUPLED_TRIAD (director P1). Used ONLY as a cross-check against what is
# derived from the live map: build_coupling() raises if the map's C-atom
# depends_on disagree with this table. W2_9 -> C11 is included here because
# C11_segment_debt_policy sits in lane F_risk_compliance with an empty
# depends_on, so its coupling is not derivable from the map and this table is
# its sole source (design section 2.1 notes C11 "may be scoped as a
# company-compliance atom rather than customer-ops").
_AUTHORITATIVE_COUPLING = {
    "W2_7": "C9",
    "W2_8": "C10",
    "W2_5": "C7",
    "W2_4": "C6",
    "W2_10": "C12",
    "W2_6": "C8",
    "W2_9": "C11",
    # W2_11 payment-behaviour source <-> D5 payment consumer (the D5 decomposition
    # coupled triad, director-authorized 2026-07-18 console). The twin is a D-lane
    # atom (not the usual C-lane); the C-prefix depends_on derivation above won't
    # derive it, but the authoritative table is resolved to full ids directly, so a
    # D-lane twin couples fine here. This is the wiring the gap-measurement needs.
    "W2_11": "D5",
    # W1_5 premise-demand-shape <-> C13 weather-normalisation belief (the weather-
    # cascade coupling). DIRECTOR-AUTHORIZED 2026-07-21 console ("twin coupling
    # confirmed per the standing authorization once its proofs pass") -- the proofs
    # verified on the main tree before wiring: C13 built observables-only (temp-only
    # HDD/CDD OLS, zero sim imports, epistemic PASS), the belief-vs-truth gap MEASURED
    # (worst cell = summer 1.040: the company's normalisation earns its keep in winter
    # but is HARMFUL in summer, the real weather-normalisation failure mode), R15
    # mutation controls fire, ledger entry written under W1_5. Derived W1_5->C13 ==
    # this authoritative entry, so build_coupling()'s cross-check passes.
    "W1_5": "C13",
    # W1_6 physics-price-signal <-> C13 weather-normalisation belief (the weather-
    # PRICE facet of the same cascade). DIRECTOR-AUTHORIZED 2026-07-22 console
    # (segmentation-integration follow-on, item 1: "wire the ledger pair"). W1_6's
    # DERIVED-price chain was built to L3-quality 2026-07-20 and its belief-vs-truth
    # gap MEASURED (coupled_gap_ledger#W1_6_physics_price_signal, cold_still_tail
    # 0.397 -- the linear company belief under-prices the convex cold-still spike),
    # ledger twin_atom_id already == C13. Until now W1_6 reached the Proof panel only
    # via _coupled_gaps' defensive "ledger entry not in live coupling" branch; this
    # promotes it to a first-class authoritative pair (pair_count unchanged at 10 --
    # the defensive branch stops adding it, the authoritative row replaces it). C13
    # is the nearest registered company weather twin and carries BOTH the demand
    # (W1_5) and price (W1_6) belief facets; a dedicated company price-belief C-atom
    # remains a proposed follow-on. W1_6 is NOT a C-twin and no C-twin names it in
    # depends_on, so build_coupling never DERIVES this pair -- it is filled in from
    # the table (like W2_9->C11), no cross-check conflict.
    "W1_6": "C13",
    # The FABRIC triad (W1_11 fabric truth -> W1_12 traces -> C14 inference ->
    # H_GAP harness). Registered 2026-08-03 by the H_GAP build, which found the
    # hole: C14's depends_on ALREADY names W1_12, so build_coupling() DERIVES
    # W1_12->C14 -- but the final coupling is assembled from THIS table alone, so
    # a derived-but-unregistered pair is silently dropped. W1_12 therefore sat at
    # L2 as a coupled world atom with no measured gap while the Proof panel's D1
    # detector ("depth nobody copes with") stayed blind to it, and world_l3_blocked
    # never fired. That is a FAIL-OPEN in the gate, not a missing row: the table
    # was acting as a whitelist while reading as a cross-check.
    "W1_12": "C14",
    # W1_11 carries the fabric TRUTH that C14 infers, and its row is the EPC-prior
    # belief measured against that truth (the pair (W1_11, W1_12) is deliberately
    # two rows: two distinct belief sources, and collapsing them would hide what
    # the company's own inference bought over the register it started from). No
    # C-twin names W1_11 in depends_on, so this pair is non-derivable and the table
    # is its sole source -- the same standing as W2_9->C11 above.
    "W1_11": "C14",
    # PB4 world engagement trait <-> C29 per-account engagement estimate. PB4 sits in
    # the W2 lane but its short id is "PB4", so C29's depends_on naming it never
    # derives the pair and the gate logged "no coupled company twin registered" on
    # every cycle. C29's `tools/c29_engagement_ranking` grades
    # `company/crm/engagement_estimate` against the world's own trait -- the
    # belief-vs-truth comparison this rule asks for. That score is a Spearman lift,
    # not a 0..1 gap, so no ledger row is written for it here: the pair reads
    # unmeasured until someone defines the gap, and PB4 stays held below L3.
    "PB4": "C29",
    # W2_39 how a household answers a contact <-> C34 next best action. C34 decides whom to
    # contact and judges it by the uplift it estimates; the world's `sim_p_depart_uncontacted`
    # beside each contacted SVT roll is the true uplift that estimate is graded against. C34's
    # depends_on names B11, not W2_39, so the table is this pair's only source. C34 sits at L1
    # and no gap is defined, so W2_39 stays held below L3.
    "W2_39": "C34",
    # W2_30 per-household demand shape <-> D48 billing accuracy. No import joins them and
    # none may: D48 grades the company's AQ/EAC-shaped bill estimates against the settled
    # actual reads, and those reads carry W2_30's per-household seasonal gas split
    # (`run_phase2b` -> `seasonal_gas_splits_for_book`) and the fabric path's electricity.
    # Its slice 4 grade is what surfaced the gas-heated homes' flat electricity season, so
    # it is already the belief-vs-truth reading of this mechanism. (D48 reached L2 on 13 Oct; the
    # pair's gap is not in the ledger, so W2_30 is still held below L3, now for that.)
    "W2_30": "D48",
    # W1_14 per-cell household weather <-> D48 billing accuracy, on the same standing as W2_30.
    # Each premise's register advance is settled on its own cell's sky (`run_phase2b` hands the
    # per-cell store to the fabric, shape and forward legs), while the supplier estimates from a
    # weather-normal AQ/EAC. The cell's departure from normal is therefore what a true-up
    # corrects, and D48 is the grade that measures it. Held below L3 for D48's level.
    "W1_14": "D48",
    # W2_36 unbilled energy <-> D48 billing accuracy: the director's step 2 named them as one
    # requirement's two halves, the world generating unbilled energy and the company measuring
    # it from what it can see. D48's grades are that belief-vs-truth reading. No gap row yet.
    "W2_36": "D48",
    # W2_38 the world's arrears graded against Ofgem <-> C11 segment debt policy, on the same
    # standing as W2_9. W2_38 is the payment truth (who fails, who settles, how late); C11 is the
    # supplier's own debt model built from bills and contact. The row's couples_with names
    # EP4, whose short id is not a C twin, so the table is this pair's only source. No gap
    # is defined, so W2_38 stays held below L3.
    "W2_38": "C11",
    # B7 home moves <-> D48 billing accuracy, the pair the row's couples_with names. A move is a
    # final bill at the old premise and an unnamed occupier's deemed account at the vacated one;
    # what the company bills across that window against what the world says was used there is
    # D48's belief-vs-truth reading. No company atom detects a move from its own signals yet
    # (no premise_occupancy seam). Gap row since 2026-12-12 (tools/couple_b7_d48_home_moves.py).
    "B7": "D48",
}

# TWIN-EXEMPT world atoms (director-authored exemptions from binding rule 1).
# A world atom is exempt from the coupled-twin L3 gate ONLY when the mechanism it
# models is GENUINELY PUBLIC and directly company-knowable -- the company READS the
# data (e.g. Met Office regional weather outturns/forecasts) rather than INFERRING
# it through the wall, so there is no belief-vs-truth gap to measure and requiring a
# twin would fabricate epistemics for data a real supplier simply reads. This set is
# DIRECTOR-RESERVED: an atom enters it only by an explicit director console act, never
# by agent discretion (adding a non-public atom here would fail OPEN the L3 gate -- the
# exact thing binding rule 1 exists to prevent). Each entry names its grounds + provenance.
_TWIN_EXEMPT = {
    # National weather signal -- Met Office public data (the original precedent; W1_3
    # reached L3 by director console ratification 2026-07-20 without a twin).
    "W1_3",
    # Regional weather field -- Met Office public regional outturns/forecasts. Director
    # console 2026-07-21 (verbatim grounds): "regional weather is public and company-
    # knowable (Met Office; W1_3 precedent) -- requiring a twin there fabricates
    # epistemics for data a real supplier simply reads." The atom's own map log has
    # carried "Regional weather is COMPANY-KNOWABLE (genuinely public)" since 2026-07-13.
    "W1_4",
}


def is_twin_exempt(world_atom: dict) -> bool:
    """True iff this world atom is director-exempted from the coupled-twin L3 gate
    (its mechanism is public/company-knowable, so no belief-vs-truth gap exists).
    Matches on the short lane-and-number id, so it is stable across id renames."""
    if not isinstance(world_atom, dict):
        return False
    return _short_id(world_atom.get("id") or "") in _TWIN_EXEMPT


_SHORT_ID_RE = re.compile(r"^(W\d+_\d+|[A-Z]+\d+)")


def _short_id(full_id: str) -> str:
    """Reduce a full atom id to its short lane-and-number token, e.g.
    'W2_7_willingness_classification' -> 'W2_7', 'C10_self_rationing_detection'
    -> 'C10'. Falls back to the full id when it does not match the pattern."""
    m = _SHORT_ID_RE.match(full_id or "")
    return m.group(1) if m else (full_id or "")


def is_world_atom(atom: dict) -> bool:
    """True if the atom belongs to a SIM/world lane (W1_/W2_ prefix on its lane
    or id)."""
    if not isinstance(atom, dict):
        return False
    lane = atom.get("lane") or ""
    atom_id = atom.get("id") or ""
    return any(lane.startswith(p) for p in WORLD_PREFIXES) or any(
        atom_id.startswith(p) for p in WORLD_PREFIXES
    )


def build_coupling(atoms: list) -> dict:
    """Return {world_full_id: twin_full_id}, derived from the map's C-atom
    depends_on and cross-checked against _AUTHORITATIVE_COUPLING.

    Derivation: each company twin (id short-form starts with 'C') that names a
    world atom in its depends_on yields a world->twin pair. Every derived pair
    MUST agree with the authoritative table -- a disagreement (same world atom
    coupled to a different twin) raises ValueError, per the task ("raise if they
    disagree"). Authoritative pairs that the map cannot derive (W2_9->C11, whose
    twin has an empty depends_on) are filled in from the table where both atoms
    are present in the map.
    """
    if not isinstance(atoms, list):
        return {}
    short_to_full: dict = {}
    for a in atoms:
        if isinstance(a, dict) and a.get("id"):
            short_to_full.setdefault(_short_id(a["id"]), a["id"])

    derived_short: dict = {}
    for a in atoms:
        if not isinstance(a, dict):
            continue
        twin_short = _short_id(a.get("id") or "")
        if not twin_short.startswith("C"):
            continue
        for dep in a.get("depends_on") or []:
            dep_short = _short_id(dep)
            if any(dep_short.startswith(p) for p in WORLD_PREFIXES):
                derived_short[dep_short] = twin_short

    # Cross-check every derivable pair against the authoritative table.
    for world_short, twin_short in derived_short.items():
        expected = _AUTHORITATIVE_COUPLING.get(world_short)
        if expected is not None and expected != twin_short:
            raise ValueError(
                "COUPLED_TRIAD coupling disagreement: map derives "
                f"{world_short}->{twin_short} but authoritative table has "
                f"{world_short}->{expected}. Reconcile maturity_map.yaml "
                "depends_on with THE_COUPLED_TRIAD before drawing."
            )

    # Final coupling = authoritative table (complete, incl. non-derivable
    # W2_9->C11), resolved to full ids present in the given atom set.
    coupling: dict = {}
    for world_short, twin_short in _AUTHORITATIVE_COUPLING.items():
        world_full = short_to_full.get(world_short)
        twin_full = short_to_full.get(twin_short)
        if world_full and twin_full:
            coupling[world_full] = twin_full
    return coupling


def _twin_id_for(world_atom: dict, atoms: list):
    """Full id of the company twin coupled to the given world atom, or None."""
    world_id = world_atom.get("id") if isinstance(world_atom, dict) else None
    if not world_id:
        return None
    coupling = build_coupling(atoms)
    if world_id in coupling:
        return coupling[world_id]
    # Fall back to short-id lookup in the authoritative table, resolved against
    # the atom set (covers a world atom whose full id differs slightly).
    twin_short = _AUTHORITATIVE_COUPLING.get(_short_id(world_id))
    if not twin_short:
        return None
    for a in atoms:
        if isinstance(a, dict) and _short_id(a.get("id") or "") == twin_short:
            return a["id"]
    return None


def load_gap_ledger(path=None) -> dict:
    """Load the coupled gap ledger. A missing file returns {} (the correct
    current state: nothing measured yet, so ALL world->L3 BUILD draws are
    blocked). A malformed/unreadable file also degrades to {} -- an unavailable
    ledger is treated as 'nothing measured', which fails CLOSED (blocks L3),
    never fails open."""
    p = Path(path) if path is not None else GAP_LEDGER_PATH
    if not p.is_file():
        return {}
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def gap_measured(world_id: str, ledger: dict) -> bool:
    """True iff the ledger has an entry for this world atom carrying a non-null
    numeric gap. Absent OR null OR non-numeric gap -> False (not measured)."""
    if not isinstance(ledger, dict):
        return False
    entry = ledger.get(world_id)
    if not isinstance(entry, dict):
        return False
    gap = entry.get("gap")
    # bool is a subclass of int; a boolean gap is malformed, not a measurement.
    if isinstance(gap, bool):
        return False
    return isinstance(gap, (int, float))


def world_l3_blocked(world_atom: dict, atoms: list, ledger: dict):
    """Binding rule 1 as a predicate.

    Returns (blocked, reason). blocked is True -- with a human-readable reason
    -- when ALL of:
      * the atom is a world atom (W1_/W2_ lane/id prefix), AND
      * its next BUILD step targets L3 or beyond (level_current+1 >= 3 and it
        still has a gap up to a level_target >= 3), AND
      * the coupling is NOT closed: the coupled company twin is missing, or the
        twin's level_current < 1, or the pair's gap is unmeasured in the ledger.

    A non-world atom, an atom not stepping toward L3, or one whose coupling is
    closed returns (False, ...). The gate never blocks BUILD below L3 -- a world
    atom builds freely up to L2 (design section 4.1: cap at L2 until the
    coupling closes).
    """
    if not is_world_atom(world_atom):
        return False, "not a world atom"

    level_current = world_atom.get("level_current")
    level_target = world_atom.get("level_target")
    if not isinstance(level_current, int) or not isinstance(level_target, int):
        return False, "level_current/level_target not integers"

    # Only the step INTO L3 (or beyond) is gated. Building toward <=L2 is free.
    next_target = level_current + 1
    if next_target < 3 or level_target < 3 or level_current >= level_target:
        return False, "next BUILD step does not target L3"

    world_id = world_atom.get("id") or "<unknown>"

    # Director-authored twin exemption: a genuinely-public, company-knowable
    # mechanism (e.g. Met Office regional weather) has no belief-vs-truth gap, so
    # binding rule 1 does not apply -- the company reads the data, it does not infer
    # it through the wall. Checked AFTER confirming the step targets L3 (so a non-L3
    # step still returns its own reason) and BEFORE the twin lookup (an exempt atom
    # has no twin by design). Director-reserved set (see _TWIN_EXEMPT).
    if is_twin_exempt(world_atom):
        return False, (
            f"{world_id} is director-exempt from the coupled-twin L3 gate "
            "(public/company-knowable mechanism -- no belief-vs-truth gap to measure)"
        )

    twin_id = _twin_id_for(world_atom, atoms)
    if twin_id is None:
        return (
            True,
            f"{world_id} targets L3 but has no coupled company twin registered "
            "in the map -- binding rule 1: a world mechanism no company "
            "capability has been tested against cannot reach L3 (registration "
            "defect if level_target>=3 with no twin).",
        )

    by_id = {a["id"]: a for a in atoms if isinstance(a, dict) and a.get("id")}
    twin = by_id.get(twin_id)
    twin_level = twin.get("level_current") if isinstance(twin, dict) else None
    if not isinstance(twin_level, int) or twin_level < 2:
        return (
            True,
            f"{world_id} targets L3 but its coupled twin {twin_id} is at "
            f"level_current={twin_level} (<2) -- the company capability is not yet "
            "mechanically real (L2) enough to have coped with this world "
            "(binding rule 1, design section 4.1).",
        )

    if not gap_measured(world_id, ledger):
        # A row with a null gap is not the same state as no row: its writer measured the
        # pair and found the gap undefined (e.g. the twin holds no belief to grade). The
        # wall still holds, but its reason must carry the row's own words, or it tells
        # the reader to go and measure something already measured.
        entry = ledger.get(world_id) if isinstance(ledger, dict) else None
        if isinstance(entry, dict):
            said = entry.get("baseline") or entry.get("note") or "no reason given"
            return (
                True,
                f"{world_id} targets L3 but the gap ledger's row for pair "
                f"({world_id} <-> {twin_id}) carries no gap: {said} -- binding "
                "rule 1: a gap must exist and be measured before L3, so the twin "
                "must first hold a belief that can be graded.",
            )
        return (
            True,
            f"{world_id} targets L3 but the belief-vs-truth GAP for pair "
            f"({world_id} <-> {twin_id}) is unmeasured in the gap ledger -- "
            "binding rule 1: the gap must be measured before L3.",
        )

    return False, f"coupling closed for {world_id} <-> {twin_id}"


def _load_map_atoms() -> list:
    try:
        import yaml
    except ImportError:
        return []
    try:
        atoms = map_store.load_atoms(MATURITY_MAP_PATH)
    except (OSError, yaml.YAMLError):
        return []
    return atoms if isinstance(atoms, list) else []


# Module-level coupling derived from the live map, for callers that want it
# without re-loading. A missing/malformed map yields {} rather than an
# import-time crash. A genuine coupling DISAGREEMENT still raises (fail loud),
# per the task.
COUPLING = build_coupling(_load_map_atoms())

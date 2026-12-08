"""The one work system, increment 1: the item store, the one rule that picks, and the staging
findings as its first source, run in SHADOW beside the old ladder.

Built to `docs/design/ONE_WORK_SYSTEM_DECISION_MAP_2026-11-20.md` (D1, D2, D6, D9). The practice it
rests on is `docs/market_research/one_backlog_and_flow_practice_2026-11-20.md` (K8).

What this increment is and is not:

* **The store (D1, D2).** One YAML file per item at `docs/work/items/<id>.yaml`. `validate()` is
  the shape; `write_item`/`read_item` round-trip it.
* **The pick (D6).** `next_item()` is the whole ranking rule. It returns the item AND the reason,
  because a pick nobody can audit afterwards is one nobody can disagree with.
* **The first source (D9 step 2).** `items_from_staging()` turns each classified finding in the
  staging root into an item whose evidence is the document. While the cut-over flag
  (`docs/work/cutover.yaml`) reads `shadow`, those items are DERIVED on every read and never
  written: writing 185 files now would make a second store of the same work that drifts from the
  staging root within the hour, which is the exact failure the steer is about. The files are
  written at cut-over (`--migrate --write`), in the commit that stops the staging root being a
  queue.
* **Side by side (D9 step 2).** `shadow_record()` is called by the supervisor's draw with the
  ladder's own string; it logs what `next_item()` would have picked next to it and changes nothing.
  `--compare` reads the day back.

* **The second source (D3, D7).** `items_from_maturity_map()` turns each live atom with a level gap
  into an `atom_step` item, behind its own flag (`maturity_map:` in the cut-over file). The atom's
  `dial_inherited` is deliberately NOT carried: the director retired the dials on 21 Nov, so a
  map atom reaches the pick only through its share row, like any other item. In shadow this is
  the side-by-side of the dial-weighted self-refill against the share table; after cut-over the
  supervisor's `_maturity_map_draw` and `_maturity_map_draw_concurrent` were deleted (D9 step 3).
  The old draw's RULES travel with the atoms as `held` (not its dials, which are retired):
  coupled-triad binding rule 1, a park, an external `blocked_on`, and the pass ceilings. A held
  step is visible in the store and never picked. Atom steps are derived from the map on every
  read and written only when their state first changes: the map's level, not a copy of it, says
  whether the gap is still open.

* **The third source: the knowledge gaps.** `items_from_knowledge_gaps()` reads the one place the
  gaps are listed as work, `docs/institutional/reading_log_against_the_gaps.md`: each `### G<n>.`
  heading and each bullet of its queue ("gaps with no candidates listed yet") is a `knowledge`
  item. A heading marked `held` is held by the log's own just-in-time rule (read when its build
  comes up). Behind `knowledge_gaps:` in the cut-over file; derived on each read like the atoms,
  and a written item whose gap has left the log reads done. Nothing drew these before, so there is
  no old draw to delete.

Not yet here, and where each goes: the claim (D5) replaces the delivery-lane and seat claim stores
in the migration that deletes them; the draw-count park needs that claim.
"""

from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import yaml

PROJECT_DIR = Path(__file__).resolve().parent.parent
ITEMS_DIR = PROJECT_DIR / "docs" / "work" / "items"
CUTOVER_FILE = PROJECT_DIR / "docs" / "work" / "cutover.yaml"
PRIORITY_ORDER = PROJECT_DIR / "docs" / "direction" / "priority_order.yaml"
STAGING_ROOT = PROJECT_DIR / "docs" / "staging"

#: Gitignored; in the shared tree whatever tree the caller stands in, beside the claim stores.
SHADOW_LOG_NAME = ".work_items_shadow.jsonl"

LANES = ("world", "supplier", "building")
KINDS = ("correctness", "feature", "knowledge", "trial", "harness")
CLASSES = ("stop_the_line", "dated", "standard")
SEVERITIES = ("BLOCKING", "LATENT", "RECORDED")
SOURCES = ("finding", "gate_breach", "cold_read", "knowledge_gap", "steer", "question",
           "seam_gap", "alarm", "atom_step", "census_red")
STATES = ("open", "chosen", "done", "parked", "obsolete")
DECIDERS = ("machine", "director")
CUTOVER_MODES = ("off", "shadow", "on")

REQUIRED = ("id", "title", "lane", "kind", "class", "severity", "source", "evidence", "decider",
            "state", "opened_at")

_ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")

#: The finding header's lane (`finding_severity.LANES`) to the item's side (D4). W1-W3 and W5 are
#: the world. W4 is the epistemic wall's verifier, which guards the seam and is built by the
#: harness, so it is building. A (strategy and governance) and H (harness) are how the work is
#: done, so building. B-G are the supplier's departments.
FINDING_LANE_TO_SIDE = {
    "A_strategy_governance": "building",
    "B_commercial": "supplier",
    "C_customer_ops": "supplier",
    "D_billing_metering": "supplier",
    "E_finance_treasury": "supplier",
    "F_risk_compliance": "supplier",
    "G_data_learning": "supplier",
    "H_harness": "building",
    "W1_market_weather": "world",
    "W2_customer_generator": "world",
    "W3_industry_systems": "world",
    "W4_the_wall": "building",
    "W5_banking_payment_rails": "world",
}


# ---------------------------------------------------------------------------------------------
# The store (D1, D2)
# ---------------------------------------------------------------------------------------------

def validate(item: dict) -> list[str]:
    """Every way `item` departs from the D2 shape, as sentences. Empty means valid."""
    errors = [f"missing {k}" for k in REQUIRED if item.get(k) in (None, "")]
    if errors:
        return errors
    if not _ID_RE.match(str(item["id"])):
        errors.append(f"id {item['id']!r} is not a kebab slug")
    for field, allowed in (("lane", LANES), ("kind", KINDS), ("class", CLASSES),
                           ("severity", SEVERITIES), ("source", SOURCES), ("state", STATES),
                           ("decider", DECIDERS)):
        if item[field] not in allowed:
            errors.append(f"{field} {item[field]!r} not one of {'/'.join(allowed)}")
    if item["class"] == "dated" and not item.get("due"):
        errors.append("class dated carries no due date")
    if item["state"] == "done" and not item.get("done_evidence"):
        errors.append("done without done_evidence")
    if item["state"] == "parked":
        parked = item.get("parked") or {}
        if not parked.get("reason") or not parked.get("revisit"):
            errors.append("parked without a reason and a revisit date")
    if item["state"] == "obsolete" and not item.get("obsolete"):
        errors.append("obsolete without a reason")
    if item["state"] == "chosen" and not item.get("chosen_by"):
        errors.append("chosen without chosen_by")
    if not isinstance(item["evidence"], list) or not item["evidence"]:
        errors.append("evidence must be a non-empty list")
    return errors


def write_item(item: dict, items_dir: Path = ITEMS_DIR) -> Path:
    errors = validate(item)
    if errors:
        raise ValueError(f"item {item.get('id')!r} refused: {'; '.join(errors)}")
    items_dir.mkdir(parents=True, exist_ok=True)
    path = items_dir / f"{item['id']}.yaml"
    path.write_text(yaml.safe_dump(item, sort_keys=False, allow_unicode=True), encoding="utf-8")
    return path


def read_item(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def stored_items(items_dir: Path = ITEMS_DIR) -> list[dict]:
    if not items_dir.is_dir():
        return []
    return [read_item(p) for p in sorted(items_dir.glob("*.yaml"))]


# ---------------------------------------------------------------------------------------------
# The first source: staging findings (D3 row 1, D9 step 2)
# ---------------------------------------------------------------------------------------------

_DATE_IN_NAME_RE = re.compile(r"_(\d{4}-\d{2}-\d{2})\.md$")
_TITLE_RE = re.compile(r"(?m)^# +(.+)$")
_ATOM_RE = re.compile(r"\*\*Atom:?\*\*:?\s*`([A-Za-z0-9_]+)`")


def _slug(name: str) -> str:
    stem = _DATE_IN_NAME_RE.sub("", name).removesuffix(".md")
    return re.sub(r"[^a-z0-9]+", "-", stem.lower()).strip("-")


def items_from_staging(staging_root: Path = STAGING_ROOT) -> tuple[list[dict], list[str]]:
    """One item per classified finding in the staging root, and the documents refused, by reason.

    `kind` is not in the finding header, so it is set by a stated rule rather than read: a finding
    reports something wrong, so it is `correctness`, and on the building side `harness`. Triage
    corrects it per item. `affects` is not stated by the header either and is left `None`, which a
    reader can see is unassessed; an empty list would assert it affects nothing. `opened_at` is the
    date in the filename (every finding carries one), else the file's mtime.
    """
    from background.finding_severity import scan_staging_root

    items: list[dict] = []
    refused: list[str] = []
    for parsed in scan_staging_root(staging_root):
        if parsed.path.suffix != ".md":
            refused.append(f"{parsed.path.name}: not a markdown finding")
            continue
        if not parsed.is_classified:
            refused.append(f"{parsed.path.name}: {parsed.reason}")
            continue
        side = FINDING_LANE_TO_SIDE.get(parsed.lane or "")
        if side is None:
            refused.append(f"{parsed.path.name}: lane {parsed.lane!r} has no side")
            continue
        text = parsed.path.read_text(encoding="utf-8", errors="replace")
        title = _TITLE_RE.search(text)
        atom = _ATOM_RE.search(text)
        dated = _DATE_IN_NAME_RE.search(parsed.path.name)
        opened = (dated.group(1) + "T00:00:00+00:00" if dated else
                  datetime.fromtimestamp(parsed.path.stat().st_mtime, timezone.utc).isoformat())
        items.append({
            "id": _slug(parsed.path.name),
            "title": (title.group(1).strip() if title else parsed.path.stem),
            "lane": side,
            "kind": "harness" if side == "building" else "correctness",
            "affects": None,
            "class": "standard",
            "severity": parsed.severity,
            "source": "finding",
            # The staging root is always <repo>/docs/staging, so this is the repo-relative path.
            "evidence": [parsed.path.relative_to(staging_root.parent.parent).as_posix()],
            "knowledge_gap": None,
            "insight": None,
            "decider": "machine",
            "director_rank": None,
            "atom": (atom.group(1) if atom and atom.group(1) != "unminted" else None),
            "blocked_by": [],
            "occurrences": 1,
            "state": "open",
            "opened_at": opened,
            "chosen_at": None,
            "closed_at": None,
            "chosen_by": None,
            "done_evidence": None,
            "parked": None,
            "obsolete": None,
            "finding_lane": parsed.lane,
        })
    return items, refused


# ---------------------------------------------------------------------------------------------
# The second source: maturity-map atom steps (D3, D7), with no dial
# ---------------------------------------------------------------------------------------------

#: The map records no date a step opened. Every atom step carries this one, the day the map became
#: the self-refill's draw source (MATURITY_MAP.md §6, 2026-07-10), so the age rule ties across
#: atoms and the id breaks the tie. GAP: a real per-step age needs the date written at migration
#: (`--migrate --write`), not invented here.
ATOM_STEP_OPENED_AT = "2026-07-10T00:00:00+00:00"


def atom_item_id(atom_id: str) -> str:
    return "atom-" + re.sub(r"[^a-z0-9]+", "-", str(atom_id).lower()).strip("-")


def _named(field: Any) -> list:
    """A map row's `depends_on`/`blocked_on` as a list: the map writes both a list and one bare
    string, and a bare string added to a list raised and took the whole map's steps down."""
    if not field:
        return []
    return [field] if isinstance(field, str) else list(field)


def atom_holds(atoms: list[dict]) -> dict[str, str]:
    """The old map draw's hard exclusions, carried into the store as each atom's `held` reason.

    These are RULES the director made, not dials: coupled-triad binding rule 1 (a world atom
    stepping to L3 waits for its company twin and a measured belief-vs-truth gap; it fails closed
    in its own helper) and the pass ceilings (19 Aug, extended to build 24 Aug: an atom past its
    stage's ceiling of passes since its level last moved is a decision, not another pass). The
    ceilings fail OPEN, as they did in the draw, and say so on the hold-less result's log line.
    """
    from background import supervisor
    holds: dict[str, str] = {}
    ledger = supervisor._coupled_load_gap_ledger()
    for a in atoms:
        blocked, reason = supervisor._coupled_world_l3_blocked(a, atoms, ledger)
        if blocked:
            holds[a["id"]] = f"coupled triad binding rule 1: {reason}"
    # The old draw skipped a row whose `block_reason` opens "PARKED"; the store did not, so a
    # parked C34 was drawn as work each turn (1 Dec). Read before the ceilings, which fail open.
    for a in atoms:
        if a["id"] not in holds and supervisor._is_parked(a):
            holds[a["id"]] = f"map row parked: {str(a['block_reason']).strip()[:200]}"
    # A `blocked_on` naming another atom travels as `blocked_by` (items_from_maturity_map). One
    # naming anything else is an external act, and the old draw excluded the atom until it was
    # cleared; the store dropped it, so it travels here, through the old draw's own predicate (an
    # abolished permission convention does not block; a reserved real-world consequence does).
    known = {x.get("id") for x in atoms}
    for a in atoms:
        if a["id"] in holds:
            continue
        external = [d for d in _named(a.get("blocked_on")) if d not in known]
        if external and supervisor._is_externally_blocked({**a, "blocked_on": "; ".join(map(str, external))}):
            holds[a["id"]] = f"blocked on an external act: {'; '.join(map(str, external))[:200]}"
    try:
        from tools.discovery_pass_ceiling import core_draw_exclusions, saturated_ids
        over = core_draw_exclusions()
        idle_over = saturated_ids()
    except Exception as exc:  # noqa: BLE001 - the draw's own fail-open; named, never silent
        supervisor.log(f"WORK ITEMS: pass ceiling unreadable, no ceiling holds this read ({exc})")
        return holds
    for a in atoms:
        stage = a.get("loop_stage")
        if a["id"] in holds:
            continue
        if (stage in ("build", "harden") and a["id"] in over) or (stage == "idle" and a["id"] in idle_over):
            holds[a["id"]] = (f"pass ceiling ({stage}): past its passes since the level last moved; "
                              "land the level, retarget it or close it "
                              "(`python3 -m tools.discovery_pass_ceiling`)")
    return holds


def _dependency_waits(atom: dict, dep: dict | None) -> bool:
    """Whether `atom`'s step waits on `dep`'s, by the old draw's own dependency rule, which the
    store dropped at cut-over (21 of 94 live steps waited that the draw would have offered, 2 Dec):
    a dependency at its own target, or already at the level this atom is stepping to
    (`level_current + 1`, DIRECTOR_DIRECTIVE_KEEP_BUILDING 2026-07-21), is met; and a parked
    (`loop_stage: idle`) dependency never blocks its dependent (ADVISOR_ANSWER_CANNOT_DRAW, 12 Jul).
    A dependency missing from the map does not wait: the map contract refuses one."""
    if dep is None or dep is atom or dep.get("loop_stage") == "idle":
        return False
    level, target = dep.get("level_current"), dep.get("level_target")
    if not (isinstance(level, int) and isinstance(target, int)) or level >= target:
        return False
    mine = atom.get("level_current")
    return not (isinstance(mine, int) and level >= mine + 1)


#: Epoch gating, Rule 1 (docs/staging/done/EPOCH_GATING_AND_ATOM_AUTHORSHIP.md): an atom at
#: `loop_stage: idle` is parked for BUILD and open for DISCOVER/FRAME. The old draw offered such an
#: atom only on its DISCOVER/FRAME lane with this instruction; the step carries it in its title and
#: the doorbell renders a step's title, so the rule reaches the worker that takes the step.
IDLE_STEP_GATE = " -- DISCOVER/FRAME only: BUILD is epoch-gated, do NOT write BUILD code"


def items_from_maturity_map(atoms: list[dict],
                            holds: dict[str, str] | None = None) -> tuple[list[dict], list[str]]:
    """One `atom_step` item per live atom whose level is below its target, and the atoms refused.

    The rule is the old draw's own candidacy (a real gap; `level_current: null` is unassessed and
    never drawn) with the dial removed. `kind` is `harness` on the building side and `feature`
    elsewhere, so the atom lands in the share row the 16 Nov review sized for it. `severity` is
    RECORDED because a planned level step reports nothing wrong. A dependency the old draw's rule
    says is unmet (`_dependency_waits`), or a `blocked_on` naming another live gapped atom, becomes
    `blocked_by`, so the step waits until that one is done.
    """
    gapped = {a.get("id") for a in atoms
              if a.get("level_current") is not None and a.get("level_target") is not None
              and a["level_current"] < a["level_target"]}
    by_id = {a.get("id"): a for a in atoms}
    items: list[dict] = []
    refused: list[str] = []
    for a in atoms:
        aid = a.get("id")
        if aid not in gapped:
            continue
        side = FINDING_LANE_TO_SIDE.get(a.get("lane") or "")
        if side is None:
            refused.append(f"{aid}: lane {a.get('lane')!r} has no side")
            continue
        waits = [d for d in _named(a.get("depends_on")) if _dependency_waits(a, by_id.get(d))]
        waits += [d for d in _named(a.get("blocked_on")) if d in gapped and d != aid]
        items.append({
            "id": atom_item_id(aid),
            "title": f"{aid}: level {a['level_current']} -> {a['level_target']} "
                     f"({a.get('loop_stage') or '?'})"
                     + (IDLE_STEP_GATE if a.get("loop_stage") == "idle" else ""),
            "lane": side,
            "kind": "harness" if side == "building" else "feature",
            "affects": None,
            "class": "standard",
            "severity": "RECORDED",
            "source": "atom_step",
            "evidence": [f"docs/design/maturity_map.yaml#{aid}"],
            "knowledge_gap": None,
            "insight": None,
            "decider": "machine",
            "director_rank": None,
            "atom": aid,
            "blocked_by": sorted({atom_item_id(d) for d in waits}),
            "occurrences": 1,
            "state": "open",
            "opened_at": ATOM_STEP_OPENED_AT,
            "chosen_at": None,
            "closed_at": None,
            "chosen_by": None,
            "done_evidence": None,
            "parked": None,
            "obsolete": None,
            "finding_lane": a.get("lane"),
            "held": (holds or {}).get(aid),
        })
    return items, refused


def _live_atoms() -> list[dict]:
    from tools import maturity_map_store
    return maturity_map_store.load_live_atoms()


#: How far back the pick reads the map's history: step 3 counts landings since Monday 00:00, so
#: never more than seven days; one more covers a clock read just after midnight.
LEVEL_MOVE_LOOKBACK = timedelta(days=8)
_LEVEL_LINE_RE = re.compile(r"(?m)^  (level_current|level_target|lane):[ \t]*([^\s#]*)")


def _map_rows(text: str) -> dict[str, dict]:
    """Each live atom's level_current, level_target and lane, read by regex from its block: the
    whole map parsed per commit costs seconds a draw, and these three are plain scalars."""
    from tools.maturity_map_store import _atom_blocks
    lines, blocks = _atom_blocks(text)
    rows: dict[str, dict] = {}
    for aid, start, end in blocks:
        fields = dict(_LEVEL_LINE_RE.findall("".join(lines[start:end])))
        cur, tgt = fields.get("level_current", ""), fields.get("level_target", "")
        rows[aid] = {"cur": int(cur) if cur.isdigit() else None,
                     "tgt": int(tgt) if tgt.isdigit() else None,
                     "lane": fields.get("lane") or None}
    return rows


_SHOW_CACHE: dict[str, dict[str, dict] | None] = {}


def _map_at(rev: str, repo: Path, half: str = "docs/design/maturity_map.yaml"
            ) -> dict[str, dict] | None:
    import subprocess
    key = f"{repo}:{rev}:{half}"
    if key not in _SHOW_CACHE:
        out = subprocess.run(["git", "-C", str(repo), "show", f"{rev}:{half}"],
                             capture_output=True, text=True)
        _SHOW_CACHE[key] = _map_rows(out.stdout) if out.returncode == 0 else None
    return _SHOW_CACHE[key]


def level_move_events(since: datetime, repo: Path = PROJECT_DIR) -> list[dict]:
    """Every step an atom LANDED on the map since `since`, from the map's git history.

    A step lands when a commit raises a live atom's `level_current` while it was below its target,
    or takes an atom that still had a gap off the live map (closed or refiled). Each is dated at
    that commit's committer time, so a window can place it. Read per commit against its first
    parent, merges skipped, so a move counts once whichever way it reached the branch. Neither
    was a landing before 8 Dec: a level move left the step open at the next level, and a derived
    close wrote no time (SEAT_FINDING_THE_FIRST_FULL_CUT_OVER_WEEK_FAILS_..._2026-12-08.md).
    An atom renamed in one commit reads as a leave; no such rename is known.
    """
    import subprocess
    log = subprocess.run(["git", "-C", str(repo), "log", "--no-merges", "--format=%H %cI",
                          f"--since={since.isoformat()}", "HEAD", "--",
                          "docs/design/maturity_map.yaml"], capture_output=True, text=True)
    if log.returncode != 0:
        raise RuntimeError(f"map history unreadable: {log.stderr.strip()[:200]}")
    events: list[dict] = []
    for line in reversed(log.stdout.splitlines()):
        sha, at = line.split(" ", 1)
        before, after = _map_at(f"{sha}^", repo), _map_at(sha, repo)
        if before is None or after is None:
            continue
        for aid, b in before.items():
            if b["cur"] is None or b["tgt"] is None or b["cur"] >= b["tgt"]:
                continue
            a = after.get(aid)
            if a is not None and (a["cur"] is None or a["cur"] <= b["cur"]):
                continue
            if a is None:
                c = (_map_at(sha, repo, "docs/design/maturity_map_closed.yaml") or {}).get(aid) or {}
                moved = (f"closed off the live map at level {c.get('cur')} (was {b['cur']} "
                         f"of {b['tgt']})")
            else:
                moved = f"level_current {b['cur']} -> {a['cur']}"
            events.append({"atom": aid, "sha": sha, "at": _parse_ts(at).isoformat(),
                           "lane": (a or b)["lane"], "what": moved,
                           "to": None if a is None else a["cur"], "from": b["cur"]})
    return events


def items_from_level_moves(events: list[dict]) -> list[dict]:
    """One done `atom_step` item per landed step, in the atom's own share row."""
    items = []
    for e in events:
        side = FINDING_LANE_TO_SIDE.get(e["lane"] or "")
        if side is None:
            continue
        tail = "left" if e["to"] is None else f"l{e['to']}"
        items.append({**_gap_item(f"{atom_item_id(e['atom'])}-{tail}-{e['sha'][:7]}",
                                  f"{e['atom']}: {e['what']} (landed)", side,
                                  f"docs/design/maturity_map.yaml#{e['atom']}", None),
                      "kind": "harness" if side == "building" else "feature",
                      "source": "atom_step", "knowledge_gap": None, "atom": e["atom"],
                      "opened_at": ATOM_STEP_OPENED_AT, "state": "done", "closed_at": e["at"],
                      "done_evidence": f"{e['what']} at {e['sha'][:10]}",
                      "finding_lane": e["lane"]})
    return items


KNOWLEDGE_GAP_LOG = PROJECT_DIR / "docs" / "institutional" / "reading_log_against_the_gaps.md"
#: The log was set up on the director's two steers of 11 Nov; every gap in it dates from then or later.
KNOWLEDGE_GAP_OPENED_AT = "2026-11-11T00:00:00+00:00"
_GAP_HEAD_RE = re.compile(r"(?m)^### (G\d+)\. (.+?) \((depth:[^)]*)\)[ \t]*$")
_GAP_QUEUE_HEAD = "## The queue: gaps with no candidates listed yet"


def _gap_item(item_id: str, title: str, lane: str, evidence: str, held: str | None) -> dict:
    return {"id": item_id, "title": title, "lane": lane, "kind": "knowledge", "affects": None,
            "class": "standard", "severity": "RECORDED", "source": "knowledge_gap",
            "evidence": [evidence], "knowledge_gap": title, "insight": None, "decider": "machine",
            "director_rank": None, "atom": None, "blocked_by": [], "occurrences": 1,
            "state": "open", "opened_at": KNOWLEDGE_GAP_OPENED_AT, "chosen_at": None,
            "closed_at": None, "chosen_by": None, "done_evidence": None, "parked": None,
            "obsolete": None, "held": held}


def items_from_knowledge_gaps(path: Path = KNOWLEDGE_GAP_LOG) -> tuple[list[dict], list[str]]:
    """One `knowledge` item per gap the reading log lists, and what it refused.

    A `### G<n>.` heading is a gap with candidates listed; its lane is the world, because the log's
    first-in-line gaps are household responses and world quantities. A queue bullet is a gap with
    none yet; its lane is the supplier, because the log says they are "GB rules or supplier
    operations". A log with neither section is REFUSED by name rather than read as no gaps.
    """
    if path.suffix != ".md":  # the reader parses markdown headings and bullets, nothing else
        return [], [f"{path.as_posix()}: not a markdown log"]
    try:
        rel = path.relative_to(PROJECT_DIR).as_posix()
    except ValueError:
        rel = path.as_posix()
    text = path.read_text(encoding="utf-8")
    items: list[dict] = []
    for m in _GAP_HEAD_RE.finditer(text):
        gid, title, depth = m.group(1), m.group(2).strip(), m.group(3)
        held = ("held by the log's just-in-time rule: a gap is read when its build comes up"
                if re.search(r"\bheld\b", depth) else None)
        items.append(_gap_item(f"knowledge-{gid.lower()}-{_slug(title)[:60].strip('-')}",
                               f"{gid}. {title} ({depth.strip()})", "world", f"{rel}#{gid}", held))
    _, sep, after = text.partition(_GAP_QUEUE_HEAD)
    section = re.split(r"(?m)^## ", after, maxsplit=1)[0] if sep else ""
    for bullet in re.split(r"(?m)^- ", section)[1:]:
        lines = [bullet.splitlines()[0]] + [ln.strip() for ln in bullet.splitlines()[1:]
                                            if ln.startswith("  ")]
        body = " ".join(lines).strip()
        topic = body.split(":", 1)[0]
        items.append(_gap_item(f"knowledge-queue-{_slug(topic)[:60].strip('-')}",
                               f"{body} -- state its search question and list its candidates",
                               "supplier", f"{rel}#the-queue", None))
    refused = [] if items else [f"{rel}: no `### G<n>.` gap heading and no queue section"]
    return items, refused


def knowledge_gap_items(path: Path = CUTOVER_FILE) -> list[dict] | None:
    """The reading log's gaps as items whenever their flag is not off, else None."""
    if cutover_mode(path, "knowledge_gaps") not in ("shadow", "on"):
        return None
    items, refused = items_from_knowledge_gaps()
    if refused:
        raise ValueError("; ".join(refused))
    return items


def map_atoms(path: Path = CUTOVER_FILE) -> list[dict] | None:
    """The map's live atoms whenever its flag is not off (shadow OR on), else None."""
    return _live_atoms() if cutover_mode(path, "maturity_map") in ("shadow", "on") else None


def cutover_mode(path: Path = CUTOVER_FILE, source: str = "staging_findings") -> str:
    """One source's cut-over flag. An unreadable or unknown value reads `off`, by name."""
    try:
        mode = (yaml.safe_load(path.read_text(encoding="utf-8")) or {}).get(source)
    except (OSError, yaml.YAMLError):
        return "off"
    if isinstance(mode, bool):  # YAML 1.1 reads a bare `on`/`off` as a boolean
        mode = "on" if mode else "off"
    return mode if mode in CUTOVER_MODES else "off"


def all_items(staging_root: Path = STAGING_ROOT, items_dir: Path = ITEMS_DIR,
              atoms: list[dict] | None = None, gaps: list[dict] | None = None,
              level_moves: list[dict] | None = None) -> list[dict]:
    """The store as the pick reads it: written items, plus derived ones not yet written. `atoms`
    is the map's live atoms when its flag is on in shadow, else None and no atom step is read.
    `level_moves` are the steps the map's history shows landed (`level_move_events`); with atoms
    and the live store and none given, the pick's own lookback is read, so every draw counts them.

    A written finding item takes its CONTENT (title, severity, lane, where the document now is)
    from its document on every read, and keeps its STATE in the store. That is the cut-over's one
    division of authority: a finding's author grades it in the header (OPS9), and moving the
    document between rooms no longer says anything about whether the work is done.
    """
    repo_root = staging_root.parent.parent
    stored = [_refresh_from_document(i, staging_root, repo_root) for i in stored_items(items_dir)]
    seen = {i["id"] for i in stored}
    known_docs = {Path(e).name for i in stored if i["source"] == "finding"
                  for e in i.get("evidence") or []}
    derived, _ = items_from_staging(staging_root)
    # A finding re-filed under a name whose item is already closed would otherwise be swallowed
    # by that closed item, so it takes its own dated id.
    fresh = []
    for i in derived:
        doc = Path(i["evidence"][0]).name
        if doc in known_docs:
            continue
        if i["id"] in seen:
            dated = _DATE_IN_NAME_RE.search(doc)
            i = {**i, "id": f"{i['id']}-{dated.group(1) if dated else 'refiled'}"}
            if i["id"] in seen:
                continue
        fresh.append(i)
        seen.add(i["id"])
    if atoms is not None:
        if level_moves is None and items_dir == ITEMS_DIR:
            level_moves = level_move_events(datetime.now(timezone.utc) - LEVEL_MOVE_LOOKBACK)
        landed = items_from_level_moves(level_moves or [])
        steps = {i["id"]: i for i in items_from_maturity_map(atoms, atom_holds(atoms))[0]}
        # A written step the map closed takes the date of the atom's last landed step, and that
        # step is then not counted a second time beside it.
        last = {i["atom"]: i for i in landed}
        refreshed = [_refresh_derived(i, steps, "atom_step", "the map shows no level gap")
                     for i in stored]
        used = set()
        for n, (was, now_) in enumerate(zip(stored, refreshed)):
            hit = last.get(now_.get("atom"))
            if (was.get("state") != "done" and now_["state"] == "done" and hit
                    and now_.get("source") == "atom_step"):
                refreshed[n] = {**now_, "closed_at": hit["closed_at"],
                                "done_evidence": f"{now_['done_evidence']}; {hit['done_evidence']}"}
                used.add(hit["id"])
        stored = refreshed
        fresh += [i for i in steps.values() if i["id"] not in seen]
        seen |= set(steps)
        fresh += [i for i in landed if i["id"] not in used and i["id"] not in seen]
        seen |= {i["id"] for i in landed}
    if gaps is not None:
        live = {i["id"]: i for i in gaps}
        stored = [_refresh_derived(i, live, "knowledge_gap", "the gap has left the reading log")
                  for i in stored]
        fresh += [i for i in live.values() if i["id"] not in seen]
    return stored + fresh


def _refresh_derived(item: dict, live_items: dict[str, dict], source: str, gone: str) -> dict:
    """A written item of a derived source (map atom steps, knowledge gaps) takes its title and
    hold from that source on every read and keeps its state, as a finding does from its document.
    One the source no longer lists reads as done, because leaving the list is the done evidence
    and nobody else will write it."""
    if item.get("source") != source:
        return item
    live = live_items.get(item["id"])
    if live is not None:
        return {**item, "title": live["title"], "held": live["held"],
                "blocked_by": live["blocked_by"]}
    if item["state"] in ("open", "chosen", "parked"):
        return {**item, "state": "done", "held": None,
                "done_evidence": f"{item['evidence'][0]}: {gone}"}
    return item


def _locate_document(evidence: str, staging_root: Path, repo_root: Path) -> Path | None:
    """Where a finding's document is now: its recorded path, else the same name anywhere under
    the staging tree (a room move). None when it is nowhere."""
    path = repo_root / evidence
    if path.is_file():
        return path
    if not staging_root.is_dir():
        return None
    return next(iter(sorted(staging_root.rglob(Path(evidence).name))), None)


def _refresh_from_document(item: dict, staging_root: Path, repo_root: Path) -> dict:
    if item.get("source") != "finding" or not item.get("evidence"):
        return item
    path = _locate_document(str(item["evidence"][0]), staging_root, repo_root)
    if path is None:
        return item
    from background.finding_severity import parse_severity_file
    parsed = parse_severity_file(path, repo_root)
    out = dict(item)
    out["evidence"] = [path.relative_to(repo_root).as_posix()] + list(item["evidence"][1:])
    if parsed.is_classified:
        out["severity"] = parsed.severity
        side = FINDING_LANE_TO_SIDE.get(parsed.lane or "")
        if side:
            out["lane"], out["finding_lane"] = side, parsed.lane
    return out


# ---------------------------------------------------------------------------------------------
# The lifecycle verbs (D5), for a source that is `on`
# ---------------------------------------------------------------------------------------------

def _find_item(item_id: str, staging_root: Path, items_dir: Path,
               atoms: list[dict] | None = None) -> dict:
    # The pick reads the map's atom steps when that flag is in shadow; a transition that did not
    # could never park or close the step the pick had just drawn (30 Nov: an atom step drawn,
    # gated on other atoms' consumers, and `--park` refused it as "no item").
    gaps = None
    if atoms is None and items_dir == ITEMS_DIR:
        atoms, gaps = map_atoms(), knowledge_gap_items()
    for i in all_items(staging_root, items_dir, atoms, gaps):
        if i["id"] == item_id:
            return i
    raise KeyError(f"no item {item_id!r} in {items_dir} or derived from {staging_root}")


def transition(item_id: str, state: str, *, evidence: str | None = None,
               reason: str | None = None, revisit: str | None = None,
               items_dir: Path = ITEMS_DIR, staging_root: Path = STAGING_ROOT,
               now: datetime | None = None, atoms: list[dict] | None = None) -> Path:
    """Move one item to `done`, `obsolete`, `parked` or back to `open`, and write it.

    This is how a finding is disposed of once its source is `on`: moving the document to
    `done/` does not close it. A finding not yet written (filed after the migration) is written
    here, the first time its state changes.
    """
    now = now or datetime.now(timezone.utc)
    item = dict(_find_item(item_id, staging_root, items_dir, atoms))
    item["state"] = state
    if state == "done":
        item["done_evidence"], item["closed_at"] = evidence, now.isoformat(timespec="seconds")
    elif state == "obsolete":
        item["obsolete"], item["closed_at"] = reason, now.isoformat(timespec="seconds")
    elif state == "parked":
        item["parked"] = {"reason": reason, "revisit": revisit}
    elif state == "open":
        item.update(closed_at=None, chosen_by=None, chosen_at=None)
    return write_item(item, items_dir)


def blocking_findings_by_lane(items: list[dict]) -> dict[str, list[dict]]:
    """RUNG 1c's input once findings are `on`: open or chosen BLOCKING findings by header lane.
    A closed item is not blocking whatever its document still says, and a document moved to a
    room is still blocking until its item is closed."""
    out: dict[str, list[dict]] = {}
    for i in items:
        if (i.get("source") == "finding" and i["severity"] == "BLOCKING"
                and i["state"] in ("open", "chosen") and i.get("finding_lane")):
            out.setdefault(i["finding_lane"], []).append(i)
    return out


def finding_documents_in_store(items: list[dict]) -> set[str]:
    """The root documents that are items now, by file name, so the root listing can drop them."""
    return {Path(e).name for i in items if i.get("source") == "finding"
            for e in i.get("evidence") or []}


def _level_hold_suffix(step: dict) -> str:
    """The `[LEVEL HELD BEFORE]` warning the deleted draw put on a drawn atom (3 Sep: a fork handed
    EP13 under its mint-time brief rebuilt an adapter ten passes deep). The note lives in the
    simplifications store, so a picked step's title alone never shows it. Fails open to "": a
    pick without its warning beats no pick."""
    aid = step.get("atom")
    if not aid:
        return ""
    try:
        from tools import simplifications_store
        hold = str(simplifications_store.notes_for_atom(str(aid)).get("level_hold_note") or "")
    except Exception:  # noqa: BLE001
        return ""
    if not hold:
        return ""
    return (f" [LEVEL HELD BEFORE -- {len(hold):,} B of recorded reason why this step did not "
            f"follow last time. READ IT BEFORE BUILDING: simplifications_store.notes_for_atom"
            f"({str(aid)!r})['level_hold_note']. The atom's brief is the MINT-TIME one and may "
            f"name as missing work that is already built.]")


def doorbell_clause(items: list[dict], shares: dict[str, float],
                    now: datetime | None = None) -> str:
    """The draw's line once findings are `on`: how many are open, by severity, and the one
    `next_item()` picks, with the verb that closes it. Once the map is `on` too, its atom steps
    are in the pick and the count, so every share row can be drawn (D9 step 3)."""
    findings = [i for i in items if i.get("source") == "finding"]
    live = [i for i in findings if i["state"] in ("open", "chosen")]
    by_sev = {s: sum(i["severity"] == s for i in live) for s in SEVERITIES}
    map_on = cutover_mode(source="maturity_map") == "on"
    steps = [i for i in items if map_on and i.get("source") == "atom_step"]
    live_steps = [i for i in steps if i["state"] in ("open", "chosen")]
    gaps_on = cutover_mode(source="knowledge_gaps") == "on"
    gaps = [i for i in items if gaps_on and i.get("source") == "knowledge_gap"]
    pick = next_item(findings + steps + gaps, shares, now=now)
    head = (f"open findings (docs/work/items/, the one work system) -- {len(live)} open "
            f"({by_sev['BLOCKING']} BLOCKING, {by_sev['LATENT']} LATENT, "
            f"{by_sev['RECORDED']} RECORDED)")
    if map_on:
        held = sum(bool(i.get("held")) for i in live_steps)
        head += (f"; map atom steps -- {len(live_steps)} open, {held} held by the old draw's "
                 "rules (coupled triad, a park, an external block, pass ceiling)")
    if gaps_on:
        live_gaps = [i for i in gaps if i["state"] in ("open", "chosen")]
        head += (f"; knowledge gaps -- {len(live_gaps)} open, "
                 f"{sum(bool(i.get('held')) for i in live_gaps)} held until their build")
    if pick.item is None:
        return f"{head}; next_item(): {pick.reason}"
    step = (f" [{pick.item['title']}]{_level_hold_suffix(pick.item)}"
            if pick.item.get("source") == "atom_step" else "")
    return (f"{head}; next_item() picks {pick.item['id']} -- {pick.item['evidence'][0]}{step} "
            f"({pick.reason}). Moving the document does not close it: "
            f"`python3 -m background.work_items --done {pick.item['id']} <commit>`, or "
            f"--obsolete <id> <reason>, or --park <id> <YYYY-MM-DD> <reason>")


# ---------------------------------------------------------------------------------------------
# The one rule that picks (D6)
# ---------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Pick:
    item: dict | None
    reason: str
    #: Items done this week across every row, when step 3 ran. 0 means the share deficit was
    #: inert: every row read its bare share. None when the pick ended before step 3.
    landed_total: int | None = None


def load_shares(path: Path = PRIORITY_ORDER) -> dict[str, float]:
    """The weekly review's share table (`weekly_split:` in priority_order.yaml), as fractions.

    Refuses a table with no stated `floor`, and any row at zero or below the floor. The director's
    21 Nov ruling retired the maturity-map dials on the advisor's condition that the principle they
    carried survives: a weight orders work but never zeroes it, so every lane holds a minimum share
    and the share table refuses a zero
    (docs/staging/advisor/done/DIRECTOR_RULING_RETIRE_THE_MATURITY_MAP_DIALS_WITH_A_FLOOR_PER_LANE_2026-11-21.md).
    """
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    weekly = data.get("weekly_split") or {}
    split = weekly.get("shares") or {}
    if weekly.get("floor") is None:
        raise ValueError(f"{path}: weekly_split states no floor; every lane holds a minimum share "
                         "(21 Nov ruling), so a table without one cannot be read")
    floor = float(weekly["floor"])
    if floor <= 0:
        raise ValueError(f"{path}: weekly_split floor {floor} is not above zero")
    low = sorted(f"{row}={pct}" for row, pct in split.items() if float(pct) < floor)
    if low:
        raise ValueError(f"{path}: share row(s) below the {floor}% floor: {', '.join(low)}; "
                         "a share orders work but never zeroes it (21 Nov ruling)")
    return {row: float(pct) / 100.0 for row, pct in split.items()}


def share_row(item: dict) -> str:
    """The share-table row an item lands in. The rows are the 16 Nov review's §4."""
    kind = item["kind"]
    if kind in ("correctness", "knowledge"):
        return kind
    if kind == "harness" or item["lane"] == "building":
        return "harness"
    return f"{item['lane']}_feature"


def _parse_ts(value: Any) -> datetime | None:
    if not value:
        return None
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    try:
        ts = datetime.fromisoformat(str(value))
    except ValueError:
        return None
    return ts if ts.tzinfo else ts.replace(tzinfo=timezone.utc)


def _revisit_passed(item: dict, today: date) -> bool:
    revisit = (item.get("parked") or {}).get("revisit")
    try:
        return revisit is not None and date.fromisoformat(str(revisit)) <= today
    except ValueError:
        return False


def _eligible(item: dict, done_ids: set[str], today: date) -> bool:
    state = item["state"]
    if state == "parked":
        if not _revisit_passed(item, today):
            return False
    elif state != "open":
        return False
    if item.get("held"):
        return False
    return item.get("decider") == "machine" and all(b in done_ids for b in item.get("blocked_by") or [])


def _median_cycle_days(items: list[dict], row: str) -> float | None:
    days = []
    for i in items:
        if i["state"] == "done" and share_row(i) == row:
            a, c = _parse_ts(i.get("chosen_at") or i.get("opened_at")), _parse_ts(i.get("closed_at"))
            if a and c:
                days.append((c - a).total_seconds() / 86400)
    return statistics.median(days) if days else None


def _within_row_key(item: dict, cycle_days: float | None, today: date) -> tuple:
    rank = item.get("director_rank")
    due_soon = 1
    if item["class"] == "dated" and item.get("due"):
        try:
            due = date.fromisoformat(str(item["due"]))
        except ValueError:
            due = None
        # With no cycle time measured for the row yet, every dated item counts as due soon:
        # erring toward the date is the side a missed deadline cannot be argued back from.
        if due is not None and (cycle_days is None or due <= today + timedelta(days=cycle_days)):
            due_soon = 0
    opened = _parse_ts(item.get("opened_at")) or datetime.max.replace(tzinfo=timezone.utc)
    return (rank is None, rank if rank is not None else 0, due_soon,
            SEVERITIES.index(item["severity"]), opened, item["id"])


def next_item(items: list[dict], shares: dict[str, float], *, now: datetime | None = None,
              wip_limit: int | None = None) -> Pick:
    """D6, in order. Deterministic: the same store and clock always give the same pick."""
    now = now or datetime.now(timezone.utc)
    today = now.date()
    done_ids = {i["id"] for i in items if i["state"] == "done"}
    chosen = [i for i in items if i["state"] == "chosen"]
    if wip_limit is not None and len(chosen) >= wip_limit:
        return Pick(None, f"WIP limit: {len(chosen)} chosen of {wip_limit} admitted")
    eligible = [i for i in items if _eligible(i, done_ids, today)]
    if not eligible:
        return Pick(None, "rest: no item is eligible")

    # Step 2: stop-the-line first, across lanes, WIP 1.
    expedite = [i for i in eligible if i["class"] == "stop_the_line"]
    expedite_running = any(i["class"] == "stop_the_line" for i in chosen)
    if expedite and not expedite_running:
        top = min(expedite, key=lambda i: _within_row_key(i, None, today))
        return Pick(top, f"stop the line: {top['id']}")

    # Step 4 first as a filter: a lane holding an open BLOCKING item takes no feature work.
    blocked_lanes = {i["lane"] for i in items
                     if i["severity"] == "BLOCKING" and i["state"] in ("open", "chosen")}
    candidates = [i for i in eligible if i["class"] != "stop_the_line"
                  and not (i["kind"] in ("feature", "trial") and i["lane"] in blocked_lanes)]
    if not candidates:
        return Pick(None, "rest: every eligible item is a feature in a lane with an open BLOCKING item")

    # Step 3: the row furthest below its share, on items landed this week. Items carry no points
    # field (D2 has none), so the measure is landed COUNT until they do.
    week_start = (now - timedelta(days=now.weekday())).replace(hour=0, minute=0, second=0,
                                                               microsecond=0)
    landed: dict[str, int] = {}
    for i in items:
        closed = _parse_ts(i.get("closed_at"))
        if i["state"] == "done" and closed and closed >= week_start:
            landed[share_row(i)] = landed.get(share_row(i), 0) + 1
    total = sum(landed.values())
    rows = {share_row(i) for i in candidates}
    unshared = sorted(r for r in rows if r not in shares)
    if unshared:
        return Pick(None, f"refused: share table has no row for {', '.join(unshared)}")

    def deficit(row: str) -> tuple:
        got = landed.get(row, 0) / total if total else 0.0
        return (-(shares[row] - got), -shares[row], row)

    row = min(rows, key=deficit)
    cycle = _median_cycle_days(items, row)
    top = min((i for i in candidates if share_row(i) == row),
              key=lambda i: _within_row_key(i, cycle, today))
    got = landed.get(row, 0)
    return Pick(top, f"row {row} furthest below its share ({shares[row]:.0%}, {got} of {total} "
                     f"landed this week); then rank, date, {top['severity']}, age: {top['id']}",
                total)


# ---------------------------------------------------------------------------------------------
# Side by side with the old ladder (D9 step 2)
# ---------------------------------------------------------------------------------------------

def shadow_log_path() -> Path:
    from background import seat_continuation
    return seat_continuation.shared_tree_dir() / "docs" / "observability" / SHADOW_LOG_NAME


def shadow_record(ladder: str | None, *, log_path: Path | None = None,
                  cutover_path: Path = CUTOVER_FILE, staging_root: Path = STAGING_ROOT,
                  priority_path: Path = PRIORITY_ORDER, items_dir: Path = ITEMS_DIR,
                  now: datetime | None = None, atoms: list[dict] | None = None) -> dict | None:
    """Log what `next_item()` would pick beside what the ladder drew. Changes nothing.

    Returns the record, or None when the flag is off. `ladder_names_pick` says whether the
    ladder's string names the picked finding's document, which is the one difference the day
    exists to count: a pick the old draw would never have made.
    """
    if (cutover_mode(cutover_path) == "off"
            and cutover_mode(cutover_path, "maturity_map") == "off"):
        return None
    path = log_path
    if path is None:
        # A test process that reaches the live log is refused here, before the staging read, so
        # a fixture's draw can never become a row of the day being compared.
        from background.live_ledger_guard import guard_live_ledger_write
        path = guard_live_ledger_write(shadow_log_path(), writer="work_items.shadow_record")
    now = now or datetime.now(timezone.utc)
    if atoms is None:
        atoms = map_atoms(cutover_path)
    items = all_items(staging_root, items_dir, atoms, knowledge_gap_items(cutover_path))
    pick = next_item(items, load_shares(priority_path), now=now)
    picked = pick.item or {}
    evidence = picked.get("evidence") or []
    finding_names = {Path(e).name for i in items if i["source"] == "finding"
                     for e in i.get("evidence") or []}
    atom_ids = {i["atom"] for i in items if i["source"] == "atom_step"}
    # The dial draw's line opens with the atom id, so an atom pick is named by its id.
    names_pick = (bool(ladder and picked.get("atom") and picked["atom"] in ladder)
                  if picked.get("source") == "atom_step"
                  else bool(ladder and any(Path(e).name in ladder for e in evidence)))
    record = {
        "at": now.isoformat(timespec="seconds"),
        "pick": (pick.item or {}).get("id"),
        "pick_lane": (pick.item or {}).get("lane"),
        "pick_severity": (pick.item or {}).get("severity"),
        # The share row as the pick read it, so a later window never has to re-derive it from a
        # store the item may have left.
        "pick_row": share_row(pick.item) if pick.item else None,
        "reason": pick.reason,
        "deficit_inert": (pick.landed_total == 0) if pick.landed_total is not None else None,
        "ladder_head": (ladder or "")[:300],
        "pick_source": picked.get("source"),
        "ladder_names_pick": names_pick,
        # How often the old ladder draws a staging finding at all; without it a low
        # ladder_names_pick cannot be told from a ladder that simply draws atoms.
        "ladder_names_any_finding": bool(ladder and any(n in ladder for n in finding_names)),
        # The same denominator for the dial draw: how often the ladder handed out a map atom at all.
        # None, not False, when the map flag is off, so a day without atoms cannot read as zero.
        "ladder_names_any_atom": (bool(ladder and any(a in ladder for a in atom_ids))
                                  if atoms is not None else None),
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record) + "\n")
    return record


def compare(log_path: Path | None = None) -> str:
    path = log_path or shadow_log_path()
    if not path.exists():
        return f"no shadow log at {path}: the flag has not been on through a draw"
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]
    if not rows:
        return "shadow log is empty"
    named = sum(r["ladder_names_pick"] for r in rows)
    any_finding = sum(r.get("ladder_names_any_finding", False) for r in rows)
    atom_rows = [r for r in rows if r.get("ladder_names_any_atom") is not None]
    picks: dict[str, int] = {}
    for r in rows:
        picks[r["pick"] or "(none)"] = picks.get(r["pick"] or "(none)", 0) + 1
    lines = [f"{len(rows)} draws from {rows[0]['at']} to {rows[-1]['at']}",
             f"the ladder named the new pick's document in {named} of {len(rows)}",
             f"the ladder named any staging finding in {any_finding} of {len(rows)}"]
    # D6 step 3 ranks rows on items DONE this week; with none done every deficit is its bare share
    # and the largest row with a candidate always wins, so those draws cannot show the share
    # table working and must say so rather than read as a share result.
    graded = [r for r in rows if r.get("deficit_inert") is not None]
    inert = sum(bool(r["deficit_inert"]) for r in graded)
    if inert:
        lines.append(f"the share deficit was INERT in {inert} of {len(graded)}: no item was done "
                     "that week, so each row read its bare share and the step-3 row is not a "
                     "share result")
    if len(graded) < len(rows):
        lines.append(f"{len(rows) - len(graded)} row(s) predate the deficit_inert field and are "
                     "not graded for it")
    if atom_rows:
        lines.append(f"with the map in shadow: the ladder drew a map atom in "
                     f"{sum(r['ladder_names_any_atom'] for r in atom_rows)} of {len(atom_rows)}, "
                     f"the new pick was an atom step in "
                     f"{sum(r.get('pick_source') == 'atom_step' for r in atom_rows)}")
    lines.append("new picks:")
    lines += [f"  {n:>4}  {pid}" for pid, n in sorted(picks.items(), key=lambda kv: -kv[1])]
    return "\n".join(lines)


# ---------------------------------------------------------------------------------------------
# The cut-over's done test, as the director changed it on 2 Dec: distinct picks and landings per
# share row over a rolling week, each with a Wilson 95% interval
# (docs/staging/advisor/done/DIRECTOR_RULING_THE_CUT_OVER_DONE_TEST_IS_DISTINCT_PICKS_AND_LANDINGS_PER_ROW_OVER_A_ROLLING_WEEK_2026-12-02.md)
# ---------------------------------------------------------------------------------------------

#: A pass needs a full rolling week; a shorter window can only read "cannot tell yet".
WINDOW_DAYS = 7
#: 95% two-sided normal quantile, for the Wilson interval.
_Z95 = 1.959963984540054


def wilson(k: int, n: int, z: float = _Z95) -> tuple[float, float] | None:
    """Wilson score interval for k of n. None when n is 0: no landings bound nothing."""
    if n <= 0:
        return None
    p = k / n
    den = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / den
    half = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / den
    return max(0.0, mid - half), min(1.0, mid + half)


def _row_of_pick(record: dict, by_id: dict[str, dict]) -> str:
    """The share row of a logged pick. The record's own `pick_row` when it has one; else the
    item as the store reads it now; else an atom step's row from its lane (atom steps are derived,
    so a closed one leaves the store); else `(unresolved)`, shown rather than guessed."""
    if record.get("pick_row"):
        return record["pick_row"]
    item = by_id.get(record.get("pick") or "")
    if item is not None:
        return share_row(item)
    if str(record.get("pick") or "").startswith("atom-") and record.get("pick_lane"):
        lane = record["pick_lane"]
        return "harness" if lane == "building" else f"{lane}_feature"
    return "(unresolved)"


def window_reading(start: datetime, end: datetime, records: list[dict], items: list[dict],
                   shares: dict[str, float], floor: float) -> dict:
    """Distinct items picked and items landed (closed done) per share row in [start, end).

    The verdict is graded on LANDINGS, as the ruling says. `fail` when the window is full and any
    row's interval excludes its target. `pass` only when the window is full, every target lies
    inside its row's interval, and every row's LOWER bound is above the floor: a row whose
    observed share merely sits above 5% on a handful of landings has not shown it is above the
    floor. Anything else is `cannot tell yet`, never a pass.
    """
    by_id = {i["id"]: i for i in items}
    in_window = [r for r in records
                 if (t := _parse_ts(r.get("at"))) is not None and start <= t < end]
    picked: dict[str, set[str]] = {}
    for r in in_window:
        if r.get("pick"):
            picked.setdefault(_row_of_pick(r, by_id), set()).add(r["pick"])
    landed: dict[str, list[str]] = {}
    for i in items:
        closed = _parse_ts(i.get("closed_at"))
        if i["state"] == "done" and closed and start <= closed < end:
            landed.setdefault(share_row(i), []).append(i["id"])
    # An atom step or gap that closed by LEAVING its source reads done with no closed_at, so no
    # window can place it; counted apart and shown, never silently dropped or guessed into one.
    undated: dict[str, int] = {}
    for i in items:
        if i["state"] == "done" and not i.get("closed_at"):
            undated[share_row(i)] = undated.get(share_row(i), 0) + 1
    n_pick = sum(len(v) for v in picked.values())
    n_land = sum(len(v) for v in landed.values())
    full = (end - start) >= timedelta(days=WINDOW_DAYS)
    rows = []
    for row in sorted(set(shares) | set(picked) | set(landed),
                      key=lambda r: (-shares.get(r, 0), r)):
        k_p, k_l = len(picked.get(row, ())), len(landed.get(row, ()))
        ci_l = wilson(k_l, n_land)
        target = shares.get(row)
        rows.append({"row": row, "share": target, "picked": k_p, "picked_ci": wilson(k_p, n_pick),
                     "landed": k_l, "landed_ci": ci_l,
                     "excludes_target": bool(ci_l and target is not None
                                             and not ci_l[0] <= target <= ci_l[1]),
                     "lower_above_floor": bool(ci_l and ci_l[0] > floor)})
    shared_rows = [r for r in rows if r["share"] is not None]
    if full and any(r["excludes_target"] for r in shared_rows):
        verdict = "fail"
    elif (full and n_land and all(not r["excludes_target"] and r["lower_above_floor"]
                                  for r in shared_rows)):
        verdict = "pass"
    else:
        verdict = "cannot tell yet"
    return {"start": start, "end": end, "full": full, "draws": len(in_window),
            "n_picked": n_pick, "n_landed": n_land, "rows": rows, "verdict": verdict,
            "zero_pick_rows": [r["row"] for r in shared_rows if r["picked"] == 0],
            "undated_done": undated}


def _fmt_ci(ci: tuple[float, float] | None) -> str:
    return "  --  " if ci is None else f"{ci[0]:.0%}-{ci[1]:.0%}"


def format_window(w: dict, floor: float) -> str:
    lines = [f"window {w['start'].isoformat(timespec='minutes')} to "
             f"{w['end'].isoformat(timespec='minutes')}"
             f" ({'full week' if w['full'] else 'SHORTER than a week'}); floor {floor:.0%}",
             "",
             "| row | share | distinct picked | picked 95% | landed | landed 95% | target in? |",
             "|---|---:|---:|---:|---:|---:|---|"]
    for r in w["rows"]:
        share = "none" if r["share"] is None else f"{r['share']:.0%}"
        inside = ("--" if r["landed_ci"] is None or r["share"] is None
                  else ("NO" if r["excludes_target"] else "yes"))
        lines.append(f"| {r['row']} | {share} | {r['picked']} | {_fmt_ci(r['picked_ci'])} | "
                     f"{r['landed']} | {_fmt_ci(r['landed_ci'])} | {inside} |")
    lines += ["", f"n: {w['n_picked']} distinct items picked, {w['n_landed']} landed; "
                  f"verdict: **{w['verdict']}**"]
    if w["zero_pick_rows"]:
        lines.append(f"rows with ZERO distinct picks: {', '.join(w['zero_pick_rows'])}")
    if w.get("undated_done"):
        lines.append("done with NO close time, so in no window (left their source): "
                     + ", ".join(f"{k} {v}" for k, v in sorted(w["undated_done"].items())))
    lines.append(f"[raw draws in the window: {w['draws']}; never the measure]")
    return "\n".join(lines)


def _load_floor(path: Path = PRIORITY_ORDER) -> float:
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return float((data.get("weekly_split") or {})["floor"]) / 100.0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--pick", action="store_true", help="print what next_item() picks now")
    parser.add_argument("--migrate", action="store_true",
                        help="print the staging findings as items, and the documents refused")
    parser.add_argument("--write", action="store_true",
                        help="with --migrate: write the items (the cut-over step; not in shadow)")
    parser.add_argument("--compare", action="store_true", help="read the side-by-side log back")
    parser.add_argument("--done", nargs=2, metavar=("ID", "EVIDENCE"),
                        help="close an item as done, with the commit or path that did it")
    parser.add_argument("--obsolete", nargs=2, metavar=("ID", "REASON"),
                        help="close an item as obsolete, with the reason")
    parser.add_argument("--park", nargs=3, metavar=("ID", "REVISIT", "REASON"),
                        help="park an item until a date (YYYY-MM-DD), with the reason")
    parser.add_argument("--reopen", metavar="ID", help="put an item back to open")
    parser.add_argument("--window", metavar="END",
                        help="the done test: distinct picks and landings per share row over the "
                             "rolling week ending END (ISO time, or 'now'), Wilson 95%% per row")
    parser.add_argument("--from", dest="window_from", metavar="START",
                        help="with --window: start here instead of seven days before END")
    args = parser.parse_args(argv)
    if args.compare:
        print(compare())
        return 0
    if args.window:
        end = (datetime.now(timezone.utc) if args.window == "now" else _parse_ts(args.window))
        start = _parse_ts(args.window_from) if args.window_from else None
        if end is None or (args.window_from and start is None):
            print("refused: --window/--from take an ISO time", file=sys.stderr)
            return 2
        start = start or end - timedelta(days=WINDOW_DAYS)
        path = shadow_log_path()
        records = ([json.loads(ln) for ln in path.read_text(encoding="utf-8").splitlines() if ln]
                   if path.exists() else [])
        floor = _load_floor()
        atoms = map_atoms()
        items = all_items(atoms=atoms, gaps=knowledge_gap_items(),
                          level_moves=level_move_events(start) if atoms is not None else None)
        print(format_window(window_reading(start, end, records, items, load_shares(), floor),
                            floor))
        return 0
    verb = ((args.done and ("done", args.done[0], {"evidence": args.done[1]}))
            or (args.obsolete and ("obsolete", args.obsolete[0], {"reason": args.obsolete[1]}))
            or (args.park and ("parked", args.park[0],
                               {"revisit": args.park[1], "reason": args.park[2]}))
            or (args.reopen and ("open", args.reopen, {})))
    if verb:
        state, item_id, kw = verb
        try:
            path = transition(item_id, state, **kw)
        except (KeyError, ValueError) as exc:
            print(f"refused: {exc}", file=sys.stderr)
            return 2
        print(f"{item_id} -> {state} ({path.relative_to(PROJECT_DIR)})")
        return 0
    if args.migrate:
        items, refused = items_from_staging()
        if args.write:
            if cutover_mode() != "on":
                print(f"refused: the flag reads {cutover_mode()}; items are written only at "
                      "cut-over, when staging_findings is on", file=sys.stderr)
                return 2
            known = finding_documents_in_store(stored_items())
            items = [i for i in items if Path(i["evidence"][0]).name not in known]
            for item in items:
                write_item(item)
        by_lane: dict[str, int] = {}
        for i in items:
            by_lane[i["lane"]] = by_lane.get(i["lane"], 0) + 1
        print(f"{len(items)} items {by_lane}; {len(refused)} refused")
        for r in refused:
            print(f"  refused {r}")
        return 0
    pick = next_item(all_items(atoms=map_atoms(), gaps=knowledge_gap_items()), load_shares())
    print(pick.reason)
    return 0


if __name__ == "__main__":
    from background._seat import refuse_if_foreign

    refuse_if_foreign("work_items")
    sys.exit(main())

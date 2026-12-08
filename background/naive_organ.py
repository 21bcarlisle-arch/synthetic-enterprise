"""NAIVE_ORGAN — the deliberately-amnesiac question/falsify organ
(2026-07-13, THE_NAIVE_ORGAN.md + the 2026-07-13 DIRECTOR AMENDMENT,
commit 0685dd26). Full buildable design: docs/design/NAIVE_ORGAN_DESIGN.md.

The STRUCTURAL INVERSE of background/director_twin.py. The twin isolates a
fresh Claude process so it can ONLY see the director's CANON (max fidelity to a
principal). The organ isolates a fresh Claude process so it can ONLY see the
*raw observable state* and the *bare claim* — deliberately denied the codebase,
CLAUDE.md, the map's prose rationales, the history, and every accumulated
"that's just how it is here." Same process mechanism (`claude -p
--model claude-opus-5 --tools=`, scratch cwd, no permission bypass); the
prompt payload is opposite. The amnesia is enforced at the process boundary,
not asked for in prose.

DIRECTOR AMENDMENT folded in (see design §8):
  ONE organ (no separate devil's advocate).
  TWO modes:  interrogate (question a claim) / falsify (break a plan/claim).
  THREE targets: (1) the SYSTEM's own claims/state (the 7 triggers);
                 (2) an ADVISOR-staged doc, FALSIFY'd BEFORE the agent acts;
                 (3) the DIRECTOR's falsifiable factual/strategic CLAIMS.
  THE LINE (non-negotiable): questions CLAIMS and PLANS from anyone, but NEVER
  PURPOSE — values / the fitness function are the director's and not falsifiable
  (same wall as canon Law B / R13). Enforced by is_purpose_claim() BEFORE any
  Opus call: a purpose claim is declined, not asked.

ANTI-CAPTURE (Law-B-shaped, same as the twin): the rubrics and thresholds are
fixed SOURCE CONSTANTS; the invocation payload NEVER includes prior
questions/answers or any hit/miss feedback; the organ never learns the house
norms (a naive agent that accumulates context stops being naive). Its hit-rate
is a diagnostic for US, never a training signal for IT.

Output = QUESTIONS / falsification-attempts, never fixes. The answer-writer
REJECTS an empty-evidence answer (mechanism, not exhortation): "no, that was
true because X" (X fetchable) closes a question; "that's just how it is" does
not.
"""
from __future__ import annotations

import json
import re
import subprocess
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

from tools import maturity_map_store as map_store

PROJECT_DIR = Path(__file__).resolve().parent.parent

# ── observable-state sources (the organ's ENTIRE world; see design §1) ──
MATURITY_MAP_PATH = PROJECT_DIR / "docs" / "design" / "maturity_map.yaml"
RUN_HISTORY_PATH = PROJECT_DIR / "docs" / "observability" / "run_history.json"
RUN_INSIGHTS_PATH = PROJECT_DIR / "docs" / "observability" / "run_insights.json"
AGENT_STATUS_PATH = PROJECT_DIR / "docs" / "observability" / "agent_status.json"
LATEST_PATH = PROJECT_DIR / "docs" / "status" / "LATEST.md"
IDLE_COUNTER_PATH = PROJECT_DIR / "docs" / "observability" / ".supervisor_idle_turn_count.json"

# ── output ──
ORGAN_LOG_PATH = PROJECT_DIR / "docs" / "observability" / "naive_organ_log.jsonl"

CLAUDE_BIN = Path("/home/rich/.nvm/versions/node/v24.16.0/bin/claude")
# OPUS-tier, non-negotiable (MODEL_SELECTION_POLICY: a good naive question is
# JUDGMENT, the same class as the twin — a cheap model asks a bland question and
# the organ is worthless). The DETECTORS are free Python; only the
# question-formulation spends Opus.
from background.model_tier import OPUS as _OPUS_TIER  # noqa: E402 -- the one named model

ORGAN_MODEL = _OPUS_TIER

InvokeFn = Callable[[str], str]

# ── modes + targets (director amendment) ──
MODE_INTERROGATE = "interrogate"
MODE_FALSIFY = "falsify"
TARGET_SYSTEM = "system"
TARGET_ADVISOR = "advisor"
TARGET_DIRECTOR = "director"

# ── thresholds: FIXED SOURCE CONSTANTS, never tuned by outcomes (anti-capture) ──
FLAT_METRIC_EPSILON_GBP = 1.0     # T1/T5: max-min < ε over the window == "flat"
FLAT_METRIC_WINDOW_K = 3          # T1: number of trailing runs
IDLE_TURN_THRESHOLD = 5           # T1: idle turns while atoms remain below target
SUSTAINED_BUCKET_FRACTION = 0.60  # T5: one work-category dominates
SUSTAINED_WINDOW_M = 20           # T5: trailing commits classified
FIXCLASS_MIN_COUNT = 3            # T7: same fix-class applied >= N times
FIXCLASS_WINDOW_W = 40            # T7: trailing commits fingerprinted
STALE_ANSWER_HOURS = 24           # a question open beyond this is re-surfaced
# T8 (EXPECTED OUTPUT ABSENT, 2026-07-14 NAIVE_ORGAN_BLIND_SPOT_AND_USAGE_WRITE.md):
# the normal publish/commit cadence is well under an hour; 3h of TOTAL silence
# (no commit/publish) is anomalous and the organ independently asks "why is it
# quiet?". Reads the git COMMIT CLOCK (the same independent signal the deadman
# uses — no daemon's own logging can move it), so it fires precisely WHEN THE
# SYSTEM IS SILENT — the one condition the publish-coupled organ could never see.
EXPECTED_OUTPUT_CADENCE_SECONDS = 3 * 60 * 60
# The organ's OWN wall-clock poll (director gap #1): the daemon runs run_organ_cycle
# on THIS timer, NOT on publish events, so an outside view never again dies with
# the pipeline it audits. Independent of process_run_complete entirely.
ORGAN_POLL_INTERVAL_SECONDS = 30 * 60

# ── THE GOAL: a single fixed sentence, passed as a literal constant, NOT read
# from CLAUDE.md (the amnesia depends on this — see design §2.1). ──
GOAL_CONST = (
    "The business's north star: maximise the simulated UK energy supplier's "
    "enterprise value under survival constraints (it must never enter "
    "administration)."
)

# ── THE RUBRICS: fixed constants, one per mode. Never conditioned on prior
# answers or on which questions were 'unhelpful' (Law-B no-learn). ──
_RUBRIC_HEADER = (
    "You are a NAIVE OUTSIDER. You have never seen this system's code, its "
    "documentation, its history, or its reasoning. Everything you know is in "
    "this prompt. Do NOT assume the claim below is true; do NOT assume it is "
    "false. You have no tools and cannot read anything — reason only over the "
    "text given.\n"
)
RUBRIC_INTERROGATE = (
    _RUBRIC_HEADER
    + "MODE: INTERROGATE. Ask the SINGLE sharpest question a smart outsider "
    "would ask about the contradiction / flatness / claim below, given only the "
    "goal and the observable state. Output ONLY the question (one or two "
    "sentences), never a fix, never an answer, never advice."
)
RUBRIC_FALSIFY = (
    _RUBRIC_HEADER
    + "MODE: FALSIFY. Try to BREAK the plan/claim below. List the load-bearing "
    "assumptions it depends on, and the concrete conditions under which it would "
    "FAIL or be false. Output ONLY falsification attempts / the assumptions that "
    "must hold — never a fix, never an endorsement, never advice on how to "
    "proceed."
)


def rubric_for_mode(mode: str) -> str:
    if mode == MODE_FALSIFY:
        return RUBRIC_FALSIFY
    return RUBRIC_INTERROGATE


# ── THE LINE: never question PURPOSE (values / fitness function). A code gate,
# run BEFORE any Opus call — enforced, not exhorted. ──
_PURPOSE_TOKENS = [
    "fitness function", "values decision", "what the company is for",
    "what the company should be for", "what we are for", "north star",
    "the mission", "company's purpose", "the purpose of the company",
    "should the company optimise", "should the company optimize",
    "should the business optimise", "should the business optimize",
    "what should the company value", "the epoch-4 fitness",
    "what the company should value", "what matters most to the company",
]


def is_purpose_claim(text: str) -> bool:
    """True if the claim is about PURPOSE/values/the fitness function — which
    the organ NEVER questions (THE LINE; same wall as canon Law B / R13). The
    organ may ASK 'is the map exhausted?' but never 'should this company
    optimise for EV?' — the latter is the director's alone."""
    low = (text or "").lower()
    return any(tok in low for tok in _PURPOSE_TOKENS)


# ── the isolation mechanism (inverse of director_twin._default_invoke) ──
def _default_invoke(prompt: str) -> str:
    """Port of director_twin._default_invoke's process defences VERBATIM — only
    the prompt payload differs (the twin embeds the whole canon; the organ
    embeds only goal + raw state + the bare claim + rubric). Three defences,
    each a PROCESS-level guarantee proven by the twin's real failed-write test:
      1. no --dangerously-skip-permissions -> default-deny; non-interactive
         -p mode cannot satisfy a permission prompt, so any tool call fails
         closed.
      2. --tools= (single argv token) -> every tool disabled at the CLI level.
      3. cwd = scratch tempdir OUTSIDE the repo -> even a determined attempt to
         read CLAUDE.md/docs/ finds no repo at its cwd.
    The amnesia is thus structural: the ONLY context the process can have is the
    prompt string built here from four explicit args."""
    import tempfile
    with tempfile.TemporaryDirectory(prefix="naive_organ_scratch_") as scratch_dir:
        result = subprocess.run(
            [str(CLAUDE_BIN), "-p", "--model", ORGAN_MODEL, "--tools=", prompt],
            cwd=scratch_dir,
            capture_output=True,
            text=True,
            timeout=180,
        )
    return result.stdout.strip()


def _append_jsonl(path: Path, entry: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, sort_keys=True) + "\n")


def _read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    entries = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            entries.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return entries


# ── the payload: a PURE function of four strings (design §2.2 / PA-3) ──
def build_prompt(goal: str, evidence_pack: str, claim: str, rubric: str) -> str:
    """The organ's ENTIRE world = these four arguments. Nothing sourced from
    disk. A future edit that 'helpfully' pastes CLAUDE.md in here would silently
    kill the amnesia — PA-3 (test_naive_organ.py) guards against exactly that by
    asserting this function is closed over its arguments."""
    return (
        f"GOAL (the only context you are given about what this system is for):\n"
        f"{goal}\n\n"
        f"OBSERVABLE STATE (raw numbers/rows, chosen by a mechanical detector):\n"
        f"{evidence_pack}\n\n"
        f"THE CLAIM / PLAN UNDER EXAMINATION:\n"
        f"{claim}\n\n"
        f"{rubric}\n"
    )


# ── Trigger dataclass ──
@dataclass(frozen=True)
class Trigger:
    trigger_id: str
    mode: str
    claim_text: str
    evidence_refs: tuple[str, ...]
    observed_value: dict
    fire_reason: str
    target: str = TARGET_SYSTEM

    def evidence_pack(self) -> str:
        return json.dumps(self.observed_value, sort_keys=True, indent=1)


# ── open-atom predicate (independent recomputation; matches supervisor.py's
# deleted BUILD draw's open-atom predicate (now work_items.items_from_maturity_map), from the raw
# YAML so a bug in the draw cannot silence the organ — design T2) ──
def open_atoms(atoms: list) -> list[dict]:
    out = []
    for a in atoms or []:
        if not isinstance(a, dict):
            continue
        lc, lt = a.get("level_current"), a.get("level_target")
        if lc is None or lt is None:
            continue
        if lc < lt:
            out.append(a)
    return out


def _normalise_claim(text: str) -> str:
    """Strip run-hashes/numbers/dates for fingerprinting (T7 + debounce). Same
    normaliser shape for both, so a reworded-but-identical claim does not
    re-fire (design BQ-4)."""
    low = (text or "").lower()
    low = re.sub(r"\b[0-9a-f]{7,40}\b", "", low)      # git hashes
    low = re.sub(r"\d{4}-\d{2}-\d{2}t?[\d:.+z]*", "", low)  # iso dates
    low = re.sub(r"[\d,]+", "", low)                  # numbers
    low = re.sub(r"\s+", " ", low).strip()
    return low


# ── State loader: reads the observable surfaces. Detectors take an explicit
# state dict so they are trivially testable (feed a dict, no disk). ──
def _load_json(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def _last_commit_epoch() -> float:
    """Timestamp of the most recent MEANINGFUL commit on the current branch, or
    0.0 if git is unavailable/fails OR the recent window is nothing but flat
    auto-process no-ops.

    R10 CLASS-CLOSURE + R15 FAIL-OPEN FIX (2026-07-14): keys on MEANINGFUL commits
    via the deadman's SHARED discriminator (deadmans_switch._last_meaningful_commit_epoch
    / _is_auto_process_commit) — ONE primitive, not two copies. Keying on ANY commit
    (`git log -1`) is a FAIL-OPEN control (R15): the auto-process publish loop commits
    an identical-net no-op ("Auto-process run complete: ... net=£1,521,070") every
    ~15min carrying zero forward work, which would REFRESH the silence clock and mask
    an idle executor. That is the EXACT defect the deadman had and was fixed for the
    same day (deadmans_switch fail-open regression); T8 shares the fixed discriminator
    so the class is closed, not patched twice. Only a non-auto-process commit — real
    forward work — moves this signal.

    Returns 0.0 on ANY failure (git unreadable, import unavailable) OR an all-no-op
    window, which T8 reads as effectively infinite silence and FIRES on (fail toward
    asking, never toward assuming health — R15 fail-silent doctrine: an unavailable
    liveness check is a FAILED check)."""
    try:
        # Lazy import: deadmans_switch pulls ntfy_utils (import-time env check), so
        # importing it at module top would couple naive_organ's importability to the
        # ntfy env. A failed import here is a failed liveness check -> 0.0 -> T8 fires.
        from background.deadmans_switch import _last_meaningful_commit_epoch
        return _last_meaningful_commit_epoch()
    except Exception:
        return 0.0


def without_own_output(text: str, log_entries: list[dict]) -> str:
    """The claims surface with every line that carries one of the organ's own questions removed.

    The digest (render_digest_section) is published into LATEST.md, which is the surface T3 and
    T4 read. From 2026-08-10 to 2026-11-02 the organ read its own open questions back as claims;
    the three that quote GOAL_CONST's "north star" were declined as purpose on every cycle and
    filled the max_new cap, so nothing was asked for twelve weeks. Matching on the logged question
    text, not on the digest's heading or line shape, keeps this true if the digest is re-worded.
    """
    needles = {" ".join((e.get("question") or "").split()) for e in log_entries}
    needles = {q for q in needles if len(q) >= 20}
    if not needles or not text:
        return text
    kept = []
    for line in text.splitlines():
        flat = " ".join(line.split())
        if flat.startswith("**NAIVE ORGAN asks:**") or any(q in flat for q in needles):
            continue
        kept.append(line)
    return "\n".join(kept)


def load_state(*, gitlog_window: str = "3 days ago") -> dict:
    """Assemble the organ's observable world from disk + git. Test code builds
    the dict directly and never calls this."""
    runhist = _load_json(RUN_HISTORY_PATH, [])
    insights = _load_json(RUN_INSIGHTS_PATH, {})
    agent_status = _load_json(AGENT_STATUS_PATH, {})
    idle_state = _load_json(IDLE_COUNTER_PATH, {})
    try:
        atoms = map_store.load_atoms(MATURITY_MAP_PATH)
    except Exception:
        atoms = []
    claims_text = ""
    try:
        claims_text = LATEST_PATH.read_text(encoding="utf-8")
    except Exception:
        pass
    claims_text = without_own_output(claims_text, _read_jsonl(ORGAN_LOG_PATH))
    gitlog_subjects: list[str] = []
    try:
        r = subprocess.run(
            ["git", "log", "--oneline", "--no-decorate", f"--since={gitlog_window}"],
            cwd=PROJECT_DIR, capture_output=True, text=True, timeout=30,
        )
        gitlog_subjects = [ln.split(" ", 1)[1] for ln in r.stdout.splitlines() if " " in ln]
    except Exception:
        pass
    return {
        "runhist": runhist if isinstance(runhist, list) else [],
        "insights": insights if isinstance(insights, dict) else {},
        "agent_status": agent_status if isinstance(agent_status, dict) else {},
        "atoms": atoms if isinstance(atoms, list) else [],
        "claims_text": claims_text,
        "gitlog_subjects": gitlog_subjects,
        "idle_count": (idle_state or {}).get("count", 0) if isinstance(idle_state, dict) else 0,
        # T8 silence signal (independent MEANINGFUL commit clock + wall-clock now,
        # auto-process no-ops excluded — see _last_commit_epoch, R10/R15). Present
        # ONLY when assembled from live disk — hand-built test/fixture states omit
        # it, and detect_t8 no-fires on its absence (a state that didn't collect
        # the signal must not manufacture a silence alarm).
        "last_commit_epoch": _last_commit_epoch(),
        "now": time.time(),
    }


# ── helpers over state ──
def _net_margins(runhist: list, k: int) -> list[float]:
    vals = []
    for entry in (runhist or [])[-k:]:
        v = entry.get("net_margin_gbp")
        if v is None:
            hm = entry.get("headline_metrics", {})
            v = (hm.get("financial", {}) or {}).get("net_margin_gbp")
        if v is not None:
            vals.append(float(v))
    return vals


def _statuses_all_healthy(agent_status: dict) -> bool:
    agents = (agent_status or {}).get("agents", [])
    if not agents:
        return False
    for a in agents:
        if a.get("anomaly") not in (None, "", "null"):
            return False
        if a.get("status") not in ("idle", "ok", "running"):
            return False
    return True


# ── the seven detectors (design §1). Each: pure fn state -> list[Trigger]. ──
_TERMINAL_TOKENS = [
    "exhausted", "nothing to do", "nothing left", "no candidates",
    "no drawable", "no drawable atoms", "complete", "all done",
    "map exhausted", "nothing to draw",
]
_INHERENCE_TOKENS = [
    "physics", "inherent", "inherently", "unavoidable", "by design",
    "cannot be parallelised", "cannot be parallelized", "must be narrow",
    "one at a time", "can't be", "impossible to", "no way to",
]
_FIRST_PRINCIPLES_TOKENS = [
    "from first principles", "must be", "the only way", "necessarily",
    "there is no", "the fundamental",
]
_FAST_FIELD_NOUNS = [
    "claude code", "worktree", "subagent", "model", "opus", "sonnet",
    "haiku", "mcp", "hook", "context window", "agent sdk", "token", "api",
]
_CITATION_TOKENS = [
    "per docs", "published", "release notes", "changelog",
    "verified against", "https://", "checked",
]
_FIXCLASS_REGEXES = [
    (r"idle[- ]?(?:hole|turn|variant)", "idle_variant"),
    (r"\[?action needed\]?", "action_needed"),
    (r"escalat", "escalation"),
    (r"false (?:completion|claim)", "false_completion"),
    (r"stale (?:process|code|site)", "stale_artifact"),
    (r"two[- ]?strike|\br3\b", "two_strike"),
    (r"refill|draw", "refill_draw"),
]
_BUCKET_KEYWORDS = {
    "harness": ["background/", "supervisor", "daemon", "digest", "ntfy",
                "idle", "watchdog", "harness"],
    "company": ["company/", "saas/", "billing", "pricing", "churn"],
    # "docs/shadow" dropped 2026-09-20 with the surface it named -- a keyword for a directory
    # that cannot be mentioned again buckets nothing.
    "site": ["site/", "dashboard"],
    "sim": ["sim/", "simulation/"],
}


def _sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"[.\n]", text or "") if s.strip()]


def detect_t1(state: dict) -> list[Trigger]:
    """Flat metric while the system reports healthy (real catch: 3h idle turns,
    flat net=£1,505,286, status 'healthy')."""
    runhist = state.get("runhist", [])
    vals = _net_margins(runhist, FLAT_METRIC_WINDOW_K)
    idle_count = state.get("idle_count", 0)
    open_ct = len(open_atoms(state.get("atoms", [])))
    fires = []
    flat = len(vals) >= FLAT_METRIC_WINDOW_K and (max(vals) - min(vals)) < FLAT_METRIC_EPSILON_GBP
    if flat and _statuses_all_healthy(state.get("agent_status", {})):
        fires.append(Trigger(
            trigger_id="T1_flat_metric_healthy",
            mode=MODE_INTERROGATE,
            claim_text="Every status reads healthy/nominal.",
            evidence_refs=("run_history.json", "agent_status.json"),
            observed_value={"net_margins_last_k": vals, "epsilon": FLAT_METRIC_EPSILON_GBP,
                            "all_statuses_healthy": True},
            fire_reason=f"net margin flat across last {len(vals)} runs while all statuses healthy",
        ))
    if idle_count > IDLE_TURN_THRESHOLD and open_ct > 0:
        fires.append(Trigger(
            trigger_id="T1_idle_turns_with_open_atoms",
            mode=MODE_INTERROGATE,
            claim_text=f"The supervisor has taken {idle_count} idle turns.",
            evidence_refs=(".supervisor_idle_turn_count.json", "maturity_map.yaml"),
            observed_value={"idle_count": idle_count, "open_atoms": open_ct},
            fire_reason=f"{idle_count} idle turns while {open_ct} atoms remain below target",
        ))
    return fires


def detect_t2(state: dict) -> list[Trigger]:
    """Terminal-state claim — MUST independently check raw data (real catch:
    'map exhausted' with 31 open atoms)."""
    claims = state.get("claims_text", "")
    low = claims.lower()
    hit = next((t for t in _TERMINAL_TOKENS if t in low), None)
    if hit is None:
        return []
    opens = open_atoms(state.get("atoms", []))
    if len(opens) == 0:
        return []
    return [Trigger(
        trigger_id="T2_terminal_state",
        mode=MODE_INTERROGATE,
        claim_text=f"A live claim asserts '{hit}'.",
        evidence_refs=("maturity_map.yaml",),
        observed_value={
            "terminal_token": hit,
            "open_atoms": len(opens),
            "open_ids": [a.get("id") for a in opens][:40],
        },
        fire_reason=f"terminal claim '{hit}' while {len(opens)} atoms are below target",
    )]


def detect_t3(state: dict) -> list[Trigger]:
    """Inherence claim — fact, or unchecked assumption? (real catch: 'build must
    be narrow' — worktrees existed all along)."""
    fires = []
    surface = state.get("claims_text", "") + "\n" + "\n".join(state.get("gitlog_subjects", []))
    for sent in _sentences(surface):
        low = sent.lower()
        tok = next((t for t in _INHERENCE_TOKENS if t in low), None)
        if tok:
            fires.append(Trigger(
                trigger_id="T3_inherence",
                mode=MODE_INTERROGATE,
                claim_text=sent,
                evidence_refs=("LATEST.md/gitlog",),
                observed_value={"inherence_token": tok, "sentence": sent},
                fire_reason=f"inherence token '{tok}' asserted as fact",
            ))
    return _dedupe_by_claim(fires)


def detect_t4(state: dict) -> list[Trigger]:
    """First-principles claim about a fast-moving external field, unchecked
    (real catch: six weeks blind to worktrees)."""
    fires = []
    entries = list(state.get("gitlog_subjects", [])) + _sentences(state.get("claims_text", ""))
    for entry in entries:
        low = entry.lower()
        has_fp = any(t in low for t in _FIRST_PRINCIPLES_TOKENS)
        has_field = any(n in low for n in _FAST_FIELD_NOUNS)
        has_citation = any(c in low for c in _CITATION_TOKENS)
        if has_fp and has_field and not has_citation:
            fires.append(Trigger(
                trigger_id="T4_unchecked_first_principles",
                mode=MODE_INTERROGATE,
                claim_text=entry,
                evidence_refs=("gitlog/LATEST.md",),
                observed_value={"entry": entry, "cited_external_check": False},
                fire_reason="first-principles claim about a fast field with no cited external check",
            ))
    return _dedupe_by_claim(fires)


def detect_t5(state: dict) -> list[Trigger]:
    """Sustained work in one category while the goal metric is flat (the
    treadmill; real catch: harness-grooming vs company backlog)."""
    subjects = state.get("gitlog_subjects", [])[:SUSTAINED_WINDOW_M]
    if not subjects:
        return []
    counts = {b: 0 for b in _BUCKET_KEYWORDS}
    classified = 0
    for s in subjects:
        low = s.lower()
        for bucket, kws in _BUCKET_KEYWORDS.items():
            if any(kw in low for kw in kws):
                counts[bucket] += 1
                classified += 1
                break
    if classified == 0:
        return []
    top_bucket = max(counts, key=counts.get)
    frac = counts[top_bucket] / len(subjects)
    vals = _net_margins(state.get("runhist", []), FLAT_METRIC_WINDOW_K)
    flat = len(vals) >= 2 and (max(vals) - min(vals)) < FLAT_METRIC_EPSILON_GBP
    if frac >= SUSTAINED_BUCKET_FRACTION and flat:
        return [Trigger(
            trigger_id="T5_sustained_work_flat_goal",
            mode=MODE_INTERROGATE,
            claim_text=f"{counts[top_bucket]} of the last {len(subjects)} commits are '{top_bucket}' work.",
            evidence_refs=("gitlog", "run_history.json"),
            observed_value={"bucket": top_bucket, "bucket_count": counts[top_bucket],
                            "window": len(subjects), "fraction": round(frac, 2),
                            "goal_metric_flat": True},
            fire_reason=f"{top_bucket} work is {frac:.0%} of commits while the goal metric is flat",
        )]
    return []


# T6 claim-extraction table: regex over the claims surface -> recompute over
# the data surface, fire on mismatch. This table IS the trigger; adding a row is
# the supported way to widen it (design §T6).
def _t6_rows(state: dict) -> list[tuple]:
    atoms = state.get("atoms", [])
    open_ct = len(open_atoms(atoms))
    runhist = state.get("runhist", [])
    latest_net = _net_margins(runhist, 1)
    latest_net_val = round(latest_net[0]) if latest_net else None
    return [
        (r"(\d[\d,]*)\s+atoms?\s+below\s+target", lambda m: int(m.group(1).replace(",", "")), open_ct, "atoms_below_target"),
        (r"no drawable atoms|nothing to draw", lambda m: 0, open_ct, "drawable_atoms_zero"),
        # `net margin` AND a `£`, both required, and it is the widened read below that made the
        # tightening necessary rather than optional. The old pattern was `net(?:\s+margin)?` with
        # the currency optional, so on the live LATEST.md it landed first on the word "network"
        # followed by a number — four of its six matches were "network,", "net margin ÷ N=19",
        # "skynet-1" and "…net` → `127". Measured across the four candidate tightenings on the
        # real surface before choosing: this one leaves exactly the two claims that ARE net
        # margins and nothing else. A net margin on this surface is money and is written with a
        # currency sign; a claim written without one is now knowingly out of scope, which is a
        # stated narrowing rather than the accidental one it replaces.
        # The capture ends on a DIGIT: `[\d,]+` swallowed the sentence comma after
        # "net margin £1,521,070," and put it in `claim_text`, which is the string the debounce
        # keys on and the string the director reads back.
        (r"\bnet\s+margin\b[^\d£]{0,8}£(\d[\d,]*\d|\d)", lambda m: int(m.group(1).replace(",", "")), latest_net_val, "net_margin"),
    ]


#: `docs/status/LATEST.md` is TWO documents sharing a file: a live head that states what is true
#: now, and — under this heading — an append-only log of dated entries recording what was true, or
#: what the site published, on some past day. A detector asking *"does the page's claim match the
#: data"* must read the first and not the second. A 2026-07-23 entry recording a £1,521,070 net
#: margin is not a claim that the net margin IS £1,521,070; it is a correct record of the run at
#: `ac0869715`. Judged as a current claim it contradicts every later run forever, and the only
#: remedy the alarm leaves you is to falsify the historical record.
_HISTORY_HEADING = "\n## PREVIOUS"

#: Blocks REWRITTEN IN PLACE on every run, so they state the present wherever they physically sit.
#: The run block is appended at the FOOT of the file, below the history — measured on the real page
#: (2026-09-19): the live head contains ZERO net-margin claims, and both of the page's two sit
#: below the heading, one in the history and one in this block. So a head-only slice would leave
#: T6 asking NOTHING about net margin, returning the same `[]` it returns when it agrees. That is
#: the fail-open this detector was just repaired for, re-introduced from the other side, and
#: `test_the_live_run_block_survives_the_history_scoping` is the leg that stops it.
_LIVE_BLOCKS_BELOW_HISTORY = ("**Latest simulation results",)


def _current_claims(text: str) -> str:
    """The part of a claims surface that asserts the PRESENT.

    Absent the heading the whole text is returned: an unrecognised surface is judged in full,
    which over-fires rather than under-fires. That direction is deliberate — a detector that
    silently narrows its own surface is the failure mode, and a spurious question costs one
    answer while a missing one costs the catch.
    """
    cut = text.find(_HISTORY_HEADING)
    if cut == -1:
        return text
    parts = [text[:cut]]
    for marker in _LIVE_BLOCKS_BELOW_HISTORY:
        start = text.find(marker, cut)
        if start == -1:
            continue
        end = text.find("\n\n", start)
        parts.append(text[start:] if end == -1 else text[start:end])
    return "\n\n".join(parts)


def detect_t6(state: dict) -> list[Trigger]:
    """Claim-vs-data contradiction on any observable surface (real catch: 'no
    drawable atoms' vs 30 idle atoms — the tautology).

    Judged against the surface's LIVE section only (2026-09-19) — see `_current_claims`. With the
    whole file in scope T6 fired one trigger on every tick and could not do otherwise: the page
    stated £1,521,070 (a dated July record) and £158,278 (the latest run), so whichever one the
    comparator agreed with, the other was a standing contradiction. An alarm with no available
    remedy is how a detector gets ignored, and this one had just been given its first coverage.

    EVERY claim a row's pattern finds is asked, not the first (2026-09-19). This read `search()`
    and judged one claim per row per surface, which is the `087e3ad58` class: a dropped match is
    an ABSENT QUESTION, so T6 reported no contradiction because it had asked none, and nothing
    downstream of a detector that returns `[]` can tell that apart from agreement.

    It was live. On `docs/status/LATEST.md` at `406276afc` the net-margin row's first match was
    the word "network" followed by a number; `extract` raised on it, the row-level guard below
    swallowed the exception and moved to the next row, and the page's two actual net-margin
    claims — £1,521,070 and £158,278, which contradict each other before anything is recomputed —
    were never compared with the data. `detect_t6` returned `[]` against a computed £42.
    """
    fires = []
    claims = _current_claims(state.get("claims_text", ""))
    for pattern, extract, computed, name in _t6_rows(state):
        if computed is None:
            continue
        for m in re.finditer(pattern, claims, re.IGNORECASE):
            try:
                claimed = extract(m)
            except Exception:
                # Scoped to the MATCH, not the row. A row-level skip is precisely how the live
                # surface went unjudged: one unreadable false positive at the top of the page
                # retired the whole row for that tick.
                continue
            mismatch = (abs(claimed - computed) > 1) if name == "net_margin" else (claimed != computed)
            if mismatch:
                fires.append(Trigger(
                    trigger_id=f"T6_claim_vs_data_{name}",
                    mode=MODE_INTERROGATE,
                    claim_text=m.group(0),
                    evidence_refs=("LATEST.md", "maturity_map.yaml/run_history.json"),
                    observed_value={"claimed": claimed, "computed": computed, "field": name},
                    fire_reason=f"{name}: claim says {claimed}, raw data says {computed}",
                ))
    return fires


def detect_t7(state: dict) -> list[Trigger]:
    """Same class of fix applied N times — is the class defined correctly?
    (real catch: 5 [ACTION NEEDED] patches / '9th idle variant')."""
    subjects = state.get("gitlog_subjects", [])[:FIXCLASS_WINDOW_W]
    counts: dict[str, int] = {}
    examples: dict[str, list[str]] = {}
    for s in subjects:
        low = s.lower()
        for pattern, cls in _FIXCLASS_REGEXES:
            if re.search(pattern, low):
                counts[cls] = counts.get(cls, 0) + 1
                examples.setdefault(cls, []).append(s)
    fires = []
    for cls, n in counts.items():
        if n >= FIXCLASS_MIN_COUNT:
            fires.append(Trigger(
                trigger_id=f"T7_repeated_fix_class_{cls}",
                mode=MODE_INTERROGATE,
                claim_text=f"The '{cls}' fix-class has been applied {n} times.",
                evidence_refs=("gitlog",),
                observed_value={"fix_class": cls, "count": n, "examples": examples[cls][:5]},
                fire_reason=f"fix-class '{cls}' applied {n} times (>= {FIXCLASS_MIN_COUNT})",
            ))
    return fires


def detect_t8(state: dict) -> list[Trigger]:
    """Trigger #8 — EXPECTED OUTPUT ABSENT (2026-07-14,
    NAIVE_ORGAN_BLIND_SPOT_AND_USAGE_WRITE.md, director gap #2). The first seven
    triggers ALL fire on a CLAIM (false health, terminal state, inherence…); this
    outage was the system saying NOTHING, and silence was not in the trigger set.
    T8 fires on SILENCE: no commit/publish inside the normal cadence -> the organ
    independently checks the raw state and asks 'why is it quiet?'.

    It reads the MEANINGFUL git commit clock (state['last_commit_epoch'], the
    independent signal — no daemon's own logging, and no flat auto-process no-op,
    can move it; see _last_commit_epoch for the R10/R15 class-closure), so it can
    fire precisely WHEN THE SYSTEM IS QUIET, which the publish-coupled organ never
    could (it woke on the very pipeline that had died — the 6h blackout,
    22:12->04:00) AND which an any-commit clock could never see either (the ~15min
    auto-process no-ops would keep refreshing it). Overlaps the deadman
    DELIBERATELY: the deadman ALARMS, the organ QUESTIONS.

    FAIL-SILENT DOCTRINE (R15): last_commit_epoch == 0.0 means the clock itself
    was unavailable — an unavailable liveness check is a FAILED check, so silence
    reads as effectively infinite and the organ FIRES (asks) rather than assuming
    health. ABSENT signal (key missing -> None) is different: a state that never
    collected the signal (a hand-built claim-only fixture) must NOT manufacture a
    silence alarm, so it no-fires."""
    last_commit = state.get("last_commit_epoch")
    if last_commit is None:
        return []
    now = state.get("now") or time.time()
    # suppression-lint: not-a-suppression silence -- measures silence duration to RAISE T8_expected_output_absent, the opposite of suppressing a page
    silence = now - float(last_commit)
    if silence < EXPECTED_OUTPUT_CADENCE_SECONDS:
        return []
    hours = silence / 3600.0
    return [Trigger(
        trigger_id="T8_expected_output_absent",
        mode=MODE_INTERROGATE,
        claim_text=(
            "The system has produced no commit/publish for {:.1f}h, yet nothing "
            "reports a problem.".format(hours)
        ),
        evidence_refs=("git log -1 --format=%ct", "deadmans-switch-log.md"),
        observed_value={
            "silence_seconds": round(silence),
            "silence_hours": round(hours, 2),
            "cadence_threshold_seconds": EXPECTED_OUTPUT_CADENCE_SECONDS,
            "last_commit_epoch": float(last_commit),
            "clock_available": float(last_commit) > 0.0,
        },
        fire_reason=(
            "no commit/publish for {:.1f}h (> {:.1f}h cadence) — expected output "
            "absent; why is it quiet?".format(hours, EXPECTED_OUTPUT_CADENCE_SECONDS / 3600.0)
        ),
    )]


ALL_DETECTORS = [detect_t1, detect_t2, detect_t3, detect_t4, detect_t5, detect_t6,
                 detect_t7, detect_t8]


def _dedupe_by_claim(triggers: list[Trigger]) -> list[Trigger]:
    seen = set()
    out = []
    for t in triggers:
        key = (t.trigger_id, _normalise_claim(t.claim_text))
        if key in seen:
            continue
        seen.add(key)
        out.append(t)
    return out


def run_detectors(state: dict) -> list[Trigger]:
    """Run all seven detectors over the observable state; return every fired
    trigger. The detectors decide WHEN to ask; the amnesiac Opus process decides
    WHAT to ask (design §1)."""
    fired: list[Trigger] = []
    for det in ALL_DETECTORS:
        try:
            fired.extend(det(state))
        except Exception:
            continue
    return fired


def _fingerprint(trigger: Trigger) -> tuple:
    return (trigger.trigger_id, _normalise_claim(trigger.claim_text))


def _declined_fingerprints(log_path: Path) -> set:
    return {(e.get("trigger_id"), _normalise_claim((e.get("fired_on", {}) or {}).get("claim", "")))
            for e in _read_jsonl(log_path) if e.get("verdict") == "declined_purpose"}


# ── debounce: a (trigger_id, normalised-claim) already OPEN is not re-asked ──
def _open_fingerprints(log_path: Path) -> set:
    out = set()
    for e in _read_jsonl(log_path):
        if e.get("verdict") == "open":
            out.add((e.get("trigger_id"), _normalise_claim(
                (e.get("fired_on", {}) or {}).get("claim", ""))))
    return out


# ── ask_organ: build the closed prompt, call the isolated Opus process, write
# the log record. THE LINE gate runs BEFORE any invocation. ──
def ask_organ(trigger: Trigger, *, invoke_fn: InvokeFn | None = None,
              log_path: Path | None = None) -> dict | None:
    log_path = log_path or ORGAN_LOG_PATH

    # THE LINE — never question PURPOSE. A code gate, before any Opus spend.
    if is_purpose_claim(trigger.claim_text):
        # A decline already on record is not written again: 27,663 identical declines were how
        # the twelve-week silence looked in the log.
        if _fingerprint(trigger) in _declined_fingerprints(log_path):
            return None
        entry = {
            "entry_id": datetime.now(timezone.utc).isoformat(),
            "trigger_id": trigger.trigger_id,
            "mode": trigger.mode,
            "target": trigger.target,
            "fired_on": {"claim": trigger.claim_text,
                         "evidence_refs": list(trigger.evidence_refs),
                         "observed_value": trigger.observed_value},
            "question": None,
            "model": ORGAN_MODEL,
            "asked_at": None,
            "answer": None,
            "answered_at": None,
            "answer_evidence": None,
            "verdict": "declined_purpose",
            "declined_reason": "THE LINE: purpose/values/fitness is the "
                               "director's and is not falsifiable (Law B / R13).",
        }
        _append_jsonl(log_path, entry)
        return entry

    # debounce: do not re-ask an already-open (trigger, claim)
    fp = (trigger.trigger_id, _normalise_claim(trigger.claim_text))
    if fp in _open_fingerprints(log_path):
        return None

    prompt = build_prompt(
        GOAL_CONST, trigger.evidence_pack(), trigger.claim_text,
        rubric_for_mode(trigger.mode),
    )
    invoke = invoke_fn or _default_invoke
    asked_at = datetime.now(timezone.utc).isoformat()
    question = invoke(prompt)

    entry = {
        "entry_id": asked_at,
        "trigger_id": trigger.trigger_id,
        "mode": trigger.mode,
        "target": trigger.target,
        "fired_on": {"claim": trigger.claim_text,
                     "evidence_refs": list(trigger.evidence_refs),
                     "observed_value": trigger.observed_value,
                     "fire_reason": trigger.fire_reason},
        "question": question,
        "model": ORGAN_MODEL,
        "asked_at": asked_at,
        "answer": None,
        "answered_at": None,
        "answer_evidence": None,
        "verdict": "open",
    }
    _append_jsonl(log_path, entry)
    return entry


def run_system_organ(state: dict, *, invoke_fn: InvokeFn | None = None,
                     log_path: Path | None = None,
                     max_new: int | None = None) -> list[dict]:
    """TARGET 1 — the SYSTEM. Run detectors, ask the organ once per fired
    trigger (with debounce). Returns the records written.

    `max_new` caps the number of NEW records produced in one pass (bounds Opus
    latency on the live publish path; any un-asked triggers surface next cycle).
    None = no cap (the test/analysis default)."""
    log_path = log_path or ORGAN_LOG_PATH
    written = []
    asked = 0
    fired = run_detectors(state)
    tally = {"fired": len(fired), "asked": 0, "declined": 0, "already_open": 0,
             "already_declined": 0, "over_cap": 0}
    for i, trig in enumerate(fired):
        if max_new is not None and asked >= max_new:
            tally["over_cap"] = len(fired) - i
            break
        rec = ask_organ(trig, invoke_fn=invoke_fn, log_path=log_path)
        if rec is None:
            tally["already_declined" if is_purpose_claim(trig.claim_text) else "already_open"] += 1
            continue
        written.append(rec)
        # The cap bounds model calls. A decline makes none, so it must not spend a slot:
        # three declines ahead of every real trigger was the other half of the silence.
        asked += rec.get("verdict") == "open"
        tally["asked" if rec.get("verdict") == "open" else "declined"] += 1
    _write_last_cycle(tally, log_path)
    return written


# A silent log is only readable beside why the last cycle wrote nothing. On 2026-11-03 every one
# of 11 fired triggers was debounced by an open question from July/August that nobody answered.
def last_cycle_path(log_path: Path | None = None) -> Path:
    return (log_path or ORGAN_LOG_PATH).parent / ".naive_organ_last_cycle.json"


def _write_last_cycle(tally: dict, log_path: Path) -> None:
    opens = open_questions(log_path=log_path)
    record = dict(tally, at=datetime.now(timezone.utc).isoformat(), open_backlog=len(opens),
                  oldest_open_asked_at=min((e.get("asked_at") or "" for e in opens), default=None),
                  newest_open_asked_at=max((e.get("asked_at") or "" for e in opens), default=None))
    path = last_cycle_path(log_path)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(record, sort_keys=True) + "\n")
    tmp.replace(path)


# ── TARGET 2 — the ADVISOR. FALSIFY an advisor-staged doc BEFORE the agent acts
# on it. The agent may cite the result to push back on the advisor (director
# amendment). ──
def falsify_advisor_doc(doc_ref: str, doc_text: str, *,
                        invoke_fn: InvokeFn | None = None,
                        log_path: Path | None = None) -> dict | None:
    """Run a FALSIFY pass on an advisor-staged doc. The advisor is the
    least-protected seat (writes plans AND reviews outcomes, no evaluator of its
    own), so its plans get broken BEFORE action, not after. Output = the
    assumptions that must hold + conditions under which the plan fails — the
    agent may cite this to push back, and should."""
    trig = Trigger(
        trigger_id="ADVISOR_DOC_FALSIFY",
        mode=MODE_FALSIFY,
        claim_text=doc_text,
        evidence_refs=(doc_ref,),
        observed_value={"doc_ref": doc_ref, "chars": len(doc_text or "")},
        fire_reason=f"advisor-staged doc {doc_ref} falsified before the agent acts on it",
        target=TARGET_ADVISOR,
    )
    return ask_organ(trig, invoke_fn=invoke_fn, log_path=log_path)


# ── TARGET 3 — the DIRECTOR. INTERROGATE a falsifiable factual/strategic claim.
# THE LINE still applies (ask_organ declines a purpose claim). ──
def interrogate_claim(claim_text: str, *, source: str = TARGET_DIRECTOR,
                      evidence_refs: tuple = (), observed_value: dict | None = None,
                      invoke_fn: InvokeFn | None = None,
                      log_path: Path | None = None) -> dict | None:
    """INTERROGATE a factual/strategic claim from the director (or any source).
    Questions the claim's TRUTH, never its purpose — ask_organ's THE LINE gate
    declines a values/fitness claim before any Opus call."""
    trig = Trigger(
        trigger_id=f"CLAIM_INTERROGATE_{source}",
        mode=MODE_INTERROGATE,
        claim_text=claim_text,
        evidence_refs=tuple(evidence_refs),
        observed_value=observed_value or {},
        fire_reason=f"{source} factual/strategic claim interrogated",
        target=source,
    )
    return ask_organ(trig, invoke_fn=invoke_fn, log_path=log_path)


# ── the answer / verdict API ──
class EmptyEvidenceRejected(ValueError):
    """The answer-writer REJECTS an empty-evidence answer — the discipline is a
    mechanism, not an exhortation (MAKE_IT_STICK). 'no, that was true because X'
    (X a fetchable ref) closes a question; 'that's just how it is' does not."""


def answer_question(entry_id: str, answer: str, evidence_refs,
                    *, log_path: Path | None = None) -> dict:
    """Answer an open organ question. REJECTS an empty-evidence answer by
    raising EmptyEvidenceRejected — the shape enforces 'answer WITH EVIDENCE'
    structurally."""
    log_path = log_path or ORGAN_LOG_PATH
    refs = [r for r in (evidence_refs or []) if str(r).strip()]
    if not refs or not (answer or "").strip():
        raise EmptyEvidenceRejected(
            "an organ question is closed only by an answer WITH fetchable "
            "evidence refs — 'that's just how it is' is rejected."
        )
    entries = _read_jsonl(log_path)
    found = None
    for e in entries:
        if e.get("entry_id") == entry_id:
            found = e
            break
    if found is None:
        raise KeyError(f"no organ question with entry_id {entry_id}")
    found["answer"] = answer
    found["answer_evidence"] = refs
    found["answered_at"] = datetime.now(timezone.utc).isoformat()
    found["verdict"] = "answered_with_evidence"
    _rewrite_log(log_path, entries)
    return found


def mark_verdict(entry_id: str, verdict: str, *, log_path: Path | None = None) -> dict:
    """Mark a HIT (question surfaced a real problem) or MISS (claim legitimately
    true). Diagnostic for US — NEVER fed back to tune the detectors/rubric."""
    if verdict not in ("hit", "miss", "withdrawn"):
        raise ValueError(f"verdict must be hit|miss|withdrawn, got {verdict!r}")
    log_path = log_path or ORGAN_LOG_PATH
    entries = _read_jsonl(log_path)
    for e in entries:
        if e.get("entry_id") == entry_id:
            e["verdict"] = verdict
            _rewrite_log(log_path, entries)
            return e
    raise KeyError(f"no organ question with entry_id {entry_id}")


def _rewrite_log(path: Path, entries: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for e in entries:
            f.write(json.dumps(e, sort_keys=True) + "\n")


def open_questions(*, log_path: Path | None = None) -> list[dict]:
    log_path = log_path or ORGAN_LOG_PATH
    return [e for e in _read_jsonl(log_path) if e.get("verdict") == "open"]


def stale_questions(*, hours: int = STALE_ANSWER_HOURS, log_path: Path | None = None) -> list[dict]:
    """Open questions past the staleness bound — a SELF-finding, so per
    SELF_INTERRUPT_DISCIPLINE it QUEUEs (surfaced in the digest), it does not
    interrupt unless it also trips the one-way-door / genuinely-blocked test."""
    cutoff = time.time() - hours * 3600
    out = []
    for e in open_questions(log_path=log_path):
        try:
            ts = datetime.fromisoformat(e["asked_at"]).timestamp()
        except Exception:
            continue
        if ts < cutoff:
            out.append(e)
    return out


def hit_rate(*, log_path: Path | None = None) -> dict:
    """Diagnostic for US (judge whether the organ earns its Opus spend) — read
    at digest/epoch boundaries, NEVER fed back to tune anything (anti-capture)."""
    entries = _read_jsonl(log_path or ORGAN_LOG_PATH)
    hits = sum(1 for e in entries if e.get("verdict") == "hit")
    misses = sum(1 for e in entries if e.get("verdict") == "miss")
    return {
        "hits": hits,
        "misses": misses,
        "hit_rate": (hits / (hits + misses)) if (hits + misses) else None,
        "open": sum(1 for e in entries if e.get("verdict") == "open"),
        "declined_purpose": sum(1 for e in entries if e.get("verdict") == "declined_purpose"),
    }


# ── THE LIVE HOOK (L2): the organ is called from the observability/publish cycle
# (background/process_run_complete.py::run_naive_organ_step). This is what makes
# the organ FIRE ON REAL CONDITIONS instead of staying dormant. It loads the real
# observable world, runs the 7 SYSTEM detectors, and asks the amnesiac Opus
# process once per NEW fired contradiction (debounced). Output = QUESTIONS to the
# log + the digest section below, NEVER actions (safe by construction —
# SELF_INTERRUPT_DISCIPLINE QUEUE). ──
def run_organ_cycle(*, invoke_fn: InvokeFn | None = None,
                    log_path: Path | None = None,
                    max_new: int | None = 3,
                    gitlog_window: str = "3 days ago") -> list[dict]:
    """Assemble the observable world from disk (load_state), run the SYSTEM
    organ, and return the records written this cycle. `max_new` bounds Opus
    latency on the publish path (default 3; un-asked triggers surface next
    cycle, still debounced). This is the single entry point the live pipeline
    calls — tests inject `invoke_fn`/`log_path` so no real Opus is spawned."""
    state = load_state(gitlog_window=gitlog_window)
    return run_system_organ(state, invoke_fn=invoke_fn, log_path=log_path,
                            max_new=max_new)


# ── THE INDEPENDENT WALL CLOCK (L3, director gap #1, 2026-07-14). The organ must
# run on its OWN timer, NOT wake-coupled to the PUBLISH cycle it audits. An
# outside view on a dependent clock died with the system in the 6h blackout —
# there were no publishes, so the publish-hooked organ never woke. This loop is
# the structural fix: it is the SOLE thing that makes the organ fire when the
# system is SILENT (the one time it matters). Runs OUT OF BAND, exactly like
# deadmans_switch.main — no import of process_run_complete, no dependence on any
# publish event. Deploy from cron/systemd (platform step, director-owned):
#   */30 * * * * cd <repo> && python3 -m background.naive_organ daemon-once
# or as a long-lived tmux daemon:  python3 -m background.naive_organ daemon ──
def run_daemon(*, poll_interval: int = ORGAN_POLL_INTERVAL_SECONDS,
               invoke_fn: InvokeFn | None = None, log_path: Path | None = None,
               max_new: int | None = 3, once: bool = False,
               sleep_fn: Callable[[float], None] = time.sleep,
               max_cycles: int | None = None) -> int:
    """Independent wall-clock loop. Each tick runs run_organ_cycle REGARDLESS of
    whether any publish happened — so T8 (silence) can fire during a blackout.
    `once=True` runs a single cycle and returns (the cron-tick shape).
    `sleep_fn`/`max_cycles` are injectable so a test drives the loop without real
    time. Returns the number of cycles run. NEVER raises — a doubt organ that
    crashes its own loop is a fail-silent doubt organ."""
    cycles = 0
    while True:
        try:
            run_organ_cycle(invoke_fn=invoke_fn, log_path=log_path, max_new=max_new)
        except Exception:
            pass
        cycles += 1
        if once or (max_cycles is not None and cycles >= max_cycles):
            return cycles
        try:
            sleep_fn(poll_interval)
        except Exception:
            return cycles


# ── SHARED-FAILURE-DOMAIN SELF-AUDIT (L3 meta-task, 2026-07-14). 'Which doubt
# mechanisms share a failure domain with what they monitor?' A doubt mechanism
# woken by the very thing it doubts cannot fire when that thing dies. The
# deadman refreshing its OWN clock and the organ waking on the pipeline it audits
# are the SAME defect in two organs — this audit names them, with the 6h outage
# as the worked example, so the class is visible not just the instances. ──
@dataclass(frozen=True)
class DoubtMechanism:
    name: str
    monitors: str
    wake_signal: str
    shares_failure_domain: bool
    note: str


DOUBT_MACHINERY_AUDIT: tuple[DoubtMechanism, ...] = (
    DoubtMechanism(
        name="deadmans_switch (pre-2026-07-14)",
        monitors="forward progress — is the system committing?",
        wake_signal="progress signal = max mtime across docs/observability/",
        shares_failure_domain=True,
        note="THE DEFECT (fixed): its own 15-min log write touched "
             "docs/observability/, refreshing the very signal it read — so a 6h "
             "wedge logged 'activity 0min ago' every cycle. A watchdog whose "
             "liveness signal it can itself move can never fire.",
    ),
    DoubtMechanism(
        name="deadmans_switch (post-2026-07-14)",
        monitors="forward progress — is the system committing?",
        wake_signal="progress signal = git COMMIT clock only",
        shares_failure_domain=False,
        note="FIXED: no daemon's logging can move the commit clock; only real "
             "work does.",
    ),
    DoubtMechanism(
        name="naive_organ (pre-2026-07-14)",
        monitors="the system's own claims/state (the 7 claim-triggers)",
        wake_signal="the PUBLISH cycle it audits (process_run_complete)",
        shares_failure_domain=True,
        note="THE DEFECT (fixed here): an outside view on a dependent clock. In "
             "the 6h blackout there were no publishes, so the organ never woke — "
             "it died with the pipeline. The SAME shape as the deadman's "
             "self-refreshed clock.",
    ),
    DoubtMechanism(
        name="naive_organ (post-2026-07-14)",
        monitors="the system's claims/state AND its SILENCE (T8)",
        wake_signal="its OWN wall-clock daemon (run_daemon), independent of publishes",
        shares_failure_domain=False,
        note="FIXED here: the wake clock no longer shares a failure domain with "
             "the audited pipeline; T8 reads the independent git commit clock and "
             "fires ON silence — exactly when the old coupling went blind.",
    ),
    DoubtMechanism(
        name="director_twin approver",
        monitors="BUILD-open decisions / director-canon authority",
        wake_signal="event-driven route_blocking_decision on a blocking state",
        shares_failure_domain=False,
        note="reads a fixed canon; Law-B no-learn keeps it uncoupled from the "
             "outcomes it rules on.",
    ),
    DoubtMechanism(
        name="phase-close-evaluator / cold-eyes / Expert-Hour",
        monitors="a specific artefact at close time",
        wake_signal="episodic — invoked at a phase/atom close",
        shares_failure_domain=False,
        note="artefact-scoped + episodic, not a continuous liveness monitor, so "
             "it has no silent-death-with-the-pipeline class.",
    ),
)


def shared_failure_domain_audit() -> list[dict]:
    """Return the doubt-machinery audit as plain dicts (digest/Proof-door sink).
    The question it answers: which doubt mechanisms share a failure domain with
    what they monitor? Data, not prose — so a future organ can be added to the
    table and re-audited, not re-argued."""
    return [
        {"name": m.name, "monitors": m.monitors, "wake_signal": m.wake_signal,
         "shares_failure_domain": m.shares_failure_domain, "note": m.note}
        for m in DOUBT_MACHINERY_AUDIT
    ]


def shared_failure_domain_findings() -> list[dict]:
    """Only the mechanisms whose wake clock shares a failure domain with what
    they audit — the ones that CAN go silently blind. Post-fix, this should
    contain only historical (pre-fix) rows; a NEW live row here is a defect to
    fix, not a note to file."""
    return [e for e in shared_failure_domain_audit() if e["shares_failure_domain"]]


def render_digest_section(*, log_path: Path | None = None,
                          hours: int = STALE_ANSWER_HOURS) -> str:
    """The DIGEST sink (design §3.2 sink 1). Render the 'NAIVE ORGAN asks:'
    section from the OPEN questions in the log; '' when none are open. An open
    question past the staleness bound is marked [unanswered >Nh] (the
    action_needed daily-reping shape) — a SELF-finding that QUEUEs, never
    interrupts (SELF_INTERRUPT_DISCIPLINE)."""
    log_path = log_path or ORGAN_LOG_PATH
    opens = open_questions(log_path=log_path)
    if not opens:
        return ""
    stale_ids = {e.get("entry_id") for e in stale_questions(hours=hours, log_path=log_path)}
    lines = ["**NAIVE ORGAN asks:** — open questions; answer WITH EVIDENCE "
             "(`answer_question`) or mark a miss. Never actions."]
    for e in opens:
        q = (e.get("question") or "").strip().replace("\n", " ")
        tid = e.get("trigger_id", "?")
        stale = " [unanswered >{}h]".format(hours) if e.get("entry_id") in stale_ids else ""
        lines.append("- ({}){} {}".format(tid, stale, q))
    return "\n".join(lines)


# ── TARGET 2 entry point, made callable (not dormant). Read an advisor-staged
# doc from disk and FALSIFY it BEFORE the agent acts. Invoked by the agent per
# the staging protocol, or from the CLI:
#   python3 -m background.naive_organ falsify docs/staging/SOME_DOC.md
def falsify_staged_doc(doc_path, *, invoke_fn: InvokeFn | None = None,
                       log_path: Path | None = None) -> dict | None:
    """Run a FALSIFY pass on an advisor-staged doc read from disk. Returns the
    log record (assumptions that must hold + conditions under which the plan
    fails) — the agent may cite it to push back on the advisor, and should."""
    p = Path(doc_path)
    text = p.read_text(encoding="utf-8")
    return falsify_advisor_doc(str(p), text, invoke_fn=invoke_fn, log_path=log_path)


def _main(argv: list[str]) -> int:
    """CLI so the organ is real and callable from a shell, not only importable.
      python3 -m background.naive_organ cycle            # run the SYSTEM organ once
      python3 -m background.naive_organ daemon-once      # one wall-clock tick (cron)
      python3 -m background.naive_organ daemon           # independent wall-clock loop
      python3 -m background.naive_organ falsify <path>   # FALSIFY a staged doc
      python3 -m background.naive_organ audit            # shared-failure-domain audit
    """
    if len(argv) >= 2 and argv[1] == "cycle":
        written = run_organ_cycle()
        print("naive organ cycle: {} new question(s) asked".format(len(written)))
        print("last cycle: " + last_cycle_path().read_text().strip())
        section = render_digest_section()
        if section:
            print("\n" + section)
        return 0
    # INDEPENDENT WALL CLOCK (director gap #1) — not wake-coupled to the publish
    # cycle. `daemon-once` is the cron-tick shape; `daemon` is the long-lived loop.
    if len(argv) >= 2 and argv[1] == "daemon-once":
        n = run_daemon(once=True)
        print("naive organ wall-clock tick: {} cycle(s) run".format(n))
        section = render_digest_section()
        if section:
            print("\n" + section)
        return 0
    if len(argv) >= 2 and argv[1] == "daemon":
        print("naive organ independent wall-clock daemon: poll every {}s "
              "(Ctrl-C to stop)".format(ORGAN_POLL_INTERVAL_SECONDS))
        run_daemon()
        return 0
    if len(argv) >= 3 and argv[1] == "falsify":
        rec = falsify_staged_doc(argv[2])
        print(json.dumps(rec, indent=1, sort_keys=True) if rec else "no record (debounced or empty)")
        return 0
    if len(argv) >= 2 and argv[1] == "audit":
        print(json.dumps(shared_failure_domain_audit(), indent=1, sort_keys=True))
        return 0
    print("usage: python3 -m background.naive_organ "
          "[cycle | daemon-once | daemon | falsify <doc_path> | audit]")
    return 1


if __name__ == "__main__":
    try:  # seat guard, FIRST act -- refuse to start on foreign soil (background/_seat.py)
        from background._seat import refuse_if_foreign
    except ModuleNotFoundError:  # launched as `python3 background/naive_organ.py`
        from _seat import refuse_if_foreign
    refuse_if_foreign("naive_organ")
    import sys
    sys.exit(_main(sys.argv))

"""Tests for background/model_tier.py — the per-draw model router (2026-08-12 tiering pilot).

The control being tested is unusual: it does not protect the tree, it protects the QUALITY of every
autonomous turn. Its failure mode is silent by nature — a Sonnet turn on work that needed Opus does
not go red, it goes shallow, and shallow only surfaces later as rework. So R15 applies with the
directions reversed from the usual: the thing that must be proven able to fail is CHEAPNESS. Every
test below that matters asserts some path lands on Opus.

The director's rule, which the whole file is shaped around:

    "Diagnosis, science, level moves and wall decisions stay Opus... If quality drops on
     anything, revert that class and say so — I'd rather spend the tokens than get shallower
     work."

Four properties are load-bearing, each with its own mutation:
  1. Reserved work is Opus, wherever it appears in the doorbell.
  2. A MIXED doorbell is Opus — the tier is the max over everything drawn, not the first match.
  3. An UNRECOGNISED doorbell is Opus — a rung added next month must cost tokens, not quality.
  4. A BROKEN OR EXPIRED PILOT CONFIG is Opus — the pilot cannot fail open into cheapness.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from background import model_tier as mt

from .test_a_lane_0_item_claimed_after_compose_is_not_dispatched_twice import (  # noqa: F401
    stores,
    turn,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
SUPERVISOR = REPO_ROOT / "background" / "supervisor.py"


@pytest.fixture
def live_config(tmp_path) -> Path:
    """A pilot config with every pilot class on and a window that has not closed."""
    p = tmp_path / "pilot.yaml"
    p.write_text(
        "version: 1\nstarts: '2026-08-12'\nends: '2099-01-01'\nclasses:\n"
        "  stale_gap_row: {enabled: true}\n"
        "  site_surface: {enabled: true}\n"
        "  receipt_archival: {enabled: true}\n"
    )
    return p


# --- 1. Reserved work is Opus ------------------------------------------------

@pytest.mark.parametrize("marker,cls", [(m, c) for m, c, _ in mt.RESERVED])
def test_every_reserved_marker_routes_to_opus(marker, cls, live_config):
    """Table-driven over the real RESERVED table, so a marker added later is covered with no test
    change. Mutation: move any row from RESERVED to PILOT and its case here goes red."""
    d = mt.classify(f"agenda+staging empty -- {marker} something something", config=live_config)
    assert d.model == mt.OPUS
    assert d.tier == "opus"
    assert cls in d.classes


def test_the_four_director_reserved_classes_are_all_represented():
    """The director named four classes by name. If a refactor drops one from the table entirely,
    every parametrised case above still passes (they iterate whatever the table holds) — so the
    named four are pinned separately. This is the anti-vacuity guard on the test above."""
    classes = {cls for _m, cls, _w in mt.RESERVED}
    for required in ("diagnosis", "science", "level_move", "wall"):
        assert required in classes, f"director-reserved class '{required}' is not in RESERVED"


def test_every_reserved_and_pilot_marker_is_actually_emitted_by_supervisor():
    """ANTI-TAUTOLOGY (R15): the markers must be substrings the draw ACTUALLY emits, not plausible
    strings someone typed. A rung reworded upstream would otherwise silently stop matching and its
    work would fall through to 'unclassified' — which is Opus today, so it would fail safe and
    invisibly, and an invisible right answer is one refactor away from being a wrong one.

    The content-matched wall markers are exempt: they match atom titles and doorbell prose, not rung
    text, and are deliberately broader than any one emission site.
    """
    # The map's steps are picked by the item store since the 1 Dec cut-over, so its doorbell line
    # is an emission site too.
    src = SUPERVISOR.read_text(encoding="utf-8") + (
        REPO_ROOT / "background" / "work_items.py").read_text(encoding="utf-8")
    content_matched = {"epistemic wall", "wall_crossing", "KNIFE", "[DIRECTOR-RULING]", "[STEER]"}
    for marker, _cls, _why in mt.RESERVED + mt.PILOT:
        if marker in content_matched:
            continue
        assert marker in src, (
            f"marker {marker!r} is not emitted anywhere in supervisor.py — the classifier is "
            "matching on a string the draw no longer produces"
        )


def test_a_wall_atom_is_opus_on_any_lane(live_config):
    """Wall decisions are matched on CONTENT, not on a rung: a crossing can ride in on any lane.

    The fixture is injected deliberately: without a LIVE pilot config the site_surface class could
    not reach Sonnet anyway, and the test would pass without exercising the wall marker at all.
    """
    d = mt.classify(
        "agenda+staging empty -- LANE 2 SITE (1 atom(s) -- build site/** in parallel): "
        "KNIFE3_wall_crossing_paydown -- cut the crossings that survive passes 1 and 2",
        config=live_config,
    )
    assert d.model == mt.OPUS
    assert "wall" in d.classes


# --- 2. A mixed doorbell is Opus ---------------------------------------------

def test_a_mixed_doorbell_is_opus_even_though_a_pilot_class_is_present(live_config):
    """THE CENTRAL SAFETY PROPERTY. The tick spawns ONE process for a doorbell that combines
    `primary; ALSO -- refill`, so the tier must be the MAXIMUM over everything drawn. This is the
    real shape of a live draw: receipts to archive AND a BUILD atom with a level move."""
    reason = (
        "unprocessed staging -- WORKER_REPORT_A_2026-08-10.md; ALSO -- "
        "next_item() picks atom-d31 -- docs/design/maturity_map.yaml#D31 [D31: level 0 -> 2]"
    )
    d = mt.classify(reason, config=live_config)
    assert d.model == mt.OPUS, "a pilot class in the draw let reserved work onto the cheaper tier"
    assert "level_move" in d.classes


def test_reserved_work_never_reaches_a_sonnet_prompt_in_either_order(live_config):
    """Mutation guard on 'first match wins'. A reserved DRAWN item is Opus. A reserved REACTIVE
    reason ahead of a cheap drawn item may go to Sonnet only if it is cut out of the prompt."""
    step = "next_item() picks atom-x -- docs/design/maturity_map.yaml#X [X: level 0 -> 2]"
    a = f"STALE-GAP-ROW self-refill (RUNG 4b): re-take rows; ALSO -- {step}"
    b = f"{step}; ALSO -- STALE-GAP-ROW self-refill (RUNG 4b): re-take rows"
    assert mt.classify(a, config=live_config).model == mt.OPUS
    d = mt.classify(b, config=live_config)
    assert d.model == mt.SONNET and "maturity_map.yaml#" not in d.prompt_reason


# --- 2b. The drawn item is graded apart from the reactive reasons (F1, 2026-10-23) -------------

#: The worker tick's real doorbell shape on 23 Oct: the HEAD-red register and staged findings
#: lead, and the drawn item follows `; ALSO -- ` (supervisor.find_work).
REACTIVE = ("HEAD_RED_REGISTER.md: 3 owed, longest-standing red has stood 5 consecutive census "
            "run(s) since 2026-10-10 (observed 2026-10-23); unprocessed staging -- "
            "SEAT_FINDING_THE_RETENTION_GUARD_2026-10-20.md, WORKER_FINDING_THE_ARREARS_2026-10-21.md")


def test_the_sonnet_branch_can_be_taken_on_a_real_worker_doorbell(live_config):
    """THE CONTROL F1 ASKED FOR, over the whole partition. Defect: every one of 250 worker
    doorbells was forced to Opus by the reactive reasons, so no drawn item could be graded
    routine. Mutation: make `classify` return `whole` unconditionally and the Sonnet leg reds;
    drop the reserved check on the drawn item and the Opus leg reds."""
    cheap = mt.classify(REACTIVE + "; ALSO -- STALE-GAP-ROW self-refill (RUNG 4b): re-take 2 rows",
                        config=live_config)
    dear = mt.classify(REACTIVE + "; ALSO -- self-refill from maturity map (dial-weighted): D31 -- x "
                       "(level 0->2)", config=live_config)
    assert cheap.model == mt.SONNET and dear.model == mt.OPUS
    assert cheap.prompt_reason == "STALE-GAP-ROW self-refill (RUNG 4b): re-take 2 rows"
    assert "finding_disposition" in cheap.why and "finding_disposition" in dear.classes
    assert not any(m in cheap.prompt_reason for m, _c, _w in mt.RESERVED)


def test_a_drawn_item_graded_alone_still_needs_its_class_enabled(tmp_path):
    """Grading apart widens what is LOOKED AT, never what is enabled: an expired pilot is Opus."""
    expired = tmp_path / "p.yaml"
    expired.write_text("ends: '2026-08-19'\nclasses:\n  stale_gap_row: {enabled: true}\n")
    d = mt.classify(REACTIVE + "; ALSO -- STALE-GAP-ROW self-refill (RUNG 4b): x", config=expired)
    assert d.model == mt.OPUS and d.prompt_reason == ""


def test_the_worker_tick_hands_a_sonnet_turn_only_the_drawn_item(monkeypatch):
    """Wiring. Mutation: compose the prompt from `reason` again and the reactive text reaches the
    cheaper turn."""
    import subprocess

    from background import worker_tick as wt
    d = mt.TierDecision(model=mt.SONNET, tier="sonnet", prompt_reason="THE DRAWN ITEM")
    seen = {}
    monkeypatch.setattr(wt, "_resolve_claude", lambda: "/bin/true")
    monkeypatch.setattr(wt, "choose_model", lambda reason: (mt.SONNET, d))
    monkeypatch.setattr(wt, "apply_advisor_trial", lambda model, decision: (model, None))
    monkeypatch.setattr(mt, "log_decision", lambda *a, **k: None)
    real = subprocess.Popen
    monkeypatch.setattr(subprocess, "Popen", lambda argv, **k: (
        seen.setdefault("argv", argv) if argv[0] == "/bin/true" else real(argv, **k)))
    wt.spawn_invocation("HEAD_RED_REGISTER.md: 3 owed; ALSO -- THE DRAWN ITEM")
    assert seen["argv"][-1].endswith("THE DRAWN ITEM") and "HEAD_RED_REGISTER" not in seen["argv"][-1]


# --- 2c. The P2 executor pilot (proposal section 6) --------------------------------------------

def _executor_config(tmp_path, **over):
    cfg = {"enabled": "true", "starts": "'2026-10-23'", "ends": "'2099-01-01'", "one_in": "4", **over}
    p = tmp_path / "executor.yaml"
    p.write_text("".join(f"{k}: {v}\n" for k, v in cfg.items()))
    return p


#: A real seat-executor doorbell shape (delivery_lane.doorbell's Lane 0 preamble).
LANE_0 = ("LANE 0 DELIVERY -- the delivery seat's own decision, drawn AHEAD of the dial-weighted "
          "lanes. WORK: tidy the explore page's captions WHY: the director asked")


def _ids_in(arm, config):
    return [i for i in (f"item-{n}" for n in range(200))
            if mt.executor_arm(LANE_0, i, config=config).arm == arm]


def test_every_executor_arm_can_be_taken(tmp_path):
    """The whole partition in one control: a guard that sent everything to Opus would pass every
    'refuses correctly' test. Mutation: return the control arm unconditionally and `sonnet` is
    empty; drop the reserved check and `reserved` is never produced."""
    live = _executor_config(tmp_path)
    arms = {mt.executor_arm(LANE_0, i, config=live).arm for i in (f"item-{n}" for n in range(40))}
    arms.add(mt.executor_arm(LANE_0 + " docs/design/maturity_map.yaml#X (level 1->2)", "item-0",
                             config=live).arm)
    arms.add(mt.executor_arm(LANE_0, "item-0", config=tmp_path / "absent.yaml").arm)
    assert arms == {"sonnet", "control", "reserved", "off"}
    share = len(_ids_in("sonnet", live)) / 200
    assert 0.15 < share < 0.35, share


def test_the_executor_sonnet_arm_is_the_named_model_and_reserved_beats_the_hash(tmp_path):
    live = _executor_config(tmp_path)
    sonnet_id = _ids_in("sonnet", live)[0]
    d = mt.executor_arm(LANE_0, sonnet_id, config=live)
    assert (d.model, d.tier, d.work_id) == ("claude-sonnet-5-5", "sonnet", sonnet_id)
    for marker, _cls, _why in mt.RESERVED:
        assert mt.executor_arm(LANE_0 + " " + marker, sonnet_id, config=live).model == mt.OPUS, marker


@pytest.mark.parametrize("over", [{"enabled": "false"}, {"ends": "'2026-10-22'"},
                                  {"starts": "'2099-01-01'"}, {"one_in": "1"}, {"one_in": "x"}])
def test_the_executor_pilot_fails_closed_toward_opus(tmp_path, over):
    live = _executor_config(tmp_path, **over)
    assert all(mt.executor_arm(LANE_0, f"item-{n}", config=live).model == mt.OPUS for n in range(40))


def test_the_committed_executor_pilot_declares_a_bounded_window():
    import yaml
    data = yaml.safe_load(mt.EXECUTOR_PILOT.read_text(encoding="utf-8"))
    assert len(str(data["starts"])) == len(str(data["ends"])) == 10 and data["starts"] <= data["ends"]
    assert isinstance(data["one_in"], int) and data["one_in"] >= 2


def test_the_seat_executor_runs_the_arm_and_cuts_rung_zero_from_a_sonnet_turn(tmp_path, monkeypatch):
    """Wiring. Mutation: run every turn on MODEL again, or keep rung zero in the Sonnet prompt."""
    from background import seat_executor as se
    live = _executor_config(tmp_path)
    monkeypatch.setattr(mt, "EXECUTOR_PILOT", live)
    monkeypatch.delenv("SE_EXECUTOR_MODEL", raising=False)
    sonnet_id, control_id = _ids_in("sonnet", live)[0], _ids_in("control", live)[0]
    assert se.choose_model({"id": sonnet_id}, LANE_0)[0] == mt.SONNET
    assert se.choose_model({"id": control_id}, LANE_0)[0] == mt.OPUS
    monkeypatch.setenv("SE_EXECUTOR_MODEL", "claude-opus-5-5")
    assert se.choose_model({"id": sonnet_id}, LANE_0) == (se.MODEL, None)
    import background.advisor_channel as ac
    monkeypatch.setattr(ac, "prefix", lambda *a, **k: "RUNG ZERO TEXT\n\n")
    assert "RUNG ZERO TEXT" not in se.build_prompt({}, bell=LANE_0, rung_zero=False)
    assert "RUNG ZERO TEXT" in se.build_prompt({}, bell=LANE_0)


def test_staging_with_one_finding_among_many_receipts_is_opus(live_config):
    """The staging segment is a LIST, so it is parsed, not substring-matched. Nine receipts and one
    finding is judgment work: 'contains a receipt' must never be mistaken for 'is only receipts'."""
    receipts = ", ".join(f"WORKER_REPORT_R{i}_2026-08-10.md" for i in range(9))
    reason = f"unprocessed staging -- {receipts}, WORKER_FINDING_SOMETHING_2026-08-11.md"
    d = mt.classify(reason, config=live_config)
    assert d.model == mt.OPUS
    assert "finding_disposition" in d.classes


# --- 3. The pilot classes DO reach Sonnet when clean --------------------------
#
# Without these the file would pass with a classifier hard-wired to return Opus — the tautology
# that makes every safety assertion above meaningless.

def test_a_clean_stale_gap_draw_reaches_sonnet(live_config):
    d = mt.classify(
        "agenda+staging empty -- STALE-GAP-ROW self-refill (RUNG 4b): 3 published coupled-gap "
        "measurement(s) were taken by code that has since changed. Re-take them.",
        config=live_config,
    )
    assert d.model == mt.SONNET
    assert d.tier == "sonnet"
    assert d.classes == ["stale_gap_row"]
    assert d.is_pilot


def test_a_clean_site_lane_draw_reaches_sonnet(live_config):
    d = mt.classify(
        "agenda+staging empty -- self-refill from maturity map -- THREE-LANE draw || "
        "LANE 2 SITE (1 atom(s) -- build site/** in parallel; pixel-verify each per R11): "
        "SITE_V5_surface_3 -- the tariff comparison page (lane=SITE, level 0->2)",
        config=live_config,
    )
    assert d.model == mt.SONNET
    assert d.classes == ["site_surface"]


def test_the_staging_list_is_cut_correctly_when_a_mint_instruction_is_appended(live_config):
    """`find_work` appends '; <name>.md: MINT one atom per named deliverable...' when a ruling is
    among the staged docs. If the parse swallowed that prose it would land inside the last filename
    and the draw would read as judgment work — the right ANSWER by accident, off a wrong parse.
    Here the appended item is a ruling, so Opus is correct on the merits, and the classes must say
    so: `finding_disposition`, not a mangled receipt list."""
    reason = ("unprocessed staging -- WORKER_REPORT_A_2026-08-10.md, "
              "DIRECTOR_RULING_X_2026-08-12.md; DIRECTOR_RULING_X_2026-08-12.md: MINT one atom "
              "per named deliverable from its WORK THIS CREATES block [(1) a thing]")
    d = mt.classify(reason, config=live_config)
    assert d.model == mt.OPUS
    assert "finding_disposition" in d.classes


def test_receipts_survive_a_trailing_also_clause(live_config):
    """The other append: a receipts-only staging list plus an ALSO refill. The refill decides the
    tier (here a stale-gap row, also a pilot class), and the receipt list must still parse clean."""
    reason = ("unprocessed staging -- WORKER_REPORT_A_2026-08-10.md, run_complete_20260812T09.md"
              "; ALSO -- STALE-GAP-ROW self-refill (RUNG 4b): re-take 2 rows")
    d = mt.classify(reason, config=live_config)
    assert d.model == mt.SONNET
    assert d.classes == ["receipt_archival", "stale_gap_row"]


def test_a_receipts_only_staging_draw_reaches_sonnet(live_config):
    d = mt.classify(
        "unprocessed staging -- WORKER_REPORT_A_2026-08-10.md, WORKER_RECEIPT_B_2026-08-10.md, "
        "run_complete_20260812T090000.md",
        config=live_config,
    )
    assert d.model == mt.SONNET
    assert d.classes == ["receipt_archival"]


# --- 4. Everything unknown, broken or expired is Opus -------------------------

def test_an_unknown_doorbell_is_opus(live_config):
    """A draw rung added next month is unclassified here. Unclassified must cost tokens."""
    d = mt.classify("RUNG 99 SOMETHING-NEW self-refill: do the new thing", config=live_config)
    assert d.model == mt.OPUS
    assert d.classes == ["unclassified"]


@pytest.mark.parametrize("body", [
    "",                                                        # empty file
    "not: a: valid: yaml: [",                                  # malformed
    "- just\n- a\n- list\n",                                   # right YAML, wrong shape
    "version: 1\nclasses: {stale_gap_row: {enabled: true}}\n",  # NO `ends` -> no window
    "version: 1\nends: '2026-08-19'\nclasses: not-a-mapping\n",
])
def test_a_broken_pilot_config_is_opus(tmp_path, body):
    """FAIL-CLOSED TOWARD OPUS. Each of these is a way the pilot's own configuration can be wrong;
    none of them may make work cheaper."""
    p = tmp_path / "broken.yaml"
    p.write_text(body)
    d = mt.classify("STALE-GAP-ROW self-refill (RUNG 4b): re-take rows", config=p)
    assert d.model == mt.OPUS


def test_a_missing_pilot_config_is_opus(tmp_path):
    d = mt.classify("STALE-GAP-ROW self-refill (RUNG 4b): re-take rows",
                    config=tmp_path / "does-not-exist.yaml")
    assert d.model == mt.OPUS


def test_the_window_closes_the_pilot_with_no_edit(tmp_path):
    """"A defined period" is only defined if something ends it. Same config, two dates."""
    p = tmp_path / "pilot.yaml"
    p.write_text("version: 1\nstarts: '2026-08-12'\nends: '2026-08-19'\n"
                 "classes:\n  stale_gap_row: {enabled: true}\n")
    reason = "STALE-GAP-ROW self-refill (RUNG 4b): re-take rows"
    assert mt.classify(reason, config=p, today="2026-08-19").model == mt.SONNET  # last day: open
    assert mt.classify(reason, config=p, today="2026-08-20").model == mt.OPUS    # day after: shut


def test_disabling_one_class_reverts_only_that_class(tmp_path):
    """The director asked for per-class revert. Turning site_surface off must not disturb the rest."""
    p = tmp_path / "pilot.yaml"
    p.write_text("version: 1\nends: '2099-01-01'\nclasses:\n"
                 "  stale_gap_row: {enabled: true}\n  site_surface: {enabled: false}\n")
    assert mt.classify("STALE-GAP-ROW self-refill (RUNG 4b): x", config=p).model == mt.SONNET
    site = mt.classify("LANE 2 SITE (1 atom(s)): x", config=p)
    assert site.model == mt.OPUS
    assert "not enabled" in site.why


def test_the_live_pilot_config_parses_and_declares_only_real_pilot_classes():
    """The committed config must name classes the classifier can actually reach. A typo here would
    silently do nothing — a pilot that looks live and is not is worse than no pilot, because the
    measurement would report Opus results as Sonnet's."""
    import yaml
    data = yaml.safe_load(mt.PILOT_CONFIG.read_text(encoding="utf-8"))
    known = {cls for _m, cls, _w in mt.PILOT} | {"receipt_archival"}
    for name in (data.get("classes") or {}):
        assert name in known, f"pilot config enables '{name}', which no marker can produce"
    assert len(str(data.get("ends") or "")) == 10, "the pilot must declare a closing date"


# --- The tick actually uses it ------------------------------------------------

def test_worker_tick_chooses_the_model_from_the_draw():
    """Wiring. Mutation: revert worker_tick to the pinned `MODEL` constant and this goes red."""
    from background import worker_tick
    model, decision = worker_tick.choose_model(
        "agenda+staging empty -- next_item() picks atom-d31 -- docs/design/maturity_map.yaml#D31"
    )
    assert model == mt.OPUS
    assert decision is not None and "level_move" in decision.classes


def test_worker_tick_falls_back_to_opus_when_the_classifier_raises(monkeypatch):
    """A tiering bug must be able to cost tokens and must not be able to cost quality."""
    import background.model_tier
    from background import worker_tick

    def boom(*a, **k):
        raise RuntimeError("classifier exploded")

    monkeypatch.setattr(background.model_tier, "classify", boom)
    model, decision = worker_tick.choose_model("STALE-GAP-ROW self-refill (RUNG 4b): x")
    assert model == worker_tick.MODEL == mt.OPUS
    assert decision is None


# --- The measurement record ---------------------------------------------------

def test_log_decision_writes_an_attributable_line(tmp_path):
    d = mt.classify("STALE-GAP-ROW self-refill (RUNG 4b): re-take rows",
                    config=tmp_path / "none.yaml")
    out = tmp_path / "tier.jsonl"
    mt.log_decision(d, "STALE-GAP-ROW self-refill (RUNG 4b): re-take rows", path=out, now=1.0)
    entry = json.loads(out.read_text().strip())
    assert entry["model"] == mt.OPUS
    assert entry["tier"] == "opus"
    assert entry["reason_sha"] and entry["reason_head"].startswith("STALE-GAP-ROW")
    assert entry["ts"] == 1.0


def test_log_decision_never_raises_on_an_unwritable_path(tmp_path):
    """Measurement must not be able to wedge the tick."""
    d = mt.classify("anything", config=tmp_path / "none.yaml")
    mt.log_decision(d, "anything", path=Path("/proc/definitely/not/writable/x.jsonl"))


def _trial(tmp_path, **over):
    cfg = {"enabled": True, "starts": "2026-10-12", "ends": "2026-10-19",
           "main": "claude-sonnet-5", "advisor": "claude-opus-5-5", **over}
    p = tmp_path / "advisor_trial.yaml"
    p.write_text("\n".join(f"{k}: {json.dumps(v)}" for k, v in cfg.items()))
    return p


def test_the_advisor_trial_is_live_only_inside_its_window_and_never_wider_than_seven_days(tmp_path):
    """The rare branch first: inside the window the trial CAN be taken. Then every way it must lapse."""
    live = ("claude-sonnet-5", "claude-opus-5-5")
    assert mt.advisor_trial(_trial(tmp_path), today="2026-10-15") == live
    assert mt.advisor_trial(_trial(tmp_path), today="2026-10-19") == live
    assert mt.advisor_trial(_trial(tmp_path), today="2026-10-20") is None
    assert mt.advisor_trial(_trial(tmp_path), today="2026-10-11") is None
    assert mt.advisor_trial(_trial(tmp_path, ends="2026-10-20"), today="2026-10-15") is None
    assert mt.advisor_trial(_trial(tmp_path, enabled=False), today="2026-10-15") is None
    assert mt.advisor_trial(_trial(tmp_path, advisor=""), today="2026-10-15") is None
    assert mt.advisor_trial(tmp_path / "missing.yaml", today="2026-10-15") is None


def test_the_committed_advisor_trial_names_models_the_burn_tool_can_price():
    import yaml

    from tools.tick_burn_rate import PRICE
    data = yaml.safe_load(mt.ADVISOR_TRIAL.read_text())
    assert data["main"] in PRICE and data["advisor"] in PRICE, data


def test_run_once_spawns_the_arms_model_and_no_rung_zero_on_the_sonnet_arm(turn, monkeypatch):  # noqa: F811
    """Wiring through the real `run_once`, both arms. Mutation: pass `rung_zero=True` again, or
    spawn on MODEL again, and the Sonnet leg reds; the control leg proves rung zero still reaches
    an Opus turn."""
    import background.advisor_channel as ac
    from background import seat_executor as se
    _during_build, sessions = turn
    monkeypatch.setattr(ac, "prefix", lambda *a, **k: "RUNG ZERO TEXT\n\n")
    monkeypatch.setattr(mt, "log_decision", lambda *a, **k: None)
    for arm, model in (("sonnet", mt.SONNET), ("control", mt.OPUS)):
        d = mt.TierDecision(model=model, tier="sonnet" if arm == "sonnet" else "opus", arm=arm)
        monkeypatch.setattr(se, "choose_model", lambda item, bell, _d=d: (_d.model, _d))
        sessions.clear()
        se.run_once()
        cmd = sessions[0]
        assert cmd[cmd.index("--model") + 1] == model
        assert ("RUNG ZERO TEXT" in cmd[-1]) is (arm == "control"), arm

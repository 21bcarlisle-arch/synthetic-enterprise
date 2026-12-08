"""The one work system's store and pick (background/work_items.py), against decision map D2 and D6.

Each property comes from the decision map, not from reading the implementation.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import pytest

from background import work_items as wi

NOW = datetime(2026, 11, 20, 12, 0, tzinfo=timezone.utc)
SHARES = {"correctness": 0.42, "supplier_feature": 0.18, "world_feature": 0.15,
          "harness": 0.15, "knowledge": 0.10}


def item(id_, **kw):
    base = {"id": id_, "title": id_, "lane": "supplier", "kind": "correctness",
            "class": "standard", "severity": "LATENT", "source": "finding",
            "evidence": [f"docs/staging/{id_}.md"], "decider": "machine", "state": "open",
            "opened_at": "2026-11-01T00:00:00+00:00", "blocked_by": []}
    base.update(kw)
    return base


def test_the_shape_refuses_each_missing_field_and_each_state_without_its_reason():
    assert wi.validate(item("a")) == []
    for field in wi.REQUIRED:
        assert f"missing {field}" in wi.validate({**item("a"), field: None})
    assert wi.validate(item("a", state="done"))
    assert wi.validate(item("a", state="parked"))
    assert wi.validate(item("a", state="obsolete"))
    assert wi.validate(item("a", state="chosen"))
    assert wi.validate(item("a", **{"class": "dated"}))
    assert wi.validate(item("Not_A_Slug"))


def test_an_item_round_trips_through_its_file(tmp_path):
    original = item("round-trip", parked=None, director_rank=3)
    path = wi.write_item(original, tmp_path)
    assert path.name == "round-trip.yaml"
    assert wi.read_item(path) == original
    with pytest.raises(ValueError, match="refused"):
        wi.write_item(item("bad", lane="neither"), tmp_path)


def test_every_branch_of_the_pick_can_be_taken():
    """The partition control: a pick that only ever rests, or only ever expedites, fails here."""
    expedite = wi.next_item([item("x", **{"class": "stop_the_line"}), item("y")], SHARES, now=NOW)
    ranked = wi.next_item([item("y")], SHARES, now=NOW)
    rest = wi.next_item([item("y", state="done", done_evidence="abc")], SHARES, now=NOW)
    wip = wi.next_item([item("y", state="chosen", chosen_by="s")], SHARES, now=NOW, wip_limit=1)
    assert expedite.item["id"] == "x" and expedite.reason.startswith("stop the line")
    assert ranked.item["id"] == "y" and ranked.reason.startswith("row correctness")
    assert rest.item is None and rest.reason.startswith("rest")
    assert wip.item is None and wip.reason.startswith("WIP limit")


def test_stop_the_line_holds_wip_one_and_lets_the_rows_run_beside_it():
    items = [item("running", **{"class": "stop_the_line"}, state="chosen", chosen_by="s"),
             item("waiting", **{"class": "stop_the_line"}), item("ordinary")]
    assert wi.next_item(items, SHARES, now=NOW).item["id"] == "ordinary"


def test_a_blocking_item_stops_feature_work_in_its_own_lane_only():
    items = [item("blocker", severity="BLOCKING", state="chosen", chosen_by="s"),
             item("supplier-feature", kind="feature"),
             item("world-feature", kind="feature", lane="world")]
    assert wi.next_item(items, SHARES, now=NOW).item["id"] == "world-feature"


def test_the_row_furthest_below_its_share_is_drawn():
    landed = [item(f"c{n}", state="done", done_evidence="x", closed_at="2026-11-18T00:00:00+00:00")
              for n in range(5)]
    waiting = [item("more-correctness"), item("a-feature", kind="feature")]
    # Nothing landed: correctness is the largest share, so furthest below.
    assert wi.next_item(waiting, SHARES, now=NOW).item["id"] == "more-correctness"
    # Five correctness items landed this week and nothing else: correctness is over its share.
    assert wi.next_item(landed + waiting, SHARES, now=NOW).item["id"] == "a-feature"
    # Landings from last week do not count against this week's share.
    old = [{**i, "closed_at": "2026-11-10T00:00:00+00:00"} for i in landed]
    assert wi.next_item(old + waiting, SHARES, now=NOW).item["id"] == "more-correctness"


def test_within_a_row_his_rank_then_date_then_severity_then_age():
    young_blocking = item("young-blocking", severity="BLOCKING", opened_at="2026-11-19T00:00:00+00:00")
    old_latent = item("old-latent", opened_at="2026-10-01T00:00:00+00:00")
    ranked = item("ranked", severity="RECORDED", director_rank=1)
    dated = item("dated", severity="RECORDED", **{"class": "dated"}, due="2026-11-21")
    assert wi.next_item([old_latent, young_blocking], SHARES, now=NOW).item["id"] == "young-blocking"
    assert wi.next_item([old_latent, item("older", opened_at="2026-09-01T00:00:00+00:00")],
                        SHARES, now=NOW).item["id"] == "older"
    assert wi.next_item([young_blocking, dated], SHARES, now=NOW).item["id"] == "dated"
    assert wi.next_item([young_blocking, dated, ranked], SHARES, now=NOW).item["id"] == "ranked"


def test_eligibility_parked_blocked_and_his_items():
    reopened = item("reopened", state="parked", parked={"reason": "r", "revisit": "2026-11-19"})
    still_parked = item("still", state="parked", parked={"reason": "r", "revisit": "2026-12-01"})
    blocked = item("blocked", blocked_by=["prereq"])
    his = item("his", decider="director")
    assert wi.next_item([still_parked, blocked, his], SHARES, now=NOW).item is None
    assert wi.next_item([still_parked, reopened], SHARES, now=NOW).item["id"] == "reopened"
    done_prereq = item("prereq", state="done", done_evidence="x")
    assert wi.next_item([blocked, done_prereq], SHARES, now=NOW).item["id"] == "blocked"


def test_a_row_missing_from_the_share_table_is_refused_by_name():
    pick = wi.next_item([item("k", kind="knowledge")], {"correctness": 1.0}, now=NOW)
    assert pick.item is None and "knowledge" in pick.reason


FINDING = """**Severity:** {sev} · **Lane:** {lane} · **Epoch:** unassigned · **Atom:** `{atom}`

# {title}

body
"""


def _staging(tmp_path, docs):
    root = tmp_path / "docs" / "staging"
    root.mkdir(parents=True)
    for name, text in docs.items():
        (root / name).write_text(text, encoding="utf-8")
    return root


def test_each_classified_finding_becomes_one_item_and_the_rest_are_refused_by_name(tmp_path):
    root = _staging(tmp_path, {
        "SEAT_FINDING_A_WORLD_THING_2026-11-18.md":
            FINDING.format(sev="BLOCKING", lane="W2_customer_generator", atom="W2_30_x", title="World"),
        "SEAT_FINDING_A_HARNESS_THING_2026-11-19.md":
            FINDING.format(sev="LATENT", lane="H_harness", atom="unminted", title="Harness"),
        "SEAT_FINDING_NO_HEADER_2026-11-19.md": "# nothing\n",
        "run_complete_123.md": "doorbell",
    })
    items, refused = wi.items_from_staging(root)
    by_id = {i["id"]: i for i in items}
    assert set(by_id) == {"seat-finding-a-world-thing", "seat-finding-a-harness-thing"}
    world = by_id["seat-finding-a-world-thing"]
    assert (world["lane"], world["kind"], world["severity"], world["atom"]) == (
        "world", "correctness", "BLOCKING", "W2_30_x")
    assert world["evidence"] == ["docs/staging/SEAT_FINDING_A_WORLD_THING_2026-11-18.md"]
    assert world["opened_at"].startswith("2026-11-18")
    harness = by_id["seat-finding-a-harness-thing"]
    assert (harness["lane"], harness["kind"], harness["atom"]) == ("building", "harness", None)
    assert all(wi.validate(i) == [] for i in items)
    assert len(refused) == 1 and "SEAT_FINDING_NO_HEADER" in refused[0]


def test_every_finding_lane_has_a_side():
    from background.finding_severity import LANES
    assert set(LANES) == set(wi.FINDING_LANE_TO_SIDE)
    assert set(wi.FINDING_LANE_TO_SIDE.values()) <= set(wi.LANES)


def test_a_written_item_shadows_the_derived_one(tmp_path):
    root = _staging(tmp_path, {"SEAT_FINDING_X_2026-11-18.md":
                               FINDING.format(sev="LATENT", lane="D_billing_metering", atom="unminted",
                                              title="X")})
    items_dir = tmp_path / "items"
    wi.write_item(item("seat-finding-x", state="obsolete", obsolete="fixed elsewhere",
                       evidence=["docs/staging/SEAT_FINDING_X_2026-11-18.md"]), items_dir)
    merged = wi.all_items(root, items_dir)
    assert [i["state"] for i in merged] == ["obsolete"]


def test_shadow_logs_beside_the_ladder_and_off_logs_nothing(tmp_path):
    root = _staging(tmp_path, {"SEAT_FINDING_X_2026-11-18.md":
                               FINDING.format(sev="LATENT", lane="D_billing_metering", atom="unminted",
                                              title="X")})
    flag = tmp_path / "cutover.yaml"
    log = tmp_path / "shadow.jsonl"
    common = dict(log_path=log, cutover_path=flag, staging_root=root,
                  priority_path=wi.PRIORITY_ORDER, items_dir=tmp_path / "items", now=NOW)

    flag.write_text("staging_findings: off\n")
    assert wi.shadow_record("ladder", **common) is None and not log.exists()
    flag.write_text("staging_findings: nonsense\nmaturity_map: off\n")  # unknown reads off
    assert wi.shadow_record("ladder", **common) is None

    flag.write_text("staging_findings: shadow\n")
    rec = wi.shadow_record("drew SEAT_FINDING_X_2026-11-18.md", **common)
    assert rec["pick"] == "seat-finding-x" and rec["ladder_names_pick"] is True
    assert rec["ladder_names_any_finding"] is True
    rec = wi.shadow_record("drew something else", **common)
    assert rec["ladder_names_pick"] is False and rec["ladder_names_any_finding"] is False
    assert [json.loads(line)["pick"] for line in log.read_text().splitlines()] == ["seat-finding-x"] * 2
    report = wi.compare(log)
    assert "the ladder named the new pick's document in 1 of 2" in report
    assert "the ladder named any staging finding in 1 of 2" in report
    assert "the share deficit was INERT in 2 of 2" in report


def test_compare_names_an_inert_deficit_only_when_no_item_was_done(tmp_path):
    log = tmp_path / "shadow.jsonl"
    rows = [{"pick": "a", "ladder_names_pick": False, "deficit_inert": True},
            {"pick": "a", "ladder_names_pick": False, "deficit_inert": False},
            {"pick": "a", "ladder_names_pick": False}]
    log.write_text("".join(json.dumps({"at": "t", **r}) + "\n" for r in rows))
    report = wi.compare(log)
    assert "the share deficit was INERT in 1 of 2" in report
    assert "1 row(s) predate the deficit_inert field" in report
    log.write_text(json.dumps({"at": "t", **rows[1]}) + "\n")
    assert "INERT" not in wi.compare(log)
    done = item("d", state="done", done_evidence="abc", closed_at=NOW.isoformat())
    assert wi.next_item([item("y")], SHARES, now=NOW).landed_total == 0
    assert wi.next_item([item("y"), done], SHARES, now=NOW).landed_total == 1


def test_the_live_share_table_covers_every_row_and_sums_to_one():
    shares = wi.load_shares()
    assert set(shares) == {"correctness", "supplier_feature", "world_feature", "harness", "knowledge"}
    assert abs(sum(shares.values()) - 1.0) < 1e-9


def test_the_supervisor_draw_is_shadowed_and_a_failing_shadow_never_changes_it(monkeypatch):
    from background import supervisor
    seen = []
    monkeypatch.setattr(supervisor, "_self_refill_draw_unshadowed", lambda: "the ladder's draw")
    monkeypatch.setattr(wi, "shadow_record", lambda drawn: seen.append(drawn))
    assert supervisor._self_refill_draw() == "the ladder's draw"
    assert seen == ["the ladder's draw"]

    def boom(drawn):
        raise RuntimeError("shadow broke")
    monkeypatch.setattr(wi, "shadow_record", boom)
    assert supervisor._self_refill_draw() == "the ladder's draw"


def test_a_test_process_cannot_write_the_live_shadow_log(tmp_path):
    from background.live_ledger_guard import LiveLedgerWriteUnderTest
    flag = tmp_path / "cutover.yaml"
    flag.write_text("staging_findings: shadow\n")
    with pytest.raises(LiveLedgerWriteUnderTest):
        wi.shadow_record("ladder", cutover_path=flag)


def _share_table(tmp_path, body):
    path = tmp_path / "priority_order.yaml"
    path.write_text(body)
    return path


def test_a_share_table_refuses_a_row_at_zero(tmp_path):
    """Defect named: a lane switched off by a share of zero, which the 21 Nov ruling forbids."""
    path = _share_table(tmp_path, "weekly_split:\n  floor: 5\n  shares: {correctness: 60, harness: 40, knowledge: 0}\n")
    with pytest.raises(ValueError, match="knowledge=0"):
        wi.load_shares(path)


def test_a_share_table_refuses_a_row_below_its_floor_and_a_table_with_no_floor(tmp_path):
    """Defect named: a floor that is stated but not enforced, or silently absent."""
    below = _share_table(tmp_path, "weekly_split:\n  floor: 5\n  shares: {correctness: 97, knowledge: 3}\n")
    with pytest.raises(ValueError, match="below the 5.0% floor"):
        wi.load_shares(below)
    none = _share_table(tmp_path, "weekly_split:\n  shares: {correctness: 90, knowledge: 10}\n")
    with pytest.raises(ValueError, match="states no floor"):
        wi.load_shares(none)
    ok = _share_table(tmp_path, "weekly_split:\n  floor: 5\n  shares: {correctness: 95, knowledge: 5}\n")
    assert wi.load_shares(ok) == {"correctness": 0.95, "knowledge": 0.05}


def _atom(aid, lane, cur=1, tgt=3, dial=50, **kw):
    return {"id": aid, "lane": lane, "level_current": cur, "level_target": tgt,
            "dial_inherited": dial, "loop_stage": "build", **kw}


def test_each_gapped_atom_becomes_one_dial_free_step_in_its_share_row():
    """Defect named: the retired dial leaking back into the pick through the atom source, or an
    unassessed/finished atom being drawn as work."""
    atoms = [_atom("W2_a", "W2_customer_generator"), _atom("H_b", "H_harness", dial=5),
             _atom("C_c", "C_customer_ops", depends_on=["W2_a"], blocked_on=["not_an_atom"]),
             _atom("D_done", "D_billing_metering", cur=3, tgt=3),
             _atom("D_null", "D_billing_metering", cur=None)]
    items, refused = wi.items_from_maturity_map(atoms)
    by_atom = {i["atom"]: i for i in items}
    assert set(by_atom) == {"W2_a", "H_b", "C_c"} and refused == []
    assert {a: wi.share_row(i) for a, i in by_atom.items()} == {
        "W2_a": "world_feature", "H_b": "harness", "C_c": "supplier_feature"}
    assert by_atom["C_c"]["blocked_by"] == ["atom-w2-a"]
    assert all(wi.validate(i) == [] for i in items)
    assert not any("dial" in k for i in items for k in i)
    # Two steps in one row that differ only by dial: the low-dial one comes first by id, so a pick
    # that still saw the dial would choose W2_a.
    low, high = wi.items_from_maturity_map([_atom("W2_0", "W2_customer_generator", dial=5),
                                            _atom("W2_a", "W2_customer_generator", dial=50)])[0]
    assert wi.next_item([high, low], {"world_feature": 1.0}).item["atom"] == "W2_0"


def test_the_map_flag_feeds_atom_steps_into_the_shadow_and_off_feeds_none(tmp_path):
    root = _staging(tmp_path, {})
    flag = tmp_path / "cutover.yaml"
    log = tmp_path / "shadow.jsonl"
    atoms = [_atom("W2_a", "W2_customer_generator")]
    common = dict(log_path=log, cutover_path=flag, staging_root=root,
                  priority_path=wi.PRIORITY_ORDER, items_dir=tmp_path / "items", now=NOW)
    flag.write_text("staging_findings: shadow\n")
    rec = wi.shadow_record("W2_a -- x (dial=50)", **common)
    assert rec["pick"] is None and rec["ladder_names_any_atom"] is None

    rec = wi.shadow_record("W2_a -- x (dial=50)", atoms=atoms, **common)
    assert (rec["pick"], rec["pick_source"]) == ("atom-w2-a", "atom_step")
    assert rec["ladder_names_pick"] is True and rec["ladder_names_any_atom"] is True
    rec = wi.shadow_record("H_zz -- y", atoms=atoms, **common)
    assert rec["ladder_names_pick"] is False and rec["ladder_names_any_atom"] is False
    assert "the ladder drew a map atom in 1 of 2" in wi.compare(log)


def test_the_live_cutover_file_reads_a_known_mode_and_the_live_map_maps_whole():
    assert wi.cutover_mode(source="maturity_map") in wi.CUTOVER_MODES
    items, refused = wi.items_from_maturity_map(wi._live_atoms())
    assert refused == [] and all(wi.validate(i) == [] for i in items)
    assert {wi.share_row(i) for i in items} <= set(wi.load_shares())


# ---------------------------------------------------------------------------------------------
# Cut-over (D9 step 3): staging_findings `on`
# ---------------------------------------------------------------------------------------------

def test_a_bare_on_in_the_flag_file_reads_on_not_off(tmp_path):
    """YAML 1.1 reads a bare `on` as True; the flag must still mean on."""
    flag = tmp_path / "cutover.yaml"
    for text, mode in (("staging_findings: on\n", "on"), ('staging_findings: "on"\n', "on"),
                       ("staging_findings: off\n", "off"), ("staging_findings: shadow\n", "shadow")):
        flag.write_text(text)
        assert wi.cutover_mode(flag) == mode, text


def _blocking_root(tmp_path):
    return _staging(tmp_path, {
        "WORKER_FINDING_B_2026-11-21.md":
            FINDING.format(sev="BLOCKING", lane="B_commercial", atom="unminted", title="B"),
        "WORKER_FINDING_L_2026-11-20.md":
            FINDING.format(sev="LATENT", lane="D_billing_metering", atom="unminted", title="L"),
    })


def test_state_is_the_stores_and_content_is_the_documents(tmp_path):
    """The partition: an open item blocks, a closed one does not though its document still says
    BLOCKING, a document moved to a room still blocks while its item is open, and a regraded
    header reaches the item."""
    root = _blocking_root(tmp_path)
    items_dir = tmp_path / "items"
    for i in wi.items_from_staging(root)[0]:
        wi.write_item(i, items_dir)
    by_lane = wi.blocking_findings_by_lane(wi.all_items(root, items_dir))
    assert set(by_lane) == {"B_commercial"}

    (root / "done").mkdir()
    (root / "WORKER_FINDING_B_2026-11-21.md").rename(root / "done" / "WORKER_FINDING_B_2026-11-21.md")
    moved = {i["id"]: i for i in wi.all_items(root, items_dir)}["worker-finding-b"]
    assert moved["evidence"] == ["docs/staging/done/WORKER_FINDING_B_2026-11-21.md"]
    assert set(wi.blocking_findings_by_lane(wi.all_items(root, items_dir))) == {"B_commercial"}

    wi.transition("worker-finding-b", "done", evidence="abc123", items_dir=items_dir,
                  staging_root=root, now=NOW)
    assert wi.blocking_findings_by_lane(wi.all_items(root, items_dir)) == {}

    (root / "WORKER_FINDING_L_2026-11-20.md").write_text(
        FINDING.format(sev="BLOCKING", lane="D_billing_metering", atom="unminted", title="L"))
    assert set(wi.blocking_findings_by_lane(wi.all_items(root, items_dir))) == {"D_billing_metering"}


def test_a_finding_filed_after_the_migration_is_an_item_before_anyone_writes_it(tmp_path):
    root = _blocking_root(tmp_path)
    items_dir = tmp_path / "items"
    wi.write_item(wi.items_from_staging(root)[0][0], items_dir)
    ids = {i["id"]: i["state"] for i in wi.all_items(root, items_dir)}
    assert ids == {"worker-finding-b": "open", "worker-finding-l": "open"}
    path = wi.transition("worker-finding-l", "parked", revisit="2026-12-01", reason="waits on X",
                         items_dir=items_dir, staging_root=root, now=NOW)
    assert wi.read_item(path)["state"] == "parked"


def test_a_refiled_finding_whose_name_is_closed_gets_its_own_item(tmp_path):
    root = _blocking_root(tmp_path)
    items_dir = tmp_path / "items"
    for i in wi.items_from_staging(root)[0]:
        wi.write_item(i, items_dir)
    wi.transition("worker-finding-l", "obsolete", reason="overtaken", items_dir=items_dir,
                  staging_root=root, now=NOW)
    (root / "done").mkdir()
    (root / "WORKER_FINDING_L_2026-11-20.md").rename(root / "done" / "WORKER_FINDING_L_2026-11-20.md")
    (root / "WORKER_FINDING_L_2026-11-25.md").write_text(
        FINDING.format(sev="LATENT", lane="D_billing_metering", atom="unminted", title="L again"))
    states = {i["id"]: i["state"] for i in wi.all_items(root, items_dir)}
    assert states["worker-finding-l"] == "obsolete"
    assert states["worker-finding-l-2026-11-25"] == "open"


def test_the_doorbell_names_the_pick_and_the_verb_that_closes_it(tmp_path):
    root = _blocking_root(tmp_path)
    clause = wi.doorbell_clause(wi.all_items(root, tmp_path / "items"), SHARES, now=NOW)
    assert "2 open (1 BLOCKING, 1 LATENT, 0 RECORDED)" in clause
    assert "next_item() picks worker-finding-b" in clause and "--done worker-finding-b" in clause
    rest = wi.doorbell_clause([], SHARES, now=NOW)
    assert "0 open" in rest and "rest" in rest


def test_items_are_written_only_when_the_flag_is_on(monkeypatch, capsys):
    written = []
    monkeypatch.setattr(wi, "write_item", lambda item, *a, **k: written.append(item["id"]))
    monkeypatch.setattr(wi, "stored_items", lambda *a, **k: [])
    for mode in ("shadow", "off"):
        monkeypatch.setattr(wi, "cutover_mode", lambda *a, m=mode, **k: m)
        assert wi.main(["--migrate", "--write"]) == 2
        assert "refused" in capsys.readouterr().err
    assert written == []
    monkeypatch.setattr(wi, "cutover_mode", lambda *a, **k: "on")
    assert wi.main(["--migrate", "--write"]) == 0
    assert written  # the branch that writes can be taken


def test_the_live_findings_are_on_and_every_root_finding_is_one_valid_item():
    """Keyed to the property, not to a count: after cut-over the live flag is on and every
    classified finding in the root is exactly one valid item in the store."""
    assert wi.cutover_mode() == "on"
    items = wi.all_items()
    assert all(wi.validate(i) == [] for i in items)
    docs = [Path(e).name for i in items if i["source"] == "finding" for e in i["evidence"]]
    assert len(docs) == len(set(docs))
    root_findings = {Path(i["evidence"][0]).name for i in wi.items_from_staging()[0]}
    assert root_findings <= set(docs)


def test_an_atom_step_the_pick_draws_can_be_parked_and_the_park_holds(tmp_path):
    """Defect named: `transition` looked items up without the map's atoms, so `--park` refused
    the very atom step `--pick` had drawn ("no item"), and nothing could stop it being redrawn."""
    root, items_dir = _staging(tmp_path, {}), tmp_path / "items"
    atoms = [_atom("W2_a", "W2_customer_generator")]
    assert wi.next_item(wi.all_items(root, items_dir, atoms),
                        {"world_feature": 1.0}).item["id"] == "atom-w2-a"   # it CAN be drawn
    wi.transition("atom-w2-a", "parked", revisit="2027-01-11", reason="gated elsewhere",
                  items_dir=items_dir, staging_root=root, now=NOW, atoms=atoms)
    after = [i for i in wi.all_items(root, items_dir, atoms) if i["id"] == "atom-w2-a"]
    assert [i["state"] for i in after] == ["parked"]


# ---------------------------------------------------------------------------------------------
# Cut-over (D9 step 3): maturity_map `on` (director ruling, 1 Dec)
# ---------------------------------------------------------------------------------------------

def test_a_held_atom_step_is_never_picked_and_an_unheld_one_is(tmp_path):
    """Defect named: the old draw's rules (coupled triad, pass ceiling) dropped at cut-over, so a
    world atom the director's binding rule 1 holds back is drawn as work. Partition control: the
    same step without its hold IS picked, so a pick that refuses every atom fails here too."""
    atoms = [_atom("W2_a", "W2_customer_generator")]
    held = wi.items_from_maturity_map(atoms, {"W2_a": "coupled triad binding rule 1: x"})[0]
    free = wi.items_from_maturity_map(atoms)[0]
    assert held[0]["held"] and free[0]["held"] is None
    assert wi.next_item(free, {"world_feature": 1.0}).item["id"] == "atom-w2-a"
    assert wi.next_item(held, {"world_feature": 1.0}).item is None


def test_a_map_row_parked_in_its_block_reason_is_held_and_an_unparked_one_is_drawn(monkeypatch):
    """Defect named: the store read only the coupled triad and the pass ceilings, so a row whose
    `block_reason` opens "PARKED" (C34, 1 Dec) was drawn as work every turn. Partition control:
    the same row without the park is drawn, so a hold that refuses every atom fails here too."""
    import tools.discovery_pass_ceiling as ceiling
    from background import supervisor
    monkeypatch.setattr(supervisor, "_coupled_load_gap_ledger", lambda: {})
    monkeypatch.setattr(supervisor, "_coupled_world_l3_blocked", lambda a, atoms, ledger: (False, ""))
    monkeypatch.setattr(ceiling, "core_draw_exclusions", lambda: set())
    monkeypatch.setattr(ceiling, "saturated_ids", lambda: set())
    parked = [_atom("C_a", "C_customer_ops", block_reason="PARKED 2026-12-01: no book can decide")]
    live = [_atom("C_a", "C_customer_ops", block_reason="next build is the debt arm")]
    holds = wi.atom_holds(parked)
    assert holds["C_a"].startswith("map row parked: PARKED") and wi.atom_holds(live) == {}
    held = wi.items_from_maturity_map(parked, holds)[0]
    free = wi.items_from_maturity_map(live, wi.atom_holds(live))[0]
    assert wi.next_item(free, {"supplier_feature": 1.0}).item["id"] == "atom-c-a"
    assert wi.next_item(held, {"supplier_feature": 1.0}).item is None


def test_a_written_step_reads_done_once_the_map_shows_no_gap_and_keeps_its_state_while_it_does(
        tmp_path):
    """Defect named: a step written at its first transition outliving its atom's level move, so a
    finished atom stays open (or parked) in the store for ever, because nobody writes `--done`."""
    root, items_dir = _staging(tmp_path, {}), tmp_path / "items"
    gapped = [_atom("W2_a", "W2_customer_generator")]
    wi.transition("atom-w2-a", "parked", revisit="2027-01-11", reason="r",
                  items_dir=items_dir, staging_root=root, now=NOW, atoms=gapped)
    still = {i["id"]: i for i in wi.all_items(root, items_dir, gapped)}["atom-w2-a"]
    assert still["state"] == "parked"
    moved = [_atom("W2_a", "W2_customer_generator", cur=3, tgt=3)]
    after = {i["id"]: i for i in wi.all_items(root, items_dir, moved)}["atom-w2-a"]
    assert after["state"] == "done" and "no level gap" in after["done_evidence"]


def test_the_draw_clause_picks_atom_steps_only_when_the_map_is_on(tmp_path, monkeypatch):
    """Defect named: the map `on` while the clause still picks among findings alone, so the share
    rows the atoms fill are never drawn (the third review's finding); or the atoms reaching the
    pick while the map is only in shadow and the ladder still draws them too."""
    finding = item("f1")
    step = wi.items_from_maturity_map([_atom("W2_a", "W2_customer_generator")])[0][0]
    shares = {"correctness": 0.05, "world_feature": 0.95}
    for mode, picked in (("on", "atom-w2-a"), ("shadow", "f1")):
        monkeypatch.setattr(wi, "cutover_mode",
                            lambda path=None, source="staging_findings", m=mode:
                            m if source == "maturity_map" else "on")
        line = wi.doorbell_clause([finding, step], shares, now=NOW)
        assert f"next_item() picks {picked}" in line
        assert ("map atom steps -- 1 open" in line) is (mode == "on")


def test_a_picked_step_carries_its_atoms_level_hold_note(monkeypatch):
    """Defect named: the store's pick drops the deleted draw's `[LEVEL HELD BEFORE]` warning, so a
    fork builds from the mint-time brief work ten passes already built (EP13, 3 Sep). Both arms:
    the warning appears for a held atom and not for one with no note."""
    from tools import simplifications_store
    step = wi.items_from_maturity_map([_atom("W2_a", "W2_customer_generator")])[0][0]
    monkeypatch.setattr(wi, "cutover_mode", lambda path=None, source="staging_findings": "on")
    lines = {}
    for note in ("x" * 1234, ""):
        monkeypatch.setattr(simplifications_store, "notes_for_atom",
                            lambda aid, store_dir=None, n=note: {"level_hold_note": n})
        lines[bool(note)] = wi.doorbell_clause([step], {"world_feature": 1.0}, now=NOW)
    assert "next_item() picks atom-w2-a" in lines[True] and "next_item() picks atom-w2-a" in lines[False]
    assert "[LEVEL HELD BEFORE -- 1,234 B" in lines[True]
    assert "LEVEL HELD BEFORE" not in lines[False]


def test_the_ladders_map_lanes_draw_nothing_once_the_store_governs_and_draw_while_it_does_not(
        monkeypatch):
    """Defect named: both systems drawing map atoms after cut-over (the self-refill was to be
    retired in the same commit), or the guard firing always and the lanes never drawing again
    when the flag is set back. Partition control on the real map: with the store not governing,
    at least one of the lanes draws. (The BUILD lane itself was deleted after the cut-over.)"""
    from background import supervisor as sup
    monkeypatch.setattr(sup, "log", lambda *a, **k: None)
    lanes = (sup._site_lane_draw_concurrent, sup._idle_discover_frame_draw_concurrent)
    monkeypatch.setattr(sup, "_the_map_is_in_the_store", lambda: False)
    assert any(lane() for lane in lanes)
    monkeypatch.setattr(sup, "_the_map_is_in_the_store", lambda: True)
    assert [lane() for lane in lanes] == [[], []]


# ---------------------------------------------------------------------------------------------
# The third source: the knowledge gaps (director ruling 1 Dec: the knowledge row holds items)
# ---------------------------------------------------------------------------------------------

_GAP_LOG = """# Reading log, part two

## First in line

### G1. Operating-mode shares of home batteries (depth: detailed, held)

text

### G5. Prepayment and self-disconnection (depth: detailed, 19 Nov steer)

text

## The queue: gaps with no candidates listed yet

Intro.

- acquisition and retention economics: whether a retention offer below cost pays for itself; what
  the standing charge costs to serve
- what a customer is worth: the discount rate

## Next section

- not a gap
"""


def test_each_listed_gap_is_one_knowledge_item_and_a_held_one_is_never_picked(tmp_path):
    """Defect named: the knowledge row with no source, so next_item() can never draw it (the
    third review's finding); a `held` gap drawn against the log's own just-in-time rule; or a bullet
    from a later section read as a gap. Partition control: an unheld gap IS picked."""
    log = tmp_path / "gaps.md"
    log.write_text(_GAP_LOG)
    items, refused = wi.items_from_knowledge_gaps(log)
    assert refused == [] and all(wi.validate(i) == [] for i in items)
    by_id = {i["id"]: i for i in items}
    assert set(by_id) == {"knowledge-g1-operating-mode-shares-of-home-batteries",
                          "knowledge-g5-prepayment-and-self-disconnection",
                          "knowledge-queue-acquisition-and-retention-economics",
                          "knowledge-queue-what-a-customer-is-worth"}
    assert {wi.share_row(i) for i in items} == {"knowledge"}
    assert "standing charge costs to serve" in by_id[
        "knowledge-queue-acquisition-and-retention-economics"]["title"]
    assert by_id["knowledge-g1-operating-mode-shares-of-home-batteries"]["held"]
    assert by_id["knowledge-g5-prepayment-and-self-disconnection"]["held"] is None
    g1 = [by_id["knowledge-g1-operating-mode-shares-of-home-batteries"]]
    assert wi.next_item(g1, {"knowledge": 1.0}).item is None
    assert wi.next_item(items, {"knowledge": 1.0}).item is not None
    empty = tmp_path / "empty.md"
    empty.write_text("# nothing here\n")
    assert wi.items_from_knowledge_gaps(empty) == ([], [f"{empty.as_posix()}: no `### G<n>.` "
                                                        "gap heading and no queue section"])


def test_a_written_gap_reads_done_once_the_log_no_longer_lists_it(tmp_path):
    """Defect named: a gap item outliving its gap, because a queue bullet leaves the queue when its
    candidates are listed and nobody writes `--done` for it."""
    root, items_dir = _staging(tmp_path, {}), tmp_path / "items"
    log = tmp_path / "gaps.md"
    log.write_text(_GAP_LOG)
    gaps = wi.items_from_knowledge_gaps(log)[0]
    gid = "knowledge-queue-what-a-customer-is-worth"
    wi.write_item({**{i["id"]: i for i in gaps}[gid], "state": "chosen", "chosen_by": "seat"},
                  items_dir)
    assert {i["id"]: i for i in wi.all_items(root, items_dir, gaps=gaps)}[gid]["state"] == "chosen"
    log.write_text(_GAP_LOG.replace("- what a customer is worth: the discount rate\n", ""))
    after = {i["id"]: i for i in wi.all_items(root, items_dir,
                                               gaps=wi.items_from_knowledge_gaps(log)[0])}[gid]
    assert after["state"] == "done" and "left the reading log" in after["done_evidence"]


def test_the_live_reading_log_gives_the_knowledge_row_open_items():
    """The knowledge row's half of the ruling's done test: the live log yields valid items and at
    least one that is not held, so the row can be drawn."""
    items, refused = wi.items_from_knowledge_gaps()
    assert refused == [] and all(wi.validate(i) == [] for i in items)
    assert any(i["held"] is None for i in items)


# --- the cut-over's done test: --window (2 Dec ruling) -------------------------------------------

def test_wilson_matches_the_published_interval_and_bounds_nothing_on_no_landings():
    # Wilson 95% for 1 of 10 is 1.8%-40.4% (Newcombe 1998, table I); a defect in the half-width
    # (dropping the z^2/4n^2 term) moves it off by more than the tolerance.
    lo, hi = wi.wilson(1, 10)
    assert abs(lo - 0.0179) < 5e-4 and abs(hi - 0.4042) < 5e-4
    assert wi.wilson(0, 0) is None


def _landings(counts, at="2026-11-25T12:00:00+00:00"):
    kinds = {"correctness": ("supplier", "correctness"), "knowledge": ("supplier", "knowledge"),
             "harness": ("building", "harness"), "supplier_feature": ("supplier", "feature"),
             "world_feature": ("world", "feature")}
    out = []
    for row, n in counts.items():
        lane, kind = kinds[row]
        out += [item(f"{row}-{k}", lane=lane, kind=kind, state="done", closed_at=at)
                for k in range(n)]
    return out


def test_every_verdict_of_the_window_can_be_reached_and_a_short_window_never_passes():
    start = datetime(2026, 11, 22, tzinfo=timezone.utc)
    end = datetime(2026, 11, 29, tzinfo=timezone.utc)
    on_share = _landings({"correctness": 420, "supplier_feature": 180, "world_feature": 150,
                          "harness": 150, "knowledge": 100})
    verdicts = {
        "pass": wi.window_reading(start, end, [], on_share, SHARES, 0.05)["verdict"],
        "few": wi.window_reading(start, end, [], _landings({"correctness": 2, "harness": 1}),
                                 SHARES, 0.05)["verdict"],
        "fail": wi.window_reading(start, end, [], _landings({"correctness": 100}),
                                  SHARES, 0.05)["verdict"],
        "short": wi.window_reading(end - (end - start) / 7, end, [], on_share, SHARES,
                                   0.05)["verdict"],
    }
    assert verdicts == {"pass": "pass", "few": "cannot tell yet", "fail": "fail",
                        "short": "cannot tell yet"}


def test_the_window_counts_distinct_picks_not_draws_and_shows_undated_closes():
    start = datetime(2026, 11, 22, tzinfo=timezone.utc)
    end = datetime(2026, 11, 23, tzinfo=timezone.utc)
    items = [item("a"), item("b", lane="world", kind="feature"),
             item("atom-x", lane="supplier", kind="feature", source="atom_step", state="done",
                  closed_at=None)]
    recs = ([{"at": "2026-11-22T01:00:00+00:00", "pick": "a"}] * 40
            + [{"at": "2026-11-22T02:00:00+00:00", "pick": "b"},
               {"at": "2026-11-21T23:00:00+00:00", "pick": "outside"},
               {"at": "2026-11-22T03:00:00+00:00", "pick": "atom-gone", "pick_lane": "world"}])
    w = wi.window_reading(start, end, recs, items, SHARES, 0.05)
    picked = {r["row"]: r["picked"] for r in w["rows"]}
    assert w["draws"] == 42 and w["n_picked"] == 3
    assert picked["correctness"] == 1 and picked["world_feature"] == 2
    assert w["undated_done"] == {"supplier_feature": 1}
    assert "NO close time" in wi.format_window(w, 0.05)


def _map_repo(tmp_path, versions):
    """A git repo whose map takes each `(live, closed, iso_time)` in turn, one commit apiece."""
    import os
    import subprocess
    repo = tmp_path / "repo"
    (repo / "docs" / "design").mkdir(parents=True)

    def block(aid, lane, cur, tgt):
        return f"- id: {aid}\n  lane: {lane}\n  level_current: {cur}   # a note\n  level_target: {tgt}\n"

    def git(*args, when=None):
        env = {**os.environ, "GIT_AUTHOR_DATE": when or "", "GIT_COMMITTER_DATE": when or "",
               "GIT_CONFIG_GLOBAL": "/dev/null"}
        subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, env=env)
    git("init", "-q")
    for live, closed, when in versions:
        (repo / "docs/design/maturity_map.yaml").write_text("".join(block(*b) for b in live))
        (repo / "docs/design/maturity_map_closed.yaml").write_text("".join(block(*b) for b in closed))
        git("add", "-A")
        git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty",
            "-m", when, when=when)
    return repo


def test_a_level_move_and_a_close_off_the_map_are_dated_landings_and_nothing_else_is(tmp_path):
    """Defect named (8 Dec): a level move was never a landing, so EP5 moving to 2 left supplier at
    0 landed and every draw went to supplier; and a close off the map carried no date. Over the
    whole partition: a rise below target lands, a close with a gap lands, an unchanged level, a
    rise past an already-met target and an unassessed atom do not."""
    sup, world = "E_finance_treasury", "W2_customer_generator"
    repo = _map_repo(tmp_path, [
        ([("EP5", sup, 0, 3), ("B12", sup, 1, 2), ("W_met", world, 2, 2), ("W_null", world, "null", 3)],
         [], "2026-11-30T10:00:00+00:00"),
        ([("EP5", sup, 2, 3), ("B12", sup, 1, 2), ("W_met", world, 3, 2), ("W_null", world, 1, 3)],
         [], "2026-12-03T10:00:00+00:00"),
        ([("EP5", sup, 2, 3), ("W_met", world, 3, 2), ("W_null", world, 1, 3)],
         [("B12", sup, 2, 2)], "2026-12-04T10:00:00+00:00"),
        ([("EP5", sup, 2, 3), ("W_met", world, 3, 2), ("W_null", world, 1, 3)],
         [("B12", sup, 2, 2)], "2026-12-05T10:00:00+00:00"),
    ])
    events = wi.level_move_events(datetime(2026, 12, 1, tzinfo=timezone.utc), repo)
    assert [(e["atom"], e["at"][:10]) for e in events] == [("EP5", "2026-12-03"),
                                                            ("B12", "2026-12-04")]
    assert "closed off the live map at level 2" in events[1]["what"]
    landed = wi.items_from_level_moves(events)
    assert all(wi.validate(i) == [] for i in landed)
    w = wi.window_reading(datetime(2026, 12, 1, tzinfo=timezone.utc),
                          datetime(2026, 12, 8, tzinfo=timezone.utc), [], landed, SHARES, 0.05)
    assert {r["row"]: r["landed"] for r in w["rows"]}["supplier_feature"] == 2
    assert w["undated_done"] == {}
    # The pick sees them too: supplier is no longer the row furthest below its share.
    open_s = item("s", kind="feature", source="atom_step")
    open_w = item("w", lane="world", kind="feature", source="atom_step")
    now = datetime(2026, 12, 5, 12, tzinfo=timezone.utc)
    assert wi.next_item([open_s, open_w], SHARES, now=now).item["id"] == "s"
    assert wi.next_item([open_s, open_w, *landed], SHARES, now=now).item["id"] == "w"


def test_a_written_step_the_map_closes_takes_the_moves_date_and_counts_once(tmp_path):
    """Defect named (2 Dec): a written step closed by the map read done with no closed_at, so no
    window could place it; and, once dated, counting it beside its own level move would land it
    twice."""
    root, items_dir = _staging(tmp_path, {}), tmp_path / "items"
    gapped = [_atom("B12", "B_commercial", cur=1, tgt=2)]
    wi.transition("atom-b12", "parked", revisit="2027-01-11", reason="r",
                  items_dir=items_dir, staging_root=root, now=NOW, atoms=gapped)
    moves = [{"atom": "B12", "sha": "7cb816c69e00", "at": "2026-12-02T00:26:00+00:00",
              "lane": "B_commercial", "what": "closed off the live map at level 2", "to": None,
              "from": 1}]
    items = wi.all_items(root, items_dir, [], level_moves=moves)
    b12 = [i for i in items if i.get("atom") == "B12"]
    assert len(b12) == 1 and b12[0]["id"] == "atom-b12"
    assert b12[0]["state"] == "done" and b12[0]["closed_at"] == "2026-12-02T00:26:00+00:00"
    # Without the move it is still done, and still undated: nothing is guessed.
    alone = {i["id"]: i for i in wi.all_items(root, items_dir, [], level_moves=[])}["atom-b12"]
    assert alone["state"] == "done" and alone["closed_at"] is None

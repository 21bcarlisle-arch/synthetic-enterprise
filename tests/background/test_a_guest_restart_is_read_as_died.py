"""A job recorded under a boot that has ended, with no artefact, is DIED -- launched or only queued.

THE DEFECT. On 12 Dec 09:31Z a WSL guest restart killed eight supplier readings. A transient unit
does not survive a restart and leaves no exit record, so `reask()` said UNKNOWN, `check()` left
every row `live`, and the queued ones had no row at all: three hours later the brief said 0 died
and their continuations read UNWATCHED. The next orientation caught it by reading `uptime`.

The partition is asserted first: the same no-artefact, no-exit-record row reads DIED from another
boot and stays UNKNOWN from this one. A boot comparison that called everything a death, or nothing,
fails one half. Mutation: make `from_a_previous_boot` return None and the first leg goes red.
"""
from __future__ import annotations

import json

from background import launch_liveness as ll

THIS = {"boot_id": "this-boot", "booted_at": 1_797_067_906}
# What `systemctl --user show` really answers for a unit this boot has never loaded (read on the
# box, 12 Dec): Result=success and ExecMainStatus=0 are its DEFAULTS, not the dead job's exit.
GONE_UNIT = lambda unit: {"ActiveState": "inactive", "LoadState": "not-found",  # noqa: E731
                          "Result": "success", "ExecMainStatus": "0"}


def _row(tmp_path, boot_id, **over):
    row = {"job": "ep5-pair-book", "unit": "longjob-ep5-pair-book",
           "artefact": str(tmp_path / "book.json"), "log": "/var/tmp/ep5.log", "rc_path": None,
           "launched_at": "2026-12-12T10:00:00Z", "asserted_live_by": [], "claim": ll.LIVE,
           "settled_at": None, "evidence": None, "boot_id": boot_id}
    row.update(over)
    return row


def test_a_previous_boot_reads_died_and_this_boot_does_not(tmp_path):
    seen = {
        "previous": ll.reask(_row(tmp_path, "an-ended-boot"), GONE_UNIT, boot=THIS)["verdict"],
        "this": ll.reask(_row(tmp_path, "this-boot"), GONE_UNIT, boot=THIS)["verdict"],
    }
    assert seen == {"previous": ll.DIED, "this": ll.UNKNOWN}, seen
    died = ll.reask(_row(tmp_path, "an-ended-boot"), GONE_UNIT, boot=THIS)
    assert (died["result"], died["exit_status"]) == (None, None), died


def test_an_unstamped_row_is_read_by_its_launch_time_against_the_boot(tmp_path):
    before = _row(tmp_path, None, launched_at="2026-12-12T01:18:03Z")
    after = _row(tmp_path, None, launched_at="2026-12-12T12:51:13Z")
    assert ll.reask(before, GONE_UNIT, boot=THIS)["verdict"] == ll.DIED
    assert ll.reask(after, GONE_UNIT, boot=THIS)["verdict"] == ll.UNKNOWN


def test_an_artefact_on_disk_is_not_a_restart_death(tmp_path):
    (tmp_path / "book.json").write_text("{}", encoding="utf-8")
    assert ll.reask(_row(tmp_path, "an-ended-boot"), GONE_UNIT, boot=THIS)["verdict"] == ll.FINISHED


def test_check_settles_the_register_and_the_queue_book(tmp_path):
    register = tmp_path / ".launch_records.json"
    register.write_text(json.dumps([_row(tmp_path, "an-ended-boot"),
                                     _row(tmp_path, "this-boot", job="still-going")]))
    (tmp_path / ".queued_launches.json").write_text(json.dumps([
        {"job": "b14-arm", "unit": "longjob-b14-arm-queued", "artefact": str(tmp_path / "b14.json"),
         "log": "/var/tmp/longjob-b14-arm-queued.log", "workdir": str(tmp_path),
         "queued_at": "2026-12-12T08:00:00Z", "boot_id": "an-ended-boot"},
        {"job": "b8-arm", "unit": "longjob-b8-arm-queued", "artefact": str(tmp_path / "b8.json"),
         "log": None, "workdir": str(tmp_path), "queued_at": "2026-12-12T11:00:00Z",
         "boot_id": "this-boot"},
        {"job": "gave-up", "unit": "longjob-gave-up-queued", "artefact": None, "log": None,
         "workdir": None, "queued_at": "2026-12-12T11:00:00Z", "boot_id": "this-boot"}]))
    waiting = lambda unit: ({"ActiveState": "active"} if unit == "longjob-b8-arm-queued"  # noqa: E731
                            else GONE_UNIT(unit))

    _, _, settled = ll.check(path=register, probe=waiting, boot=THIS)

    rows = {r["job"]: r for r in json.loads(register.read_text())}
    assert sorted(r["job"] for r in settled) == ["b14-arm", "ep5-pair-book"]
    assert rows["ep5-pair-book"]["claim"] == ll.DIED
    assert rows["still-going"]["claim"] == ll.LIVE and "gave-up" not in rows
    assert rows["b14-arm"]["claim"] == ll.DIED and rows["b14-arm"]["log"].endswith("queued.log")
    assert [q["job"] for q in json.loads((tmp_path / ".queued_launches.json").read_text())] \
        == ["b8-arm"]


def test_the_brief_lists_it_died_with_its_waiting_continuation(tmp_path):
    from datetime import datetime, timezone

    from background import delivery_seat as ds

    register = tmp_path / ".launch_records.json"
    register.write_text(json.dumps([_row(tmp_path, "an-ended-boot")]))
    ll.check(path=register, probe=GONE_UNIT, boot=THIS)
    ended = ds.ended_since(datetime(2026, 12, 12, tzinfo=timezone.utc), register=register)
    assert [j["job"] for j in ended["died"]] == ["ep5-pair-book"]

    brief = {"ended": ended, "continuation_queue": {"readable": True, "offered": [
        {"id": "read-ep5", "hours_old": 1.0, "what": "read the EP5 book", "waits_for": [str(tmp_path / "book.json")], "dead_edges": []}]}}
    text = ds._prompt(brief)
    line = next(ln for ln in text.splitlines() if "ep5-pair-book" in ln)
    assert "DIED" in line and "guest restart" in line and "read-ep5" in line, line
    # The 12 Dec brief printed `DIED ... Result=success status=0` for all twenty: the forgotten
    # unit's defaults, read as the dead job's own clean exit.
    assert "Result=success" not in line and "status=0" not in line, line


def test_a_fresh_heartbeat_from_an_ended_boot_is_died():
    from background import long_job

    beat = {"state": "running", "updated_epoch": 1_000, "heartbeat_seconds": 120.0}
    assert long_job.verdict({**beat, "boot_id": "an-ended-boot"}, now=1_010,
                            boot_id="this-boot") == "died"
    assert long_job.verdict({**beat, "boot_id": "this-boot"}, now=1_010,
                            boot_id="this-boot") == "running"


def test_a_row_settled_with_the_forgotten_units_defaults_does_not_print_them(tmp_path):
    # The twenty rows check() settled on the box on 12 Dec carry result=success, exit_status=0.
    from datetime import datetime, timezone

    from background import delivery_seat as ds

    register = tmp_path / ".launch_records.json"
    register.write_text(json.dumps([_row(
        tmp_path, "an-ended-boot", claim=ll.DIED, settled_at="2026-12-12T14:35:19Z",
        result="success", exit_status="0",
        evidence="the guest restarted under `longjob-ep5-pair-book`: launched before the boot")]))
    [died] = ds.ended_since(datetime(2026, 12, 12, tzinfo=timezone.utc), register=register)["died"]
    assert (died["result"], died["exit_status"], died["restart"]) == (None, None, True), died


def test_the_brief_dates_a_restart_death_by_its_boot_not_its_settle(tmp_path):
    """Both legs at once: a boot that ended before `since` is counted, not listed; one that ended
    inside it is listed DIED. The 12 Dec 15:21 brief listed 19 jobs from Oct-Dec as dying in its
    stretch because a739fd8b1 settled them all at 14:35Z. Mutation: window by `settled_at` again
    and the old row is listed; drop the boot end and the new row prints a settle time."""
    from datetime import datetime, timezone

    from background import delivery_seat as ds

    day = datetime(2026, 12, 12, tzinfo=timezone.utc).timestamp()
    boots = [{"boot_id": "october-boot", "first": day - 60 * 86400, "last": day - 50 * 86400},
             {"boot_id": "morning-boot", "first": day - 86400, "last": day + 9.5 * 3600},
             {"boot_id": "this-boot", "first": day + 9.6 * 3600, "last": day + 15 * 3600}]
    settled = "2026-12-12T14:35:19Z"
    register = tmp_path / ".launch_records.json"
    register.write_text(json.dumps([
        _row(tmp_path, None, job="weather-pull-resume", launched_at="2026-10-11T14:02:19Z",
             claim=ll.DIED, settled_at=settled, evidence="the guest restarted under it"),
        _row(tmp_path, "morning-boot", job="b8-q4-own-method-pair",
             launched_at="2026-12-12T01:18:03Z", claim=ll.DIED, settled_at=settled,
             evidence="the guest restarted under it")]))

    ended = ds.ended_since(datetime(2026, 12, 12, 6, tzinfo=timezone.utc), register=register,
                           boots=boots)
    assert [j["job"] for j in ended["died"]] == ["b8-q4-own-method-pair"], ended
    assert ended["older"]["count"] == 1, ended
    assert ended["died"][0]["ended_by"] == "2026-12-12T09:30:00Z", ended["died"][0]

    text = ds._prompt({"ended": ended, "continuation_queue": None})
    assert "weather-pull-resume" not in text
    assert "1 more job(s) were settled in this stretch but ENDED BEFORE IT" in text
    assert "its boot's last moment" in next(
        ln for ln in text.splitlines() if "b8-q4-own-method-pair" in ln)


def test_boot_ended_by_reads_the_stamped_boot_and_never_the_running_one():
    boots = [{"boot_id": "old", "first": 100.0, "last": 200.0},
             {"boot_id": "this-boot", "first": 300.0, "last": 400.0}]
    assert ll.boot_ended_by({"boot_id": "old"}, boots, THIS) == "1970-01-01T00:03:20Z"
    assert ll.boot_ended_by({"boot_id": "this-boot"}, boots, THIS) is None
    # Launched before the journal's first boot: bounded by the first boot to begin after it.
    assert ll.boot_ended_by({"launched_at": "1970-01-01T00:00:50Z"}, boots, THIS) \
        == "1970-01-01T00:01:40Z"

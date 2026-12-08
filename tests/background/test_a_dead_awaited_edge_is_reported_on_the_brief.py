"""A continuation held on a file whose writer died is reported as a DEAD EDGE on the brief.

The defect: a queued row waits on another job's success artefact for ever once that job dies, and
nothing says so (the B8 pair on /var/tmp/se-ep1held/readout.json; D48's landing, whose unit
longjob-land-se-seat-executor-1796278336 died at 06:47Z on 3 Dec). The fixture is that register row,
settled DIED, with D48's landing .sha as the file it would have written.

Mutation: in `delivery_seat.dead_edges`, read `launch_liveness.DIED` as `launch_liveness.LIVE`
(the writer is taken for alive) and `test_the_dead_d48_writer_prints_its_dead_edge` goes red.

A DIED row whose relaunch is waiting in `<unit>-queued` is NOT dead (P1's book pair, 8 Dec: the
brief said "died" while `longjob-renewal-belief-p1-book-pair-queued` was active, inviting a second
launch). Mutation: drop the `-queued` read from `declared_wait.writer_live` and
`test_a_died_writer_whose_relaunch_is_queued_is_waiting_not_dead` goes red; a failed unit with no
queued twin must still print DEAD, so the fix cannot pass by never reporting.
"""
from __future__ import annotations

from background import delivery_seat
from background.episode_prior import READABLE, UNREADABLE

D48_SHA = "/var/tmp/se-landed-d48-second-expert-hour-record-is-recovered-and-landed.sha"
LOG = "/var/tmp/longjob-land-se-seat-executor-1796278336.log"


def _writer(claim: str, launched_at: str = "2026-12-03T06:12:16Z") -> dict:
    return {"job": "land-se-seat-executor-1796278336",
            "unit": "longjob-land-se-seat-executor-1796278336", "artefact": D48_SHA, "log": LOG,
            "launched_at": launched_at, "claim": claim}


def _brief(register: list, verdict: str = READABLE, unit_active=lambda u: False) -> str:
    edges = delivery_seat.dead_edges([D48_SHA], register, verdict, unit_active=unit_active)
    return delivery_seat._render_continuation_queue({
        "readable": True, "retired_this_stretch": [],
        "offered": [{"id": "d48-grade", "what": "grade it", "hours_old": 9.0,
                     "waits_for": [D48_SHA], "dead_edges": edges}]})


def test_the_dead_d48_writer_prints_its_dead_edge():
    assert (f"DEAD EDGE: d48-grade waits on {D48_SHA}; writer land-se-seat-executor-1796278336 "
            f"died (log {LOG})") in _brief([_writer("died")])


def test_the_edge_is_reported_and_also_withheld_across_the_partition():
    # One control over the whole partition: the line can be printed, and is withheld for a live or
    # finished writer, for a relaunch after the death, and for a register we could not read. With
    # no writer at all the edge is UNWATCHED, never called dead: nothing registered can say.
    printed = {
        "died": "DEAD EDGE" in _brief([_writer("died")]),
        "no writer": "DEAD EDGE" in _brief([]),
        "no writer, unwatched": "UNWATCHED EDGE" in _brief([]),
        "live": "DEAD EDGE" in _brief([_writer("live")]),
        "finished": "DEAD EDGE" in _brief([_writer("finished")]),
        "relaunched": "DEAD EDGE" in _brief(
            [_writer("died"), _writer("live", launched_at="2026-12-03T07:00:00Z")]),
        "unreadable register": "EDGE:" in _brief([], verdict=UNREADABLE),
    }
    assert printed == {"died": True, "no writer": False, "no writer, unwatched": True,
                       "live": False, "finished": False, "relaunched": False,
                       "unreadable register": False}


P1_UNIT = "longjob-renewal-belief-p1-book-pair"


def _p1_died() -> dict:
    return {**_writer("died"), "job": "renewal-belief-p1-book-pair", "unit": P1_UNIT}


def test_a_died_writer_whose_relaunch_is_queued_is_waiting_not_dead():
    brief = _brief([_p1_died()], unit_active=lambda u: u == P1_UNIT + "-queued.service")
    assert "DEAD EDGE" not in brief
    assert "WAITING EDGE: d48-grade" in brief and "do not relaunch" in brief


def test_a_failed_writer_with_no_queued_twin_is_still_dead():
    # Only the failed job unit's own name is known to systemd, and it is not active: dead.
    plan = {
        "no twin": _brief([_p1_died()], unit_active=lambda u: False),
        "job unit itself active": _brief([_p1_died()], unit_active=lambda u: u == P1_UNIT + ".service"),
        "another job's queue": _brief([_p1_died()],
                                      unit_active=lambda u: u == "longjob-other-queued.service"),
    }
    assert "DEAD EDGE" in plan["no twin"] and "WAITING EDGE" not in plan["no twin"]
    assert "WAITING EDGE" in plan["job unit itself active"]
    assert "DEAD EDGE" in plan["another job's queue"]

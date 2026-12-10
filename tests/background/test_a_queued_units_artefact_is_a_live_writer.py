"""An ACTIVE `longjob-<job>-queued` unit whose argv names the awaited file is its writer: WAITING.

The defect (7-10 Dec): a queued launch has no launch-register row until it is admitted, so
`delivery_seat.dead_edges` found no writer and printed UNWATCHED for about half the continuation
queue for three days -- /var/tmp/retnet1114/net.json and /var/tmp/se-valuepair-EP5-after/
pair_done.txt among them, each with its queue unit running -- so a real dead edge would be lost
among the false ones. A FAILED queue unit writes nothing, so its edge must stay UNWATCHED.

One control over both partitions, through the brief's own census (`launch_long_job.queued_writers`)
against a fake systemd that honours `--state`. Mutations, each turns the control red:
  * drop `--state=active,activating` from `queued_writers` -> the failed unit reads WAITING;
  * drop the `if path in queued` branch in `dead_edges` -> the live one reads UNWATCHED;
  * read `--artefact` after `--` too -> the job-argv decoy reads WAITING.
"""
from __future__ import annotations

import subprocess

from background import delivery_seat
from background.episode_prior import READABLE
from background.launch_long_job import queued_writers

LIVE = "/var/tmp/retnet1114/net.json"
FAILED = "/var/tmp/se-valuepair-EP5-after/pair_done.txt"
DECOY = "/var/tmp/decoy-in-the-job-argv.json"

UNITS = {
    "longjob-retention-nets-bad-debt-vintage-e24a5725d2-queued.service":
        ("active", ["python3", "-m", "background.launch_long_job", "--in-queue-unit", "--detach",
                    "--job", "retention-nets", "--artefact", LIVE, "--", "python3", "x.py",
                    "--artefact", DECOY]),
    "longjob-ep5-value-pair-after-feed-queued.service":
        ("failed", ["python3", "-m", "background.launch_long_job", "--in-queue-unit",
                    f"--artefact={FAILED}", "--", "python3", "y.py"]),
}


def _systemd(argv, **_):
    if "list-units" in argv:
        states = next((a.split("=", 1)[1].split(",") for a in argv if a.startswith("--state=")),
                      None)
        rows = [f"{u} loaded {s} running q" for u, (s, _) in UNITS.items()
                if states is None or s in states]
        return subprocess.CompletedProcess(argv, 0, "\n".join(rows) + "\n", "")
    if "show" in argv:
        unit = argv[argv.index("show") + 1]
        return subprocess.CompletedProcess(
            argv, 0, "ExecStart={ path=/usr/bin/python3 ; argv[]=" + " ".join(UNITS[unit][1])
            + " ; ignore_errors=no }\n", "")
    raise AssertionError(argv)


def _edge_lines(path: str) -> str:
    queued = queued_writers(runner=_systemd)
    edges = delivery_seat.dead_edges([path], [], READABLE, unit_active=lambda u: False,
                                     queued=queued)
    return "\n".join(delivery_seat._dead_edge_line("held", e) for e in edges)


def test_a_live_queued_writer_is_waiting_and_a_failed_one_is_unwatched():
    plan = {
        "live queued": _edge_lines(LIVE),
        "failed queued": _edge_lines(FAILED),
        "named only in the job's own argv": _edge_lines(DECOY),
    }
    assert plan["live queued"].startswith("WAITING EDGE: held waits on " + LIVE)
    assert "longjob-retention-nets-bad-debt-vintage-e24a5725d2-queued" in plan["live queued"]
    assert "do not relaunch" in plan["live queued"]
    assert plan["failed queued"].startswith("UNWATCHED EDGE: held waits on " + FAILED)
    assert plan["named only in the job's own argv"].startswith("UNWATCHED EDGE")


def test_a_census_that_cannot_run_invents_no_writer():
    def broken(argv, **_):
        raise OSError("no systemd")
    assert queued_writers(runner=broken) == {}

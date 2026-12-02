# The rankq re-grade launch is spent; its successor carries the grade

**Severity:** low (disposition, no new work)
**Item:** the-rankq-regrade-launches-on-the-refit-fix-0-world
**Successor:** the-rankq-regrade-on-the-refit-world-is-graded

Re-drawn 2026-12-02. Before starting I checked whether the work was still needed:

- a4f4d7a137 is on origin/main. It queued twin then rankq at 030f1838c1 on book 61118, pair 13131/14141.
- The launch record `SEAT_LAUNCH_THE_RANKQ_REGRADE_ON_THE_REFIT_FIX0_WORLD_2026-12-02.md` is on origin.
- systemd unit `longjob-rankq-regrade-refit-fix0-queued.service` is active (running), and `/var/tmp/se-rankq-refit-out/rankq/` exists.

Launching again would start a second copy over the same seeds, so I launched nothing. The grade
belongs to the successor, which is held until `/var/tmp/se-rankq-refit-out/rankq/member_13131_14141.json` exists.
This item is released.

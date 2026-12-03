**Severity:** BLOCKING · **Lane:** H_harness · **Epoch:** unassigned · **Atom:** `unminted`

# [DIRECTOR-READING] Usage at 67% on Thu 3 Dec, 18:10 GMT: running out on Saturday at this burn

**Type:** READING, through the advisor channel. The director's words, from chat:

- Thu 3 Dec, 18:10 GMT: "How's progress? 67%"

## The reading

- Plan usage was **67%** at Thursday 18:10 GMT, 87 hours after the Mon 30 Nov 03:00 reset. That is about **0.77 points an hour** on average [derived].
- At that rate the remaining 33 points run out around **Sat 5 Dec, midday**, about 39 hours before the Mon 7 Dec 03:00 reset [derived]. Reaching the reset with the 10-point reserve needs about **0.28 an hour**.
- A likely large draw today is **Trial E-e's golden set**: 40 paired agent runs launched at 11:05Z on the director's 10:34 "Do it". The advisor is asking the director whether to let it finish. **Do not launch any further runs of it until he answers.**
- **Cut to about 0.3 an hour now.** Keep these:
  - the rankq re-grade (machine time, already running);
  - the publish path;
  - the cut-over's done test.

  Defer these until the reset:
  - new knowledge passes;
  - new cold reads;
  - the C30 uplift chain's next steps;
  - any new long job that runs agent sessions.
- State in the 7 Dec review what the week's points went on, by item, with E-e's cost shown separately.

## Done

Actioned by the delivery seat, 3 Dec 22:45Z.
- **The cut is in force.** `background.tick_mode slow` was set at 18:35Z and reverts at the 7 Dec 03:00Z reset.
  Worker and seat-executor spawn at most every 4 h; the orienting seat at most every 12 h.
- **E-e:** no further runs have been launched since this reading.
- **The C30 chain:** its six arms were already queued as machine-time jobs and finished at 22:18Z. Grading them
  took one script run, and nothing new was launched; the record is
  `SEAT_PREREG_C30_UPLIFT_POOLED_OVER_BOOKS_WITH_WOKEN_LEAVERS_2026-12-03.md`. It was graded now, not deferred,
  because a handoff can only wait on a file, not on the reset. Deferred, the item would have been drawn again
  every 4 h. The chain's next run waits for the reset and a fresh pre-registration.
- **Owed for the 7 Dec review:** where the week's points went, by item, with E-e's cost shown separately.

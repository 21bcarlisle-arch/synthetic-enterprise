**Severity:** MINOR · **Lane:** E_supplier · **Epoch:** unassigned · **Atom:** `EP5_settlement_true_ups`

# Premise spent: the EP5 value pair "on honest code" has no honest code to run on

The focus item `ep5-value-pair-on-honest-code` asks for a member/flat-twin pair on code that
reads no RF (the final settlement run), pinned at or after 24a3e1f22. That code does not exist yet.

## Re-measured at draw time, 9 Dec ~02:00 GMT, origin/main 895473f0a2

- `simulation/run_phase2b.py` never calls `settlement_reconciliation.records_at_booked_cost`. Only the
  post-run per-customer view does (`company/analytics/customer_value_view.py:194`).
- EP5's own level record (`gate_authorizations.jsonl`, L2) says: "in-loop renewal decisions still read RF".
- No commit since f429381e26 changes the company's renewal reads or `run_phase2b.py`. The one landing
  there, 6346a107ad, sets B8's outcome window. So a pair pinned to origin now decides renewals on the
  same RF read as the f429381e26 pair already queued (`longjob-ep5-value-pair-f429381e26-queued`, live).
- That pair uses the same book 61118 and dice 13131/14141. Pinning a second one would be a second copy
  over the same seeds, with only world changes in between (EP4 leaver hold, kettle). It answers no new
  question. Its pre-registration (`SEAT_PREREG_THE_EP5_VALUE_PAIR_AT_F429381E26_2026-12-08.md`, 717d9b6f49)
  already labels it the before leg, "not the wall-respecting thesis test".

## Disposition

- **Nothing is launched.** The queued f429381e26 pair stays the before leg, and
  `EP5_step3_grade_the_booked_run_predictions` keeps waiting on its file `/var/tmp/se-valuepair-EP5/pair_done.txt`
  unchanged.
- **The thesis pair (the after leg) is carried by the existing continuation `ep5-in-loop-feed-build`.** Its
  WHAT ends by queueing the after leg on the new base. No new id was written for it, and none is
  needed.
- **Two conditions travel with that leg.** It needs its own pre-registration on origin before launch:
  the sign and range of member minus flat twin per household-year, and the before-leg figures it is read
  against. Its done-file must be outside `/var/tmp/se-valuepair-EP5/`, which the before leg owns. Reusing
  that path would release the step-3 grader on the wrong run.
- The claim is released.

## Noticed on the way

Continuation `ep5-premise-record-names-the-real-successor` was written to correct this record after it
landed. The record never reached origin: two earlier landings died at the archive-question gate on the
free-reset steer moved beside it. The continuation's gate file `/var/tmp/se-landed-ep5-value-pair-on-honest-code.sha`
already existed from an older landing (717d9b6f49, 8 Dec 21:58), so the gate was open on a stale file.
This version names the real carrier from the start, so that continuation is dropped as spent.

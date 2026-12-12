**Severity:** LATENT · **Lane:** C_customer_ops · **Epoch:** 2 · **Atom:** `EP4_collections_journey`

# The reachability leg of the journey-opening control is red on origin: no journey opens on a closing statement

`tests/simulation/test_a_collections_journey_opens_on_the_bill_the_ledger_made_due.py::test_every_journey_opens_the_day_after_an_obligation_the_ledger_made_due`
fails on HEAD `ebb1f75910`. It was run in a clean detached worktree on 2026-12-12 and took 3m20s. The finding is
filed by the EP4 A worker tick, which found it in its wide run. It is not caused by that change.

The property holds: no journey is stray. The red leg is line 124. The 2016 run now yields only
`['bill', 'bill, Bacs roll', 'level collection']`. The `closing statement` kind is gone. The docstring names the one
case it was keyed on: SYN-2016-005 left level DD on 2 Jul, and its leg's statement (GBP 36.32 due 28 Jul) opened a
journey on the 29th.

This control is written to "assert the rare branch CAN be taken", so a red here means one of three things, and
nobody yet knows which:
(a) Fidelity moved the world. SYN-2016-005 no longer leaves level DD in 2016, or it pays its statement, so the
leg is unreachable in this window. If so, the control needs a different witness, or a constructed case.
(b) The desk stopped opening on statements. `level_leave_dates` or `leg_statement_asks` no longer reaches
`advance`'s `missed` set. That would be a defect: a leaver's unpaid statement would never be dunned.
(c) Something else. Read SYN-2016-005's ledger and level schedule from the fixture's `walked["seen"]` before you
choose between them.

Done: the cause is named; if (b), it is fixed; and the reachability leg is green against a witness that the
code, not today's run, guarantees.

## Resolved 2026-12-12: (a), the world moved; the leg is re-keyed

Read on origin `6d4494328a`, in a clean worktree, with one 2016 run.
- **(b) is refuted.** `advance` still adds every `level_leave_dates` statement and every `leg_statement_asks` due to
  `missed`. The constructed leavers in `tests/company/billing/` (account statement, leg statement, paid, unpaid
  and paid on the due date) pass, 14 of 14. Opening a statement a day late (`missed_on(d) + 1 day`) reds 8 of
  them.
- **The cause is (a).** SYN-2016-005 has no bills in this run, so it is no longer in the 2016 population. The
  desk walks 270 accounts, 164 of them with a level schedule. Six left level DD in 2016:
  - SYN-2016-097 and PROS-2016-0313 were asked no statement debit.
  - SYN-2016-012's leg statement (GBP 15.04, due 1 Jul) fell due on an account a journey had held since 12 Mar.
  - SYN-2016-070, -244 and -360 had statements of GBP 1.43 to 1.90 and journeys already opened. Whether each
    journey was still open on its statement's due date was not read.

  No 2016 journey is owed to a statement, and the property holds: no opening is stray.
- **The fix is a re-key, not a code change.** The run's reachability leg now asks that a closing statement is
  *derived* from the walked ledgers. Without that, a fixture that lost the level schedule would pass by
  admitting nothing. Whether one *opens* a journey is the world's to decide. The code-guaranteed witness for
  the desk opening on one is the constructed leavers. The test is green on origin (3 passed, 2m40s).

For EP4 meter-debt: the desk does open on an unpaid closing statement. A book with no such opening is
reporting that its leavers paid or were already held. It is not reporting a ladder that never starts.

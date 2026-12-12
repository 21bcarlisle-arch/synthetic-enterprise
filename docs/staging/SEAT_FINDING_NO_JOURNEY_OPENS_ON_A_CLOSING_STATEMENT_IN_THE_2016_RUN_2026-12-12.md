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

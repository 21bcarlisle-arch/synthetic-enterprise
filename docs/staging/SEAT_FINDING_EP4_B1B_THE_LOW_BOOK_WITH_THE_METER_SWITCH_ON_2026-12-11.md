**Severity:** LATENT · **Lane:** C_customer_ops · **Epoch:** 2 · **Atom:** `EP4_collections_journey`

# EP4 B1b: run the low book with the meter switch on, and read the prepayment reopenings

Continuation of `SEAT_FINDING_EP4_A_PREPAYMENT_HOUSEHOLD_IS_DUNNED_AGAIN_FOR_ITS_METER_DEBT_2026-12-11.md`
(B1, still open). The switch `collections_journey.METER_DEBT_LEAVES_THE_LADDER` landed default-off in
`e3540f75c8`. Its control (`test_with_the_switch_on_the_ladder_sees_only_what_the_meter_does_not_carry`)
now covers meter, meter+excess, excess paid, neither, and plan. Knowledge page:
`docs/market_research/debt_and_collections.md`, "Debt moved onto a prepayment meter", choice 1.

**The run.** `tools/payment_behaviour_setting_book.py --setting low --out DIR` at origin/main, with
the switch on. The tool has no way to turn it on yet, so add one flag,
`--meter-debt-leaves-the-ladder`. It sets the module constant before the run. Leave the default off.
The 10 Dec low book took about 100 min and peaked near 7 GB (`.launch_records.json`, `ep4-l3-pair-low`).
Launch it through the longjob path, with its waiter, from an `origin/main` worktree.

**Prediction, written 2026-12-11 before the book exists.**
- P1. Of the prepayment exits, **0** reopen a journey within 1–4 days of the move on the carried
  debt. The 10 Dec low book had 14 of 14.
- P2. The run-loop-lag cause still shows. Some exits open a later journey on an excess, and no switch
  in `company/` can remove that. The cause: post-move bills were drawn as credit bills because
  `background/live_payment_triad.py::record_period` draws the next bill before the desk has decided
  the move. Expected: at least 1, and from the read in the parent finding, between 9 and 14 of the
  exits. Every such journey opens on an amount no larger than the overdue balance less the carried
  debt.
- P3. No journey on a meter account asks for more than its overdue balance less the carried debt
  (the same property the control asserts, at book scale).

If P1 fails, the switch does not reach the live walk, and that is the next defect. If P2 reads 0, the
lag was mis-attributed. Say so in the parent finding rather than counting it as B1 closing.

Done: the book is read and P1–P3 are scored beside this prediction, unrevised. The parent finding
records whether the switch can go default-on, which needs the director's sight only if a curriculum
value moves.

**The flag, and a side file (2026-12-11, worker tick).** `tools/payment_behaviour_setting_book.py` now takes
`--meter-debt-leaves-the-ladder` (default off; the counts' `applied` records it). Every book it runs also
writes `meter_accounts.json` before the counts: for each account the world moved onto a debt meter, the
move (day, GBP) and every bill of its legs as drawn (due, method, result, days late, settled_on) beside its
`household_payment_months` rows. With that file the book can separate P2's run-loop-lag bills (due after
the move, method not `prepayment`) from the straddling bill and from B1c (a pre-move bill's late success
settled after the move), none of which run_output carries. Queue state when this landed: the 14:53
`ep4-b1-low-at-f8c18db1c3` switch-off rerun was still held by "landings come before experiments", 8 h on.

**Its reader (2026-12-12, delivery lane).** This book had no reader. The continuation
`ep4-b1b-switch-on-book-read` now holds it: it is not drawn before
`/var/tmp/ep4-b1b-on/payment_behaviour_counts.json` exists, and it scores P1-P3 here, beside the
prediction and unrevised. This book predates B1d (`f1b8f738c`) and A (`ea5c54bce2`), so it grades
neither. Those wait on the post-A book queued at `481fe2191a`. Its prediction is in the parent finding.

**Relaunched after the 09:31Z restart (2026-12-12, delivery lane).** `ep4-b1b-low-switch-on-at-59f1bbda0`: it never started; its first launch died in the 09:31:46Z guest restart on 2026-12-12 before writing its artefact, so nothing was read from it. It was relaunched between 12:51Z and 12:58Z through `background.launch_long_job` (delivery lane, `relaunch-the-supplier-readings-the-0931-restart-killed`) at the same sha, command and artefact. **The relaunch is the first reading, not a second look at an answer**; the predictions above stand unedited. `/var/tmp/ep4-b1b-on-wt` was recreated at 59f1bbda05 with the one-line `triad.records` writer patch the EP4 A finding records (9b484b7122's line, uncommitted, post-run writer only), run with `--setting low --meter-debt-leaves-the-ladder`.

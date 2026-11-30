**Severity:** BLOCKING · **Lane:** W2_customer_generator · **Epoch:** unassigned · **Atom:** `unminted`

# An incoming occupant who leaves on an SVT segment is never notified to the company as a loss

**Found** 30 Nov, when a landing's gate went red on
`tests/simulation/test_registration_loss_feed.py::test_every_departure_reaches_the_company_as_exactly_one_notice_per_supply_point`.
The test is red on origin `102d24df5f` as well (run in a clean origin worktree), so it was red
for every landing whose selection reached it. My prediction was that the landing's DD4b 0.02
change caused it. That was wrong: origin is red without it.

**What.** `OCC-537536facbde` moves in at `SYN-2016-214` (account opened 2016-10-13, supply from
2016-11-03), is on the default tariff, and leaves on its SVT segment on 2017-01-01. It is in
`churned_billing_accounts` and `svt_departures`, but there is no registration-loss notice for it.
`_notify_registration_loss` resolves the household's points from `elec_schedules` and
`gas_schedules`. An incoming occupant's legs are pushed straight into the heap and are in neither,
so it found no point and sent nothing. The won-switch site already names its points for the same
reason. The SVT and renewal sites did not.

**Fix.** The notice also offers the household's move-in legs (`_move_in_entry`) from their
`supply_start`. The test is green with the fix, and red without it on origin.

**Not established:** which commit made this household leave inside the 2016-17 test window. The
gap is older than that commit, and the commit only exposed it. Bisecting costs about 7 minutes per
point, and the fix does not need it.

## Done

Fixed in the same commit as the fix-0 P9 grade, in `simulation/run_phase2b.py::_notify_registration_loss`. The test is green.

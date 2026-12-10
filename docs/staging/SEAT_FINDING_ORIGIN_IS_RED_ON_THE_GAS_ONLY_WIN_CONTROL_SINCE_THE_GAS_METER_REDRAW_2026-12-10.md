**Severity:** LATENT · **Lane:** E_finance_treasury · **Epoch:** 2 · **Atom:** `EP5_settlement_true_ups` (follows delivery-lane direction `ep5-feed-lands-and-the-before-leg-queues`)

# Origin is red on the gas-only win control since the gas-meter redraw (2026-12-10)

**What was measured.** On clean origin/main 33076b7c7c (9 Dec), the test alone, 803 s:
`tests/simulation/test_run_phase2b.py::test_a_win_from_a_gas_only_household_is_supplied_as_gas`
fails its reachability leg, "no gas-only win in the window". The 2016-2018 window now holds 4 wins
and none of them from a gas-only household. The EP5 in-loop feed's landing unit (9 Dec 05:31-05:58)
was refused on this test alone, 1 of 1,232; the feed is default-off and identical when off, so the
red is origin's.

**Probable cause, not bisected.** `857de9a4e7` (W2_30: the book draws its gas meter given the
dwelling), landed with no tests selected. It redraws every premise's meter, so which customers churn
and which the funnel wins moves; it does not touch the win path itself.

**Why it matters beyond the red.** The control's reachability leg rests on a seed happening to win
a gas-only household in a three-year window. Any change to the draw can take that away, and then
every landing that selects `test_run_phase2b` is refused for a defect nobody made. The branch has
no unit-level case.

**The work.** Make the gas-only branch of `_supply_won_switch` reachable by construction: a
unit-level gas-only case of the branch, and never by weakening the reachability leg.

**Done when** the gas-only test is green on origin and a gas-only won switch is exercised by a test
that does not depend on which households the window happens to win.

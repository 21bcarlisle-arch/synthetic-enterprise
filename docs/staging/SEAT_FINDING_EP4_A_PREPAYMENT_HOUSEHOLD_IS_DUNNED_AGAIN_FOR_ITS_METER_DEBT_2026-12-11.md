**Severity:** BLOCKING · **Lane:** C_customer_ops · **Epoch:** 2 · **Atom:** `EP4_collections_journey`

# A prepayment household is dunned again for its meter debt, and an active plan hides new arrears

Found by the 11 Dec blind collections-head Expert Hour on the low/high take-up pair
(`/var/tmp/ep4-l3-pair/{low,high}`, code `94462e3c5d`), and verified by the seat against the code and the low book.
EP4 is held at L2. The full verdict is in `docs/design/simplifications/EP4_collections_journey.yaml`.

**B1 (a defect, so it can be built now).** `company/billing/collections_journey.py:910` holds a new journey
for an account with an ACTIVE plan (`held_by_plan`), but not for an account in `self._meters`. The
`prepayment` exit leaves the debt overdue on the credit ledger. ACC-SYN-2016-012 (low) had its meter
fitted on 2017-04-16 at GBP 384.11. A new journey opened on 2017-04-18 at 384.11, day 215, and went
straight to the top rung. A plan was then agreed on 2017-05-24 for 402.54, while the meter was
deducting. 14 of 14 prepayment exits at low and 12 of 13 at high reopen within 1–4 days.
Done means: debt moved onto a meter is recovered on the meter and leaves the credit ladder. One
control covers the whole partition (meter, plan, neither), and a book shows 0 reopenings.

**B2 (a design, so K8 comes first).** An active plan blinds the desk: `_read_instalments` reads the
instalments and never the ongoing bills. As a result a "kept" plan does not cure: 21 of 39 kept plans
at low, and 27 of 42 at high, built new arrears under the plan. One example is ACC-SYN-2016-070
(high): it agreed 4.09/month on 2016-05-17 and reappears on 2018-04-17 at 1,619.42, day 336. The
practitioner rule is that a plan covers the arrears plus ongoing use, and that missing the ongoing
bill is a breach. Before any build, a knowledge page has to establish this from SLC 27.8 and Ofgem's
debt guidance. The instalment's sizing (debt over 10.6 or 22 months, with no view of consumption)
belongs on the same page.

**Why BLOCKING:** the published book's bad debt and net may be wrong, because a meter account is recovered twice (plan instalments and meter deductions on one debt).

**What is not wrong:** no meter without Consent; no agency on a supplied account; no escalation on a
PSR hold or after a final bill; every offer answered at both ends.

**B2 status (2026-12-11, worker tick).** K8 page: `docs/market_research/debt_and_collections.md`, "What a
repayment plan covers, and when a missed ongoing bill breaks it". The Ofgem Jan 2025 supplier/adviser
guide names leaving ongoing energy out of ability to pay as poor practice. No published text says in
terms that a missed ongoing bill breaks a plan (GAP B2-1), so that rule is carried on the practitioner
and the Breathing Space analogue. Built: `CollectionsJourneyDesk._break_plans_on_ongoing_miss`. A bill
missed under an ACTIVE plan breaks the plan that day, and the journey reopens carrying `plan_broken`.
Control: `test_a_plan_holds_only_the_debt_it_covers`. Not yet measured: how many of the 21/39 and 27/42
are caught, and how early, on a rerun of the pair. B1 (meter accounts reopened) remains open.

**B1 status (2026-12-11, delivery seat).** Built: `CollectionsJourneyDesk._held_by_meter`. A new journey
is not opened while the overdue balance is no more than the debt the desk moved onto a meter less what the
meter has recovered (`_meters` now carries the GBP recovered as well as the count). That stops the
reopening the Expert Hour found, the one on 2017-04-18 at the moved GBP 384.11. Control:
`test_debt_on_a_meter_leaves_the_credit_ladder`, which covers meter, meter plus an excess, plan and neither.
Three mutations each red it: dropping the hold, holding every meter account, and never counting the
deductions.

**B1 is NOT closed by this. Residual, B1b (a design question, carried to the rerun).** In the low book the
world keeps issuing CREDIT bills after the move: 012's overdue climbs from 384.11 to 388.61 on 05-18 and to
402.54 on 05-24. Once the overdue passes what the meter carries, the hold releases. The journey it opens is
then dunned on the WHOLE balance, aged from the oldest bill, which is the meter's own debt. So 012 would
still reopen on 05-18 near day 214 and agree a plan over meter debt. Two causes are possible, and they are
not yet separated:
(a) Ongoing use of a household on prepayment should be prepaid, not billed on credit. That is a billing
fidelity question for whoever issues those bills.
(b) Debt moved onto a meter should leave the credit ledger at the move: a transfer to the meter's
debt-recovery record, with deductions recovering it there. That would let the ladder see only the post-move
arrears, correctly aged. It changes what the book counts as cash and bad debt, so it needs K8 first.
The low-book rerun (`ep4-b1-low-book-reopenings`) measures how many of the 14 reopenings this build
removes and how many survive as B1b.
Prediction, written before the rerun: the 1–4 day reopenings at the moved amount fall to 0, and fewer than
half of the 14 accounts reopen later on an excess.

**Baseline read before the rerun, and a correction to the prediction above (2026-12-11, worker tick).**
The rerun was queued at `f8c18db1c3` in a clean worktree as `longjob-ep4-b1-low-at-f8c18db1c3`, artefact
`/var/tmp/ep4-b1-low/payment_behaviour_counts.json`. The readout is `/var/tmp/ep4-b1-read/count_reopenings.py <run_output.json>`.
For each `prepayment` exit, it lists every later journey on that account with its opening overdue. A journey is
WITHIN when that overdue is no more than the moved amount. That is an upper bound on what the meter carries,
because deductions are not in run_output, so the test errs against the fix. Read on the 94462e3c5d low book:
14 prepayment exits. 15 later journeys: 6 WITHIN (012, PROS-2016-0187, 352, OCC-52fb, and PROS-2019-0302 twice)
and 9 above. The 9 above are on 9 distinct accounts: 070, 003, 538, 518, 380, 001, 441, OCC-9853 and 227.
Their excesses run from GBP 24 to 232, and 6 of them open within 1–3 days of the move.
The ones above go on to dun the meter's debt. 070 agreed a plan on 1,002.29 against 957.98 moved. 518 agreed one
on 2,786.06 against 2,642.83 moved.
**So "fewer than half of the 14 reopen later on an excess" was already false at the old code (9 of 14), and the
`_held_by_meter` build cannot lower it.** It only holds journeys at or below the carried debt, so the 6 WITHIN
cases either vanish or come back later as an excess (012 on 05-18 at 388.61).
Corrected prediction for the rerun: WITHIN = 0, and between 9 and 14 of the 14 accounts open a journey on an
excess. Every one of those dunns the meter's debt too. B1 cannot close on this rerun. It closes only once B1b
(a) or (b) is built.

**B1b settled: two causes, one world-side and one (b). The first is the world's run loop drawing the next bill
before the desk has decided the move (2026-12-11, delivery lane, read-only).**
The bills are not issued by `company/billing`. Every bill, and its payment outcome, is drawn in
`background/live_payment_triad.py::record_period`. It asks `on_meter(account_id, due_date)` at the
top of the call (line ~1603), and a bill due on or after the move is drawn as `PREPAYMENT`, paid
before use. That rule is right. The defect is ORDER. The desk is walked only at the END of that
call, and only through the PREVIOUS due date (line ~2185). So the move, on day D(n-1)+1, is decided
while the bill due D(n+1) is being recorded. By then the bill due D(n), and in the same call D(n+1),
were already drawn as credit bills (pay-on-receipt, through the budget). One or two bills per leg
that fall due after the move are drawn as credit bills, and they fail like any other credit bill.
Those are 012's 384.11 -> 388.61 -> 402.54: post-move bills (net of the meter's deductions) that
no meter ever paid.
Evidence. A reproduction on the existing harness
(`tests/background/test_a_debt_on_a_meter_is_recovered_by_weekly_deductions.py::_run(1.0)`;
probes `/var/tmp/ep4-b1-read/probe{,2}.py`, run from the repo root): RESI00012 moved on 2020-11-29,
and its 2020-12 bill (due 12-28) is recorded `standing_order`, `debt_meter=False`. The harness
bills the whole year before its final walk, so this shows the mechanism in its extreme form. On
012 the inference is the one-bill lag, not a whole year. That 012's own ledger shows exactly this
is NOT yet checked: run_output does not carry `household_payment_months`.
So the fix for the post-move part is world-side, in the run loop, and K8 is not needed for it.
~~The ledger transfer (b) is not the cause. ... It is not needed for B1 to close.~~ **Corrected the
same turn: (b) IS still needed.** The first bill after an exchange covers days BEFORE it (012's
April bill runs 04-01 to 04-30; the meter was fitted on 04-16). That part is real credit debt,
billed after the move. A real supplier closes the credit meter on the exchange read and, as
practitioner practice, usually adds the unpaid closing amount to the meter's debt. That practice is
not yet sourced, so K8 comes first. Until then the desk's ledger cannot tell meter debt from the
closing bill, and it duns the whole balance aged from the oldest bill once the hold releases. So B1
needs both: the run-loop fix (the post-move days, prepaid) AND (b) (the closing bill, and the ledger
the ladder reads).
Fix shape, for the next turn. When the desk records a move (`HouseholdPlanBook.record_meter`), any
bill of that account already drawn with due >= move is re-settled as prepaid on its due date. Or,
equivalently, the account is walked up to the day before a bill's due date before that bill is
drawn, within `_walk_bound`. The control is the partition: a bill due before the move stays a credit
bill; a bill due on or after it is `PREPAYMENT` in `household_payment_months`; and an account that
never moved is untouched. All three are asserted together, on the harness above with the walk
interleaved.
Approximation to state on the fix: keying on due date treats the first post-move bill's pre-move
days as prepaid. A real exchange closes the credit meter on a read and bills those days on credit,
usually adding them to the meter's debt. The approximation errs in the household's favour.

**B1c, seen in the same probe and not yet checked on a book.** RESI00012's pre-move bills
p24248-p24250 were drawn as LATE successes (days_late 90, 74, 46). That cash (3 x 120) crosses after
the move, on 12-27, 01-10 and 01-13. Yet it was inside the 443.54 the meter recovers.
`repays_through_plan` withdraws a failed bill's lump after a move, but not a late success. The
household pays that debt twice in the world. This is a candidate for the "recovered twice" worry
behind BLOCKING, and needs checking on the low book before it is called a defect.

**Correction to the size of the run-loop part (same turn, before any fix).** Above it says "one or two
bills per leg". That holds for a single-fuel account. `_walk_bound` is the earliest last-posted due
over ALL the account's legs. The run posts an electricity term before the gas term that started with
it, so on a dual-fuel account (012 and 012g are one) the walk waits at gas's last due. The move is
then decided while gas is posted, after the electricity term's later bills were already drawn on
credit. Most of those credit draws succeed, so the overdue does not show them. The cost is a
household paying on credit for use that its meter should have prepaid, and an occasional failure
that the desk duns. Which part of 012's 4.50 and 13.93 is the straddling bill's pre-move days (b)
and which is post-move use drawn on credit is NOT yet separated. The next book needs
`household_payment_months` (method, debt_meter, paid) written beside run_output to separate them.

**B1b (b) built behind a default-off switch (2026-12-11 evening, worker tick).**
`collections_journey.METER_DEBT_LEAVES_THE_LADDER`: the ladder's view of a meter account sets the
carried debt aside, oldest bills first. On a GBP 100 move with GBP 60 unpaid after it, the switch-off
journey opens on GBP 115 at day 153 and goes straight to the top rung. Switched on, it opens on GBP 60
at day 1 and offers a plan on the 60. Control:
`test_with_the_switch_on_the_ladder_sees_only_what_the_meter_does_not_carry` (meter, meter+excess,
the excess paid, and no meter). Three mutations each red it: the set-aside not reaching the view,
carried read at the walk's end, and the cure asking the whole ledger.
**A defect found and fixed on the way, which also affects the switch-off hold.** The carried debt was
`meter[3]`, which counts every deduction read through the walk's END. A walk reads the meter before it
steps, so at 06-16 in a walk to 09-30 the carried debt read 0 where 55 was right, and `_held_by_meter`
let go early. It is now dated to the step.
**Still open:** (1) the run-loop lag, which is world-side and not built; (2) switching it on, which
needs the rerun to read 0 meter-debt dunning on the low book with the switch on; (3) B1c. B1 does not
close on this commit.

**The control's plan leg, and the rerun queued (2026-12-11, late, worker tick).** With the switch on,
the B1b control had no plan leg. When one was added, a mutation that bypassed the plan hold with the
switch on still passed. The cause was a missing test, not an equivalence. A journey closed on
`arrangement` is never stepped again, so the hold was never asked. The plan leg now carries a paid
GBP 20 ongoing bill that steps the walk while the plan's debt is overdue (the hold is asked on 06-16,
with the plan ACTIVE). The mutation now reds it: `[1,2,2,1,2]` against `[1,2,2,1,1]`. The low-book
rerun with the switch on, and its prediction (0 reopen within 1–4 days; the run-loop-lag cause still
shows), is `SEAT_FINDING_EP4_B1B_THE_LOW_BOOK_WITH_THE_METER_SWITCH_ON_2026-12-11.md`.

**The book can now separate the causes (2026-12-11, late worker tick).** The run-loop fix was not built
this tick. Moving the end-of-call walk to the top of `record_period` removes only the single-leg lag
(the bill due D(n) is still drawn before a move dated D(n-1)+1 is decided). It also leaves the dual-fuel
lag, where `_walk_bound` waits for gas, untouched. So the fix belongs in the posting order or the
re-settle shape above, and it should be sized on a book's numbers before it is cut. Built instead: the
book tool's `--meter-debt-leaves-the-ladder` flag and its `meter_accounts.json` (see the B1B finding).
B1 stays open.

**B1c read on the harness, and two more routes to "recovered twice" (2026-12-11, late worker tick).**
The switch-on low book (`ep4-b1b-low-switch-on-at-59f1bbda0`) was queued at 22:59 and the switch-off rerun
is still held, so nothing was read off a book this tick. Probes: `/var/tmp/ep4-b1c/probe{,2}.py`, on the
deduction harness's `_run(1.0)`, run from the repo root.
- **B1c is real on the harness, at 1 of 8 moved accounts.** RESI00012 moved on 2020-11-29 with GBP 443.54.
  Three pre-move bills were drawn as late successes whose cash is valued after the move (days_late 90, 74,
  46). A late success crosses with its bill in `record_period`, so `repays_through_plan`, which withdraws
  only a held lump, never sees it. The meter also recovers the full 443.54. Whether the low book has any
  such account is read off `meter_accounts.json` (days_late, settled_on) when the switch-on book lands.
- **A, the closed-account write-off reads a ledger without that walk's deductions.** All 8 moved accounts
  end the harness in credit by exactly what their meter took. For example, RESI00015 was billed 1,440,
  received 1,440 in cash including 120 from the meter, and 120 was written off on 2021-12-14. The harness
  bills nothing after Dec 2020, so each account counts as closed a year on. `_read_meter_recoveries` posts
  deductions only at the END of a walk, after every step in it, so the write-off step on 12-14 counted
  the meter's debt as owed. This is harness-shaped, because the harness walks nothing for a year. In a book
  the gap is at most one walk's deductions at a closed account's write-off. It is the same class as the
  `_meter_carried` dating fix, but on the write-off path. It is not built: the fix is to post deductions
  valued on or before each step before taking it, which changes every meter account's walk. That needs the
  book's numbers first.
- **B1d, built: the world's meter kept deducting after the household left.** `meter_recoveries` had no
  end. A departed household kept repaying through a meter at a premise it no longer lived at, and the desk
  posted that as cash. This was found by reading the code; how many book accounts it touches is not
  measured. K8: `debt_and_collections.md`, "When the household leaves, the meter stops recovering its
  debt". The source is Citizens Advice on moving home (the supplier clears the meter's debt for the new
  occupier). When deductions stop is GAP B1d-1. Built: `HouseholdPlanBook.record_supply_end`, told by
  `LivePaymentTriad.close_account`. `get_meter_recoveries` reads `recovery_ends_after`, the earlier of a
  pause and the last day supplied. Controls: `test_a_meter_takes_no_deduction_after_its_household_left`
  (left, stayed, paused-then-left) and `test_closing_an_account_tells_the_meter_the_last_day_supplied`.
  Three mutations each red one: the seam ignoring the leaving, the later of pause and leaving taken, and
  the close not told. The queued switch-on book runs at 59f1bbda0 and does NOT carry this.
B1 stays open: the run-loop lag, B1c and A all wait on the switch-on book's `meter_accounts.json`.

**A built: a meter fitted inside a walk posts its deductions at each step (2026-12-11, night worker tick).**
The previous tick held A until the book's numbers were in. That book is still queued behind memory: the two
EP5 books and an 11.2 GB job sit ahead of it, and the "landings first" pids in its log are recycled. A is the
same class as the `_meter_carried` dating fix, and that fix was built without a book, so A was built on the
harness. The mechanism, read in the code: `advance` posts deductions at the top of a walk only for a meter
that already exists. A meter fitted by a step INSIDE the walk has its deductions posted after the last step,
so a closed-account write-off later in that walk counts them as owed. Harness before the fix
(`/var/tmp/ep4-a/probe.py`): 7 of 8 moved accounts wrote off exactly what the meter took, GBP 873.36. 012
wrote off 83.54, so GBP 956.90 in all. After the fix: 0. Built: `CollectionsJourneyDesk._post_meter_deductions`
(split out of `_read_meter_recoveries`). Before each step, it posts the deductions valued by that step's
day, capped at the day before the walk's end. That cap matters because a moratorium pause found at the end
stops deductions from that day on. Unmoved accounts are still written off, each to a balance of 0.00.
Control: `test_a_write_off_never_takes_what_the_meter_already_recovered`. It asserts that no write-off leaves
the account in credit on its own day, and it includes a leg showing write-offs still happen. Two mutations
each red it: dropping the per-step post, and posting only through the walk's start.
**Corrected before landing.** The first cut set the read cursor to the row count of each read. A step
reads to an earlier day than the walk's top, so the cursor went backwards and the walk's end posted the
same deductions again: GBP 170 on a GBP 100 debt. The commit gate refused that version on the B1b switch-on
control (opened on 75 at day 153, not 60 at day 1). The cursor now never moves backwards, and that control
reds on the old line.
**What this shows about B1c.** 012 now ends GBP 253.02 in credit (billed 1,440, credits 1,693.02). The old
write-off had hidden part of that. The surplus is B1c: pre-move late successes and the meter both repaid one
debt. That is now on the ledger rather than inferred. It is still unbuilt, and its book count waits on
`meter_accounts.json`.
**Book effect not measured.** In a book, walks are about monthly, so the move and a later step share a walk
only within that month. The queued switch-on book (`59f1bbda0`) does not carry this fix. Still open: the
run-loop lag, B1c, and switching the ladder default-on. B1 stays open.

**The post-A book, and what it must show (2026-12-12, delivery lane, written before the book exists).**
The queued switch-on book (`ep4-b1b-low-switch-on-at-59f1bbda0`) predates B1d (`f1b8f738c`) and A
(`ea5c54bce2`), so it cannot grade either. One more low book with the meter switch on is queued at
`481fe2191a`, which carries both: job `ep4-post-a-low-switch-on-at-481fe2191a`, worktree
`/var/tmp/ep4-post-a-on-wt`, artefact `/var/tmp/ep4-post-a-on/payment_behaviour_counts.json`. Its
readout is fixed now: `/var/tmp/ep4-post-a-read/read.py <out dir>`, run from the book's worktree root.
The script's docstring holds the definitions. It reads one fixture without error. On the 94462e3c5d low
book's run_output it reads: R within 1–4 days at or below the moved debt 4, WITHIN 6, above 9; and 1
write-off on a moved account (ACC-SYN-2016-003, GBP 764.12 on 2019-01-07 against 893.13 moved).
`481fe2191a` also carries four red world/billing controls (the LATENT finding in that commit). They are
not EP4's, but they move the book's totals, so this book's bad debt is not compared with earlier books.
- **R.** Prepayment exits 12 to 16. Reopenings within 1–4 days at or below the moved debt: **0**.
- **A closes** when write-offs on moved accounts are at least 1 **and** violations are **0**. A violation
  is a write-off above (debt − meter recovered + post-move unpaid). Recovered is taken at the larger
  fuel's weekly rate, which errs against the fix. If no moved account is written off, A is **not graded**
  at book scale ("we cannot tell"). It then rests on its harness control alone, and the finding says so.
  Prediction: 1 write-off on a moved account, 0 violations.
- **B1c cannot close on this book, because it is unbuilt.** The book sizes it. Prediction: **1 to 4** moved
  accounts with a pre-move bill whose late cash settles on or after the move (the harness had 1 of 8). If
  it reads at least 1, B1c is a defect to build, and it closes on the next book reading 0. If it reads 0,
  B1c is recorded as not reached at low (0 of N moved accounts), with no claim beyond that, and it stays
  LATENT on the harness.
- B1d is not graded: no earlier book carries a field that would show deductions after leaving.
The reader is the continuation `ep4-post-a-low-book-read`.

**B1c built: the meter never takes the account into credit (2026-12-12, worker tick).** Neither book had
landed (`/var/tmp/ep4-post-a-on/` is empty), so B1c was built on the harness, as A was. K8:
`debt_and_collections.md`, "The meter never recovers more than the account owes" (GAP B1c-1: no published
text on cutting a meter's debt when it is paid another way). The fix is company-side, because the meter
takes the debt the supplier programs and the seam is told it at every read.
`_post_meter_deductions` now tells the meter min(moved debt, already taken + the ledger balance owed on the
read day). Harness (`/var/tmp/ep4-b1c-cap/probe.py`): RESI00012 went from 336.56 taken (43 deductions in
credit, ending GBP 253.02 over) to 83.54 taken (443.54 − 360 of late cash), ending 0.00. The other 7 moved
accounts are unchanged, each recovering its full debt. Controls:
`test_the_meter_never_takes_the_account_into_credit` (the full-recovery leg and the cut-short leg, both
taken) and `test_a_meter_read_twice_still_takes_what_it_is_owed`.
Mutations: with no cap, both controls red. A cap of `owed` alone, which forgets what was already taken,
reds the second control only. The harness reads all of an account's deductions in one call, so it missed
that mutation: a missing test, now added. Clamping `owed` at 0 is an equivalence. A negative `owed` already
gives a schedule no longer than what has been read, so nothing posts.
**The prediction above still stands for the post-A book**, which does NOT carry this (1–4 moved accounts with
pre-move late cash settled after the move). The cap ends double recovery in either case. On a book carrying
this commit, B1c is graded as 0 moved accounts with a deduction taken while in credit.
Still open: the run-loop lag (world-side) and switching the ladder default-on. B1 stays open.

**Both queued switch-on books would have lost their meter side file (2026-12-12, worker tick).** Neither book
had started: both are still waiting for memory. While adding a run-loop-lag section to the readout, I ran
`meter_accounts` on the deduction harness, and it raised `TypeError: 'list' object is not callable`.
`LivePaymentTriad.records` is a property, and the writer called it. Every real book writes `run_output.json`,
then raises here, so it writes neither `meter_accounts.json` nor its counts artefact. R would still have been
readable. A, B1c and the lag would not. Its control faked `records=lambda: records`, so the fake encoded the
same wrong call and passed. Fixed in `tools/payment_behaviour_setting_book.py`. The fake now matches the
property, and a second control runs the writer on the real harness triad. Restoring the call reds that control.
The same one-line fix is applied, uncommitted, in both queued worktrees (`/var/tmp/ep4-post-a-on-wt`,
`/var/tmp/ep4-b1b-on-wt`). It touches only the post-run writer, so the world and company code each book runs
is still its stamped commit's. To reverse it: `git -C <wt> checkout tools/payment_behaviour_setting_book.py`.
**Two readout definitions corrected before any book** (`/var/tmp/ep4-post-a-read/read.py`, fixture
`/var/tmp/ep4-lag-fixture/`, built from the harness by `make.py`):
- B1c required `settled_on`, but a late success crosses with its bill and carries `settled_on=None`. It read 0
  on the harness. Its cash day is now `due + days_late`. It now reads RESI00012's three bills (cash on 12-27,
  01-10 and 01-13), which is what the B1c probe found.
- A read `paid`, which is a bool, as GBP. `billed − True` set the bound to the whole bill less GBP 1 on PAID
  months as well, which erred for the fix. The post-move unpaid amount is now the billed GBP of FAILED
  post-move months. A failed bill that is later repaid still counts, so the bound errs slightly for the fix.
**L, the run-loop lag, added to the readout, with its prediction filed before either book exists.** A lag bill
is a bill on a moved account with due ≥ moved_on whose method is not `prepayment`. They are counted by fuel,
with failures, and with a span from the move to the last such bill's due. On the harness: 1 of 8 accounts,
1 electricity bill, 29 days.
Mechanism read in the code: the run posts each term whole (`run_phase2b`'s `all_terms` loop). For a dual-fuel
account, `_walk_bound` waits at gas's last due, so the move is decided while gas is posting, after the whole
electricity term has been drawn.
Prediction for the post-A low book: (L1) at least one dual-fuel moved account has an electricity lag span over
60 days; (L2) electricity lag bills outnumber gas lag bills; (L3) no account has more than 2 gas lag bills.
What would change the fix: if L1 and L2 hold, walking the desk at the top of `record_period` cannot close the
lag. The fix then has to be the re-settle shape, or posting both fuels month by month. If every span is 31 days
or less, the top-of-call walk is enough.

**Parked to 2026-12-13: nothing more can be built until a book lands (2026-12-12 02:20, worker tick).** All
three low books are still queued and none has started (`ep4-post-a-low-switch-on-at-481fe2191a`,
`ep4-b1b-low-switch-on-at-59f1bbda0`, `ep4-b1-low-at-f8c18db1c3`). The box had 16.8 GB available. The
admission sum (59 GB "resident") counts earlier queue waiters at their declared peaks, and two books are
running, so this is the queue's FIFO order working as designed, not an accounting defect. What is still
open is each book's to settle. The run-loop lag fix is chosen by L1–L3. Switching the ladder on needs R = 0.
A and B1c are graded on the post-A book. B2's catch rate needs a rerun. Each book has a reader continuation
held on its artefact (`ep4-post-a-low-book-read`, `ep4-b1b-switch-on-book-read`,
`ep4-b1-low-book-at-f8c18db1c3-read`). Without the park, the draw re-picks this item every tick, and each of
those ticks spends itself finding this out again. The B1c cap (`dc76ce74ae`) already ends the double recovery
behind BLOCKING. Reverse the park with `python3 -m background.work_items --reopen <id>`.

**Relaunched after the 09:31Z restart (2026-12-12, delivery lane).** `ep4-b1-low-at-f8c18db1c3` and `ep4-post-a-low-switch-on-at-481fe2191a`: neither had started; its first launch died in the 09:31:46Z guest restart on 2026-12-12 before writing its artefact, so nothing was read from it. It was relaunched between 12:51Z and 12:58Z through `background.launch_long_job` (delivery lane, `relaunch-the-supplier-readings-the-0931-restart-killed`) at the same sha, command and artefact. **The relaunch is the first reading, not a second look at an answer**; the predictions above stand unedited. Both worktrees were gone and were recreated at their shas. The post-A worktree carries the same one-line `triad.records` writer patch recorded above (9b484b7122's line, uncommitted, post-run writer only). The f8c18db1c3 tool has no meter writer, so it needs no patch.

**Severity:** RECORDED · **Lane:** C_customer_ops · **Epoch:** 2 · **Atom:** `EP4_collections_journey`
**Item:** `ep4-grade-the-psr-hold-book` · Graded against `SEAT_PREREG_THE_PSR_HOLD_ON_A_BOOK_2026-12-08.md`,
which was landed before the run.

# Result: the PSR hold fires on a real book and binds. One of the two predicted rows did not appear, because that account never fell into arrears in this run

## The run

`simulation.run_phase2b.main(report_end='2017-06-30')` on origin/main `b4435cb97c` (contains the
1adcbe0590 wiring), long job `psr-hold-book-2017h1`. It ran 297 s and the outcome was SURVIVED. It
produced 77 collections journeys, 73 of them residential. Output: `/var/tmp/psr_hold_probe/out.json`,
read by `/var/tmp/psr_hold_probe/analyse.py`. Disclosure was re-derived with
`vulnerability_state(household_of(...), 20260724).discloses_psr`.

## Prediction beside result

| # | Predicted | Observed | Verdict |
|---|---|---|---|
| 1 | 2 rows with ground `priority_services_register`: ACC-PROS-2016-0072 and ACC-PROS-2016-0374, both at `final_notice`, dated near the base | **1 row**: ACC-PROS-2016-0072, `final_notice`, on 2016-09-09 (the base date exactly), overdue £47.49, journey opened 2016-05-24. The account is a discloser | **MISS (1 of 2)** |
| 2 | Neither account reaches `final_notice` or `prepayment_or_debt_agency` | 0072's journey stays at `repayment_plan_offer`/`reoffer` up to 2017-06-22 and has no escalation stage. No discloser reaches an escalation rung | HOLDS |
| 3 | 0 `small_balance` rows | 0 (Counter shows only `priority_services_register`) | HOLDS |
| 4 | Every non-discloser that escalated in the base window still escalates | Base window (≤2017-06-30): 11 escalating accounts. Run: 9 escalating accounts, exactly the base 11 minus the two disclosers (PROS-0314, PROS-0357, SYN-003, -012, -054, -149, -276, -306, -360) | HOLDS |

None of the refutation conditions fired. There are not 0 PSR rows, no discloser reached
`final_notice`, no PSR row is on a non-discloser, and no non-discloser escalation was lost.
**The guard can be taken on a real book, it binds when taken, and it does not over-fire.**

## The miss, kept in plain view

The pre-registration said ACC-PROS-2016-0374 would produce a held row near 2017-04-03. In this run,
**0374 has no collections journey at all** in the window. It is still a discloser at seed 20260724,
so the key is not crossed. In the base book (856758c1e9), it had a journey that opened 2017-01-18 and
cured, and then one that opened 2017-03-22 and reached `final_notice` on 2017-04-03. Neither journey
exists here. So the hold did not have to act on 0374: the account never fell into arrears in this
window.

That puts the cause upstream of the hold, in the code drift between 856758c1e9 and b4435cb97c. The
pre-registration allowed that drift to move dates. **It did not foresee drift removing an arrears
episode outright.** That was an error in the prediction's frame, not in the wiring. `out.json`
carries only journeys, so I cannot yet say which change removed the episode (candidates: anything
that moves 0374's bills or payments, such as the meter-exchange routing on by default since
41edb5fcd5). It does not matter to the question asked: the question was whether the hold fires and
binds, and it does.

## What this closes

1adcbe0590's wiring now has a book-level witness beside its unit control. One PSR row in a 2016–2017H1
book against a rate prediction of ~16 accounts over the full decade is consistent with the base
window, which held only two disclosers' escalations. No rate is claimed from n=1.

The probe worktree `/var/tmp/psr-hold-book-wt` was removed. Its `sim/cache` and `company/data`
symlinks were removed as links first, and the shared-tree targets are intact.

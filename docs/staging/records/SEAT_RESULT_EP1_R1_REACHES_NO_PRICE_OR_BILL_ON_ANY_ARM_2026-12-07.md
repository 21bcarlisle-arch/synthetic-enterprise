**Severity:** RECORDED · **Lane:** B_commercial · **Epoch:** 2 · **Atom:** `EP1_clv_three_horizon` · **Claim:** `ep1-r1-reaches-a-price-before-its-value-pair`

# Result: R1 cannot reach a price or a bill on any arm, so no paired R1-on/R1-off run is pre-registered (7 Dec 2026)

Traced on `origin/main` at `a2e997fff2` (worktree `/var/tmp/se-r1reach-wt`). Probe:
`/var/tmp/se-r1reach-probe/` (`r1_sentinel.py`, `test_positive_control.py`, `reads.jsonl`).

## For the director, in plain English

The shock-months rate (R1, switch `EP1_SHOCK_MONTHS_SET_ASIDE_IN_THE_VALUATION`) is read in one
place only: the end-of-run valuation of the book. That valuation runs **after** every renewal has been
priced and every bill has been built, and nothing reads it back. Switching R1 on changes one published
table (`three_horizon_clv`) and nothing a household pays. That is true on `value_arm_capped` and on
every other arm.

So the paired run the open concern proposes would read +0.000 on household saving and on margin, by
construction, as A4 did. It is not pre-registered and not launched.

**Value or transfer (M2):** neither, and this time it is structural, not empirical. A valuation that
no decision reads moves no pound. The concern `outside-the-23-oct-ruling-the-prereg` says the switch
"moves an input to pricing". **That is a factual error, corrected here.** It moves an input to a
published valuation. R1's held-out lift (+0.168) is a ranking accuracy on a report. Whether it
creates value or aims transfer more precisely can only be asked of a build that wires the valuation
into a decision, and no such build exists.

## The trace, in code (`origin/main` `a2e997fff2`)

1. **The one reader.** `company/analytics/customer_value_view.py:203-207`: the flag picks `margins`
   (R1 with R0 fallback, or R0), and `margins` goes only into `estimate_book` (`:208`), which returns
   `three_horizon_clv`. The flag's other read (`:229`) is the label `in_use`. `enterprise_value`,
   `churn_risk`, `cost_to_serve` and `home_move_win_rates` are built before it and do not take
   `margins`. A repo-wide grep for the flag name over `*.py`, `*.yaml` and `*.json` finds no other
   reader in code (one test, and direction/site prose).
2. **The one caller.** `build_customer_value_view` is called once, at
   `simulation/run_phase4c_on_phase2b.py:910`. In `main()` that comes after the whole world run
   (`:577`, `run_phase2b(...)`, or the kept `phase2b_run` copy at `:579-584`, where every renewal is
   priced) and after billing (`:603`, `build_monthly_bills(...)`). Nothing between `:910` and the return
   rebuilds a bill or re-prices a term.
3. **Where it goes.** `three_horizon_clv` is written only to the run output (`:1082`), and is read
   by `saas/reporting/annual_report.py:1255,2358` (a report) and the graders. `build_three_horizon_clv_snapshots`
   (`:1096`) is the flag's second route. It calls `build_customer_value_view` once per year
   (`customer_value_view.py:656`), so R1 on also changes the dated snapshot series the coupled-triad row
   grades. It is post-run too, after `:603`. *(My draft of this record said the snapshots did not read
   the flag. The probe below caught that before the record was filed.)*
4. **What the pricer does read.** The renewal arm's inputs are assembled at
   `company/pricing/renewal_rate_chain.py:~600-677`. They include the dated *discount rate* (`:675`,
   `discount_rate_at` under `renewal_discount_rate_dated`, which is how A4 moved 26 prices) and no
   settled-year margin and no EP1 valuation. `estimate_book` has no caller outside
   `customer_value_view.py`. `value_arm_capped` (`company/policy/decision_policy.py:531`) is
   `value_arm` plus `renewal_stayer_pays_at_most_default`. It adds a cap on the stayer's rate and no
   new input.
5. **The R1 the graders read.** `tools/seed_family.py:620-631` (`ep1_rate_outside_shock`) recomputes
   R1 from a finished book's records for the Harrell's C read. That is a measurement on the output,
   not an input to the run.

**The lines that stop it:** `simulation/run_phase4c_on_phase2b.py:910` and `:1096`. Both routes from the
switch into anything run through calls made after `:577` and `:603` have already fixed every price
and every bill.

## The probe

R1 was turned **on** through a sentinel: the flag was replaced at pytest configure time by an object
that reads True and logs the calling frame on every evaluation.

- **Positive control (the branch CAN be taken):** a direct `build_customer_value_view([], [], 0.0)`
  logs 2 reads, at `customer_value_view.py:206` and `:229`. The sentinel fires when its reader runs.
- **The pricing and billing paths:** with R1 on, `pytest` ran 89 tests, all passing (11m42s). The set was
  `tests/company/pricing/test_a_stayer_pays_at_most_the_default.py` (the `value_arm_capped` cap),
  `tests/company/test_the_retention_guard_nets_the_companys_own_bad_debt_belief.py`,
  `tests/company/policy/test_policy_field_consumption.py` and `tests/simulation/test_run_phase4c_on_phase2b.py`
  (the whole phase-2b + 4c run). They logged **8 reads, every one under `run_phase4c_on_phase2b.main`**: 2 via
  `:910` and 6 via `:1096 -> customer_value_view.py:656`. The pricing and billing tests logged **zero**.

A sentinel read during a pricing-only test would have shown a route the trace missed. The full
phase-4c run reads it only at `:910` and `:1096`, both after `:577` and `:603`.

**What the probe is not:** it is not a book run on a held-out cast. A member on seed 61107 is hours of
box time, and the trace above shows it would print identical bills in both arms. The cheaper probe
answers the stated question (R5). If anyone doubts the trace, the run that would refute it is one
member of 61107 under `value_arm_capped`, R1 on against R1 off, diffing the `bills` list. It is predicted
to be identical to the penny.

## What this changes

- **No paired R1 run is pre-registered or launched.** It cannot measure the question it was proposed
  for.
- **The open concern `outside-the-23-oct-ruling-the-prereg` rests on a false premise.** Its proposal,
  "approve the paired R1-on/R1-off run as the gate to switch-on", would gate on a +0.000 that is fixed
  in advance. It is withdrawn with this reason and replaced by a corrected concern
  (`ep1-r1-is-a-reporting-switch-and`): R1 on changes only the published EP1 valuation;
  switching it on moves no pound; and the M2 question belongs to any future build that lets a decision
  read the valuation. That build would need the K8 page first, and it is the one to grade on household
  saving and margin together.
- **R1 stays off.** This record does not switch it.

## Reverse

Delete this file. It changes no code and no level.

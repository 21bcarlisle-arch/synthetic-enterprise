# Pre-registration: how many collections journeys the PSR hold touches on a book

**Severity:** RECORDED · **Lane:** C_customer_ops · **Epoch:** 2 · **Atom:** `EP4_collections_journey`
**Item:** `ep4-read-the-psr-hold-on-a-book` · **Filed before the run**, 2026-12-08.

## The question

1adcbe0590 hands the run's own PSR register to the collections desk. The unit control shows the hold
CAN fire, but no book has shown it firing. Does `collections_escalations_held` carry PSR rows on a
real run, and how many?

## What is counted

- **A touched journey** is a residential collections journey that, before the wiring, would have
  entered `final_notice` or `prepayment_or_debt_agency`, belonging to an account the company's
  register holds. The hold writes one row per (account, journey, rung, ground).
- **Disclosure rate.** The world's rate on a point's first supplied day is
  `vuln_prevalence_any` × `vuln_known_to_supplier_share` = 0.55 × 0.29 = **0.16**. This is not the
  ~24% 2018 national share (`debt_and_collections.md` §10.2), which is an acceptance check and not an
  input. V1 is drawn independently of V2 and of the `income_stress` that drives arrears. So the
  escalating population should disclose at the base rate.

## The base it is predicted from

The base is `docs/reports/run_output_latest.json`, which predates the wiring (commit 856758c1e9, run
ending 2025-06-07). In it, 109 residential journeys on 100 accounts reached an escalation rung.

- **Rate prediction:** 0.16 × 100 = **16 accounts** (binomial 95% ≈ 9–24) and about 17 journeys.
- **The identity counterfactual:** the run's seed (20260724) applied to those 100 accounts. This
  draws the same disclosure substream the world uses. **10 accounts / 14 journeys** are disclosers.
  That is within the rate band, at its low end.

## The run, and the prediction for it

The smallest book that reaches the rungs ends on `report_end = 2017-06-30`. In the base book, this
window holds two disclosers' first escalations: ACC-PROS-2016-0072 (final_notice 2016-09-09) and
ACC-PROS-2016-0374 (final_notice 2017-04-03).

The prediction for that run:

1. `collections_escalations_held` has **2 rows with ground `priority_services_register`**, on those two
   accounts, both at rung `final_notice`, each dated on or close to the base date.
2. **Neither account has a `final_notice` or `prepayment_or_debt_agency` stage** in its journeys.
   Each journey holds at `repayment_plan_offer` or below.
3. **0 `small_balance` rows**, because `SMALL_BALANCE_LEVEL_GBP` is None.
4. Every non-disclosing account that escalated in the base window still escalates (the other leg of
   the partition).

**What would refute it:**

- 0 PSR rows: the register is not filled in the run, or it is read under the wrong account key.
- A discloser reaching `final_notice`: the hold does not bind.
- A PSR row on an account the counterfactual says does not disclose: the key is crossed.
- Fewer escalations among non-disclosers: the hold over-fires.

Code drift since 856758c1e9 may move dates. It may not change which accounts disclose.

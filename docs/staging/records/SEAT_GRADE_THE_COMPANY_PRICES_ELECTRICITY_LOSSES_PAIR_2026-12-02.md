**Severity:** RECORDED · **Lane:** A_strategy_governance · **Epoch:** 4 · **Atom:** `unminted` · **Claim:** `the-company-prices-electricity-with-the-losses-it-is-settled-for`

# The losses pair graded: the company wins back about £14.6k, not the £15k–£55k I predicted, because its crisis-year electricity was on SVT, which already carries losses through the cap (2026-12-02)

*Delivery seat, 2026-12-02, isolated worktree. This grades
`SEAT_PREREG_THE_COMPANY_PRICES_ELECTRICITY_LOSSES_2026-12-01.md`, which was filed before either arm
existed. The item was re-drawn after its build had landed (4734b6fb2c, queued at 626524e3b2), so the
premise of the build was spent. The pair had finished, and nobody had graded it. The grade is that
item's own continuation.*

## The pair is one variable

- Off arm: `/var/tmp/se-losspricing/off/run_output.json`, commit 4734b6fb2c.
- On arm: `/var/tmp/se-losspricing/on/run_output.json`, commit 543ed48bc6. That commit is 4734b6fb2c
  plus one line (`COMPANY_PRICES_SETTLEMENT_LOSSES = True`), salvaged as an auto-commit. Checked
  with `git diff 4734b6fb2c 543ed48bc6`: one file, one line.
- Both arms: world digest `cdba75ebb9197b33`, full window to 2025-06-07, not fast.
- Grader: `/var/tmp/se-losspricing/grade.py` and `p1.py`. Their output is `grade.out`, in the same
  directory.
- **Correction, beside the claim.** The grader was written after the arms finished, not before.
  The predictions it grades were filed before either arm existed.

## Grades

| | prediction | measured | grade |
|---|---|---|---|
| P1 | strike moves by `F(m−1)(1+k)`, median ratio 0.98–1.02 | the book logs no per-term forward, so this ratio cannot be formed. Three substitute readings are below | **NOT GRADABLE AS WRITTEN**; the substitutes are consistent |
| P2 | `floored_at_cost` share of writer-1 discounts rises | electricity: 65/102 (64%) → 104/164 (63%); discounts +61. Gas: 17/108 → 17/111 | **MISSED** on share. The count of floored discounts rose by 39 |
| P3 | published net +£15k–£55k | `total_net_gbp` £428,558 → £443,164, **+£14,606**. Report net margin +£13,381 | **MISSED**, £394 under the band |
| P4 | electricity accounts at end fall 0–8% | 248 → 253 (**+2.0%**); gas 192 → 198 | **MISSED**, wrong sign |
| P5 | electricity wholesale share of revenue → 38–40% | 41.09% → 40.83% on this pair. The 41.3% baseline was another book (372beda92f) | **MISSED**: it moved 0.26 points, not 1–3 |
| P6 | non-domestic count and revenue printed | 2 SME electricity accounts; revenue £4,636 → £4,811; net £233 → £405 | printed, as owed |

**P1's substitutes.**
1. All 217 matched fixed electricity terms where the cap did not bind moved. None stayed at zero.
   The median move was £5.24/MWh, with quartiles £4.25 and £6.84.
2. On writer 1's 88 electricity terms, the strike moved by the same amount as the floor: median
   ratio 1.000. The few below 1 are cases where the floor's other arm binds.
3. Backing out `F(1+k) = Δ/(m−1)` puts energy plus capital at a median 43% of the pre-margin rate,
   with quartiles 38–47%. The book's own wholesale share is 41%.

The switch reaches the strike as built. What the book cannot show is the 0.98–1.02 ratio against the
forward the company actually used. A per-term forward log would make P1 gradable.

**Gas.** Gas strikes differ between the arms by a median of −£0.018/MWh, with a maximum of £0.94.
Gas never calls the multiplier, which is asserted by the partition control in
`test_the_company_prices_losses_from_the_published_record.py`. This difference is the book's path
(different accounts and history), not the switch.

## Why the effect is small: the explanation the evidence supports

- **286 of the 616 matched electricity terms did not move at all. Of them, 282 are SVT terms
  (2019–2025), and the other 4 have no term-margin row to type them.** An SVT rate follows the published cap, and the cap's wholesale allowance
  already carries losses (§2 of the knowledge page). So for SVT households the world's loss charge
  was already being recovered, with or without this switch.
- The fixed strike, which the switch lifts, covers mainly 2017–2020 and 2023–2025, when forwards were
  low. That is where the pounds per MWh of loss are smallest.
- 2022 had no matched fixed electricity terms. Net that year went from −£58,542 to −£60,236, and net
  per bill fell from −£15.65 to −£16.07. **I predicted that the crisis years would gain the most per
  bill. That was wrong**, for the reason above.
- The world answered:
  - acquisition wins fell from 443 to 384 (−13%), on attempts that fell from 3,174 to 3,044;
  - yet electricity accounts live at the end rose by 5.
  - I cannot yet say why the end count rose. A higher-priced book retaining more is not explained
    by anything above. It needs a churn-by-arm read, not a guess.

**What I cannot yet say.** On this book, the world's loss charge is not measured. S3's 10.6% applied
to this book's £612k electricity wholesale line gives an *estimate* of about £59k. On that
estimate, the switch recovers about a quarter. That rests on the line including losses, which S3
says it does. It is an estimate, not a pair.

## M2, said beside net

- There is no `value_ledger` in the code. The pre-registration named an instrument that does not
  exist.
- As the household's money side, the 507 matched domestic electricity accounts paid **£15,536 more**
  (£1,350,561 → £1,366,097, +1.15%). The company's net on them rose by £8,911.
- This is cost recovery of a charge the world really makes. It is not value created for any
  household: it is a transfer from those 507 households to cover a cost that was already real.

## The off-rule, read

- "P1 outside its band": cannot be read, because P1 is not gradable as written. The substitutes show
  the switch wired as described.
- "net falls": no, it rose by £14.6k.
- "electricity accounts at end fall by more than 10%": no, they rose by 2%.

None of the off-rule's conditions holds. **The default stays off in this turn anyway.**
- Four of five graded predictions missed. The first condition is unread, not passed, and F11 says
  to err against our own thesis.
- The flip is handed on (`the-losses-switch-flip-or-not`) with this grade and one concrete step:
  log the per-term forward, so P1 can be graded on its own instrument before the default changes.

## The rows of 228db81cc this moves

- **§2, "Electricity losses … £53k–£74k".** The charge stands. Priced by the company, about £14.6k of
  it is recovered on this book. It is not "margin the company can win back" in full, because SVT
  terms already recover it through the cap.
- **"electricity wholesale cost rose from 36.8% to 41.3%".** Pricing losses moves this by a quarter
  of a point, not back to 38–40%. The rise is a cost line, not an unpriced gap.
- **"Per bill, net fell in every year … 2022 −£11.07 to −£16.28".** Not moved by pricing losses.
  2022's fall is SVT-year electricity, which the switch does not touch.

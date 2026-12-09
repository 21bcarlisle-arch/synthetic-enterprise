**Severity:** LATENT · **Lane:** W2_customer_generator · **Epoch:** 4 · **Atom:** `W2_38_the_worlds_debt_is_graded_against_ofgems_quarterly_series` · **Claim:** `the-provision-moves-in-the-quarter-arrears-build`
**Knowledge:** debt-and-collections -- `docs/market_research/debt_and_collections.md` (Ofgem quarterly arrears and debt series, 2016-2026) and `docs/market_research/gb_domestic_bill_payment_failure_and_arrears_prevalence.md` (FCA Financial Lives 2020/2022/2024; Ofgem's "sharp rise in accounts in arrears during Q2 2022")

# The world's 2021-23 arrears rise in winter pounds, not in heads, and clear within three quarters

**Fate (2026-10-15):** ATOM -- folds into `W2_38_the_worlds_debt_is_graded_against_ofgems_quarterly_series`. Its grader reads the 2019 level only, and this is the crisis shape the same series publishes. It couples with `W2_42_debt_reaches_prepayment_only_by_the_legal_route`, because the PPM route closed in Feb 2023.

This is why E6's level gap is the world's and not the supplier's. The supplier's published provision moves in the quarter the run's arrears build (lag 0, E6's control). No provision basis can show a 2022 step-up the run's non-payment never takes. World fidelity: decided blind to company results, and **recorded, not retuned.**

## Measured

Run: seed 61109, all_wins, at 751184c75, read from the company's own ledger. This is not the world's payment truth that W2_38's grader reads, so it is a different instrument.

- Denominator: accounts billed in the 92 days to each quarter end. That is 92-203 accounts in 2021-23, so one account moves a share by 0.5-1 point.

| Quarter end | Accounts | > 30 days | > 90 days | GBP per account > 30 days |
|---|---|---|---|---|
| 2021-12-31 | 101 | 12.9% | 1.0% | 56 |
| 2022-06-30 | 111 | 9.0% | 1.8% | 62 |
| 2022-09-30 | 121 | 7.4% | 0.8% | 62 |
| 2022-12-31 | 139 | 7.2% | 0.7% | **146** |
| 2023-03-31 | 156 | 6.4% | 0.0% | **183** |
| 2023-09-30 | 173 | 5.8% | 0.6% | 56 |
| 2023-12-31 | 203 | 5.4% | 0.5% | 144 |

## Against the published record

- **Heads.** Ofgem counts a "sharp rise in accounts in arrears during Q2 2022", to 894,732 electricity. It dips in Q4 2022-Q1 2023, which is policy (EBSS and EPG), then jumps to 1,019,640 in Q3 2023. FCA's adults behind on electricity: 2.2% (2020) -> 3.0% (2022) -> 3.4% (2024). **The world's share behind falls through 2022, on both clocks.**
- **Pounds.** Ofgem: average arrears x3.1 from 2016 to 2025, and they persist ("intensity, not incidence"). **The world's intensity is seasonal.** It rises 2.4-3x each winter (2022-23 and 2023-24) and is back to GBP 56 by 2023Q3. Crisis debt in the world clears; in the published record it accumulates.

## Explanations to rank (blind to company results)

1. **Driver.** Payment failure runs off `income_stress` (`simulation/arrears_engine.py` `_DD_FAILURE_PROB`), which moves only on life events and not on the price shock. This is the 2026-10-08 finding's driver question, now seen in the crisis years.
2. **Cure.** World debt is settled within months. There is no route for unpaid crisis debt to stay unpaid, or to move to a plan or a PPM (W2_42).
3. **Sample.** 100-200 accounts on one seed. A 2-point rise in the share behind is within one seed's noise. The pound pattern repeats over two winters and is less likely to be noise.

**Correction (2026-11-30), beside the claim.** The shape grader now exists (`grade_world_debt_against_ofgem shape`) and was read on the world's truth, two 20 Oct captures to 2024-12-31. "Clear within three quarters" does NOT reproduce there: that reading was the company's ledger at 30 days. On the world's truth the 2023 balance runs GBP 253-488 per behind account in every 2023 quarter. The GBP index is above Ofgem's at Q4 2023 (x4.54 [1.91-9.25] against x1.87, NOT MET, HIGH). It then halves by 2024 while Ofgem's keeps rising. The level is about 7x low (GBP 81 against 553 at 2019). Detail: `docs/market_research/debt_and_collections.md` "The crisis shape, on the world's truth". Those captures predate 84 payment-world commits; one HEAD capture is handed on.

Next bounded step: extend `tools/grade_world_debt_against_ofgem.py` from the 2019 level to the 2021-23 quarterly shape (heads and GBP per account), on the world's truth and pooled dice seeds, before any driver changes.

**Pre-registration: the shape read at HEAD (2026-11-30, written before either capture ran).**
The pounds fold landed as 84d1ffc73 (origin/main 08cf47cda6 plus the fold, nothing else). Two
captures to 2024-12-31 are queued from a worktree pinned there:
`longjob-w238-head-shape-84d1ffc73` (default dice; it waits for anchor15's noise-floor artefact) and
`-seed2` (dice seed 2; it waits for the first). They write `/var/tmp/w238-head-84d1ffc73/shape.txt`,
`shape_seed2.txt` and `shape_pooled.txt`.

What the published table was read on. It reproduces exactly on the `shared` arm
(`/var/tmp/budgetpay/world5_on_shared_shortfall.json` + `seed2_shared.json`), with both budget
switches on. 768f41ed14 made that arm the default the same day, so this was the right world to read.
The two `off` captures pooled read 2023 x2.19 [1.37-3.80], MET.
**One capture is not enough to grade.** The default-dice `shared` capture read alone gives 2023
x4.00 [1.57-9.74], MET. The NOT MET needs the pair. So HEAD is graded pooled, like for like.

Grading rule:
1. Primary, Q4 2023 pooled GBP index against Ofgem's x1.87. If the lower bound is above 1.87, the
   NOT MET holds at HEAD, and the cure or driver work it implies may start. If the interval holds
   1.87, the NOT MET is not shown at HEAD, and no change is made on it.
2. The retreat: the pooled 2024 point is below 2023's point, and below Ofgem's x2.21.
3. The level: the 2019 GBP per behind account is beside 81 (about 7x below GBP 553).
4. Each single capture is read beside the 20 Oct single capture (x4.00), as points only.

Prediction (I have not checked whether the 84 commits touch the cure route): the 2023 point stays above x3. With the
pair, the lower bound stays above 1.87 (NOT MET holds), and 2024 retreats. Confidence is low: the
interval's lower bound was 1.91, a hair over the line.

**Deviation (2026-12-08), written before any capture ran.** The 84d1ffc73 pair never ran. Both
queued launches reached the 43,200 s queue deadline on 1 Dec at 15:07 while waiting for
`/var/tmp/se-d48-flip/run_output_on.json`. That file arrived later. Nothing was captured, so
nothing has been read. The pair is relaunched at origin/main f9fd26c18, 36 `simulation/` commits
after the pin, as ONE unit (`longjob-w238-head-shape-f9fd26c18`) that runs the default dice, then
dice seed 2, then the shape grade. Outputs go to `/var/tmp/w238-head-f9fd26c18-out/` (`shape.txt`,
`shape_seed2.txt`, `shape_pooled.txt`). The grading rule and the prediction above stand unchanged.
"HEAD" now means f9fd26c18, not 84d1ffc73. On 8 Dec it is queued behind two 12.5 GB books
(50.8 GB resident against a 23 GB guest).

**Result (2026-12-09), beside the prediction.** Pooled at f9fd26c18, Q4 2023 reads x1.37
[0.69-3.17] against Ofgem's x1.87. The interval holds 1.87, so **the NOT MET is not shown at HEAD
and no cure or driver change is made on it.** 2024 retreats to x1.09, which is below both 2023
and Ofgem's x2.21. The 2019 level is GBP 152 per behind account, against 81. The prediction was
wrong on the 2023 point (above x3) and on the lower bound (above 1.87), and right on the retreat.
The cause cannot be attributed across the 36 commits. Table:
`docs/market_research/debt_and_collections.md` "At HEAD (f9fd26c18...)".

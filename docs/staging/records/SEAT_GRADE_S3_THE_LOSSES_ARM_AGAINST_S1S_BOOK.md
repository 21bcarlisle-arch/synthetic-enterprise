**Severity:** RECORDED · **Lane:** W3_industry_systems · **Epoch:** 4 · **Atom:** `W3_3_the_network_charge_splits_per_unit_and_per_day` · **Claim:** `s3-grade-the-losses-arm-against-s1s-book`

# S3 graded: the losses arm against S1's book. P1 held, P2 missed by one point, P3 held, P4 held exactly

*Delivery seat, 2026-11-30, isolated worktree. This grades the predictions in
`docs/staging/records/SEAT_PREREG_THE_WORLD_SETTLES_ELECTRICITY_LOSSES_2026-11-24.md`, filed 24 Nov,
before any book carried the switch. The grader is `/var/tmp/se-s3-losses/grade_pair.py`, written on
27 Nov before the arm finished. Its output is `/var/tmp/se-s3-losses/grade.out`. Three follow-up
probes are in `/var/tmp/se-s3-losses/probe/`. None of them changes a prediction. Each one asks what
the grader's figures count.*

## The pair is one variable

| | book | producing commit | world digest |
|---|---|---|---|
| off (S1) | `docs/reports/run_output_76f894811d_20261126T155009Z.json` | 76f894811d | cdba75ebb9197b33 |
| arm | `/var/tmp/se-s3-losses/out/run_output_arm.json` (27 Nov 15:49) | 135d728323 | cdba75ebb9197b33 |

- `git diff 76f894811d 135d728323 -- simulation/ sim/ company/ saas/` is one line:
  `SETTLEMENT_LOSSES_APPLIED = False → True`. That is the same flip that reached origin at 802a18f42.
- Both books cover the full window and neither is in fast mode.

## Grades

**P1, HELD on the domestic rows.** Prediction: domestic electricity wholesale rises by 9.0–11.5% in
every year.

| year | all electricity | domestic (moved rows) | domestic customer-months | loss £ |
|---|---|---|---|---|
| 2016 | +9.03% | +9.45% | 2,519 | 2,677.79 |
| 2017 | +8.69% | +9.19% | 4,384 | 5,587.46 |
| 2018 | +5.87% | +9.14% | 3,702 | 3,967.00 |
| 2019 | +6.42% | +9.16% | 3,229 | 3,244.98 |
| 2020 | +5.93% | +9.40% | 2,892 | 2,011.53 |
| 2021 | +5.52% | +9.49% | 2,703 | 3,384.54 |
| 2022 | +6.18% | +10.06% | 2,706 | 12,045.45 |
| 2023 | +6.52% | +10.12% | 2,830 | 8,079.16 |
| 2024 | +7.04% | +10.59% | 3,105 | 5,208.80 |
| 2025 | +10.60% | +11.32% | 1,681 | 4,064.34 |

- **What each column counts.** "All electricity" is `commodity_split.electricity`, which includes
  SME and I&C. The prediction excludes those by design, so this column cannot grade P1. It is shown
  so that nobody reads 5.5% as a miss.
- "Domestic" is the matched `per_customer_monthly` electricity rows whose cost moved. That set
  could select its own answer, so the probe checked it. In every year, no residential electricity
  customer-month is unmoved. The flat rows are gas, plus 21 rows in 2016 and 3 in 2017 that look
  like SME by their customer ids.
- `segment_split` confirms the result at segment level. In every year, residential electricity's
  cost moves by exactly the loss, and SME electricity's cost moves by £0.00. So the switch reached
  every domestic writer and no SME writer.
- The trend runs the way the artefact's multipliers do: 9.1% in 2018–19, rising to 11.3% in 2025.

**P2, MISSED.** Prediction: 2022 has the largest pound increase, and more than 25% of the run's total
loss cost.

- 2022 is the largest year, at £12,045.
- Its share is **24.0%** of £50,271, which is below 25%.
- The prediction's sizing assumed a flat book: one 2,900 kWh home in every year. The real book is
  heaviest in 2017, with 4,384 domestic customer-months against 2,706 in 2022. That pulls weight away
  from the crisis year.
- After year one the counts depend on the company's own repricing (P3), so the share is partly a
  consequence of the switch and not only of the multiplier.
- The miss is in the sizing's assumption about book weight. Neither the charge nor its reach is
  affected.

**P3, HELD to its letter, with one year-one move the prediction did not allow for.**

- In 2016, bills (4,610), acquisition attempts (402), wins (33) and the active customer ids are
  identical in both books.
- Revenue differs by **£0.0029**, which is within the penny.
- That 0.29p is not float noise. One customer, SYN-2016-001, has a 2016 `tariff_max_gbp_per_mwh`
  £0.26/MWh higher in the arm, so the company repriced on its own margin inside year one. The
  prediction said this could only happen later.
- It is a price moving, not the charge leaking onto the meter. Bills and reads are unchanged, so the
  off-rule does not fire.
- From 2017 the arm issues 23–69 fewer bills a year, and revenue is £1.3k–£14.0k lower, with wins
  unchanged. The prediction called this a consequence to read, not a defect.

**P4, HELD exactly.** Prediction: domestic electricity margin falls by the loss cost, and nothing in the
company offsets it.

- In every year, electricity gross falls by the revenue change plus the loss cost, with a residual
  of **£0.00**.
- In 2016, revenue is unchanged and gross falls by exactly the loss: £2,677.78 against £2,677.79.
- Whole-window net falls from £733,371.95 to £655,292.99, a fall of £78,078.96. The loss cost is
  £50,271.05. The rest is revenue the company lost when it repriced: total revenue falls £55,145.88.

## What it means, and what is owed

- The world now charges a domestic supplier for the transmission and distribution losses that
  Ofgem's cap includes. The energy line was 9–11% light, and it no longer is.
- **The company still prices no losses.** The arm loses about £50k of margin across ten years and
  recovers none of it at the strike. It also sheds bills from 2017.
- That is the owed company follow-on in
  `docs/staging/SEAT_FINDING_THE_WORLD_SETTLES_METERED_KWH_AND_NO_LOSSES_SO_THE_ENERGY_LINE_IS_9_TO_12_PCT_LIGHT_2026-10-25.md`
  item 2: price losses from the published LLFs through the seam. It is now live and no longer
  latent. Its value claim cannot be read until it lands. No new finding is filed, because that one
  already holds it.
- **Not explained, and recorded rather than chased:** 2016 `treasury_end_gbp` falls by £8,914.90,
  while 2016 net falls by only £2,677.79. The difference is cash timing (BSC credit cover rises from
  £359 to £392), or something else. I cannot yet say which.
- **The S3 book is read.** This file is the clause that B8's flip STEP 0 was held on.

**Reversal.** This is a grade, so there is nothing to reverse. The switch's own reversal is in the
pre-registration.

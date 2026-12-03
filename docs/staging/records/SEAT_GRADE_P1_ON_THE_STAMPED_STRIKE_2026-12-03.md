# Grade: P1 on the stamped strike holds, and the losses switch is deleted (2026-12-03)

**Prediction:** `docs/staging/records/SEAT_PREREG_P1_ON_THE_STAMPED_STRIKE_2026-12-03.md`, filed
before any book carried the field.
**Book:** `docs/reports/run_output_da119f5e46_20261203T065725Z.json`, the sim-runner's default book
at da119f5e46 (no company/simulation/sim/saas/tools diff to 865a7515b0), started 06:57Z.
**Grader:** `/var/tmp/se-p1grade/grade.py`, run from a worktree at da119f5e46. It is the same script
that printed UNGRADED (547 rows, 0 stamped) on the eed6b06e73 book, before the field existed.

## What it printed

```
graded 410 skipped {'first_term_quote (printed, not graded)': 137}
P1 median on-ratio 1.0000 (band 0.998-1.002)
P1 in 0.98-1.02: 410/410 = 100.0% (need >=95%)
control off-ratio median 1.0401 (must be OUTSIDE 0.98-1.02); off in band 0
2016 164 on 1.0000 off 1.0386     2017 51 on 1.0000 off 1.0402     2018 47 on 1.0000 off 1.0418
2019 38 on 1.0000 off 1.0332      2020 36 on 1.0000 off 1.0292     2021 15 on 1.0000 off 1.0453
2023 17 on 1.0000 off 1.0506      2024 27 on 1.0000 off 1.0482     2025 15 on 1.0000 off 1.0614
VERDICT: P1 HOLDS, arms separate -> delete the switch
```

**P1 holds** (median 1.0000, 100% in band). **The control leg separates the arms**: with losses
off, the median is 1.0401 and no row is in the band.

## What it decided

As registered, `COMPANY_PRICES_SETTLEMENT_LOSSES` and its off arm in
`energy_cost_per_metered_mwh` are deleted. The switch test now compares electricity against gas at
the same inputs, because gas is the no-losses price. Mutation: return the forward unchanged for
electricity, and 2 of the 5 tests go red.

## What this grade does not say

- **It tests that the stamp is the on arm, not that losses are priced right.** The on-ratio is
  exactly 1.0000 because the grader recomputes the same function from the logged inputs. The
  separation of the off arm is the informative leg. Whether the multiplier is the right one is §3c of
  `docs/market_research/regional_supply_cost_under_one_national_price_2026-10-25.md`, and it is not
  graded here.
- **No 2022 row.** No ended fixed electricity term in 2022 has both a logged forward and a strike
  that is not a quote, so the crisis year is not in the sample. I cannot yet say why: it may be
  that no fixed terms were struck while the cap sat below cost, or it may be something about the
  instrument. It is not read as either.
- The 137 first-term-quote rows were printed, as registered, and not graded.

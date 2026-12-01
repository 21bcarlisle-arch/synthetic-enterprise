**Severity:** RECORDED · **Lane:** 0 delivery · **Atom:** `D48_billing_accuracy_the_company_measures_what_it_billed_against_what_was_used` · **Direction item:** `trace-the-d48-flip-pairs-r8-plus-one`

# Trace: the D48 flip pair's R8 "+1 barred account" is not one account. Eleven accounts change, all of them exchanged meters

Traced 2026-12-01 on the pair graded in
`SEAT_GRADE_THE_SMART_METER_EXCHANGE_FLIP_PAIR_FOR_D48_2026-12-01.md` (`/var/tmp/se-d48-flip/run_output_{off,on}.json`,
both arms at `16a17bbf3e`). Scratch scripts and their outputs: `/var/tmp/se-d48-trace/`.

**The item's premise was wrong.** It asked for "the one DD account that is barred in the on arm and
not in the off arm". The +1 is a net figure: 6 accounts become barred and 5 stop being barred.

## Method: rebuilt offline, and the rebuild matches exactly

I did not re-run the pair. Each arm's book was rebuilt from that arm's own run output:
`build_dd_balance_book(bills, opening_dd_by_customer, closed_ids_from_bills(bills),
dd_spells=dd_spells_from_run(run), offsets_dual_fuel_legs=True, **forecast_inputs_from_run(run))`.

- The rebuild reproduces both published counts: **154 off and 155 on**.
- It also reproduces the published £ figures: £14,224.34 and £13,766.71.
- With `offsets_dual_fuel_legs=False`, both arms give 162. So the run's policy has the offsets on.
- `closed_ids_from_bills` stands in for the run's own `churned_ids`, which no run output carries.
  Because the counts and £ match on both arms, the stand-in agrees with the run here.

So `back_billing_accounts` does not need serialising into the run output for this question, and I
made no code change.

## The eleven accounts

All eleven are traditional meters that are exchanged in the on arm.

| account | barred in | exchange (on arm) | bar action (date, £, kind) |
|---|---|---|---|
| SYN-2016-433g | on only | 2018-03 | 2023-09-01, £25.48, review |
| SYN-2016-096 | on only | 2017-02 | 2019-03-01 £2.05 and 2020-03-01 £0.03, review |
| PROS-2020-0299g | on only | 2021-04 | 2023-09-01, £37.16, review |
| PROS-2018-0014 | on only | 2020-01 | 2024-01-01, £41.68, review |
| PROS-2017-0116 | on only | 2018-12 | 2019-09-30, £3.46, final bill |
| PROS-2018-0035 | on only | 2020-10 | 2023-02-01, £0.83, review |
| SYN-2016-329 | off only | 2022-06 | 2023-07-01, £25.15, review |
| SYN-2016-419g | off only | 2022-04 | 2024-03-31, £6.30, final bill |
| SYN-2016-270 | off only | 2017-09 | 2019-06-01, £2.87, review |
| OCC-731d3b63ba00 | off only | 2018-03 | 2019-12-31, £5.67, final bill |
| SYN-2016-020 | off only | 2018-01 | 2020-01-01, £2.01, review |

- **Barred in the on arm only:** 6 accounts, £110.69 in total.
- **Barred in the off arm only:** 5 accounts, £42.00 in total.
- **Barred in both arms:** 52 accounts change their barred £. The largest is SYN-2016-116, which
  falls from £1,187.70 to £731.06. This group falls by £526, more than the whole £458 net fall.

**No never-exchanged account changes barred status.**
- The book has 1,028 accounts. 187 are exchanged and 841 are never exchanged.
- 128 of the 841 never-exchanged accounts have at least one bill that differs between the arms, by
  at most £0.19. So the switch also moves a few pennies book-wide.
- 26 exchanged accounts have a bill that differs before their exchange.
- None of these penny moves changes whether an account is barred.

## What this says about refutation (c)

- **The prereg's hypothesis does not fit.** The prereg expected the exchange-month catch-up to reach
  a DD review that could not recover it. That is not the pattern:
  - The bars fall between 9 months and 5½ years after the exchange (median about 2 years).
  - Most land at an annual review, not at a catch-up.
  - The exchange changes an account's charge history from estimated to actual. That moves which
    charges are more than 12 months old when a later review or final bill seeks the balance.
  - This works in both directions: it adds a bar on 6 accounts and removes one on 5.
- **The +1 is the net of a two-way reshuffle**, all inside the exchanged population:
  - 11 status changes among 187 accounts, with 0 among the 841 not exchanged.
  - The £ barred falls by £458 (3.2%).
  - The bars it adds are small: all six are under £42 and three are under £3.50.
- **My reading: refutation (c) is explained, and it does not show the switch making back-billing
  worse.** It was built to catch a rising count. Here the count moves only by reshuffling, and the
  harm in £ falls. I read this after seeing the data. Erring against the thesis (F11), I record the
  following as an open question rather than as a refuted mechanism:
  - The 6 new bars are faithful only if a real review would seek those balances. Whether that is
    true is the review rule's question, not the exchange's.

## Consequence

- The flip of `simulation/meter_reads.py` `SMART_METER_EXCHANGE` (now `False`) was held only on R8.
  Under the prereg's own rule ("a refutation is explained"), that hold is now released.
- The flip is a separate piece, handed on. It changes the baseline world on every later book, so its
  commit should record the following as refuted ranges with the tenure-selection mechanism given in
  the grade:
  - R4,
  - R7 gas,
  - R1's Δ.

  It should not re-fit those ranges.

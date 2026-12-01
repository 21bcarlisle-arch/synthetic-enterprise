**Severity:** RECORDED · **Lane:** 0 delivery · **Atom:** `D48_billing_accuracy_the_company_measures_what_it_billed_against_what_was_used` · **Direction item:** `grade-the-d48-meter-exchange-flip-pair`

# Grade: the D48 smart-meter-exchange flip pair, against its pre-registration

Graded 2026-12-01 on long job `d48-flip-pair-16a17bbf3` (`/var/tmp/se-d48-flip/run_output_{off,on}.json`,
both arms at `16a17bbf3e`, default book, not fast) against R1–R9 of
`SEAT_PREREG_THE_SMART_METER_EXCHANGE_SWITCH_FOR_D48_2026-11-15.md`. Script (scratch, not landed):
`/var/tmp/se-d48-grade/grade.py`; numbers: `/var/tmp/se-d48-grade/grade.json`.

**Verdict: the switch does what it was built to do, but the default does NOT flip on this grade.**
Both gates pass and the central claim holds: the flat estimated share is the book's meters, not its
reading. One literal refutation fires, though: R8's barred-account count rises by one. The output
cannot show which account, so that rise is unexplained. The prereg's own rule is "the default flips
only if the readout lands inside its ranges, or a refutation is explained", so the flip waits for
the trace (handed on below).

## The one variable

`run_identity_fields` differ only in `execution_mode.smart_meter_exchange` (`off`/`on`, env `0`/`1`)
and the two timestamps (`generated_at`, `producing_commit.resolved_at`). The commit, the world digest
`cdba75ebb9197b33` and every digest part are identical. Bills: 37,934 in each arm. Every bill is keyed
to a read-log row (0 unkeyed). **Meter type is the read log's meter in force**, run through D48's own
`estimated_share_by_year_and_meter`.

**The pair's off arm is not the prereg's off book** (`dc53f3311e`). It has 577 electricity and 451 gas
accounts, against 722/584. Its traditional share is already 0.64 in 2024, against 0.79. Its
catch-ups are 2,441 against 3,652. As the grading note says, this is context and is not graded. It
does mean the absolute ranges and the on − off reading can disagree, and below they sometimes do.
**Where they disagree, I count the row as a miss.** That translation is mine and was chosen after
the runs, so it is set to err against the switch.

## Gates, read first

- **R1 (2024), refutation (a).** On, electricity: **0.406** (gas 0.390), against a void line above
  0.45. **The run is not void.** The exchange reached the book: 103 of 577 electricity accounts and
  84 of 451 gas accounts change from traditional to smart. In the off arm, none do.
- **R3, the control.** Of the 40 within-meter cells (2 fuels × 10 years × 2 meter types), the largest
  |on − off| is **0.039** (smart electricity 2023, and traditional gas 2022), against a limit of 0.05. **Pass:
  the rest is graded.**
  - The drift has a pattern: from 2021, both cells fall by 0.01–0.04 on both fuels.
  - My reading, stated after the fact: it is selection, not reading. The long-tenure traditional
    meters are the ones exchanged, so they leave the traditional cell. And meters newly exchanged
    read better than the smart-at-acquisition stock.

## R rows (pair on vs pair off; range as written)

| # | quantity | pair off | pair on | on − off | prereg range (level) | implied Δ | grade |
|---|---|---:|---:|---:|---:|---:|---|
| R1 | trad share of accounts, elec, 2020 / 2024 | 0.799 / 0.642 | 0.650 / 0.406 | −0.150 / −0.236 | 0.52–0.68 / 0.26–0.42 | −0.32…−0.16 / −0.53…−0.37 | level in; Δ short → **miss** |
| R2 | est. share of billed kWh, decade, elec / gas | 0.595 / 0.614 | 0.489 / 0.509 | −0.106 / −0.105 | 0.38–0.52 / 0.40–0.54 | −0.24…−0.10 / −0.21…−0.07 | **hit** both ways |
| R3 | within-type cells, every year | — | — | max 0.039 | ±0.05 | — | **pass** |
| R4 | abs error / billed kWh, elec / gas | 5.98% / 5.85% | 5.23% / 4.92% | −0.75 / −0.93 pp | 3.0–4.6% / 3.4–5.2% | −2.6…−1.0 / −2.8…−1.0 pp | elec **miss**; gas level in, Δ just short → **miss** |
| R5 | catch-up bills, elec / gas | 2,441 / 1,980 | 2,147 / 1,721 | ×0.880 / ×0.869 | 2,100–3,300 / 1,700–2,800 | ×0.58–0.90 / ×0.57–0.93 | **hit** both ways |
| R6 | elec catch-ups ≥ £500 | 16 | 15 | −1 | 10–32 | — | **hit** |
| R7 | pay-on-bill 21BA caps, elec / gas | 11 / 4 | 9 / 4 | −2 / 0 | 6–22 / 6–22 | ×0.24–0.88 / ×0.23–0.85 | elec hit; gas below the range in both arms and no fall (n = 4) → **miss** |
| R8 | DD line: accounts barred / £ barred | 154 / £14,224 | 155 / £13,767 | +1 / −£458 | 130–236 / £8k–19.3k | sign: fall | levels in; **count rises → refutation (c)** |
| R9 | snapshot no read bill in 12 m, elec / gas | 5/189 / 4/144 | 1/189 / 3/144 | −4 / −1 | 1–7 / 0–4 | — | **hit** |

Reading the count rows (R5, R7) as ratios to the prereg's off book is also a choice I made after
seeing the data. The level reading gives the same verdict on every row except R7 electricity (9 is
inside 6–22 either way).

## Refutations

- **(a) wiring fault:** not fired (0.406 ≤ 0.45).
- **(b) R2 falls by under 5 points:** not fired. Both fuels fall about 10.5 points. **The D48 finding
  stands:** the flat estimated share was the book's meters, not its reading.
- **(c) R5, R7 or R8 rising, or R6 above 32:**
  - R5 falls, and R6 is 15.
  - R7 gas is flat (4 → 4), which is not a rise.
  - **R8's barred accounts rise from 154 to 155**, out of 602 that met a recovery action (Wilson 95%:
    off 0.223–0.292, on 0.224–0.294). The £ barred falls 3.2%.
  - The arms share every seed, so the +1 is a real change in one account, not sampling noise.
  - **We cannot tell yet which account it is,** because the run output carries only the DD balance
    book's summary (`n_customers_barred`), not the per-account `back_billing_accounts` rows the line
    is computed from.
  - The prereg named R8 as the row it was least sure of: the exchange-month catch-up reaches the DD
    review by a path nobody traced. A true-up landing on a DD account whose review then seeks a
    balance it cannot recover past 12 months is a mechanism that could raise one count while
    lowering the £. That is a hypothesis, not a finding.

## What missed, and what I think it means (post hoc, untested)

**R4 and R1's Δ fall short for one reason: the exchanged accounts are the long-tenure ones.** On
electricity, the 103 exchanged accounts bill 2,274 MWh, against 3,014 MWh for the 307 that are never
exchanged. Their lifetime error is 6.6%, close to the traditional 6.5%, because most of their energy
was billed before the exchange, and the exchange read itself trues up the open run.
- The never-exchanged traditional pool's error falls from 7.49% to 6.46%: survivors.
- The prereg's R4 assumed the mix shift applies to kWh as it applies to accounts. It does not.
- The pair's off arm already starts lower on R1, so the on − off fall is smaller than the
  national-stock reasoning gave.
- The levels land inside their ranges on R1 and on R4 gas. That agreement comes partly from the
  off book having moved since `dc53f3311e`, not from the switch.

## Consequence for D48

- **The default (`SMART_METER_EXCHANGE = False`) stays off.** D48's unpark waits on explaining R8's +1.
- The cheapest trace serialises `dd_balance_book.back_billing_accounts` (account id, met recovery
  action, barred £) into the run output. Then the next default-book pair of runs names the account,
  and its read log says whether it was exchanged and when.
- R4, R7 gas and R1's Δ are misses against ranges whose construction is now known to be wrong (tenure
  selection), not defects in the exchange path. I recommend the unpark commit records them as
  refuted ranges, with this mechanism, rather than re-fitting the ranges.

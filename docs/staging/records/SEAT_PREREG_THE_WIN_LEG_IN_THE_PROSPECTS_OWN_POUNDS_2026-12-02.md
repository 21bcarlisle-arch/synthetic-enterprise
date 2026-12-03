**Severity:** RECORDED · **Lane:** W2_customer_generator · **Epoch:** 3 · **Atom:** `PB5_pounds_or_percent_resolved`

# Pre-registration: what keying the world's win leg on each prospect's own pounds does to who the campaign wins (2026-12-02, NOT RUN)

*Worker, from `WORKER_FINDING_THE_WORLD_WINS_A_PROSPECT_IN_PERCENT_WHILE_IT_KEEPS_A_CUSTOMER_IN_POUNDS_2026-12-02.md`.
Written before any book has been run with the switch on. The tables below come from the functions,
not from a run.*

## The switch

`simulation.live_population.WIN_A_PROSPECT_IN_ITS_OWN_POUNDS`, off. With it on, the campaign's offer
carries `prospect_annual_bill_gbp(prospect, in_market, seed)`. That is the prospect's own annual
bill, ex-VAT, at `market_cheapest_ex_vat`, plus a year of the cap's standing charge, across the
fuels the home takes (`_won_fuel_arrangement`). `plan_growth_campaign` hands it to the funnel. The
quote→application stage feels the differential against that bill in place of the market-average
£1,700 (`bill_scale_for`: domestic only). With the switch off, every call is the call it was
before. The roll is unchanged either way: only the threshold moves, so the prospects it changes are
the marginal ones.

## What the functions say at real inputs (seed 20260724, 400 resi prospects a year)

| Year | Prospect bill, ex-VAT | Median | Rate at −5% (pct / £) | Rate at +5% (pct / £) |
|---|---|---|---|---|
| 2018 | £224 – £1,079 | £671 | 0.322 / 0.25–0.29 | 0.179 / 0.20–0.23 |
| 2024 | £396 – £2,171 | £1,258 | 0.322 / 0.28–0.33 | 0.179 / 0.18–0.20 |

Base rate 0.24 at parity in both arms. Arrangement mix: about 75% dual, 20% electricity only, 4%
gas only.

**This is a level change as well as a slope.** Every 2016–21 prospect's bill sits below £1,700, so
the switch damps the win response for **all** of them, not only small homes. The £1,700 scale was
a 2024 inc-VAT typical dual-fuel bill, applied to every year. In 2024, homes above about £1,700
respond more sharply than before, and the rest less.

## The pair

| Arm | Setting |
|---|---|
| left (standing) | `WIN_A_PROSPECT_IN_ITS_OWN_POUNDS = False` |
| right | `True` |

The book seed, roll seeds, curriculum, company policy and end year are the same for both. The only
difference is the switch.

## The question and the grade

**Q.** Within each campaign year, split the resi prospects who received a quote into terciles of
`prospect_annual_bill_gbp`. Compare the share that pass quote→application, by tercile and by sign
of the quoted differential.

- **Primary (mechanism):** under the right arm, where the quote is cheaper than the market, the
  application share rises from the low tercile to the high one. Where the quote is dearer, it
  falls. Under the left arm it is flat across terciles, within its Wilson 95% interval. Each share
  is published with its n and its Wilson 95% interval.
- **Level:** pooled over 2016–21, the right arm's application share sits closer to the 0.24 base
  than the left arm's, in both signs.

## Prediction (written before the run)

1. Left arm: no tercile gradient, beyond what elasticity draws make (they are independent of the
   bill).
2. Right arm, 2016–21: a gradient in the predicted direction, of order 0.03–0.05 between the
   bottom and top terciles at a ±5% position. The levels are pulled toward 0.24.
3. Right arm, 2022–25: a steeper gradient, and the top tercile at a cheaper quote applies **more**
   than under the left arm.
4. The won book's mean electricity EAC rises against the left arm in the years where the campaign
   quotes below the market. This is the director's P5 point, that a large home is cheaper to win,
   now expressible.

**What would refute it:** a flat right-arm gradient. That would mean the bill is not reaching the
funnel on the run's own path, which the controls say cannot happen. Also refuting: a level that
does not move toward the base in 2016–21.

## What flips the switch

This is a **baseline fidelity** change. It is decided blind to company results (R13), so **no P&L,
book-size or CLV figure takes part in the decision.** Flip it on when the mechanism grade (1)–(2)
holds on at least 3 of 4 roll seeds. If (2) fails, the switch stays off, the cause is filed, and
the result goes on the page. It changes no curriculum value and no ruling, so it is not a G9 wait.
It goes into the order of default-off switches
(`docs/staging/records/SEAT_RECORD_THE_DEFAULT_OFF_SWITCHES_AND_THE_ORDER_THEY_FLIP_IN_2026-11-24.md`)
as one more S-row.

## GAPs carried, named and not load-bearing for the grade

- **A gas-only (split) home** is scaled on its gas bill against the electricity differential. The
  funnel decides on the electricity position alone (first-term page §14), so 4% of prospects carry
  that mismatch.
- **Both legs are ex-VAT.** The renewal leg reads billed `revenue_gbp`. The household is shown an
  inc-VAT Estimated Annual Cost, so both legs understate the pounds felt by the 5% domestic rate.
  The legs agree with each other; together they lean conservative (F11).
- **Nominal pounds** for 2016–25 against a curve calibrated in 2024 pounds. The renewal leg does the
  same.

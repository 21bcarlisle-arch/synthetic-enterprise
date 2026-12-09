# GB's traded product ladder and whether its term structure inverts

**Knowledge:** traded-products-and-the-term-structure

Written 2026-12-09 for B4_traded_product_ladder (K8, before any build). Design frame:
`docs/design/B4_TRADED_PRODUCT_LADDER_FRAME.md`.

## 1. Which products GB power trades (published)

Source: Ofgem, *Call for Input – Power Market Liquidity*, 8 December 2023 (ofgem.gov.uk,
`sites/default/files/2023-12/Call for Input - Power Market Liquidity.pdf`), read in full as text
on 2026-12-09.

- **The ladder the regulator enforced.** Under Secure and Promote (licence condition effective
  31 March 2014, Appendix 2), the Market Making Obligation required the six vertically integrated
  companies (Centrica, EDF Energy, E.On, RWE npower, Scottish Power, SSE) to post bids and offers
  on: **baseload and peakload Month+1, Month+2, Quarter+1, Season+1, Season+2, Season+3; baseload
  only Season+4** (Appendix 3). Maximum spreads: 0.5% baseload M+1 to S+2; 0.6% baseload S+3, S+4;
  0.7% peakload M+1 to S+2; 1% peakload S+3. Windows 10:30-11:30 and 15:30-16:30 on working days;
  clips 5 MW and 10 MW.
- **Suspended 18 November 2019**, after RWE was released on 30 October 2019 (CfI footnote 1).
  Since then curve spreads have "widened since the end of the MMO in November 2019 and reached
  consistently high levels in 2022, although reducing somewhat in 2023" (CfI main finding 4).
- **Ofgem's own taxonomy (CfI 2.16-2.17).** Prompt: day+2, weekend, next week, balance of week and
  month, up to front month. Curve: contracts of at least one month. Near curve: months and the
  front quarter. Far curve: quarter+2 onwards.
- **Where liquidity sits.** Total GB power traded volume has fallen since 2016, most since 2020,
  with its low in 2022; months and seasons fell most. **Quarters rose from Q4 2022**, which Ofgem
  links to the cap's move from seasonal to quarterly indexation. Day-ahead spreads have stayed
  broadly constant since 2016. GB is the second most liquid NW European power market, after
  Germany. Gas liquidity has been found "satisfactory", power "considerably lower" (CfI 1.6).
- **When hedging is done.** Churn is higher in summer, "linked to the tendency for a significant
  proportion of forward hedging to be done by late summer, ahead of the delivery of the Q4 and
  Winter season contracts" (CfI footnote 35).
- **Calendar.** GB power seasons are Summer (April-September) and Winter (October-March), on the
  EFA calendar of 4- and 5-week months and six four-hour blocks a day
  (`wholesale_scope_independence_evidence_2026-07-29.md` §1.1, citing the ICE EFA Calendar).

GB gas (NBP, a virtual hub, traded on ICE) quotes day-ahead, months, quarters, seasons and gas
years (`uk_power_forward_curves_2016_2025.md` §1; the same note's §2 table is unsourced, see §5).

## 2. Does the near end cross the far end? Measured

Question: in the real record, does near-term power sit above the 12-month forward (inverted)
in some weeks and below it (contango) in others, and how often?

Inputs, both already in the repo:
- far end: Ofgem's weekly 12-month baseload forward for the cap's reference basket, each trade
  week given its delivery start
  (`ofgem_forward_weekly_with_delivery_start_2021_2026.json`, 222 assigned weeks, 2021-02-01 to
  2025-06-02);
- near end: the daily mean of Elexon's half-hourly **System Sell Price** (`sim/cache/
  elexon_ssp_full.json`), averaged over the same trade week. **SSP is the imbalance price, not a
  day-ahead auction price.** It is used because the cached day-ahead market index ends on
  1 January 2021, before the forward series starts. It is noisier than day-ahead, so per-week
  signs are noisier. The quarterly means and the count of sign changes are the robust reading.

| Trade quarter | Weeks | Near (SSP) £/MWh | 12-month forward £/MWh | Forward / near | Weeks near > forward | Realised SSP over the forward's 12 months |
|---|---|---|---|---|---|---|
| 2021 Q1 | 9 | 54.0 | 55.6 | 1.03 | 33% | 203.9 |
| 2021 Q2 | 13 | 78.5 | 68.8 | 0.88 | 77% | 203.9 |
| 2021 Q3 | 13 | 135.2 | 86.2 | 0.64 | 100% | 190.2 |
| 2021 Q4 | 13 | 194.8 | 136.9 | 0.70 | 92% | 184.1 |
| 2022 Q1 | 12 | 216.3 | 180.1 | 0.83 | 83% | 139.5 |
| 2022 Q2 | 13 | 154.1 | 210.0 | 1.36 | 8% | 117.2 |
| 2022 Q3 | 12 | 284.1 | 372.0 | 1.31 | 0% | 105.8 |
| 2022 Q4 | 12 | 181.5 | 333.0 | 1.83 | 17% | 86.2 |
| 2023 Q1 | 13 | 135.5 | 158.0 | 1.17 | 8% | 75.2 |
| 2023 Q2 | 12 | 87.2 | 131.5 | 1.51 | 0% | 71.1 |
| 2023 Q3 | 13 | 80.2 | 117.5 | 1.47 | 0% | 70.7 |
| 2023 Q4 | 13 | 85.0 | 103.4 | 1.22 | 23% | 75.6 |
| 2024 Q1 | 13 | 66.4 | 71.0 | 1.07 | 23% | 82.0 |
| 2024 Q2 | 13 | 66.8 | 81.2 | 1.22 | 8% | 83.3 |
| 2024 Q3 | 14 | 71.5 | 83.4 | 1.17 | 36% | - |
| 2024 Q4 | 12 | 91.9 | 82.7 | 0.90 | 75% | - |
| 2025 Q1 | 13 | 107.3 | 90.3 | 0.84 | 77% | - |
| 2025 Q2 | 9 | 77.4 | 80.6 | 1.04 | 67% | - |

Reading:
- **Inverted in 89 of 222 weeks (40%).** By year: 2021 38 of 48, 2022 13 of 49, 2023 4 of 51,
  2024 18 of 52, 2025 (to June) 16 of 22. The sign changes 43 times, forming 44 runs.
- **Both shapes last for quarters.** In H2 2021 near was above the 12-month forward in nearly every
  week while prices rose. From Q2 2022 through 2023 the forward sat 17-83% above near, so a
  supplier hedging 12 months out paid a steep premium over prompt. The inversion returned in
  winter 2024-25.
- **The ratio spans 0.25 to 5.76 in single weeks** and 0.64 to 1.83 in quarterly means. A
  forward-over-spot premium fixed at 8-19% (the unsourced table in
  `uk_power_forward_curves_2016_2025.md` §2) would miss both ends.
- **The forward is not a forecast.** In 100 of 168 weeks with a full delivery year observed, the
  forward was above the SSP that delivery year realised. The forwards bought in H2 2022 delivered
  at about a third of their price.

Probe: `/tmp/b4_probe.py` on 2026-12-09 (not kept). The method is above and can be re-run from
the two named inputs in a few lines.

## 3. What the world and company do today (read from code, 2026-12-09)

- **World:** `sim/forward_curve.py:233-239` makes one forward per (date, tenor, fuel) as
  `spot_ewma × seasonal × (1 + term_premium)`, with the premium growing as √tenor. It cannot put
  the near end above the far end except through the seasonal table. From February 2021 the world
  also quotes Ofgem's single 12-month price (`published_forward_quote`). It quotes no named month,
  quarter or season.
- **Company:** `company/pricing/tariff_engine.py:102-103` estimates one term slope from its own
  observed spot trend, capped at +15% a year (contango) and −8% a year (backwardation). The measured
  quarterly range above, 0.64 to 1.83 over a 1.5-8 month lead, sits outside that cap at both ends
  in 2021 Q3 and 2022 Q4. The cap is a company belief, so the company may hold it. It should be
  graded against this range once the world publishes a ladder.
- **Three unused tenor enums** (`HedgingSchedule`, `GasForwardCurve`, `ForwardCurveConfidenceBand`)
  still have no production caller (re-grepped 2026-12-09), as the frame recorded.

## 4. Gaps

- **GAP: the inside of the curve.** No free source found for dated month, quarter and season
  settlement prices for GB power or NBP gas, 2016-2025. Ofgem publishes only the cap basket's
  12-month average, so whether Winter traded above the following Summer, week by week, cannot yet
  be measured. Candidate sources are ICE end-of-day data (licensed) and Ofgem's Wholesale Market
  Indicators (monthly charts, not settlement series).
- **GAP: 2016 to January 2021.** No dated forward (already recorded on the forward series).
- **GAP: gas near against far.** No cached NBP day-ahead or SAP series, so §2 is power only. The
  2021-22 summer-above-winter gas inversion is widely reported (S&P Global, Argus). Those pages
  refused automated fetches on 2026-12-09, so no figure from them is used here.
- **GAP: the day-ahead price for 2021-2025.** The cached market index stops on 1 January 2021.
  Re-running §2 on day-ahead would remove the imbalance-price noise.

## 5. Correction beside an existing claim

`uk_power_forward_curves_2016_2025.md` §2 gives a "pre-crisis 8-19%" table of day-ahead against
Year+1 with "~" values and no dated source. Nothing in the repo establishes it, and §2 above
measures a much wider and two-signed relationship for 2021-2025. A marker is added beside that
table.

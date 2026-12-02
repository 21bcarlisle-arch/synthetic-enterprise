# One GB time convention for every half hour, and the clock-change days checked as a class

**Knowledge:** smart-meters-and-half-hourly-settlement

Written 2026-12-02 for the director's steer of the same day
(`docs/staging/advisor/done/DIRECTOR_STEER_ONE_DECLARED_GB_TIME_CONVENTION_AND_CLOCK_CHANGE_DAYS_CHECKED_AS_A_CLASS_2026-12-02.md`).
This is the one place the convention is declared. Code that converts time, settlement periods or
half-hour energy either calls `sim/settlement_clock.py` or is listed in section 3 with what it does
instead. The control over the class is
`tests/simulation/test_clock_change_days_are_settled_as_a_class.py`.

## 1. The convention

| Question | What this project uses | Evidence |
|---|---|---|
| What is a settlement day? | A GB **local** calendar day, from local midnight to the next local midnight. | NESO's historic demand data: SETTLEMENT_DATE "This follows clock change." The cached Elexon SSP record (below). |
| How many periods does it have? | **46** on the last Sunday of March, **50** on the last Sunday of October, **48** on every other day. | Measured 2026-12-02 on the cached Elexon system-price record (`sim/cache` via `sim.cache_store.get_cached_prices`, 2015-11-07 to 2025-06-07): every spring clock-change day 2016-2025 has 46 records numbered 1-46, every autumn one 2016-2024 has 50 numbered 1-50. |
| What is period 1? | The half hour starting at local midnight. NESO: "Settlement period 1 runs from 00:00-00:30." | NESO historic demand data, field SETTLEMENT_PERIOD (historic_demand_data_2026 page, read 2026-12-02). |
| How does a period map to an instant? | Period *p* of day *D* starts at `UTC(local midnight of D) + 30 min x (p - 1)`. Periods count **elapsed real half hours**, never clock readings. | `sim.settlement_clock.period_start_utc`; the inverse `sim.neso_carbon_intensity.settlement_key`. A clock-reading count (`hour*2 + minute//30 + 1`) numbers the spring day 1..48 and gives two periods 3 in autumn. |
| Which time base do we store? | Instants are **UTC**. Settlement keys are `(local settlement date, period)`. A household's demand shape is **48 local-clock half hours**, slot 0 = 00:00 local. | Elexon FUELHH `startTime` is a UTC instant (measured 2026-10-05: the row labelled (D, 48) up to 2022 starts at D-1 23:30Z; see `sim.elexon_fuel_outturn.row_settlement_key`). |
| How does a period read a household's demand? | Through `sim.settlement_clock.local_slot(day, period)`: the local half hour the period falls in. In spring, slots 2-3 (01:00-02:00) never happen and are not read. In autumn, they happen twice and are read twice. | Physics: a household lives by the clock on the wall. |
| MW or MWh? | A half-hour **energy** is MWh. An average **power** over a half hour is MW, and its energy is `MW x 0.5` MWh. Elexon system prices are £/MWh. FUELHH, NESO embedded generation and NESO demand are MW averages. | The field units of each stream. No path here converts MW to energy except the grid-carbon weighting, which weights by MW within a period and never sums MW across periods as energy. |
| A fixed daily charge | Prorated over **the day's own periods**, so a 46- or 50-period day recovers exactly one day's standing charge and fixed network share. | Ofgem's cap is set per day; a day is a day however long it is. |
| Revisions | The world reads one vintage of each stream: the cached copy, fetched once. It does not model revision. FUELHH and system prices can be revised after first publication. NESO says its historic demand data is "populated 21 days in arrears", with later corrections to solar. | GAP T2 below. |

### GAPs

- **T1, the BSC wording. Closed 2026-12-02.** The Code's text is now in the commons:
  `docs/domain_artefact_library/regulatory/bsc_settlement_day_and_settlement_period.md` (BSC X-1
  v133.0 and X-2 v62.0, both effective 2026-10-29). A Settlement Day runs "from 00:00 hours to 24:00
  hours on each day"; a Settlement Period "starts at the spot time occurring at the beginning of the
  half hour and ends at the spot time occurring exactly thirty minutes later", the first at 00:00.
  The Code keeps a separate UTC Day, so the plain Settlement Day is local. The Code states no
  46/48/50 count; that follows from the definitions. The convention above agrees with the text.
  (The glossary URL first tried returned 404; the text is on `www.elexon.co.uk/bsc/document/...`.)
- **T2, revisions.** Which vintage the cached SSP and FUELHH copies hold (first publication or later
  revisions) is not recorded, and nothing measures how far a revised half hour moves. GAP.
- **T3, anomalous day lengths in the record. Answered 2026-12-02: the gaps are Elexon's.** The
  cached SSP record holds 3,468 days of 48 periods, 14 of 46, 9 of 50, 9 of 47 and 1 of 45.
  *Correction, 2026-12-02: this line first said "10 ordinary days are short of 48 (nine by one
  period, one by three)". That counted the 14 days of 46 as all spring clock-change days. Four of
  them are ordinary days short by two.* Measured by day: **14 ordinary days are short, 20 periods
  in all.** Nine are short by one (2016-01-03, 2018-10-18, 2019-01-01, 2019-08-23, 2019-09-17,
  2019-10-02, 2019-11-23, 2021-01-07, 2023-01-17). Four are short by two (2018-12-12, 2022-05-31,
  2022-10-22, 2023-03-18). One is short by three (2023-01-22, periods 9-11). On 2026-12-02 Elexon's
  Insights API (`data.elexon.co.uk/bmrs/api/v1/balancing/settlement/system-prices/<date>`) returned
  the same counts and the same missing periods on all 14 days. So the gaps are in Elexon's
  published record, not in our fetch. Settlement skips a period with no price and does not guess
  one, so those half hours go unsettled. That is 20 of about 167,000 periods. Why Elexon publishes
  no price for them is not established. The 2025-10-26 autumn day falls after the cache ends on
  2025-06-07.

## 2. What was wrong, and what moved

Until this change, the settlement writers walked periods `1..48` on every day and read
`shape[period - 1]`: `run_hedged_term`, `run_deemed_term`, `run_flex_term` and their
`_settled_volumes` true-up in `simulation/hedged_settlement.py`, and `run_settlement` in
`simulation/settlement.py`.

- **Autumn (50 periods).** Periods 49 and 50 were never settled. They are priced in the record, so
  each autumn day lost an hour of consumption, revenue, wholesale cost and levies. On every period
  from 5 onwards, the period also read demand from one hour later than it should.
- **Spring (46 periods).** Periods 3-46 read demand from one hour earlier. The day's last hour of
  demand (local 23:00-24:00) was dropped instead of the hour that did not happen (01:00-02:00).
  Standing charge and fixed network share were prorated `/48` over 46 periods, so 2/48 of a day's
  charge was never billed.
- **Peak bands.** Time-of-use and Economy 7 bands were chosen by period number. On both days that
  put the band an hour away from the wall clock after 01:00.
- **Void days.** `sim/customer_state_layer.py` priced a void day's standing charge `/48` per period,
  to match the writer. It now uses the day's own period count.

Expected size: 2 days in about 730. The autumn day gains about 1/24 of a day's energy, and the spring
day's standing charge gains 2/48. That is well under 0.1% of any annual figure. This is a fidelity
fix, decided without looking at company results. No book has been re-run for it, so I cannot yet
say what moves. The next book is the measurement.

## 3. Inventory: every path that converts time, settlement periods or half-hour energy

"By reference" means the path calls the declared helper or one the control checks against it. "Own
code" means it carries its own arithmetic.

| Path | What it does | Follows the convention? | In the control? |
|---|---|---|---|
| `sim/settlement_clock.py` (new) | `periods_on`, `period_start_utc`, `local_slot` | The declaration | yes |
| `sim/neso_carbon_intensity.settlement_key` | UTC instant -> (date, period), elapsed half hours | yes, own code | yes |
| `sim/grid_carbon_history.settlement_periods_on` | 46/48/50 per day | yes, own code (a duplicate of `periods_on`, checked equal) | yes |
| `sim/elexon_fuel_outturn.row_settlement_key` | FUELHH row -> key from `startTime`, never the label | yes, by reference to `settlement_key` | yes |
| `simulation/hedged_settlement.py` (3 writers + true-up) | settles each period against price and demand | **now** by reference (was 1..48) | yes |
| `simulation/settlement.py::run_settlement` | legacy writer | **now** by reference (was 1..48) | yes |
| `sim/customer_state_layer.py` void day | per-period standing charge | **now** by reference (was /48) | no (unreached by the control; the writer's charge is) |
| `sim/grid_carbon_future.py` | matches a future period to the record at the same local clock time | own code, local-clock matching, documented for 46/50 | no |
| `sim/neso_embedded_generation.to_settlement_periods` | trusts NESO's (date, period) label, accepts 1..50 | yes, by NESO's label | no (no local copy of a clock-change day exercised) |
| `sim/system_prices_history.py` | passes Elexon's labels through unmodified | yes, by the source's label | measured, section 1 |
| `sim/profile_class_1.py`, `profile_class_3.py` | picks GMT/BST season by the last Sundays | yes, own code; no period arithmetic | no |
| `simulation/tou_periods.period_start_time`, `company/market/tou_periods.period_start_time` | period -> clock time as `(p-1)*30` min | deleted 2026-12-02: wrong after 01:00 on a clock-change day and called only by its own test | n/a |
| `company/market/tou_periods.is_peak_period` via `saas/reporting/annual_report.py` | labels settled rows peak/off-peak | **now** by the local half hour, read by the company from the published GB clock (`company.market.tou_periods.local_slot`; the company may not import `sim/`). Was by period number. | yes (the mapping, checked equal to the world's) |
| `simulation/tou_periods.is_peak_period` (writer's band, and `simulation/settlement_daily.PeriodRegisters`' split) | bands a period peak/off-peak | **now** takes a period and maps it with `local_slot`. The writer already passed it a local slot, but the register passed the period number, so the two disagreed on clock-change days. Both now pass the period. | yes |
| `sim/weather_engine.py`, `simulation/demand_model.py`, `fabric_physics.py`, `premise_trace.py`, `hh_consumption.py`, `run_phase2b.py` | build 48-slot local-clock demand and weather | yes: the shape is local-clock by declaration, and settlement maps it | indirectly |
| `simulation/publish_consumption_data.py` | publishes the day's settlement periods from a 48-slot local-clock CSV | **now** by reference: 46/48/50 records, each read from its `local_slot` (was 1..48 labelled by column) | yes |
| `simulation/gas_settlement.py` | daily gas, gas day 05:00-05:00 | separate convention, out of this class | no |
| `company/` billing, collections, working days | calendar days, not periods | out of this class | no |

The remainder of the steer (items 4-5) landed on 2026-12-02: the peak band in both copies, the two
dead `period_start_time` copies, and `publish_consumption_data`. **What the band fix moves: nothing,
on the record.** Both GB clock changes fall on a Sunday, and the peak band is weekday-only, so a
period-number band and a local-clock band give the same answer on every real clock-change day.
The fix makes the band right by construction rather than right by the calendar. The publisher fix does change
its output on those two days (46 or 50 records, not 48). T1 and T3 are closed above; T2 stays open.

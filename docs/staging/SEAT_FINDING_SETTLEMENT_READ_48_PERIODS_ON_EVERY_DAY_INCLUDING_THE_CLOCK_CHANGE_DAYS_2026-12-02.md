**Severity:** LATENT · **Lane:** W1_market_weather · **Epoch:** unassigned · **Atom:** `unminted`

# Settlement read 48 periods on every day, including the clock-change days

Found on 2 Dec 2026 by the inventory the director's time-convention steer asked for
(`docs/staging/advisor/done/DIRECTOR_STEER_ONE_DECLARED_GB_TIME_CONVENTION_AND_CLOCK_CHANGE_DAYS_CHECKED_AS_A_CLASS_2026-12-02.md`).
The convention and the full inventory are in
`docs/market_research/gb_time_convention_and_clock_change_days_2026-12-02.md`.

**What was wrong.** The world's readers numbered periods correctly: 46 in spring and 50 in autumn,
counted in elapsed half hours from local midnight. The writers that settle against those prices did
not. `run_hedged_term`, `run_deemed_term`, `run_flex_term`, their `_settled_volumes` true-up and
`run_settlement` walked periods 1..48 and read `shape[period - 1]`.

| Day | Effect |
|---|---|
| Autumn | Periods 49 and 50 were never settled, although the cached SSP record prices them: an hour of energy, revenue, cost and levies lost. From period 5 on, each period read demand from an hour later. |
| Spring | From period 3 on, each period read demand from an hour earlier, so the household's 23:00-24:00 was dropped instead of the hour that never happened. Standing charge and fixed network share were prorated `/48` over 46 periods, so 2/48 of the day's charge went unbilled. |
| Both | TOU and Economy 7 bands were chosen by period number, an hour off the wall clock. |

**Measured.** On the cached Elexon SSP record, every spring clock-change day from 2016 to 2025 has
46 periods. Every autumn day from 2016 to 2024 has 50.

**Fixed, by reference to one helper.** `sim/settlement_clock.py` holds `periods_on`,
`period_start_utc` and `local_slot`. The writers and the void-day standing charge in
`sim/customer_state_layer.py` now call it. The control,
`tests/simulation/test_clock_change_days_are_settled_as_a_class.py`, runs the spring and autumn
days of 2019 and 2022 plus an ordinary day through every reader and writer. It checks:

- the period counts;
- that the UTC instants are contiguous and agree across paths;
- that each period is settled once, on its own hour;
- that the lived energy is right;
- that a day's fixed charges are recovered whole.

Against the writers as they stood before the fix, it fails on all four clock-change days. The
spring days also fail the fixed-charge check. A mutation that drops one period on a short day
also fails it.

**Size, predicted before any book: under 0.1% of any annual figure.** That is two days in about 730.
No book has been re-run, so I cannot yet say what moves.

**Not fixed, and handed on:**

- the company's peak/off-peak labelling of settled rows by period number in
  `saas/reporting/annual_report.py`, via `company/market/tou_periods.is_peak_period`;
- the two dead `period_start_time` copies;
- `simulation/publish_consumption_data.py`, which walks 1..48;
- GAPs T1-T3 on the convention page: the BSC wording, the stream vintages, and 10 ordinary days
  short of 48 in the cached record.

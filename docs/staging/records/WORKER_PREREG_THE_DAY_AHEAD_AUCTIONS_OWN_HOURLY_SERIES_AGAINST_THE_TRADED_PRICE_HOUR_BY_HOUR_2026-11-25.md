**Severity:** RECORDED · **Lane:** G_data_learning · **Atom:** `W1_6_physics_price_signal`

# Pre-registration: the day-ahead auction's own hourly series against the traded price, hour by hour (2026-11-25)

Filed before the probe first runs. It continues item 5 of
`WORKER_FINDING_THE_WEATHER_TO_PRICE_CHAIN_STEER_IS_HALF_ANSWERED_AND_ITS_REST_HAD_NO_WORK_ITEM_2026-11-24.md`
and closes the Limits line of `WORKER_RESULT_THE_TRADED_PRICE_GOES_NEGATIVE_IN_1_6_TO_2_3_TIMES_THE_DAY_AHEAD_AUCTIONS_HOURS_...`
("which hours match needs the auction's hourly series, which is not held").

## The series, now held

LCCC's `imrp-actuals` (OGL, datastore resource `d0e58993-d8b2-4ab5-90e0-518b1e7b2f1e`): "the actual
Intermittent Market Reference Price (IMRP) by date and hourly period. The IMRP is the GB Day Ahead Hourly
Price ... calculated as a weighted average across the Day Ahead Indices." This is the price the CfD
negative-hour rules test (electricity page §3). Fetched 25 Nov 02:4xZ through the CKAN API into a directory
outside the repo: 91,153 hours, 2016-06-30 period 1 to 2026-11-22 period 24, JSON sha256 `fadb1864…dbc3`.
Nothing of it enters the repo or any runtime input (W6); the counts it yields go to the knowledge page.

## What is seen before filing

Only the first five rows and the last row (the fetch's own print). No count, no negative, nothing per year.

## Predictions

Negative means IMRP < £0/MWh. A MID hour is built as in the 24 Nov probe. Hours are matched on
(settlement date, hour index) with hour index = period − 1 for IMRP and (period − 1) // 2 for MID.

| | Prediction |
|---|---|
| Q1 | IMRP negative hours: 0 in 2017 and in 2018; 2022 in [20, 40]; 2023 in [90, 130]; 2024 in [130, 160]; 2025 in [140, 200]. |
| Q2 | Of IMRP-negative hours in 2022-24 that MID prices, ≥ 80% are also MID-negative (MID as a near-superset). |
| Q3 | Of MID-negative hours in 2022-24 that IMRP prices, 40-65% are IMRP-negative. |
| Q4 | IMRP hours inside six-hour runs (≥ 6 consecutive negative hours): share ≥ 50% in 2023 and in 2024, above MID's 41% and 39%. |
| Q5 | Hourly mean of MID − IMRP within ±£3/MWh in every full year 2017-2025; hourly MAE ≤ £4 in 2017-2019 and ≤ £12 in 2023-2024. |

## Decision rule

- (a) If Q2 holds, MID's negatives contain the auction's, and its excess is a false-positive rate that can be
  stated per year as the forward levy's error, measured hour by hour rather than at the count level.
- (b) If Q2 misses, MID is not a superset either, and the forward levy must test its rules against an hourly
  price the world draws to match the auction's own negative-hour count and run structure, graded on this series.
- Either way, the auction's own six-hour-run counts replace the "not measured (GAP)" line for AR2-AR3 units.

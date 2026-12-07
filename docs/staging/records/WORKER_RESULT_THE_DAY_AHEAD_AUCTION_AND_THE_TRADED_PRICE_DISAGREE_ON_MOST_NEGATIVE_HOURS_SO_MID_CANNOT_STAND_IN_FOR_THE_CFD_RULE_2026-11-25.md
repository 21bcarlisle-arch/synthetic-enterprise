**Severity:** RECORDED · **Lane:** G_data_learning · **Atom:** `W1_6_physics_price_signal`

# Result: the day-ahead auction and the traded price disagree on most negative hours, so MID cannot stand in for the CfD rule (2026-11-25)

Pre-registered in `WORKER_PREREG_THE_DAY_AHEAD_AUCTIONS_OWN_HOURLY_SERIES_AGAINST_THE_TRADED_PRICE_HOUR_BY_HOUR_2026-11-25.md`,
sha256 `4527137a…76cfa9` at 02:40Z, before the probe first ran. **Disclosure:** it was hashed, not landed,
before the run; it lands in the same commit as this record. Item 5 of the weather-to-price finding.

## The numbers

IMRP is LCCC's `imrp-actuals` (the CfD reference, the GB day-ahead hourly price). MID hours are built as in
the 24 Nov probe. "Both" counts auction-negative hours that MID prices and that are also MID-negative.

| Year | Auction negative hours | In six-hour runs (runs) | Auction-neg also MID-neg | MID-neg also auction-neg | Mean MID − IMRP | Hourly MAE |
|---|---|---|---|---|---|---|
| 2017 | 0 | 0 (0) | — | 0 of 20 | −0.62 | 5.66 |
| 2018 | 0 | 0 (0) | — | 0 of 9 | −0.50 | 6.34 |
| 2019 | 1 | 0 (0) | 0 of 1 | 0 of 29 | −1.03 | 5.53 |
| 2020 | 91 | 37 (3) | 50 of 87 (57%) | 50 of 161 (31%) | −1.33 | 6.42 |
| 2021 | 8 | 0 (0) | 2 of 8 | 2 of 31 | −5.26 | 22.44 |
| 2022 | 22 | 14 (2) | 13 of 22 (59%) | 13 of 67 (19%) | −6.43 | 32.50 |
| 2023 | 98 | 69 (7) | 46 of 98 (47%) | 46 of 203 (23%) | −0.53 | 13.87 |
| 2024 | 155 | 78 (9) | 83 of 155 (54%) | 83 of 233 (36%) | −1.12 | 9.97 |
| 2025 | 168 | 111 (10) | 66 of 168 (39%) | 66 of 237 (28%) | −0.77 | 11.68 |

Where they disagree, the other price is not near zero. In 2023-25 the auction-negative hours with MID ≥ 0 have
a median MID of £10.54, £7.08 and £6.31. The MID-negative hours with the auction ≥ 0 have a median auction
price of £17.86, £9.84 and £8.51. The auction's negatives are shallow, with a median of −£3.94, −£3.03 and −£2.19.

**Alignment check, run after the first result and before reading it as a finding.** Shifting MID by −2 to +2
hours, MAE is lowest at shift 0 in 2018, 2023 and 2024, and the shifts do not lift Q2 above 54%. IMRP carries
10 23-hour and 11 25-hour days on the clock changes, so both series are on UK local time.

## Predictions beside outcomes

| | Filed | Outcome |
|---|---|---|
| Q1 | 0 in 2017-18; 2022 [20,40]; 2023 [90,130]; 2024 [130,160]; 2025 [140,200] | 0, 0, 22, 98, 155, 168: **held** |
| Q2 | ≥ 80% of auction-negative hours are MID-negative, 2022-24 | 59%, 47%, 54%: **missed** |
| Q3 | 40-65% of MID-negative hours are auction-negative, 2022-24 | 19%, 23%, 36%: **missed, below** |
| Q4 | ≥ 50% of auction-negative hours in six-hour runs, 2023 and 2024 | 70%, 50.3%: **held** (2024 at its edge) |
| Q5 | mean MID − IMRP within ±£3 each year 2017-25; MAE ≤ £4 in 2017-19, ≤ £12 in 2023-24 | bias −5.26 (2021) and −6.43 (2022) out; MAE 5.5-6.3 in 2017-19 and 13.87 in 2023: **missed** |

Two of five held. Q2 and Q3 were wrong in kind. The filed model was MID as a noisier version of the same
price, so that its negatives would contain the auction's. They do not. The two markets disagree on which
hours are negative, not only on how many.

## What it means

- **Rule (b) fires.** MID is not a superset, so no per-year false-positive rate can carry its error. The
  forward levy must test the AR4+ any-hour rule and the AR2-AR3 six-hour rule on an hourly price drawn to
  match the auction's own negative-hour count and run structure, graded on this series.
- **The published counts are settled for the levy's own reference.** The page's [press] counts for 2024
  (139-149) and 2025 (149-190) came from different auctions. The CfD-relevant count is the IMRP's: 155 and 168.
- **The six-hour runs are now measured.** In 2023-25, 50-70% of the auction's negative hours sit in runs of six
  or more, against MID's 39-54%. The AR2-AR3 rule removes payment on more of the auction's negative hours
  than MID would suggest.
- **2020 is the outlier before 2023** (91 hours, 3 runs). It fits low lockdown demand. That is not attributed.
- **Not measured here:** what the IMRP's negatives cost in levy terms against the 24 Nov levy check, which
  used daily prices. That needs per-unit hourly output, which LCCC does not publish.

## Probe

Read-only, run from the repo root with `python3 -I`. The series was fetched through the CKAN API
(`datastore_search`, resource `d0e58993-d8b2-4ab5-90e0-518b1e7b2f1e`, 32,000 rows a page, sorted by `_id`)
into a directory outside the repo (JSON sha256 `fadb1864…dbc3`, 91,153 rows). The bulk CSV and dump URLs
returned HTTP 403 to a plain client. The API did not. The MID hour construction is the 24 Nov probe's. The IMRP
key is `(IMRP_Date[:10], Settlement_Period − 1)`. A six-hour run is a maximal run of at least 6 consecutive
negative hours, continuing across midnight.

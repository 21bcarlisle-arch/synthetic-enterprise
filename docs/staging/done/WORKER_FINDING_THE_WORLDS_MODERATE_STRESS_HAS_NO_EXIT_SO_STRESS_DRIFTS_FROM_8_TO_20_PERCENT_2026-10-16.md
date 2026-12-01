**Severity:** LATENT · **Lane:** W2_customer_generator · **Epoch:** 4 · **Atom:** `W2_38_the_worlds_debt_is_graded_against_ofgems_quarterly_series` · **Claim:** `the-budget-decides-how-much-of-each-bill-is-paid`
**Knowledge:** debt-and-collections -- `docs/market_research/debt_and_collections.md` (FCA Financial Lives rows, negative life events), `docs/market_research/household_budget_w2_4.md` §2026-10-16 (why this stays separate from the budget build)

# The world's MODERATE income stress has no way back to LOW, so stress drifts from 8% to 20% over a decade

*A second world defect, kept apart from the payment-draw fix on purpose. It came out of the
by-year table in
`WORKER_FINDING_THE_WORLDS_PAYMENT_DRAW_HAS_NO_PRICE_INPUT_SO_2022_CANNOT_RAISE_NON_PAYMENT_AND_THE_BUDGET_BUILT_FOR_IT_IS_UNWIRED_2026-10-16.md`.
Diagnosis and prediction only. No world code changes before the 2026-10-19 publish, and this fix
does not ship in the same build as the budget fix, because two changes landing together cannot be
told apart.*

## What was measured

Among billed electricity accounts at Q4, the share in MODERATE or HIGH stress rises steadily:
**8% (2016), 10%, 12%, 13%, 14%, 15%, 16%, 18%, 20% (2024)**. It rises in calm years and crisis
years alike (one seed, about 250 to 420 accounts a year, from the table in the finding above).

## What the published comparator counts, before comparing

FCA Financial Lives: the share of adults who had **a negative life event in the last 12 months**
(job loss, an unwanted cut in hours, bankruptcy, separation, serious illness, bereavement,
becoming a main carer). It was **19% in 2017, 21% in 2020, 20% in 2022 and 18% in 2024** (original
algorithm; `debt_and_collections.md`, FLS 2024 vulnerability report p. 36). That counts **people**,
over a **12-month flow window**. The world's tier is a **household stock state** with no window.
So the two levels are not like for like, and **19-22% is not the target for 20%.** What does carry
over is the **trend**. The published share is flat for seven years, and the world's doubles and
more. A stock driven by a steady flow and a steady exit rate should also be flat. A stock that
climbs for ten years means the exit rate is too low.

## The mechanism (read from the code, not yet measured by tier)

In `simulation/life_events.py`:
- new_baby, retirement_starts and divorce move **LOW → MODERATE**;
- job_loss and illness move **LOW or MODERATE → HIGH**;
- income_recovery moves **HIGH → LOW** at `_INCOME_RECOVERY_ANNUAL_PROB = 0.50`;
- **no event moves MODERATE → LOW.** A MODERATE household leaves only by getting worse first.
  Retirement-driven MODERATE is permanent unless a job loss or illness follows.

A second, smaller point sits in the same block. The comment on `_INCOME_RECOVERY_ANNUAL_PROB` cites
"median UK unemployment spell ~6 months". Under a constant hazard, a 6-month median means
about **0.75** recover within a year, not 0.50 (1 − 0.5², derived). So HIGH also drains more
slowly than its own source says.

## Prediction (filed before any tier-by-year measurement)

- **S1.** Split by tier, the drift is in **MODERATE**: MODERATE's share of billed accounts rises
  monotonically, or nearly so, from 2016 to 2024, and at least 80% of the 12-point rise is
  MODERATE. HIGH stays within ±3 points of its 2017 share in every year.
- **S2.** Among accounts present in both Q4 2016 and Q4 2024, no account goes from MODERATE to LOW
  without passing through HIGH (it follows from the code; the check is that the instrument agrees).
- **S3, the fix's effect.** Adding a MODERATE → LOW exit holds the MODERATE + HIGH share within ±3
  points of its 2017 level over 2017-2024, provided the exit is at least as fast as HIGH's 0.50.

*Refutation:* if HIGH carries most of the rise, the defect is the slow HIGH exit (0.50 against its
source's 0.75), not the missing MODERATE exit. Say so beside S1.

## What the fix needs before it is built (K8)

- **A sourced exit rate from MODERATE.** **GAP.** No figure is on the knowledge layer for how long
  a household's finances stay strained after a birth, a separation or retirement. Candidates to
  research: ONS/Understanding Society persistence of financial difficulty, and FCA FLS movement
  between "financially resilient" states. Do not pick a number.
- **Whether retirement belongs in MODERATE at all.** Pensioner income is stable. The published
  driver is the drop in income at retirement, not ongoing strain. Research before keeping the
  transition.
- **HIGH's exit rate re-read against its own cited source** (the 0.50 against 0.75 above).

## How it interacts with the budget build

The budget build (`household_budget_w2_4.md` §2026-10-16) does not read the stress tier. It reads
the margin. The per-bill transient draw that stays in place does read the tier, so this drift
keeps nudging the world's heads upward whichever build lands first. **Order:** the budget build
lands first, as the first world change after the publish. This fix goes in a later build, so each
move in the yearly table can be attributed to one change.

**Fate:** open, for a build after the budget build. The page and the exit-rate research come first.

## 2026-11-30: S1 and S2 graded at HEAD 723bbb4cf7, by cause

**What changed since filing.** B7 (d)1 (`b1d3860b8d`, 20 Oct) gave ONE route into MODERATE an exit.
A job loss now ends into a five-year scar (`reemployed` → MODERATE), and `income_scar_ended` returns
the household to LOW. Birth, divorce and retirement still enter MODERATE with no exit. The HIGH coin
(0.50) now applies only to illness and the opening stock, so the 0.50-against-0.75 point above
applies to fewer households than when it was filed.

**Instrument.** `generate_life_events` is run 2016-2025 on 2,000 households per build era, all opened
at LOW (so this is the state machine's own drift, not the book's opening stock). The tier at each
year-end is tagged with the event that put the household in MODERATE. Probe:
`/tmp/rich_probe_stress/probe.py` (not committed). Shares are % of households:

| Era | Year | MOD+HIGH | HIGH | MOD | of which birth | divorce | retirement | job-loss scar |
|---|---|---|---|---|---|---|---|---|
| post_2000 | 2017 | 9.0 | 1.7 | 7.3 | 4.6 | 0.6 | 0.0 | 2.1 |
| post_2000 | 2024 | 27.8 | 2.5 | 25.2 | 15.6 | 2.5 | 0.0 | 7.2 |
| 1965_1980 | 2017 | 10.1 | 2.0 | 8.1 | 3.8 | 0.5 | 1.5 | 2.3 |
| 1965_1980 | 2024 | 29.7 | 2.2 | 27.5 | 13.4 | 2.1 | 5.2 | 6.8 |
| 1945_1964 | 2017 | 15.4 | 2.4 | 13.0 | 4.0 | 0.6 | 6.5 | 1.9 |
| 1945_1964 | 2024 | 46.3 | 2.0 | 44.3 | 14.1 | 1.9 | 20.2 | 8.1 |

- **S1 holds.** MODERATE rises every year in every era, and it carries the whole rise: HIGH stays
  within 1.5-2.8% throughout, inside ±3 points of 2017. The refutation clause (HIGH carries the rise)
  does not fire.
- **The causes, ranked.** Birth is the largest everywhere and still rising in 2025. Retirement comes
  next in the 1945-64 era, and it is the reason that era reaches 46%. The scar plateaus at about 7%
  from 2021: that is what an exit looks like, and it is the shape the other three lack. Divorce is
  small (about 2.5%).
- **S2 holds by construction, with one exception.** Apart from `income_scar_ended`, the only route
  from MODERATE to LOW still runs through HIGH (job loss or illness, then the coin or a scar). So
  S2 now reads "no MODERATE → LOW except by the scar ending".
- **Not measured here:** the book's billed-account table (the original 8% → 20%), which starts from
  the drawn opening stock and mixes eras by the real roster. The direction and its cause are settled.
  The book's level is not.

**Next (K8):** the exit-rate page for birth, separation and retirement is being researched as
`docs/market_research/moderate_income_stress_duration_after_birth_separation_retirement_2026-11-30.md`.
The fix is built from that page, not from a picked number.

## 2026-11-30: the fix, and its prediction filed before it ran

From the page above: retirement no longer moves LOW → MODERATE (retirees report less difficulty
than any working-age group). A birth's MODERATE ends 52 weeks after it, the statutory leave (the
years-since-birth path is a GAP). A separation's ends 5 years after it (Fisher & Low, Jenkins).
Both use the job-loss scar's own dated end, `income_scar_ended`, which no longer waits on retirement.

**Prediction, same probe, same seeds:** in every era, MOD+HIGH in 2018-2025 stays within ±3
points of its own 2017 level (S3 as filed). The birth column is flat at about one year's birth
hazard (2-5%), divorce rises to about 1.5-2% and levels off by 2021, and retirement reads 0.
HIGH is unchanged to the decimal against the table above, because no HIGH gate reads a MODERATE
cause and no draws move. *Refutation:* any era whose MOD+HIGH climbs more than 3 points over
2017-2025.

**Result (same probe, same seeds, 2,000 per era):**

| Era | 2017 | 2019 | 2021 | 2023 | 2025 | before the fix, 2025 |
|---|---|---|---|---|---|---|
| post_2000 MOD+HIGH | 6.4 | 10.8 | 13.6 | 14.4 | 12.6 | 28.5 |
| 1965_1980 MOD+HIGH | 6.8 | 10.7 | 11.0 | 12.4 | 12.1 | 31.4 |
| 1945_1964 MOD+HIGH | 7.4 | 10.8 | 12.5 | 12.4 | 11.8 | 48.9 |

- **The S3 prediction as filed is REFUTED.** MOD+HIGH rises 4-7 points from 2017 to 2021, more than
  ±3. **What I missed:** every household opens at LOW, so a five-year spell (the job-loss scar,
  now also separation) needs five years to fill from an empty stock. The scar column goes from 2%
  in 2017 to 7% in 2021 and is flat from then on. Divorce does the same at about 1.5%. **From 2021
  to 2025 every era stays within ±1.8 points**: the drift has stopped. What is left is warm-up.
- Births are flat at 1.6-2.6% and retirement at 0, as predicted. HIGH matches the table above to
  the decimal in every era and year, as predicted.
- **What is left, filed separately:** the opening stock is all LOW (`Household.income_stress`
  defaults to LOW and no roster draw sets it), so 2016-2020 understates MOD+HIGH against the world's
  own steady state of about 12%. That is a fidelity defect of its own. It is not fixed here because
  it would be a second variable in the same build.

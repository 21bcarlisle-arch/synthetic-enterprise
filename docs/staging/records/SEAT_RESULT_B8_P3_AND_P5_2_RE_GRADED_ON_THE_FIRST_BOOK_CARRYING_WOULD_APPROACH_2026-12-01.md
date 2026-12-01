**Severity:** RECORDED · **Lane:** B_commercial · **Epoch:** 3 · **Atom:** `B8_discovered_price_sensitivity_holdout` · **Claim:** `b8-regrade-p3-and-p5-2-on-the-first-book-carrying-would-approach-and-the-floor-record`

# B8 re-graded on the first book carrying would_approach and the floor record: P3a is 20, P3c is refuted again, and the floor leg does not fire

*Delivery seat (autonomous worker), 2026-12-01. This re-grades P3 and P5.2 of
`SEAT_PREREG_B8_THE_HOLDOUT_SWITCHED_ON_IN_THE_STANDING_POLICY_2026-11-23.md` (not amended). The
book is `docs/reports/run_output_3e91a1c323_20261201T075225Z.json`. Its `producing_commit` is
3e91a1c323, which descends from 6403750a49 (`merge-base --is-ancestor`). 6403750a49 added
`would_approach` to `retention_blind_holdout_log` and the floor record
`essentials_gone_without_by_household_year`. The 30 Nov grade
(`SEAT_RESULT_B8_P1_TO_P5_GRADED_ON_THE_FIRST_BOOK_CARRYING_THE_HOLDOUT_2026-11-30.md`, on
372beda92f) could only bound P3a at 17.7 to 27, and P5.2 could not be read at all.*

**The decision.** The switch stays ON. None of P5's four legs fires, and the floor leg can now be
read. One exposure is recorded below: the holdout withheld a cut of about £40 from one household that
the world already records as going without. It is a sample of one, and the leg does not fire on it.

## The new record works

The control 6403750a49 promised holds on this book:

- On all 98 treated rows, `would_approach` equals membership of `retention_log`. There are 0
  mismatches.
- No held (account, date) row is in `retention_log`.
- No `retention_log` row is missing from the blind log.

So on the held arm, `would_approach` names the renewals the holdout actually changed. The finding
`seat-finding-b8-the-holdouts-would-offer-is-not-would-approach-and-the-floor-off-rule-has-no-record`
closes as done with this commit.

## P3, with the held count measured rather than bounded

| read | treated (stayed) | held (stayed) | effect | 95% |
|---|---|---|---|---|
| pooled | 98 (77) | 50 (36) | +0.066 | −0.074, +0.219 |
| `would_offer` | 38 (29) | 27 (16) | +0.171 | −0.054, +0.385 |
| **`would_approach`** | **24 (15)** | **20 (9)** | **+0.175** | **−0.112, +0.427** |
| not `would_approach` | 74 (62) | 30 (27) | −0.062 | −0.182, +0.108 |

All four reads are undecided. The `retention_log` base is 24 approached renewals: mean
`retention_cost_gbp` £40.47, mean `expected_term_margin_gbp` £68.96 (median £10.15), 15 retained and
9 churned despite the offer.

| side | this book | 30 Nov bound | prediction | grade |
|---|---|---|---|---|
| P3a held renewals that would have been approached | **20** | 17.7 to 27 | 10 to 60 | **holds** |
| P3b company: offer cost not spent (20 × £40.47) | **£809** | £742 to £1,131 | £400 to £2,500 | **holds** |
| P3c company: margin lost to saves not made (20 × 0.175 × £68.96) | **£241** (interval −£155 to +£589) | £269 | point −£100 to +£150; under £500 at the top | **refuted on both clauses** |
| P3d company: net (P3b − P3c) | **+£568** (+£220 at the effect's top) | +£473 to +£862 | positive | **holds, and now at the interval top too** |
| household: the cut the held households did not get | £809 | £742 to £1,131 | none | a transfer to the company, not value |

- **The 30 Nov estimate was close.** It guessed 27 × 23/35 ≈ 17.7. The measured count is 20. On the
  treated arm, 14 of 38 `would_offer` renewals (37%) were not approached. On the held arm it is 7 of
  27 (26%).
- **P3c misses for the same reason as on 30 Nov.** The point effect, +0.175, is five times the prior's
  +0.035. The mean margin, £69, is pulled up by a few large terms: on the median margin, P3c is £36.
  The effect is undecided, so £241 is a point inside an interval that spans zero. It is not a
  measured loss.
- **P3d is more robust than on 30 Nov.** On 30 Nov the net was about +£60 at the effect's interval
  top, using the low count. With the count measured, it is +£220 at the top.

## P5.2, the floor leg: readable, and it does not fire

**What the record is.** The record is the core basket each household went without, per year, to
meet its energy bill. It is the world's truth, read only by this grade, never by the company. It is
not the comfort or heating floor, which is still a GAP (6403750a49). So this leg reads the one floor
quantity the run computes.

**The window.** "Within its next term" is read as the event's calendar year plus the next one. The
record is per calendar year and a term is about 12 months.

| rows with a floor record in the window | held | treated | Fisher p |
|---|---|---|---|
| event year or next year | 5 of 50 | 4 of 98 | 0.17 |
| next year only | 3 of 50 | 2 of 98 | 0.34 |
| the two years before the event (baseline) | 3 of 50 | 5 of 98 | 1.0 |

The leg says "any held household appears … where the treated twin it was drawn beside did not". The
coin is per (account, date), so no literal twin exists. A held row's twin is therefore that same
renewal drawn treated. For a held row with `would_approach` False, the twin would have been treated
identically, so the holdout changed nothing for it. That leaves the rows the holdout actually changed:

- **4 of the 5 held hits had `would_approach` False.** They are SYN-2016-149 (2017-03-22),
  PROS-2016-0092 (2017-03-28), SYN-2016-012 (2019-01-10) and SYN-2016-419 (2023-09-22). SYN-2016-419
  had `would_offer` True but failed the later gates, so it would not have been approached on either
  arm. Its 2024 onset (£4,401 gone without, 16 leg-months) is not the holdout's doing.
- **1 of the 20 held `would_approach` rows appears.** It is PROS-2016-0092, renewing on 2020-03-27.
  It went without £2,891 in 2018 and £2,082 in 2019, before the event. It went without £2,005 in 2020
  and £2,335 in 2021. Its next-term figure is inside its own pre-event range. The cut withheld was
  about £40 a year, about 2% of what it went without. Of the 24 treated `would_approach` rows, none
  appears.
- **The verdict: the leg does not fire.** Nothing in the record moves at the one row where the
  holdout changed something. The arms do not differ, at any window, beyond what their baseline already
  shows.

**The exposure, recorded and not acted on (M3).** The holdout withheld a retention cut from a
household that the world records as already below the floor. On a sample of one, the record cannot
show whether £40 deepened a shortfall of about £2,000. M3 says no gain justifies a breach, and a held
renewal's gain is information.

- **The proportionate fix** is to exempt from the blind coin any renewal where the company observes
  payment difficulty: arrears, a payment plan, or a PSR flag. These are things a real supplier sees.
  Ofgem's vulnerability duties point the same way.
- **It is a design change to the instrument, not an off-rule.** Under K8 it goes knowledge page first.
  It is not built here.

## P5's other legs on this book

1. **Regulation.** Unchanged from 30 Nov. Does not fire.
2. **The floor.** Above. Does not fire.
3. **Harm learned.** The pooled, `would_offer` and `would_approach` reads are all undecided. Does
   not fire.
4. **Instrument broken.** P1a: 50 held of 148, inside the binomial 95% interval of 30 to 51 at
   p = 0.2716. That is the same edge as on 30 Nov. `blind_approach` is assigned, and no held row was
   approached. Does not fire.

## The script

`PYTHONPATH=. python3 /tmp/b8rg/g3.py docs/reports/run_output_3e91a1c323_20261201T075225Z.json`,
from the repository root. It splits `retention_blind_holdout_log` by arm, `would_offer` and
`would_approach`, and passes each cell through
`company.pricing.discovered_price_sensitivity.offer_effect_from_counts(n1, s1, n0, s0)`. It reads the
means from `retention_log`, takes `scipy.stats.binom.ppf` at 0.2716, and joins each row's (customer,
event year + k) against `essentials_gone_without_by_household_year.households` for k in {0, 1},
{1} and {−1, −2}, with `scipy.stats.fisher_exact` per window. The control (treated `would_approach`
against `retention_log` membership) is a set comparison over (customer_id, event_date).

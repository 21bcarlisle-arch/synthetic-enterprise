**Severity:** LATENT · **Lane:** W2_customer_generator · **Epoch:** 3 · **Atom:** `unminted`

**Knowledge:** how-households-choose

# The fix-end count and the recent drift above 0.20 are both measurement, not world defects

Found 12 Dec 2026 by the seat executor (claim `w2-fix-end-count-vs-events-and-recent-drift-multipliers`). It reads GAPs 3
and 4 of `docs/market_research/the_pre_crisis_split_between_the_fix_end_and_default_drift_hazards_2026-12-12.md` §5.
Pre-registered first: `docs/staging/records/SEAT_PREREGISTRATION_THE_FIX_END_COUNT_AGAINST_EVENTS_AND_THE_RECENT_DRIFT_MULTIPLIERS_2026-12-12.md`.
Book `390df04279`, one seed, residential, decision leg. Probes: `/var/tmp/se-k8split/gaps34.py`, `gap3b.py`, `gap3c.py`, `gap3d.py`.
No world value changes. The page's decision (nothing moves) stands.

## GAP 3: 138 fix ends against "80 events" is no double count

Each distinct (household, `fixed_term_end`) in 1 May 2017 to 1 May 2018, classified:

| what the record holds at the end | n |
|---|---|
| a fix-end `customer_event`, renewed | 34 |
| a fix-end `customer_event`, churned | 20 |
| **no event: the fixed row ends on its date and the next row is SVT (silent passive roll)** | 72 |
| supply ended before the date (11 moved out, 4 other) | 12 |

No end was re-dated or carried twice. The "80" counted every electricity `customer_event` in the window, and 34 of
the decision-leg events there are not fix ends. 29 are `svt_conversion` and 5 are `declined_fix`, all at the end
of an SVT row: a household **already on default** being offered a fix (`svt_conversion` = it took one).

**What this corrects.** The page's §3 table labelled `svt_conversion` "passive roll to default at a fix end". That is
the reverse movement. On reached ends the SwitTa-2018 fix end is: passive share 72/126 = 0.57 (calendar 2018, 0.62),
P(leave | active) 0.37 (0.41), **external per reached end 0.159 (page: 0.225)** and 0.155. Fix ends per fixed hh-yr
are 1.17 (page: 1.29). `H_fixed` (leavers / exposure) does not use any of these and is unchanged.

**The machine lesson, not a world defect.** A passive roll at a fix end writes no `customer_event`, so any rate whose
denominator is fix-end `customer_events` undercounts the ends by more than half (57-62%) and reads an external rate
too high. A reader who needs fix ends must take them from `account_state_log` (`fixed_term_end`, next row SVT).

## GAP 4: the recent drift is inside the band; the "lift" was an intensity read as a probability, plus noise

For every `svt_decisions` row starting in the window, the logged segment hazard is converted back to its annual rate,
and divided into the base constant, the market re-reference, the engagement factor and the channel factor. The
reconstruction is exact (0.999-1.001), once the probe uses the book's own uncoupled engagement draw:
`052cb09e85` landed after `390df04279`, and with the newer draw the ratio is off by exactly 0.54.

| window | market m(y)/m(2019-20) | engagement | channel | eng x chan | action propensity | drawn annual prob | expected leavers / hh-yr | realised | P(X>=obs) |
|---|---|---|---|---|---|---|---|---|---|
| SwitTa 2018 | 0.908 | 1.031 | 1.000 | 1.030 | 0.993 | 0.186 | 0.202 | 36 / 158.6 = 0.227 | 0.26 |
| calendar 2017 | 0.887 | 1.038 | 1.008 | 1.044 | 0.984 | 0.182 | 0.198 | 26 / 137.2 = 0.190 | 0.61 |
| calendar 2018 | 0.929 | 1.025 | 0.994 | 1.018 | 0.991 | 0.188 | 0.205 | 42 / 156.4 = 0.269 | 0.05 |

The rate in each window is exposure-weighted over the actual default stock. The stock's mix is close to the population
draw's: 72% direct debit; 22-24% disengaged by exposure, against the 0.289 hazard share used to normalise.

- **The drawn drift is 0.182-0.189 a year, inside the published recent band (0.15-0.20, M).** Nothing puts the world
  above it by construction.
- **Leavers per default hh-year is an intensity**, -ln(1-p), and it reads ×1.11 above the annual probability. That is
  the gap between 0.187 and 0.20-0.205.
- **What remains is one seed's dice.** The SwitTa window is ordinary. Calendar 2018 is a one-in-twenty draw. With 26-42
  leavers, a 95% band on the rate is about ±0.07.
- **Should the product average 1?** By design the market re-reference is below 1 here, because 2017-18 switched less
  than the 2019-20 window the constants were inferred in. Engagement and channel are normalised elsewhere (a measured SVT
  hazard share, and the drawn population), not over this stock, and over it they come to ×1.02-1.04. That second-order
  drift is the one `SVT_INERTIA_DISENGAGED_HAZARD_SHARE` already declares. It is not a defect.

## Pre-registered predictions, graded

- **3: CONFIRMED in direction, REFUTED in mechanism.** No double count (re-dated ends 0). But "most of the excess is
  ends never reached" is wrong: 12 of 84. Most of it is silent passive rolls, plus SVT-side events wrongly counted as fix ends.
- **4a: CONFIRMED.** The market re-reference is 0.89-0.93.
- **4b: REFUTED.** Engagement x channel is 1.02-1.04, inside 1.00 +/- 0.05. The lift was elsewhere: the measure itself.
- **4c: REFUTED as worded.** The factor product reproduces the *expected* count exactly. It misses the realised count
  by 12% and 31% in the two 2018 windows. The miss is sampling (p = 0.26, 0.05), and no other route is involved: every
  `svt_decisions` departure is cause `svt_inertia`.

## What remains open

- **A second seed** would settle whether calendar 2018's 42 is noise. It is a world run, worth taking only if a
  hazard move is ever proposed. The page's GAP 5 already names it.
- The page's GAPs 1 and 2 (the recall carry, and a practitioner's passive share) are untouched. GAP 2's world figure is now 0.57-0.62, not 0.39-0.66.

**Severity:** LATENT · **Lane:** W2_customer_generator · **Epoch:** 3 · **Atom:** `unminted`

**Knowledge:** how-households-choose

# Pre-registration: what the extra fix ends are, and why the recent default drift sits above 0.20

Filed 12 Dec 2026 by the seat executor (claim `w2-fix-end-count-vs-events-and-recent-drift-multipliers`), BEFORE any
read of the quantities below. Read only; no world value changes. Follows GAPs 3 and 4 of
`docs/market_research/the_pre_crisis_split_between_the_fix_end_and_default_drift_hazards_2026-12-12.md` §5.

**What is read.** Book `390df04279` (`docs/reports/run_output_latest.json`, shared tree), residential, the 2018 SwitTa
window (1 May 2017 to 1 May 2018) and calendar 2018. Probe: `/var/tmp/se-k8split/gaps34.py`.

**GAP 3. Each distinct (household, `fixed_term_end`) in the window is classified by what the record holds for it:**
a fix-end `customer_event` (renewed or churned) on that household's leg at that date; an event at a different date on
the same term (a re-dated end); the household gone before the date (departed on another route, moved out); or nothing.

*Prediction 3.* The excess is NOT a double count of real fix ends. Most of it (more than half) is ends the household
never reached, because it left first on another route or moved out; re-dated terms (two `fixed_term_end` values for one
fix) are the minority. *Wrong if* re-dated or duplicated ends are half of the excess or more.

**GAP 4. For every `svt_decisions` row whose segment starts in the window,** the annual rate behind the logged segment
hazard is recovered (`1-(1-h)^(365.25/days)`) and divided into: the base constant (0.20 / 0.10 by tenure), the market
re-reference `m(year)/mean(m(2019), m(2020))`, `svt_inertia_engagement_factor(archetype)` and
`engagement_multiplier_for_channel(channel)`, each averaged over exposure days of the actual default stock.

*Prediction 4a.* The market re-reference is BELOW 1 in 2017-18 (2019-20 was the switching peak): about 0.8-0.95.
*Prediction 4b.* So the lift comes from engagement x channel averaged over the stock, at about 1.15-1.4. Neither factor is
normalised over the default stock: the engagement factor is normalised over a measured SVT hazard share from one
capture, and the channel factor over the drawn population's channel mix. *Wrong if* the stock-weighted engagement x
channel product is within 1.00 +/- 0.05, in which case the lift is somewhere else (the market term, the realised
`svt_decisions` count including routes other than the drift, or the level anchor).
*Prediction 4c.* The product of the recovered factors reproduces the realised rate (leavers per default hh-yr) to within
10%. *Wrong if* it does not, in which case realised drift is not only this hazard.

**What "should average 1" will be judged against.** The published band (0.15-0.20 recent, M) is a market-wide rate for
recent default customers. A factor normalised over the whole population is mean-preserving there and not over a
sub-population that differs in mix. Whether that is a defect depends on whether the band describes the market mix or the
mix of a switcher-built book's default stock; that judgement is made after the read and said as such.

## Outcome (appended after the read, same day; the predictions above are unedited)

3 confirmed in direction (no double count) and refuted in mechanism: 12 of the 84 unmatched ends were never reached, 72 are
silent passive rolls to default, and the "80 events" included 34 SVT-side events. 4a confirmed (0.89-0.93). 4b refuted
(engagement x channel 1.02-1.04). 4c refuted as worded: the product reproduces the expected count exactly, and the realised
excess is an intensity-vs-probability factor (x1.11) plus noise (p = 0.26, 0.05). The full read is in
`docs/staging/SEAT_FINDING_THE_FIX_END_COUNT_AND_THE_RECENT_DRIFT_ABOVE_0_20_ARE_BOTH_MEASUREMENT_2026-12-12.md`.

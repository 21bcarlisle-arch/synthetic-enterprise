**Severity:** RECORDED · **Lane:** B_commercial · **Epoch:** 3 · **Atom:** `B8_discovered_price_sensitivity_holdout` · **Claim:** `b8-grade-p1-to-p5-on-the-first-book-carrying-the-holdout`

# B8's holdout on its first book: P1 and P2 hold, P3c is refuted, and the off-rule does not fire, but its floor leg cannot be read

*Delivery seat (executor worktree), 2026-11-30. This grades
`SEAT_PREREG_B8_THE_HOLDOUT_SWITCHED_ON_IN_THE_STANDING_POLICY_2026-11-23.md` (filed 23 Nov, not
amended). The book is `docs/reports/run_output_372beda92f_20261130T131841Z.json`. Its
`producing_commit` stamp is 372beda92f, which descends from the flip 61c00eeb50
(`merge-base --is-ancestor`). The window is 2016-01 to 2025-06-07, not truncated.
`retention_holdout_by_desk_year.blind_approach.assigned` is true. The script is reproduced at the end.*

**The decision.** The switch stays ON. None of P5's four off-conditions fires. One leg, the floor
(P5.2), cannot be read on this book, because the book carries no per-household comfort or health
floor record. That leg is not enforced until one exists. This is filed as the finding
`SEAT_FINDING_B8_THE_HOLDOUTS_WOULD_OFFER_IS_NOT_WOULD_APPROACH_AND_THE_FLOOR_OFF_RULE_HAS_NO_RECORD_2026-11-30.md`.

## P1. The holdout count, per year

| year | treated | held | stayed (treated / held) | verdict |
|---|---|---|---|---|
| 2016 | 1 | 0 | 1 / 0 | refused (empty holdout arm) |
| 2017 | 29 | 16 | 15 / 10 | undecided, −0.108 (−0.365, +0.185) |
| 2018 | 23 | 14 | 21 / 10 | undecided, +0.199 (−0.049, +0.467) |
| 2019 | 11 | 2 | 10 / 2 | undecided |
| 2020 | 1 | 2 | 1 / 2 | undecided |
| 2021 | 11 | 8 | 9 / 6 | undecided |
| 2022 | — | — | no renewal considered | not in `by_year` |
| 2023 | 3 | 5 | 3 / 5 | undecided |
| 2024 | 15 | 1 | 14 / 1 | undecided |
| 2025 (to 7 Jun) | 4 | 2 | 4 / 1 | undecided |
| **book** | **98** | **50** | **78 / 37** | |

There are 148 rows: 134 electricity and 14 gas. There are also 148 distinct (account, roll date) keys.
The coin is keyed on that pair, so no row shares a coin with another and the rows count as
independent draws.

- **P1a holds, at the edge.** 50 of 148 is 0.338. The exact binomial 95% interval for the held count at
  p = 0.2716 and n = 148 is 30 to 51. The two-sided p-value is 0.09. The coin is a SHA-256 of salt,
  account and date, so a non-blind coin is not a live explanation. Read it as chance near the upper
  tail, and watch it on the next book.
- **P1b holds on both ranges and misses the point.** Considered was 148, inside 80–250. Held was 50,
  inside 18–75. The point prediction was about 30. The 20 Nov floor of 103 under-read "considered":
  the floor counted only offers and uneconomical leavers.
- **P1c holds.** 2017 has the most held renewals, 16, inside 11–30. Six years hold fewer than 3:
  2016, 2019, 2020, 2022, 2024 and 2025.

## P2. The effect, and its width

Every figure here comes from `offer_effect_from_counts`.

| read | treated (stayed) | held (stayed) | effect | 95% | half-width |
|---|---|---|---|---|---|
| pooled | 98 (78) | 50 (37) | +0.056 | −0.080, +0.208 | 0.144 |
| `would_offer` | 35 (27) | 27 (17) | +0.142 | −0.082, +0.358 | 0.220 |
| not `would_offer` | 63 (51) | 23 (20) | −0.060 | −0.202, +0.146 | 0.174 |

- **P2a holds.** The pooled read is undecided. Its interval covers both 0 and +0.035, and the
  half-width of 0.144 is inside 0.12–0.30.
- **P2b holds.** Every year is undecided, except 2016, which is refused because its holdout arm is
  empty.
- **P2c holds.** The `would_offer` read is undecided, and its half-width of 0.220 is wider than
  P2a's. **There is a caveat (see the finding).** `would_offer` is the guard's value test, read before
  the gate that asks whether a discount can win the fix. Twelve of the 35 treated `would_offer` rows
  went to `the_discount_cannot_win_the_fix` and were never approached. The held rows do not log that
  gate. So this stratum is diluted, though still randomised: about a third of its treated arm got no
  approach. The arms also split unevenly across the label: held is 27 of 62 `would_offer` and 23 of
  86 not, Fisher p = 0.036. The label is computed before the coin on both arms (`run_phase2b.py`
  around L4848), so this reads as chance among the many cells graded here. It is not shown to be a
  defect.
- **P2d holds.** The mean cut over the 23 approached renewals is 0.0470. The implied slope's
  half-width is 0.144 / 0.047 = 3.06, which is above 2.5.

## P3. The two sides, published apart (M2)

The base is the 23 renewals the book actually approached (`retention_log`). Mean `retention_cost_gbp`
is £41.88. Mean `expected_term_margin_gbp` is £70.41 and the median is £7.49. Fifteen were retained
and eight churned despite the offer. The held renewals that would actually have been approached are
not logged (finding). The count is therefore bounded: at most the 27 held `would_offer` rows, and
about 27 × 23/35 ≈ 17.7 if the cannot-win share is the treated arm's.

| side | low (17.7 held approachable) | high (27) | prediction | grade |
|---|---|---|---|---|
| P3a held renewals the guard would have offered on | 17.7 | 27 | 10–60 | **holds** |
| P3b company: offer cost not spent | £742 | £1,131 | £400–£2,500 | **holds** |
| P3c company: margin lost to saves not made | £269 | £269 | −£100 to +£150 point; under £500 at P2c's top | **refuted** |
| P3d company: net (P3b − P3c) | +£473 | +£862 | positive | **holds at the point** |
| household: the cut the held households did not get | £742 | £1,131 | — | a transfer to the company, not value |

P3c is the same at both ends, because effect per approached renewal × approached count equals the
`would_offer` effect × 27. It is 27 × 0.142 × £70.41 = £269. At P2c's interval top (+0.358) it is
£680, which breaks the "under £500" clause. **Why the prediction missed.** The mean term margin is
£70, against £39 on the 20 Nov base, and the point effect is +0.14, against the prior's +0.035. Both
moved the same way, and one bad mean is enough: on the median margin, the margin lost is £29. The
effect is undecided, so the £269 is a point inside an interval that spans −£155 to +£680. It is not a
measured loss.

**P3d is not robust at the effect's interval top.** With the approachable count (17.7 × £41.88 =
£742), a margin lost of £680 leaves the net at about +£60. A larger true effect could make the
holdout cost the company money. That is P5.3's question, and it does not fire (below).

The household side is the cut the held households would have been given. It is about £42 each, and
£742–£1,131 in total. It is a transfer from them to the company, the price of the information, and it
is not netted into P3d.

## P4

P4 was graded before the flip (61c00eeb50's message: the five grades were read on f2c6979d01 with the
flag False). There is nothing to re-grade on this book. From this book on, any grade that reads renewal
outcomes reads them with the holdout in them.

## P5. The off-rule

1. **Regulation. Does not fire.** Paragraph 7 of the FRT Directions was read in full before the flip
   (61c00eeb50). It sets reporting duties only.
2. **The floor. Not readable, so not enforced.** The book has no per-household comfort, health,
   self-disconnection or PSR-breach record: no key in the book matches any of those. So "a held
   household appears in the floor records" cannot be true *or* false here. I am not turning the
   switch off for it. A leg that turns the instrument off whenever a record is missing would keep it
   off for good, and what a held household loses is a discount of about £42; its re-fix, notice and
   reactive save are unchanged. But the leg is a control that cannot fire, and it is filed as such
   (finding), not passed.
3. **The harm is learned. Does not fire.** Both the pooled and the `would_offer` reads are undecided,
   not `raises_staying`.
4. **The instrument is broken. Does not fire.** P1a holds. `blind_approach` is present and assigned.
   No held (account, date) is in `retention_log`. Four held accounts do appear in `retention_log`, on
   other dates where they were drawn treated: SYN-2016-332 on 2017-07-24, SYN-2016-461 on 2017-10-17,
   SYN-2016-085 on 2019-02-25 and SYN-2016-334 on 2021-07-24.

## The script

`PYTHONPATH=. python3 /tmp/b8_grade_372b.py`, from the repository root, reads the book above. It
groups `retention_blind_holdout_log` by arm, `would_offer` and year, and passes each cell through
`company.pricing.discovered_price_sensitivity.offer_effect_from_counts`. It takes the exact binomial
interval with `scipy.stats.binom.ppf` at `SAVE_HOLDOUT_SHARE`, and joins (customer_id, event_date)
against `retention_log` and `retention_gate_value_test_log`.

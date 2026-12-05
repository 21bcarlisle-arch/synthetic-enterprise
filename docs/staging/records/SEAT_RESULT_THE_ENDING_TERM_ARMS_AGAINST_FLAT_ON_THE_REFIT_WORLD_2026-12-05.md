**Severity:** RECORDED · **Lane:** A_strategy_governance · **Epoch:** unassigned · **Atom:** `unminted`

# Result: the ending-term arms against flat, seeds 2-7, on the refit world (5 Dec 2026)

*Delivery seat (executor), claim `grade-the-ending-term-arms-re-take-on-9f19fe5a88`. Grades §2, §3 and §6 of
`SEAT_PREREG_THE_ENDING_TERM_ARMS_AGAINST_FLAT_ON_A_POST_C09847B7C_BOOK_2026-11-25.md`, read through its §8 frame. §8 is
on origin as `79fe2f7ff1`, landed before `grade.rc` was written (16:30Z). Run `longjob-etarms2-driver`. Base
`9f19fe5a88`, world `3f5d1f61f355e9a3`. Outputs are in `/var/tmp/se-etarms2-out/s{2..7}/`, and the grader's text is in
`/var/tmp/se-etarms2-out/grade.txt`. The §8 readers and their outputs are in `/var/tmp/se-etarms2-grade/`
(`read.py`, `flips.py`, `uplift.py`, each with its `.out`). Those readers were written after `grade.txt` was read, and
they follow rules §8 fixed in advance.*

## For the director, in plain English

On the corrected world, **making retention offers lost money against making none, and saved no one.** Across six seeds,
the bundle made **about 17 offers per run** (5.5% of the renewals it was asked about). Flat made none. In every seed, the
set of households that left was **identical** in both arms. Not one departure moved. The offers cost the supplier
**£425 per run (±£172)**, which is **−£0.24 per household-year (±£0.09)**. Almost all of that is discount given to
households who would have stayed anyway. So the §3 rule is **not met**: no departure leg, and net below zero. The bundle
stays off, with this grade as the reason. I predicted "not met" at 65%. But I expected a small departure gain that
the interval could not separate from zero, and that did not happen. There was no gain at all.

Why this happened: in this world, an offer of 3-8% off raises a household's chance of staying by only **about 2.4
points on average** (about 0.5 points per point of discount). Over all 100 offers, that gives about **2.4 expected
saves in total**, and the run got 0. Under that rate, zero saves has a probability of about 1 in 10. That is unlucky,
but not evidence of a fault. Even if the 2.4 expected saves had all landed, each would have had to be worth about
**£2,100** to the supplier to pay for the £4,903 of offers across the six seeds. The value of one save is not
measured here. **The question this raises is about the world, not the company:** is half a point
of P(stay) per point of discount what GB households actually do when offered a save? No published figure behind it
was read here.

Under your 4 Dec steer, every pound figure here is a **split of company money**, not a verdict on value created. Offering
moved money from supplier to household. It created none that this run can see.

## 0. Validity (E0, E1, E2)

| | prediction | read | verdict |
|---|---|---|---|
| **E0 placebo** | save_odds − ending_term reads £0.00 and 0 households everywhere | £0.00 and 0 households in every channel, every seed | **held** |
| **E1 dice reach the world** | flat seeds pairwise ≥ 20 apart in departure set | 104-127 apart across all 15 pairs | **held** |
| **E2 code** | `producing_commit` = `9f19fe5a88`, `svt_departures` present | all 12 outputs; world digest `3f5d1f61f355e9a3` on all 12 | **held** |

The offered renewal used the same roll in both arms in **99 of 100** offers (`flips.out`). The exception is one
`declined_fix` event that carries no roll. So `a189c2824` is live in this run.

## 1. Volume (§8.1): offers against no offers

| seed | offers flat / arm | asked renewals | offer rate | retained / churned despite | offer cost £ | departures flat / arm | departure set Δ |
|---|---|---|---|---|---|---|---|
| 2 | 0 / 13 | 316 | 0.041 | 9 / 4 | 670 | 249 / 249 | 0 |
| 3 | 0 / 21 | 313 | 0.067 | 13 / 8 | 1,125 | 242 / 242 | 0 |
| 4 | 0 / 20 | 296 | 0.068 | 15 / 5 | 888 | 253 / 253 | 0 |
| 5 | 0 / 17 | 302 | 0.056 | 12 / 5 | 813 | 246 / 246 | 0 |
| 6 | 0 / 14 | 312 | 0.045 | 10 / 4 | 689 | 243 / 243 | 0 |
| 7 | 0 / 15 | 295 | 0.051 | 7 / 8 | 718 | 248 / 248 | 0 |

Flat's offer count is 0 on every seed, so the frame stands. The run's own `retention_offer_money_by_channel` agrees:
`changed_a_departure` is 0 offers on every seed. "Retained" means the household stayed after the offer. In every case
it also stayed in flat, where no offer was made.

**Aim, inside the arm only (context; there is no flat counterpart):** the offered households' mean percentile among the
arm's stayers' conditioned beliefs was **0.866** (seeds 0.84-0.90). rankq's was 0.77 and the twin's 0.31. The belief
picks households that look risky, but the offers it makes do not move them. Do not read this as "aims better than
flat". The only reading §8.1 permits is that **offering lost to not offering**.

## 2. §2 predictions

| | prediction | read | verdict |
|---|---|---|---|
| E3 drift exits reach the channel | `drift_departure` ≥ 1 household on ≥ 4 of 6 seeds | 0 on all 6 | **refuted** |
| E4 drift share | \|drift\| < 25% of \|departure\| | 0 of 0 | **not gradable**, because there is no departure money to share |
| E5 departure gross | positive on ≥ 4 of 6; interval above zero | £0.00 on all 6 | **refuted** |
| E5n departure household net | interval above zero | £0.00 | **refuted** |
| E6 money | mean net ≥ 0 | **−£424.82 ± £171.51** (interval wholly below zero) | **refuted** |
| Rule met | 35% | not met | the 65% branch |

## 3. §3 decision rule: NOT MET

All three legs fail. `renewal_belief_by_ending_term` and the three per-customer switches stay `False` in
`CURRENT_POLICY`, with this grade as the reason (ruling point 3). The owed one-variable follow-on (`all_on` against
`all_on_ending_term`) was owed only on a pass, so it is **not owed**. The net is carried entirely by `same_choice`
(−£358.86 ± 74.77 gross) and `parity` (−£76.96 ± 178.20). Those are transfers to households who made the same choice
or fixed either way (M2).

## 4. §6 predictions (filed 30 Nov, before launch)

| | prediction | read | verdict |
|---|---|---|---|
| **P6.1 mechanism** | no fix-ending offer at unconditioned ≤ 0.30; default-anniversary offers ≤ 2 per run | 0 fix-ending offers at conditioned ≤ 0.30 (so 0 at unconditioned; §7 reading); default offers 0,1,0,0,0,0 | **held** |
| **P6.2 departures paired** | arm − flat negative, −1 to −8 per seed, negative on ≥ 4 of 6 | 0 on all 6 | **refuted** (and the thesis-refutation clause, "positive on ≥ 4", is not met either: it is a tie) |
| **P6.3 departure gross per hy** | mean +£0.5 to +£4; interval spans zero | £0.00 exactly | **missed** (the range excluded zero) |
| **P6.4 net per hy** | mean −£1 to +£2 | **−£0.236 ± 0.092** (on the bill-day denominator below) | **held** |
| **P6.5 no default departure money** | none outside drift | no departure money at all | **held**, trivially |

**Correction to §6.2's frame, beside it.** §6.2 assumed offers would move departures and the belief would trim about
1 default offer. The belief half held. The bundle half did not: the bundle's offers move nothing. The error was in
the step from offer to departure, which §6 took from the 24 Oct arms without checking the world's offer response on
this base.

## 5. Regimes (§8.2, §8.3)

Each household-seed is dated by its **first** arm offer. Contribution is the sum of household-net differences divided by
flat household-years, as a per-seed mean ± a 6-seed t-interval. The rows sum to the whole.

| regime | offers (6 seeds) | units | £ per seed | per household-year | reading |
|---|---|---|---|---|---|
| 0 no offer | — | 3,492 | +30, −12, +7, −21, +10, −43 | −0.003 ± 0.015 | noise from dice-path divergence |
| **1 pre-cap 2016-18** | 87 | 83 | −289, −284, −352, −421, −458, −286 | **−0.190 ± 0.043** | **signed negative**: 6 of 6 seeds, interval below zero |
| **2 cap era 2019-H1 2021** | 9 | 6 | 0, −446, 0, 0, 0, 0 | −0.040 ± 0.103 | **we cannot tell**: one seed, interval through zero |
| 3 crisis H2 2021-23 | 0 | 0 | — | — | no offers (rankq prior: 0) |
| 4 after 2024 **[unrefit world]** | 4 | 4 | −18, 0, −18, 0, 0, +1 | −0.003 ± 0.006 | beside, not signed. Its share of departure gross is 0 of 0, so the one-third clause does not fire |

87 of the 100 offers fall before 2019. Regime 2's −£446 is all on seed 3. The grader's only seed-3 `parity`
household (−£423 net: a fix taken in one arm and declined in the other) accounts for most of it. I did not join that
household to its regime row by id. None of it is a departure.

## 6. Denominators (§8.5): flagged, not voided

Household-years, counted as distinct (household, bill period) days ÷ 365.25 over `bills` with fuels collapsed, came
out at **1,805-1,850 per seed**. That is outside §8.5's 3,000-5,500 on every seed, so every seed is **flagged**. It sits
inside §6.2's 2,000-2,600 frame only roughly (just below it). §8.5's ≈4,200 came from the rankq harness's own
`household_years_by_arm`, which these arm outputs do not carry, so the two are different counts and I cannot say which
one §8.5 should have used. Per household-year figures here use the bill-day count. On a 4,200 divisor, net would be
about −£0.10. The sign and the verdict do not depend on the divisor.

## 7. Why zero saves, measured (`uplift.out`)

On the arm's offered events, `effective_retention_probability − p_stay_without_offer`
(`simulation/retention_offer.answer_retention_offer`) has mean **0.0238**, median 0.0122, max 0.178 (n = 99). Mean
discount is 5.0%, so that is **0.0047 P(stay) per point of discount**. Summed, it gives **2.35 expected saves over 6
seeds**. Poisson P(0) ≈ 0.10. So the observed zero is consistent with the world's response, and the response is what
limits the result. The offer's power comes from the world's own price response at the offered rate, through
`ask_world_at_offer`. **I have not established** whether that size matches published save-offer evidence. The
knowledge page for the offer is `docs/market_research/a_save_offer_against_the_switching_rules_and_the_seam.md`, and
the size question is handed on (§8).

**End-to-end check, ranked by evidence.** (a) The world's save response is small, and the company correctly finds it
cannot buy departures with 3-8%. This fits every number above. (b) The response is too small for GB, and the world is
wrong. This is possible, and it is the handed-on question. (c) The grader misses saves. Ruled out: the departure sets
are compared directly (symmetric difference 0), apart from the grader. (d) The die was not shared. Ruled out: 99 of
100 offers had an identical roll.

## 8. What follows

- The bundle stays off (§3). Nothing is proposed for `CURRENT_POLICY`.
- Handed on: establish from published evidence what a 3-8% save offer does to GB domestic P(stay) at a fix ending, and
  set it against this world's 0.0047 per point. If the world is low, the retention thesis cannot be tested on it. That
  is a fidelity question, decided blind to this result (baseline/curriculum split), so the hand-off asks for evidence,
  not for a change.

**Reverse:** append-only record; delete this file.

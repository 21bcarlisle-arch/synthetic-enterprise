**Severity:** LATENT · **Lane:** B_commercial · **Epoch:** 3 · **Atom:** `B8_discovered_price_sensitivity_holdout`
**Knowledge:** none -- a blind review graded against the tree; no new domain claim

# B8's third Expert Hour: the offer holdout passes, and the renewal slope that shares its module does not. Held at L2 (2026-12-11)

*Worker tick, 2026-12-11, drawn as `b8-expert-hour-rewalk-against-its-stated-claim`. This re-runs the
2026-10-21 pass against the claim 6346a107a stated: price sensitivity is discovered from a coin-drawn
renewal holdout scored at 35 days (SLC 14A). It is never read from a tag, and "underpowered" is a
first-class verdict.*

## How it was run

- **The reviewer.** A fresh instance with no tools, shown only the `tools/blind_review.py` packet. The
  persona was the same as before: a retention-holdout veteran.
- **The description.** It was restated to cover both things the module does:
  - (1) the learned correction to the renewal belief, keyed in pounds since 32fe27a82f, with the pounds
    pair graded at 3e6b1e414e, including the margin fall on all four seeds;
  - (2) the offer holdout: coin after eligibility, the 35-day window, the decision on expected value
    under the published prior, the value-of-information figures, and "no measured uplift claimed".
  - The household's hidden weights were named as not learned.
- **The record.** The battery was written to `docs/observability/blind_review_ledger.jsonl` at
  2026-12-11T10:00:00Z before any answer was graded: 15 questions, 7 of them disqualifying.
- **Its limit.** Blindness, not independence: the reviewer is the same model family as the builder.

**First doubt, in substance.** Does the 35-day window miss a departure agreed late in the 42–49 day
notice period with a switch date at term end? Is the 0.1–0.4 under-belief absolute? A slope against
the cap carries 2019 behaviour into 2022. With the holdout off, does confounded offered-only data
update the belief?

## Adjudication against the code

| # | Disqualifier | Half | Verdict | Evidence |
|---|---|---|---|---|
| 1 | When the decision is timestamped, and whether a late-agreed, future-dated switch falls outside 35 days | offer | **CLOSED** | `run_phase2b` calls `_retention_holdout.decide(event_date=term_start_str)`, so the window runs from the new term's start, which is the old term's end. That is the reviewer's own acceptable answer. In this world a departure agreed in the notice period takes effect at term end. 10-11's timing table puts 9 of 10 later losses at 365 days, so no mass sits just past day 35. **World simplification (named, not filed):** the world has no notice-period timing at all. |
| 2 | Is the 0.1–0.4 under-belief absolute, and if so, is its cause named and tested? | slope | **FAIL (live)** | It is absolute: the world's P(leave) minus the belief, per band. 50906744c7 names and tests the cause. From 2019 the rate term is measured against the cap and the base belief collapses: at base+5 the truth is 0.44–0.67 against a belief of 0.03–0.13. The slope is learned from 2017's over-belief and applied through zero. The remedy is on the K8 page (`what_a_household_compares_a_fix_renewal_against_and_where_the_renewal_belief_learns_its_level_2026-12-06.md`). Only P2 is built, and it is off by default: centring removed about 0.05 per band and left every band outside ±0.05 (8e0ec65f30). The reviewer's line holds: "wrong by 40 points is not a pricing input". |
| 3 | Does the slope know about 2021–23, when the cap was the cheapest tariff? | slope / offer | **FAIL on the slope, CLOSED on the offer** | `competitive_pressure.closed_slope_sums` sums every year before the one being priced. It has no window, no recency weight and no regime term. The offer side is gated by `_market_beats_the_fix` and `retention_offer_can_buy_anything`, so in a 2022 with nothing to switch to, no offer is made. |
| 4 | Is the gap measured against the customer's own payment-method cap and region? | slope | **PARTLY** | `own_move_against_default` calls `cap_ceiling_ex_vat(fuel, day, multi_register=False)` with no `payment_method`. That returns the published (direct debit) level for every channel, nationally. Prepayment and standard-credit gaps are therefore measured against the wrong column, although pricing pools the slope over channels (`EVERY_CHANNEL`). The open item `seat-note-...-per-method-slopes-must-be-re-read-on-the-unified-payment-method` covers the channel side, but not the reference. |
| 5 | With the holdout off, which rows update the stay-per-pound belief? | offer | **CLOSED** | `stay_per_pound` reads only closed holdout rows. `estimate_offer_effect` refuses an empty arm, so offered-only rows never update it. With the holdout off, the published prior decides alone, and the reason string says so. |
| 6 | The randomisation unit, dual fuel in one arm, a balance check | offer | **PARTLY** | The coin is `sha256(B8_run_holdout::account::day)` on the billing account. The account's supply points ride on the row, so a dual-fuel household on one account and one renewal day sits in one arm. Two fuels renewing on different days flip two coins. No balance check on pre-treatment covariates is computed. With the holdout off on every standing policy, none can be printed. |
| 7 | Telling a home move from a competitive loss | offer | **CLOSED on exclusion** | The outcome reads `CoSRegister.losses_notified()` only, and a move-out is not a loss notice. The share of losses that are moves is not printed here. |

| Supporting | Verdict | Note |
|---|---|---|
| 8: the save desk on both arms | **CLOSED** | `saved_on_loss_notice` is carried on both arms. The estimand is stated in `record`'s docstring: the offer's effect with the save running. |
| 9: transferring default-stock gradients to fix-enders | **OPEN** | Unchanged since 10-21 #9. The two directions of bias are not reconciled. |
| 10: EVPI over a horizon, with growth | **PARTLY** | EVPI is per year at today's book. It has no horizon or growth term, and holdout rows do not feed the slope in (1). |
| 11: anchoring into the next renewal | **GAP** | `cut_gbp` is one term's cut on the term's estimated annual consumption (EAC). Whether a cut lowers the next renewal's reference is not modelled. |
| 12: the margin fall under pounds keying | **OPEN** | 3e6b1e414e ranks (a), the level offset, first. It needs the Q2 remedy before it can be attributed. |
| 13: cap-only reference | **declared** | The K8 page of 12-06 names "reconsider the cap as the reference". |
| 14: 3–4 of 92 is ex ante only | **OPEN, cheap** | No ex-post count has been printed. |
| 15: cooling-off and objection withdrawals | **world GAP** | The world has no mid-term exit or withdrawn switch. |

## Verdict: FAIL, held at L2. It fails on the slope, not on the holdout

**The offer half passes against its stated claim.** Every disqualifier aimed at it (1, 3-offer, 5,
7) is closed in code. Q6's balance check is the one partial, and it cannot be printed while the holdout
is off.

**The module's other half does not pass.** That half is the learned correction to the renewal belief:
"B8 step 2", which the row's name still covers ("discovered from observed responses"). It is off by
0.1–0.4 absolute, for a named and tested cause with no built remedy (Q2). It pools across the 2019 and
2022 regime breaks (Q3), and it measures every channel against the direct-debit cap (Q4). It is off on
`CURRENT_POLICY` (`learn_price_response=False`), so no standing price rests on it. But the learned value
arms price on it, and the EP5 step-3 grade (9a30ae0f0a) reads those arms.

**I do not promote on the half that passes.** That would key the level to today's answer, not the
property. The row covers both halves.

**What would move it to L3, in order:**
1. **Build the level remedy from the 12-06 K8 page.** This means an intercept learned over a
   recency-weighted window, and a decision on whether the cap stays the reference. Then re-grade the
   band residual against ±0.05 on the pounds pair's four seeds. That closes Q2, Q3 and Q12, and
   possibly the margin fall.
2. **Q4.** Pass the household's own payment method to `own_move_against_default`. This is one
   argument, but it moves the learned slope's inputs, so it needs its own paired run.
3. **Alternatively, split the row.** The holdout keeps B8 and records L3 on this pass's evidence. The
   renewal-slope correction moves to its own atom, coupled to the churn belief it corrects. This is a
   reversible scope call, not the director's. I recommend it if (1) is more than one week out, because
   the holdout's L3 is earned today and is being held by a sibling. I did not do it this turn: the
   map is dirty with another lane's work, and a split costs about 1–2 KB of the 8 KB headroom.

## What B8 would need to read household-utility weights, not price alone (the 10 Dec ruling)

The ruling (`DIRECTOR_RULING_UTILITY_NOT_MONEY_..._2026-12-10.md` §5) says the supplier discovers the
weights "from observed behaviour, from A/B tests, and from asking", with a say–do gap in the world.
B8's holdout is the A/B half. Today it has one arm-pair, and its lever is price in pounds.

- **Arms that move one need each.** Price alone identifies one ratio: stay per pound. A weight is a
  trade-off, so each test must offer two things that cost the same in money but differ in one other
  need. Examples:
  - certainty: a fix against a tracker at equal expected cost;
  - cash flow: the same annual cost with a flat DD against a seasonal one;
  - control: a choice of payment date;
  - effort: an auto-renewal against a call;
  - carbon: a green tariff at a stated premium.
  The household's choice between the two arms reveals the ratio of its weights to money. That is
  conjoint analysis done by experiment.
- **An outcome per need, not only stayed-or-left.** Which arm the household took, observed by what
  the supplier can see: the tariff chosen, a payment-date change, a contact. Stayed-or-left cannot
  separate weights, because every need loads on it.
- **A household-level posterior, not a pooled effect.** The weights are each household's own. This
  is the `stay_per_pound` precision update made multivariate, shrunk towards a book-level prior. Per
  household that means one observation per renewal, so it is slower still than the price effect,
  which already needs about 83,000 decisions per arm.
- **The say–do gap as a second channel.** The world must answer a survey with a biased weight. The
  company must learn that the survey and its own A/B rows disagree, and weight them by precision.
- **The world first (W7).** The world must carry the hidden weights and let them drive the choice
  between arms. Until a world arm exists whose choice turns on a non-price weight, B8 has nothing to
  discover beyond price.
- **Power.** At 9 offers a year, B8 cannot learn a household weight from its own book. As with price,
  the honest L3 claim would be a prior from published GB A/B results (the ruling's GAP-T1),
  updated thinly, with "underpowered" printed.

## Reverse

This commit adds this finding, one ledger row, one simplification entry and the row's
`expert_hour.last`. Revert it to undo. No code or policy moves.

Separately, the 10-21 item `worker-finding-b8-second-expert-hour-...` is closed done at 6346a107a. Its
three asks are on origin: the claim stated, Q6 printed, and the window set.

## Addendum, 12 Dec: remedy 1 graded, and the next remedy named

The regime-window pair (`SEAT_RESULT_B8_THE_REGIME_WINDOW_PAIR_GRADED_2026-12-12.md`) narrows the
band residual by 0.025–0.045 and leaves it at 0.12–0.27, outside ±0.05 on all 12 band-seeds.
**Remedy 1 does not close Q2.** The switch stays off. **The next move is option 3, the split**, which
is handed on as its own continuation. The next remedy for the level is §4b's year prior plus §2's
saturated cap term, built in a new atom once the split exists. The backwards-ranking row's route is
the conditioned ending-term belief, not this module.

**12 Dec, the split is done.** B8 records L3 on this pass's evidence (ledger row in
`gate_authorizations.jsonl`, with its End-to-end clause). The renewal-slope correction is now
`B14_the_renewal_belief_learns_its_price_slope_and_level` at L2, coupled to B8 and PB7, carrying Q2,
Q3, Q4, Q12 and the 0.12–0.27 band residual. Why split rather than hold: B8 store record 14.

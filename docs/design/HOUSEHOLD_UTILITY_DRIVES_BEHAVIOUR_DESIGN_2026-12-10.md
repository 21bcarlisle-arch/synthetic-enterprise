# Household utility drives behaviour: a design for the director before any build (2026-12-10)

**Status: PROPOSAL, waiting for the director (G9).** It changes the 14 Nov reading of M3 that he answered on 10 Dec.
Nothing below is built. `simulation/household_need_weights.py` stays default off: nothing in the value run or on the
site reads it.

**Corrected beside the claim (10 Dec, evening):** he approved it at 17:45 on 10 Dec, with the §9 rows. **Step 1 of §8 is
built:** the scorer reports per household in utils pinned per household (sign, shares by segment, and the money-metric
view as a median and quartiles, never summed). The §1.1 attenuation is swept {1, 0.5, 0}, time has no £ rate, and the
three-part split is drawn with noise at {0.5, 0.7} of the total. It is still default off. Pre-registration and results:
`docs/staging/records/SEAT_PREREG_HOUSEHOLD_UTILITY_STEP_1_WHAT_THE_REWORKED_SCORER_READS_2026-12-10.md`. Step 1b (the
engagement fidelity fix and the type mixture) and steps 2-5 are not built.

**Knowledge first (K8):**
- `docs/market_research/how_gb_households_weigh_price_against_hassle_certainty_control_and_carbon_2026-12-09.md`,
  §§0-8 for the needs, units and distributions, and §9 for the ruling's four evidence strands;
- the ruling: `docs/staging/advisor/done/DIRECTOR_RULING_UTILITY_NOT_MONEY_IS_THE_COMMON_CURRENCY_AND_THE_HIDDEN_WEIGHTS_MUST_DRIVE_BEHAVIOUR_2026-12-10.md`.

## 0. What he ruled, in one paragraph

Utility, not money, is the common currency, and it matters differently to different people. The weights are hidden,
so they must change what households *do*. Part of them follows from who the household is. Part is attitude,
correlated with age or education but not fixed by them: haggling, detail, green views, politics. Part is noise. There
are fundamentals, as in Maslow. The supplier can discover the weights from behaviour, from A/B tests and from asking,
but asking is biased: people say price whatever they do.

## 1. The utility function

For household h and any option o it faces (a tariff, a payment method, an offer, staying put):

    U_h(o) = Σ_k  β_hk · x_k(o)              k ∈ {cost, cash flow, certainty, control, time, carbon}

- **x_k** is the need in its own unit, as defined in K8 §0.1: £ paid, £-months of liquidity drawn, £ of expected
  downside surprise, control-years, household minutes by class, kg CO2. It is signed so that more is better.
- **β_hk** is h's marginal utility of one unit of need k, in **utils**. There is no £ rate. Money is one input among
  six (his words: "money is utility and time is utility"). β_h,cost is itself a drawn weight, not 1.
- **The scale is pinned per household, not across households.** In choice models the util has no unit until the
  noise scale is fixed. Each household's choices are logit with its own error scale set to 1. A util is therefore
  "one unit of h's own choice noise", and the same number means nothing between two households. §6 follows from this.
- **The barrier stays outside U.** Inertia and activation energy (`simulation/activation_energy.py`) are not
  preferences. K8 §1.5 shows the switching barrier is about fifty times the minutes it costs. A household acts on an
  option when U_h(o) − U_h(stay) exceeds its barrier, and the barrier is drawn separately. This keeps the error K8
  warns against out of the design: calibrating time's weight from inertia, or inertia from time's weight.

### 1.1 The hierarchy: the floor, then affordability, then preference

1. **The floor is lexicographic (M3).** An option that would breach comfort or health (under-heating below the
   floor, self-disconnection, supply cut) is never preferred on utility. It is taken only when nothing else is
   affordable, and it is counted as a breach.
2. **Affordability binds before attitude.** When h is under money pressure (`HouseholdBudget.is_structurally_negative`,
   a negative discretionary margin, or a thin buffer under £1,000 per WAS), its cost weight rises and its attitudinal
   weights are attenuated:

       β_hk(effective) = β_hk × a_h    for k ∈ {certainty, control, carbon}, and the attitudinal part of time
       β_h,cost(effective) = β_h,cost × m_h

   Here a_h ∈ [0, 1] falls and m_h ≥ 1 rises with pressure. Cash flow is not attenuated, because for a household
   under pressure it is the structural need (K8 §1.2).
3. **Size of a and m: GAP.** The evidence is mixed. CIM's stated green willingness shows no arrears contrast
   (−1.7 ± 6), which argues against attenuation. Worry rises +0.50 with bill difficulty, which argues for a stronger
   certainty weight under pressure, not a weaker one. **Proposal:** attenuate only carbon and the taste part of
   control, sweep a ∈ {1, 0.5, 0} at the pressured end, leave certainty unattenuated, and publish whether any
   verdict depends on the sweep.

## 2. The three-part draw

Each weight's log-scale latent is the sum of three parts:

    log β_hk = μ_k + S_k(structural attributes of h) + A_hk(attitudinal) + ε_hk(noise)

| Part | What it is | What sets it | Visible to the supplier? |
|---|---|---|---|
| **Structural** S | follows logically from who h is: income decile, buffer, precarity band, household size, tenure, pensioner present | strong logic or published gradients (K8 §1.2 liquidity source; §1.5 income gradient of time's value, direction only) | partly. It sees payment method, arrears and contact, but not income or age unless told (K8 §6) |
| **Attitudinal** A | a disposition correlated with demographics but not fixed by them | Gaussian copula on world fields with the K8 §4.3 and §9.2 correlations (shrunk ×0.5); 0 where no direction is published | no. Only through behaviour or asking |
| **Noise** ε | idiosyncratic, explained by nothing | independent normal | never |

- **The variance shares are a GAP (K8 GAP 15).** Proposal: noise takes 50% of the non-structural variance, swept
  {30%, 70%}. The supplier's best possible discovery is bounded by how much is noise, so this sweep is also a sweep of
  how discoverable the world is.
- **A mixture on top, from the tiers that recur (K8 §9.1).** Before the continuous draw, each household is drawn
  into one of three engagement types:
  - *bill-driven but inert*, about 40%: high β_cost, high barrier;
    *(corrected 11 Dec, K8 second pass §9.11: on the default-tariff stock a pound moves the logit about a quarter as
    far as among the opted-in. "High β_cost" means the type that names cost, not the type that acts on it.)*
  - *multi-attribute*, about 40-46%: every β present, low barrier;
  - *captive*, about 14-20%: barrier above any realistic saving.

  Shares are A from NZ and Ofgem 2021 (GAP-C1). They are keyed on the existing `engagement_propensity_for_customer`,
  so the world keeps one engagement truth, not two.
- **Two dispositions that are not need weights.** Haggling and attention to detail are *how* a household acts, not
  what it values, so they are drawn as separate traits:
  - haggle propensity: about 58% haggle with some provider (Which? 2017, S); the energy rate is GAP-A2; no
    demographic correlation (GAP-A3);
  - attention to detail: GAP-A4, carried through the engagement type.

  Neither enters U. They gate whether a household asks for or reads an offer.
- **Green and politics.** The attitudinal green term correlates with education (`Cohort.nssec` as proxy) and sex, and
  is anchored to the existing `Cohort.green_stance`. Politics has no field in the world (GAP-A1). It is not invented:
  it lives in the noise.

All draws are world truth, on substreams keyed by `customer_id`, and never cross `company/interfaces/sim_interface.py`.

## 3. The world behaviours that read the weights

**The rule for every coupling: the weights redistribute WHO acts, not HOW MANY.** Each behaviour keeps its published
marginal rate (switching rates, fix share, payment-method migration). The weights decide which households make up
that rate. This keeps fidelity intact while giving the supplier something real to discover.

| Behaviour | World module today | Reads | Order |
|---|---|---|---|
| Shopping and switching at renewal | `renewal_engagement.py`, `switching_propensity.py`, `market_switching_propensity.py`, `activation_energy.py` | engagement type; ΔU of the best alternative over its barrier; β_cost, β_certainty (fix against variable) | **1st**: the largest flow, and the plainest test of "drives behaviour" |
| Haggling with a retention or save offer | `retention_offer.py`, `save_on_loss_notice.py` | haggle disposition (asks at all); β_cost (accepts at what rate) | 2nd |
| Response to a price rise or DD change | `dd_shock_response.py` (consumption stays on `price_response.py`'s SERL elasticity, which is physics, not preference) | β_certainty, β_control, β_cashflow | 3rd |
| Payment-method choice | `payment_method_dynamics.py` | β_control, β_cashflow; corrects K8 §4.3's deliberate backwards draw, in which method is drawn before the weight | 4th |
| Engagement with detail and advice | `conversation_response.py`, `contact_propensity.py` | detail disposition, β_time | 5th |
| Payment-plan acceptance | `plan_offer_response.py` | **structural only** (affordability); preference does not override what h can pay | unchanged |
| Green product uptake | none in the world | β_carbon | waits until a green product exists, then reads it on day one |

Each coupling is one variable. Each run is preregistered with its prediction before it runs, and compared with the
uncoupled twin (R5).

## 4. What the supplier may observe and test

What a real supplier could know (K8 §6), and nothing else:
- **Observe:** its own records. Payment method and changes, failed and retried DDs, DD-date requests, fix uptake and
  term, retention calls, contact channel and abandonment, complaints, product uptake.
- **Test:** randomise its own offers among its own customers. This is what real suppliers do, and it costs real
  margin, which the books carry. Examples: the fix-price spread at renewal, a green premium, a self-set DD option, the
  size of a retention discount.
- **Ask:** a survey to its customers, answered by the world through the say-do function in §5. Answering costs the
  household time, so response is partial and is not random (GAP: the response rate and who responds).

The supplier's estimates of the weights are company beliefs, held in `company/`, built only from the above. Scoring
how well it discovered them is a truth-side instrument (W7), never an input to the company.

## 5. The say-do gap, as the world answers a question

When asked "what matters most to you?" or "would you pay £X for Y?", h answers from its stated preference, not its
true β:

    stated_hk = ρ_say · z(true β_hk) + √(1−ρ_say²) · ν_hk + bias_k

- **ρ_say** is the rank correlation between what h says and what it values. It is A, between the contrast survival
  of 0.2-0.5 (K8 §1.7, §9.3) and the cross-study ceiling of 0.89. Proposal: 0.4, swept {0.2, 0.6}.
- **bias_cost is large and has no correlation with β_cost.** Everyone says price (Ofgem/BMG: 41% importance, flat
  across groups). Asking about price is therefore nearly worthless, which is his point.
- **Stated uptake** of an offered product overstates actual uptake by an offset of 28-36 points (Nicolson et al.).
- **The consequence the design is built to produce:** asking is cheap and biased, testing is costly and true, and a
  supplier that trusts its surveys targets the wrong households. That should be measurable.

## 6. Reporting: no summed utils

Because a util is pinned per household (§1), the published result for an arm against its baseline is:

1. **The floor first:** new breaches, counted. An arm with any new breach is not "better".
2. **The vector:** each need in its own unit, as now.
3. **Per household, the sign of ΔU_h**, and the **share better off, unchanged and worse off**, overall and by
   segment (precarity band, payment method, engagement type).
4. **Per household, the size, in that household's own terms:** ΔU_h divided by h's utility of its own £10. That is
   the change in pounds *as h values pounds*. It is shown as a distribution (median, quartiles), labelled "money-metric
   view, derived", and **never summed** across households.
5. **The transfer component (M2):** the part that is only the bill moving against the supplier's margin.
6. **Every one of these under each sweep world.** The verdict is "better" only if the majority share and the sign of
   the median keep their sign in all of them. Otherwise it is "we cannot tell", naming the sweep that flipped it.

This keeps the advisor's flag: no total in utils, a £ figure only as a labelled derived view, and the share better
off as the headline.

## 7. What this keeps and what it changes

| Kept from the 9 Dec K8 page and build | Changed by the ruling |
|---|---|
| Six needs, each in its own unit; the floor first; the vector beside the utility | the currency: utils pinned per household, not hv£ |
| Sweeps over every GAP scale; fail closed | β_cost is drawn, not 1 |
| Weights are world truth and never cross the seam | the weights drive behaviour (§3), not only scoring |
| Correlations shrunk ×0.5 from stated evidence | three-part draw with a mixture of types and two dispositions |
| | no DfT £ rate for time; the income gradient is kept as direction only |
| | asking is a modelled, biased channel (§5) |

## 8. What I am asking him

**Recommendation: say yes to the design as written.** Building then runs in this order, each step a separate landed,
graded change:
1. rework the draw and the scorer to utils, with per-household reporting, still default off;
2. couple renewal shopping (§3 row 1), preregistered against its uncoupled twin;
3. couple the remaining behaviours one at a time;
4. add the asking channel;
5. only then, the company-side discovery of the weights.

If he changes any of the three proposals marked GAP in §1.1, §2 and §5 (the attenuation, the noise share, the say-do
correlation), the sweep ranges move and nothing else does.

## 9. A second, blind design for the same ruling, and where it agrees with this one

*Added 10 Dec, the evening of the ruling.* A second session designed for the same ruling the same afternoon, without
sight of this page or the landed K8 §9. Its work was never landed and survived only as salvage `07b5d4a7bb`. It is
kept whole as `HOUSEHOLD_UTILITY_AS_THE_COMMON_CURRENCY_DESIGN_PROPOSAL_2026-12-10.md`, with its evidence in
`docs/market_research/how_gb_households_weigh_their_needs_second_pass_2026-12-10.md` (cited [2:9.x] below). Two
designs reached blind are the best evidence this page has of which choices are forced by the ruling and the record,
and which are one author's taste.

**Agreed independently, so the ruling and the record force them:** utils rather than a £ rate, with β_cost drawn as
one weight among six; the DfT time rate dropped; the floor lexicographic, before any utility; money pressure raises
the cost weight; log β = structural + attitudinal + noise, with noise the largest part; switching coupled first,
then one behaviour at a time, each graded before the next; green uptake waits for a product; the supplier observes,
tests and asks, and asking is biased and only weakly tied to the true weight; and reporting in the order floor,
vector, share better off by segment, then a per-household money-metric view (ΔU over the household's own utility of
a pound, shown as a distribution) that is **never summed**, with the transfer part shown apart.

**Where they differ, and what I recommend.** Each row is a change to this design only if he says yes.

| # | This design | The second design | Reading and recommendation |
|---|---|---|---|
| 1 | The weights change **who** acts, never **how many**: each behaviour keeps its published marginal rate (§3) | Fit each part-worth's scale so that switching **reproduces the GB trial contrasts**: CMOL 1.0% → 3.4%; Collective Switch 3% → 27%; the Big Switch at 27.1%, +1.4 points per £10 of saving [2:9.3, 9.4] | **Both, at different levels. This is the most important difference.** Taken literally for a supplier's offers, the §3 rule fixes the switching rate whatever the offer. A better offer could then never win more households, the world could not press back, and value created could not be told from value transferred. Recommend: hold the published marginal rate for the **untreated baseline** only, and grade the **response to an offer** against the second pass's randomised contrasts and the Big Switch saving gradient. Step 2 of §8 is preregistered against both. |
| 2 | Mixture types keyed on the existing `engagement_propensity_for_customer` | That field is uniform and uncorrelated with anything, and the record contradicts it: Ofgem's 2019 Consumer Engagement Survey (n = 4,001) finds the unengaged older (34% aged 65+ against 24%) and more C2DE (52% against 36%) [2:9.5]. Fix it first, as a world fidelity change. | **Adopt the second.** The landed K8 page said the age and grade gradient was "not yet evidenced". The second pass had read the evidence (corrected beside that note). Keying the mixture on an uncorrelated field would build the defect into every engagement type. The world holds social grade (`nssec`) and pensioner-present, and no age band (GAP 8), so the fix correlates with those. It is decided blind to company results. |
| 3 | The barrier (inertia, activation energy) sits **outside** U, drawn apart (§1) | No separate barrier: time and hassle part-worths carry it | **Keep this design's.** K8 §1.5: the barrier is about fifty times the minutes it costs. Calibrating β_time from switching would commit the error K8 warns against. |
| 4 | Each weight is fixed for the household's life; only money pressure moves it | A **state** sits on top of the fixed taste. Big Switch: "a very busy period" −25.1 points; Ofgem Reengagement: non-switchers switched at 14% six months later [2:9.3, 9.4, 9.7(4)] | **Adopt the second, placed in the barrier**, not in β. A monthly time-pressure state lowers the chance of acting this month. The evidence is a timing effect on acting, which is what §1's barrier governs. This is what lets a well-timed offer find a household that an earlier one missed. |
| 5 | No trust term | Trust in the seller is attitudinal: the incumbent's brand beat Ofgem's by 9-12 points on the same letter; small-supplier tariffs drew 26% of switchers against 68-70% for a known brand [2:9.4] | **Adopt, as a third disposition beside haggling and detail**: it gates how far h credits an offer from a given seller, and it does not enter U as a need. Its spread is a GAP; the 9-12 point messenger contrast is its grading target. |
| 6 | Haggling and detail are dispositions outside U | Haggling is an attitudinal part of the weights | **Keep this design's.** Haggling is how h acts, not what h values. Both pages agree that no GB energy haggling rate is published (GAP-A2 = U2). |
| 7 | Consumption response stays on SERL's elasticity (physics) | `price_response` reads β_cost, β_cert, β_ctrl | **Keep this design's.** The elasticity is graded against the record and is not a preference. The second design's DD-change row agrees with this design's `dd_shock_response` coupling. |
| 8 | Noise is 50% of the **non-structural** variance, swept {30%, 70%} | Noise is **at least half of the total** variance of each log weight, swept {0.5, 0.7}: weak published correlates, a German random-parameter SD 2.5× its mean, and BSA's regression placing willingness on attitude, not demography [2:9.2, 9.5, 9.7(1)] | **Adopt the second's floor.** Neither split is published (GAP 15 = U4). More noise makes the weights harder to discover, so it errs against our own thesis (F11). The 30% end of this design's sweep lets observables explain most of a weight, which the record contradicts. |
| 9 | Green correlates with education and sex; pensioner-present on carbon **−0.10** (0 to −0.20), K8 §4.3 | The sign of the age correlation is **uncertain**: BSA 39 has concern higher with age (45% against 35%), DESNZ PAT finds no clear difference, and CIM has stated green WTP higher among the young by 21 points. Carry 0, swept ±0.10 [2:9.5] | **Adopt the second.** Three sources disagree on the sign, so the sign is swept. |
| 10 | Say-do: ρ_say 0.4; bias_cost large and **uncorrelated** with β_cost | A GB measurement on the same people: naming "a large enough saving" as a top persuader predicted **4.9 points less** switching [2:9.3] | **Grade this design's §5 against the second's measurement.** It is the only same-household stated-against-revealed reading in GB energy and narrows GAP-S1. Its sign says the stated cost priority runs slightly *against* behaviour, not merely beside it. |
| 11 | A three-type mixture (bill-driven inert, multi-attribute, captive) from NZ and Ofgem 2021 | No mixture | **Keep this design's**, keyed on the corrected propensity (row 2). |

**What the replication changes in §8's build order:** step 1 adds the `engagement_propensity` fidelity fix (row 2)
and the time-pressure state (row 4). Step 2 is graded against the trial contrasts as well as the uncoupled twin
(row 1). The noise sweep becomes {50%, 70%} of the total (row 8). Nothing else in §8 moves. The second design's own
asks (its §7) are covered by his yes to this page with these rows. It is not a second request.

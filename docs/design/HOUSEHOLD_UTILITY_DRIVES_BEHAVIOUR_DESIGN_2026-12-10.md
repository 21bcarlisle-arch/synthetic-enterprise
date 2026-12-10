# Household utility drives behaviour: a design for the director before any build (2026-12-10)

**Status: PROPOSAL, waiting for the director (G9).** It changes the 14 Nov reading of M3 that he answered on 10 Dec.
Nothing below is built. `simulation/household_need_weights.py` stays default off: nothing in the value run or on the
site reads it.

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

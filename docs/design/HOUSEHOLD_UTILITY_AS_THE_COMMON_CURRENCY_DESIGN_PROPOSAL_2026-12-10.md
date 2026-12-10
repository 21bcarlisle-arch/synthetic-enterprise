# Design proposal: each household's own utility as the common currency, and hidden weights that drive what it does

> **Kept as evidence, not as the live proposal (landed 10 Dec from salvage `07b5d4a7bb`).** This is the SECOND of two
> designs written blind to each other for the director's 10 Dec ruling. The proposal raised to him is
> `HOUSEHOLD_UTILITY_DRIVES_BEHAVIOUR_DESIGN_2026-12-10.md`. Its §9 compares the two, row by row, and carries what
> this one adds. Nothing below is built, and nothing here is a second request for his go.

*Delivery seat, 10 Dec 2026, for the director's ruling of 10 Dec 15:23
(`docs/staging/advisor/done/DIRECTOR_RULING_UTILITY_NOT_MONEY_IS_THE_COMMON_CURRENCY_AND_THE_HIDDEN_WEIGHTS_MUST_DRIVE_BEHAVIOUR_2026-12-10.md`).
A PROPOSAL: it changes the 14 Nov reading of M3 that `simulation/household_need_weights.py` was built on, so nothing
is built until he says yes (G9). Evidence: §9 of
`docs/market_research/how_gb_households_weigh_their_needs_second_pass_2026-12-10.md`
(cited as [9.x]; the salvage cited the first page, whose §9 was written separately and numbers differently). `NEED_WEIGHTS_SCORED_IN_RUNS` stays False until then: no run reads the weights.*

## 1. The utility

For household h in month t, over the six needs in their own units (vector unchanged, M3):

U_ht = − β_h,cost(t) · cost − β_h,cash · cash-flow strain − β_h,cert · downside surprise + β_h,ctrl · control
       − Σ_c β_h,time,c · minutes_c − β_h,carbon · kg CO2

- **Every β is a part-worth in the household's own utils** [9.1]. None is a pound rate. Money is one input among six.
- **Affordability binds first (the Maslow point).** β_h,cost(t) rises with the household's money pressure that month
  (its discretionary margin, arrears, buffer: fields the world already holds). A household under pressure weighs
  cost above its attitudes, whatever they are. The comfort-and-health floor stays lexicographic, before any utility:
  a new breach is never offset (M3, unchanged).
- **A part of each weight moves with the household's state** [9.3 "very busy" −25 points; 9.4 Reengagement]. The
  time part-worth carries a monthly time-pressure state on top of the fixed taste.
- **The DfT value of time is dropped as an anchor**, as he said. The scale of each part-worth is fitted so that the
  behaviours in §3 reproduce the record (§5), not read from a government rate.

## 2. Where a household's weights come from: three parts

log β_h,k = structural_k(who h is) + attitudinal_k(h's latent traits) + noise_h,k

| Part | What it is | Fields (world truth, never crosses the seam) | Evidence |
|---|---|---|---|
| Structural | logically linked to the household | income decile, discretionary margin, savings buffer, arrears, household size, tenure, pensioner present | money pressure on β_cost; buffer on β_cash [§1.2, 9.7] |
| Attitudinal | latent traits, correlated with observables but not set by them | green/political stance (extends `green_stance`); engagement and attention to detail; trust in brands; haggling | BSA 39: party and outlook, not demography, drive green willingness [9.5]; the trust and messenger effects [9.4] |
| Noise | idiosyncratic, explained by nothing observable | one draw per household per weight | German random-parameter SD 2.5× the mean [9.2] |

- **Noise is the largest part:** at least half the variance of each log weight. The sweep runs {0.5, 0.7}. The
  record contradicts any draw where the observables explain most of it [9.7].
- **Two existing world fields need a fidelity fix first:** `engagement_propensity` is uniform and uncorrelated with
  age and social grade, but the record says the unengaged are older and more C2DE [9.5]. Trust and haggling do not
  exist yet. Each is a world fidelity change, decided blind to company results.
- The §4.3 correlations of the 9 Dec page carry over as the attitudinal loadings. Their age sign on carbon becomes
  uncertain and swept ±0.10 [9.5].

## 3. The behaviours that read the weights

Each behaviour already has a world module. Each will read the weights in place of (or beside) its current propensity,
**one at a time, each regraded before the next** (R5):

| # | Behaviour | Module | Weights it reads | Must still reproduce |
|---|---|---|---|---|
| 1 | Shopping and switching at a prompt or a fix end | `renewal_engagement`, `contact_response` | β_time (with the busy state), β_cost, trust | CMOL 1% → 3.4%; Collective Switch 3% → 27%; Big Switch 27.1% at about £100 [9.3, 9.4] |
| 2 | Haggling with a retention offer | `retention_offer` | haggling trait, β_cost, β_time | GAP-U2: no GB energy rate; held as a swept range until found |
| 3 | Response to a price rise or a DD change | `price_response`, `dd_shock_response` | β_cost(t), β_cert, β_ctrl | the existing calibrations of each module |
| 4 | Payment-method choice | `payment_method_dynamics` | β_ctrl, β_cash, β_cost | the 1.9% knowing-SC tail (§1.4); the migration rates already graded |
| 5 | Engagement with detail and advice | `conversation_response` | engagement trait, β_time | the existing response model |
| 6 | Uptake of green products | **no world module yet** | β_carbon, green stance, trust in the seller | GAP: no GB revealed green premium [§1.6] |

The order is the evidence order: switching has GB randomised contrasts to grade against; green uptake has none.

## 4. What the supplier may use to discover the weights, and the say-do gap

The supplier never sees β. It sees only what a real supplier could:
- **Behaviour in its own records**: switching, payment method, contact, channel, arrears, take-up of what it offered.
- **Experiments**: offers it randomises itself (a fix spread, a payday DD date, a green premium, a framing). This is
  slow and costly, and the truest source [§6 of the page].
- **Asking**: a survey or a preference centre (`feedback_survey`). This is cheap and biased. **The say-do gap, in the
  world:** the household answers from a *stated* ranking. That ranking overstates price, and overstates green where
  it is socially approved. Its correlation with the household's own β is positive but weak. Evidence: in GB, naming
  "a large enough saving" predicted 4.9 points *less* switching [9.3]; stated WTP runs about 1.35× actual [9.6]; group
  contrasts survive at a fifth to a half [§1.7]. The size of the distortion is graded against those three.

## 5. Calibration: what fixes the scale of each part-worth

The scale of each part-worth is set so that behaviour 1 reproduces the GB trial contrasts and the Big Switch rate and
saving gradient (+1.4 points per £10) [9.3, 9.4]. Each later behaviour is regraded against its own record. **A
weight that cannot be pinned by any behaviour stays a swept range,** as now, and a verdict that flips across the
sweep is "we cannot tell".

## 6. What is reported (the advisor's flag)

Utils are not comparable across households [9.1, GAP-U5], so **no total of utility is ever published.** Instead:

1. the floor result first;
2. the vector, in its own units;
3. per household, the **sign** of ΔU. The share better off, worse off and unchanged, overall and by segment
   (precarity band, payment method, pensioner present);
4. the **size** of ΔU per household, as a **money-metric view**: ΔU / β_h,cost. It is labelled "household-valued £,
   a money-metric view of utility" and shown as a distribution, never as a sum;
5. the transfer part of (4), separately (M2);
6. all of the above in every sweep world, under the fail-closed verdict rule of the 9 Dec page §3.

## 7. What I need him to decide

1. **Approve utility as the currency, with hv£ only as a labelled view (§1, §6).** I recommend yes. It is his
   ruling, made precise.
2. **Approve the three-part draw with noise at least half the variance (§2).** I recommend yes. It is what the record
   supports, and it keeps the supplier's job hard in the way a real supplier's is.
3. **Approve wiring the weights into behaviour in the §3 order, one module at a time, each regraded against its record
   before the next.** I recommend yes, starting with shopping and switching. This changes the world, so each step is
   a fidelity change decided blind to company results.
4. **Approve the say-do gap as specified in §4.** I recommend yes: asking is cheap and misleading, and behaviour is
   costly and truer.

**On his yes** (this waits for it, G9, as his ruling asked): I start with step 1 of §3 (switching reads β_time and β_cost), plus the `engagement_propensity`
fidelity fix, regraded against CMOL, the Collective Switch trials and the Big Switch. **What I will not do without
his yes:** turn `NEED_WEIGHTS_SCORED_IN_RUNS` on, or publish any utility figure.

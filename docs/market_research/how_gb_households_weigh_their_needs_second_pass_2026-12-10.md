# How GB households weigh their needs: the second, independent pass on the 10 Dec ruling (2026-12-10)

**Knowledge:** how-households-weigh-their-needs

On 10 Dec a second session worked the director's ruling
(`docs/staging/advisor/done/DIRECTOR_RULING_UTILITY_NOT_MONEY_IS_THE_COMMON_CURRENCY_AND_THE_HIDDEN_WEIGHTS_MUST_DRIVE_BEHAVIOUR_2026-12-10.md`)
the same afternoon as the session that wrote §9 of
`how_gb_households_weigh_price_against_hassle_certainty_control_and_carbon_2026-12-09.md`. It had not seen that
section. Its work was never landed. It survived only as salvage commit `07b5d4a7bb`
(`refs/salvage/seat-executor/07b5d4a7bb`, on no remote ref). Its §9 is kept below as it was written, numbering
included, because the second design (`docs/design/HOUSEHOLD_UTILITY_AS_THE_COMMON_CURRENCY_DESIGN_PROPOSAL_2026-12-10.md`) cites it as
[9.x]. The two passes are compared in §9 of `docs/design/HOUSEHOLD_UTILITY_DRIVES_BEHAVIOUR_DESIGN_2026-12-10.md`.

**What this pass read that the landed §9 does not hold:** the Big Switch revealed part-worths (Deller et al. 2021,
GB, n = 7,363, §9.3 below); the Ofgem Consumer Engagement Survey 2019 profile of the unengaged (§9.5); BSA 39 on
green concern against demography, and three sources that disagree on age (§9.5); and the German random-parameter
spread (§9.2). The figures were transcribed from the salvage and not re-read on 10 Dec. Their grades (P, S, D) are
the ones the second pass recorded. References to §§0-8 and the "Corrected beside the claim" notes below
point at the first page's sections. Those corrections were made there separately, in the landed §9 and its §3, §4.1
and §1.5 notes, so they are not repeated on that page.

---

## 9. Amendment, 10 Dec: utility, not pounds, is the common currency, and the weights must drive behaviour

The director ruled on 10 Dec (`docs/staging/advisor/done/DIRECTOR_RULING_UTILITY_NOT_MONEY_IS_THE_COMMON_CURRENCY_AND_THE_HIDDEN_WEIGHTS_MUST_DRIVE_BEHAVIOUR_2026-12-10.md`):
"maybe it's money is utility and time is utility. You just need a kind of common currency, and the whole point is
that for different people, it matters differently", and "if this is hidden, it must affect behavior". This section is
the K8 evidence his ruling asks for. The design it feeds goes to him before any build (G9):
`docs/design/HOUSEHOLD_UTILITY_AS_THE_COMMON_CURRENCY_DESIGN_PROPOSAL_2026-12-10.md`. Retrieved 2026-12-10.

**Corrected beside the claim (§3).** §3 decided "compensating variation in household-valued £" as *the* unit, and §3's
escalation candidate read M3 as letting time be valued at a household's own £ rate. The ruling replaces that: the
unit is the household's own **utility**, each need entering through its own part-worth; hv£ survives only as a
derived money-metric *view*, labelled as such, and the DfT value of time (§1.5) is no longer the anchor for N5. The
§1 evidence on each need stands. The §4.2 £ scales become the *money-metric translation* of part-worths, not the
weights themselves.

### 9.1 What a part-worth is, before any number

In a choice experiment, household h's utility from an option is U_h = Σ_k β_hk x_k + ε. β_hk is h's **part-worth** of
attribute k in utils per unit. A willingness to pay is a *ratio*, −β_hk/β_h,price, and is only a pound figure because
price is one attribute. Two consequences the design must carry:
1. **Utils are not comparable across households** unless a scale is pinned (the logit scale is normalised per model,
   not per person). Summing ΔU across households is therefore not a quantity (the advisor's flag; the design
   reports per-household sign and size, the share better off, and a labelled money-metric view).
2. **Price is itself a part-worth that varies.** A household under money pressure has a large |β_price|, which is
   the ruling's "affordability binds before preference" in the form a choice model already has.

### 9.2 Stated choice experiments on supplier and tariff choice: part-worths and how much they vary

- **Germany, n > 2,000, mixed logit (P: Rommel, Sagebiel and Müller, MPRA 66195, 2015, Tables 3-4).** Price −0.633
  per Eurocent/kWh. Renewable share, per 33-point step, from an investor-owned supplier: mean **0.487**, random-
  parameter **SD 1.224**; from a cooperative 0.954 (SD 1.148); municipal 1.066 (SD 1.291). WTP for 100% renewable:
  **2.3 ct/kWh** (investor-owned), 5.1 (cooperative), 6.9 (municipal), against prices of 23-30 ct. Demographic
  interactions are small beside the SD: age 0.008-0.024 a year on the supplier-type constants; female 0.24-0.53;
  having switched before 0.54-1.17.
  - **D from the table:** at SD/mean = 2.5, Φ(−0.487/1.224) = **35% of respondents value renewable share
    negatively** from an investor-owned supplier. Most of the variation in the green part-worth is not explained by
    the demographics in the model. That is the ruling's third source (noise) carrying the largest share.
  - **Supplier type matters as much as the attribute:** trust in who sells it doubles the green part-worth. The
    authors read this as a "lemon market" (the buyer cannot verify green).
- **GB, n = 1,892, mixed logit in WTP space (P: Richter and Pollitt 2018, already §1.4):** device control £1.64 a
  month WTA, prior SD £1.26; price sensitivity higher with age and lower socio-economic group.
- **Not read, named so the next reader can (S, search summaries only):** a New Zealand latent-class study of fixed-
  term length, renewables and ownership (three classes; Durham repository, HTTP 403); Goett, Hudson and Train (2000,
  US) on renewables, fixed price and service; a German WTP-space study of green-tariff switching (*Energy,
  Sustainability and Society* 2021, 10.1186/s13705-021-00291-8, login wall). **GAP-U1: no GB stated-choice part-
  worth for contract length, a fixed price, or service quality has been read.**

### 9.3 Revealed part-worths from a real GB offer: the Big Switch, 2012 (P, then D)

Deller, Giulietti, Loomes, Waddams Price, Moniche and Jeon, "Switching energy suppliers: it's not all about the
money", *Energy Journal* 42(3), 2021; read as CCP WP 17-05 (UEA), Table 3, n = 7,363. The setting: Which?'s collective
auction; participants had opted in and given their consumption; accepting needed "little further effort".

- **Only 27.1% of participants switched**, at a median saving "over £100 in the first year", just over 10% of the
  bill (P). Survey respondents (who were more engaged) switched at 41.9%.
- **Average marginal effects on the probability of switching (P):** saving **+1.4 points per £10**; an exit fee
  (typically £25-£30, "on average about £50") **−17.3**; preferring the offered supplier on ethical or
  environmental grounds **+12.6**; "TBS was a very busy period: strongly agree" **−25.1**; wanting a simpler switching
  process −14.7; wanting phone support −8.3; confidence in the saving (0 to 1) +7.1; a one-person household +4.8;
  a Masters or PhD +2.3.
- **D, a money-metric reading of each at the margin (linear at the mean, so a rough scale, not a constant):**
  ethical or green preference ≈ **£90 a year** of saving; an exit fee ≈ £124 (2.5× its face value of about £50:
  loss aversion, as the authors say); being very busy ≈ £180; wanting a simpler process ≈ £105. The money-metric
  value of a household's time and hassle is therefore **of the same order as the whole saving on offer**, and it
  varies by what is happening in the household's life that month.
- **The say-do gap, measured on the same people (P).** Respondents who named "a large enough saving" among the top
  three things that would persuade them to switch were **4.9 points *less* likely to switch**. Saying money is what
  matters predicted *not* acting on money.

### 9.4 Randomised trials in GB retail energy (P)

Ofgem's ten consumer-engagement trials, 2016-2019, "over 1.1 million energy customers ... over 94,000 of them
switching" (Ofgem, *Cross-trials paper*, Sept 2019). The rates and the CMOL saving gradient are already on file in
`how_households_respond_to_supplier_contact.md` and `the_gb_natural_experiments_that_pin_the_weights_2026-11-02.md`;
not repeated. What they add for the weights:

| Trial | Control | Treatment | What the contrast isolates |
|---|---|---|---|
| CMOL, one letter, mean saving £203-£301 shown (2017) | 1.0% | 3.4% supplier-branded, 2.4% Ofgem-branded (30 days) | search cost removed; hassle left |
| Collective Switch 1, three letters, exclusive tariff, details pre-filled (2018) | 3% | 27% supplier-branded, 15% Ofgem-branded | search **and** process hassle removed |
| Collective Switch 2 and 3: with against without the exclusive tariff | 4% / 5% | 24% / 30%; the open-market arm 6 and 5 points lower | a named, time-limited offer, holding hassle fixed |
| Reengagement (non-switchers from trial 1, six months later) | 2% | 14% | the same people, at a different moment |

- **Hassle, not the saving, is the binding part-worth for the default-tariff stock.** Showing £200-£300 moved 2.4
  points; taking the process away moved about 24. The same direction as §9.3.
- **The messenger is a part-worth.** The incumbent's brand beat Ofgem's by 9-12 points on the same content. Small-
  supplier exclusive tariffs drew 26% of switchers against 68-70% for a well-known brand; Ofgem cites survey evidence
  that disengaged customers "feel uncertain of less well known brands". Trust enters U_h.
- **The moment is a part-worth.** Non-switchers in trial 1 switched at 14% six months later, and few remembered the
  first contact. A weight that is fixed for life cannot produce this. Time pressure (§9.3, −25 points) varies within
  a household.
- **Channel.** Every collective switch trial saw a preference for phone over online, which the qualitative work
  tied to feeling "secure and reassured". The switchers through energyhelpline were older than the UK average and
  more often retired (Collective Switch report ¶4.19): the effort part-worth is not simply higher with age.
- "Some disengaged customers will choose an easy, trusted switch over the economically most beneficial one" (Collective Switch report ¶4.15).

### 9.5 Attitudes against who the household is

**Green concern and willingness to pay (P: BSA 39, environment chapter, NatCen and ScotCen panels, 2021, n = 2,344).**
- "Very concerned" about the environment: **45% aged 45+ against 35% aged 18-44**; left 45% against right 31%;
  Labour 47%, Conservative and Liberal Democrat 38%, no party 34%, Green 74%.
- Willing to pay for environmental protection (at least one of higher taxes, prices or lifestyle change): 57% overall;
  degree 66% against no qualifications 42%; top income quartile 67% against bottom 48%. **"Regression modelling,
  however, suggests that willingness to pay is driven by concern for the environment, environmental outlook and
  beliefs in the impact of climate change"**, not by the demographics themselves.
- 10% of the very concerned are unwilling to pay in any way.
- **Three sources disagree on age, and the disagreement is the finding.** BSA: concern *higher* with age. DESNZ PAT
  (§1.6): "no clear age differences". CIM T134 (§1.6): stated willingness to pay *more* for green energy *higher* when
  young, by 21 points. These measure different things (concern, concern, willingness for a tariff). The attitudinal
  part of the carbon weight correlates with age with an **uncertain sign**: carried as 0 with a swept ±0.10, not the
  §2 −0.10 alone. Party and left-right are the strongest published correlate, and the world carries neither (GAP-U3).

**Engagement and attention to detail (P: Ofgem Consumer Engagement Survey 2019, Ipsos MORI, n = 4,001).**
- Unengaged consumers are older (34% aged 65+, against 24% of the engaged) and more C2DE (52% against 36%).
- Reasons for not shopping around (n = 2,710): "cost / price" (not saving enough) 41%, satisfied with current supplier
  30%, **too much hassle 19%**, too complicated 7%. Those who may be in financial constraint (n = 873) give the
  negative reasons more often (hassle 20%, too complicated 9%, in debt to supplier 3%).
- Stated priority when they did engage: saving money **84% (2019, down from 91% in 2014)**; a fixed deal 12%, up from
  6% (S: Statista's reading of the Ofgem/GfK series; the report's own chart shows the rising non-cost priorities).

**Haggling (GAP-U2).** No GB energy-specific haggling rate, or its age split, has been read. Consumer polls in other
markets put "haggled on a bill" near a third of adults, higher among men and those 55+ (S: GoCompare press releases;
Which? on telecoms and car insurance), not energy, and not read in full. In energy a retention offer at the point of
leaving is itself a supplier policy, so a haggling trait reveals itself only where the supplier lets it.

### 9.6 The stated-revealed gap, for the say-do mechanism

- **On the same people, in GB energy (P, §9.3):** naming saving money as a top persuader predicted *less* switching.
- **Across stated-preference studies generally (S, abstract only):** Murphy, Allen, Stevens and Weatherhead, *Env. &
  Resource Econ.* 30(3), 2005, 28 studies, 83 observations: median hypothetical-to-actual WTP ratio **1.35**,
  right-skewed; choice-based formats reduce the bias.
- **The sister page** (`stated_against_revealed_preference_and_defaults_2026-11-02.md`) already establishes the
  energy-specific gaps: an *offset* of 28-36 points in take-up rather than a multiplier, and group contrasts that
  survive into behaviour at a fifth to a half of their stated size. §1.7's ×0.5 shrink stands.
- **What it means for the world.** Two separate quantities, not one: what a household *says* when asked (its stated
  ranking, biased towards price and towards socially approved green answers), and what its part-worths make it *do*.
  A supplier that asks gets the first cheaply; one that randomises an offer gets the second slowly.

### 9.7 What the evidence implies for the three-part draw (D, for the design)

1. **Noise is the largest part.** The published demographic correlates are weak: latent |ρ| ≤ 0.25 after shrinkage
   (§2, §4.3); the German random-parameter SD is 2.5× its mean; BSA's regression puts willingness to pay on attitude,
   not demography. A draw whose structural and attitudinal parts explain most of the variance would contradict the
   record.
2. **The structural part is mostly money pressure and life stage**, acting through |β_price| and through time
   pressure (the −25-point "very busy" effect), not through taste.
3. **The attitudinal part needs a few latent traits that the world does not hold yet:** green/political stance
   (partly held: `green_stance`), engagement and attention to detail (held as `engagement_propensity`, uniform, with
   no correlation to age or grade, which §9.5 contradicts), trust in brands (not held), and haggling (not held).
4. **Some part-worths move within a household over time** (the moment: §9.4 Reengagement, §9.3 busy period). The
   ruling's "hidden weights" are a fixed taste plus a state, and the state is what a well-timed offer finds.

### 9.8 GAPs added by this section

- **GAP-U1.** GB stated-choice part-worths for contract length, a fixed price, service quality and switching effort.
- **GAP-U2.** The GB energy haggling rate, its retention-offer acceptance, and their demographic gradient.
- **GAP-U3.** Political and left-right stance is the strongest published correlate of green concern and is not a
  world attribute; nor is age band (GAP 8 above).
- **GAP-U4.** The share of the variance in each part-worth that is structural, attitudinal and noise. §9.7 bounds it
  (noise ≥ about half) but no source decomposes it for energy.
- **GAP-U5.** A pinned between-household utility scale. No source supplies one; the design must report without one.

### 9.9 How the world's engagement propensity takes the age and grade gradient (K8 for step 1b(a), 10 Dec)

*Written before the build. This is the knowledge page cited by the step 1b(a) commit.*

**Re-read, not transcribed (P).** The §9.5 figures were checked against the primary on 10 Dec: Ipsos MORI for
Ofgem, *Consumer Engagement Survey 2019* (Feb 2020), p. 20, "Who's engaging (or not)?". Its base is "all
engaged/unengaged consumers: 1924 ; 2077" of 4,001 (p. 22). The glossary on p. 12 defines **P12M engaged** as
"switched supplier, tariff, or compared in the past 12 months" and **P12M unengaged** as "none of the above actions
in the past 12 months". The page gives three profiles:

| | engaged | unengaged |
|---|---|---|
| aged 65+ | 24% | 34% (significantly higher, and up between waves) |
| C2DE | 36% | 52% |
| owner occupier | 70% | 58% |
| rent from local authority | 14% | 24% (read from the chart; layout ambiguous to ±1 point) |

So 52% of respondents were unengaged (2,077 / 4,001, unweighted).

**What the rules require.** No regulatory requirement applies. This is a property of the world's households, not of
any supplier capability.

**What the world held before this change.** `simulation.household_segments.engagement_level_for_customer` put each
household in ACTIVE, PASSIVE or DISENGAGED (45 / 35 / 20%, R13-ratified, Ofgem RMI Oct 2025) from a uniform roll
keyed on the id alone. It was independent of every other trait, so a pensioner-present C2DE household was as likely
to be ACTIVE as anyone else, which the table above contradicts.

**The choices the design makes, and why.**

1. **Only who is engaged moves. How many does not.** The ratified shares stay exact in the population by
   construction. The latent is an ordered probit, `z = b_p·pensioner_present + b_c·C2DE + ε`, where ε is the
   standard-normal image of the existing `engagement_{id}` roll. The propensity is the *population* CDF of z, so it
   stays uniform on [0, 1) and the existing bin cut-points (0.20, 0.55) still give 20 / 35 / 45. With b = 0 every
   household lands in exactly the bin it held before, so the old world is the b = 0 case, not a different model.
2. **The covariates are the two the world holds.** Pensioner-present (`dwelling_records.composition_cuts_for`)
   stands in for "respondent aged 65+", because the world carries no age band (GAP 8). C2DE is the household's NS-SEC
   band `routine_semi` or `unemployed_student` (L10-L15), drawn at the run's own base seed. **The crosswalk is
   approximate** (GAP-E2 below): NRS social grade is not NS-SEC. Lower supervisory (L10-L11) sits partly in C1,
   students (L15) are mostly C1, and retired people are graded on their former occupation in both schemes. The world
   gives 39.0% C2DE against the survey's ≈44%.
3. **What transfers is the odds ratio, not the shares.** The world's base rates differ from the survey's: 31.0%
   pensioner-present against ≈29% of respondents 65+, and 39.0% against ≈44% C2DE. So b is fitted to make the
   world's *marginal* odds ratio between unengaged and engaged equal the survey's: **1.63** for age
   ((34/66)/(24/76)) and **1.93** for C2DE ((52/48)/(36/64)). The fit gives **b_p = −0.311, b_c = −0.412**. It is
   computed at import from the four published percentages. It is not a typed constant.
4. **Survey "unengaged" maps to DISENGAGED + PASSIVE (55%).** The survey's unengaged are 52%. The fit barely
   depends on the boundary: across an unengaged share of 50-60%, b_p runs from −0.312 to −0.308 and b_c from −0.414
   to −0.409.
5. **One latent orders all three bins.** The survey separates only engaged from unengaged. The split between
   DISENGAGED and PASSIVE inside the unengaged follows from the ordered probit and is not separately evidenced
   (GAP-E1).
6. **The two traits are independent in the world but not in the survey.** In the world pensioner-present and NS-SEC
   are drawn apart. Fitting marginal odds ratios in such a world reproduces the published marginals, and it puts
   slightly too much of the gradient on each trait alone. The bias is small and has an unknown sign, and it is
   named here.

**Resulting bin shares by group (printed before the build).** These are computed from the fitted b. Each row's
population weight is P(pensioner) × P(C2DE):

| pensioner, C2DE | weight | DISENGAGED | PASSIVE | ACTIVE | mean active-renewal p |
|---|---|---|---|---|---|
| no, no | 0.421 | 0.130 | 0.319 | 0.551 | 0.378 |
| no, yes | 0.269 | 0.238 | 0.374 | 0.388 | 0.331 |
| yes, no | 0.189 | 0.208 | 0.365 | 0.427 | 0.343 |
| yes, yes | 0.121 | 0.344 | 0.380 | 0.275 | 0.297 |
| population | 1.000 | 0.200 | 0.350 | 0.450 | 0.349 (unchanged) |

**An untargeted check.** Tenure was not fitted. The world draws NS-SEC conditional on tenure, so the C2DE coupling
induces a tenure gradient of its own. The survey's 70% against 58% owner-occupier, and 14% against 24% renting from a
local authority, is the test this design can fail. The prereg record states the prediction, and the build commit
reports the reading.

**GAPs added.**
- **GAP-E1.** How DISENGAGED and PASSIVE split inside the survey's unengaged, by age and grade. The ordered probit
  assumes the same shift.
- **GAP-E2.** A published NS-SEC to NRS social grade crosswalk at household level. Until one is read, C2DE is
  NS-SEC L10-L15.
- **GAP-E3.** Whether the gradient applies to the RMI stock definition (on a default tariff for 3+ years) as it does
  to the survey's 12-month action definition. The world's bins are RMI-anchored and the gradient is from the survey.

### 9.10 The three engagement types and the monthly time-pressure state (K8 for step 1b(b, c), 11 Dec)

*Written before the build. This is the knowledge page cited by the step 1b(b, c) commit. Neither part changes any
run output: no behaviour reads the type or the state until step 2 (design §8).*

**What the rules require.** None apply. Both are properties of the world's households, not supplier capabilities.

**What is published (re-read from the pages on file, not re-fetched).**
- Class shares (first page §9.1): Ndebele, Marsh and Scarpa 2019, New Zealand, n = 224: 40% bill-focused with a
  status-quo effect, 46% multi-attribute, 14% captive (S). Ofgem/Ipsos 2021 engagement tiers, GB: 41% / 39% / 20%
  (P shares). No GB latent-class choice model reports class shares (GAP-C1).
- Time pressure (§9.3): in the Big Switch, "TBS was a very busy period: strongly agree" moved the chance of switching
  by **−25.1 points** (average marginal effect, Deller et al., Table 3), at a 41.9% base among survey respondents.
  The Reengagement trial (§9.4) found 14% of non-switchers switching six months later on a fresh offer.
- **Not published on any page read:** what share of household-months are "a very busy period", and how long the
  state lasts. On 11 Dec the working paper's descriptive table could not be fetched: UEA Eprints refused automated
  access, and the CCP document path returned 404.

**The choices the design makes, and why.**
1. **Three types, least engaged first: captive, bill-driven inert, multi-attribute.** The Ofgem engaged tier maps to
   multi-attribute, the middle tier to bill-driven inert, and the lowest tier to captive. The mapping is D: the two
   instruments are different.
2. **Shares: captive 0.17, multi-attribute 0.435 (the two sources' midpoints), bill-driven 0.395 (the remainder,
   inside its 0.39-0.40 range).** The range is carried beside the shares as an evidence range.
3. **Keyed on the one engagement latent, deterministically.** The type is a band of the household's
   `engagement_propensity_for_customer`, which has been age- and grade-coupled since step 1b(a). That is the same
   value the world's renewal behaviour reads, at the run's own seed. The propensity is uniform in the population, so
   the shares are exact. The world keeps one engagement truth: every captive household is DISENGAGED, and every
   multi-attribute household is ACTIVE. Whether membership should be a noisy function of the latent is part of
   GAP-C1. A deterministic band makes the type more visible through engagement behaviour, which errs toward our
   thesis. Step 2, which first makes the type act, should test a noisy assignment against it.
4. **The type moves no weight and no barrier in step 1b.** "High β_cost, high barrier" and "barrier above any
   realistic saving" (design §2) need part-worths by class, and none is published for GB (GAP-C1). The type is a
   segment that the scorer reports by, and nothing reads it.
5. **Time pressure is a monthly state in the barrier, not in β** (design §9 row 4). It is drawn on its own substream
   keyed by (household, year, month), independent of every weight and of the type.
6. **Its share is `None` (GAP-T1), so the state is "we cannot tell", never False.** False would assert a zero share,
   which the −25.1 points rules out (K2). A caller that sweeps a share passes it explicitly. The −25.1 points is kept
   as step 2's grading target. It is not a multiplier.
7. **Independence across months (GAP-T2).** Persistence is unpublished. Independence is the simplest state that lets
   a later offer find a household an earlier one missed, which is the Reengagement contrast. A persistent state would
   lower that chance. Step 2 should sweep persistence once a share exists.

**Printed before the build** (40,000 ids at the run seed; types by covariate cell):

| pensioner, C2DE | weight | captive | bill-driven inert | multi-attribute |
|---|---|---|---|---|
| no, no | 0.421 | 0.107 | 0.357 | 0.536 |
| no, yes | 0.269 | 0.202 | 0.423 | 0.375 |
| yes, no | 0.188 | 0.181 | 0.407 | 0.412 |
| yes, yes | 0.121 | 0.296 | 0.452 | 0.252 |
| population | 1.000 | 0.170 | 0.396 | 0.435 |

**GAPs added.**
- **GAP-T1.** The share of GB household-months that are "a very busy period". The first source to try is Deller et
  al. (2021), the descriptive table of the Big Switch survey sample (n = 7,363). That sample is opted-in and more
  engaged than the population.
- **GAP-T2.** How long the time-pressure state lasts, and whether it correlates with who the household is (working
  parents, carers). It is uncorrelated here and lives in the noise.

## Sources read by this pass and not listed on the first page

- Rommel, J., Sagebiel, J. and Müller, J. R. (2015), *Quality uncertainty and the market for renewable energy:
  evidence from German consumers*, MPRA Paper 66195, https://mpra.ub.uni-muenchen.de/66195/1/MPRA_paper_66195.pdf,
  Tables 3-4 (§9.2).
- Deller, D., Giulietti, M., Loomes, G., Waddams Price, C., Moniche, A. and Jeon, J. Y. (2021), Switching energy
  suppliers: it's not all about the money, *Energy Journal* 42(3); read as CCP Working Paper 17-05,
  https://ueaeco.github.io/working-papers/papers/ccp/CCP-17-05.pdf, Tables 1-3 (§9.3).
- Ofgem (2019), *Ofgem's Collective Switch Trials*, https://www.ofgem.gov.uk/sites/default/files/docs/2019/09/collective_switch_trials_final_report_final.pdf,
  §§4.1-4.19; Ofgem (2017), *Cheaper Market Offers Letter Trial*, https://www.ofgem.gov.uk/system/files/docs/2017/11/cmol_report_0.pdf;
  Ofgem (2019), *Cross-trials paper*, https://www.ofgem.gov.uk/sites/default/files/docs/2019/09/cross_trials_paper_report.pdf (§9.4).
- NatCen, *British Social Attitudes 39: Environment*, https://natcen.ac.uk/sites/default/files/2023-08/bsa39_environment.pdf,
  text and Table 10 (§9.5).
- Ipsos MORI for Ofgem, *Consumer Engagement Survey 2019* (Feb 2020), https://www.ofgem.gov.uk/sites/default/files/docs/2019_consumer_survey_report_0.pdf,
  pp. 20, 26, 31, 37 (§9.5).
- Murphy, J. J., Allen, P. G., Stevens, T. H. and Weatherhead, D. (2005), A meta-analysis of hypothetical bias in
  stated preference valuation, *Environmental and Resource Economics* 30(3), 313-325 (S, abstract only) (§9.6).

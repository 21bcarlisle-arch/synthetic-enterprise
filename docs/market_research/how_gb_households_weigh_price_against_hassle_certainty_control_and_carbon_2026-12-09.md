**Knowledge:** how-households-weigh-their-needs

# How GB households weigh price against hassle, certainty, control and carbon, and the distributions the world will draw each household's weights from (2026-12-09)

K8 page for the hidden per-household utility in canon M3 (amended 14 Nov): "Each household also weighs these needs by
its own weights, hidden in the world as part of its life: the value created for it is its gain in that weighted
utility, which the supplier never sees and must discover from what a real supplier could observe." Nothing in
`simulation/` implements it yet. This page sets out what the published record establishes about those weights,
decides the utility's unit (the open question in
`docs/staging/done/SEAT_PROPOSAL_M3_WORDING_FOR_A_HIDDEN_PER_HOUSEHOLD_UTILITY_2026-11-13.md`), and states the
distribution, or the GAP, for each weight.

Grades as on the sister pages: **D** derived here; **P** primary publication by the body holding the data; **S**
secondary; **A** assumption with a range. Retrieved 2026-12-09 unless a sister page is cited. Sister pages are cited,
not repeated: the needs framework (`the_customer_needs_framework_cost_worry_switching_cim_waves_3_6_2026-11-02.md`),
payment reasons (`why_households_pay_the_way_they_do_cim_wave3_2026-11-02.md`), stated against revealed
(`stated_against_revealed_preference_and_defaults_2026-11-02.md`), natural experiments
(`the_gb_natural_experiments_that_pin_the_weights_2026-11-02.md`), precarity (`precarity_affluence_and_life_stage_on_one_record_understanding_society_2026-11-09.md`),
the cash buffer (`the_cash_buffer_by_age_and_income_wealth_and_assets_survey_2026-11-09.md`) and willingness to pay for
service (`willingness_to_pay_for_service_the_loyalty_penalty_and_retention_after_feeling_ripped_off_2026-12-09.md`).

**Short answer.** The record gives a money rate for one need's time (a GB value of non-work time from DfT's 2015
study), a structural rate for cash flow (what the household's cheapest liquidity costs), a revealed lower bound for a
small tail on control (standard credit's £135 a year premium, paid knowingly), and the direction, but not the size,
of certainty and carbon. So the utility is expressed in each household's own pounds (compensating variation). The
scales for certainty and carbon are GAPs, carried as swept ranges rather than points, and a verdict that changes
sign across the sweep is published as "we cannot tell".

---

## 0. Definitions, before any number

### 0.1 The six needs, each in its own unit (the vector)

| Need | What it is | Unit in the world (ground truth) | Rule 6 status (`THE_VALUE_TEST_REDESIGN.md`) |
|---|---|---|---|
| N1 cost | what the household pays over the period | £ paid | measured |
| N2 cash flow | when money leaves and how much at once, against the cash the household has when it leaves | **£-months of liquidity the payment schedule forces the household to draw** (sum over months of the part of a payment its buffer plus income-to-date cannot cover, plus, for buffered households, the £-months of its own cash advanced to the supplier) | GAP (largest payment and monthly variance named, not built) |
| N3 certainty | not being surprised | **£ of expected downside surprise**: the mean of max(0, outgoings − what the household expected at the start of the period) | not in Rule 6 |
| N4 control | deciding when money leaves | **control-years**: years in which the household, not the supplier, sets when and how much leaves (standard credit, chosen prepayment, a DD date and amount it set). Supplier-initiated DD changes count against it | not in Rule 6 |
| N5 time | household effort | household minutes by class T1 shopping, T2 servicing, T3 recovery, T4 routine admin (C31) | GAP |
| N6 carbon | CO2 saved, or that could be saved | kg CO2 against the counterfactual | emissions yes, saving GAP |
| Floor | comfort and health | breach flags: under-heating below the floor, self-disconnection, supply cut | partly |

N2 and N3 are different experiences. N2 is a lump arriving when the household has no cash, and it happens even when
the household expects the lump. N3 is an unexpected change. A DD step-up that the supplier announces six weeks ahead
counts as N2 and not N3. Unannounced, it counts as both.

**Control here is M3's control, not control of devices.** Richter and Pollitt (§1.4) price a supplier remotely
operating appliances. That is a separate experience, autonomy over the home. It is reported below because it is the
only GB £ figure for any kind of control, and it is not pooled into N4.

### 0.2 Three things called "a weight": they must not be pooled

| # | Quantity | Unit | Example in the record | Usable as a utility weight? |
|---|---|---|---|---|
| W-a | **Marginal rate of substitution (MRS)**: the £ a household would give up for one more unit of a need | £ per unit | DfT value of time, £/hour; Richter-Pollitt WTP space, £/month; Ofgem conjoint "a £38 cut in savings equals a £50 exit fee" | **Yes. This is the weight.** |
| W-b | **Feature importance**: an attribute's share of the utility range across the levels a study happened to test | % summing to 100 | Ofgem/BMG conjoint: savings 41%, service rating 32%, exit fee 22%, tariff type 5% | No. It scales with the range tested: a £0-300 savings range makes savings "important" |
| W-c | **Stated priority or attitude**: agreeing with a statement | % agreeing | CIM: 28.5% "prepared to pay slightly more for green energy investment"; 41% of SC payers cite control | Direction and rank between households only, after the shrink in §1.7 |

In the utility below, cost is the numeraire (weight 1, £ per £). The other five weights are MRS (W-a) in household £
per unit of the need. W-b and W-c inform only who sits high or low on a weight. They never set its size.

---

## 1. What the record says, need by need

### 1.1 Cost (N1)

Weight 1 for every household by construction. Saying "cost matters more to the poor" is a statement about the marginal
utility of money between households. That is handled in how the utility is aggregated (§3), not by a weight.
Evidence that price dominates the stated choice: savings carry 41% importance in Ofgem/BMG's conjoint (P, n = 3,235,
Mar-Apr 2024) and are "generally quite stable" across groups, at 42% for the highly financially vulnerable against 41%
for those doing well. This is W-b, so it is not a weight.

### 1.2 Cash flow (N2): a structural rate, from the cost of the liquidity a lump forces the household to find

- One household in five held under £1,000 in liquid savings (WAS round 8, 19.5%), as did 68.7% of households in
  arrears (D, cash-buffer page). Thin buffers fall with income (Q1 35.5%, Q5 4.3%) and with age (28.0% under 35,
  9.8% at 75+).
- Suppliers hold large credit balances: £7.1bn gross in Q1 2023, £180-400 net per fixed-DD household (P, via the
  framework note). A buffered household that lends the supplier £300 forgoes interest on it. A thin household cannot
  lend it at all.
- The price of the liquidity that replaces it (P):
  - Arranged overdrafts have had a single annual rate since April 2020 (FCA PS19/16). Nationwide, HSBC and Santander
    set it at 39.9%. Before the reform, overdraft prices "regularly exceeded an equivalent interest rate of 10% per
    day" (FCA EP23/1, 2023).
  - The payday-loan cap is 0.8% a day.
  - Bank Rate ran from 0.1% (2020-21) to 5.25% (2023-24). Deposit rates sit below it.
- **GAP-4 stands**: the bank charge for a DD that lands before payday. **GAP-3 stands**: the share of households paid
  weekly, fortnightly or irregularly.

**Derived at real inputs (D):** what it costs a household to carry £100 for one month, by the source it has.

| Source | £ per £100-month |
|---|---|
| Own savings, Bank Rate floor 0.1% | 0.01 |
| Own savings, Bank Rate peak 5.25% | 0.44 |
| Arranged overdraft, 39.9% EAR (from Apr 2020) | 2.84 |
| Payday loan at the cap, 30 days | 24.00 |
| Unarranged overdraft before Apr 2020 (fees, ">10% a day equivalent") | above 24, not sized here |

The weight therefore varies about a thousandfold, and the source sets almost all of that variation. It follows from
the household's buffer. It is not a taste.

### 1.3 Certainty (N3): direction established, money scale a GAP

What is published:
- **Worry.** 47% very or fairly worried about paying energy bills, 17% very (DESNZ PAT, Summer 2025, n = 3,522). 49%
  of those "finding it difficult" are very worried, against 6% of those comfortable. 27% of renters against 13% of
  owners. 7% of 16-24s against 13-22% of older groups (P). In CIM Wave 3, worry about falling behind ran from 81.7%
  (behind on bills) to 29.9% (no difficulty), and 75.5% of prepayment customers worried about topping up (D, framework
  page).
- **Stated choice, GB energy (P).** Tariff type (12-month fix, 24-month fix, variable) carries 5% importance in
  Ofgem/BMG's conjoint, and the 12-month fix is preferred "small but significant". 80% know a fix makes budgeting
  easier. Ambiguity aversion is reported: "A £38 reduction in price savings is equivalent to a £50 increase in exit
  fee", and 17% weight exit fees above savings.
- **Stated WTP for price certainty, GB but not energy (P).** Which? (n = 4,004 broadband bill payers, June 2023,
  double-bounded CV): median £3.42-£3.54 a month for a fixed price over an £35 bill. That is about 10% of the bill,
  "a reasonable upper bound", measured at a time of high inflation. No significant income difference was found;
  18-34s were slightly higher.
- **Uncertain against certain money, GB (P).** In Richter and Pollitt's DCE (n = 1,892, 2015), households would pay
  £0.34 of certain fee per £1 of *expected* bill saving (prior SD 0.674; 73% of the variation is between people).
  This mixes risk aversion with distrust of the claimed saving.
- **Revealed (D from P).** Ofgem's average fixed tariff against the default tariff, typical dual-fuel DD, annual means
  of the monthly series (everviz embed `g53GfRDaf`, re-fetched today):

| Year | Average fix, £ | Default, £ | Fix minus default | Fixed share, nearest reading (natural-experiments page) |
|---|---|---|---|---|
| 2017-2020 | 935-1,039 | 1,119-1,206 | **-11% to -16%** | about 47% not on default (Apr 2019, non-PPM) |
| 2021 | 1,410 | 1,149 | **+23%** | collapsing |
| 2022 | 3,370 | 1,740 | +94% (cap level, not the EPG bill) | about 10% (Apr 2023) |
| 2023-2025 | 1,665-1,986 | 1,726-2,032 | -2% to -6% | 16-17% (Jul 2024) to 43.5% (Apr 2026) |
| 2026 (Jan-Oct) | 1,742 | 1,691 | +3% (Oct 2026: £1,890 against £1,723, +9.7%) | not yet read |

Reading:
1. **2017-2020: no certainty premium is revealed.** The fix was cheaper *and* certain, and about half of households
   stayed on default anyway. Inertia (activation energy) explains this, not a negative taste for certainty.
2. **2021-22 gives an upper bound.** When the fix cost 23% or more above default, the fixed share fell to about 10%.
   On that reading, at least about 90% of households valued twelve months' certainty below about 23% of the bill.
   The bound is confounded: fixes were withdrawn, and the cap itself gives six (later three) months of certainty.
3. **2026 is the first window since 2021 in which the average fix is priced above default.** A fixed-share reading
   for late 2026 against that spread would be the cleanest revealed price of certainty the record has. **GAP**,
   because it is not yet published.

**Derived: certainty's weight depends on what the household expects (D).** Let θ be the £ a household would pay to
remove £1 of expected downside surprise. The expected downside surprise for an SVT household that expects today's
default price to persist is S = the mean over the next 12 months of max(0, price − today's price), as a share of the
bill. From the same monthly series:

| Start year | S (% of annual bill) |
|---|---|
| 2016-2020 (each year) | 1.7-2.9 |
| 2021 / 2022 | 28.0 / 26.5 (2022 on the cap level, which overstates what EPG bills did) |
| 2023 / 2024 / 2025 | 0.3 / 4.1 / 0.9 |
| All starts, 2012-2025 | 5.6 |
| Excluding 2021-22 starts | 2.0 |

| Certainty premium the household would pay, % of bill | θ if it expects calm-year S (2.0%) | θ if it expects all-years S (5.6%) |
|---|---|---|
| 3% | 1.5 | 0.5 |
| 5% | 2.5 | 0.9 |
| 10% (Which? broadband upper bound) | 5.0 | 1.8 |
| 23% (the 2021 bound) | 11.6 | 4.1 |

**One premium cannot fix θ without the household's belief about volatility, and that belief is not published.** This
is why certainty's scale stays a GAP (GAP-6 on the framework note stands; nothing above is GB energy WTP for
certainty).

The exit-fee result is a signal of ambiguity aversion (D, with an A). A £50 fee is paid only on early exit. At an
early-exit chance of 10-25% (A: the GB early-exit rate from fixes is not read here), the expected fee is £5-£12.50,
yet households valued it at £38: an overweight of **3.0× to 7.6×**. This is evidence that a contingent, uncertain
charge is weighed far above its expected cost. It is not a θ.

### 1.4 Control (N4): a revealed tail and a stated share

- **Stated (D, payment-reasons page).** "Gives me more control" is cited by 41.2% of SC payers, 33.2% of PPM payers
  and 26.0% of DD payers (CIM Wave 3). It is flat with income (28.2% against 30.1%). It is not stably different for
  those behind on bills (three of four waves inside their intervals). It is higher at older ages (16-24 minus 65-74:
  -10.1, -8.5, -5.6 points across Waves 3, 5 and 6).
- **Revealed tail (D from P).** 14.5% of SC payers know SC is not the cheapest method and still cite control, and
  3.9% know it is the most expensive. In 2025 the SC premium over DD was **£135-£136 a year** (Ofgem cap summaries,
  Jul-Sep 2025 to Jan-Mar 2026). So about 14.5% × 13% ≈ **1.9% of households** reveal a control weight of at least
  about £135 a year. That holds if they stay on SC for control and not from inertia, which the data cannot separate.
- **Chosen prepayment.** 6.5% of recent PPM movers moved "to help manage what I spend" (CIM W3).
- **The supplier taking control (P).** 65.3% of DD payers said the supplier raised their DD in late 2022, 76.1% of
  those behind on bills, and 50.7% of those paying more think the supplier takes more than it needs (CIM T138, T140).
  That is the event that costs N4.
- **Control of devices is a different experience (P).** WTA for a service provider's remote, automated control of
  appliances: **£1.64 a month**, prior SD £1.26, normal in WTP space; £0.55 a month for remote monitoring. Price
  sensitivity is higher with age and lower socio-economic group, and lower above £52k income (Richter and Pollitt
  2018, GB 2015). Not used for N4.
- **GAP:** the £ weight of the median household that values control. The only £ figure is the revealed lower bound
  for the ~2% tail.

### 1.5 Time (N5): a GB money rate exists, but for travel time

**Corrected 10 Dec (§9):** the director does not want the DfT rate as the time scale. Its income gradient stays as
evidence; its £ rate does not set the weight.

- **DfT national value of travel time study (Arup, ITS Leeds and Accent for DfT, 2015; n ≈ 11,500; P).** Other
  non-work (leisure etc.) **£5.12 an hour**, commute £11.21, in 2014 perceived prices. VTT "increasing with income ...
  in all mode/purpose segments except for bus and 'other PT' commuting". "Time use (i.e. the traveller's ability to do
  something else whilst travelling) ... had little or no effect". The income elasticity's size was not in the summary
  read (**GAP**: TAG A1.3 returned HTTP 410 today).
- No GB study prices household admin minutes (being on hold, reading a bill). The C31 frame is unchanged. Applying a
  travel-time value to admin time is an **A by analogy**. DfT's finding that time use barely moves VTT weakly
  supports it.

**Derived at real inputs (D):** the median rate of 8.53p a minute (2014 prices) scaled by the world's own income
ladder (`household_budget.MONTHLY_DISPOSABLE_INCOME_BY_DECILE`), at three income elasticities ε (A).

| Income decile | Income / median | p/min, ε = 0.2 | ε = 0.5 | ε = 1.0 |
|---|---|---|---|---|
| 1 | 0.36 | 6.9 | 5.1 | 3.0 |
| 3 | 0.67 | 7.9 | 7.0 | 5.7 |
| 5 | 0.95 | 8.4 | 8.3 | 8.1 |
| 8 | 1.43 | 9.2 | 10.2 | 12.2 |
| 10 | 2.64 | 10.4 | 13.9 | 22.5 |

**Hassle is not time × value of time (D).** At 8.5p a minute, an hour of switching is worth about £5. A household
three years on default forgoes about £300 a year by not switching (CMA 2018, Ofgem's nudge trial), and the control arm
moved at 2.6-4.5%. Taking the effort away moved 12-25 points of the book (Collective Switch). The barrier is therefore
about fifty times larger than the minutes priced at VTT. It is attention, trust and activation energy
(`simulation/activation_energy.py`), not the value of time. **The world must not calibrate the time weight from
switching inertia, nor derive inertia from the time weight.** Both errors would be easy to make, and each would make
one of them look validated.

### 1.6 Carbon (N6): who cares is graded, and what they would pay is a GAP

- **Concern (P).** DESNZ PAT, Summer 2025 (n = 3,531): 79% concerned about climate change, 37% very concerned;
  women 83% against men 75%; very concerned 48% with a degree against 30-32% without; "no clear age differences".
  Winter 2025: 77%, 33% very.
- **Stated willingness (D, framework page).** 28.5% would "pay slightly more for green energy investment" (CIM W3
  T134). Young +21.3 ± 6.7; £80k+ over under £16k +15.3 ± 9.3; distrust -15.9; behind on bills -1.7 ± 6.0 (none). This
  conflicts with DESNZ's "no clear age differences" on concern. The two items measure different things (willingness to
  pay against concern).
- **Money (S).** RAND (2011) derived £135-£333/tCO2 from GB water-bill stated choices worth £1.45-£2.97 a household a
  year, for about 0.01 t saved each. That is a stated, derived per-tonne figure, and stated figures overstate (§1.7).
  A UK contingent valuation of the 2050 net-zero target (attributed in search to Lawton, *Climate Change Economics*
  2023, not read) gives a mean of £37.57 and a median of £11.25 per household, with the period not confirmed.
- **Revealed: GAP.** No GB series shows households paying a premium for a lower-carbon tariff over 2016-2025. Most
  "green" tariffs carried no separate premium, and this was not measured here.
- **The world already holds a carbon stance.** `population_draw.Cohort.green_stance` (engaged 0.30, neutral 0.45,
  disengaged 0.25, hidden truth only, `docs/design/segmentation_curriculum_v1.json`). Its 30% "engaged" agrees with
  CIM's 28.5% stated willingness and sits below DESNZ's 37% very concerned (D, a consistency check, not a re-source).

### 1.7 How far a stated contrast is trusted

Stated willingness overstates take-up by an offset of 28-36 points, not by a multiplier. A contrast between groups
survives into behaviour at about a fifth (age) to a half (arrears) of its stated size (stated-revealed page §1, §3).
A weight is a preference, not an action, so its shrink lies between that and none: **stated latent correlations below
are used at ×0.5, range ×0.2 to ×1.0 (A).**

---

## 2. Latent correlations derived from published shares (D, then shrunk: A)

These assume a bivariate normal between an ordered group split and a binary stated item, fitted by ML to the
published group shares and rates (`/tmp` probe, pure Python; inputs are the tables cited). Where only the two end
bands are published, the middle bands are interpolated linearly, so that row is A.

| Stated item | Against | Latent ρ (stated) | Used for the weight (×0.5; range ×0.2-1.0) |
|---|---|---|---|
| Worried about falling behind (CIM T160) | bill difficulty: none, struggling, behind | **+0.50** | certainty vs precarity +0.25 (+0.10 to +0.50) |
| same | age, young to old (ends only, A) | -0.28 | certainty vs age -0.14 (-0.06 to -0.28) |
| same | income, 6 bands (ends only, A) | -0.08 | certainty vs income -0.04 (0 to -0.08) |
| Cites control (A15) | DD vs SC | +0.22 | control vs SC +0.11 (+0.04 to +0.22) |
| Thin buffer under £1k (WAS r8) | income quintile | -0.42 | structural (§4): enters through `savings_buffer`, not as a taste |
| same | age band | -0.22 | structural, as above |
| Pay more for green (T134) | age (ends only, A) | -0.20 | carbon vs age -0.10 (0 to -0.20; DESNZ says none) |
| same | income (ends only, A) | +0.12 | carbon vs income +0.06 (0 to +0.12) |

---

## 3. The utility's unit, decided: compensating variation in household-valued £, with the rank beside it as a guard

**Corrected 10 Dec, by the director's ruling (§9):** the currency is utility, not household-valued £. The floor-first
rule, the vector, the rank and the verdict rule below stand. hv£ survives only as a labelled money-metric view.

**The form.** For household h, U_h = −cost_h + Σ_k v_hk · x_hk over k ∈ {cash flow, certainty, control, time,
carbon}. Here x is the need in its own unit (§0.1), signed so that more is better, and v_hk is h's own MRS in £ per
unit (§0.2 W-a). The gain from an arm is ΔU_h, which is h's **compensating variation (CV)**: the money h itself would
give up to keep the change. It is published as **"household-valued £" (hv£), never "£"**.

**Why CV, and not the rank fallback.**
1. **The rank does not escape the weak evidence.** The seat proposal offered a per-household rank (the share better
   off by its own utility) because it "needs no common scale". That is true between households. Within a household,
   though, the sign of ΔU_h depends on the same relative weights as the CV. A household that saves £20 and gains
   £20 of downside surprise is better off only if θ_h < 1. **Corrected beside the claim:** the rank removes the
   between-household scale problem and none of the within-household weight problem. The weakness the K8 page was
   asked to test (certainty and carbon scales) bites the rank exactly as hard.
2. **The between-household scale is the household's own pound.** M3 forbids a rate "the company or the scorer
   chooses". In hv£, each household's exchange rate is its own, drawn in the world as ground truth. Neither the
   company nor the scorer sees or sets it.
3. **The rank throws away size.** An arm that helps 5% of households by £300 and costs 60% of them £2 has a majority
   worse off and a large mean gain. The director needs both numbers.

**What is published beside it, every time.**
- (a) the floor result first (below);
- (b) the vector in its own units;
- (c) the rank: the shares with ΔU > 0, = 0 and < 0;
- (d) mean CV in hv£, with its **transfer component** (the part that is only the bill moving against the supplier's
  margin; M2);
- (e) the same mean **reweighted equally across precarity bands**, so the income effect on willingness to pay is
  visible (seat proposal). HM Treasury's Green Book welfare weights (elasticity of marginal utility 1.3) are a
  published alternative, and are not chosen here because they impose a government rate;
- (f) **every one of (c)-(e) under each sweep world** (§4.3).

**The verdict rule (fail closed).** "Better" requires the mean CV and the majority share to keep their sign in every
sweep world. Otherwise the published verdict is "we cannot tell", naming the weight whose sweep flipped it.

**The floor first, lexicographically.** Before any utility is computed, each household on each arm is checked for a
floor breach that the baseline arm does not have: under-heating below the floor
(`heating_behaviour_comfort_and_health_floors_2026-10-25.md`; `simulation/self_rationing.py`), self-disconnection, or
a supply cut. A household with a new breach gets no CV. It is counted and published as a breach, and an arm with any
new breach cannot be "better" whatever its utility ("no gain in any need, and no gain in utility, justifies a
breach").

**Escalation candidate (for the seat, not decided here).** The framing note's unit table says time takes "any £
conversion" as a forbidden unit (ruled 12 Oct, decision 3). This page reads the 14 Nov M3 amendment as permitting a
household-own rate inside the utility, while the vector keeps minutes. That reading touches canon intent. The seat
should carry it to `for_the_director` with this recommendation: keep minutes in the vector, allow hv£ only inside the
utility, and never put a time-in-£ figure on its own.

---

## 4. The distributions the world will draw from

### 4.1 Structure (one rule for every weight)

v_hk = s_k × g_k(z_hk) (+ a structural term where stated).
- **z_hk** is a standard normal drawn per household from a Gaussian copula on the named attributes (§4.2) and an
  independent residual. Residual correlation between weights: **0 (A)**, so any link between needs runs only through
  the shared attributes.
- **g_k** is the family, normalised to median 1 among households with a positive weight.
- **s_k** is the population scale in £ per unit: P/A where published, **None plus a sweep** where it is a GAP.
- Weights are world truth. They go in a new world-side module beside `simulation/household_budget.py`, on its own
  substream keyed by `customer_id` (C-S2 discipline), and never cross `company/interfaces/sim_interface.py`. They
  enter **scoring only** at first (**superseded 10 Dec, §9: the weights must drive behaviour**). Behaviour (switching, payment method, fix uptake) stays on its current parameters
  until a later one-variable change couples them (R5; two changes in one run cannot be attributed).

### 4.2 Per weight

| Weight (unit) | Family g | Scale s (grade) | Draw notes |
|---|---|---|---|
| **N1 cost** (£/£) | constant 1 | 1 (definition) | numeraire |
| **N2 cash flow** (£ per £-month of liquidity drawn) | **structural, no taste term** | per £-month: deposit rate/12 if `savings_buffer` covers the draw; 39.9%-EAR-equivalent (0.0284) if it does not and the year is ≥ 2020; payday-cap-equivalent (0.24) if `is_structurally_negative` or the margin is below zero (A on which household uses which source, with P rates) | before Apr 2020 the thin-household rate is a GAP (fee-based overdrafts, ">10%/day equivalent"); deposit rate from Bank Rate path (P series, read at build); a missed-DD fee per event is a GAP-4 `None`, not a zero |
| **N3 certainty** θ (£ per £ of downside surprise) | lognormal on the positive part; share with θ = 0: **GAP**, swept {0.2, 0.5} | **None** (GAP-6). Sweep s ∈ {0, 0.5, 1.8} (A: 0 = no weight; 1.8 = a 10% premium against all-years S; §1.3) | σ_log: GAP, swept {0.5, 1.0} |
| **N4 control** (£ per control-year) | zero-inflated lognormal; P(v > 0) **0.30 (A, 0.25-0.41)**, from 26-41% citing control by method, with the stated level shrunk | **None** for the positive part's median; sweep {£0, £50, £135}/yr. A **revealed floor**: the top ~1.9% of households (knowing SC payers) carry v ≥ £135 (D) in every sweep | σ_log: GAP, swept {0.5, 1.0} |
| **N5 time** (£ per household minute, same for T1-T4) | lognormal | median **8.53p/min in 2014 prices** (P), uprated by the world's `_AWE_FACTOR` path to each year; × (income/median)^ε, ε **0.5 (A, 0.2-1.0)** | taste σ_log beyond income: GAP, swept {0, 0.8}; per-class multipliers (T3 recovery above T4): GAP, carried as 1 with its reason |
| **N6 carbon** (£ per kg CO2 saved) | zero-inflated lognormal; v > 0 only for `green_stance == "engaged"` (0.30), v = 0 for `disengaged`; `neutral` swept {0, 0.25 × engaged median} (A) | **None**; sweep {0, 0.135 £/kg} (0 to RAND's stated £135/t lower end; S, and stated, so an upper-biased anchor) | ordering within "engaged" from the copula below |

### 4.3 Correlation with the world's named attributes (Spearman on z, A unless marked)

| Attribute (exact field) | N2 cash flow | N3 certainty | N4 control | N5 time | N6 carbon |
|---|---|---|---|---|---|
| Income: `household_budget.HouseholdBudget.income_decile`, `.monthly_disposable_income` | structural, via `savings_buffer` (WAS: thin buffer ρ -0.42, D) | **-0.04** (0 to -0.08) | **0** (D flat: 28.2% against 30.1%) | via ε, not z (P direction) | **+0.06** (0 to +0.12) |
| Precarity: `household.Household.income_stress` (LOW/MODERATE/HIGH), `HouseholdBudget.discretionary_margin_monthly`, `.savings_buffer`, `.is_structurally_negative`; `vulnerability_state.VulnerabilityState.financially_vulnerable` | structural (sets the liquidity source) | **+0.25** (+0.10 to +0.50) | **0** (not stable across waves, D) | 0 (no evidence) | **0** (D: -1.7 ± 6.0) |
| Engagement: `household_segments.engagement_propensity_for_customer` (uniform), `engagement_level_for_customer` | 0 | 0 (no evidence) | 0 | **0, and must stay 0** (§1.5) | 0 (no evidence) |
| Age band: **no such field in the world.** Nearest: `household_physical_layer.PhysicalLayer.pensioner_present`, `.children_count` (from `dwelling_records.composition_cuts_for`) | structural, via buffer | pensioner **-0.14** (-0.06 to -0.28) | pensioner **+0.05** (0 to +0.10) | 0 | pensioner **-0.10** (0 to -0.20) |
| Payment method: `household_segments.payment_channel_for_customer` (DIRECT_DEBIT / STANDARD_CREDIT / PREPAYMENT), `pays_a_level_direct_debit` | PREPAYMENT and SC carry no supplier-held credit, which is structural | PREPAYMENT **+** (75.5% worry against 55.2%; size A, +0.10, 0 to +0.20) | SC **+0.11** (+0.04 to +0.22); PREPAYMENT chosen +, imposed 0 (the split is GAP-8) | 0 | 0 |
| Other: `population_draw.Cohort.tenure`, `.nssec`, `.green_stance`, `.channel_pref` | renting via buffer (structural) | renters + (DESNZ 27% against 13% very worried; folded into precarity, no separate term) | none | `channel_pref == "assisted"` no evidence: 0 | `green_stance` sets zero-inflation (above); `nssec` as education proxy +, not drawn (GAP) |

**On payment method, a direction of cause that the draw gets backwards on purpose.** In reality a control weight
partly causes the payment method. The world draws the method today (`payment_channel_for_customer`) and the weight
afterwards, correlated with it. That reproduces the observable association without rewiring method choice, which is a
behaviour change and so a later, separate step.

### 4.4 Sweep worlds

There are three GAP scales (certainty, control, carbon) and two GAP dispersions (certainty, time) with the sweep
values above. The value run reads the **centre** (certainty 0.5, control £50, carbon 0, time σ 0) and the **corners**
of the three scales (2³ = 8 worlds) on the level-matched pair only (as Rule 5's sensitivity reads 84/86/88). The verdict
rule in §3 applies across all nine.

### 4.5 Three things this page left open, and what the build reads for them (added 9 Dec, after the build)

When `simulation/household_need_weights.py` was built, three gaps in this page itself came to light. The build fills
each one as shown below, graded A. Each stays a GAP until evidence replaces it.

1. **Carbon's dispersion.** §4.2 gave no σ_log for the engaged households' carbon weight. The build sweeps
   {0.5, 1.0}, the same range as certainty and control. Nothing published sets it.
2. **No centre for the swept dispersions and shares.** The page did not give one for the certainty zero share
   {0.2, 0.5}, the σ_log of certainty, control and carbon {0.5, 1.0}, or the neutral-stance carbon share {0, 0.25}.
   - The nine verdict worlds read the **midpoint** of each: 0.35, 0.75 and 0.125.
   - `extended_sweep_worlds()` reads both ends.
   - A verdict that holds on the nine but flips at an end is published as such, and never as settled.
3. **"Savings cover the draw".** §4.2 says the household uses its own savings when they cover the draw. But the size
   of the draw is not known when the weight is read. The build stands in the WAS thin-buffer line: under £1,000
   liquid, the household uses an overdraft or a payday loan (§1.2). This is a named simplification, and the proper
   form is for the scorer to carry each draw's size.

At the centre world, the build's 3,000-household draw reproduces this page's targets within sampling noise:
- certainty: zero share 0.34 against 0.35, positive median 0.49 against 0.5;
- control: positive share 0.31 against 0.30, median £52 against £50;
- carbon: the engaged median in the high corner is 0.133 against 0.135;
- every latent Spearman sign in §4.3 holds.

---

## 5. Published, GAP, and what the design chooses and why

| Item | Status | Design choice and reason |
|---|---|---|
| Cost as numeraire | definition | needed for a CV; it is not a claim that cost matters equally to all, which §3(e) shows |
| Cash-flow rate from the liquidity source | **P rates, A mapping** | strong logic: the value of not drawing £1 for a month is what drawing it costs. A taste term would be invented |
| Cash-flow event cost (missed DD fee) | GAP-4 | `None` with reason; counted, not priced |
| Certainty £ scale | **GAP-6** (no GB energy WTP; Which? broadband ≤ 10%; 2021 bound < 23%; θ unidentified without beliefs) | swept 0-1.8; verdict must survive the sweep |
| Certainty direction | **D** (worry +0.50 with bill difficulty, stated) | shrunk ×0.5 |
| Control share and tail | **D** (26-41% cite; ~1.9% pay ≥ £135 knowingly) | zero-inflated; the tail is a floor in every sweep |
| Control median £ | GAP | swept £0-135 |
| Device control | **P** (£1.64/month WTA, SD 1.26) | a separate need; not drawn until a product asks to control devices |
| Time rate | **P** for travel time (£5.12/h, 2014); **A** that admin time is valued alike | anchors the only money scale on time; elasticity A 0.2-1.0 |
| Time per class (T3 above T4) | GAP | multiplier 1, with its reason, never silently |
| Carbon who-cares | **P/D** (79%/37%; 28.5%), matching `green_stance` | keyed on the existing hidden `green_stance`, so the world keeps one carbon attitude, not two |
| Carbon £/kg | GAP (stated only; RAND derived £135-333/t, S) | swept 0 to 0.135 £/kg |
| Age | the world has **no age band** | pensioner_present as the proxy until one exists |
| Residual correlation between weights | GAP | 0 (A), stated, so the copula carries only evidenced links |
| Weights driving behaviour | not yet | scoring only first; coupling is a later one-variable change |

---

## 6. What a real supplier could observe that would reveal each weight (for discovery, later)

The weights are hidden. A supplier sees only its own records and what it randomises. Inertia confounds every passive
observation (`willingness_to_pay_for_service_...` §4), so **each weight is identifiable only from a response to an
offer that varied**, not from staying.

| Weight | Observables (supplier's own records) | What identifies it |
|---|---|---|
| Cash flow | failed DD then success days later; DD-date-change requests; small, frequent PPM top-ups; emergency-credit use; payment-plan requests; refund-of-credit requests | uptake of a payday-aligned DD date or a smaller-more-often schedule, offered at random |
| Certainty | fix uptake and term chosen against the fix-default spread; contact or complaint after a DD change; uptake of a capped or level plan | a randomised fix-price spread at renewal (the cleanest; §1.3 point 3); response to advance notice of a change |
| Control | payment method kept despite the SC premium; DD amount-change refusals; DD cancellation after a supplier increase; chosen PPM (no debt) | an offered "you set the DD" option, priced at random against the default |
| Time | channel (app, web, phone); call abandonment; meter-read submission; assisted against self-serve completion; auto-rollover against active choice | uptake of a lower-effort route at a price difference |
| Carbon | green-tariff uptake at a premium; low-carbon assets (smart export, EV and heat-pump tariffs); response to carbon framing against price framing of the same offer | a randomised green premium; framing A/B |
| Device control (separate) | automation opt-in, override use | compensation offered at random for supplier control |

Most of the attributes the weights correlate with are visible to the supplier (payment method, arrears, contact).
Income and age are not, unless the customer gives them. That is consistent with the precarity page's §5.4.

---

## 7. Corrections beside the claim, on other pages

- **Seat proposal (13 Nov), "fallback ... per-household rank ... needs no common scale".** True between households, but
  it still needs the within-household weights, so it is not a fallback against weak weight evidence (§3.1).
- **`willingness_to_pay_for_service_...` §5: "The household's hidden weights (time, peace of mind, cost, carbon)".**
  Canon M3 names six: cash flow is separate from cost, and peace of mind is two (certainty and control).
- **`segmentation_curriculum_v1.json` `green_stance` basis ("DESNZ ... climate-concern ... discounted").** Its 30%
  engaged is consistent with CIM's 28.5% stated green willingness (D). DESNZ's own split by age finds "no clear age
  differences", while CIM's green item has a 21-point age gap. The two items differ, so this is not a correction to
  the value, but the basis should cite both.
- **Framework note §2.3 / GAP-6.** It still stands for energy. The nearest GB figure is Which? broadband (2023,
  ≤ 10% of bill), now on file here.

## 8. GAPs (each carried as `None` with its reason, or as a swept range)

1. GAP-6: GB WTP for energy price certainty (θ scale); and households' beliefs about price volatility, which θ needs.
2. Share of households with zero certainty weight; θ dispersion.
3. The fixed share against the above-default fix spread of late 2026 (the first revealed certainty price since 2021).
4. Control: the positive-part median £; chosen against imposed PPM (GAP-8); whether knowing SC payers stay for
   control or from inertia.
5. Time: the cross-sectional income elasticity of non-work VTT (TAG A1.3 unread, HTTP 410); taste dispersion; whether
   admin minutes are valued like travel minutes; per-class multipliers T1-T4; minutes per event (C31).
6. Carbon: any revealed GB £ per kg; the period of the net-zero CV figure; the `neutral` stance's weight.
7. Cash flow: GAP-3 (pay frequency); GAP-4 (missed-DD bank charge); the thin-household rate before April 2020; the
   early-exit rate from fixes (used as an A in §1.3).
8. Age: no age band in the world; the reference person's age is needed for the age correlations to be drawn as
   evidenced rather than through `pensioner_present`.
9. Residual correlation between the weights (set to 0).
10. Forward validation of any of the above against a supplier record (GAP-SR2 and GAP-SG1 stand).

## 9. Added 10 Dec: the director's ruling, and the four evidence strands it asked for

**The ruling** (chat, 10 Dec 15:23 GMT, quoted in full in
`docs/staging/advisor/done/DIRECTOR_RULING_UTILITY_NOT_MONEY_IS_THE_COMMON_CURRENCY_AND_THE_HIDDEN_WEIGHTS_MUST_DRIVE_BEHAVIOUR_2026-12-10.md`):
"I don't know if money is the right currency. Maybe it's just utility ... if this is hidden, it must affect behavior
... some of it is just a bit random, that you can't see. But maybe you can discover from behavior, from A/B testing,
from observed behavior, even from just asking ... people will always say price ... even if that's not really how they
behave."

**What it overturns on this page, corrected beside each claim:**
- §3's unit. Household-valued £ is no longer the currency. Utility is, and a £ figure is at most a derived
  money-metric view, labelled as such. §3's floor-first rule, the vector beside the utility, and the verdict rule all
  stand.
- §4.1's "scoring only at first". A weight that changes nothing the household does is decoration. The weights must
  drive behaviour. One-variable coupling (R5) still holds, as the order of the build, not as a reason to leave the
  weights out of behaviour.
- §1.5's DfT anchor. It does not set a money rate for time. DfT's finding that value of time rises with income stays
  as evidence of the *gradient*, nothing more.

The design that follows from the ruling is `docs/design/HOUSEHOLD_UTILITY_DRIVES_BEHAVIOUR_DESIGN_2026-12-10.md`.
Nothing is built until the director answers (G9).

### 9.1 Conjoint and discrete-choice evidence: part-worths and latent classes

| Study | Where, n | What it gives | Grade |
|---|---|---|---|
| Ofgem and BMG, *Understanding Consumers' Energy Tariff Choices* (fieldwork 2024) | GB, 3,235 | Importances: savings 41%, service rating 32%, exit fee 22%, tariff type 5% (W-b, so not weights; §0.2). One MRS: a £38 cut in savings equals a £50 rise in exit fee. 17% weight exit fees above savings. Savings importance is flat across financial-vulnerability groups (42% against 41%) | P (§1.1, §1.3) |
| Richter and Pollitt (2018) | GB 2015, 1,892 | Mixed logit in WTP space: continuous heterogeneity, with 73% of the variation in the certainty-like term between people (§1.3) | P |
| Ndebele, Marsh and Scarpa (2019), *Energy Economics* 83, 88-103 | New Zealand, 224 bill payers, 2,688 choices | **Three latent classes.** 40% bill-focused, with a status-quo effect: they switch only for at least NZ$125 a year. 46% value every attribute including renewables, show no status-quo effect, and dislike entrants from other sectors (about NZ$135 a year needed to win half of them). 14% captive and loyal: no realistic saving moves them | S (abstract and thesis summary, read via search; full paper not read) |
| Ofgem/Ipsos Consumer Survey 2021, six segments (sister page `segmentation_and_how_well_it_predicts_engagement_ofgem_2021_2026-11-02.md`) | GB | Not a choice model. Three engagement tiers: about 80% engaged (41% of households), about 58% (39%), about 40% (20%) | P shares, D rates |

**Reading (D across studies, A for GB).** The same three tiers recur in two unrelated instruments: a large
bill-driven but inert group, a large multi-attribute group, and a captive fifth or less (14% in NZ; 20% in Ofgem's
lowest tier). That supports drawing preference *heterogeneity* as a mixture of a few types plus continuous
dispersion, rather than one lognormal per weight. It does not give GB class shares.

**Rules carried from §0.2.** A class share can set the mixture. A part-worth is usable only as a ratio inside its own
study (an MRS). An importance is never a weight.

- **GAP-C1:** a GB latent-class DCE on tariff choice that reports class shares and part-worths for price, contract
  length, green content, service and switching effort. Not found this pass. The 2024 Ofgem/BMG technical annex may
  report heterogeneity, and it was not read.
- **GAP-C2:** switching effort priced as an attribute in any GB DCE. §1.5 shows the switching barrier is about fifty
  times the minutes valued at a travel-time rate, so this part-worth is the one that matters most and is missing.

### 9.2 How attitudes correlate with who the household is

**Green and climate.**
- DESNZ PAT, Summer 2025 (§1.6): concern is higher for women (+8 points) and with a degree (very concerned 48%
  against 30-32%), with "no clear age differences" (P).
- British Social Attitudes: education and party identification are strongly related to stated concern (Johnston and
  Deeming 2016, on BSA). Scepticism fell between 2011 and 2019, faster among the more educated, and about 9% of
  over-70s did not believe climate change was happening (WISERD on BSA 2011-19) (S; the source tables were not read).
- CIM's green-willingness item has a 21-point age gap (§1.6). Concern and willingness to pay are different items.
- **GAP-A1:** party-level figures in a table this pass could read. The world also has **no political field**, so a
  politics correlation has nothing to attach to. The proposal is to carry it only through education (proxy
  `Cohort.nssec`) and the residual.

**Haggling.**
- Which? (2017, n = 2,000): 42% had not haggled with *any* service provider in the past 12 months, so about 58% had
  haggled with at least one (S, press report). GoCompare: 38% haggling on bills (S, commercial PR, date not read).
- Citizens Advice, *Hidden deals* (telecoms): haggling is harder for people with mental-health problems. This gives
  a direction only (S).
- **GAP-A2:** the share of GB households that haggle with their *energy* supplier, and the success rate.
- **GAP-A3:** haggling by age, income or education.
- Two pages already record the Which?/Citizens Advice energy-haggling guidance as not retrieved
  (`a_save_offer_against_the_switching_rules_and_the_seam.md`; `how_a_supplier_prices_a_share_...` §6). That still
  stands.

**Engagement and attention to detail.**
- Ofgem 2021: one confidence question alone spans 44% to 74% engaged (sister page, P/D).
- Ofgem Consumer Engagement Survey 2018, reasons for not switching: 35% inertia or satisfied, 25% "too much hassle",
  22% "wouldn't save enough" (S via search; not re-read).
- **GAP-A4:** a GB measure of attention to detail (reading bills or terms) by demographic.
- **Note:** the world's `engagement_propensity_for_customer` is uniform and correlated with nothing (§4.3). That is
  honest about the gap, and the ruling's "might have correlations with age or education" is not yet evidenced for it.
  **Corrected beside the claim (10 Dec, evening):** it is evidenced. Ofgem's Consumer Engagement Survey 2019 (Ipsos MORI,
  n = 4,001) finds the unengaged older (34% aged 65+ against 24% of the engaged) and more C2DE (52% against 36%). A
  second, blind pass read it: `how_gb_households_weigh_their_needs_second_pass_2026-12-10.md` §9.5. The uniform
  field is therefore a fidelity defect, not only a gap (design §9 row 2).

**What the design takes from this.** The attitudinal component carries a correlation only where a published
direction exists: education (as `nssec`) and sex for green, education for engagement. It carries none for haggling,
because GAP-A3 holds. Every other correlation is 0 with its GAP named.

### 9.3 The stated-versus-revealed gap

- **Already on file** (sister page `stated_against_revealed_preference_and_defaults_2026-11-02.md`):
  - a stated uptake overstates actual uptake by an *offset* of 28-36 points, not a multiplier (Nicolson et al. 2018);
  - a contrast between groups survives into behaviour at about a fifth (age) to a half (arrears) of its stated size;
  - intention explains 27% of the variance in behaviour (Armitage and Conner 2001).
- **Green tariffs (S/P).**
  - Around 2001, US market research found large pluralities stating willingness to pay for renewables. The best
    utility green-pricing programmes enrolled 3-4% of customers, and one more than 7% (NREL 29831).
  - In 2022 the top programme (Portland General Electric) reached 28.5%, after two decades of marketing (NREL top-10
    list, residential only per its own caveat). Across US areas, higher stated WTP goes with higher participation
    (OSTI 1604615).
  - So the *level* is overstated and the *ranking* partly survives.
- **Hypothetical bias, general (S).**
  - Hypothetical valuations are commonly read as overstating by a factor of two to three (Murphy et al. 2005,
    28 studies; results sensitive to specification).
  - Carson et al. (1996) report a correlation of 0.89 between hypothetical and actual values *across studies*. That
    is an upper bound on how well a household's statement ranks its own weight, not an estimate of it.
- **"People will always say price" (D from P).**
  - Savings carry 41% importance in Ofgem/BMG and are flat across groups.
  - Yet in 2017-2020, when the fix was both cheaper and certain, about half of households stayed on the default
    (§1.3). The stated priority on price does not show in the behaviour of half the market.
  - A survey answer of "price" therefore carries little information about which households act on price.
- **GAP-S1:** a GB study that pairs a household's stated priority with *its own* later tariff behaviour (a G2-type
  measure for energy weights). Without it, the say-do correlation the world draws is A, bounded by the 0.2-0.5
  contrast survival above and Carson's 0.89.

### 9.4 What published A/B tests in GB retail energy have revealed

| Trial | Design | Result | What it reveals about weights |
|---|---|---|---|
| Ofgem CMOL (Jun-Aug 2017) | three-arm RCT, n = 137,876, two suppliers | 30-day switching: control 1%, Ofgem-branded letter 2.4%, supplier-branded 3.4% (P) | The messenger moves behaviour more than the saving shown: trust and attention, not a need weight |
| Ofgem Collective Switch (2018-19) | five RCTs on disengaged customers | Trial 2: 2.6% to 22.4% (P; sister page `the_gb_natural_experiments_...` §1) | Removing effort moves an order of magnitude more than information: the switching barrier is effort and activation, not price weight (§1.5) |
| Octopus Saving Sessions (winter 2022-23) | randomised encouragement, 2.6 million customers; Bernard, Metcalfe and Schein (NBER w35485; two authors are Octopus employees) | About 10% demand cut across those invited, about 40% among those who opted in (LATE). Shorter notice cut the response by 25% (S, abstract and summary) | Response to a paid, varied offer, with notice acting like a time and control cost. The only GB supplier-side experiment on record with a per-household response |

- **GAP-T1:** no published GB supplier A/B test varies the *price* of a fix, a green premium, a DD-date option or a
  self-set DD amount. Those are exactly the experiments §6 names as identifying the weights. The record does not
  hold them, so in the world they have to be run by the supplier and answered by the world. They cannot be
  calibrated to a published result.
- **What all three trials share:** the response to an offer that *varied* is what identified anything (§6). Passive
  observation is confounded by inertia every time.

### 9.5 New GAPs (added to §8)

11. GAP-C1, GAP-C2: GB latent-class shares and part-worths; switching effort's part-worth.
12. GAP-A1 to GAP-A4: party figures and the world's missing political field; energy haggling share and its
    correlates; attention to detail.
13. GAP-S1: a same-household stated-against-revealed measure for energy weights.
14. GAP-T1: GB supplier A/B tests on the prices that identify the weights.
15. The split of a weight's variance into structural, attitudinal and noise parts. No source decomposes it. The
    nearest figure is Richter and Pollitt's 73% between-person share, which is the whole heterogeneity, not its
    parts.

## Sources

- Ofgem and BMG, *Understanding Consumers' Energy Tariff Choices: Summary of Findings*, fieldwork 29 Mar-9 Apr 2024,
  published Jul 2025, https://www.ofgem.gov.uk/sites/default/files/2025-07/understanding-consumers-energy-tariff-choices-%20research-report-2024.pdf
  (SHA-256 `7b6a0706c8fd16d7ef0ffc22ab811cff1094c8f8cf173136ac155ed8071dc503`), Tables 1-4 and the exit-fee section.
- Ofgem, Retail Market Indicators, "Retail price comparison by company and tariff type: Domestic (GB)", data in
  https://app.everviz.com/embed/g53GfRDaf (re-fetched 2026-12-09, monthly to Oct 2026).
- Ofgem, energy price cap summaries, Jul-Sep 2025 to Jan-Mar 2026 (SC £135-136 above DD), https://www.ofgem.gov.uk/energy-price-caps.
- DESNZ Public Attitudes Tracker, Summer 2025: Energy bills and tariffs; Net Zero and climate change;
  https://www.gov.uk/government/statistics/desnz-public-attitudes-tracker-summer-2025.
- Richter, L.-L. and Pollitt, M. (2018), Which smart electricity service contracts will consumers accept?, *Energy
  Economics* 72, 436-450; working paper EPRG 1616, https://www.jbs.cam.ac.uk/wp-content/uploads/2023/12/eprg-wp1616.pdf
  (SHA-256 `b0cef50a…980e`), Table 3.
- Arup, ITS Leeds and Accent for DfT (2015), *Provision of market research for value of travel time savings and
  reliability: Non-Technical Summary*, https://assets.publishing.service.gov.uk/media/5a80bdeced915d74e62302f2/vtts-phase-2-report-non-technical-summary-issue-august-2015.pdf
  (SHA-256 `f723fc4c…eee`), Executive Summary table and §3.1.
- Which?, *The benefit of certainty* (2023), https://www.which.co.uk/policy-and-insight/article/the-benefit-of-certainty-aHY6o3e7Zx0v.
- FCA PS19/16 (overdraft pricing) and EP23/1 (evaluation); FCA high-cost credit review (payday cap 0.8% a day),
  https://www.fca.org.uk/firms/high-cost-credit-consumer-credit/high-cost-credit-review.
- RAND OP312 (2011), *Paying for carbon emissions reduction*, https://www.rand.org/pubs/occasional_papers/OP312.html (S, via search summary; not read in full).
- Burlinson, Giulietti, Waterson and Ajayi, CAGE WP 727 (2024, rev. 2025): read and set aside. It measures the
  consumption response to being moved off a fix, not a value of certainty.
- Sister pages as named at the top; CIM Waves 3-6 and WAS/Understanding Society aggregates as graded there.
- Ndebele, T., Marsh, D. and Scarpa, R. (2019), Consumer switching in retail electricity markets: is price all that
  matters?, *Energy Economics* 83, 88-103; abstract via https://econpapers.repec.org/RePEc:eee:eneeco:v:83:y:2019:i:c:p:88-103 (S).
- Ofgem (2017), Cheaper Market Offers Letter trial report, https://www.ofgem.gov.uk/sites/default/files/docs/cmol_report_0.pdf (P, via search).
- Ofgem (2019), Collective Switch trials final report, https://www.ofgem.gov.uk/system/files/docs/2019/09/collective_switch_trials_final_report_final.pdf.
- Bernard, Metcalfe and Schein, NBER w35485, https://www.nber.org/system/files/working_papers/w35485/w35485.pdf (S, abstract).
- NREL (2001) report 29831, https://webarchive.library.unt.edu/web/20130216234727/http://www.nrel.gov/docs/fy01osti/29831.pdf;
  NREL green pricing top-10 2022, https://nrel.gov/analysis/assets/pdfs/green-pricing-top-10-2022-data-plus-archives.pdf;
  OSTI 1604615, https://www.osti.gov/biblio/1604615 (S/P via search).
- Murphy, Allen, Stevens and Weatherhead (2005), A meta-analysis of hypothetical bias in stated preference valuation,
  *Environmental and Resource Economics* 30; Carson et al. (1996), *Land Economics* 72 (S, as cited in the green-electricity CV literature).
- Johnston and Deeming (2016), British political values and attitudes to climate change, *Policy and Politics*,
  https://strathprints.strath.ac.uk/56462/1/Johnston_Deeming_PP_2016_British_political_values_attitudes_to_climate_change.pdf;
  WISERD on BSA 2011-19, https://wiserd.ac.uk/?p=27503 (S).
- Which? (2017) loyalty and haggling survey, reported at https://www.pressreader.com/uk/daily-mail/20171214/281848643950037;
  GoCompare, https://gocompare-newsroom.prgloo.com/news/38-percent-of-brits-are-haggling-on-their-bills-new-research-suggests;
  Citizens Advice, *Hidden deals*, https://citizensadvice.org.uk/policy/publications/hidden-deals-haggling-and-mental-health-in-the-telecoms-market (S).
- Ofgem Consumer Engagement Survey 2018, https://www.ofgem.gov.uk/system/files/docs/2018/10/consumer_engagement_survey_2018_report_0.pdf (S via search).

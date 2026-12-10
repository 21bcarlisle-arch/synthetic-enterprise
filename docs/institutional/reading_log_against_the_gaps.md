# Reading log, part two: published research against our gaps

The second part of `reading_log.md`. Part one covers how Poesys is built. This part covers the
domain: each open GAP is treated as a search question, and the candidates and verdicts are kept
against it. Detailed findings go on the knowledge page that uses them. Themed syntheses become
knowledge-layer pages. This file holds the lists, the verdicts and the absences.

Set up on the director's two steers of 11 Nov
(`docs/staging/advisor/done/DIRECTOR_STEER_GAP_DRIVEN_LITERATURE_SEARCH_AT_TWO_DEPTHS_2026-11-11.md`,
`docs/staging/advisor/done/DIRECTOR_STEER_RECORD_WHERE_RESEARCH_IS_ABSENT_AND_SEARCH_BEYOND_THE_UK_2026-11-11.md`).

## How a gap is worked

**Depth.** There are two, following the director's distinction:
- **Detailed** applies to a gap that sets a constant, a mode share or a world response. The top two or
  three papers are read in full, and their findings, ranges and caveats go on the knowledge page.
- **Aggregated** applies to a theme that only informs our thinking. It is read at abstract level and
  summarised as one short synthesis per theme. An aggregated synthesis says "abstract-level" at the
  top and never sets a constant.

**Just in time.** Candidates are listed for every gap now, because listing is cheap. A gap is read
when its build comes up.

**Evidence grade, by study type and never by citations.** From strongest to weakest:
meta-analysis or randomised trial (RCT), then large observational study (OBS), then modelling
(MOD), then review or opinion (REV / OP). A narrative review is graded REV. A systematic review is
graded as the strongest type it pools.

**Transferability, graded apart from evidence.** Every non-UK source gets a note:
- **P, physics** (yield, heat loss, battery and EV behaviour): transfers fully once climate and stock
  are adjusted for.
- **B, behaviour** (adoption, price response, effort tolerance): transfers partly. Say what differs:
  market design, regulation, climate, housing, income or culture.
- **R, rules, prices, market structure:** UK-specific. A foreign source is an analogue only.

**A non-UK source never sets a GB value** unless its transferability note and the stated adjustment
are given beside it.

**An absence is a finding.** When a search finds little or nothing, the result is recorded as a
finding, not as a failed search. It says what was searched, where, what came closest and why that
falls short (wrong country, period or population; a model rather than evidence; or nothing). This
confirms the gap so the code can carry it as a ranged `None` (K2). It marks where the practitioner
is the only source (K4). And it shows where Poesys could add something nobody has published (M4).

**Where the search runs.** UK sources are searched first: CREDS, UKERC (including its systematic
reviews), SERL, the Energy Systems Catapult, Behavioural Insights Team trials, Ofgem and Citizens
Advice. UK first is where the search starts, not a limit on it. For the scholarly side we use
OpenAlex (`api.openalex.org/works`, which needs no key). We run each query twice: once restricted to
UK-affiliated authors (`authorships.countries:GB`) and once unrestricted, both from 2012 onwards.
Semantic Scholar refused unkeyed requests on 11 Nov (HTTP 429), so it is not used yet. The fetched
lists are documentation only and are never a runtime input (W6).

**Limits of a candidate list.** OpenAlex does not index most grey literature: SERL reports, Ofgem
consumer surveys, Catapult trial reports and BIT write-ups. Until those UK seeds have been searched
directly, any absence below is **provisional**.

## First in line (11 Nov): operating modes, adoption and hassle, carbon definitions

The verdict codes are LISTED (not yet read), ABSTRACT (read at abstract level; claims are
abstract-level) and READ (read in full). Each candidate is given as ID · year · authors' countries ·
grade from the abstract · transferability.

### G1. Operating-mode shares of home batteries, EV charging and heat pumps (depth: detailed, held)

This is the 10 Nov asset steer: "the shares of each mode... are knowledge to establish first". The
build waits behind the exit test, so this gap is listed, not read.

| Candidate | Year · countries | Grade · transferability | Verdict | What it bears on |
|---|---|---|---|---|
| Empirical field evaluation of self-consumption regulation of household batteries (*Energy Policy*, 10.1016/j.enpol.2024.114343) | 2024 · DE | OBS, 947 systems for one year · B/R: the operating mode follows German self-consumption rules | ABSTRACT | The closest thing to a measured mode mix. It shows the mix is set by regulation, so it does not carry to GB as a number |
| Private vs public value of US residential batteries operated for self-consumption (*iScience*, 10.1016/j.isci.2022.104714) | 2022 · US | OBS, metered data on 1,800 customers at 6 utilities · B/R | ABSTRACT | Self-consumption batteries "largely sitting idle on peak days". The mode decides grid value |
| Time-of-use and time-of-export tariffs for home batteries: LV network effects (W2809036477) | 2018 · GB | MOD · UK | LISTED | Tariff-driven mode, modelled rather than observed |
| Evaluation of residential DR trials with smart heat pumps and batteries, Barnsley (*J. Cleaner Prod.*, 10.1016/j.jclepro.2023.136760) | 2023 · GB | OBS, but only 14 dwellings with automated control · UK | ABSTRACT | Automated-control mode in a trial setting. Too small to give a share |
| Demand response with heat pumps: three control options in practice (*BSERT*, 10.1177/01436244221145871) | 2022 · GB | OBS, 3 cases · UK | ABSTRACT | The control options themselves (setpoint lowering and others), not their shares |
| The proof of the pudding is in the heating: field experiment on heat pump flexibility (*Energy Econ.*, 10.1016/j.eneco.2025.108565) | 2025 · BE | RCT, a field experiment (no abstract in OpenAlex) · B | LISTED | Engagement with heat pump flexibility. A read candidate when G1 is built |
| On the ease of being green: the inconvenience of EV charging (*Applied Energy*, 10.1016/j.apenergy.2019.114090) | 2019 · DK, GB | type not known (no abstract) · B | LISTED | The effort cost of charging behaviour. Also bears on G3 |
| The economics of smart EV charging at home: review and agenda (*npj Sust. Mobility*, 10.1038/s44333-026-00105-4) | 2026 · CH | REV, narrative · — | ABSTRACT | Three optimisation logics: market-driven, grid-conscious and prosumer. A frame for the mode list, not shares |
| Addition of heat pump load profiles to GB demand: field trial (W2739454010) | 2017 · GB | OBS, field trial · UK | LISTED | How heat pumps are run in practice (the RHPP data) |

**ABSENCE (provisional): no published measurement of GB operating-mode shares for home batteries.**
- *Searched:* OpenAlex, two battery queries, UK-only and unrestricted, 2012 onwards.
- *Closest:* the German 947-system field study and the US 1,800-customer metered study.
- *Why they fall short:* wrong country, and in both the mode mix follows the local regulation (German
  self-consumption rules, US net metering), so it cannot be carried over as a GB share.
- *Still to search:* SERL, Catapult and Ofgem grey literature, and supplier-published fleet data.
- *If it holds:* the shares stay a ranged GAP, and the question goes to the practitioner with a
  recommendation.

EV charging and heat pump modes have UK field-trial data (Electric Nation, RHPP), but none of it was
found as a mode share.

### G2. Adoption response to advice and support (depth: detailed, held)

This is the 10 Nov persuasion steer, ranked after G1.

| Candidate | Year · countries | Grade · transferability | Verdict | What it bears on |
|---|---|---|---|---|
| The appeal of the Green Deal: homeowners before and after launch (*Energy Policy*, 10.1016/j.enpol.2015.01.015) | 2015 · GB | OBS, repeated measures · UK | ABSTRACT | Whether a support scheme moved awareness and intention among homeowners already considering renovating |
| Energy coaching and "fix team" retrofitting against energy poverty (*ERSS*, 10.1016/j.erss.2024.103807) | 2024 · NL | OBS, ex-post · B: Dutch municipal schemes | ABSTRACT | Advice compared with doing the work. The nearest test of "advice alone" |
| Value-based testimonials as citizen activation (*TCW*, 10.5117/tcw2026.3.003.klos) | 2026 · NL | RCT, online field experiment, n=959 · B | ABSTRACT | **No effect** of value framing, but the outcome was intention to visit a website, not adoption |
| The economic determinants of heat pump adoption (NBER w31344) | 2023 · US | OBS, nationally representative · B/R | ABSTRACT | US heat pump adoption is nearly flat across income, unlike solar and EVs |
| Household heat pump adoption and user behaviours: systematic review (10.1080/14786451.2025.2488174) | 2025 · NL | REV, systematic, 16 studies · B | ABSTRACT | Mixed findings. Expected comfort and performance hinder adoption alongside cost |
| Increasing heat pump adoption: preparing homes in the UK (W4395083941) | 2024 · GB | type not known · UK | LISTED | |
| The economics of heat pumps and the consequences of government policy (*Energy Policy*, 10.1016/j.enpol.2019.111198) | 2019 · GB | type not known (no abstract) · UK | LISTED | RHI-era support |
| Solar rebound: the unintended consequences of subsidies (W2915786677) | 2021 · BE, ES | type not known · B/R | LISTED | |

**ABSENCE (provisional): no GB randomised evidence on whether a supplier's advice changes what a
household adopts.**
- *Searched:* OpenAlex, two advice queries.
- *Closest:* the Dutch ex-post coaching study (observational) and the Dutch online experiment (an
  RCT, but its outcome is intention, not adoption).
- *Why they fall short:* wrong country, and either not randomised or measuring the wrong outcome.
- *Still to search:* BIT and Catapult trials, and Ofgem's evaluations of supplier obligation
  schemes (ECO).

### G3. Hassle tolerance: household effort as a barrier (depth: detailed, held)

M3 measures time "in household minutes per kind of activity", so this gap needs a quantity, not a
narrative.

| Candidate | Year · countries | Grade · transferability | Verdict | What it bears on |
|---|---|---|---|---|
| The Hassle Factor as a psychological barrier to a green home (*J. Consumer Policy*, 10.1007/s10603-019-09410-7) | 2019 · NL | OP / conceptual · B | ABSTRACT | Hassle arises at three journey stages (awareness, consideration, decision), and avoiding it causes delay |
| Maybe tomorrow: how burdens and biases impede energy-efficiency investments (*ERSS*, 10.1016/j.erss.2021.102154) | 2021 · IE | MOD, a theory model and simulation · B | ABSTRACT | Administrative burden "can strongly reduce" grant uptake. Shown with a model, not measured |
| Householders' retrofit decisions: review of the evidence (*J. Building Eng.*, 10.1016/j.jobe.2025.113838) | 2025 · GB, IE | REV, critical review of 164 studies · UK | ABSTRACT | **First to read for G3.** It critiques the evidence base factor by factor |
| Why do homeowners renovate energy efficiently? (*ERSS*, 10.1016/j.erss.2015.03.002) | 2015 · GB | REV · UK | ABSTRACT | Renovation is a home improvement first and an energy decision second |
| Specific barriers and drivers at different stages of upgrade decisions (W2515857616) | 2016 · NO | type not known · B | LISTED | Stage-specific barriers |
| Stop procrastinating, start renovating! (W4401837312) | 2024 · DK | type not known · B | LISTED | Delay as the behaviour |
| Assessing the energy-efficiency gap (Gerarden, Newell and Stavins; W3121579204) | 2017 · US | REV · B | LISTED | The economics framing of hidden costs |

**ABSENCE (provisional): no published measure of hassle as a quantity.**
- *What is missing:* minutes of household effort, or a stated tolerance, per measure.
- *Searched:* OpenAlex, three queries. A demand-response "fatigue" query returned off-topic results
  (occupational fatigue).
- *Closest:* hassle is conceptual in the Dutch paper and modelled in the Irish one.
- *Why they fall short:* no unit and no measurement.
- *Where Poesys could add something:* M3's minutes may be the first quantity anyone defines here (M4).

### G4. Carbon definitions: average or marginal, direct or lifecycle, and how imports count (depth: aggregated, plus the carbon steer)

The carbon steer of 11 Nov asks for "the published debate summarised, not hidden". These candidates
feed that summary. The Ember check and the Electricity Maps reading are the steer's own items, logged
here on 11 Nov with their verdicts.

| Candidate | Year · countries | Grade · transferability | Verdict | What it bears on |
|---|---|---|---|---|
| Marginal GHG displacement of wind power in Great Britain (*Energy Policy*, 10.1016/j.enpol.2016.11.012) | 2016 · GB | OBS, empirical, 2009–2014 · UK | ABSTRACT (re-read 8 Dec) | Displacement is "approximated as the average... despite an acknowledgement that wind will actually displace only the generators operating on the margin". GB marginal factors from historical data |
| Long-run marginal CO2 emissions factors in national electricity systems (Hawkes; *Applied Energy*, 10.1016/j.apenergy.2014.03.060) | 2014 · GB | MOD · UK | ABSTRACT (re-read 8 Dec) | Short-run and long-run marginal factors differ, and an intervention's effect depends on which is meant. GB long-run marginal 0.26–0.53 kg/kWh for the decade from 2014, about zero from 2035 |
| NESO, *Carbon Intensity Forecast Methodology* (github.com/carbon-intensity/methodology) | current · GB | Operator method note · UK | READ (8 Dec) | **Settles the biomass GAP.** Biomass 120 is "consumption-based" supply-chain CO2, "120 ± 120 gCO2/kWh", with stack CO2 counted as zero. Generation-only; upstream and land-use emissions excluded by statement. household_carbon §1a |
| Staffell, measuring the decarbonisation of British electricity (*Energy Policy* 102, 10.1016/j.enpol.2016.12.037); NESO's factor source | 2017 · GB | OBS/MOD · UK | ABSTRACT (8 Dec) | Counting imports and biomass would add about 5% and 2% to GB power emissions: both conventions are small beside the §1b scope gap |
| Real-time carbon accounting for European electricity markets (*Energy Strategy Rev.*, 10.1016/j.esr.2019.100367) | 2019 · 27 European countries incl. GB | MOD on real 2017 hourly data (flow tracing) · P | READ (supp. Tables 4–5, 11 Nov) | GB 346 produced against 349 consumed kgCO2eq/MWh, **+0.9%**. Import factors from France run 9% below its average and from the Netherlands 19% above. That settles item 3 of the carbon steer as "small": household_carbon §1a |
| Ember yearly electricity data and *Methodology v1.6* (ember-energy.org/data/yearly-electricity-data/), CC-BY-4.0 | 2026 release · UK | Published statistics, lifecycle CO2e, gross, generation-only · UK | READ, and checked by year | **A second independent view: the check, not a feed.** On a matched basis it agrees within a few percent in 2016–18, and runs 9–25% above ours by 2023–25. The leading cause is about 43 TWh a year of thermal generation NESO's mix does not count. household_carbon §1b |
| Electricity Maps: methodology, `electricitymaps-contrib` (AGPL-3.0), and the marginal publications | 2018–2025 · global | Practitioner method · P | READ (pages; their API terms returned 403) | **Verdict: learn from the method; no data feed.** It is consumption-based, flow-traced and lifecycle-by-default, and validated against Ember, the IEA and Eurostat. The marginal withdrawal is **verified**: "marginal signals come with major limitations, such as the incompatibility with regulation, which is why we no longer offer marginal signals" ("Our latest research on Marginal emission factors", 13 May 2024, updated 14 Jan 2025). Paid plans start at €2,500 a year per country. What the free tier allows was not established. Their forecast method is not published |
| Carbon intensity of electricity produced and used in Europe (*Applied Energy*, 10.1016/j.apenergy.2021.117901) | 2021 · BE, DE, IT, NL | MOD · P/R | ABSTRACT | Produced versus used intensity by country |
| Price-based demand response and carbon emissions in European markets (*Applied Energy*, 10.1016/j.apenergy.2021.117040) | 2021 · DE, IE, US | MOD, merit-order MEFs for 20 countries · P/R | ABSTRACT | Marginal and average factors can give opposite signs for the same load shift |
| Accounting carbon emissions from electricity generation: review of emission-factor methods (*Applied Energy*, 10.1016/j.apenergy.2025.125992) | 2025 · IT | REV with an empirical comparison · R | ABSTRACT | The choice of method changes the CO2 estimate "significantly" |
| Spatial and temporal heterogeneity of marginal emissions (Graff Zivin et al.; W3123846525) | 2014 · US | OBS · P/R | LISTED | The classic US marginal-factor paper |

**Synthesis, abstract-level (8 Dec).** Three choices define the figure, and each is now stated on household_carbon §1a with its reason. *Average, not marginal:* the GHG Protocol's location-based rule and Electricity Maps' withdrawal of marginal signals. *Operational, not lifecycle,* except biomass at its supply chain (±100% by NESO's own note, about 2% of emissions). *Imports at a factor per market:* flow tracing moves GB by about 1%. What the abstracts add is a warning about use, not a value: the GB papers find marginal above average for removing a kWh, and the 2021 European paper finds the sign of a load shift can flip between the two. So an average-basis shifting saving has no established direction of error. Nothing here sets a constant. Beltrami et al. (2020) stays LISTED: OpenAlex returned no abstract.

**Not an absence.** This literature is rich. The open question is which definition the customer's
figure uses and why, and that is a choice to state, not a fact to find. One point runs against our
own thesis (F11): the GB evidence that wind displaces the marginal plant rather than the average
says that "carbon saved by shifting", measured on average intensity, is a definition that needs
defending, not a neutral default.

### G5. Prepayment, self-disconnection and the comfort and health floor (depth: detailed, 19 Nov steer)

The director's steer of 19 Nov, after he shared the SENSE catalogue entry. Findings and every figure:
`docs/market_research/prepayment_and_self_disconnection_observables_2026-11-19.md`; the gated
indices: its companion `sense_dynamic_energy_vulnerability_indices_public_documentation_2026-11-19.md`.
Published as the knowledge page `prepayment-and-self-disconnection`.

| Candidate | Year · countries | Grade · transferability | Verdict | What it bears on |
|---|---|---|---|---|
| SENSE catalogue, "Spatially and temporally granular dynamic energy vulnerability indices" (Energy Systems Catapult; DCC smart-meter events and FINDS banking data; gated); shared by the director | 2025 data · GB | Aggregates, MSOA, one year · UK | **KNOWLEDGE FIRST.** Read from public metadata only; nothing applied for. Licence is academic-only, with a synthetic-data permission clause (6.1) | The only market-wide source on how long and how often households stay off supply. Not needed for a first floor test; raised to the director only if a build shows the result swings across the open bound |
| DCC, *Tackling Fuel Poverty through Smart Metering* (v1.0, June 2023; 2025 edition); from the above | 2023, 2025 · GB | OP, operator report · UK | SOURCE | The smart-meter events a supplier sees: top-ups, low credit (810D), emergency credit (8119, 81AA), self-disconnection, credit moved between fuels, mode switches |
| Another assistant's general answer on dynamic energy-vulnerability indices; shared by the director | 2026 · — | OP · — | POINTER ONLY | Confirms SENSE is gated; points to the open LSOA study and the JRC work below |
| Fawcett, Palmer, Terry, Boardman, Narayan, smart PPM data and policy targeting (*ERSS* 116, 103666) | 2024 · GB | OBS, about 10,100 smart PPM homes at one supplier, 4 years · UK | READ | Frequency and duration: 63% a year, median 5 events and 28 hours; by age, PSR and EPC; gas longer and more in cold. One supplier, about twice Ofgem's rates |
| Longden, prepayment gas and cold (*Energy Economics* 148, 108678) | 2025 · E&W | OBS, 600,000+ gas PPM customers, 7 winters · UK | ABSTRACT | Top-ups and self-disconnection respond to cold below about -4 to -6°C by region |
| Ofgem, debt and arrears indicators (smart-PPM self-disconnection, quarterly from Q3 2023) | 2023–2026 · GB | Regulator data, all suppliers · UK | READ (page text; chart CSV not pulled) | Market counts by fuel with an over-3-hours cut; no denominator, no area split |
| Ward, Singleton, Robinson, Rowe, small-area energy vulnerability in England and Wales (*RSRS*, 10.1080/21681376.2025.2472069) | 2025 · E&W | OBS, census and VOA indicators by LSOA · UK | ABSTRACT | Structural risk by area, 2011 against 2021; no smart-meter or prepayment input. A check on where the world's distress lands, never a household input |
| JRC multidimensional energy vulnerability (JRC140609) | 2024 · EU-22 | MOD, index · B/R | ABSTRACT | Method only; no GB data |
| Mansilla, Gallage, Sanchez-Campos, lived experience of energy vulnerability (*IJPDS*, SERL) | 2026 · GB | OBS, conference abstract only · UK | ABSTRACT | Three flags (rationing, suppressed demand, zero gas in freezing weather). **No thresholds or rates published** |

**Absence finding.** Searched Ofgem, DESNZ, Citizens Advice, SERL and the literature for a
market-wide distribution of self-disconnection duration, a seasonal rate, top-up amounts and timing,
and a joint table of payment method by tenure, income, heating fuel and EPC band. Nothing open gives
any of these. Fawcett is one supplier's customers; Ofgem's counts have no denominator. The world
carries them as ranges or GAP (K2).

### G6. Acquisition and retention economics: does a below-cost retention offer pay, and what does the standing charge cost to serve (depth: detailed, held)

Taken from the queue on 9 Dec (drawn item `knowledge-queue-acquisition-and-retention-economics`). The page
`site/data/knowledge_topics.json` states two GAPs, and they need different kinds of evidence, so they are
two search questions.

**Q1. Does a retention offer priced below the cost floor pay for itself?** The question is the retained
margin over the customer's remaining life, net of the offer, against letting the customer go and
re-acquiring. It is causal: it needs customers who were randomly offered and customers who were not.
**Q2. What does it cost to serve one domestic account, and which part of that does the standing charge
pay?** This is a GB cost and rules question (grade R).

**Held** under the log's just-in-time rule. Q1 is read when the retention holdout reports
(`docs/market_research/a_randomised_retention_holdout_and_customers_in_payment_difficulty_2026-12-01.md`).
Q2 is read when the term P&L gains a standing-charge line.

| Candidate | Year · countries | Grade · transferability | Verdict | What it bears on |
|---|---|---|---|---|
| Ascarza, *Retention futility: targeting high-risk customers might be ineffective* (*JMR*, 10.1509/jmr.16.0163) | 2018 · US | RCT, two field experiments · B | ABSTRACT | **First to read for Q1.** Customers at highest churn risk are not the best targets; target on response to the offer, not on risk. This bears directly on the desk's risk-tier cuts |
| Lemmens and Gupta, *Managing churn to maximize profits* (*Marketing Science*, 10.1287/mksc.2020.1229) | 2020 · NL, US | MOD on field-experiment data (causal ML) · B | ABSTRACT | Profit-optimal targeting of proactive retention offers. The method is what transfers, not the numbers |
| Devriendt et al., *Why you should stop predicting customer churn and start using uplift models* (*Inf. Sci.*, 10.1016/j.ins.2019.12.075) | 2019 · BE | MOD, a profit-uplift metric on case data · B | ABSTRACT | How the holdout's result should be scored (maximum profit uplift) |
| Ascarza et al., *In pursuit of enhanced customer retention management* (*Customer Needs and Solutions*, 10.1007/s40547-017-0080-0) | 2017 · GB, NL, US | REV · B | LISTED (no abstract in OpenAlex) | Review of what is known on retention-campaign economics |
| *Profit-based model selection for customer retention using individual customer lifetime values* (*Big Data*, 10.1089/big.2018.0015) | 2018 · BE, GB | MOD · B | LISTED | Retention targeting scored in lifetime value |
| `docs/market_research/retention_slope_per_pound_of_renewal_cut.md` (our own, 2026) | — · GB | sourced note | READ | Already finds **no GB source gives the retention slope causally**. Q1 needs that slope, so this absence carries over |
| Ofgem, *Default tariff cap: decision*, Appendix 6, operating costs (Sept 2018), and the cap level model v1.28 | 2018–2025 · GB | regulator benchmark · UK | READ (in `docs/market_research/the_caps_operating_debt_and_industry_allowance_per_cap_period.md`) | **Answers most of Q2.** The operating cost benchmark is £78.26 elec and £89.20 gas per DD customer a year (2017 base, lower quartile less £5), CPIH-indexed. Core operating costs and industry charges are separate from July 2025 |
| Smart DCC, *Charging Statement RY26/27* | 2026 · GB | published tariff · UK | READ (ASSUMPTIONS.md) | £19.01 per electricity meter a year, one fixed per-meter line of cost to serve |
| Ofgem, *Standing charges* review: call for input (Nov 2023), *Domestic retail options* (Aug 2024), the zero-standing-charge variant (Feb 2025), *Requirement to offer lower standing charge tariffs* (Sept 2025), and the *Energy system cost allocation and recovery review* (call for input, Aug 2025) | 2023–2025 · GB | regulator consultations · UK | LISTED (located 9 Dec; not read) | Which cap costs Ofgem allocates per day and per kWh, and why. This is the open half of Q2 |
| *Higher prices in a more competitive market* (*SCED*, 10.1016/j.strueco.2024.12.001) | 2024 · CN, GB | OBS, ARDL on 2010–2019 monthly data · UK | ABSTRACT | Incumbents' indirect cost per MWh rose as volume fell, so a cost per account does not scale down with the book |
| Burger et al., *Efficiency and distributional effects of alternative residential rate designs* (*Energy J.*, 10.5547/01956574.41.1.sbur) | 2020 · US | OBS, 100,000+ metered customers · R (analogue) | ABSTRACT | Moving fixed cost into a fixed charge raises low-income bills on average. Bears on F11 if Poesys ever prices its standing charge to cost |

**ABSENCE (provisional) for Q1: no published GB evidence on whether a below-cost retention offer
from an energy supplier pays.**
- *Searched:* OpenAlex, 9 Dec, three queries ("retention offer customer churn energy supplier",
  "customer retention discount profitability churn field experiment", "win-back offer subscription
  cancellation randomized"), each UK-only and unrestricted, from 2012.
- *Closest:* the US telecoms and subscription field experiments above (Ascarza; Lemmens and Gupta).
- *Why they fall short:* wrong market, and in GB an offer is bounded by the cap and the switching rules
  (`a_save_offer_against_the_switching_rules_and_the_seam.md`). Neither measures the payoff of an offer
  priced below cost.
- *Still to search:* Ofgem's retention-tariff and loyalty-penalty work, and CMA 2016's
  acquisition-and-retention tariffs analysis.
- *If it holds:* the company's own randomised retention holdout is the only instrument, which the page
  already says. That is a place Poesys could publish something new (M4). The cost floor stays.

**Not an absence for Q2. The question is narrower than the page states.** What a domestic account costs
to serve is published and already read (Ofgem's operating-cost benchmark, plus DCC's per-meter charge).
What is not established is the **split**: how much of that cost, and of the fixed network share after the
TCR (April 2023), sits in the standing charge, and so whether the standing charge earns or loses on its
own. Ofgem's standing-charge review documents set out that allocation and are the next to read. The
page's GAP is therefore now **a build gap (the term P&L carries no standing-charge line) on a published
cost**, not an unknown cost.

### G7. Three knowledge-map GAPs: operational carbon, bad-debt write-off against recovery, and the 2016–2018 active-renewal split (depth: detailed, held)

Taken from the queue on 9 Dec (drawn item `knowledge-queue-knowledge-map`). The bullet named three
`knowledge_map.md` rows. They have nothing in common, so each is its own question. OpenAlex was searched
on 9 Dec, UK-only and unrestricted, from 2012.

**Q1. Operational carbon (E5 SPENT).** Is there a published energy figure per prompt or per token that
applies to the model this company runs on, and on which grid is it served? (Knowledge map row
*Operational carbon*.) The physics transfers (P). The figure does not, because it is model-, hardware-
and operator-specific.

**Q2. Bad-debt write-off against recovery.** What does Energy UK's "recovery rate" count, and on what
clock does a GB supplier write off a closed account's balance? (Rows *Bad debt (DD book)* and *Debt
lifecycle*.) This is supplier operations (grade R).

**Q3. The 2016–2018 active-renewal split.** In 2016–2018, what share of households reaching the end of a
fixed term actively chose a new fixed deal rather than rolling to the default? (Row *Active vs passive
renewal*.) The 35/65 we use is inferred from the inverse of the SVT stock share
(`svt_rates_active_passive_2016_2025.md` §2, graded M). It is not a published flow.

**Held** under the log's just-in-time rule. Q1 is read when `E5_carbon_three_ledger` leaves its park,
Q2 when the write-off rule re-keyed to the balance at close is built (design C6), and Q3 when the
renewal draw is next refitted.

| Candidate | Year · countries | Grade · transferability | Verdict | What it bears on |
|---|---|---|---|---|
| Elsworth et al. (Google), *Measuring the environmental impact of delivering AI at Google scale* (arXiv 2508.15734) | 2025 · US | OBS, operator-instrumented production serving · P (method), not the figure | ABSTRACT | **Q1, the only production measurement found.** The median Gemini Apps text prompt uses 0.24 Wh, counting accelerator, host, idle capacity and data-centre overhead. That is one operator's model, its own fleet and its own energy procurement. It sets the method's boundary, not our figure |
| Jegham et al., *How hungry is AI? Benchmarking energy, water and carbon footprint of LLM inference* (arXiv 2505.09598) | 2025 · TN, US | MOD, public API timings × inferred hardware × operator multipliers · P | ABSTRACT | Q1: 30 models, with a short query at about 0.42 Wh and the most intensive above 29 Wh per long prompt. The figures are inferred, not measured, so this is a range on the order of magnitude, not a value |
| Luccioni, Jernite, Strubell, *Power hungry processing* (FAccT, 10.1145/3630106.3658542) | 2024 · US | OBS, measured on open models · P | LISTED | Q1: energy per inference by task and model size on open models, which bounds how the figure scales with output length |
| Samsi et al., *From words to watts* (HPEC, 10.1109/hpec58863.2023.10363447) | 2023 · US | OBS, measured on LLaMA on V100/A100 · P | LISTED | Q1: measured energy per token on named hardware |
| *LLMCarbon* (arXiv 2309.14393) | 2024 · US | MOD · P | LISTED | Q1: an end-to-end carbon model, a method rather than a figure |
| *TokenPowerBench* (AAAI, 10.1609/aaai.v40i38.40535) | 2026 · CN, US | OBS, benchmark · P | LISTED | Q1: power per token across context lengths |
| Our model's provider | — | — | SEARCHED, none found | Q1: the knowledge map already records that no per-token figure is published for the model in use. Nothing found on 9 Dec changes that |
| Energy UK, debt recovery chart (Feb 2026) | 2026 · GB | trade-body aggregate · UK | READ (knowledge map, *Bad debt*) | Q2: recovery by age (<12m about 38–60%, >12m about 9–31%), read off a chart. **The rate's definition is not stated**, which is the open half of Q2 |
| Ofgem, cap Appendix 2, debt-related costs (Dec 2024) §2.4–2.6, and the Debt Relief Scheme consultation (Aug 2025) §5.20 | 2024–2025 · GB | regulator · UK | READ (`how_a_gb_supplier_decides_to_write_off_a_failed_payment.md`) | Q2: the P&L charge is provisions plus write-offs, and closed-account debt is a separately provisioned class. Neither gives a close-to-write-off clock |
| Centrica annual reports 2024–25, IFRS 9 provision matrix (Note 17) | 2024–2025 · GB | audited accounts · UK | READ (knowledge map, *IFRS 9 debt provision matrix*) | Q2: provision rates by age × method × live or final, for one supplier. A provision rate, not a recovery rate |
| `final_account_debt_recovery_primary_check_2026-11-07.md` (our own) | 2026 · GB | sourced note | READ | Q2: the earlier primary check on final-account recovery. Its absences carry over |
| Other listed suppliers' accounts (OVO, Octopus, E.ON UK, EDF UK, Scottish Power) | 2016–2025 · GB | audited accounts · UK | LISTED (located, not read) | Q2: any write-off policy note giving a days-past-final-bill rule. The only place a clock could be stated |
| Ofgem, *Consumer Engagement Survey* 2016, 2017, 2018 (TNS BMRB / Ipsos) | 2016–2018 · GB | survey · UK | READ in part (`gb_domestic_switcher_split_cim_2022_2025.md`; 2018 report) | Q3: "changed tariff with the existing supplier in the last 12 months" is 16% (2014), 17% (2015), 15% (2018); 2017 is "similar", with no figure. This is a share of all households, not of households whose fix ended, so it is not the split |
| CMA, *Energy market investigation: final report* and its customer-survey appendix (2016) | 2016 · GB | survey and supplier data · UK | READ in part (the 70%+ SVT stock, `svt_rates_active_passive_2016_2025.md` §2) | Q3: the stock on the SVT. The appendix data on what happened at fixed-term end is not read |
| Ofgem, *State of the market* (2017, 2018) and *Retail energy markets in 2016* | 2016–2018 · GB | regulator · UK | LISTED | Q3: the SVT share at the ten largest suppliers (57% Sept 2017, already used). Not yet read for any expiry-cohort figure |
| Ofgem, *Prompting engagement* trials: the Cheaper Market Offers Letter trial and its write-up | 2018–2019 · GB | RCT · UK | LISTED | Q3: a randomised trial on long-standing default customers. That is the stock on the default, not households at fixed-term end, so at best it is an analogue |
| Hortaçsu, Madanizadeh, Puller, *Power to choose? Consumer inertia in the residential electricity market* (NBER w20988) | 2015 · US | OBS, Texas · B | LISTED | Q3: inertia toward the incumbent in a market with a default. A foreign analogue, and it never sets a GB value |
| *Effective paths for consumer empowerment and protection in retail energy markets* (*J. Consumer Policy*, 10.1007/s10603-018-9372-5) | 2018 · GB | REV · UK | LISTED | Q3: the GB policy record on default-tariff inertia |

**ABSENCE (provisional) for Q1: no published energy-per-token figure for the model this company runs on.**
- *Searched:* OpenAlex on 9 Dec, "carbon footprint large language model inference per prompt" and
  "energy consumption per query large language model inference", UK-only (782 hits) and unrestricted
  (7,277 and 27,572), plus the provider's own publications.
- *Closest:* Google's measured 0.24 Wh median Gemini prompt, and the 0.42 Wh to 29 Wh modelled range above.
- *Why they fall short:* a different model, a different fleet, and a different operator's energy
  procurement. Inference does not run on the GB grid, so the GB intensity series does not apply either.
- *If it holds:* E5 SPENT stays an omitted term (`company/carbon/carbon_ledger.py`). If a figure is ever
  used, it is the 0.24–29 Wh order-of-magnitude range, stated as borrowed. It is never a point.

**ABSENCE (provisional) for Q2: no published definition of the recovery rate, and no published
close-to-write-off clock.**
- *Searched:* OpenAlex on 9 Dec, "energy supplier customer debt arrears write-off" (UK-only, 44 hits,
  none on supplier collections) and "utility arrears collection recovery rate bad debt" (unrestricted,
  1,010 hits, none on GB energy).
- *Closest:* Centrica's provision matrix (a provision rate, not a recovery rate) and Energy UK's chart
  (rate undefined).
- *Why they fall short:* write-off timing is supplier accounting policy, and the scholarly index does not
  carry it. Suppliers' annual-report policy notes are the only place it could be stated, and they are
  listed, not read.
- *If it holds:* the clock stays `None` with its reason, as design C6 already says. Energy UK's rate is not
  used as a provision rate until its definition is established. This is a K4 question for the
  practitioner only after the accounts are read.

**ABSENCE (provisional) for Q3: no published 2016–2018 flow of households at fixed-term end split by
active choice against rolling to the default.**
- *Searched:* OpenAlex on 9 Dec, "consumer inertia default tariff retail energy switching Britain"
  (unrestricted, 307 hits) and "fixed term tariff expiry renewal energy consumers UK" (UK-only, 15 hits,
  none on point).
- *Closest:* the Consumer Engagement Survey's 15–17% internal tariff change a year (a share of all
  households), and the CMA and Ofgem SVT stock shares (a stock, not an expiry flow).
- *Why they fall short:* both use the wrong denominator. A stock share inverted into a flow is how 35/65
  was made, and that is why it is graded M.
- *Still to search:* the CMA 2016 customer-survey appendix and Ofgem's State of the Market 2017 and 2018.
- *If it holds:* 35/65 stays, labelled inferred, and the CMA and Ofgem pair stays a band rather than a
  point.

### G8. How fast a live account's credit refund must be, and how fast it is (depth: detailed, held)

Taken from the queue on 9 Dec (drawn item `knowledge-queue-payments-and-direct-debit`). It is the payments
page's residual (2): SLC 27.16 requires a credit refund "in a timely manner" on request and names no number
of days. This is supplier operations and rules (grade R).

**Q. Two things that are easy to run together, kept apart.** (a) *Requirement:* does any GB rule, decision or
guidance put a number of days on a refund a customer on supply asks for? (b) *Practice:* how many working
days do suppliers take, from request to money in the bank? A closing account is a third case and is **not**
this gap: GSoP reg 6D (SI 2019/218, from 1 May 2019) fixes 10 working days from the final bill, with
compensation, and it is already sourced (`home_moves.md` §8.8) and built (`company/billing/credit_refund.py`).

**Held** under the just-in-time rule. It is read when a refund *request* path for a live account is built:
the page's pain-point row *Excess credit and refund friction* (signal: refund cycle time), which today has no
build.

| Candidate | Year · countries | Grade · transferability | Verdict | What it bears on |
|---|---|---|---|---|
| Ofgem, *Compliance Bulletin* June 2021, §1.4 and §1.8–1.13 | 2021 · GB | regulator · UK | READ (§1) | (a): restates SLC 27.16 as "refund any credit within a timely manner, unless the supplier considers that it is fair and reasonable not to do so", with the reasons given (§1.12). Its case studies (Robin Hood Energy 2020, over 17,000 customers; ENSTROGA, a refund backlog) are delays Ofgem acted on, **with no days figure** given as the line crossed |
| Ofgem, *Ofgem reforms could see credit balances of around £1.4bn automatically returned* (press release, 17 Mar 2021) and the *Reducing credit balance mutualisation* consultation | 2021 · GB | regulator · UK | READ (release) | (a): proposed an annual auto-refund of credit above £0 on the contract anniversary for fixed-DD customers, "rolled out from 2022" if confirmed. On a requested refund the release says only "promptly, unless there are reasonable grounds not to". **Whether the auto-refund was adopted is not established**: the consultation shows "closed (with decision)", and the decisions it links (fixed DD rules, Aug 2022; ongoing requirements and exit arrangements) are listed, not read |
| Ofgem, *Decision: strengthening fixed direct debit rules* (Aug 2022) | 2022 · GB | regulator · UK | READ in part (payments page theory, SLC 27.15) | (a): removed SLC 27.15's conditional parts. Not yet read for any change to 27.16 or for the auto-refund's fate |
| Ofgem, *Customers entitled to automatic compensation for switching problems from 1 May* (30 Apr 2019) | 2019 · GB | regulator · UK | READ | The closing-account clock only: "within 10 working days of a final bill being issued", £30 (a further £30 if that is late). It speaks of switching. It is an **upper analogue** for (b), not a rule for a live account |
| British Gas, *How to claim a refund from your energy account* (live page, read 9 Dec 2026) | 2026 · GB | supplier practice · UK | READ | (b): live-account refund "usually within 5-8 working days" to the DD bank account. Conditions: in credit, nothing due in the next 3 days, an actual-read bill in the last 28 days; may refuse if "your payments look about right" |
| Octopus Energy, *Getting a refund from Octopus just got faster* (blog, 23 Dec 2025) | 2025 · GB | supplier practice · UK | READ | (b): "most refunds now land in your account within four days, instead of 7 to 10 working days", credited to a move of its DD rails to GoCardless. One supplier's own claim, with no distribution |
| OVO, *Direct debit review* help page (already cited on the page) | — · GB | supplier practice · UK | READ (eligibility only) | (b): eligibility conditions (90 days open, two DD payments, a read within 28 days, at least £5). No time to pay is stated |
| Which?, *Common energy company complaints* (Oct 2021, n=8,803) and *Does your energy company owe you £100s?* (Oct 2019) | 2019–2021 · GB | consumer survey, self-selected · UK | READ in part (page evidence) | (b): 9% of payment complainants struggled to get a credit refund (2021). A search summary attributes to the 2019 piece "only 46%" of surveyed customers owed money refunded correctly. That figure is unverified at source. Neither gives a time |
| E.ON, EDF, Scottish Power refund pages | 2026 · GB | supplier practice · UK | LISTED | (b): third-party summaries quote E.ON's 10 working days after a switch and EDF's 14 days after a final bill. Both are closing-account figures, and both are unverified at source |
| Energy Ombudsman annual and quarterly reports | 2016–2025 · GB | ombudsman · UK | LISTED | (b): complaint volumes on refunds, the only place a delay distribution could appear |
| OpenAlex, three queries (below) | 2012– · GB and all | — | SEARCHED, none on point | (a) and (b): the scholarly index does not carry supplier refund operations |

**ABSENCE (provisional) for (a): no GB rule, decision or guidance puts a number of days on a live account's
requested refund.**
- *Searched:* OpenAlex on 9 Dec, "energy supplier credit balance refund", "direct debit credit balance refund
  energy consumers" and "utility customer refund delay overpayment", UK-only (294, 48 and 10 hits) and
  unrestricted (5,218, 999 and 254). None was on GB energy refunds. Ofgem's own publications were searched directly.
- *Closest:* reg 6D's 10 working days, which applies to a closing account, and Ofgem's "promptly".
- *Why they fall short:* reg 6D is written for the final bill. SLC 27.16 is deliberately principles-based, and
  Ofgem's 2021 enforcement names delays without naming the day that made them delays.
- *Still to read:* the Aug 2022 decisions, for the auto-refund's fate. If it was adopted, the anniversary
  refund is a second, dated clock for fixed-DD customers.
- *If it holds:* the requirement stays "timely" with no days. A company that wants a bound can borrow reg 6D's
  10 working days as its own policy, labelled as a borrowed analogue (F11: it is the stricter reading).

**Finding for (b): practice is published for two suppliers, and it sits inside the closing-account clock.**
British Gas states 5–8 working days. Octopus states 7–10 working days until Dec 2025 and about 4 days after.
Both are a supplier's own typical figure, not a distribution, and say nothing about the refused or conditional
share, which is what the pain point is about. The range **4–10 working days** is a stated belief from two
suppliers, never a measured market figure. The request rate stays the page's labelled wide belief (no GB figure).

### G9. How many direct-debit households pay a level amount, and how many pay the bill (depth: detailed, held)

Taken from the queue on 9 Dec (drawn item `knowledge-queue-the-first-year-blind-spot`). The page *The
first-year blind spot* names it as one of the two published gaps that bear on it. A household on a level
(fixed) direct debit pays an amount the supplier sets, so its shock is a change in that amount. A household on a
variable direct debit pays each bill as issued, so its shock is the bill, like standard credit
(`what_bill_shock_is.md`, "What is not settled" item 1). This is supplier operations (grade R).

**Q.** Of GB domestic households paying by direct debit, what share pay a level amount and what share pay the
bill as issued? Is the split published for any year in 2016–2025, by fuel or in total?

**Held** under the just-in-time rule. It is read when the bill-shock population split is next built: the
"payment"/"bill" map in `saas/bill_generator.py` (`BILL_SHOCK_POPULATION_BY_PAYMENT_CHANNEL`) and the world's
`PaymentChannel`.

| Candidate | Year · countries | Grade · transferability | Verdict | What it bears on |
|---|---|---|---|---|
| Ofgem, *Domestic energy customer credit balances, January 2025 to December 2025* (data page, 30 Mar 2026) | 2025 · GB | regulator · UK | READ | The only count on the page: "approximately 17 million households who pay for their energy by fixed Direct Debit and hold a credit balance". Elsewhere the page says "customer accounts". It covers accounts "in credit on the last day to each quarter". £3.17bn at a £199 rolling average implies about 16 million, the same order. **A floor on fixed DD, not a count of it**: accounts not in credit at a quarter-end are left out. The page gives no count of all fixed-DD customers and none of non-fixed |
| Ofgem, *Customer credit balance explanatory note* (Mar 2024) | 2023 · GB | regulator · UK | READ | The £8.1bn gross balance at end-Dec 2023 bridges to the £3.76bn fixed-DD policy measure by, among other items, "Non- fixed Direct debit domestic customers (£725 mill)". **Non-fixed DD accounts exist in material number, and Ofgem's returns separate them.** The two figures are on different bases (£725m is gross, £3.76bn is net of unbilled), so their ratio is not a quantity, and no customer count is given |
| Ofgem, *Direct Debit Arrangements* (Ref 26/09, 27 Mar 2009) §1.1–1.2 | 2008 · GB | regulator · UK | READ | "Just under 14.7 million accounts" paid by DD against 13.8 million on standard credit (Energy Supply Probe, Oct 2008). The norm, stated as practice: "A customer on direct debit normally pays the same amount over a 12 month period". It gives no variable-DD count |
| CMA, *Energy market investigation*, Appendix 8.1, *Domestic customer survey results* (2015) | 2015 · GB | survey (GfK) · UK | READ (searched in full) | The questionnaire never asks how a DD amount is set. Its note 23 says only that interviewers were briefed where respondents confused "fixed-rate tariffs and fixed direct debit amounts". **A confirmed absence in the largest GB customer survey of the period** |
| DESNZ *Public Attitudes Tracker*, energy bills and tariffs (Summer 2025, Summer 2026) | 2025–2026 · UK | survey · UK | LISTED (search summary only) | 80% pay by "direct debit or standing order" (2025). The summary shows no fixed/variable question. The full tables are not read |
| Ofgem, *Consumer perceptions of the energy market* (Q4 2020, Q1 2021) and *CIM* waves 3–7 (2023–2026) | 2020–2026 · GB | survey · UK | LISTED | Payment method by channel. Not yet read for a DD-type question |
| MoneySavingExpert, *Energy direct debit hikes* (May 2022) | 2022 · GB | journalism · UK | LISTED (search summary only) | "Fixed monthly direct debit is how up to 80% of those in England, Scotland and Wales pay". The figure is unsourced and "up to" is a ceiling phrase, so it is never a value |
| Octopus and Fuse variable-DD products (`a_new_accounts_first_months_2026-10-30.md`) | 2020s · GB | supplier practice · UK | READ (existence only) | Variable DD is a live product with smart reads behind it. It gives no take-up figure |
| OpenAlex, two queries (below) | 2012– · GB and all | — | SEARCHED, none on point | The scholarly index does not carry the split |

**ABSENCE (provisional): no published count or share of GB DD households on a variable DD, for any year.**
- *Searched:* OpenAlex on 9 Dec, "fixed direct debit variable direct debit energy" (GB institutions 434 hits,
  unrestricted 9,036) and "direct debit energy bills payment smoothing households Britain" (GB 63, unrestricted
  392). None were on point. The nearest is *Flexible payments: understanding payment needs in low-income
  households* (2024), which is listed and not read. Ofgem's DD and credit-balance publications and the CMA
  survey were searched directly.
- *Closest:* Ofgem's 16–17 million fixed-DD accounts in credit at quarter-ends (2025), and its £725m of
  non-fixed-DD credit (2023).
- *A bound, derived here and not published, conditional on the unit.* Read as households, 16–17 million
  against about 74% of about 28 million GB households on DD (about 20.7 million; both figures are this
  repository's, `what_bill_shock_is.md` and the other-market pages, the 28 million marked unverified) puts
  fixed DD at **at least 77–82%** of DD households. That leaves variable DD at **no more than about a fifth**.
  Read as accounts (one per fuel), the denominator is larger and the floor falls. This repository holds no
  established count of DD accounts by fuel, so that reading's floor is not computed. Which unit Ofgem means is
  the open half.
- *Why they fall short:* both Ofgem figures are by-products of a credit-balance measure, and neither counts the
  population. The 2009 report states the norm and does not count the exceptions.
- *Still to read:* the DESNZ tracker's full tables, and the CIM wave reports, for a DD-type question.
- *If it holds:* the split stays a GAP. It is not zero. The bill generator maps every DD household to the
  "payment" population, which asserts a variable share of zero (K2), and Ofgem's £725m of non-fixed-DD credit
  says zero is wrong. When the map is next built, the variable share is a labelled belief: above zero, at most
  about 20% under the household reading, swept and never picked. Until then the "bill" population is
  understated by an unknown amount up to that bound, and the page says so.

### G10. Willingness to pay by band, for green supply and for service (depth: detailed for carbon, aggregated for service; held)

Taken from the queue on 9 Dec (drawn item `knowledge-queue-the-customer-needs-framework`). The needs-framework
page's residual: willingness to pay is read in CIM Waves 3-5 only, and only as a stated agree-share to "pay slightly
more" (green 28.5% → 28.1% → 26.0%, service 25.1% → 23.3% → 21.2%). That share is stable by age and trust, never
separated by arrears, and its income gradient falls inside its interval by Wave 5
(`revealed_switching_by_age_and_arrears_and_the_needs_tables_in_cim_waves_4_6_2026-11-02.md` §4). It has no £
amount and nothing revealed. This is behaviour (grade B).

**Q. Three things kept apart.** (a) *Stated £:* does any GB source put a £ (or % of bill) figure on household
willingness to pay for green supply or for better service, cut by income, age or bill difficulty? (b) *Revealed:* does
any GB source show who actually takes, and keeps, a green tariff (or a dearer, better-rated supplier), by the same
bands? (c) *Shape:* where (a) or (b) exists only abroad, does willingness to pay rise with income in proportion, less
than in proportion, or not at all? (c) is what the weights build needs: today's weights page sweeps the carbon £
scale from 0 to 0.135 £/kg and keys it on `green_stance`, with no income term
(`how_gb_households_weigh_price_against_hassle_certainty_control_and_carbon_2026-12-09.md`, N6 row).

**Held** under the just-in-time rule. The carbon side is read when the hidden household weights build (world-side,
default off, not yet minted) comes up, because it decides whether N6 carries an income or age term. The service side
has no build. It informs thinking only and is read at aggregated depth.

| Candidate | Year · countries | Grade · transferability | Verdict | What it bears on |
|---|---|---|---|---|
| Ofgem, *Consumer Impacts of Market Conditions* Waves 3-6, D8_5 and D8_6 | 2022-2025 · GB | stated survey (D) · UK | READ (page evidence) | (a) as a share, not £. Already on the page. The ceiling of what is held |
| MacPherson and Lange, *Determinants of green electricity tariff uptake in the UK* (*Energy Policy*, 10.1016/j.enpol.2013.07.089) | 2013 · GB | OBS · UK | LISTED (no abstract in OpenAlex) | (b): the only GB revealed-uptake study the index returned. Read first: which survey, which bands, and whether income or attitude carries uptake |
| Akcura, *Mandatory versus voluntary payment for green electricity* (*Ecological Economics*, 10.1016/j.ecolecon.2015.02.027) | 2015 · GB | stated, by title (grade unconfirmed) · UK | LISTED (no abstract) | (a): a GB stated figure, and whether it changes when payment is compulsory rather than chosen |
| MacDonald, *The growth, regulation and environmental impact of green electricity tariffs* (DPhil, Oxford, 10.5287/ora-5zpdyagrv) | 2018 · GB | OBS and survey · UK | ABSTRACT | (b): enrolment across markets, and a consumer survey on how much of a tariff's environmental benefit buyers believe in. Whether it cuts by band is not stated in the abstract |
| Andor, Frondel and Sommer, *Equity and the willingness to pay for green electricity in Germany* (*Nature Energy*, 10.1038/s41560-018-0233-x) | 2018 · DE | large survey (OBS) · B | LISTED (no abstract) | (c): the closest by title to "by income band". Transfers partly: Germany's EEG levy put the cost of renewables on bills, a different market design, so it bears on the shape and not on a GB level |
| Sundt and Rehdanz, *Consumers' willingness to pay for green electricity: a meta-analysis* (*Energy Economics*, 10.1016/j.eneco.2015.06.005) | 2015 · DE (pools many) | meta-analysis · B | LISTED (no abstract) | (a) and (c): the pooled level and whether income moderates it. Whether it pools any UK study is to be checked |
| Oerlemans, Chan and Volschenk, *WTP for green electricity: a review of the contingent valuation literature and its sources of error* (*RSER*, 10.1016/j.rser.2016.08.054) | 2016 · NL, ZA | REV · B | LISTED | How far stated WTP overstates revealed WTP. Bears on F11: every stated figure here is an upper-biased anchor |
| He and Reiner, *Why consumers switch energy suppliers: the role of individual attitudes* (*Energy Journal*, 10.5547/01956574.38.6.hxia) | 2017 · GB | OBS · UK | ABSTRACT | Service side, indirectly. In a GB national survey few demographic factors predicted switching once attitudes were controlled for, education and payment pattern aside. No WTP figure |
| Watson, Huebner, Fell and Shipworth, *Two energy suppliers are better than one: survey experiments on consumer engagement with local energy in GB* (*Energy Policy*, 10.1016/j.enpol.2020.111891) | 2020 · GB | survey experiment · UK | LISTED | (a): a GB stated preference for local or green supply in an experimental frame |
| Ofgem's green-tariff publications; DESNZ Public Attitudes Tracker; Which? and Citizens Advice supplier ratings | 2016-2025 · GB | regulator, government and consumer-body grey literature · UK | LISTED, not yet searched directly | (b): green-tariff take-up and supplier service rankings. OpenAlex does not index them, so absences below stay provisional until they are searched |

**ABSENCE (provisional) for (a) and (b) by band: no GB source the index returned puts a £ figure on, or shows
revealed uptake of, green supply or better service by income, age or bill difficulty.**
- *Searched:* OpenAlex on 9 Dec, "willingness to pay green electricity", "willingness to pay renewable electricity
  tariff income", "green electricity tariff premium households" and "willingness to pay energy supplier service
  quality", UK-only (7,811, 1,480, 750 and 7,806 hits) and unrestricted (84,530, 14,315, 8,744 and 84,777), top 12 by
  relevance each. The GB hits on point are the five GB-authored rows above. The unrestricted top results were mostly national
  contingent-valuation studies from elsewhere (Slovenia, Italy, Poland, China, Lithuania) and developing-country
  reliability studies, which do not bear on a GB band.
- *Closest:* CIM's stated agree-share (GB, no £) and Andor et al. (by income, Germany).
- *Why they fall short:* the first has no amount. The second sits in a market where the green levy was on every bill.
- *Service side:* nothing on point. No study returned a £ figure for supplier service quality in GB, by band or in
  total. He and Reiner is the nearest, and it is about switching.
- *If it holds:* N6 stays keyed on `green_stance` with no income term, and the carbon £ scale stays swept. That is the
  safer direction (F11): an income term would assume, without GB evidence, that wealthier households' carbon gains
  count for more. The service premium stays unmodelled, and it is recorded as such (K2: not zero, unknown).

### G11. How customers react to unbilled energy, back bills and payment friction: the ten assumption-graded reaction GAPs (depth: detailed, held)

Taken from the queue on 10 Dec (drawn item `knowledge-queue-unbilled-energy-back-billing-and-payments`). Three
published pages carry pain-point tables: *unbilled-energy-and-revenue-assurance* (UB), *back-billing-and-liability*
(BB) and *payments-and-direct-debit* (FM). Each row ends in a reaction GAP with a low, central and high. Rows whose
basis is already "published bound" or "derived" (UB4, BB1, FM1, FM2, FM3) are not reworked here. The ten graded
"assumption", and the two graded "published bound + assumption" (UB5, BB2), are the gap. All are supplier
operations and customer response in GB (grade R for rates, B for reactions). The page ranges stand until a row is
read. This entry lists each row's question and where an answer could be.

**Held** under the just-in-time rule. A row is read when its build comes up (the reaction it sizes becomes a world
response or a company signal).

| Row | Question (the page's quantity) | Where an answer could be | Verdict |
|---|---|---|---|
| UB1 | Share of read requests that get a read | Supplier read-chase practice; Ofgem's *Domestic billing performance assessment* (Jul 2026) | Assessment READ for actual-read shares (81% at first issue, 89% after reconciliation). **No response rate.** Context only, on the page: about 6% of customers a quarter contact to give a read |
| UB2 | Complaint rate, estimated-bill customer with a non-communicating smart meter, against a traditional meter | Citizens Advice smart-meter casework; Ofgem *State of the Market* smart-mode series | LISTED. The 49% smart share among CA billing cases has no base rate beside it, so no ratio follows |
| UB3 | Probability a bill three or more months late leads to a complaint | Ofgem billing assessment; npower 2011–13 migration enforcement notice | READ (page evidence). npower's 3.7× complaint rise is book-wide. **Still to read:** the notice, for the book size, which would turn it into a derived bound |
| UB5 | Share of eligible unresolved complainants who go to the Ombudsman | Energy Ombudsman annual data 2025 | READ (page). The low end is published. The high end is a belief |
| UB6 | Read-visit success rate | Ofgem billing assessment, where the page reports Ofgem saying it is working with suppliers on visit success rates | READ. **Ofgem collects it and does not publish it.** That is a finding: a later Ofgem publication may close it |
| BB2 | Share billed beyond twelve months who go to the Ombudsman | Ombudsman annual data; the billing assessment's £172m across almost 1 million customers | READ (page). Back-billing is about 5% of referrals, with no count of eligible customers beside it |
| BB3 | Share of former customers with no final bill after six weeks who complain | E.ON Next, Octopus and ScottishPower redress cases | READ (page). Each case gives the affected count and not a complaint count. **Still to read:** Ofgem's final orders and redress notices, which sometimes state the complaints that triggered the case |
| BB4 | Annual failure probability of a plan set without an ability-to-pay check | Ofgem, *Improving debt standards in the domestic retail market* (Dec 2024) §3.13; Ofgem's Social Obligations Reporting (SOR) debt and arrears series | READ §3.13 (10 Dec, text extracted at source): "around 66,000 failed electricity debt repayment arrangements in Q3 2024 across all payment methods, the most since we started collecting these data in 2016", and "57% of domestic accounts in debt or arrears were not on a repayment plan". **The count of live plans is not stated beside it.** The SOR series should hold it, but both guessed indicator URLs return 404, so it was not read |
| FM4 | Annual refund-request rate of a customer in credit by more than one month's DD | Which? 2021 complaints survey; supplier refund pages (G8) | READ (G8). 9% of payment complainants struggled to get a refund. **No request rate** |
| FM7 | Share of switches whose opening read is disputed | REC switch-meter-reading schedule; Elexon and Xoserve dispute volumes | LISTED. The 2018 REC draft gives the rule, not a volume. **Still to read:** Xoserve's published read-dispute (shipper agreed read) volumes for gas |
| FM8 | First-year loss rate of a deemed new tenant | Citizens Advice moving-home pages; `first_renewal_departure_rate_small_gb_supplier.md` | READ (page). No GB figure |
| FM9 | Share of new accounts whose first DD is set from a default usage band | Comparison-site methodology pages; Ofgem TDCV decision (May 2026) | READ (TDCV, page). How comparison sites default usage is not published |
| OpenAlex, six queries (below) | — | — | SEARCHED, none on point |

**ABSENCE (provisional): no published GB rate sizes any of the ten assumption-graded reactions.**
- *Searched:* OpenAlex on 10 Dec, both UK-only and unrestricted from 2012. The queries were "estimated bills meter
  reading customer response energy supplier" (512 and 4,742 hits), "smart meter not communicating complaints
  estimated bills" (125 and 1,990), "back billing energy customers complaints ombudsman" (86 and 781), "debt
  repayment plan failure energy arrears" (176 and 2,503), "deemed contract tenants energy supplier switching" (171
  and 1,201) and "change of supplier meter reading dispute" (359 and 4,203). No result in the top five of any
  query was on point. The nearest were *An Overall Customer Satisfaction score for GB energy suppliers* (2020) and
  *Post-Installation Smart Meter and Billing Service Quality Assessments* (2023), both listed and not read.
  Ofgem's retail market indicators page (read 10 Dec) has no debt section.
- *Closest:* BB4 is the one row where a derived rate is within reach. Divide 66,000 failed plans in the quarter by
  the live electricity plans that quarter. The numerator counts failures. The denominator counts plans in force.
  Their ratio is a quarterly failure hazard across all plans, whether or not an ability-to-pay check was made. It
  would bound the page's quantity, not equal it.
- *Why they fall short:* each published figure is either a count with no population beside it (failed plans,
  redress cases, Ombudsman shares) or a population with no reaction counted (actual-read shares, smart-mode
  shares). Ofgem collects at least one of these rates (visit success) and does not publish it.
- *Still to read:* Ofgem's SOR debt and arrears series, for live electricity plans in Q3 2024 (BB4). The npower
  migration notice, for book size (UB3). Xoserve's read-dispute volumes (FM7). Ofgem's redress notices, for
  triggering complaint counts (BB3).
- *If it holds:* every row keeps its wide labelled belief, carried as a range and swept, never tuned (K2: none of
  these reactions is zero). These are where a supplier's own data would be the first measurement anywhere (M4).
  The practitioner (K4) is the likely source for read-request response and visit success, which every supplier
  measures and none publishes.

### G12. What a customer is worth: the supplier's discount rate (depth: detailed, held)

Taken from the queue on 10 Dec (drawn item `knowledge-queue-what-a-customer-is-worth`). This is GB supplier finance
(grade R).

**What the quantity is.** It is the rate at which the SUPPLIER discounts a kept customer's future margin: its cost
of capital, applied to a customer lifetime value. It is not the household's own discount rate. That is a different
quantity, the implicit rate a household applies to an efficiency investment or a fixed-term saving, and it is
measured separately or not at all. Today one placeholder of 8% stands in for the supplier rate in three places:
`company/crm/switching_cba.py` (`discount_rate`), `company/crm/clv_sensitivity_model.py` (`_BASE_DISCOUNT_RATE`,
commented "8% WACC / cost of capital") and `company/core/commitment_actual_forecast.py` (twice). The published page
(*what a kept household is worth beyond one term*) carries the gap as "a placeholder at 8% ... no source here".

**The question.** What nominal pre-tax cost of capital does a GB domestic energy supplier carry, and how far did it
move after the 2021–22 failures? The answer has two parts: a level, and a spread across supplier types (incumbent
against independent).

| Candidate | What it should give | Status |
|---|---|---|
| CMA, Energy Market Investigation (2016), Appendix 10.4 *The cost of capital* | Nominal pre-tax WACC per part of the GB value chain, averaged over Jan 2007 to Mar 2014 and looking backwards | LISTED. A 2022 report for Ofgem (next row) says the CMA concluded **10%** for retail supply. **Not yet read at source** |
| CEPA for Ofgem, *Default tariff cap: cost of capital* (24 Aug 2022) | An update of the CMA figure after the supplier failures | LISTED. The search snippet says the cost "could be as high as 12–15%" (pre-tax nominal). **Not yet read at source** |
| Ofgem, *Decision on amending the methodology for setting the EBIT allowance* (Aug 2023), and the EBIT methodology update (Aug 2026, for caps from 1 Oct 2026) | The return on SALES the cap allows (a hybrid of fixed and variable parts), and the capital-employed reasoning behind it | LISTED. This is a margin, not a cost of capital, and Ofgem's 2018 consultation draws the same line. A WACC can only come from it with the capital-employed base stated beside it |
| Ofgem, financial resilience and capital adequacy decisions (2023 onwards) | How much capital a supplier must hold per customer, which is the base a WACC is charged on | LISTED |
| HM Treasury Green Book, social time preference rate | A social rate | **Not a candidate for this quantity.** Listed only so nobody borrows it: a firm's cost of capital is not a social discount rate |
| The practitioner (K4) | The hurdle rate a GB supplier actually uses on retention spend | The likely source of the operating number. Every supplier sets one and none publishes it |

**Held** under the just-in-time rule. The rate is read when a CLV or retention build reads it. Until then the 8% stays
a labelled placeholder. Note that the only published figures listed (10%, and 12–15%) both sit above it, and a lower
rate inflates a kept customer's worth. Under F11 a sweep should therefore run 8% against 10% and 15%, rather than
treat 8% as central.

**CORRECTED 10 Dec, BESIDE THE CLAIM AND NOT OVER IT: this entry was written blind to EP1, and the rate is READ AND BUILT.** `docs/market_research/clv_discount_rate_and_terminal_value_for_a_gb_supplier.md` (24 Nov) read the CMA appendix at source (pre-tax nominal WACC **9.3%–11.5%**, not a single 10%). It also read CEPA at source: **9.28%–10.88%** in normal conditions, and the 12–15% above is CEPA's *stressed-market* range of 12.23%–14.94%. It read Ofgem's Aug 2023 decision too, which is a cost of capital and not only a margin: **12.3%**, applied to capital employed of £358 per customer from 1 Oct 2023. `company/analytics/clv_three_horizon.py::discount_rate_at` has carried the dated rate since `63f7faeba1`: 10% to 30 Sep 2023 and 12.3% from 1 Oct 2023, with every aggregate also stated at 9.3% and 12.3%. The "held until a CLV build reads it" condition was therefore already met. What stays a GAP is the company's OWN cost of capital, which the practitioner row above covers (no GB supplier publishes one). Of the three 8% copies, `clv_sensitivity_model.py` and `switching_cba.py` now take `DISCOUNT_RATE` from that module. `commitment_actual_forecast.py` still carries 0.08 because two of its tests compute their expected values at 8%: `test_h3_clv_matches_period_by_period_sum` and a float-exact −30% signal boundary. It moves at EP1's ADOPT step for that file. The published page's "placeholder at 8%" line is corrected in the same commit.

**Found in passing.** `switching_cba.py`'s `future_clv_if_retained_gbp` multiplies the whole stream
(`annual_margin × years`) by a single end-of-term factor. That is not a discounted sum of yearly margins. Read at
the build. It is recorded here and not fixed.

### G13. Does paying by direct debit cause lower arrears, or do households that would pay anyway choose it (depth: detailed, held)

Taken from the queue on 10 Dec (drawn item `knowledge-queue-who-lives-where`). The page *Who lives where* states the
gap: payment method marks money risk (prepayment households are fuel poor at 2.5 times the direct-debit rate), and
"nothing published says how much of that association the method causes and how much comes from which households
choose it". The knowledge-map row on bad debt by payment method already says the cap's per-method allowance is
selection-confounded. The world carries the split as director-curriculum diagnostics
(`simulation/dd_attribution.py`; `docs/market_research/dd_attribution_confound_w2_10.md` records "no published
decomposition"). This entry checks that absence and lists what bears on it.

**What the quantity is.** Two things, measured apart. (a) The causal effect of moving a given household onto DD on
its missed payments and arrears (the treatment). (b) The share of the observed DD-against-the-rest arrears gap
that is that effect, the rest being who selects in plus who is moved OFF DD after failing (reverse causation:
suppliers move failing payers to prepayment). A third, separate effect runs the other way: automatic payment may
raise USE, because the bill is not looked at.

**Q.** Is there a published estimate of (a) or (b) for GB domestic energy, or for any recurring automatic payment
whose behaviour transfers?

| Candidate | Year · countries | Grade · transferability | Verdict | What it bears on |
|---|---|---|---|---|
| Guttman-Kenney, Adams, Hunt, Laibson, Stewart, *The semblance of success in nudging consumers to pay down credit card debt* (NBER w31926) | 2023 · GB, US | RCT · B | ABSTRACT | **The nearest causal evidence for (a).** A UK field experiment cut Autopay enrolment from 36.9% to 9.6%, and "the nudge lowers Autopay enrollment resulting in increasing missed payments". The treatment exists and has the expected sign. It is credit cards, not a utility bill, and the effect size is not in the abstract |
| Gathergood, Sakaguchi, Stewart, Weber, *How do consumers avoid penalty fees? Evidence from credit cards* (Management Science) | 2020 · GB | OBS (UK card panel) · B | ABSTRACT | Late fees fall over card life "wholly due to some consumers adopting automatic payments after a late payment event". Non-adopters keep a high fee rate "despite exhibiting ample levels of available liquidity". **Selection runs both ways**: adoption follows a failure, so a cross-section of autopay against manual understates the treatment for adopters and mixes in who adopts |
| Sakaguchi, Stewart, Gathergood, Adams, Guttman-Kenney, *Default effects of credit card minimum payments* (J. Marketing Research) | 2022 · GB, US | OBS + experiment · B | ABSTRACT | Automatic payment set at the minimum displaces larger manual payments. **An automatic amount anchors what is paid**: bears on a fixed DD set too low, not on arrears directly |
| Sexton, *Automatic bill payment and salience effects: evidence from electricity consumption* (REStat) | 2014 · US | OBS (utility panel, within-customer) · B | ABSTRACT | Enrolment raises residential electricity use by 4.0%, and by 6.7% on bill-smoothing programmes for low-income customers. **Automatic payment has a treatment effect on use, in the direction that raises the bill.** US billing and price salience differ from GB DD, so it is an analogue only |
| Burlinson, Giulietti, Law, Liu, *Fuel poverty and financial distress* (Energy Economics) | 2021 · GB | OBS (survey panel, by its authors' field) · B | LISTED (no abstract in the index) | May carry payment method beside financial distress in a GB household panel. Not read |
| Bonan, D'Adda, Mahmud, Said, *Nudging payment behavior: PAYG off-grid electricity* (World Bank Econ. Review) | 2023 · PK (GB, IT authors) | RCT · B, weak | ABSTRACT | Disclosing payment flexibility raised cancellation and planning help offset it. Inattention and commitment drive payment outcomes. Far from GB DD |
| Kosse, *An empirical analysis of bill payment choices* (Bank of Canada) | 2021 · CA | OBS (survey) · B | ABSTRACT | Who chooses automatic payment varies with demographics, finances and attitudes. **Evidence of selection into the method**, with no outcome measured |
| Ofgem, price-cap debt-related cost allowance by payment method (Dec 2024, appendix 2) | 2024 · GB | regulator · UK | READ (knowledge map) | DD 1.4%, standard credit 6.5%, PPM 0.6%. Averaged over who pays that way, so selection and treatment together. It sets the gap's size, not its split |
| Ofgem, *Direct Debit Arrangements* (Ref 26/09, 2009) and the "shift to direct debit has reduced the numbers of customers who fell into arrears" remark | 2008–09 · GB | regulator · UK | READ (W2_10) | The surface correlation, stated by the regulator without a decomposition |
| OpenAlex, four queries (below) | 2012– · GB and all | — | SEARCHED | Nothing on GB energy |

**ABSENCE (provisional): no published estimate, for GB energy, of how much of the DD arrears gap DD causes.**
- *Searched:* OpenAlex on 10 Dec, each query UK-restricted and unrestricted, from 2012: "direct debit arrears
  energy selection" (GB 34, all 448), "automatic bill payment electricity" (GB 2,037, all 26,942), "payment method
  energy debt causal" (noise), "autopay default arrears" (GB 6, all 8). The direct sources were W2_10's Ofgem pages.
- *Closest:* the UK credit-card work above. It shows the treatment is real and has the expected sign (an RCT), and
  that adoption follows failure (a panel). Neither is a utility bill, and neither decomposes a cross-sectional gap.
- *Why they fall short:* the outcome is a card's missed payment, not energy arrears. The amount is chosen by the
  cardholder, where a fixed DD is set by the supplier. And a GB energy population is moved off DD by its supplier
  after failure, a selection route that card data does not have.
- *Still to read:* Burlinson et al. (2021) in full. The CREDS, Citizens Advice and BIT seeds for any GB DD trial.
  Ofgem's debt and payment-method consultations for any split they estimated and did not headline.
- *If it holds:* the split stays a curriculum diagnostic, as W2_10 carries it, and is never claimed as measured.
  Two things change from this search. First, the world's non-zero treatment (`_DD_TREATMENT_MULT = 0.85`,
  `simulation/dd_attribution.py:176`) has the sign the UK RCT shows, so **zero treatment is not the safe reading**
  (K2). Its size is still not sourced, and a sweep should keep it above zero. Second, Sexton's 4% says automatic payment can raise use. A DD business case then has a cost side the
  world does not carry today. That is recorded here and is not built.

## The steer's GLM question: do our world checks test against data held back from fitting?

First pass, 11 Nov. It is mixed, and this is not yet a census of every world check.

- **Held out:**
  - The grid-carbon future (`sim/grid_carbon_future.py`, `HELD_OUT_YEAR = 2025`) chose its model and
    regime rule by fitting on earlier years and grading on 2025.
  - The price engine's residual-demand axis was chosen by year-held-out error (the comment at
    `sim/price_engine.py:206`).
- **In-sample, by construction:**
  - The world's departure level is fitted to the published switching band
    (`tools/fit_year_level_anchor.py`).
  - Its acceptance test,
    `tests/architecture/test_switching_rate_commons.py::test_the_worlds_realised_departure_rate_is_inside_the_published_band`,
    grades it against that same band.
  - That is legitimate as calibration, because inside 2016–2025 the level is ground truth (the third
    wall). It is not validation, and the knowledge map's own row says so ("in band in 6 of 8 IS NOT
    A VALIDATION RESULT").
- **Still to do:** a census of every fitted world quantity and the data it is graded against, with
  each marked held-out, in-sample or ungraded. It is listed here, not built.

## The queue: gaps with no candidates listed yet

These GAPs are stated on the published knowledge pages (`site/data/knowledge_topics.json`) and in
`knowledge_map.md`. Each needs its search question and candidate list. Most are GB rules or
supplier operations (grade R), where scholarly search will find little, and the absence should be
recorded as such.

The queue is empty: its last entry, who lives where, became G13 on 10 Dec. Each new gap goes here as one
bullet, because every bullet in this section is drawn as a work item.

The **Z.ai entry** (11 Nov) is software practice, so it is in part one.

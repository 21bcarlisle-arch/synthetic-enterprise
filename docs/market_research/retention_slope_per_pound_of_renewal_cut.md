# How much P(stay at renewal) moves per pound of renewal-price cut: the published record against the world's slope

**Knowledge:** how-households-behave-toward-a-supplier

**Read 2026-10-08** for atom `B8_discovered_price_sensitivity_holdout`, claim
`b8-source-the-real-retention-slope-per-pound-of-renewal-cut`. Opened by
`docs/staging/records/SEAT_FINDING_B8_NO_CUT_SIZE_PAYS_IN_THIS_WORLD_BECAUSE_THE_STAY_BOUGHT_PER_POUND_FALLS_AS_THE_CUT_GROWS_2026-10-08.md`,
which found that no uniform renewal cut pays. The world's slope is about 0.0015 of P(stay) per £/MWh.
For a cut to pay at a 14% margin the slope would need to be about 0.0062, and at a 1.9% margin about
25 times the world's.

## 0. The quantity, stated before any source

> At a renewal, how much does one household's probability of staying with its supplier rise for
> each £ per year by which that supplier's renewal price is cut relative to the best price the
> household could get elsewhere?

Three properties of this quantity separate it from the figures nearby:

- **It is a slope within one household, at one moment of choice.** A market-level curve of switching
  rate against "savings available" across years is a different quantity (quantity A in
  `household_switching_response_amplitude.md` §0), and dividing one by the other does not convert it.
- **It is measured at renewal, a moment of choice.** Every published gradient is measured on the leave
  side: P(switch) against a saving shown or available elsewhere. A cut of £X narrows the gap to the
  market by £X, so the two sides mirror each other *for a household that compares prices*. For one
  that does not compare, both are zero.
- **The horizon is the decision**, not 30 days.

### Units

The B8 decision set is electricity-only (`simulation/coin_drawn_decision_set.py`). Its drawn
households were measured this pass: `draw_households(101, 2016–2024, 1000/yr)` gives 6,634 households
with a mean EAC of **2,540 kWh** (median 2,476, p10 1,538, p90 3,831). The cut is ex VAT.

| | per £/MWh | per £/yr ex VAT (÷ 2.54) | per £100/yr |
|---|---|---|---|
| world, £2.5 cut (£6.35/yr) | 0.00166 | **0.00065** | 6.5 pp |
| world, £7.5 cut (£19/yr) | 0.00152 | **0.00060** | 6.0 pp |
| world, £30 cut (£76/yr) | 0.00123 | **0.00048** | 4.8 pp |
| break-even, 14% margin | 0.0062 | **0.0024** | 24 pp |
| break-even, 1.9% margin | ~0.045 | **~0.018** | ~180 pp (impossible) |

At the 1.9% floor the break-even slope is above 1 for any cut over about £60/yr, so it cannot be met
at all. **Only the 14% case is a live question.** In that case the real slope would need to be about
**0.0024 per £/yr, or 24 pp per £100**.

## 1. What the published record holds

| source | population and moment | what it measures | gradient | per £/yr |
|---|---|---|---|---|
| **Deller, Waddams Price, Giulietti, Loomes, Moniche & Jeon (2021)**, *Switching energy suppliers: it's not all about the money*, Energy Journal 42(3). Read from `ueaeprints.uea.ac.uk/80216/2/Published_Version.pdf` | Which? *Big Switch* 2012, collective auction. n = 86,904 decisions, 7,367 in the surveyed subsample. All had **opted in**; accepting needed one small step | P(accept the best offer) against the £ annual saving it showed. Probit, quadratic in saving. Average marginal effect, Table 3 | **1.6 pp per £10** (1.3–1.4 pp outside the filtered subsample) | **0.0013–0.0016** |
| same paper, Fig. 1, raw bins (§3) | same | switch rate by saving bin | £0–20 → £100–120: **+24 pp**; £100–120 → £300–320: +12 pp (survey subsample: +36, +10) | first £100: **~0.0024**; next £200: **~0.0006** |
| **Ofgem CMOL technical annex** (Nov 2017) §12, already read in `how_households_respond_to_supplier_contact.md` | SVT customers over 1 year, 2 suppliers, n = 137,876, contacted and control | 30-day switching against the saving shown on the letter. Pooled OLS. Saving not randomised | 0.52 pp per £100 | **0.000052** (30 days) |
| **Ofgem CMOC** (Sept 2019) §3.42, same file | default tariff, 5 suppliers, contacted arms only | 30-day switching against potential saving | 1.3 pp per £100 ("relatively modest") | **0.00013** (30 days) |
| **CMA Energy Market Investigation, final report** (June 2016), read in full text this pass | — | — | **No switching-on-saving gradient is published.** Its "elasticity" passages (§7.9, §8.8) are about the price elasticity of *consumption*, not of switching. | — |

Deller's exit-fee result is the same instrument read the other way. An exit fee of about £50 cuts
P(switch) by 17.3 pp, which equals about **£120 of saving**. Households in the act of choosing weigh
a penalty they can see at more than twice its face value.

## 2. Set beside the world

**The world's slope, about 0.0006 per £/yr, sits inside the published range and towards its
middle.** It is:

- about **4–12× steeper** than the two population gradients for default-tariff stock (CMOL, CMOC).
  Those are 30-day windows on mostly uncontacted households, and most of those households were not
  choosing at all;
- about **2.5× flatter** than Deller's marginal effect for households that had opted into a switch
  and were looking at an offer;
- about **4× flatter** than Deller's raw first-£100 bin. **That bin is the only published figure
  as steep as break-even at 14%.**

**The shape agrees.** Deller's curve is concave: most of the response comes in the first £100, which
is why they fitted a quadratic. The world's slope per £ also falls as the cut grows, from 0.00065 to
0.00048. Two records with independent provenance bend the same way.

## 3. What this establishes, and what it does not

1. **The published record does not show that the world's slope is too flat for a uniform renewal cut
   to pay.** The only figure at break-even is a raw cross-bin difference, and it comes from a
   population that had opted into switching and was looking at a concrete offer. In those bins the
   saving rises with consumption, and consumption is correlated with engagement. Deller's own
   regression, which controls for some of this, gives about 0.0016, which is two-thirds of
   break-even. A uniform renewal cut is offered to *every* renewer, most of whom are not at that
   moment of choice. The figures for that population are an order of magnitude flatter. **On the
   published evidence, the B8 finding that no uniform cut pays stands.**
2. **The population where the published slope is steepest is the one a save offer reaches.** It is
   made up of households that have started to act. Deller's 0.0016 is about 2.7× the world's. If
   renewal-time leavers resemble collective-switch opt-ins, a cut offered to them would be priced
   near break-even at the top of the margin bracket, before counting the low `p0` that makes a save
   offer cheaper anyway (curve finding, *What this does and does not say*). This supports the
   **save-offer shape** the curve finding sent to the director. It does not settle it: whether
   real retention desks make save offers, and to whom, is still a practitioner question.
3. **No published GB source gives the quantity in §0 causally.** No GB study has randomised a renewal
   price and measured staying. Every gradient above is observational in the saving (CMOL, CMOC,
   Deller), and every one is measured on the leave side. The world's slope therefore stays *ours*:
   it is consistent with the record, but the record does not establish it. Carry it that way.
4. **The world's slope has a lineage this exposes.** The renewal response is
   `churn_position_multiplier` (`simulation/market_switching_propensity.py`). It is built on the
   piecewise savings-to-switching curve in `churn_price_elasticity.md` §4, which is a **market-level
   curve across years** (quantity A) applied as a within-household response (quantity C). That the
   result lands inside the published within-moment range is a coincidence of calibration, not a
   derivation. If anyone rebuilds the curve, Deller's concave AME (0.0013–0.0016 per £ near £100,
   opted-in choosers) and CMOL/CMOC's 30-day population figures (0.00005–0.00013) are the two ends
   it should be graded against.

5. **GAP (2026-11-21): the standing book holds no renewal out, on either retention desk.** Point 3
   says no published source gives the slope causally, so the company's own holdout is the only
   instrument that can. Both coins exist and are blind (each reads only the account id and the
   day: `discovered_price_sensitivity.holdout_arm`, `competitive_pressure.save_holdout_draws`).
   But both sit behind switches that are off in every standing policy (`retention_runs_holdout`,
   `retention_save_rate_learned_against_holdout`). Since 2026-11-21 the book says so per desk and
   year (`retention_holdout_by_desk_year`). **Built 2026-11-21, default-off:** the holdout assignment
   is drawn blind, BEFORE any treatment is decided, at the share `save_holdout_share` derives
   (0.272 on its §9e inputs), behind one switch (`retention_holdout_drawn_blind_before_treatment`,
   off on every standing policy). The coin (`growth_desk.retention_blind_holdout_draws`, salted
   apart from the other two) is flipped over every renewal the desk considers, ahead of the cut,
   the guard and either other coin. A held renewal loses the proactive approach only; its re-fix
   tariff and end-of-fix notice are the same as the treated arm's. With the switch on, the book adds
   `retention_holdout_by_desk_year["blind_approach"]`, both arms per year, as intention to treat.
   With it off, the book is unchanged. No standing run has turned it on yet. **2026-11-23:** the
   director ruled holdouts yes (22 Nov). The standing policy's switch-on is one named flag,
   `B8_BLIND_HOLDOUT_ON_IN_THE_STANDING_POLICY`. It is ready and off, and it is pre-registered with
   its off-rule in `docs/staging/records/SEAT_PREREG_B8_THE_HOLDOUT_SWITCHED_ON_IN_THE_STANDING_POLICY_2026-11-23.md`.
   That record also finds that a standing book of about 100 considered renewals reads the approach's
   effect to about ±0.20, against the +0.035 the 0.8 slope implies. About 7,800 are needed. One book
   can sign the effect, not size it. Unknown, and so not a value to
   pick: the share a real GB retention desk holds out. No published source was found, so it is a
   practitioner question (K4).

   **Searched 2026-11-21 for that share and for whether holdouts are standard practice. Result:
   nothing published gives the share. Nothing found forbids a holdout or requires one.**
   - **The regulation is SLC 22B, not 22C.** The ban on acquisition-only tariffs (SLC 22B, in force
     14 Apr 2022) requires a supplier to make every tariff available to new and existing customers.
     Ofgem's market-wide derogation (decision and Directions, 7 Apr 2022) lets suppliers offer
     **Fixed Retention Tariffs**: fixed-term tariffs "only available to Existing Customers with the
     aim of retaining the loyalty of customers". Ofgem has renewed the ban in each review since,
     most recently in Nov 2026 (*Renewing the ban on acquisition only tariffs after March 2027*,
     decision). Its renewal papers describe retention-only deals as cheaper than the tariffs open to
     new customers. **No search reached a licence text that sets a retention-offer holdout either
     way.** *(Corrected 2026-11-30: ¶7 is now read. It does not require an FRT to reach every customer.)*
     The Directions' ¶7 sets two conditions, and both are reporting duties: report any change of
     circumstances, and notify the Authority of reliance within 5 days. ¶3(a) limits who an FRT may be
     available *to* (Existing Customers only). It does not set who it must reach. Ofgem's 13 Nov 2025
     renewal decision leaves the Directions unchanged to 31 Mar 2027 (¶3.14) and records eligibility
     as an open design question (¶3.7). The text and its citations are in the commons:
     `docs/domain_artefact_library/regulatory/slc_22b_fixed_retention_tariff_derogation.md`. The
     holdout as built still withholds only the proactive approach. It never withholds the re-fix
     tariff or the reactive save from a customer who asks. The SLC 22C end-of-fix notice is owed to
     every customer. GAP: SLC 0 (fair treatment), as it applies to a randomised approach, has not
     been read. Sources: ofgem.gov.uk, *Market-wide Derogation Direction and Decision letter*
     (2022-04); *SLC 22B Derogations – Guidance* (2022-03); *Renewing the ban on acquisition only
     tariffs after March 2027 decision* (2026-11).
   - **Published practice is the design, not the share.** Ofgem's own trials hold out a no-contact
     control as standard. CMOL (2017) randomised 137,876 SVT customers into three arms, with 1.0%
     switching in the control arm against 2.4% (Ofgem-branded letter) and 3.4% (supplier-branded).
     The Database/Best Offer Letter trial and the 2018-19 collective switch trials did the same.
     These test prompts to *leave*, not a supplier's offer to *stay*, and their arms were set by
     power, not by any standing rule. Outside energy, the one published field experiment on a
     proactive retention offer is Ascarza, Iyengar & Schleicher (2016), *JMR* 53(1):46-60: about
     65,000 mobile customers, with randomised treated and control groups. Churn over three months
     was **10% among customers offered a better plan, against 6% in the control**: the offer raised
     churn. That is the published case that a retention treatment with no held-out twin cannot even
     sign its own effect. The Orange Belgium churn benchmark (arXiv 2312.07206) draws its control as
     a random subset of the high-risk pool. Neither publishes a share as a rule. Practitioner
     write-ups quote 5-20% unsourced, and that range **is not used here**.
   - **What this means for the build.** The share should not be a number picked from practice. It
     is already **derived**: `company/crm/competitive_pressure.save_holdout_share` gives the
     smallest share at which one year's offers resolve the break-even difference in loss rate, and
     0.5 when no share can do so in a year. The default-off blind holdout can take that
     power-derived share. It needs no outside figure. What stays a practitioner question (raised
     with the director, 21 Nov) is narrower. Do GB suppliers hold renewals out of their retention
     offers at all? And does the Fixed Retention Tariff derogation's ¶7 allow withholding the
     proactive offer? The director answered the first with "Yes to holdbacks" (22 Nov). ¶7 was read
     on 30 Nov: it sets no reach requirement (above). The standing-policy switch flips on that
     reading, under its pre-registered off-rule.

## 4. Sources tried and not used

- **Giulietti, Waddams Price & Waterson (2005)**, *Consumer choice and competition policy*, Economic
  Journal 115(506). This is stated *required* savings in the 1999-era gas market (~700 respondents).
  It measures a threshold, not a slope, and the paper was not read beyond its abstract this pass.
- **The CMA 2016 customer survey (Appendix 9.1)** asks about stated willingness, not a gradient.
  Not read for this question.

# Pounds or percent: the scale a GB switching decision keys on, and which scale each side of our model uses

**Knowledge:** how-households-choose

**Research completed 2026-12-02, delivery seat.** Atom: `PB5_pounds_or_percent_resolved` (director,
2026-08-28, P5). Built on the Ofgem/BMG reading in
`docs/market_research/is_there_a_bill_level_at_which_switching_rises.md` §2 and
`docs/staging/done/WORKER_FINDING_THE_WORLD_PRICED_IN_PERCENT_WHEN_HOUSEHOLDS_DECIDE_IN_POUNDS_2026-08-27.md`.
This page does not repeat that evidence at length. It adds the two outside anchors the director
named (the cap headline and how comparison is presented) and records the scale each leg of the
model uses today.

---

## 0. What "the scale" means here

A price decision has two inputs: how far our price sits from an alternative (a **differential**,
naturally a percentage of a unit rate) and how much energy the household buys. **The scale is the
unit the differential is turned into before the household's response is applied.**

- **Percent-keyed:** two households at the same percentage differential respond identically,
  whatever their consumption.
- **Pound-keyed:** two households facing the same **annual pounds** respond identically. At a given
  percentage, a bigger consumer responds more, because the same percentage is worth more pounds.

The test that tells them apart is the **invariance**, not the direction: on a pound-keyed leg,
(10%, £1,700 bill), (5%, £3,400) and (20%, £850) all give one response.

What this is NOT: whether a big bill makes a household more eager to switch at a given pound
saving. That is a **level** question, and the evidence says it barely does: the spend–propensity
correlation is −0.07 to +0.05 (Ofgem/BMG Table 3; see the sibling page). Pound-keying scales the
differential; it adds no level term.

## 1. The evidence: households decide in pounds

| Anchor | What it says | Source |
|---|---|---|
| Ofgem/BMG conjoint, n = 3,235, fieldwork Mar–Apr 2024 | *"consumers value savings in absolute terms rather than in proportion to their bill… i.e. £150 and not a 3% saving — particularly for customers with higher energy outgoings."* Savings carry 41% of the feature importance. | Ofgem / BMG, *Understanding Consumers' Energy Tariff Choices*, Jul 2025 (quoted in the sibling page §2) |
| The cap headline | Each cap announcement is headlined as an annual pound figure for a typical household. For example: £1,137 a year for typical dual fuel on direct debit (1 Jan 2019), and about £1,717 a year (Oct–Dec 2024). | `docs/market_research/tariffs_and_the_default_tariff_2026-10-25.md` (Ofgem decision overview, Nov 2018; HoC CBP-8081); `practitioner_questions_as_assumption_toggles.md` |
| The regulated comparison unit | The figure suppliers and Confidence Code–accredited comparison sites put tariffs side by side on is the **Estimated Annual Cost**: a household's projected cost over the next 12 months on a tariff, **in pounds**. A saving is the difference between two such figures, which also makes it pounds. Since December 2017 the methodology is the site's or supplier's own, within Ofgem's criteria. | Ofgem, *Decision: Estimated Annual Cost for domestic consumers* (Dec 2017), https://www.ofgem.gov.uk/publications/decision-estimated-annual-cost-domestic-consumers ; Ofgem, *Revised Ofgem Confidence Code* (Dec 2017), https://www.ofgem.gov.uk/confidence-code |
| The detriment measure | The CMA sized the domestic detriment as a pound gap between the price paid and a competitive benchmark, not as a percentage. | CMA, *Energy market investigation: final report* (2016), §124–§280; see `a_save_offer_against_the_switching_rules_and_the_seam.md` |

**Verdict: settled, pounds.** The one study that measured the household's own decision says pounds.
Every figure a household is shown (the cap headline, the comparison figure, the saving) is an
annual pound figure. Nothing found points the other way.

**GAP (labelled, not load-bearing):** I found no Ofgem rule that **requires** comparison sites to
present a saving in pounds rather than as a percentage. The Confidence Code text found requires
messaging to be "prominent, clear and intelligible" (2015 Code), and the comparison quantity it
standardises is the pound EAC. That every major site headlines "save £X a year" is practitioner
knowledge plus the EAC unit, not a cited rule. It does not change the verdict, because the
conjoint measures the decision directly.

## 2. What each side of the model uses today (read 2026-12-02, origin/main f24cadd52a)

| Leg | Side | Scale today | Where |
|---|---|---|---|
| Renewal / loss decision | world | **£, exactly**: the differential × this household's own trailing billed £ (both fuels) | `simulation/customer_events.py` `churn_position_multiplier(felt, annual_bill_gbp=_bill_scale_for(…))` |
| Contact response | world | **£**, own bill | `simulation/contact_response.py` |
| Acquisition (a prospect taking our quote) | world | **%**: every prospect is scaled by the one market-average `CALIBRATION_ANNUAL_BILL_GBP = 1700` | `simulation/acquisition_funnel.py` `offer_position_multiplier(felt)` with no bill |
| `offer_/churn_position_multiplier` fields on the renewal record | world | % (market bill) | `simulation/customer_events.py` record fields. Diagnostic only, never a decision input |
| Renewal churn belief (the rate term) | company | **£ at a fixed rate**: own-move % × own metered kWh / a published reference kWh (2,500 elec, 9,500 gas), capped at 4× | `company/crm/churn_model.py` `size_scale` |
| B8 learned price-response correction | company | **%**: `delta × own_move`, with no size term | `company/crm/enriched_churn_estimate.py` → `company/pricing/discovered_price_sensitivity.learned_correction` |
| Retention cut | company | **£**: staying bought per annual pound of cut | `company/pricing/discovered_price_sensitivity.stay_per_pound` |
| Acquisition budget | company | size-blind: takes no customer id | C29 (its own row) |

Measured at real inputs, 2026-12-02:

```
WORLD churn_position_multiplier              bill £600   £1,700   £3,400
  +5% dearer                                    1.12      1.34     1.96
  +10% dearer                                   1.24      1.96     3.20
  (10%,£1,700) = (5%,£3,400) = (20%,£850) = 1.96   <- pound-invariant, exactly

COMPANY estimate_churn_probability, resi elec, no_debt, tenure 3
                    1,250 kWh  2,500 kWh  5,000 kWh  12,000 kWh
  +0%                 0.049      0.049      0.049      0.049   <- no level term from size
  +5%                 0.069      0.089      0.129      0.209
  +10%                0.089      0.129      0.209      0.369   <- 12,000 kWh sits on the 4x cap
  (10%,2,500) = (5%,5,000) = (20%,1,250) = 0.1292   <- invariant on % x kWh
```

**The renewal decision agrees across the wall.** The world keys on the household's own pounds. The
company keys on % × kWh, which is pounds at a fixed unit rate. The rate cancels on purpose, so the
price deck cannot move the company's scale. Neither side adds a level term for size. The company's
4× cap (10,000 kWh elec, 38,000 kWh gas) is a bound the world does not have, so for the largest
homes the company under-reads the response. That is an error in the conservative direction for a
thesis that says large homes are worth chasing (F11).

## 3. Where the scales disagree, and what is owed

1. **World acquisition is percent-keyed (fidelity defect, world side).** A prospect's response to
   our quote uses £1,700 for everyone, so a large home is not cheaper to win in the world. That is
   the half of the director's P5 point ("a large home is far cheaper to win") that the world cannot
   currently express. The docstring's reason ("a prospect whose consumption is not yet known") is
   about the **company's** knowledge. It is not a reason for the **world**: the world knows its own
   prospect, and the household is shown its own EAC in pounds. The fix is a baseline fidelity
   change, decided blind to company results, and it needs the funnel to carry a per-prospect bill.
   Owed as a finding, not done here.
2. **The company's B8 correction is percent-keyed on a pound world.** The slope is learned per unit
   own-move, pooled over the book's size mix. Applied unscaled, it over-corrects small homes and
   under-corrects large ones. The repair is to learn and apply it per unit of `size_scale × own_move`,
   the same quantity the rate term already uses. That is an exposure change, not a new constant.
   Owed as a finding.
3. **Company acquisition is size-blind.** This is C29's own subject, "acquisition budget takes no
   customer id". PB5 now gives C29 the answer it was waiting on: when the budget learns a customer,
   it should value that customer in pounds.

## 4. The control

`tests/simulation/test_the_decision_scale_is_pounds_on_both_sides.py` keys to the property in §0,
not to today's numbers. On both renewal legs, equal annual pounds give an equal response, and at a
fixed percentage the response rises with size. A percent-keyed leg fails the first assertion. A
leg that dropped the scale altogether fails the second. It also asserts that size adds no level
term at parity, so a pound-keying cannot be faked by adding a size intercept.

## 5. §3.2 is built, behind a switch (2026-12-02)

`DecisionPolicy.learn_price_response_in_pounds` (default off) books and applies B8's correction per
`own_move × churn_model.rate_response_size_scale`, the rate term's own exposure. One function,
`discovered_price_sensitivity.correction_exposure`, serves both the learning site and the
application site, so they cannot drift into different units. The control in §4 now covers the
learned leg at both sites: equal pounds book equal exposure, equal pounds get equal belief, and
the percent-keyed arm is shown to fail both. The pair that would turn the switch on is
pre-registered in `docs/staging/records/SEAT_PREREG_B8_CORRECTION_IN_POUNDS_2026-12-02.md`. It has not
been run.

## 6. §3.1 is built, behind a switch (2026-12-02)

`simulation.live_population.WIN_A_PROSPECT_IN_ITS_OWN_POUNDS` (default off) puts each prospect's
own annual bill on the campaign's offer: ex-VAT, at the market's cheapest deal, plus a year of the
cap's standing charge, across the fuels the home takes (`prospect_annual_bill_gbp`). The funnel's
quote→application stage feels the differential against that bill, which is the renewal leg's own
scale. Measured on the drawn prospects (seed 20260724): the 2018 median bill is £671 and the 2024
median £1,258, both under the old £1,700. So the switch also **damps** the win response in every
year to 2021. That is a level change, not only a size slope, and it is pre-registered as such:
`docs/staging/records/SEAT_PREREG_THE_WIN_LEG_IN_THE_PROSPECTS_OWN_POUNDS_2026-12-02.md`. Not run.
The control in §4 now covers the win leg at its three links: the funnel, the campaign's hand-off
and the offer.

**GAP:** both world legs are ex-VAT, while the household is shown an inc-VAT figure. That
understates the pounds felt by 5% on both legs alike.

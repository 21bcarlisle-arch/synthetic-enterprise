# How long after a renewal offer a supplier can score whether the household stayed

**Knowledge:** acquisition-and-retention-economics

*Delivery seat, 2026-12-08 (K8, before the build). Asked by direction
`b8-state-the-claim-and-establish-the-retention-outcome-window` and by B8's first blind Expert Hour
(2026-10-11, Q10). It sets `company/pricing/discovered_price_sensitivity.RETENTION_OUTCOME_WINDOW_DAYS`,
which was `None` with a named gap from 2026-10-11 to today. The knowledge map's row *a retention
outcome window* is amended beside its claim.*

## 0. The answer

The question splits in two. The two halves have different answers, so they are kept apart:

1. **When the supplier can score whether the household stayed at the decision itself.** A household
   that had already signed with a rival when it answered the renewal is not lost on that day. The
   loss arrives later, at the switch's effective date. The licence bounds that lag unless the
   household asks for a later start: **at most 35 days, 2016 to July 2022, and less after.** This is
   ESTABLISHED, from SLC 14A (§1).
2. **How long after the decision a later departure still counts against it.** This is a practice
   question: "six or twelve months" in retention reporting. **NOT ESTABLISHED.** No licence condition,
   Ofgem decision or published practice sets it (§2). It stays a GAP.

B8 estimates the effect of a renewal offer on that renewal's decision. That is half 1, so the
window is set to **35 days**: the first day by which every departure the decision could already
contain has taken effect under the licence. A departure after that is a new decision and is not
counted against this renewal. That is a design choice, made in §3, and it does not answer half 2.

## 1. What the rules require (read from the regulation commons)

Source: `a_save_offer_against_the_switching_rules_and_the_seam.md` §1. That section quotes Ofgem's
consolidated Electricity Supply SLCs (R1 there). Ofgem's own switching documents were re-checked for
the pre-2022 wording on 2026-12-08:

| Rule | What it says | Lag from contract to switch |
|---|---|---|
| SLC 14A.1 before 2022-07-18 (three-week switching, in force from 2014-12) | the gaining supplier "must take all reasonable steps to complete a Supplier Transfer within 21 days of the Relevant Date". Exception: "the Customer requests that the Supplier Transfer be completed at a later date" | Relevant Date is the day after the contract, or the end of cooling-off. Ofgem's 2019 licence guide gives the triggers as the end of the cooling-off period, the day the parties agree to proceed early, or 14 days after the contract. **At most 14 + 21 = 35 days.** |
| SLC 14A.1 from 2022-07-18 (faster switching, CSS) | "within five Working Days of the Relevant Date". For a domestic household that has not asked to start inside cooling-off, that is the earlier of cooling-off expiry and "the period of 14 days from entering into the Contract" (14A.3(f), 14A.4A) | **14 days + 5 working days**: about 21 calendar days, and up to about 25 over Christmas and New Year |
| Consumer Contracts Regulations 2013 (cooling-off) | 14 days to cancel a distance or off-premises contract | the 14 in both rows |
| REC Schedule R2 2.6 | proposed effective date "no more than 28 days after" the switch request | bounds only a *requested later* date once submitted |
| Exception in both regimes | the household asks for a later start ("a chosen date up to four weeks later. Not all providers offer this", MoneySavingExpert, 17 Sep 2025) | **unbounded by the licence.** See the GAP in §4 |

**What this establishes.** Say the household had signed with a rival on or before its renewal decision
and did not ask for a later start. Then the loss takes effect within 35 days of the decision in every
year of 2016–2025. The losing supplier sees that loss on its own registration flows (a loss notice)
before the effective date. So a window of 35 days is the shortest window that scores every such
household as lost. A shorter one would count some of them as stays: after July 2022 because cooling-off
alone is 14 days, and before it because 21 days from the Relevant Date can run to 35.

Sources:
[Ofgem licence guide: switching (2019)](https://www.ofgem.gov.uk/sites/default/files/docs/2019/02/licence_guide_switching_0.pdf);
[Ofgem statutory consultation, enforcing three-week switching (2014)](https://www.ofgem.gov.uk/sites/default/files/docs/2014/04/statutory_consultation_enforce_three_week_switching_and_prevent_erroneous_transfers.pdf);
[Ofgem notice of modification of the electricity supply SLCs, switching programme (May 2022)](https://www.ofgem.gov.uk/sites/default/files/2022-05/Notice%20of%20Modification%20of%20the%20Electricity%20Supply%20SLCs.pdf);
[Ofgem GSoP 6ZA amendment decision letter (Feb 2024)](https://www.ofgem.gov.uk/sites/default/files/2024-02/Switching%20GSoP%206ZA%20amendment%20-%20decision%20letter.pdf).
The 35-day bound uses the 2019 guide's reading of the Relevant Date; the full pre-2022 SLC 14A text
was not re-read in this pass.

## 2. Published practice on a retention attribution window: not found

Searched on 2026-10-11 and again on 2026-12-08. The search covered Ofgem licence conditions and
decisions, the SLC 22C notice rules, and published retention practice. The SLC 31-series rules were
named in the brief and were not read.

- **SLC 22C** sets the end-of-fixed-term notice: 42–49 days before term end. It also sets the 49-day
  fee-free exit before the term ends. Those fix *when a household may leave without penalty*, not
  *how long after a decision a loss is attributed to it*.
- **The "six or twelve months"** comes from a practitioner case study, as advice. It is not a measured
  or regulated figure.
- **No Ofgem decision, Energy UK report or supplier disclosure** was found that names an attribution
  window for a domestic renewal.

## 3. The choice the design makes, and why

- **What is measured.** B8 asks whether the offer changed the household's *renewal decision*. It
  does not ask whether the household stayed for the year. A later departure from a re-fixed
  household is a mid-term exit, which carries an exit fee outside the last 49 days. From a household
  on the default tariff it is a free exit at any time. Either way it is a separate decision, made
  against a different price. Counting it against the renewal would mix the offer's effect with the
  market's later moves.
- **Erring against the thesis (F11).** Window choice barely moves the *difference* between the arms,
  because both arms are read at the same window. The shorter window gives the company more closed rows
  sooner, so its own holdout can move the prior sooner. That is the generous direction for the
  method. It is named here so a reader does not take the 35 days as conservative in that respect.
- **In this world** a loss after a renewal falls only at the next term or cap-period boundary. There is
  no mid-term exit and exit fees are not modelled. So a 35-day window reads the same outcome as
  "stayed at the decision", and the change only lets rows close. With the holdout off on every
  standing policy (`test_no_standing_policy_runs_the_holdout`), no published figure moves.

## 4. What is not known (GAP)

- **GAP: a requested later start.** The licence lets the household ask for a later switch date, and the
  share who do is not published (`q4_css_switch_route_share_asap` is null, in the save-offer page §1).
  If someone signs with a rival on the decision day and asks for a start more than 35 days later, the
  window counts them as a stay.
- **GAP: the attribution window as practice** (§2). This is the practitioner question already in the
  director's queue: how long after a renewal does a retention team count a loss as that renewal's?
- **GAP: gas before CSS.** UK Link timings for gas were not re-read. The licence's 21-day obligation
  applied to both fuels.

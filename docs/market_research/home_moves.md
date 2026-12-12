# Home moves: change of tenancy, change of occupier, and what a GB supplier sees of them

**Knowledge:** home-moves

*Written 2026-10-05 as step-1 knowledge work under `docs/staging/done/DIRECTOR_CANON_THE_PRIORITY_ORDER_2026-10-05.md`
(home moves is a step-5 lever). Every figure carries its source. Where the record is silent the figure
is marked **GAP**; no number on this page was chosen to fill a slot.*

---

## 1. What a home move is, from a supplier's view, and its cases

**Definition.** For a supplier, a home move is not one event. It is **a change in who is liable for the
energy at a metering point while the meter, the supply and (usually) the supplier stay put.** The
Retail Energy Code defines Change of Tenancy as the situation where "any occupier responsible for the
payment of energy bills moves out of any property (residential or commercial) and any new occupier
moves in" (as summarised by Ofgem, *Call for input: Tackling Energy Debt in the Supplier Home-Moves
Process*, 9 Dec 2025, ¶2.5). Since REC change R0155 (approved 4 Feb 2025, implemented 27 Jun 2025) the
code term is **Change of Occupier (CoO)**: "a change in the legal entity responsible for a premises"
(BP Consulting summary of R0155; Ofgem acceptance letter for R0155, Apr 2025).

One household's move therefore touches **two premises and possibly two suppliers**: a liability ending
at the old address and a liability starting at the new one. The supplier experiences these as
separate events, often weeks apart, often on different accounts, and usually without knowing they
are the same household. That is why the cases below must be kept apart: they have different
triggers, different counterparties, different money and different remedies.

**The legal frame that makes GB unusual.** "In Great Britain … it is generally accepted that consumers
have access to an energy supply immediately upon moving into a new property … without setting up an
account, agreeing to pay a bill or knowing who their energy supplier is" (Ofgem CfI 2025, executive
summary). Internationally this is unusual: "In countries such as France, Italy, Spain, Portugal,
Brazil and USA the property is disconnected in a change of tenancy event" (CfI ¶1.6 fn 1). The
supply is never interrupted, so a new occupier is supplied whether or not anyone knows they exist.

| Case | Trigger | Counterparty | Contract / price | Money at stake |
|---|---|---|---|---|
| **A. Move-out** (our customer leaves a premises) | Customer notifies, or the supplier discovers it later | The departing named customer | Their contract ends; final bill | Final bill; credit refund; **debt left on a final (closed) account** |
| **B. Move-in, unnamed** (someone new starts using energy at a premises we supply) | Nothing — supply continues | "The Occupier", identity unknown | **Deemed contract** at the supplier's deemed/default rate (price-capped) | Unbilled and uncollected consumption; the largest single source of CoT debt |
| **B'. Move-in, named** (new occupier registers with the incumbent) | Occupier contacts the incumbent | Named new customer | Deemed until they choose a tariff | An acquisition the supplier did not pay for |
| **B''. Move-in, switches away** | New occupier contracts with another supplier; switch request carries the **CoO indicator** | Gaining supplier | Gaining supplier's tariff | A loss the incumbent cannot object to on debt grounds |
| **C. Mover takes us with them** | Departing customer asks to move their account to the new address | Same customer, new premises | Same tariff if the supplier allows the transfer, else new contract | Retention of a customer at the one moment they are most likely to be lost |
| **D. Void** (premises empty between occupiers) | Move-out with no move-in | Owner / landlord | Deemed | Standing charge plus any void consumption |
| **E. Landlord / letting agent** | Agent notifies tenancy changes, or holds the account in voids | Landlord or agent | Deemed or landlord contract | Void liability; a channel to new occupiers |

Sources for the table: deemed contract on move-in — Ofgem *Guidance on Deemed Contracts*, 6 Nov 2023,
¶2.10 ("A Deemed Contract relationship will normally exist in circumstances where any type of customer
moves into new premises, and starts to consume gas and/or electricity, without agreeing a contract with
a supplier"), and statutory basis Gas Act 1986 Sch 2B para 8(1) / Electricity Act 1989 Sch 6 para 3
(¶2.16). Deemed rates capped — same guidance ¶2.19: "deemed rates for domestic customers currently fall
under the price cap requirements, as per SLC 28AD. Whilst the price cap is in effect, Ofgem consider that
compliance with the price cap alone is sufficient to comply with SLC 7.3 and 7.4." Citizens Advice
(*Moving home and dealing with your energy supply*, consumer page, accessed 2026-10-05): "You'll
automatically be put onto a 'deemed contract' with your supplier, which will be for their 'default' or
'standard variable' tariff." CoO indicator and objections — see §3. Landlord liability for voids —
see §2.4 and §6 (partly a gap).

**Liability follows the person, not the premises.** A new occupier is not liable for energy used before
they moved in (Citizens Advice, *Check if you're responsible for paying an energy bill*: "you moved in
after the energy was used"); Ofgem describes the move-in occupier as one who "has not been identified
and is not in debt in respect of energy use at that property" (CfI ¶3.7). The departing customer stays
liable "until 2 days after you told the supplier you were moving" (Citizens Advice, same page). The
statutory locus of the two-day rule was **not** located in Gas Act Sch 2B in this pass (**GAP**: cite
the licence or statutory provision before coding it).

**Other special paths** (named, not sized here): bereavement (estate liability), joint tenants,
name-change-only (no financial boundary), erroneous or fraudulent CoT (the REC R0155 work was driven by
"possible misuse of the Change of Tenancy flag and objection process" in the non-domestic market —
RECCo, *Ongoing progress to improve the Change of Tenancy process*), and legacy prepayment debt left on
a meter, which a new occupier meets at the top-up point until the supplier clears it (Citizens Advice
moving-home page: "Avoid using it until they remove any previous debt").

---

## 2. Scale, per case

### 2.1 How many households move, by tenure (England)

English Housing Survey 2023-24, *Headline Report: demographics and household resilience*, ch. 3
"Household moves" and Figure 3.4 (Annex Table 3.7), base: household reference persons resident less than
a year:

- "approximately **1.8 million households moved home** in the previous 12 months", out of **24.7 million**
  households (ch. 1, Annex Table 1.1). That is **7.3% of households a year** (derived: 1.8 / 24.7).
- Private rented (4.7m households, 19%): **680,000** moved within the sector and **159,000** new households
  moved into it.
- Owner occupied (16.0m, 65%): **331,000** within, **121,000** new households, **155,000** in from private renting.
- Social rented (4.0m, 16%): **138,000** within, **28,000** new households.
- Smaller cross-tenure flows on the figure total about 157,000 (7k, 12k, 17k, 59k, 62k); their directions
  could not be read unambiguously from the PDF text layer, so the rates below are given as a range.

**Derived annual move-in rates by destination tenure** (arithmetic on the EHS counts; lower bound counts
only the flows the text assigns, upper bound adds every unassigned cross-flow to that tenure):

| Destination tenure | Households | Move-ins in the year | Rate |
|---|---|---|---|
| Private rented | 4.7m | 839k – ~996k | **~18% – 21%** |
| Owner occupied | 16.0m | 607k – ~626k | **~3.8% – 3.9%** |
| Social rented | 4.0m | 166k – ~242k | **~4% – 6%** |
| All | 24.7m | 1.8m | **7.3%** |

So a private-rented dwelling changes occupier about **five times as often** as an owner-occupied one.
Tenure, not the household's age or income alone, is the first-order driver of the rate.

Two things the supplier must not conflate:
- **New households** (121k + 28k + 159k = 308k, **17%** of moves) create a move-in at the destination with
  **no** vacated dwelling behind them; the household they left continues.
- **Ended households** (deaths, merging into another household) create a vacated dwelling with **no**
  move-in by that household. The EHS says plainly it "cannot identify the number of households which have
  ended" (Figure 3.4 note 3). **GAP**.

A second, older, GB-wide figure: Ofgem *Consumer Engagement Survey 2016* (TNS BMRB) found **11% of all
consumers** had moved house in the last 12 months (16% of the "Switched on" segment; 25% of the younger
"Unplugged", who "are more likely to live in rented accommodation"). This is a person-level survey answer,
not a household count, and is higher than the EHS household rate; the two are not the same quantity and
should not be averaged. The internal scope brief's "~10% of households move each year"
(`docs/domain_artefact_library/scope_briefs/ADVISOR_SCOPE_BRIEF_CHANGE_OF_TENANCY_2026-08-07.md`) is
unsourced and sits between them; the EHS 7.3% supersedes it for England.

**The next edition agrees.** `simulation/arrival_route.py` already carries the EHS **2024-25** flows
(Annex Tables 1.1 and 3.7, fetched 2026-09-19): owner-occupied 611k / 16.2m ≈ 3.8%, private rented
822k / 4.7m ≈ 17.5%, social 189k / 4.1m ≈ 4.6%, against the same 1.8m headline. Two editions give the
same shape, so the tenure ratio is stable at about 4.5–5× private rented over owner-occupied.

**GAP:** Scotland and Wales mobility by tenure (the EHS is England only); the 2016–2025 time series of
the EHS mover counts (it exists in the EHS annex tables year by year and was not extracted here).

### 2.2 Seasonality of moves

**GAP — no official monthly series located.** Removal-industry marketing pages claim August is the
busiest month (~12% of annual moves) with July and September ~10% each (e.g. Clockwork Removals, *Why
August is the busiest month*). These are unsourced commercial claims and must not be coded. A usable
proxy exists but was not extracted: HMRC *UK monthly property transactions* (owner-occupier purchases
only, completions by month). The private-rented pattern (the majority of moves) has no monthly official
series that this pass found; student lets plausibly concentrate turnover in summer, but that is a
practitioner question, not an established figure.

### 2.3 Move-related churn as a share of supplier losses

**GAP for the supplier-side figure.** No published source gives the share of a supplier's account
losses that are moves. What is published:
- CMA Energy Market Investigation, Final Report (2016), Tables 8.5/8.6: "Home movers" is a named
  acquisition channel for all six large suppliers; every numeric cell is redacted (already recorded in
  `docs/market_research/continuous_behavioural_engagement_w2_14.md` §2c).
- Ofgem *Understanding Consumers' Energy Tariff Choices* (fieldwork Mar–Apr 2024, base 3,235): over the
  previous six months, 6% actively switched supplier and "A small share passively switched to a new
  supplier, e.g., by moving house or a supplier changing hands (**4%**)." Moving and supplier failure are
  bundled; the share due to moving alone is not given.
- Ofgem *Consumer Engagement Survey 2016*: of those who switched, changed or compared tariff, **9%** said
  they were prompted because they moved home (7% in the 2014 baseline); switching without comparing was
  17% among recent movers versus 6% among non-movers.

So moving is a material, passive route out of a supplier's book — of the same order as active switching
over a six-month window in 2024 — but its exact share of losses is not published.

### 2.4 Void consumption

**GAP.** No published source gives domestic void-period length or consumption. Citizens Advice guidance
says only that a departing tenant is not liable once someone else has moved in; the landlord's liability
for voids is common practice (supplier terms; Money Advice Trust response to the CfI, Jan 2026: "at what
point the landlord … becomes liable … We have seen cases [of tenants billed for a] period where the
property is empty and their tenancy has ended") but has no published sizing.

### 2.5 Debt and unbilled energy arising at a change of tenancy

- **20–40% of all domestic energy debt** is associated with change of tenancy / unnamed ("the occupier")
  accounts: "Evidence received back from suppliers suggests that this cohort of consumers may be
  responsible for between 20% to 40% of the overall debt figure" (Ofgem CfI 2025, ¶2.5). The executive
  summary adds that this share "has been stable since before the energy crisis. This suggests that some
  at least of this portion of debt is driven by behavioural factors rather than affordability."
- Scale of the total it is a share of: domestic energy debt reached **£4.43bn** by June 2025, "up 20% from
  the same time in 2024 and 71% since 2023"; nearly three quarters has no repayment plan (CfI ¶2.1). A
  typical consumer pays "around **£52 per year**" towards managing and writing off energy debt (CfI ¶2.2).
  Taken together these imply CoT-associated debt of roughly **£0.9bn–£1.8bn** at June 2025 (derived:
  20–40% × £4.43bn). That is an inference from two Ofgem figures whose definitions may not align (the
  20–40% is supplier-reported and may be on a different debt base); state it with that caveat or not at all.
- **Ofgem asked for, and does not yet have, the numbers that would size it properly**: "the number of
  unnamed accounts, average length of unnamed accounts, average debt and the overall debt associated
  with these accounts" (CfI Q1) and "the average duration for a new householder to set up an account"
  (Q2). These are **GAPs in the public record**, not only in ours. Ofgem's response was due Spring/April
  2026 (CfI ¶1.13); it was not located in this pass.
- Debt on closed accounts is a separately provisioned class: Ofgem's DRS working paper weights provision
  by "account type (Closed or Live)" (Aug 2025 §5.20; see
  `docs/market_research/how_a_gb_supplier_decides_to_write_off_a_failed_payment.md` (b)).

### 2.6 Share of new occupiers who stay on the deemed contract

**GAP.** No published figure. Ofgem says new occupiers "may occupy the property for weeks or even
months before they realise that their debt is accumulating" (CfI exec. summary; ¶2.4), which bounds the
latency qualitatively and no more.

---

## 3. What a real supplier can see (the epistemic wall)

**What it sees.**
- **The meter, not the person.** Registration is per MPAN/MPRN. The supplier's records of who lives
  there are its own account records; the industry does not tell it who the occupier is.
- **A move-out only when the customer tells it**, or when a final bill bounces, a direct debit is
  cancelled, mail is returned, or a new occupier calls. Customers are asked to give "at least 48 hours'
  notice" and a forwarding address (Citizens Advice moving-home page).
- **A move-in only when the new occupier contacts it** (case B'), or **when another supplier's switch
  request arrives carrying the Change of Occupier indicator** (case B''). The CSS reports "domestic
  switches where the Change of Occupier (COO) indicator was set, split between objected and not objected"
  (Ofgem, *CSS Service Definition*, Annex 2, Nov 2019 — the indicator is a defined CSS data item). A
  change-of-tenancy flag "indicates to the incumbent supplier that the customer is a new owner or occupier
  of the premises and the incumbent supplier should have no valid grounds to object to the transfer"
  (Ofgem, *Decision on review of non-domestic objections*, Jul 2016, fn 26 — the definition is written in
  the non-domestic decision; its application to domestic switches is the same CSS indicator). Domestic
  objections are otherwise allowed only for debt (notified and unpaid 28+ days), erroneous switches,
  customer request, or related meter points (Ofgem, *Review of domestic debt objections: our decision*,
  25 Jul 2016), and "the vast majority of objections (well over 90%) in the domestic market" are for debt
  (Ofgem, *Impact assessment on review of domestic objections*, Jul 2016). Under R0155 both suppliers must keep the evidence relied on for a CoO
  for at least one year, and suppliers are "encouraged to pause any billing activity or debt recovery
  while a CoO is under review" (BP Consulting summary of R0155).
- **Reads.** A meter read on move day if the customer gives one; otherwise an estimate. With a smart
  meter in smart mode (about **37 million meters, 64%** of all meters — CfI exec. summary) the supplier
  can take an actual read remotely on the move date. The same read closes one account and opens the next,
  so an estimate at the boundary transfers value between two people who never meet.
- **Consumption continuing after a move-out** with no named customer — a smart supplier sees half-hourly
  or daily usage at an unnamed premises; a non-smart supplier sees nothing until the next read.
- **The previous occupier's consumption history.** The settlement EAC belongs to the metering point, so
  a move-in inherits the previous occupier's EAC (`docs/market_research/how_far_a_settled_eac_sits_from_next_years_use.md`).
  For a supplier this is a trap: its first estimate of a new occupier's usage is another household's
  usage.
- **Third-party data it may buy**: credit reference "footprints" at an address are used by water
  companies to identify and bill unnamed occupiers (CfI Information Box 1); energy suppliers use tracing
  agents and CRAs for final-account debt (practice, not sized here).

**What it cannot see.**
- Who moved in, when, whether the property was empty, the tenure, whether a landlord is involved,
  whether a departing customer is moving or has died, and — critically — **whether a new customer at
  one address is the same household that left another** unless the customer says so.
- That a household is about to move. No industry flow carries an intention to move.

**Industry flows.** Electricity data flows (the D0 series under the DTC) carry reads and registration
data; gas reads go via Xoserve/the CDSP. This pass did **not** establish which specific D-flow or gas
flow carries a change-of-tenancy read or flag in domestic electricity after the July 2022 move to the
CSS, beyond the CSS CoO indicator itself. **GAP** — the internal scope brief's statement that a CoT with
the incumbent is "supplier-internal — no switching flow, no CSS message" is consistent with the record
for case B'; case B'' does carry a CSS indicator.

---

## 4. Practice

**The mover journey (what consumers are told).** Citizens Advice, *Moving home and dealing with your
energy supply*: tell your supplier at least 48 hours before; read meters on move day; give a forwarding
address; the old supplier sends the final bill "within 6 weeks", the customer has "28 days to pay", and
credit is refunded "within 10 working days of sending you the final bill". On a fixed deal, "check
whether an exit fee applies" and ask whether the supplier will "transfer your current tariff to your new
home". On arrival, the new occupier is on a deemed contract at the standard variable tariff and can
switch once responsible for the property. (The licence locus of the 6-week and 10-day timings is not
cited here; **GAP** to the SLC 27 / GSoP text before coding.)

**Home-mover retention ("take us with you").** The industry treats moving as a distinct acquisition
and retention moment — the CMA tables name a home-movers channel and E.ON's included letting-agent
relationships (CMA 2016 §8.161 fn). Whether a supplier lets a fixed tariff travel to the new address
without an exit fee is supplier policy. **GAP:** no published rate at which movers take their supplier
with them, and no published value of a home-mover retention offer.

**Debt prevention at move-out.** The tools in use are: an actual read on the day (smart), a forwarding
address, collecting the final bill by the existing direct debit, tracing agents, and placement with debt
collectors. Their effectiveness is not published.

**Debt prevention at move-in — the live policy change.** Ofgem's Dec 2025 CfI proposes letting suppliers
**switch a SMETS2 meter to prepayment mode when notified that the previous occupier has moved out**, with
guardrails: "pre-loaded credit on the meter, a zero standing charge tariff and an enhanced contact
approach" (¶2.6), credit to cover "a weekend or holiday period" (¶3.15); conditions are an existing SMETS2
meter, notification of the move-out, a deemed contract, and the account in the name of "the occupier"
(¶3.11). A working group was to run monthly from January 2026, with an outcome expected April 2026
(¶1.13–1.14). Consumer bodies pushed back on reliance on the tenant to act and on vulnerable occupiers
left on prepayment (Money Advice Trust response, 20 Jan 2026; Citizens Advice response, 20 Jan 2026,
supports reducing inadvertent debt). **This is a rule change inside the 2016–2025 window's aftermath, not
inside it**: for a run on the historical record the regime is "supply continues, deemed contract, no
remote prepay switch".

**The comparator other utilities use.** Water companies write to "the occupier" and, if there is no
contact, "use credit reference agencies to identify the 'credit footprint' at the property, subsequently
creating an account on behalf of the consumer" (CfI Information Box 1). Broadband simply is not
connected until the occupier contracts.

---

## 5. What our code does

Read-only discovery over `sim/`, `simulation/`, `company/`, `saas/` and staging, 2026-10-05. Line
numbers are at the worktree HEAD of that date.

### 5.1 The world: a "home move" exists only as a relabelling of renewal churn

- **No move event.** `simulation/life_events.py` `EventType` (≈ lines 68–82) has kit, boiler,
  insulation, job loss, baby, retirement, illness and divorce. It has no move-out and no move-in. The
  `dd_balance_book.py` docstring (≈ lines 74–80) says the same: "`simulation/life_events.py` emits no
  move event of any kind -- the SIM has no tenancy-change stream to couple."
- **What is called a home move.** In `simulation/customer_events.py::roll_lifecycle_event` (≈ lines
  1022–1027), *every* account that does not renew at a renewal point rolls a second die,
  `home_move_won = win_roll <= renewal_data["win_probability"]`. If it wins, the run activates a
  "successor" customer at the same premises with the predecessor's EAC (`home_move_disposition`,
  ≈ line 425). `win_probability` comes from `saas/home_move_win_rate.py`, whose docstring says
  churn means "the occupant moves out". It uses `BASE_WIN_PROBABILITY = {"resi": 0.55, "SME": 0.35}`,
  described there as "seed estimates", scaled by an EPC-banded price sensitivity, with a clamp of
  0.05–0.95.
- **Why that is a definitional error, not a tuning error.** It treats *every* departure as a move.
  Moves and switches are opposite events at the premises:
  - A **switcher** stays in the home and takes the supply point to a competitor. Nothing is left
    behind to win.
  - A **mover** leaves the supply point with us. The new occupier lands on our deemed contract by
    default (case B). We lose them only if they switch away (B''), and in the meantime we carry their
    unnamed-account debt risk.

  So the code credits a 55% chance of keeping the premises after price-driven and
  dissatisfaction-driven switches, where reality gives none. It also gives a real move a 45% chance of
  losing the premises *at once*, where reality gives a deemed supply that lasts until the occupier acts.
  Effective retention is overstated for switchers and the deemed-occupier window is missing for movers.
  The 0.55 / 0.35 baselines and the EPC sensitivities have no published source (§2.3: the CMA
  home-mover channel figures are redacted).
- **The cause partition never names a move.** `simulation/departure_risks.py` line 41 says "(C1b adds
  svt_inertia; C6 adds home_move)", but `ORDERED_CAUSES` has no `home_move` and no `CAUSE_HOME_MOVE`
  exists anywhere. Moves therefore run on the renewal clock and on price. In the record they run on
  tenure (§2.1) and the calendar, independent of price and of contract end.
- **The debt objection blocks a "move".** `customer_events.py` (≈ line 1018) makes
  `blocked_by_debt_objection` retain the account. That is right for a switch. A move is not a switch:
  a household in debt can move out and leave a closed-account balance behind. That is the path behind
  20–40% of all domestic debt (§2.5), and the code has no route for it.
- **What is sourced and present.** `simulation/arrival_route.py` carries **EHS 2024-25** move-in
  flows and households by tenure (Annex Tables 1.1, 3.7, fetched 2026-09-19): owner-occupied 0.611m /
  16.2m ≈ 3.8%, private rented 0.822m / 4.7m ≈ 17.5%, social 0.189m / 4.1m ≈ 4.6%. It reconciles them
  against the 1.8m headline as a declared gap (`move_rate_reconciliation`). These agree with the
  2023-24 edition in §2.1. **But the rate is used only to choose the tariff an *arriving* account
  opens on** (`arrival_tariff_type`: deemed/SVT with share m/(m+s)). It does not make any household
  on the book move. Households do carry tenure (`simulation/population_draw.py`,
  `household_segments.py`), so the input a move stream needs already exists in the world.
- **Exit debt in the world.** `simulation/final_bill_outcome.py` resolves whether a final bill is paid
  (paid / late / partial / unpaid, plus `gone_away`), behind the wall. `FinalBillResolution.as_observable_event()`
  (≈ line 328) is the sanctioned crossing, and it omits the probability, archetype, tenure and channel.
  It is sound in shape. *Corrected 2026-10-10: this said it "has no move-out stream to feed it". The
  stream now exists (B7, moves on since ada37371c), but the run still has no caller of
  `OccupancyEnded.final_bill_exposure`, so a mover's final bill never goes through this module.* *Corrected again the same day: a mover's final bill now goes through it, by way of
  `arrears_engine.mover_final_bill_outcome` (below). `OccupancyEnded.final_bill_exposure` still has
  no caller.*
- **That module against the one sourced exit-loss figure (measured 2026-10-10, not wired).** Centrica
  ARA 2025 Note 17 p.175 provisions UK residential **closed-account final bills** at 31.6% / 57.6% /
  87.8% of the gross balance at <30 / 30–90 / >90 days past invoice (2024: 36.8 / 63.6 / 89.6), per
  `knowledge_map.md`'s IFRS 9 row. **What each figure counts, before they are compared (added
  2026-10-10).** Centrica's is a share of VALUE. It is an expected-credit-loss rate applied to the
  gross receivable balance in each age bucket, so it is pounds provided over pounds owed. It is not a
  share of accounts and not a share of the bills that fail. It is a STOCK, the balances still open at
  the reporting date, so a large or old balance weighs more than a small one. It includes the
  supplier's prudence, and it excludes closed accounts in credit. The world's figures below, and the
  0.74% after them, count pounds too: the face value of a final bill not recovered (a part payment
  counts as recovered), after the 12.2% post-write-off recovery, over the face value issued. That is a
  FLOW over bills at issue. Every draw is a £100 bill, so on this basis the share of value equals the
  expected share of each bill lost, and no size weighting is in it. So the comparison is value
  against value, with two known gaps: stock against flow, and Centrica's book mix and prudence. The
  world's comparable figure is the eventual shortfall over the
  balance still outstanding at that invoice age. That age is days past due plus the 28 days to pay.
  The draw used 20,000 £100 debit exposures per cell, with credit closures excluded as Centrica's
  bucket excludes them.

  | world cell | at issue | ≥30 days | ≥90 days |
  |---|---|---|---|
  | LOW stress, no tenure/channel multiplier | 15.4% | 51.8% | 82.1% |
  | MODERATE | 30.2% | 46.9% | 80.0% |
  | HIGH | 44.5% | 47.5% | 61.0% |
  | private renter, standard credit, LOW | 25.9% | 65.8% | 85.5% |
  | owner, direct debit, LOW | 10.7% | 42.9% | 78.6% |

  Both ladders rise with age and meet near the old end. The world reaches 80–86% at 90 days in its
  LOW and MODERATE cells, against 87.8%. **At issue, the LOW tier loses about half of what Centrica
  provides for: 15% against 32–37%.** Only the MODERATE and HIGH cells reach it. Even a private
  renter on standard credit is at 26% at LOW stress, and most of the book is at LOW stress. A provision is one supplier's expected loss, prudence included, on its own book
  mix, so this bounds the world's exit loss and does not set it. It is not yet a defect because the
  module is unwired. It is the number to look at first when it is wired: if the book's final bills
  lose well under 30% at issue, the gone-away base rate (`GONE_AWAY_BASE_BETA`, mean 0.12, an
  admitted choice) is the first suspect, ahead of the multipliers.
- **What the run actually did with a mover's final bill (found 2026-10-10).** Nothing: the mover's
  account never closed. `run_phase2b` keeps movers off `churned_billing_accounts`, rightly, because a
  move is not a registration loss. But phase 4c, the billing ledger and the decision probe built
  their closure roster from that list alone, and the reducer dropped `home_move_outs`. So a mover
  got no SLC 21B final read and no SLC 14 refund of credit, and an unpaid final bill sat as a
  stayer's live arrears, with no write-off. Repaired the same day:
  `simulation.household.households_whose_account_closed` adds the movers, and all three consumers
  read it. The mover's exit now goes through `arrears_engine`'s ordinary close rule, which draws a
  final bill's failure at the **mid-tenure** rate. Measured on the same basis as the table above
  (20,000 draws per cell, after the 12.2% post-write-off recovery): **0.74% at issue at LOW stress,
  3.0% MODERATE, 8.8–9.3% HIGH**, by direct debit or standard credit alike. That is a fortieth of
  Centrica's 32–37% at LOW, and a twentieth of what the unwired module gives. So there are now two
  exit models, and the live one has no exit shape at all. The next step is to fold
  `final_bill_outcome` in as the close-time draw for a mover's final bill, and not add it beside
  the close rule. That would be two implementations of one exit.
- **Folded in, 2026-10-10 (B7 slice 7).** A mover's final bill is now decided by
  `final_bill_outcome`, through `arrears_engine.mover_final_bill_outcome`, which the P&L, the
  billing ledger and the DD book each ask first. A traceable part payment is booked, and the case
  is for the rest. A gone-away balance is booked wholly unpaid, because its 0–20% recovery band is
  the post-close collection that the register's 12.2% already returns. Measured on £100 final bills
  (20,000 per cell, three in four by direct debit, after the 12.2%): **13.4% lost at issue at LOW,
  26.3% MODERATE, 38.6% HIGH.** That replaces the 0.74% / 3.0% / ~9% above. LOW is now about 40% of
  Centrica's 32–37%, not a fortieth of it. The gone-away base rate (`GONE_AWAY_BASE_BETA`, mean
  0.12) is still an admitted choice, and it is the first suspect if the book's exits read low.

### 5.2 The company: a complete change-of-tenancy machine with no input

- `company/crm/change_of_tenancy_register.py` has a `TenancyChangeCoupler`. It joins MOVE_OUT and
  MOVE_IN into a tenancy change, holds two deemed legs (`VOID_OCCUPIER` after move-out,
  `NEW_OCCUPANT` from possession), and routes the exit to `company/billing/account_closure.py`'s
  final-bill outcome. It is event-arrival tolerant: MOVE_IN before MOVE_OUT is treated as the
  "occupier" case. Its design matches §1 well. **It has no production caller.**
  `simulation/dd_balance_book.py` says so, and a grep finds callers only in its tests.
- **A conflation inside it.** The docstring calls the move-out-to-move-in window "the 'occupier'
  account" and puts Ofgem's £1.1bn–£1.7bn inside "exactly that first leg". Ofgem's "the occupier"
  account is the **new occupier who is living there unnamed**: "bills build up under these anonymous
  accounts until the individual contacts a supplier to register" (quoted in the module). That is case
  B, and the energy is a real person's. A **void** (case D) is an empty home with landlord liability,
  little consumption and no debtor in residence. From the supplier's side the two look alike until
  someone makes contact, which is exactly why they must be kept apart in the world. The cross-check is
  still useful: £1.1–1.7bn of £4.4bn is 25%–39%, consistent with the CfI's 20–40%. The 30 October 2025
  Ofgem source the module cites was not re-read in this pass.
- `company/billing/cot.py` sets the deemed rate to "SVT + 20% uplift, capped at Ofgem domestic price
  cap". It uses a hand-typed SVT and cap table, including **cap values for 2016–2018, before the default tariff
  cap existed** (it began 1 Jan 2019; only the prepayment cap applied, from Apr 2017). It also has a "28 days … regulatory trigger to
  place on named SVT", for which this pass found no regulation. Ofgem's guidance (§1) says that while
  the cap is in force, deemed rates are governed by it, and Citizens Advice says the deemed contract is
  the supplier's default/SVT. The 20% uplift, the tables and the 28-day trigger are unsourced. **It has
  no production caller** (only `tests/company/billing/test_cot.py`). It is a dead module carrying
  invented constants. Retire it or point it at the cap source, but do not wire it as it stands.
- `company/crm/life_events.py`, `life_event_impact.py`: MOVE_IN and MOVE_OUT exist as types, mapped
  to "COT process / Final read & bill / New customer assessment". No producer was found.
- `company/crm/porting_loss_register.py` has `SwitchReason.MOVING_HOME`. Check whether it is
  populated from an observable, such as a customer stating it, a forwarding address, or a CoO-flagged
  loss. If it is populated from the world's departure cause, it breaches the wall.
- **What the seam carries for a loss.** `interface/contracts/registration_loss_seam.py` carries a bare
  registration-status notice. Its `FORBIDDEN_TRUTH_FIELDS` exclude the reason. That is correct for a
  switch. For a move, a real supplier usually *does* learn something: the customer calls to give
  notice, or a CoO-flagged switch arrives at the vacated premises. That observable is absent because
  the event is absent.
- **No home-mover retention offer** ("take us to your new home") exists. The only "win" is the
  premises-successor roll above.

### 5.3 Staging

- `docs/staging/SEAT_FINDING_THE_SECOND_FORCED_HOME_MOVE_LEG_REUSES_THE_FIRSTS_FABRIC_TRACES_2026-10-02.md`:
  open, LATENT, test performance only (shared demand traces cut a test leg from 87.6s to 36.2s). No
  domain content.
- `docs/staging/done/SEAT_FINDING_TWO_LIFE_EVENT_RATES_ARE_PER_PERSON_FIGURES_APPLIED_PER_HOUSEHOLD_2026-10-02.md`:
  resolved 2026-10-03 for new_baby and job_loss. **The same check applies to any future move stream**:
  the EHS rates are per household, the 2016 Ofgem 11% is per person, and only the household figure is
  the right unit for a premises event.
- Several `records/` notes (successor with no supply point, a win credited once and rolled again, red
  home-move controls) concern bookkeeping inside the successor path. All of them sit on the
  definitional error in 5.1.

---

## 6. Gaps

**In the published record** (each must stay an explicit `None` with this reason, never a placeholder):
1. The number of unnamed ("the occupier") accounts, how long they stay unnamed, and the average debt
   on one. Ofgem requested these in Dec 2025 (CfI Q1–Q2). Check its Spring 2026 response, and the
   suppliers' published responses, next.
2. The share of new occupiers who stay with the incumbent, and the share who switch at move-in.
3. The share of movers who take their supplier with them.
4. Void length and void consumption for domestic premises.
5. An official monthly seasonality of moves, especially for private renting. HMRC monthly transactions
   is a partial proxy for owner-occupiers only, and was not extracted.
6. The share of a supplier's losses that are moves. Ofgem 2024 bundles moving with supplier failure
   (4%).
7. Scotland and Wales tenure mobility, and the 2016–2025 EHS mover time series.
8. ~~The statutory or licence locus of the two-day liability rule, the 6-week final bill and the
   10-working-day refund.~~ **Two of three closed 2026-10-08 (§8):** the two-day rule is SLC 24.1, and
   the six-week final bill is SLC 27.17. The 10-working-day credit refund is still unlocated.
   **The third closed 2026-10-24 (§8.8):** it is regulation 6D of the Electricity and Gas (Standards
   of Performance) (Suppliers) Regulations 2015, inserted by SI 2019/218. It is not in the SLCs.
9. The domestic D-flow and gas-flow mechanics of a CoT read after CSS go-live (Jul 2022), beyond the
   CSS CoO indicator.

**A practitioner question for the director (the third side):** is it normal for a GB supplier to
**learn of a move-out mostly from the customer**, and of a move-in mostly from the "occupier" letter
cycle or from a CoO-flagged switch? And roughly how long does a typical unnamed account run before
contact? No published source states either, and both set the discovery latency the world should
generate.

**In our code** (from §5):
- G1. No move event in the world. Moves are a relabelling of renewal churn.
- G2. Every churn is treated as a move (the successor "win" roll), on unsourced 0.55 / 0.35 baselines.
- G3. `home_move` is missing from the departure-cause partition, and the debt objection blocks an exit
  that in reality cannot be blocked.
- G4. The company-side CoT coupler, final-bill outcome and deemed legs are built but unfed. `cot.py`
  is dead and carries invented constants, including a cap before 2019.
- G5. The CoT register conflates the void (D) with the unnamed occupier (B).
- G6. There is no move observable at the seam, and no mover retention proposition. (§8 states what that
  observable carries.)

---

## 7. What this says about the order of work

The canon places home moves at step 5 as a lever. The evidence says **the world's half of home moves
is foundational to steps 2 and 3**, and only the company's *proposition* (retention offers, move-out
debt prevention) is a step-5 lever. The proposal, with its reasons:

1. **Move the world's move stream into step 2 (unbilled energy and billing accuracy).** Step 2 says
   "the world must generate unbilled energy the way it arises in reality". By Ofgem's own account the
   largest structural source of unbilled and then unpaid domestic energy is the unnamed new occupier on
   a deemed contract, 20–40% of all debt, stable since before the crisis (§2.5). The other source is
   the estimated read at the boundary, which moves value between two households (§3). Without a
   tenure-driven move-out and move-in stream, step 2 cannot generate that category at all. The inputs
   already exist: the EHS rates in `arrival_route.py` and tenure on every household. The consumer
   already exists: `TenancyChangeCoupler`. So the "four tests" score it high on *rests-on*, *world
   readiness* and *knowledge exists*.
2. **Split departures into switch and move before forward CLV (step 3).** A churn hazard that mixes
   price-driven switches with tenure-driven moves cannot be forecast on held-back history. The two
   respond to different things: moves are roughly 5× more likely in private renting and indifferent to
   price; switches respond to price. The current successor roll also overstates retention for every
   switcher (G2). Step 3's base case would inherit that bias. The fix is small and comes first: remove
   the win roll from non-move departures, and add `home_move` to the cause partition, driven by tenure,
   not by the renewal clock.
3. **Debt (the first step-5 lever) depends on it.** "Debt cashflow forecasting" leads step 5. A fifth
   to two-fifths of the debt stock is born at a change of tenancy, and the current code can never
   create it, because a debtor can only leave by a switch the debt objection blocks (G3). Debt work
   built before the move stream exists would be calibrated on a world missing up to 40% of the
   phenomenon.
4. **Keep in step 5:** the home-mover retention offer, mover-journey communications, and move-out debt
   prevention (actual read on the day, forwarding-address capture, tracing). These are company
   choices, and the public record has no benchmark for their value (gaps 2–3). Note that Ofgem's 2026
   remote-prepay-on-move-out proposal postdates the 2016–2025 record and must not be wired into the
   historical run.

**Cheapest first action, should the seat take the proposal:** retire or source `company/billing/cot.py`
(G4, invented constants, no caller), and write down the switch-versus-move definition beside
`saas/home_move_win_rate.py`, before anything new is built on the successor path.

---

## 8. The move-out notice: what the supplier is told, and what a move-with-us offer is

*Added 2026-10-08 for the director's ruling 3 (home-mover retention as a lever, now that moves are on
in the world, `ada37371c`). The question is narrow. When **our** customer moves out (case A, and case
C if they take us with them), what does the supplier receive, and what may it offer? Primary text:
Ofgem, *Electricity Supply Standard Licence Conditions*, consolidated to 1 August 2025 (the edition
`back_billing_and_liability.md` cites), and Ofgem, *Tackling energy debt when moving home – Call for
Input: Summary of Responses*, June 2026 (OFG1164).*

### 8.1 What a move-out notice is

**Definition.** A move-out notice is **the departing customer telling the supplier that they stop
owning or occupying the premises on a date.** The licence makes that notification the event that
ends the contract. It is the only industry-recognised trigger the departing customer controls. No
registration flow carries it. The supplier stays registered at the meter point, so the Central
Switching Service tells it nothing (§3).

**The licence sets its clock, and not by a lead time picked from guidance.** SLC 24.1 requires every
domestic contract to end:
- (a) "if the Domestic Customer has notified the licensee at least two Working Days before the date
  on which he stops owning or occupying the premises, that date"; or
- (b) without that notice, at "the first to happen of": (i) "the end of the second Working Day after
  the customer has notified the licensee that he has stopped owning or occupying the premises", or
  (ii) "the date on which any other person begins to own or occupy the premises and takes a supply".

SLC 24.2(a): "the Domestic Customer is liable for the supply … until the date on which that contract
ends". (This closes the "two days" locus that §1 and gap 8 left open: it is SLC 24.1, mirrored in the
gas SLCs. Citizens Advice's "at least 48 hours" is the same rule restated in consumer language.)

**What that means for the world we run.** `run_phase2b` ends the mover's liability **on the move
date** (`term_window_under_move`). Under SLC 24.1 that is exactly case (a): the customer gave at
least two Working Days' notice. So the world has *already* decided that every mover notified in time.
The latest notice consistent with that decision is **two Working Days before the move date**. That
date is the notice's clock, and it is set by the licence rule, not by a number we picked. It is the
least warning a supplier gets from a customer who gives notice in time. So it cannot flatter a
retention offer, in the same way that `registration_loss_seam.py` dates every CSS switch on the ASAP
floor.

**Who does not notify, and how often: GAP.** Ofgem's June 2026 summary says accounts "often remain
unnamed for extended periods due to delays in receiving move out and move in notifications from
consumers" (¶2.2), and that "customers often expect the process to be automatic and do not seem to
understand the need to contact their supplier proactively" (¶2.8). Neither paragraph gives a share,
and the consumer bodies had no quantitative data (¶2.4). The late-notice and no-notice paths (24.1(b))
are therefore real and unsized. The world does not draw them, and the notice carries no field for
them. When they are sourced, a late notice changes the liability end (24.1(b)(i)), not only the
notice date, and the world must change both together.

### 8.2 What the notice carries

| Item | Does the supplier learn it? | Source / status |
|---|---|---|
| The account and the meter points | Yes: the customer is identified on contact | The contract is per premises (SLC 24.1 "in relation to the Domestic Premises to which it applies") |
| The date they stop occupying | Yes: it is the content of the notice | SLC 24.1(a) |
| When the notice was given | Yes: the supplier's own contact record | SLC 24.1(a)/(b) turn on it |
| A final meter reading | **Sometimes.** The customer may give one. A smart meter in smart mode can be read remotely on the day; otherwise the read is estimated | §3; Citizens Advice moving-home page. Which reads are actual is a property of the meter, not of the notice, and is not carried on it |
| A forwarding address (for the final bill) | **Only if the customer gives one.** No licence condition obliges the customer to give one, or the supplier to obtain one. SLC 27.17 obliges only "all reasonable steps to send a final Bill … within 6 weeks" | SLC 27.17 (closes §4's 6-week locus). Share of movers who give one: **GAP** |
| **The destination premise** (the meter point they move to) | **Only if the household tells it.** No industry flow links the two premises. A forwarding address is a postal address for a bill and does not identify a meter point the supplier could supply | §3 "whether a new customer at one address is the same household that left another unless the customer says so". Share who tell: **GAP** |
| Why they are moving, tenure, who moves in next, whether the home will be empty | **No** | §3 |

So the minimal honest observable has three fields: the account's meter point, the move-out date, and
the date the notice was received. A destination field may exist only as **absent unless the
household told it**. The world has no sourced rate at which households tell, so it is always absent
for now, with that reason stated.

### 8.3 What a move-with-us offer is under the SLCs

**Definition.** A move-with-us (home-mover retention) offer is the supplier offering to supply the
departing customer **at their new premises**. It is usually done by carrying the current tariff
across and waiving the termination fee that closing the old contract would otherwise trigger.

**What the licence says.**
- **A mover has no licence exemption from a termination fee.** SLC 24.3 lists every exemption: the
  contract is indefinite (a), it is in its indefinite period (b), the supplier has notified a price
  rise or disadvantageous variation (c), or it is a Relevant Fixed Term Default Tariff (d). Moving home
  is not on the list. The 49-day Switching Window protection (24.8(b), 24.17) covers **switching
  supplier**, not ending a contract by moving out. A fee that is charged must be "proportionate" and
  no more than "the direct economic loss to the licensee" (24.3A).
- **So the fee waiver is the supplier's own lever, not a regulatory entitlement.** Consumer guidance
  agrees: Citizens Advice tells movers on a fixed deal to "check whether an exit fee applies" and to
  ask whether the supplier will "transfer your current tariff to your new home" (§4). Supplier
  practice, as reported by comparison sites (Selectra on E.ON and OVO moving pages, accessed
  2026-10-08): most suppliers waive the exit fee if the tariff moves with the customer, and some
  charge it per fuel on closure. These are commercial summaries, not sources for any number.
- **At the destination the incumbent is someone else.** The mover arrives at a premises with its own
  registered supplier and is on that supplier's deemed contract (§1, case B). Taking the old supplier
  with them is therefore a **switch at the new premises**, gained by the old supplier. It runs through
  the ordinary registration route, with the Change of Occupier indicator set (§3, case B''), so the
  destination's incumbent cannot object on debt grounds. Whether a fixed tariff can carry over also
  depends on the new premises' meter and region: a tariff's rates are regional. **GAP:** the licence
  text read here says nothing specific about carrying a tariff to another premises. Whether that is a
  new contract (with fresh SLC 23/25 obligations) or a variation of the old one was not established.
- **Under the 2016–2025 record no regulation prices this offer.** No take-up rate is published (gap 3
  in §6, re-confirmed: the June 2026 summary has none). That is why this section builds no retention
  decision and no take-up rate. It builds only the notice a decision would need to see.

### 8.4 What a real supplier sees, in order

1. **Two Working Days before the move (at latest):** the customer's notice, with the account, the
   move date and possibly a forwarding address. This is **the one moment a retention offer can be
   made before the household is gone**. It is the only observable in this list that arrives before
   the move.
2. **On the move date:** a final read (actual if smart or customer-read, otherwise estimated). The
   contract ends.
3. **Within 6 weeks:** the final bill (SLC 27.17). Then the final-bill outcome (paid, late, partial,
   unpaid or gone away), which the world already resolves behind the wall
   (`simulation/final_bill_outcome.py`).
4. **From the move date, at the vacated premises:** the incoming occupier's deemed supply. It is
   unnamed until someone makes contact (§3, `sim/customer_state_layer.unnamed_until`).

### 8.5 Gaps this section adds or confirms

- G8.1 The share of movers who notify in time, notify late or never notify, and the lead-time
  distribution of those who notify. Not published (OFG1164 ¶2.2, ¶2.4, ¶2.8).
- G8.2 The share of movers who give a forwarding address, and the share who name their destination.
- G8.3 Whether carrying a tariff to a new premises is a new contract or a variation, and how a
  regional tariff is re-rated.
- G8.4 The take-up of a move-with-us offer, and its value (= §6 gap 3). **Re-searched 2026-10-12**
  for the four-principles audit (§2 P1), and still a gap. Nothing published splits movers into
  "took us with them", "stayed on the destination's deemed contract" and "switched again soon
  after". The nearest figures count a different population. Ofgem/Ipsos *Consumer Engagement
  Survey 2019* (p.27, Q161) gives "I moved home" as the prompt for 7% (2017), 7% (2018) and 8%
  (2019) of those who switched or compared. That is engagers who moved, not movers who engaged, and
  no mover denominator is published to invert it. The same report gives 22% for first-time
  switchers, on n=191. The one take-up-shaped figure is still BFY Group's unnamed supplier
  (mover retention raised from ~5% to ~30%; a consultancy case study with no base or price,
  already in `a_save_offer_against_the_switching_rules_and_the_seam.md` §2a). No source compares a
  mover's stay with a renewer's at the same price. So the world's `take_up_scale` k stays a
  labelled range [0, 1]. **A reality check, not an input (canon W8):** at k = 1 the 40-founder run
  of `68793db33` had 9 of 15 offered movers follow (60%). That is twice the best figure any
  supplier has claimed (30%). The evidence leans towards the low half of k, but it is too weak to
  narrow the range.
- G8.5 ~~The 10-working-day credit refund's locus (the remainder of §6 gap 8).~~ Closed 2026-10-24:
  GSoP regulation 6D (§8.8).
- G8.6 Where a mover goes, finer than a region. The same-local-authority share of moves is not
  published at GB level (ONS internal migration excludes within-LA moves). Of moves that change
  local authority, 51.9% stay inside the same ONS region (year ending June 2020), so at least 51.9%
  of all moves stay in-region. That is a lower bound. Source:
  `how_far_gb_households_move_and_what_their_new_home_uses.md` §1.
- G8.7 The ONS-region to electricity-region (GSP group) lookup. It exists (postcode to GSP group) but
  is not in this repo. It binds only where prices are regional (§8.6).
- G8.8 A household's consumption after a move. No before/after panel of movers was found. Across
  households, the dwelling explains more of a home's use (39%) than socio-demographics (24%)
  (Huebner et al. 2015). How fast a mover's use converges to its new home's level is not published.

### 8.6 The move-with-us offer as this world builds it: the rules, the evidence, and the choices

*Added 2026-10-11, before the build, under the director's rule "knowledge before build". Published at
`site/knowledge/home-moves/` (the `home-moves` entry of `site/data/knowledge_topics.json`).*

**What the rules require.**
- The notice: SLC 24.1(a) ends the contract on the move date if the customer gives at least two
  Working Days' notice (§8.1). The world already ends every mover's liability on the move date, so
  every notice is on time and is dated at that latest point.
- The exit fee: SLC 24.3 gives a mover no exemption from a fixed-term fee. Waiving it is the
  supplier's choice (§8.3). This world charges no fee on a move, so the waiver costs nothing here.
  That understates a real waiver's cost; it is a gap in the world, not a choice.
- Retention pricing: SLC 22B's derogation (to 31 March 2027) lets a supplier offer a fixed tariff
  only to existing customers (`a_save_offer_against_the_switching_rules_and_the_seam.md` s.1d). A
  move-with-us offer cuts no price: it carries the price the household already pays. If carrying
  it is a variation of the existing contract, 22B is not engaged. If it is a new contract (G8.3),
  whether a tariff offered only to movers sits inside 22B or its derogation is NOT ESTABLISHED.
  The world does not test it.
- At the new home the incumbent supplier holds the meter. Taking us with them is a switch gained
  there, through the ordinary registration route.

**What published practice and evidence say.** Suppliers commonly waive the exit fee if the tariff
moves with the customer (comparison-site summaries, §8.3; practice, not a number). Most moves stay
local: at least 51.9% stay in-region (G8.6). By tenure, the share moving within 5 miles is 70% for
social renters, 51% for owners and 45% for private renters (EHS 2021-22 Annex 1.5). A dwelling
predicts its consumption better than its occupants do (G8.8).

**What is unknown (GAP).** G8.1 to G8.8 above. G8.4 (how many movers take the offer) is the one the
result turns on.

**The design's choices, and why.**
1. *Who is offered.* Our household on either tariff, wherever the company's own estimate says
   carrying it earns a margin. The estimate is the rate in force, less the forward cost the rate was
   struck against, on the company's billing consumption estimate. A default-tariff household is
   offered our default tariff at its new home. The company reads only the notice, its own book and
   its own Priority Services Register.
2. *How the world answers (k).* No take-up rate exists, so none is invented. The household answers
   on the roll of its NEXT decision with us (its next renewal, or its next default-tariff segment).
   It answers against k times the world's own P(stay) at the tariff it would carry. For a fixed
   term, that P(stay) is the probability the world rolled its renewal onto that tariff against. For
   the default tariff, it is the current segment's stay probability, annualised:
   (1 - p) ** (365.25 / days). k = 0 means no mover takes us; k = 1 means a mover stays as often as
   a household deciding at that price. Both ends are run. A household still in its first fixed term
   has no world P(stay) yet and does not move with us. That can only understate the lever.
3. *Where it goes.* The destination stays in the origin's ONS region with probability
   `q1_move_destination_in_region_share`. The default is 0.519, the derived lower bound (G8.6); the
   range runs up to 0.70, the social-renter within-5-miles share, which is a distance proxy and not a
   region share. Otherwise the destination region is drawn from the world's own regional household
   mix, excluding the origin. That stands in for the ONS flow marginals, which are not carried. The
   address within the region is the world's household siting draw, and the weather follows that
   cell. This world prices nationally (one rate per fuel, no regional tariff), so G8.7 and the
   re-rating half of G8.3 do not bind the run. They would bind once prices are regional.
4. *What the new home uses.* The destination dwelling is drawn by the world's own premise draw
   (`premise_population.draw_premise_from_joint`, keyed on the destination's id). Its demand is that
   dwelling's physics under the household's own occupancy, not the old home's consumption (G8.8: the
   dwelling outweighs the occupants). The household keeps what belongs to it: its EV, its income
   stress, and every trait the world keys by its account. The dwelling's fields, solar and battery
   come from the new home. Its use snaps to the new dwelling on the move date. The timing is not
   published, so that is an assumption, named.
5. *Which legs.* The electricity leg is carried. A dual-fuel household's gas leg leaves at the move,
   as before: a destination gas annual quantity and its heating-degree cell are not built. That can
   only understate the lever.
   *(2026-10-22: the rules and the choice that replace this are §8.7, written before that build.)*
   *(2026-10-24: superseded. §8.7 is built; a dual-fuel follower's gas leg follows it.)*
6. *The stayers.* Every later term of a carried account is held out of the portfolio premium. The
   carried rate and the renewals priced off it would otherwise teach the stayers' prices. This is the
   same set the price-match save uses.
7. *The vacated home* passes to its incoming occupant exactly as for any mover.

### 8.7 A dual-fuel household's gas when it moves with us: the rules, the evidence, and the choices

*Added 2026-10-22, before the build (K8), from the director's steer of 22 Oct (item 4b of
`docs/staging/advisor/done/DIRECTOR_STEER_THE_FRONT_DOOR_SAYS_PUBLISHING_IS_FAILING_AND_IT_IS_NOT_2026-10-22.md`)
and his ruling of 17 Oct that households move as households. It replaces choice 5 of §8.6 once the
build lands. Nothing new was searched for: every rule below is already sourced in this file or in a
sibling page, cited where it is used.*

**What a gas supply is, at a move.** A supply belongs to a meter point, not to a household: an MPAN
for electricity, an MPRN for gas. The gas register is UK Link, run by the CDSP (Xoserve). Nothing
"moves" with a household. A supplier that follows a mover registers the meter points at the new
address, one per fuel. Before 18 July 2022 the gaining supplier sent "two discrete" requests, one to
MPAS and one to UK Link. Since then CSS can link them on "a single, nominated date", with a "one fail /
all fail" option. (Ofgem Switching Programme, cited in
`unbilled_energy_and_revenue_assurance.md`, "What a change of supplier ends on each fuel".)

**What the rules require.**
- *At the vacated home.* The gas meter keeps flowing. Whoever moves in is on the registered gas
  supplier's deemed contract from the day they start to consume, exactly as for electricity: Gas Act
  1986 Sch 2B para 8(1), and Ofgem's guidance ("gas and/or electricity", ¶2.10), at a rate held to
  the cap (¶2.19). The leaver's liability ends under the gas licence's mirror of SLC 24.1 (§8.1).
- *At the new home.* Until the household registers there, it is on the deemed contract of whoever
  supplies each of the new home's meters, one per fuel (case B of §1, at the destination). Taking
  us there is a switch gained on each fuel, through ordinary registration. If we already supply a
  destination meter, that fuel is case B', handled inside the supplier.
- *A new home may have no gas meter.* About 14 to 16% of GB homes have no mains gas supply
  (`mains_gas_is_a_meter_fact_not_a_grid_fact_need_2026.md`: EHS AT3.5, 14.0%; DESNZ 2023, 16%).
  A dual-fuel household moving into one of these homes arrives electricity-only. That is a true
  outcome, not a defect, and no supplier can carry a gas leg there.

**What published practice and evidence say.**
- Inside this run's window, about 90 to 94% of switching homes with gas moved both fuels together
  (`how_a_gb_domestic_book_splits_by_fuel_and_how_a_two_fuel_home_switches.md`). A supplier's
  moving-home journey asks for both fuels (§8.3, practice and no number).
- The gas annual quantity (AQ) belongs to the meter point. Since Project Nexus (UNC432, June 2017) it
  rolls monthly from reads; before that a small site's AQ changed once a year
  (`read_access_and_theft_duties.md`, §2.1). A gaining supplier's first estimate of a new occupier's
  gas use is therefore the previous occupier's AQ. This is the same trap as the electricity EAC (§3).

**What is unknown (GAP).**
- G8.9: how often a mover who takes its supplier along carries one fuel only. Nothing published
  gives it. The switching figure above is for switches, not for moves.
- G8.10: how often the two fuels at a new home start on different dates. Before CSS, two discrete
  registrations could land apart. The share is not published (the same GAP as the dual leaver's in
  `unbilled_energy_and_revenue_assurance.md`).
- G8.11: the previous occupier's AQ at the new meter. The world draws no previous occupier at a
  destination, so the meter point holds no history from before the move.

**The design's choices, and why.**
1. *The household answers once, for every fuel it has.* The answer stays on the decision leg (§8.6,
   choice 2). A household that moves with us is supplied at its new home on every fuel it was supplied
   on and the new home can take, from the same move date. That is the single-nominated-date dual
   switch, and the 90 to 94% both-fuels norm. A one-fuel carry (G8.9) and a split date (G8.10) are not
   built. Both can only move value between the two legs, and neither creates a household.
2. *The gas leg follows only to a home that can hold a gas account.* The test is the one the book
   already uses to give a won home its gas leg (`live_population._gas_leg_for`): the destination
   dwelling's `DrawnPremise.commodity` is "gas", meaning a gas burner on a mains supply, from the
   world's own premise draw. Where it is not, the gas leg ends at the move, as today, and the
   move-with-us log records the named reason.
3. *What the new home burns.* In this world a gas leg's annual quantity is the household's own: its
   TDCV band draw (`live_population._gas_aq_kwh`), scaled by its dwelling's EPC and heating system
   (`household_demand.gas_eac_multiplier_for_date`). Its daily shape spreads that quantity on the
   heating degree days of the premise's cell (`gas_settlement.run_gas_term`), with the heating share
   fitted to the dwelling's own trace (W2_30). Gas demand is not read from the fabric trace. So at the
   new home the band stays the household's, and the multiplier, the cell's weather and the heating share
   become the new dwelling's. The weather changes on the move date. The multiplier and the heating share
   are read once per term, as they already are, so they change from the end of the carried term, not
   on the move date. That is a stated simplification of at most one term.
4. *The company's first volume at the new meter.* The registered AQ stays the household's band draw.
   Because of G8.11 there is no previous occupier's AQ to put there. So the company's first gas
   estimate at the new home is the household's own use, which is kinder to the company than the trap
   described above. That is a stated assumption.
5. *The vacated gas meter* passes to its incoming occupant from the move date, after the void, as it
   already does (`_admit_incoming_occupant`, per fuel).
6. *What the change cannot do.* It adds no household and no offer, because the offer is still asked
   once, on the decision leg. It changes how many supply points the book keeps after a move, and the
   gas revenue and margin those points carry. Value-arms results taken before it are not comparable
   with results after it on any arm where movers follow (k > 0).
7. *A follower is not an exit.* A leg that moves with us stays our customer's account. Its bills after
   the move are not drawn as a departing customer's final-bill exit (`arrears_engine`'s exit draw:
   gone-away, no forwarding address). The household told us where it was going, and we supply it there.
   Read from the code before this build: a carried electricity leg keeps its move-out stamp
   (`run_phase2b._moved_out_on_by_leg`), and the exit draw reads that stamp for every bill from the
   move month on. The build measures what it cost.

**Built 2026-10-24** (`simulation/run_phase2b._carry_gas_leg`, `sim/weather_hdd.relocate_premise_sky`;
control `tests/simulation/test_a_dual_fuel_movers_gas_follows_it.py`). Choices 1 to 5 are built as
written. Choice 7 is built for both legs: a leg that follows drops its move-out stamp, so its later
bills are not drawn as a gone-away final bill. What it cost was not measured separately from the gas
leg; the arm comparison is the place to measure it. Not built, named in the run's log: a household
we supply with gas alone does not follow, because its destination is drawn on the electricity leg
(choice 1 says every fuel; this is a gap, not a choice). First measurement, one arm at k = 1 to
2018-12-31: 22 households answered yes, 9 were supplied at a new home (the rest refused by name,
mostly a destination cell the weather store does not hold), 4 took their gas, 2 arrived
electricity-only at a home with no mains gas, and 3 had no gas leg with us.


### 8.8 A mover's final bill: the closing read, the final bill, the credit and the debt

*Added 2026-10-24, before the build (K8). The build is the move-out kind in
`company/billing/billing_accuracy.py` (`move_out_final_bills`) and the move-out and final-bill
events on the household record (`tools/generate_customer_reaction_chain.py`). Sources: the SLC text
already cited in §8 and in Sources, and SI 2019/218, read 2026-10-24.*

**What the rules require.**

| Step | The rule | Locus |
|---|---|---|
| The closing read | The contract ends on the move date. The supplier takes "all reasonable steps" to get a read for the final bill. It may be the customer's own read on the day, a smart read, or an estimate when neither arrives | SLC 21B (reads, `slc_21b_21ba_reads_and_back_billing.md`). No rule says the closing read must be actual |
| The final bill | "all reasonable steps to send a final Bill or statement of account … within 6 weeks" of the contract ending, whether it ended by a switch or otherwise | SLC 27.17 (p.246, consolidated text) |
| Compensation for a late one | A fixed payment, £30, then £40 for breaches from 2 January 2025 | GSoP 2015 as amended. Ofgem, *Good Energy pay a total of £150k …*, 7 May 2025, and *Octopus Energy pay a total of £1.5m …* (failures to issue final bills to former prepayment customers) |
| The credit | "within 10 working days of issuing a customer's final bill, or if applicable, corrected final bill, refund any outstanding credit balance". It applies where the customer switches under a valid contract or the supplier's responsibility "has otherwise terminated", so a move-out is in scope | GSoP 2015 reg 6D, inserted by SI 2019/218 reg 3. **Correction, 2026-10-24:** the run's `credit_refund_log` and `simulation/credit_refund_events.py` label this "SLC 14". That is the wrong locus. The deadline is the same, so no figure moves. **Relabelled 2026-10-25** in both files, and in the seam between them. SI 2019/218 came into force on **1 May 2019** (reg 1(1)), so a refund due before then owes no standard payment however late |
| The debt | A debt on the final bill is the departing customer's. The supplier pursues them at a forwarding address if it has one. It may not charge the incoming occupier for it | Citizens Advice, *Check if you're responsible for paying an energy bill* (Sources). The licence text that says so was not found: **GAP** |
| Back-billing on the final bill | The 12-month limit applies to a final bill as to any other. A catch-up for energy used more than 12 months before it is barred | SLC 21BA. This is already measured as K3 and the DD money line (`billing_accuracy.py`) |

**Three clocks, not one.** The final bill runs from the move date. The refund runs from the *issue* of
the final bill, in working days. The debt has no deadline in the rules. A measure that puts them on
one axis would grade a refund against the move date, which no rule does.

**What the published evidence says about practice.** The enforcement cases are about missing final
bills, not late ones. In each, closed accounts got no final bill at all, so no refund was ever
triggered. Ofgem: "this money is nonetheless owed to the customer who has accrued the credit and
should be returned" (Good Energy, 2025). The share of final bills sent late, or on an estimated
closing read, is not published: **GAP** (G8.9).

**Gaps this adds.**
- G8.9 The share of a supplier's final bills issued after six weeks, and the share on an estimated
  closing read. Ofgem publishes enforcement totals, not rates.
- G8.10 The licence text for "a debt follows the person, not the premises". Only Citizens Advice
  guidance was found.
- G8.11 The share of a final-bill debt recovered after the move (see §5 for what the world draws
  from Centrica's provisioning).

**The choices the build makes, and why.**
1. *Read the published run, with no new arm.* The measure reads the supplier's own bills (the final
   bill is stamped `final_bill`), the move-out register (`home_move_outs`: the move date a notice or
   a closing read gives) and the refund log. Nothing it reads is the world's truth.
2. *The issue date of a bill is its period end.* `company/billing/invoice.py` sets it that way, and
   the run's bill record carries no other. So the days from move-out to final bill are fixed by
   that rule. The late-final-bill branch cannot fire in this run. That is a property of the model,
   not a performance, and the measure says so beside the count. A test proves the branch fires on a
   bill issued late.
   **Correction, 2026-11-12:** the premise no longer holds for the run. Since Phase 3 the billing
   ledger issues each bill after a drawn generation delay (`arrears_engine.bill_issue_date`: the
   period end plus `bill_generation_delay_days`, mean 3 days), and the page prints that day. Only
   `invoice.py`, which no run path calls, still issues at the period end. Reg 6D's clock, though, still
   ran from the period end (`credit_refund_events.py`). On the N29 replay (`/var/tmp/n29/run_setoff.json`)
   134 of 176 refund clocks started early by the delay, and SYN-2016-096g was refunded on 14 Jul 2020,
   before its final bill was issued on 16 Jul. No breach was hidden, because the company pays on its
   own schedule from the day it is given. *Choice:* the refund clock starts on the issue day the ledger
   prints, from the same function. `invoice.py` is left alone: it is off the run path, and giving it a
   second copy of the delay would create the two homes this correction removes. The grading in
   `move_out_final_bills` still reads the bill record's period end, because the published bill carries
   no issue date. That half of choice 2 stands until it does.
3. *The closing read is graded actual or estimated.* An estimated closing read is not a breach, but
   it is where a mover is most often billed wrongly (§2.5). It is counted, and nothing grades it
   against a rule.
4. *The credit is graded in working days from the final bill's issue* (reg 6D), against 10.
5. *The debt left on the final bill is `None`, with its reason,* until the run publishes each closed
   account's balance at its final bill. The published report has no such field, and a debt guessed
   from the bill's face value would count every paid bill as owed. **Superseded 2026-10-25 by
   §8.8a:** the run now publishes that balance.
6. *The incoming occupier's account names the account it succeeded* at the same meter point. A real
   supplier knows this: a new account opens on a meter point it already supplies. The run publishes it
   as `occupier_successions` from the next run on. A run that has no such record says so.

**Who sets the refund day (amended 2026-10-25, before the build).** The run at b2bc3d8da5 paid 10
of its 100 closure refunds 13 to 24 working days after the final bill. The cause was not the final
bill's date: `simulation/credit_refund_events.py` drew the payment day itself, 90% within 10 working
days and the rest 11 to 25, a probability nobody had sourced. How fast a supplier pays is its own
operation, so the day is now the company's. No source gives a supplier's typical lag inside the
window (**GAP**). *Choice:* the company pays on the 10th working day after the final bill's issue,
on its bank-holiday calendar. The deadline is the one day the rule fixes, and paying on it holds the
customer's money longest, the direction that errs against the thesis. A late refund that does occur
is graded a reg 6D failure and owes the standard payment in force on the day it failed: £30, or
£40 for a failure from 2 January 2025 (Ofgem, *Supplier GSoP payment uplift*, decision,
https://ofgem.gov.uk/decision/supplier-guaranteed-standards-performance-gsop-payment-uplift). Ofgem's
decision also says a further payment is due if the first is not paid within 10 working days. The run
does not model that second payment yet. Like the refund itself (choice 10 below), the payment is graded
and not booked to cash.

#### 8.8a The closing balance: what the rules require, what a supplier records, and what the run publishes

*Added 2026-10-25, before the build (K8). The build is `closing_balances` in
`simulation/arrears_engine.py`, published by the run as `closing_balances` and read by
`move_out_final_bills`. Sources: the rows of §8.8 above and `debt_and_collections.md` (P5, SLC 27).*

**What the rules require of the balance.**

| The balance | The rule | Locus |
|---|---|---|
| Stated on the final bill | The final bill is a "Bill or statement of account" (SLC 27.17). A statement of account states the balance. So the closing balance is a figure the supplier has already issued, not one it has to estimate | SLC 27.17 |
| A credit (the customer is owed) | Refunded within 10 working days of the final bill's issue | GSoP reg 6D (§8.8). The credit is net of that contract's own charges: SLC 27.16 defines it as payments in excess of the charges due "under that Domestic Supply Contract", so it is per fuel |
| A debt (the customer owes) | Pursued against the departing customer, never the incoming occupier. Then a DCA, then a sale or a write-off. No supply lever is left | Citizens Advice (§8.8); `debt_and_collections.md` P5 (Centrica 2025: final bills 84% provisioned). The licence text: **GAP** G8.10 |
| How a debt is pursued once they have gone | SLC 27.8 (arrangements that take account of ability to pay) binds the supplier's dealings with a Domestic Customer. Whether it, or the SLC 27 debt-collection conduct rules, still binds the supplier once supply has ended is not stated in any text we hold: **GAP** G8.12 |
| Settled (nothing owed either way) | No rule acts. It is still a result: the measure counts it, so a branch that never fires is seen |

**What a real supplier records.** One signed figure per account at its final bill: the closing balance
on the statement. It is the supplier's own ledger (charges less payments and credits), so it crosses
no wall. Which debts then go to a DCA and when is not published per supplier: **GAP**, already G8.11.

**The choices the build makes, and why.**
1. *One balance, from the book the P&L writes off.* The run settles each bill in
   `arrears_engine.balance_settlement_from_outcomes`: a failed bill is outstanding, a credit bill or an
   overpaid repayment is credit on that fuel's contract, a credit nets the oldest debt first. The
   closing balance is what that walk holds at the final bill's due date, before the write-off at close:
   outstanding less unapplied credit. The write-off at close is that same debt, so the published
   balance and the P&L agree by construction.
2. *Per fuel, because the contract is per fuel.* A leg's `customer_id` is one fuel's account, so the
   balance is keyed by it and never nets across fuels (SLC 27.16).
3. *Owed positive, credit negative,* the sign `move_out_final_bills` already grades.
4. *Named limit: the level direct debit's smoothing balance is not in it.* The engine reads a paid
   bill as paid exactly. A level DD that over- or under-collected against the bills sits in a second
   book, `simulation/dd_balance_book.py`, which already asks the final bill for its own closing
   balance. The two are not summed until they are one ledger (DD3). So the credit count here is credit
   from credit bills and overpaid repayments only, and understates what a DD leaver is owed in a world
   where households pay a level amount. In this run's world they do not: there is one payment truth,
   and a paid bill is paid exactly.
5. *Statute-barred debt is not in the balance.* A bill barred before close was written off on its own
   leg and is no longer recoverable, so it is not carried.

**Gaps this adds.**
- G8.12 Whether SLC 27's debt conduct rules bind a supplier pursuing a former customer.
- G8.13 How a variable direct debit treats a credit brought forward (below).

**The refund reads the same balance (amended 2026-10-25, before the build).** The rule: a credit on
the final bill is refunded within 10 working days (GSoP reg 6D), and a credit is payments in excess of
that contract's charges (SLC 27.16). So the refund and the closing balance are the same figure. The
first printing showed they were not. `simulation/credit_refund_events.py` decided who was in credit
from its own level-DD smoothing balance (the trailing mean of a DD payer's bills less each bill). At
60 founders to 2020-12-31 it refunded 3 move-outs, none of them among the 7 the ledger closes in
credit, and one of them (SYN-2016-052) owes £27.64 on the ledger. That balance was money no household
had paid, because nobody in the run pays a level DD.

The 7 ledger credits, named row by row: 2 are a negative final bill, a true-up on the closing read
(−£37.92 and −£23.32). The other 5 are a credit bill from the middle of the account's life, which the
walk sets only against arrears. With nothing in arrears it waited on the account until the move, for
5 weeks to about 2½ years. That is probably a defect of its own, not a practice. A statement of account
carries the balance forward (SLC 27.17), so a credit would ordinarily come off the next bill's amount
due, and the household would pay that much less. In the walk, each later bill is paid in full beside
the credit. Filed as
`docs/staging/SEAT_FINDING_A_MID_LIFE_CREDIT_BILL_IS_NEVER_SET_AGAINST_THE_NEXT_CHARGE_2026-10-25.md`.
Whatever happens to it in life, the credit is owed at closure.

*Choices.*
6. *The refund fires from `closing_balances`,* not from a balance of its own. A leaver the ledger holds
   in credit is refunded that credit. A leaver it holds in debt, or settled, is not refunded. A leaver
   it holds no balance for is not evaluated, because no balance is not a credit.
7. *Every domestic leaver, whatever it paid by.* Reg 6D binds a domestic credit however it was paid.
   Non-domestic accounts are outside the domestic Standards of Performance and are not graded.
8. *Not DD3 first.* Posting a level DD's over-collection to the ledger needs the world to collect
   level amounts first, and that is a payment-truth change. When DD3 lands, the refund reads it with no
   further change here.
9. *Graded both ways.* `move_out_final_bills` counts `owed_unrefunded` (a ledger credit with no
   refund, which is a reg 6D breach the on-time count cannot see) and `refunded_not_owed` (a refund to
   an account the ledger does not hold in credit).
10. *Named limit: the refund is graded, not booked.* The refund log feeds no cash or P&L line. A credit
    refunded is still not paid out of the company's cash, so the liability it discharges is not
    reduced anywhere. That belongs with DD3.

**A credit in the middle of an account's life (amended 2026-10-25, before the build).** *Correction,
beside the claim above:* SLC 27.17 is the six-week final bill and says nothing about carrying a balance
forward. The rules that do are these, read in the consolidated text (to 1 August 2025, pp.245-246 and
342-345):

| What | The rule | Locus |
|---|---|---|
| What a credit is | "the amount by which the payments made by a Domestic Customer … exceeds the total amount of Charges which is due and payable … under that Domestic Supply Contract". It is a running account: payments against all charges due, not bill by bill | SLC 27.16 (operative text, now read; it closes the gap in `what_a_supplier_holds_to_size_a_direct_debit.md` §5, item 1) |
| Refunding it | Only "where … the relevant Domestic Customer requests". Otherwise the credit stays on the account, unless it is fair and reasonable not to refund (the supplier must then give reasons) | SLC 27.16 |
| What the bill tells the household | "what is owed to or by the licensee", and "when and how [it] needs to make any payments or will have payments deducted" | SLC 31H.12(a), (c), applied through 31H.1 |
| A fixed direct debit | SLC 27.13-27.15 cover a "regular direct debit payment of a fixed amount". The fixed amount is reassessed on the best and most current information. Ofgem expects a supplier to cut the DD of a customer in credit (`payments_and_direct_debit_2026-10-25.md`) | SLC 27.15; Ofgem 2022 decision |

What follows from these, as strong logic rather than a published rule: on an account where the household
pays what the bill asks (pay on receipt, or a variable DD that collects the bill), the amount asked is
what is owed. That is the new charges less the credit already on the account, with nothing to pay if
the credit covers them. The credit does not wait for arrears. It is used up by the next charges that
fall due. On a fixed DD, the fixed amount is still collected, so a credit builds up until the review
(SLC 27.15) or a request (SLC 27.16).

**GAP G8.13.** No published source says how a variable DD treats a credit brought forward: whether it
nets the credit off the next collection, or collects the bill and keeps the credit. The practitioner
question is still open. The build follows the bill rule (31H.12), because a supplier that collected more
than the bill said was owed would be collecting the very payments that 27.16 defines as Credit.

*Choices.*
11. *The credit comes off the next charge, in the walk.* `balance_settlement_from_outcomes` used to
    set a credit against arrears only. Now a paid bill on the same fuel's contract also uses up the
    credit waiting on the account. The household pays the bill less the credit, or nothing. The netting
    is recorded in `credits_applied` against that paid bill. The billing ledger prints the smaller
    payment, so the payment ledger's identity still holds: billed = collected + open + written off.
    This is the world's one payment truth, because a paid bill is paid as the bill says. Choice 4's
    level DD is the case that would hold the credit instead, and it waits on DD3.
12. *The limitation clock is untouched.* A bill wholly settled by credit is not a payment by the
    debtor (s.29(5)). But a credit waits on the account only when nothing on that fuel is outstanding,
    because it nets arrears first. So there is no debt whose clock it could restart, and the walk does
    not need to tell the two cases apart.
13. *Named limit.* The credit is netted when the payment lands, which is the bill's due date plus its
    lateness. A credit bill that falls due in that gap is netted against a bill whose statement was
    issued before it existed. The gap is days, so the overstatement is small. It is named here, not
    modelled.

**A failed final's arrears is what the bill asked (amended 2026-11-27, before the build).** The rule is
choice 11's: the final bill states what is owed (SLC 31H.12(a)), which is its charges less the credit on
the account. So when the final bill's collection fails, the debt the supplier pursues, and the figure its
notices print, is that ask less whatever part was paid, never the face. On the 601887d76a book the world
netted 95.72 of ledger credit off OCC-cede70b10116g's 113.13 gas final, asked 17.41 and was part-paid
8.45, so 8.96 was owed. The page opened a case at 92.50 with first and second notices. The leg's surplus
of level collections over bill faces is reconciled at the close (`level_collection_difference`, s.8.8b),
so it never sat in the walk's pool when the failed final arrived. The cash agreed and the letters did not.
PROS-2024-0270g is the same shape (page 54.08, ask 13.27, credit 40.81).

*Choices.*
37. *A failed level final takes the world's credit from the level surplus.* When a failed final bill on a
    level leg carries `credit_taken_gbp`, the walk first nets what its pool holds, as before, then draws
    what is still short of that credit from the leg's level surplus (the negative of
    `level_collection_difference`, never more), posted as `credit` dated by the last level collection.
    The close adds back what was drawn, so the surplus is not counted twice and no leg's closing balance
    moves. With no successful level collection there is no surplus and nothing is drawn. Control:
    `tests/simulation/test_a_final_bill_resolves_on_what_the_world_asked.py`.

#### 8.8c A level leaver's credit and its final bill (added 2026-11-11, before the build)

*Correction, beside the code:* `simulation/arrears_engine.py` and `LEVEL_DD_AREA_MAP.md` cite a
"s.8.8b" (one balance at close for a level leaver). That section was written in a worktree on 8 Nov and
reached origin only in two SALVAGE commits (2875feec62, 48f473b5df), never on this page. Its choices
are in the code's comments; this section does not restore it, it adds the two rules the 068b5e3cc8
book shows were missing.

**What the evidence shows.** On the 068b5e3cc8 book, `INV_REFUND_WITHIN_THE_PAGE_CREDIT` (written
blind, 3cb902dc8f) breaches 205 of 238 closure refunds, GBP 5,061.85 past the credit the page printed.
Two mechanisms, read off the pages:
- **A.** SYN-2016-369 held GBP 294.70 after its 8.95 final bill. It was refunded 303.65 on 20 Aug 2024
  and the 8.95 was collected by DD the next day. The final bill is off the level schedule, the walk
  took it as paid at its face beside the level credit, and the close refunded that credit whole. 187
  of the 205 have this shape.
- **B.** SYN-2016-493's -42.56 credit bill (Feb 2018) was drawn against the next level-paid bill at its
  42.87 face, while the bank paid the level 31.00, and the page printed that collection as 0.00. The
  walk lost 42.56 of credit and the page 31.00, so the close refunded 12.90 of a 55.46 credit, the
  final DD collected 26.13 at face, and the page closed GBP 11.56 in credit.

**What the rules say.** SLC 31H.12: a bill states what is owed to or by the licensee, and how payment
is to be made. SLC 27.17: the final bill is a statement of account, so it states the one balance.
SLC 27.16: a credit is payments in excess of the charges due under the contract. GSoP reg 6D: a credit
on the final bill is refunded within 10 working days. Read together: the final bill nets the credit
the account holds. If the credit covers it, nothing is collected and the rest is refunded. If not,
the bill asks for the difference and nothing is refunded. No source says a supplier collects a final
bill in full and refunds the credit separately. That would make the refund larger than the balance
the final bill states. (A level DD "collects its amount whatever the month's bill, a credit included":
`payments_and_direct_debit_2026-10-25.md`.)

*Choices.*
14. *A level leaver's credit meets its bills after its last level collection, oldest first* (A).
    The walk lists the netting as `credits_applied` kind "credit" against those bills. The billing
    ledger already prints a paid bill's payment less that credit (choice 11), so the final DD
    collects only what the credit does not cover, and the refund is the rest.
    *Correction, 12 Nov:* **the final bill only**, the leg's last bill row (SLC 27.17's statement of
    account). As written, the choice netted every paid bill after the last level collection. A leg that
    left level DD while still supplied pays its next bills on receipt at their face. The world collected
    them, and the walk printed them as settled by credit: SYN-2016-142g's 50.63, 61.28 and 8.58, plus
    PROS-2021-0117 and PROS-2023-0013g. That was 5 bills, GBP 297.64, on 3 legs of the 6fe7827ab2 book.
    Those bills fall under choice 17: the credit waits, and the close refunds it.
15. *A level-paid month draws no credit* (B). Its collection is cash of the level amount, and
    `level_collection_difference` already reconciles that cash to the face. A credit bill on a level
    leg waits on the account. It meets an arrears debt (as before), a bill paid off the schedule, or
    the refund at close.
16. *Named limit: a final bill whose DD failed is not netted.* A only nets bills the world collected.
    Where the final DD was returned and the household paid part of it later, the refund still includes
    money that arrives after it: 12 legs, GBP 256.38 past the page credit, on the 068b5e3cc8 book
    rebuilt through this change. Netting a returned final bill changes the world's payment outcome,
    which is a payment-truth change and not in this step.
17. *Leavers only.* A non-leaver that left level DD with credit is in the same position until its
    next review (G8.13, DD3). No refund exposes it, so it is not in this step.

**GAP G8.15.** (G8.14 is the salvaged s.8.8b's.) Whether a supplier presents a final DD at all when the account's credit covers the
final bill. The rules above imply it does not; no published practice confirms it. *Open (12 Nov):* the
world presents a mover's final month at the bill's face (`background/live_payment_triad.py`, `final_month`,
whose `_leg_credit` holds credit notes only), so choice 14's netting of the final bill is still the page's
alone: 195 legs, GBP 4,715.67, on the 6fe7827ab2 book (`SEAT_FINDING_A_LEVEL_LEAVERS_FINAL_BILL_IS_NETTED_ON_THE_PAGE_AND_COLLECTED_AT_FACE_BY_THE_WORLD_2026-11-12.md`).
*Correction, 16 Nov:* that open note is out of date in the code. Since 37d934286 (12 Nov), an ever-level
leg's final month takes the larger of its waiting credit and its own ledger credit off the face. The
G8.15 question about practice stays open.
*Correction, 23 Nov:* the net reaches **home movers only**. `final_month` needs `moved_out_on`, and only a move sets
it. A level leg that switches away has its final bill asked at face, while the page nets it and the refund pays
the netted closing. On 6a588a832f that left 149 legs, GBP 3,673.83, refunded short
(`SEAT_FINDING_A_SWITCHING_LEVEL_LEAVER_IS_REFUNDED_SHORT_BECAUSE_THE_WORLD_NETS_THE_FINAL_BILL_FOR_MOVERS_ONLY_2026-11-23.md`).
SLC 27.17 and reg 6D bind a final bill on any closure, a switch included, so choice 14 applies to switch-aways too.

25. *(written down 23 Nov; cited in code since 12 Nov.) The world nets a level leaver's final bill on any closure.*
    The ask is the face less the larger of the credit-bill credit waiting and the leg's own ledger credit, never
    their sum (`background/live_payment_triad.record_period`). "Final" is the leg's last bill on a closed account:
    the runner's `left` flag (`supply_points_that_left`), passed as `closing`, or a home move's `moved_out_on`. A
    switch sets no move date, so before 23 Nov the branch reached movers only. The same branch carries choice 26,
    so a switch-away's final bill now also asks the ledger debit, as the page (`debit_asked_gbp`) and the runner
    (`_left_level_owed`, "the leg's last asking bill") already read it. `final_month_nets` gains a row per
    switch-away's final month. The mover's exit draw stays keyed on `moved_out_on`: no seed moves.

**What the run records (added 16 Nov, before the build).** The 16 Nov book could not tell whether that
net fired. The page builds a paid bill's payment from its face (`tools/generate_billing_ledger.py`), and
no run field held the world's ask. So LEVEL_DD s.9.8 W1 and W4 were ungraded, and its two hypotheses
could not be separated: H1, the page balance cannot see the ask; H2, the branch does not fire on a book
(`SEAT_RESULT_THE_16_NOV_BOOK_ON_LEVEL_DD_W1_W4_2026-11-16.md`). The run summary now carries
`final_month_nets`, one row per mover's final month: the face; the credit-bill credit waiting; the
leg's ledger balance (ever-level legs only, negative is credit); the credit taken; the ask; the outcome;
and `netted_ledger_credit`, true when the ledger credit took more off the face than the waiting credit
would have. This is world truth for the harness's readers. It does not cross the seam, and no supplier
decision reads it.

#### 8.8d A refund pays only the credit the account holds (added 2026-11-11, before the build)

**What the evidence shows.** After §8.8c, `INV_REFUND_WITHIN_THE_PAGE_CREDIT` still breaches 12 of 176
closure refunds on the rebuilt 068b5e3cc8 book, GBP 256.38. Each closes at 0.00, and each refund pays out money
that reaches the account after the refund:
- a returned final DD part-paid later: PROS-2019-0318 is refunded 111.33 on 12 Jun 2023 while the page holds
  86.68. The 24.65 part payment posts the same day, after the refund. Also SYN-2016-139, -202, -361 and
  OCC-cede70b10116;
- a final bill paid after the refund: SYN-2016-244 holds 42.14 and is refunded 42.14 on 15 Jan 2018, but its
  77.82 final bill, raised 7 Jan, is paid on 21 Jan. On the refund day the page owes 35.68. Also SYN-2016-206g,
  -360, -360g, and OCC-2974d725d75a, whose last EBSS credit row is dated after its refund.

The closing balance is right: it is what the leg holds once all its money is in. The date is wrong. The refund
clock ran from the final bill's issue (reg 6D) whatever the balance was that day.

**What the rules say.**
- SLC 27.16: a credit is "payments in excess of the charges due". A payment not yet received is not a payment.
- GSoP reg 6D: refund "any outstanding credit balance" within 10 working days of the final bill. Where the
  final bill shows a debit, there is no outstanding credit then.
- Published practice: British Gas (its business help page) says that if the account is in debit at the final bill, the customer makes a
  final payment. Ofgem and Energy UK advise keeping the direct debit active until the final bill is settled.
  No source says a supplier refunds credit before the money in it has arrived.

**GAP G8.16.**
- When does reg 6D's clock start for a credit that only exists after the final bill, because the money that
  completes it arrived later? Nothing published says.
- How long does a supplier wait for a DD or card payment to clear before treating it as received? Nothing
  published was found. Bacs can return a DD for days afterwards.

*Choices.*
18. *The refund pays the closing credit on the later of: the final bill's issue, the last level collection
    (s.8.8b choice 2), and the last money the closing credit counts, plus the reg 6D 10 working days.*
    "Money" here means:
    - a paid bill with cash still due on it after netted credit;
    - a household repayment;
    - the part payment of a returned bill;
    - a credit row.

    This extends choice 2, which already runs the clock from a level collection taken after the final bill.
    The amount does not move. Only the day does.

    *Amended 2026-11-14:* a household repayment counts on the day its cash arrived, not on the later day
    the walk nets it, as held credit, against a returned bill. Under SLC 27.16 the credit existed from the
    cash day, and applying credit the account already held is not money in. The page has dated that cash
    this way since fix 2. On the r98 replay, dating it by the netting day had moved 23 money-in days later
    and held 3 refunds late (SYN-2016-139 by 9 working days). REPAYMENT_POSTING_AREA_MAP s.1 S6b; s.8 there.
19. *No clearing period is modelled* (G8.16). Money counts on the day it posts. The rule only stops a refund
    paying money the account has not yet been sent.
20. *Named limit, unchanged:*
    - A returned final DD is still not netted against the credit (choice 16). So PROS-2019-0318's
      household pays 24.65 it did not owe, and gets it back in the refund.
    - A level leg whose last level collection is years old still draws only credit-bill credit against its
      later bills. So SYN-2016-244 pays its 77.82 final bill whole and gets its 42.14 back afterwards, where
      the bill should have asked 35.68. That is SLC 31H.12 netting, not a refund rule. It is named here for its
      own step.

    Both are now visible as late refunds of money the household paid, not as refunds of money not yet received.


#### 8.8e A closing dual-fuel household: one fuel's credit and the other fuel's debt (added 2026-11-12, before the build)

**What the evidence shows.** The eleventh cold read (O14) found that on the 6fe7827ab2 book, 48 dual-fuel households
are refunded a closing credit on one fuel while the other fuel owes at least GBP 5 on the refund day:
GBP 3,786.62 refunded against GBP 5,662.78 owed, and GBP 2,254.02 of that debt is later written off
(`docs/staging/SEAT_FINDING_A_CLOSING_DUAL_FUEL_HOUSEHOLD_IS_REFUNDED_ON_ONE_FUEL_WHILE_IT_OWES_ON_THE_OTHER_2026-11-11.md`).
The reader's case is PROS-2019-0318. Its electricity is refunded GBP 111.33 on 26 Jun 2023, while its gas owes
GBP 1,047.61. *What our code does (discovery, not evidence):* in that run's own closing balances, 42 billing
accounts close with one fuel in credit and the other owing. 31 of them close before 22 Jan 2021, and 11 after.
The set-off the company already makes at a final bill (fuel page §8b) acts only on a level direct debit leg's
balance. The close refund reads each fuel alone.

**What the rules and published practice say.** This applies the reading in
`how_a_gb_domestic_book_splits_by_fuel_and_how_a_two_fuel_home_switches.md` §8b. It is not repeated here.
- **SLC 27.8D (from 22 Jan 2021).** Each contract must give the customer the right to set off any amount owed to
  it against any amount it owes under another supply contract, gas included. It is the customer's right. The
  licence neither grants nor forbids the supplier doing it unprompted.
- **SLC 27.16.** Credit is per contract. The supplier must refund it, "save where it is fair and reasonable in
  all the circumstances" not to, and must give its reasons. No Ofgem text read says whether the same household's
  debt on another fuel is such a reason.
- **GSoP reg 6D (from 1 May 2019).** Refund "any outstanding credit balance" within 10 working days of the final
  bill. It is written per account. It says nothing about the customer's other account.
- **Supplier terms.** EDF's residential terms, cl. 17.e (June 2024): "Either of us can use any credit you have
  on any energy account with us to pay off debt you owe us ..., including in relation to other energy
  accounts." SSE Energy Solutions' refunds page offers a customer with several accounts a transfer of the final
  credit to another account instead of a refund. That page is for business customers and is not domestic
  evidence. It shows only that a cross-account transfer at closure is an ordinary supplier operation.
- **The Energy Ombudsman.** Its individual case decisions are not published. A search on 12 Nov 2026 found no
  published Ombudsman or Ofgem text on set-off at a dual-fuel closure.

**GAP G8.17.**
- Do GB suppliers set a closing credit on one fuel against the other fuel's closing debt before refunding, and
  did they before SLC 27.8D? Nothing published says. It is practitioner-obvious either way, so it is a K4 question.
- What did domestic contract terms before 2021 say about cross-account set-off? Not read.
- Does SLC 21BA's back-billing bar reach a set-off? Still unanswered (fuel page §8b).

*Choices.*
21. *At closure, the company sets one fuel's closing credit against the same household's closing debt on its
    other fuel before it refunds. Only the remainder is refunded.* The set-off is the smaller of the two. The
    credit leg is then refunded `credit - set-off`. The debt leg owes `debt - set-off`, and only that is left to
    chase or write off. "Household" means the billing account both fuels bill under: it is already the company's
    collections ledger (fuel page §8, "One collections journey?").
22. *It applies across the whole window, not only from 22 Jan 2021.* The review set-off starts on that date
    because there the company is collecting. Here the company would otherwise be paying out money to a customer
    who owes it more. Before 2021:
    - SLC 27.16's "fair and reasonable" ground gives a lawful reason to keep the credit;
    - paying out and then writing off the same household's debt is a transfer to the household, not value
      created (M2).

    The pre-2021 legal basis is GAP G8.17. This choice errs towards the company, so its size is reported: on the
    6fe7827ab2 run's closing balances, 31 households and GBP 599.68 are set off before 2021, against 11 and
    GBP 740.01 after.
23. *The set-off happens on the credit leg's refund day, and both legs show it.* The credit leg posts it as a
    debit, and the debt leg as a credit. Each fuel keeps its own balance (SLC 27.16). The money only moves
    between them. Both legs print it in both places a household reads its balance: the account page and the
    statement's transaction history (`company/billing/statement_export.account_events`). Until 14 Nov 2026 the
    statement left it out, so on the 6fe7827ab2 run it closed away from the page on all 84 set-off legs.
24. *Only closing balances are set against each other.* Both legs must close. If one fuel stays on supply, its
    debt is not set against the leaving fuel's credit here: the review set-off in §8b and the live account's
    own collections handle it. *Named limit:* a household whose surviving fuel owes is still refunded on the fuel
    that leaves.
30. *(added 18 Nov 2026, before the build. Numbered 30 because 25 is cited in code comments but is not on this
    page, 26-28 are D5's in s.8.8f and 29 is s.8.8f's too.)* **The set-off reads the debt leg's issued-and-unpaid
    balance on the refund day.** Choice 21's "closing debt" is what the household owes on that day: every bill
    issued on or before it, due or not, less the money that has reached the account by the end of it. The final
    bill IS the closing demand (s.8.8f choice 29, SLC 27.17), so it is owed from the day it is issued. The first
    build read the balance after every payment the run would ever make. A final bill the other leg's direct debit
    collected 3-14 days after the refund counted as paid, so nothing was set against it. On run_output_8a300fa561,
    16 refunds had no set-off and 7 only a part one: GBP 483.51 refunded while the same household owed it
    (`docs/staging/done/SEAT_FINDING_THE_N29_BLIND_ROWS_23_ARE_ONE_CLASS_THE_SET_OFF_NETS_ONLY_DEBT_THE_HOUSEHOLD_NEVER_PAYS_2026-11-16.md`).
    The bill then asks its charges less the set-off (SLC 31H.12, as choice 11 does for a credit), so the later
    collection takes only the rest. The household is not refunded and then debited for the same money.
    Control: `tests/simulation/test_the_close_set_off_reads_debt_issued_but_not_yet_collected.py`.
    *Where it is decided (18 Nov 2026):* choices 21, 22 and 30 are decided by the supplier, from its own issued bills
    and collected payments (`company/billing/credit_refund.HouseholdCloseDebts`). The world states only the closure
    and when it happened. The replay on run_output_8a300fa561 is byte-equal.

#### 8.8f A level leaver's debit and its final bill (added 2026-11-16, before the build; D5 of `LEVEL_DD_AREA_MAP.md`)

**The question (D5).** Is a mover's final bill a "leaving" of level direct debit, after which the scheme's debit is
demanded on a separate closing statement 28 days later? Or is it the closing demand itself? The desk, the page and the
domain-invariant runner answer this differently, and the 16 Nov publish is refused on the result.

**What the evidence shows (8a300fa561 book, discovery).** SYN-2016-024g's gas leg was billed 55.95 (a 42.42 catch-up
included), 16.08 and 24.83 while its level debit collected 22.44 a month. The final bill (22907, issued 30 Oct 2016,
due 13 Nov) asked its own period's face, 24.83, and the mandate collected exactly 24.83 on 14 Nov. The page still owes
5.87 afterwards. **No document ever asked for that 5.87.** The desk opens a journey for it on 22 Nov. Its pre-leaving
cash is spent oldest bill first (`arrears_engine.left_level_asks`), so the shortfall lands on the final bill, which is
dated from its own due date. The runner (`_left_level_owed`) reads the same debit as owed only 28 days after leaving.
SYN-2016-075 and PROS-2021-0315 have the same shape. SYN-2016-471 has it too, plus a separate desk misdating (it reads
bill 45883 as off the schedule, so it asks 38.13 against 28.77 owed).

**What the rules and published practice say.** These are all already on this page, read together:
- SLC 27.17: the final bill is a statement of account, so it states the one balance (§8.8c).
- SLC 31H.12: a bill states what is owed to or by the licensee, and how payment is to be made (§8.8c).
- British Gas: if the account is in debit at the final bill, the customer makes a final payment. Ofgem and Energy UK:
  keep the direct debit active until the final bill is settled (§8.8d).
- Debt prevention at move-out includes "collecting the final bill by the existing direct debit" (§ above).

**The answer.** A final bill is **not** a leaving into pay-on-receipt. It is the closing demand. It states the leg's
whole balance, the scheme's unrecovered debit included. That balance is due on the final bill's own due date and is
collected by the existing mandate. The 28-day closing statement (`payments_and_direct_debit_2026-10-25.md`, "Leaving
level direct debit with a debit") is for a leg that leaves level DD **while still supplied** (S7), and only for that.
The world already does the credit half of this (§8.8c choice 14 and the triad's "A LEVEL LEAVER'S FINAL BILL NETS THE
SCHEDULE'S SURPLUS"). The debit half is missing, so 436 legs on the census leave on a final bill that asks only its face.

**GAP G8.18.** The final collection is for a larger, one-off amount, so does the supplier give the advance notice the
Direct Debit Guarantee requires for a changed amount? It is practitioner-obvious that the final bill itself is that
notice, given its 14 days, but no published text was found. K4.

*Choices (numbered from 26: 25 is cited in code comments but is not on this page).*
26. *The world's final bill for a level leaver asks its face plus the leg's debit on the supplier's own ledger*
    (`_leg_balance_on`, which already gives the credit side), less any part SLC 21BA bars at that bill (§ fuel page;
    `dd_balance_book`'s bar at the final bill). The household's final-bill outcome draw is unchanged and keyed as
    before. A failed final collection leaves the whole ask unpaid from the final bill's due date.
27. *The desk, the page and the runner read one due date for that debit: the final bill's.* The desk reads what the
    final bill asked (`note_bill_asked`), the page prints that ask on the final bill row, and the runner's
    `_left_level_owed` takes the leg's last bill, when it is the first after the scheme, as the demand: owed from
    its due date, not 28 days after.
28. *Direction of error (F11).* This raises move-out collections and lowers bad debt on the book, which is in the
    company's favour. It is fidelity: the rules above require the demand. The size moved is reported on the first book
    that carries it, beside the 6fe7827ab2 figure.

**Prediction, filed before any build (worker tick, 16 Nov 2026).** On the first book carrying choices 26 and 27, with
no other company or world change between it and 8a300fa561: `INV_OVERDUE_WITHIN_BALANCE` reads 0 of the 4 S9 openings.
It reads at most 1 overall, because a final collection that fails now opens on the debit from the final bill's due date,
which the runner then reads as owed. `INV_OVERDUE_WITHIN_PAGE_BALANCE` loses SYN-2016-471's 5 steps only if the desk's
misdating of bill 45883 is fixed in the same change. Otherwise it stays at 7. Write-offs at move-out on level legs fall.
How far they fall: **I cannot yet say.**

**Built so far (16 Nov 2026, world half only, switched off).** Choice 26 is in `background/live_payment_triad.py`
behind `FINAL_BILL_ASKS_THE_LEVEL_DEBIT`, which is False. A level leaver's final bill asks its face plus the leg's
ledger debit. It takes off the part SLC 21BA bars at that bill, read by the company's published rule
(`barred_at_charge_recovery`) over the periods the leg was billed. The desk is told the ask (`note_bill_asked`). The
run records `debit_asked_gbp` and `debit_barred_gbp` on each final-month row. The bar counts a collection settled after
its draw as uncollected, so it can only over-bar, which errs toward the household (F11). Control:
`tests/background/test_a_level_leavers_final_bill_asks_the_schemes_debit.py`. Three mutations each turn it red: the
debit dropped from the ask, the bar zeroed, and the desk not told. **Owed before the switch can turn on:** the page
(`simulation/arrears_engine.balance_settlement_from_outcomes`), where a level leaver's debit "stays a standing debt"
under s.8.8b choice 3, so a successful final collection must clear it there. The runner's `_left_level_owed` must
read the final bill as the demand (choice 27). SYN-2016-471's desk misdating needs its own trace. Turned on alone,
the world would collect a debit that the page still prints as owed.

**Built so far, the page (16 Nov 2026, still switched off).** The final-month row's `debit_asked_gbp` reaches the
page through the one payment truth (`world_payment_truth.build`), and the resolved final bill carries
`debit_paid_gbp` only when its collection succeeded whole. A part-paid or failed ask leaves the debit owed from the
final bill's due date (choice 26). The leaver's close takes that paid debit off the scheme's standing debt
(`balance_settlement_from_outcomes`), and the ledger prints it on the final bill's payment, so the page, the P&L and
the desk read one figure. It is zero while the switch is off, so no book moves. Control:
`tests/simulation/test_a_level_leavers_collected_final_debit_is_not_a_standing_debt.py`. **Still owed before the
switch turns on:** the runner's `_left_level_owed` must read a failed final bill as the demand (choice 27), and
SYN-2016-471's desk misdating needs its trace.

**Built, the runner (choice 27, 16 Nov 2026).** `_left_level_owed` reads a leg that leaves level on its last asking
bill in the whole record as demanded by that bill: owed on a day after its due date. A leg billed again after leaving
is still supplied (S7) and keeps the `LEFT_LEVEL_TERM_DAYS` closing statement. Control:
`tests/tools/test_the_overdue_row_reads_a_level_leg_on_its_schedule.py` (its leaver fixture is now billed again, S7,
and a final-bill leg sits beside it); three mutations (the final-bill branch never taken; the demand dated from
issue, not due; "final" read only up to the opening) each turn it red. **Graded on the f7e17b1316 book, runner the only
change:** `INV_OVERDUE_WITHIN_BALANCE` 4 → 0, the four openings being exactly SYN-2016-024, SYN-2016-075,
PROS-2021-0315 and SYN-2016-471 above, as predicted for row 4. `INV_OVERDUE_WITHIN_PAGE_BALANCE` stays 7 (SYN-2016-001
on 15 Aug 2023, two steps; SYN-2016-471, five steps, its 38.13 against 28.77). On a book built with the switch off,
the runner now reads a debit as demanded that the world's final bill did not ask; `background/next_book_requires.yaml`
admits no such book, so the gap lasts only until the switch-on. Still owed: SYN-2016-471's desk misdating, then the
switch-on in its own commit.

**Landed with the switch-on (17 Nov 2026).** The page control also drives `_resolve_bills`: only a whole success
pays the debit. Each of three mutations turns it red: the paid debit dropped from the close, the truth not carrying the
ask, and the engine never paying it. The switch-on lands in the same push as the page and the runner. Rows 4 and 7
for its first book are pre-registered in
`docs/staging/SEAT_FINDING_D5_SWITCH_ON_PRE_REGISTRATION_ROWS_4_AND_7_2026-11-17.md`. That file also holds the
prediction that SYN-2016-471 leaves row 7 without the desk fix, because its final collection now takes the debit and
no journey opens. SYN-2016-471's desk misdating stays untraced.

**Traced (17 Nov 2026, seat executor): it was not a desk misdating, and the cause was choice 26's own read.** The
"desk misdating" named above for SYN-2016-471 is **wrong** and is corrected here. The desk read the cash that crossed;
the world asked less than the page shows. `_leg_balance_on`, the read choice 26 cites, counted only bills already
**due** on the final bill's issue date, while it counted **all** the cash. 471's last regular bill (45893, 38.13,
issued 1 Mar 2021, due 15 Mar) was not due when the final bill was issued on 13 Mar. The level collection of 19 Feb
that had met it was still counted. So the leg read as 9.35 in credit, not 28.78 in debit. The final bill netted 9.35
off its 14.10 face and asked 4.75. No debit was asked. The page priced the payment at face (14.10), so its balance
reads 28.78, and the desk's ledger reads 38.13. On the 18f201c5bf book the same arithmetic gives every leaver on
`INV_OVERDUE_WITHIN_PAGE_BALANCE` exactly: SYN-2016-471 (9.35), -523 (25.28, the whole final bill netted, last bill
107.27 not yet due) and -546 (6.73, likewise, last bill 23.16). In each case, the desk's overdue less the page's
balance equals the amount netted.
29. *The final bill reads every bill issued before it, due or not.* The final bill states the one balance (SLC 27.17),
    and the page's close (`balance_settlement_from_outcomes`) already counts every issued bill. So `_leg_balance_on`
    now counts every bill issued on or before the day, except the bill being issued. The same read serves the
    credit-bill "waits" rule, where an issued-but-not-due bill is also owed under the contract (SLC 27.16).
    Control: `tests/background/test_a_final_bill_reads_the_last_bill_issued_before_it_whether_or_not_it_is_due.py`.
    With the due-only filter restored, it reads a credit of 50 where the ledger owes 10.

#### 8.8g No level direct debit before a payer is named (added 2026-11-25, before the build)

**What the evidence shows.** The f2c6979d01 book has 30 switch-away level legs where the world's final bill takes
more credit than the page nets. Graded against everything the page nets on a final bill (the credit-bill credit and
the level surplus together), 23 final bills disagree in that direction, by GBP 675.99. Three figures need keeping
apart:
- **The world's credit** is `final_month_nets.ledger_balance_gbp`: the supplier ledger's bills at face, less all
  the level cash the world collected, less credit notes.
- **The page's credit** is what `balance_settlement_from_outcomes` nets. It covers the bills some named payer is
  asked for (`payer_ask_gbp`), and only the level cash reconciled against those bills.
- **The gap** between them is level cash in months whose bill no named payer is asked for.

19 of the 23 are `OCC-` legs. OCC-3c914ee8cef5g is an example. Its January to March 2016 bills are wholly inside the
unnamed-occupier window (occupier share 1.0), so nobody is asked for them. The world still collected the GBP 39.55
level amount in each of those months. The world's credit was 162.66 and the page's 44.01. The difference is
118.65 = 3 x 39.55. Book-wide, 137 legs paid GBP 27,134.55 by level DD in months like these. The page never counts
that cash, so it is never refunded.

**What the rules say.** A direct debit is collected under the payer's Direct Debit Instruction, set up through
AUDDIS (`payments_and_direct_debit_2026-10-25.md` s.3). If a payment is taken without that authority, the payer's
bank refunds it under the Direct Debit Guarantee. The unnamed-occupier window is by definition the time before the
supplier knows who the payer is (s.1 case B: "The Occupier", identity unknown; B7 slice 5's `occupier_debt_gbp`). An owner's void has no occupying payer
at all. In both cases there is no instruction to collect under. So a level DD collected in such a month is money
this world could not take.

*Choice.*
31. *A month whose bill names no payer presents no level collection.* "Names no payer" means the occupier and void
    shares cover the whole bill, the same test `payer_ask_gbp` uses to ask nobody. The test reads the bill before
    the pre-bill gate. A bill the gate held still names its payer, and a level DD collects whatever the bill says.
    The month's row leaves the schedule (`InLoopLevelCollection.withdraw`), so the page, the world's ledger and the
    final bill read the same cash. This choice says which side was wrong: the world, which collected the cash. The
    page was right not to count it.

**GAP G8.19.** These cases are not handled here:
- When an occupier is later named, does a real supplier back-bill them for the window from their move-in date?
  `back_billing_and_liability.md` treats the window as the occupier's debt. If they are back-billed, the window's
  bills would be the named payer's and their level DD could start from move-in.
- The balance book still sizes the level amount from bills that include the window months.
- Four of the 23 disagreeing final bills are not `OCC-` legs: SYN-2016-099, SYN-2016-144g, PROS-2017-0293g and
  PROS-2024-0270g, GBP 74.63 together. Their cause is not yet attributed.
  *(Added 26 Nov: SYN-2016-099's share is attributed by choice 32 below.)*
  *(Added 26 Nov, later: all four are attributed. SYN-2016-144g and PROS-2017-0293g were grader artefacts: the grader
  read a settlement repayment as the final bill, and the page and world agree on both. PROS-2024-0270g is the page
  resolving a failed final DD on its face, not on the world's ask. That is the open page-side cause filed under
  SYN-2016-244. See SEAT_RESULT_THE_FOUR_UNATTRIBUTED_FINAL_BILLS_..._2026-11-26.md.)*

#### 8.8h A leg's bills are issued in period order (added 2026-11-26, before the build)

**What the evidence shows.** On the 3d3a8ee691 book, SYN-2016-099's one-day final bill (1 Mar 2017) was issued on
2 Mar, and its February bill on 5 Mar. Each bill's generation delay (`bill_generation_delay_days`, mean 3 days) was
drawn on its own, so a stub could get out of the door before the bill for the period ahead of it. On 2 Mar the world's
ledger held the leg's February level cash, but not the February bill. So the final bill netted a level surplus of
15.89 that February would have used up, and asked nothing. The page and the desk billed both bills, and the page
printed a 0.62 payment the world never collected (`INV_OVERDUE_WITHIN_PAGE_BALANCE`, 8 breaches). Of the ledger's
54,278 bills, 54 are issued before an earlier-period bill on the same leg. All 54 are stubs.

**What the rules say.** SLC 27.17 makes the final bill the bill that closes the account, and it states the one
balance. No source found states the issue order of a supplier's bill run, and none was searched beyond the
knowledge layer. This is stated as a belief from strong logic, not as a published rule: a billing run works through
a leg's periods in order. A final bill raised before the previous period's regular bill would not be the account's
final bill. It would also leave a regular bill issued after the account closed.

32. *No bill is issued before the leg's bill for an earlier period.* `simulation/arrears_engine.bill_issue_date`
    issues a bill on the later of its own generation day and the issue day of each of the three preceding
    month-end periods. Billing periods are calendar months, so the earlier periods end at the preceding
    month-ends. Three periods are enough: to bind from further back, a run would have to slip about 28 days per
    period skipped. The world's final-bill net, the page and the desk then read the same set of issued bills.
    Control: `tests/simulation/test_a_legs_bills_are_issued_in_period_order.py`. It fails when the lookback is 0.
    **Not fixed by this:** SYN-2016-244 (Jan 2018, already on receipt). There, the page holds the level surplus
    to the close instead of netting it against the paid final bill. That is a page-side shape and stays open.


#### 8.8i Only a leg on level at its final bill is asked the debit (added 2026-11-26, with the build)

**What the evidence shows (001e4f680a book).** PROS-2023-0338 went onto level DD on 17 Nov 2023. Both first
collections failed, and from Jan 2024 the household paid on receipt. Gas had its 28-day closing statement
(1 Feb 2024). Both legs moved out on 16 Nov 2024. Each final bill then asked a "level debit" (electricity 42.66,
gas 37.16) beside its face. That debit was the leg's October regular bill, issued and not yet paid, which the
household also paid on its own. So it paid twice, and the close refunded the excess on both fuels. The cause was
the gate: the debit half (choice 26) read "has EVER presented a level collection", a set that is never cleared.
Of the 201 final bills on that book that asked a debit, **10 legs (GBP 1,358.64 of debit)** were off level at
their final bill. All 10 paid on receipt, and none of the 191 direct-debit legs was off level, so the partition
is clean (SEAT_FINDING_PROS_2023_0338G_IS_NOT_N29_..._2026-11-26.md).

**What the rules say.** This is s.8.8f's own answer, already on this page. The final bill is the closing demand of
a leg that leaves level **at** that bill. A leg that left level while still supplied (S7) gets the 28-day closing
statement, "and only that". After that it pays each bill on receipt, so its ledger balance is those bills, each
with its own due date. It is not a scheme debit.

*Choice.*
33. *The final bill asks the level debit only of a leg whose previous bill presented a level collection*
    (`background/live_payment_triad.py`, `_leg_level_floor`, which is set when a bill presents a level collection
    and popped when one does not). The surplus half (choice 14) is unchanged: a credit on the leg is the
    household's, on level or not, and SYN-2016-244's netted surplus is the world's right ask. A leg that left
    level on supply keeps any real arrears on its ordinary bills, which the collections journey works. The run
    records `on_level_at_final` on each `final_month_nets` row. Control:
    `tests/background/test_a_leg_that_left_level_on_supply_is_asked_only_its_final_bills_face.py`. It asserts
    both sides of the partition and fails when the gate reads `_legs_ever_level`.
    **Prediction, filed before any book carries it:** on the first book at or after this commit, the 10 legs ask
    their final bill's face. PROS-2023-0338 pays 16.02 and 37.89, and neither leg is refunded.
    INV_A_CLOSING_REFUND_IS_WITHIN_THE_HOUSEHOLD_CREDIT has 0 breaches outside its class. The 191 on-level
    debits do not move.


#### 8.8j A final bill resolves on what the world asked (added 2026-11-26, with the build)

**What the evidence shows (91c32797b3 book, `final_month_nets`).** The page resolved five final bills on their
face where the world asked less. (a) Paid bills: SYN-2016-244 and SYN-2016-360g. The world netted the leg's
ledger credit (26.71, 3.03), which the page walk held in its pool as a level leg's settlement excess. A level
leg's paid bill draws only credit and set-off, so the page printed the face paid and refunded the credit at the
close. (b) Part-paid failed bills: OCC-cede70b10116g and OCC-6387bf64272a. The WORLD drew the gone household's
part payment as a share of the face, so the household paid 57.23 of a 3.61 ask and was refunded the rest.

**What the rules say.** This is choices 11 and 14 again. A bill asks its charges less the credit on the account
(SLC 31H.12), and a gone household part-pays the balance it is told, which is that ask. No source covers the
order in which a part payment meets a final bill's charges and the scheme debit beside them. This is a design
choice, labelled as such. **GAP:** whether a supplier allocates a final part payment to the charges or to the
level shortfall first.

*Choices.*
34. *The exit is drawn on the ask.* `LivePaymentTriad` passes `ask_gbp` to `mover_final_bill_outcome`, and
    `part_share` is the part over the ask. The exit model's outcome draw does not read the amount, so only the
    part's size moves.
35. *The page reads what the world asked.* `world_payment_truth.build` carries `credit_taken_gbp` and the part's
    cash (`part_paid_gbp`) beside `debit_asked_gbp`. A paid final bill that carries `credit_taken_gbp` draws that
    much waiting credit of any kind and posts it as credit, so the page prints the smaller payment. A failed
    final bill takes the world's part cash, or on an older book its share of the ask.
36. *A part meets the charges first, and the rest pays the scheme debit* (the GAP above). Taken whole off the
    face, it opened PROS-2016-0370g's case at -10.18 when the share was of an ask that carried a debit.
    Control: `tests/simulation/test_a_final_bill_resolves_on_what_the_world_asked.py`. Both legs are
    mutation-checked.
    Measured on the 91c32797b3 book with `credit_taken_gbp` patched in from `final_month_nets`: 6 page
    customers move, and no others. SYN-2016-244 pays 25.55 (was 52.26), with no refund. SYN-2016-360g pays
    0.00, settled by credit. Cede's part is 1.75 (was 57.23). With the refund log recomputed from the new
    walk, every moved leg's page balance is 0. Not changed: SYN-2016-139. It closes at 5.19 on both sides,
    attributed to repayment, not to ledger credit.


### 8.9 The void and the incoming occupier's first bill (added 2026-12-12, before the build)

*Why now:* on book 1f50f65dec, 91% of the +19,446 kWh over-bill on the 119 estimated move-in first bills
sits on bills over days the home stood empty
(`docs/staging/records/SEAT_PREREG_WHY_MOVE_IN_FIRST_BILLS_OVER_BILL_2026-12-12.md`). This section says
who those days belong to, before the billing changes.

*What the rules require [H].* There are three periods with three customers, and they must not be merged
(`back_billing_and_liability.md` §9.1, from the consolidated electricity SLCs and the statutes):
- **The outgoing tenant's tail.** It runs to the move-out date with two working days' notice, otherwise
  to the earlier of two working days after notice or the day "any other person begins to own or occupy
  the premises and takes a supply" (SLC 24.1, 24.2(a)).
- **The void.** In electricity it is a deemed contract "with the occupier (or the owner if the premises
  are unoccupied)" (Electricity Act 1989 Sch 6 para 3(1)). In gas it is "the consumer"; whether the
  owner of an empty home is the gas consumer is a **GAP** (`back_billing_and_liability.md` §9.4 item 2).
- **The incoming occupier.** Their deemed contract runs "as from the time … when he began so to supply"
  them. Citizens Advice: "You don't have to pay for energy that was used before you moved in."

So void energy and void standing charges belong to the owner (or the unnotified outgoing tenant). They
never belong to the incoming occupier. A supplier that bills the run from the last read to "The
Occupier" must split it at the move-in date (`back_billing_and_liability.md` §9.1, [D]).

*What published practice says.* Search results only, not fetched, 2026-12-12; cited for practice and
never for a number:
- Letting-agent guidance for British Gas accounts (Alto support attachments, support.altosoftware.co.uk)
  describes British Gas closing the void account, issuing "the final void bill" and opening the new
  tenant's account. A read taken "within 5 days of the move date" is accepted as the opening or closing
  read.
- Consumer guides tell the tenant to give the supplier their move-in date and an opening read, and to
  photograph the meter on the day they get the keys. Utility Warehouse: this "sets up your account and
  ensures your first bill is accurate". Confused.com, OVO and Citizens Advice say the same: read the
  meters on move day (§4).
- The risk named in that guidance is the void being billed to the tenant when no read reached the
  supplier. The Money Advice Trust's CfI response reports the same: "[tenants billed for a] period where
  the property is empty and their tenancy has ended" (§2.4).

*The opening read at a change of tenancy.* The change-of-tenancy read is what splits the void from the
occupier: it closes the owner's void bill and opens the occupier's account at their move-in date.
- On a smart meter in smart mode the supplier can take it remotely (§3).
- Otherwise it is the tenant's or agent's read, or an estimate.
- **GAP G8.20:** how often an opening read reaches the supplier at a domestic change of tenancy. No
  published share was found.
- **GAP G8.21:** where no read arrived, whether suppliers bill the void on an estimate at the meter
  point's EAC, or deem it to have used nothing beyond the standing charge. No published practice was
  found.

*What a real supplier is told, and when.*
- The incoming occupier's start date reaches the supplier from the occupier, or from a landlord's or
  agent's notice (§3, and `back_billing_and_liability.md` §9.3).
- **GAP** (`back_billing_and_liability.md` §9.4 item 5): how often, and how late, a supplier learns of a
  void at all.

*What our code does (2026-12-12, read from the code).*
- `simulation/run_phase2b.py::_admit_incoming_occupant` opens the `OCC-` account on the move date.
  `void_end` gives the occupier's start, and `as_void_row` turns the rows before it into the owner's
  void rows (standing charge, 0 kWh, `void_owner_charge_gbp`).
- `company/billing/monthly_bill_assembly.py::build_monthly_bills` partitions every row of the `OCC-`
  account into its bills from the move date. A void month with no read is estimated at the registry
  EAC over the void days (the `true_kwh == 0` branch), and joins the occupier's estimated run.
- So the void's estimated energy reaches the occupier in two places. On a month that straddles the void
  end, the occupier is asked for all of the estimate except the void's standing-charge share
  (`arrears_engine.payer_ask_gbp`). At their first actual read, the catch-up nets the whole run,
  void months included, against the occupier's account.
- A wholly void month names no payer (`void_owner_share` 1.0), so nobody is asked for it. Its
  estimate is still on the occupier's account record and in their catch-up.

*Choices (the build behind `DecisionPolicy.bill_void_days_to_the_owner`, default off).*
37. *The occupier's billing opens at their start date.* With the switch on, the company takes the rows
    the world marks as the owner's void as what it was told: the void ran to the occupier's start
    date. This assumes the supplier knew the start date by the time it billed the period (the GAP
    above). It errs toward the supplier knowing more than it may.
38. *A wholly void month is the owner's bill, on the void's settled charges.* The bill is the standing
    charge and the 0 kWh the void settled, as if the change-of-tenancy read had closed it (G8.21). It
    names no payer, as before. It stays out of the occupier's read history and estimated run, so their
    catch-up never nets it.
39. *A straddling month estimates the occupied days only.* The estimate's period starts on the
    occupier's start date. The void rows keep their settled standing charge, and the occupier's
    opening read is dated the day before their start.
40. *Off, every bill is byte-identical.* Control:
    `tests/company/billing/test_void_days_are_billed_to_the_owner_not_the_incoming_occupier.py`.

---

## Sources

- `docs/market_research/how_far_gb_households_move_and_what_their_new_home_uses.md` (this repo,
  2026-10-10): ONS internal migration matrices YE June 2020, EHS 2021-22 Annex 1.5, Huebner et al.
  2015 (G8.6-G8.8, §8.6).
- Ofgem, *Electricity Supply Standard Licence Conditions*, consolidated to 1 August 2025, SLC 24.1-24.3A,
  24.8, 24.17 (pp.216-220), SLC 27.13-27.17 (pp.245-246) and SLC 31H (pp.342-345),
  https://www.ofgem.gov.uk/sites/default/files/2023-03/Electricity%20Supply%20Standard%20Consolidated%20Licence%20Conditions%20-%20Current.pdf
  (fetched 2026-10-08, and again 2026-10-25 for SLC 27.16 and 31H; consolidated text, "not formal Public Register documents").
- The Electricity and Gas (Standards of Performance) (Suppliers) (Amendment) Regulations 2019,
  SI 2019/218, reg 3 inserting reg 6D, https://www.legislation.gov.uk/uksi/2019/218 (read 2026-10-24
  via https://lawplayer.com/uk/act/uksi-2019-218) (§8.8).
- Search results only (2026-11-11, §8.8d), not fetched: British Gas, "Business energy credits and refunds",
  https://www.britishgas.co.uk/business/help-and-support/billing-and-payments/getting-a-refund (a final bill in
  debit asks for a final payment); Ofgem, "Check if you are owed money on your energy bill",
  https://www.ofgem.gov.uk/information-consumers/energy-advice-households/check-if-you-are-owed-money-your-energy-bill
  and Energy UK, "Customer credit balances", https://www.energy-uk.org.uk/publications/energy-uk-explains-customer-credit-balances/
  (keep the direct debit until the final bill is settled). None states a clearing period (G8.16).
- Ofgem, *Good Energy pay a total of £150k to former prepayment meter customers due to a failure to
  issue final bills*, 7 May 2025, https://www.ofgem.gov.uk/decision/good-energy-pay-total-ps150k-former-prepayment-meter-customers-due-failure-issue-final-bills;
  *Octopus Energy pay a total of £1.5m …*, https://www.ofgem.gov.uk/decision/octopus-energy-pay-total-ps15m-former-prepayment-meter-customers-due-failure-issue-final-bills (§8.8).
- Ofgem, *Tackling energy debt when moving home – Call for Input: Summary of Responses*, June 2026,
  ¶2.1-2.8, 3.15, https://www.ofgem.gov.uk/sites/default/files/2026-06/Home-Moves-CFI-Summary-of-Responses.pdf
  (fetched 2026-10-08).
- Selectra, *E.ON moving home* and *OVO moving home* pages (https://selectra.co.uk/energy/providers/eon/moving,
  https://selectra.co.uk/energy/providers/ovo-energy/moving; accessed 2026-10-08): commercial summaries
  of supplier practice, cited for practice only and never for a number.

- Ofgem, *Call for input: Tackling Energy Debt in the Supplier Home-Moves Process*, 9 Dec 2025,
  https://www.ofgem.gov.uk/sites/default/files/2025-12/Tackling-energy-debt-in-home-moves-process-call-for-input.pdf (exec. summary; ¶1.6, 1.13–1.14, 2.1–2.6, 3.5–3.17; Q1–Q2; Information Box 1).
- Ofgem, *Guidance on Deemed Contracts*, 6 Nov 2023, https://www.ofgem.gov.uk/sites/default/files/2023-11/Guidance%20on%20Deemed%20Contracts.pdf (¶2.10–2.19).
- Gas Act 1986 Sch 2B para 8, https://www.legislation.gov.uk/ukpga/1986/44/schedule/2B.
- MHCLG, *English Housing Survey 2023-24 Headline Report: demographics and household resilience* (Annex A), https://assets.publishing.service.gov.uk/media/6746f3242cdbaeed4c527f5f/Annex_A_-_2023-24_EHS_Headline_Report_on_household_demographics_and_resilience.pdf (ch. 1; ch. 3 "Household moves", Fig. 3.4; Annex Tables 1.1, 3.7).
- Ofgem / TNS BMRB, *Consumer engagement in the energy market since the Retail Market Review – 2016 survey findings*, https://www.ofgem.gov.uk/sites/default/files/docs/2016/08/consumer_engagement_in_the_energy_market_since_the_retail_market_review_-_2016_survey_findings.pdf.
- Ofgem, *Understanding Consumers' Energy Tariff Choices* (fieldwork Mar–Apr 2024), https://www.ofgem.gov.uk/sites/default/files/2025-07/understanding-consumers-energy-tariff-choices-%20research-report-2024.pdf.
- Ofgem, *Review of domestic debt objections: our decision*, 25 Jul 2016, https://www.ofgem.gov.uk/sites/default/files/docs/2016/07/decision_on_review_of_domestic_objections.pdf; *Impact assessment*, https://www.ofgem.gov.uk/sites/default/files/docs/2016/07/impact_assessment_on_review_of_domestic_objections.pdf; *Decision on review of non-domestic objections*, Jul 2016, fn 26, https://www.ofgem.gov.uk/sites/default/files/docs/2016/07/decision_on_review_of_non-domestic_objections.pdf.
- Ofgem, *CSS Service Definition* (Annex 2), Nov 2019, https://www.ofgem.gov.uk/sites/default/files/docs/2019/11/annex_2_css_service_definition_0.pdf.
- REC change R0155 (Change of Occupier): Ofgem acceptance, https://epr-2025.ofgem.gov.uk/sites/default/files/2025-04/acceptance-of-R0155-change-of-occupier%20%281%29.pdf; summary, https://bpconsulting.co.uk/the-new-change-of-occupier-coo-process/; RECCo, https://retailenergycode.co.uk/ongoing-progress-to-improve-the-change-of-tenancy-process/.
- Citizens Advice, *Moving home and dealing with your energy supply*, https://www.citizensadvice.org.uk/consumer/energy/energy-supply/moving-home-your-energy-supply/moving-home-dealing-with-your-energy-supply/; *Check if you're responsible for paying an energy bill*, https://www.citizensadvice.org.uk/consumer/energy/energy-supply/problems-with-your-energy-bill/check-if-youre-responsible-for-paying-an-energy-bill/; *Response to Ofgem's CfI*, 20 Jan 2026, https://www.citizensadvice.org.uk/policy/publications/citizens-advice-response-to-ofgems-call-for-input-on-tackling-debt-in-the/.
- Money Advice Trust, *Response to Ofgem: Tackling energy debt in the supplier home moves process*, 20 Jan 2026, https://moneyadvicetrust.org/wp-content/uploads/2026/01/Money-Advice-Trust-response-to-Ofgem-Tackling-energy-debt-in-home-moves-consultation-paper.pdf.
- CMA, *Energy Market Investigation Final Report*, 2016, Tables 8.5–8.6, §8.160–8.161 (via `docs/market_research/continuous_behavioural_engagement_w2_14.md` §2c).
- Search results only (2026-12-12, §8.9), not fetched: Alto support attachments for British Gas void accounts, https://support.altosoftware.co.uk/hc/en-gb/article_attachments/6020404055327 (void account closed, final void bill, new tenant's account opened; reads within 5 days of the move date); Utility Warehouse, *How to set up energy bills when renting*, https://uw.co.uk/energy/guides/how-to-set-up-energy-bills-when-renting; Confused.com, *How to manage your energy if you rent your home*, https://confused.com/gas-electricity/guides/how-to-manage-your-energy-if-you-rent-your-home; OVO, *How to set up utilities when renting*, https://www.ovoenergy.com/guides/energy-guides/how-to-set-up-utilities-when-renting.
- SSE Energy Solutions (business), *Refunds and credits*, https://www.sseenergysolutions.co.uk/customer-help-centre/help-and-advice/refunds-and-credits (a closing credit transferred to another account instead of refunded; §8.8e). EDF residential terms cl. 17.e and Ofgem's Supplier Licensing Review decision (17 Nov 2020) on SLC 27.8D are cited from `how_a_gb_domestic_book_splits_by_fuel_and_how_a_two_fuel_home_switches.md` §8b.

**Severity:** LATENT · **Lane:** D_billing_metering · **Epoch:** 4 · **Atom:** `D48_billing_accuracy_the_company_measures_what_it_billed_against_what_was_used`

# The post-flip book breaches four invariants. Two are the runner misreading the meter exchange (fixed here); two are gas, and they predate any exchange

*Delivery seat, 7 Dec 2026. Drawn item `the-book-breaches-four-billing-invariants-and-the-publisher-refuses`.
Publish refused rc 82 on the book of run_complete_20261207T010504Z (a2e997fff2): 218 breaches no exception covers.*

## How it was measured

Only one post-flip book has been graded by the gate. Between 1 Dec and 7 Dec, every run from 749c76d497 on
carries the flip, and none was graded before a2e997fff2 (the sim-runner log has no `Domain invariants:` line
between 1 Dec 01:49 and 7 Dec 04:29). The last graded book, 372beda92f (pre-flip, c8a455f9d1), read:
CARBON clean (6,213 checked), SMART_BILLED flagged with 0 breaches, ESTIMATED_RUN 3 breaches (within the
exception's 6), METER_TYPE clean. So **the first breaching commit is bounded, not pinned**. It is in
372beda92f..a2e997fff2 (176 commits). Each cause below names the commit the rows point to.

The book read is the 49c49f49f1 run's ledger (06:55 today), copied out of the shared tree. It breaches
with the same counts as a2e997fff2 (195 / 14 / 7, plus CARBON 2 with `explore_carbon.json` beside it).

## The four, each with its cause and owner

| Invariant | Breaches | Cause | Owner | Disposition |
|---|---|---|---|---|
| INV_METER_TYPE_ONE_VALUE_PER_SUPPLY_POINT | 195 | 41edb5fcd (exchange on by default). Exactly the 195 supply points whose bills go traditional → smart | **the invariant's reading**: leg 2 assumed "the record carries no exchange date", which stopped being true at the flip. The first bill read from the new meter is the dated observable that §4e of `unbilled_energy_and_revenue_assurance.md` names | Fixed: one traditional → smart change passes; a reversal or a second change still breaches |
| INV_SMART_METER_BILLED_ON_ITS_OWN_READS | 14 fuel-years | 41edb5fcd. An exchanged point's header is Smart, so its traditional-meter estimates counted as Smart bills (elec 2016: 258 of 545 = 0.473) | **the invariant's reading**: the row's statement is about bills a smart meter sends, and the export carries each bill's own type | Fixed: per-bill type; every fuel-year is in band (elec ≤ 0.085 against 0.15, gas ≤ 0.205 against 0.25) |
| INV_ESTIMATED_RUN_CONSISTENT_WITH_THE_METER | 7 (exception allows 6) | **Not the flip.** 2 are the excepted electricity cause (a) (PROS-2016-0203, SYN-2016-565). PROS-2017-0396g (7.14) was already a breach pre-flip. The 4 new ones are gas summer runs: OCC-984394008a4bg 2023 (0.312), PROS-2016-0374g 2023 (3.146), and PROS-2017-0297g 2018 and 2021 (0.255, 0.331). All 4 lie wholly before any exchange, and the flip leaves pre-exchange reads byte-identical | the world's gas, predicted | Not fixed; exception NOT widened |
| INV_CARBON_PANEL_KWH_MATCHES_USAGE_PANEL | 2 (one account-year) | PROS-2024-0325g gas 2025. Jan was 1,847 kWh pre-flip and is now 9,736 kWh (314 kWh/day). The company correctly held Jan and Feb (`slc_6_7_billing_accuracy`: implausible for a resi gas account) and caught them up on Mar's bill (+20,164 kWh). The carbon panel sums invoices and the usage panel sums the run's bills, so the held months sit on one panel only | the world's gas level, predicted. The panels' different sources are a latent second defect that only a held bill exposes | Not fixed |

## Prediction, filed before any one-variable run

**P1.** The 4 new gas ESTIMATED_RUN breaches and the PROS-2024-0325g level come from **c68e5d6f01**: a
gas-heated fabric home now settles at its dwelling's level, dividing it by the EPC multiplier on the trace's
first day. Expected outcome: on a book at c68e5d6f01^ with everything else at a2e997fff2, the account's Jan
2025 gas is within 2x of 1,847 kWh, and at most one of the 4 gas runs breaches. If PROS-2024-0325g stays
above 5,000 kWh in Jan at c68e5d6f01^, P1 is refuted and the next suspect is 81cc88dd5a (S6, the renter
smart draw, which changes which gas legs are traditional).

**P2.** Fixing the world level alone does not close the carbon class. A resi account whose bills are held
and then caught up will still print different kWh on the two panels, because one counts invoices and the
other counts run bills. That needs its own fix: the carbon panel counts the catch-up line in the months it
covers.

## The exchange is modelled as a type change only (GAP, filed, not built)

A real exchange gives the supply point a new meter serial, a removal read on the old meter and an install
read on the new one. The world's exchange changes only `meter_type` in force. The serial and the register
carry straight through, so the new smart meter opens at the old meter's reading. A prototype that minted a
new serial at the exchange cleared METER_TYPE, but it newly breached
INV_ESTIMATE_FOLLOWS_THE_LATEST_ACTUAL_READS (2). That evaluator treats a new serial as a new supply, while a
supplier estimates from the supply point's history (the EAC/AQ is per MPAN/MPRN, not per meter). Doing it
properly is a world-plus-company build behind a K8 amendment to §4e. It is not a reading fix.

## Billing-accuracy figures inside the breach window

`site/data/billing_accuracy.json` on origin/main is sourced from `run_output_372beda92f_20261130T131841Z.json`
(published c8a455f9d1, 1 Dec). 372beda92f does not contain 41edb5fcd. **No published billing-accuracy
figure came from a book in the breach window.** The shared tree's dirty copy is from 49c49f49f1 (post-flip)
and has never been published. Its K2 split reads each period's own read-log meter type
(`billing_accuracy.meter_kind_from_read_log`), so the header-reading defect fixed here never reached it.

## After this commit

On the 49c49f49f1 book the gate reads **9 unexcepted breaches across 2 invariants** (was 216 across 3 with
the carbon panel unread, 218 across 4 on the a2e997fff2 grade): CARBON 2 and ESTIMATED_RUN 7 > 6. The next
publish is refused on those two, named above, until P1's run is graded.

## Controls (mutation-proven, in `tests/tools/test_the_domain_invariant_runner_reads_only_the_raw_export_and_every_evaluator_can_fire.py`)

- Drop the per-bill type test in `ev_smart_billed_on_reads`: `test_a_smart_share_counts_only_bills_read_from_the_smart_meter` reds.
- Permit every traditional → smart change, or every first change: `test_every_leg_of_the_meter_type_row_is_reachable` reds.

## Progress, 7 Dec (worker): the exchange date is now on the record, and leg 2 checks it

- **The concurrent attribution agrees.** The worker took the same draw in parallel. It re-ledgered
  D48's own flip pair (`16a17bbf3e`, one variable). Fuel legs whose bill type changes: 0 off, 187 on.
  Electricity 2016 smart-bill estimates: 0.545 by header and 0.110 by each bill's own meter in the
  on arm, against 0.110 off. That matches the cause in the table above for both rows.
- **One step past the reading fix.** The row permits Traditional → Smart "with a date". Dating the
  move by the first smart bill infers the date from the change it permits, so any single relabel
  passes. The supplier fitted the meter, so the date is its own (§4e, corrected beside its claim).
  Each bill from the exchange now carries `meter_exchanged_on`: the world feed, then the bill, the
  ledger and the raw export. Switched off, no key is added.
  - **Where a book carries the field,** leg 2 requires that date inside the bill's window.
  - **Books without it,** including the 49c49f49f1 book graded above, keep the first-smart-bill rule.
    So this commit does not move that grade (still 9 across the two gas rows).
- **Controls:** a dropped stamp reds the bill test, and a dropped window test reds the runner test.
  Both were run and reverted.
- **Still a GAP:** the new serial and the removal read, as above.

## P2, 7 Dec (delivery seat): the two panels now read one series, and a catch-up sits in the months it covers

- **The usage panel was wrong too, not only the carbon panel.** P2 assumed the usage panel held the
  measured energy, but it did not. It summed the run's bills, so it printed the two held estimates
  (9,736 + 7,664 kWh) that were never sent. March's read then measured 20,164 kWh. A carbon-only fix
  would still have breached by about 2,800 kWh. *(Corrected beside P2's claim.)*
- **The fix.** `tools/generate_customer_consumption.monthly_energy_used` builds a monthly series from
  the page's own invoices. Each usage line goes in its own period, and each catch-up line goes in the
  period it covers. The usage panel and `generate_explore_carbon._billed_by_year` both read it. Within
  a run, the catch-up scales the billed months, which keeps the estimates' shape; where a month billed
  nothing (held), it is spread by days. K8: `household_carbon_and_the_measures_that_save_it.md` §6b.
- **What moves.** Every estimated run that was corrected at a read now shows read-corrected months on
  both panels. 1,921 of 4,096 account-years move by more than 1% on the shared tree's pages. No month
  goes negative (0 of 1,021 legs). Spreading everything by days gave negative summer months, so it was
  rejected.
- **Controls:** `tests/tools/test_a_held_then_caught_up_run_is_the_same_kwh_on_both_panels.py`. Three
  mutations were run and reverted: drop the catch-up (4 red), the carbon panel back on usage lines
  (1 red), everything by days (2 red).
- **Not yet graded on a book.** The next publish cycle regenerates both panels. Prediction: CARBON
  reads 0 breaches on the next graded book. If it does not, the remaining breach is a panel built from
  a different page copy than the other.

## P1 graded, cheap route, no book (7 Dec, item `post-flip-gas-p1-grade-c68e5d6f01`)

**Verdict: P1 CONFIRMED for the level. c68e5d6f01 owns PROS-2024-0325g's Jan 2025.** The ESTIMATED_RUN half
is confirmed for 1 of the 4 homes and unread for 3.

Probes: `/var/tmp/se-p1/probe.py` and `hh.py`, run at 9d5c556d2b from the worktree root. The run logs
already on disk record the registry AQ line, which prints when the own-reads AQ moves more than 10% from the draw:

| Run (log) | Has c68e5d6f01? | PROS-2024-0325g registry AQ |
|---|---|---|
| `/var/tmp/longjob-w238v2-capture.log` (25 Nov) | no | drawn 9,712.5 → 12,141 kWh |
| `/var/tmp/c32c8/r2021.log` (1 Dec 19:17) | no | drawn 9,712.5 → 10,834 kWh |
| `/var/tmp/b8pounds/*`, `/var/tmp/longjob-c30-uplift-*` (3 Dec on) | yes | drawn 9,712.5 → **57,099 kWh** |
| `/var/tmp/s6pair/run_off.log` (3 Dec, S6 **off**) | yes | **57,099 kWh** |

So the next suspect, 81cc88dd5a (S6), is ruled out for this home: with S6 off the AQ is the same 57,099.

**Why, one home, directly** (`probe.py`). The register gives PROS-2024-0325g a steady EPC multiplier of 1.25
from 2016 to 2025, with no heat pump and no change, so this is not a small multiplier on the trace day
being divided out. The dwelling's own fabric trace (C1 weather, 2016) burns **60,610 kWh** of gas, and
`annual_kwh_at_reference_hdd` = **64,761 kWh** (177 kWh/day). With the switch on, the world base is
64,761 / 1.25 = 51,808, and the settled level is 64,761 at reference. With the switch off, the base is the
drawn 9,712.5 and the level is 12,141, which is the pre-flip Jan's 1,847 kWh. Jan 2025 at 9,736 kWh is
314 kWh/day in a cold month, consistent with a 177 kWh/day annual mean.

The dwelling (`hh.py`): detached, pre-1919, floor-area band 5, partial insulation, no loft or cavity
insulation, old combi boiler, EPC D. SERL's band-5 median (Fig 44) is 57.19 kWh/day. **The trace is 3.1x it.**

**ESTIMATED_RUN, one of the four.** PROS-2016-0374g: drawn 6,331 × 1.55 = 9,813 kWh, against a trace level of
**19,242** (terraced, pre-1919, band 2, poor insulation: 53 kWh/day against SERL terraced 24.19). The
same switch doubles its level. PROS-2017-0297g has no register record on 2016-01-01, so the probe cannot
build its trace. It is a band-1 flat (HLC 27 W/K) in the 2 Dec pair, so a level overshoot is NOT the
expected cause for it, and P1 may be wrong for this one. OCC-984394008a4bg is an incoming occupier's leg,
and the probe does not reach it. **That 1 of 4 is what is measured. The other 3 need the book.**

## The class is the fabric trace's top end: no prebound term

On the 2 Dec pair's `on` arm (`/var/tmp/se-gaslevel/pair_rows.json`, 91 gas-heated fabric homes, 2022), 23
homes settle above 1.5x SERL's median for their built form and **10 above 2x**. All 10 are high heat-loss
dwellings, HLC 361 to 584 W/K: PROS-2019-0318 99.3 kWh/day (2.77x), PROS-2021-0236 98.0, SYN-2016-570 86.5, …
The physics turns a big leaky house into its full calculated demand. The published record says real
occupants of poorly rated homes do not: **prebound**. Sunikka-Blank & Galvin 2012 find measured heating
about 30% below calculated on average, and about 40% below for the least efficient homes, with a sixfold
spread within a band (already in the commons: `docs/market_research/gas_boilers_and_heating_controls_2026-10-25.md`
§8, `heat_pumps_and_fabric_measures_2026-10-25.md` row 9). The K8 page for c68e5d6f01
(`a_gas_heated_homes_annual_level_is_its_dwellings_serl_figs_44_45_2026-12-02.md` §5) names a small-home GAP
but not this one, and its Q3 FAIL (band 5 +71%, band 3 +34%) is the same shape seen from the aggregate.

**I cannot yet say** whether prebound is the whole of it. Rival explanations, untested: the
band→floor-area round trip overstating a band-5 dwelling's area; a set point and heating hours that are
not occupancy-conditioned; the old-boiler efficiency applied at the low end of its range. Each is a
one-variable probe on `probe.py` before any build.

**Not done here, on purpose.** I have not added a clamp to the switch or the world level. A ceiling picked
to clear PROS-2024-0325g would be a number chosen because a number was needed. The fix is a world physics
change (R13, baseline fidelity, blind to P&L): a K8 amendment to §5 first, then the build. It is handed on as
its own item. The ESTIMATED_RUN exception is NOT widened.

**P2 stands as filed.** It is independent of the level: a held-then-caught-up bill still splits across
the two panels whatever the level. It is handed on separately.

*(The two sections above were landed as 86df3d3a8 but lost their promotion to a merge conflict, so they
reached origin only with the next commit to this file. P2 has since landed: see "P2, 7 Dec" above.)*

## Top end: pre-registration, filed before any arm ran (7 Dec, item `gas-trace-top-end-prebound-k8-then-probe`)

**Correction to "no prebound term", above.** The world has one. `fabric_demand_path.build_fabric_series`
feeds each year's `comfort_constraint_for` the PREVIOUS year's heating bill (at 4p/kWh, pressure
0.35 x (bill / £1,200 - 1)). The EFUS set-point offset by EPC band (`setpoint_offset_for_fabric`: E -1.0 °C,
F/G -1.8 °C) is a second fabric-linked term. What is true is narrower. **The world level reads only
the trace's first 365 days** (`run_phase2b._gas_fit_end`), and that year has no prior bill, so it is
generated without the bill-pressure half. Two of the item's four rival probes also point the WRONG way
on the code's own constants. Band 5 is heated as 144 m², against a 230 m² band midpoint
(`floor_area_m2`'s 1..6 bedroom clamp). An OLD boiler already runs at 0.80, which is the top of the
non-condensing range. Fixing either would raise the level.

Measure: each home's `annual_kwh_at_reference_hdd`, C1 weather 2016-17, over the 91 gas-heated fabric
homes of the 2 Dec pair. The harness is `/var/tmp/se-p1/top/arms.py`. Each arm changes one thing
against `base`. The count is homes whose level / 365 is above 2x SERL Fig 45's median for their built
form, read on the base arm first.

| Arm | One change | Prediction |
|---|---|---|
| P0 | level read from the trace's 2nd year (bill pressure acting) | Only homes whose heating bill exceeds £1,200 at 4p (about 30 MWh of heating) move. PROS-2024-0325g falls 15-30%, so it is still above 2x SERL band 5. The count above 2x falls by at most 3 |
| (a) | published prebound, scaled by EPC | **Not a run: arithmetic, an upper bound.** Sunikka-Blank & Galvin compare measured use against a standard-occupancy CALCULATION. The trace is not that, because it already carries EFUS set points by EPC and the bill pressure. Laying 30-40% on top double-counts whatever share of the gap those terms already are. It is shown only to size the question |
| (b) | band homes at their band midpoint area | **Wrong-way:** band-5 levels RISE 30-60%, and the count above 2x does not fall |
| (c) | occupancy-conditioned schedule | Not wired on the trace path (`premise_trace.py:2177` passes no `daytime_occupancy_rate`). Prediction: mixed, with a median move under 10%. It cannot close a 2-3x top end |
| (d) | old boiler 0.80 -> 0.70 | **Wrong-way:** heating rises about 14% on old-boiler homes |
| (e) | **added:** EFUS E4, 63% of mains-gas homes leave a room off (`partial_home_heating_for`'s documented unbuilt gas arm) | Gas homes fall about 8-15% at the median. The count above 2x falls by 1-3. Alone it does not close the top end |

**Prediction for the whole, filed now:** no single sourced arm brings the count above 2x to 0. If
P0 + (e) together leave more than 3 homes above 2x, the remaining cause is not on this list. The
next suspects are then the fabric's own U-values for pre-1919 solid walls (measured in situ about
1.3-1.6 against RdSAP's 2.1; BRE/SPAB) and the single-zone model. That would be a new K8 question, not a clamp.

## Top end: graded (7 Dec). No world build: the comparator was the defect, not the trace

76 of the 91 homes built a trace (15 have no register record on 2016-01-01). On the base arm, **13 of
76** are above 2x their built form's SERL median. The levels are on each home's electricity-leg seed;
see the second finding below for why that differs from the gas leg the book settles.

| Arm | Result | Prediction |
|---|---|---|
| P0, 2nd year | Count 13 -> 13. Median y2/y1 1.017. PROS-2024-0325g 64,761 -> 60,928 (**-5.9%**, intensity 0.05 -> 0.41) | Count fall held (0, at most 3 predicted). **PROS-2024-0325g's 15-30% was wrong: it fell 6%.** At 4p the year-1 heating bill passes £1,200 only above about 30 MWh, so the term barely fires (top-end intensities 0.05-0.125) |
| (a), arithmetic | Count 13 -> 4, but the median falls 11,612 -> 8,365 (**-28%**, which breaks the SERL centre the 2 Dec grade passed), and p90/median goes only 2.29 -> 2.20 | Held: laid on top it double-counts, and a flat cut moves the centre, not the spread |
| (b), area | Band 5 **+58-59%** (PROS-2019-0318 30.7 -> 48.9 MWh). Count 13 -> 12 on n 68 | Held: wrong-way, 30-60% |
| (c), occupancy | Median **-3.9%**, top end -2 to -8%. Count 13 -> 12 | Held for size (under 10%). "Mixed" was wrong: every home fell |
| (d), boiler 0.70 (direction only, not a sourced value) | Old-boiler homes **+13.3%**. Count 13 -> 15. 11 of the 13 top-end homes have OLD boilers | Held: wrong-way, about 14% |
| (e), gas rooms off (E4 63%) | Median **-5.4%** (p10 -15.9%). Count 13 -> 12 | Count fall held (1). **The median move, predicted 8-15%, was smaller** |

**The filed whole held:** no single sourced arm reaches 0, and P0 + (e) leave about 12. By the filed
rule the remaining cause "is not on this list". Before naming a new suspect I graded the instrument,
and **the instrument was the defect.** "Above 2x a median" is not a property of the world. Against
the published *spread* (`need_domestic_gas_high_tail.md`, DESNZ NEED 2024, 37,400 gas-heated
records):

| | NEED 2024, all gas-heated | Book base, 76 homes |
|---|---|---|
| median | 10,000 | 11,612 |
| p90 / median | 1.95 | 2.29 |
| p95 / median | 2.35 | 2.74 |
| share above 2x the median | about 9% (between p90 and p95) | 14.5% (11 of 76) |
| above 50,000 | 0.57% | 0 |

The book's spread runs about 17% wider at p90, and 11 of 76 against about 6.8 expected is +1.7 sd.
**That is not outside the published spread at this n. We cannot tell.** PROS-2024-0325g's 64,761 sits
in NEED's pre-1930 detached over-150 m² class, where 13.3% are above 50,000. NEED is 2024 use, after
the crisis cut, against a pre-crisis trace level, and that tilts the comparison *against* the world.
By built form only flats sit outside: p90/median 1.29, the known small-end GAP (K8 §5).

**So, on purpose, nothing is built:** no clamp, no prebound term laid on top, and the ESTIMATED_RUN
exception not widened. A control keyed to "a home's level far outside the spread for its class" is
the right property. Here it would need NEED's class-conditioned percentiles, which the commons carries for
four detached rows only (GAP, named in K8 §5). A check against today's two numbers would be keyed to an
answer.

**What this does to the item's WHY.** It said the two publish refusals come from the top end. That
holds for neither. CARBON 2 was the panels' split (P2, landed ad3ce502aa; it predicts 0 on the next
graded book). In ESTIMATED_RUN, 3 of the 4 gas runs are UNDER-estimates (r 0.255-0.331), which an
overshooting level cannot produce. PROS-2017-0297g is a band-1 flat (HLC 27): a home with a small heating
share uses more in summer than the class shape bills, which mirrors exception cause (b). Only
PROS-2016-0374g (r 3.146) fits the level. **The next book is what grades both.**

## Second finding, en route: one household's two fuel legs are drawn as different occupants

**Severity: LATENT.** `fabric_physics._base_seed_for` and `premise_trace._base_seed_for` key every
behaviour draw (set point, schedule, away days, appliances) on the premise id. The gas leg's trace is
built under `PROS-2024-0325g` and the electricity leg's under `PROS-2024-0325`, so the same dwelling
with the same HLC 584 W/K burns **64,761 kWh of gas on one draw and 43,129 on the other**. The world
settles gas from the first and electricity from the second: two sets of people in one house. It does
not move the distribution, since both are fair draws. It does break the coupling a dual-fuel customer's
two bills should share, for example a long absence showing on one bill and not the other. About 34 gas
accounts lack the `g` suffix (the ESTIMATED_RUN exception's own count), so the right key is the
household, not a string strip. Handed on, not built.

## Graded on the first book carrying ad3ce502aa (7 Dec, item `grade-post-flip-book-carbon-and-gas-estimated-runs`)

**The grade.** The publisher's 11:49 UTC cycle ran at ad3ce502aa (the sim-runner worktree's reflog:
checkout to ad3ce502aa at 11:34). It regraded the 49c49f49f1 run with panels rebuilt by the P2 code:
**7 unexcepted breaches across 1 invariant** (`docs/reports/DOMAIN_INVARIANTS.md`, 11:49).
- **CARBON: 0 of 6,219 account-years. P2's prediction held.**
- METER_TYPE 0 of 1,021, and SMART_BILLED 0 breached. The 9d5c556d2b reading fix holds on the gate.
- ESTIMATED_RUN: 7 of 2,336, against an exception that licenses 6. The publish is refused on this alone.

**The seven runs, each read against its own bills** (`site/data/customers/<id>.json`; the probe below
reproduces the gate's ratio to the third decimal on all four gas runs). "AQ in force" is the bill's
estimate divided by the EUC01B month share, compared with the advance between actual reads over the
nearest year. "Own Jun-Aug" is the home's measured use across the run, scaled to 92 days, as a share
of that year. The class shape puts 7.2% of the year in Jun-Aug.

| Run | r | AQ in force / measured year | Own Jun-Aug | Cause |
|---|---|---|---|---|
| OCC-984394008a4bg gas Jun-Aug 2023 | 0.312 | 4,073 / 4,208 = **0.97** | **24.9%** | shape: flat home (11.4 kWh/d in summer, 11.7 kWh/d Nov-Jan) |
| PROS-2017-0297g gas Jun-Aug 2018 | 0.255 | 2,295 / 2,938 = 0.78 | **24.6%** | shape: flat home (about 8 kWh/d in every read month). Its AQ is 22% low in its first year |
| PROS-2017-0297g gas Jun-Aug 2021 | 0.331 | 2,970 / 2,952 = **1.01** | **24.4%** | shape: the same flat home |
| PROS-2016-0374g gas Jul-Aug 2023 | 3.146 | 14,490 / 14,056 = **1.03** | **2.6%** | shape: heavy-heating home, cause (b)'s own side |
| PROS-2017-0396g gas Feb-Sep 2019 (8 bills) | 7.144 | about 20,700 / about 2,150 = **9.6** | flat, 6-8 kWh/d | **AQ level**: a heat-pump home on the 0.12 gas residual, still estimated on its pre-pump AQ after the Jan 2019 actual read (the 27 Nov heat-pump finding's P3 leg). It breached before the flip too |
| PROS-2016-0203 elec, SYN-2016-565 elec | excepted (a) | | | electrically heated homes, the exception's own cause |

**Corrected beside the claim.** The 'Top end: graded' section said "Only PROS-2016-0374g (r 3.146) fits
the level". **That was wrong.** Its AQ in force is 1.03 times its measured year. It over-bills summer because
it is a heavy-heating home (2.6% of its year in Jun-Aug, against the class's 7.2%). That is exception
cause (b), as with SYN-2016-396g. None of the four new gas runs is the level. Each is the EUC01B shape
applied to a home at one end of the heating-share range. A flat home is billed at about 7.2/24.7 = 0.29
of its summer by construction, which is the 0.255-0.331 read here. The one level breach is
PROS-2017-0396g, and it predates the flip.

**Why it is not fixed here.** The exception is not widened. Its reason licenses (a) only, and its
`retired_by` already names the remedy for (b): British Gas's gas rule, "the same period the previous year"
(`how_a_supplier_shapes_an_estimate_for_an_unread_month.md` s.5b and s.11). That rule is built as
`DecisionPolicy.bill_estimate_reads_the_same_period_first` (11a4387c6f, default off). Its 25 Nov
pre-registration (`docs/staging/records/SEAT_PREREG_D48_THE_ESTIMATE_READS_THE_SAME_PERIOD_FIRST_2026-11-25.md`)
has never been graded on a book.

**Prediction for the switch, by hand, filed before any book has it on** (each bill's own
`same_period_advance` over the actual reads the page held before the bill began):

| Run | r now | r with the switch | Advance it reads |
|---|---|---|---|
| PROS-2016-0374g Jul-Aug 2023 | 3.146 | **2.100 (leaves)** | 2022-04-01..07-31, 2022-08-01..09-30 |
| PROS-2017-0297g Jun-Aug 2021 | 0.331 | **0.847 (leaves)** | 2020-06-01..07-31 (Aug: none) |
| OCC-984394008a4bg Jun-Aug 2023 | 0.312 | 0.312 (stays) | none: its 2021 and 2022 summers were unread |
| PROS-2017-0297g Jun-Aug 2018 | 0.255 | 0.255 (stays) | none: its first summer |
| PROS-2017-0396g Feb-Sep 2019 | 7.144 | 7.144 (stays) | none |

So the predicted count is **7 -> 5, range [4, 8]**. The electricity rows follow the 25 Nov prereg's own
predictions, and up to 3 new breaches may appear. **Read this carefully: at 5 the gate passes on count,
but 3 of the 5 are causes the exception's reason does not name** (two flat-home first or unread summers,
and one AQ level). The ceiling is count-only. A pass at 5 would be the count, not the cause. The
grader must re-base the exception's scope to name what it then covers, or refuse.

**Not read here, handed on.** Why two of the three flat gas legs are flat from their first measured
month (PROS-2017-0297g from Sep 2017). Neither has a drawn household (`live_drawn_households`), so
neither is a mid-life heat-pump switch on the register. A flat gas leg with no space heating is a real
population, but its share in GB is NOT ESTABLISHED here.

Probes: `.probe_aq.py`, `.probe_sp.py` (worktree root, read-only over `site/data/customers`, at
bcad9f59b6). Not committed.

**Redrawn 8 Dec, premise spent.** `grade-post-flip-book-carbon-and-gas-estimated-runs` was drawn again after
the grade above had already landed on origin in `bd0437e564`. Re-read at draw: both gate markers exist
(`/var/tmp/se-landed-gas-trace-top-end-prebound-k8-then-probe.sha`, and this item's own landed marker), and
the asks, CARBON on the first ad3ce502aa book and each gas ESTIMATED_RUN read against its AQ in force and
shape, are answered above. Nothing was re-run or re-graded. The remainder, running the same-period switch
pair, is carried by `grade-same-period-switch-pair-on-the-post-flip-book`.

## The same-period switch graded on a pair (8 Dec, item `grade-same-period-switch-pair-on-the-post-flip-book`)

**The pair.** This is one commit, 856758c1e9 (it carries ad3ce502aa and 151e44f943; it predates ae4fe0cd92), one
seed and one world, with only `DecisionPolicy.bill_estimate_reads_the_same_period_first` differing. The pair
was launched by another lane at 23:17 on 7 Dec as `d48-same-period-pair-856758c1e9`, and both arms finished
at 01:53. It was not re-run here. Its driver graded the ledger alone, where ESTIMATED_RUN reads NOT_IN_EXPORT
(`printed_invoices`). So each arm's printed pages were built here from that arm's own run output and ledger,
by `generate_customer_data` then `generate_invoice_data` (the publisher's order) into a directory of the
arm's own. The runner was then run with `--printed`. Scripts and outputs are in `/var/tmp/se-sp-grade/` and
`/var/tmp/se-sp-pair/` (`inv_printed_{off,on}.json`, `estrun_{off,on}.json`). The payment-ledger,
consumption and carbon steps were not built, so the rows that need them are not graded here.

**The off twin is not the 7 Dec book.** It also reads 7, but they are a different seven.
PROS-2017-0297g has no page on this book. PROS-2019-0302 electricity (3.103) and PROS-2019-0302g gas
(0.322) are new. So the 7 Dec hand predictions for 0297g cannot be graded, and per the 25 Nov
pre-registration the arm is graded against its own flag-off twin.

**ESTIMATED_RUN: 7 -> 3 (predicted 5, range [4, 8]). The range is refuted on the low side, and no new
breach appears.**

| Run | off | on | Predicted |
|---|---|---|---|
| PROS-2016-0374g gas Jul-Aug 2023 | 3.146 | leaves | leaves (2.10). Held |
| PROS-2019-0302 elec Jun-Jul 2021 | 3.103 | leaves | not on the 7 Dec book |
| PROS-2019-0302g gas May-Jul 2024 | 0.322 | leaves | not on the 7 Dec book |
| SYN-2016-565 elec Jun-Jul 2019 | 3.06 | leaves | excepted (a), not predicted to leave |
| OCC-984394008a4bg gas Jun-Aug 2023 | 0.312 | 0.312 | stays. Held |
| PROS-2016-0203 elec May-Aug 2022 | 3.126 | **3.016** | stays. Held, 0.016 over the line |
| PROS-2017-0396g gas Feb-Sep 2019 | 7.144 | **8.272** | stays. Held, and worse: on the pre-pump same season |

**Electricity (25 Nov pre-registration).**
- Breaches go 3 -> 1. Prediction 3 said (a) would not be cleared as a class, and it holds by one row,
  PROS-2016-0203, at 3.016.
- The coupled electricity gap (`tools.couple_w2_36_d48 --book`) goes 0.4306 -> 0.3378. The prediction was a
  small move, -0.005 to 0.39 [0.37, 0.405] from 0.3955. That is refuted: the move is about 18 times the
  prediction, and below its range. (The stated refutation, above 0.405, is not met.)
- Read this with care: the gap's no-skill reference is built from each book's own estimates, so it moved too
  (206 -> 228 kWh). The like-for-like figure is the company's own MAE: electricity 88.85 -> 76.88 kWh (-13.5%),
  gas 280.08 -> 277.40 (-1.0%).
- The 25 Nov rows 1-7 are a different book's accounts, so they are not graded here.

**The switch breaks another row: INV_ESTIMATE_FOLLOWS_THE_LATEST_ACTUAL_READS goes 0 -> 482 breached (90 ->
1,256 flagged), on 132 accounts (187 electricity bills, 295 gas).**
- All 482 are bills the switch moved: their kWh differs from the off twin's same bill. In all, the switch
  moved 7,383 of the book's 18,219 estimated bills.
- The row grades an estimate against the policy the supplier *declares* (`declared_policy`), and that policy
  has no same-period rung. On the reads rung, an estimate must sit within the references ending at the last
  actual read. A same-season advance from a year earlier is not one of those.
- Part of this is the declaration lagging the build, which is how `quote_figure_moves_at_each_read` was added
  on 26 Nov. But not all of it can be. The row's statement also requires that after a read confirms a step
  change, the next estimate lies between the latest and the longer advance. A same-season figure from before
  the change ignores it. PROS-2017-0396g's 7.1 -> 8.3 is that case on the other row.

**Disposition.**
- The switch stays off. On the pair it removes four ESTIMATED_RUN breaches and adds 482 elsewhere, so the
  publish would be refused harder, not released.
- The exception is not widened, and it is not re-based. The live book is flag-off and still reads 7 > 6.
  With the switch on, the count passes (3 ≤ 6), but two of the three (OCC-984394008a4bg flat home, 0396g AQ
  level) are causes its reason does not name. That would be a count pass, not a cause pass.
- What the switch needs before it can be turned on is a design step, K8 first, and it is not built here:
  1. `declared_policy` gains a same-period rung.
  2. The same-period route yields to a read-confirmed step change (no same-season advance from before the
     latest change in level).
  3. The pair is then re-run at a commit carrying ae4fe0cd92, which moves 0396g's case on its own.

**Redrawn 8 Dec after its landing (delivery item `d48-same-period-pair-grade-856758c1e9`).** All three asks
are spent at b48dac1b12: (1) the HEAD book at 856758c1e9 reads ESTIMATED_RUN 7 > 6 (DOMAIN_INVARIANTS.md
git= line confirmed); (2) the pair is graded above, against its own off twin; (3) the re-base was
deliberately declined, for the reason above. Disposition: premise-spent. The remainder is the three-step
design under the switch, which needs its own K8 page before any build.

**Severity:** LATENT · **Lane:** W2_customer_generator · **Work:** `household-utility-build` (step 1 of 5)
**Knowledge:** `how-gb-households-weigh-their-needs` -- `docs/market_research/how_gb_households_weigh_price_against_hassle_certainty_control_and_carbon_2026-12-09.md` §9; design `docs/design/HOUSEHOLD_UTILITY_DRIVES_BEHAVIOUR_DESIGN_2026-12-10.md` §1.1, §2, §6, §8

# Pre-registration: what the per-household utility scorer reads on the last graded book, written before it runs

*Written 2026-12-10, before `simulation/household_need_weights.py` and `tools/need_weights_value_verdict.py`
were changed. Step 1 of the design's §8 is the only step that does not wait on another.*

## What step 1 changes

1. **The unit.** ΔU_h in utils pinned per household, with no £ rate across households. The published size is the
   money-metric view: ΔU_h over h's utility of one of its own pounds, labelled as derived and never summed.
   The level of β_cost on the logit scale is a GAP (step 2 fits it to the Big Switch saving gradient). Signs, shares
   and the money-metric view do not depend on it, so step 1 publishes only those.
2. **Affordability before attitude (§1.1).** A household under money pressure (structurally negative margin, or a
   buffer under £1,000 per WAS) has its carbon weight and the taste part of its control weight scaled by `a`,
   swept {1, 0.5, 0}. Certainty is not attenuated. m_h (the cost-weight rise) is a GAP carried as 1. Sweeping it would
   attenuate certainty too, which the design rejects.
3. **Time has no £ rate (K8 §9).** The DfT travel-time anchor goes. Time keeps its income gradient (direction
   only) as a relative weight. Its level is None with its reason, so a measured nonzero time delta names `time`
   as unpriced and can never read as "better".
4. **The three-part draw.** Each latent is split into structural, attitudinal and noise parts. The noise share of the
   total is swept {0.5, 0.7} (§9 row 8). The split leaves each household's latent unchanged, so **by construction no
   scoring output moves with the noise share**. It matters from step 2 on, when behaviour and discovery read the parts.
5. **Reporting (§6).** Breaches are counted first. Then come the share better, unchanged and worse, overall and by
   precarity band and payment method, then the median and quartiles of the money-metric view, and the transfer
   part in real £. The verdict reads the **median's** sign and the majority share in every sweep world. The mean
   and the precarity equal-weight mean are removed, because each is a sum across households.

## Predictions, before running

- **P1, the last graded book** (`docs/observability/value_cycle_ab_s1_three_arm_20261201a.json`): `available: false`,
  with the reason "predates the column". The pre-change scorer read exactly this today (checked). No three-arm
  artefact under `docs/observability/` carries `household_paid_by_customer_year`, so **no graded book can be scored
  per household yet**. The continuation `value-run-emits-the-per-household-need-records` is the step that writes one.
- **P2, a cost-only vector** (the reader's only measured need): in every sweep world the share better equals the
  share of households whose cost fell. The median money-metric equals minus the median cost delta to 1e-9. The verdict
  is "we cannot tell" with `floor` named. A uniformly dearer arm is still "worse". No world disagrees, because `a`
  touches only needs that are unmeasured.
- **P3, the noise sweep**: every per-household ΔU is identical between noise share 0.5 and 0.7 (bitwise).
- **P4, the affordability sweep CAN move a verdict**: a carbon gain that pressured households alone would trade
  for a small cost rise is "better" at a=1 for them and "worse" at a=0. The verdict names `affordability`.

If P2 or P3 fails, the rework changed something it says it did not.

## Results

*Run 2026-12-10, after the predictions above were written.*

- **P1 held.** The reworked `tools/need_weights_value_verdict.py` on `value_cycle_ab_s1_three_arm_20261201a.json`
  returns `available: false` with "predates the column". No graded book can be scored per household until a value
  run writes `household_paid_by_customer_year`. That is the continuation `value-run-emits-the-per-household-need-records`.
- **P2 held** (`test_a_cost_only_vector_moves_with_a_sweep_it_cannot_reach`). Across all 17 worlds the share better
  equals the share whose cost fell, and the median money-metric equals minus the median cost change. Cheaper reads
  "we cannot tell" with the floor named, and dearer reads "worse".
- **P3 held** (`test_the_noise_share_moves_a_household_s_score`). ΔU is bitwise identical at noise share 0.5 and
  0.7. At 1,500 households the realised noise variance was 0.51/0.71 (certainty), 0.49/0.68 (control), 0.50/0.71
  (time) and 0.51/0.71 (carbon), against 0.5/0.7.
- **P4 held** (`test_affordability_cannot_bind_before_attitude`). Engaged, pressured households trade £1 for 100 kg
  saved at a=1 and refuse it at a=0, and the verdict names `affordability` alone. Certainty and unpressured households
  do not move with `a`.

**Numbers at real inputs** (1,500 world households): **27.7% are under money pressure** (320 struggling, 96
behind, none in the "none" band). In the carbon 0.135 / control 135 corner, the pressured households' median carbon
weight is £0.0169/kg at a=1, £0.0084 at a=0.5 and 0 at a=0. Their mean control weight is £64.5, £33.7 and
£2.9 a year. At a=0 what remains is the revealed floor of knowing standard-credit payers, which is not attenuated.

**What step 1 did not do:** the engagement-propensity fidelity fix and the engagement-type mixture are step 1b
(`household-utility-step-1b-engagement-fidelity`). The time-pressure state (§9 row 4) goes in the barrier, which
step 2 builds. No behaviour reads any weight. `NEED_WEIGHTS_SCORED_IN_RUNS` is still False.

---

## Continuation: what the scorer reads on the first book carrying the per-household columns

*Written 2026-12-10 for `value-run-emits-the-per-household-need-records`, before any book carries the
columns and before the reader below has been run on one. P1-P4 and their Results above stand unedited.*

**What a value run now writes, per arm, in `household_side`** (`tools/run_price_ladder.household_side`):

- `household_paid_by_customer_year`: already on origin since b669df6a93. The 20261201a book predates it,
  so this is the first book that will carry it, not a new column.
- `household_kg_co2_by_customer_year` (new): customer -> year -> `[kg CO2, MWh, unpriced kWh]` over all
  settled rows. Electricity is kWh x NESO's half-hourly intensity for that settlement period
  (`sim.grid_carbon_history`, generation basis, outturn with hindsight). Gas is kWh x the DESNZ factor
  for that year (`company.regulatory.carbon_emissions`). A row with no intensity, or a gas year with no
  factor (2022), adds its kWh to "unpriced kWh" and adds no kg. The column never takes a nearest value.

**What the reader takes from it.** `carbon_kg_saved` = control kg minus arm kg for a household-year.
It is measured only where three things hold: both arms settled the year over the same volume (the
pairing test `paid` already uses, applied to this column's own MWh), both arms left the same kWh
unpriced, and the pair also passed the `paid` pairing. Otherwise it is None, and the exclusion is counted
by reason.

*Corrected before any book was read.* The first draft refused a year with any unpriced kWh. A census of
the series showed that NESO's series lacks 1-5 half-hours in 2016, 2018, 2019, 2021, 2023 and 2025 (20
in all), and all 2022 gas has no DESNZ factor. Under the first draft, carbon would have been unmeasured
for nearly every household in six of ten years. Equal unpriced kWh on the same days means the same gap
periods. For 2022 gas it contributes exactly 0 to the difference, because the factor is annual. For
electricity it is bounded by a few half-hours' consumption.

**Still None after this increment, with reasons.** These are named and never written as 0:

- `cash_flow`, `certainty`, `control`: the run's DD and payment-method state is not on the artefact per
  household and month. That is the next increment.
- `time`: C31 minutes are not on the artefact. Even when they are measured, time stays unpriced
  (`TIME_LEVEL_GAP`).
- `floor`: `simulation/self_rationing.py` is not wired into the run loop, and
  `prepayment_supply_events` is published as counts only. So no per-household floor flag can be
  written yet.

## Predictions for the first book carrying the columns, before running

- **P5.** On every household-year that passes the pairing, `carbon_kg_saved` is 0 to within 1e-6
  relative. The world draws each household's half-hourly consumption from its premise and weather, not
  from the arm's price. Two arms that supplied the same days therefore emit the same kg. The only route
  to a non-zero value is a time-of-use offer or demand-response shift that one arm made and the other
  did not (`run_phase2b` ~6139-6158). So **if P5 fails, each non-zero year should carry a TOU/DR
  difference**. A non-zero year without one means the world has a price response to consumption that
  this note did not find.
- **P6.** The verdict on any arm cannot be "better". With carbon measured, the needs named unmeasured
  become `cash_flow`, `certainty`, `control`, `time` and `floor`. Carbon no longer appears among them.
  Because of P5, carbon moves no household's ΔU, so the shares better, unchanged and worse equal those
  from the cost-only reading in every sweep world.
- **P7.** The carbon pairing excludes at least as many household-years as the paid pairing. It reads
  all settled rows, while `paid` reads only rows with a counterfactual. Its fingerprint can differ where
  a year has uncomparable rows, and on any such year carbon is None.

If P6 fails while P5 holds, the scorer is reading carbon somewhere it should not.

**What increment 1 (86c028d8a) did not do, for whoever draws the item next:**

- **DD and payment method.** These are per household and month, and every supplier-initiated DD change
  has a notice date. The state lives in `_payment_triad` (`LivePaymentTriad`) and `_level_in_loop` in
  `simulation/run_phase2b.py`. Neither is on the result per household. Writing it there would let
  `outcomes_for` build `control_years`, `cash_flow_gbp_months` (against `savings_buffer`) and
  `downside_surprise_gbp`.
- **The floor.** This needs a world build before any harness can emit it. `simulation/self_rationing.py`
  is imported only by `tools/couple_w2_8_c10.py`, not by the run loop. `prepayment_supply_events` is
  published as counts only.
- **C31 minutes.** Not yet located on the run. Time stays unpriced (`TIME_LEVEL_GAP`) once it is.
- **Publication.** `site/data/value_arms.json` has no M3 vector to sit beside. The block belongs next to
  `household_side` (`tools/generate_value_arms_data.py` ~L10006) with a door test. On 20261201a it
  reads `available: false`, "predates the column".
- **A value run on 86c028d8a or later,** scored against P5-P7.

## Increment 2: the verdict is published beside the household column (written before any book carrying the column exists)

`tools/generate_value_arms_data._need_weights` puts `need_weights` in `site/data/value_arms.json`, and
`needWeightsBlock` renders it in `#arms-household` on the capabilities page. It calls `verdict_for`
for each arm the run executed (value, level) against control. Per arm it publishes the verdict, the
reason, the counts, the unmeasured and unpriced needs by name, and per sweep world the three shares
and the median money-metric view. Per-segment tables stay in `--write`. The page's run is the
canonical `value_cycle_ab_s1_three_arm.json` (18 Sep), not 20261201a, and both predate the column.
Today the block reads `available: false` on both arms, with the scorer's "predates the column" reason.
That is shown on the page as "Not scored".

**Found while printing it, not predicted:** `missed_dd_events` is in `unpriced_needs` beside `time`.
`MISSED_DD_FEE_GBP` is GAP-4, so even a run that writes DD events leaves this need counted but unpriced.
P6's list of unmeasured needs is unchanged. This one is a sixth name in the gap list that reaches the
page.

**P8, for the first canonical book carrying the column.** Every scored arm on the page reads
"we cannot tell" or "worse", never "better". Unmeasured needs are exactly `cash_flow`, `certainty`,
`control`, `floor`, and unpriced needs are `missed_dd_events`, `time`. Carbon appears in neither list
where the run wrote `household_kg_co2_by_customer_year`. **If the page shows "better", or drops a named
gap while the run still writes no DD, floor or minutes record, the publication is reading something
the scorer did not.**

**Still owed after increment 2:** the DD and payment-method records (cash flow, certainty, control),
the floor (a world build: `self_rationing` is not in the run loop), C31 minutes, and a value run on
86c028d8a or later to promote onto the canonical path.

## Increment 3: the payment records (cash flow, certainty, control, missed DDs), defined and predicted before any book carries them

*Written 2026-12-11, before `background/live_payment_triad.py`, `tools/run_price_ladder.py` and
`tools/need_weights_value_verdict.py` were changed and before any run wrote the rows. P1-P8 stand unedited.*

**What the run writes.** `LivePaymentTriad.record_period` keeps one row per leg and bill month:
the method the month was paid by, whether a debt meter forced prepayment, the bill (face less
credit), what was presented and on what day, whether it was a level collection, and whether it was
paid. `run_phase2b` puts these on the result as `household_payment_months`.
`household_side` folds them per customer and year into `household_payment_by_customer_year`.

**What each need means here, said before it is differenced** (K8 §0.1). The scorer reads only
household-years already paired on cost (the same settled volume), and only those whose bill months
are the same in both arms. Anything else is refused and counted by reason.
- **control_years** = (months paid on standard credit, or on a prepayment meter that a debt
  warrant did not force) / 12. A DD month counts 0, because in this world the supplier sets the
  amount and the household sets neither date nor amount. A supplier-initiated DD change therefore
  cannot lower control below 0 here. It is scored once, under certainty, and never twice.
  Stock prepayment counts as control. Whether a stock prepayer chose its meter is not published
  (6.5% of recent movers moved "to help manage what I spend", CIM W3), and arms do not move stock
  meters, so the choice drops out of any arm-minus-control delta.
- **downside_surprise_gbp** = the sum over a year's months of max(0, the level presented − the
  level presented in the year's first month). This is "expects today's amount to persist", as in
  K8 §1.3. It is measured only where every bill month in the year was collected as a level DD.
  For any other year it is None, because what a household expects of a seasonal bill paid on
  receipt is a GAP. A supplier-initiated raise is exactly what this term counts. Its notice date is
  the presented day, until the review's own notice date is on the row (named, not built).
- **cash_flow_gbp_months** = the sum over months of max(0, the leg's running balance at month end),
  where the balance is paid minus billed since the leg's first row: the £-months of the household's
  own cash advanced to the supplier. NAMED SIMPLIFICATION: K8's other term, "the part of a payment
  the buffer plus income-to-date cannot cover", needs a monthly income path that the world does not
  write, so it is not built. For a thin household the advance is itself drawn liquidity, and its
  weight (overdraft or payday rate) already prices that. A balance in arrears is not credited to
  the household as liquidity it gained.
- **missed_dd_events** = DD months whose collection failed. These are counted and stay unpriced
  (GAP-4).

**P9.** On the first value-run book carrying the rows, `control_years` is exactly 0 on at least 95% of
the paired household-years in both scored arms. Arms change prices, not methods. Methods move only
through a DD-shock cancellation or a debt meter.
**P10.** `downside_surprise_gbp` is measured on between 40% and 80% of paired household-years, which
is the whole-year level-DD share. Its arm-minus-control delta is nonzero on more than half of those.
**P11.** `cash_flow_gbp_months` is measured on at least 95% of paired household-years, and its delta
is nonzero on more than half of them.
**P12.** The verdict still reads "we cannot tell" or "worse", never "better". `floor` stays in
unmeasured needs because it is still not written. `certainty` stays there too because some years
are not whole-year level DD. `cash_flow` and `control` leave the unmeasured list on household-years
where the rows pair. **If the page shows "better", or loses `floor`, the scorer is reading something
the run did not write.**

## Increment 4: the floor's first measured leg, going without essentials (written 2026-12-11, before any code changed and before any book carried it)

**What was found before building.** The item said the floor "needs a world build: wire
`simulation/self_rationing.py` into the run loop". Read before wiring, that would clear the floor by
construction. `generate_self_rationing_state` draws onset from the household's STATIC budget margin
(`draw_household_budget`), which no arm's bill enters. So the same households ration under every arm,
and `new_floor_breach` would read False everywhere. Prepayment self-disconnection
(`payment_method_dynamics.meter_supply_events`) is also a flat weekly hazard. A price reaches it only
through when a debt meter is fitted. Neither mechanism can tell a dearer arm from a cheaper one at
the floor. Wiring either as it stands would publish a measured "no new breach", which is the failure
P12 names: losing `floor` from the unmeasured list while the run writes nothing that could show a
breach.

The world already writes one floor record that reads the bill:
`BudgetPaymentBook.essentials_gone_without`. Each month the household's money after housing cannot
meet both the core basket (ex-energy, ex-housing, JRF/Trussell) and this month's energy bill, the
shortfall is shared pro rata, and the basket's share is gone without. That is "heat or eat" on the
eat side: JRF's winter 2022-23 tracker has 4.3m of the 4.7m low-income households in energy arrears
also going without essentials (`household_budget.py`, the shortfall block). A test,
`tests/simulation/test_the_floor_record_reads_the_bill.py`, shows a dearer bill deepens it. Until
now it was emitted only with the blind retention holdout on, so no value run carried it.

**The definition, said before it is differenced.** The floor leg measured here is *going without
part of the core essentials basket to meet the energy bill*, in pounds per household-year
(`basket_gone_without_gbp`). A household absent from the record went without nothing.
- For a supply-point-year paired on cost, look up its household (`simulation.household.household_of`:
  a gas leg `C1g` belongs to `C1`) in each arm's record. Call the amounts `c` and `a`, with absent = 0.
- **new_floor_breach = True** when `a > c + £0.01`. The arm made the household go without more than
  control did, whether from nothing (new) or from less (deepened). Deepening is counted as a breach
  because M3 says no gain in any need justifies a breach, and a deeper one is not a smaller wrong.
  This errs against our thesis (F11). The verdict publishes the two counts apart.
- **Otherwise new_floor_breach = None, never False.** Under-heating (self-rationing of heat) and
  prepayment self-disconnection are still not written per household in a form that reads the bill.
  So "no new basket breach" does not establish "no new floor breach", and `floor` stays in the
  unmeasured list (K2). The floor can now DEFEAT an arm. It cannot yet clear one.
- An arm that lifts a household's shortfall (`a < c - £0.01`) is counted as `lifted`, as a
  diagnostic only. The scorer never credits it: the floor is lexicographic, not a weight.
- NAMED SIMPLIFICATIONS. (1) The record is per household and the scorer pairs per supply point, so
  both legs of a dual-fuel household carry the household's breach. The scorer already draws weights
  per supply point. (2) The household's other leg is not required to be paired on the same days. A
  leg that left earlier in one arm moves the household's basket through the other leg's bill.
  Reported, not corrected: the count of breached years whose household has an unpaired leg.
- Absent column (an older run) → every year None with `column_absent` counted, exactly as carbon and
  payment are handled.

**P13.** On the first value-run book carrying the record, the floor leg gives
`new_floor_breach = True` on at least one paired household-year in any scored arm that is dearer than
control for some under-water households. It gives True on none where the arm is cheaper or equal for
every household in that year. (If the record shows a breach where the arm's bill was not dearer,
something besides the bill moves it, such as the other leg's days or a method change. Find which
before reading the verdict.)
**P14.** Breached household-years are under 5% of paired household-years: under-water households
are a minority, and arms move bills by a few percent. The deepened count exceeds the new count,
because the households near the margin are mostly already short in control.
**P15.** The verdict still never reads "better", and `floor` stays in every unmeasured list. The
scorer is breach-first (`household_need_weights.verdict`): any arm with even one basket breach reads
"worse" on the floor, whatever its cost. Given P13, expect the value arm to read "worse" by this
route wherever it is dearer for any under-water household. That would be the first verdict this
scorer has reached on a need other than cost.

## Before the probe prints: what the two records should look like at real inputs (2026-12-11)

*Written before the 2017-06-30 control-arm probe (`/var/tmp/seat-exec-probe2/probe.py`) ran. Its first
attempt printed nothing because the script sat outside the repo and could not import `company`. The
increment-4 probe.out held a pytensor warning and nothing else, which is consistent with that cause
but does not show it.*

These are sanity bands, not P-rows. A breach of one means a fold is wrong, not that the world is.
- **Method mix.** Most month rows are direct debit, as with the GB domestic split (roughly
  70% DD, the rest credit and prepayment). A book where prepayment or standard credit is the majority
  is wrong.
- **Certainty measured.** Under half of the customer-years carry a non-None `surprise_gbp`. It needs
  every month of the year to be a level collection, and a part-year leg (a 2017 joiner, a leaver,
  the truncated 2017 window) cannot qualify.
- **Advance.** `advance_gbp_months` sits at zero for most non-DD years and is positive but under
  about £2,000 for a level-DD year: a few hundred pounds of credit, summed over at most 12 month
  ends. A value above about £10,000 means the running balance is carrying something that is not a
  payment against a bill. One candidate is checked in advance and is not the defect: `billed` is
  face less a credit NOTE (a charge reduction), not a draw-down of earlier overpayment, so it does
  not double-count. One understatement is named: a missed month settled later never re-enters
  the balance, so a leg's advance after a miss reads low.
- **Basket.** Few households are short at all in 2016-17, before the crisis: under 10% of
  household-years. Each short year is under the household's own annual core basket, a few hundred
  to a few thousand pounds. Zero short households in the window would not be absurd before 2018.

## The value run that scores P5-P15 is queued (2026-12-11, 08:20Z; nothing measured yet)

`python3 -m tools.run_value_cycle_ab --level-arm` at `08bdded748` (which contains `d75d7c6fad`). It runs in
the worktree `/var/tmp/se-value-three-arm-wt` (git-locked while queued) and writes
`/var/tmp/se-value-three-arm/value_cycle_ab_s1_three_arm_20261211a.json`. The log is `/var/tmp/se-value-three-arm/run.log`.
It is queued, not running, in `longjob-value-three-arm-need-scoring-queued`. At queue time 38.6 GB was
resident against the 23,010 MB budget. Ahead of it are ep1-rewalk-render (12.5 GB), ep5-value-pair-after-feed
(10.5 GB) and ep4-l3-pair-high (7 GB). The declared peak is 11,200 MB (`FLOOR_RUN_PEAK_MB`; one seed's
three passes are the same process size). It is expected to take about 5 h once started: leg 1 of
20261201a took about 3h56m. P1-P15 stand unedited. The scoring is handed on, gated on the artefact
above, and each P is recorded held or refuted below this section once it exists.

## 20261211a was scored: P5-P15 are NOT tested by it, because the book cannot be paired (2026-12-11, 16:10Z)

The unit exited clean at 15:22Z (4h23m wall, 9.2 GB peak) and wrote the artefact. Scoring it with
`tools/need_weights_value_verdict` gives `available: false` on the value arm. All 3,771
household-years were excluded as `segment_not_on_the_book`, and none were paired. **No P from P5 to P15 is held
or refuted by this book.** Each stays an untested prediction, and the page correctly keeps reading
"Not scored".

**Why: a harness defect, not the world.** In every arm `segment_by_customer` and
`household_kg_co2_by_customer_year` are `{}`. Meanwhile `household_paid_by_customer_year` (907/881/871 customers), the
payment rows (1,007/993/988) and the basket record (27/28/28 households) are all populated. The run's
`all_records` is a `RecordTable`, whose rows are `Row`s: a `Mapping`, deliberately NOT a `dict`
(`simulation/record_table.py` names exactly this failure). `_segment_by_customer` and
`_kg_co2_by_customer_year` gated on `isinstance(record, dict)`, so they skipped every row without
any error. Their tests fed plain dicts, so they could not see it. The book serves resi AND SME
(`book_identity.served_segments`), so the scorer's refusal to guess a segment is correct, and no
probe here reads ids as segments.

**A second defect, found while fixing the first, that the Mapping fix would have exposed.** A run's rows are days
(`fold_to_days`), and a folded row's `settlement_period` is the day's LAST half-hour. Once the gate was
fixed, the carbon fold would have priced each day's kWh at period 48's intensity. At real inputs that is
3-15% off the day's mean: 2017-01-15 reads 3.50 kg/10 kWh at the last period against 3.60 at the mean, and
2025-06-15 reads 0.94 against 0.82. The fold now prices a folded row at the unweighted mean of its
`settlement_periods_folded` periods, with an unpriced period's 1/n share of the kWh going to
`unpriced_kwh`. NAMED SIMPLIFICATION: no intra-day profile survives the fold, so this assumes flat use
within the day and reads somewhat low for an evening-peaking household. **Changed before any book carried the
column: P5-P7 are unaffected**, because they are arm-minus-control on the same days, where the
shared world consumption makes the profile assumption cancel.

The fix is in `tools/run_price_ladder.py`, with the control
`test_the_run_s_own_rows_are_read_a_folded_day_at_its_mean_not_its_last_period`, which uses `RecordTable` rows.
Three mutations each turn it red: the dict gate back on segment, the dict gate back on carbon, and
last-period pricing back.

**What the rerun must be.** A three-arm value run at a commit containing this fix, scored the same way.
P1-P15 stand unedited. The sanity bands above apply to it too, and the scorer prints both columns
non-empty before any P is read.

## The rerun, 20261212a, is queued (2026-12-11, 17:20Z; nothing measured yet)

`python3 -m tools.run_value_cycle_ab --level-arm` at `0f5523fa57`, the commit carrying both fold fixes. It runs in
the worktree `/var/tmp/se-value-three-arm-b-wt` (git-locked) and writes
`/var/tmp/se-value-three-arm-b/value_cycle_ab_s1_three_arm_20261212a.json`, log `/var/tmp/se-value-three-arm-b/run.log`.
It is queued, not running, in `longjob-value-three-arm-need-scoring-b-queued`: 41.3 GB was resident against
the 23,010 MB budget, behind ep5-pair-book-61101/61102, ep4-b1-low and ep1-persistence-61107. Declared peak
11,200 MB; 20261211a took 4h23m at 9.2 GB. P1-P15 stand unedited. The scoring is handed on, gated on that
artefact. Before any P is read, `segment_by_customer` and `household_kg_co2_by_customer_year` must be
non-empty in all three arms; if either is `{}` again, the fix did not reach the run and no P is scored.

**Relaunched after the 09:31Z restart (2026-12-12, delivery lane).** `value-three-arm-need-scoring-b` (0f5523fa57, `--level-arm --out` the 20261212a artefact): it never started; its first launch died in the 09:31:46Z guest restart on 2026-12-12 before writing its artefact, so nothing was read from it. It was relaunched between 12:51Z and 12:58Z through `background.launch_long_job` (delivery lane, `relaunch-the-supplier-readings-the-0931-restart-killed`) at the same sha, command and artefact. **The relaunch is the first reading, not a second look at an answer**; the predictions above stand unedited.

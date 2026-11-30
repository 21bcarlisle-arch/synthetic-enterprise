**Severity:** RECORDED · **Lane:** H_harness · **Epoch:** 3 · **Atom:** none — weekly rhythm

# Monday: retrospective on the week gone, and the ranking for the week ahead

**Due:** 2026-11-30 (Europe/London). Armed by the step before it.

**Write the week's ranking into the section at the foot of THIS document.** It stays in the staging root until Friday closes it, so every orientation this week meets it. It does not go in `DIRECTION.yaml`: `direction.FOCUS_MAX_AGE_HOURS` is 12.0, so that record is a stretch record and a weekly ranking placed there expires by Monday evening. Each stretch's `focus` draws FROM the ranking below; a deliberate deferral goes in that stretch's `not_now`, which already refuses an entry with no `why`.

**Overdue outranks new feature work.** Anything below goes into `focus` unless it goes into `not_now` with a reason. It does not outrank a live defect — the priority-zero rungs still come first, which is the ordering the supervisor already applies to this queue.

## Overdue rituals, measured from their own artefacts

- **harness_pruning** (never run) — The harness pruning ritual (HARNESS_BEST_PRACTICE_ASSESSMENT.md §6): which controls have never fired, which duplicate another, which are keyed to today's answer. Verdicts belong in a new dated docs/design/HARNESS_PRUNE_<date>.md.
- **mothball_audit** (last run 2026-07-29, 34 day(s) past a 90-day cadence) — Re-run the mothball question over the apparatus: for every gate, queue, window and reporting ritual, what is this actually for under THE STANDARD? Mothball what cannot say. Verdicts belong in a new dated docs/design/MOTHBALL_<date>.md.
- **claude_md_decay_audit** (last run 2026-08-27, 50 day(s) past a 45-day cadence) — The CLAUDE.md decay audit: which rules in CLAUDE.md are now enforced elsewhere, which have no enforcement at all, and which describe a machine that no longer exists. Findings belong in a new dated *_DECAY_AUDIT_<date>.md.

## Parked work that stated what remained

None. Nothing parked is carrying a stated open item.

The rest of the parked room is 2 document(s), oldest 129 day(s). That is a count, deliberately, not a list: the bulk drain is already declined in `DIRECTION.yaml`'s `not_now` with a reason that still stands, and re-listing it every week would make this rhythm the noise it exists to replace.

## End-to-end check

_Template -- replace this paragraph with the check itself._ Read the canon (`docs/design/DIRECTOR_CANON*.md`, `docs/staging/DIRECTOR_CANON_*`, `docs/design/THE_MODEL_ON_A_PAGE.md`, `CLAUDE.md`), the logic, and the work and findings in question TOGETHER, as hypotheses under test, stated and unstated. For each surprise, list every explanation the evidence allows -- the world wrong, the maths wrong, the director wrong, it not being that simple, something none of us has thought of -- ranked by evidence, not convenience. Raise each resulting concern with `python3 -m background.director_concerns --raise --kind ... --what ... --proposal ...` and carry on; it never blocks the work.

The week's review is `docs/operations/WEEKLY_BALANCE_REVIEW_2026-11-30.md`; this check reads it against canon and the readings below. Seat, worker tick, 30 Nov ~15:00 GMT.

- **The book's size is now the binding limit on M4's evidence.** The thesis test needs about 3,000 households to separate a £3 per household-year effect (15 Nov sizing); the book holds about 400 supply points (his 20 Oct rule, re-applied 27 Nov). Explanations, by evidence: (1) the memory is *accidental* holding, not necessary state -- best supported: MB per leg-year fell 21% this week (2.154 -> 1.707, run-cost table below) with no change in book size, so what is resident moves with code, not with households; (2) the per-customer state really is ~1 MB a customer-year -- not supported by anything measured; (3) the 6,008 MB allowance is itself wrong -- it is read from the guest, not chosen, so least likely. Nobody has measured which. That is his 29 Nov ruling's item, due 7 Dec, ranked first in harness. No new concern raised: he has already ruled.
- **The share table cannot draw three of its five rows.** All 185 open items in the store are `correctness` (96) or `harness` (89); none is a supplier, world or knowledge item, because the map atoms are still a *shadow* source (`docs/work/cutover.yaml`). So 43% of the shares (18+15+10) is realised by the dial-weighted self-refill, whose dials were retired on 21 Nov. Explanations: the cut-over is unfinished (evidence: the flag reads `shadow`), or the rows are deliberately carried elsewhere (no record says so). The first. Ranked second in harness, as it was on 23 Nov -- now its third week.
- **This ritual lapsed twice (16 Nov, 23 Nov).** The review lives in `docs/operations/`, the step closes on this staging document, and nothing joins them: the 23 Nov review was written and landed and the baton was never closed, so the lapse rule re-armed Monday at 07:00 today. It is the "two homes for one thing" shape. Closed today by writing this check and running `--close`; the review now names this document.
- **A park reason outlived its premise.** `seat-finding-the-worlds-arrears-run-off-income-stress...` was parked "waits on his answer"; he answered yes on 29 Nov and the work moved to a commitment item due 11 Dec. Closed obsolete, superseded by that item.
- **Explore's EV slot is RED with its finding closed.** Explanations: the 400-supply-point book draws no EV life event at this seed (plausible: a small book, a rare event), or the 26 Oct fix removed the trigger. I cannot yet say which; it goes to correctness below.
- **The cost estimate raised ZeroDivisionError.** A broken diagnostic, not a defect in the book. Ranked in harness behind the two above.

## The knowledge pages' claims against the drawn world

All 6 claim(s) hold.

| claim | measured | band | verdict | page | source |
|---|---|---|---|---|---|
| `dual_share_of_homes` | 76.4% | 70.0%–85.0% | holds | `docs/market_research/how_a_gb_domestic_book_splits_by_fuel_and_how_a_two_fuel_home_switches.md` | Floor: the whole market, 72% of households (CMA/GfK 2014 ¶41). Ceiling: a challenger built by switching, 80% (UW) to 90%+ (First Utility) of customers dual (CMA EMI App. 2.2), at 84-86% gas homes. §2, §5. |
| `dual_share_of_gas_homes` | 90.0% | 81.0%–96.0% | holds | `docs/market_research/how_a_gb_domestic_book_splits_by_fuel_and_how_a_two_fuel_home_switches.md` | §5a: P(both fuels with us | home has gas) 0.83 (market stock, CMA PF ¶9) to 0.94 (Ofgem CES 2017 §3; UW, First Utility). |
| `gas_home_share` | 84.9% | 81.5%–88.5% | holds | `docs/market_research/how_a_gb_domestic_book_splits_by_fuel_and_how_a_two_fuel_home_switches.md` | §3: P(gas meter) 84% (DESNZ subnational 2024) to 86% (EHS 2017-18 AT3.5). The off-grid share is its complement, 14-16%. |
| `gas_only_share_of_homes` | 3.9% | 0.0%–15.0% | holds | `docs/market_research/how_a_gb_domestic_book_splits_by_fuel_and_how_a_two_fuel_home_switches.md` | §2: a gas-only account is a split home's gas leg, 4m of 31m supplier customers (13%, CMA PF ¶9). |
| `gas_only_homes_without_gas` | 0.0% | 0.0%–0.0% | holds | `docs/market_research/how_a_gb_domestic_book_splits_by_fuel_and_how_a_two_fuel_home_switches.md` | §2: Ofgem CES 2017 finds under 1% of households with gas and no electricity, so a gas-only account is a split home whose electricity is elsewhere. It sits on a home with a gas meter. |
| `direct_debit_share_of_accounts` | 73.9% | 66.5%–75.5% | holds | `docs/market_research/gb_payment_method_migration_rates.md` | DESNZ Quarterly Energy Prices, Dec 2025 commentary, p.9: standard electricity DD 69% (Sept 2020) to 72% (Sept 2025), gas to 73%. |

## The map: concepts, their layers, and what attaches to none

71 concepts registered; 18 also named, not declared, 4 home gone.
249 of 272 research notes attach to a published page; 23 attach to none.

Coverage (reporting only): 22 of 53 published pages sit on a concept; 77 of 272 notes attach to a page a concept uses; 23 notes sit on no page (5 ruled owed a page, 12 ruled dead, 6 unruled); 83 of 474 supplier and world modules attach to a concept (0 more declared machinery, 391 on none); 59 of 71 concepts miss a layer, 0 with no recorded reason.

- home gone: collect.payment_method -- supplier: company.billing.payment_method_register
- home gone: collect.consumption_forecast -- supplier: company.billing.consumption_forecast
- home gone: asset.pv_self_consumption -- supplier: company.regulatory.seg_export_estimator
- home gone: asset.pv_specific_yield -- supplier: company.regulatory.seg_export_estimator
- also named, not declared: collect.amount -- 2 modules
- also named, not declared: collect.collection -- 1 modules
- also named, not declared: collect.arrears -- 7 modules
- also named, not declared: collect.payment_method -- 4 modules
- also named, not declared: collect.consumption_forecast -- 1 modules
- also named, not declared: switch.loss_notice -- 1 modules
- also named, not declared: switch.debt_objection -- 2 modules
- also named, not declared: switch.erroneous_transfer -- 1 modules
- also named, not declared: capital.mcr -- 1 modules
- also named, not declared: accounts.segmental_statement -- 1 modules
- also named, not declared: optimise.demand_flexibility_event -- 2 modules
- also named, not declared: tariff.default_tariff -- 3 modules
- also named, not declared: tariff.fixed_term_end -- 2 modules
- also named, not declared: tariff.time_of_use -- 3 modules
- also named, not declared: meter.smart_meter -- 2 modules
- also named, not declared: settle.mhhs -- 3 modules
- also named, not declared: vuln.self_disconnection -- 1 modules
- also named, not declared: vuln.fuel_poverty -- 1 modules

Forward knowledge plan: 132 rows {'priority': 11, 'owed': 3, 'constants': 95, 'waiting': 20, 're-check': 3}
cost per row 0.64 points (0.39-0.87), one landed knowledge_page session per row; all rows 84.5 (51.5-114.8)
builds drawn before their knowledge, last 30 days: 9 of 30 (a lower bound) {'C5_key_moment_conversion': 3, 'W2_37_complaints_arise_from_billing_failures_and_the_silent_unhappy_are_modelled': 3, 'W2_41_a_household_cancels_its_mandate_as_its_own_act': 2, 'C34_next_best_action_is_one_decision_across_debt_retention_upsell_and_carbon_judged_by_clv': 1}

**Reporting only.** A second home or an uncalled home is read in the end-to-end check; it becomes binding once the backlog it exposes is planned.

## Company-side orphans: does every one still carry its ruling

**RED: 1 disposition finding(s).** The register has drifted from the tree. Rule each new orphan, drop each stale row, or re-render the consumer column (`python3 tools/capability_index.py --render-dispositions`).

- UNDISPOSITIONED: 1 company-side orphan(s) carry no ruling: company.crm.contact_centre_staffing

## Explore's cast: does each feature still work

**RED: 1 gap(s) no open finding accounts for.** A feature has stopped working and nothing is working on it. Say in the end-to-end check which.

- RED slot ev: no household qualifies -- and its finding SEAT_FINDING_AN_EV_LIFE_EVENT_IS_DRAWN_WITHOUT_THE_HOUSEHOLDS_FUEL_LEGS_AND_ITS_EFFECT_IS_A_RAW_BEFORE_AFTER_AVERAGE_2026-10-26.md is no longer open
- spent: above_cap: its gap has closed; drop the entry
- spent: storage_heating: its gap has closed; drop the entry
- spent: debt: its gap has closed; drop the entry

## Canon against canon

0 problem(s); 9 attributed quote(s) compared on the standing pages (`tools/canon_against_canon.py`).

## How it's built: page aging

1 problem(s) -- fix them, or write a line starting `Page aging explained:` saying why not:

- the newest correction on the page is 37 days old (limit 30)

Page aging explained: the age is the absence of a recent correction, not a known wrong line; no line on the page was found wrong this week, and the week's reading time goes to the scaling and cut-over items. If no correction lands by 7 Dec it goes into the harness order.

## Insight due for challenge

1 row(s) due within 30 days. Write the brief with `python3 -m tools.insight_challenge --brief <file>`, give it to a blind reader, and write each verdict back beside its row in `site/data/knowledge_facets.json`:

- 2026-12-05 · weather-cells: How finely Britain must be divided for pricing is a price list, not one number: 34, 89 or 987 weather cells depending on

## Merge pressure, this week

- **58 merges**, forced by: work 45, mixed 6, seat_record 5, empty 2.
- **1 conflicted**, 1 resolved by someone; conflicted paths: `docs/staging/SEAT_FINDING_THE_001E4F680A_REFUSAL_PROS_2019_0305_IS_AN_UNCOMMITTED_WORLD_EDIT_IN_THE_PUBLISHERS_LEDGER_2026-11-26.md` 1.
- **Landing wait added by merges: 23.1 h** (median per merge, by kind: work 144s, empty 74s, mixed 3351s, seat_record 502s).
- Measured by `python3 -m tools.merge_pressure_census --since 7.days`.

**Ask why it recurs, not how to clear it.** If one kind or one path dominates, that is the next item; if the wait has not fallen since the last change aimed at it, say so.

## Run cost per settled leg-year, this week

| at | sha | accounts | leg-years | wall s | peak MB | s / leg-yr | MB / leg-yr |
|---|---|---|---|---|---|---|---|
| 2026-11-28T08:29:06+00:00 | 8bf5dd0ad7 | 1030 | 3108.8 | 3721.1 | 5189.2 | 1.197 | 1.669 |
| 2026-11-28T10:56:28+00:00 | d8721fb34f | 1030 | 3108.8 | 3645.0 | 5357.5 | 1.172 | 1.723 |
| 2026-11-28T13:23:34+00:00 | df8a519847 | 1030 | 3108.8 | 3629.5 | 5325.0 | 1.167 | 1.713 |
| 2026-11-28T15:50:34+00:00 | 36621efda9 | 1030 | 3108.8 | 3622.6 | 5361.4 | 1.165 | 1.725 |
| 2026-11-28T18:17:38+00:00 | d25561ad11 | 1030 | 3108.8 | 3617.3 | 5298.8 | 1.164 | 1.704 |
| 2026-11-28T20:44:34+00:00 | 7411a5c6e9 | 1030 | 3108.8 | 3621.6 | 5314.2 | 1.165 | 1.709 |
| 2026-11-28T23:11:23+00:00 | c3d60a799b | 1030 | 3108.8 | 3613.1 | 5360.1 | 1.162 | 1.724 |
| 2026-11-29T01:38:29+00:00 | f113597f7d | 1030 | 3108.8 | 3629.6 | 5304.2 | 1.168 | 1.706 |
| 2026-11-29T04:07:45+00:00 | 46132465e3 | 1030 | 3108.8 | 3763.3 | 5326.9 | 1.211 | 1.713 |
| 2026-11-29T06:39:45+00:00 | 738334bb09 | 1030 | 3108.8 | 3907.6 | 5194.8 | 1.257 | 1.671 |
| 2026-11-29T09:07:45+00:00 | 386bc4f08d | 1030 | 3108.8 | 3663.1 | 5243.6 | 1.178 | 1.687 |
| 2026-11-29T11:34:41+00:00 | 6a4b49f774 | 1030 | 3108.8 | 3619.4 | 5334.8 | 1.164 | 1.716 |
| 2026-11-29T14:01:55+00:00 | 7cb8ae26ad | 1030 | 3108.8 | 3636.5 | 5314.5 | 1.17 | 1.709 |
| 2026-11-29T16:29:12+00:00 | 79d455880c | 1030 | 3108.8 | 3631.4 | 5371.5 | 1.168 | 1.728 |
| 2026-11-29T18:56:08+00:00 | 78c61fd345 | 1030 | 3108.8 | 3615.4 | 5305.2 | 1.163 | 1.707 |
| 2026-11-29T21:22:50+00:00 | 7b0580b317 | 1030 | 3108.8 | 3604.1 | 5350.8 | 1.159 | 1.721 |
| 2026-11-29T23:49:36+00:00 | 865fd4180d | 1030 | 3108.8 | 3609.9 | 5339.4 | 1.161 | 1.717 |
| 2026-11-30T02:16:13+00:00 | 316c26cedd | 1030 | 3108.8 | 3600.6 | 5294.4 | 1.158 | 1.703 |
| 2026-11-30T03:45:41+00:00 | 4456eac706 | 450 | 286.0 | 460.7 | 1550.0 | 1.611 | 5.42 |
| 2026-11-30T04:54:36+00:00 | 4456eac706 | 1030 | 3108.8 | 3989.5 | 5198.1 | 1.283 | 1.672 |

s_per_leg_year: median 1.246 this week against 1.393 the week before (-11%)

mb_per_leg_year: median 1.707 this week against 2.154 the week before (-21%)

**A move is a question, not a number.** If seconds or megabytes per leg-year moved, profile one small run (cProfile, not tracemalloc, on this box) and name the hotspot before the next long run starts.

## Does the work follow the priority order

- **Live BUILD draw:** step 3 100%.
- **Landed commits since 2026-10-05:** step 0: 2887, step 2: 114, step 3: 47, step 4: 304, step 5: 124 (step 0 is work in no step).
- **Measured by** `python3 -m tools.draw_follows_the_order`.
- **VIOLATION:** step 2 has no drawable atom: W2_36_unbilled_energy_arises_the_way_it_does_in_reality is filtered out by the supervisor's guards this cycle (coupled-triad, pass ceiling, stall, or unmerged-work overlap); D48_billing_accuracy_the_company_measures_what_it_billed_against_what_was_used is filtered out by the supervisor's guards this cycle (coupled-triad, pass ceiling, stall, or unmerged-work overlap); B7_customer_state_layer_moves_and_shocks is filtered out by the supervisor's guards this cycle (coupled-triad, pass ceiling, stall, or unmerged-work overlap); B13_a_dual_fuel_household_is_one_account_across_both_fuels is not on the map; W2_37_complaints_arise_from_billing_failures_and_the_silent_unhappy_are_modelled waits on ['W2_36_unbilled_energy_arises_the_way_it_does_in_reality']
- **VIOLATION:** step 4 has no drawable atom: W2_39_households_respond_to_contact_including_badly is filtered out by the supervisor's guards this cycle (coupled-triad, pass ceiling, stall, or unmerged-work overlap); C34_next_best_action_is_one_decision_across_debt_retention_upsell_and_carbon_judged_by_clv waits on ['B11_forward_clv_backtested_on_held_back_history']; C35_the_supplier_finds_the_share_of_value_it_prices_by_optimising_joint_value_against_the_households_response waits on ['C34_next_best_action_is_one_decision_across_debt_retention_upsell_and_carbon_judged_by_clv']; C29_decisions_stop_being_lookup_tables waits on ['B10_competitor_switching_response', 'PB4_engagement_separated_from_elasticity', 'PB5_pounds_or_percent_resolved']; PB4_engagement_separated_from_elasticity is filtered out by the supervisor's guards this cycle (coupled-triad, pass ceiling, stall, or unmerged-work overlap); PB5_pounds_or_percent_resolved is filtered out by the supervisor's guards this cycle (coupled-triad, pass ceiling, stall, or unmerged-work overlap); B12_writer_one_reads_its_margin_on_the_unit_rate_so_a_renewal_floor_is_its_true_unit_cost waits on ['W3_3_the_network_charge_splits_per_unit_and_per_day']; W3_3_the_network_charge_splits_per_unit_and_per_day is not on the map
- **VIOLATION:** step 5 has no drawable atom: EP4_collections_journey is idle (); C30_advice_reaches_a_household is idle (SEAM GAP (contact page §7.4, §7.5a): notice-time advice need); W2_34_the_company_has_one_piece_of_advice_that_costs_the_customer_nothing is not on the map; G14_half_hourly_grid_carbon_intensity_aligned_to_settlement is not on the map; C5_key_moment_conversion is idle ()
- **VIOLATION:** step 6 has no drawable atom: EP16_anchored_generators is idle (); SPINE_1_scenario_world_state is not on the map
- **VIOLATION:** step 7 has no drawable atom: C4_adoption_physics is idle (); W1_10_ev_heatpump_geography is not on the map

**A violation is the next item.** If the landed work sits in a later step than the draw says it should, the dials are not what is choosing; find what is.

## The basics: may forward years start

**Not yet: 3 of 8 gate atoms at target.** Forward runs wait.

| Gate atom | Now → target |
|---|---|
| `E6_a_forward_cash_forecast_per_customer_charges_expected_loss_as_arrears_build` | 1 → 2 |
| ✓ `W2_41_a_household_cancels_its_mandate_as_its_own_act` | 2 → 2 |
| ✓ `PB8_a_households_payment_channel_changes_over_its_tenure` | 2 → 2 |
| `EP4_collections_journey` | 2 → 3 |
| `B7_customer_state_layer_moves_and_shocks` | 1 → 3 |
| `W2_40_voids_tied_to_move_outs` | 1 → 3 |
| `EP12_adapter_css_rec_switching` | 2 → 3 |
| ✓ `B13_a_dual_fuel_household_is_one_account_across_both_fuels` | 2 → 2 |

Lines: 10 done, 5 partial, 0 absent, of 15.

- PARTIAL (payment and debt) the collections desk works arrears to its journey -- EP4_collections_journey at 2, target 3
- PARTIAL (payment and debt) the forward cash forecast charges expected loss as arrears build -- E6_a_forward_cash_forecast_per_customer_charges_expected_loss_as_arrears_build at 1, target 2
- PARTIAL (dual fuel) a mover's final bill and the end of supply -- B7_customer_state_layer_moves_and_shocks at 1, target 3
- PARTIAL (switching) the company decides an objection in the CSS window -- EP12_adapter_css_rec_switching at 2, target 3
- PARTIAL (switching) a save on the loss notice -- EP12_adapter_css_rec_switching at 2, target 3

## Cost of the work to come

NOT ESTIMATED -- `tools.work_cost_estimate` raised ZeroDivisionError: division by zero

**Within the priority order, never instead of it.** Of two items of equal value take the cheaper. The draw flags (`COST FLAG`) any item estimated above 10 points before it starts; split it, or say why not. A class whose items miss by more than 3x either way is a finding, and its fit is refitted from the landed sessions every time this runs.

## The ranking for this week

_Written by the Monday step. Ordered. Anything above the line outranks new feature work; nothing here outranks a live defect._

1. **Correctness (42%)**: the post-publish red (`test_the_published_book_charges_its_contracted_tariff`, publish 601887d76); the drawn weather-store item (12 premises off the store, park lapsed 28 Nov); Explore's EV slot; then the 31 owed head reds, oldest first.
2. **Harness (15%), ranked high by his ruling**: why the book cannot scale past 400 supply points (due 7 Dec); then the map atoms' cut-over to `on`; then the cost estimate's ZeroDivisionError.
3. **Supplier (18%), world (15%), knowledge (10%)**: the review's §6 order -- the arrears concentration (K8 page, then build, due 11 Dec); the N's carrying-count republication; the S3 losses-arm follow-up.

### Deliberately not this week, and why

- The three overdue rituals (harness pruning, mothball, CLAUDE.md decay): the week's harness share goes to scaling, which gates the thesis; they are ranked behind it, not dropped.

---

Close it with `python3 -m background.weekly_rhythm --close`. That arms the next step — nothing else does — and archives this document to `done/` itself, so the rhythm disposes of everything it files.

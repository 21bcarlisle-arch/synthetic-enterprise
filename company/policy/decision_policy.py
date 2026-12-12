"""Swappable decision-policy struct for simulation/run_phase2b.py::main().

FROZEN_POLICY_BASELINE_DESIGN.md option B: the retention and hedging decisions
that would need to vary between "last-generation" and "current" company policy
were, until this module existed, inlined as module-level constants and
if/else branches directly in run_phase2b.py. This dataclass makes that
decision surface explicit and swappable without changing any existing
caller's behaviour (CURRENT_POLICY reproduces today's constants exactly).

CURRENT_POLICY is the live policy: tiered retention discount (Phase 14a),
acquisition-cost-aware retention guard (Phase 15b), VaR-constrained hedge
decision on top of the backward-looking evolution (Phase 43b).

NAIVE_POLICY reconstructs the superseded "last-generation" policy at the
specific historical point each mechanic was introduced:
- Retention discount: flat 5%, no tiers (pre-Phase 14a).
- Retention guard: margin-only, no acquisition-cost-saved term (pre-Phase 15b,
  i.e. the Phase 12d state).
- Hedging: `company_evolve_hedge_fraction` alone; the VaR-forward
  `decide_hedge_fraction` layer (Phase 43b) never overrides it (pre-Phase 43b,
  i.e. the Phase 22b state).

Deferral pricing is deliberately NOT a policy field: `retention_deferral_economics.py`
(Phase QM) is observational only and does not feed back into the retention
guard on the live path, so "pre-deferral-pricing" is not a real fork in the
current code (see FROZEN_POLICY_BASELINE_DESIGN.md's honest-gap note).
"""

import hashlib
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, replace

#: Where the value arm's bad-debt belief comes from; see `DecisionPolicy.renewal_default_belief`.
DEFAULT_BELIEF_SEGMENT_TABLE = "segment_table"
DEFAULT_BELIEF_OWN_BOOK = "own_book"
DEFAULT_BELIEF_SOURCES = (DEFAULT_BELIEF_SEGMENT_TABLE, DEFAULT_BELIEF_OWN_BOOK)


@dataclass(frozen=True)
class DecisionPolicy:
    name: str

    # Retention discount sizing.
    retention_discount_mode: str  # "tiered" or "flat"
    retention_tiers: tuple  # ((churn_estimate_threshold, discount_pct), ...), used when mode == "tiered"
    flat_discount_pct: float  # used when mode == "flat"

    # Retention economic guard: offer made only if the value protected exceeds
    # the cost of the offer. When False, acq_cost_saved is excluded (Phase 12d
    # margin-only state); when True, it is included (Phase 15b).
    include_acq_cost_saved_in_guard: bool

    # Hedging: when True, decide_hedge_fraction() (Phase 43b, VaR-forward) may
    # override the term's hedge fraction on top of the always-running
    # backward-looking evolve_hedge_fraction (Phase 22b). When False, the
    # evolved fraction is used as-is -- the pre-43b state.
    use_var_hedge_decision: bool

    # Nudge Physics Layer 1 (NUDGE_PHYSICS.md): offer comms framing.
    # "ab_test" runs a stable per-offer cohort split (loss_framed /
    # gain_framed, hashed on customer_id + event_date) so the company can
    # discover which framing lifts retention for which segment via
    # company/analytics/nudge_discovery.py -- without ever seeing the
    # SIM-side loss-aversion susceptibility that actually drives the
    # response. A fixed value (e.g. "gain_framed") reproduces the single
    # framing every pre-Nudge-Physics phase implicitly used.
    framing_mode: str = "gain_framed"

    # NUDGE_PHYSICS.md remaining mechanism: debt-collection letter tone
    # (2026-07-10). Same "ab_test" cohort-split convention as framing_mode
    # above -- the company discovers which tone lifts on-time payment for
    # which segment via company/analytics/nudge_discovery.py, without ever
    # seeing simulation/nudge_physics.py's hidden tone-susceptibility.
    tone_mode: str = "firm_toned"

    # THE VALUE CYCLE'S ONE VARIABLE (2026-08-26, docs/design/THE_VALUE_CYCLE_REALISED_AB.md).
    # Which rule sets the renewal MARGIN: `"flat_rules"` is the £2.00/MWh every account pays
    # today, `"value_based"` is company/pricing/value_based_renewal.py choosing per customer from
    # the company's own beliefs. It is a POLICY FIELD rather than a new switch because the honest
    # comparison between the two is realised rather than expected -- the same book, the same
    # world, run once per arm -- and this dataclass is already the thing a run's decision
    # identity is swapped by (`tools/run_frozen_baseline.py` does exactly that for the naive
    # arm). Reusing it also inherits `run_phase2b.main`'s refusal of a run whose `policy` and
    # whose `policy_scope` disagree, which is precisely the chimera an A/B on pricing would
    # otherwise be exposed to: one variable changed in one place, or the delta means nothing.
    #
    # The default is the CONTROL, so every existing caller is untouched and a run that does not
    # ask for the experiment is byte-identical to today's.
    renewal_margin_arm: str = "flat_rules"

    # THE PRICE LADDER'S RUNG (2026-08-27, docs/design/THE_VALUE_CYCLE_REALISED_AB.md, the
    # 2026-08-27 section's item 2: "measure the slope, not the level").
    #
    # How far along its OWN chosen uplift the value arm actually goes, as a multiple. The delivered
    # margin is `flat_rule + k x (chosen - flat_rule)`, so `k=1.0` is the arm as it stands and
    # `k=0.0` is the flat rule EXACTLY -- which is what makes rung zero a NULL CONTROL rather than
    # a nearby one, and `run_price_ladder` asserts rung zero reproduces the flat-rules arm's churn
    # roster and net margin before reading any slope off the rest of the ladder.
    #
    # WHY A COMMERCIAL DIAL AND NOT A HARNESS ONE. A supplier that computes an optimal renewal
    # price and then offers a fixed fraction of the increase is an ordinary commercial posture, so
    # this is a company decision a real supplier makes and the field belongs on the company's own
    # policy. Nothing about the world or the world's switching curve is read to set it. It is
    # resolved from `active_policy()` at the same site as `renewal_margin_arm` for the same reason
    # -- the rate chain is a wall door and must not gain a policy argument.
    #
    # THE DEFAULT IS 1.0, so every existing run -- including both arms of the standing realised
    # A/B -- is byte-identical to today's.
    renewal_margin_ladder_multiplier: float = 1.0

    # THE FLAT-AT-LEVEL ARM'S LEVEL (2026-08-27, director-directed).
    #
    # The uplift, in GBP/MWh, that `renewal_margin_arm="flat_at_level"` applies to EVERY renewal
    # it prices -- the same renewals the value arm prices, through the same guards and under the
    # same lawful ceiling.
    #
    # WHY THE ARM EXISTS. The value arm beat flat rules by GBP 7,066 with `discrimination_auc`
    # 0.4653, so the advantage cannot be attributed to inference. What it demonstrably did was
    # price HIGH: a median 44.50 GBP/MWh against the flat rule's 2.00. This arm holds the LEVEL and
    # removes the SELECTION, which is the only way to tell "chose well" from "charged more".
    #
    # THE REASON WAS RESTATED 2026-08-30 AND THE CONCLUSION STANDS. This comment said 0.4653 was
    # "below a coin flip". It is not: on that run's 16 retentions and 9 departures the exact
    # Mann-Whitney null runs 0.264 to 0.736, so 0.4653 is two-sided p 0.80 -- INDISTINGUISHABLE
    # from a coin flip, not worse than one. That is a stronger reason for this arm and not a
    # weaker one: an advantage cannot be attributed to a ranking the run could not show exists.
    # The bound is computed at `tools/generate_value_arms_data._auc_null` and published beside the
    # figure on `site/capabilities/`.
    #
    # NOT THE LADDER. `renewal_margin_ladder_multiplier` delivers `flat + k x (chosen - flat)`, a
    # fraction of the arm's OWN per-customer answer, so it varies the SLOPE and never removes the
    # choosing. At k=0 it is the flat rule at 2.00, not at the arm's level. The two dials answer
    # different questions and neither substitutes for the other.
    #
    # A COMMERCIAL POSTURE, not only a measurement construct: a supplier that puts the same
    # increase on every renewing customer is doing an ordinary thing, and it is what most
    # suppliers actually did in 2022. That is why it belongs on the company's policy beside the
    # ladder rather than in the harness.
    #
    # `None` is the default and means the arm is not selected; selecting the arm without a level
    # is refused rather than defaulted, because a flat arm whose level was silently 0.0 would
    # reproduce the flat rule and be reported as a level comparison.
    renewal_margin_flat_level_gbp_per_mwh: float | None = None
    #: B8 (2026-10-03): price with the price-response correction the company has learned from its
    #: own closed renewals (`company.pricing.discovered_price_sensitivity`). Off on every existing
    #: policy, so no run that does not ask for it moves.
    learn_price_response: bool = False
    #: PB5 (2026-12-02): learn and apply that correction per POUND of move -- own move x the rate
    #: term's own size scale -- rather than per percent. The field default stays False so a policy
    #: built from scratch is unchanged; CURRENT_POLICY turns it on, and every policy built from it
    #: inherits it, since the pre-registered pair met its rule on 2026-12-03
    #: (docs/staging/records/SEAT_RESULT_B8_CORRECTION_IN_POUNDS_GRADED_2026-12-03.md).
    learn_price_response_in_pounds: bool = False
    #: P1 (2026-12-07): the renewal belief measures a domestic offer against the market's cheapest
    #: fix, published default x (1 - Ofgem's published best-deal gap), instead of against the
    #: default itself. Off on every policy. Why, and its graded prediction:
    #: docs/market_research/what_a_household_compares_a_fix_renewal_against_and_where_the_renewal_belief_learns_its_level_2026-12-06.md
    #: s.2 and s.4 (P1). Resolved at the rate chain, beside the default it scales.
    renewal_belief_against_cheapest_fix: bool = False
    #: P2 (2026-12-07): apply B8's learned slope centred at its window's mean exposure,
    #: delta x (x - x-bar), instead of through zero. Off on every policy. Moves nothing unless
    #: `learn_price_response` is on. Why, and its graded prediction: the same page, s.3(a) and s.4 (P2).
    renewal_belief_slope_centred: bool = False
    #: P3 (2026-12-11): the renewal belief's two learners, the level (`CompetitivePressureLedger.
    #: reading`) and B8's slope (`closed_slope_sums`), read only closed years inside the current
    #: regime, restarting at each break the published series show (the cap's start, the best-deal
    #: gap reaching or leaving zero) instead of pooling every closed year. Off on every policy. Why:
    #: the 12-06 page s.3(b) and s.4 (P3); prereg SEAT_PREREG_B8_THE_RENEWAL_BELIEF_LEARNS_INSIDE_
    #: ITS_REGIME_2026-12-11.md.
    renewal_belief_regime_window: bool = False
    #: Q4 (2026-12-11): B8's own move, learned and applied, is the offer's gap to the default THIS
    #: household's payment method is capped at (`cap_ceiling_ex_vat(..., payment_method=)`), not
    #: the published DD level for every channel. Off on every policy, independent of P3 so the two
    #: pairs stay attributable. Moves nothing unless `learn_price_response` is on. Why: B8's third
    #: Expert Hour, Q4 (WORKER_FINDING_B8_THIRD_EXPERT_HOUR_..._2026-12-11.md); prereg
    #: SEAT_PREREG_B8_THE_SLOPE_READS_THE_HOUSEHOLDS_OWN_PAYMENT_METHOD_2026-12-11.md.
    renewal_belief_own_payment_method: bool = False
    #: B14 (2026-12-12): B8's own move, learned and applied, is the offer's gap to the market's
    #: published cheapest fix, default x (1 - best-deal gap), the reference P1 gives the rate term,
    #: instead of the default. Against the cap a market-parity offer reads -0.30 in 2019, 0 in 2022
    #: and -0.09 in 2024, so the slope learns each year's gap as if it were a price response. Against
    #: the cheapest fix parity is 0 in every year. Off on every policy; composes with Q4 (the method's
    #: own default, then less the gap). Moves nothing unless `learn_price_response` is on. Why: the
    #: 12-06 K8 page s.4d; prereg SEAT_PREREG_B14_THE_RENEWAL_BELIEF_HAS_ONE_REFERENCE_2026-12-12.md.
    renewal_belief_slope_against_cheapest_fix: bool = False
    #: (2026-10-03) The value scorer knows a household that STAYS pays at most its default: a
    #: domestic fix cannot auto-renew, so a stayer refuses one above the default and is billed the
    #: default. Off on every existing policy; `VALUE_ARM_CAPPED_POLICY` turns it on.
    renewal_stayer_pays_at_most_default: bool = False

    # WHERE THE VALUE ARM'S BAD-DEBT BELIEF COMES FROM (2026-10-03).
    #
    # `"own_book"` is `company/pricing/default_belief.py`: the bad-debt charge the company has
    # itself booked per GBP billed, learned by arrears state (never by payment method) from
    # outcomes dated before the renewal, shrunk towards a whole-book prior. `"segment_table"` is
    # `saas.payment_behaviour`'s four-segment table, replaced by the account's own unpaid share
    # where the ledger holds one (`value_based_renewal`). A real supplier chooses which of its
    # own estimates it prices on, so this is a company decision and a policy field.
    #
    # THE DEFAULT IS `own_book` FROM 2026-10-03, held until the console seat's learned-slope
    # pre-registration was graded so its L1-L4 stayed attributable. Every run before this date
    # priced on `segment_table`; a comparison across the flip has two variables.
    renewal_default_belief: str = DEFAULT_BELIEF_OWN_BOOK

    #: C29 (2026-10-05): the retention guard weighs the value it protects by how likely THIS
    #: household is to look at all (`company.crm.engagement_estimate.engagement_at`, the
    #: supplier's own term record, point in time). A discount to an account that will not look
    #: is a transfer, and the unweighted guard cannot tell. The discount SIZE stays on the P(leave)
    #: tiers. Off on every standing policy, so no run that does not ask for it moves.
    retention_weighs_engagement: bool = False

    #: (2026-10-07) the retention guard nets the bad-debt charge the company itself expects on the
    #: term it is protecting: its own learned rate by arrears state (`default_belief.py`, the same
    #: belief the value arm prices on) times the term's energy billing. The payment score raises a
    #: debtor's churn belief past the offer threshold, and a guard that values the account as if it
    #: pays then sends the discount to the worst payers. Off on every standing policy.
    retention_nets_bad_debt: bool = False

    #: C29 (2026-12-12): the bad-debt belief shrinks a `no_debt` cell towards that state's own
    #: sourced upper bound (1.33%, `default_belief.PRIOR_LOSS_RATE_NO_DEBT_UPPER_BOUND`) instead of
    #: the whole-book 2%. Keyed on arrears state, never payment method. It moves every reader of the
    #: belief -- the renewal price and the retention guard alike -- because it is one belief. Off on
    #: every standing policy; the default is decided at the 14 Nov prereg's P5 bar.
    bad_debt_prior_by_arrears_state: bool = False

    #: W2_39 (2026-10-07): write to every account on our default tariff once, at the start of each
    #: default-tariff segment, with this kind of contact (a key of the world's sourced instruments,
    #: e.g. `"cmoc_letter"`). It is the flat rule a per-account contact decision (C34) is graded
    #: against: everybody, the same letter. `None` sends nothing, so no standing policy moves.
    svt_contact_instrument: str | None = None

    #: C34 (2026-10-16): the share of default-tariff accounts the company keeps OUT of that
    #: contact, by its own coin (`company.crm.next_best_action.in_contact_holdout`), so the run can
    #: measure what the contact did against who was left alone. Read only with an instrument set.
    #: `None` holds nobody out, so no standing policy moves; an experiment names its share.
    svt_contact_holdout_share: float | None = None

    #: C30 (2026-10-23): send that contact once per default-tariff stint, at its first segment,
    #: instead of at every segment. The company knows when its own account rolled onto its default,
    #: so this is a per-account decision on its own record (`contact_programme.sends_at_segment`).
    #: The first segment is the one a woken stayer's re-fix runs longest from (research doc §7.5a).
    #: Read only with an instrument set. False keeps the flat rule, so no standing policy moves.
    svt_contact_once_per_stint: bool = False

    #: C30 (2026-12-01): send that contact only where a twin run's coin-drawn holdout says it does
    #: not lower the stay share, by cell of what the company knew at the send
    #: (`contact_programme.UpliftEvidence`, research §7.5c). The value is the path of the twin run's
    #: artefact; only the company's own fields of its default-tariff rows are read. Read only with
    #: an instrument set. `None` sends to every account the timing rule reaches, so no standing
    #: policy moves.
    svt_contact_uplift_evidence: str | None = None

    #: E6 (2026-10-24): gross the forward-looking overlay onto the provision the run publishes, sized
    #: at each date from the cap in force against the cap a year earlier
    #: (`bad_debt_provision.with_crisis_overlay`; bad_debt_provisioning.md, "Sizing the
    #: forward-looking overlay", 2026-10-24). A reading after the run: no decision moves. False
    #: publishes the matrix alone, as before.
    provision_crisis_overlay: bool = False

    #: E6 (2026-10-25): take the overlay as max(cap term, arrears term), the arrears term read off the
    #: company's own book (`bad_debt_provision.arrears_overlay_share`; bad_debt_provisioning.md, "The
    #: arrears-per-account signal", 2026-10-24). Implies the overlay. A reading after the run. Off
    #: again since 2026-10-26: the default-book arm met the switch-on rule filed in the crisis
    #: finding, but the second seed (61101) failed its leg (c), with the step at end-2022 on 7
    #: accounts and not at end-2023. False publishes the matrix alone.
    provision_arrears_overlay: bool = False

    #: (2026-10-08) the cut, as a share of the renewal unit rate, of the Fixed Retention Tariff
    #: offered on a CSS Invitation to Intervene (`company.crm.save_offer`). A share and not GBP/MWh
    #: because one cut must mean the same thing on both fuels, and it is the form of the toggle that
    #: would set it (q4_save_offer_cost_share_of_annual_bill, GAP: no figure establishes a save's
    #: size). Read only when the curriculum lets households answer a save
    #: (`docs/design/curriculum/save_on_loss_notice_activation.json`). `None` offers nothing and no
    #: standing policy sets it; an experiment names its share.
    save_offer_cut_share: float | None = None

    #: (2026-10-10) on our household's move-out notice, offer to supply it at its new home on the
    #: tariff it holds, exit fee waived (`company.crm.move_with_us_offer`), wherever the company's
    #: own estimate says carrying it earns a margin. False offers nothing and no standing policy sets
    #: it; an experiment does (`tools/move_with_us_arms.py`).
    move_with_us_offers: bool = False

    #: (2026-10-17, W2_36) the monthly billing run calls the theft screen
    #: (`company.billing.theft_indicator.screen_billing_run`) on every account and records each flag
    #: with the act `unbilled_energy_and_revenue_assurance.md` §4b names. Off on every standing
    #: policy until the 19 Oct publish is read, so that reading stays one variable.
    theft_screen_in_billing_run: bool = False

    #: (2026-10-18) the monthly billing run instructs a read on the 11th estimate in a row, the last
    #: bill from which a visit can still meet the SLC 21B.4 year (`company.billing.read_duty_register.
    #: read_instruction_due`, `read_access_and_theft_duties.md` s.2.8). On for every standing policy
    #: since 2026-10-21, with each visit charged at the area-round price (s.2.9): SLC 21B.4 is a
    #: licence duty, and the arms graded at 8927e9345 found it moves no money at no access.
    instruct_reads_in_billing_run: bool = True

    #: (2026-10-22, D48) an unread month is billed from the annual rate the account's own register
    #: reads imply, an advance of at least 182 days (`unread_month_estimate.annualised_advance_kwh`:
    #: the EAC/AQ from an advance), not the latest three monthly reads. On for every standing policy
    #: since 2026-10-23 under the director's ruling of that day (canon G9): its pre-registered rule
    #: was met at 7e31d8f70 (error lower in 9 of 9 years, catch-ups down 22%, the £500+ tail 30 to
    #: 24). Table, prereg, grade and switch-on: `docs/staging/records/WORKER_PREREG_THE_BILL_ESTIMATE_READS_THE_ANNUALISED_ADVANCE_2026-10-22.md`.
    bill_estimate_reads_the_annualised_advance: bool = True

    #: (2026-10-22, D48) with the advance above on, gas annualises only an advance of nine months or
    #: more, Xoserve's AQ floor (`unread_month_estimate.GAS_AQ_MIN_ADVANCE_DAYS`), and falls back to
    #: the three reads below it. Off on every standing policy; prereg in
    #: `docs/staging/records/WORKER_PREREG_THE_GAS_ESTIMATE_FLOORS_THE_ADVANCE_AT_NINE_MONTHS_2026-10-22.md`.
    bill_estimate_floors_the_gas_advance_at_nine_months: bool = False

    #: (2026-11-19, D48) on the hold route (an actual read held, reads spanning under 182 days), a
    #: PC1/PC3 electricity month is billed from the BSC-blended EAC at this SPAR
    #: (`unread_month_estimate.bsc_blended_eac_kwh`), not the registry figure. SPAR is a GAP, so
    #: only a value in `SPAR_WEIGHT_RATE_STATED_RANGE` is accepted, and an experiment sets one end of
    #: it. On every standing policy since 2026-11-20 at 0.5, the low end of that range: the end that
    #: claims least (F11), which beat the hold on 6af7fd0bfd and 67d454905c with E1's breach and flag
    #: sets unchanged. 3.0 stays the other published bound, read off each book by
    #: `tools.d48_spar_blend_counterfactual --ends --book-spar 0.5`; None is the hold.
    #: Knowledge: how_a_supplier_shapes_an_estimate_for_an_unread_month.md section 8.
    bill_estimate_blends_the_eac_at_spar: float | None = 0.5

    #: (2026-11-25, D48) an unread month is billed first from the account's own read advance over the
    #: same calendar period one or two years before (`unread_month_estimate.same_period_advance`),
    #: ahead of the annualised advance on the class shape. Off on every standing policy until a
    #: book graded with it on meets its pre-registration:
    #: `docs/staging/records/SEAT_PREREG_D48_THE_ESTIMATE_READS_THE_SAME_PERIOD_FIRST_2026-11-25.md`.
    #: Knowledge: how_a_supplier_shapes_an_estimate_for_an_unread_month.md section 5b.
    bill_estimate_reads_the_same_period_first: bool = False

    #: (2026-12-12, B7/D48) the incoming occupier's billing opens on their start date: a wholly void
    #: month is the owner's bill on its settled standing charge and stays out of the occupier's
    #: estimated run and catch-up, and a month that straddles the void's end is estimated over the
    #: occupied days only (`monthly_bill_assembly.build_monthly_bills`). Off until a book graded with
    #: it on meets `docs/staging/records/SEAT_PREREG_VOID_DAYS_OFF_THE_OCCUPIERS_FIRST_BILL_2026-12-12.md`.
    #: Knowledge: home_moves.md section 8.9.
    bill_void_days_to_the_owner: bool = False

    #: C35 (2026-10-17): at a renewal, an advice action that costs us may travel with the smallest
    #: monthly rise on the Fixed Retention Tariff that brings our side to zero, capped by the
    #: headroom under the published default (`company.crm.next_best_action.price_retention_rise`).
    #: Off on every standing policy. Its engine caller (2026-10-20) is C34's desk at the renewal
    #: notice, which carries each leg's room under the default; the run refuses it on without
    #: `next_best_action_decides_at_renewal`, which would leave nothing to price it.
    next_best_action_shares_by_retention_rise: bool = False

    #: C34's price half (2026-10-24): the rise above is BILLED, not only recorded. Where C34 advises a
    #: roll leg with a rise, the fix is raised by it, inside the headroom under the published default
    #: (`company.pricing.renewal_rate_chain.bill_the_shared_rise`); otherwise the rate is left as
    #: struck. Both floors stay. Off on every standing policy, so loosening the floor stays the other
    #: one-line choice. The world delivers no advice, so an arm with this on measures the transfer
    #: and its cost in staying, not the value created. Prereg:
    #: `docs/staging/records/SEAT_PREREG_THE_SHARED_RISE_BILLED_AT_THE_NOTICE_AGAINST_RECORDED_ONLY_2026-10-24.md`.
    renewal_rate_bills_the_shared_rise: bool = False

    #: (2026-10-21) The renewal churn belief is scaled by the company's own observed-over-expected
    #: losses for the type of term the renewal ends: a fix, a default stint, or a default stint
    #: entered by refusing our fix (`company.crm.churn_desk.ENDING_TERM_TYPES`). Off on every
    #: standing policy; graded out of sample in
    #: `docs/staging/records/SEAT_PREREG_THE_PER_CUSTOMER_SWITCHES_ON_TOGETHER_AGAINST_FLAT_2026-10-21.md` §10.
    renewal_belief_by_ending_term: bool = False

    #: (2026-10-22) The retention guard offers only where the belief at the roll x the company's own
    #: save rate for the ending-term type x the value it protects beats the offer's cost
    #: (`growth_desk.retention_value_weighed_by_save_odds`). Off on every standing policy; the run
    #: refuses it on without `renewal_belief_by_ending_term`, which supplies the type. Prereg §13.
    retention_weighs_save_odds: bool = False

    #: (2026-11-17) With `retention_weighs_save_odds` on, a renewal under the fixed 0.30 churn-belief
    #: cutoff (`RETENTION_THRESHOLD`) is still weighed for an offer once the save rate for its
    #: ending-term type is learned, because the value test then carries the belief
    #: (`growth_desk.retention_considers_the_renewal`). Off on every standing policy; the run
    #: refuses it on without the weighing. `THE_VALUE_TEST_REDESIGN.md` §12c; knowledge §11.
    retention_skips_the_belief_threshold_when_save_odds_weigh: bool = False

    #: (2026-12-05) The save-odds guard learns and reads its save rate separately for renewals
    #: priced below the published default and at or above it (`growth_desk.save_odds_kind`), so a
    #: cut aimed where it buys nothing shows up in the company's own book. Off on every standing
    #: policy; the run refuses it on without `retention_weighs_save_odds`. Knowledge §9h.
    retention_save_odds_split_by_side_of_the_published_default: bool = False

    #: (2026-11-18) The retention cutoff reads the desk belief scaled by its own observed-over-expected
    #: on closed renewal years (`growth_desk.retention_cutoff_belief`). Only the cutoff reads it; the
    #: value test, the cut tiers and the logged belief keep the desk's number. Off on every standing
    #: policy. `THE_VALUE_TEST_REDESIGN.md` §12e (candidate 2); knowledge §11g.
    retention_cutoff_reads_the_calibrated_belief: bool = False

    #: (2026-11-19) The retention cut moves from 0.30 to 0.12 (`growth_desk.
    #: RETENTION_THRESHOLD_AT_THE_FLIPS`), and a belief between 0.12 and the lowest tier takes that
    #: tier's share (`growth_desk.retention_tier_share`), since a 0% tier is a second cut. Off on
    #: every standing policy. `THE_VALUE_TEST_REDESIGN.md` §12f.
    retention_cut_at_the_flips: bool = False

    #: (2026-10-22) Of the renewals the save-odds guard would offer on, the company's own coin
    #: (`growth_desk.retention_save_holdout_draws`, a hash of account and roll date) holds a derived
    #: share out with no offer, and the save rate is read as the holdout's loss rate against the
    #: offered one rather than against the belief. Off on every standing policy; the run refuses it
    #: on without `retention_weighs_save_odds`, whose rate it feeds. Prereg §15.
    retention_save_rate_learned_against_holdout: bool = False

    #: (2026-11-21, B8) Every renewal the retention desk considers is assigned by the company's own
    #: blind coin (`growth_desk.retention_blind_holdout_draws`) BEFORE the cut, the guard or any
    #: other coin is asked, at the power-derived `SAVE_HOLDOUT_SHARE`; a held renewal gets no
    #: proactive approach and the same tariff. The book publishes both arms per year as
    #: `retention_holdout_by_desk_year["blind_approach"]`. The director ruled holdouts yes on 22 Nov
    #: (`docs/staging/advisor/DIRECTOR_RULING_HOLDOUTS_YES_*_2026-11-22.md`). The standing policy
    #: takes it through `B8_BLIND_HOLDOUT_ON_IN_THE_STANDING_POLICY`, below, and nowhere else:
    #: `docs/market_research/retention_slope_per_pound_of_renewal_cut.md` §3.5.
    retention_holdout_drawn_blind_before_treatment: bool = False

    #: (2026-11-24, EP1) Whether the renewal margin arm discounts at the rate in force on the
    #: term's start (`clv_three_horizon.discount_rate_at`: 0.10, then Ofgem's 12.3% from
    #: 1 Oct 2023) rather than the flat 0.10. False keeps every decision byte-identical. The
    #: standing policy takes it only through `EP1_DATED_DISCOUNT_RATE_IN_THE_STANDING_POLICY`.
    renewal_discount_rate_dated: bool = False

    #: (2026-10-22) The guard offers only where the belief x the LOWER bound of the holdout save
    #: rate's 95% interval x the value protected beats the offer's cost
    #: (`growth_desk.save_rate_lower_bound_decides`). No offer while the rate is unlearned or its
    #: interval includes zero, each with its reason. Off on every standing policy; the run refuses
    #: it on without `retention_save_rate_learned_against_holdout`, the only rate with an interval.
    #: Prereg §16.
    retention_offers_on_the_save_rate_lower_bound: bool = False

    #: (2026-10-18) C34/C35 decide once per billing account, over both legs, where a dual-fuel
    #: household's two legs reach the decision on one date (`company.crm.next_best_action.
    #: states_for_decision`). A household leaves with both fuels about nine times in ten
    #: (`how_a_gb_domestic_book_splits_by_fuel_and_how_a_two_fuel_home_switches.md` §4, §8), so a
    #: per-leg decision charges one household's advice and its rise twice. On for every standing
    #: policy since 2026-10-19. It moves no run on a standing policy, because the only engine path
    #: (C34's desk, and C35's rise through it) is off there. It is on so that the caller, and any
    #: rise switched on through it, decides per household
    #: (SEAT_PREREG_SWITCHING_NBA_PER_HOUSEHOLD_ON_THE_STANDING_POLICY_CHANGES_NO_DECISION_IN_ANY_RUN).
    next_best_action_decides_per_household: bool = True

    #: (2026-10-19) C34 decided at each domestic renewal roll, per household, on the company's own
    #: churn belief, and recorded as `next_best_action_renewal_log` (`company/interfaces/
    #: renewal_advice.py`). Records only: nothing is sent and the world is unmoved. Off on every
    #: standing policy; off, the run is byte-identical to one without the caller.
    next_best_action_decides_at_renewal: bool = False

    #: (2026-10-18) the save on a loss notice answers every leg of a household leaving with both
    #: fuels, matched against Ofgem's dual-fuel gap and floored on the household's summed margin
    #: (`company.crm.save_offer.save_rates_for_decision`; fuel page §8a). Off on every standing
    #: policy: the world still weighs a save on the electricity leg's rate alone.
    save_offer_decides_per_household: bool = False

    #: (2026-10-19) SLC 27.8D, from 22 Jan 2021: a dual household may set its credit on one fuel
    #: against its debt on the other. On, the DD book's charge recovery actions (a review that seeks
    #: the balance, a closed leg's final bill) offer that offset after the SLC 21BA bar and seek only
    #: the rest, so a leg whose other leg holds a credit at least as large is not stepped up
    #: (`simulation.dd_balance_book.build_dd_balance_book`, `company.billing.dd_review.
    #: dual_fuel_offset_amount`; fuel page §8b). On for every standing policy since its on arm was
    #: graded (2026-10-19, `docs/staging/records/SEAT_VERDICT_EACH_DEFAULT_OFF_DUAL_FUEL_SWITCH_ON_
    #: WITH_ITS_GRADE_OR_OFF_WITH_ITS_REASON_2026-10-19.md` §1): on the never-seeks review it acts
    #: only at final bills and moves no barred pound. With `REVIEW_SEEKS_BALANCE` on it also acts at
    #: reviews and the bars fall, so whoever decides that switch reads this one's seeks arm too.
    dd_review_offsets_dual_fuel_legs: bool = True

    #: (2026-10-10) how the company sizes a save when no experiment names a cut: "price_match"
    #: meets the market's best published deal, never below the company's own cost floor
    #: (`company.crm.save_offer.price_match_save_rate`). Every input is published or the company's
    #: own, so it needs no figure the knowledge layer lacks. `None` offers nothing.
    save_offer_sizing: str | None = "price_match"

    #: (2026-10-10) at a term the world does not roll, the household converting off our default
    #: tariff onto our fix, a retention offer can buy one thing: a conversion it would otherwise
    #: decline, where the full-rate fix sits above the published default and the offered rate
    #: does not. Everywhere else at that term it changes nothing but the bill. On run 224e4af02,
    #: 95 of the 105 offers made there (GBP 3,252) bought nothing, and the 10 that converted were
    #: all inside this rule (`SEAT_FINDING_C29_THE_BOOK_ARM_SURVIVES_THE_REFIT_AT_HALF_ITS_LIFT_
    #: 2026-10-05`, addendum 2026-10-09). On by default and in every arm built from `current`;
    #: off in `naive`, which predates the rule.
    retention_offers_at_default_anniversary_only_where_the_discount_wins: bool = True

    #: B8 L3 (2026-10-09): the retention guard runs the company's own holdout
    #: (`discovered_price_sensitivity.RetentionHoldout`). Half the renewals it would consider get no
    #: offer; the other half get the offer the company decides on expected value, its published-trial
    #: prior updated by its own closed rows (Q8, 2026-10-20). Off on every standing policy, so no run moves.
    retention_runs_holdout: bool = False

    #: B8 Q5 (2026-10-11): how the renewal cut is sized. "risk_tiers" is `retention_discount_for_risk`
    #: (a share of our own rate, by our churn belief). "price_match" meets the market's best
    #: published deal on the day, never below our own cost floor -- the save's sizing, through the
    #: save's own function (`growth_desk.retention_cut_share_at_price_match`) -- and offers nothing
    #: where our re-fix already sits at or below it. Off on every standing policy, so no run moves.
    retention_cut_sizing: str = "risk_tiers"

    def retention_discount_for_risk(self, company_est: float) -> float:
        """Return the retention discount fraction for a given churn estimate."""
        if self.retention_discount_mode == "flat":
            return self.flat_discount_pct
        for threshold, discount in self.retention_tiers:
            if company_est >= threshold:
                return discount
        return 0.0


#: (2026-11-23, B8) THE SWITCH-ON. True puts the blind retention holdout on CURRENT_POLICY, and so
#: on every arm built from it with `replace`. NAIVE_POLICY is typed out and stays off. Pre-registered,
#: with the rule that turns it back off, in
#: `docs/staging/records/SEAT_PREREG_B8_THE_HOLDOUT_SWITCHED_ON_IN_THE_STANDING_POLICY_2026-11-23.md`.
#: ON from 2026-11-30. Its P4 rule held: the five grades were read on f2c6979d01, a book that does
#: not carry it. Its P5 step 1 held: the FRT Directions' para 7 sets reporting duties only and no
#: reach requirement (`docs/domain_artefact_library/regulatory/slc_22b_fixed_retention_tariff_derogation.md`).
#: P5's off-rule still binds every book that carries it.
B8_BLIND_HOLDOUT_ON_IN_THE_STANDING_POLICY: bool = True

#: (2026-11-24, EP1) The dated discount rate's switch-on, ready and off. It is off because the
#: rankq, B8 and first-term pre-registrations each refuse a second decision change in the book
#: they grade. The published CLV already carries the dated rate and the 9.3%/12.3% band; only
#: pricing decisions wait. Flipping it reds
#: `test_the_dated_rate_reaches_decisions_only_through_the_named_switch`; amend that leg in the
#: same commit.
EP1_DATED_DISCOUNT_RATE_IN_THE_STANDING_POLICY: bool = False

# Mirrors RETENTION_TIERS in simulation/run_phase2b.py exactly -- kept as a
# separate literal (not imported) so this module has no import-time
# dependency on the sim entry point.
CURRENT_POLICY = DecisionPolicy(
    name="current",
    retention_discount_mode="tiered",
    retention_tiers=(
        (0.75, 0.08),  # high risk (>=75%): 8% discount
        (0.50, 0.05),  # medium risk (50-75%): 5% discount
        (0.30, 0.03),  # low-risk-above-threshold (30-50%): 3% discount
    ),
    flat_discount_pct=0.05,  # unused in tiered mode; matches naive's flat rate for reference
    include_acq_cost_saved_in_guard=True,
    use_var_hedge_decision=True,
    framing_mode="ab_test",
    tone_mode="ab_test",
    retention_holdout_drawn_blind_before_treatment=B8_BLIND_HOLDOUT_ON_IN_THE_STANDING_POLICY,
    renewal_discount_rate_dated=EP1_DATED_DISCOUNT_RATE_IN_THE_STANDING_POLICY,
    # Books the slope in pounds. It never applies it (`learn_price_response` is off), so no
    # decision of this policy moves, but every learned arm built from it reads the ledger it books.
    # Booked in percent, a pound-keyed arm would apply a slope learned per percent to a move in
    # pounds (`tools/decision_probe.py::learned_arm_policies`).
    learn_price_response_in_pounds=True,
)

# Pre-Phase-14a/15b/43b state: naive flat-discount retention with a
# margin-only guard, and hedging left to the backward-looking evolution alone.
NAIVE_POLICY = DecisionPolicy(
    name="naive",
    retention_discount_mode="flat",
    retention_tiers=(),
    flat_discount_pct=0.05,
    include_acq_cost_saved_in_guard=False,
    use_var_hedge_decision=False,
    framing_mode="gain_framed",
    retention_offers_at_default_anniversary_only_where_the_discount_wins=False,
)

# THE VALUE ARM, and NOTHING ELSE (2026-08-26). Built from CURRENT_POLICY by
# `dataclasses.replace` rather than typed out, because the whole worth of the
# comparison it is for is that exactly ONE field differs: a second hand-written
# literal would drift from `current` the first time a retention tier moved, and
# the realised delta would then carry an uncontrolled variable — the defect
# `WORKER_FINDING_THE_NAIVE_ARM_KEEPS_THE_LIVE_TONE_2026-08-10` recorded and the
# active-policy block below exists to close.
# `test_the_value_arm_policy_differs_from_current_in_exactly_one_field` pins it.
VALUE_ARM_POLICY = replace(
    CURRENT_POLICY, name="value_arm", renewal_margin_arm="value_based")

#: The value arm pricing with the price response it learned from its own book (B8), keyed in
#: pounds as it inherits from CURRENT_POLICY (PB5, flipped 2026-12-04 by the graded pair).
VALUE_ARM_LEARNED_POLICY = replace(
    VALUE_ARM_POLICY, name="value_arm_learned", learn_price_response=True)

#: The percent-keyed learned arm, the left-hand arm of the graded pair, kept runnable as the
#: control. Probe it only over a ledger booked in percent (`decision_probe.learned_arm_policies`).
VALUE_ARM_LEARNED_IN_PERCENT_POLICY = replace(
    VALUE_ARM_LEARNED_POLICY, name="value_arm_learned_in_percent",
    learn_price_response_in_pounds=False)

#: The value arm scoring a stayer at what it is billed, which is never above the default.
VALUE_ARM_CAPPED_POLICY = replace(
    VALUE_ARM_POLICY, name="value_arm_capped", renewal_stayer_pays_at_most_default=True)

#: Both: a stayer is billed at most the default, and the price response is learned from the
#: company's own closed renewals (B8) -- the slope learning without the above-default offers that
#: made it push the wrong way.
VALUE_ARM_CAPPED_LEARNED_POLICY = replace(
    VALUE_ARM_CAPPED_POLICY, name="value_arm_capped_learned", learn_price_response=True)

#: Its percent-keyed control, as VALUE_ARM_LEARNED_IN_PERCENT_POLICY is the learned arm's.
VALUE_ARM_CAPPED_LEARNED_IN_PERCENT_POLICY = replace(
    VALUE_ARM_CAPPED_LEARNED_POLICY, name="value_arm_capped_learned_in_percent",
    learn_price_response_in_pounds=False)

#: B11 (2026-10-16): the supplier with no per-customer view, the baseline EP17's per-customer
#: switch has to beat. CURRENT_POLICY still targets retention by its own churn belief (tiers) and
#: splits framing by segment, so "current against value arm" compares per-customer renewal
#: PRICING inside a company that targets per customer in both arms. Here the tier share is zero, so
#: `retention_cut_share_at_risk_tiers` returns None and no retention offer is made to anyone; the
#: offers go out in one framing. Every other field is CURRENT_POLICY's, pinned by
#: `test_the_flat_supplier_policy_differs_from_current_in_exactly_the_per_customer_fields`.
#: SEAT_FINDING_B11_THE_FLAT_SUPPLIER_ARM_HAS_NO_DOOR_ON_A_VARIED_BOOK_2026-10-16.
#: THE TONE IS ONE OF THEM AGAIN (2026-12-09): one firm letter for everyone. From 24 Oct to 9 Dec
#: it was left out, because the triad's draws read no dunning tone. The triad's later-settlement
#: draw now reads it (`world_payment_truth.DUNNING_TONE_MOVES_THE_LATER_SETTLEMENT`), and
#: `test_the_tone_differs_iff_the_payment_truth_reads_it` keys the field to that.
#: SEAT_FINDING_THE_COLLECTIONS_TONE_REACHES_NO_PAYMENT_SINCE_THE_WORLD_WENT_TO_ONE_PAYMENT_TRUTH_2026-10-22.
FLAT_SUPPLIER_POLICY = replace(
    CURRENT_POLICY, name="flat_supplier", retention_discount_mode="flat", flat_discount_pct=0.0,
    retention_tiers=(), framing_mode="gain_framed", tone_mode="firm_toned")


# ---- THE RUN'S POLICY, for consumers that are not handed one ----------------
#
# WHY THIS EXISTS (2026-08-12, WORKER_FINDING_THE_NAIVE_ARM_KEEPS_THE_LIVE_TONE_2026-08-10)
#
# Most consumers of a policy field receive the policy as an argument, so a
# counterfactual replay under NAIVE_POLICY gets the naive answer for free:
# `run_phase2b.main(policy=...)` reads `policy.retention_discount_for_risk`,
# `policy.include_acq_cost_saved_in_guard`, `policy.use_var_hedge_decision` and
# calls `framing_type_for(policy, ...)`.
#
# `tone_mode` was the exception, and it was a real defect rather than a rounding
# error. The dunning tone is resolved per bill from deep inside the settlement
# path (`simulation/arrears_engine.py::_tone_for_bill` ->
# `company/interfaces/collections_communication.py::collections_tone_for`), which
# has no policy argument and — by the B5 wall cut — must never be given one: the
# world may learn the TONE of the letter that arrived, never the policy object
# that chose it. So the seam pinned `CURRENT_POLICY`, and the frozen baseline's
# NAIVE arm ran naive retention, naive guard and naive hedging with the CURRENT
# A/B-split collections tone. It was not the naive company, and the resulting
# delta attributed one uncontrolled variable to the policy changes.
#
# Threading the policy down to that call site was the other option and was
# rejected: it would push a company decision object through four SIM consumers
# (`compute_emergent_bad_debt`, `compute_debt_recovery`, `dd_collection_book`,
# `tools/generate_billing_ledger`) — exactly the plumbing the wall pass removed.
#
# A run-scoped ACTIVE POLICY, read only on the company side of the seam, gets the
# identity right without moving a single byte across the wall: the SIM still asks
# for a string and cannot see, set or name the policy. `policy_scope` is a
# context manager rather than a bare setter so an arm cannot leak into whatever
# runs next, which is the failure mode a module-level global would have.
_ACTIVE_POLICY: ContextVar[DecisionPolicy] = ContextVar(
    "active_decision_policy", default=CURRENT_POLICY
)


def active_policy() -> DecisionPolicy:
    """The policy the CURRENT RUN is executing under.

    Defaults to CURRENT_POLICY, so every caller that never enters a
    `policy_scope` sees exactly today's behaviour. Consumers that cannot be
    handed a policy (the collections-communication seam) resolve their field
    here; consumers that ARE handed one keep using their argument, because an
    explicit argument is the stronger contract.
    """
    return _ACTIVE_POLICY.get()


@contextmanager
def policy_scope(policy: DecisionPolicy):
    """Run a block as though `policy` were the company's live policy.

    The counterfactual replay in `tools/run_frozen_baseline.py` wraps each arm
    in this, so the naive arm's collections tone is the naive tone. Resets on
    exit — including on exception — so a failed arm cannot contaminate the next
    one, or the test that runs after it.
    """
    token = _ACTIVE_POLICY.set(policy)
    try:
        yield policy
    finally:
        _ACTIVE_POLICY.reset(token)


def framing_type_for(policy: DecisionPolicy, customer_id: str, event_date: str) -> str:
    """Offer comms framing attribute for one retention offer.

    Company-observable by construction (the company chose it) -- this
    function never reads simulation/nudge_physics.py's hidden
    susceptibility. In ab_test mode the split is hashed on
    customer_id + event_date (not customer_id alone), so a single repeat
    customer can see both framings across their renewal history -- a real
    cohort-rotation practice, and what lets the Customer 360 timeline show
    one household two differently framed offers with different outcomes.
    """
    if policy.framing_mode != "ab_test":
        return policy.framing_mode
    seed = "framing_cohort_" + customer_id + "_" + event_date
    digest = hashlib.sha256(seed.encode("utf-8")).hexdigest()
    return "loss_framed" if int(digest, 16) % 2 == 0 else "gain_framed"


def tone_for(policy: DecisionPolicy, customer_id: str, period_end: str) -> str:
    """Debt-collection letter tone attribute for one bill's payment cycle
    (2026-07-10, NUDGE_PHYSICS.md remaining mechanism).

    Company-observable by construction (the company chose it) -- never
    reads simulation/nudge_physics.py's hidden tone-susceptibility. In
    ab_test mode the split is hashed on customer_id + period_end (same
    cohort-rotation convention as framing_type_for), so the company can
    discover which tone lifts on-time payment for which segment via
    company/analytics/nudge_discovery.py.
    """
    if policy.tone_mode != "ab_test":
        return policy.tone_mode
    seed = "tone_cohort_" + customer_id + "_" + period_end
    digest = hashlib.sha256(seed.encode("utf-8")).hexdigest()
    return "empathetic_toned" if int(digest, 16) % 2 == 0 else "firm_toned"

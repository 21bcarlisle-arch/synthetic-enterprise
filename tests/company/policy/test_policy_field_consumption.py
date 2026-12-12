"""Every field a counterfactual arm claims to switch must actually switch.

WHY THIS FILE EXISTS
--------------------
`docs/staging/WORKER_FINDING_THE_NAIVE_ARM_KEEPS_THE_LIVE_TONE_2026-08-10.md`: the
frozen-policy baseline replays a decade twice, once under `CURRENT_POLICY` and once
under `NAIVE_POLICY`, and publishes the margin delta as "the value of learning". The
naive arm ran naive retention, naive guard and naive hedging — and CURRENT dunning
letter tone, because `collections_tone_for` resolved a pinned `CURRENT_POLICY` instead
of the run's. One uncontrolled variable rode along inside a published delta, in an
unknown direction.

R10 forbids closing that as an instance fix on `tone_mode`. The CLASS is:

    a counterfactual arm that does not switch every field it claims to switch,
    because some field is resolved from a module-level policy CONSTANT rather
    than from the policy the run is executing under.

`framing_mode` was a live candidate for the identical bug (the finding says so and
does not check it — this file checks it). So the control below is not "tone_mode is
fixed"; it is two properties that make the class structurally hard to reintroduce:

  1. **COMPLETENESS.** Every field of `DecisionPolicy` is declared here with how it
     reaches its consumer. Adding a field to the dataclass without declaring it reds
     this file — so the next `tone_mode` cannot arrive undeclared.
  2. **NO PINNED RESOLUTION.** No production module may read a policy field off
     `CURRENT_POLICY`/`NAIVE_POLICY`, or hand one of those constants to a field
     resolver. That is the defect shape itself, stated as a repo property rather
     than as a fact about one call site.

Both are mutation-proven below (R15): the mutation tests PERFORM the defect — restore
the pin, add an undeclared field — rather than asserting it is impossible.

WHAT THIS FILE DOES NOT CLAIM
-----------------------------
It does not measure the SIZE of the correction. The published
`site/state/frozen_policy_baseline.json` was computed under the contaminated arm and
is refreshed by a multi-minute full-decade replay on a weekly staleness gate, so the
corrected delta arrives with that refresh and not with this commit. The direction is
recorded, unmeasured, in the finding's disposition — not asserted here.
"""

from __future__ import annotations

import ast
import dataclasses
import warnings
from pathlib import Path

import pytest

from company.interfaces.collections_communication import collections_tone_for
from company.policy.decision_policy import (
    CURRENT_POLICY,
    NAIVE_POLICY,
    VALUE_ARM_CAPPED_POLICY,
    VALUE_ARM_LEARNED_IN_PERCENT_POLICY,
    VALUE_ARM_LEARNED_POLICY,
    VALUE_ARM_POLICY,
    DecisionPolicy,
    active_policy,
    framing_type_for,
    policy_scope,
)

PROJECT_DIR = Path(__file__).resolve().parents[3]

# The two names that, read directly, make a consumer blind to the run's policy.
PINNED_CONSTANTS = {"CURRENT_POLICY", "NAIVE_POLICY"}

# Functions/methods whose FIRST job is to resolve a policy field. Handing one of
# these a module-level constant is the `tone_for(CURRENT_POLICY, ...)` defect.
FIELD_RESOLVERS = {"tone_for", "framing_type_for", "retention_discount_for_risk"}

# Production trees that run during a simulation. `tests/` is excluded on purpose:
# a test naming `NAIVE_POLICY.tone_mode` is asserting the policy's contents, which
# is exactly what a test should do.
PRODUCTION_DIRS = ("company", "simulation", "saas", "tools", "background")

# THERE IS NO ALLOWLIST, DELIBERATELY.
#
# The first draft of this control exempted three files that legitimately NAME the
# constants — `decision_policy.py` (defines them), `run_frozen_baseline.py` (drives
# both arms), `run_phase2b.py` (`policy = policy or CURRENT_POLICY`). Every one of
# those exemptions was unnecessary and each was a blanket, file-scoped hole: the scan
# does not flag naming a constant, it flags RESOLVING A FIELD from one, and none of the
# three does that. Verified by pointing the matcher at each file with no exemption —
# zero hits. So the waivers bought nothing and would have let a genuine
# `CURRENT_POLICY.use_var_hedge_decision` hide inside `run_phase2b.py`, which is the
# fail-open-allowlist pattern from this project's own R15 catalogue.
#
# If a deliberate pin is ever genuinely needed, the shape is a per-SITE declaration
# carrying its reason — not a file added to a list, which exempts everything else in
# that file for free.


# ---------------------------------------------------------------------------
# The declaration. One row per DecisionPolicy field.
# ---------------------------------------------------------------------------
# `via` records HOW the field reaches the code that acts on it:
#
#   "run_argument"  — a consumer is handed the run's policy object and reads the
#                     field off that parameter. Correct by construction for the
#                     frozen baseline, which passes `policy=` to the entry point.
#   "active_scope"  — no consumer can be handed a policy (the collections seam
#                     must never accept one — B5 wall cut), so the field is
#                     resolved from `active_policy()`. These are the dangerous
#                     ones: they need the BEHAVIOURAL probe below, because a pin
#                     here is invisible to the caller.
#   "label"         — not consumed as a decision input at all.
#
# `probe` (active_scope only) resolves the field the way the world actually
# reaches it, so the probe fails if the real call path is pinned.
#: The value arm at rung ZERO -- the witnessing partner for the ladder multiplier below. Built by
#: `replace` from VALUE_ARM_POLICY so it differs from it in exactly the one field being witnessed.
_LADDER_NULL_RUNG_POLICY = dataclasses.replace(
    VALUE_ARM_POLICY, name="value_arm_null_rung", renewal_margin_ladder_multiplier=0.0)

#: The flat-at-level arm and its witnessing partner. The pair must differ in the LEVEL only,
#: so BOTH select the arm (`renewal_margin_arm="flat_at_level"`) -- `CURRENT_POLICY` cannot
#: witness this field, because under `flat_rules` the level is never read and any two values
#: agree, which is the vacuity the probe guard exists to refuse.
_FLAT_AT_LEVEL_LOW = dataclasses.replace(
    CURRENT_POLICY, name="flat_at_level_low",
    renewal_margin_arm="flat_at_level", renewal_margin_flat_level_gbp_per_mwh=5.0)
_FLAT_AT_LEVEL_HIGH = dataclasses.replace(
    CURRENT_POLICY, name="flat_at_level_high",
    renewal_margin_arm="flat_at_level", renewal_margin_flat_level_gbp_per_mwh=60.0)

_OWN_BOOK_POLICY = dataclasses.replace(
    VALUE_ARM_POLICY, name="value_arm_own_book", renewal_default_belief="own_book")
_SEGMENT_TABLE_POLICY = dataclasses.replace(
    VALUE_ARM_POLICY, name="value_arm_segment_table", renewal_default_belief="segment_table")

FIELD_CONSUMPTION = {
    "name": {"via": "label"},
    "retention_discount_mode": {"via": "run_argument"},
    "retention_tiers": {"via": "run_argument"},
    "flat_discount_pct": {"via": "run_argument"},
    "include_acq_cost_saved_in_guard": {"via": "run_argument"},
    "retention_weighs_engagement": {"via": "run_argument"},
    "retention_nets_bad_debt": {"via": "run_argument"},
    "bad_debt_prior_by_arrears_state": {"via": "run_argument"},
    "retention_offers_at_default_anniversary_only_where_the_discount_wins": {"via": "run_argument"},
    "retention_runs_holdout": {"via": "run_argument"},
    "retention_cut_sizing": {"via": "run_argument"},
    "svt_contact_instrument": {"via": "run_argument"},
    "svt_contact_holdout_share": {"via": "run_argument"},
    "svt_contact_once_per_stint": {"via": "run_argument"},
    "svt_contact_uplift_evidence": {"via": "run_argument"},
    "provision_crisis_overlay": {"via": "run_argument"},
    "provision_arrears_overlay": {"via": "run_argument"},
    "save_offer_cut_share": {"via": "run_argument"},
    "move_with_us_offers": {"via": "run_argument"},
    "theft_screen_in_billing_run": {"via": "run_argument"},
    "instruct_reads_in_billing_run": {"via": "run_argument"},
    "bill_estimate_reads_the_annualised_advance": {"via": "run_argument"},
    "bill_estimate_floors_the_gas_advance_at_nine_months": {"via": "run_argument"},
    "bill_estimate_blends_the_eac_at_spar": {"via": "run_argument"},
    "bill_estimate_reads_the_same_period_first": {"via": "run_argument"},
    "bill_void_days_to_the_owner": {"via": "run_argument"},
    "next_best_action_shares_by_retention_rise": {"via": "run_argument"},
    "renewal_rate_bills_the_shared_rise": {"via": "run_argument"},
    "renewal_belief_by_ending_term": {"via": "run_argument"},
    "retention_weighs_save_odds": {"via": "run_argument"},
    "retention_save_rate_learned_against_holdout": {"via": "run_argument"},
    "retention_holdout_drawn_blind_before_treatment": {"via": "run_argument"},
    "retention_offers_on_the_save_rate_lower_bound": {"via": "run_argument"},
    "retention_skips_the_belief_threshold_when_save_odds_weigh": {"via": "run_argument"},
    "retention_save_odds_split_by_side_of_the_published_default": {"via": "run_argument"},
    "retention_cutoff_reads_the_calibrated_belief": {"via": "run_argument"},
    "retention_cut_at_the_flips": {"via": "run_argument"},
    "next_best_action_decides_per_household": {"via": "run_argument"},
    "next_best_action_decides_at_renewal": {"via": "run_argument"},
    "save_offer_decides_per_household": {"via": "run_argument"},
    "dd_review_offsets_dual_fuel_legs": {"via": "run_argument"},
    "save_offer_sizing": {"via": "run_argument"},
    "use_var_hedge_decision": {"via": "run_argument"},
    # Threaded correctly already: run_phase2b.py calls
    # framing_type_for(policy, ...) with its own parameter. Declared active_scope
    # anyway would be a lie; declared run_argument, it is covered by the
    # no-pinned-resolution scan, which is what would catch a regression to
    # framing_type_for(CURRENT_POLICY, ...) -- the finding's named sibling risk.
    "framing_mode": {"via": "run_argument"},
    # The finding's subject. Resolved per bill from inside the settlement path,
    # which has no policy argument and must not gain one.
    "tone_mode": {
        "via": "active_scope",
        "probe": lambda: collections_tone_for("C0001", "2023-01-31"),
    },
    # THE VALUE CYCLE'S ONE VARIABLE (2026-08-26). Resolved from inside
    # `company/pricing/renewal_rate_chain.decide_renewal_rate`, which is a WALL
    # DOOR and must not gain a policy argument: its own docstring argues that
    # what crosses is "a plain value, the supplier's own settled records, or the
    # supplier's own realised margin history", and a company decision object is
    # none of those. So it is the second `active_scope` field, for the same
    # reason as the first -- the consumer cannot be handed one.
    #
    # THE PROBE IS THE REAL DOOR, not a stub. It drives `decide_renewal_rate`
    # itself with an account whose own settled book is inside the arm's
    # observation window, so under `flat_rules` it returns the struck rate
    # untouched and under `value_based` it returns a different one. A probe that
    # read the field back off the policy would be the tautology R15 names: it
    # would pass against a chain that ignored the scope entirely.
    "renewal_margin_arm": {
        "via": "active_scope",
        "probe": lambda: _renewal_rate_under_the_active_arm(),
        # The witnessing pair. NAIVE_POLICY prices flat too -- the last-generation company had
        # no per-customer view either -- so CURRENT vs NAIVE cannot witness this field at all.
        # VALUE_ARM_POLICY is CURRENT with this one field changed, which is exactly the pair the
        # realised A/B runs.
        "arms": (CURRENT_POLICY, VALUE_ARM_POLICY),
    },
    # THE PRICE LADDER'S RUNG (2026-08-27). Resolved from `active_policy()` at the SAME site as
    # `renewal_margin_arm` above and for the same reason -- the rate chain is a wall door and must
    # not gain a policy argument -- so it is the third `active_scope` field and needs the same
    # behavioural probe.
    #
    # THE WITNESSING PAIR IS THE ARM AGAINST ITSELF AT RUNG ZERO. CURRENT vs VALUE_ARM cannot
    # witness this field: the multiplier only reaches a decision on the `value_based` arm, so
    # under `flat_rules` any two multipliers agree and the probe would hit the vacuity guard. At
    # `k=0.0` the delivered margin is `flat + 0 x (chosen - flat)` -- the flat rule exactly -- so
    # the pair produces two genuinely different rates through the one door that resolves it.
    "renewal_margin_ladder_multiplier": {
        "via": "active_scope",
        "probe": lambda: _renewal_rate_under_the_active_arm(),
        "arms": (VALUE_ARM_POLICY, _LADDER_NULL_RUNG_POLICY),
    },
    # THE FLAT-AT-LEVEL ARM'S LEVEL. Reached exactly like the two fields above -- resolved from
    # `active_policy()` inside `company/pricing/renewal_rate_chain.py`, because the rate chain is
    # a wall door and must not gain a policy argument -- so it is the fourth `active_scope` field
    # and takes the same behavioural probe. Declared 2026-08-28: the field landed with its arm and
    # its tests and WITHOUT a row here, so this completeness control was the thing that noticed.
    "renewal_margin_flat_level_gbp_per_mwh": {
        "via": "active_scope",
        "probe": lambda: _renewal_rate_under_the_active_arm(),
        "arms": (_FLAT_AT_LEVEL_LOW, _FLAT_AT_LEVEL_HIGH),
    },
    # WHERE THE VALUE ARM'S BAD-DEBT BELIEF COMES FROM (2026-10-03). Resolved from `active_policy()`
    # in the rate chain beside the arm, for the arm's reason. The witnessing pair is the value arm
    # with and without the book's rate: the run hands the chain the same number either way, and
    # only the policy decides whether the price reads it.
    "renewal_default_belief": {
        "via": "active_scope",
        "probe": lambda: _renewal_rate_under_the_active_arm(default_belief_rate=0.30),
        "arms": (_SEGMENT_TABLE_POLICY, _OWN_BOOK_POLICY),
    },
    # B8 (2026-10-03): price with the price response learned from the company's own renewals.
    # Resolved from `active_policy()` inside `discovered_price_sensitivity.learned_correction`,
    # which `enriched_churn_estimate` reaches, for the reason the arm fields above are: the rate
    # chain is a wall door and gains no policy argument. Probed on the churn belief itself,
    # against a ledger that holds evidence, because with an empty ledger both arms agree.
    "learn_price_response": {
        "via": "active_scope",
        "probe": lambda: _churn_belief_against_learned_evidence(),
        "arms": (VALUE_ARM_POLICY, VALUE_ARM_LEARNED_POLICY),
    },
    # PB5 (2026-12-02): the same learned correction keyed per pound of move. Probed on the same
    # belief at 2,700 kWh, where the size scale is 1.08, so the two keyings must disagree.
    "learn_price_response_in_pounds": {
        "via": "active_scope",
        "probe": lambda: _churn_belief_against_learned_evidence(),
        "arms": (VALUE_ARM_LEARNED_IN_PERCENT_POLICY, VALUE_ARM_LEARNED_POLICY),
    },
    # (2026-10-03) A stayer pays at most its default. Resolved from `active_policy()` in the rate
    # chain beside the arm. DOMESTIC, because only a domestic renewal has a published default; a
    # struck rate well under it so the value arm, left alone, prices above it.
    "renewal_stayer_pays_at_most_default": {
        "via": "active_scope",
        "probe": lambda: _renewal_rate_under_the_active_arm(is_domestic=True, struck=140.0),
        "arms": (VALUE_ARM_POLICY, VALUE_ARM_CAPPED_POLICY),
    },
    # EP1 (2026-11-24): the value arm discounts at the rate in force on the term's start. Resolved
    # from `active_policy()` in the rate chain beside the arm. Probed on a 2024 term, after Ofgem's
    # 12.3% took effect, because before 1 Oct 2023 both arms discount at 0.10 and must agree.
    # Probed on the arm's believed value: see `_believed_value_under_the_active_arm`.
    # P1 (2026-12-07): the churn belief reads the offer against the published cheapest fix.
    # Resolved from `active_policy()` in the rate chain beside the arm. Domestic 2021 (gap 0.17 to
    # 0.25), so the two references disagree; probed on the belief at the arm's own offer.
    "renewal_belief_against_cheapest_fix": {
        "via": "active_scope",
        "probe": lambda: _believed_p_retain_under_the_active_arm(),
        "arms": (VALUE_ARM_POLICY, dataclasses.replace(
            VALUE_ARM_POLICY, name="value_arm_cheapest_fix",
            renewal_belief_against_cheapest_fix=True)),
    },
    # P2 (2026-12-07): B8's slope applied about its window's mean exposure. Resolved from
    # `active_policy()` in `applied_correction`; probed on the learned belief over a window whose
    # mean exposure is 0.15, so through zero and centred disagree by delta x 0.15.
    "renewal_belief_slope_centred": {
        "via": "active_scope",
        "probe": lambda: _churn_belief_against_learned_evidence(),
        "arms": (VALUE_ARM_LEARNED_POLICY, dataclasses.replace(
            VALUE_ARM_LEARNED_POLICY, name="value_arm_learned_centred",
            renewal_belief_slope_centred=True)),
    },
    # P3 (2026-12-11): the renewal belief's learners read only closed years in the current
    # regime. Probed on a 2020 belief whose only slope evidence is 2018's, before the cap: pooled,
    # the slope corrects the belief; windowed, the 2019 regime has no closed year and it does not.
    "renewal_belief_regime_window": {
        "via": "active_scope",
        "probe": lambda: _churn_belief_against_learned_evidence(evidence_year=2018),
        "arms": (VALUE_ARM_LEARNED_POLICY, dataclasses.replace(
            VALUE_ARM_LEARNED_POLICY, name="value_arm_learned_windowed",
            renewal_belief_regime_window=True)),
    },
    # Q4 (2026-12-11): B8's own move against the household's own method's default. Resolved from
    # `active_policy()` in `slope_reference_rate`; probed on a 2021 prepayment offer, whose column
    # sits below the published (DD) level.
    "renewal_belief_own_payment_method": {
        "via": "active_scope",
        "probe": lambda: __import__(
            "company.pricing.discovered_price_sensitivity", fromlist=["x"]
        ).own_move_against_default(190.0, "electricity", "2021-06-01", "prepayment"),
        "arms": (VALUE_ARM_LEARNED_POLICY, dataclasses.replace(
            VALUE_ARM_LEARNED_POLICY, name="value_arm_learned_own_method",
            renewal_belief_own_payment_method=True)),
    },
    # B14 (2026-12-12): B8's own move against the market's published cheapest fix. Resolved from
    # `active_policy()` in `slope_reference_rate`; probed on a 2021 offer, a quarter whose
    # published best-deal gap is positive.
    "renewal_belief_slope_against_cheapest_fix": {
        "via": "active_scope",
        "probe": lambda: __import__(
            "company.pricing.discovered_price_sensitivity", fromlist=["x"]
        ).own_move_against_default(190.0, "electricity", "2021-06-01"),
        "arms": (VALUE_ARM_LEARNED_POLICY, dataclasses.replace(
            VALUE_ARM_LEARNED_POLICY, name="value_arm_learned_slope_cheapest_fix",
            renewal_belief_slope_against_cheapest_fix=True)),
    },
    "renewal_discount_rate_dated": {
        "via": "active_scope",
        "probe": lambda: _believed_value_under_the_active_arm(),
        "arms": (VALUE_ARM_POLICY, dataclasses.replace(
            VALUE_ARM_POLICY, name="value_arm_dated_rate", renewal_discount_rate_dated=True)),
    },
}


def _churn_belief_against_learned_evidence(evidence_year: int = 2019) -> float:
    """One renewal's churn belief, made with a run ledger that has learned a steeper response."""
    from company.crm.competitive_pressure import CompetitivePressureLedger, pressure_ledger_scope
    from company.crm.enriched_churn_estimate import enriched_churn_estimate
    ledger = CompetitivePressureLedger()
    ledger.arm_loss_reporting()
    for i, (move, left) in enumerate([(0.4, True)] * 10 + [(-0.1, False)] * 10):
        ledger.observe_price_response(evidence_year, "direct_debit", "electricity", f"P{i}", move,
                                      0.2)
        if left:
            ledger.observe_competitive_loss(evidence_year, payment_method="direct_debit",
                                            account_id=f"P{i}")
    with pressure_ledger_scope(ledger):
        return enriched_churn_estimate(
            250.0, 300.0, 3.0, 2700.0, renewal_year=2020, payment_method="direct_debit",
            published_default_rate_gbp_per_mwh=260.0)


def _renewal_rate_under_the_active_arm(default_belief_rate: float | None = None,
                                       is_domestic: bool = False,
                                       struck: float = 200.0) -> float | None:
    return _renewal_chain_under_the_active_arm(
        default_belief_rate, is_domestic, struck).unit_rate_gbp_per_mwh


def _believed_value_under_the_active_arm() -> float:
    """The arm's believed expected value on a 2024 renewal, as the chain records it.

    THE VALUE, NOT THE RATE, on purpose. On this SME account a departure costs nothing and no
    carrying cost is counted, so the discount rate scales the whole objective and the chosen
    margin cannot move (74.0 at both 0.10 and 0.123; the value moves from 60.52 to 59.28). The
    rate moves the price only where an undiscounted term sits beside the annuity.
    """
    entries = _renewal_chain_under_the_active_arm(term_year=2024).value_arm_entries
    assert entries, "the arm priced nothing, so this probe cannot witness the rate"
    return entries[-1]["believed_expected_value_gbp"]


def _believed_p_retain_under_the_active_arm() -> float:
    """The arm's believed P(stay) at its own offer on a domestic 2021 renewal."""
    entries = _renewal_chain_under_the_active_arm(
        is_domestic=True, struck=140.0, term_year=2021).value_arm_entries
    assert entries, "the arm priced nothing, so this probe cannot witness the belief"
    return entries[-1]["believed_p_retain"]


def _renewal_chain_under_the_active_arm(default_belief_rate: float | None = None,
                                        is_domestic: bool = False,
                                        struck: float = 200.0,
                                        term_year: int = 2021):
    """Drive the renewal rate chain on one account and return the rate it decided.

    Deliberately an SME account (`is_domestic=False`) so the domestic price cap -- writer 4, the
    only writer that can move a rate DOWN -- cannot clamp the two arms back onto the same number
    and make this probe report agreement where there is none.
    """
    from company.pricing.renewal_rate_chain import decide_renewal_rate

    settled = [
        {
            "customer_id": "C0001",
            "commodity": "electricity",
            "settlement_date": f"{term_year - 1}-{m:02d}-15",
            "term_start": f"{term_year - 1}-01-01",
            "consumption_kwh": 250.0,
            "revenue_gbp": 45.0,
            "net_margin_gbp": 1.0,
            "margin_gbp": 5.0,
            "settlement_periods_folded": 48,
        }
        for m in range(1, 13)
    ]
    return decide_renewal_rate(
        customer_id="C0001",
        billing_account="C0001",
        commodity="electricity",
        term_start=f"{term_year}-01-01",
        tariff_type="fixed",
        term_index=2,
        struck_unit_rate_gbp_per_mwh=struck,
        portfolio_margin_rates=[],
        prior_term_margin_gbp=None,
        prior_term_revenue_gbp=0.0,
        is_domestic=is_domestic,
        settled_records=settled,
        customer={"metering": "NHH", "smart_meter": False},
        default_belief_rate=default_belief_rate,
    )


def _production_files() -> list[Path]:
    files: list[Path] = []
    for d in PRODUCTION_DIRS:
        root = PROJECT_DIR / d
        if root.is_dir():
            files.extend(p for p in root.rglob("*.py") if "__pycache__" not in p.parts)
    return files


def _pinned_resolutions(
    files: list[Path], fields: set[str], root: Path = PROJECT_DIR
) -> list[str]:
    """Every place a production module resolves a policy field from a constant.

    Two shapes, because the original defect was the second one and an
    attribute-only scan would have missed it entirely:
      (a) `CURRENT_POLICY.<field>`      — read the field off the live constant
      (b) `tone_for(CURRENT_POLICY, …)` — hand the constant to a resolver

    `root` is a parameter solely so the mutation tests can point the SAME matcher
    at a synthetic tree. A second copy of this walker would prove that a copy of
    the control can fail and say nothing about the control (feedback: a harness's
    convenience chose the control's subject).
    """
    hits: list[str] = []
    for path in files:
        rel = path.relative_to(root).as_posix()
        try:
            # Parsing the whole production tree surfaces every source file's
            # SyntaxWarnings (e.g. an invalid escape in a docstring) as noise in
            # THIS test's output. Linting escapes is not this control's subject, and
            # a control that spams unrelated warnings gets its real message ignored.
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                tree = ast.parse(path.read_text(encoding="utf-8"))
        except SyntaxError:  # pragma: no cover - a syntax error is another test's job
            continue
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.Attribute)
                and isinstance(node.value, ast.Name)
                and node.value.id in PINNED_CONSTANTS
                and node.attr in fields
            ):
                hits.append(f"{rel}:{node.lineno} reads {node.value.id}.{node.attr}")
            if isinstance(node, ast.Call):
                fname = (
                    node.func.attr
                    if isinstance(node.func, ast.Attribute)
                    else getattr(node.func, "id", None)
                )
                if fname in FIELD_RESOLVERS:
                    for arg in node.args:
                        if isinstance(arg, ast.Name) and arg.id in PINNED_CONSTANTS:
                            hits.append(
                                f"{rel}:{node.lineno} passes {arg.id} to {fname}()"
                            )
    return hits


# ---------------------------------------------------------------------------
# 1. Completeness — a new field cannot arrive undeclared.
# ---------------------------------------------------------------------------

def test_every_policy_field_declares_how_it_reaches_its_consumer():
    """The R10 half. `tone_mode` was added in 2026-07-10 and nothing asked how the
    counterfactual arm would switch it; the answer turned out to be "it doesn't",
    and that went unnoticed for a month. A field added from now on reds this until
    someone answers the question."""
    declared = set(FIELD_CONSUMPTION)
    actual = {f.name for f in dataclasses.fields(DecisionPolicy)}
    assert declared == actual, (
        f"undeclared policy fields: {sorted(actual - declared)}; "
        f"declared-but-gone: {sorted(declared - actual)} — every DecisionPolicy field "
        f"must state whether a counterfactual run switches it via the run argument or "
        f"via the active policy scope"
    )


# ---------------------------------------------------------------------------
# 2. No pinned resolution — the class, as a repo property.
# ---------------------------------------------------------------------------

def test_no_production_module_resolves_a_policy_field_from_a_pinned_constant():
    """The defect shape itself. Before the fix this named
    `company/interfaces/collections_communication.py` passing CURRENT_POLICY to
    tone_for(); it now names nothing, and would name any module that reacquired the
    pin — including for `framing_mode`, the sibling the finding flagged and did not
    check."""
    fields = {f.name for f in dataclasses.fields(DecisionPolicy)}
    hits = _pinned_resolutions(_production_files(), fields)
    assert not hits, (
        "policy fields resolved from a module-level constant instead of the run's "
        "policy — a counterfactual arm will not switch these:\n  "
        + "\n  ".join(hits)
    )


def test_the_scan_has_a_population_to_scan():
    """VACUITY GUARD. The test above passes trivially if the file walk returns
    nothing — a moved directory, a renamed tree, a `rglob` typo. Assert the
    population is real and contains the module the finding was about."""
    files = _production_files()
    assert len(files) > 100, f"production scan found only {len(files)} files"
    rels = {p.relative_to(PROJECT_DIR).as_posix() for p in files}
    assert "company/interfaces/collections_communication.py" in rels
    assert "simulation/arrears_engine.py" in rels


# ---------------------------------------------------------------------------
# 3. Behavioural probes — the active-scope fields really do switch.
# ---------------------------------------------------------------------------

ACTIVE_SCOPE_FIELDS = [f for f, d in FIELD_CONSUMPTION.items() if d["via"] == "active_scope"]


@pytest.mark.parametrize("field", ACTIVE_SCOPE_FIELDS)
def test_an_active_scope_field_switches_with_the_run(field):
    """Reach the field the way the settlement path reaches it, once per arm, and
    require the answers to differ. This is the assertion that was false for a month:
    under NAIVE_POLICY the letters must be uniformly firm, because that is what the
    policy the arm claims to be running says."""
    probe = FIELD_CONSUMPTION[field]["probe"]
    # WHICH TWO POLICIES WITNESS THIS FIELD IS THE FIELD'S OWN PROPERTY (2026-08-26). This test
    # used to hardcode CURRENT vs NAIVE, which was true of the only active-scope field there
    # was. `renewal_margin_arm` is `flat_rules` in BOTH of those -- the naive company priced
    # flat too -- so a hardcoded pair would have hit the vacuity guard below and forced either a
    # skip or a dishonest edit to NAIVE_POLICY. A field declares its own witnessing pair; the
    # default stays CURRENT/NAIVE, so nothing else moved.
    left, right = FIELD_CONSUMPTION[field].get("arms", (CURRENT_POLICY, NAIVE_POLICY))
    with policy_scope(left):
        under_left = probe()
    with policy_scope(right):
        under_right = probe()
    assert getattr(left, field) != getattr(right, field), (
        f"the two policies agree on {field}, so this probe cannot witness a pin"
    )
    assert under_left != under_right, (
        f"{field} resolved identically in both arms ({under_left!r}) — the {right.name} arm "
        f"is running the {left.name} policy's {field}"
    )


def test_the_naive_arm_letters_are_uniformly_firm():
    """The finding's concrete claim, inverted into an assertion. CURRENT_POLICY's
    tone_mode is 'ab_test' (a sha256 cohort split); NAIVE_POLICY's is 'firm_toned'.
    A spread of customers and periods must therefore collapse to one tone under the
    naive scope and cover both under the current one."""
    sample = [
        ("C0001", "2023-01-31"), ("C0001", "2023-02-28"), ("C0042", "2023-06-30"),
        ("C0777", "2024-11-30"), ("C1234", "2022-03-31"), ("C9999", "2025-09-30"),
    ]
    with policy_scope(NAIVE_POLICY):
        naive_tones = {collections_tone_for(c, p) for c, p in sample}
    with policy_scope(CURRENT_POLICY):
        current_tones = {collections_tone_for(c, p) for c, p in sample}
    assert naive_tones == {"firm_toned"}, f"naive arm split its letters: {naive_tones}"
    assert current_tones == {"empathetic_toned", "firm_toned"}, (
        f"sample does not cover both current-arm cohorts ({current_tones}), so the "
        f"assertion above proves less than it appears to"
    )


def test_a_run_argument_resolver_honours_the_policy_it_was_handed():
    """The `run_argument` counterpart to the probe above, and the assertion that makes
    this file's claim about `framing_mode` a CHECK rather than a narration.

    The finding named `framing_mode` as "a live candidate for the identical bug, not
    checked here". It turned out clean — `run_phase2b.py:1353` threads its own
    parameter — but "clean" resting on a reading of one line is worth one assertion:
    a resolver that ignored its argument and read the live constant internally would
    pass the AST scan (no constant is named at the CALL site) and be invisible to the
    active-scope probe (`framing_mode` is not resolved that way). This is the third
    angle that covers that gap."""
    for cid, date in [("C0001", "2023-01-31"), ("C9999", "2025-09-30")]:
        assert framing_type_for(NAIVE_POLICY, cid, date) == "gain_framed", (
            "framing_type_for ignored the policy it was handed — NAIVE_POLICY's "
            "framing_mode is the fixed value 'gain_framed', not an A/B split"
        )
    under_current = {
        framing_type_for(CURRENT_POLICY, cid, d)
        for cid in ("C0001", "C0042", "C0777", "C1234", "C9999")
        for d in ("2023-01-31", "2024-06-30")
    }
    assert under_current == {"loss_framed", "gain_framed"}, (
        f"CURRENT_POLICY's ab_test split collapsed onto {under_current}, so the naive "
        f"assertion above proves less than it appears to"
    )


def test_outside_any_scope_the_live_policy_still_governs():
    """The fix must not move an ordinary run. Every caller that does not enter a
    scope — which is all of them except the frozen baseline — sees CURRENT_POLICY,
    so the B5 cut's byte-for-byte identity claim survives this change."""
    assert active_policy() is CURRENT_POLICY
    from company.policy.decision_policy import tone_for
    for cid, pe in [("C0001", "2023-01-31"), ("C9999", "2025-09-30")]:
        assert collections_tone_for(cid, pe) == tone_for(CURRENT_POLICY, cid, pe)


def test_a_scope_does_not_leak_past_its_block():
    """Why `policy_scope` is a context manager and not a setter. An arm that leaked
    would make the NEXT run — or the next test — a chimera, which is the same defect
    one level out."""
    with policy_scope(NAIVE_POLICY):
        assert active_policy() is NAIVE_POLICY
    assert active_policy() is CURRENT_POLICY

    with pytest.raises(RuntimeError):
        with policy_scope(NAIVE_POLICY):
            raise RuntimeError("arm failed")
    assert active_policy() is CURRENT_POLICY, "a failed arm leaked its policy"


# ---------------------------------------------------------------------------
# 4. R15 — each control above, proven to fire on its own named defect.
# ---------------------------------------------------------------------------

def test_mutation_restoring_the_pin_reds_the_scan(tmp_path):
    """PERFORM the original defect — a module resolving tone via
    `tone_for(CURRENT_POLICY, ...)` — and prove the scan names it. Written against a
    synthetic file so the mutation cannot leave the real seam edited if this test
    dies mid-run (feedback: mutation restore wipes edit)."""
    victim = tmp_path / "company" / "interfaces"
    victim.mkdir(parents=True)
    (victim / "pinned_seam.py").write_text(
        "from company.policy.decision_policy import CURRENT_POLICY, tone_for\n"
        "def collections_tone_for(customer_id, period_end):\n"
        "    return tone_for(CURRENT_POLICY, customer_id, period_end)\n",
        encoding="utf-8",
    )
    files = list(victim.glob("*.py"))
    hits = _pinned_resolutions(files, {"tone_mode"}, root=tmp_path)
    assert hits, "the scan does not fire on tone_for(CURRENT_POLICY, ...)"
    assert "passes CURRENT_POLICY to tone_for()" in hits[0]


def test_mutation_a_field_read_off_the_constant_reds_the_scan(tmp_path):
    """The other shape: `CURRENT_POLICY.framing_mode` read directly. An
    attribute-blind scan would pass here, so this proves shape (a) is live too."""
    (tmp_path / "consumer.py").write_text(
        "from company.policy.decision_policy import CURRENT_POLICY\n"
        "def choose():\n"
        "    return CURRENT_POLICY.framing_mode\n",
        encoding="utf-8",
    )
    hits = _pinned_resolutions(
        [tmp_path / "consumer.py"], {"framing_mode"}, root=tmp_path
    )
    assert hits, "the scan does not fire on CURRENT_POLICY.framing_mode"
    assert "reads CURRENT_POLICY.framing_mode" in hits[0]


def test_mutation_an_undeclared_field_reds_the_completeness_check():
    """PERFORM the `tone_mode` history: a field arrives on the dataclass and nobody
    declares how a counterfactual arm switches it."""
    actual = {f.name for f in dataclasses.fields(DecisionPolicy)} | {"discount_ceiling"}
    declared = set(FIELD_CONSUMPTION)
    assert declared != actual, (
        "the completeness check cannot fail: an undeclared field compared equal to "
        "the declared set"
    )
    assert sorted(actual - declared) == ["discount_ceiling"]


def test_mutation_a_pinned_seam_reds_the_behavioural_probe(monkeypatch):
    """The scan is static; this is the runtime half. Re-pin the seam's resolver to
    the live policy and prove the per-field probe fires. Together they cover a pin
    the AST cannot see (one built at runtime) and one the runtime cannot see (a pin
    on a path this test's sample never reaches)."""
    import company.interfaces.collections_communication as seam

    monkeypatch.setattr(seam, "active_policy", lambda: CURRENT_POLICY)
    with policy_scope(NAIVE_POLICY):
        under_naive = seam.collections_tone_for("C0001", "2023-01-31")
    with policy_scope(CURRENT_POLICY):
        under_current = seam.collections_tone_for("C0001", "2023-01-31")
    assert under_naive == under_current, (
        "the behavioural probe cannot fail: with the seam pinned to the live policy "
        "the two arms still disagreed"
    )

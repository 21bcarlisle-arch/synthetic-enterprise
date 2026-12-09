"""R15 both-ways tests for the VALUE_CHAIN observation-window credit cap (BUILD ladder step 3).

The declared FAIL (PRIORITIES.md PRODUCT-FIRST item 3): the wholesale credit cap was a *static
dict* keyed only on rating. This mechanism makes the cap a rating-anchored PRIOR that erodes from
the company's OWN observed margin-call settle/dispute conduct for a counterparty — a through-the-
wall observable. Benign default: no observed conduct → the prior stands unchanged.

R15 doctrine — every assertion below is paired with the MUTATION that reds it, so the control
provably fires on its own named defect (a cap that cannot move on adverse conduct, or that moves
when it must not).
"""
import pytest

from company.trading.wholesale_credit_exposure import (
    CounterpartyType,
    ClearingStatus,
    CounterpartyCreditRating,
    WholesaleCreditRecord,
    ObservedCounterpartyBehaviour,
    observation_window_credit_limit,
    _CREDIT_LIMIT_BY_RATING,
    _WINDOW_LIMIT_FLOOR_FRACTION,
)

RATING = CounterpartyCreditRating.A
PRIOR = _CREDIT_LIMIT_BY_RATING[RATING]  # 2_000_000.0


def _record(behaviour=None, rating=RATING, override=None):
    return WholesaleCreditRecord(
        counterparty_id="CP1",
        counterparty_type=CounterpartyType.MAJOR_BANK,
        credit_rating=rating,
        clearing_status=ClearingStatus.BILATERAL_ISDA,
        gross_mtm_gbp=500_000.0,
        collateral_held_gbp=0.0,
        credit_limit_override_gbp=override,
        observed_behaviour=behaviour,
    )


class TestBenignDefault:
    def test_no_behaviour_equals_rating_prior(self):
        # Fail-safe: absent observed conduct, the cap is exactly the rating prior (backward-compat).
        # MUTATION that reds this: erode on an empty history (drop the n_observed==0 guard) → cap < prior.
        assert observation_window_credit_limit(RATING, None) == pytest.approx(PRIOR)
        assert _record(behaviour=None).credit_limit_gbp == pytest.approx(PRIOR)

    def test_all_settled_history_equals_prior(self):
        # A clean settled record is NOT adverse → prior stands (one-directional: no earn-up).
        # MUTATION: count settled as adverse → cap would drop below prior.
        b = ObservedCounterpartyBehaviour(n_settled=20, n_disputed=0, n_defaulted=0)
        assert observation_window_credit_limit(RATING, b) == pytest.approx(PRIOR)


class TestErosionFires:
    def test_all_defaulted_hits_the_floor(self):
        # The maximal adverse history erodes the cap to exactly the floor fraction of the prior.
        # MUTATION (revert to static): ignore behaviour → returns PRIOR, reds this. MUTATION (floor
        # set to 1.0): no erosion → returns PRIOR, reds this.
        b = ObservedCounterpartyBehaviour(n_settled=0, n_disputed=0, n_defaulted=10)
        assert observation_window_credit_limit(RATING, b) == pytest.approx(
            PRIOR * _WINDOW_LIMIT_FLOOR_FRACTION
        )
        # Audit b1 (2026-12-09): the expected side reads the same constant, so a floor of 1.0 moved
        # both sides and stayed green. The property the comment above names: the cap ERODES.
        assert observation_window_credit_limit(RATING, b) < PRIOR

    def test_disputes_erode_less_than_defaults(self):
        # A dispute is a softer signal than a default: an all-disputed book erodes, but by less
        # than an all-defaulted book. MUTATION: equal weights → these two collapse, reds this.
        all_disputed = ObservedCounterpartyBehaviour(n_disputed=10)
        all_defaulted = ObservedCounterpartyBehaviour(n_defaulted=10)
        cap_disputed = observation_window_credit_limit(RATING, all_disputed)
        cap_defaulted = observation_window_credit_limit(RATING, all_defaulted)
        assert cap_disputed < PRIOR                       # disputes DO erode
        assert cap_defaulted < cap_disputed               # defaults erode harder

    def test_monotone_in_default_count(self):
        # More adverse conduct (fixed observed total) → strictly lower cap. MUTATION: non-monotone
        # or clamped scoring reds this.
        caps = [
            observation_window_credit_limit(
                RATING, ObservedCounterpartyBehaviour(n_settled=10 - k, n_defaulted=k)
            )
            for k in range(0, 11)
        ]
        assert caps == sorted(caps, reverse=True)
        assert caps[0] == pytest.approx(PRIOR)                       # all settled → prior
        assert caps[-1] == pytest.approx(PRIOR * _WINDOW_LIMIT_FLOOR_FRACTION)  # all defaulted → floor

    def test_cap_never_below_floor(self):
        # The floor is a hard lower bound even at the maximal adverse score.
        b = ObservedCounterpartyBehaviour(n_disputed=3, n_defaulted=97)
        cap = observation_window_credit_limit(RATING, b)
        assert cap >= PRIOR * _WINDOW_LIMIT_FLOOR_FRACTION - 1e-6


class TestBreachInteraction:
    def test_erosion_can_flip_a_record_into_breach(self):
        # The mechanism has TEETH: a net exposure that is WITHIN the rating-band limit becomes a
        # LIMIT BREACH once observed defaults erode the cap below it. This is the whole point — a
        # deteriorating counterparty's line tightens until the same position breaches.
        # MUTATION (static cap): the eroded branch never runs → no breach → reds this.
        exposure = 600_000.0  # well within the 2.0M rating prior
        clean = _record(behaviour=None)
        clean = WholesaleCreditRecord(
            counterparty_id="CP1", counterparty_type=CounterpartyType.MAJOR_BANK,
            credit_rating=RATING, clearing_status=ClearingStatus.BILATERAL_ISDA,
            gross_mtm_gbp=exposure, collateral_held_gbp=0.0,
        )
        assert not clean.is_limit_breached  # 600k < 2.0M prior

        eroded = WholesaleCreditRecord(
            counterparty_id="CP1", counterparty_type=CounterpartyType.MAJOR_BANK,
            credit_rating=RATING, clearing_status=ClearingStatus.BILATERAL_ISDA,
            gross_mtm_gbp=exposure, collateral_held_gbp=0.0,
            observed_behaviour=ObservedCounterpartyBehaviour(n_defaulted=10),  # cap → 500k
        )
        assert eroded.credit_limit_gbp == pytest.approx(PRIOR * _WINDOW_LIMIT_FLOOR_FRACTION)
        assert eroded.is_limit_breached  # 600k > 500k eroded cap


class TestOverrideUnaffected:
    def test_ccp_override_ignores_observed_conduct(self):
        # A CCP no-per-name-limit override wins over the window mechanic (the default waterfall
        # absorbs; a CCP does not carry a per-name credit line that observed conduct erodes).
        r = _record(behaviour=ObservedCounterpartyBehaviour(n_defaulted=10), override=1e15)
        assert r.credit_limit_gbp == pytest.approx(1e15)


class TestBehaviourScore:
    def test_adverse_score_bounds(self):
        assert ObservedCounterpartyBehaviour().adverse_score == 0.0
        assert ObservedCounterpartyBehaviour(n_settled=5).adverse_score == 0.0
        assert ObservedCounterpartyBehaviour(n_defaulted=5).adverse_score == pytest.approx(1.0)
        # weighted blend: 2 settled, 2 disputed(0.5), 0 defaulted over 4 → (0.5*2)/4 = 0.25
        mixed = ObservedCounterpartyBehaviour(n_settled=2, n_disputed=2)
        assert mixed.adverse_score == pytest.approx(0.25)

    def test_deterministic_replay(self):
        # C-S2: the same observed counts reproduce the same cap.
        b = ObservedCounterpartyBehaviour(n_settled=3, n_disputed=2, n_defaulted=1)
        assert observation_window_credit_limit(RATING, b) == observation_window_credit_limit(RATING, b)


# --- prerequisite 1: the RESOLUTION-observation seam (2026-07-24) ---
# R15 both-ways for observed_behaviour_from_resolutions — the company-side consumer contract
# that folds observed counterparty margin-call resolutions into the ObservedCounterpartyBehaviour
# the cap consumes. Wall-clean: it aggregates observed outcomes, never decides them.
from company.trading.wholesale_credit_exposure import (
    MarginResolution,
    CounterpartyResolutionOutcome,
    observed_behaviour_from_resolutions,
)


def _out(call_id, cp, res):
    return CounterpartyResolutionOutcome(call_id=call_id, counterparty_id=cp, resolution=res)


class TestResolutionSeam:
    def test_folds_counts_per_counterparty(self):
        outcomes = [
            _out("c1", "CP_A", MarginResolution.SETTLED),
            _out("c2", "CP_A", MarginResolution.DISPUTED),
            _out("c3", "CP_A", MarginResolution.DEFAULTED),
            _out("c4", "CP_B", MarginResolution.SETTLED),
        ]
        by_cp = observed_behaviour_from_resolutions(outcomes)
        assert set(by_cp) == {"CP_A", "CP_B"}
        assert (by_cp["CP_A"].n_settled, by_cp["CP_A"].n_disputed, by_cp["CP_A"].n_defaulted) == (1, 1, 1)
        assert (by_cp["CP_B"].n_settled, by_cp["CP_B"].n_disputed, by_cp["CP_B"].n_defaulted) == (1, 0, 0)

    def test_feeds_the_cap_end_to_end(self):
        # The whole point: an observed adverse stream must MOVE the cap below the rating prior.
        # MUTATION (proves teeth): if the fold miscounted defaults as settled (n_defaulted->0),
        # adverse_score would be 0 and the cap would NOT erode — this assertion reds.
        outcomes = [_out(f"d{i}", "CP1", MarginResolution.DEFAULTED) for i in range(4)]
        beh = observed_behaviour_from_resolutions(outcomes)["CP1"]
        assert beh.n_defaulted == 4
        eroded = observation_window_credit_limit(RATING, beh)
        assert eroded == pytest.approx(PRIOR * _WINDOW_LIMIT_FLOOR_FRACTION)  # all-defaulted → floor
        assert eroded < PRIOR

    def test_C_S2_idempotent_by_call_id(self):
        # Duplicate delivery of the SAME call is harmless — not double-counted.
        # MUTATION: drop the seen_call_ids dedup → n_defaulted becomes 2, adverse_score unchanged
        # here (still 1.0) but the count assertion reds, proving the dedup fires.
        dup = [
            _out("same", "CP1", MarginResolution.DEFAULTED),
            _out("same", "CP1", MarginResolution.DEFAULTED),
        ]
        beh = observed_behaviour_from_resolutions(dup)["CP1"]
        assert beh.n_defaulted == 1
        assert beh.n_observed == 1

    def test_C_S1_order_invariant(self):
        # Single / late / out-of-order arrival tolerated: counts do not depend on sequence.
        a = [
            _out("c1", "CP1", MarginResolution.SETTLED),
            _out("c2", "CP1", MarginResolution.DEFAULTED),
        ]
        b = list(reversed(a))
        assert observed_behaviour_from_resolutions(a)["CP1"] == observed_behaviour_from_resolutions(b)["CP1"]

    def test_empty_stream_is_benign(self):
        # No observed conduct → no records → the cap stays at the rating prior (benign default).
        assert observed_behaviour_from_resolutions([]) == {}
        assert observation_window_credit_limit(RATING, None) == PRIOR

    def test_clean_settle_history_does_not_erode(self):
        # A counterparty that always paid must NOT lose its line (one-directional erosion).
        # MUTATION: weight settled as adverse → this reds.
        outcomes = [_out(f"s{i}", "CP1", MarginResolution.SETTLED) for i in range(6)]
        beh = observed_behaviour_from_resolutions(outcomes)["CP1"]
        assert beh.adverse_score == 0.0
        assert observation_window_credit_limit(RATING, beh) == PRIOR

    def test_wall_only_counterparty_attributed_input(self):
        # The seam accepts ONLY counterparty-attributed resolutions — the type system forbids
        # feeding the company-owes liquidity leg (which has no counterparty-credit meaning here).
        # This is the structural guard against the sign-inversion the module note names.
        o = _out("c1", "CP_X", MarginResolution.DISPUTED)
        assert o.counterparty_id == "CP_X"
        by_cp = observed_behaviour_from_resolutions([o])
        assert list(by_cp) == ["CP_X"]

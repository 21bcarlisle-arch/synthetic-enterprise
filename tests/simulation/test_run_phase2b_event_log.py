"""Integration tests for run_phase2b company_event_log - Phase 12a.

Reads the 2016-2018 run shared with test_run_phase2b.py (`phase2b_2016_2018`,
tests/simulation/conftest.py). This file ran its own 2016-2017 run until 2026-11-23: 534 s of the
commit gate, and a window holding no retention offers, so every loop over the retention log below
passed on nothing.
"""

import pytest


@pytest.fixture(scope="module")
def sim_result_2017(phase2b_2016_2018):
    return phase2b_2016_2018


def test_every_log_these_tests_loop_over_has_entries(sim_result_2017):
    """The loops below assert per entry, so an empty log passes them all. Defect named: a window
    (or a world change) that leaves any of these logs empty, as 2016-2017 left the retention log."""
    result = sim_result_2017
    empty = [k for k in ("company_event_log", "retention_log", "retention_cost_events",
                         "no_offer_churn_log") if not result[k]]
    assert not empty, f"empty in the 2016-2018 window, so its tests pass on nothing: {empty}"
    reasons = {e["no_offer_reason"] for e in result["no_offer_churn_log"]}
    assert "uneconomical" in reasons, f"no uneconomical no-offer in the window: {sorted(reasons)}"


def test_company_event_log_key_present(sim_result_2017):
    result = sim_result_2017
    assert "company_event_log" in result
    assert isinstance(result["company_event_log"], list)


def test_company_event_log_entries_have_required_fields(sim_result_2017):
    result = sim_result_2017
    for entry in result["company_event_log"]:
        assert "event_type" in entry
        assert "customer_id" in entry
        assert "event_date" in entry
        assert entry["event_type"] in ("churn", "acquisition")


def test_every_churned_account_appears_in_a_departure_record(sim_result_2017):
    """Set equality BOTH WAYS between the run's two projections of one departure.

    This replaces `test_sim_interface_churn_notifications_match_churned_accounts`,
    which asserted the same property across a seam that no production run plumbed.
    Both sides here share a writer (`run_phase2b` books `churned_billing_accounts` and
    the departure record a few lines apart), so this is an INTERNAL CONSISTENCY check
    between two SIM projections and is NOT a company-vs-world reconciliation -- the
    annual report published one of those for two months and it could not fail
    (see `tests/saas/reporting/test_crm_section_cannot_mirror_itself.py`).

    Symmetric on purpose: the old one-sided `for cba in churned: assert cba in notified`
    could not see an event log carrying a departure the run never booked.

    KEYED TO THE PROPERTY, NOT TO ONE ROUTE (re-keyed 2026-09-04, and it was RED on main
    when this was written). It read only `company_event_log`, and it was named
    `..._appears_in_the_event_log` after that one list. C1b (2026-08-30) added a SECOND way
    to leave -- the SVT inertia hazard at `run_phase2b:1706` -- which books the account into
    `churned_billing_accounts` and files its record in `svt_departures` DELIBERATELY, because
    an SVT segment had no renewal decision and so carries none of the renewal-decision fields
    (`churn_probability` above all, which twelve consumers index unguarded). The separation is
    correct and `run_phase2b`'s own return states the contract: *"A reader whose subject is
    departures unions the two."* This control's subject IS departures, so not unioning them
    made it read a correct world as a defect: three 2017 SVT departures, every one of them
    booked and recorded exactly as designed.

    IT IS THE SAME FAILURE C1b ALREADY FIXED ONCE AND MISSED HERE.
    `test_no_account_is_on_the_svt_product_yet` scanned the ROSTER for `tariff_type: "svt"`
    and was re-keyed to a property because C1b assigns mid-tenure and never touches the
    roster. One control keyed to a route was found; its sibling was not.

    STILL ABLE TO FAIL, ON BOTH ROUTES AND IN BOTH DIRECTIONS. Dropping either
    `churned_billing_accounts.add` or either record append leaves one side short and this
    goes red. The union is not asserted non-empty per route on purpose: requiring an SVT
    departure in this window would pin the control to today's world and go red the day the
    hazard legitimately produces none.
    """
    result = sim_result_2017
    churned = set(result.get("churned_billing_accounts", []))
    # Both routes out of the book. A departure is recorded on exactly one of them.
    recorded = {
        e["customer_id"] for e in result["company_event_log"]
        if e["event_type"] == "churn"
    } | {
        e["customer_id"] for e in result.get("svt_departures", [])
    }
    # Fail-open guard: an empty window would make the equality vacuous.
    assert churned, "truncated window produced no churn -- this test would pass vacuously"
    assert churned == recorded, (
        f"only in churned_billing_accounts: {sorted(churned - recorded)}; "
        f"only in a departure record: {sorted(recorded - churned)}"
    )


def test_retention_log_key_present(sim_result_2017):
    result = sim_result_2017
    assert "retention_log" in result
    assert isinstance(result["retention_log"], list)


def test_retention_cost_events_key_present(sim_result_2017):
    result = sim_result_2017
    assert "retention_cost_events" in result
    assert isinstance(result["retention_cost_events"], list)


def test_retention_log_entries_have_required_fields(sim_result_2017):
    result = sim_result_2017
    for entry in result["retention_log"]:
        assert "customer_id" in entry
        assert "event_date" in entry
        assert "company_churn_estimate" in entry
        assert "discount_pct" in entry
        assert "outcome" in entry
        assert entry["outcome"] in ("retained", "churned_despite_offer")


def test_retention_cost_events_are_negative_amounts(sim_result_2017):
    result = sim_result_2017
    for ev in result["retention_cost_events"]:
        assert ev["amount_gbp"] < 0


def test_retention_log_entries_above_threshold(sim_result_2017):
    from simulation.run_phase2b import RETENTION_THRESHOLD
    result = sim_result_2017
    for entry in result["retention_log"]:
        assert entry["company_churn_estimate"] > RETENTION_THRESHOLD


def test_retention_log_entries_have_expected_margin(sim_result_2017):
    result = sim_result_2017
    for entry in result["retention_log"]:
        assert "expected_term_margin_gbp" in entry
        assert isinstance(entry["expected_term_margin_gbp"], float)


def test_no_offer_churn_log_key_present(sim_result_2017):
    result = sim_result_2017
    assert "no_offer_churn_log" in result
    assert isinstance(result["no_offer_churn_log"], list)


def test_no_offer_churn_log_entries_have_required_fields(sim_result_2017):
    result = sim_result_2017
    for entry in result["no_offer_churn_log"]:
        assert "customer_id" in entry
        assert "event_date" in entry
        assert "expected_term_margin_gbp" in entry


def test_no_offer_churn_log_customers_are_churned(sim_result_2017):
    result = sim_result_2017
    churned = set(result.get("churned_billing_accounts", []))
    for entry in result["no_offer_churn_log"]:
        cid = entry["customer_id"]
        assert cid in churned, cid + " in no_offer_churn_log but not in churned_billing_accounts"


# ── Phase 12d: margin-aware retention guard ───────────────────────────────────

def test_no_offer_churn_log_entries_have_reason(sim_result_2017):
    result = sim_result_2017
    for entry in result["no_offer_churn_log"]:
        assert "no_offer_reason" in entry, f"no_offer_reason missing from {entry}"
        # Every reason the offer chain can name. B8's blind coin (on in the standing policy since
        # 2026-11-30) names its own: a held renewal is not uneconomical, it was never asked.
        assert entry["no_offer_reason"] in (
            "below_threshold", "uneconomical", "the_fix_has_no_room_above_its_cost_floor",
            "the_fix_already_meets_the_best_published_deal", "the_discount_cannot_win_the_fix",
            "held_out", "held_out_to_learn_the_save_rate", "held_out_blind_before_treatment"
        ), entry["no_offer_reason"]


def test_retention_log_offers_are_economically_rational(sim_result_2017):
    """Every offer in the retention_log passed the guard: what retaining protects exceeds the cut.

    What it protects is the term's contribution plus the replacement spend avoided (Phase 15b),
    netted of bad debt and weighted by engagement where the policy does either. This asked for
    margin > cost alone, which held only while the margin was the spread over wholesale (2026-10-20).
    """
    result = sim_result_2017
    for entry in result["retention_log"]:
        exp_m = entry["expected_term_margin_gbp"]
        cost = entry["retention_cost_gbp"]
        value = exp_m - entry.get("bad_debt_charge_gbp", 0.0) + entry["acq_cost_saved_gbp"]
        if entry.get("engagement_estimate") is not None:
            value *= entry["engagement_estimate"]
        assert value > cost, (
            f"{entry['customer_id']} {entry['event_date']}: "
            f"offer made protecting £{value:.2f} < cost £{cost:.2f}"
        )


def test_uneconomical_no_offer_entries_had_high_churn_estimate(sim_result_2017):
    """Entries blocked as uneconomical must have had churn estimate above the threshold."""
    from simulation.run_phase2b import RETENTION_THRESHOLD
    result = sim_result_2017
    for entry in result["no_offer_churn_log"]:
        if entry.get("no_offer_reason") == "uneconomical":
            est = entry.get("company_churn_estimate")
            assert est is not None and est > RETENTION_THRESHOLD, (
                f"{entry['customer_id']}: reason=uneconomical but estimate={est}"
            )


# ── Phase 14a: tiered retention offer size ────────────────────────────────────

def test_retention_discount_function_tiers():
    """_retention_discount_for_risk returns correct tier for each risk band."""
    from simulation.run_phase2b import _retention_discount_for_risk
    assert _retention_discount_for_risk(0.80) == 0.08   # high risk
    assert _retention_discount_for_risk(0.75) == 0.08   # exactly at high-risk threshold
    assert _retention_discount_for_risk(0.60) == 0.05   # medium risk
    assert _retention_discount_for_risk(0.50) == 0.05   # exactly at medium threshold
    assert _retention_discount_for_risk(0.40) == 0.03   # low-risk-above-threshold
    assert _retention_discount_for_risk(0.30) == 0.03   # exactly at retention threshold
    assert _retention_discount_for_risk(0.20) == 0.00   # below threshold — no offer


def test_retention_tiers_cover_threshold():
    """RETENTION_TIERS lower bound matches RETENTION_THRESHOLD."""
    from simulation.run_phase2b import RETENTION_THRESHOLD, RETENTION_TIERS
    min_tier_threshold = min(t for t, _ in RETENTION_TIERS)
    assert min_tier_threshold == RETENTION_THRESHOLD


def test_retention_log_discount_pct_is_in_valid_tier(sim_result_2017):
    """discount_pct is a cut no deeper than the tier for the entry's own churn estimate. Since
    2026-10-13 a tier is floored at the re-fix's cost floor, so a cut may sit below its tier."""
    from simulation.run_phase2b import _retention_discount_for_risk
    result = sim_result_2017
    for entry in result["retention_log"]:
        tier = _retention_discount_for_risk(entry["company_churn_estimate"])
        assert 0.0 < entry["discount_pct"] <= tier, (
            f"{entry['customer_id']}: discount_pct {entry['discount_pct']} outside (0, {tier}]"
        )


def test_tiered_discount_high_risk_bigger_than_low_risk():
    """High churn risk gets a larger discount than low-risk-above-threshold."""
    from simulation.run_phase2b import _retention_discount_for_risk
    high_risk = _retention_discount_for_risk(0.80)
    low_risk = _retention_discount_for_risk(0.32)
    assert high_risk > low_risk

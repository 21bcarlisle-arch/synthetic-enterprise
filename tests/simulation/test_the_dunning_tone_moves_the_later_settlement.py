"""The dunning letter's tone reaches the one payment truth through the later settlement.

SEAT_FINDING_THE_COLLECTIONS_TONE_REACHES_NO_PAYMENT_SINCE_THE_WORLD_WENT_TO_ONE_PAYMENT_TRUTH_2026-10-22:
since `world_payment_truth.UNIFIED` the triad decided every bill and read no tone, so the company's
tone A/B moved nothing. The reminder-letter evidence measures the response to a demand for a debt
already owed, so the tone acts on whether a FAILED bill is later repaid
(NUDGE_PHYSICS_BENCHMARKS.md, "Where a dunning letter's tone acts").
"""
from __future__ import annotations

from datetime import date

from background.live_payment_triad import LivePaymentTriad
from simulation.nudge_physics import (
    ToneSusceptibility,
    tone_settlement_uplift,
    tone_susceptibility_for,
)
from simulation.payment_behaviour_source import generate_payment_event, later_settlement_date

MATCH = {ToneSusceptibility.EMPATHETIC_RESPONSIVE: "empathetic_toned",
         ToneSusceptibility.FIRM_RESPONSIVE: "firm_toned"}


def _failed(n_customers=600, method="standard_credit"):
    for i in range(n_customers):
        cid = f"TONE{i}"
        for p in range(24):
            e = generate_payment_event(cid, p, date(2020, 1, 28), 100.0, "HIGH", method)
            if e.result == "failed":
                yield e


def test_the_tone_can_move_a_settlement_and_only_for_a_matched_household():
    """Partition first: some failed bill is repaid with the matched tone and not without it, and
    no bill's settlement moves under a tone its household does not match."""
    moved_matched = moved_unmatched = 0
    for e in _failed():
        s = tone_susceptibility_for(e.customer_id)
        base = later_settlement_date(e)
        for tone in ("empathetic_toned", "firm_toned"):
            with_tone = later_settlement_date(e, tone=tone)
            if with_tone != base:
                if MATCH.get(s) == tone:
                    moved_matched += 1
                else:
                    moved_unmatched += 1
    assert moved_matched > 0 and moved_unmatched == 0, (moved_matched, moved_unmatched)


def test_a_tone_only_ever_adds_repayment_within_the_published_range():
    """DEFECT: the tone takes a repayment away, or adds more than the +3 to +10pp the evidence
    supports."""
    for e in _failed(200):
        for tone in ("empathetic_toned", "firm_toned"):
            uplift = tone_settlement_uplift(e.customer_id, tone)
            assert uplift == 0.0 or 0.03 <= uplift <= 0.10 + 1e-12
            if later_settlement_date(e) is not None:
                assert later_settlement_date(e, tone=tone) is not None


def test_the_triad_hands_a_failed_domestic_bill_its_tone_and_nothing_else_one():
    """DEFECT: the triad's helper returns None for every bill (the lever unwired again), or hands
    a tone to a paid or business bill."""
    from simulation import world_payment_truth
    failed = next(iter(_failed(50)))
    assert world_payment_truth.DUNNING_TONE_MOVES_THE_LATER_SETTLEMENT
    assert LivePaymentTriad._dunning_tone(failed, "resi", "2020-01", None) in {
        "empathetic_toned", "firm_toned"}
    assert LivePaymentTriad._dunning_tone(failed, "sme", "2020-01", None) is None
    paid = generate_payment_event("TONE-PAID", 0, date(2020, 1, 28), 100.0, "LOW", "direct_debit")
    if paid.result != "failed":
        assert LivePaymentTriad._dunning_tone(paid, "resi", "2020-01", None) is None

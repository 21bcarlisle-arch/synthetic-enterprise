"""The standard variable product is a product, not a label — and nothing is on it yet.

WHAT EACH TEST HERE NAMES AS ITS OWN DEFECT (CONTROLS_THAT_CANNOT_FAIL):

  * `test_a_segment_is_a_cap_period_not_a_contract_year` — the defect where the "SVT product" is
    an annual term wearing a new `tariff_type`, which is precisely the label assignment
    `DRAWN_BOOK_TARIFF_TYPE_FIDELITY_DETERMINATION.md` refused.
  * `test_the_rate_is_the_published_series_and_is_never_struck` — the defect where the rate is
    priced by a company module. No supplier prices a capped default tariff; it is handed the
    number. A struck rate here would make the cap a company decision.
  * `test_there_is_no_notice_because_nothing_ends` — the defect where the 42-day statutory
    notice, an artefact of a contract expiring, is copied onto a product that never expires.
  * `test_svt_is_gated_out_of_the_renewal_decision` — the defect where a segment boundary is
    read as a term end, so the world offers a renewal on a tariff that has none and rolls for a
    departure at a moment no household is deciding anything.
  * `test_an_account_on_the_svt_product_can_leave_it` — THE IMPORTANT ONE, and it is the
    interlock `test_no_account_is_on_the_svt_product_yet` used to be. An account on this product
    cannot leave unless something gives it a hazard, because the renewal decision is the only
    place `run_phase2b` rolls a departure and this product correctly has none. A book of immortal
    households earns more than a real one, which is a move in the company's favour and is what
    R13 exists to stop. The old form scanned the ROSTER for `tariff_type: "svt"` and would have
    stayed green through C1b, which assigns mid-tenure from the household's own engagement roll
    and never touches the roster — a control keyed to one route while the work arrived by
    another. Re-keyed to the property; see the test's own docstring.
  * `test_the_inertia_hazard_recomposes_to_the_published_annual_rate` — the defect where a
    quarterly hazard is set to the annual figure, giving four times the intended churn. Driven
    with real numbers rather than reasoned about, per the standing rule.

R15 MUTATIONS, each applied in place and reverted, with the observed result recorded rather
than the intended one:
  * `_next_cap_period_start` returns `day + 365 days`, so segments become annual ->
    **3 red**: `..._is_a_cap_period_not_a_contract_year`, `..._is_the_published_series...` (an
    annual segment reads the January rate all year and misses the Jan-2023 peak) and
    `..._delegates_rather_than_growing_a_fourth_branch` (10 segments, not 40). Recorded as
    three rather than one because a mutation firing more controls than expected is worth
    knowing: the segment length is load-bearing in three separate claims.
  * `notice_date` set to `start - 42 days` -> **1 red**, `..._no_notice_because_nothing_ends`.
  * `SVT_TARIFF_TYPE` dropped from `run_phase2b`'s `_indexed_tariff` tuple -> **1 red**,
    `..._gated_out_of_the_renewal_decision`. Nothing else moves, which is the point: without
    that control, the seam could be un-wired and every other test here would still pass.
"""
from __future__ import annotations

import re
from datetime import date, timedelta
from pathlib import Path

import pytest

from simulation.price_cap_enforcement import DOMESTIC_VAT_RATE
from simulation.renewal_engagement import PASSIVE_CHURN_CAP
from simulation.renewals import build_renewal_schedule
from simulation.settlement import CONTRACT_LENGTH_DAYS
from simulation.svt_product import (
    CAP_PERIOD_START_MONTHS,
    SVT_TARIFF_TYPE,
    build_svt_schedule,
    inertia_hazard_for_term,
)
from simulation.svt_rates import get_svt_elec_rate_gbp_per_mwh

PROJECT = Path(__file__).resolve().parents[2]

START = "2016-02-14"
END = "2025-12-31"


@pytest.fixture
def schedule(monkeypatch):
    """A full-record schedule with the forward curve stubbed.

    The forward is stubbed because it is the one value here that is not a property of the
    product -- it is the SIM's own cost estimate, needed by settlement and irrelevant to every
    claim below. Stubbing it keeps these tests from failing on price-record availability, which
    would be a different defect wearing this file's name.
    """
    import simulation.svt_product as sp
    monkeypatch.setattr(sp, "generate_forward_price", lambda *a, **k: 50.0)
    return build_svt_schedule("C-SVT", START, END, [], fuel="electricity")


def test_a_segment_is_a_cap_period_not_a_contract_year(schedule):
    """Segments start on cap boundaries, are contiguous, and there are ~4 a year, not 1."""
    assert len(schedule) == 40, f"expected 40 quarterly segments over a decade, got {len(schedule)}"

    # First segment starts on arrival, not on a boundary: a household is billed from the day it
    # arrived, at the rate then in force.
    assert schedule[0]["acquisition_date"] == START

    # Every subsequent one starts on a published cap boundary.
    for seg in schedule[1:]:
        start = date.fromisoformat(seg["acquisition_date"])
        assert start.day == 1 and start.month in CAP_PERIOD_START_MONTHS, (
            f"segment starts at {seg['acquisition_date']}, which is not a cap-period boundary")

    # Contiguous, with no gap and no overlap. A gap would be an unbilled household.
    for earlier, later in zip(schedule, schedule[1:]):
        assert earlier["term_end"] == later["acquisition_date"], (
            f"discontinuity: {earlier['term_end']} -> {later['acquisition_date']}")


def test_the_rate_is_the_published_series_and_is_never_struck(schedule):
    """Every segment's rate, once VAT is added back, is the published cap for its own start date.

    The published series is inc-VAT and settlement bills `unit_rate_gbp_per_mwh` as ex-VAT
    revenue, so the segment carries the published figure de-VATed. Recomputed here from the
    published number and the statutory rate, not from the module's helper.
    """
    for seg in schedule:
        published = get_svt_elec_rate_gbp_per_mwh(seg["acquisition_date"])
        assert seg["unit_rate_gbp_per_mwh"] * (1.0 + DOMESTIC_VAT_RATE) == pytest.approx(
            published), (
            f"{seg['acquisition_date']}: rate {seg['unit_rate_gbp_per_mwh']} plus VAT is not the "
            f"published {published}")

    # And the series it tracks is the real one: the January 2023 cap ceiling is the record's
    # peak at 67p/kWh. A rate table that has lost the crisis is not the published series.
    peak = max(schedule, key=lambda s: s["unit_rate_gbp_per_mwh"])
    assert peak["acquisition_date"].startswith("2023-01"), (
        f"peak SVT rate falls in {peak['acquisition_date']}, not the Jan-2023 cap ceiling")
    # Keyed to the publication, not to 670.0. That literal was a transcription of the Jan-2023
    # Ofgem cap (674.7) and it pinned this control to the typo: the series becoming MORE honest on
    # 2026-09-08 turned it red, which is the wrong direction for a control to move.
    from datetime import date as _d

    from simulation.price_cap_enforcement import ofgem_cap_unit_rate_gbp_per_mwh_inc_vat
    assert peak["unit_rate_gbp_per_mwh"] * (1.0 + DOMESTIC_VAT_RATE) == pytest.approx(
        ofgem_cap_unit_rate_gbp_per_mwh_inc_vat("electricity", _d(2023, 1, 1))
    ), peak
    assert peak["unit_rate_gbp_per_mwh"] > 600.0, peak


def test_there_is_no_notice_because_nothing_ends(schedule):
    """`notice_date` equals the segment start. A 42-day notice is a contract artefact."""
    for seg in schedule:
        assert seg["notice_date"] == seg["acquisition_date"], (
            f"{seg['acquisition_date']} carries a notice date of {seg['notice_date']}; a "
            "standard variable tariff gives notice of nothing because nothing expires")


def test_the_builder_delegates_rather_than_growing_a_fourth_branch():
    """`build_renewal_schedule(tariff_type='svt')` returns the SVT BUILDER's segments, not terms.

    RE-KEYED 2026-09-18, AND THE OLD KEY WAS THE ABSORBING WORLD. It asserted
    `{s["tariff_type"] for s in out} == {SVT_TARIFF_TYPE}` over a TEN-YEAR window, which is the
    claim that a household arriving on the default tariff never reaches a fixed term for its whole
    tenure. So it went red on the change that gave that household the same exit the ROLLED
    household has had since C1b -- and it would have stayed green while the domestic fixed share
    decayed to nothing, which is the outcome `renewals.build_renewal_schedule` already refuses in
    writing. A control keyed to today's answer reds when the code becomes more honest; that is
    exactly backwards and this is the repair.

    The property was always DELEGATION -- these are the SVT builder's cap segments and not terms
    struck in a renewal loop -- so it is now asserted against that builder's own output, over each
    window on which the delegation covers the whole span:

      * a window inside the first year, where a resi household has not yet reached a boundary;
      * the full ten years for a NON-DOMESTIC site, which has no domestic cap to convert away from
        and is therefore still one uninterrupted stint. This leg keeps the original `len == 40`,
        where it is still the truth rather than the absorbing claim.
    """
    import simulation.svt_product as sp
    original = sp.generate_forward_price
    sp.generate_forward_price = lambda *a, **k: 50.0
    try:
        # Inside the first year: no anniversary, so the delegation covers the whole window and the
        # two calls must agree segment for segment.
        within_first_year = (
            date.fromisoformat(START) + timedelta(days=CONTRACT_LENGTH_DAYS - 1)
        ).isoformat()
        early = build_renewal_schedule(
            "C-SVT", START, within_first_year, [], eac_kwh=3000,
            tariff_type=SVT_TARIFF_TYPE)
        direct = sp.build_svt_schedule(
            "C-SVT", START, within_first_year, [], fuel="electricity")
        non_domestic = build_renewal_schedule(
            "C-SVT", START, END, [], eac_kwh=3000, tariff_type=SVT_TARIFF_TYPE,
            segment="sme")
    finally:
        sp.generate_forward_price = original

    assert early, "delegation returned nothing"
    assert early == direct, (
        "the arrival stint is not the SVT builder's own output, so the renewal loop has grown a "
        "branch that mints cap segments of its own")
    assert {s["tariff_type"] for s in non_domestic} == {SVT_TARIFF_TYPE}
    assert len(non_domestic) == 40, "delegation did not reach the SVT builder"


def test_svt_is_gated_out_of_the_renewal_decision():
    """`run_phase2b` treats `svt` as indexed, so no renewal is offered and no departure rolled.

    Asserted against the source rather than by running a decade sim, because the claim is about
    which branch the tariff takes and a full run would take longer than every other test in this
    file combined. The source is the thing that decides it.
    """
    src = (PROJECT / "simulation" / "run_phase2b.py").read_text()
    match = re.search(r"_indexed_tariff\s*=\s*term_tariff_type\s+in\s+\(([^)]*)\)", src)
    assert match, (
        "the indexed-tariff seam has moved; this control is keyed to a structure that no "
        "longer exists and would otherwise go quiet rather than loud")
    assert "SVT_TARIFF_TYPE" in match.group(1), (
        "`svt` is not gated out of the renewal decision, so a cap change would be read as a "
        "term end: a renewal offered on a tariff that has none, and a departure rolled at a "
        "moment no household is deciding anything")


def test_an_account_on_the_svt_product_can_leave_it():
    """THE INTERLOCK, DISCHARGED AND RE-KEYED (C1b, 2026-08-30).

    It read `test_no_account_is_on_the_svt_product_yet` and scanned `ELEC_CUSTOMERS` for a roster
    field, because at the time the only route onto the product was a roster declaration. C1b
    assigns mid-tenure instead -- from the household's own engagement roll, inside
    `build_renewal_schedule` -- so the roster still says `fixed` for every account that spends
    most of its life on SVT. **The old control would have stayed green through exactly the change
    it was built to interlock**, which is the fail-open shape: a scanner keyed to one route, and
    the work arriving by another.

    Re-keyed to the PROPERTY it was always about -- an SVT segment must carry a departure hazard,
    because the renewal decision is the only other place a departure is rolled and this product
    correctly has none. A book of immortal households earns more than a real one, and R13 forbids
    making that change blind.

    The generated-versus-published split is the other half of what `svt_product.py` said was
    owed; it is a printed report (`tools/svt_generated_share_check.py`) and not an assertion,
    because a control that pinned a year's share would be keyed to today's answer.
    """
    from simulation.run_phase2b import ELEC_CUSTOMERS

    segment = {
        "customer_id": "C1", "acquisition_date": "2020-01-01", "term_end": "2020-04-01",
        "tariff_type": SVT_TARIFF_TYPE, "notice_date": "2020-01-01",
    }
    assert inertia_hazard_for_term(
        segment, stint_start="2020-01-01", engagement_level="active", payment_channel="direct_debit") > 0.0, (
        "an SVT segment carries no departure hazard, so an account assigned here is immortal: "
        "the renewal decision is the only other place run_phase2b rolls a departure, and this "
        "product correctly has none")

    # THE FLOOR WAS A COUNT AND THE COUNT WAS A CURRICULUM OUTPUT. It read
    # `assert len(ELEC_CUSTOMERS) >= 140`, under a comment saying the floor "sits below the
    # measurement with headroom, never AT it: pinning it to today's count would red on any lane
    # that lands one account". It was set on 2026-08-30 against a measured 150 -- 9 founder, 51
    # drawn, 90 won -- and it went RED at HEAD on 2026-09-16 at 136: 9 founder, 46 drawn, 81 won.
    # Nothing was deleted. The draw and the funnel are GENERATED, so a floor over their sum is
    # keyed to today's answer in precisely the way the comment beside it warned against, and each
    # re-run can move it. Lowering it to 130 would be the control-that-cannot-fail shape: a floor
    # moved down every time it fires.
    #
    # SO IT IS RE-KEYED TO THE PROPERTY IT WAS REACHING FOR, and the re-keying is also a repair of
    # a false claim. The assertion above uses a hand-built `segment` dict and never reads the
    # roster at all, so "an emptied roster would satisfy the assertion above by having no
    # subjects" was not true of it. What DOES need subjects is the route onto the product: C1b
    # assigns mid-tenure from a resi household's own engagement roll, so a roster with no resi
    # electricity household, or one where every household shops with certainty, has no account
    # that can reach the product this test is about -- and every control in
    # `test_svt_assignment.py` would skip rather than fail.
    # Measured and filed as `docs/staging/WORKER_FINDING_THE_SVT_POPULATION_FLOOR_IS_RED_AT_HEAD_
    # BECAUSE_THE_ELECTRICITY_ROSTER_LOST_FOURTEEN_LEGS_2026-09-16.md`.
    from simulation.household import household_of
    from simulation.household_segments import active_renewal_probability_for_customer

    reachable = [
        c for c in ELEC_CUSTOMERS
        if c.get("segment", "resi") == "resi"
        and active_renewal_probability_for_customer(household_of(c["customer_id"])) < 1.0
    ]
    assert reachable, (
        f"none of the {len(ELEC_CUSTOMERS)} electricity accounts can reach the standard variable "
        "product: C1b assigns it from a resi household's engagement roll, and either there is no "
        "resi household on the roster or every one of them shops with certainty -- so the hazard "
        "asserted above is carried by nobody and this file's subject is gone")


def test_the_inertia_hazard_recomposes_to_the_published_annual_rate():
    """The per-segment hazard the product's docstring names must recompose to the annual anchor.

    Not yet consumed by any code -- this is the arithmetic the next step will use, pinned now so
    that the four-times-too-high version (setting the quarterly rate to the annual figure) cannot
    ship quietly. `PASSIVE_CHURN_CAP` is the world's own anchored figure for a passive roller's
    realised churn and is imported rather than re-stated.
    """
    annual = PASSIVE_CHURN_CAP
    assert annual == pytest.approx(0.10), (
        "the anchor moved; the docstring's worked figures in simulation/svt_product.py quote "
        "0.10 and must be re-derived, not silently re-based")

    per_segment = 1 - (1 - annual) ** 0.25
    assert per_segment == pytest.approx(0.0260, abs=5e-5), per_segment
    recomposed = 1 - (1 - per_segment) ** 4
    assert recomposed == pytest.approx(annual, abs=1e-9), (
        f"four segments at {per_segment} recompose to {recomposed}, not {annual}")

    # And the naive error this guards: using the annual figure per quarter.
    naive = 1 - (1 - annual) ** 4
    assert naive == pytest.approx(0.3439, abs=5e-4)
    assert naive > 3 * annual, (
        "the naive substitution is meant to be a large, obvious error; if it is not, this "
        "control is not worth its line count")


def test_a_segment_cut_short_carries_the_hazard_of_the_days_supplied_not_the_cap_period():
    """Defect: the run loop clips `term_end_str` (move-out, the other leg's departure) but the
    inertia hazard read `term["term_end"]`, so a household that left on day 71 of a 92-day cap
    period was rolled 92 days of drift (2026-11-27 capture: 112 of 9,131 SVT rows, every one an
    account's LAST segment). Both legs: the cut must lower the hazard, and a cut at or past the
    period's end must change nothing -- a hazard that ignored `supplied_until` passes the second
    and fails the first, and one that always shortened passes the first and fails the second."""
    segment = {
        "customer_id": "C1", "acquisition_date": "2016-10-01", "term_end": "2017-01-01",
        "tariff_type": SVT_TARIFF_TYPE,
    }
    full = inertia_hazard_for_term(segment, stint_start="2016-10-01", engagement_level="active", payment_channel="direct_debit")
    cut = inertia_hazard_for_term(segment, stint_start="2016-10-01", engagement_level="active", payment_channel="direct_debit",
                                  supplied_until="2016-12-11")
    as_if_71_days = inertia_hazard_for_term(
        {**segment, "term_end": "2016-12-11"}, stint_start="2016-10-01", engagement_level="active", payment_channel="direct_debit")
    assert 0.0 < cut < full, f"the cut segment carried {cut:.6f} against the full period's {full:.6f}"
    assert cut == pytest.approx(as_if_71_days, abs=1e-12)
    assert inertia_hazard_for_term(segment, stint_start="2016-10-01", engagement_level="active", payment_channel="direct_debit",
                                   supplied_until="2017-03-01") == pytest.approx(full, abs=1e-12), (
        "a supply end AFTER the cap period's end is not more exposure: the next segment rolls it")


def test_the_drift_off_the_default_carries_the_payment_gradient_the_renewal_gate_carries():
    """DEFECT: a channel-blind drift. The gate at the fixed-term end read the CIM w6 payment factor
    and the drift route, ~3/4 of switching, did not, so the book's drawn prepayment:DD switching
    ratio was 0.88 against a published 0.55 (W-A, the 2026-10-17 gradient finding).

    Read at the hazard over an annual segment, where the constant-hazard conversion returns the
    annual rate, so the ratio is the published ratio. A factor that reached the run loop but not
    the hazard leaves it at 1.0.
    """
    import inspect

    from simulation.household_segments import CIM_SWITCH_RATE_BY_CHANNEL, PaymentChannel

    segment = {"tariff_type": SVT_TARIFF_TYPE, "acquisition_date": "2017-01-01",
               "term_end": "2018-01-01"}
    rate = {
        channel: inertia_hazard_for_term(segment, stint_start="2017-01-01",
                                         engagement_level="active", payment_channel=channel.value)
        for channel in PaymentChannel
    }
    dd = CIM_SWITCH_RATE_BY_CHANNEL[PaymentChannel.DIRECT_DEBIT]
    for channel in (PaymentChannel.PREPAYMENT, PaymentChannel.STANDARD_CREDIT):
        published = CIM_SWITCH_RATE_BY_CHANNEL[channel] / dd
        assert rate[channel] / rate[PaymentChannel.DIRECT_DEBIT] == pytest.approx(published, rel=5e-3), (
            f"{channel.value}:DD drift is {rate[channel] / rate[PaymentChannel.DIRECT_DEBIT]:.3f} "
            f"against the gate's published {published:.3f}"
        )
    param = inspect.signature(inertia_hazard_for_term).parameters["payment_channel"]
    assert param.default is inspect.Parameter.empty, "a default channel hands every caller DD's drift"
    with pytest.raises(ValueError):
        inertia_hazard_for_term(segment, stint_start=None, engagement_level="active",
                                payment_channel="cheque")

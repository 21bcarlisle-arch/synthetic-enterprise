"""The company's RENEWAL DESK — where a renewal offer is decided.

WHY THIS MODULE EXISTS (KNIFE pass 3, design B7_renewal_is_a_company_decision)
-------------------------------------------------------------------------------
`simulation/renewals.py` used to import the company's tariff engine
(`company.pricing.tariff_engine.CompanyTariffEngine`), its pricing function
(`saas.tariff_pricing.price_fixed_tariff`), its approval interface
(`company.governance.approval_interface`) and its decision-rights table
(`company.governance.decision_rights`) — four crossings by which a SIM module ran
the company's renewal pricing decision, its internal governance escalation and its
approval workflow.

The register's ruling separates two things that import collapsed into one:

  * The renewal EVENT is the world's. A contract reached its term end; the term
    calendar is contiguous; a deemed gap may sit between terms; the published levy
    and network schedules for that term are what they are. None of that is a
    company choice, and all of it stays in `simulation/renewals.py`.
  * The renewal OFFER is the company's. Which forward estimate to price off, what
    to lock for which tariff type, what unit rate to quote, and whether the move is
    routine or needs an approval — those are decisions a real supplier makes, and a
    real customer never sees the routine that chose them.

This module holds the second. `company/interfaces/renewal_offer.py` is the door the
world knocks on; nothing else about this desk is reachable from the SIM.

**Behaviour-preserving by construction.** Every expression here was moved from
`simulation/renewals.py` unchanged, in the same order, and the identity was MEASURED
across 876 (price shape x tariff type x segment x EAC x deemed gap x weather x term
window) combinations — schedules and governance events both — not asserted.

TWO CONSTANTS ARE NOW READ FROM THE COMPANY'S OWN CANON, NOT THE WORLD'S
-------------------------------------------------------------------------
Both were numerically identical before and after; the change is WHOSE number it is.

  1. The hedge mandate. The SIM read `sim.hedging_strategy.MIN_HEDGE_FLOOR` (0.85)
     to derive `naked_fraction`. The company's own mandate,
     `company.risk.hedge_policy.COMPANY_MIN_HEDGE_FLOOR`, is 0.85 — the same value,
     and that module's docstring already states it is the company's to own from
     Phase 2b onward. Reading `sim.hedging_strategy` from here would be a class-(a)
     crossing (company reads sim), the direction the ratchet holds at ZERO.

  2. The escalation threshold. `NON_ROUTINE_RATE_INCREASE_THRESHOLD` was
     `simulation.bill_shock_tracker.BILL_SHOCK_THRESHOLD`. Its original comment
     argued the reuse gave "one architecture, not two" — a governance escalation and
     a customer bill-shock as the SAME observable. That intent survives here as a
     stated CALIBRATION, but not as a coupling, and the difference is deliberate: the
     world's bill-shock tracker counts what customers experienced, while the
     escalation threshold is the company's own governance rule about when a pricing
     move stops being routine. A real supplier sets the second for itself and can set
     it wrong. Divergence is therefore a legitimate outcome, and it is NOT pinned by
     a test — a test asserting the two readings equal would restore in the suite
     exactly the coupling this cut removes from the code.

THE HONEST LIMIT — the cold-start forward price is handed in by the world
--------------------------------------------------------------------------
`quote_renewal` takes `fallback_forward_price_gbp_per_mwh`. On a customer's first
term the company's 42-day-notice lookback window can be empty, its engine raises
`ValueError`, and the pre-cut code fell back to the SIM's own forward estimate. That
fallback is a real leak: a supplier's cold-start rule should be its own, and this one
is the world's answer handed over the seam.

It is preserved rather than repaired because repairing it would move priced rates,
and a wall pass that moves a price in the same commit as an import has given up the
only thing that makes the move reviewable. The parameter is named for what it is so
the next reader sees the leak rather than inheriting it invisibly; it is recorded as
owed in `docs/design/WALL_CROSSING_DISPOSITION_REGISTER.md` §3a.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone

from company.governance.approval_interface import (
    ContextLink,
    ContextPack,
    record_governance_decision,
    request_governance_approval,
)
from company.governance.decision_rights import (
    DecisionClass,
    get_decision_log,
    log_decision_event,
)
from company.pricing.settlement_losses import energy_cost_per_metered_mwh
from company.pricing.tariff_engine import CompanyTariffEngine, DailyPriceFeed
from company.risk.hedge_policy import COMPANY_MIN_HEDGE_FLOOR
from saas.tariff_pricing import TARGET_MARGIN_GBP_PER_MWH, price_fixed_tariff

_COMPANY_ENGINE = CompanyTariffEngine()

# The fraction of the term's EAC the company prices capital cost on: whatever its
# own minimum-hedge mandate leaves unhedged. Company canon, not the world's copy.
NAKED_FRACTION = 1 - COMPANY_MIN_HEDGE_FLOOR

# A fixed-rate renewal whose unit rate jumps more than this versus the customer's
# PREVIOUS fixed term is a NON-ROUTINE pricing move: it exceeds the routine envelope
# the PRICING_MOVE DecisionClassDefinition describes (sla_hours=0.0,
# expected_effort_minutes=2.0, rationale "routine... below any escalation
# threshold"), so it is routed through A3's approval workflow instead of logging a
# single completed decision-event. CALIBRATED to the same 20% step the world's
# bill-shock tracker counts, so a governance escalation and a customer bill-shock
# describe the same magnitude of event -- see the module docstring for why that is a
# calibration the company owns and not an import it inherits.
NON_ROUTINE_RATE_INCREASE_THRESHOLD = 0.20

# Deterministic, replay-safe approval latency (PRODUCTION_READINESS_SCALE_ADDENDUM
# C-S2 idempotency/replay): the approval is resolved a fixed 1 day after the
# notice-date submission -- still 41 days before term start, so the pricing window
# never closes on it. This is what keeps the FIRST version OUTCOME-NEUTRAL: approval
# is granted strictly inside the effective window, before the rate ever takes effect,
# so the tariff applied is unchanged.
APPROVAL_LATENCY_DAYS = 1

# ---------------------------------------------------------------------------
# B4_competitor_field (2026-08-24 BUILD, level 0 -> 1): the domestic SVT
# ceiling / undercut-pressure signal.
#
# docs/design/simplifications/B4_competitor_field.yaml's 2026-07-15 DISCOVER
# pass found the world publishes only an AGGREGATE market-savings signal
# (simulation.market_switching_propensity.market_switching_multiplier), not a
# per-competitor tariff field -- wiring company/market/tariff_benchmarking.py's
# SupplierRank would have the company read a field the world does not
# generate, an epistemic-wall violation. So the L1 undercut-pressure input is
# that aggregate signal, handed in as a plain float by the world
# (simulation/renewals.py), exactly the way published_policy_cost_per_mwh and
# published_network_cost_per_mwh already cross this same door.
# ---------------------------------------------------------------------------

# SVT x 1.02 matches company/pricing/renewal_pricing_engine.py's own
# CMA-2016-anchored ceiling -- 2% above SVT is the documented maximum that
# preserves meaningful renewal conversion. That engine is orphaned (zero
# non-test callers); this is the first live wiring of its calibration.
_SVT_CEILING_PCT = 1.02
# Tightens the ceiling as the published market-savings signal rises above the
# 2024 baseline (multiplier == 1.0): the more savings available elsewhere, the
# harder a renewal must undercut SVT to hold conversion. A quiet market
# (multiplier <= 1.0 -- nowhere cheaper to go, e.g. the 2022 crisis) applies no
# extra discount; the plain SVT x 1.02 ceiling is unchanged.
_UNDERCUT_SENSITIVITY_PCT_PER_MULTIPLIER = 0.01
_MIN_CEILING_PCT = 0.97  # floor: never demand pricing more than 3% below SVT


def _competitive_ceiling_gbp_per_mwh(
    svt_gbp_per_mwh: float, market_switching_multiplier: float,
) -> float:
    """The SVT-anchored ceiling this term's rate must not exceed, before the
    cost floor (applied by the caller) protects against a guaranteed loss."""
    pressure = max(0.0, market_switching_multiplier - 1.0)
    ceiling_pct = max(
        _MIN_CEILING_PCT,
        _SVT_CEILING_PCT - _UNDERCUT_SENSITIVITY_PCT_PER_MULTIPLIER * pressure,
    )
    return round(svt_gbp_per_mwh * ceiling_pct, 2)


def _apply_competitive_ceiling(
    unit_rate: float,
    *,
    segment: str,
    company_fwd: float,
    locked_policy: float,
    locked_network: float,
    published_svt_gbp_per_mwh: float | None,
    published_market_switching_multiplier: float,
) -> float:
    """Cap a struck fixed rate at the domestic competitive ceiling.

    Real GB SVT (the Ofgem default-tariff cap) is a domestic-only protection
    -- I&C/SME customers are never on it, so the ceiling only applies to the
    resi segment. It never prices below the wholesale-plus-published-pass-
    through-cost floor: a genuine wholesale spike (cost floor above the
    ceiling) still reaches its full rate and its full non-routine escalation,
    matching renewal_pricing_engine.py's own NO_OFFER-preserving shape -- an
    undercut ceiling may cost margin, it may never force a sale below cost.

    Named and called from one place so the R15 seam guard
    (tests/simulation/test_renewals_approval_routing.py) can spy on exactly
    this step: the last thing that may touch the rate before governance
    routing sees it.
    """
    if segment != "resi" or published_svt_gbp_per_mwh is None:
        return unit_rate
    ceiling = _competitive_ceiling_gbp_per_mwh(
        published_svt_gbp_per_mwh, published_market_switching_multiplier
    )
    cost_floor = company_fwd + locked_policy + locked_network
    return min(unit_rate, max(ceiling, cost_floor))


@dataclass(frozen=True)
class FixedRateStrike:
    """The rate the company strikes for one fixed-shaped term, and what it locked.

    KNIFE step 25 (register §3t). Three answers that are one act: WHICH of the
    published cost components this product commits to at signing, the rate that
    falls out once they are committed, and whether a rate is committed at all.
    Separating them is what let the world do two of the three for gas.

    unit_rate_gbp_per_mwh is None for a flex tariff -- same rule as `RenewalOffer`,
    because it is the same product decision.
    """

    unit_rate_gbp_per_mwh: float | None
    locked_policy_cost_gbp_per_mwh: float
    locked_network_cost_gbp_per_mwh: float


def strike_fixed_unit_rate(
    *,
    tariff_type: str,
    company_forward_price_gbp_per_mwh: float,
    eac_kwh: int,
    term_start: str,
    published_policy_cost_per_mwh: float,
    published_network_cost_per_mwh: float,
    commodity: str | None = None,
) -> FixedRateStrike:
    """Strike this term's unit rate from the company's own forward view.

    KNIFE step 25 (register §3t). `simulation/run_phase2b.py::
    _build_gas_renewal_schedule` ran this sequence inline for gas -- it decided
    which published components a pass-through product locks, it fetched the
    company's own naked fraction to hand back to the company's own pricing
    function, and it called `price_fixed_tariff` itself -- while `quote_renewal`
    below ran the identical sequence for electricity. The docstring of that
    branch already said why the world may not: "WHAT GETS LOCKED IS A PRODUCT
    DECISION, which is why it is decided here rather than by the world that
    publishes the schedules." The world publishes the schedules. It was also
    reading them.

    `naked_fraction` does NOT cross: the fraction of the term priced for capital
    cost is whatever the company's own minimum-hedge mandate leaves open, and it
    is read here from company canon rather than accepted as an argument. The
    world's `hedge_mandate().naked_fraction` and this module's `NAKED_FRACTION`
    are the same float today -- checked, not assumed -- so no number moves; what
    changes is that only one side can move it tomorrow.

    ORDER IS THE SIGNATURE: the lock decision is made BEFORE the strike, because
    a pass-through product that strikes first and zeroes second sells a rate with
    levies baked into it that it will bill again at settlement.
    """
    if tariff_type in ("flex", "pass_through"):
        locked_policy = 0.0
        locked_network = 0.0
    else:
        locked_policy = published_policy_cost_per_mwh
        locked_network = published_network_cost_per_mwh

    if tariff_type == "flex":
        return FixedRateStrike(None, locked_policy, locked_network)

    # Per METERED MWh: settlement grosses electricity up for losses (`settlement_losses`, off).
    return FixedRateStrike(
        price_fixed_tariff(
            energy_cost_per_metered_mwh(company_forward_price_gbp_per_mwh, commodity=commodity,
                                        as_of=term_start),
            eac_kwh, term_start,
            naked_fraction=NAKED_FRACTION,
            policy_cost_per_mwh=locked_policy,
            network_cost_per_mwh=locked_network,
        ),
        locked_policy,
        locked_network,
    )


#: Any positive volume: capital cost is spread over the same EAC it is charged on, so the EAC
#: cancels in `price_fixed_tariff` and a per-MWh rate does not depend on it.
_ANY_EAC_KWH = 1000


def pre_margin_unit_rate(
    company_forward_price_gbp_per_mwh: float | None,
    term_start: str,
    locked_policy_cost_gbp_per_mwh: float | None,
    locked_network_cost_gbp_per_mwh: float | None,
    commodity: str | None = None,
) -> float | None:
    """The term's own rate BEFORE margin: forward + capital + the two locked costs, GBP/MWh.

    The strike with its margin taken off, through the same `price_fixed_tariff` call, so it moves
    with the strike rather than beside it. It is what a margin over this term is measured from:
    the cost floor alone would read the capital charge as margin. `None` when any component is
    unknown, as `own_cost_floor`.
    """
    if (company_forward_price_gbp_per_mwh is None or locked_policy_cost_gbp_per_mwh is None
            or locked_network_cost_gbp_per_mwh is None):
        return None
    return price_fixed_tariff(
        energy_cost_per_metered_mwh(company_forward_price_gbp_per_mwh, commodity=commodity,
                                    as_of=term_start),
        _ANY_EAC_KWH, term_start[:10],
        naked_fraction=NAKED_FRACTION,
        policy_cost_per_mwh=locked_policy_cost_gbp_per_mwh,
        network_cost_per_mwh=locked_network_cost_gbp_per_mwh,
    ) - TARGET_MARGIN_GBP_PER_MWH


@dataclass(frozen=True)
class RenewalOffer:
    """What the company tells the world about one renewal term.

    This is the whole of what crosses the seam. It carries VALUES the customer's
    contract records -- the rate quoted, the forward the company priced off, and the
    two cost components it chose to lock -- and no object through which the world
    could reach the engine, the pricing function, the decision log or the approval
    queue that produced them.

    unit_rate_gbp_per_mwh is None for a flex tariff: no unit rate is committed at
    term start, only the markup, which is the world's contract term and not part of
    this offer.
    """

    unit_rate_gbp_per_mwh: float | None
    company_forward_price_gbp_per_mwh: float
    locked_policy_cost_gbp_per_mwh: float
    locked_network_cost_gbp_per_mwh: float
    #: `strike_fixed_unit_rate`'s rate before the competitive ceiling: what the forward struck,
    #: so a pricing pair can be graded on the strike rather than on the rate the ceiling left.
    struck_unit_rate_gbp_per_mwh: float | None


def estimate_forward_price(
    *,
    commodity: str,
    notice_date: str,
    observable_price_records: list[dict],
    fallback_gbp_per_mwh: float,
) -> float:
    """What the company thinks this commodity's forward price is at notice date.

    KNIFE step 24 (register §3s). `simulation/run_phase2b.py::
    _build_gas_renewal_schedule` held its own `CompanyTariffEngine()` and ran
    this three-line sequence inline for gas, while `quote_renewal` below ran the
    identical one for electricity behind the door. The world was operating the
    supplier's forward view on one commodity and asking for it on the other.

    Same engine, same cold-start rule, same honest limit: on a customer's first
    term the supplier's notice-date lookback window can be empty, the engine
    raises, and the world's own estimate is used. That leak is named in this
    module's docstring and recorded as owed in the register's §3a -- it is not
    made worse here, and it is not silently smoothed over either.
    """
    try:
        return _COMPANY_ENGINE.get_forward_price(
            commodity, notice_date, observable_price_records
        )
    except ValueError:
        return fallback_gbp_per_mwh


#: One daily feed per rows list, keyed on its identity and holding the list so the id cannot be
#: reused. The growth campaign quotes thousands of prospects off the same history.
_DAILY_FEEDS: dict[int, tuple[list, DailyPriceFeed]] = {}


def _daily_feed(rows: list[tuple[str, int, float]]) -> DailyPriceFeed:
    held = _DAILY_FEEDS.get(id(rows))
    if held is None or held[0] is not rows:
        if len(_DAILY_FEEDS) >= 4:
            _DAILY_FEEDS.clear()
        held = _DAILY_FEEDS[id(rows)] = (rows, DailyPriceFeed(rows))
    return held[1]


#: How many months of the published 12-month forward a fixed first term is struck on: the company's
#: chosen hedge ladder, bought evenly week by week. Cited: Ofgem's cap index observed the same
#: forward over a 6-month window until June 2022 (index 6-2-12) and 3 months after
#: (docs/market_research/the_published_forward_gets_its_delivery_axis_from_the_cap_indexation_rule_2026-10-10.md).
#: It narrows the 2023-24 undercut against the market's cheapest fix without closing it
#: (docs/market_research/cheapest_fix_against_the_default_tariff_gb_2016_2025.md §8).
FIRST_TERM_LADDER_MONTHS = 6


def laddered_forward(
    published_forward: list[tuple[str, float]], as_of: str,
    months: int = FIRST_TERM_LADDER_MONTHS,
) -> float | None:
    """What a book bought evenly over the trailing `months` of the published forward costs, GBP/MWh.

    `published_forward` is `(knowable_from, price)` rows in date order: a weekly price a trader could
    first read on `knowable_from`. The ladder is the mean of the rows knowable within
    `(as_of - months, as_of]`. None, so the caller keeps its own forward, when the series does not
    reach back to the window's first week (a part-built ladder over-weights its newest weeks) or
    when its newest row is a week or more stale (the series has ended, and an old price is not this
    date's).
    """
    import bisect
    from datetime import date, timedelta

    day = date.fromisoformat(as_of[:10])
    lo = day - timedelta(days=round(months * 30.44))
    keys = [k for k, _ in published_forward]
    if not keys or date.fromisoformat(keys[0]) > lo + timedelta(days=7):
        return None
    hi = bisect.bisect_right(keys, day.isoformat())
    start = bisect.bisect_right(keys, lo.isoformat())
    if hi <= start or day - date.fromisoformat(keys[hi - 1]) >= timedelta(days=7):
        return None
    window = [p for _, p in published_forward[start:hi]]
    return sum(window) / len(window)


#: The consumption the cap spreads its unit-rate allowances over, kWh/yr, as (from, kWh) by fuel. It is
#: Ofgem's default tariff cap level model v1.31 benchmark consumption, read and corroborated against
#: the published cap levels in tools/ofgem_cap_unit_rate_composition.py (BENCHMARK_KWH_SCHEDULE,
#: GAS_BENCHMARK_KWH_SCHEDULE). A fix is one unit rate per tariff, so the share of the cost to serve
#: its unit rate carries is spread over the cap's typical household, not over this prospect's own EAC.
FIRST_TERM_OPEX_BENCHMARK_KWH: dict[str, tuple[tuple[str, int], ...]] = {
    "electricity": (("2015-01-01", 3100), ("2026-01-01", 2700), ("2026-07-01", 2500)),
    "gas": (("2015-01-01", 12000), ("2026-01-01", 11500), ("2026-07-01", 9500)),
}


def first_term_operating_cost_per_mwh(segment: str, commodity: str, term_start: str) -> float | None:
    """The share of the company's cost to serve that a first-term unit rate must recover, GBP/MWh.

    It is the company's own year cost to serve one account (`saas.cost_to_serve`), less what the
    standing charge's opex allowance recovers (`renewal_advice_desk.standing_charge_opex_per_year`),
    spread over the cap's benchmark consumption. `term_contribution_per_year` nets the same two figures,
    so a benchmark household's term recovers exactly its cost to serve.

    Returns None outside resi. Nothing in the commons splits an SME or I&C standing charge (a GAP), so
    no share of their cost to serve can be put on the unit rate. Their strike carries no line, as before.
    """
    if segment != "resi":
        return None
    from company.crm.renewal_advice_desk import standing_charge_opex_per_year
    from saas.cost_to_serve import fixed_overhead_gbp_per_year

    kwh = FIRST_TERM_OPEX_BENCHMARK_KWH[commodity][0][1]
    for starts, value in FIRST_TERM_OPEX_BENCHMARK_KWH[commodity]:
        if term_start[:10] >= starts:
            kwh = value
    unrecovered = (fixed_overhead_gbp_per_year(segment, commodity, term_start[:10])
                   - standing_charge_opex_per_year(commodity, term_start[:10]))
    return unrecovered * 1000.0 / kwh


def quote_first_term(
    *,
    segment: str,
    commodity: str,
    tariff_type: str,
    eac_kwh: int,
    term_start: str,
    observable_daily_prices: list[tuple[str, int, float]],
    published_policy_cost_per_mwh: float,
    published_network_cost_per_mwh: float,
    observable_published_forward: list[tuple[str, float]] | None = None,
) -> tuple[bool, str | None, float | None]:
    """`(quoted, reason, ex-VAT strike or None)` for one prospect's first term, asked before the win.

    The forward is this desk's own engine over the published daily history. A fixed term is struck
    on the cost of the company's hedge ladder instead (`laddered_forward` over the published
    12-month forward) wherever that ladder can be built: a fix is sold on the energy bought for it,
    not on today's spot. Before the published series covers a whole ladder (it starts 2021-02-08)
    the spot-led forward stands in. The strike is `strike_fixed_unit_rate`, the one every fixed
    term uses, plus `first_term_operating_cost_per_mwh`, the share of the company's cost to serve the
    unit rate must recover. A renewal (`quote_renewal`) does not carry that line yet. The gate is `should_attempt_acquisition` on the strike, or on the forward for a
    default tariff, which has no strike. With no forward there is no quote to price or refuse:
    `(True, "no_forward", None)`.
    """
    from saas.growth_mandate import should_attempt_acquisition

    try:
        fwd = _COMPANY_ENGINE.get_forward_price(
            commodity, term_start, _daily_feed(observable_daily_prices))
    except ValueError:
        return True, "no_forward", None
    rate = None
    if tariff_type == "fixed":
        ladder = (laddered_forward(observable_published_forward, term_start)
                  if observable_published_forward else None)
        rate = strike_fixed_unit_rate(
            tariff_type=tariff_type,
            company_forward_price_gbp_per_mwh=fwd if ladder is None else ladder, eac_kwh=eac_kwh,
            term_start=term_start, published_policy_cost_per_mwh=published_policy_cost_per_mwh,
            published_network_cost_per_mwh=published_network_cost_per_mwh, commodity=commodity,
        ).unit_rate_gbp_per_mwh
        opex = first_term_operating_cost_per_mwh(segment, commodity, term_start)
        if rate is not None and opex is not None:
            rate += opex
    attempt, reason = should_attempt_acquisition(
        segment, commodity, fwd, term_start, quoted_unit_rate_per_mwh=rate)
    return attempt, reason, rate


def quote_renewal(
    *,
    customer_id: str,
    term_start: date,
    notice_date: date,
    tariff_type: str,
    segment: str,
    eac_kwh: int,
    observable_price_records: list[dict],
    published_policy_cost_per_mwh: float,
    published_network_cost_per_mwh: float,
    prior_fixed_unit_rate: float | None,
    fallback_forward_price_gbp_per_mwh: float,
    published_svt_gbp_per_mwh: float | None,
    published_market_switching_multiplier: float,
) -> RenewalOffer:
    """Decide the company's offer for one renewal term.

    The world supplies only what a supplier genuinely has: who the customer is, when
    the term starts and when notice is served, which product and segment, the annual
    consumption on record, the published spot history any market participant can
    look up, the published levy and network schedules for that term, and the rate
    this customer is on today. Everything else here is the company's own.

    Side effect: the per-term PRICING_MOVE decision is logged (routine) or routed
    through the approval workflow (non-routine). That is a pure side effect on the
    decision LOG -- see `_route_pricing_move`; the returned rate is identical either
    way.
    """
    notice_date_str = notice_date.isoformat()
    term_start_str = term_start.isoformat()

    # The company's forward estimate uses market data observable at notice_date, not
    # at term_start: in a crisis it priced using pre-spike data, amplifying basis
    # risk. On a cold start the window is empty and the world's estimate is used --
    # the leak the module docstring names and the register records as owed.
    try:
        company_fwd = _COMPANY_ENGINE.get_forward_price(
            "electricity", notice_date_str, observable_price_records
        )
    except ValueError:
        company_fwd = fallback_forward_price_gbp_per_mwh

    # Phase 40a: pass-through tariffs lock only wholesale+margin; network and policy
    # are billed at actual rates at settlement (not locked at pricing time).
    # Phase 41a: flex tariffs have no locked unit rate -- only the markup is agreed
    # at signing. WHAT GETS LOCKED IS A PRODUCT DECISION, which is why it is decided
    # here rather than by the world that publishes the schedules.
    # KNIFE step 25 (§3t): that sequence is now `strike_fixed_unit_rate` above, so
    # electricity here and gas behind `request_fixed_unit_rate` run ONE
    # implementation of it rather than two copies that agreed by inspection.
    _strike = strike_fixed_unit_rate(
        tariff_type=tariff_type,
        company_forward_price_gbp_per_mwh=company_fwd,
        eac_kwh=eac_kwh,
        term_start=term_start_str,
        published_policy_cost_per_mwh=published_policy_cost_per_mwh,
        published_network_cost_per_mwh=published_network_cost_per_mwh,
        commodity="electricity",
    )
    unit_rate = _strike.unit_rate_gbp_per_mwh
    locked_policy = _strike.locked_policy_cost_gbp_per_mwh
    locked_network = _strike.locked_network_cost_gbp_per_mwh

    if unit_rate is not None:
        unit_rate = _apply_competitive_ceiling(
            unit_rate,
            segment=segment,
            company_fwd=energy_cost_per_metered_mwh(company_fwd, commodity="electricity",
                                                    as_of=term_start_str),
            locked_policy=locked_policy,
            locked_network=locked_network,
            published_svt_gbp_per_mwh=published_svt_gbp_per_mwh,
            published_market_switching_multiplier=published_market_switching_multiplier,
        )
        _route_pricing_move(
            customer_id=customer_id,
            term_start=term_start,
            term_start_str=term_start_str,
            notice_date=notice_date,
            tariff_type=tariff_type,
            segment=segment,
            company_fwd=company_fwd,
            eac_kwh=eac_kwh,
            locked_policy=locked_policy,
            locked_network=locked_network,
            unit_rate=unit_rate,
            prev_fixed_unit_rate=prior_fixed_unit_rate,
        )

    return RenewalOffer(
        unit_rate_gbp_per_mwh=unit_rate,
        company_forward_price_gbp_per_mwh=company_fwd,
        locked_policy_cost_gbp_per_mwh=locked_policy,
        locked_network_cost_gbp_per_mwh=locked_network,
        struck_unit_rate_gbp_per_mwh=_strike.unit_rate_gbp_per_mwh,
    )


def _route_pricing_move(
    customer_id: str,
    term_start: date,
    term_start_str: str,
    notice_date: date,
    tariff_type: str,
    segment: str,
    company_fwd: float,
    eac_kwh: int,
    locked_policy: float,
    locked_network: float,
    unit_rate: float,
    prev_fixed_unit_rate: float | None,
) -> None:
    """Log the per-term PRICING_MOVE governed decision.

    ROUTINE moves (the vast majority) log a single COMPLETED decision-event,
    exactly as the thin-start build did. A NON-ROUTINE move -- a fixed-rate
    increase of more than NON_ROUTINE_RATE_INCREASE_THRESHOLD versus the
    customer's previous fixed term -- is instead routed through A3's approval
    workflow (request_governance_approval -> record_governance_decision),
    recording a genuine pending->resolved pair with real latency on the
    bitemporal log. This gives A2's submit/resolve pending path its first
    LIVE-pipeline caller.

    OUTCOME-NEUTRAL by construction: this function is a pure side effect on the
    decision LOG. It never returns or mutates `unit_rate`; the caller applies
    the identical rate whichever branch runs. The approval is granted inside the
    42-day notice window (resolved_at is APPROVAL_LATENCY_DAYS after the
    notice-date submission, still weeks before term_start), so no pricing window
    ever closes on a pending request and no tariff is delayed, blocked, or
    altered. The outcome-AFFECTING version (a window closing while approval
    waits, which WOULD move margin) is a distinct, larger, later increment --
    deliberately not built here.
    """
    request = {
        "term_start": term_start_str,
        "tariff_type": tariff_type,
        "segment": segment,
    }
    is_non_routine = (
        prev_fixed_unit_rate is not None
        and prev_fixed_unit_rate > 0
        and (unit_rate - prev_fixed_unit_rate) / prev_fixed_unit_rate
        > NON_ROUTINE_RATE_INCREASE_THRESHOLD
    )
    if not is_non_routine:
        # GOVERNED_COMPANY_AND_THREE_LANES.md Part 1 (thin start, 2026-07-12):
        # the routine pricing-organ decision -- a single completed decision-
        # event. valid_time is the term the rate applies to; transaction_time is
        # notice_date, when the company actually priced it.
        log_decision_event(
            DecisionClass.PRICING_MOVE,
            entity_id=customer_id,
            request=request,
            context={
                "company_forward_price_gbp_per_mwh": company_fwd,
                "eac_kwh": eac_kwh,
                "locked_policy_cost_gbp_per_mwh": locked_policy,
                "locked_network_cost_gbp_per_mwh": locked_network,
            },
            decision={"unit_rate_gbp_per_mwh": unit_rate},
            rationale=(
                "cost-floor forward estimate plus standard risk premium "
                "(naked_fraction={:.2f}); routine, below any escalation threshold "
                "in this thin-start register".format(NAKED_FRACTION)
            ),
            valid_time=term_start,
            transaction_time=datetime.combine(notice_date, time(), tzinfo=timezone.utc),
        )
        return

    # Non-routine: route through A3's approval workflow. The context pack is
    # LINKS not prose (approval_interface enforces this before it can queue).
    increase_pct = (unit_rate - prev_fixed_unit_rate) / prev_fixed_unit_rate
    submitted_at = datetime.combine(notice_date, time(), tzinfo=timezone.utc)
    resolved_at = submitted_at + timedelta(days=APPROVAL_LATENCY_DAYS)
    # Idempotency / replay safety (PRODUCTION_READINESS_SCALE_ADDENDUM C-S2):
    # the module-level decision log is a shared singleton, reused across repeated
    # builds of the same customer within one process/test session (the routine
    # log_decision_event path tolerates this by appending harmlessly). If this
    # exact term's pricing decision is ALREADY resolved as-known-at the resolve
    # time -- a replayed/duplicate build -- routing again would append a second
    # pending whose resolve then collides with the prior decided event. A replay
    # must be harmless and reproduce identical state, so skip: the decision
    # already exists, decided, on the log. request/record use the shared
    # singleton (log defaulted), so the check reads that same singleton.
    existing = get_decision_log().as_known_at(
        resolved_at, customer_id, "decision_event:pricing_move", valid_time=term_start
    )
    if existing is not None and existing.value.status == "decided":
        return
    pack = ContextPack(
        links=(
            ContextLink(
                "Company forward-price estimate",
                "data://company/pricing/forward/{}".format(term_start_str),
            ),
            ContextLink(
                "Prior fixed-term unit rate",
                "data://company/pricing/prior_rate/{}".format(customer_id),
            ),
            ContextLink("Pricing-committee guidance", "site://director/door7/pricing"),
        ),
        recommendation=(
            "APPROVE renewal rate {:.1f}->{:.1f} GBP/MWh (+{:.0%} vs prior term) "
            "for {}".format(prev_fixed_unit_rate, unit_rate, increase_pct, customer_id)
        ),
    )
    request_governance_approval(
        DecisionClass.PRICING_MOVE,
        entity_id=customer_id,
        request={
            **request,
            "proposed_unit_rate_gbp_per_mwh": unit_rate,
            "prior_unit_rate_gbp_per_mwh": prev_fixed_unit_rate,
            "company_forward_price_gbp_per_mwh": company_fwd,
        },
        context_pack=pack,
        valid_time=term_start,
        submitted_at=submitted_at,
    )
    # The approver's verdict is an INPUT from outside the wall (the director now;
    # A4's sim-approver in tournament runs) -- here in the OUTCOME-NEUTRAL first
    # version it is granted within the effective window, so the applied rate is
    # unchanged. A later outcome-affecting increment would let this verdict/
    # timing actually move the tariff; that is explicitly not this pass.
    record_governance_decision(
        DecisionClass.PRICING_MOVE,
        entity_id=customer_id,
        valid_time=term_start,
        approved=True,
        rationale=(
            "non-routine rate increase (+{:.0%} vs prior fixed term, above the "
            "bill-shock threshold); approved WITHIN the 42-day notice window -- "
            "outcome-neutral, the applied tariff is unchanged".format(increase_pct)
        ),
        resolved_at=resolved_at,
    )

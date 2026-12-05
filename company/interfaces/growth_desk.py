"""Seam: the world reports the loss; the supplier decides whether to replace it.

KNIFE pass 3, `A_composition_lift` step 27, disposition register §3v. Cuts the
acquire-or-retain half of two crossings on `simulation/run_phase2b.py`:

  * `simulation.run_phase2b -> saas.growth_mandate`
  * `simulation.run_phase2b -> saas.ledger`

The overhead half of the same two modules is a SECOND, narrower door —
`company/interfaces/fixed_overhead.py` — and §3v argues why it is not this one.

WHAT THE WORLD WAS DOING THAT IS NOT THE WORLD'S. A customer leaving is the
world's fact and still arrives as one. Everything the world did NEXT was the
supplier's:

  * whether the portfolio is being grown, held flat or wound down (`MANDATE`);
  * what an acquisition attempt is worth spending (`COST_PER_ACQUISITION`, a
    per-segment table the world held in its own namespace);
  * whether to go to market at all when the cap would force the deal below
    wholesale cost (`should_attempt_acquisition`);
  * how much of a lost customer's replacement cost counts as value protected in
    its own retention guard;
  * and the SHAPE OF ITS OWN LEDGER ROWS — the world was constructing the
    supplier's acquisition-spend, gate and retention-cost events by hand.

Every one of those is a commercial judgement a real supplier makes and is
allowed to get WRONG, which is the belief-vs-truth gap the COUPLED TRIAD scores.
None is physics. So this is a DOOR and not a module move: unlike §3u's demand
response, nothing here is misfiled — `saas/growth_mandate.py` and
`saas/ledger.py` are on the correct side of the wall already and have five other
company-side consumers. What was wrong was the world reaching THROUGH them.

THE TABLES ARE DELIBERATELY NOT RE-EXPORTED HERE. `COST_PER_ACQUISITION` and
`FIXED_COST_MONTHLY` are per-market quantities; the portability law's rule 2
(`tests/architecture/test_market_at_the_seams.py`) refuses those on a seam
surface, and a second market sets both for itself. The door returns a BUDGET for
one named segment — a decided number, not the decision table — and the imports
that produce it are made inside the function bodies rather than at module scope.
That is the same measured device as `company/interfaces/renewal_rate_chain.py`:
a module-level import would put the table in this module's namespace, so a
caller could reach it THROUGH the door while the epistemic ratchet stayed green,
because the import still terminates on the exempt seam package.

Controls: `tests/company/interfaces/test_growth_desk_seam.py`.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

__all__ = [
    "AcquisitionDecision",
    "book_acquisition_gate",
    "book_acquisition_spend",
    "book_retention_cost",
    "book_retention_holdout",
    "book_retention_offer",
    "broker_commission_schedule",
    "decide_acquisition",
    "FirstTermQuote",
    "quote_first_term",
    "growth_mandate_label",
    "mandate_permits_replacement",
    "new_retention_holdout",
    "replacement_cost_avoided_gbp",
    "retention_blind_holdout_draws",
    "retention_cut_share_at_price_match",
    "retention_engagement",
    "retention_holdout_by_desk",
    "retention_offer_can_buy_anything",
    "retention_save_holdout_draws",
    "retention_value_protected",
    "retention_value_at_save_rate_lower_bound",
    "retention_value_weighed_by_save_odds",
    "save_odds_kind",
]


@dataclass(frozen=True)
class AcquisitionDecision:
    """What the supplier decided to do about one lost supply point.

    The standing MANDATE is deliberately NOT a field here — it is
    `mandate_permits_replacement()`, asked earlier and separately, and the split
    is load-bearing rather than tidy. The mandate is a portfolio stance that
    needs nothing about the customer; the gate is a per-attempt affordability
    judgement that needs the segment, the commodity and this term's forward. The
    two also produce DIFFERENT artefacts — a mandate that forbids replacement
    books nothing at all, while a gate refusal books a zero-amount gate event so
    the suppression stays visible in the ledger. One combined flag would lose
    which of the two suppressed an attempt, and asking one combined question
    would force the world to look the customer up before it is entitled to.
    """

    attempt: bool
    gate_reason: str | None
    budget_gbp: float


def growth_mandate_label() -> str:
    """The supplier's standing portfolio stance, for its own run record.

    A LABEL, for reporting only: the world must not branch on this string. Ask
    `mandate_permits_replacement()` whether replacement is allowed, and
    `decide_acquisition` whether this particular attempt goes ahead.
    """
    from saas.growth_mandate import MANDATE

    return MANDATE


def mandate_permits_replacement() -> bool:
    """May the supplier go to market at all to replace a loss?

    False only under a wind-down mandate. This is the question the world used to
    answer for itself by comparing the mandate string to the literal `"shrink"`
    — which meant the world both held the stance and knew which of its values
    meant stop.
    """
    from saas.growth_mandate import MANDATE

    return MANDATE != "shrink"


def decide_acquisition(
    *,
    segment: str,
    commodity: str,
    company_fwd_gbp_per_mwh: float,
    term_start: str,
    quoted_unit_rate_per_mwh: float | None = None,
) -> AcquisitionDecision:
    """Ask the supplier whether to go to market to replace a lost supply point.

    Keyword-only on purpose — four same-shaped scalars in a row is how a caller
    swaps `segment` and `commodity` without either side noticing.

    Every parameter is a plain value or an observable the world already holds:
    the segment and commodity of the point that was lost, the term's start, and
    the supplier's OWN forward — not the world's. There is deliberately no
    parameter through which a caller could supply, or reach, the per-segment
    cost table or the cap lookup behind the gate.

    `quoted_unit_rate_per_mwh` is the supplier's OWN strike for this commodity on this day,
    when the caller holds one. The gate prices it against the default; without it the forward
    stands in (see `should_attempt_acquisition`).
    """
    from saas.growth_mandate import cost_per_acquisition_gbp, should_attempt_acquisition

    budget_gbp = cost_per_acquisition_gbp(segment)
    attempt, gate_reason = should_attempt_acquisition(
        segment, commodity, company_fwd_gbp_per_mwh, term_start,
        quoted_unit_rate_per_mwh=quoted_unit_rate_per_mwh,
    )
    return AcquisitionDecision(
        attempt=attempt,
        gate_reason=gate_reason,
        budget_gbp=budget_gbp,
    )


@dataclass(frozen=True)
class FirstTermQuote:
    """The supplier's quote to one prospect, asked before the world decides the win.

    `quoted` False is a decline: no quote is issued and `reason` names why. `unit_rate_per_mwh` is
    the ex-VAT strike, or None where there is none: a default-tariff quote (its rate is the cap), or
    no company forward to strike from (`reason` "no_forward"). Neither of those is a decline.
    """

    quoted: bool
    reason: str | None
    unit_rate_per_mwh: float | None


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
) -> FirstTermQuote:
    """Strike a prospect's first-term rate and decide whether to quote it at all.

    The world hands over what any market participant holds: the prospect, the day, the published
    daily spot history as `(date, count, mean)` rows, the published 12-month forward as
    `(knowable_from, GBP/MWh)` rows, and the published levy and network costs.
    The forward, the strike and the no-offer rule are the company's, and they run behind the door
    (`company.pricing.renewal_desk.quote_first_term`). The no-offer rule is the same
    `should_attempt_acquisition` the replacement path asks through `decide_acquisition`.
    """
    from company.pricing.renewal_desk import quote_first_term as _quote

    quoted, reason, rate = _quote(
        segment=segment, commodity=commodity, tariff_type=tariff_type, eac_kwh=eac_kwh,
        term_start=term_start, observable_daily_prices=observable_daily_prices,
        published_policy_cost_per_mwh=published_policy_cost_per_mwh,
        published_network_cost_per_mwh=published_network_cost_per_mwh,
        observable_published_forward=observable_published_forward,
    )
    return FirstTermQuote(quoted, reason, rate)


def broker_commission_schedule(
    *, settled_records: list[dict[str, Any]], customers: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """The ONGOING half of business acquisition cost, as a monthly schedule.

    R2 of WORKER_FINDING_THE_SOURCED_ACQUISITION_MODEL_IS_UNWIRED_AND_THE_INVENTED_ONE_IS_LIVE
    (2026-08-28). Business acquisition used to cost the world a flat, invented £400 at signup;
    it now costs a sourced broker trail per kWh billed, over the life of the contract. That
    accrual is the supplier's own cost model over its own billed volume, so it comes through
    this door for the same reason the one-off did — the world hands over the settled records
    and the segment list, and takes back a decided schedule, never the rate table.

    Returns `[{month, amount_gbp}, ...]` for `close_the_books(broker_commission_events=...)`.
    """
    from saas.opex_ledger import build_broker_commission_ledger_events

    return build_broker_commission_ledger_events(settled_records, customers)


def replacement_cost_avoided_gbp(*, segment: str, counted_in_guard: bool) -> float:
    """What retaining this customer saves the supplier in replacement spend.

    `counted_in_guard` is the supplier's own policy switch
    (`policy.include_acq_cost_saved_in_guard`), passed as a plain bool so the
    world never has to hold a policy object to ask the question. The frozen
    NAIVE baseline sets it False — the pre-Phase-15b margin-only guard — and
    this function then returns 0.0 rather than the segment's cost, which is the
    whole of that policy's effect.

    KNOWN UNDERSTATEMENT FOR BROKER-ACQUIRED SEGMENTS (2026-08-28, roadmap R1/R2). Since
    business acquisition became a per-kWh trail rather than a one-off, this returns 0.0 for
    SME and I&C — and that is too little rather than merely different. Losing a business
    customer really does avoid a replacement cost: the trail a broker would earn on whoever
    replaces them, over that contract's life. So the guard now credits a business retention
    with nothing, and business offers are harder to justify than they should be.

    NOT PAPERED OVER WITH A GUESS. Pricing it properly needs the replacement's volume, which
    this signature does not carry — `broker_commission_gbp(kwh, band)` would answer it exactly
    if the caller passed the EAC it already holds (`run_phase2b`'s `eac_for_ret`). That is a
    seam change and is filed rather than smuggled in here. Until then the number is
    conservative in the direction that costs us offers, which is the safe direction for a
    figure that authorises spending.
    """
    if not counted_in_guard:
        return 0.0

    from saas.growth_mandate import cost_per_acquisition_gbp

    return cost_per_acquisition_gbp(segment)


def book_acquisition_spend(
    *,
    billing_account: str,
    event_date: str,
    amount_gbp: float,
    won: bool,
    segment: str,
) -> dict[str, Any]:
    """The supplier books what the attempt cost it — win or lose."""
    from saas.ledger import make_acquisition_spend_event

    return make_acquisition_spend_event(billing_account, event_date, amount_gbp, won, segment)


def book_market_stabilisation_charge(
    *,
    billing_account: str,
    event_date: str,
    fuel: str,
    amount: float,
) -> dict[str, Any]:
    """The supplier books the MSC the industry charged it on a win, as it would book an invoice.

    The amount is the world's: Ofgem's weekly rate times the meter's EAC or AQ
    (`simulation.market_stabilisation_charge`). The company receives the charge, never the rate
    table, so nothing here can price a quote off it.
    """
    from saas.ledger import make_market_stabilisation_charge_event

    return make_market_stabilisation_charge_event(billing_account, event_date, fuel, amount)


def book_acquisition_gate(
    *,
    billing_account: str,
    event_date: str,
    segment: str,
    gate_reason: str | None,
) -> dict[str, Any]:
    """The supplier records that it declined to attempt, and why.

    A zero-amount row rather than silence, and the distinction matters: a
    suppressed acquisition that books nothing is indistinguishable in the ledger
    from a period with no losses. The shape is pinned by
    `tests/company/interfaces/test_growth_desk_seam.py` against the literal dict
    `run_phase2b` built inline before this door existed — including the absence
    of a `transaction_id`, which the spend and retention rows both carry and
    this one has never had.
    """
    return {
        "event_type": "acquisition_gate_event",
        "timestamp": event_date,
        "billing_account": billing_account,
        "segment": segment,
        "amount_gbp": 0.0,
        "acquisition_won": False,
        "gate_reason": gate_reason,
    }


def book_retention_cost(
    *,
    billing_account: str,
    event_date: str,
    cost_gbp: float,
    company_churn_estimate: float,
) -> dict[str, Any]:
    """The supplier books the discount it gave away to keep a customer.

    `company_churn_estimate` is the supplier's OWN belief at the moment of the
    offer, carried onto the row so the belief that justified the spend can later
    be scored against what actually happened. It is not, and must never be, the
    world's churn draw.
    """
    from saas.ledger import make_retention_cost_event

    return make_retention_cost_event(
        billing_account, event_date, cost_gbp, company_churn_estimate
    )


@dataclass(frozen=True)
class GrowthCampaignPlan:
    """The supplier's answer to "how many homes can we go and quote this year?".

    `wins_capital_allows` and `wins_rate_allows` are BOTH reported, and keeping them apart
    is the point: for the published company they differ by two orders of magnitude, and one
    number would hide that the balance sheet is not what limits this book.
    """

    quotes: int
    budget_gbp: float
    wins_capital_allows: int
    wins_rate_allows: int
    binding: str
    headroom_gbp: float
    #: What the supplier assumed its conversion was when it started, what its own quote book has
    #: since told it (None until it has issued enough quotes to have a rate), and which of the two
    #: this year's plan was actually built on. Reported so the growth curve can be read as a
    #: belief being corrected rather than a number that moved.
    believed_win_rate: float | None = None
    realised_win_rate: float | None = None
    planning_on: str = "belief"
    #: Which of the capital constraint's three periods `as_of` fell in -- "none", "plan_ahead"
    #: or "binding" -- or `None` if the caller gave no `as_of`. Reported so a reader can tell a
    #: year with no capital constraint at all from one where the company chose to meet a target
    #: not yet enforceable, without comparing two dates themselves.
    capital_target_basis: str | None = None


def plan_growth_campaign_year(
    *,
    net_assets_gbp: float,
    accounts_held: int,
    quotes_issued_to_date: int = 0,
    wins_to_date: int = 0,
    as_of: str | None = None,
) -> GrowthCampaignPlan:
    """Ask the supplier how large an acquisition campaign it will run this year.

    `as_of` (an ISO date string, default `None`) is the one new scalar this seam carries since
    the capital constraint itself was dated (2026-10-12): a real supplier knows today's date,
    and the regulator's decided figure is public, so the world passes only the date and the
    company side resolves what it means. Nothing about the figure, its decided date or its
    binding date crosses here -- exactly the same shape as every other scalar this function
    already carries.

    THE SEAM, AND WHY THIS FUNCTION EXISTS RATHER THAN A DIRECT IMPORT (2026-08-24, atom
    PB3). `simulation/live_population.py` assembles the run's book and needs the supplier's
    quote budget to do it. The obvious move -- `from saas.growth_mandate import
    growth_quote_budget` inside the seam module -- was written, and
    `tests/architecture/test_epistemic_wall_ratchet.py::test_no_new_sim_reads_company` caught
    it as a new SIM->company crossing. It was right to: the ratchet's own message offers two
    answers, allowlist it or route it through the seam, and an allowlist entry for a crossing
    that has a perfectly good seam sitting next to it is how a wall becomes a formality.

    WHAT CROSSES, AND WHAT DOES NOT. Two plain scalars go in -- what the supplier holds and
    how many accounts it has, both of which the world already knows because it is the world
    that settles them. A decision comes back. Nothing here exposes the MCR constant, the
    capital share, the growth-rate cap, or the per-segment cost table, and there is
    deliberately no parameter through which a caller could reach one; the same rule
    `decide_acquisition` above is built on.

    WHY THIS DOES NOT CONSULT `MANDATE`, which looks like an omission and is not. Module-level
    `MANDATE` is "flat" and governs the REPLACEMENT path -- whether the supplier goes to market
    when an account churns (`mandate_permits_replacement`). Whether this world contains a
    supplier that runs acquisition campaigns at all is a different question and a CURRICULUM
    one: it is decided in `docs/design/curriculum/book_growth_activation.json`, default OFF,
    on exactly the terms `SE_DRAW_POPULATION` already sets, and it is the director's under
    R13. So the caller has already established that a campaign is happening before it gets
    here; what it is asking is how big a one this balance sheet supports. Answering "none,
    because MANDATE says flat" would let a company constant silently veto a curriculum act,
    and the two would then disagree with no way to tell which was meant.
    """
    from saas.growth_mandate import growth_quote_budget

    # The two counts are the company's OWN books -- quotes it issued, accounts it won -- so they
    # travel INWARD across this seam exactly as `net_assets_gbp` and `accounts_held` do. Nothing
    # about who won, or why, or which homes were on offer comes back the other way; the world
    # still decides every outcome, and the company still only ever learns the totals it booked.
    plan = growth_quote_budget(
        "grow", net_assets_gbp, accounts_held,
        quotes_issued_to_date=quotes_issued_to_date, wins_to_date=wins_to_date,
        as_of=as_of,
    )
    return GrowthCampaignPlan(
        quotes=plan["quotes"],
        budget_gbp=plan["budget_gbp"],
        wins_capital_allows=plan["wins_capital_allows"],
        wins_rate_allows=plan.get("wins_rate_allows", 0),
        binding=plan["binding"],
        headroom_gbp=plan["headroom_gbp"],
        believed_win_rate=plan.get("believed_win_rate"),
        realised_win_rate=plan.get("realised_win_rate"),
        planning_on=plan.get("planning_on", "belief"),
        capital_target_basis=plan.get("capital_target_basis"),
    )


def quote_cost_gbp(*, segment: str) -> float:
    """What issuing one quote costs the supplier. A scalar, not the table.

    `plan_growth_campaign_year` returns a whole-campaign budget; the campaign also has to
    bill each quote as it is issued, won or lost. Handing back one number per segment keeps
    the cost model itself on the company side, which is the same trade
    `run_acquisition_funnel` made when it stopped importing that table and took the cost as
    an argument instead (KNIFE pass 3, `B6_cpa_is_company_accounting`).

    Since 2026-08-28 the number is the SOURCED PCS commission rather than the invented
    £150/£400 table, and it is 0.0 for a broker-acquired segment — that segment's cost is a
    per-kWh trail accrued at billing time, not a per-quote spend
    (`saas.growth_mandate.cost_per_acquisition_gbp`).
    """
    from saas.growth_mandate import cost_per_acquisition_gbp

    return cost_per_acquisition_gbp(segment)


def retention_engagement(account_id: str, as_of: str, *, terms, departures, channel_by_account,
                         fuel: str, contract_length_days: int) -> float | None:
    """C29: the supplier's belief that this account looks at all at its renewal, or `None`.

    The world hands over the supplier's own term rows and renewal departures, as DATA, and the
    channels it has read through the seam; it takes back one number. The fit and its point-in-time
    cut are `company.crm.engagement_estimate.engagement_at`'s.
    """
    from company.crm.engagement_estimate import engagement_at

    est = engagement_at(account_id, as_of, terms=terms, departures=departures,
                        channel_by_account=channel_by_account, fuel=fuel,
                        contract_length_days=contract_length_days)
    return None if est is None else est.estimate


def retention_value_protected(expected_margin: float | None, acq_cost_saved: float,
                                  engagement: float | None, *,
                                  default_belief_rate: float | None = None,
                                  billed: float = 0.0) -> float | None:
    """What the retention guard weighs against the offer's cost. Unweighted when `engagement` is
    `None`, and un-netted when `default_belief_rate` is `None`: both are every standing policy.

    The charge is the company's own learned bad-debt rate per unit of money billed, times the
    term's billing on the base the value arm falls back to (`value_based_renewal`, unit rate x EAC).
    Standing charge and VAT are outside that base, so the charge is understated and the guard errs
    towards offering.

    `None` where the term has no contribution (`term_contribution_per_year`: no locked costs on
    the term), so there is nothing to weigh and no offer, never a value of zero.
    """
    from company.crm.engagement_estimate import value_protected

    if expected_margin is None:
        return None
    charge = retention_bad_debt_charge(default_belief_rate, billed) or 0.0
    return value_protected(expected_margin - charge, acq_cost_saved, engagement)


def retention_value_weighed_by_save_odds(value_protected: float | None, *, belief: float,
                                         ending_term_type: str | None,
                                         renewal_year: int | None) -> tuple[float | None, float | None, str]:
    """(2026-10-22) What the guard weighs once it asks whether an offer can save anything: the
    belief at the roll x the company's own save rate for this ending-term type x the value the
    guard protects. Returns `(value, save_rate, reason)`.

    Where the company has no closed offers of this type to learn from, `value_protected` comes back
    unweighed with the reason, so the standing guard decides while evidence accrues. The save rate
    is `CompetitivePressureLedger.retention_save_rate`; the knowledge is
    `docs/market_research/a_save_offer_against_the_switching_rules_and_the_seam.md` §9.
    """
    from company.crm.competitive_pressure import active_pressure_ledger

    if value_protected is None:
        return None, None, "no value to protect"
    ledger = active_pressure_ledger()
    if ledger is None:
        return value_protected, None, "no pressure ledger in scope"
    rate, reason = ledger.retention_save_rate(ending_term_type, renewal_year)
    if rate is None:
        return value_protected, None, reason
    return max(0.0, min(1.0, belief)) * rate * value_protected, rate, reason


#: The two sides of the published default a save-odds stratum is keyed on (`save_odds_kind`).
BELOW_THE_PUBLISHED_DEFAULT = "below_the_published_default"
AT_OR_ABOVE_THE_PUBLISHED_DEFAULT = "at_or_above_the_published_default"


def save_odds_kind(ending_term_type: str | None, *, split: bool, renewal_rate: float | None,
                   commodity: str, on: str, domestic: bool) -> str | None:
    """(2026-12-05) The ledger key the save-odds guard learns and reads its save rate under.

    Off, or wherever the side cannot be read, this is the ending-term type unchanged. On, the type
    gains the side of the published default this renewal's own rate sits on, both ex-VAT
    (`renewal_rate_chain.cap_ceiling_ex_vat`, net of the EPG because that was the household's
    alternative bill). Only the sign is used, so no threshold is chosen. The side cannot be read
    before the cap (2019), on a non-domestic leg, or with no rate. In those cases the key stays the
    bare type. Knowledge: §9h of
    `docs/market_research/a_save_offer_against_the_switching_rules_and_the_seam.md`.
    """
    from datetime import date

    from company.pricing.renewal_rate_chain import cap_ceiling_ex_vat

    if not split or ending_term_type is None or renewal_rate is None or not domestic:
        return ending_term_type
    default = cap_ceiling_ex_vat(commodity, date.fromisoformat(on[:10]), multi_register=False)
    if default is None or default <= 0.0:
        return ending_term_type
    side = (BELOW_THE_PUBLISHED_DEFAULT if renewal_rate < default
            else AT_OR_ABOVE_THE_PUBLISHED_DEFAULT)
    return f"{ending_term_type}|{side}"


#: The desk's churn estimate over which the retention guard weighs an offer at all. NAMED
#: SIMPLIFICATION (origin declared 2026-11-18; the number dates from Phase 12b, f9a22843d3,
#: 2026-06-21, and nothing in the knowledge layer, the commons or the market research sources it). A
#: fixed level on a score stands in for selecting on the offer's expected profit (the profit form,
#: knowledge §11c). To do it properly: let the value test carry the estimate
#: (`retention_skips_the_belief_threshold_when_save_odds_weigh`), or read the cut on a calibrated
#: scale. The error runs with the estimate's level, not one way: on the twin's estimate (observed over
#: expected 0.20 on pair 11111/22222) 0.30 sits near a 6% realised risk and admits a third of the
#: book; on candidate A's (0.46) the same cut excludes most of that third (THE_VALUE_TEST_REDESIGN
#: §12c, §12e). Moved here from the run loop, which imports it, because the cut is the supplier's.
RETENTION_THRESHOLD = 0.30

#: The cut `retention_cut_at_the_flips` moves the guard to. A MEASUREMENT, not a sourced number:
#: the lowest cut that reaches 6 of the 9 value-arm flips offline, read from candidate A's own
#: `desk_belief_by_arm` on pair 11111/22222 (offered share 35.6% against 29% at 0.30). Its origin
#: is `docs/design/THE_VALUE_TEST_REDESIGN.md` §12f, whose bars grade it; nothing outside that book
#: says 0.12 is right for any other.
RETENTION_THRESHOLD_AT_THE_FLIPS = 0.12


def retention_threshold(cut_at_the_flips: bool) -> float:
    """(2026-11-19) The churn-belief cut the guard reads: the standing 0.30, or §12f's 0.12."""
    return RETENTION_THRESHOLD_AT_THE_FLIPS if cut_at_the_flips else RETENTION_THRESHOLD


def retention_tier_share(policy, belief: float, *, cut_at_the_flips: bool) -> float:
    """(2026-11-19) The tier's cut share for this belief. With §12f's cut on, a belief between 0.12
    and the lowest tier's floor takes the lowest tier's share. Without that, the tier table is a
    second cut at 0.30: such a renewal passes the 0.30 cut, is sized at 0%, and gets no offer, so
    moving the cut alone reaches none of the flips. Off, this is `retention_discount_for_risk`."""
    share = policy.retention_discount_for_risk(belief)
    if share > 0.0 or not cut_at_the_flips or belief <= RETENTION_THRESHOLD_AT_THE_FLIPS:
        return share
    tiers = policy.retention_tiers
    return min(d for _, d in tiers) if tiers else share


def retention_cutoff_belief(belief: float, *, calibrate: bool, account_id: str | None,
                            renewal_year: int | None) -> tuple[float, str]:
    """(2026-11-18) The belief the retention cutoff reads: `(belief, reason)`.

    Off, the belief as given and nothing booked. On, the belief scaled in survival space by the
    observed-over-expected of the cutoff's own belief on the company's closed renewal years
    (`CompetitivePressureLedger.cutoff_belief_multiplier`), then this renewal is booked for later
    years. Only the cutoff reads the result. `THE_VALUE_TEST_REDESIGN.md` §12e; knowledge §11g.
    """
    from company.crm.churn_desk import condition_on_ending_term
    from company.crm.competitive_pressure import active_pressure_ledger

    if not calibrate:
        return belief, "the cutoff reads the belief as given"
    ledger = active_pressure_ledger()
    if ledger is None:
        return belief, "no pressure ledger in scope"
    multiplier, reason = ledger.cutoff_belief_multiplier(renewal_year)
    ledger.observe_cutoff_belief(renewal_year, account_id, belief)
    if multiplier is None:
        return belief, reason
    return condition_on_ending_term(belief, multiplier), reason


#: Why a renewal was or was not weighed for an offer at all (2026-11-17). Ahead of the value test.
CONSIDERED_OVER_THE_BELIEF_THRESHOLD = "the_belief_is_over_the_threshold"
CONSIDERED_ON_THE_SAVE_ODDS = "the_save_odds_carry_the_belief"
NOT_CONSIDERED_UNDER_THE_BELIEF_THRESHOLD = "the_belief_is_under_the_threshold"


def retention_considers_the_renewal(belief: float, *, threshold: float, skip_threshold: bool,
                                    ending_term_type: str | None,
                                    renewal_year: int | None) -> tuple[bool, str]:
    """(2026-11-17) Whether the retention guard weighs an offer on this renewal at all:
    `(considered, reason)`.

    Over the fixed churn-belief cutoff, always. Under it, only where the policy skips the cutoff
    AND the company has a learned save rate for this ending-term type, because then the value
    test already weighs belief x save rate x value protected (the profit form, knowledge §11c),
    and the cutoff only throws away renewals that test would have priced. While the rate is
    unlearned the weighing falls back to the unweighed value, which carries no belief, so the
    cutoff stays the selection rule until evidence exists. Knowledge:
    `docs/market_research/a_save_offer_against_the_switching_rules_and_the_seam.md` §11.
    """
    from company.crm.competitive_pressure import active_pressure_ledger

    if belief > threshold:
        return True, CONSIDERED_OVER_THE_BELIEF_THRESHOLD
    if not skip_threshold:
        return False, NOT_CONSIDERED_UNDER_THE_BELIEF_THRESHOLD
    ledger = active_pressure_ledger()
    if ledger is None:
        return False, f"{NOT_CONSIDERED_UNDER_THE_BELIEF_THRESHOLD}: no pressure ledger in scope"
    rate, reason = ledger.retention_save_rate(ending_term_type, renewal_year)
    if rate is None:
        return False, f"{NOT_CONSIDERED_UNDER_THE_BELIEF_THRESHOLD}: {reason}"
    return True, CONSIDERED_ON_THE_SAVE_ODDS


#: Why the lower-bound guard made no offer, by the part of its partition that refused. The run
#: logs these as `no_offer_reason`.
SAVE_RATE_NOT_LEARNED = "the_save_rate_is_not_yet_learned"
SAVE_RATE_INTERVAL_INCLUDES_ZERO = "the_save_rate_interval_includes_zero"
SAVE_RATE_LOWER_BOUND_DOES_NOT_PAY = "the_save_rate_lower_bound_does_not_pay"


def save_rate_lower_bound_decides(interval: tuple[float, float, float] | None, *,
                                  belief: float, value_protected: float | None,
                                  offer_cost: float) -> tuple[bool, str | None]:
    """(2026-10-22) The guard that acts on what its save rate can show and no more:
    `(offer, refusal)`. An offer only where belief x the interval's LOWER bound x the value
    protected exceeds the offer's cost. No offer while there is no interval, none where the
    interval includes zero, and none where the lower bound is above zero but does not pay; each
    refusal is named. Knowledge: §9f of
    `docs/market_research/a_save_offer_against_the_switching_rules_and_the_seam.md`."""
    if interval is None or value_protected is None:
        return False, SAVE_RATE_NOT_LEARNED
    lower = interval[1]
    if lower <= 0.0:
        return False, SAVE_RATE_INTERVAL_INCLUDES_ZERO
    if max(0.0, min(1.0, belief)) * lower * value_protected <= offer_cost:
        return False, SAVE_RATE_LOWER_BOUND_DOES_NOT_PAY
    return True, None


def retention_value_at_save_rate_lower_bound(
        value_protected: float | None, *, belief: float, ending_term_type: str | None,
        renewal_year: int | None, offer_cost: float,
) -> tuple[float | None, tuple[float, float, float] | None, str | None, str]:
    """The run's door to `save_rate_lower_bound_decides`: `(value, interval, refusal, reason)`.
    `value` is belief x lower bound x value protected where the guard offers, and `None` where it
    refuses, so the caller's value test can never offer on a refusal. `reason` is the ledger's."""
    from company.crm.competitive_pressure import active_pressure_ledger

    ledger = active_pressure_ledger()
    if ledger is None:
        interval, reason = None, "no pressure ledger in scope"
    else:
        interval, reason = ledger.retention_save_rate_interval(ending_term_type, renewal_year)
    offers, refusal = save_rate_lower_bound_decides(
        interval, belief=belief, value_protected=value_protected, offer_cost=offer_cost)
    if not offers:
        return None, interval, refusal, reason
    return max(0.0, min(1.0, belief)) * interval[1] * value_protected, interval, None, reason


def book_retention_offer(*, renewal_year: int | None, ending_term_type: str | None,
                         account_id: str, belief: float) -> None:
    """Book an offer the guard made, so `retention_value_weighed_by_save_odds` can learn from its
    outcome. The world reports the loss through the same ledger, by the company's own account id."""
    from company.crm.competitive_pressure import active_pressure_ledger

    ledger = active_pressure_ledger()
    if ledger is not None:
        ledger.observe_retention_offer(renewal_year, ending_term_type, account_id, belief)


def retention_save_holdout_draws(account_id: str, event_date: str) -> bool:
    """(2026-10-22) Whether the company's own coin holds this renewal out, of the ones the guard
    would offer on, at `competitive_pressure.SAVE_HOLDOUT_SHARE` (derived on
    `docs/market_research/a_save_offer_against_the_switching_rules_and_the_seam.md` §9e). Arms the
    run's ledger to read its save rate against the holdout, so a run that holds out can never learn
    the rate from the belief instead."""
    from company.crm.competitive_pressure import active_pressure_ledger, save_holdout_draws

    ledger = active_pressure_ledger()
    if ledger is not None:
        ledger.arm_save_holdout()
    return save_holdout_draws(account_id, event_date)


def retention_blind_holdout_draws(account_id: str, event_date: str) -> bool:
    """(2026-11-21, B8) Whether the company's own blind coin withholds the proactive retention
    approach from this renewal, drawn BEFORE any treatment is decided: over every renewal the desk
    considers, ahead of the cut, the guard and either other coin, so no decision of the desk's
    chooses who is in it. The share is the power-derived `competitive_pressure.SAVE_HOLDOUT_SHARE`,
    not one picked from practice (none is published:
    `docs/market_research/retention_slope_per_pound_of_renewal_cut.md` §3.5). It withholds the
    approach only; the re-fix tariff and the end-of-fix notice are the same on both arms."""
    from company.crm.competitive_pressure import BLIND_RETENTION_HOLDOUT_COIN, save_holdout_draws

    return save_holdout_draws(account_id, event_date, coin=BLIND_RETENTION_HOLDOUT_COIN)


#: Why a renewal is kept out of the blind coin, in the order they are asked. Each is a thing this
#: supplier holds in its own books: its PSR register (the household told it), its Breathing Space
#: register, and the arrears state of its own receivable. A held renewal's gain is information,
#: and M3 puts comfort and health as a floor no gain justifies breaching. SLC 0.3 asks a supplier
#: to take a Vulnerable Situation into account in all it does; the 2023 Consumer Standards ask it
#: to act once it has reason to think a customer is in payment difficulty. Knowledge page:
#: `docs/market_research/a_randomised_retention_holdout_and_customers_in_payment_difficulty_*.md`
#: (2026-12-01). A payment plan has no state of its own at the renewal read: its balance stays
#: on the receivable, so it reads as arrears (GAP on the page: not verified per plan).
BLIND_HOLDOUT_EXEMPTIONS = ("psr_registered", "breathing_space", "arrears_worsening",
                            "arrears_steady")


def retention_blind_holdout_exemption(*, arrears_state: str | None, moratorium_active: bool,
                                      psr_registered: bool) -> str | None:
    """(2026-12-01, B8) Why the blind coin must not be flipped on this renewal, or None if it may.
    An exempt renewal is treated as if no experiment ran: it gets the approach the desk decides,
    and it is in neither arm, so the estimate is read on the narrower population and the book says
    so. `unknown` arrears (an account never billed) does not exempt: nothing was observed."""
    from company.crm.churn_model import ARREARS_STATE_IN_ARREARS_STEADY, ARREARS_STATE_WORSENING

    if psr_registered:
        return "psr_registered"
    if moratorium_active:
        return "breathing_space"
    if arrears_state == ARREARS_STATE_WORSENING:
        return "arrears_worsening"
    if arrears_state == ARREARS_STATE_IN_ARREARS_STEADY:
        return "arrears_steady"
    return None


def blind_holdout_exempt_by_year(exempt_rows) -> dict[str, dict[str, int]]:
    """The exempt renewals per year and reason, for the book beside the blind estimate."""
    out: dict[str, dict[str, int]] = {}
    for row in exempt_rows or ():
        reason = row["exempt"]
        if reason not in BLIND_HOLDOUT_EXEMPTIONS:
            raise ValueError(f"a blind-holdout exemption names no reason the desk has: {reason!r}")
        year = out.setdefault(str(row["event_date"])[:4], {})
        year[reason] = year.get(reason, 0) + 1
    return dict(sorted(out.items()))


def book_retention_holdout(*, renewal_year: int | None, ending_term_type: str | None,
                           account_id: str, belief: float) -> None:
    """Book a renewal the coin held out, so its loss reaches `retention_save_rate` beside the
    offered ones. The world reports the loss through the same ledger, by the company's own id."""
    from company.crm.competitive_pressure import active_pressure_ledger

    ledger = active_pressure_ledger()
    if ledger is not None:
        ledger.observe_retention_holdout(renewal_year, ending_term_type, account_id, belief)


#: The two retention desks a book reports a holdout for: the renewal offer (B8 L3's coin,
#: `discovered_price_sensitivity.holdout_arm`) and the save offer's own coin
#: (`competitive_pressure.save_holdout_draws`).
RETENTION_DESKS = ("renewal_offer", "save_offer")


def retention_holdout_by_desk(*, renewal_offer_holdout: bool, renewal_offer_outcomes=(),
                              save_rate_holdout_on: bool, save_offer_sums=None,
                              blind_approach_rows=None, blind_approach_exempt_rows=()) -> dict:
    """(2026-11-21, B8) Per retention desk: whether it held anyone out, and if it did, per renewal
    year, both arms, how many of each were retained and the interval on the difference.

    A desk with no holdout says so with its reason, never with an empty table: a treatment with no
    held-out twin cannot say it did anything, and the book must show which desks are in that state.
    `save_offer_sums` is `(offered_sums, holdout_sums)`, the ledger's per (ending-term type, year)
    counts; retained there means not lost at that renewal.

    `blind_approach_rows` (None unless `retention_holdout_drawn_blind_before_treatment` is on, so a
    standing book is unchanged): the blind coin's rows over every considered renewal, read as
    intention to treat. "treated" is approachable, whether or not the guard then offered."""
    from company.pricing.discovered_price_sensitivity import RetentionHoldout, holdout_table_row

    off = "{} is off on this policy, so the desk held no renewal out and its uplift is unmeasured"
    out: dict[str, dict] = {}
    if renewal_offer_holdout:
        out["renewal_offer"] = {"assigned": True, "by_year": RetentionHoldout.holdout_rows_by_year(
            renewal_offer_outcomes)}
    else:
        out["renewal_offer"] = {"assigned": False, "reason": off.format("retention_runs_holdout")}
    if save_rate_holdout_on and save_offer_sums is not None:
        offered, held = save_offer_sums
        years: dict[int, list[int]] = {}
        for i, sums_by_key in ((0, offered), (2, held)):
            for (_kind, year), sums in sums_by_key.items():
                c = years.setdefault(int(year), [0, 0, 0, 0])
                c[i] += int(sums["n"])
                c[i + 1] += int(sums["n"]) - int(sums["losses"])
        out["save_offer"] = {"assigned": True, "by_year": {
            str(y): holdout_table_row(*c) for y, c in sorted(years.items())}}
    else:
        out["save_offer"] = {"assigned": False, "reason": off.format(
            "retention_save_rate_learned_against_holdout")}
    if blind_approach_rows is not None:
        exempt = list(blind_approach_exempt_rows or ())
        out["blind_approach"] = {
            "assigned": True,
            "by_year": RetentionHoldout.holdout_rows_by_year(blind_approach_rows),
            # (2026-12-01) The population the estimate is read on is narrower than the book: a
            # renewal with observed payment difficulty or a PSR flag is never held, so it is in
            # neither arm. Published beside the estimate, never instead of it.
            "drawn": len(blind_approach_rows),
            "exempt": len(exempt),
            "exempt_by_year": blind_holdout_exempt_by_year(exempt),
            "population": ("renewals the desk considered with no PSR flag, no Breathing Space "
                           "and no arrears on its own receivable; the effect is not read on the "
                           "households in payment difficulty")}
    return out


def retention_bad_debt_charge(default_belief_rate: float | None, billed: float) -> float | None:
    """The charge `retention_value_protected` nets, for the run's retention log."""
    return None if default_belief_rate is None else default_belief_rate * max(0.0, billed)


def retention_cut_share_at_price_match(unit_rate: float | None, *,
                                       published_default_rate: float | None,
                                       published_best_deal_gap_share: float | None,
                                       cost_floor: float | None) -> float | None:
    """The renewal cut, as a share of our re-fix, that meets the market's best published deal.

    B8 Q5 (2026-10-11): a retention desk sizes its counter-offer against what a rival offers on the
    day, not as a flat share of its own rate. This is the save's price match
    (`company.crm.save_offer.price_match_save_rate`) asked of the re-fix, so the two desks read one
    observable through one function. None -- no offer -- where an input is missing, the market had
    nothing cheaper than the default, or our re-fix already sits at or below the match."""
    from company.crm.save_offer import price_match_save_rate

    match = price_match_save_rate(unit_rate, published_default_rate,
                                  published_best_deal_gap_share, cost_floor)
    return None if match is None else 1.0 - match / unit_rate


def retention_cut_share_at_risk_tiers(unit_rate: float | None, tier_share: float, *,
                                      cost_floor: float | None) -> float | None:
    """The churn-belief tier's renewal cut, as a share of our re-fix, taken no deeper than the
    re-fix's own cost floor.

    B8 (2026-10-13): the tier cut (3-8%) was applied after the rate chain's own floor check and was
    floored nowhere, so it alone could sell under cost: the only two held renewals below floor on
    seed 61109 were both tier cuts (95b3a38d2). The floor is the one the chain and the price match
    hold to (`domain_invariants.DISCRETIONARY_RATE_NOT_BELOW_OWN_COST_FLOOR`). None -- no offer --
    where there is no floor to check the cut against (the chain's writer 1 gives no discount then
    either), or where the re-fix already sits at or under its floor, so no cut is left to give."""
    if unit_rate is None or cost_floor is None or tier_share <= 0.0:
        return None
    if unit_rate * (1.0 - tier_share) >= cost_floor:
        return tier_share
    return None if cost_floor >= unit_rate else 1.0 - cost_floor / unit_rate


def refuse_retention_offer_below_own_cost_floor(offered: float, *, entered: float,
                                                cost_floor: float | None, where: str) -> None:
    """The class rule asked of the rate a retention offer actually puts in front of the household,
    whichever sizing made it: it may sit below the term's cost floor only where the re-fix it cuts
    already did. Raises `DiscretionaryRateBelowOwnCostFloorError` naming the shortfall."""
    from company.compliance.domain_invariants import refuse_discretionary_rate_below_own_cost_floor

    refuse_discretionary_rate_below_own_cost_floor(
        offered, entered=entered, cost_floor=cost_floor, where=f"retention offer {where}")


def retention_offer_can_buy_anything(*, previous_term_on_our_default: bool,
                                     full_position_vs_default: float | None,
                                     offered_position_vs_default: float | None) -> bool:
    """Whether a retention offer at this term can change what the household does.

    A term that follows a segment on our default tariff carries no exit, because the household's
    exits were already carried on the default itself. A fix offered there is either taken or
    declined in favour of staying on the default. So the offer can buy only a conversion the
    household would otherwise decline: the full-rate fix above the published default, and the
    offered rate at or below it. These are the two inequalities a household applies when it
    refuses a fix above its default. Every input is the supplier's own: its fix, its discount,
    and the published default. Where a position is unknown, the offer cannot be shown to buy
    anything, and none is made.

    A rolled term (any other previous term) is left to the economic guard, unchanged.
    """
    if not previous_term_on_our_default:
        return True
    if full_position_vs_default is None or offered_position_vs_default is None:
        return False
    return full_position_vs_default > 0 and offered_position_vs_default <= 0


def new_retention_holdout():
    """The company's own retention holdout for one run (B8 L3,
    `company.pricing.discovered_price_sensitivity.RetentionHoldout`). The world holds the object
    only to hand each considered renewal and its outcome back to it; the coin, the rows and the
    decision are the supplier's. Imported here, not at module scope, so the class is not reachable
    through this door's namespace."""
    from company.pricing.discovered_price_sensitivity import RetentionHoldout

    return RetentionHoldout()

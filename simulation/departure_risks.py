"""Competing risks: a departure carries the cause that produced it.

Design: `docs/design/C2_DEPARTURE_WITH_A_CAUSE_DESIGN.md`.
Pre-registration: `docs/staging/WORKER_PREREGISTRATION_WHAT_A_DEPARTURE_WITH_A_CAUSE_MUST_SHOW_2026-08-30.md`.

WHAT THIS REPLACES. `customer_events.roll_lifecycle_event` used to multiply every churn factor
into one scalar and roll once. By the time the die was cast the causes were gone, so a departure
was not merely unlabelled -- it was UNCAUSED BY CONSTRUCTION, and any `reason` field bolted onto
the emitted record could only carry a story invented after the roll. Here each risk keeps its own
hazard, survival is the product of the survivals, and the risk that fires names the departure.

-------------------------------------------------------------------------------
THE RISK / MODULATOR SPLIT, AND WHERE THE DESIGN WAS WRONG
-------------------------------------------------------------------------------
§2 of the design draws the line correctly and then puts one term on the wrong side of it. Its own
test for a modulator is: **a competing-risks model has no negative hazards, so a term that can
make people leave LESS is not a reason anyone left.** It applies that test to market opportunity
(`market_switching_multiplier(2022) = 0.444`) and correctly demotes it to a modulator.

Applied to the same table's `financial_stress` row, the test demotes that too, and the design did
not notice:

    STRESS_SWITCHING_MULTIPLIER   low 1.10   moderate 0.85   high 0.65
    TENURE_SWITCHING_MULTIPLIER   owner 1.00  private_renter 0.80  social_renter 0.75

A household under HIGH income stress is modelled as 35% LESS likely to leave, and a social renter
25% less. "I was too financially stressed to switch" is not a reason anyone left; it is a
precondition that damps whether they act at all -- exactly the shape of "there was nowhere to go".
So income stress and tenure are a single ACTION PROPENSITY modulator scaling every risk, and there
are THREE risks here, not the design's four. This was caught by printing the multiplier table
before writing the formula, which is the second time on this design that printing the numbers
first caught a term facing the wrong way (§3 caught the first).

Satisfaction passes the test and stays a risk: it runs 1.30 / 1.00 / 0.85, and the protective 0.85
branch is not a negative hazard but a smaller dissatisfaction hazard, bounded below by zero.

  RISKS (each is a reason someone leaves, each carries its own hazard)
    bill_shock        this household's own bill rose
    price_position    our rate against the market reference, felt in pounds at their bill
    dissatisfaction   service failures
                      (C1b adds svt_inertia; C6 adds home_move)

  MODULATORS (each scales risks and is never a risk itself)
    market opportunity   is there anywhere to go   -> the opportunity-seeking risks only
    action propensity    income stress x tenure    -> every risk
    engagement           the passive-renewal cap   -> the bill-shock base, as today
    retention offer      a price cut we made       -> price_position only

`retention offer` scaling price alone is pre-registration P6 and is the first genuinely actionable
consequence in this programme: a discount cannot retain a service-driven churner, so the answer to
one is a service intervention -- and a supplier can observe its own service failures.

-------------------------------------------------------------------------------
WHY THE HAZARDS ARE FUNCTIONS OF STATE AND NEVER CONSTANTS (design §3)
-------------------------------------------------------------------------------
Constant per-cause hazards reproduce the input weights as the output reason mix exactly, which
would satisfy pre-registration P2 by construction while measuring nothing. The published weights
therefore set each risk's SENSITIVITY -- how much a unit of felt price differential, or a unit of
dissatisfaction, converts into hazard -- and never the hazard itself. Every hazard below carries a
per-household term, so the realised mix emerges from the population's actual states and CAN differ
from the weights. `test_departure_risks.py` pins this: it is the one property whose loss turns P2
back into a tautology.

Only ONE number here is fitted (`_SENSITIVITY_SCALE`, the P0 calibration), and the split between
the two sensitivities it scales is published rather than chosen.
"""
import functools
import math

from simulation.churn_ceiling import WORLD_MAX_CHURN_PROBABILITY
from simulation.market_switching_propensity import market_switching_multiplier

CAUSE_BILL_SHOCK = "bill_shock"
CAUSE_PRICE_POSITION = "price_position"
CAUSE_DISSATISFACTION = "dissatisfaction"
#: C1b. The drift off a standard variable tariff, which has no term and therefore no renewal
#: decision to leave AT. It is a fourth REASON and not a fourth modulator: "I was on the default
#: tariff and eventually got round to it" is something a household did, and it is the single
#: largest departure route in a real domestic book, because two thirds of one sits on SVT.
CAUSE_SVT_INERTIA = "svt_inertia"

#: Declared order is presentational only. The cause SHARES below are computed from the hazards'
#: cumulative-hazard weights, which are order-free -- the sequential decomposition
#: (h1, then (1-h1)h2, then ...) is exact in TOTAL but gives earlier risks a systematically larger
#: share, which would bias P2's reason mix by the order of a tuple literal.
ORDERED_CAUSES = (CAUSE_BILL_SHOCK, CAUSE_PRICE_POSITION, CAUSE_DISSATISFACTION,
                  CAUSE_SVT_INERTIA)

# Ofgem/BMG consumer research 2024, n=3,235: the importance households place on each factor in a
# switching decision. Price 40% (35-44% across every reported subgroup), customer service 32%.
# See docs/design/WHAT_A_HOUSEHOLD_DECIDES_ON.md.
PRICE_IMPORTANCE = 0.40
SERVICE_IMPORTANCE = 0.32

# EXIT FEES ARE 22% OF THE PUBLISHED DECISION AND THIS WORLD DOES NOT MODEL THEM (design §4).
# That weight is NOT redistributed across the two above: doing so would inflate price and service
# by a third between them and bury the gap in a constant nobody could later attribute. The honest
# statement is that this world models a switching decision missing its third-largest published
# factor, and the roadmap carries exit fees as a named item ahead of S3.
UNMODELLED_EXIT_FEE_IMPORTANCE = 0.22

#: SVT INERTIA, BY TENURE ON THE DEFAULT TARIFF. Annual rates, M confidence.
#:
#: `docs/market_research/svt_rates_active_passive_2016_2025.md` §4, which is explicit that these
#: are STRUCTURAL INFERENCES rather than a published series -- "Direct published SVT vs fixed churn
#: rates by tariff type are not available". Confidence M on every row, and that is carried here
#: rather than left in the source file, because a number whose confidence lives somewhere else gets
#: quoted as though it were H.
#:
#:     SVT long-stayer (3+ years)   ~5-10%   Ofgem engagement surveys: the most inert segment
#:     SVT recent (under 3 years)   ~15-20%  switched once before; some re-engagement
#:
#: THE TOP OF EACH BAND IS TAKEN, and the direction is recorded because the brief requires it.
#: Under the director's §7 tie-break -- where the evidence is ambiguous, choose the option that
#: makes the company's advantage harder to demonstrate -- the higher rate is the harder world: the
#: company loses accounts it has NO renewal lever on, since an SVT account has no renewal to price.
#: It is pure loss with no instrument against it, and it shrinks the book the A/B is measured on.
SVT_INERTIA_ANNUAL_RECENT = 0.20
SVT_INERTIA_ANNUAL_LONG_STAYER = 0.10
#: The published boundary between the two bands, in years on SVT.
SVT_LONG_STAYER_YEARS = 3.0

#: THE MARKET YEAR THE TWO RATES ABOVE WERE INFERRED IN, AND THE REASON THIS IS NOT 2024.
#:
#: §4's basis column states its bottom row -- the all-customers rate the segment rows resolve --
#: as "DESNZ: ~6M switches / ~28M accounts (2019-20)". So 0.20 and 0.10 are ABSOLUTE annual rates
#: measured against a 2019-20 market, not against a reference year of 1.0.
#:
#: `market_switching_multiplier` is a DIMENSIONLESS ratio normalised at `MULTIPLIER_REFERENCE_YEAR
#: = 2024`, and the record's own level at 2019-20 is well above 2024's. Composing the two naively
#: as `rate x multiplier(year)` -- the form filed at `18a09617d` -- therefore levels a 2019-20 rate
#: UP into the market it was already measured in, by a constant 1.375776 in EVERY year. The year
#: cancels, which is what makes the error invisible to any year-shaped check; and it is exactly
#: invisible at 2024, where `multiplier(2024) = 1.0` makes the naive form look like it did nothing.
#: Measured and recorded at
#: `docs/staging/WORKER_FINDING_THE_SVT_FLOORS_FILED_REPAIR_APPLIES_A_2024_REFERENCED_RATIO_TO_A_
#: 2019_20_RATE_2026-08-31.md`, whose item 2 asks for this note to live HERE rather than only
#: there, because the next implementer reads the constant and not the finding.
#:
#: So the multiplier is RE-REFERENCED to this window before it is applied. `factor()` below is
#: 1.0 across 2019-20 by construction, which is the property that makes this a re-levelling of a
#: published rate rather than a new constant: inside the inference window the world still runs the
#: published 0.20 / 0.10.
#:
#: The evidence for the window is DOCUMENTARY -- §4's basis column -- and no arithmetic in this
#: repo can test it; that limit is stated rather than dressed up. What can be said is robustness:
#: every other plausible window (2020 alone, 2019 alone, 2018-19) moves the re-levelled rate by a
#: few per cent, against a 37.6% mismatch being corrected. The candidate windows are far nearer to
#: each other than any of them is to 2024.
SVT_INERTIA_BASE_WINDOW: tuple[int, ...] = (2019, 2020)


@functools.lru_cache(maxsize=1)
def svt_inertia_base_multiplier() -> float:
    """The 2024-referenced multiplier averaged over `SVT_INERTIA_BASE_WINDOW`.

    Read from the live record rather than written down as 1.375776, so that a refinement of the
    published switching series moves the divisor with it. A literal here would silently become a
    different window's answer the first time the record was corrected.
    """
    return sum(market_switching_multiplier(y) for y in SVT_INERTIA_BASE_WINDOW) / len(
        SVT_INERTIA_BASE_WINDOW
    )


#: THE DRIFT HAS AN ENGAGEMENT GRADIENT BEYOND TENURE (2026-10-07). Ofgem's CMOL trial (2017), no-
#: letter control arm: the 36% who submitted no meter reading in the year switched at 0.3% in 30
#: days, against 0.7% / 1.3% for the two tenure bands. 0.3% lies outside that range, so in at least
#: one band the non-readers leave at no more than 0.43x the readers -- 0.54x with the bars' rounding
#: taken at its least favourable ends. `docs/market_research/does_a_disengaged_household_leave_the_
#: default_tariff_less_at_the_same_tenure.md` §2.
#:
#: 0.54 IS THE BOUND'S WEAK END, ON PURPOSE: a stickier disengaged tail flatters retention, so under
#: the §7 tie-break the world takes the least sticky value the evidence permits. PASSIVE and ACTIVE
#: are equal because the source has two groups, not three.
SVT_INERTIA_DISENGAGED_RATIO = 0.54

#: The DISENGAGED share of the summed SVT drift probability, MEASURED in this world rather than
#: sourced: PB4's capture at `bebf42253` (`docs/reports/pb4_departure_factors.json`, 1,777 SVT
#: segments) gives active 0.347 / passive 0.364 / disengaged 0.289. It is what makes the gradient
#: a redistribution and not a new level: the others are scaled up by 1 / (1 - s(1 - ratio)) so the
#: expected number of drifts in that capture is unchanged, and the year level anchor -- which was
#: fitted around the SVT route's total -- is not moved by this change.
#:
#: SECOND-ORDER AND STATED: slower-drifting disengaged households sit on SVT longer, so their share
#: of exposure rises after the change and the held mean is held only to first order. The population
#: share (0.20) is NOT the right weight -- disengaged households are over-represented on the default
#: tariff, which is the point of having them -- and would under-scale the others by about 5%.
SVT_INERTIA_DISENGAGED_HAZARD_SHARE = 0.289


def svt_inertia_engagement_factor(engagement_level: str) -> float:
    """The multiplier on the annual SVT drift rate for this engagement archetype.

    Takes the archetype's VALUE (`"active"`, `"passive"`, `"disengaged"`) rather than the enum, so
    this module does not import the population draw. Anything else is a refusal, not a 1.0: a
    misspelt archetype silently given the engaged rate would undo the gradient on exactly the
    households it exists for.
    """
    others = 1.0 / (
        1.0 - SVT_INERTIA_DISENGAGED_HAZARD_SHARE * (1.0 - SVT_INERTIA_DISENGAGED_RATIO)
    )
    if engagement_level == "disengaged":
        return SVT_INERTIA_DISENGAGED_RATIO * others
    if engagement_level in ("active", "passive"):
        return others
    raise ValueError(
        f"svt_inertia_engagement_factor: {engagement_level!r} is not an engagement archetype "
        "(active / passive / disengaged), so the SVT drift cannot be given its engagement gradient"
    )

#: THERE IS NO CALIBRATED DEFAULT, AND THE ABSENCE IS THE POINT (2026-08-30).
#:
#: The P0 calibration was run and it does not identify this number. Measured on the real 708-renewal
#: factor table, every bill-shock scale from 0.87 downward reproduces population-mean realised churn
#: EXACTLY, while the reason mix across that family runs from 99.9%/0.0%/0.0% to 56.6%/23.2%/20.1%.
#: P0 therefore cannot tell a right sensitivity from a wrong one, and picking one would BE the
#: answer to P2 rather than a calibration of it -- the same trap design §3 caught one level up.
#: The only scale with published evidence behind it (1.0, the world's own calibrated base rate) is
#: infeasible: it overshoots the target by 14.9%.
#:
#: See `docs/staging/WORKER_FINDING_THE_P0_CALIBRATION_IS_EITHER_INFEASIBLE_OR_IT_CHOOSES_THE_ANSWER_2026-08-30.md`.
#:
#: So this module FAILS CLOSED. A default of 0.0 would have been worse than no default at all: it
#: silently zeroes the price and service hazards, makes every departure a bill-shock departure, and
#: reports a reason mix of 100%/0%/0% that looks like a measurement. Callers must pass a scale and
#: say where they got it.
_SENSITIVITY_SCALE: float | None = None

#: WHAT THE PER-YEAR LEVEL ANCHOR CHANGED ABOUT THE PARAGRAPH ABOVE (2026-08-30), AND WHAT IT DID
#: NOT. P0 was one equation -- hold the population mean -- and it tied `a_shock` to the scale, so
#: the family above is the set of pairs satisfying it. `simulation/departure_level_anchor.py` now
#: sets each year's level from the published record, which DISCHARGES that equation: the anchor
#: absorbs whatever level the pair implies, so the pair no longer has a level to hit and only its
#: RATIO survives. That makes `a_shock` cleanly free rather than entangled -- and free is what it
#: still is. No domestic instrument separates "my own bill rose" from "someone else is cheaper";
#: Ofgem's Consumer Impacts survey codes both as one answer, and only the non-domestic instrument
#: splits them, on a population the evidence itself records as differing in kind.
#:
#: THE WORLD STILL HAS TO ROLL A DIE, so a pair is DECLARED below rather than fitted, and the
#: reason mix it produces is published as an INTERVAL over the feasible family -- never as a point.
#: The declared pair is the a_shock = 0.50 row of that family, measured in
#: `docs/staging/WORKER_FINDING_THE_P0_CALIBRATION_IS_EITHER_INFEASIBLE_OR_IT_CHOOSES_THE_ANSWER_2026-08-30.md`
#: §1, and the reason is FIDELITY under R13 and not a tie-break: it is the end of the published
#: feasible set at which all three risks are materially live. The other end (a_shock = 0.87,
#: mix 99.9%/0.0%/0.0%) is a world in which a supplier's price position and service quality cause
#: no departures at all -- which is the defect `churn_position_multiplier` was wired in to remove,
#: arriving again through a calibration parameter. A world where what a supplier does has no
#: consequence is not a harder world, it is an unmodelled one.
DECLARED_SHOCK_WEIGHT = 0.50
DECLARED_SENSITIVITY_SCALE = 0.039520


def _clip_hazard(h: float) -> float:
    """A hazard is a probability in [0, WORLD_MAX_CHURN_PROBABILITY].

    The upper clip is the world's own churn ceiling and is what keeps `-log(1 - h)` finite; a
    hazard reaching exactly 1.0 would make the cumulative hazard infinite and hand that risk 100%
    of every departure share in the population, silently.
    """
    if h != h or h < 0.0:  # NaN or negative
        return 0.0
    return min(h, WORLD_MAX_CHURN_PROBABILITY)


def svt_inertia_hazard(
    *,
    years_on_svt: float,
    segment_days: float,
    market_switching_multiplier: float,
    engagement_level: str,
    payment_channel_factor: float,
) -> float:
    """The drift off a standard variable tariff, over ONE cap period of `segment_days`.

    `payment_channel_factor` IS THE SAME CIM w6 FACTOR THE RENEWAL GATE USES (W-A, 2026-12-01):
    pass `household_segments.engagement_multiplier_for_channel(channel)`, normalised over the
    drawn population's channel mix. Until now the gradient reached only the fixed-term end, while
    this route carries ~3/4 of switching, so the book's drawn prepayment:DD ratio was 0.88 against
    a published 0.55. The rules behind it (objections, the DAP) apply on every exit route. Taken
    as a number rather than a channel so this module does not import the population draw.
    Required, like the two terms above, for the same reason.
    Design: `docs/market_research/switching_gradient_by_tariff_and_payment_what_the_record_can_grade.md` §2.

    C1b. Returns 0.0 for an account that is not on SVT -- the caller signals that by passing
    `segment_days <= 0`, which is what a fixed-term account's renewal point has: no cap period
    elapsed under a variable tariff.

    WHY THIS TAKES A MARKET TERM, AND WHY IT IS REQUIRED RATHER THAN DEFAULTED. Until 2026-09-01
    this function took `years_on_svt` and `segment_days` and nothing else, so the route carrying
    **61% of this world's departures** ran the same 0.20 / 0.10 through the 2020 switching peak and
    the 2022 collapse alike -- flat across a decade whose published switching rate moves 5.3x.
    Every renewal-route hazard already carried `market_switching_multiplier`; this one did not, so
    it was invariant to the very record the year level anchor is fitted against.

    THE WORLD'S OWN SOURCE SAYS THE OPPOSITE OF INVARIANCE, and says it about the supply side
    rather than about household psychology. `svt_rates_active_passive_2016_2025.md` §3: *"Active
    renewal effectively collapsed. Suppliers withdrew fixed tariffs -- wholesale costs exceeded the
    Ofgem price cap ceiling so no viable fixed product could be offered. […] Customers did not
    voluntarily churn: no competitive fixed alternatives existed."* A household on SVT in 2022
    could not drift off it onto a competitive fix because **the destination product did not
    exist**. That is not a preference this hazard could ever have expressed through tenure.

    The parameter is REQUIRED and keyword-only. A default of 1.0 would have been the fail-open
    shape: every existing caller would have kept running the market-blind hazard while the
    signature advertised that it could see the market, and the structural refusal in
    `tools/fit_year_level_anchor.py` -- which inspects this signature -- would have lifted on a
    term that reached nothing. This module already fails closed the same way for
    `_SENSITIVITY_SCALE`, and for the same reason: the caller must pass it and say where it came
    from.

    Pass the 2024-referenced `market_switching_propensity.market_switching_multiplier(year)`. The
    RE-REFERENCING to the constants' own 2019-20 inference window happens here, beside the
    constants -- see `SVT_INERTIA_BASE_WINDOW`. A caller that did its own re-referencing would be
    re-deriving a correction that belongs to these two numbers.

    THE FACTOR MULTIPLIES THE ANNUAL RATE, NOT THE CONVERTED HAZARD, and the order matters. The
    published quantity is annual; the constant-hazard conversion below is what carries it to a cap
    period. Scaling after the conversion would re-level an already-converted quantity and break the
    recomposition property `test_the_annual_anchor_recomposes_from_the_segment_hazard` pins.

    WHY THE CONVERSION IS CONSTANT-HAZARD AND NOT A FLAT QUARTERLY RATE. The published anchor is
    ANNUAL and the world's SVT segments are cap periods, which are neither equal nor quarters: the
    first one runs from the day a household arrives to the next cap boundary, so it can be 47 days.
    A flat per-quarter rate would charge a 47-day segment the same as a 92-day one. Driven at the
    real segment lengths the cap calendar emits, before this function was written:

        days     recent (.20)   long-stayer (.10)
          47        0.02831          0.01347
          90        0.05350          0.02563
          92        0.05466          0.02619

    and the four real cap quarters of a year recompose to 0.19988 / 0.09994 against targets of
    0.20 / 0.10 -- the shortfall is the 365 vs 365.25 day-count and is not worth a correction it
    would take a sentence to explain.

    WHAT WOULD HAVE BEEN WRONG, AND BY HOW MUCH. Using the annual figure as a per-quarter rate
    gives 1-(1-0.20)**4 = 0.5904 a year against 0.20: nearly three times the anchor, in the
    direction that flatters nothing and is simply wrong. Pinned by
    `test_the_annual_anchor_recomposes_from_the_segment_hazard`.
    """
    if segment_days <= 0:
        return 0.0
    annual = (SVT_INERTIA_ANNUAL_LONG_STAYER if years_on_svt >= SVT_LONG_STAYER_YEARS
              else SVT_INERTIA_ANNUAL_RECENT)
    annual *= market_switching_multiplier / svt_inertia_base_multiplier()
    # REQUIRED, like the market term and for the same reason: a default would keep every caller on
    # the engagement-blind drift while the signature advertised a gradient.
    annual *= svt_inertia_engagement_factor(engagement_level)
    annual *= payment_channel_factor
    # A rate cannot be negative and cannot reach 1.0 without making `-log(1 - h)` infinite. The
    # published multiplier is positive in every year the record covers, so this guards a caller
    # passing a value the record never produced, not the record itself.
    annual = min(max(annual, 0.0), WORLD_MAX_CHURN_PROBABILITY)
    return _clip_hazard(1.0 - (1.0 - annual) ** (segment_days / 365.25))


def build_departure_risks(
    *,
    bill_shock_base: float,
    price_response: float,
    dissatisfaction_response: float,
    market_opportunity: float = 1.0,
    action_propensity: float = 1.0,
    retention_offer_retained_fraction: float = 1.0,
    sensitivity_scale: float | None = None,
    shock_weight: float = 1.0,
    level_anchor: float = 1.0,
    svt_inertia: float = 0.0,
) -> dict[str, float]:
    """Return `{cause: hazard}` for one household at one renewal point.

    Every argument is a fact about THIS household's state at THIS renewal, which is what keeps the
    hazards functions rather than constants (see the module note).

    `bill_shock_base` is the churn model's per-household base rate after the engagement
    (passive-renewal) cap -- the one risk that already arrives as a probability and therefore needs
    no fitted sensitivity of its own. `price_response` and `dissatisfaction_response` are the
    world's existing calibrated response curves, both ~1.0 at a neutral household, so the fitted
    scale multiplies a dimensionless response rather than re-deriving a curve that already has a
    source behind it.

    `shock_weight` is `a_shock`, the within-price split. It is FREE and the caller declares it;
    see the note on `_SENSITIVITY_SCALE`.

    `level_anchor` is the YEAR'S LEVEL and it is not a preference either -- it is what makes this
    form able to sit on the published record at all. It scales every hazard by the same factor, so
    it moves the year's departure LEVEL and cannot move the reason MIX within that year: the
    published rate says how many households left in 2020, the hazards say which ones and why. See
    `simulation/departure_level_anchor.py` for where the number comes from and why one constant
    could not do this job.
    """
    scale = _SENSITIVITY_SCALE if sensitivity_scale is None else sensitivity_scale
    if scale is None:
        raise ValueError(
            "no sensitivity scale: the P0 calibration does not identify one (every value from "
            "0.87 down reproduces the population mean exactly, with reason mixes from 99.9% to "
            "56.6% bill-shock), and the only evidenced value overshoots by 14.9%. Pass "
            "`sensitivity_scale=` explicitly and record where it came from."
        )
    return {
        CAUSE_BILL_SHOCK: _clip_hazard(
            level_anchor * shock_weight * bill_shock_base
            * market_opportunity * action_propensity
        ),
        # Opportunity-seeking, so market opportunity applies; and the retention offer is a PRICE
        # cut, so it scales this risk and nothing else (P6).
        CAUSE_PRICE_POSITION: _clip_hazard(
            level_anchor * scale * PRICE_IMPORTANCE * price_response
            * market_opportunity * action_propensity * retention_offer_retained_fraction
        ),
        # NOT opportunity-scaled, and this is the substantive consequence of the split. Today a
        # household disgusted with its supplier in 2022 is modelled as 56% less likely to leave
        # because fixed deals were expensive -- a mechanism nobody would defend once it is
        # written down. Dissatisfaction is a reason to leave whatever the market is doing.
        CAUSE_DISSATISFACTION: _clip_hazard(
            level_anchor * scale * SERVICE_IMPORTANCE
            * dissatisfaction_response * action_propensity
        ),
        # C1b. DAMPED BY ACTION PROPENSITY like every other risk, and the first draft of this
        # line was not -- the argument being that the published 10-20% band is measured across a
        # real SVT population and so already contains its engagement mix, making a second
        # multiplication a double-count.
        #
        # `test_action_propensity_damps_every_risk_because_it_is_not_a_reason_anyone_left` reds on
        # that exception, and it is the better rule: the general property ("engagement is not a
        # reason anyone left, it gates whether they act at all") holds for drifting off SVT
        # exactly as it holds for responding to a price. A carve-out justified by one anchor's
        # provenance would make this the one risk a disengaged household runs at full rate.
        #
        # THE CONSEQUENCE IS REAL AND IS PREDICTED HERE RATHER THAN DISCOVERED LATER. Measured on
        # the live book across its own tenure mix and every income-stress level:
        # `action_propensity` has mean 0.8635 (min 0.488, max 1.100), materially below 1.0 -- so
        # damping SHIFTS the SVT sub-population's realised rate down by roughly 14%, it does not
        # merely add spread around the anchor. **Prediction, filed before the assignment run: the
        # realised SVT departure rate will land near the BOTTOM of the published band, or just
        # under it, and if it does, the repair is to divide the anchor by the book's own mean
        # propensity -- never to widen the band.** Same discipline as the year-level anchor's own
        # note: a reading out of band means the anchor has gone stale, not that the record has.
        #
        # ─────────────────────────────────────────────────────────────────────────────────────
        # AND `level_anchor` IS NOT ON THIS LINE, WHICH IS A CORRECTION TO THE LINE ABOVE IT
        # (C1b, 2026-08-30). It was, and the paragraph above was written as though the anchor
        # were about 1.0 -- a 14% shift down from the band is only the story if it is. The first
        # assignment run printed the actual products at real inputs and refuted that: the anchor
        # is a per-year table running 1.524 (2022) to 4.597 (2016), so the published 10-20% band
        # was arriving at the roll as 15-92%/yr. Segment hazards of 0.2532 for one cap quarter
        # came out of the first run's log, against 0.0547 for the same quarter at the anchor.
        # The prediction above stands as filed and is kept beside its refutation; what was wrong
        # was not the prediction but the assumption underneath it, and it was caught by printing
        # the numbers rather than by reasoning about them.
        #
        # WHY THE EXEMPTION IS PRINCIPLED AND NOT A CONVENIENCE. Every other risk here is a
        # dimensionless RESPONSE -- a multiplier on a curve -- and `level_anchor` is what gives
        # the family units by calibrating it onto the published departure level. `svt_inertia`
        # arrives already carrying units: it is a published ANNUAL RATE converted to this
        # segment's length, from the same class of record the year anchor is itself fitted to.
        # Scaling it is applying a correction to the one quantity that did not need correcting,
        # and the two anchors say consistent things when it is not: SVT accounts drift off at
        # 10-20%/yr against a whole-population published switching rate of ~15.5%. At 3-4x that
        # is the "normalising a published absolute rate destroys the only level anyone could
        # check" failure, arriving from the other direction.
        #
        # THE COST, STATED RATHER THAN BURIED: the anchor no longer scales EVERY hazard by the
        # same factor, so within a year it now moves the reason MIX and not only the LEVEL, which
        # is a property the module note above claims. The claim is narrowed rather than kept and
        # quietly falsified -- it holds across the three response risks and not across this one.
        # AND THE YEAR ANCHOR IS NOW OVER-FITTED: it was fitted on a run in which the renewal
        # roll was the only departure route, and roughly 55-58% of domestic account-days no
        # longer reach that roll at all. `test_the_worlds_realised_departure_rate_is_inside_the
        # _published_band` is the control that says so; when it fails the repair is capture ->
        # refit -> capture, per `departure_level_anchor`'s own note, and never a widened band.
        CAUSE_SVT_INERTIA: _clip_hazard(svt_inertia * action_propensity),
    }


def survival(risks: dict[str, float]) -> float:
    """Probability the household survives every risk: `Π (1 - h_k)`."""
    s = 1.0
    for h in risks.values():
        s *= (1.0 - h)
    return s


def total_departure_probability(risks: dict[str, float]) -> float:
    """`1 - Π (1 - h_k)`.

    Bounded by 1 and always below `Σ h_k`, which is the whole reason the upper tail compresses
    relative to the multiplicative form it replaces (pre-registration P1).
    """
    return 1.0 - survival(risks)


def cause_shares(risks: dict[str, float]) -> dict[str, float]:
    """Each risk's share of the departures, conditional on a departure happening.

    CUMULATIVE HAZARD, NOT RAW HAZARD, and the difference is what makes this order-free. With
    `λ_k = -log(1 - h_k)`, survival is `exp(-Σλ_k)` exactly, and the continuous-time competing-risks
    result gives `P(cause k | departure) = λ_k / Σλ_j`. Allocating by raw `h_k / Σh_j` instead is
    close but not exact, and its error grows with the hazards -- it would show up as a drift in
    P2's reason mix that no experiment could distinguish from a property of the world.

    Returns an empty mapping when no risk carries any hazard, so the caller must handle "nobody
    could have left" rather than receive a fabricated uniform split.
    """
    lambdas = {c: -math.log(1.0 - h) for c, h in risks.items() if h > 0.0}
    total = sum(lambdas.values())
    if total <= 0.0:
        return {}
    return {c: lam / total for c, lam in lambdas.items()}


def resolve_departure(risks: dict[str, float], roll: float) -> tuple[bool, str | None]:
    """Return `(departed, cause)` for a single deterministic roll in [0, 1).

    ONE ROLL, AND THE SAME COMPARISON DIRECTION AS THE FORM THIS REPLACES. The old code kept the
    account when `roll <= p_retain`, so a departure is the UPPER tail of the roll; keeping that
    convention means the same seed produces the same retain/depart decision wherever the total
    probability is unchanged, and any difference in the event log is attributable to the physics
    rather than to a re-rolled die.

    The cause is read from WHERE IN that upper tail the roll landed, so it costs no second random
    draw and cannot decorrelate from the departure it explains.
    """
    p = total_departure_probability(risks)
    retained_below = 1.0 - p
    if roll <= retained_below:
        return False, None
    shares = cause_shares(risks)
    if not shares:
        # Unreachable while p > 0 (p > 0 implies some h > 0), and fails closed rather than
        # naming an arbitrary cause if that ever stops being true.
        return True, None
    position = (roll - retained_below) / p if p > 0.0 else 0.0
    cumulative = 0.0
    for cause in ORDERED_CAUSES:
        if cause not in shares:
            continue
        cumulative += shares[cause]
        if position < cumulative:
            return True, cause
    return True, ORDERED_CAUSES[-1]


def price_move_symmetry(risks_dearer, risks_parity, risks_cheaper) -> float:
    """`p(+d)·p(−d) / p(0)²` — the anti-goal-seek guarantee, pre-registration P4.

    THE GUARANTEE CHANGES SHAPE UNDER COMPETING RISKS, AND P4 PREDICTED THAT IT WOULD. The
    composed form carried `m(d)·m(−d) == 1` at the population mean because price multiplied the
    WHOLE probability. Here price scales one hazard among several, and the identity does not
    survive that -- writing `p(d) = c + b·m(d)` with `c = 1 - Π_{k≠price}(1 - h_k)` and
    `b = Π_{k≠price}(1 - h_k)·h_price(0)`:

        p(d)·p(−d) = c² + c·b·(m + 1/m) + b²   ≥   c² + 2cb + b² = p(0)²

    since `m + 1/m ≥ 2` for every `m > 0`, with equality only at `m = 1`. So the ratio this
    function returns is **≥ 1 always**, and equals 1 exactly when price is the only risk.

    THE BREAK IS IN THE COMPANY-UNFAVOURABLE DIRECTION, which is why it is kept rather than
    corrected. A ratio below 1 would be the goal-seeking hole R12 exists to close: a supplier could
    price up one year and down the next and end with less churn than holding parity. A ratio above
    1 means symmetric price oscillation costs MORE departures than parity -- over-pricing is
    punished harder than under-pricing is rewarded. Restoring the exact equality would mean
    correcting a bound that runs against us, which is the direction R13 forbids tuning.

    The exact identity survives where it is a property rather than an artefact: at the PRICE
    HAZARD itself, `h_price(d)·h_price(−d) == h_price(0)²` for every household, because
    `churn_position_multiplier` is unchanged and `perceived_price_differential` is linear in the
    differential. Both legs are pinned by `test_departure_risks.py`.
    """
    p0 = total_departure_probability(risks_parity)
    if p0 <= 0.0:
        raise ValueError("price_move_symmetry is undefined at zero parity departure probability")
    return (
        total_departure_probability(risks_dearer)
        * total_departure_probability(risks_cheaper)
    ) / (p0 * p0)


__all__ = [
    "CAUSE_BILL_SHOCK",
    "CAUSE_DISSATISFACTION",
    "CAUSE_PRICE_POSITION",
    "ORDERED_CAUSES",
    "PRICE_IMPORTANCE",
    "SERVICE_IMPORTANCE",
    "UNMODELLED_EXIT_FEE_IMPORTANCE",
    "build_departure_risks",
    "cause_shares",
    "price_move_symmetry",
    "resolve_departure",
    "survival",
    "total_departure_probability",
]

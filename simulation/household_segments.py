"""Household engagement-level archetype (Phase 2 Layer 1, docs/design/
CORE_FIDELITY_PHASES.md: "household segments & psychology").

Phase 1's audit found `company/crm/churn_model.py`'s active/passive renewal
split real but *flat*: every renewal draws independently against the same
population-wide 35% active-rate (Ofgem Consumer Engagement Surveys
2018-2019; CMA 2016), so the model has no persistent household-level
engagement trait -- the same customer could roll dice into "active" one
renewal and "disengaged" the next, which is not how real shopping behaviour
works (some households reliably shop around every renewal; others never
do). This module gives each customer a fixed, deterministic engagement
archetype for their whole tenure, calibrated so the population-weighted
aggregate still reproduces the existing anchored 35% figure.

Population shares (R13 curriculum ruling, director console 2026-07-22 —
docs/design/ENGAGEMENT_MIX_RECONCILIATION_2026-07-22.md): ACTIVE 0.45 /
PASSIVE 0.35 / DISENGAGED 0.20, anchored to the Ofgem Retail Market
Indicators "default tariffs" panel as of Oct 2025 (non-prepayment domestic
electricity: 45.1% actively-chosen; 54.9% default, split 34.6% held <3yr
[the churning middle → PASSIVE proxy] and 20.3% held 3+yr [clearly
disengaged → DISENGAGED proxy]). Q-A of the ruling: the archetype stays a
BEHAVIOURAL disposition ("shops ~every renewal", drives active_renewal_
probability below) — the Ofgem STOCK split (on-a-chosen-tariff-now) anchors
only the SHARES, it does not redefine the archetype (the two measure
different objects; see the reconciliation doc §0). The default-tariff
cohort (PASSIVE+DISENGAGED = 0.55) is a genuine majority — honouring the
board's veteran "disengaged majority" instinct — while hard-DISENGAGED
stays at the honest 0.20, not a majority (the board's strong form
overshoots the hard Ofgem number). Neither side adopted blind.

The per-archetype per-renewal ACTIVE probabilities below (0.50 / 0.24 / 0.20)
were refitted 2026-10-05 from 0.65 / 0.15 / 0.02, which were a calibration
choice and contradicted by the one longitudinal RCT on file: Ofgem's
Sustained Engagement follow-up (2020) of the 2018 Collective Switch trial,
whose no-letter control of 5,000 households on a default for 3+ years chose
at 33% within 17 months, and in which a past choice did not predict the next
(31% vs 33%). The old triple gave that cohort 0.149 and a x2.6 persistence.
Three moments fix the three numbers: the population mean held at the
sourced ~35% (0.45*0.50 + 0.35*0.24 + 0.20*0.20 = 0.349, unchanged), that
cohort's 17-month rate (0.338), and the lowest persistence the held mean
allows (x1.26 -- still above the ~x1.18 the source's interval admits; the
residual and why it is the held mean that sets it are in
docs/market_research/does_a_households_renewal_engagement_persist.md §5).
What is still NOT established: per-renewal rates for the engaged, and
persistence outside the default tail.

Layer 1 scope: engagement_level only. Layer 2 dimensions 1-4 (payment-
method mix, fuel poverty, tenure, occupancy -- see PaymentChannel/
TenureType/OccupancyBand below) added 2026-07-09/10. Complaint-
propensity as its own archetype (distinct from occupancy feeding INTO
complaint probability, which IS built) is the one remaining dimension
in CORE_FIDELITY_PHASES.md's Phase 1 archetype table not yet built.

✔ Recalibration RESOLVED (R13 ruling, director console 2026-07-22). The
prior ⚠ flag (older 2018-19 Consumer Engagement Survey shares 0.48/0.23/0.29
vs the newer Ofgem RMI Oct-2025 ~45% active) is now closed: the shares are
re-anchored to the Oct-2025 stock split as above. NOTE the aggregate active-
renewal RATE is deliberately left near its prior ~35% anchor (per-archetype
probabilities held) — raising the aggregate itself toward the ~45% recovery
regime is a SEPARATE, larger R13 lever, NOT taken here (R12 anti-goal-seek:
the aggregate is a diagnostic, not a target).
Q-B of the ruling: the mix is kept STATIC (a single behavioural mix); a
hardcoded regime-timed schedule is explicitly forbidden (it would be the
MC-1 script class). Instead, "engagement responds to market state (offer
availability, fixed-vs-SVT spread)" is registered as a FUTURE MECHANISM
PROPOSAL through the gate — see docs/design/ENGAGEMENT_MARKET_STATE_
RESPONSIVENESS_PROPOSAL_2026-07-22.md (provenance: proposal, not built).

Deterministic assignment: `random.Random(f"engagement_{customer_id}")`,
matching this codebase's standing per-customer-deterministic convention.
"""
from __future__ import annotations

import hashlib
import math
import random
from enum import Enum
from functools import lru_cache
from statistics import NormalDist

from simulation.household import household_of


class EngagementLevel(str, Enum):
    ACTIVE = "active"
    PASSIVE = "passive"
    DISENGAGED = "disengaged"


# Population shares -- Ofgem RMI Oct-2025 stock anchor, R13 ruling 2026-07-22
# (see module docstring). Order matters for the cumulative draw below.
ENGAGEMENT_POPULATION_SHARE: dict[EngagementLevel, float] = {
    EngagementLevel.ACTIVE: 0.45,
    EngagementLevel.PASSIVE: 0.35,
    EngagementLevel.DISENGAGED: 0.20,
}

# Per-archetype active-renewal probability -- fitted to three moments (module docstring): the
# ~35% population mean held, and the Ofgem 2020 Sustained Engagement control arm's 3+-year default
# cohort (33% within 17 months; a past choice predicting the next at about x1). The fit and its
# residual: docs/market_research/does_a_households_renewal_engagement_persist.md §5.
_ACTIVE_RENEWAL_PROBABILITY_BY_ENGAGEMENT: dict[EngagementLevel, float] = {
    EngagementLevel.ACTIVE: 0.50,
    EngagementLevel.PASSIVE: 0.24,
    EngagementLevel.DISENGAGED: 0.20,
}

assert abs(sum(ENGAGEMENT_POPULATION_SHARE.values()) - 1.0) < 1e-9

# Increasing-engagement order for the continuous-latent walk below (W2_14).
# Derived from the enum, so a new level cannot be silently omitted from the
# partition -- omission would make `engagement_level_from_propensity` reject
# valid propensities rather than mis-classify them (fail-closed by design).
_ENGAGEMENT_ASCENDING: tuple[EngagementLevel, ...] = (
    EngagementLevel.DISENGAGED,
    EngagementLevel.PASSIVE,
    EngagementLevel.ACTIVE,
)
assert set(_ENGAGEMENT_ASCENDING) == set(ENGAGEMENT_POPULATION_SHARE) == set(EngagementLevel)


def engagement_level_for_customer(customer_id: str) -> EngagementLevel:
    """Deterministic per-customer engagement archetype, stable for the
    customer's whole tenure (a persistent behavioural trait, not redrawn
    per renewal).

    With `ENGAGEMENT_COVARIATE_COUPLING` on, it is the projection of the coupled propensity below
    (older and C2DE households less often ACTIVE, the ratified shares exact). Off, it is the
    uncoupled roll, kept as the one-variable twin for the step 1b(a) preregistration."""
    if ENGAGEMENT_COVARIATE_COUPLING:
        return engagement_level_from_propensity(_coupled_engagement_propensity(customer_id))
    rng = random.Random(f"engagement_{customer_id}")
    roll = rng.random()
    cumulative = 0.0
    for level, share in ENGAGEMENT_POPULATION_SHARE.items():
        cumulative += share
        if roll < cumulative:
            return level
    return EngagementLevel.DISENGAGED  # float-rounding fallback


# ---------------------------------------------------------------------------
# W2_14 items 1-2 (docs/design/W2_14_CONTINUOUS_BEHAVIOURAL_ENGAGEMENT_MODEL_
# DISCOVER.md §4): the CONTINUOUS LATENT beneath the three discrete bins.
#
# Director's ask (maturity_map real_world_twin, verbatim): "the propensity is a
# distribution across the population, not three discrete boxes". This delivers
# the RE-REPRESENTATION half of that: `engagement_level_for_customer` above
# becomes the PROJECTION of a continuous latent rather than the primitive that
# defines it, with signature, behaviour and every consumer UNCHANGED.
#
# R13 PRESERVATION BY CONSTRUCTION, not by a tolerance test. The latent is
# anchored ON the existing coarse draw and refined WITHIN its bin, so
#     engagement_level_from_propensity(engagement_propensity_for_customer(cid))
#         == engagement_level_for_customer(cid)      for EVERY cid, ALWAYS
# is an identity, not a statistical near-match that could drift. This is this
# codebase's own established precedent for exactly this problem --
# population_draw.py:417-467 refines the 3-level tenure into 4 cohort levels
# the same way (`collapse_cohort_tenure(cohort_tenure_for_customer(cid)) ==
# tenure_for_customer(cid)`, always). The ratified shares are read from
# ENGAGEMENT_POPULATION_SHARE above -- there is no second copy of 0.45/0.35/
# 0.20 to drift, so the bin boundaries move if and only if the DIRECTOR moves
# the shares (R13).
#
# ⚠ R10 -- WHAT IS ASSUMED, NOT ANCHORED (DISCOVER §3.2 item 1): the SHAPE of
# the latent density WITHIN each ratified bin. No source gives a within-bin
# density, so this assumes UNIFORM -- the maximum-entropy choice absent
# evidence, stated as an assumption and NOT presented as anchored. The bin
# BOUNDARIES are ratified; the density between them is not. A consequence worth
# stating plainly: with uniform within-bin density the population-level latent
# is exactly uniform[0,1), i.e. the propensity reads as a household's
# engagement PERCENTILE in the book. (Superseded 10 Dec by the coupled latent
# below, which is still uniform in the population but now carries the age and
# grade gradient; the substream path is kept for the uncoupled twin.)
# Also R10/open: whether the construct is truly continuous or a 2-3 component
# mixture (§3.2 item 2) -- the Ofgem duration split is consistent with both.
#
# ⚠ NOT BUILT HERE, DELIBERATELY (DISCOVER §5): item 3, MOVABILITY -- the
# `engagement_propensity_after(...)` shift function. It is blocked on an R13
# question only the director can answer (is 0.45/0.35/0.20 an ENTRY or a
# STEADY-STATE distribution? -- §3.3, recommended default STEADY-STATE with a
# stationarity proof), and on genuinely unanchored magnitudes (post-shock
# scarring, service-episode and life-event shifts, §3.2 items 3-5, 8). A
# movement model built now would be sampling from invented distributions across
# the atom's whole substance. Nothing here moves: the propensity is fixed for
# the customer's tenure, exactly as the bin was.
# ---------------------------------------------------------------------------
_ENGAGEMENT_PROPENSITY_STREAM = "engagement_propensity_within_bin"


def _engagement_propensity_substream(customer_id: str) -> random.Random:
    """An ISOLATED `random.Random` for the WITHIN-BIN position of one
    customer's engagement propensity, seeded from a stable sha256 of
    (stream name, customer_id) -- C-S2 named-substream discipline. Keyed
    per-customer and per-stream, so this new draw can never shift the
    `engagement_{customer_id}` sequence that `engagement_level_for_customer`
    (and therefore every existing consumer) depends on, nor any sibling
    subsystem's."""
    key = f"{_ENGAGEMENT_PROPENSITY_STREAM}::{customer_id}".encode("utf-8")
    return random.Random(int.from_bytes(hashlib.sha256(key).digest()[:8], "big"))


def engagement_propensity_bounds(
    level: EngagementLevel,
) -> tuple[float, float]:
    """The [low, high) interval of the continuous engagement propensity that
    projects to `level`, derived from the RATIFIED ENGAGEMENT_POPULATION_SHARE
    by a cumulative walk in increasing-engagement order (DISENGAGED lowest,
    ACTIVE highest -- so a higher propensity means a more engaged household).

    Derived, never a second copy: change the ratified shares and these move
    with them (R13 -- the shares are the director's, and there is exactly one
    of them)."""
    low = 0.0
    last = _ENGAGEMENT_ASCENDING[-1]
    for candidate in _ENGAGEMENT_ASCENDING:
        # The top bin closes at exactly 1.0. A float cumulative walk over the
        # ratified shares does NOT: 0.20 + 0.35 + 0.45 == 1.0000000000000002,
        # which would put the most-engaged households above the valid range and
        # break the refinement identity on real customer_ids (caught in test).
        high = 1.0 if candidate is last else low + ENGAGEMENT_POPULATION_SHARE[candidate]
        if candidate is level:
            return (low, high)
        low = high
    raise ValueError(f"not an engagement level: {level!r}")


def engagement_propensity_for_customer(customer_id: str) -> float:
    """The latent continuous engagement propensity of `customer_id`, in
    [0, 1) -- higher means more engaged. Deterministic and stable for the
    customer's whole tenure (see the ⚠ note above: movability is NOT built).

    A strict REFINEMENT of `engagement_level_for_customer`, never a second
    independent draw: the bin comes from the existing coarse function and only
    the position WITHIN that bin is drawn, from its own named substream. The
    refinement identity therefore holds by construction for every customer_id
    (see `engagement_level_from_propensity`)."""
    if ENGAGEMENT_COVARIATE_COUPLING:
        return _coupled_engagement_propensity(customer_id)
    level = engagement_level_for_customer(customer_id)
    low, high = engagement_propensity_bounds(level)
    position = _engagement_propensity_substream(customer_id).random()
    return low + position * (high - low)


# ---------------------------------------------------------------------------
# Household utility step 1b(a), 10 Dec: WHO is engaged follows age and social grade.
# K8 page: docs/market_research/how_gb_households_weigh_their_needs_second_pass_2026-12-10.md §9.9.
#
# The uncoupled roll put a pensioner-present C2DE household in ACTIVE as often as anyone. Ofgem's
# 2019 survey finds the unengaged older and more C2DE. The coupling is an ordered probit,
#     z = b_p * pensioner_present + b_c * C2DE + eps,   eps = PHI^-1(1 - roll on `engagement_{id}`),
# and the propensity is the POPULATION CDF of z. So the propensity is still uniform on [0, 1), the
# ratified 20/35/45 cut-points still give the ratified shares exactly, and b = 0 puts every household
# in the bin it held before. b is fitted at import so that the world's MARGINAL odds ratio, unengaged
# (DISENGAGED + PASSIVE) against ACTIVE, equals the survey's on each trait. It transfers the odds
# ratio, not the shares, because the world's base rates are not the survey's (§9.9 choice 3).
# The survey carries no 65+ for a household, so pensioner-present stands in (GAP 8). Its C2DE is
# NS-SEC L10-L15 here (GAP-E2). The DISENGAGED/PASSIVE split inside the unengaged is the probit's,
# not evidenced (GAP-E1).
# ---------------------------------------------------------------------------
ENGAGEMENT_COVARIATE_COUPLING = True

#: Ipsos MORI for Ofgem, Consumer Engagement Survey 2019 (Feb 2020), p. 20, "Who's engaging (or not)?".
#: Bases: 1,924 engaged and 2,077 unengaged of 4,001 (p. 22). Shares of each group aged 65+ and C2DE.
OFGEM_2019_ENGAGEMENT_PROFILE: dict[str, dict[str, float]] = {
    "pensioner": {"engaged": 0.24, "unengaged": 0.34},
    "c2de": {"engaged": 0.36, "unengaged": 0.52},
}
#: NS-SEC bands standing in for NRS C2DE: L10-L13 (`routine_semi`) and L14-L15 (`unemployed_student`).
C2DE_NSSEC_BANDS: frozenset[str] = frozenset({"routine_semi", "unemployed_student"})

_UNIT_NORMAL = NormalDist()
#: The open interval (0, 1): keeps PHI^-1 finite at a roll of exactly 0.0, and the propensity below 1.0.
_JUST_ABOVE_ZERO = math.nextafter(0.0, 1.0)
_JUST_BELOW_ONE = math.nextafter(1.0, 0.0)


def _odds_ratio(shares: dict[str, float]) -> float:
    unengaged, engaged = shares["unengaged"], shares["engaged"]
    return (unengaged / (1.0 - unengaged)) / (engaged / (1.0 - engaged))


@lru_cache(maxsize=1)
def _covariate_cells() -> tuple[tuple[int, int, float], ...]:
    """(pensioner, c2de, population weight) for the four cells. The two traits are drawn apart in
    the world, so the weight is the product of their population shares."""
    from simulation.demand_model import PENSIONER_PRESENT_POPULATION_SHARE
    from simulation.population_draw import nssec_band_population_shares

    p_pensioner = PENSIONER_PRESENT_POPULATION_SHARE
    bands = nssec_band_population_shares()
    p_c2de = sum(share for band, share in bands.items() if band in C2DE_NSSEC_BANDS) / sum(bands.values())
    return tuple(
        (p, c, (p_pensioner if p else 1.0 - p_pensioner) * (p_c2de if c else 1.0 - p_c2de))
        for p in (0, 1) for c in (0, 1)
    )


def _population_cdf(z: float, shifts: tuple[float, float]) -> float:
    b_p, b_c = shifts
    return sum(w * _UNIT_NORMAL.cdf(z - (b_p * p + b_c * c)) for p, c, w in _covariate_cells())


def _marginal_odds_ratios(shifts: tuple[float, float]) -> tuple[float, float]:
    """The world's odds ratio, unengaged against engaged, on pensioner and on C2DE, for given shifts."""
    from scipy.optimize import brentq

    unengaged_share = 1.0 - ENGAGEMENT_POPULATION_SHARE[EngagementLevel.ACTIVE]
    cut = brentq(lambda t: _population_cdf(t, shifts) - unengaged_share, -40.0, 40.0)
    b_p, b_c = shifts
    ratios = []
    for index in (0, 1):
        un = sum(w * _UNIT_NORMAL.cdf(cut - (b_p * p + b_c * c))
                 for p, c, w in _covariate_cells() if (p, c)[index])
        en = sum(w * (1.0 - _UNIT_NORMAL.cdf(cut - (b_p * p + b_c * c)))
                 for p, c, w in _covariate_cells() if (p, c)[index])
        ratios.append(_odds_ratio({"unengaged": un / unengaged_share,
                                   "engaged": en / (1.0 - unengaged_share)}))
    return ratios[0], ratios[1]


@lru_cache(maxsize=1)
def engagement_covariate_shifts() -> tuple[float, float]:
    """(b_pensioner, b_c2de), fitted to the survey's two odds ratios. Both come out negative:
    the trait lowers the latent, so the household is less often ACTIVE. Refuses if the fit misses."""
    from scipy.optimize import fsolve

    targets = (_odds_ratio(OFGEM_2019_ENGAGEMENT_PROFILE["pensioner"]),
               _odds_ratio(OFGEM_2019_ENGAGEMENT_PROFILE["c2de"]))
    solution = fsolve(lambda x: [a - b for a, b in zip(_marginal_odds_ratios((x[0], x[1])), targets)],
                      [-0.3, -0.3], xtol=1e-12)
    shifts = (float(solution[0]), float(solution[1]))
    achieved = _marginal_odds_ratios(shifts)
    if any(abs(a - t) > 1e-6 for a, t in zip(achieved, targets)):
        raise ValueError(f"engagement shift fit missed: odds ratios {achieved} against {targets}")
    return shifts


@lru_cache(maxsize=None)
def engagement_covariates(customer_id: str, base_seed: int) -> tuple[bool, bool]:
    """(pensioner_present, c2de) for the household: the same draws the rest of the world reads."""
    from simulation.dwelling_records import composition_cuts_for
    from simulation.population_draw import nssec_band_for_customer

    pensioner, _employed = composition_cuts_for(customer_id)
    return bool(pensioner), nssec_band_for_customer(customer_id, base_seed) in C2DE_NSSEC_BANDS


@lru_cache(maxsize=None)
def _coupled_propensity_at(customer_id: str, base_seed: int) -> float:
    roll = random.Random(f"engagement_{customer_id}").random()
    u = min(max(1.0 - roll, _JUST_ABOVE_ZERO), _JUST_BELOW_ONE)
    pensioner, c2de = engagement_covariates(customer_id, base_seed)
    shifts = engagement_covariate_shifts()
    z = shifts[0] * pensioner + shifts[1] * c2de + _UNIT_NORMAL.inv_cdf(u)
    return min(_population_cdf(z, shifts), _JUST_BELOW_ONE)


def _coupled_engagement_propensity(customer_id: str) -> float:
    """At the seed the run's book was drawn at, so the C2DE read here is the household's own."""
    from simulation.live_population import run_base_seed

    return _coupled_propensity_at(customer_id, run_base_seed())


def engagement_level_from_propensity(propensity: float) -> EngagementLevel:
    """Project a continuous engagement propensity back onto the three ratified
    bins -- the round-trip that PROVES the reconciliation.

    Rejects a non-finite or out-of-range input rather than falling through to a
    default: a NaN compares False against every boundary, so a fallback return
    would silently classify a corrupt input as a real archetype (fail-open).
    An unusable input is an ERROR, not a DISENGAGED household (R15)."""
    if not isinstance(propensity, (int, float)) or isinstance(propensity, bool):
        raise TypeError(f"propensity must be a real number, got {propensity!r}")
    value = float(propensity)
    if not math.isfinite(value):
        raise ValueError(f"propensity must be finite, got {value!r}")
    if not (0.0 <= value < 1.0):
        raise ValueError(f"propensity must be in [0, 1), got {value!r}")
    for level in _ENGAGEMENT_ASCENDING:
        low, high = engagement_propensity_bounds(level)
        if low <= value < high:
            return level
    # Unreachable while the shares sum to 1.0 (asserted at import) AND the
    # input is in range -- both checked above. Never a silent default.
    raise ValueError(
        f"propensity {value!r} fell outside the ratified share partition "
        f"{dict(ENGAGEMENT_POPULATION_SHARE)!r}"
    )


def active_renewal_probability(engagement_level: EngagementLevel) -> float:
    """Per-renewal probability this customer's engagement archetype
    actively renews (picks a new fixed deal) rather than passively rolling
    to SVT. Passed as a plain float into
    company/crm/churn_model.py::is_active_renewal -- that module stays free
    of any simulation.* import (epistemic wall)."""
    return _ACTIVE_RENEWAL_PROBABILITY_BY_ENGAGEMENT[engagement_level]




class PaymentChannel(str, Enum):
    DIRECT_DEBIT = "direct_debit"
    STANDARD_CREDIT = "standard_credit"
    #: PREPAYMENT separated 2026-09-05 (PB4). It was folded into STANDARD_CREDIT because the
    #: DESNZ commentary this module cites carries no non-DD sub-split -- true of that source, and
    #: false of the tree: `simulation/payment_behaviour_source.py` records Ofgem 2026 at ~74% DD /
    #: 13% standard credit / 13% prepayment, citing `simulation.dd_attribution`'s ANCHORS. The two
    #: modules sat one import apart, each honestly flagging its own uncertainty, neither able to
    #: see the other.
    #:
    #: It is separated now because the entire published ENGAGEMENT signal lives at exactly this
    #: seam. Ofgem CIM wave 6, switching supplier in six months: standard credit 5.7%, prepayment
    #: 3.1%, traditional prepayment 1.7% against a 5.3% base. Merged, those average to something
    #: indistinguishable from direct debit's 5.6% -- so a world with this bucket collapsed cannot
    #: express the strongest thing a real supplier can observe about whether a household shops.
    PREPAYMENT = "prepayment"


# Layer 2, dimension 1 (payment-method mix): the exact named gap in
# docs/market_research/ASSUMPTIONS.md's "Household Segment & Psychology"
# section -- `simulation/arrears_engine.py::payment_method()` was
# segment-aware (resi/SME/I&C) but returned a FLAT "direct_debit" for every
# resi customer, i.e. the whole population, when real suppliers have a
# genuinely mixed payment-method book.
#
# Anchor: DESNZ "Quarterly Energy Prices: June 2026" commentary, "Payment
# methods" section (fetched 2026-07-08) -- Direct Debit was 72% of standard
# electricity customers and 75% of gas customers, end of March 2026. The
# remaining ~25-28% (prepayment + standard credit combined) has NO published
# sub-split in the fetched commentary text (genuine registered gap, not
# guessed) -- so that remainder is collapsed into one STANDARD_CREDIT bucket
# here rather than inventing an unanchored three-way split. Recovering the
# PPM-vs-standard-credit sub-split (and PPM's genuinely different mechanic --
# pre-payment, self-disconnect risk, no "returned" event -- rather than a
# late/missed bank-transfer payment) is explicit backlog, flagged again here.
DIRECT_DEBIT_SHARE_BY_FUEL: dict[str, float] = {
    "electricity": 0.72,
    "gas": 0.75,
}

#: How the non-DD residual divides between prepayment and standard credit.
#:
#: NOT A NEW NUMBER. Ofgem 2026 gives ~74% DD / 13% standard credit / 13% prepayment, recorded in
#: `simulation.dd_attribution`'s ANCHORS section by the 2026-07-13 DISCOVER pass and already used by
#: `simulation/payment_behaviour_source.py`. The two non-DD shares are equal, so the residual left
#: after this module's own fuel-specific DD anchor divides 50/50 -- an anchored RATIO applied to a
#: different but consistent DD baseline, which is exactly how `payment_behaviour_source` uses it.
#:
#: It lives here and that module now reads it, so the ratio has ONE home. It previously had two
#: numerically identical ones, which is the state a value drifts out of silently.
NON_DD_PREPAYMENT_SHARE = 0.50


def payment_channel_for_customer(customer_id: str, fuel: str = "electricity") -> PaymentChannel:
    """Deterministic per-household, per-fuel payment-channel archetype,
    stable for the account's whole tenure.

    ONE DRAW PER HOUSEHOLD, READ AGAINST EACH FUEL'S OWN ANCHOR (2026-09-29). Until today the gas
    leg took an independent draw keyed on its own supply-point id, so the two fuels of one household
    agreed only as often as two coin-flips at 72%/75% do: 49 of this book's 80 dual-fuel resi
    households, with 17 on a prepayment meter for one fuel and direct debit for the other and ONE
    prepaying both. A dual-fuel customer of one supplier pays both fuels one way -- Ofgem sets the
    cap per dual-fuel payment method -- and the company's churn belief reads the electricity mandate
    for the household while 31 gas legs were billed some other way.

    The gas leg now reads the household's electricity-stream uniform against the gas share. Both
    published marginals are unchanged (U < 0.72 and U < 0.75 are still 72% and 75%), the two fuels
    differ only in the 3-point band between them, and a household non-DD on both takes ONE
    prepayment/standard-credit label. That is the coupling that maximises agreement given the two
    marginals; the true joint is not published, so this asserts the practitioner's frame, not a
    measured one. Every electricity leg is byte-identical: its key is exactly the key it had."""
    share = DIRECT_DEBIT_SHARE_BY_FUEL.get(fuel, DIRECT_DEBIT_SHARE_BY_FUEL["electricity"])
    household = household_of(customer_id) if fuel == "gas" else customer_id
    rng = random.Random(f"paychannel_{household}_electricity")
    if rng.random() < share:
        return PaymentChannel.DIRECT_DEBIT
    # THE SECOND DRAW IS TAKEN ONLY BY NON-DD HOUSEHOLDS, AND THAT IS THE WHOLE DESIGN. Every
    # direct-debit household returns on the first comparison having consumed exactly one number
    # from exactly the stream it always consumed, so the DD/non-DD partition this world has run on
    # since Layer 2 is BYTE-IDENTICAL -- arrears, satisfaction, final-bill and opex all see the
    # customers they saw yesterday. Only the LABEL on the non-DD side gains resolution.
    #
    # The alternative was to delegate wholesale to `payment_behaviour_source.generate_payment_
    # method`, which already draws this three ways. It was rejected after measuring it: both draws
    # carry the SAME DD anchor (0.72/0.75) on DIFFERENT streams, so they agree on only 235 of 400
    # households -- exactly the 58.8% two independent draws at a 72% share give by chance.
    # Migrating would therefore have reshuffled which households pay by direct debit for 41% of
    # the book while changing the DD SHARE not at all: maximal disturbance, zero fidelity gain.
    return (PaymentChannel.PREPAYMENT if rng.random() < NON_DD_PREPAYMENT_SHARE
            else PaymentChannel.STANDARD_CREDIT)


#: The share of direct-debit households paying a LEVEL (fixed) amount, not each bill. A stated
#: belief with a range, not a published figure: `docs/market_research/payments_and_direct_debit_
#: 2026-10-25.md`, "What a level direct debit must be", derives a lower bound of 70-74% (15m fixed-DD
#: households in credit over 72-74% of ~28-29m) and states 0.70-0.95 for a build. The exact split is
#: a GAP. The draw takes the range's midpoint. At the 0.70 bound the variable share sits on the
#: invariant's own 0.30 ceiling, so the run could not tell a pass from a fail.
LEVEL_DD_SHARE_RANGE = (0.70, 0.95)
LEVEL_DD_SHARE = sum(LEVEL_DD_SHARE_RANGE) / 2


def pays_a_level_direct_debit(customer_id: str) -> bool:
    """Whether this household's direct debit is a level amount (True) or each bill (False).

    One draw per household, on its own stream, carried with the mandate for the account's life: a
    dual-fuel household's two legs pay the same kind, as they pay the same channel. It says nothing
    about whether the household pays by direct debit at all -- that is `payment_channel_for_customer`
    -- so a non-DD leg's answer is never read. The company sees only the mandate type it set."""
    return random.Random(f"level_dd_{household_of(customer_id)}").random() < LEVEL_DD_SHARE


# Layer 2 dimension 2 (fuel poverty / income-band, 2026-07-09): DESNZ "Annual
# Fuel Poverty Statistics in England, 2025 (2024 data)" (fetched 2026-07-08,
# see ASSUMPTIONS.md) gives fuel-poverty rate (LILEE metric) BY ELECTRICITY
# PAYMENT METHOD: prepayment 22.3%, standard credit 18.5%, direct debit 8.8%.
# This codebase's own PaymentChannel collapses prepayment+standard-credit
# into one STANDARD_CREDIT bucket (see the DD-share note above -- the real
# sub-split isn't published), so the non-DD rate used here is the unweighted
# mean of the two published non-DD rates (22.3+18.5)/2 = 20.4% -- an honest
# blend, not an independently anchored figure, flagged as such.
FUEL_POVERTY_RATE_BY_CHANNEL: dict[PaymentChannel, float] = {
    PaymentChannel.DIRECT_DEBIT: 0.088,
    # UNBLENDED 2026-09-05. These two carried 0.204 between them -- the unweighted mean of the two
    # published rates, which the comment above correctly labelled "an honest blend, not an
    # independently anchored figure". The blend existed only because the bucket was merged; with
    # prepayment separated, each side takes the figure DESNZ actually publishes for it. This is the
    # rare repair that DELETES an approximation rather than adding one, and no new source was
    # needed: the two rates were already quoted, four lines up, in the comment explaining why they
    # had to be averaged.
    PaymentChannel.STANDARD_CREDIT: 0.185,
    PaymentChannel.PREPAYMENT: 0.223,
}


def fuel_poverty_for_customer(customer_id: str, payment_channel: PaymentChannel) -> bool:
    """Deterministic per-customer fuel-poverty flag, conditioned on the
    customer's own payment-channel archetype (real anchors are published
    conditional on payment method, not as a flat population rate) -- stable
    for the account's tenure, same convention as the other archetypes in
    this module."""
    rate = FUEL_POVERTY_RATE_BY_CHANNEL.get(payment_channel, FUEL_POVERTY_RATE_BY_CHANNEL[PaymentChannel.STANDARD_CREDIT])
    rng = random.Random(f"fuelpoverty_{customer_id}")
    return rng.random() < rate


#: Ofgem CIM wave 6, Table 56 (question C4): the share of households in each payment-method banner
#: column that SWITCHED SUPPLIER in the past six months, against a 5.3% population base.
#: `docs/market_research/what_a_supplier_can_observe_about_switching_propensity_cim_w6.md` holds the
#: bases (n=2483 / 438 / 491) and the parsing.
#:
#: This is the observable antecedent PB4 exists for. Before it, whether a household shopped was
#: `random.Random(f"engagement_{customer_id}")` and nothing else -- the canon's "a hash of the
#: customer id", literally. A supplier cannot learn a hash, so the company faced a world in which
#: engagement was real, mattered, and was structurally unlearnable.
#:
#: WHAT THE RATIO COUNTS, AND WHERE ALL OF IT IS PUT. C4 counts COMPLETED switches, which are
#: P(looks) x P(moves | looks). This module attributes the whole channel ratio to the first factor
#: and none to the second, and elasticity carries no channel part, so nothing is counted twice. But
#: the split is assumed, not measured: no published source decomposes C4 by channel. If part of
#: prepayment's low rate is conversion (fewer deals open to a prepayment meter, debt above the DAP
#: limit), this OVERSTATES how much less a prepayment household looks and understates how hard a
#: look ends in staying. Direct debit and standard credit sit within 0.1pt, so the assumption bites
#: on prepayment alone. (Expert Hour 2026-10-06, D6.)
CIM_SWITCH_RATE_BY_CHANNEL: dict[PaymentChannel, float] = {
    PaymentChannel.DIRECT_DEBIT: 0.056,
    PaymentChannel.STANDARD_CREDIT: 0.057,
    PaymentChannel.PREPAYMENT: 0.031,
}


def _channel_population_shares() -> dict[PaymentChannel, float]:
    """The drawn mix, DERIVED from the same two constants the draw uses.

    Never a written-down mix. A hardcoded 72/14/14 here would be a second statement of something
    `payment_channel_for_customer` already decides, and it would go stale the day either anchor
    moved while continuing to look authoritative -- which is the whole reason the multiplier below
    is normalised against this rather than against a literal.
    """
    dd = DIRECT_DEBIT_SHARE_BY_FUEL["electricity"]
    return {
        PaymentChannel.DIRECT_DEBIT: dd,
        PaymentChannel.PREPAYMENT: (1.0 - dd) * NON_DD_PREPAYMENT_SHARE,
        PaymentChannel.STANDARD_CREDIT: (1.0 - dd) * (1.0 - NON_DD_PREPAYMENT_SHARE),
    }


def engagement_multiplier_for_channel(channel: PaymentChannel) -> float:
    """How much more or less this payment method shops, MEAN-PRESERVING over the drawn population.

    Normalised so the population-weighted mean multiplier is exactly 1.0. That is not tidiness: an
    un-normalised version would move the book's AGGREGATE renewal engagement, and therefore its
    churn level, as a side effect of adding a dimension -- which is a level change made blind to
    the director's baseline, and R12 forbids choosing parameters to hit an output either way. The
    same discipline `price_elasticity_for_customer` keeps for the elasticity spread.

    So this changes WHICH households shop, never HOW MANY. That is precisely the R1 question: the
    company's problem was never the level, it was that nothing observable predicted the identity.
    """
    shares = _channel_population_shares()
    mean = sum(shares[c] * CIM_SWITCH_RATE_BY_CHANNEL[c] for c in shares)
    if mean <= 0:
        return 1.0
    return CIM_SWITCH_RATE_BY_CHANNEL[channel] / mean


#: THE AMPLITUDE BY WHICH A BILL-SHOCK EVENT RAISES A HOUSEHOLD'S PROPENSITY TO *ENTER* A CHOICE
#: PROCESS. NOT ESTABLISHED (2026-09-24), and declared absent rather than picked -- the same shape
#: as `tools.published_route_split.SVT_INTERNAL_CONVERSION_RATE`, and for the same reason: a slot
#: named for a point estimate reads as one within a week whatever the comment above it says.
#:
#: THE TRIGGER IS DEFINED AND THE AMPLITUDE IS NOT, AND THOSE ARE DIFFERENT QUESTIONS.
#: `docs/market_research/what_bill_shock_is.md` settles WHAT the event is, per population: for the
#: ~74% paying a level direct debit it is a material change in the monthly PAYMENT or a balance
#: they cannot explain; for the ~13% on standard credit the bill itself IS the shock. This module
#: already draws that channel (`payment_channel_for_customer`), so the world can say which
#: definition applies to whom. What nothing published says is HOW MUCH the event moves the
#: probability of shopping.
#:
#: WHAT IS ESTABLISHED, AND IT REFUTES THE FORM THE ATOM'S OWN HOLD NOTE ASKED FOR. That note
#: names "a price rise past a threshold" as the gate-opener. A knee in bill level is the wrong
#: SHAPE and bill level is the wrong VARIABLE -- Ofgem/BMG (n=3,235) put the spend-to-switching
#: Spearman at -0.07 to +0.05, and DESNZ QEP 2.7.1 has switching COLLAPSING 15.57% -> 3.06% in 2022
#: while every household's bill rose. `docs/market_research/is_there_a_bill_level_at_which_switching
#: _rises.md` §6 is the pass that established it, and `company/crm/churn_model.BILL_STRESS_THRESHOLD
#: _GBP` is the company-side twin left standing as a named gap by that same pass. Do not build here
#: what was refuted there.
#:
#: WHY NOT SUBSTITUTE THE ONE MAGNITUDE THAT IS PUBLISHED. Ofgem CIM w6 Table 56 carries arrears
#: "getting harder" at 1.6x and bill difficulty at 1.7x. Both are the WEAKEST rows in that table,
#: both are a ratio over a binary STATE rather than a response to an EVENT, and -- the binding
#: objection -- that source's own §5 records that nothing separates them from the payment-method
#: banner, which is the 3.4x THIS MODULE ALREADY MULTIPLIES IN as
#: `engagement_multiplier_for_channel`. Stacking them would multiply two marginals known to be
#: confounded and call the product a model.
BILL_SHOCK_ENGAGEMENT_MULTIPLIER: float | None = None

#: The reason the slot above is empty, carried next to it so a refusal can quote it rather than a
#: reader having to find this file. Read as a whole sentence: the gap is the amplitude, not the
#: trigger, and not the direction.
BILL_SHOCK_ENGAGEMENT_GAP = (
    "the amplitude by which a bill-shock event raises engagement is not established in the "
    "published record: no source gives it, the closest published magnitudes (Ofgem CIM w6 "
    "Table 56, arrears 1.6x / bill difficulty 1.7x) are ratios over a STATE rather than "
    "responses to an EVENT and are unseparated from the payment-channel effect this module "
    "already applies, and the bill-LEVEL form was refuted on 2026-09-22 "
    "(docs/market_research/is_there_a_bill_level_at_which_switching_rises.md §6)"
)


#: Step 2 Run A of `docs/design/HOUSEHOLD_UTILITY_DRIVES_BEHAVIOUR_DESIGN_2026-12-10.md` (§8, §9 rows 1
#: and 4): at a term end, the household's very-busy month (`household_need_weights.time_pressured`)
#: shifts its active-renewal logit down by `TIME_PRESSURE_LOGIT_SHIFT`, with the rest lifted so its
#: expected rate stays the held probability. OFF by default: no run's output moves until it is graded
#: against its uncoupled twin (prereg `docs/staging/records/SEAT_PREREG_HOUSEHOLD_UTILITY_STEP_2_THE_
#: BUSY_MONTH_MOVES_WHO_RENEWS_ACTIVELY_2026-12-11.md`). `contact_response` and `coin_drawn_decision_set`
#: do not pass a term start, so they keep the held probability: Run C's business, not Run A's.
BUSY_MONTH_IN_RENEWAL_BARRIER: bool = False


def _busy_month_coupled(customer_id: str, term_start_str: str, p0: float) -> float:
    from simulation.household_need_weights import (
        TIME_PRESSURE_LOGIT_SHIFT,
        TIME_PRESSURE_MONTHLY_SHARE,
        time_pressured,
    )
    from simulation.renewal_engagement import busy_month_probability

    if TIME_PRESSURE_MONTHLY_SHARE is None:
        raise NotImplementedError(
            "the busy month is coupled into the renewal barrier but its monthly share is None "
            "(GAP-T1); set the share from published evidence or turn the coupling off"
        )
    # Keyed on the household, so both fuel legs and both roll sites ask about one family's month.
    busy = time_pressured(household_of(customer_id), int(term_start_str[:4]), int(term_start_str[5:7]))
    return busy_month_probability(p0, bool(busy), TIME_PRESSURE_MONTHLY_SHARE, TIME_PRESSURE_LOGIT_SHIFT)


def active_renewal_probability_for_customer(
    customer_id: str,
    bill_shock: bool | None = None,
    term_start_str: str | None = None,
) -> float:
    """Convenience: resolve a customer's engagement archetype and its
    active-renewal probability in one call -- the typical call site
    (simulation/run_phase2b.py) only needs the final float.

    TWO GATES, NOT ONE WEIGHT (PB4, director 2026-08-28). The archetype supplies the household's
    persistent disposition to shop; the payment channel supplies the part a supplier could actually
    observe. They multiply rather than replace each other, because the brief's whole point is that
    they are different facts: *"a disengaged household can be highly price-sensitive once a bill
    shock makes it look"*. Elasticity -- how far a price gap moves a household once it is looking --
    is untouched here and stays in `price_elasticity_for_customer`.

    `bill_shock` IS THE SEAM AND NOT YET AN ANSWER (PB4 residual (b), 2026-09-24). The director's
    cul-de-sac warning asks that work built now against P2-P6 be built so that P1 "changes its
    ANSWERS, not its STRUCTURE", and this is that: the argument exists, the household's channel
    already decides which definition of the event applies to it, and the amplitude is a declared
    `None` above with its reason beside it.

    THREE STATES, AND THE THIRD IS A REFUSAL RATHER THAN A PASS-THROUGH:

    * `None` -- not asked. The caller has no view on whether this household was shocked. Returns
      the persistent trait, which is what every caller gets today and what the 35% population
      anchor was fitted against.
    * `False` -- asked and no. Also the persistent trait, and that is not a claim about shocks:
      the base rate is anchored on a population that INCLUDES shocked households, so an unshocked
      household sitting at the population trait is the honest neutral.
    * `True` -- asked and yes, and the world CANNOT ANSWER IT. Raises, naming the gap. Silently
      returning the unmodified probability is the fail-open that matters here, because it would
      publish the claim *a bill shock does not change whether a household shops* -- which nothing
      establishes and which the director's own P4 asserts is false. A refusal that names its reason
      is how we find out the refusal was wrong.
    """
    if bill_shock and BILL_SHOCK_ENGAGEMENT_MULTIPLIER is None:
        raise NotImplementedError(
            f"cannot price a bill shock's effect on engagement for {customer_id!r}: "
            f"{BILL_SHOCK_ENGAGEMENT_GAP}. Establish the amplitude from published evidence and "
            "set BILL_SHOCK_ENGAGEMENT_MULTIPLIER; do not pick a number to clear this refusal."
        )
    base = active_renewal_probability(engagement_level_for_customer(customer_id))
    scaled = base * engagement_multiplier_for_channel(payment_channel_for_customer(customer_id))
    if bill_shock and BILL_SHOCK_ENGAGEMENT_MULTIPLIER is not None:
        # Unreachable while the amplitude is absent -- the refusal above has already fired. It is
        # written anyway, and controlled by flipping the constant rather than by asserting the
        # refusal's wording, because a refusal whose only control reads its message passes the
        # mutation that deletes the mechanism behind it.
        scaled *= BILL_SHOCK_ENGAGEMENT_MULTIPLIER
    # A probability, so it is clamped -- but note the clamp is what would silently break the
    # mean-preservation above if it ever bound, so `test_the_engagement_multiplier_preserves_the_
    # population_mean` measures the realised mean through this function rather than the multiplier
    # in isolation.
    held = min(1.0, max(0.0, scaled))
    # `term_start_str` names the term end being decided. Without it (an acquisition weight, a
    # population mean) there is no month, so the held probability is the answer.
    if BUSY_MONTH_IN_RENEWAL_BARRIER and term_start_str is not None:
        return _busy_month_coupled(customer_id, term_start_str, held)
    return held


def active_renewal_probability_at_a_decision(
    customer_id: str, segment: str, term_start_str: str | None = None,
) -> float:
    """The probability every roll on "is this household active at this renewal" is asked with.

    ONE EVENT, ONE ANSWER (PB6, 2026-09-29). A resi renewal is rolled first by the schedule
    builders, which send a passive household to an SVT stint, and again by `run_phase2b`'s
    departure branch on the same seed. The departure branch used to pass the archetype alone while
    the builders passed archetype x payment channel, so in the band `[p, p*m)` a household reached
    a fixed renewal as active and was then capped as passive: 15 of 212 reached decisions on the
    live roster, all direct debit or standard credit. With one probability, every resi decision
    reached is active, which is what reaching it means -- a passive household is already on SVT,
    where `inertia_hazard_for_term` is its departure route.

    Non-resi keeps the archetype roll and the passive cap. Its renewal has no SVT to roll onto,
    so this roll is the only answer it gets, and a microbusiness contract can roll over passively.
    """
    if segment == "resi":
        return active_renewal_probability_for_customer(customer_id, term_start_str=term_start_str)
    return active_renewal_probability(engagement_level_for_customer(customer_id))


class TenureType(str, Enum):
    OWNER_OCCUPIER = "owner_occupier"
    PRIVATE_RENTER = "private_renter"
    SOCIAL_RENTER = "social_renter"


# Layer 2 dimension 3 (tenure, 2026-07-09): EHS 2023-24 Headline Report on
# Demographics and Household Resilience, Chapter 1 "Trends in tenure"
# (MHCLG, fetched 2026-07-08, `docs/market_research/ASSUMPTIONS.md` row "Tenure
# split") -- England housing tenure
# split: owner-occupier 65% (35% outright + 30% mortgagors, combined here
# since this module doesn't yet model outright-vs-mortgaged), private
# renters 19%, social renters 16% (10% housing association + 6% local
# authority, combined -- the mechanism this dimension feeds, switching
# friction, doesn't currently distinguish the two social-rent sub-types).
TENURE_POPULATION_SHARE: dict[TenureType, float] = {
    TenureType.OWNER_OCCUPIER: 0.65,
    TenureType.PRIVATE_RENTER: 0.19,
    TenureType.SOCIAL_RENTER: 0.16,
}

assert abs(sum(TENURE_POPULATION_SHARE.values()) - 1.0) < 1e-9


def tenure_for_customer(customer_id: str) -> TenureType:
    """Deterministic per-customer tenure archetype, stable for the
    customer's whole tenure (a persistent housing-status trait) -- same
    convention as engagement_level/payment_channel above."""
    rng = random.Random(f"tenure_{customer_id}")
    roll = rng.random()
    cumulative = 0.0
    for tenure, share in TENURE_POPULATION_SHARE.items():
        cumulative += share
        if roll < cumulative:
            return tenure
    return TenureType.SOCIAL_RENTER  # float-rounding fallback


class OccupancyBand(str, Enum):
    ONE_PERSON = "one_person"
    TWO_PERSON = "two_person"
    THREE_TO_FOUR_PERSON = "three_to_four_person"
    FIVE_PLUS_PERSON = "five_plus_person"


# Layer 2 dimension 4 (occupancy / household size, 2026-07-10): ONS Census
# 2021 table TS017 "Household size" (England-only aggregate, computed
# directly from the published LTLA-level CSV by a discovery-agent pass,
# fetched 2026-07-08, see ASSUMPTIONS.md) -- H confidence, primary census
# microdata. 1-person 30.1%, 2-person 34.0%, 3-4-person 28.9% (3-person
# 16.0% + 4-person 12.9%, combined here since this module doesn't yet need
# the finer split), 5+-person 7.0% (5/6/7/8+-person 4.5/1.5/0.5/0.4%,
# combined). Mean 2.37 persons/household, cross-checked against EHS
# 2023-24 (2.2-2.4 range) -- consistent.
OCCUPANCY_POPULATION_SHARE: dict[OccupancyBand, float] = {
    OccupancyBand.ONE_PERSON: 0.301,
    OccupancyBand.TWO_PERSON: 0.340,
    OccupancyBand.THREE_TO_FOUR_PERSON: 0.289,
    OccupancyBand.FIVE_PLUS_PERSON: 0.070,
}

assert abs(sum(OCCUPANCY_POPULATION_SHARE.values()) - 1.0) < 1e-9


def occupancy_for_customer(customer_id: str) -> OccupancyBand:
    """Deterministic per-customer occupancy (household-size) archetype,
    stable for the customer's whole tenure -- same convention as
    engagement_level/payment_channel/tenure above."""
    rng = random.Random(f"occupancy_{customer_id}")
    roll = rng.random()
    cumulative = 0.0
    for band, share in OCCUPANCY_POPULATION_SHARE.items():
        cumulative += share
        if roll < cumulative:
            return band
    return OccupancyBand.FIVE_PLUS_PERSON  # float-rounding fallback

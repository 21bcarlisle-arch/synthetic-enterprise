"""Company churn risk estimator -- observable-data only.

The company estimates churn probability from signals it can legitimately
observe: rate change percentage, customer tenure, absolute bill burden,
and hedge fraction from the company's own hedging records.

Algorithm: base_rate
           + effective_rate_sensitivity × rate_increase_pct
           - tenure_discount × min(tenure_years, 5)
           + the DISTRESS term, which is ONE of two and never both:
               arrears_state is known  → base_rate × (arrears_hazard_ratio(state) - 1)
               arrears_state unknown   → min(bill_stress_sensitivity
                                              × max(0, prev_annual_bill / threshold - 1),
                                              base_rate × (BILL_STRESS_MAX_RATIO - 1))
           clamped to [0.0, 0.95].

Where effective_rate_sensitivity = rate_sensitivity × (1 - hedge_fraction × HEDGE_SENSITIVITY_REDUCTION)

Hedge fraction signal (Phase 15d):
  The company knows the hedge fraction it applied to each customer contract.
  A fully hedged customer (hf=1.0) experienced near-fixed prices regardless
  of market moves; they are less sensitive to the headline rate increase at
  renewal because their last contract felt stable. HEDGE_SENSITIVITY_REDUCTION=0.4:
  hf=1.0 → 40% rate sensitivity reduction; hf=0.5 → 20% reduction; hf=0.0 → no change.
  This reduces the structural over-estimation of churn in crisis years (2021-22)
  where rate increases were extreme but hedged customers had stable bills.

Gas fuel uses separate constants (Phase 14b):
  GAS_RATE_SENSITIVITY = 0.6: gas contracts have fewer alternative suppliers
    and are often bundled with electricity — customers are stickier on gas alone.
  GAS_BASE_CHURN_RATE = 0.08: dual-fuel gas legs almost never churn
    independently; base rate lower than electricity.
  Bill stress term is not applied to gas (pass annual_consumption_kwh=0).

The bill burden term was built to capture what the rate-change-only model misses:
  - When rates fall from crisis peaks, rate_increase_pct turns negative
    and can push the estimate to 0 even for high-risk large customers
  - But a customer who spent £11,000/year last year at crisis prices is
    under more financial stress than rate % alone shows -- their budgets
    are stretched, they're shopping around
  - The company can observe this: it issued those bills and knows the
    customer's metered consumption (annual_consumption_kwh from meter reads)
  - bill_stress = (old_rate × annual_kwh / 1000) / THRESHOLD -- 1
    activates only when the PREVIOUS year's bill exceeded £3,000 GBP,
    and is CEILINGED at the published arrears ratio (`BILL_STRESS_MAX_RATIO`)

**AND THE LAST LINE OF THAT ARGUMENT IS REFUTED, corrected here beside the claim rather than
over it (2026-09-22).** It used to end *"(the threshold where empirically customers start
actively switching)"*, which cited nothing and is contradicted by the sources this repository
already holds. Ofgem/BMG *Understanding Consumers' Energy Tariff Choices* (n=3,235, Mar-Apr
2024) puts the Spearman correlation between household energy SPEND and switching propensity at
-0.07 to +0.05 and says in words that *"reported household spending on energy has a very limited
impact on how consumers evaluate prospective deals"*. The whole finding, with what IS established
about affordability and arrears, what the term measures instead, and why the number is
deliberately NOT re-picked: `docs/market_research/is_there_a_bill_level_at_which_switching_rises.md`.

**READ IT BEFORE TRUSTING ANY BILL-LEVEL REASONING IN THIS MODULE.** The paragraph above and the
2022 correction in `estimate_churn_probability`'s own docstring disagree with each other, and the
2022 one is the one with a source.

**AND THE TERM IS NOW BOUNDED TO WHAT THAT SOURCE SUPPORTS (2026-09-23).** Being refuted did not
stop it being the LARGEST term in the model: `max(0, bill/3000 - 1)` grows without limit in
consumption, so at 100,000 kWh on the Jan-Mar 2023 cap it returned 5.37 and pinned the estimate at
1.0 with no rate move at all -- and that reading is what made the neighbouring SOURCED size term's
saturation control red and read exactly like the new term running away. It is now ceilinged at
`BILL_STRESS_MAX_RATIO`, the only published measurement of distress-driven switching (Ofgem CIM
wave 6, Table 56: arrears 1.28x). See that constant for why a ratio may cross where a six-month
rate may not, and why bounding is not the same as re-picking.

**WHAT IS STILL OWED, so the bound is not mistaken for a repair:** the term is bounded, not
retired. Retiring it needs the replacement the research names -- a per-household hazard against
the supplier's OWN arrears ledger, keyed to a STATE rather than to a bill level. That hazard's
magnitude is already established (it is the same 1.28x); what it needs is the ledger wiring and
the downstream publishers that still describe this term. Filed at
`docs/staging/SEAT_RESULT_THE_REFUTED_KNEE_IS_BOUNDED_TO_ITS_EVIDENCE_AND_TWO_PUBLISHERS_STILL_CALL_THE_BELIEF_FLAT_2026-09-23.md`.

**AND THE REPLACEMENT IS NOW BUILT AND WIRED (2026-09-25), which changes what is owed rather
than discharging it.** `arrears_state` reads the company's own collections ledger and the knee is
NOT REACHED for any caller that supplies it -- see `_CIM_W6_NO_DEBT_SWITCH_RATE` for the published
pair, both arms over the survey's own base, and for what is deliberately not claimed. The residual
is exact and is written down rather than implied: the knee still runs on the `unknown` branch,
because retiring it outright means rewriting the eight control modules that assert what it
computes and a term half-removed is worse than either end. Two things are therefore true at once
and both belong on this page -- the model can now express the one association the published record
establishes, and a refuted term is still reachable by a caller that has not looked at its own
ledger.
"""
from __future__ import annotations

import math

from company.crm.competitive_pressure import derived_market_pressure_multiplier

BASE_CHURN_RATE = 0.10
RATE_SENSITIVITY = 0.8
GAS_BASE_CHURN_RATE = 0.08
GAS_RATE_SENSITIVITY = 0.6
TENURE_DISCOUNT_PER_YEAR = 0.01
MAX_TENURE_DISCOUNT_YEARS = 5
#: THE SIZE TERM'S REFERENCE SCALE — Ofgem TDCV Medium bands, which this company already holds in
#: `company/compliance/domain_invariants` (`TDCV_ELEC_MEDIUM` 2,300–2,700, `TDCV_GAS_MEDIUM`
#: 9,000–10,000 kWh/yr, source "Ofgem TDCV 2026 review"). The midpoints are used, and nothing is
#: picked: a reference is needed to say "bigger than typical" at all, and the published typical
#: value is what typical means. A company observable — a supplier meters its own customers and
#: Ofgem publishes the band.
SIZE_REFERENCE_KWH_ELEC = 2500.0
SIZE_REFERENCE_KWH_GAS = 9500.0

#: How far the size scale is allowed to run. The world's own response over this book spans 11.57x
#: (p50 1.6, p90 2.7, max 11.7); this caps the BELIEF's scale at the same order so a single
#: enormous account cannot dominate the book's expected churn. Not a calibration of the effect —
#: the effect is the ratio itself — but a refusal to extrapolate a domestic survey past the
#: domestic range. The world caps the same way, by handing non-domestic segments a market-average
#: scale rather than their own (`bill_scale_for` returns None off-domestic).
MAX_SIZE_SCALE = 4.0


def rate_response_size_scale(annual_consumption_kwh: float, fuel: str, segment: str) -> float:
    """How many reference households' worth of pounds one point of price move is to this account:
    own metered kWh over the published typical, capped at MAX_SIZE_SCALE. The one definition the
    rate term and B8's learned correction share (PB5), so a percent move becomes pounds the same
    way on both. Full reasoning at the size term in `estimate_churn_probability`.

    OFF-DOMESTIC AND UNKNOWN BOTH GET 1.0, for different reasons that land in the same place. The
    survey is a DOMESTIC survey, so extrapolating it onto an I&C account is the x599.6 mistake the
    world already documents and refuses. And an account with no consumption on record gets the
    unscaled response rather than a guessed one -- a zero would silence the rate term entirely,
    which is a louder error than not scaling it.
    """
    reference_kwh = SIZE_REFERENCE_KWH_GAS if fuel == "gas" else SIZE_REFERENCE_KWH_ELEC
    if segment == "resi" and annual_consumption_kwh and annual_consumption_kwh > 0:
        return min(float(annual_consumption_kwh) / reference_kwh, MAX_SIZE_SCALE)
    return 1.0


BILL_STRESS_SENSITIVITY = 0.25
#: A NAMED GAP, NOT A THRESHOLD ANYONE PUBLISHED — and it was searched for before this was written
#: (2026-09-22, Lane 0). Full working, with the seven places looked and what each holds:
#: `docs/market_research/is_there_a_bill_level_at_which_switching_rises.md`.
#:
#: NOT ESTABLISHED: any bill level at which GB domestic switching activity rises. Ofgem publishes
#: switching cut by tariff type, payment method, supplier size, debt, bill difficulty, satisfaction
#: and prior switching (CIM wave 6, Table 56) and does NOT publish it cut by bill size.
#:
#: ESTABLISHED, AND IT REFUTES THE SHAPE RATHER THAN THE LEVEL: Ofgem/BMG *Understanding
#: Consumers' Energy Tariff Choices* (n=3,235, fieldwork Mar-Apr 2024, published Jul 2025) — its
#: Table 3 puts the Spearman correlation between household energy SPEND and switching propensity
#: at **-0.07 to +0.05**, a band that does not clear zero in either direction, and the publisher
#: states outright that *"reported household spending on energy has a very limited impact on how
#: consumers evaluate prospective deals."* A knee asserts the STRONGEST form of dependence on that
#: variable — identically absent below, linear above — and the closest published source puts the
#: dependence at approximately none. So a knee is the wrong SHAPE and the bill LEVEL is the wrong
#: VARIABLE; this is a finding about the model, not a calibration.
#:
#: WHICH WAY THE ERROR RUNS, MEASURED rather than reasoned about. At Ofgem's own benchmark
#: electricity consumption (3,100 kWh) this term is IDENTICALLY ZERO in every published cap window
#: 2019-2025 — including the Jan-Mar 2023 peak of 674.7 GBP/MWh, which puts the benchmark
#: household at GBP 2,092. It has never expressed crisis distress because the crisis never reached
#: it. What it does select on is CONSUMPTION, and where it starts is set by the price deck: the
#: knee moves 18,160 kWh -> 4,446 kWh across the record, 4.1x, with nothing about any household
#: changing. Within the GB domestic population a large electricity bill is a large house, so a term
#: named for financial distress selects, if anything, AGAINST the households Table 56 shows are
#: more likely to switch (arrears 1.28x, bill difficulty 1.26x against a 5.3% base).
#:
#: WHAT IT WOULD TAKE TO DO IT PROPERLY: a per-household hazard against the supplier's OWN arrears
#: and payment-difficulty ledger — a company observable, inside the wall, and the variable the CIM
#: banner shows carries the association. That is a different term keyed to a different quantity,
#: and building it was not in this pass's scope.
#:
#: WHY THE NUMBER IS NOT RE-PICKED, said plainly because it is the tempting move: every candidate
#: would be chosen for how many supply legs it puts either side of it, which is goal-seeking
#: against a published figure, and none would be better sourced than this one. 3000.0 is left
#: standing as the historical value with its provenance now reconstructible — which is exactly the
#: difference between a named gap and the GBP 150 CAC.
BILL_STRESS_THRESHOLD_GBP = 3000.0

#: THE ONLY ESTABLISHED MAGNITUDE FOR DISTRESS-DRIVEN SWITCHING, AND THEREFORE THE CEILING ON A
#: TERM THAT CLAIMS TO BE ONE (2026-09-23). Ofgem *Consumer Impacts of Market Conditions* wave 6,
#: Table 56: households whose ARREARS are "getting harder" switched at 6.8% in six months against a
#: 5.3% population base — 1.28x. That banner is the supplier's OWN ledger, it is the variable the
#: research above shows carries the association, and 1.28x is the largest number the published
#: record puts on financial distress as a driver of switching.
#:
#: WHY IT IS A RATIO AND NOT A RATE. 6.8% counts switches in SIX MONTHS; this model's base rate is
#: per renewal. Importing the level would be a units error of exactly the kind this project keeps
#: paying for, so only the unit-free ratio crosses — the same normalisation, on the same table, that
#: `enriched_churn_estimate._CIM_SWITCH_RATE_BY_METHOD` already applies to the payment-method banner.
#:
#: WHAT IT BOUNDS AND WHY THAT IS NOT GOAL-SEEKING. `bill_stress` is refuted in SHAPE (a knee) and
#: in VARIABLE (bill level) — see the block above — but it is still in the model, and it was
#: UNBOUNDED: `max(0, bill/3000 - 1)` grows without limit in consumption, so at 100,000 kWh and the
#: Jan-Mar 2023 cap the term alone returned 5.37 and pinned the estimate at the 1.0 ceiling with no
#: rate move at all. That is not a small error at the tail; it is the refuted term overwhelming every
#: sourced term in the model, and it is what made the neighbouring size term's saturation control red
#: and read exactly like the NEW term running away.
#:
#: The ceiling is not chosen for what it does to any count. It is the statement that **a term
#: claiming to measure financial distress may not assert more distress-driven switching than the
#: only published measurement of distress-driven switching**. Everything the term produced above
#: this ceiling was never the distress claim — it was the CONSUMPTION claim wearing its name, and
#: the consumption claim already has a properly-shaped, separately-sourced home fifteen lines down
#: (the size term, which is a ratio on the rate response and saturates at MAX_SIZE_SCALE).
#:
#: IT IS A CEILING ON THE UPLIFT, EXPRESSED AGAINST EACH SEGMENT'S OWN BASE RATE, because 1.28x is
#: a ratio on a switching rate and the base rate is what this model calls that. resi/SME: 0.10 x
#: 0.283 = 0.0283. gas: 0.08 x 0.283 = 0.0226. I&C is unaffected — its sensitivity is already 0.0.
#:
#: THIS BOUNDS THE TERM; IT DOES NOT RETIRE IT. Retirement needs the replacement the research names
#: — a per-household hazard against the arrears ledger, keyed to the state rather than to the level
#: — and that is a different term against a different observable. Filed, with this ratio already
#: established as its magnitude.
_CIM_W6_ARREARS_SWITCH_RATE = 0.068
#: THE BASE THE ROW ABOVE IS QUOTED AGAINST, and it must be this one or the ratio means nothing.
#: Ofgem *Consumer Impacts of Market Conditions* wave 6, Table 56 (question C4, base n=3,458,
#: reported behaviour over the past six months): 5.3% of the surveyed population switched supplier.
#: Read in `docs/market_research/what_a_supplier_can_observe_about_switching_propensity_cim_w6.md`,
#: which is also where the banner's tautology traps are named. Normalising on the survey's own base
#: rather than on this book's is what makes the result a RATIO the company may carry rather than a
#: level it may not: see `BILL_STRESS_MAX_RATIO`.
_CIM_W6_POPULATION_SWITCH_RATE = 0.053
BILL_STRESS_MAX_RATIO = _CIM_W6_ARREARS_SWITCH_RATE / _CIM_W6_POPULATION_SWITCH_RATE

# ---------------------------------------------------------------------------
# THE REPLACEMENT FOR THE REFUTED KNEE: a per-household hazard read from the company's OWN
# arrears ledger, keyed to a STATE and not to a bill level (2026-09-25).
# ---------------------------------------------------------------------------
#
# WHY THIS IS A DIFFERENT TERM AND NOT A NEW NUMBER. `bill_stress` asserts that a household's own
# SPEND drives its propensity to switch. Ofgem/BMG *Understanding Consumers' Energy Tariff
# Choices* (n=3,235) puts that correlation at -0.07 to +0.05 and DESNZ QEP 2.7.1 runs the other
# way -- switching 15.57% (2021) -> 3.06% (2022) while every household's bill rose -- so the
# VARIABLE is wrong and the knee SHAPE asserts the strongest available form of a dependence that
# is approximately absent. The knowledge map's instruction is explicit and is followed here to the
# letter: build the hazard against the company's own arrears ledger, and do NOT move 3,000.0 to
# some other number, because every candidate would be chosen for how many of this book's legs it
# puts either side of it.
#
# WHAT IS ESTABLISHED IS A PAIR OF COLUMNS ON ONE TABLE OVER ONE DENOMINATOR. Ofgem *Consumer
# Impacts of Market Conditions* wave 6, Table 56 (question C4, base n=3,458, reported behaviour
# over the past six months), population base 5.3%:
#
#     arrears "getting harder"   6.8%   =  1.28x the population base
#     no debt                    4.2%   =  0.79x the population base
#
# Both are quoted against 5.3% here and neither is ever quoted against the other. The 1.6x that
# appears in the knowledge map is 6.8/4.2 -- a THIRD quantity with a different denominator, and
# that row says in terms that the two must not be quoted for each other. Only the unit-free ratio
# crosses into this model, for the same reason `BILL_STRESS_MAX_RATIO` gives: 6.8% counts switches
# in SIX MONTHS and this model's base rate is per renewal.
#
# THE TWO COLUMNS ARE NOT THE SAME KIND OF FACT, and that -- not a taste for granularity -- is
# what fixes the state vocabulary below. "No debt" is a LEVEL: a household either owes nothing or
# it does not, and one observation of one ledger settles it. "Getting harder" is a DIRECTION: it
# is a household reporting that keeping up is harder than it WAS, and no single observation of any
# ledger can be that. So the ledger's witness of the published column is an arrears position that
# GREW between two observations, and an account that is merely in arrears today is not that
# column -- it is a household Table 56 does not publish at all, and it gets the population's own
# propensity with the gap declared.
#
# WHAT THIS EXPRESSES THAT THE REFUTED TERM STRUCTURALLY COULD NOT: a hazard BELOW the population
# base. `max(0, bill/threshold - 1)` is one-sided by construction, so a household the published
# record says shops LESS than average could only ever be handed the population average. 0.79x is
# the larger half of what Table 56 actually measured and the old term had no way to say it at all.
#
# THE EVENT AMPLITUDE IS NOT CLOSED HERE AND MUST NOT BE. These are standing STATES; nothing
# published measures how far a bill-shock EVENT moves the probability of shopping.
# `simulation/household_segments.BILL_SHOCK_ENGAGEMENT_MULTIPLIER` is the world-side counterpart
# and is a declared `None` for exactly that reason. It stays one.
#
# WALL: every input here is the supplier's own accounts-receivable ledger
# (`company/billing/arrears_engine.collections_snapshot`). A supplier knows who owes it money.
# Nothing reads a world internal, and no ground truth crosses.
_CIM_W6_NO_DEBT_SWITCH_RATE = 0.042

#: No undisputed overdue balance on the company's own ledger -- Table 56's "no debt" column.
ARREARS_STATE_NO_DEBT = "no_debt"
#: The undisputed overdue balance GREW against the previous observation of this same account: the
#: ledger's own witness of Table 56's "getting harder" column. It is keyed to the AMOUNT and not
#: to the age deliberately -- `max_days_overdue` climbs by one every day an unpaid bill sits
#: there, so an age test would read every static arrears as deteriorating and collapse the
#: partition onto one state while looking exactly like a working mechanism.
ARREARS_STATE_WORSENING = "worsening"
#: In arrears and not worsening. TABLE 56 PUBLISHES NO COLUMN FOR THIS HOUSEHOLD, so it carries
#: the population's own propensity. That is a declared gap and not a finding that arrears do not
#: matter to it.
ARREARS_STATE_IN_ARREARS_STEADY = "in_arrears_steady"
#: The company has not looked at the ledger, or looked and could not tell. Fail closed: no
#: distress is asserted about a household nothing was observed of.
ARREARS_STATE_UNKNOWN = "unknown"
ARREARS_STATES = (
    ARREARS_STATE_NO_DEBT,
    ARREARS_STATE_WORSENING,
    ARREARS_STATE_IN_ARREARS_STEADY,
    ARREARS_STATE_UNKNOWN,
)

#: Each arm DERIVED from the published pair over the published base, never written as a decimal.
#: A literal here would survive the day someone corrected one of the two rates, which is the whole
#: reason the rates are separate constants.
_ARREARS_HAZARD_RATIO = {
    ARREARS_STATE_NO_DEBT: _CIM_W6_NO_DEBT_SWITCH_RATE / _CIM_W6_POPULATION_SWITCH_RATE,
    ARREARS_STATE_WORSENING: _CIM_W6_ARREARS_SWITCH_RATE / _CIM_W6_POPULATION_SWITCH_RATE,
    ARREARS_STATE_IN_ARREARS_STEADY: 1.0,
    ARREARS_STATE_UNKNOWN: 1.0,
}

#: The ledger field the state is read from. Named once so the mapping below and the controls over
#: it cannot drift from `collections_snapshot`'s own key.
ARREARS_LEDGER_FIELD = "undisputed_overdue_gbp"
#: Pence. Two ledger reads that differ by less than this are the same position, not a trend --
#: `collections_snapshot` already rounds to 2dp, so anything smaller is float noise rather than a
#: household falling further behind.
_ARREARS_MOVE_TOLERANCE_GBP = 0.01


def arrears_hazard_ratio(arrears_state: str) -> float:
    """This state's switching propensity as a RATIO of the population's, from Ofgem CIM w6 Table 56.

    Refuses an unknown state by name rather than falling back to 1.0: a caller that invents a
    fifth state is asserting something about a household, and silently handing it the population
    average would publish that assertion as "no effect found".
    """
    try:
        return _ARREARS_HAZARD_RATIO[arrears_state]
    except KeyError:
        raise ValueError(
            f"unknown arrears state {arrears_state!r}; Ofgem CIM w6 Table 56 publishes columns "
            f"for {ARREARS_STATE_NO_DEBT!r} and {ARREARS_STATE_WORSENING!r} only, and this model "
            f"carries {ARREARS_STATES!r}. A new state needs a published column, not a default."
        ) from None


def arrears_stress_uplift(base_rate: float, arrears_state: str) -> float:
    """The churn uplift this household's ARREARS STATE asserts, against its segment's own base.

    SIGNED, and the sign is the point: `no_debt` returns a NEGATIVE uplift because Table 56 puts
    those households BELOW the population base (4.2% against 5.3%). The term it replaces could
    not go below zero at all.

    Expressed against `base_rate` because 1.28x and 0.79x are ratios on a switching RATE and the
    base rate is what this model calls that -- the same normalisation `bill_stress_uplift_ceiling`
    already applies, and the reason a six-month level may not cross while a ratio may.
    """
    return max(0.0, float(base_rate)) * (arrears_hazard_ratio(arrears_state) - 1.0)


def arrears_state_from_collections(snapshot, previous=None) -> str:
    """Read this account's arrears STATE from the company's own collections snapshot.

    `snapshot` is `company.billing.arrears_engine.collections_snapshot`'s return value, and
    `previous` is the same account's PRIOR snapshot when the company has one. Both are the
    supplier's own ledger; nothing else is consulted.

    FAIL CLOSED ON EVERY UNCERTAINTY, and each one returns `unknown` rather than an arm:
      * the field is absent or not a number -- the company did not look, or could not tell;
      * no previous snapshot, and this account IS in arrears -- one reading is a LEVEL, and the
        published column is a DIRECTION. This is the case that would be quietly wrong if the
        two were treated as one, and it is why `in_arrears_steady` is not the default for an
        account seen once.

    "No debt" needs no previous reading because it IS a level: zero undisputed overdue today is
    the published column, whatever it was last month.
    """
    overdue = _ledger_overdue_gbp(snapshot)
    if overdue is None:
        return ARREARS_STATE_UNKNOWN
    if overdue <= _ARREARS_MOVE_TOLERANCE_GBP:
        return ARREARS_STATE_NO_DEBT
    before = _ledger_overdue_gbp(previous)
    if before is None:
        return ARREARS_STATE_UNKNOWN
    if overdue > before + _ARREARS_MOVE_TOLERANCE_GBP:
        return ARREARS_STATE_WORSENING
    return ARREARS_STATE_IN_ARREARS_STEADY


def _ledger_overdue_gbp(snapshot) -> float | None:
    """This account's undisputed overdue balance, or None if the snapshot cannot say."""
    if not isinstance(snapshot, dict):
        return None
    value = snapshot.get(ARREARS_LEDGER_FIELD)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value)


HEDGE_SENSITIVITY_REDUCTION = 0.4
#: THE ASYMPTOTE, AND IT IS 1.0 BECAUSE NOBODY IS UNCONDITIONALLY CAPTIVE. It was 0.95 until
#: 2026-08-25, and that five points was a floor of customers modelled as STAYING WHATEVER THEY
#: ARE CHARGED. Harmless in a belief that is only reported -- and it was only reported for
#: months, scored against the world's truth and looking healthy, because real renewals sit at
#: ±10% where the curve is fine. Fatal the moment a decision was made out of it: expected value
#: is `P(stay) x margin x volume`, so a P(stay) that never falls below 5% makes expected value
#: monotone increasing in price WITHOUT LIMIT, and the first maximiser to run against it
#: (`company/pricing/value_based_renewal.py`) priced every one of 263 real accounts thirty to a
#: hundred times the flat rule and reported no losses. The maximiser was not wrong. It found
#: what the model actually said.
#:
#: WHAT WAS NOT DONE, said plainly because it was the tempting move: nudging this number until
#: the pricing arm behaved. That is goal-seeking against a calibrated belief (R12), and the
#: figure that came out would have been one chosen to make a pricing rule look sensible. What
#: changed instead is a SHAPE, in the direction that costs the company more rather than less:
#: above the elbow `P(stay)` now decays exponentially toward zero instead of flattening onto a
#: captive 5%, so a supplier that prices far enough above the market loses everybody, which is
#: the only thing a retail market has ever done. Every estimate below the elbow -- which is
#: every estimate any real renewal in this book has ever produced -- is byte-for-byte unchanged.
MAX_CHURN_PROBABILITY = 1.0
# Phase QP+1 (0.95-ceiling calibration fix, PRIORITIES.md P1, flagged since Phase QB):
# a hard clamp at MAX_CHURN_PROBABILITY collapsed every sufficiently large single-renewal
# rate rise into an indistinguishable 95% -- most visibly in the Decision Event Ledger's
# C_IC1 case (Phase QP), where a 95% company estimate sized a real retention discount
# against a SIM truth of 4%. Above CHURN_SATURATION_ELBOW the raw linear score is passed
# through an asymptotic curve instead of a hard clamp, so genuinely different elevated
# risk levels (e.g. a 50% vs a 150% I&C rate rise) stay distinguishable below the ceiling;
# only truly extreme spikes (300%+) still read as ~95%. Below the elbow, behaviour is
# byte-for-byte unchanged (identity) -- this only touches the region that used to clamp.
CHURN_SATURATION_ELBOW = 0.90
CHURN_SATURATION_SCALE = 0.30
# Phase 27e: I&C-specific churn constants.
# I&C customers shop via brokers at every renewal — base churn is higher and
# rate sensitivity is stronger than residential/SME. Tenure loyalty is lower
# (brokers switch regardless of relationship).
# Bill stress sensitivity is 0 for I&C: large industrial sites have large
# bills by nature (4 GWh at £54/MWh = £216k/yr) but are not "financially
# stressed" by bill size. I&C churn is driven by rate comparison via brokers
# (captured by IC_RATE_SENSITIVITY=1.5x), not absolute bill magnitude.
# Setting sensitivity=0 fixes systematic 95% overestimate for mid-size I&C.
IC_BASE_CHURN_RATE = 0.20       # brokers shop every renewal regardless
IC_RATE_SENSITIVITY = 1.5       # highly price-sensitive -- 10% rate rise -> +15% churn
IC_TENURE_DISCOUNT_PER_YEAR = 0.005  # less loyalty benefit per year
IC_BILL_STRESS_THRESHOLD_GBP = 50_000.0  # retained for backward-compat; unused when sensitivity=0
IC_BILL_STRESS_SENSITIVITY = 0.0    # I&C: rate-driven churn, not bill-size-driven

#: THE SEGMENT VALUES `estimate_churn_probability` ACTUALLY BRANCHES ON, exported so a
#: caller can check its own vocabulary against this one instead of assuming they match.
#:
#: They did not match, and it cost the value arm its whole measured loss (2026-08-26,
#: WORKER_FINDING_THE_VALUE_ARMS_WHOLE_LOSS_IS_ONE_INDUSTRIAL_ACCOUNT_PRICED_AS_A_HOUSEHOLD).
#: `renewal_margin_uplift` collapsed every account to `"resi"`/`"SME"` because the cost
#: tables take two, so `IC_SEGMENT` -- and with it the whole point of the constants above,
#: which exist to switch bill-size-driven churn OFF for industrial customers -- was
#: unreachable from the only production caller. On a 3.9 GWh account the SME path returns
#: P(leave) = 1.0000 at EVERY candidate margin, including margins below what the company
#: already charges.
#:
#: THIS IS THE THIRD SEGMENT VOCABULARY IN THIS COMPANY and the reason it is exported
#: rather than left implicit: `company/pricing/segment_profitability.KNOWN_SEGMENTS` uses
#: `{"residential_credit", "residential_ppm", "sme", "i_and_c"}` and
#: `saas/cost_to_serve` takes two. A caller that imported the wrong one would match
#: NOTHING and silently fall back -- which is exactly the failure this constant exists to
#: make checkable.
IC_SEGMENT = "I&C"
SME_SEGMENT = "SME"
RESI_SEGMENT = "resi"
CHURN_SEGMENTS = (RESI_SEGMENT, SME_SEGMENT, IC_SEGMENT)
# Phase 22a: post-crisis churn hangover. When the company observes that a
# customer's prior term had a large net loss (>20% of revenue), customers
# who survived crisis prices remain financially anxious even after rates fall.
# The rate-change signal collapses to near-zero when rates improve (negative
# rate_increase_pct), but actual churn stays elevated for 2 renewal periods.
CRISIS_HANGOVER_BASE_UPLIFT = 0.12   # added to churn probability during hangover
CRISIS_HANGOVER_WINDOW_PERIODS = 2   # hangover persists for this many renewals
# Phase 33: active/passive renewal split.
# ~65% of domestic/SME customers roll to SVT by inaction at term end (passive).
# Passive rollers are inert: low base churn, very low rate sensitivity.
# Active renewers (35%) explicitly choose a new fixed deal — full churn model applies.
# SVT inertia data: Ofgem Consumer Engagement Surveys 2018-2019; CMA 2016 investigation.
PASSIVE_RENEWAL_RATE = 0.35         # probability a renewal is "active" (picks a new fix)
PASSIVE_BASE_CHURN_RATE = 0.05      # ~10%/year; SVT leavers are the most inert segment
PASSIVE_RATE_SENSITIVITY = 0.1      # rate changes don't drive passive customers to switch
PASSIVE_CHURN_CAP = 0.10            # SIM ground-truth cap for passive churn rolls
# Crisis years (2022 in UK): no fixed deals available — ALL renewals are forced passive.
CRISIS_PASSIVE_YEARS = frozenset({"2022"})


def _saturate_churn_probability(raw: float) -> float:
    """Asymptotically approach MAX_CHURN_PROBABILITY above CHURN_SATURATION_ELBOW instead
    of hard-clamping. Identity below the elbow -- unchanged behaviour for every estimate
    that was not previously being clamped.

    Since 2026-08-25 that asymptote is 1.0, so `1 - p` decays exponentially toward zero and
    there is no price at which a residual share of the book is modelled as staying. The
    function is UNCHANGED; what changed is the constant it reads. That is the whole of the
    "captive floor" fix, and it is worth noticing how small it is next to how much it was
    holding up: a decision that maximises `P(stay) x margin` is unbounded for any asymptote
    below 1.0 and bounded for 1.0 exactly."""
    if raw <= 0.0:
        return 0.0
    if raw <= CHURN_SATURATION_ELBOW:
        return raw
    x = (raw - CHURN_SATURATION_ELBOW) / CHURN_SATURATION_SCALE
    headroom = MAX_CHURN_PROBABILITY - CHURN_SATURATION_ELBOW
    saturated = CHURN_SATURATION_ELBOW + headroom * (1.0 - math.exp(-x))
    return min(MAX_CHURN_PROBABILITY, saturated)


def is_active_renewal(term_start_str: str, seed: str, active_probability: float | None = None) -> bool:
    """Return True if this renewal is an 'active' choice, False if passive SVT roll.

    `active_probability` defaults to the flat population-wide PASSIVE_RENEWAL_RATE
    (35%) when not supplied -- unchanged behaviour for any caller that doesn't pass
    it. Phase 2 (CORE_FIDELITY_PHASES.md, household engagement archetype) threads a
    per-customer probability here instead, so a household's active/passive/
    disengaged trait is persistent across its whole tenure rather than a fresh
    coin-flip every renewal. This module stays free of any `simulation.*` import
    (epistemic wall) -- the caller (simulation/run_phase2b.py) resolves the
    customer's archetype via simulation/household_segments.py and passes the
    plain float in.

    Crisis years (CRISIS_PASSIVE_YEARS) force all renewals passive — no fixed deals were
    available to switch to (UK 2022: suppliers withdrew fixed tariffs as wholesale costs
    exceeded the Ofgem price cap).
    """
    import random as _rnd
    year = term_start_str[:4]
    if year in CRISIS_PASSIVE_YEARS:
        return False
    threshold = PASSIVE_RENEWAL_RATE if active_probability is None else active_probability
    return _rnd.Random(f"active_renewal_{seed}").random() < threshold


def estimate_passive_churn_probability(
    old_rate_gbp_per_mwh: float,
    new_rate_gbp_per_mwh: float,
    tenure_years: float,
    renewal_year: int | None = None,
) -> float:
    """Churn estimate for a passive SVT-roller.

    Uses SVT-inertia constants: low base rate, very low rate sensitivity.
    These customers don't actively respond to rate changes — their churn
    is driven mainly by life events (house moves), not price signals.

    renewal_year: if given, scales the estimate by the published market
        switching multiplier (`company.crm.market_conditions`) — even inert
        SVT-rollers are more/less likely to move when competitor deals are
        more/less attractive that year. Defaults to None (multiplier 1.0,
        unchanged behaviour) for backward compatibility.
    """
    if old_rate_gbp_per_mwh > 0:
        rate_increase_pct = (new_rate_gbp_per_mwh - old_rate_gbp_per_mwh) / old_rate_gbp_per_mwh
    else:
        rate_increase_pct = 0.0
    tenure_discount = TENURE_DISCOUNT_PER_YEAR * min(tenure_years, MAX_TENURE_DISCOUNT_YEARS)
    p = PASSIVE_BASE_CHURN_RATE + PASSIVE_RATE_SENSITIVITY * rate_increase_pct - tenure_discount
    p = max(PASSIVE_BASE_CHURN_RATE, min(PASSIVE_CHURN_CAP, p))
    p *= derived_market_pressure_multiplier(renewal_year)
    return max(0.0, min(MAX_CHURN_PROBABILITY, p))


def bill_stress_uplift_ceiling(base_rate: float) -> float:
    """The most churn uplift the REFUTED bill-stress term is allowed to assert, for one segment.

    `base_rate x (BILL_STRESS_MAX_RATIO - 1)`. See `BILL_STRESS_MAX_RATIO` for the source (Ofgem
    CIM wave 6, Table 56, arrears banner) and for why a ratio crosses where a six-month rate
    cannot.

    EXPORTED RATHER THAN INLINED so the one other place that re-derives this term independently
    in order to measure it -- `tools/churn_belief_size_response.py` -- CAN ask the model for the
    bound rather than carry a second copy of it. It does not yet: at the time of writing it
    composes its deafness clause from a per-run census precisely because this constant was
    uncommitted, so what lands here is the door and not the wiring. Two modules answering one
    question is how they drift apart without either looking wrong, and this particular pair exists
    precisely to be compared against each other.
    """
    return max(0.0, float(base_rate)) * (BILL_STRESS_MAX_RATIO - 1.0)


def estimate_churn_probability(
    old_rate_gbp_per_mwh: float,
    new_rate_gbp_per_mwh: float,
    tenure_years: float,
    annual_consumption_kwh: float = 0.0,
    fuel: str = "electricity",
    hedge_fraction: float = 0.0,
    hangover_periods_remaining: int = 0,
    segment: str = "resi",
    market_move_pct: float = 0.0,
    arrears_state: str = ARREARS_STATE_UNKNOWN,
    reference_rate_gbp_per_mwh: float | None = None,
    best_deal_gap_share: float | None = None,
) -> float:
    """Estimate churn probability from observable renewal signals.

    old_rate: unit rate (GBP/MWh) on the expiring contract
    new_rate: unit rate (GBP/MWh) on the renewal offer
    tenure_years: years since the customer original acquisition date
    annual_consumption_kwh: customer's estimated annual consumption (from
        meter reads). Used to compute prev-year bill burden. Defaults to 0
        (no bill stress term) for backwards compatibility.
    fuel: "electricity" (default) or "gas" — selects fuel-specific constants.
        Gas uses lower base rate (0.08) and lower rate sensitivity (0.6)
        to reflect stickier dual-fuel gas contracts with fewer alternatives.
    hedge_fraction: fraction of the previous term that was hedged (0.0-1.0).
        The company knows this from its own hedging records. A well-hedged
        customer experienced stable prices; their rate sensitivity is reduced
        by HEDGE_SENSITIVITY_REDUCTION proportionally to the hedge fraction.
        Defaults to 0.0 (no hedge adjustment) for backwards compatibility.
    segment: "resi" (default), "SME", or "I&C". I&C uses broker-driven
        constants (higher base churn, higher rate sensitivity, less tenure
        loyalty) reflecting that sophisticated buyers shop at every renewal.
    arrears_state: this household's position on the company's OWN arrears ledger, one of
        `ARREARS_STATES`, read by `arrears_state_from_collections` from
        `company.billing.arrears_engine.collections_snapshot`. Defaults to
        `ARREARS_STATE_UNKNOWN`, which is byte-for-byte the behaviour of every estimate this
        model produced before 2026-09-25. Supplying it moves the distress claim off the refuted
        bill-level knee and onto the one association Ofgem CIM w6 Table 56 positively
        establishes -- see `_CIM_W6_NO_DEBT_SWITCH_RATE` for the pair, the denominator they are
        both quoted against, and what is deliberately NOT claimed.
    market_move_pct: how far the WHOLE MARKET's price moved over the same window, as a
        fraction (0.667 = the market rose 66.7%). The rate response is taken on this
        customer's rate change NET OF IT -- see below. Defaults to 0.0, which is no netting
        and behaviour identical to every estimate this model has ever produced.
    reference_rate_gbp_per_mwh: the company's own reading of the published default tariff for
        this fuel on the renewal date, on the offer's VAT basis. When given, the rate term reads
        the offer's GAP TO IT, and `market_move_pct` is not netted: the reference is today's
        market level, so the market's move is already inside it. `old_rate` still sets the
        bill-stress term. `None` is the move from `old_rate`, unchanged.

        Why (2026-10-02): the move from the household's own last price ratchets with the
        supplier's own uplifts. A household priced 1.7x the default last term reads a further
        rise as small. Over 18 rolled value-arm renewals that input ranked churn at r = -0.12
        against the world. See
        `docs/staging/SEAT_FINDING_THE_VALUE_ARMS_CHURN_BELIEF_PRICES_THE_MOVE_FROM_ITS_OWN_LAST_PRICE_AND_THE_WORLD_PRICES_THE_GAP_TO_THE_MARKET_2026-10-02.md`.

    THE RATE RESPONSE IS ON THE SUPPLIER-SPECIFIC MOVE, NOT ON THE BILL (2026-08-25). A
    customer whose bill rises 60% because THIS SUPPLIER raised its price, and one whose bill
    rises 60% because the market did, are not facing the same decision: the first has a
    cheaper alternative and it is obvious -- the market average -- and the second has nowhere
    to go. That second case is not a hypothesis; it is 2022, when domestic bills reached
    £3,549/yr and switching COLLAPSED to 3-4%, and it is the largest single feature of the
    published series this model's sensitivity was fitted to.

    So `rate_sensitivity` now multiplies `rate_increase_pct - market_move_pct` and the
    market-wide component carries NO independent rate response. That is not a new assumption
    invented here, it is the calibrated finding the series already carries, stated in the
    company's own words in `company/crm/market_conditions.py`: what drives switching is
    SAVINGS AVAILABLE, and a market-wide move changes nobody's savings available.

    NO NEW CONSTANT WAS ADDED, and that is deliberate rather than tidy. The correction moves
    an existing calibrated sensitivity onto the quantity it was always meant to describe; a
    fresh "supplier-specific sensitivity" would have been a free parameter whose value nothing
    outside this company could settle, sitting in the exact place a maximiser is about to
    read. The simplification this leaves standing -- that a sensitivity fitted to market-wide
    savings transfers unchanged to supplier-specific savings -- is NAMED, and it is
    conservative for the company in the direction that matters: it understates, never
    overstates, how hard a customer punishes a supplier-specific rise.

    best_deal_gap_share: Ofgem's published gap between the market's cheapest deal and the default,
        as a share of the default (`save_offer.published_best_deal_gap_share`). Given with a
        reference, the rate term reads the offer against the CHEAPEST FIX, reference x (1 - gap),
        not against the default: a household leaves a fix for the market's cheapest fix, and the
        default is only the cost of doing nothing. Against the default every offer more than about
        12% below it read 0, the whole competitive range. `None` is the default, unchanged.
        docs/market_research/what_a_household_compares_a_fix_renewal_against_and_where_the_renewal_belief_learns_its_level_2026-12-06.md s.2.

    Returns: churn probability estimate in [0.0, 1.0), asymptotic and with no captive floor.
    """
    if (reference_rate_gbp_per_mwh is not None and best_deal_gap_share is not None
            and 0.0 <= best_deal_gap_share < 1.0):
        reference_rate_gbp_per_mwh = reference_rate_gbp_per_mwh * (1.0 - best_deal_gap_share)
    if segment == "I&C":
        base_rate = IC_BASE_CHURN_RATE
        rate_sensitivity = IC_RATE_SENSITIVITY
        tenure_discount_per_year = IC_TENURE_DISCOUNT_PER_YEAR
        bill_stress_threshold = IC_BILL_STRESS_THRESHOLD_GBP
        bill_stress_sens = IC_BILL_STRESS_SENSITIVITY
    elif fuel == "gas":
        base_rate = GAS_BASE_CHURN_RATE
        rate_sensitivity = GAS_RATE_SENSITIVITY
        tenure_discount_per_year = TENURE_DISCOUNT_PER_YEAR
        bill_stress_threshold = BILL_STRESS_THRESHOLD_GBP
        bill_stress_sens = BILL_STRESS_SENSITIVITY
    else:
        base_rate = BASE_CHURN_RATE
        rate_sensitivity = RATE_SENSITIVITY
        tenure_discount_per_year = TENURE_DISCOUNT_PER_YEAR
        bill_stress_threshold = BILL_STRESS_THRESHOLD_GBP
        bill_stress_sens = BILL_STRESS_SENSITIVITY

    # Phase 15d: hedge-adjusted rate sensitivity. Well-hedged customers experienced
    # stable prices during their last contract → less reactive to headline rate changes.
    effective_rate_sensitivity = rate_sensitivity * (1.0 - hedge_fraction * HEDGE_SENSITIVITY_REDUCTION)

    if reference_rate_gbp_per_mwh is not None and reference_rate_gbp_per_mwh > 0:
        # Already market-relative: the published default IS the market's level today.
        own_move_pct = (
            (new_rate_gbp_per_mwh - reference_rate_gbp_per_mwh) / reference_rate_gbp_per_mwh)
    else:
        if old_rate_gbp_per_mwh > 0:
            rate_increase_pct = (
                (new_rate_gbp_per_mwh - old_rate_gbp_per_mwh) / old_rate_gbp_per_mwh)
        else:
            rate_increase_pct = 0.0
        # The part of this customer's rate change that is THIS SUPPLIER'S doing, and therefore
        # the part against which a cheaper alternative demonstrably exists.
        own_move_pct = rate_increase_pct - float(market_move_pct)

    tenure_discount = tenure_discount_per_year * min(tenure_years, MAX_TENURE_DISCOUNT_YEARS)

    # THE DISTRESS TERM IS NOW TWO TERMS, AND THEY ARE MUTUALLY EXCLUSIVE BY CONSTRUCTION
    # (2026-09-25). Both claim the same thing -- financial distress raises the chance this
    # household shops -- from two different observables, so a model that added them would assert
    # the claim twice and call the sum a model. Where the company can see the arrears ledger, the
    # SOURCED term is the one that speaks and the refuted bill-level knee is not reached at all.
    #
    # THE KNEE SURVIVES ON THE `unknown` BRANCH ONLY, AND THAT BRANCH IS THE DECLARED RESIDUAL of
    # this change rather than a judgement that the knee is fine there. Retiring it outright means
    # rewriting the eight control modules that currently assert what it computes, and a term half
    # removed is worse than either end; the increment that lands is the replacement, wired, with
    # the retirement path exact and per-caller. Caller-visible consequence, said plainly: passing
    # ANY known arrears state silences `bill_stress` for that call, including for a household
    # whose segment the domestic survey does not cover and which therefore gains nothing in its
    # place. That is a refuted term going quiet, not a signal being lost.
    if arrears_state == ARREARS_STATE_UNKNOWN:
        prev_annual_bill_gbp = old_rate_gbp_per_mwh * annual_consumption_kwh / 1000.0
        bill_stress = min(
            bill_stress_sens * max(0.0, prev_annual_bill_gbp / bill_stress_threshold - 1.0),
            bill_stress_uplift_ceiling(base_rate),
        )
        arrears_stress = 0.0
    else:
        bill_stress = 0.0
        # DOMESTIC ONLY, for the reason the size term fifteen lines down already gives in full:
        # Table 56 is a survey of HOUSEHOLDS, and extrapolating a domestic banner onto an SME or
        # an industrial site is the x599.6 mistake this repository already documents and refuses.
        # An off-domestic account gets no distress term from either source -- an honest nothing,
        # not a guess.
        arrears_stress = (
            arrears_stress_uplift(base_rate, arrears_state)
            if segment == RESI_SEGMENT else 0.0
        )

    # THE SIZE TERM (2026-09-23). A percentage is not a quantity a household responds to; POUNDS
    # are, and the same percentage is more pounds to a bigger consumer. Ofgem/BMG, *Understanding
    # Consumers' Energy Tariff Choices* (n=3,235, fieldwork Mar-Apr 2024): *"consumers value savings
    # in absolute terms rather than in proportion to their bill... it may benefit suppliers to frame
    # savings in cash rather than percentage terms, i.e. GBP 150 and not a 3% saving - particularly
    # for customers with higher energy outgoings"*.
    #
    # THAT IS NOT THE REFUTED TERM ABOVE, and the distinction is the whole of why this is sourced
    # and that is not. The same survey's Table 3 puts the Spearman correlation between energy SPEND
    # and switching propensity at -0.07 to +0.05 -- a big bill barely changes how eagerly a
    # household chases a given number of pounds. What it changes is HOW MANY POUNDS A GIVEN
    # PERCENTAGE IS WORTH. `bill_stress` asserts the first (spend -> propensity, refuted, and on
    # this repository's no-origin debt list: see
    # docs/market_research/is_there_a_bill_level_at_which_switching_rises.md). This asserts the
    # second, which the same source establishes positively.
    #
    # WHY IT MULTIPLIES THE RATE RESPONSE AND NOTHING ELSE. It scales the term that converts a price
    # move into a decision, because that is the only place pounds-versus-percent can be expressed.
    # It does not touch the base rate: a household with no price move has no saving to weigh, and a
    # larger house is not more flighty at parity -- which is exactly what the -0.07..+0.05
    # correlation says.
    #
    # THE RATE CANCELS, DELIBERATELY. Scaling by own-kWh / reference-kWh rather than by
    # own-bill / reference-bill means the price DECK cannot move this term. The refuted knee's worst
    # property was that its position swung 18,160 -> 4,446 kWh across the record with nothing about
    # any household changing; a consumption ratio has no year in it.
    #
    # WALL: consumption is a company observable -- a supplier meters its own customers -- which is
    # why the world's own `churn_position_multiplier` calls it "something the company can
    # legitimately act on". Nothing here reads a world internal; the company derives its own scale
    # from its own meter reads and a published band.
    size_scale = rate_response_size_scale(annual_consumption_kwh, fuel, segment)

    hangover_uplift = CRISIS_HANGOVER_BASE_UPLIFT if hangover_periods_remaining > 0 else 0.0
    p = (base_rate + effective_rate_sensitivity * size_scale * own_move_pct
         - tenure_discount + bill_stress + arrears_stress + hangover_uplift)
    return _saturate_churn_probability(p)

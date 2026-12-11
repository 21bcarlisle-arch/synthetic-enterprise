"""Each household's hidden weights on the six needs, and the scorer that reads them (canon M3, ruled 10 Dec).

SPEC: `docs/market_research/how_gb_households_weigh_price_against_hassle_certainty_control_and_carbon_2026-12-09.md`
(the K8 page; bare section numbers below are that page's) and the design the director approved at 17:45 on
10 Dec, `docs/design/HOUSEHOLD_UTILITY_DRIVES_BEHAVIOUR_DESIGN_2026-12-10.md` ("design §"). This file is
step 1 of that design's §8. Where a page says GAP the code carries `None` with its reason or the swept range.

WHAT THIS IS. M3: "the value created for it is its gain in that weighted utility, which the supplier never
sees". His ruling (10 Dec, K8 §9): utility, not money, is the common currency. A util is pinned PER
HOUSEHOLD (one unit of h's own choice noise, design §1), so two households' utils are never added or
compared. What is published per household is the SIGN of ΔU_h and its size in the money-metric view:
ΔU_h over h's own utility of a pound, labelled derived, never summed (design §6). The level of β_cost on
the logit scale is a GAP that step 2 fits (`BETA_COST_LOGIT_SCALE`); until then every weight is read
relative to h's own unpressured utility of £1, and neither the sign nor the money-metric view depends on it.

THE HIERARCHY (design §1.1). The floor is lexicographic: a new breach gets no utility. Affordability
binds before attitude: a household under money pressure has its carbon weight and the taste part of its
control weight scaled by `SweepWorld.affordability_attenuation`, swept {1, 0.5, 0}. Certainty is not
attenuated. The cost-weight rise m_h is a GAP carried as 1.

THE DRAW (§4.1, design §2). Each weight's log-scale latent is structural + attitudinal + noise. Structural
parts follow from who h is: the cash-flow source, the income gradient of time and the money pressure.
The attitudinal part is the Gaussian copula on the world fields of §4.3 plus a disposition uncorrelated
with them, and noise is the rest. The noise share of the total is swept (design §9 row 8). The split
leaves each latent unchanged, so no scoring output depends on it. It is drawn now for steps 2-5, where
behaviour and discovery read the parts. Everything is drawn ONCE per household, on substreams keyed by
customer_id (C-S2, `simulation.rng_substream`).

WORLD TRUTH. Nothing here may cross `company/interfaces/sim_interface.py`; nothing in `company/` or
`saas/` may import or name this module (`tests/simulation/test_household_need_weights.py` holds that wall).
No behaviour reads the weights yet: coupling renewal shopping is step 2, one variable at a time (R5).

THE SWITCH. `NEED_WEIGHTS_SCORED_IN_RUNS` is False: no run scores against these weights and no run's
output changes. `score_for_run` returns None while it is off. Library calls (draw, score) work either way
so they can be tested and printed.
"""
from __future__ import annotations

import datetime
import functools
import hashlib
import itertools
import math
import statistics
from dataclasses import dataclass, field, replace
from statistics import NormalDist
from typing import Dict, Iterable, List, Mapping, Optional, Sequence, Tuple, Union

import numpy as np

from simulation.household_budget import MONTHLY_DISPOSABLE_INCOME_BY_DECILE
from simulation.rng_substream import substream
from simulation.segment_debt_obligation import LPCDCA_MARGIN, statutory_interest_rate

#: Off: nothing in any run reads this module, so nothing in any run changes. On would mean a value run
#: publishes the per-household utility verdict beside its vector. Turning it on is a curriculum-visible change, not a tweak.
NEED_WEIGHTS_SCORED_IN_RUNS = False

SPEC_PAGE = ("docs/market_research/how_gb_households_weigh_price_against_hassle_certainty_control_and_"
             "carbon_2026-12-09.md")

NAMESPACE = "household_need_weights"
DATA_REGIME = "synthetic"

_N = NormalDist()

NEEDS: Tuple[str, ...] = ("cost", "cash_flow", "certainty", "control", "time", "carbon")
#: The five weights drawn from the copula or structure; cost is the numeraire.
WEIGHTED_NEEDS: Tuple[str, ...] = ("cash_flow", "certainty", "control", "time", "carbon")

# ---------------------------------------------------------------------------------------------------
# N2 cash flow: a structural rate, the cost of the liquidity the household would draw (§1.2, §4.2).
# ---------------------------------------------------------------------------------------------------
#: Thin buffer: under £1,000 liquid savings (WAS round 8, 19.5% of households; the page §1.2). Used to
#: decide which liquidity source a household with a non-negative margin uses. NAMED SIMPLIFICATION: the
#: page says "if savings_buffer covers the draw"; the draw's size is not known when the weight is read,
#: so the WAS thin-buffer line stands in for it. To do it properly the scorer would carry each draw's size.
#: docs/market_research/how_gb_households_weigh_price_against_hassle_certainty_control_and_carbon_2026-12-09.md §1.2
THIN_BUFFER_GBP = 1_000.0
#: Arranged overdraft single annual rate from April 2020, 39.9% EAR (FCA PS19/16; Nationwide, HSBC,
#: Santander; the page §1.2). As a monthly cost: (1.399)^(1/12) - 1 = 0.0284 £ per £-month.
#: docs/market_research/how_gb_households_weigh_price_against_hassle_certainty_control_and_carbon_2026-12-09.md §1.2
ARRANGED_OVERDRAFT_EAR = 0.399
ARRANGED_OVERDRAFT_GBP_PER_GBP_MONTH = (1.0 + ARRANGED_OVERDRAFT_EAR) ** (1.0 / 12.0) - 1.0
#: Payday-loan cap 0.8% a day (FCA high-cost credit review), 30 days: 0.24 £ per £-month (the page §1.2).
#: docs/market_research/how_gb_households_weigh_price_against_hassle_certainty_control_and_carbon_2026-12-09.md §1.2
PAYDAY_CAP_DAILY_RATE = 0.008
PAYDAY_CAP_GBP_PER_GBP_MONTH = PAYDAY_CAP_DAILY_RATE * 30
#: The overdraft reform's first year. Before it a thin household's rate is a GAP (fee-based overdrafts,
#: ">10% a day equivalent", FCA EP23/1), carried as None, never a number.
OVERDRAFT_REFORM_YEAR = 2020
PRE_REFORM_THIN_RATE_GAP = ("GAP (page §4.2, §8.7): the thin-household liquidity rate before the April 2020 "
                            "overdraft reform was fee-based ('>10%/day equivalent', FCA EP23/1) and is not sized")
#: GAP-4: the bank charge for a direct debit that lands before payday. Counted, never priced.
MISSED_DD_FEE_GBP = None
MISSED_DD_FEE_GAP = "GAP-4 (page §1.2, §5): the bank charge for a missed direct debit is not published"

CASH_FLOW_SOURCES = ("own_savings", "arranged_overdraft", "payday_cap")


def bank_rate_mid_year(year: int) -> Optional[float]:
    """BoE Bank Rate on 30 June of `year`, read from the world's existing Bank Rate history
    (`simulation.segment_debt_obligation`, whose H2 period is set by the 30 June rate). One reading a
    year stands in for the year's deposit rate: deposit rates sit BELOW Bank Rate (page §1.2), so this
    overstates a buffered household's cash-flow weight slightly. None outside the anchored 2016-2025
    history (fail closed)."""
    statutory = statutory_interest_rate(datetime.date(year, 7, 1))
    if statutory is None:
        return None
    return round(statutory - LPCDCA_MARGIN, 6)


# ---------------------------------------------------------------------------------------------------
# N5 time (§1.5, §4.2).
# ---------------------------------------------------------------------------------------------------
#: The ruling (K8 §9): DfT's travel-time value "does not set a money rate for time"; its finding that the
#: value of time rises with income stays as the GRADIENT only. So time's level against cost is a GAP, carried
#: as None: a measured nonzero time delta is named unpriced and can never read as "better". The relative
#: weight (income gradient x dispersion) is still drawn, for step 2 to fit against switching-effort evidence
#: (GAP-C2) without ever calibrating it from inertia (§1.5).
TIME_LEVEL_GAP = ("GAP (K8 §9, GAP-C2): the ruling drops the DfT travel-time rate; time's weight against cost "
                  "has no published GB source, so it is unpriced until step 2")
#: GAP (page §4.2, §8.5): per-class multipliers T1 shopping, T2 servicing, T3 recovery, T4 admin are not
#: published. Carried as 1 for every class, with this reason, never silently.
#: docs/market_research/how_gb_households_weigh_price_against_hassle_certainty_control_and_carbon_2026-12-09.md §4.2, §8.5 (GAP carried as 1)
TIME_CLASS_MULTIPLIER = {"T1": 1.0, "T2": 1.0, "T3": 1.0, "T4": 1.0}
TIME_CLASS_MULTIPLIER_GAP = "GAP (page §8.5): T1-T4 multipliers unpublished; 1 for each class"
#: The world's own median monthly disposable income: the D5/D6 boundary (`household_budget`'s comment:
#: "The D5/D6 boundary (~£3,225) reproduces the cited median"). The page §1.5 table uses this ratio.
MEDIAN_MONTHLY_DISPOSABLE_INCOME = (MONTHLY_DISPOSABLE_INCOME_BY_DECILE[5]
                                    + MONTHLY_DISPOSABLE_INCOME_BY_DECILE[6]) / 2.0

# ---------------------------------------------------------------------------------------------------
# Engagement type and time pressure (design §2 mixture, §9 rows 2, 4, 11). K8 for step 1b(b, c):
# docs/market_research/how_gb_households_weigh_their_needs_second_pass_2026-12-10.md §9.10.
# ---------------------------------------------------------------------------------------------------
#: Least engaged first, so a type is a band of the ONE engagement latent: the world keeps one engagement
#: truth, not two (design §2). Keyed on the age- and grade-coupled propensity, never on the old uniform roll.
ENGAGEMENT_TYPES: Tuple[str, ...] = ("captive", "bill_driven_inert", "multi_attribute")
#: docs/market_research/how_gb_households_weigh_price_against_hassle_certainty_control_and_carbon_2026-12-09.md §9.1;
#: EVIDENCE RANGE: Ndebele, Marsh and Scarpa 2019 (NZ: 14 / 40 / 46) to Ofgem/Ipsos 2021 tiers (GB: 20 / 39 / 41).
ENGAGEMENT_TYPE_SHARE_RANGE: Dict[str, Tuple[float, float]] = {
    "captive": (0.14, 0.20), "bill_driven_inert": (0.39, 0.40), "multi_attribute": (0.41, 0.46)}
#: The midpoint of the two sources (A, GAP-C1: no GB latent-class shares). Captive and multi-attribute are the
#: midpoints; bill-driven is the remainder, inside its own range.
#: docs/market_research/how_gb_households_weigh_their_needs_second_pass_2026-12-10.md §9.10.
ENGAGEMENT_TYPE_SHARE: Dict[str, float] = {"captive": 0.17, "multi_attribute": 0.435}
ENGAGEMENT_TYPE_SHARE["bill_driven_inert"] = 1.0 - ENGAGEMENT_TYPE_SHARE["captive"] - ENGAGEMENT_TYPE_SHARE["multi_attribute"]
assert all(lo <= ENGAGEMENT_TYPE_SHARE[t] <= hi for t, (lo, hi) in ENGAGEMENT_TYPE_SHARE_RANGE.items())
#: What each type does to the weights and the barrier (design §2) is step 2's: no GB part-worth by class exists
#: (GAP-C1), so in step 1b the type is a label the scorer segments by and nothing reads.
ENGAGEMENT_TYPE_EFFECT_GAP = ("GAP-C1 (K8 §9.1): no GB latent-class part-worths; the type moves no weight and no "
                              "barrier until step 2 fits the barrier against the trial contrasts")


def engagement_type_for(propensity: float) -> str:
    """The type a propensity in [0, 1) falls in. The propensity is uniform in the population, so the shares
    are exact; it is monotone, so the captive are the least engaged and the multi-attribute the most."""
    if not 0.0 <= propensity < 1.0:
        raise ValueError(f"engagement propensity {propensity!r} is outside [0, 1)")
    edge = 0.0
    for t in ENGAGEMENT_TYPES[:-1]:
        edge += ENGAGEMENT_TYPE_SHARE[t]
        if propensity < edge:
            return t
    return ENGAGEMENT_TYPES[-1]


#: docs/market_research/how_gb_households_weigh_their_needs_second_pass_2026-12-10.md §9.3 (Deller et al. 2021,
#: Table 3, n = 7,363): "TBS was a very busy period: strongly agree" moved the chance of switching by -25.1
#: points, at a 41.9% base among survey respondents. A TIMING effect on acting, so it sits in the barrier,
#: never in beta (design §9 row 4). It is step 2's grading target, not a multiplier this module applies.
TIME_PRESSURE_SWITCH_EFFECT_POINTS = -25.1
#: GAP-T1 NARROWED (second pass §9.11, 11 Dec), from Deller et al. CCP WP 17-05 Table 2: "% Strongly Agree/Agree
#: that 'Timing of TBS was an especially busy period'" is 23.0% of non-switchers (n = 4,279) and 8.4% of switchers
#: (n = 3,088). The share below is their pooled mean, derived and not picked. It is the share of ONE OFFER WINDOW (May
#: 2012, a few weeks) in an opted-in, older, more-educated, 97%-DD sample, read here as a household-month: what stays
#: open is how far that sample's share carries to the population, and the strongly-agree/agree split.
#: docs/market_research/how_gb_households_weigh_their_needs_second_pass_2026-12-10.md §9.11; EVIDENCE RANGE 0.084-0.230
TIME_PRESSURE_BUSY_SHARE_BY_OUTCOME: Dict[str, Tuple[float, int]] = {"non_switchers": (0.230, 4279),
                                                                     "switchers": (0.084, 3088)}
TIME_PRESSURE_MONTHLY_SHARE: Optional[float] = round(
    sum(s * n for s, n in TIME_PRESSURE_BUSY_SHARE_BY_OUTCOME.values())
    / sum(n for _, n in TIME_PRESSURE_BUSY_SHARE_BY_OUTCOME.values()), 4)
#: The two outcome groups' shares: a carried range, not bounds on the population share.
#: docs/market_research/how_gb_households_weigh_their_needs_second_pass_2026-12-10.md §9.11; EVIDENCE RANGE 0.084-0.230
TIME_PRESSURE_MONTHLY_SHARE_RANGE = (0.084, 0.230)
TIME_PRESSURE_MONTHLY_SHARE_GAP = ("GAP-T1 narrowed, not closed (second pass §9.11): 0.169 is the Big Switch survey's "
                                   "pooled share of one offer window, from an opted-in sample; its carry to the "
                                   "population and the strongly-agree/agree split are unpublished")
#: The state's effect on acting, in logit units, so it can sit in the barrier of any base rate. Table 2's raw
#: contrast (switching 20.9% busy against 46.2% not) is 1.181; the regression's average marginal effects put it
#: between "agree" (-12.1 points, 0.50) and "strongly agree" (-25.1 points, 1.27) at the 41.9% base. The raw
#: figure is not covariate-adjusted, and it lies inside the adjusted range.
#: docs/market_research/how_gb_households_weigh_their_needs_second_pass_2026-12-10.md §9.11; EVIDENCE RANGE 0.50-1.27
TIME_PRESSURE_LOGIT_SHIFT = 1.181
#: docs/market_research/how_gb_households_weigh_their_needs_second_pass_2026-12-10.md §9.11; EVIDENCE RANGE 0.50-1.27
TIME_PRESSURE_LOGIT_SHIFT_RANGE = (0.50, 1.27)


def time_pressure_draw(customer_id: str, year: int, month: int, base_seed: Optional[int] = None) -> float:
    """h's uniform draw for one calendar month, on its own substream. Independent across months (GAP-T2: the
    state's persistence is unpublished; independence is the choice that lets a later offer find a household an
    earlier one missed, the Reengagement contrast of §9.4). In the state iff draw < the month's share."""
    if not 1 <= month <= 12:
        raise ValueError(f"month {month!r} is not 1-12")
    return _u(customer_id, f"time_pressure:{year:04d}-{month:02d}", base_seed)


def time_pressured(customer_id: str, year: int, month: int, base_seed: Optional[int] = None,
                   share: Optional[float] = TIME_PRESSURE_MONTHLY_SHARE) -> Optional[bool]:
    """Whether h is in the very-busy state this month. A share passed as None gives None ("we cannot tell"),
    never False, because False would assert a zero share that §9.3's -25.1 points rules out (K2)."""
    if share is None:
        return None
    if not 0.0 <= share <= 1.0:
        raise ValueError(f"time-pressure share {share!r} is outside [0, 1]")
    return time_pressure_draw(customer_id, year, month, base_seed) < share


# ---------------------------------------------------------------------------------------------------
# N4 control (§1.4, §4.2).
# ---------------------------------------------------------------------------------------------------
#: P(v > 0): 0.30 (A, 0.25-0.41), from 26-41% citing control by payment method, shrunk (page §4.2).
#: docs/market_research/how_gb_households_weigh_price_against_hassle_certainty_control_and_carbon_2026-12-09.md §4.2
CONTROL_POSITIVE_SHARE = 0.30
#: docs/market_research/how_gb_households_weigh_price_against_hassle_certainty_control_and_carbon_2026-12-09.md §4.2; EVIDENCE RANGE 0.25-0.41
CONTROL_POSITIVE_SHARE_RANGE = (0.25, 0.41)
#: The revealed floor: 14.5% of standard-credit payers know SC is not the cheapest and still cite control,
#: and SC cost £135-136 a year more than DD in 2025 (Ofgem cap summaries). These households carry
#: v >= £135 a control-year in EVERY sweep world (page §1.4, §4.2).
KNOWING_SC_PAYER_SHARE_OF_SC = 0.145
#: docs/market_research/how_gb_households_weigh_price_against_hassle_certainty_control_and_carbon_2026-12-09.md §1.4, §4.2
CONTROL_REVEALED_FLOOR_GBP_PER_YEAR = 135.0

# ---------------------------------------------------------------------------------------------------
# The copula targets (§4.3): Spearman on z, the CENTRE of each stated range. Attributes the page sets to
# 0 are 0 with its reason; nothing here is a number the page does not state.
# ---------------------------------------------------------------------------------------------------
COPULA_ATTRIBUTES: Tuple[str, ...] = ("income", "precarity", "pensioner", "standard_credit", "prepayment")

#: docs/market_research/how_gb_households_weigh_price_against_hassle_certainty_control_and_carbon_2026-12-09.md §4.3 (centre of each stated range)
SPEARMAN_TARGETS: Dict[str, Dict[str, float]] = {
    # certainty: income -0.04 (0 to -0.08); precarity +0.25 (+0.10 to +0.50); pensioner -0.14
    # (-0.06 to -0.28); PREPAYMENT +0.10 (0 to +0.20, A); SC 0 (no evidence on the page).
    "certainty": {"income": -0.04, "precarity": 0.25, "pensioner": -0.14,
                  "standard_credit": 0.0, "prepayment": 0.10},
    # control: income 0 (D, flat 28.2% vs 30.1%); precarity 0 (not stable across waves); pensioner +0.05
    # (0 to +0.10); SC +0.11 (+0.04 to +0.22). PREPAYMENT: chosen +, imposed 0 and the split is GAP-8,
    # so 0 is carried for all PPM with that reason -- it understates control for chosen-PPM households.
    "control": {"income": 0.0, "precarity": 0.0, "pensioner": 0.05,
                "standard_credit": 0.11, "prepayment": 0.0},
    # time: all 0 on z; income enters through the elasticity, never z (page §4.3). Engagement must STAY 0
    # (§1.5: never calibrate time from switching inertia), so it is not an attribute here at all.
    "time": {"income": 0.0, "precarity": 0.0, "pensioner": 0.0,
             "standard_credit": 0.0, "prepayment": 0.0},
    # carbon: income +0.06 (0 to +0.12); precarity 0 (D, -1.7 ± 6.0); pensioner -0.10 (0 to -0.20).
    "carbon": {"income": 0.06, "precarity": 0.0, "pensioner": -0.10,
               "standard_credit": 0.0, "prepayment": 0.0},
}
CONTROL_PREPAYMENT_GAP = "GAP-8 (page §4.3, §8.4): chosen vs imposed prepayment unknown; PPM loading 0"
#: GAP (page §4.1, §8.9): residual correlation between the weights is set to 0, so any link between
#: needs runs only through the shared attributes.
#: docs/market_research/how_gb_households_weigh_price_against_hassle_certainty_control_and_carbon_2026-12-09.md §4.1, §8.9 (GAP carried as 0)
RESIDUAL_CORRELATION_BETWEEN_WEIGHTS = 0.0

#: Precarity bands, the page's "bill difficulty: none, struggling, behind" (CIM T160, §2). NAMED
#: SIMPLIFICATION of how the world's fields map onto them: behind = essentials exceed income or HIGH income
#: stress; struggling = MODERATE stress, financially vulnerable, or a thin buffer (WAS line, £1,000);
#: none = the rest. To do it properly the world would carry a bill-difficulty state of its own.
PRECARITY_BANDS: Tuple[str, ...] = ("none", "struggling", "behind")


def spearman_to_pearson(rho_s: float) -> float:
    """For a bivariate normal, Pearson r = 2 sin(pi rho_s / 6) (Kruskal 1958)."""
    return 2.0 * math.sin(math.pi * rho_s / 6.0)


# ---------------------------------------------------------------------------------------------------
# The utility layer (design §1, §1.1, §2), added by step 1.
# ---------------------------------------------------------------------------------------------------
#: GAP: β_cost in utils per £ on the logit scale. It is pinned per household and step 2 fits it against the Big
#: Switch saving gradient (+1.4 points per £10, design §9 row 1). Nothing in step 1 reads it: the sign of ΔU_h
#: and the money-metric view are both invariant to it.
BETA_COST_LOGIT_SCALE = None
BETA_COST_LOGIT_SCALE_GAP = ("GAP (design §1, §9 row 1): the logit scale of β_cost is fitted in step 2 "
                             "against the Big Switch saving gradient; step 1 publishes nothing that reads it")
#: GAP (design §1.1 item 3): m_h, the rise of the cost weight under money pressure. Carried as 1. Sweeping it
#: would attenuate every other weight, certainty included, which the design rejects (worry rises with
#: bill difficulty, +0.50, K8 §1.3).
#: docs/design/HOUSEHOLD_UTILITY_DRIVES_BEHAVIOUR_DESIGN_2026-12-10.md §1.1 (GAP carried as 1)
COST_WEIGHT_PRESSURE_MULTIPLIER = 1.0
#: a_h at the pressured end, for carbon and the taste part of control (design §1.1 item 3). The evidence
#: is mixed: CIM shows no arrears contrast in green willingness (−1.7 ± 6), so 1 is a live reading.
#: docs/design/HOUSEHOLD_UTILITY_DRIVES_BEHAVIOUR_DESIGN_2026-12-10.md §1.1; EVIDENCE RANGE, swept
AFFORDABILITY_ATTENUATION_SWEEP = (1.0, 0.5, 0.0)
#: Noise as a share of the TOTAL variance of each log weight: at least half, swept {0.5, 0.7}. No source
#: decomposes it (GAP 15). More noise is harder to discover, so it errs against the thesis (F11).
#: docs/design/HOUSEHOLD_UTILITY_DRIVES_BEHAVIOUR_DESIGN_2026-12-10.md §9 row 8; EVIDENCE RANGE, swept
NOISE_SHARE_OF_TOTAL_SWEEP = (0.5, 0.7)


def under_money_pressure(structurally_negative: bool, savings_buffer: float) -> bool:
    """Design §1.1 item 2: a negative discretionary margin, or a buffer under the WAS thin line. NAMED
    SIMPLIFICATION: pressure is binary, so a_h steps rather than falls smoothly. To do it properly a_h
    would read the margin's depth, which no source sizes."""
    return structurally_negative or savings_buffer < THIN_BUFFER_GBP


# ---------------------------------------------------------------------------------------------------
# Sweep worlds (§4.4).
# ---------------------------------------------------------------------------------------------------
@dataclass(frozen=True)
class SweepWorld:
    """One reading of the GAP scales and dispersions. The latent draw does not change between worlds."""

    name: str
    certainty_scale: float                 # £ per £ of downside surprise; GAP-6, swept {0, 0.5, 1.8}
    control_scale_gbp_per_year: float      # positive-part median, £ per control-year; GAP, {0, 50, 135}
    carbon_scale_gbp_per_kg: float         # engaged median, £ per kg CO2; GAP, {0, 0.135}
    certainty_zero_share: float            # GAP, swept {0.2, 0.5}
    certainty_sigma_log: float             # GAP, swept {0.5, 1.0}
    control_sigma_log: float               # GAP, swept {0.5, 1.0}
    time_sigma_log: float                  # GAP, swept {0, 0.8}; the page's centre is 0
    time_income_elasticity: float          # A, 0.5 (0.2-1.0)
    carbon_sigma_log: float                # NOT GIVEN by the page; see CARBON_SIGMA_LOG_SWEEP
    carbon_neutral_share_of_engaged: float  # `neutral` stance; GAP, swept {0, 0.25}
    affordability_attenuation: float       # a_h under money pressure; GAP, swept {1, 0.5, 0} (design §1.1)
    noise_share_of_total: float            # GAP 15, swept {0.5, 0.7}; moves no score (design §9 row 8)


#: docs/market_research/how_gb_households_weigh_price_against_hassle_certainty_control_and_carbon_2026-12-09.md §4.4; EVIDENCE RANGE, GAP-6 swept
CERTAINTY_SCALE_SWEEP = (0.0, 0.5, 1.8)
#: docs/market_research/how_gb_households_weigh_price_against_hassle_certainty_control_and_carbon_2026-12-09.md §4.4; EVIDENCE RANGE, swept
CONTROL_SCALE_SWEEP = (0.0, 50.0, 135.0)
#: docs/market_research/how_gb_households_weigh_price_against_hassle_certainty_control_and_carbon_2026-12-09.md §4.4; EVIDENCE RANGE, swept
CARBON_SCALE_SWEEP = (0.0, 0.135)
#: docs/market_research/how_gb_households_weigh_price_against_hassle_certainty_control_and_carbon_2026-12-09.md §4.2, §4.5; EVIDENCE RANGE, swept
CERTAINTY_ZERO_SHARE_SWEEP = (0.2, 0.5)
#: docs/market_research/how_gb_households_weigh_price_against_hassle_certainty_control_and_carbon_2026-12-09.md §4.2, §4.5; EVIDENCE RANGE, swept
CERTAINTY_SIGMA_LOG_SWEEP = (0.5, 1.0)
#: docs/market_research/how_gb_households_weigh_price_against_hassle_certainty_control_and_carbon_2026-12-09.md §4.2, §4.5; EVIDENCE RANGE, swept
CONTROL_SIGMA_LOG_SWEEP = (0.5, 1.0)
#: docs/market_research/how_gb_households_weigh_price_against_hassle_certainty_control_and_carbon_2026-12-09.md §4.2; EVIDENCE RANGE, swept
TIME_SIGMA_LOG_SWEEP = (0.0, 0.8)
#: docs/market_research/how_gb_households_weigh_price_against_hassle_certainty_control_and_carbon_2026-12-09.md §1.5, §4.2; EVIDENCE RANGE 0.2-1.0
TIME_INCOME_ELASTICITY_RANGE = (0.2, 1.0)
#: docs/market_research/how_gb_households_weigh_price_against_hassle_certainty_control_and_carbon_2026-12-09.md §1.5, §4.2 (A, centre of 0.2-1.0)
TIME_INCOME_ELASTICITY_CENTRE = 0.5
#: The page gives carbon's family (zero-inflated lognormal) but no sigma_log. BORROWED, stated: the swept
#: pair the page uses for its other zero-inflated lognormals (certainty, control). A spec gap to raise.
#: docs/market_research/how_gb_households_weigh_price_against_hassle_certainty_control_and_carbon_2026-12-09.md §4.5 item 1; EVIDENCE RANGE, swept
CARBON_SIGMA_LOG_SWEEP = (0.5, 1.0)
#: docs/market_research/how_gb_households_weigh_price_against_hassle_certainty_control_and_carbon_2026-12-09.md §4.2, §4.5; EVIDENCE RANGE, swept
CARBON_NEUTRAL_SHARE_SWEEP = (0.0, 0.25)


def _mid(pair: Tuple[float, float]) -> float:
    """The page names a swept PAIR and no centre for the dispersions; the nine worlds read the pair's
    midpoint, labelled as such, and `extended_sweep_worlds` reads both ends."""
    return (pair[0] + pair[1]) / 2.0


_DISPERSION_CENTRE = dict(
    certainty_zero_share=_mid(CERTAINTY_ZERO_SHARE_SWEEP),
    certainty_sigma_log=_mid(CERTAINTY_SIGMA_LOG_SWEEP),
    control_sigma_log=_mid(CONTROL_SIGMA_LOG_SWEEP),
    time_sigma_log=0.0,                                   # the page's centre (§4.4)
    time_income_elasticity=TIME_INCOME_ELASTICITY_CENTRE,
    carbon_sigma_log=_mid(CARBON_SIGMA_LOG_SWEEP),
    carbon_neutral_share_of_engaged=_mid(CARBON_NEUTRAL_SHARE_SWEEP),
    noise_share_of_total=NOISE_SHARE_OF_TOTAL_SWEEP[0],   # the floor the record supports (design §9 row 8)
)

#: The page's centre: certainty 0.5, control £50, carbon 0, time sigma 0; attenuation at its middle, 0.5.
CENTRE_WORLD = SweepWorld(name="centre", certainty_scale=0.5, control_scale_gbp_per_year=50.0,
                          carbon_scale_gbp_per_kg=0.0, affordability_attenuation=AFFORDABILITY_ATTENUATION_SWEEP[1],
                          **_DISPERSION_CENTRE)


def _corner_worlds() -> Tuple[SweepWorld, ...]:
    out = []
    for c, k, b, a in itertools.product((CERTAINTY_SCALE_SWEEP[0], CERTAINTY_SCALE_SWEEP[-1]),
                                        (CONTROL_SCALE_SWEEP[0], CONTROL_SCALE_SWEEP[-1]),
                                        CARBON_SCALE_SWEEP,
                                        (AFFORDABILITY_ATTENUATION_SWEEP[0], AFFORDABILITY_ATTENUATION_SWEEP[-1])):
        out.append(SweepWorld(name=f"corner_certainty{c:g}_control{k:g}_carbon{b:g}_afford{a:g}",
                              certainty_scale=c, control_scale_gbp_per_year=k,
                              carbon_scale_gbp_per_kg=b, affordability_attenuation=a, **_DISPERSION_CENTRE))
    return tuple(out)


#: Centre plus the 2^4 corners of the three GAP scales and the attenuation: the 17 worlds the verdict reads.
SWEEP_WORLDS: Tuple[SweepWorld, ...] = (CENTRE_WORLD,) + _corner_worlds()

#: Which SweepWorld field belongs to which weight, so a flipped verdict can name its weight.
_FIELD_WEIGHT = {
    "certainty_scale": "certainty", "certainty_zero_share": "certainty", "certainty_sigma_log": "certainty",
    "control_scale_gbp_per_year": "control", "control_sigma_log": "control",
    "time_sigma_log": "time", "time_income_elasticity": "time",
    "carbon_scale_gbp_per_kg": "carbon", "carbon_sigma_log": "carbon",
    "carbon_neutral_share_of_engaged": "carbon",
    "affordability_attenuation": "affordability", "noise_share_of_total": "noise",
}


def extended_sweep_worlds() -> Tuple[SweepWorld, ...]:
    """The 17 scale worlds, each at every end of every dispersion's swept pair (17 x 2^8)."""
    dims = dict(certainty_zero_share=CERTAINTY_ZERO_SHARE_SWEEP,
                certainty_sigma_log=CERTAINTY_SIGMA_LOG_SWEEP,
                control_sigma_log=CONTROL_SIGMA_LOG_SWEEP,
                time_sigma_log=TIME_SIGMA_LOG_SWEEP,
                time_income_elasticity=TIME_INCOME_ELASTICITY_RANGE,
                carbon_sigma_log=CARBON_SIGMA_LOG_SWEEP,
                carbon_neutral_share_of_engaged=CARBON_NEUTRAL_SHARE_SWEEP,
                noise_share_of_total=NOISE_SHARE_OF_TOTAL_SWEEP)
    keys = list(dims)
    out = []
    for base in SWEEP_WORLDS:
        for values in itertools.product(*(dims[k] for k in keys)):
            kw = dict(zip(keys, values))
            out.append(replace(base, name=base.name + "|" + ",".join(f"{k}={v:g}" for k, v in kw.items()),
                               **kw))
    return tuple(out)


# ---------------------------------------------------------------------------------------------------
# The attributes the copula reads (§4.3), gathered from the world's own records.
# ---------------------------------------------------------------------------------------------------
@dataclass(frozen=True)
class NeedWeightAttributes:
    """The world fields the page names. Built by `attributes_for_customer` or by the caller."""

    customer_id: str
    income_decile: int                     # household_budget.HouseholdBudget.income_decile
    monthly_disposable_income: float       # .monthly_disposable_income
    discretionary_margin_monthly: float    # .discretionary_margin_monthly
    savings_buffer: float                  # .savings_buffer
    income_stress: str                     # household.Household.income_stress value: low/moderate/high
    financially_vulnerable: bool           # vulnerability_state.VulnerabilityState
    pensioner_present: bool                # dwelling_records.composition_cuts_for / PhysicalLayer
    payment_channel: str                   # household_segments.payment_channel_for_customer value
    green_stance: str                      # population_draw.Cohort.green_stance
    #: household_segments.engagement_propensity_for_customer (age- and grade-coupled since 052cb09e8).
    #: None = not gathered; the engagement type is then UNMEASURED, never a default type (K2).
    engagement_propensity: Optional[float] = None

    @property
    def engagement_type(self) -> Optional[str]:
        return None if self.engagement_propensity is None else engagement_type_for(self.engagement_propensity)

    @property
    def is_structurally_negative(self) -> bool:
        return self.discretionary_margin_monthly < 0.0

    @property
    def precarity_band(self) -> str:
        if self.is_structurally_negative or self.income_stress == "high":
            return "behind"
        if (self.income_stress == "moderate" or self.financially_vulnerable
                or self.savings_buffer < THIN_BUFFER_GBP):
            return "struggling"
        return "none"

    def ordinal(self, attribute: str) -> int:
        """The attribute as an ordered category, low to high, for the copula."""
        if attribute == "income":
            return self.income_decile
        if attribute == "precarity":
            return PRECARITY_BANDS.index(self.precarity_band)
        if attribute == "pensioner":
            return int(self.pensioner_present)
        if attribute == "standard_credit":
            return int(self.payment_channel == "standard_credit")
        if attribute == "prepayment":
            return int(self.payment_channel == "prepayment")
        raise KeyError(attribute)


def attributes_for_customer(customer_id: str, base_seed: int = 0, *,
                            income_stress: str = "low") -> NeedWeightAttributes:
    """Gather the page's attributes from the world's own per-customer draws. `income_stress` is a life
    event state on `household.Household`; a caller holding the household passes its current value."""
    from simulation.dwelling_records import composition_cuts_for
    from simulation.household_budget import draw_household_budget
    from simulation.household_segments import (
        engagement_propensity_for_customer,
        payment_channel_for_customer,
    )
    from simulation.population_draw import assign_cohort
    from simulation.vulnerability_state import vulnerability_state

    budget = draw_household_budget(customer_id)
    pensioner, _employed = composition_cuts_for(customer_id)
    return NeedWeightAttributes(
        customer_id=customer_id,
        income_decile=budget.income_decile,
        monthly_disposable_income=budget.monthly_disposable_income,
        discretionary_margin_monthly=budget.discretionary_margin_monthly,
        savings_buffer=budget.savings_buffer,
        income_stress=income_stress,
        financially_vulnerable=vulnerability_state(customer_id, base_seed).financially_vulnerable,
        pensioner_present=pensioner,
        payment_channel=payment_channel_for_customer(customer_id).value,
        green_stance=assign_cohort(customer_id, base_seed).green_stance,
        engagement_propensity=engagement_propensity_for_customer(customer_id),
    )


# ---------------------------------------------------------------------------------------------------
# The copula.
# ---------------------------------------------------------------------------------------------------
def _seed_for(customer_id: str, base_seed: Optional[int]) -> int:
    if base_seed is not None:
        return base_seed
    return int(hashlib.md5(customer_id.encode()).hexdigest()[:8], 16)


def _u(customer_id: str, salt: str, base_seed: Optional[int]) -> float:
    return substream(NAMESPACE, f"{salt}::{customer_id}", _seed_for(customer_id, base_seed)).random()


def _clip_u(u: float) -> float:
    return min(max(u, 1e-12), 1.0 - 1e-12)


def _attribute_score(attrs: NeedWeightAttributes, attribute: str, marginals: Mapping[str, Mapping[int, float]],
                     base_seed: Optional[int]) -> float:
    """The attribute's latent normal: uniform inside its category's band of the world marginal."""
    cdf_lo = 0.0
    x = attrs.ordinal(attribute)
    m = marginals[attribute]
    for k in sorted(m):
        if k == x:
            u = _u(attrs.customer_id, f"attr:{attribute}", base_seed)
            return _N.inv_cdf(_clip_u(cdf_lo + u * m[k]))
        cdf_lo += m[k]
    # A category the reference never produced: the band's edge, stated as the top of the CDF.
    return _N.inv_cdf(_clip_u(cdf_lo))


#: How many world households the reference draw reads to fix the attribute marginals and their
#: correlation matrix. A sample size, not a domain number; 4,000 holds each marginal to about ±1.5 points.
REFERENCE_POPULATION_SIZE = 4_000


@functools.lru_cache(maxsize=1)
def _reference() -> Tuple[Dict[str, Dict[int, float]], np.ndarray]:
    """The world's own attribute marginals and the correlation of their latent scores, measured on a
    reference draw of world households (derived, not chosen). `income_stress` is LOW throughout because
    it is a life-event state; a household under stress sits in a band the marginal holds slightly thin."""
    refs = [attributes_for_customer(f"NEEDWEIGHT-REF-{i:05d}") for i in range(REFERENCE_POPULATION_SIZE)]
    marginals: Dict[str, Dict[int, float]] = {}
    for a in COPULA_ATTRIBUTES:
        counts: Dict[int, int] = {}
        for r in refs:
            counts[r.ordinal(a)] = counts.get(r.ordinal(a), 0) + 1
        marginals[a] = {k: v / len(refs) for k, v in sorted(counts.items())}
    w = np.array([[_attribute_score(r, a, marginals, 0) for a in COPULA_ATTRIBUTES] for r in refs])
    return marginals, np.corrcoef(w, rowvar=False)


@functools.lru_cache(maxsize=1)
def _loadings() -> Dict[str, Tuple[np.ndarray, float]]:
    """For each weight, loadings beta on the attribute scores with corr(z, score_j) = r_j given the
    scores' own correlation R: beta = R^-1 r, residual variance 1 - r.beta."""
    _m, R = _reference()
    out = {}
    for need, targets in SPEARMAN_TARGETS.items():
        r = np.array([spearman_to_pearson(targets[a]) for a in COPULA_ATTRIBUTES])
        beta = np.linalg.solve(R, r)
        resid = 1.0 - float(r @ beta)
        if resid <= 0.0:
            raise ValueError(f"{need}: the copula targets are not jointly attainable (residual {resid:.3f})")
        out[need] = (beta, resid)
    return out


@dataclass(frozen=True)
class HouseholdNeedDraw:
    """One household's latent weights: drawn once, read by every sweep world. WORLD TRUTH."""

    customer_id: str
    attributes: NeedWeightAttributes
    z: Mapping[str, float]                 # certainty, control, time, carbon latent normals
    knowing_sc_payer: bool                 # carries the revealed control floor in every world
    cash_flow_source: str                  # own_savings / arranged_overdraft / payday_cap
    z_explained: Mapping[str, float] = field(default_factory=dict)   # the copula part, beta . scores
    residual: Mapping[str, float] = field(default_factory=dict)      # unit-normal, scaled by sqrt(resid)
    split_draw: Mapping[str, float] = field(default_factory=dict)    # independent normal for the A/noise split
    data_regime: str = DATA_REGIME

    @property
    def precarity_band(self) -> str:
        return self.attributes.precarity_band

    @property
    def engagement_type(self) -> Optional[str]:
        return self.attributes.engagement_type

    @property
    def under_money_pressure(self) -> bool:
        return under_money_pressure(self.attributes.is_structurally_negative, self.attributes.savings_buffer)

    def attenuation(self, world: SweepWorld) -> float:
        """a_h (design §1.1): the world's attenuation under pressure, 1 otherwise."""
        return world.affordability_attenuation if self.under_money_pressure else 1.0

    def weights(self, world: SweepWorld, year: int) -> Dict[str, Optional[float]]:
        """Each need's weight relative to h's own unpressured utility of £1, in `world` in `year`, so
        cost is m_h and the rest are h's £ per unit before the money-metric division. None is a GAP,
        never a zero."""
        a = self.attenuation(world)
        return {
            "cost": COST_WEIGHT_PRESSURE_MULTIPLIER if self.under_money_pressure else 1.0,
            "cash_flow": self._cash_flow(year),
            "certainty": self._zero_inflated(self.z["certainty"], world.certainty_zero_share,
                                             world.certainty_scale, world.certainty_sigma_log),
            "control": self._control(world, a),
            "time": None,                                  # TIME_LEVEL_GAP
            "carbon": a * self._carbon(world),
        }

    def parts(self, world: SweepWorld) -> Dict[str, Dict[str, float]]:
        """The three parts of each latent (design §2): structural, attitudinal, noise. Their sum is z
        for every noise share: the residual eps is split as A = (1-q)eps + sqrt(q(1-q))w and N = eps - A,
        which are uncorrelated with variances (1-q) and q. q is set so that noise is
        `world.noise_share_of_total` of z's unit variance. Structural parts that act on the weight
        rather than on z (the cash-flow source, time's income gradient, pressure) are named, not
        added: `structural` here is the part of z fixed by the household's attributes, which is 0
        while every copula loading is attitudinal."""
        out = {}
        loadings = _loadings()
        for need in self.z:
            explained = self.z_explained[need]
            resid_var = loadings[need][1]
            resid_sd = math.sqrt(resid_var)
            q = min(1.0, world.noise_share_of_total / resid_var)
            eps, w = self.residual[need], self.split_draw[need]
            att = (1.0 - q) * eps + math.sqrt(q * (1.0 - q)) * w
            out[need] = {"structural": 0.0, "attitudinal": explained + resid_sd * att,
                         "noise": resid_sd * (eps - att)}
        return out

    def relative_time_weight(self, world: SweepWorld) -> float:
        """Time's weight up to its unknown level: the income gradient (direction from DfT, K8 §9) times
        the dispersion. Read by nothing in step 1; for step 2 to fit a level to."""
        ratio = self.attributes.monthly_disposable_income / MEDIAN_MONTHLY_DISPOSABLE_INCOME
        return ratio ** world.time_income_elasticity * math.exp(world.time_sigma_log * self.z["time"])

    def _cash_flow(self, year: int) -> Optional[float]:
        if self.cash_flow_source == "payday_cap":
            return PAYDAY_CAP_GBP_PER_GBP_MONTH
        if self.cash_flow_source == "arranged_overdraft":
            return ARRANGED_OVERDRAFT_GBP_PER_GBP_MONTH if year >= OVERDRAFT_REFORM_YEAR else None
        rate = bank_rate_mid_year(year)
        return None if rate is None else rate / 12.0

    @staticmethod
    def _zero_inflated(z: float, zero_share: float, scale: float, sigma: float) -> float:
        u = _N.cdf(z)
        if u <= zero_share or scale == 0.0:
            return 0.0
        u_pos = _clip_u((u - zero_share) / (1.0 - zero_share))
        return scale * math.exp(sigma * _N.inv_cdf(u_pos))

    def _control(self, world: SweepWorld, attenuation: float = 1.0) -> float:
        """The taste part is attenuated under pressure; the revealed floor is behaviour already paid for
        (a knowing SC payer pays £135 a year for it), so it is not."""
        v = attenuation * self._zero_inflated(self.z["control"], 1.0 - CONTROL_POSITIVE_SHARE,
                                              world.control_scale_gbp_per_year, world.control_sigma_log)
        return max(v, CONTROL_REVEALED_FLOOR_GBP_PER_YEAR) if self.knowing_sc_payer else v

    def _carbon(self, world: SweepWorld) -> float:
        stance = self.attributes.green_stance
        if stance == "engaged":
            return world.carbon_scale_gbp_per_kg * math.exp(world.carbon_sigma_log * self.z["carbon"])
        if stance == "neutral":
            return world.carbon_neutral_share_of_engaged * world.carbon_scale_gbp_per_kg
        return 0.0


def draw_need_weights(attrs: NeedWeightAttributes, base_seed: Optional[int] = None) -> HouseholdNeedDraw:
    """Draw one household's latent weights, deterministic in (customer_id, base_seed)."""
    marginals, _R = _reference()
    scores = np.array([_attribute_score(attrs, a, marginals, base_seed) for a in COPULA_ATTRIBUTES])
    z, explained, residual, split = {}, {}, {}, {}
    for need, (beta, resid) in _loadings().items():
        eps = _N.inv_cdf(_clip_u(_u(attrs.customer_id, f"residual:{need}", base_seed)))
        explained[need] = float(beta @ scores)
        residual[need] = eps
        split[need] = _N.inv_cdf(_clip_u(_u(attrs.customer_id, f"split:{need}", base_seed)))
        z[need] = explained[need] + math.sqrt(resid) * eps
    knowing = (attrs.payment_channel == "standard_credit"
               and _u(attrs.customer_id, "knowing_sc_payer", base_seed) < KNOWING_SC_PAYER_SHARE_OF_SC)
    if attrs.is_structurally_negative:
        source = "payday_cap"
    elif attrs.savings_buffer >= THIN_BUFFER_GBP:
        source = "own_savings"
    else:
        source = "arranged_overdraft"
    return HouseholdNeedDraw(customer_id=attrs.customer_id, attributes=attrs, z=z,
                             knowing_sc_payer=knowing, cash_flow_source=source,
                             z_explained=explained, residual=residual, split_draw=split)


# ---------------------------------------------------------------------------------------------------
# The scorer (design §6): floor first, then each household's ΔU sign and money-metric view, per sweep world.
# ---------------------------------------------------------------------------------------------------
TimeDelta = Union[float, Mapping[str, float], None]


@dataclass(frozen=True)
class HouseholdArmOutcome:
    """One household's arm-minus-baseline vector, each need in its own unit (§0.1). None = UNMEASURED,
    which is never read as 0 (K2). Signs are the natural ones; the scorer applies direction:

      cost_gbp                more paid is worse
      cash_flow_gbp_months    more liquidity drawn (or advanced) is worse
      missed_dd_events        counted, unpriced (GAP-4)
      downside_surprise_gbp   more expected downside surprise is worse
      control_years           more years the household sets when money leaves is better
      time_minutes            more household minutes is worse (a float, or minutes by class T1-T4)
      carbon_kg_saved         more CO2 saved is better
    """

    draw: HouseholdNeedDraw
    year: int
    new_floor_breach: Optional[bool]                 # None = the floor was not measured (never False)
    cost_gbp: Optional[float]
    cash_flow_gbp_months: Optional[float]
    downside_surprise_gbp: Optional[float]
    control_years: Optional[float]
    time_minutes: TimeDelta
    carbon_kg_saved: Optional[float]
    missed_dd_events: Optional[float] = None
    cost_transfer_gbp: Optional[float] = None  # the part of cost_gbp that is only margin moving (M2)


#: docs/market_research/how_gb_households_weigh_price_against_hassle_certainty_control_and_carbon_2026-12-09.md §0.1, §3 (direction of each need in the vector)
_SIGN = {"cost": -1.0, "cash_flow": -1.0, "certainty": -1.0, "control": 1.0, "time": -1.0, "carbon": 1.0}


def _deltas(o: HouseholdArmOutcome) -> Dict[str, Optional[float]]:
    t = o.time_minutes
    if isinstance(t, Mapping):
        t = sum(TIME_CLASS_MULTIPLIER[k] * v for k, v in t.items())
    return {"cost": o.cost_gbp, "cash_flow": o.cash_flow_gbp_months, "certainty": o.downside_surprise_gbp,
            "control": o.control_years, "time": t, "carbon": o.carbon_kg_saved}


@dataclass
class HouseholdScore:
    """One household's result in one world. `delta_u` is in h's own utils, with h's unpressured utility
    of £1 as the unit until step 2 fits BETA_COST_LOGIT_SCALE. It is never added to another household's."""

    customer_id: str
    breach: bool
    delta_u: Optional[float]                         # None when breached (no utility for a breach)
    money_metric_gbp: Optional[float]                # ΔU over h's own utility of £1: derived, never summed
    unmeasured_needs: Tuple[str, ...] = ()           # weight nonzero, delta None
    unpriced_needs: Tuple[str, ...] = ()             # weight None (GAP), delta not known to be 0

    @property
    def sign(self) -> Optional[int]:
        if self.delta_u is None:
            return None
        return (self.delta_u > 0) - (self.delta_u < 0)


def score_household(o: HouseholdArmOutcome, world: SweepWorld) -> HouseholdScore:
    """Floor FIRST: a new breach gets no utility. Otherwise ΔU_h = Σ sign_k β_hk Δx_k over the measured
    needs, with every need that could not be priced or measured named beside it."""
    if o.new_floor_breach:
        return HouseholdScore(o.draw.customer_id, True, None, None)
    w = o.draw.weights(world, o.year)
    # An unmeasured floor cannot be read as no breach (K2): ΔU is still computed, but "floor" is
    # named as unmeasured, so the verdict can never be "better" on it. It can still be "worse".
    unmeasured, unpriced = (["floor"] if o.new_floor_breach is None else []), []
    du = 0.0
    for need, d in _deltas(o).items():
        v = w[need]
        if v is None:
            if d != 0.0:
                unpriced.append(need)
            continue
        if d is None:
            if v != 0.0:
                unmeasured.append(need)
            continue
        du += _SIGN[need] * v * d
    if o.missed_dd_events is None or o.missed_dd_events != 0.0:
        unpriced.append("missed_dd_events")
    return HouseholdScore(o.draw.customer_id, False, du, du / w["cost"], tuple(unmeasured), tuple(unpriced))


@dataclass(frozen=True)
class Shares:
    n: int
    better: float
    equal: float
    worse: float


def _shares(signs: Sequence[int]) -> Shares:
    n = len(signs)
    if not n:
        return Shares(0, 0.0, 0.0, 0.0)
    return Shares(n, sum(s > 0 for s in signs) / n, sum(s == 0 for s in signs) / n, sum(s < 0 for s in signs) / n)


#: The segments design §6 item 3 asks for that the world holds today.
SEGMENTS = ("precarity_band", "payment_channel", "engagement_type")

#: A household whose engagement propensity was not gathered is its own group, never folded into a type.
ENGAGEMENT_TYPE_UNMEASURED = "unmeasured"


def _segment_of(o: HouseholdArmOutcome, segment: str) -> str:
    if segment == "precarity_band":
        return o.draw.precarity_band
    if segment == "payment_channel":
        return o.draw.attributes.payment_channel
    if segment == "engagement_type":
        return o.draw.engagement_type or ENGAGEMENT_TYPE_UNMEASURED
    raise KeyError(segment)


@dataclass
class WorldResult:
    world: SweepWorld
    households: int
    breaches: int
    scored: int
    share_better: float
    share_equal: float
    share_worse: float
    by_segment: Dict[str, Dict[str, Shares]]
    median_money_metric_gbp: Optional[float]
    quartiles_money_metric_gbp: Optional[Tuple[float, float]]
    transfer_component_gbp: Optional[float]          # real £ of the vector per household, not utils (M2)
    transfer_component_reason: Optional[str]
    unmeasured_needs: Tuple[str, ...]
    unpriced_needs: Tuple[str, ...]

    @property
    def median_sign(self) -> int:
        m = self.median_money_metric_gbp or 0.0
        return (m > 0) - (m < 0)

    @property
    def majority_sign(self) -> int:
        if self.share_better > 0.5:
            return 1
        if self.share_worse > 0.5:
            return -1
        return 0


def score_world(outcomes: Sequence[HouseholdArmOutcome], world: SweepWorld) -> WorldResult:
    scores = [(o, score_household(o, world)) for o in outcomes]
    live = [(o, s) for o, s in scores if not s.breach]
    mm = sorted(s.money_metric_gbp for _o, s in live)
    n = len(live)
    if any(o.cost_transfer_gbp is None for o, _s in live):
        transfer, transfer_reason = None, "unmeasured: a scored household carries no transfer split (M2)"
    else:
        transfer = -sum(o.cost_transfer_gbp for o, _s in live) / n if n else None
        transfer_reason = None if n else "no household scored"
    overall = _shares([s.sign for _o, s in live])
    by_segment: Dict[str, Dict[str, Shares]] = {}
    for seg in SEGMENTS:
        groups: Dict[str, List[int]] = {}
        for o, s in live:
            groups.setdefault(_segment_of(o, seg), []).append(s.sign)
        by_segment[seg] = {k: _shares(v) for k, v in sorted(groups.items())}
    quartiles = None
    if n >= 2:
        q = statistics.quantiles(mm, n=4, method="inclusive")
        quartiles = (q[0], q[2])
    return WorldResult(
        world=world, households=len(scores), breaches=len(scores) - n, scored=n,
        share_better=overall.better, share_equal=overall.equal, share_worse=overall.worse,
        by_segment=by_segment,
        median_money_metric_gbp=statistics.median(mm) if n else None,
        quartiles_money_metric_gbp=quartiles,
        transfer_component_gbp=transfer, transfer_component_reason=transfer_reason,
        unmeasured_needs=tuple(sorted({x for _o, s in live for x in s.unmeasured_needs})),
        unpriced_needs=tuple(sorted({x for _o, s in live for x in s.unpriced_needs})),
    )


BETTER, CANNOT_TELL, WORSE = "better", "we cannot tell", "worse"

UNIT = ("utils pinned per household, never summed; size shown as the money-metric view (ΔU over the "
        "household's own utility of £1), derived")


@dataclass
class Verdict:
    verdict: str
    reason: str
    breaches: int
    flipped_by: Tuple[str, ...]
    worlds: Tuple[WorldResult, ...] = field(default_factory=tuple)
    unit: str = UNIT


def _flipping_weights(results: Sequence[WorldResult]) -> Tuple[str, ...]:
    """Weights whose sweep alone changes the (median sign, majority sign) pair: two worlds that differ in
    exactly one field and disagree name that field's weight."""
    fields = list(_FIELD_WEIGHT)
    named = set()
    for a, b in itertools.combinations(results, 2):
        diff = [f for f in fields if getattr(a.world, f) != getattr(b.world, f)]
        if len(diff) == 1 and (a.median_sign, a.majority_sign) != (b.median_sign, b.majority_sign):
            named.add(_FIELD_WEIGHT[diff[0]])
    return tuple(sorted(named))


def verdict(outcomes: Sequence[HouseholdArmOutcome],
            worlds: Sequence[SweepWorld] = SWEEP_WORLDS) -> Verdict:
    """The verdict rule (design §6), fail closed. Floor first: any new breach and the arm is worse whatever
    its utility. Then "better" only if the median household's ΔU and the majority keep a positive sign in
    EVERY world and no weighted need is unmeasured or unpriced; "worse" if both keep a negative sign
    everywhere; else "we cannot tell", naming the sweep that flipped it. No sum of utils is read."""
    results = tuple(score_world(outcomes, w) for w in worlds)
    breaches = results[0].breaches if results else 0
    if breaches:
        return Verdict(WORSE, f"floor: {breaches} household(s) with a new breach; no gain in any need, "
                              "and no gain in utility, justifies a breach (M3)", breaches, (), results)
    if all(r.median_sign > 0 and r.majority_sign > 0 for r in results):
        gaps = sorted({x for r in results for x in r.unmeasured_needs + r.unpriced_needs})
        if gaps:
            return Verdict(CANNOT_TELL, "positive in every sweep world, but not 'better': weighted needs "
                                        f"unmeasured or unpriced: {', '.join(gaps)} (K2: unmeasured is not 0)",
                           0, (), results)
        return Verdict(BETTER, "median household and majority better off in every sweep world", 0, (), results)
    if all(r.median_sign < 0 and r.majority_sign < 0 for r in results):
        return Verdict(WORSE, "median household and majority worse off in every sweep world", 0, (), results)
    flipped = _flipping_weights(results)
    if flipped:
        reason = f"the sign changes across the sweep of: {', '.join(flipped)}"
    else:
        reason = ("the median household and the majority do not share one sign even where no single "
                  "sweep separates the worlds")
    return Verdict(CANNOT_TELL, reason, 0, flipped, results)


def score_for_run(outcomes: Sequence[HouseholdArmOutcome],
                  worlds: Sequence[SweepWorld] = SWEEP_WORLDS) -> Optional[Verdict]:
    """The entry point a value run calls. None while `NEED_WEIGHTS_SCORED_IN_RUNS` is off."""
    if not NEED_WEIGHTS_SCORED_IN_RUNS:
        return None
    return verdict(outcomes, worlds)


def draw_population(customer_ids: Iterable[str], base_seed: int = 0) -> List[HouseholdNeedDraw]:
    """Convenience: gather attributes from the world and draw each household's latent weights."""
    return [draw_need_weights(attributes_for_customer(c, base_seed), base_seed) for c in customer_ids]

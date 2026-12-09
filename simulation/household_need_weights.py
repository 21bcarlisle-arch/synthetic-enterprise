"""Each household's hidden weights on the six needs, and the scorer that reads them (canon M3, 14 Nov).

SPEC: `docs/market_research/how_gb_households_weigh_price_against_hassle_certainty_control_and_carbon_2026-12-09.md`
(the K8 page; section numbers below are that page's). Every number here is the page's, a sister page's,
or an existing world constant reused; where the page says GAP the code carries `None` with its reason or
the page's swept range.

WHAT THIS IS. M3: "Each household also weighs these needs by its own weights, hidden in the world as part
of its life: the value created for it is its gain in that weighted utility, which the supplier never sees
and must discover." Cost is the numeraire (weight 1). The other five weights -- cash flow, certainty,
control, time, carbon -- are marginal rates of substitution in the household's OWN pounds per unit of the
need (§0.2 W-a). The gain from an arm is the household's compensating variation, published as
"household-valued £" (hv£), never "£" (§3).

WORLD TRUTH. Nothing here may cross `company/interfaces/sim_interface.py`; nothing in `company/` or
`saas/` may import or name this module (`tests/simulation/test_household_need_weights.py` holds that wall).
The weights enter SCORING ONLY (§4.1). No behaviour reads them: coupling switching, payment method or fix
uptake to them is a later one-variable change (R5).

THE DRAW (§4.1). v_hk = s_k x g_k(z_hk). Each household draws its latent z ONCE, on its own substreams
keyed by customer_id (C-S2, `simulation.rng_substream`). z is a Gaussian copula on the named attributes
(§4.3): each attribute is given a latent normal score (drawn inside the attribute's band of the world's
own marginal), and z_k loads on those scores so that its correlation with each equals the page's
Spearman centre. The scale s_k and the dispersions are NOT drawn: they belong to a `SweepWorld`, because
three scales are GAPs (certainty, control, carbon) and the verdict must survive their sweep (§4.4). So a
household's latent position is fixed and each sweep world reads its £ weights off it.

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
from dataclasses import dataclass, field, replace
from statistics import NormalDist
from typing import Dict, Iterable, List, Mapping, Optional, Sequence, Tuple, Union

import numpy as np

from simulation.household_budget import (
    _AWE_FACTOR,
    MONTHLY_DISPOSABLE_INCOME_BY_DECILE,
    _factor,
)
from simulation.rng_substream import substream
from simulation.segment_debt_obligation import LPCDCA_MARGIN, statutory_interest_rate

#: Off: nothing in any run reads this module, so nothing in any run changes. On would mean a value run
#: publishes the hv£ utility beside its vector. Turning it on is a curriculum-visible change, not a tweak.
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
#: DfT national value of travel time study (Arup, ITS Leeds, Accent, 2015): other non-work £5.12 an hour
#: in 2014 perceived prices, i.e. 8.53p a minute. Applying it to admin minutes is an A by analogy (§1.5).
TIME_GBP_PER_MINUTE_2014 = 5.12 / 60.0
#: NAMED SIMPLIFICATION: the world's AWE path (`household_budget._AWE_FACTOR`, KAB9) starts in 2016, so the
#: 2014 -> 2016 earnings step is not applied; the 2014 value is read as 2016 prices. The error runs LOW
#: (by two years' earnings growth). To do it properly, transcribe KAB9 2014-15 into the budget page.
TIME_PRICE_BASE_YEAR_USED = 2016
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
)

#: The page's centre: certainty 0.5, control £50, carbon 0, time sigma 0.
CENTRE_WORLD = SweepWorld(name="centre", certainty_scale=0.5, control_scale_gbp_per_year=50.0,
                          carbon_scale_gbp_per_kg=0.0, **_DISPERSION_CENTRE)


def _corner_worlds() -> Tuple[SweepWorld, ...]:
    out = []
    for c, k, b in itertools.product((CERTAINTY_SCALE_SWEEP[0], CERTAINTY_SCALE_SWEEP[-1]),
                                     (CONTROL_SCALE_SWEEP[0], CONTROL_SCALE_SWEEP[-1]),
                                     CARBON_SCALE_SWEEP):
        out.append(SweepWorld(name=f"corner_certainty{c:g}_control{k:g}_carbon{b:g}",
                              certainty_scale=c, control_scale_gbp_per_year=k,
                              carbon_scale_gbp_per_kg=b, **_DISPERSION_CENTRE))
    return tuple(out)


#: Centre plus the 2^3 corners of the three GAP scales: the nine worlds the verdict rule reads (§4.4).
SWEEP_WORLDS: Tuple[SweepWorld, ...] = (CENTRE_WORLD,) + _corner_worlds()

#: Which SweepWorld field belongs to which weight, so a flipped verdict can name its weight.
_FIELD_WEIGHT = {
    "certainty_scale": "certainty", "certainty_zero_share": "certainty", "certainty_sigma_log": "certainty",
    "control_scale_gbp_per_year": "control", "control_sigma_log": "control",
    "time_sigma_log": "time", "time_income_elasticity": "time",
    "carbon_scale_gbp_per_kg": "carbon", "carbon_sigma_log": "carbon",
    "carbon_neutral_share_of_engaged": "carbon",
}


def extended_sweep_worlds() -> Tuple[SweepWorld, ...]:
    """The nine scale worlds, each at every end of every dispersion's swept pair (9 x 2^7)."""
    dims = dict(certainty_zero_share=CERTAINTY_ZERO_SHARE_SWEEP,
                certainty_sigma_log=CERTAINTY_SIGMA_LOG_SWEEP,
                control_sigma_log=CONTROL_SIGMA_LOG_SWEEP,
                time_sigma_log=TIME_SIGMA_LOG_SWEEP,
                time_income_elasticity=TIME_INCOME_ELASTICITY_RANGE,
                carbon_sigma_log=CARBON_SIGMA_LOG_SWEEP,
                carbon_neutral_share_of_engaged=CARBON_NEUTRAL_SHARE_SWEEP)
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
    from simulation.household_segments import payment_channel_for_customer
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
    data_regime: str = DATA_REGIME

    @property
    def precarity_band(self) -> str:
        return self.attributes.precarity_band

    def weights(self, world: SweepWorld, year: int) -> Dict[str, Optional[float]]:
        """£ per unit of each need in `world` in `year`. None is a GAP, never a zero."""
        return {
            "cost": 1.0,
            "cash_flow": self._cash_flow(year),
            "certainty": self._zero_inflated(self.z["certainty"], world.certainty_zero_share,
                                             world.certainty_scale, world.certainty_sigma_log),
            "control": self._control(world),
            "time": self._time(world, year),
            "carbon": self._carbon(world),
        }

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

    def _control(self, world: SweepWorld) -> float:
        v = self._zero_inflated(self.z["control"], 1.0 - CONTROL_POSITIVE_SHARE,
                                world.control_scale_gbp_per_year, world.control_sigma_log)
        return max(v, CONTROL_REVEALED_FLOOR_GBP_PER_YEAR) if self.knowing_sc_payer else v

    def _time(self, world: SweepWorld, year: int) -> float:
        uprate = _factor(_AWE_FACTOR, year) / _factor(_AWE_FACTOR, TIME_PRICE_BASE_YEAR_USED)
        ratio = self.attributes.monthly_disposable_income / MEDIAN_MONTHLY_DISPOSABLE_INCOME
        return (TIME_GBP_PER_MINUTE_2014 * uprate * ratio ** world.time_income_elasticity
                * math.exp(world.time_sigma_log * self.z["time"]))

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
    z = {}
    for need, (beta, resid) in _loadings().items():
        eps = _N.inv_cdf(_clip_u(_u(attrs.customer_id, f"residual:{need}", base_seed)))
        z[need] = float(beta @ scores) + math.sqrt(resid) * eps
    knowing = (attrs.payment_channel == "standard_credit"
               and _u(attrs.customer_id, "knowing_sc_payer", base_seed) < KNOWING_SC_PAYER_SHARE_OF_SC)
    if attrs.is_structurally_negative:
        source = "payday_cap"
    elif attrs.savings_buffer >= THIN_BUFFER_GBP:
        source = "own_savings"
    else:
        source = "arranged_overdraft"
    return HouseholdNeedDraw(customer_id=attrs.customer_id, attributes=attrs, z=z,
                             knowing_sc_payer=knowing, cash_flow_source=source)


# ---------------------------------------------------------------------------------------------------
# The scorer (§3): floor first, then the CV in hv£, then the published-beside set, per sweep world.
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
    customer_id: str
    breach: bool
    cv_hv_gbp: Optional[float]                       # None when breached (no utility for a breach)
    unmeasured_needs: Tuple[str, ...] = ()           # weight nonzero, delta None
    unpriced_needs: Tuple[str, ...] = ()             # weight None (GAP), delta not known to be 0


def score_household(o: HouseholdArmOutcome, world: SweepWorld) -> HouseholdScore:
    """Floor FIRST: a new breach gets no CV. Otherwise ΔU = Σ sign_k v_k Δx_k over the measured needs,
    with every need that could not be priced or measured named beside it."""
    if o.new_floor_breach:
        return HouseholdScore(o.draw.customer_id, True, None)
    w = o.draw.weights(world, o.year)
    # An unmeasured floor cannot be read as no breach (K2): the CV is still computed, but "floor" is
    # named as unmeasured, so the verdict can never be "better" on it. It can still be "worse".
    unmeasured, unpriced = (["floor"] if o.new_floor_breach is None else []), []
    cv = 0.0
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
        cv += _SIGN[need] * v * d
    if o.missed_dd_events is None or o.missed_dd_events != 0.0:
        unpriced.append("missed_dd_events")
    return HouseholdScore(o.draw.customer_id, False, cv, tuple(unmeasured), tuple(unpriced))


@dataclass
class WorldResult:
    world: SweepWorld
    households: int
    breaches: int
    scored: int
    share_better: float
    share_equal: float
    share_worse: float
    mean_cv_hv_gbp: Optional[float]
    transfer_component_hv_gbp: Optional[float]
    transfer_component_reason: Optional[str]
    precarity_equal_weight_mean_hv_gbp: Optional[float]
    precarity_bands_present: Tuple[str, ...]
    unmeasured_needs: Tuple[str, ...]
    unpriced_needs: Tuple[str, ...]

    @property
    def mean_sign(self) -> int:
        m = self.mean_cv_hv_gbp or 0.0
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
    cvs = [s.cv_hv_gbp for _o, s in live]
    n = len(cvs)
    if any(o.cost_transfer_gbp is None for o, _s in live):
        transfer, transfer_reason = None, "unmeasured: a scored household carries no transfer split (M2)"
    else:
        transfer = -sum(o.cost_transfer_gbp for o, _s in live) / n if n else None
        transfer_reason = None if n else "no household scored"
    bands: Dict[str, List[float]] = {}
    for o, s in live:
        bands.setdefault(o.draw.precarity_band, []).append(s.cv_hv_gbp)
    band_means = [sum(v) / len(v) for v in bands.values()]
    return WorldResult(
        world=world, households=len(scores), breaches=len(scores) - n, scored=n,
        share_better=sum(c > 0 for c in cvs) / n if n else 0.0,
        share_equal=sum(c == 0 for c in cvs) / n if n else 0.0,
        share_worse=sum(c < 0 for c in cvs) / n if n else 0.0,
        mean_cv_hv_gbp=sum(cvs) / n if n else None,
        transfer_component_hv_gbp=transfer, transfer_component_reason=transfer_reason,
        precarity_equal_weight_mean_hv_gbp=sum(band_means) / len(band_means) if band_means else None,
        precarity_bands_present=tuple(b for b in PRECARITY_BANDS if b in bands),
        unmeasured_needs=tuple(sorted({x for _o, s in live for x in s.unmeasured_needs})),
        unpriced_needs=tuple(sorted({x for _o, s in live for x in s.unpriced_needs})),
    )


BETTER, CANNOT_TELL, WORSE = "better", "we cannot tell", "worse"


@dataclass
class Verdict:
    verdict: str
    reason: str
    breaches: int
    flipped_by: Tuple[str, ...]
    worlds: Tuple[WorldResult, ...] = field(default_factory=tuple)
    unit: str = "household-valued £ (hv£)"


def _flipping_weights(results: Sequence[WorldResult]) -> Tuple[str, ...]:
    """Weights whose sweep alone changes the (mean sign, majority sign) pair: two worlds that differ in
    exactly one field and disagree name that field's weight."""
    fields = list(_FIELD_WEIGHT)
    named = set()
    for a, b in itertools.combinations(results, 2):
        diff = [f for f in fields if getattr(a.world, f) != getattr(b.world, f)]
        if len(diff) == 1 and (a.mean_sign, a.majority_sign) != (b.mean_sign, b.majority_sign):
            named.add(_FIELD_WEIGHT[diff[0]])
    return tuple(sorted(named))


def verdict(outcomes: Sequence[HouseholdArmOutcome],
            worlds: Sequence[SweepWorld] = SWEEP_WORLDS) -> Verdict:
    """The verdict rule (§3), fail closed. Floor first: any new breach and the arm is worse whatever its
    utility. Then "better" only if the mean CV and the majority keep a positive sign in EVERY world and
    no weighted need is unmeasured or unpriced; "worse" if both keep a negative sign everywhere; else
    "we cannot tell", naming the weight whose sweep flipped it."""
    results = tuple(score_world(outcomes, w) for w in worlds)
    breaches = results[0].breaches if results else 0
    if breaches:
        return Verdict(WORSE, f"floor: {breaches} household(s) with a new breach; no gain in any need, "
                              "and no gain in utility, justifies a breach (M3)", breaches, (), results)
    if all(r.mean_sign > 0 and r.majority_sign > 0 for r in results):
        gaps = sorted({x for r in results for x in r.unmeasured_needs + r.unpriced_needs})
        if gaps:
            return Verdict(CANNOT_TELL, "positive in every sweep world, but not 'better': weighted needs "
                                        f"unmeasured or unpriced: {', '.join(gaps)} (K2: unmeasured is not 0)",
                           0, (), results)
        return Verdict(BETTER, "mean CV and majority positive in every sweep world", 0, (), results)
    if all(r.mean_sign < 0 and r.majority_sign < 0 for r in results):
        return Verdict(WORSE, "mean CV and majority negative in every sweep world", 0, (), results)
    flipped = _flipping_weights(results)
    if flipped:
        reason = f"the sign changes across the sweep of: {', '.join(flipped)}"
    else:
        reason = ("mean CV and majority do not share one sign even where no single weight's sweep "
                  "separates the worlds (the rank and the mean disagree)")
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

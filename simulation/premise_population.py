"""Stock-representative premise population — the draw that replaces a chosen panel.

Knowledge: docs/market_research/epc_certificate_staleness_and_coverage_by_tenure_2026-11-18.md

Atom: `C14_thermal_parameter_inference` (the population half of its L2->L3 step),
consumed by `tools/couple_fabric.py`. World-side (`simulation/`): this is BASELINE
fidelity and is fixed blind to company P&L (R13).

PURPOSE, GUARANTEES, WHY — stated first (OPS1) or the mechanism is deleted
=========================================================================

**Purpose.** Draw N domestic premises whose *composition* comes from published
England housing-stock statistics rather than from whoever wrote the fixture.

**Guarantee.** For a large enough N, the drawn population reproduces the three
published one-dimensional marginals it was raked to — property type, build era and
EPC band — within binomial sampling error, and it reproduces a published
*conditional* fact that was NOT a raking target (ONS: >80% of pre-1930 dwellings sit
in bands D-G). The second is the one that can fail: raking to marginals is free to
destroy a conditional, and nothing about matching three marginals implies the joint
is right.

**Why it is needed, and why now.** `C14`'s own L2 record named two exit conditions
for L3: wire the belief into a live decision path (done 2026-08-09,
`company/pricing/fabric_intervention.py`), and measure the gap on a POPULATION
rather than a hand-picked panel. The panel in `tools/couple_fabric.py` is ten
authored premises whose composition was *chosen to span the stock*, so no result on
it can separate the company's skill from the panel designer's taste: pick ten homes
the EPC register happens to describe badly and the company's inference looks
brilliant; pick ten it describes well and the same code looks useless. A gap number
is only a finding about a book if the book was not selected.

The blocker was located precisely and it was real: `simulation/population_draw.py`
draws *customers* (region, tenure, cohort, consumption band) and `SyntheticCustomer`
carries no `home_type`, `epc_rating` or `bedrooms`, so `simulation.household.
make_household` defaults every draw to the same `suburban_semi` — a population of
clones, which is a worse instrument than the panel, not a better one. This module
draws the PREMISE dimensions that `simulation.fabric_physics.fabric_parameters`
actually turns into a heat-loss coefficient (property type, build era, insulation,
bedrooms) and nothing else.

WHAT THIS IS NOT
----------------
It is not a supplier's book. A real supplier's customers are a *selected* subset of
the national stock (acquisition channel, tariff, region, credit). Drawing from the
national stock removes the fixture author's taste and replaces it with the
assumption that the book looks like England, which is itself false in a way nobody
here has measured. Stated so it cannot be mistaken for realism it does not have.

HOW THE JOINT IS BUILT, AND WHICH PART IS ANCHORED
--------------------------------------------------
Three published marginals exist; the JOINT does not. Crossing them independently
would produce post-2000 detached houses in band G, which is not a population any
statistic should be computed on. So:

1. A SEED joint is formed from the independent product times two *directional*
   tilts (older stock rates worse; flats rate better than houses of the same age).
   THE TILT MAGNITUDES ARE NOT ANCHORED. Only their direction is.
2. The seed is RAKED (iterative proportional fitting) onto all three published
   marginals. Raking is what makes the tilt magnitudes matter less than they look:
   whatever the tilt, the fitted joint reproduces every published marginal exactly.
3. The published CONDITIONAL that was not a raking target is then checked against
   the fitted joint (`pre_1930_share_in_bands_d_to_g`). Raking can and does move a
   conditional, so this check is independent of the fit and is allowed to fail.

HONEST SIMPLIFICATIONS (R10 — declared here, never discovered later)
--------------------------------------------------------------------
* **Bungalows are folded into DETACHED.** EHS reports bungalow as its own dwelling
  type (8% of stock); `simulation.household.PropertyType` has no such member and
  adding one would touch every `PropertyType`-keyed table in the codebase. The fold
  is toward DETACHED because a bungalow's thermal signature (large roof and ground
  floor relative to its floor area) is nearest detached. CONSEQUENCE, stated rather
  than hidden: the drawn detached share is 25%, against a published 17%.
* **The post-1990 published share is SPLIT across two sim eras and the split is not
  published.** EHS gives 1981-90 (7%) and post-1990 (21%); the sim's `BuildEra` has
  `1981_2000` and `post_2000`. The 21% is divided 30/70 between 1991-2000 and
  post-2000 on the reasoning that the post-2000 window is twice as long. Only the
  SUM is anchored, and `published_marginal_recovery` reports the sum, so the
  unanchored part of this choice cannot be validated by the marginal control and is
  not claimed to be.
* **Off-gas liquid fuel and district heat are EXCLUDED, not folded into gas.** The
  trace generator meters gas or electricity; an oil tank is neither. The
  representable heating systems are renormalised over ~94.8% of the stock and the
  excluded ~5.2% is named. Folding oil into gas would have produced a gas meter
  read for a home with no gas meter. *Since 2026-10-07 this holds for `draw_premise`
  only. The production draw, `draw_premise_from_joint`, draws oil, LPG, solid fuel and
  communal heat as systems whose heat reaches no register (W2_20).*
* **Bedrooms are an UNANCHORED placeholder shape conditioned on property type.**
  Two searches found no published stock-wide bedroom marginal. This matters more
  than it looks: bedrooms drive `fabric_physics.floor_area_m2`, which scales the
  heat-loss coefficient nearly linearly, so the LEVEL of every HLC here rests on an
  unpublished table. The RANKING between premises is far more robust to it.
* **EPC absence and lodgement age are ONE clock** (time since the last sale, let or build),
  exponential, anchored to MHCLG's 52% valid coverage. It is drawn independently of the
  home: who the never-certificated homes are is unpublished (GAP), so absence still says
  nothing about fabric, and an old certificate is not yet wrong, only old.
* **Solar PV and EVs are OFF for every drawn premise**, exactly as they are in the
  authored panel. This is deliberate one-variable-at-a-time discipline: the point of
  this build is to change WHO composed the population and nothing else, so that a
  panel-vs-population difference is attributable to composition. Switching them on
  (both anchored: EHS 2023-24 solar 5.9%, EV 7.4%) is the next change, not this one.
* **The EPC letter band reaches the company only through `insulation`.** The
  certificate seam (`tools/couple_fabric.py::_certificate_for`) reports the insulation
  level the certificate RECORDED (`register_insulation`: one step worse than today where
  the home was upgraded after lodgement, 2026-11-18), so the register misdescribes fabric
  through staleness and its U-value assumptions, never through a wrong band.

C-S2 (RNG SUBSTREAM DISCIPLINE)
-------------------------------
Every draw comes from a substream keyed on `STREAM_NAME`, the premise id and the
axis, so (a) no draw here can shift another subsystem's sequence and (b) premise
`P0007` is identical whether the population has 10 members or 10,000 — growing N
appends, it does not reshuffle. This is the 17th independent derivation of the same
substream construction in this codebase; `SP2_2_rng_substream_primitive` is the atom
that collapses them and this is logged as its debt, not fixed opportunistically here
(remediation-on-touch, and this file is new rather than touched).

REUSE: simulation/premise_population.py
CLASS: SUBSYSTEM
INDEX: searched "stock representative population draw premise property type build era EPC
band", "premise population", "EHS marginal draw" -- 0 rows matched. The nearest existing
thing is `simulation/population_draw.py`, and it was READ before this was written: it draws
CUSTOMERS (region, tenure, cohort, consumption band) and `SyntheticCustomer` carries no
premise attributes at all, which is exactly the blocker C14's L2 record named. Extending it
was rejected because the two draws answer different questions and share no state -- the
`_substream` / `_weighted_choice` / `_tilted_weights` IDIOM is deliberately followed here so
`SP2_2_rng_substream_primitive` collapses both at once.
EVALUATED: `scipy.stats.contingency` (has IPF-adjacent machinery), `statsmodels` raking,
`ipfn`. REJECTED: none is a declared dependency of this repo, the fit is 168 cells and 40
lines, and the SIMPLICITY GUARD binds -- a raking dependency to fit three marginals would be
the cathedral it warns about. The convergence FAILURE mode is the part that needed owning
(published margins that sum to 100.1% make the fit infeasible), and owning it means the code
must raise rather than return quietly, which is a decision no library makes for us.
"""

from __future__ import annotations

import datetime as dt
import functools
import hashlib
import json
import math
import random
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Mapping, Sequence

from simulation.household import (
    _EPC_TO_INSULATION,
    BoilerAge,
    BuildEra,
    HeatingSystem,
    Household,
    InsulationLevel,
    PropertyType,
)

STREAM_NAME = "C14_premise_population"

# ---------------------------------------------------------------------------
# PUBLISHED MARGINALS. Every entry carries the source it came from; a share
# without one is a defect, not a default.
# ---------------------------------------------------------------------------

# EHS 2022-23 AT1_5 (MHCLG, July 2024): terraced 29%, semi-detached 25%,
# detached 17%, flat 21%, bungalow 8%. Bungalow folded into detached (see the
# HONEST SIMPLIFICATIONS block) => detached 25%.
PUBLISHED_PROPERTY_TYPE_SHARE: dict[PropertyType, float] = {
    PropertyType.TERRACED: 0.29,
    PropertyType.SEMI_DETACHED: 0.25,
    PropertyType.DETACHED: 0.17 + 0.08,
    PropertyType.FLAT: 0.21,
}
PROPERTY_TYPE_SOURCE = "EHS 2022-23 AT1_5 (MHCLG, July 2024); bungalow 8% folded into detached"

# EHS 2022-23 AT1_5: pre-1919 20%, 1919-44 15%, 1945-64 18%, 1965-80 19%,
# 1981-90 7%, post-1990 21%. The sim's era enum splits at 2000, not 1990, so the
# published post-1990 21% is divided 30/70; ONLY THE SUM IS ANCHORED.
_POST_1990_PUBLISHED_SHARE = 0.21
_SHARE_OF_POST_1990_BUILT_IN_THE_1990S = 0.30

PUBLISHED_BUILD_ERA_SHARE: dict[BuildEra, float] = {
    BuildEra.PRE_1919: 0.20,
    BuildEra.ERA_1919_1944: 0.15,
    BuildEra.ERA_1945_1964: 0.18,
    BuildEra.ERA_1965_1980: 0.19,
    BuildEra.ERA_1981_2000: 0.07
    + _POST_1990_PUBLISHED_SHARE * _SHARE_OF_POST_1990_BUILT_IN_THE_1990S,
    BuildEra.POST_2000: _POST_1990_PUBLISHED_SHARE
    * (1.0 - _SHARE_OF_POST_1990_BUILT_IN_THE_1990S),
}
BUILD_ERA_SOURCE = (
    "EHS 2022-23 AT1_5 (MHCLG, July 2024); the published post-1990 21% split 30/70 "
    "across the sim's 1981-2000 / post-2000 eras — split UNPUBLISHED, sum anchored"
)

# EHS 2022-23 Energy Chapter AT1_2 (MHCLG, July 2024). A and B are reported
# together at 3.3% and are drawn as one cell; the stored letter is "B".
EPC_BANDS: tuple[str, ...] = ("AB", "C", "D", "E", "F", "G")
# EHS 2022-23 AT1_2 (MHCLG), recorded in docs/market_research/ASSUMPTIONS.md (EPC band row).
PUBLISHED_EPC_BAND_SHARE: dict[str, float] = {
    "AB": 0.033,
    "C": 0.448,
    "D": 0.426,
    "E": 0.068,
    "F": 0.021,
    "G": 0.005,
}
EPC_BAND_SOURCE = "EHS 2022-23 Energy Chapter AT1_2 (MHCLG, July 2024)"

_BAND_TO_LETTER: dict[str, str] = {
    "AB": "B",
    "C": "C",
    "D": "D",
    "E": "E",
    "F": "F",
    "G": "G",
}

# ---------------------------------------------------------------------------
# THE PUBLISHED CONDITIONAL — an ORACLE, never a raking target.
#
# ONS, "Energy efficiency of housing in England and Wales: 2023" (published
# 1 November 2023, coverage April 2013 - March 2023): dwellings constructed
# before 1930 had a median EPC score of 59 in England (band E) and "more than
# 80% were rated in bands D to G"; dwellings constructed after 2011 had a median
# score of 84 (band B), with 84% of English dwellings in band B.
#
# The sim's era bands do not split at 1930, so pre-1930 is represented by
# PRE_1919 + ERA_1919_1944 — which reaches 1944 and therefore includes stock the
# ONS statement excludes. That makes the check CONSERVATIVE in a stated
# direction: the extra 1930-44 stock is newer than the cohort ONS measured, so if
# anything it pulls the D-G share DOWN, and a fitted joint clearing the bar over
# the wider window clears it over the narrower one.
# ---------------------------------------------------------------------------
OLD_STOCK_ERAS: tuple[BuildEra, ...] = (BuildEra.PRE_1919, BuildEra.ERA_1919_1944)
BANDS_D_TO_G: tuple[str, ...] = ("D", "E", "F", "G")
ONS_PRE_1930_MIN_SHARE_IN_BANDS_D_TO_G = 0.80
OLD_STOCK_CONDITIONAL_SOURCE = (
    "ONS, Energy efficiency of housing in England and Wales: 2023 (1 Nov 2023) — "
    "pre-1930 dwellings: median score 59 (band E), >80% in bands D-G"
)

# THE BAR, AND WHY IT IS NOT 0.80.
#
# The published statement is about PRE-1930 dwellings; the widest sim cohort that
# contains them is PRE_1919 + ERA_1919_1944, which reaches 1944 and therefore
# DILUTES the ONS cohort with newer stock. The bar is the published 0.80 diluted
# under the most extreme admissible assumption, so that no invented parameter
# enters it:
#
#   * worst case, the ENTIRE published 1919-44 share (15pp) is stock built after
#     1930 — the largest dilution the era bands can produce;
#   * the diluting stock is bounded below by the published all-England D-G share,
#     0.426 + 0.068 + 0.021 + 0.005 = 0.520 (EHS AT1_2), since interwar stock
#     cannot be more efficient than a national average that includes every
#     post-1990 home;
#   * cohort weights 20/(20+15) = 0.571 and 15/35 = 0.429.
#
#   0.571 x 0.80 + 0.429 x 0.520 = 0.680
#
# Both inputs are published; nothing here was fitted. FOR THE RECORD, because a
# bar chosen after seeing the number it judges is worthless: the fitted joint
# measures 0.794 and the tilt magnitudes were NOT adjusted after that was known.
# The independent product of the same three marginals measures 0.520 and FAILS
# this bar by 16 points, which is what makes it a test rather than a formality.
OLD_STOCK_MIN_SHARE_IN_BANDS_D_TO_G = 0.680

# ---------------------------------------------------------------------------
# SEED TILTS. DIRECTION is published; MAGNITUDE is not. Raking (below) fits the
# published marginals whatever these are, so they shape the JOINT only.
# ---------------------------------------------------------------------------

# Older stock rates worse. Multipliers on the independent product, per era.
# `domain-knowledge` — MEASURED, NOT ASSERTED (W2_21, 2026-09-07). Lift of each EPC band over
# independence, from DESNZ NEED's 34,914 EPC-rated dwellings, which carry PROP_TYPE x
# PROP_AGE_BAND x EPC on one row each. Reproduce with `python3 tools/need_stock_joint.py --lifts`.
#
# WHAT THESE REPLACED, AND WHY IT MATTERED. Until today both tables were hand-written, and this
# module said so: "THE TILT MAGNITUDES ARE NOT ANCHORED. Only their direction is." The housing
# ruling forbids exactly that -- "an invented correlation matrix where a published cross-tab
# exists" -- and the cross-tab existed. Measured against the hand table:
#
#     PRE-1919   band F/G   hand 5.0 and 8.0   measured 2.78    up to 2.9x too harsh
#     PRE-1919   band C     hand 0.30          measured 0.59    2.0x too harsh
#     POST-2000  band C     hand 1.90          measured 1.00    post-2000 is exactly average
#     DETACHED   band A/B   hand 0.90          measured 1.21    THE DIRECTION WAS WRONG
#
# The last is the one that could not have been caught by inspection. Detached is bimodal -- old
# rectories and new large houses in one category -- so it is over-represented at BOTH ends, and a
# table whose only claim was its direction had a direction backwards.
#
# NEED's age bands are coarser than these eras (1 = before 1930, 2 = 1930-1972, 3 = 1973-1999,
# 4 = 2000 or later). An era straddling a boundary takes the YEAR-WEIGHTED average of the bands it
# spans, which is arithmetic on two published sets of boundaries rather than a judgement about
# where a 1919-1944 house belongs. A/B and F/G are reported by NEED as pairs and their lift applies
# to both members: splitting inside a bracket the source does not resolve would be the invention
# the ruling refuses.
#
# RESIDUAL, DECLARED: 30.2% of NEED's dwellings have no EPC and they are not missing at random --
# flats are 2.6x under-represented among them and post-2000 homes 4.2x. Because these are
# CONDITIONAL lifts and the seed is raked onto the published marginals afterwards, a biased
# marginal composition washes out. What does not is an unrated home rating differently from a rated
# one of the same type and age, and NEED cannot answer that: an unrated home has no rating.
_EPC_TILT_BY_ERA: dict[BuildEra, dict[str, float]] = {
    BuildEra.PRE_1919: {"AB": 0.0362, "C": 0.5940, "D": 1.3864, "E": 2.1151, "F": 2.7846, "G": 2.7846},
    BuildEra.ERA_1919_1944: {"AB": 0.0522, "C": 0.8309, "D": 1.3575, "E": 1.5665, "F": 1.6938, "G": 1.6938},
    BuildEra.ERA_1945_1964: {"AB": 0.0640, "C": 1.0047, "D": 1.3363, "E": 1.1642, "F": 0.8939, "G": 0.8939},
    BuildEra.ERA_1965_1980: {"AB": 0.0980, "C": 1.2453, "D": 1.1915, "E": 0.8607, "F": 0.5784, "G": 0.5784},
    BuildEra.ERA_1981_2000: {"AB": 0.3182, "C": 1.4618, "D": 1.0016, "E": 0.5322, "F": 0.2500, "G": 0.2500},
    BuildEra.POST_2000: {"AB": 3.8538, "C": 1.0032, "D": 0.1435, "E": 0.0572, "F": 0.0064, "G": 0.0064},
}

# Same source, same reproducer. The ONS 2023 median-SAP note the hand table cited (flats 73 = C
# against semi-detached 65 = D) is consistent with what NEED measures and is kept as the
# independent corroboration it always was, rather than as the anchor it was being used as.
_EPC_TILT_BY_PROPERTY_TYPE: dict[PropertyType, dict[str, float]] = {
    PropertyType.FLAT: {"AB": 1.3173, "C": 1.4296, "D": 0.6172, "E": 0.5549, "F": 0.3077, "G": 0.3077},
    PropertyType.TERRACED: {"AB": 0.5872, "C": 0.9826, "D": 1.1524, "E": 1.1089, "F": 1.0460, "G": 1.0460},
    PropertyType.SEMI_DETACHED: {"AB": 0.9139, "C": 0.7531, "D": 1.1904, "E": 1.2737, "F": 1.1039, "G": 1.1039},
    PropertyType.DETACHED: {"AB": 1.2073, "C": 0.6813, "D": 1.1290, "E": 1.1863, "F": 1.8114, "G": 1.8114},
}

# ---------------------------------------------------------------------------
# HEATING SYSTEM. EHS 2022-23 AT3_1 / EHS 2023-24 Low Carbon Tech AT4: ~86% of
# homes gas-fired; heat pump ~0.8% (2022). The remainder of the stock is
# electric (~8%), district heat (~2%) and off-gas liquid fuel (~3.2%).
#
# EXCLUSION, DECLARED: district heat and oil/LPG are NOT representable as a
# metered commodity here, so they are dropped and the rest renormalised over the
# remaining 94.8%. The alternative — folding them into gas — would have put a gas
# meter read on a home with no gas meter.
# ---------------------------------------------------------------------------
_GAS_FIRED_SHARE = 0.86
_HEAT_PUMP_SHARE = 0.008
_ELECTRIC_HEAT_SHARE = 0.08
EXCLUDED_HEATING_SHARE = 0.052  # district heat ~2% + oil/LPG ~3.2%
HEATING_SOURCE = "EHS 2022-23 AT3_1; EHS 2023-24 Low Carbon Technologies AT4"

# UNANCHORED splits within an anchored total (R10).
_COMBI_SHARE_OF_GAS = 0.70
_STORAGE_SHARE_OF_ELECTRIC = 0.60


def published_heating_weights() -> dict[HeatingSystem, float]:
    """The representable heating systems, renormalised over the stock that has a
    gas or electricity meter. The excluded share is a module constant, not a
    silent remainder."""
    raw = {
        HeatingSystem.GAS_BOILER_COMBI: _GAS_FIRED_SHARE * _COMBI_SHARE_OF_GAS,
        HeatingSystem.GAS_BOILER_SYSTEM: _GAS_FIRED_SHARE * (1.0 - _COMBI_SHARE_OF_GAS),
        HeatingSystem.HEAT_PUMP_AIR: _HEAT_PUMP_SHARE,
        HeatingSystem.ELECTRIC_STORAGE: _ELECTRIC_HEAT_SHARE * _STORAGE_SHARE_OF_ELECTRIC,
        HeatingSystem.ELECTRIC_DIRECT: _ELECTRIC_HEAT_SHARE * (1.0 - _STORAGE_SHARE_OF_ELECTRIC),
    }
    total = sum(raw.values())
    return {k: v / total for k, v in raw.items()}


_GAS_SYSTEMS = (HeatingSystem.GAS_BOILER_COMBI, HeatingSystem.GAS_BOILER_SYSTEM)


# ---------------------------------------------------------------------------
# HEATING GIVEN THE GAS METER (W2_20). EHS 2017-18 Energy Report, Annex Table 3.5: main fuel by
# presence of a gas meter, England, physical survey, thousands of dwellings. The meter is the same
# fact as `has_mains_gas_supply`, so the heating draw is conditioned on the supply already drawn,
# never the other way round. Note 3: gas-fired homes with no meter burn LPG or bottled gas, so they
# draw a non-mains boiler. A mains-gas boiler with no meter is 0 by measurement.
# Reasoning, and the stock it implies: docs/market_research/mains_gas_is_a_meter_fact_not_a_grid_fact_need_2026.md
# ---------------------------------------------------------------------------
EHS_AT3_5_FUEL_BY_GAS_METER: dict[bool, dict[str, int]] = {
    True: {"gas": 20315, "electrical": 193, "oil": 32, "communal": 29, "solid": 17},
    False: {"gas": 147, "electrical": 1795, "oil": 897, "communal": 411, "solid": 113},
}
HEATING_GIVEN_SUPPLY_SOURCE = "EHS 2017-18 Energy Report, Annex Table 3.5 (main fuel by gas meter)"
#: P(gas meter), England, from the same table: 20,586 of 23,949 thousand dwellings = 86.0%. DESNZ's
#: 2024 subnational report puts GB domestic properties off the gas grid at 16% (84%), the range's
#: other end. The per-customer draw (`draw_premise`) reads it; the stock draws NEED's own flag.
EHS_AT3_5_GAS_METER_SHARE = sum(EHS_AT3_5_FUEL_BY_GAS_METER[True].values()) / (
    sum(EHS_AT3_5_FUEL_BY_GAS_METER[True].values()) + sum(EHS_AT3_5_FUEL_BY_GAS_METER[False].values()))

# THE METER GIVEN THE DWELLING (2026-12-08). The book's own homes (`draw_premise(meter_first=True)`)
# drew the meter at 86.0% whatever the dwelling, so electric heating landed on 4-bed detached houses
# as often as on flats and SERL's 12.5 kWh/day storage home ran at 25. NEED's "not gas" share by
# type (anon2026_50k, n 50,000; the table in the knowledge page below) carries the STRUCTURE; it is
# scaled by one factor so the marginal stays EHS's 14.0%, because NEED's 19.1% is a ceiling (low
# users and unmatched meters), not the level. Before this the marginal was already 14.0%, so the
# one variable that moves is which dwellings have no meter. Bungalow pools into detached, end and mid terrace into
# terraced, by NEED's own counts. Page: docs/market_research/mains_gas_is_a_meter_fact_not_a_grid_fact_need_2026.md
NEED_NOT_GAS_BY_TYPE: dict[PropertyType, tuple[float, int]] = {
    PropertyType.FLAT: (0.503, 11910),
    PropertyType.DETACHED: ((0.155 * 7777 + 0.150 * 3968) / (7777 + 3968), 7777 + 3968),
    PropertyType.SEMI_DETACHED: (0.066, 12592),
    PropertyType.TERRACED: ((0.072 * 4309 + 0.065 * 9444) / (4309 + 9444), 4309 + 9444),
}


def gas_meter_share_given_type(ptype: PropertyType) -> float:
    """P(gas meter | dwelling type): NEED's relative structure at EHS AT3.5's level, the one factor
    solved over `PUBLISHED_PROPERTY_TYPE_SHARE` so the drawn marginal is EHS's and only the split
    between dwellings moves."""
    need_marginal = sum(PUBLISHED_PROPERTY_TYPE_SHARE[t] * NEED_NOT_GAS_BY_TYPE[t][0]
                        for t in PUBLISHED_PROPERTY_TYPE_SHARE)
    scale = (1.0 - EHS_AT3_5_GAS_METER_SHARE) / need_marginal
    return 1.0 - NEED_NOT_GAS_BY_TYPE[ptype][0] * scale


def heating_weights_given_supply(has_mains_gas_supply: bool) -> dict[HeatingSystem, float]:
    """P(heating system | gas meter), from AT3.5's counts.

    Within "gas fired" the combi share and within "electrical" the heat-pump share are this
    module's existing unanchored splits (`_COMBI_SHARE_OF_GAS`, and `_HEAT_PUMP_SHARE` against
    `_ELECTRIC_HEAT_SHARE`). EHS pools heat pumps into electrical.
    """
    counts = EHS_AT3_5_FUEL_BY_GAS_METER[has_mains_gas_supply]
    total = float(sum(counts.values()))
    electrical = counts["electrical"] / total
    hp_share = _HEAT_PUMP_SHARE / (_HEAT_PUMP_SHARE + _ELECTRIC_HEAT_SHARE)
    resistive = electrical * (1.0 - hp_share)
    weights = {
        HeatingSystem.HEAT_PUMP_AIR: electrical * hp_share,
        HeatingSystem.ELECTRIC_STORAGE: resistive * _STORAGE_SHARE_OF_ELECTRIC,
        HeatingSystem.ELECTRIC_DIRECT: resistive * (1.0 - _STORAGE_SHARE_OF_ELECTRIC),
        HeatingSystem.COMMUNAL_HEAT: counts["communal"] / total,
    }
    non_mains = counts["oil"] + counts["solid"]
    gas_fired = counts["gas"] / total
    if has_mains_gas_supply:
        weights[HeatingSystem.GAS_BOILER_COMBI] = gas_fired * _COMBI_SHARE_OF_GAS
        weights[HeatingSystem.GAS_BOILER_SYSTEM] = gas_fired * (1.0 - _COMBI_SHARE_OF_GAS)
    else:
        non_mains += counts["gas"]  # note 3: LPG or bottled gas
    weights[HeatingSystem.NON_MAINS_FUEL_BOILER] = non_mains / total
    return weights


# ---------------------------------------------------------------------------
# METER CADENCE. Derived from anchors this repo already holds rather than from a
# new number: DESNZ Q4 2024 Smart Meters Statistics Table 5a gives domestic
# smart penetration 10.6% (2016) -> 68.9% (2024), and ~10% of installed smart
# meters are not in smart mode (already anchored in ASSUMPTIONS.md as
# `SMART_METER_NOT_COMMUNICATING_RATE`). Linear interpolation to the 2022
# measurement window gives 54.3% smart, times 0.90 communicating = 48.9% of
# premises on a daily read. The interpolation is stated as an interpolation.
# ---------------------------------------------------------------------------
_SMART_SHARE_2016 = 0.106  # DESNZ Q4 2024 Smart Meters Statistics, Table 5a
_SMART_SHARE_2024 = 0.689  # DESNZ Q4 2024 Smart Meters Statistics, Table 5a
_SMART_COMMUNICATING_RATE = 0.90
CADENCE_SOURCE = (
    "DESNZ Q4 2024 Smart Meters Statistics Table 5a (10.6% 2016 -> 68.9% 2024, "
    "LINEARLY INTERPOLATED to the window year) x 0.90 in smart mode"
)
# UNANCHORED split of the non-smart estate between monthly and quarterly reads.
_MONTHLY_SHARE_OF_TRADITIONAL = 0.50
DAILY_CADENCE_DAYS = 1
MONTHLY_CADENCE_DAYS = 30
QUARTERLY_CADENCE_DAYS = 90


def smart_meter_penetration(year: int) -> float:
    """Share of premises that HAVE a smart meter in `year`, communicating or not.

    LIFTED OUT OF `smart_read_share` (2026-08-25) because two different questions were
    answering as one, and the second had no caller at all. "Does this premise have a smart
    meter" is a fact about the METER FLEET -- it decides what the supplier's book says, what
    tariffs the customer is eligible for, and whether a half-hourly carbon figure is even
    possible. "Does the supplier hold a daily read from it" is a fact about COMMUNICATION, and
    it is the product of the first with `_SMART_COMMUNICATING_RATE`.

    A supplier knows the first about every one of its own supply points -- it is on the national
    metering database and on every bill -- so this is an observable, not hidden world truth, and
    it is the one `population_draw.to_customer_dict()` renders onto the supplier's book.

    DESNZ Q4 2024 Smart Meters Statistics Table 5a, linearly interpolated: 10.6% (2016) to
    68.9% (2024), held flat outside the window.
    """
    fraction = (year - 2016) / (2024 - 2016)
    fraction = min(1.0, max(0.0, fraction))
    return _SMART_SHARE_2016 + (_SMART_SHARE_2024 - _SMART_SHARE_2016) * fraction


def smart_read_share(year: int) -> float:
    """Share of premises whose supplier holds a DAILY read, in `year`.

    DERIVED from `smart_meter_penetration`, never a second interpolation of the same series --
    this repository has already paid for having three copies of one grid-intensity curve.
    """
    return smart_meter_penetration(year) * _SMART_COMMUNICATING_RATE


# THE REGISTER'S ONE CLOCK (2026-11-18): years since this premise last had a lodgement-triggering
# event (built, sold, let). A certificate exists only on such an event (MHCLG: required on
# construction, conversion, sale or let), so ABSENCE and CERTIFICATE AGE are one draw, not two coins:
# a home whose clock is past the validity window, or past the register's opening, has no valid
# certificate; any other home's certificate is exactly that old. The advisor finding's §2b rule --
# "the three defects ... must not be modelled as three knobs" -- is what this obeys.
#
# The clock is exponential, hazard `EPC_TRANSACTION_HAZARD_PER_YEAR`, solved so the share holding a
# VALID certificate is 52% (MHCLG annual EPC release 2026 s.5, England to March 2026; the old 60%
# matched neither of its pair). CROSS-CHECKS, not inputs: it implies ~72% ever-certificated at March
# 2026 against MHCLG's 79% ("may be inflated", their words), and a 7.3%/yr hazard against D4B's
# 1.62M lodgements a year over England's stock (~6.4%/yr). Both put the hazard in range; neither is
# exact. Being memoryless it also skews lodgements recent, which the uniform draw it replaces did not.
# docs/market_research/epc_certificate_staleness_and_coverage_by_tenure_2026-11-18.md rows 7-8.
#
# STILL GAP, declared: (a) the clock is drawn independently of the home -- whether long-held homes
# are older or worse-fabric is unpublished (GAP-4/5 there), so absence still carries no information
# about fabric; (b) the certificate's WRONGNESS with age is `register_insulation` below; (c) an
# EXPIRED certificate stays on the real open-data register and a real supplier could read it -- here
# it is withheld, which errs against the company (less than a real supplier has; F11).
EPC_VALID_SHARE = 0.52
EPC_VALIDITY_YEARS = 10
EPC_TRANSACTION_HAZARD_PER_YEAR = -math.log(1.0 - EPC_VALID_SHARE) / EPC_VALIDITY_YEARS
#: The domestic register's open data starts October 2008 (docs/market_research/epc_open_data.md);
#: before then this world's supplier could read no certificate, whatever the home's clock says.
EPC_REGISTER_OPENS = dt.date(2008, 10, 1)
EPC_COVERAGE_SOURCE = ("MHCLG Energy Performance of Buildings Certificates annual release 2026 s.5: "
                       "52% of English dwellings hold a valid EPC, 79% ever")

from tools.reduction_dimension import declare  # noqa: E402

#: THE TWO CLAIMS THIS MODULE PUBLISHES, and they are unrelated except in kind.
#:
#: EPC COVERAGE IS ONE NATIONAL NUMBER over a joint that is known to vary across it -- a certificate
#: exists because a home was sold, let or newly built, which is a transaction bias this module's own
#: `house_cases` comment already names. Declaring the collapse does not correct it and is not meant
#: to: it makes "60% of stock" readable as one number standing for four dimensions, which is what it
#: is, rather than as a measured rate per dimension, which is what it looks like.
#:
#: THE BOOK CEILING IS A MEMORY CEILING and is blind to time. A build that fits in memory and takes
#: a week is inside this ceiling, and nothing here would say so.
REDUCES_OVER = (
    declare(
        "the share of the stock holding an EPC",
        kind="coverage",
        of=("property_type", "build_era", "epc_band", "region"),
        reduces_over=("national_stock",),
        derived_from={"national_stock": ("property_type", "build_era", "epc_band", "region")},
        joint=True,
    ),
    declare(
        "the most accounts the settlement path can hold",
        kind="ceiling",
        of=("settlement_working_set_bytes_per_account", "serialisation_bytes_per_account",
            "host_memory_mb", "wall_clock_seconds"),
        reduces_over=("bytes_per_account", "host_memory_mb"),
        derived_from={"bytes_per_account": ("settlement_working_set_bytes_per_account",
                                            "serialisation_bytes_per_account")},
        blind_to=("wall_clock_seconds",),
        joint=True,
    ),
)

# UNANCHORED (R10): no published stock-wide bedroom marginal was found. Bedrooms
# scale floor area and hence the LEVEL of every heat-loss coefficient here.
_BEDROOM_WEIGHTS_BY_PROPERTY_TYPE: dict[PropertyType, dict[int, float]] = {
    PropertyType.FLAT: {1: 0.35, 2: 0.50, 3: 0.15},
    PropertyType.TERRACED: {2: 0.40, 3: 0.45, 4: 0.15},
    PropertyType.SEMI_DETACHED: {2: 0.20, 3: 0.60, 4: 0.20},
    PropertyType.DETACHED: {3: 0.35, 4: 0.45, 5: 0.20},
}


# ---------------------------------------------------------------------------
# Substream construction (C-S2). See SP2_2_rng_substream_primitive.
# ---------------------------------------------------------------------------
def _substream(base_seed: int, salt: str) -> random.Random:
    key = f"{STREAM_NAME}:{salt}:{base_seed}".encode("utf-8")
    return random.Random(int.from_bytes(hashlib.sha256(key).digest()[:8], "big"))


def _weighted_choice(rng: random.Random, weights: Mapping):
    """Deterministic weighted categorical draw. RAISES on a non-positive total —
    a draw from an empty distribution must fail, never silently return the last
    key (R15 fail-open)."""
    keys = list(weights.keys())
    total = sum(weights[k] for k in keys)
    if total <= 0.0 or not keys:
        raise ValueError(f"cannot draw from a distribution with total weight {total}")
    x = rng.random() * total
    running = 0.0
    for key in keys:
        running += weights[key]
        if x <= running:
            return key
    return keys[-1]


# ---------------------------------------------------------------------------
# The joint: seed, then rake.
# ---------------------------------------------------------------------------
Cell = tuple[PropertyType, BuildEra, str]


def seed_joint() -> dict[Cell, float]:
    """The independent product times the two directional tilts. NOT the joint the
    population is drawn from — `raked_joint()` is."""
    joint: dict[Cell, float] = {}
    for ptype, p_share in PUBLISHED_PROPERTY_TYPE_SHARE.items():
        for era, e_share in PUBLISHED_BUILD_ERA_SHARE.items():
            for band in EPC_BANDS:
                joint[(ptype, era, band)] = (
                    p_share
                    * e_share
                    * PUBLISHED_EPC_BAND_SHARE[band]
                    * _EPC_TILT_BY_ERA[era][band]
                    * _EPC_TILT_BY_PROPERTY_TYPE[ptype][band]
                )
    return joint


def independent_joint() -> dict[Cell, float]:
    """The tilt-free product of the three published marginals — the null the
    vacuity guard compares against, so 'the tilt did nothing' is detectable."""
    return {
        (ptype, era, band): p * e * PUBLISHED_EPC_BAND_SHARE[band]
        for ptype, p in PUBLISHED_PROPERTY_TYPE_SHARE.items()
        for era, e in PUBLISHED_BUILD_ERA_SHARE.items()
        for band in EPC_BANDS
    }


def _marginal(joint: Mapping[Cell, float], axis: int) -> dict:
    out: dict = {}
    for cell, weight in joint.items():
        out[cell[axis]] = out.get(cell[axis], 0.0) + weight
    return out


# Published percentages are ROUNDED and do not always sum to 100: EHS AT1_2's EPC
# bands sum to 100.1%. Three mutually inconsistent margins have no joint that fits
# all three, and IPF then cycles forever instead of converging — which is exactly
# what happened here on first run, at a residual of 2.9e-4, i.e. the rounding.
# Rescaling each margin to sum to 1 is the standard handling and is done EXPLICITLY,
# with a bound: anything further out than publication rounding is a wrong number
# rather than a rounded one, and RAISES instead of being quietly normalised away.
MAX_PUBLISHED_ROUNDING_SLACK = 0.005


def _normalised_target(target: Mapping, *, axis: int) -> dict:
    total = sum(target.values())
    if abs(total - 1.0) > MAX_PUBLISHED_ROUNDING_SLACK:
        raise ValueError(
            f"published marginal on axis {axis} sums to {total:.4f}, which is further "
            f"from 1 than publication rounding ({MAX_PUBLISHED_ROUNDING_SLACK}) — that is "
            "a wrong share, not a rounded one"
        )
    return {k: v / total for k, v in target.items()}


def rake(
    joint: Mapping[Cell, float],
    targets: Sequence[Mapping],
    *,
    axes: Sequence[int] | None = None,
    tolerance: float = 1e-9,
    max_iterations: int = 200,
) -> dict[Cell, float]:
    """Iterative proportional fitting of `joint` onto the 1-D `targets`.

    `axes` (default None) names WHICH tuple positions the targets apply to. None keeps the
    original positional behaviour — target `i` rakes axis `i` — so every caller that predates
    this parameter is byte-identical. It exists because the NEED-fitted stock joint is keyed on
    EIGHT attributes and only three of them have a published GB marginal to rake onto; the
    alternative was a second IPF implementation, and a second implementation of a converging
    numerical loop is how two answers to one question get published.

    RAISES if it has not converged inside `max_iterations`. A non-converged fit
    that returned quietly would hand back a joint whose marginals are not the
    published ones while every caller believed they were — fail-open, and the
    exact shape R15 names.
    """
    if axes is None:
        axes = tuple(range(len(targets)))
    if len(axes) != len(targets):
        raise ValueError(f"{len(targets)} target(s) for {len(axes)} axis/axes — one each")
    targets = tuple(_normalised_target(t, axis=a) for a, t in zip(axes, targets))
    plan = tuple(zip(axes, targets))
    current = {cell: float(w) for cell, w in joint.items()}
    worst = float("inf")
    for _ in range(max_iterations):
        for axis, target in plan:
            observed = _marginal(current, axis)
            for cell in current:
                key = cell[axis]
                have = observed.get(key, 0.0)
                if have <= 0.0:
                    continue
                current[cell] *= target.get(key, 0.0) / have
        # Measured AFTER the full sweep, across EVERY axis. Measuring an axis
        # just before its own rescaling reports the error the previous axis left,
        # which flatters the fit and would let a non-converged joint through.
        # OVER `plan`, NOT over `enumerate(targets)`. With an explicit `axes` the two disagree,
        # and the enumerate version would measure convergence on axes 0..n while the rescaling
        # happened on the selected ones -- reporting a converged fit for axes nobody raked. The
        # docstring's whole promise is that a non-converged joint RAISES; a check pointed at the
        # wrong axis is that promise silently withdrawn.
        worst = max(
            max(abs(_marginal(current, axis).get(k, 0.0) - target.get(k, 0.0)) for k in target)
            for axis, target in plan
        )
        if worst < tolerance:
            return current
    raise RuntimeError(
        f"raking did not converge in {max_iterations} iterations (worst marginal "
        f"error {worst:.3e}); the fitted joint would not carry the published marginals"
    )


def raked_joint() -> dict[Cell, float]:
    """The distribution premises are actually drawn from."""
    return rake(
        seed_joint(),
        (
            PUBLISHED_PROPERTY_TYPE_SHARE,
            PUBLISHED_BUILD_ERA_SHARE,
            {b: PUBLISHED_EPC_BAND_SHARE[b] for b in EPC_BANDS},
        ),
    )


# ---------------------------------------------------------------------------
# THE FITTED STOCK JOINT — measured co-occurrence, published margins (2026-09-10)
# ---------------------------------------------------------------------------
# Director console, 2026-09-10: *"the population the world runs on should be the one the sampler
# chooses, weighted."*
#
# WHAT IS WIRED HERE AND WHAT IS DELIBERATELY NOT. Two separable things sit in
# `tools/demand_vector_coverage`: a GENERATOR (a joint fitted to NEED, so combinations appear at
# the rate they co-occur) and a CHOOSER (`choose_for_difference` + `fit_weights`, a space-filling
# weighted design). Only the generator is wired in.
#
# The chooser was MEASURED against random draws first, worst KS over the six demand axes, 20,000
# points: 1.68x better at N=40, 1.31x at N=400, and **1.04x at N=4,400** -- the size the world's
# stock actually is. Its value is compression, and at 4,400 draws there is nothing to compress.
# Wiring it into the stock would be machinery that moves no number, and there is a class register
# for that. It is left where it earns something: small-N problems, of which the settlement sample
# (91 of 500) is one.
#
# WHAT THE GENERATOR BUYS, MEASURED RATHER THAN ASSERTED. `draw_premise` takes (type, era, EPC)
# from a 144-cell joint and then draws heating and bedrooms INDEPENDENTLY, sets insulation by a
# lookup on the EPC letter -- six distinct values in the whole country -- and hardcodes
# `has_solar=False` on every home. The fitted joint carries 1,292 combinations that were actually
# observed together, including the loft, cavity and PV flags this world had no field for. Drawing
# whole rows is what stops a sample manufacturing dwellings the evidence never shows.
#
# THE NUMBER, at 4,400 homes with weather held constant: the mean REMAINING insulation ceiling
# rises from 41.5 W/K to 61.4 W/K (+48%), and the tenth percentile from 0.0 to 2.0. The old model
# said a tenth of the country had NOTHING left to insulate, because an A/B rating mapped to FULL
# insulation by construction. That is the mission's own quantity -- what a household could still
# be sold -- and it was understated by a third.
# CORRECTION (2026-11-11, worker, W2_21): that +48% is overstated. NEED's LI_FLAG/CWI_FLAG mean
# "installed UNDER A GOVERNMENT SCHEME from 2000" (DESNZ metadata), so a home with no flag is read
# as POOR: 72% of fitted-joint homes, against HEE's 67% of lofts >=125 mm and 71% of cavities filled.
# See docs/market_research/need_insulation_flags_count_scheme_installs_not_insulated_homes_2026-11-11.md.
#
# AND WHAT IT DOES NOT BUY, stated because a change that moved no number is worth knowing about:
# the SPREAD is comparable (cv 0.73 -> 0.74 on fabric W/K), the company's net margin moves -0.37%,
# and the book is identical to the account -- 582 commercial, 173 settled, 91 of 500 wins settled,
# 409 refused, in both arms. The acquisition funnel and the settlement budget are insensitive to
# what the dwellings are. Under R13 a baseline fidelity change that leaves the score alone is the
# cleanest evidence available that it was not tuned against the score.
#
# R13, EXPLICITLY. This is a BASELINE change and its justification is fidelity alone: measured
# co-occurrence beats an independent product, and floor area is the dominant term in heat loss and
# was absent. The effect on company P&L was PRE-REGISTERED as unknown in sign before this was
# written (`docs/staging/records/SEAT_PREREGISTRATION_WHAT_WIRING_THE_GENERATOR_INTO_THE_WORLDS_
# STOCK_MOVES_2026-09-10.md`) and nothing here may be adjusted in response to it.

#: NEED's fitted joint is keyed on eight attributes; these three have a published GB marginal.
_FITTED_PROPERTY_TYPE_AXIS = 0
_FITTED_AGE_BAND_AXIS = 1
_FITTED_EPC_AXIS = 3

#: NEED's EPC classes against this project's bands. `F/G` is one NEED class and two bands here.
_NEED_EPC_TO_BANDS: dict[str, tuple[str, ...]] = {
    "A/B": ("AB",), "C": ("C",), "D": ("D",), "E": ("E",), "F/G": ("F", "G"),
}
NEED_UNRATED = "No EPC"


def published_age_band_share() -> dict[str, float]:
    """This world's published SIX-era marginal, projected onto NEED's FOUR age bands.

    `P(band) = sum_era P(era) * P(band | era)`, where the conditional is
    `need_stock_joint.era_band_weights()` — the share of each era's YEARS that fall inside each
    NEED band, which is arithmetic on two published sets of boundaries and needs no opinion about
    where a 1919-1944 house "really" belongs.

    THIS IS THE RAKING TARGET, and `era_posterior_by_band` is its exact inverse: raking the joint
    to this marginal and then splitting each band by that posterior reproduces the published era
    shares to 0.0 — verified, not assumed, by `test_the_published_era_marginal_survives_the_round_trip`.
    """
    from tools import need_stock_joint as need

    weights = need.era_band_weights()
    out: dict[str, float] = {}
    for era, share in PUBLISHED_BUILD_ERA_SHARE.items():
        for band, inside in weights[era.name].items():
            out[band] = out.get(band, 0.0) + share * inside
    total = sum(out.values())
    return {band: value / total for band, value in out.items()}


def era_posterior_by_band() -> dict[str, dict[BuildEra, float]]:
    """`P(era | NEED age band)` — Bayes on the published era marginal.

    NEED's four bands are coarser than this world's six eras, so a case drawn from the fitted
    joint knows its band and not its era. `demand_case_coverage.AGE_TO_ERA` maps each band to ONE
    representative era, which is right for computing a fabric vector and WRONG here: it would
    erase `ERA_1919_1944` and `ERA_1965_1980` from the country entirely and move the published era
    marginal by fifteen points. Same table, different subject.
    """
    from tools import need_stock_joint as need

    weights = need.era_band_weights()
    columns: dict[str, dict[BuildEra, float]] = {}
    for era, share in PUBLISHED_BUILD_ERA_SHARE.items():
        for band, inside in weights[era.name].items():
            columns.setdefault(band, {})[era] = share * inside
    return {band: {era: v / sum(col.values()) for era, v in col.items()}
            for band, col in columns.items()}


def _published_need_epc_share() -> dict[str, float]:
    """The published EPC band shares collapsed onto NEED's five RATED classes."""
    return {need_class: sum(PUBLISHED_EPC_BAND_SHARE[b] for b in bands)
            for need_class, bands in _NEED_EPC_TO_BANDS.items()}


@functools.lru_cache(maxsize=1)
def fitted_stock_joint() -> dict[tuple, float]:
    """NEED's measured co-occurrence, raked onto this world's published marginals.

    Evidence supplies the STRUCTURE (which combinations occur together, and how often relative to
    each other); the published record supplies the MARGINS. That split is the canon's own —
    *"NEED — and any comparable survey — is EVIDENCE, NOT POPULATION"* — and it is the same move
    `stock_joint_generator.raked_joint` already makes to put an England-and-Wales-fitted joint onto
    Scotland's published type shares.

    THE UNRATED 30.2% ARE DROPPED BEFORE RAKING, and that is an INHERITED decision rather than a
    new one: `tools/need_stock_joint` established it for this same joint and recorded its residual
    in full — a biased marginal composition washes out in the rake, and what would not wash out is
    a home's EPC being systematically better or worse than an unrated home of the SAME type and
    age, which NEED cannot answer because an unrated home has no rating. Dropping them here is not
    a claim that unrated homes do not exist: this world already models EPC ABSENCE separately and
    correctly, as `epc_lodged=None` on the register, which is what "no EPC" is a fact about.
    """
    from tools import stock_joint_generator as gen

    # A NEW PRECONDITION ON THE WHOLE WORLD, named here rather than surfacing as a
    # FileNotFoundError three frames down. `raked_joint()` needs only published constants, so
    # before this the world was buildable from the repository alone; the fitted joint is measured
    # from DESNZ NEED, which lives in `~/.cache/synthetic-enterprise/` and is NOT in the tree.
    # On a machine without it, `year_premise_stock` now cannot draw a home at all.
    #
    # REFUSING IS THE RIGHT ANSWER AND A FALLBACK IS NOT. Quietly dropping back to the published
    # joint would give a second population that no figure carries a marker for, and "which world
    # produced this number" would be unanswerable after the fact -- the two-worlds defect, bought
    # for the sake of not seeing an error. A refusal costs one message and names its own remedy.
    try:
        fitted = gen.fit_joint()
    except FileNotFoundError as exc:
        from tools import need_stock_joint as need
        raise RuntimeError(
            f"the world's premise stock is drawn from the NEED-fitted joint and {need.NEED_CSV} "
            "is not on this machine, so no home can be drawn. This file is OUTSIDE the repository "
            "by design (it is survey microdata) and a checkout does not carry it. Fetch it, or set "
            "`net_new_acquisition.STOCK_FROM_FITTED_JOINT = False` to draw from the published "
            "joint instead -- and if you do, say so beside any figure the run produces, because "
            "that is a different population and nothing in the output distinguishes them."
        ) from exc

    rated = {key: count for key, count in fitted.items()
             if key[_FITTED_EPC_AXIS] != NEED_UNRATED}
    if not rated:
        raise RuntimeError(
            "the NEED-fitted joint carried no rated dwelling, so there is nothing to rake onto the "
            "published EPC marginal. Refusing rather than returning the unrated joint, which would "
            "be a population whose EPC axis means the opposite of what every caller reads it as.")
    return rake(
        rated,
        (
            {t.name: s for t, s in PUBLISHED_PROPERTY_TYPE_SHARE.items()},
            published_age_band_share(),
            _published_need_epc_share(),
        ),
        axes=(_FITTED_PROPERTY_TYPE_AXIS, _FITTED_AGE_BAND_AXIS, _FITTED_EPC_AXIS),
    )


def conditional_share_in_bands(
    joint: Mapping[Cell, float],
    *,
    eras: Iterable[BuildEra],
    bands: Iterable[str],
) -> float:
    """P(band in `bands` | era in `eras`) under `joint` — the ORACLE statistic.

    RAISES on an empty conditioning set: a conditional over no mass is not 1.0
    and must not be reported as a pass (population vacuity guard).
    """
    era_set, band_set = set(eras), set(bands)
    denominator = sum(w for (_, era, _), w in joint.items() if era in era_set)
    if denominator <= 0.0:
        raise ValueError("no mass in the conditioning set — the conditional is undefined")
    numerator = sum(
        w for (_, era, band), w in joint.items() if era in era_set and band in band_set
    )
    return numerator / denominator


# ---------------------------------------------------------------------------
# The draw
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class DrawnPremise:
    """One premise plus the two OBSERVATION-side facts a supplier would hold
    about it: how often its meter is read, and whether the register has a
    certificate for it (and how old)."""

    premise_id: str
    household: Household
    epc_band: str
    meter_cadence_days: int
    epc_lodged: dt.date | None

    @property
    def commodity(self) -> str:
        """The fuel account this home can hold beyond electricity: "gas" only where a gas burner
        sits on a mains supply. A drawn supply of False is never gas, whatever burns; a supply of
        None (the sibling draw and the authored homes carry none) falls back to the burner."""
        if self.household.has_mains_gas_supply is False:
            return "electricity"
        return "gas" if self.household.heating_system in _GAS_SYSTEMS else "electricity"


def _boiler_age_for(era: BuildEra, heating: HeatingSystem) -> BoilerAge:
    if heating not in _GAS_SYSTEMS:
        return BoilerAge.NA
    return {
        BuildEra.PRE_1919: BoilerAge.OLD,
        BuildEra.ERA_1919_1944: BoilerAge.OLD,
        BuildEra.ERA_1945_1964: BoilerAge.MID,
        BuildEra.ERA_1965_1980: BoilerAge.MID,
        BuildEra.ERA_1981_2000: BoilerAge.NEW,
        BuildEra.POST_2000: BoilerAge.NEW,
    }[era]


def _draw_meter_cadence(premise_id: str, *, base_seed: int, as_of: dt.date) -> int:
    """How often the supplier actually reads this premise's register.

    OBSERVATION-side only: nothing here reaches the trace, so cadence cannot
    confound the truth it is used to estimate.
    """
    smart = smart_read_share(as_of.year)
    roll = _substream(base_seed, f"{premise_id}:cadence").random()
    if roll < smart:
        return DAILY_CADENCE_DAYS
    if roll < smart + (1.0 - smart) * _MONTHLY_SHARE_OF_TRADITIONAL:
        return MONTHLY_CADENCE_DAYS
    return QUARTERLY_CADENCE_DAYS


def _draw_epc_lodgement(premise_id: str, *, base_seed: int, as_of: dt.date) -> dt.date | None:
    """The register's VALID certificate for this premise, or `None` where it has none.

    ONE draw -- the years since the premise's last lodgement-triggering event -- decides both
    whether a certificate exists and how old it is (see `EPC_TRANSACTION_HAZARD_PER_YEAR`).
    The age does not depend on `as_of`, so the same home's certificate moves with the calendar;
    only the register's opening date (`EPC_REGISTER_OPENS`) can cut it off early.
    """
    rng = _substream(base_seed, f"{premise_id}:epc")
    years = -math.log(1.0 - rng.random()) / EPC_TRANSACTION_HAZARD_PER_YEAR
    days = max(1, int(years * 365.25))
    if years >= EPC_VALIDITY_YEARS:
        return None
    lodged = as_of - dt.timedelta(days=days)
    if lodged < EPC_REGISTER_OPENS:
        return None
    return lodged


# AN OLD CERTIFICATE DESCRIBES THE HOME BEFORE ITS UPGRADES (advisor finding §2a, director ruling
# 2026-08-09: "the older a certificate is, the more wrong it is -- not merely the more uncertain").
# Direction SUPPORTED, magnitude a STATED BELIEF WITH A RANGE, both from
# docs/market_research/epc_certificate_staleness_and_coverage_by_tenure_2026-11-18.md:
#   * certificates are never refreshed after an improvement (MHCLG annual EPC release 2026 s.6), and
#     the stock's fabric improves in every tenure (EHS 2024-25 ch.2), so an old certificate is
#     PESSIMISTIC -- it records a worse home than the one that exists;
#   * the rate: EHS 2014-2024, loft 200mm+ 39% -> 42% and wall insulation 48% -> 54% of stock, i.e.
#     0.6-0.9 percentage points of stock gaining a fabric measure a year (wall alone .. both, no
#     overlap). The upper end is taken (F11: erring against our own thesis -- a more pessimistic
#     register makes the company worse). It is a STOCK rate applied to the homes that can have
#     improved (today FULL or PARTIAL), which under-states the per-eligible-home hazard; also erring
#     no further than the source.
# GAP, declared: no source cuts certificate error by years since lodgement (GAP-1); the RdSAP 9.94
# (2018) method step has the same sign but no published size (GAP-3) and is NOT modelled; assessor
# noise (Crawley et al. 2019, rating-dependent, symmetric) is a separate channel and NOT modelled; the
# EPC letter band is not moved (an unrecorded upgrade moves fabric; whether it crosses a band is GAP).
EPC_UNRECORDED_UPGRADE_HAZARD_PER_YEAR = 0.009
# The band the belief above states, wall alone .. both, from the EHS rates in
# docs/market_research/epc_certificate_staleness_and_coverage_by_tenure_2026-11-18.md. No caller
# sweeps it yet: the run draws at the upper end, 0.009.
EPC_UNRECORDED_UPGRADE_HAZARD_RANGE = (0.006, 0.009)
_ONE_STEP_WORSE = {InsulationLevel.FULL: InsulationLevel.PARTIAL,
                   InsulationLevel.PARTIAL: InsulationLevel.POOR}


def register_insulation(
    premise_id: str, insulation: InsulationLevel, lodged: dt.date, as_of: dt.date,
    *, hazard_per_year: float = EPC_UNRECORDED_UPGRADE_HAZARD_PER_YEAR,
) -> InsulationLevel:
    """The fabric the register's certificate RECORDS for a home whose fabric today is `insulation`.

    One step worse than today where the home was upgraded after lodgement and the certificate never
    learned of it; probability `1 - exp(-hazard x age)`, so it grows with the same clock that decides
    absence and age (`_draw_epc_lodgement`) -- one cause, not a third knob. A POOR or NA home cannot
    have been worse, so it is recorded as it is.

    Keyed on the premise AND its lodgement date: the date is itself drawn from the population's
    base seed, so a different population redraws this too, while the same certificate always says
    the same thing.
    """
    worse = _ONE_STEP_WORSE.get(insulation)
    if worse is None:
        return insulation
    age_years = max(0.0, (as_of - lodged).days / 365.25)
    upgraded_since = 1.0 - math.exp(-hazard_per_year * age_years)
    roll = _substream(0, f"{premise_id}:{lodged.isoformat()}:unrecorded-upgrade").random()
    return worse if roll < upgraded_since else insulation


def draw_premise(
    premise_id: str,
    *,
    base_seed: int,
    as_of: dt.date,
    joint: Mapping[Cell, float] | None = None,
    meter_first: bool = False,
) -> DrawnPremise:
    """Draw ONE premise. Keyed on `premise_id`, so it is identical whatever else
    is in the population (C-S2) and whatever order the population is built in.

    `meter_first=True` is the BOOK's home (an account's own dwelling, `population_draw.
    _draw_dwelling`): gas meter drawn first, heating given it. False keeps the harness panel
    (`draw_premise_population`) on its pinned draw until it is re-keyed -- a GAP, handed on."""
    fitted = joint if joint is not None else raked_joint()
    ptype, era, band = _weighted_choice(
        _substream(base_seed, f"{premise_id}:cell"), fitted
    )
    # THE METER FIRST, THEN WHAT BURNS (director steer 2026-10-17), the order the stock path has
    # kept since W2_20. Heating used to come from `published_heating_weights()`, which drops oil,
    # communal and solid fuel and so made 90.7% of these homes gas; the drawn founders came out
    # 93% gas homes against EHS's 86.0% metered. A home's gas account follows its meter.
    has_supply = None
    heating_weights = published_heating_weights()
    if meter_first:
        has_supply = (
            _substream(base_seed, f"{premise_id}:gas_meter").random()
            < gas_meter_share_given_type(ptype)
        )
        heating_weights = heating_weights_given_supply(has_supply)
    heating = _weighted_choice(_substream(base_seed, f"{premise_id}:heating"), heating_weights)
    bedrooms = _weighted_choice(
        _substream(base_seed, f"{premise_id}:bedrooms"),
        _BEDROOM_WEIGHTS_BY_PROPERTY_TYPE[ptype],
    )
    cadence = _draw_meter_cadence(premise_id, base_seed=base_seed, as_of=as_of)
    lodged = _draw_epc_lodgement(premise_id, base_seed=base_seed, as_of=as_of)

    letter = _BAND_TO_LETTER[band]
    insulation = _EPC_TO_INSULATION[letter]
    household = Household(
        customer_id=premise_id,
        property_type=ptype,
        build_era=era,
        epc_rating=letter,
        bedrooms=bedrooms,
        heating_system=heating,
        boiler_age=_boiler_age_for(era, heating),
        has_mains_gas_supply=has_supply,
        has_solar=False,
        solar_kwp=0.0,
        solar_install_year=None,
        has_battery=False,
        battery_kwh=0.0,
        has_ev=False,
        ev_charger_kw=0.0,
        has_smart_meter=cadence == DAILY_CADENCE_DAYS,
        smart_meter_install_year=as_of.year - 2 if cadence == DAILY_CADENCE_DAYS else None,
        insulation=insulation,
        has_driveway=ptype in (PropertyType.DETACHED, PropertyType.SEMI_DETACHED),
        roof_aspect="na" if ptype == PropertyType.FLAT else "east_west",
    )
    return DrawnPremise(
        premise_id=premise_id,
        household=household,
        epc_band=band,
        meter_cadence_days=cadence,
        epc_lodged=lodged,
    )


#: A domestic PV system's size, INHERITED from `household.from_customer` rather than sourced here.
#: NEED's `PV_FLAG` says a panel exists and carries neither a capacity nor a date, so a drawn home
#: takes this world's existing figure for "a domestic PV system" and `solar_install_year=None` --
#: the world knows the panel is there, not when it went up, and a plausible year would be a fact
#: nobody measured. Named as inherited so the next reader does not read it as a second source.
INHERITED_DOMESTIC_PV_KWP = 3.8


def _band_from_need_epc(need_class: str, rng: random.Random) -> str:
    """One of this world's EPC bands from one of NEED's five rated classes.

    Only `F/G` needs a draw: it is one NEED class and two bands here, split on the published
    shares (F 2.1%, G 0.5%) rather than on a guess about which half it is.
    """
    bands = _NEED_EPC_TO_BANDS[need_class]
    if len(bands) == 1:
        return bands[0]
    return _weighted_choice(rng, {b: PUBLISHED_EPC_BAND_SHARE[b] for b in bands})


#: Walls insulated and all dwellings, THOUSANDS, by dwelling age. EHS 2023-24 Climate Resilient
#: Homes fact sheet, Annex Table 2 (MHCLG), England 2023: insulated = "cavity with insulation" +
#: "solid with insulation"; "other" walls count as not insulated. EHS counts a post-1995 cavity as
#: insulated (RdSAP's in-built assumption). Note:
#: docs/market_research/wall_insulation_by_dwelling_age_ehs_2023_2026-11-13.md.
EHS_WALLS_INSULATED_000S: dict[str, tuple[int, int]] = {
    "pre_1945": (1509 + 417, 8896),
    "1945_2012": (9641 + 364, 14723),
    "post_2012": (1499 + 87, 1778),
}
#: Which EHS column each era reads. POST_2000 reads post-2012, a SIMPLIFICATION: its 2001-12 homes
#: sit in EHS's 1945-2012 column, but Part L and RdSAP's post-1995 rule make them insulated, so the
#: post-2012 rate is the closer one. The error runs one way: the 1945-2000 eras inherit a column
#: that includes 2001-12 homes, so they read slightly MORE insulated than they are, which shrinks
#: what is left to sell (against our own thesis, the safe side, F11).
EHS_WALL_GROUP_OF_ERA: dict[BuildEra, str] = {
    BuildEra.PRE_1919: "pre_1945",
    BuildEra.ERA_1919_1944: "pre_1945",
    BuildEra.ERA_1945_1964: "1945_2012",
    BuildEra.ERA_1965_1980: "1945_2012",
    BuildEra.ERA_1981_2000: "1945_2012",
    BuildEra.POST_2000: "post_2012",
}
#: Lofts insulated to >=125 mm, 67% of 26.3m lofts. DESNZ Household Energy Efficiency statistics
#: (HEE), Dec 2025; docs/market_research/heat_pumps_and_fabric_measures_2026-10-25.md. Applied to
#: every home alike: which flats have a loft of their own is a GAP (see the wall note).
HEE_LOFT_INSULATED_SHARE = 0.67


@functools.lru_cache(maxsize=1)
def insulation_presence_rates() -> dict:
    """P(measure present | no scheme flag), so flagged + drawn reproduces the published coverage.

    q = (P_pub - P_flag) / (1 - P_flag), with P_flag measured on the fitted joint itself (walls per
    EHS age group, through the era posterior; lofts over the whole stock). REFUSES a group whose
    flags already exceed the published share: q < 0 would mean the two sources disagree, and a
    clamp at zero would hide it.
    """
    fitted = fitted_stock_joint()
    posterior = era_posterior_by_band()
    weight: dict[str, float] = {}
    flagged: dict[str, float] = {}
    loft_flagged = total = 0.0
    for (_pt, age_band, _area, _epc, loft, cavity, _pv, _fuel), w in fitted.items():
        total += w
        loft_flagged += w * (loft == "1")
        for era, p in posterior[age_band].items():
            group = EHS_WALL_GROUP_OF_ERA[era]
            weight[group] = weight.get(group, 0.0) + w * p
            flagged[group] = flagged.get(group, 0.0) + w * p * (cavity == "1")

    def q(published: float, p_flag: float, what: str) -> float:
        if p_flag > published:
            raise ValueError(f"{what}: scheme flags {p_flag:.3f} exceed published {published:.3f}")
        return (published - p_flag) / (1.0 - p_flag)

    walls = {g: q(ins / allk, flagged[g] / weight[g], f"walls {g}")
             for g, (ins, allk) in EHS_WALLS_INSULATED_000S.items()}
    return {"loft": q(HEE_LOFT_INSULATED_SHARE, loft_flagged / total, "loft"), "wall": walls}


def draw_premise_from_joint(
    premise_id: str,
    *,
    base_seed: int,
    as_of: dt.date,
    fitted: Mapping[tuple, float] | None = None,
) -> DrawnPremise:
    """Draw ONE premise as a whole ROW of the NEED-fitted joint, raked onto published margins.

    The sibling of `draw_premise`, and the difference is what a single draw decides. There, three
    attributes come from a joint and everything else is an independent draw or a constant; here
    eight attributes arrive together, in a combination the evidence actually contains, and the
    dwelling gains the floor area, loft, cavity and PV facts this world had no field for.

    KEYED ON `premise_id` exactly as its sibling is, so a premise is identical whatever else is in
    the population and whatever order it was built in (C-S2). Every draw takes its own substream,
    including the ones that are new here — sharing a stream would make a home's EPC depend on
    whether it happened to have solar.

    WHAT IS STILL DRAWN INDEPENDENTLY, named rather than left to be discovered:

      * Nothing about heating, since 2026-10-07. `has_mains_gas_supply` comes from NEED's meter
        flag, and `heating_system` is drawn GIVEN it from EHS AT3.5 (`heating_weights_given_supply`).
        Until then heating was drawn independently, and 15.3% of homes had a gas boiler and no gas
        meter.
      * `meter_cadence_days` and `epc_lodged`, which are OBSERVATION-side and belong to the
        supplier's register, not to the dwelling. NEED's 30.2% unrated rows are a fact about that
        register too, which is why they are dropped from the joint rather than mapped to a band.

    `bedrooms` is now DERIVED FROM FLOOR AREA rather than drawn from the property type alone,
    using the same conversion `demand_vector_coverage._fabric_for` already applies to a NEED row.
    That is the right direction of derivation: area is the physical quantity the heat loss is
    computed from, and bedrooms is the thing an estate agent counts.
    """
    from tools.dwelling_size_joint import bedrooms_given_dwelling

    fitted = fitted_stock_joint() if fitted is None else fitted
    cell = _weighted_choice(_substream(base_seed, f"{premise_id}:joint-cell"), fitted)
    ptype_name, age_band, area_band, need_epc, loft, cavity, pv, fuel = cell

    ptype = PropertyType[ptype_name]
    era = _weighted_choice(
        _substream(base_seed, f"{premise_id}:era-in-band"), era_posterior_by_band()[age_band]
    )
    band = _band_from_need_epc(need_epc, _substream(base_seed, f"{premise_id}:epc-in-class"))
    # SUPPLY FIRST, THEN WHAT BURNS (W2_20): a home with no gas meter has no mains-gas boiler.
    has_supply = fuel == "1"
    heating = _weighted_choice(
        _substream(base_seed, f"{premise_id}:heating"), heating_weights_given_supply(has_supply)
    )
    cadence = _draw_meter_cadence(premise_id, base_seed=base_seed, as_of=as_of)
    lodged = _draw_epc_lodgement(premise_id, base_seed=base_seed, as_of=as_of)

    has_loft = loft == "1"
    has_cavity = cavity == "1"
    has_solar = pv == "1"
    # A FLAG IS A SCHEME INSTALL, NOT INSULATION PRESENT (fixed 2026-11-13; it read 72% POOR). A
    # flagged measure is present; an unflagged one is present at the rate that makes the stock
    # reproduce the published coverage (`insulation_presence_rates`). The household's
    # `has_*_insulation` fields keep the flags' own meaning, the scheme record.
    rates = insulation_presence_rates()
    loft_present = has_loft or (
        _substream(base_seed, f"{premise_id}:loft-present").random() < rates["loft"])
    wall_present = has_cavity or (
        _substream(base_seed, f"{premise_id}:wall-present").random()
        < rates["wall"][EHS_WALL_GROUP_OF_ERA[era]])
    # The `_fabric_for` count rule, over measures PRESENT: both is FULL, one is PARTIAL, neither is
    # POOR. It replaces a lookup on the EPC letter, which gave the whole country six values.
    installed = int(loft_present) + int(wall_present)
    insulation = (InsulationLevel.FULL if installed == 2
                  else InsulationLevel.PARTIAL if installed == 1
                  else InsulationLevel.POOR)

    # BEDROOMS ARE DRAWN GIVEN THE DWELLING, from VOA's stock (2026-10-09). They were
    # `round(2 + (area - base) / 14)`, an unsourced inversion that made 24% of homes six-plus-bed
    # against VOA's 0.9%, and that fed the headcount. `tools.dwelling_size_joint` holds the
    # sources. The fabric does NOT read this draw: `fabric_physics.floor_area_m2` takes a joint
    # home's area from its band, so the heat loss is unchanged.
    bedrooms = _weighted_choice(
        _substream(base_seed, f"{premise_id}:bedrooms-given-dwelling"),
        bedrooms_given_dwelling()[(ptype_name, area_band)],
    )

    household = Household(
        customer_id=premise_id,
        property_type=ptype,
        build_era=era,
        epc_rating=_BAND_TO_LETTER[band],
        bedrooms=bedrooms,
        heating_system=heating,
        boiler_age=_boiler_age_for(era, heating),
        has_solar=has_solar,
        solar_kwp=INHERITED_DOMESTIC_PV_KWP if has_solar else 0.0,
        solar_install_year=None,
        has_battery=False,
        battery_kwh=0.0,
        has_ev=False,
        ev_charger_kw=0.0,
        has_smart_meter=cadence == DAILY_CADENCE_DAYS,
        smart_meter_install_year=as_of.year - 2 if cadence == DAILY_CADENCE_DAYS else None,
        insulation=insulation,
        has_driveway=ptype in (PropertyType.DETACHED, PropertyType.SEMI_DETACHED),
        roof_aspect="na" if ptype == PropertyType.FLAT else "east_west",
        floor_area_band=area_band,
        has_loft_insulation=has_loft,
        has_cavity_wall_insulation=has_cavity,
        has_mains_gas_supply=has_supply,
    )
    return DrawnPremise(
        premise_id=premise_id,
        household=household,
        epc_band=band,
        meter_cadence_days=cadence,
        epc_lodged=lodged,
    )


# --- The dwelling RECORD projection (B12) ----------------------------------
# `saas.property_model.build_properties()` builds the world's dwelling record for
# each resi electricity customer, and its contract is plain dicts in / plain dicts
# out ("no imports from sim/"), so a drawn premise reaches it through THIS
# projection rather than as a `DrawnPremise`. The vocabulary is the record's, which
# is the roster's -- the value set of `saas.property_model.
# PROPERTY_TYPE_BY_HOME_TYPE`, with `terraced` added because the four-home authored
# roster never had a terraced home and the published stock is 26% terraced.
#
# WHY THIS EXISTS AT ALL, stated so it is not mistaken for plumbing: before B12 a
# DRAWN home's dwelling record was `_derive_syn_property_fields()`, i.e. the
# SUPPLIER's own approximation of the home -- so the company's zero-knowledge modal
# guess ("D") scored 100% on the drawn cohort and 43% on the authored one, and the
# drawn cohort is the half that grows (WORKER_FINDING_THE_WORLDS_DWELLING_FOR_A_
# DRAWN_HOME_IS_THE_COMPANYS_OWN_ESTIMATE_2026-08-17). The world now draws the
# dwelling from the published EHS/ONS joint above, so the supplier's belief can be
# wrong, which is the point of the wall.
PROPERTY_TYPE_RECORD_NAME: dict[PropertyType, str] = {
    PropertyType.FLAT: "flat",
    PropertyType.TERRACED: "terraced",
    PropertyType.SEMI_DETACHED: "semi",
    PropertyType.DETACHED: "detached",
}


def dwelling_record(premise: DrawnPremise) -> dict:
    """The world's dwelling for ONE drawn home, in the property record's vocabulary.

    RAISES (never defaults) on a non-domestic property type: this draw is domestic
    and a commercial premise reaching here is a wiring defect, not a home to
    approximate.
    """
    household = premise.household
    if household.property_type not in PROPERTY_TYPE_RECORD_NAME:
        raise ValueError(
            f"{premise.premise_id}: {household.property_type} is not a domestic "
            "dwelling; the premise draw is domestic-only"
        )
    return {
        "property_type": PROPERTY_TYPE_RECORD_NAME[household.property_type],
        "epc_rating": household.epc_rating,
        "bedrooms": household.bedrooms,
        # The world's own heating, so the legacy demand shape does not have to guess it from
        # whether the home buys gas from us (`dwelling_records._heating_system`).
        "drawn_heating_system": household.heating_system.value,
    }


def draw_premise_population(
    n: int, *, base_seed: int, as_of: dt.date
) -> tuple[DrawnPremise, ...]:
    """Draw `n` premises. Growing `n` APPENDS — `P0007` never changes."""
    if n <= 0:
        raise ValueError(f"a population needs at least one premise, got {n}")
    fitted = raked_joint()
    return tuple(
        draw_premise(f"P{i:04d}", base_seed=base_seed, as_of=as_of, joint=fitted)
        for i in range(n)
    )


# ---------------------------------------------------------------------------
# The controls, as functions so the tool and the tests judge the SAME numbers.
# ---------------------------------------------------------------------------
def observed_shares(population: Sequence[DrawnPremise]) -> dict[str, dict]:
    """The three drawn marginals, plus the ORACLE conditional. Reported as
    fractions of the drawn population."""
    if not population:
        raise ValueError("cannot measure the shares of an empty population")
    n = float(len(population))
    types: dict[PropertyType, float] = {}
    eras: dict[BuildEra, float] = {}
    bands: dict[str, float] = {}
    for premise in population:
        types[premise.household.property_type] = types.get(premise.household.property_type, 0.0) + 1 / n
        eras[premise.household.build_era] = eras.get(premise.household.build_era, 0.0) + 1 / n
        bands[premise.epc_band] = bands.get(premise.epc_band, 0.0) + 1 / n
    old = [p for p in population if p.household.build_era in OLD_STOCK_ERAS]
    return {
        "property_type": types,
        "build_era": eras,
        "epc_band": bands,
        "old_stock_share_in_bands_d_to_g": (
            sum(1 for p in old if p.epc_band in BANDS_D_TO_G) / len(old) if old else None
        ),
        "old_stock_n": len(old),
    }


def published_marginal_recovery(population: Sequence[DrawnPremise]) -> dict[str, float]:
    """Worst absolute departure of each drawn marginal from its published target,
    in percentage points of the population. A DIAGNOSTIC (R12), not a target."""
    observed = observed_shares(population)
    return {
        "property_type": max(
            abs(observed["property_type"].get(k, 0.0) - v)
            for k, v in PUBLISHED_PROPERTY_TYPE_SHARE.items()
        ),
        "build_era": max(
            abs(observed["build_era"].get(k, 0.0) - v)
            for k, v in PUBLISHED_BUILD_ERA_SHARE.items()
        ),
        "epc_band": max(
            abs(observed["epc_band"].get(k, 0.0) - v)
            for k, v in PUBLISHED_EPC_BAND_SHARE.items()
        ),
    }


def distinct_cells(population: Sequence[DrawnPremise]) -> int:
    """How many distinct (property type, era, band) cells the population occupies.

    THE CLONE DETECTOR. This exists because the recorded blocker was a population
    of identical `suburban_semi` homes: a draw that silently degenerates to one
    cell would still produce a gap number, and that number would read as a
    population result.
    """
    return len({(p.household.property_type, p.household.build_era, p.epc_band) for p in population})


# ===========================================================================
# PB1 — the proposed population target, and what AO12 MEASURED it costs
# ===========================================================================
#
# PURPOSE. Deliverable 1 of DIRECTOR_RULING_POPULATION_AND_BOOK_GROWTH_2026-08-11:
# a proposed premise-population target with the AO12 probe's measured cost beside
# it. The ruling's own governor is the point — *"if the probe says the scale is
# unaffordable on current storage, that is the answer"* — so this module must be
# able to return NO.
#
# GUARANTEE. Every cost below is READ from AO12's report artefact. Nothing here
# re-derives a per-unit constant, and nothing asserts one as a literal. Change the
# report and these numbers change; delete the report and every function here
# REFUSES rather than falling back to a default (a fallback is the fail-open shape
# R15 names — an unavailable measurement is a FAILED measurement, not a cheap one).
#
# WHY IT LIVES HERE. `PROPOSED_PREMISE_POPULATION` is a PROPOSAL, not a raise.
# `draw_premise_population`'s callers are untouched and no live path reads it: the
# population a run actually draws is a CURRICULUM instrument and moving it is the
# director's act, never a build side effect (R13). This module proposes and prices;
# it does not spend.
#
# THE FINDING THIS ENCODES. The population and the BOOK have different price lists,
# and conflating them is the error the ruling's ordering invites. Drawing premises
# is cheap and MEASURED to fit. Settling customers is 3 orders of magnitude dearer
# per head and does NOT fit. So the world can grow now; the book cannot, and the
# thing that unblocks it is the storage work, not a bigger number here.

SCALE_PROBE_REPORT_PATH = (
    Path(__file__).resolve().parents[1] / "docs" / "observability" / "scale_probe_10k" / "report.json"
)

#: The proposal. Reasoning in `docs/design/PB1_POPULATION_TARGET_AND_ITS_PRICE.md`;
#: its price is not written here because it is read from the probe (see above).
PROPOSED_PREMISE_POPULATION = 100_000

# AO12's own three-valued vocabulary, reused rather than reinvented so a reader can
# put this file and `report.json` side by side.
MEASURED = "measured"
LOWER_BOUND = "lower_bound"
UNKNOWN = "unknown"

FITS = "FITS"
DOES_NOT_FIT = "DOES_NOT_FIT"
UNDECIDED = "UNDECIDED"


class ScaleProbeUnavailable(RuntimeError):
    """The price list could not be read. Raised instead of returning a default.

    An unavailable check is a FAILED check (R15, fail-silent). Every caller of the
    pricing functions is asking "can we afford this?", and the one answer that must
    never be produced by a missing file is "yes".
    """


@dataclass(frozen=True)
class StagePrice:
    """One stage's measured cost, transcribed from `report.json`.

    `peak_rss_bytes`, `wall_s` and `output_bytes` are the three figures the ruling
    asks to see beside the target, and they are stored exactly as the probe wrote
    them — `output_bytes` stays None where the stage produced no output rather than
    becoming a 0 that would read as "free".
    """

    stage: str
    status: str
    kind: str
    unit: str
    units_completed: int
    peak_rss_bytes: int | None
    baseline_rss_bytes: int | None
    wall_s: float | None
    output_bytes: int | None
    per_unit: Mapping[str, float]
    omissions: tuple[str, ...]

    @property
    def is_floor(self) -> bool:
        """A floor can only move UP, so it can never come back FITS."""
        return self.kind == LOWER_BOUND


def load_scale_probe_report(path: Path | None = None) -> dict:
    """Read AO12's report, or REFUSE. Never returns a partial or defaulted report."""
    report_path = Path(path) if path is not None else SCALE_PROBE_REPORT_PATH
    try:
        raw = report_path.read_text()
    except OSError as exc:
        raise ScaleProbeUnavailable(
            f"AO12 scale-probe report unreadable at {report_path}: {exc}. The population "
            "target cannot be priced without it, and an unpriced target is exactly what "
            "DIRECTOR_RULING_POPULATION_AND_BOOK_GROWTH_2026-08-11 forbids."
        ) from exc
    try:
        report = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ScaleProbeUnavailable(f"AO12 report at {report_path} is not valid JSON: {exc}") from exc
    if not isinstance(report, dict) or not report.get("stages"):
        raise ScaleProbeUnavailable(f"AO12 report at {report_path} carries no stages")
    return report


def stage_prices(report: Mapping) -> dict[str, StagePrice]:
    """Transcribe every stage, deciding MEASURED / LOWER_BOUND / UNKNOWN.

    The three-valued kind is the load-bearing part. A stage degrades to a floor when
    it did not complete, when it declared an omission, or when a per-unit cost came
    out at the instrument's resolution floor — all three mean "at least this much",
    and AO12's own §2.4 rule is that such a stage can never come back FITS.
    """
    prices: dict[str, StagePrice] = {}
    for stage in report.get("stages", []):
        name = stage.get("stage")
        if not name:
            continue
        omissions = tuple(
            o if isinstance(o, str) else str(o.get("what", o)) for o in (stage.get("unmeasured") or [])
        )
        per_unit = stage.get("per_unit") or {}
        projection = stage.get("projection") or {}
        status = stage.get("status") or UNKNOWN
        if not projection or stage.get("peak_rss_bytes") is None:
            kind = UNKNOWN
        elif status != MEASURED or omissions or (stage.get("below_resolution") or []):
            kind = LOWER_BOUND
        else:
            kind = MEASURED
        prices[name] = StagePrice(
            stage=name,
            status=status,
            kind=kind,
            unit=stage.get("unit") or "unit",
            units_completed=stage.get("units_completed") or 0,
            peak_rss_bytes=stage.get("peak_rss_bytes"),
            baseline_rss_bytes=stage.get("baseline_rss_bytes"),
            wall_s=stage.get("wall_s"),
            output_bytes=stage.get("output_bytes"),
            per_unit=dict(per_unit),
            omissions=omissions,
        )
    return prices


def _require(prices: Mapping[str, StagePrice], stage: str) -> StagePrice:
    price = prices.get(stage)
    if price is None:
        raise ScaleProbeUnavailable(
            f"AO12 report has no `{stage}` stage. A stage the probe never reached is an "
            "UNKNOWN cost, not a zero — refusing rather than pricing it at nothing."
        )
    if price.kind == UNKNOWN:
        raise ScaleProbeUnavailable(
            f"AO12 stage `{stage}` is UNKNOWN (status={price.status!r}): it produced no "
            "projection, so it has no price. Substituting 0 here is the fail-open shape "
            "this refusal exists to prevent."
        )
    return price


def projected_population_rss_bytes(n: int, prices: Mapping[str, StagePrice]) -> float:
    """What drawing `n` premises is projected to hold, by AO12's own method.

    The method is the report's, quoted from its `reading_note`: per-unit constants
    measured before the stage stopped, times the target size — plus the stage's
    baseline, which is why this is not simply `per_unit * n`.
    """
    price = _require(prices, "population_draw")
    per_unit = price.per_unit.get("rss_bytes")
    if per_unit is None:
        raise ScaleProbeUnavailable("population_draw has no per-unit RSS cost to project from")
    return float(price.baseline_rss_bytes or 0) + per_unit * n


def population_affordability(
    n: int = PROPOSED_PREMISE_POPULATION,
    *,
    report: Mapping | None = None,
    budget_bytes: float | None = None,
) -> dict:
    """COMPUTE — never judge — whether a population of `n` fits.

    Returns FITS only when the pricing stage is MEASURED and the projection sits
    under budget. A floor under budget is UNDECIDED, not FITS: the omitted work can
    only add.
    """
    report = load_scale_probe_report() if report is None else report
    prices = stage_prices(report)
    price = _require(prices, "population_draw")
    budget = float(budget_bytes if budget_bytes is not None else report["box"]["budgets"]["rss_bytes"])
    projected = projected_population_rss_bytes(n, prices)
    if projected >= budget:
        verdict = DOES_NOT_FIT
    elif price.is_floor:
        verdict = UNDECIDED
    else:
        verdict = FITS
    return {
        "n": n,
        "verdict": verdict,
        "projected_rss_bytes": projected,
        "budget_rss_bytes": budget,
        "pressure": projected / budget,
        "priced_by": price.stage,
        "kind": price.kind,
        "measured_peak_rss_bytes": price.peak_rss_bytes,
        "measured_wall_s": price.wall_s,
        "measured_output_bytes": price.output_bytes,
        "measured_units": price.units_completed,
        "omissions": price.omissions,
    }


def settlement_records_per_customer_year(report: Mapping) -> float:
    """Read the record count per customer-year out of the report's own target.

    Computed from the record rather than written down as 17,520, so a probe re-run
    at a different horizon moves this instead of silently disagreeing with it.

    WHICH RECORD POPULATION THIS IS, because the name does not say and a reader who
    assumes "the settled book" is wrong by a measured factor of 60 (2026-09-21).
    `tools/scale_probe_10k._stage_settlement_build` accumulates the raw output of
    `simulation.settlement.run_settlement` into one list, so this is the HALF-HOURLY
    rate: 17,520 records per customer-year, which is what an I&C account settles on.
    Two things make it the wrong ruler for the book this company actually runs:

    1. **I&C has been suspended since 2026-08-24.** The curriculum file says it in
       terms — *"I&C accounts settle half-hourly (17,520 records per customer-year)
       and households settle on a profile class"* — and `served` is `resi + SME`.
    2. **The retained book is folded to days before it is kept.** `run_phase2b`
       extends `all_records` at exactly one place (its line 3337) with
       `settlement_daily.fold_to_days(settled_this_term)`, one row per (customer,
       commodity, day); the per-period records are released at that line, and the
       file's own comment says so: *"`all_records` holds DAILY rows from here on"*.

    Use `retained_settlement_records_per_customer_year` for a bound on the settled
    book. This one bounds the scale probe's instrument and is correct for it.
    """
    customers = (report.get("target") or {}).get("customers")
    stage = next((s for s in report.get("stages", []) if s.get("stage") == "settlement_build"), None)
    if not customers or stage is None or not stage.get("target_units"):
        raise ScaleProbeUnavailable(
            "cannot read records-per-customer-year: the report lacks a settlement_build "
            "target or a customer count"
        )
    return float(stage["target_units"]) / float(customers)


def settled_book_ceiling(
    *, report: Mapping | None = None, years: int = 1, budget_bytes: float | None = None
) -> dict:
    """The UPPER BOUND on customers the settlement path can hold — the expensive half.

    Why the two stages are ADDED rather than maxed: in `tools/scale_probe_10k.py`
    the serialization stage takes its baseline AFTER `run_settlement` has returned,
    so its 411 B/record is measured while the settlement working set is still held.
    A single-process build-then-serialize therefore pays both.

    Both inputs are FLOORS (settlement died at its ceiling and its own detail records
    the per-unit cost as under-stated; serialization declares the reduction omitted),
    so the customer count returned is a CEILING: the true affordable book is smaller,
    never larger. That direction is deliberate — a bound that can only be optimistic
    is the one shape a cost governor must not have.
    """
    report = load_scale_probe_report() if report is None else report
    prices = stage_prices(report)
    settlement = _require(prices, "settlement_build")
    serialization = _require(prices, "run_output_serialization")
    budget = float(budget_bytes if budget_bytes is not None else report["box"]["budgets"]["rss_bytes"])
    per_record = float(settlement.per_unit["rss_bytes"]) + float(serialization.per_unit["rss_bytes"])
    per_customer = per_record * settlement_records_per_customer_year(report) * years
    return {
        "max_customers": int(math.floor(budget / per_customer)),
        "bound_kind": "upper_bound",
        "years": years,
        "bytes_per_record": per_record,
        "bytes_per_customer_year": per_customer,
        "budget_rss_bytes": budget,
        "contributing_stages": (settlement.stage, serialization.stage),
        "both_are_floors": settlement.is_floor and serialization.is_floor,
        # DECLARED ON THE RETURN, not left to whoever reads the name. This figure was
        # cited as a bound on the value cycle's settled book on two published surfaces;
        # it is not one, and the field is here so the next caller cannot repeat that
        # without deleting a sentence that says otherwise.
        "prices_which_record_population": HALF_HOURLY_RECORD_POPULATION,
        "is_not_a_bound_on": (
            "the SETTLED BOOK a value-cycle run retains. That book is folded to days at "
            "`run_phase2b`'s single feed point and holds ~60x fewer records per "
            "customer-year -- use `settled_book_ceiling_customer_years`."
        ),
    }


#: WHAT THE CEILING ABOVE PRICES. Named once, so the two record populations in this
#: file are distinguishable by a grep rather than by reading two docstrings.
HALF_HOURLY_RECORD_POPULATION = (
    "the raw half-hourly output of `simulation.settlement.run_settlement`, accumulated "
    "in one list -- the I&C settlement rate (17,520 records per customer-year), on a "
    "book from which I&C was suspended on 2026-08-24"
)

#: And what a value-cycle run actually holds. Both strings are descriptions; neither is
#: a number, because the numbers are read off a run and a probe rather than written here.
RETAINED_RECORD_POPULATION = (
    "the DAILY rows `run_phase2b` retains in `all_records` -- one per (customer, "
    "commodity, settlement_date), after `settlement_daily.fold_to_days`"
)


def retained_settlement_records_per_customer_year(
    run: Mapping, *, arm: str = "control_arm"
) -> float:
    """What the SETTLED BOOK holds per customer-year, measured off a run's own record.

    Read from the artefact rather than written down for the same reason its half-hourly
    sibling is: the fold ratio is not a constant anyone chose. A dual-fuel account
    contributes two rows a day and a single-fuel account one, accounts join and leave
    mid-year, and the realised rate is therefore a property of the book, not of the
    code. On the 2026-09-18 three-arm run it is 301,823 rows over 1,029 customer-years
    = 293.3 -- against the probe's 17,520, a factor of 59.7.

    REFUSES RATHER THAN GUESSING. A run that does not publish both counts cannot have
    this rate derived from it, and an invented fold ratio here would be load-bearing
    inside a week. `ScaleProbeUnavailable` is the same refusal the sibling raises.
    """
    bridge = ((run.get("gross_to_net_bridge") or {}).get(arm) or {})
    household = ((run.get("household_side") or {}).get(arm) or {})
    records = bridge.get("records")
    customer_years = household.get("customer_years")
    if not records or not customer_years:
        raise ScaleProbeUnavailable(
            "cannot read retained-records-per-customer-year for arm {!r}: the run "
            "publishes `gross_to_net_bridge.{}.records`={!r} and "
            "`household_side.{}.customer_years`={!r}, and a rate needs both".format(
                arm, arm, records, arm, customer_years
            )
        )
    return float(records) / float(customer_years)


#: WHERE THE MEASURED CURVE LIVES. `tools/settlement_ceiling_probe.py` writes one file per
#: campaign, dated; the newest is the one to price against. A glob rather than a pinned
#: filename because pinning today's file is how a ceiling comes to be re-ruled once and then
#: quoted for ever.
WHOLE_RUN_RSS_CURVE_GLOB = "docs/observability/settlement_ceiling_slope_*.json"

#: THE PRODUCTION PARENT THE PROBE NEVER SPAWNS, in MB, and the reason this file needs it at
#: all. `tools/settlement_ceiling_probe.py` runs the value cycle as ONE child and records that
#: child's `ru_maxrss`. In production the same cycle runs under the `sim_runner.py` daemon, and
#: the thing that has to fit the box is the PAIR -- which is what the kernel accounts and what
#: `resource_headroom.admit()` asks about. Anchoring the ceiling on the child alone published a
#: bound the run could not actually hold.
#:
#: WHERE THE VALUE COMES FROM -- two instruments reading the same run at the same budget,
#: recorded 2026-09-22 in
#: `docs/staging/SEAT_RESULT_THE_CEILING_WAS_PRICING_ONE_CHILD_NOT_THE_CGROUP_AND_THE_PARAGRAPH_HOLDING_IT_AT_1200_WAS_WRONG_BOTH_WAYS_2026-09-22.md`:
#:
#:     systemd MemoryPeak for sim-runner.service, 8 runs at budget 1,200   5,734.4 MB  (cgroup)
#:     settlement_ceiling_slope_20260921.json point 1, budget 1,200        5,507.4 MB  (child)
#:     difference                                                            227.0 MB
#:
#: WHY IT IS NOT READ LIVE, and this is the trap to avoid rather than a preference. The cgroup
#: figure is only comparable to the child figure when both describe the SAME budget. The moment
#: `SETTLEMENT_CUSTOMER_YEAR_BUDGET` moves, `weight_drift("sim_run")` starts reporting the peak
#: of the NEW book, so `live_cgroup - probe_child` stops being the parent and becomes the parent
#: plus the marginal cost of the ceiling's own increase -- an offset that grows every time the
#: ceiling is raised, which is the flattering direction. The pairing is historical by
#: construction and a fresh probe run is what re-establishes it, not a fresh read.
#:
#: WHAT IT IS AND IS NOT. One paired observation of a fixed cost, so read it as a FLOOR on the
#: parent rather than a precise figure; it is the conservative direction, because understating
#: the parent overstates the book. It moves only the anchor, never the slope: a constant offset
#: cancels in the difference of two peaks.
PRODUCTION_PARENT_RSS_MB = 227.0


def load_whole_run_rss_curve(path: str | None = None) -> dict:
    """The MEASURED whole-run RSS curve, read off the probe's own report.

    WHAT THIS EXISTS TO STOP. Until 2026-09-21 the customer-year ceiling was two stage
    costs from `tools/scale_probe_10k.py` -- `settlement_build` + `run_output_serialization`
    -- times a records-per-customer-year rate. That arithmetic is a genuine upper bound on
    ONE DATA STRUCTURE and was never a bound on the run: it prices the retained settlement
    rows and nothing else the process holds. Measured whole-run against it, it was
    optimistic by a factor of 29.2, and optimistic is the direction that licensed the page's
    sentence "Memory is not what caps this book".

    REFUSES RATHER THAN FALLING BACK. If fewer than two CLEAN points exist there is no
    slope, and the old stage-cost sum is not a substitute for one -- restoring it under a
    new name would put the optimistic number back with a fresh signature on it. The clean
    flag is the probe's own: a point whose `book_growth_campaign.json` was rewritten mid-run
    has a contaminated x-axis, so its customer-years are not its own even though its RSS is.

    ANCHORED ON THE CGROUP, NOT ON THE PROBE'S CHILD. The report's `peak_rss_mb` is one
    process; production runs the same cycle under `sim_runner.py` and the kernel counts both.
    `PRODUCTION_PARENT_RSS_MB` is added to the ANCHOR only -- see its note for why it is a
    recorded pairing and not a live read. The raw child figure stays on the return as
    `anchor_peak_child_rss_mb` so the correction is visible rather than absorbed: a reader who
    finds this number disagreeing with the artefact should be able to see the 227.0 MB rather
    than conclude the artefact was misread.
    """
    import glob as _glob

    if path is None:
        root = Path(__file__).resolve().parents[1]
        candidates = sorted(_glob.glob(str(root / WHOLE_RUN_RSS_CURVE_GLOB)))
        if not candidates:
            raise ScaleProbeUnavailable(
                "no measured whole-run RSS curve: nothing matches {!r}, and a ceiling "
                "cannot be priced from stage costs -- they bound the retained rows, not "
                "the run".format(WHOLE_RUN_RSS_CURVE_GLOB)
            )
        path = candidates[-1]
    with open(path, encoding="utf-8") as handle:
        report = json.load(handle)
    clean = [
        point
        for point in report.get("points", [])
        if point.get("clean") and point.get("customer_years_committed") and point.get("peak_rss_mb")
    ]
    if len(clean) < 2:
        raise ScaleProbeUnavailable(
            "the measured curve at {} has {} clean point(s) and a slope needs two; the "
            "unclean ones are excluded because another process rewrote the campaign "
            "record during them, so their committed customer-years are not their "
            "own".format(path, len(clean))
        )
    clean.sort(key=lambda point: point["customer_years_committed"])
    lo, hi = clean[0], clean[-1]
    span = float(hi["customer_years_committed"]) - float(lo["customer_years_committed"])
    if span <= 0:
        raise ScaleProbeUnavailable(
            "the measured curve's clean points span {} customer-years, so no slope can "
            "be formed from them".format(span)
        )
    share = ((report.get("recommendation") or {}).get("bounds") or {}).get("memory") or {}
    root = Path(__file__).resolve().parents[1]
    try:
        # REPO-RELATIVE ON THE RETURN. This value is published into `site/data/value_arms.json`,
        # and an absolute path carries whichever worktree the generator happened to run in --
        # which is both a leak and a pointer no other reader can follow.
        named = str(Path(path).resolve().relative_to(root))
    except ValueError:
        named = str(path)
    return {
        "path": named,
        "generated_at_utc": report.get("generated_at_utc"),
        "git_head": report.get("git_head"),
        # THE SLOPE IS UNCORRECTED ON PURPOSE. Both peaks omit the same parent, so the offset
        # cancels here; adding it to a difference would double-count it into the marginal,
        # which is the term the whole ceiling is most sensitive to.
        "mb_per_customer_year": (float(hi["peak_rss_mb"]) - float(lo["peak_rss_mb"])) / span,
        "seconds_per_customer_year": (float(hi["wall_s"]) - float(lo["wall_s"])) / span,
        "anchor_customer_years": float(lo["customer_years_committed"]),
        # The top of the measured range: a budget above it is off the curve (a seed_family
        # analysis book patches the budget to 1e9 and was declared at 998,567,889 MB, 2 Dec).
        "top_customer_years": float(hi["customer_years_committed"]),
        "anchor_peak_rss_mb": float(lo["peak_rss_mb"]) + PRODUCTION_PARENT_RSS_MB,
        "anchor_peak_child_rss_mb": float(lo["peak_rss_mb"]),
        "production_parent_rss_mb": PRODUCTION_PARENT_RSS_MB,
        "anchor_wall_s": float(lo["wall_s"]),
        "clean_points": len(clean),
        "share_of_guest_the_run_may_hold": share.get("share_of_guest_the_run_may_hold"),
    }


def settled_book_ceiling_customer_years(
    *,
    curve: Mapping | None = None,
    budget_mb: float | None = None,
) -> dict:
    """The RSS bound on the settled book, in CUSTOMER-YEARS, from a MEASURED run curve.

    WHY THIS UNIT AND NOT CUSTOMERS. `settled_book_ceiling` returns customers at a
    declared window, which makes it look comparable to an account count and is how it
    came to be published against one. It is not: a book's accounts do not each live the
    whole window. The 2026-09-18 run settled 154 accounts over ten years and spent 1,029
    customer-years doing it, not 1,540. Customer-years is the unit that survives that,
    and it is the unit this repo's OTHER ceiling already uses --
    `net_new_acquisition.SETTLEMENT_CUSTOMER_YEAR_BUDGET` -- so stating the memory bound
    here lets the two be compared instead of argued about.

    WHY IT IS ANCHORED AND NOT A BARE RATE. The measured points do not pass through the
    origin, so `budget / (MB per customer-year)` overstates the ceiling by the run's fixed
    footprint. The bound is the measured LINE evaluated at the budget -- the lowest clean
    point plus the marginal -- which is the same form `settlement_ceiling_probe` uses and
    reproduces its published figure.

    WHY THE BUDGET IS READ AND NOT WRITTEN DOWN. The guest's memory moves, so quoting it
    sets a ceiling that was true for one boot. The budget is a share of the LIVE
    `background.resource_headroom.sample()["total_mb"]`, and the share is the one the probe
    recorded beside the curve rather than a fresh opinion about how much of the box a run
    may hold. Share of TOTAL, not AVAILABLE: the run has to fit beside daemons that come
    and go.

    NO `bound_kind: upper_bound` HERE, and its absence is the point. The stage-cost version
    could call itself an upper bound because both its inputs were floors. This one is a
    two-point extrapolation of a measured curve whose marginal is not constant across the
    range, so it is an ESTIMATE and says so. A caller wanting a conservative number should
    take the narrower of this and its own headroom, not assume this one leans safe.
    """
    curve = load_whole_run_rss_curve() if curve is None else curve
    mb_per_customer_year = float(curve["mb_per_customer_year"])
    if mb_per_customer_year <= 0:
        raise ScaleProbeUnavailable(
            "the measured curve gives {} MB per customer-year; a non-positive slope "
            "would make the book unbounded".format(mb_per_customer_year)
        )
    if budget_mb is None:
        share = curve.get("share_of_guest_the_run_may_hold")
        if not share:
            raise ScaleProbeUnavailable(
                "the measured curve at {} records no share of the guest a run may hold, "
                "and inventing one here would be the whole defect this function was "
                "re-ruled to remove".format(curve.get("path"))
            )
        from background.resource_headroom import sample as _headroom_sample

        total_mb = _headroom_sample().get("total_mb")
        if not total_mb:
            raise ScaleProbeUnavailable(
                "/proc/meminfo gave no MemTotal, so the share this run may hold is a "
                "share of nothing and no memory ceiling can be stated"
            )
        budget_mb = float(total_mb) * float(share)
    budget_mb = float(budget_mb)
    max_customer_years = float(curve["anchor_customer_years"]) + (
        budget_mb - float(curve["anchor_peak_rss_mb"])
    ) / mb_per_customer_year
    return {
        "max_customer_years": int(math.floor(max_customer_years)),
        "bound_kind": "measured_two_point_extrapolation",
        "mb_per_customer_year": mb_per_customer_year,
        "bytes_per_customer_year": mb_per_customer_year * 1024.0 * 1024.0,
        "budget_rss_mb": budget_mb,
        "budget_rss_bytes": budget_mb * 1024.0 * 1024.0,
        "measured_from": {
            "curve": curve.get("path"),
            "generated_at_utc": curve.get("generated_at_utc"),
            "git_head": curve.get("git_head"),
            "clean_points": curve.get("clean_points"),
            "anchor_customer_years": curve.get("anchor_customer_years"),
            "anchor_peak_rss_mb": curve.get("anchor_peak_rss_mb"),
            # BOTH HALVES OF THE ANCHOR, published. The corrected figure alone would read as
            # something the artefact says, and it is not -- the artefact says the child.
            "anchor_peak_child_rss_mb": curve.get("anchor_peak_child_rss_mb"),
            "production_parent_rss_mb": curve.get("production_parent_rss_mb"),
        },
        "prices_which_record_population": WHOLE_RUN_FOOTPRINT_POPULATION,
        # DERIVED, NOT WRITTEN DOWN. The string this replaced pinned "1,200", "slack by
        # 4.5x" and "Memory is not what caps this book" inside the function that computes
        # the number those claims describe -- a control keyed to the day's answer, and all
        # three were refuted by the first whole-run measurement taken against them. What is
        # left is the part that is a property of the bound rather than of today's box: an
        # RSS ceiling says nothing about wall clock, and the same curve prices that too.
        # ANCHORED, for the same reason the memory bound is. `seconds_per_customer_year`
        # times the book is the bare-marginal form, and it understates the run by its whole
        # fixed cost -- 2,570s against the line's 1,725s at this ceiling. That is the error
        # this function was re-ruled to stop making, so it is not repeated one key below it.
        "what_it_does_not_bound": (
            "wall clock. A book inside this bound can still be one no publish cycle will "
            "ever finish -- the same curve measures {:.3f} seconds per customer-year above "
            "a {:,.0f}s run at {:,.1f} customer-years, so this ceiling's book costs about "
            "{:,.0f} seconds on the box it was measured on."
        ).format(
            float(curve["seconds_per_customer_year"]),
            float(curve["anchor_wall_s"]),
            float(curve["anchor_customer_years"]),
            float(curve["anchor_wall_s"])
            + float(curve["seconds_per_customer_year"])
            * (max_customer_years - float(curve["anchor_customer_years"])),
        ),
    }


#: WHAT THE CUSTOMER-YEAR CEILING PRICES, named beside its half-hourly sibling so the three
#: record populations in this file are separable by a grep. This one is not a record
#: population at all, and that is the correction: it is the whole process.
WHOLE_RUN_FOOTPRINT_POPULATION = (
    "EVERYTHING a value-cycle run holds resident, measured as the process's own peak RSS "
    "across four budgets -- not a record count. The retained settlement rows are one term "
    "inside it and pricing them alone understated the run by 29.2x on first measurement "
    "(2026-09-21)"
)

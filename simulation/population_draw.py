"""World-side per-run stochastic population draw (W2_2_population_draw).

WHAT THIS IS
------------
A per-run STOCHASTIC generator of SYNTHETIC new-customer acquisitions for the
years 2021-2025. It exists to close a decisive, quantified gap the atom's own
FRAME pass found: `saas/customers.py`'s hand-authored cast was acquired 13-in-
2016 (founding cohort) plus a one-per-year trickle across 2017-2020, and ZERO
new acquisitions exist anywhere from 2021 through 2025 -- the book is completely
static for the entire second half of the ten-year replay.

This module is ADDITIVE, not REPLACIVE (FRAME decision, 2026-07-13). It does
NOT touch the 24 hand-authored customers -- those stay the fixed narrative core
that 370 downstream test/dashboard references depend on. It draws a per-run
synthetic cohort ON TOP of that core, with its own unambiguous `SYN-` customer
IDs, so "book composition varies run to run" without any one-way-door risk to
already-built mechanisms.

WALL DISCIPLINE (record verbatim, .claude/rules/epistemic-wall-sim.md)
----------------------------------------------------------------------
This is WORLD/sim code. It MUST NOT import `company.*` or `saas.*`. The two
anchored numeric inputs it needs -- the Direct-Debit payment share and the
TDCV consumption bands -- are therefore DUPLICATED here as module constants,
NOT imported, exactly as `simulation/settlement_timetable.py` duplicates its
Elexon constants. The single source of TRUTH remains, respectively,
`docs/market_research/ASSUMPTIONS.md` (DD share) and
`company/compliance/domain_invariants.py` (TDCV bands); a drift-guard test
(`tests/simulation/test_population_draw.py`) imports/reads those sources
directly -- tests/ may import anything -- and asserts these duplicated
constants never drift apart from their sources.

RNG SUBSTREAM DISCIPLINE (C-S2, CLAUDE.md -- non-negotiable)
-----------------------------------------------------------
Every draw here comes from THIS subsystem's OWN named, seeded substream
(`_substream()` derives an isolated `random.Random` from a SHA-256 of the
stream name + base seed). It NEVER touches the global `random` module and can
NEVER shift any other subsystem's output sequence -- the direct lesson of the
real 01:09Z incident where adding draws to a shared life-event RNG shifted
every downstream draw. Proven by `test_substream_isolation_*`.

DETERMINISTIC REPLAY (C-S2): same `base_seed` -> byte-identical population,
every run. Proven by `test_deterministic_replay`.

EVENT-ARRIVAL TOLERANCE (C-S1): acquisitions are modelled as an ordered stream
of individual EVENTS (`iter_acquisition_events()`), one customer at a time with
its own date -- never a batch assumed complete at once.

BASELINE vs CURRICULUM (R13): this is a synthetic CURRICULUM draw, not a
baseline edit. Its `data_regime` is "synthetic". Its rate/segment/band
selection weights are DIAGNOSTICS, never targets (R12/Law A) -- they are the
director's curriculum instrument, never tuned toward a company-P&L outcome.

HONEST SIMPLIFICATIONS (R10, dated)
-----------------------------------
- 2026-07-13: NO anchored population-level REGION distribution exists in this
  codebase (FRAME pass recorded this honestly). Region is emitted as the
  explicit placeholder `_PLACEHOLDER_REGION` ("UNKNOWN_SYNTHETIC"), not a
  fabricated real region. Overridable by the caller.
- 2026-07-13: NO anchored population-level SEGMENT marginal for NEW
  acquisitions exists. `DEFAULT_SEGMENT_WEIGHTS` is a documented placeholder
  (resi-dominant, reflecting that real domestic suppliers acquire
  overwhelmingly residential accounts BY COUNT -- I&C is a small number of
  large accounts), OVERRIDABLE via the `segment_weights` argument with a real
  marginal at integration. Not claimed as anchored.
- 2026-07-13: consumption-BAND selection weights are likewise a documented
  placeholder, overridable. Only the band RANGES (TDCV) and the DD SHARE are
  anchored. The commodity-mix placeholder was retired 2026-10-17: an account's
  fuel is now its home's (`fuel_arrangement`), from published shares.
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
from typing import (
    TYPE_CHECKING,
    Callable,
    Dict,
    Iterator,
    List,
    Mapping,
    Optional,
    Sequence,
    Tuple,
)

from simulation.household_segments import (
    PaymentChannel,
    TenureType,
    payment_channel_for_customer,
    tenure_for_customer,
)
from simulation.rng_substream import substream
from simulation.segment_vocabulary import INDUSTRIAL_AND_COMMERCIAL, normalise_segment

if TYPE_CHECKING:  # the dwelling type only — `premise_population` is imported lazily
    from simulation.premise_population import DrawnPremise

# ---------------------------------------------------------------------------
# DUPLICATED ANCHORED CONSTANTS -- see WALL DISCIPLINE above. Keep numerically
# identical to their sources at any future touch; the drift-guard test fails
# closed if they diverge.
# ---------------------------------------------------------------------------

# Direct-Debit payment share, DESNZ "Quarterly Energy Prices: June 2026"
# (end-March 2026), via docs/market_research/ASSUMPTIONS.md. SOURCE OF TRUTH:
# ASSUMPTIONS.md -- "Direct Debit was 72% of standard electricity customers and
# 75% of gas customers".
DD_SHARE_ELEC = 0.72
DD_SHARE_GAS = 0.75  # the same DESNZ QEP June 2026 row as DD_SHARE_ELEC above

# TDCV consumption bands (Ofgem TDCV 2026 review). SOURCE OF TRUTH:
# company/compliance/domain_invariants.py::TDCV_{ELEC,GAS}_{LOW,MEDIUM,HIGH}
# (RangeInvariant.low/.high). Duplicated (kWh/year low, high).
TDCV_BANDS_KWH: Dict[str, Dict[str, Tuple[float, float]]] = {
    "electricity": {
        "LOW": (1400.0, 1800.0),
        "MEDIUM": (2300.0, 2700.0),
        "HIGH": (3600.0, 4000.0),
    },
    "gas": {
        "LOW": (5500.0, 6500.0),
        "MEDIUM": (9000.0, 10000.0),
        "HIGH": (13000.0, 15000.0),
    },
}

# ---------------------------------------------------------------------------
# DOCUMENTED PLACEHOLDER WEIGHTS (R10) -- NOT anchored, overridable. See the
# HONEST SIMPLIFICATIONS block in the module docstring.
# ---------------------------------------------------------------------------
_PLACEHOLDER_REGION = "UNKNOWN_SYNTHETIC"

# RESI-ONLY SINCE 2026-08-30, because the draw could not generate a BODY for any other label.
#
# THE DEFECT, MEASURED. Of 13 accounts carrying `segment` in ("SME", "I&C"), ELEVEN mapped to a
# residential property type. Every one was drawn, every one was semi_detached, and every one
# consumed a household's worth of energy -- electricity 1,744-3,627 kWh against an Ofgem TDCV of
# 2,700, gas 6,306-14,748 against 11,500. The two genuinely non-domestic accounts were the
# hand-authored founders C5 and C6, at 15,000 and 45,000 kWh. An SME that uses less electricity
# than a typical house is not an SME.
#
# WHY IT HAPPENED, in three lines that never met: this weight labelled a fifth of the draw
# non-resi; `_draw_dwelling` correctly returned None for them; and the consumption band came from
# `TDCV_BANDS_KWH` -- a DOMESTIC table -- for every segment regardless. Downstream,
# `make_household` defaulted the absent property type to a house. So the label was the only
# non-domestic thing about them.
#
# THIS IS A CORRECTION, NOT A CURRICULUM CHOICE, and the distinction is the director's own
# (2026-08-30): "if a curriculum-adjacent change is a correction rather than a choice ... make it
# and tell him". The weights were never anchored -- the HONEST SIMPLIFICATIONS block above has
# said so since 2026-07-13: "NO anchored population-level SEGMENT marginal for NEW acquisitions
# exists. DEFAULT_SEGMENT_WEIGHTS is a documented placeholder ... Not claimed as anchored." There
# is no published number being overridden here, only a label the world cannot honour.
#
# THE DIRECTION IS RECORDED BECAUSE IT FLATTERS US, which is the case that must never be waved
# through quietly. Measured on the live seed with the default dial (resi+SME): the served book
# goes 247 -> 253, six accounts GAINED and none lost. Those six were households the whole time,
# withheld from the company's book by an I&C label its suspension then removed -- which is
# precisely what the director identified: "my suspension mostly removed households". Returning
# them is the repair, not a windfall, and he directed it in the same breath. Reported to him with
# the number rather than folded in.
#
# STILL OVERRIDABLE, deliberately. `draw_population(segment_weights=...)` takes a real marginal
# whenever one exists. Drawing a GENUINE non-domestic account -- business-scale consumption, no
# dwelling, a business tariff structure, broker commission as a per-kWh trail rather than a
# per-switch fee -- is real world-building with its own anchor requirements, and it is on the
# roadmap (docs/design/CHOICE_AND_CHANNEL_ROADMAP.md, C4). It is not a weight.
DEFAULT_SEGMENT_WEIGHTS: Dict[str, float] = {"resi": 1.00}

# THE FUEL IS THE HOME'S, NOT A COIN ON THE ACCOUNT (director steer, 2026-10-17). Until then every
# drawn account took its fuel from `{"electricity": 0.72, "gas": 0.28}`, a "documented placeholder"
# since 13 July. That made the 400-founder book 1% dual fuel, with 357 of its 382 drawn gas homes
# split between us and an unseen rival. Published: 19m of 23m GB gas customers bought both fuels
# from one supplier (CMA EMI PF Summary ¶9, Jan 2015), and ~90% of switching homes with gas moved
# both together (Ofgem Consumer Engagement Survey 2017 §3). Sources, ranges and gaps:
# docs/market_research/how_a_gb_domestic_book_splits_by_fuel_and_how_a_two_fuel_home_switches.md
#
# A HOME WITH NO GAS METER HOLDS ELECTRICITY ONLY; one with a meter is DUAL with the probability
# below, and otherwise split supply, where we hold either its electricity or its gas (half each).
# ONE SHAPE FOR EVERY DRAWN ROUTE, founders included: Poesys is a challenger, and a challenger's book
# is built of switchers. Challengers run 80-90%+ dual (Utility Warehouse 80%, First Utility over
# 90%, CMA EMI App. 2.2); the market-wide 83% of gas homes is pulled down by the ex-incumbents' legacy
# single-fuel tails (Centrica 2023: ~21% gas only) and is the range's floor.
#: P(both fuels with us | gas meter). Central 0.90 (Ofgem CES 2017 §3: 17 of 18 points switched both,
#: 96% of those at once; Utility Warehouse's 80% of customers over ~86% gas homes is 0.93). Range
#: 0.83 (market stock, CMA PF ¶9) to 0.94.
P_DUAL_GIVEN_GAS = 0.90
#: Which leg a split home's account is with us. CMA PF ¶9 implies ~4m split electricity customers
#: against 4m gas-only, so half each; 2017 does not say which fuel a one-fuel switcher moves.
P_GAS_LEG_GIVEN_SPLIT = 0.5
FUEL_DUAL = "dual"

# EVIDENCE RANGE, NOT A PUBLISHED SHARE. The three bands are Ofgem's TDCV points, and Ofgem defines
# them as quartiles: LOW is the 25th percentile of household consumption, MEDIUM the median, HIGH the
# 75th (Ofgem, "Typical Domestic Consumption Values: Call for Input", Feb 2023, Methodology: "low
# and high values based on the first and third quartiles"). No source gives a share of homes "in" a
# quartile POINT, so these masses are a choice about how three points stand in for a distribution.
# Giving each point the homes nearest it on the CDF gives 0.375 / 0.25 / 0.375; this draw's 0.30 /
# 0.45 / 0.25 is narrower and leans low, against a distribution Ofgem calls positively skewed
# (mean above median). Range: LOW and HIGH each 0.25-0.375, MEDIUM the remainder. GAP: the draw
# spans only the interquartile range (each band is a +/-200 kWh window), so no home sits below P25
# or above P75; the remedy is to draw the EAC from the published percentile table, not to tune these.
# It is read by every drawn account and levels a legacy home's settled demand (finding of 16 Oct,
# SEAT_FINDING_A_LEGACY_HOME_IS_HANDED_ITS_DRAWN_BAND_AS_ITS_EAC_..._2026-10-16.md).
DEFAULT_BAND_WEIGHTS: Dict[str, float] = {"LOW": 0.30, "MEDIUM": 0.45, "HIGH": 0.25}

# Acquisition cadence -- DIRECTOR CURRICULUM "PROFILE B: TRICKLE CONTINUATION"
# (BUILD_THE_BACKLOG.md, director P0, signed). Profile B is a TRICKLE: roughly
# one new customer joins per year on average, stochastically -- not a growth
# explosion, not static. This is the director's CURRICULUM instrument (R13:
# "population draws" are named/versioned/director-authored, never agent-tuned),
# and it matches the hand-authored cast's own established 2017-2020 cadence
# (~1 new customer/year). Realised as Poisson(lambda=1.0) acquisitions/year, so
# the per-year mean and the whole-window mean both land at ~1/yr. This is a
# DIAGNOSTIC rate (R12/Law A), never tuned toward a company-P&L outcome; a
# different curriculum profile is a director-authored change of this constant,
# not an agent-side adjustment.
DEFAULT_ACQUISITIONS_PER_YEAR_LAMBDA = 1.0

DEFAULT_START_YEAR = 2021
DEFAULT_END_YEAR = 2025  # inclusive

# GB domestic supplier switches by calendar month, Jan..Dec, in thousands: electricity plus gas
# meter-point transfers. DESNZ Quarterly Energy Prices Table 2.7.1 (monthly sheet), counts collected
# by Ofgem, transcribed in `docs/market_research/gb_domestic_switching_by_calendar_month.md` §3, and
# held to that table by `tests/simulation/test_acquisition_dates_follow_the_published_switching_
# months.py`. It counts TRANSFER EVENTS, not households, and a dual-fuel switch is two. That is the
# right population for a SHAPE through the year and the wrong one for a level, so only the shape is
# read here. Each year carries its own row. 2022 is a fact, not an average: its market had almost
# no tariffs on open sale and its shape is its own. From April 2016 the publisher strips
# non-domestic transfers, so Jan-Mar 2016 may read slightly high (its own warning, §2).
GB_DOMESTIC_TRANSFERS_BY_MONTH_THOUSANDS: Dict[int, Tuple[int, ...]] = {
    2016: (437, 697, 817, 660, 606, 589, 524, 519, 620, 871, 684, 741),
    2017: (560, 694, 901, 776, 719, 695, 657, 763, 974, 996, 816, 711),
    2018: (576, 773, 817, 819, 864, 844, 807, 861, 958, 1029, 844, 729),
    2019: (651, 786, 1072, 1160, 851, 759, 890, 889, 982, 958, 853, 917),
    2020: (770, 834, 991, 763, 746, 805, 926, 825, 842, 964, 847, 831),
    2021: (613, 736, 986, 949, 635, 681, 701, 609, 728, 585, 169, 194),
    2022: (111, 124, 149, 113, 106, 111, 136, 136, 117, 102, 128, 127),
    2023: (140, 196, 235, 202, 197, 226, 267, 302, 297, 332, 362, 307),
    2024: (307, 319, 343, 365, 347, 327, 395, 463, 515, 625, 410, 359),
    2025: (384, 421, 579, 517, 425, 315, 484, 452, 521, 654, 476, 389),
}
# Its own salt, so the seasonal date draw never shares a sequence with the acquisition `rng`.
SEASONAL_DAY_SALT = "acquisition_day_by_published_switching_month"


def _seasonal_day_offsets(base_seed: int, year: int, n: int) -> List[int]:
    """`n` sorted day-of-year offsets, each day weighted by its month's published switches / days.

    NO SHAPE IS INVENTED FOR A YEAR THE RECORD DOES NOT COVER. Outside 2016-2025 this raises
    rather than falling back to a uniform year or an average, because either fallback would read
    as the record.
    """
    month_totals = GB_DOMESTIC_TRANSFERS_BY_MONTH_THOUSANDS.get(year)
    if month_totals is None:
        raise ValueError(
            f"no published monthly switching shape for {year}: DESNZ Table 2.7.1 is transcribed "
            f"for {min(GB_DOMESTIC_TRANSFERS_BY_MONTH_THOUSANDS)}-"
            f"{max(GB_DOMESTIC_TRANSFERS_BY_MONTH_THOUSANDS)} only, so a seasonal date cannot be "
            "drawn for this year. Transcribe the year's row before asking for one."
        )
    first = dt.date(year, 1, 1)
    days = (dt.date(year, 12, 31) - first).days + 1
    weights = []
    for offset in range(days):
        day = first + dt.timedelta(days=offset)
        days_in_month = ((day.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
                         - day.replace(day=1)).days
        weights.append(month_totals[day.month - 1] / days_in_month)
    rng = _substream(base_seed, f"{SEASONAL_DAY_SALT}:{year}")
    return sorted(rng.choices(range(days), weights=weights, k=n))


STREAM_NAME = "W2_2_population_draw"
# PB2 step 1: the named salt for the claim-order shuffle over the premise stock.
# Its own salt, so the claim order can never share a sequence with the acquisition
# draw or with any other consumer of `_substream` (C-S2).
PREMISE_CLAIM_SALT = "PB2_premise_claim_order"


# ---------------------------------------------------------------------------
# Substream construction -- the C-S2 heart of this module.
# ---------------------------------------------------------------------------
def _substream(base_seed: int, salt: str = "") -> random.Random:
    """Return an ISOLATED `random.Random` seeded deterministically from this
    subsystem's own name + `base_seed` (+ optional salt).

    Isolation is structural: a fresh `random.Random` instance whose seed is a
    SHA-256 digest of (`STREAM_NAME`:`salt`:`base_seed`). It shares no state
    with the global `random` module or any other subsystem's substream, so a
    draw here can never shift another subsystem's sequence.
    """
    key = f"{STREAM_NAME}:{salt}:{base_seed}".encode("utf-8")
    seed_int = int.from_bytes(hashlib.sha256(key).digest()[:8], "big")
    return random.Random(seed_int)


#: The largest mean Knuth's product-of-uniforms draw is exact at, IN FLOAT64 -- a property of the
#: arithmetic, not of the domain. Its stopping target is `exp(-lam)`, which leaves the normal range
#: just above 708 (`exp(-709)` < 2.2e-308, the smallest normal double), loses precision as a
#: subnormal through ~745, and is exactly 0.0 beyond, where the loop can only stop when the running
#: product itself underflows -- after ~700-770 multiplications WHATEVER `lam` was. Measured before
#: the repair: lambda=2000 and lambda=4000 both returned ~769. 700 keeps the target a normal float
#: with headroom, and every caller below it takes the original path unchanged.
_KNUTH_EXACT_LAMBDA_CEILING = 700.0


def _poisson(rng: random.Random, lam: float) -> int:
    """A Poisson(lam) draw from an isolated Random, exact at ANY lam.

    At or below `_KNUTH_EXACT_LAMBDA_CEILING` this is Knuth's algorithm, consuming `rng` exactly as
    it always has, so every book drawn at such a lambda is byte-identical to its pre-2026-10-06 draw.

    Above it the draw is the SUM of `k` independent Knuth draws of `lam / k`, with `k` the fewest
    chunks that bring each under the ceiling. That is exact rather than approximate: a sum of
    independent Poisson variates is Poisson in the sum of their means. Chosen over a transformed-
    rejection sampler (Hormann's PTRS) on purpose: PTRS is O(1) but is a second algorithm whose
    acceptance region would need its own proof, while this reuses the one primitive already
    trusted and costs O(lam) uniforms -- the same as Knuth itself, and trivial at any book size
    this world draws.
    """
    if lam <= 0:
        return 0
    if lam > _KNUTH_EXACT_LAMBDA_CEILING:
        chunks = math.ceil(lam / _KNUTH_EXACT_LAMBDA_CEILING)
        return sum(_poisson(rng, lam / chunks) for _ in range(chunks))
    target = math.exp(-lam)
    k = 0
    p = 1.0
    while True:
        p *= rng.random()
        if p <= target:
            return k
        k += 1


def _weighted_choice(rng: random.Random, weights: Mapping[str, float]) -> str:
    """Deterministic weighted categorical draw from an isolated Random."""
    keys = list(weights.keys())
    cum: List[float] = []
    running = 0.0
    for key in keys:
        running += weights[key]
        cum.append(running)
    total = running
    x = rng.random() * total
    for key, threshold in zip(keys, cum):
        if x <= threshold:
            return key
    return keys[-1]


@dataclass(frozen=True)
class SyntheticCustomer:
    """One synthetically-drawn acquisition event (world-side).

    Fields mirror the anchored attributes only; `to_customer_dict()` renders a
    `saas/customers.py`-shaped dict for the eventual (L2) integration point,
    which is the layer permitted to see saas -- this module never imports it.
    """
    customer_id: str
    acquisition_date: str  # ISO YYYY-MM-DD
    segment: str
    commodity: str
    payment_method: str  # "direct_debit" | "other"
    consumption_band: str  # LOW | MEDIUM | HIGH
    eac_kwh: float
    region: str
    tariff_type: Optional[str] = None
    data_regime: str = "synthetic"
    acquisition_type: str = "synthetic_draw"
    # SEGMENTATION_GENERATOR_BUILD_PLAN.md step 1: the customer's SIM-truth cohort
    # (12-axis population-coverage taxonomy). DEFAULT-OFF (None) -- only populated
    # when the caller explicitly asks (`assign_cohorts=True`), so existing callers
    # get a byte-identical SyntheticCustomer stream unless they opt in (proven by
    # `test_cohort_draw_default_off_is_byte_identical`). This is HIDDEN SIM TRUTH:
    # it must NEVER cross `company/interfaces/sim_interface.py` (SEGMENTATION_
    # RECONCILIATION_FRAME.md §0 canonical wall ruling) -- `to_customer_dict()`
    # deliberately does NOT include it.
    cohort: Optional["Cohort"] = None
    # B12: the world's DWELLING for this drawn home -- property type, build era, EPC
    # band, bedrooms, heating -- drawn from the published England housing-stock joint
    # (`simulation.premise_population`, EHS 2022-23 marginals + the ONS pre-1930
    # conditional). Domestic draws only; a drawn SME/I&C point carries None.
    #
    # HIDDEN SIM TRUTH, exactly like `cohort`: `to_customer_dict()` deliberately does
    # NOT include it. That is the whole repair -- while the world had no dwelling of
    # its own for a drawn home, `saas.property_model` filled one in from the
    # SUPPLIER's modal-band approximation, so the company's confidence-0.10 guess was
    # right by construction on the only cohort that grows. The company still
    # discovers a home through `company.crm.property_discovery`, and is now free to
    # be wrong about it.
    premise: Optional["DrawnPremise"] = None
    # "dual" when this home buys both fuels from us, else the one fuel `commodity` names. NOT
    # rendered: the supplier sees a dual home as its gas leg record (`<id>g`), which the book's
    # builder adds, never as a flag. None when the caller forced a fuel by explicit weights.
    fuel_arrangement: Optional[str] = None

    # THE METER THE SUPPLIER HAS INSTALLED AT THIS SUPPLY POINT, and it is an OBSERVABLE rather
    # than hidden truth like `cohort` and `premise` above -- a supplier reads its own meter type
    # off the national metering database and prints it on every bill. So `to_customer_dict()`
    # DOES render it, and that difference from the two fields above is the whole point.
    #
    # WHAT IT REPAIRS (2026-08-25). 249 of the book's 264 accounts carried no meter field at all
    # -- every customer the acquisition funnel has ever won -- so
    # `simulation.meter_reads.meter_type_for_customer` silently defaulted all of them to
    # "traditional". The book showed 14 half-hourly-capable meters against a GB domestic
    # penetration of 68.9%, and the carbon instrument built the day before could measure 3
    # residential households out of 256.
    #
    # THIS IS THE SAME DEFECT THE DIRECTOR FLAGGED ON 2026-07-09 AND IT IS ITS 249TH INSTANCE.
    # Then it was C1-C4: "carried no smart_meter key at all, so meter_type_for_customer()
    # silently defaulted every one of them to traditional" (saas/customers.py:310). That was
    # fixed by stamping the seven hand-authored customers from the supplier's fleet record. The
    # funnel then began minting customers that record has never heard of, and the default came
    # straight back -- which is why the fix belongs at the DRAW and not in another roster.
    smart_meter: bool = False

    # WHERE THIS HOUSEHOLD IS (W2_18). Drawn from the region's OWN household distribution --
    # census households placed on the address record, carrying the HadUK-Grid normals' own
    # coordinates (`simulation.household_siting`). RENDERED by `to_customer_dict()` like
    # `smart_meter` and unlike `cohort`/`premise`: a supplier knows its customer's address, and
    # the derived weather cells (W1_19-W1_22, W1_25) are keyed by COORDINATE, so without this
    # every drawn household was refused by `weather_cell_siting.cells_for_location` and the
    # world's household heat load was driven by none of the derivation. Measured 2026-09-06:
    # 210 of 210 drawn households carried lat=None, with ten real regions drawn.
    #
    # None IS A REAL ANSWER AND STAYS ONE. The coordinate FOLLOWS THE REGION -- it is sourced
    # from the region's household distribution and there is no distribution for a region that is
    # not a real region. So with the default placeholder region these stay None, exactly as
    # `test_region_is_explicit_placeholder_not_fabricated` requires, and a coordinate appears
    # when the director's curriculum is on. That is why there is no separate dial for it.
    lat: Optional[float] = None
    lon: Optional[float] = None
    # AND THE 2021 OUTPUT AREA INSIDE THAT CELL (W2_19 layer one), drawn at the same moment on its
    # own stream (`household_siting.output_area_for_customer`). It is the key the headcount prior
    # (Census TS017) is published on. RENDERED beside the coordinate for the same reason: a supplier
    # knows the address, and the postcode-to-output-area lookup (ONSPD) is published. None exactly
    # when the coordinate is None.
    output_area: Optional[str] = None

    def to_customer_dict(self) -> dict:
        """Render a saas-shaped customer dict (for the L2 integration layer)."""
        return {
            "customer_id": self.customer_id,
            "acquisition_date": self.acquisition_date,
            "acquisition_type": self.acquisition_type,
            "segment": self.segment,
            "commodity": self.commodity,
            "payment_method": self.payment_method,
            "consumption_band": self.consumption_band,
            "eac_kwh": self.eac_kwh,
            "location": {"lat": self.lat, "lon": self.lon, "region": self.region,
                         "output_area": self.output_area},
            "tariff_type": self.tariff_type,
            # RENDERED, unlike `cohort` and `premise`: see the field's own note. Without this the
            # supplier's book cannot say what meter it installed, and every drawn customer reads
            # as traditional.
            "smart_meter": self.smart_meter,
            "data_regime": self.data_regime,
        }


def _draw_dwelling(
    customer_id: str,
    *,
    segment: str,
    acquisition_date: dt.date,
    base_seed: int,
    joint: Optional[Mapping] = None,
):
    """The world's dwelling for one drawn home, or None for a non-domestic point.

    C-S2: `premise_population.draw_premise` draws from ITS OWN named substream keyed
    on the premise id, never from this module's `rng`, so calling it here cannot
    perturb the acquisition sequence in either direction (the same isolation
    `assign_cohort` relies on). Keyed on `customer_id`, so a drawn home is identical
    whatever else is in the book and whatever order the book is built in.
    """
    if segment != "resi":
        return None
    from simulation.premise_population import draw_premise

    return draw_premise(
        customer_id, base_seed=base_seed, as_of=acquisition_date, joint=joint, meter_first=True
    )


def _claim_or_draw_premise(customer_id, segment, acquisition_date, base_seed, premise_joint,
                           claim_premise):
    """The home this account holds: a claimed stock slot for a domestic point, else its own draw."""
    if claim_premise is not None and segment == "resi":
        return claim_premise(customer_id)
    return _draw_dwelling(
        customer_id,
        segment=segment,
        acquisition_date=acquisition_date,
        base_seed=base_seed,
        joint=premise_joint,
    )


def fuel_arrangement(premise, customer_id: str, base_seed: int) -> str:
    """"dual", "electricity" or "gas": what this home buys from us, read off its own gas meter.

    No premise, or no gas meter (`DrawnPremise.commodity`), is electricity only. Its own substream,
    so it moves nothing else the draw produces.
    """
    if premise is None or getattr(premise, "commodity", None) != "gas":
        return "electricity"
    rng = _substream(base_seed, f"{customer_id}:fuel_arrangement")
    if rng.random() < P_DUAL_GIVEN_GAS:
        return FUEL_DUAL
    return "gas" if rng.random() < P_GAS_LEG_GIVEN_SPLIT else "electricity"


def _draw_one(
    rng: random.Random,
    customer_id: str,
    acquisition_date: dt.date,
    segment_weights: Mapping[str, float],
    commodity_weights: Optional[Mapping[str, float]],
    band_weights: Mapping[str, float],
    region: str,
    base_seed: int,
    assign_cohorts: bool = False,
    premise_joint: Optional[Mapping] = None,
    claim_premise: Optional[Callable[[str], "DrawnPremise"]] = None,
) -> SyntheticCustomer:
    segment = _weighted_choice(rng, segment_weights)
    # ONE UNIFORM IS STILL CONSUMED where the retired commodity coin drew, so band, EAC and payment
    # method keep their values and the fuel is the one variable that moves. Explicit weights (the
    # campaign's ELECTRICITY_ONLY) still decide the fuel themselves.
    if commodity_weights is not None:
        commodity = _weighted_choice(rng, commodity_weights)
    else:
        rng.random()
        commodity = None
    band = _weighted_choice(rng, band_weights)
    if commodity is None:
        # The dwelling draw is on its own substream (or a positional stock claim), so drawing it
        # before the EAC changes nothing about either.
        premise = _claim_or_draw_premise(
            customer_id, segment, acquisition_date, base_seed, premise_joint, claim_premise)
        arrangement = fuel_arrangement(premise, customer_id, base_seed)
        commodity = "electricity" if arrangement == FUEL_DUAL else arrangement
    else:
        premise = None
        arrangement = None
    low, high = TDCV_BANDS_KWH[commodity][band]
    eac = round(rng.uniform(low, high), 1)
    # ONE PAYMENT METHOD PER HOUSEHOLD (2026-10-26). The draw is still taken, so every later value on
    # this stream is byte-identical, but the label comes from the channel the world's payments run on
    # (`payment_channel_for_customer`). It was a second independent 72% draw that agreed with the
    # world's for 60% of households, so any per-payment-method grouping of the roster could not
    # find a real difference.
    rng.random()
    payment_method = ("direct_debit"
                      if payment_channel_for_customer(customer_id, commodity) is PaymentChannel.DIRECT_DEBIT
                      else "other")
    # DEFAULT OFF (assign_cohorts=False): `cohort` stays None and every prior
    # field/draw above is untouched, so the byte-identical-by-default guarantee
    # holds structurally -- `assign_cohort()` draws from its OWN named substream
    # (keyed on customer_id, never `rng`), so calling it here can never perturb
    # this function's own draw sequence either way (C-S2 isolation).
    cohort = assign_cohort(customer_id, base_seed, region=region) if assign_cohorts else None
    # B12: the world's dwelling, drawn from the published stock joint. Not optional
    # and not flagged -- a drawn home HAS a home, and the alternative (no dwelling of
    # the world's own) is what let the supplier's approximation stand in as the
    # world's ground truth. Its substream is isolated, so the acquisition draw above
    # is byte-identical to before this field existed
    # (`test_the_dwelling_draw_does_not_perturb_the_acquisition_stream`).
    # PB2 step 1 (the join key): when the caller supplied a premise STOCK, the
    # acquisition was won AT a premise claimed out of that stock, and the claimed
    # premise -- carrying its `P####` stock id -- is the one the account holds. The
    # per-customer mint below is then NOT reached, which is the whole repair: a
    # minted premise is keyed on the customer that caused it to exist, so the
    # "join key" it produces is the customer id relabelled (R15 tautology).
    # A claim is made ONLY for a domestic point, because only a domestic point has a
    # dwelling in this stock (`_draw_dwelling` returns None for SME/I&C, and the
    # stock is an England HOUSING-stock draw). Claiming for a non-resi point would
    # burn a premise that no account then holds -- it would leave the remainder
    # quietly short by a premise that is neither won nor unwon.
    if arrangement is None:
        premise = _claim_or_draw_premise(
            customer_id, segment, acquisition_date, base_seed, premise_joint, claim_premise)
    return SyntheticCustomer(
        customer_id=customer_id,
        acquisition_date=acquisition_date.isoformat(),
        segment=segment,
        commodity=commodity,
        payment_method=payment_method,
        consumption_band=band,
        eac_kwh=eac,
        region=region,
        cohort=cohort,
        premise=premise,
        fuel_arrangement=arrangement,
        # DRAWN AGAINST THE PUBLISHED GB PENETRATION FOR THE ACQUISITION YEAR, on its own RNG
        # substream (C-S2) so adding it leaves every other drawn attribute byte-identical. The
        # curve is `simulation.premise_population.smart_meter_penetration` -- DESNZ Q4 2024 Smart
        # Meters Statistics Table 5a, 10.6% (2016) to 68.9% (2024) -- which the world already
        # used for read cadence. No new constant, and no second interpolation of one series.
        #
        # R13: this is a BASELINE fidelity change, not a curriculum one. It moves the world
        # toward the published national series and was decided blind to company P&L -- it makes
        # the company's book HARDER to serve cheaply, not easier, because a smart meter means the
        # supplier can no longer bill an estimate and hope.
        smart_meter=_draw_smart_meter(customer_id, base_seed, acquisition_date.year, segment),
        # C6 (CHOICE_AND_CHANNEL_ROADMAP.md): the route the account OPENED by, which decides the
        # product it opens on. `None` for every arrival the published record cannot speak for,
        # which is still most of them -- see `_draw_tariff_type`, and note that `None` here is a
        # declared silence and NOT the `"fixed"` label the 2026-08-28 determination refused.
        # Own RNG substream, so every attribute drawn above is byte-identical to before it existed.
        tariff_type=_draw_tariff_type(customer_id, base_seed, acquisition_date.year, segment),
        **_coordinate_fields(customer_id, base_seed, region),
    )


def _coordinate_fields(customer_id: str, base_seed: int, region: str) -> dict:
    """`{"lat": ..., "lon": ..., "output_area": ...}` for this household, or all None.

    LAZY IMPORT, for the same reason `_draw_dwelling` imports `premise_population` lazily: the
    frame is a committed CSV this module has no other reason to read, and the siting module names
    this one in its own REUSE block, so importing it at module scope would be a cycle.

    Its substream is this module's by NAME ONLY -- `household_siting._substream` is keyed on
    (its own stream name, customer_id, base_seed) and consumed by nothing else, so siting a
    household cannot move a single value of the acquisition sequence above
    (`test_the_siting_draw_does_not_perturb_the_acquisition_stream`).
    """
    from simulation.household_siting import coordinate_for_customer, output_area_for_customer

    sited = coordinate_for_customer(customer_id, base_seed, region)
    if sited is None:
        return {"lat": None, "lon": None, "output_area": None}
    return {"lat": sited[0], "lon": sited[1],
            "output_area": output_area_for_customer(customer_id, base_seed, region)}


def iter_acquisition_events(
    base_seed: int,
    start_year: int = DEFAULT_START_YEAR,
    end_year: int = DEFAULT_END_YEAR,
    acquisitions_per_year_lambda: float = DEFAULT_ACQUISITIONS_PER_YEAR_LAMBDA,
    segment_weights: Optional[Mapping[str, float]] = None,
    commodity_weights: Optional[Mapping[str, float]] = None,
    band_weights: Optional[Mapping[str, float]] = None,
    region: str = _PLACEHOLDER_REGION,
    assign_cohorts: bool = False,
    draw_region: bool = False,
    premise_stock: Optional[Sequence["DrawnPremise"]] = None,
    premise_stock_fn: Optional[Callable[[int], Sequence["DrawnPremise"]]] = None,
    seasonal_dates: bool = False,
) -> Iterator[SyntheticCustomer]:
    """Yield synthetic acquisition EVENTS one at a time, in date order
    (C-S1 event-arrival tolerance: a consumer must NOT assume batch
    completeness). Deterministic in `base_seed`.

    Per year in [start_year, end_year], draws a Poisson(lambda) count of new
    acquisitions, each on a drawn day-of-year, each with anchored DD/consumption
    attributes and placeholder segment/region. All draws come from this
    subsystem's own isolated substream.

    `assign_cohorts` (default False, SEGMENTATION_GENERATOR_BUILD_PLAN.md step 1):
    when True, each yielded customer also carries its SIM-truth `Cohort` (the
    12-axis population-coverage taxonomy). Default OFF so existing callers see a
    byte-identical stream -- proven by `test_cohort_draw_default_off_is_byte_
    identical`.

    `draw_region` (default False, ACTIVATION §1): when True each customer's region
    is drawn from the director-set curriculum marginal via `draw_region_for_
    customer()` instead of the `_PLACEHOLDER_REGION` literal — the R10-placeholder
    closure the activation core needs so the coverage report/gate can judge the
    region axis on real cells. Default OFF preserves the byte-identical placeholder
    stream (`test_region_is_explicit_placeholder_not_fabricated`); when True the
    OBSERVABLE region equals the cohort region for the same customer (same
    substream, see `draw_region_for_customer`). An explicit `region` override is
    ignored while `draw_region=True`.

    `premise_stock` (default None, PB2 step 1 -- the join key): the world's drawn
    premise stock (`premise_population.draw_premise_population`). When supplied,
    each acquisition CLAIMS a premise out of that stock without replacement, so the
    account it creates is an account AT a stock premise and carries that premise's
    `P####` id. `book_premise_ids ⊆ stock_premise_ids` then becomes a set relation
    over ONE key, which is what makes PB2 exit (d) measurable at all -- and the
    premises never claimed are the UNWON REMAINDER (`unwon_remainder()`), the object
    the ruling's "won, never assigned" needs in order to be falsifiable.

    Default None preserves the per-customer premise MINT and therefore a
    byte-identical stream (`test_default_off_is_byte_identical`). The mint is what
    PB2's FRAME pass called the false join key: `_draw_dwelling` is keyed on the
    `customer_id`, so the minted `premise_id` IS the customer id, its intersection
    with the drawn stock is empty, and a subset control over it can only ever be
    trivially false or tautologically true.

    RAISES if the stock cannot cover the draw (`ValueError`) -- a book larger than
    the world it was won out of is a defect, never a silently truncated book
    (R15 fail-closed).

    `premise_stock_fn(year) -> Sequence[DrawnPremise]` (default None, PB2 step 3) is
    the PER-YEAR form of the same claim, and it exists because `as_of` is not a
    detail. `draw_premise` reads it twice -- the meter cadence is drawn against
    `smart_read_share(as_of.year)` and the EPC lodgement uniformly over the ten
    years before it -- so ONE stock spanning a decade models a country where no
    meter ever got smarter and no certificate was ever re-lodged. That is strictly
    less faithful than the per-acquisition mint it replaces, which is the one
    direction R13 forbids. With `premise_stock_fn`, acquisition `i` of year `Y`
    claims slot `i - 1` of `Y`'s own stock: POSITIONAL, so membership does not move
    when the stock grows (`PB2_JOIN_KEY_BUILD.md` §5 recorded that the flat
    `premise_stock` shuffle above re-rolls the book whenever `n` changes, and named
    fixing it as step 3's job -- this is that fix).

    `seasonal_dates` (default False, 2026-10-03): when True, each year's acquisition days are
    drawn in proportion to that year's published GB domestic switches by month
    (`GB_DOMESTIC_TRANSFERS_BY_MONTH_THOUSANDS`) instead of uniformly. Real switching is lowest
    in January and highest in October. Off by default so the stream stays byte-identical.

    The two are MUTUALLY EXCLUSIVE and supplying both raises. They are one mechanism
    with two shapes, not two mechanisms: `premise_stock` remains the flat form that
    step 1 shipped and its callers keep, `premise_stock_fn` is what a multi-year
    world uses.
    """
    if premise_stock is not None and premise_stock_fn is not None:
        raise ValueError(
            "premise_stock and premise_stock_fn are two shapes of one claim; supply "
            "one. The flat stock is shuffled across the whole draw and the per-year "
            "one is positional within a year, so honouring both would mean claiming "
            "each premise twice."
        )
    segment_weights = segment_weights or DEFAULT_SEGMENT_WEIGHTS
    # commodity_weights=None: each account takes its home's fuel arrangement (`fuel_arrangement`).
    band_weights = band_weights or DEFAULT_BAND_WEIGHTS
    # Load the curriculum ONCE (not per customer) when drawing regions.
    region_curriculum = _load_cohort_curriculum() if draw_region else None
    # Fit the published stock joint ONCE per stream, not per customer: the raking is
    # 168 cells of iterative proportional fitting and it is identical for every
    # premise. Passed down to `_draw_dwelling`, which is why `draw_premise` takes a
    # `joint` at all.
    from simulation.premise_population import raked_joint

    premise_joint = raked_joint()

    # PB2 step 1: the claim order over the stock. Drawn ONCE per stream from this
    # subsystem's OWN named substream (C-S2) -- never from `rng` below, so switching
    # the stock on does not perturb the acquisition sequence itself, exactly as the
    # cohort and dwelling draws are isolated.
    claim_order: Optional[List["DrawnPremise"]] = None
    if premise_stock is not None:
        claim_order = list(premise_stock)
        _substream(base_seed, f"{PREMISE_CLAIM_SALT}:{len(claim_order)}").shuffle(claim_order)
    claimed = 0

    def _claim(cid: str) -> "DrawnPremise":
        nonlocal claimed
        assert claim_order is not None
        if claimed >= len(claim_order):
            raise ValueError(
                f"premise stock exhausted at acquisition {cid}: the draw wants more "
                f"than {len(claim_order)} domestic premises. A book cannot be larger "
                f"than the world it was won out of -- raise the stock (PB2's derived "
                f"floor is ceil(5.8324 x N_book) premises), never truncate the book."
            )
        premise = claim_order[claimed]
        claimed += 1
        return premise

    rng = _substream(base_seed)
    for year in range(start_year, end_year + 1):
        n = _poisson(rng, acquisitions_per_year_lambda)
        # PB2 step 3: this year's own stock, at this year's `as_of`. Resolved ONCE per
        # year and only when a year actually draws -- most years of a Poisson(1.0)
        # trickle draw nothing, and a stock nobody claims from is a decade of premise
        # draws nothing reads.
        year_stock: Optional[Sequence["DrawnPremise"]] = None
        if premise_stock_fn is not None and n:
            year_stock = premise_stock_fn(year)

        def _claim_in_year(cid: str, _i: int = 0, _stock=None) -> "DrawnPremise":
            if _i >= len(_stock):
                raise ValueError(
                    f"premise stock exhausted at acquisition {cid}: year {year} drew "
                    f"{n} acquisitions into a stock of {len(_stock)}. A book cannot be "
                    f"larger than the world it was won out of -- raise the stock, "
                    f"never truncate the book."
                )
            return _stock[_i]

        # Draw each acquisition's day-of-year, then sort so events arrive in
        # chronological order within the year.
        days_in_year = (dt.date(year, 12, 31) - dt.date(year, 1, 1)).days
        day_offsets = sorted(rng.randint(0, days_in_year) for _ in range(n))
        if seasonal_dates:
            # The uniform draw above is still CONSUMED, so `rng` reaches `_draw_one` in the same
            # state and every attribute of acquisition i is byte-identical. Only the date moves,
            # which is what lets a run with this on be read as a one-variable change.
            day_offsets = _seasonal_day_offsets(base_seed, year, n)
        for i, offset in enumerate(day_offsets, start=1):
            acq_date = dt.date(year, 1, 1) + dt.timedelta(days=offset)
            cid = f"SYN-{year}-{i:03d}"
            if year_stock is not None:
                # Bound per acquisition so the slot is `i - 1` and nothing else: a
                # POSITIONAL claim, so this account's home does not move when the
                # stock grows or when another year draws a different count.
                claim_fn = functools.partial(
                    _claim_in_year, _i=i - 1, _stock=year_stock
                )
            elif claim_order is not None:
                claim_fn = _claim
            else:
                claim_fn = None
            cust_region = (
                draw_region_for_customer(cid, base_seed, region_curriculum)
                if draw_region
                else region
            )
            yield _draw_one(
                rng,
                customer_id=cid,
                acquisition_date=acq_date,
                segment_weights=segment_weights,
                commodity_weights=commodity_weights,
                band_weights=band_weights,
                region=cust_region,
                base_seed=base_seed,
                assign_cohorts=assign_cohorts,
                premise_joint=premise_joint,
                claim_premise=claim_fn,
            )


def draw_population(base_seed: int, **kwargs) -> List[SyntheticCustomer]:
    """Convenience: materialise the full synthetic cohort as an ordered list.

    Prefer `iter_acquisition_events()` where the consumer can process events
    as they arrive (C-S1). This batch form is for tests and callers that
    genuinely need the whole cohort at once.
    """
    return list(iter_acquisition_events(base_seed, **kwargs))


# ═══════════════════════════════════════════════════════════════════════════
# PB2 -- THE UNWON REMAINDER AND THE SUBSET CONTROL
#
# The remainder is the premises the world drew and the company never acquired.
# It is WORLD TRUTH with no company-side name: a supplier does not hold a list
# of the households it has not signed (PB2_UNWON_REMAINDER_FRAME.md §2, the
# bottom row of its table). Everything below is therefore SIM-side and must
# never cross `company/interfaces/sim_interface.py` -- same rule as `cohort`
# and `premise` above, and for the same reason.
#
# `subset_verdict` is the CONTROL, written as a function so that any tool and
# the tests judge the SAME predicate rather than two re-derivations of it
# (the convention `premise_population.observed_shares` already sets).
# ═══════════════════════════════════════════════════════════════════════════


def unwon_remainder(
    stock: Sequence["DrawnPremise"], book: Sequence[SyntheticCustomer]
) -> Tuple["DrawnPremise", ...]:
    """The drawn premises no account in `book` sits at, in stock order.

    WORLD TRUTH. The company has no object for these premises at all.

    Matched by VALUE, not by `premise_id`: the id is positional (`P0000` exists in
    every world), so an id-only match would count this world's `P0000` as won
    because some other world's `P0000` is in the book. See `subset_verdict`'s
    `foreign_world` clause.
    """
    won = {c.premise for c in book if c.premise is not None}
    return tuple(p for p in stock if p not in won)


def subset_verdict(
    stock: Sequence["DrawnPremise"], book: Sequence[SyntheticCustomer]
) -> Dict[str, object]:
    """PB2 exit (d): is the opening book a GENUINE subset of the drawn stock?

    Returns a verdict dict; `ok` is True only if every clause below holds. The
    clauses exist because a subset assertion passes trivially on a broken world,
    and each named failure here is one of R15's three killer shapes:

    * `book_empty` -- FAIL-OPEN. The empty set is a subset of anything, so a bare
      `book_ids <= stock_ids` returns True on a book that does not exist. It would
      have passed on the 2016 window today, where the draw yields zero accounts.
    * `remainder_empty` -- FAIL-OPEN, and the one that matters most. If every drawn
      premise was won there is no losing, so "subset" carries no information: it is
      the `|book| == |stock|` tautology the DISCOVER pass found on today's seam.
    * `outside_stock` -- the real claim. A book premise that is not a stock member
      means the account was MINTED rather than won. This is the clause that REDs on
      the pre-repair path, where the premise id is the customer id relabelled.
    * `foreign_world` -- a book premise whose id NAMES a stock slot but whose
      dwelling is a different dwelling. `premise_id` is POSITIONAL, not identity-
      bearing: `draw_premise_population` mints `P0000..P{n-1}` for every base_seed,
      so two unrelated worlds share an id set entirely. An id-only subset check
      therefore cannot tell "won at P0054 of THIS world" from "won at P0054 of some
      other world" -- the wrong-subject shape at one remove. Membership is decided
      by VALUE, and this clause reports the slots that collided.
    * `double_won` -- two accounts at one premise. Not a subset violation in set
      terms, which is exactly why it needs its own clause: `{P1} <= {P1, P2}` is
      True however many times P1 was sold.

    DECLARED, BOUNDED EXCLUSION: the subject is the DOMESTIC book only. A drawn
    SME/I&C point carries no dwelling by construction (`_draw_dwelling` returns
    None for non-resi) and the stock is an England housing-stock draw, so a
    non-domestic account is not a candidate for membership. The count is reported
    as `n_non_domestic` rather than dropped silently -- an exclusion that is
    declared and bounded, never one that quietly makes the verdict green. The 13
    hand-authored `CUSTOMERS` are excluded structurally: they are not in `book`,
    they predate the stock, and they have no premise.
    """
    domestic = [c for c in book if c.premise is not None]
    by_id = {p.premise_id: p for p in stock}
    book_ids = [c.premise.premise_id for c in domestic]
    seen: Dict[str, int] = {}
    for pid in book_ids:
        seen[pid] = seen.get(pid, 0) + 1

    # Membership is decided by VALUE, not by the id alone -- see `foreign_world`.
    outside = sorted({pid for pid in book_ids if pid not in by_id})
    foreign = sorted(
        {
            c.premise.premise_id
            for c in domestic
            if c.premise.premise_id in by_id and by_id[c.premise.premise_id] != c.premise
        }
    )
    double = sorted(pid for pid, n in seen.items() if n > 1)
    remainder = unwon_remainder(stock, domestic)

    failures: List[str] = []
    if not domestic:
        failures.append("book_empty")
    if not remainder:
        failures.append("remainder_empty")
    if outside:
        failures.append("outside_stock")
    if foreign:
        failures.append("foreign_world")
    if double:
        failures.append("double_won")

    return {
        "ok": not failures,
        "failures": failures,
        "n_stock": len(by_id),
        "n_book_domestic": len(domestic),
        "n_non_domestic": len(book) - len(domestic),
        "n_remainder": len(remainder),
        "outside_stock": outside,
        "foreign_world": foreign,
        "double_won": double,
        # The win rate the book actually realised against the stock it was drawn
        # from. A DIAGNOSTIC (R12), never a target -- PB2's derived funnel floor
        # says this should approach 17.1% once the funnel decides wins (PB3), and
        # it is reported so that drift is VISIBLE, not so that it can be tuned.
        "realised_take_rate": (len(domestic) / len(by_id)) if by_id else None,
    }


# ═══════════════════════════════════════════════════════════════════════════
# SEGMENTATION GENERATOR — step 1 (SIM cohort draw) + step 2 (tenure→adoption
# gating), per docs/design/SEGMENTATION_GENERATOR_BUILD_PLAN.md and the
# CANONICAL WALL RULING (docs/design/SEGMENTATION_RECONCILIATION_FRAME.md §0):
# segmentation ground truth lives ENTIRELY behind the wall. Every attribute
# below is HIDDEN SIM TRUTH -- it must NEVER cross
# `company/interfaces/sim_interface.py`. Nothing in this section is imported
# by, or importable from, `company/*` or `saas/*` (WALL DISCIPLINE, this
# module's own top-of-file rule; verified by `tools/epistemic_verifier`).
#
# CURRICULUM (R13): the five director-set values below are read LIVE from
# `docs/design/segmentation_curriculum_v1.json` every call (never hardcoded
# here) -- a curriculum change is one versioned edit to that file, never a
# code change. Axis LEVELS (the taxonomy itself) and the observed-block
# conditional SHAPES are structural, not curriculum, and stay in code.
# ═══════════════════════════════════════════════════════════════════════════

COHORT_STREAM_NAME = "W2_2_cohort_draw"
_CURRICULUM_PATH = Path(__file__).resolve().parents[1] / "docs" / "design" / "segmentation_curriculum_v1.json"

_curriculum_cache: Optional[dict] = None


def _load_cohort_curriculum(path: Optional[Path] = None) -> dict:
    """Read the director-set curriculum JSON (R13). Cached per-process (the
    file is director-edited between runs, not mid-run); pass `path` to bypass
    the cache in tests. Raises if the file is missing/malformed -- an absent
    curriculum is a FAILED read (R15 fail-closed), never a silent default that
    would let an unset director dial pass as a value."""
    global _curriculum_cache
    if path is not None:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    if _curriculum_cache is None:
        with open(_CURRICULUM_PATH, "r", encoding="utf-8") as f:
            _curriculum_cache = json.load(f)
    return _curriculum_cache


#: Segments whose meters are half-hourly settled by mandate rather than by rollout: BSC P272
#: made HH settlement compulsory for I&C sites above 100kW from 2014, so they were metered that
#: way before the domestic programme began. Drawing them against a domestic penetration curve
#: would model a large industrial site waiting its turn in a household rollout.
#:
#: NAMED FROM THE VOCABULARY, not written out. The first draft carried the literal pair
#: `("I&C", "IC")` to catch both spellings, and `tools/segment_case_guard.py` refused the commit
#: for it -- correctly, because a second spelling handled locally is how one segment becomes two
#: over time. `normalise_segment` is the single place that knows the aliases.
_MANDATED_HH_SEGMENTS = (INDUSTRIAL_AND_COMMERCIAL,)


# WHO HOLDS A SMART METER, BY TENURE. EHS 2022-23 energy report, Annex Table 3.7 (electricity), full
# household sample, England, thousands of households: (have an electricity smart meter, all).
# docs/market_research/back_billing_and_liability.md s.19. Social rented is local authority plus
# housing association, summed from the counts (862 + 1,249 of 1,531 + 2,475).
EHS_2022_23_ELECTRICITY_SMART_BY_TENURE: Dict[TenureType, Tuple[int, int]] = {
    TenureType.OWNER_OCCUPIER: (8_869, 15_805),
    TenureType.PRIVATE_RENTER: (1_975, 4_595),
    TenureType.SOCIAL_RENTER: (2_111, 4_006),
}
EHS_2022_23_ELECTRICITY_SMART_ALL_HOUSEHOLDS = (12_955, 24_406)

#: ON since S6 of the switch order (docs/staging/records/SEAT_RECORD_THE_DEFAULT_OFF_SWITCHES_AND_THE_ORDER_THEY_FLIP_IN_2026-11-24.md),
#: flipped on EHS fidelity after the S5 book, never on that book's answer. A private renter is drawn
#: smart at about 0.81x the national curve, and the national mean holds. Off is kept as the one-variable
#: arm the grade is read against (SEAT_PREREG_THE_SMART_METER_TENURE_TILT_ON_THE_BOOK_AFTER_S5_2026-12-02.md).
SMART_METER_TILTED_BY_TENURE = True


def smart_meter_tenure_ratio(tenure: TenureType) -> float:
    """This tenure's smart share over the national one, normalised so the world's tenure mix keeps
    the national mean. The ratio is read in 2022-23 only and held across the rollout: a stated
    belief, GAP in s.19."""
    from simulation.household_segments import TENURE_POPULATION_SHARE

    def share(t: TenureType) -> float:
        yes, all_ = EHS_2022_23_ELECTRICITY_SMART_BY_TENURE[t]
        return yes / all_

    mean = sum(w * share(t) for t, w in TENURE_POPULATION_SHARE.items())
    return share(tenure) / mean


def _draw_smart_meter(customer_id: str, base_seed: int, year: int, segment: str) -> bool:
    """Does this drawn supply point have a smart (or HH) meter at acquisition?

    Deterministic per customer and independent of draw ORDER, so a customer's meter does not
    change when the book around it grows -- the same C-S2 property `_cohort_substream` exists
    for, and the same one the CLV lifetime fix cited when it removed an identifier-dependence
    from valuation.
    """
    if normalise_segment(segment, default=None) in _MANDATED_HH_SEGMENTS:
        return True
    from simulation.premise_population import smart_meter_penetration

    roll = _cohort_substream(customer_id, base_seed, "smart_meter").random()
    share = smart_meter_penetration(int(year))
    if SMART_METER_TILTED_BY_TENURE:
        # Tenure is the HOME's: a gas leg (`C1g`) reads its household's tenure, so one home is never
        # an owner on electricity and a renter on gas.
        from simulation.household import household_of

        tenure = tenure_for_customer(household_of(customer_id))
        share = min(1.0, share * smart_meter_tenure_ratio(tenure))
    return roll < share


def _draw_tariff_type(
    customer_id: str, base_seed: int, year: int, segment: str
) -> Optional[str]:
    """Which product this acquisition OPENS on — C6, `simulation/arrival_route.py`.

    An account opens by a switch (the household chose a deal, so a fixed term) or by a move-in (a
    deemed contract arises automatically with the incumbent, at default-tariff rates). The second
    route did not exist in this world at all, which
    `docs/market_research/gb_domestic_default_tariff_share_2016_2025.md` §4 named as the cause of
    the world's generated SVT share sitting below the published one in every comparable year.

    RETURNS `None` FOR EVERYTHING IT CANNOT ESTABLISH, and `None` is not `"fixed"`.
    `DRAWN_BOOK_TARIFF_TYPE_FIDELITY_DETERMINATION.md` refused labelling the unlabelled remainder
    and this does not overturn that -- it labels ONLY the arrivals whose product is settled by the
    licence's deemed-contract scheme, and leaves the rest exactly as silent as it found them.

    DOMESTIC ONLY. `simulation/svt_rates.py` is the Ofgem DOMESTIC default tariff cap and an SME or
    I&C site has no default tariff to arrive on; `renewals.build_renewal_schedule` makes the same
    carve-out at its own SVT branch. The anchor is an England HOUSING survey, so the scope of the
    source and the scope of the branch are the same scope rather than two that happen to agree.

    Its own named substream (C-S2), so adding it leaves every other drawn attribute byte-identical
    -- the same isolation `_draw_smart_meter` above uses and for the same reason.
    """
    if normalise_segment(segment, default=None) != "resi":
        return None
    from simulation.arrival_route import arrival_tariff_type
    from simulation.household_segments import tenure_for_customer

    roll = _cohort_substream(customer_id, base_seed, "arrival_route").random()
    return arrival_tariff_type(roll, int(year), tenure_for_customer(customer_id))


def _cohort_substream(customer_id: str, base_seed: int, axis: str) -> random.Random:
    """An ISOLATED `random.Random` for one cohort AXIS of one customer,
    seeded from a stable sha256 of (COHORT_STREAM_NAME, axis, customer_id,
    base_seed) -- C-S2. Distinct from `_substream()` above (a different
    stream NAME entirely) and keyed per-customer (not sequential), so
    `assign_cohort()` is callable standalone, in any order, for any
    customer_id -- including the 24 hand-authored customers this module
    never draws acquisitions for -- without perturbing `iter_acquisition_
    events()`'s own sequential substream in any way."""
    return substream(COHORT_STREAM_NAME, f"{axis}::{customer_id}", base_seed)


# ---------------------------------------------------------------------------
# Axis taxonomy (docs/market_research/population_coverage/cohort_schema.json).
# Structural, not curriculum -- a taxonomy change is a schema change, tracked
# there, not a curriculum edit.
# ---------------------------------------------------------------------------
TENURE_LEVELS: Tuple[str, ...] = ("own_outright", "own_mortgage", "private_rent", "social_rent")
ACCOMMODATION_LEVELS: Tuple[str, ...] = ("detached", "semi", "terraced", "flat", "caravan")
CARS_LEVELS: Tuple[str, ...] = ("0", "1", "2plus")
NSSEC_LEVELS: Tuple[str, ...] = ("higher", "intermediate", "routine_semi", "unemployed_student")
HEATING_FUEL_LEVELS: Tuple[str, ...] = (
    "mains_gas", "mixed", "electric", "oil", "lpg_bottled", "heat_network", "other_offgas",
)

# ---------------------------------------------------------------------------
# TENURE RECONCILIATION (BUILD_PLAN step 2's ⚠ "reconcile the two tenure
# representations FIRST"). `simulation.household_segments.tenure_for_customer`
# is the EXISTING deterministic 3-level draw (owner_occupier/private_renter/
# social_renter), already relied on by 370+ test references and by
# `customer_events.py`'s live churn-tenure adjustment. Rather than drawing a
# SECOND, independent 4-level tenure (which could disagree with the first for
# the same customer_id -- exactly the reconciliation risk flagged), the cohort
# tenure is a strict REFINEMENT: it calls tenure_for_customer() as the anchor
# and, only for OWNER_OCCUPIER, splits it into own_outright/own_mortgage via
# its own named substream. private_rent/social_rent map 1:1. This guarantees
# `collapse_cohort_tenure(cohort_tenure_for_customer(cid, seed)) ==
# tenure_for_customer(cid)` for EVERY customer_id, ALWAYS -- tenure_for_
# customer stays the deterministic fallback/source of truth for the hand-
# authored + SYN customers, exactly as the BUILD_PLAN requires.
#
# The outright/mortgage split (35%/30% of the 65% owner-occupier share) is the
# SAME EHS 2023-24 anchor already cited in household_segments.py's own
# TENURE_POPULATION_SHARE docstring -- not a new figure.
# ---------------------------------------------------------------------------
_OWNER_OUTRIGHT_SHARE_WITHIN_OWNERS = 35.0 / 65.0  # EHS 2023-24: 35% outright of 65% owner-occupier

_TENURE_TYPE_TO_COHORT: Dict[TenureType, str] = {
    TenureType.PRIVATE_RENTER: "private_rent",
    TenureType.SOCIAL_RENTER: "social_rent",
}
_COHORT_TO_TENURE_TYPE: Dict[str, TenureType] = {
    "private_rent": TenureType.PRIVATE_RENTER,
    "social_rent": TenureType.SOCIAL_RENTER,
    "own_outright": TenureType.OWNER_OCCUPIER,
    "own_mortgage": TenureType.OWNER_OCCUPIER,
}


def cohort_tenure_for_customer(customer_id: str, base_seed: int) -> str:
    """The cohort-schema (4-level) tenure for `customer_id` -- a deterministic
    REFINEMENT of `tenure_for_customer()`, never a second independent draw
    (see module note above). Stable for a given (customer_id, base_seed)."""
    base = tenure_for_customer(customer_id)
    if base in _TENURE_TYPE_TO_COHORT:
        return _TENURE_TYPE_TO_COHORT[base]
    # OWNER_OCCUPIER: refine via its own named substream.
    rng = _cohort_substream(customer_id, base_seed, "tenure_owner_split")
    return "own_outright" if rng.random() < _OWNER_OUTRIGHT_SHARE_WITHIN_OWNERS else "own_mortgage"


def collapse_cohort_tenure(cohort_tenure: str) -> TenureType:
    """Collapse a 4-level cohort tenure back to the 3-level `TenureType` --
    the round-trip that proves the reconciliation (own_outright/own_mortgage
    -> OWNER_OCCUPIER; private_rent/social_rent map 1:1)."""
    return _COHORT_TO_TENURE_TYPE[cohort_tenure]


# ---------------------------------------------------------------------------
# The COUPLED OBSERVED BLOCK: accommodation/cars/nssec sampled from
# P(A|T)·P(C|T)·P(S|T) given the tenure spine T (cohort_schema.json's "block"),
# and heating_fuel from P(fuel|region). All four are the OBSERVED Census 2021
# E&W conditionals the commons has held since 2026-07-20
# (`docs/market_research/population_coverage/crosstabs.json`: RM003 accom x
# tenure, RM131 tenure x cars, RM138 tenure x NS-SEC, TS046 fuel x region, with
# `marginals.json` for the Bayes inversions), banded to the cohort levels by the
# commons' own banding (`build_value_frontier.py`). They replace hand-set
# national-times-tilt SHAPES whose national base was itself off (oil 0.02 vs
# 0.035, heat networks 0.03 vs 0.009), so the tilts drew Wales 61% mains gas
# against Census 72% and London 11% heat network against 3.4%.
# Derived on first use, not transcribed, so the table cannot drift from its source.
# A missing or malformed commons file RAISES (R15): there is no fallback shape.
# ---------------------------------------------------------------------------

_POPULATION_COVERAGE_DIR = (
    Path(__file__).resolve().parents[1] / "docs" / "market_research" / "population_coverage"
)

_TENURE_BAND = {
    "Owned: Owns outright": "own_outright",
    "Owned: Owns with a mortgage or loan or shared ownership": "own_mortgage",
    "Rented: Private rented or lives rent free": "private_rent",
    "Rented: Social rented": "social_rent",
}
_ACCOMMODATION_BAND = {
    "Whole house or bungalow: Detached": "detached",
    "Whole house or bungalow: Semi-detached": "semi",
    "Whole house or bungalow: Terraced": "terraced",
    "Flat, maisonette or apartment": "flat",
    "A caravan or other mobile or temporary structure": "caravan",
}
_CARS_BAND = {
    "No cars or vans in household": "0",
    "1 car or van in household": "1",
    "2 or more cars or vans in household": "2plus",
}
# The ONS NS-SEC THREE-CLASS version: class 1 "Higher managerial, administrative and professional
# occupations" is analytic classes 1-2 (L1-L6), class 2 "Intermediate" is 3-4 (L7-L9), class 3
# "Routine and manual" is 5-7 (L10-L13); L14 and L15 sit outside it. The commons builder
# (`build_value_frontier.py`) bands L4-L6 as intermediate instead, which halves "higher" to 0.16;
# this follows the published collapse whose name the level carries.
_NSSEC_BAND = {
    "L1, L2 and L3: Higher managerial, administrative and professional occupations": "higher",
    "L4, L5 and L6: Lower managerial, administrative and professional occupations": "higher",
    "L7: Intermediate occupations": "intermediate",
    "L8 and L9: Small employers and own account workers": "intermediate",
    "L10 and L11: Lower supervisory and technical occupations": "routine_semi",
    "L12: Semi-routine occupations": "routine_semi",
    "L13: Routine occupations": "routine_semi",
    "L14.1 and L14.2: Never worked and long-term unemployed": "unemployed_student",
    "L15: Full-time students": "unemployed_student",
}
# "No central heating" (1.48% of E&W) bands to other_offgas, as the commons does.
_HEATING_FUEL_BAND = {
    "Mains gas only": "mains_gas",
    "Two or more types of central heating (not including renewable energy)": "mixed",
    "Two or more types of central heating (including renewable energy)": "mixed",
    "Electric only": "electric",
    "Oil only": "oil",
    "Tank or bottled gas only": "lpg_bottled",
    "District or communal heat networks only": "heat_network",
    "Other central heating only": "other_offgas",
    "Renewable energy only": "other_offgas",
    "Solid fuel only": "other_offgas",
    "Wood only": "other_offgas",
    "No central heating": "other_offgas",
}

# SCOTLAND is not in the E&W cross-tab. Its row is Scotland's Census 2022 UV407 (central heating by
# output area, the pack `weather_cell_weights.pull_scotland` caches), banded to these seven levels
# over the 2,456,487 households WITH central heating, stated as shares. Unlike the E&W bands it
# carries no "no central heating" mass in other_offgas -- a known, small difference in scope.
# Measured and banded in docs/staging/done/SEAT_RESULT_THE_CURRICULUM_NOW_DRAWS_SCOTLAND_AND_THE_REGION_IT_ADMITTED_IS_THE_ONE_WHOSE_HEATING_WAS_MEASURED_2026-09-07.md.
_HEATING_FUEL_SCOTLAND_UV407: Dict[str, float] = {
    "mains_gas": 0.7499, "mixed": 0.0626, "electric": 0.0922, "oil": 0.0519,
    "lpg_bottled": 0.0135, "heat_network": 0.0055, "other_offgas": 0.0243,
}


def _normalised(d: Mapping[str, float]) -> Dict[str, float]:
    total = sum(d.values())
    return {k: v / total for k, v in d.items()}


@functools.lru_cache(maxsize=1)
def _census_block_tables() -> Dict[str, Dict[str, Dict[str, float]]]:
    """The observed conditionals, banded: {"accommodation"|"cars"|"nssec": {tenure: P(.|tenure)},
    "heating_fuel": {region: P(fuel|region)}, "heating_fuel_national": {"": P(fuel)}}."""
    xt = json.loads((_POPULATION_COVERAGE_DIR / "crosstabs.json").read_text(encoding="utf-8"))
    marg = json.loads((_POPULATION_COVERAGE_DIR / "marginals.json").read_text(encoding="utf-8"))

    # RM003 cells are P(tenure | accommodation): weight by the accommodation marginal, then
    # condition on tenure.
    accom_share = {k: v["share"] for k, v in marg["accommodation_type"]["levels"].items()}
    accom: Dict[str, Dict[str, float]] = {t: {} for t in _TENURE_BAND.values()}
    for a_raw, row in xt["accom_x_tenure"]["table"].items():
        a = _ACCOMMODATION_BAND[a_raw]
        for t_raw, p_t_given_a in row.items():
            cell = accom[_TENURE_BAND[t_raw]]
            cell[a] = cell.get(a, 0.0) + p_t_given_a * accom_share[a_raw]

    def by_tenure(table: Mapping[str, Mapping[str, float]], band: Mapping[str, str]):
        out: Dict[str, Dict[str, float]] = {}
        for t_raw, row in table.items():
            cell: Dict[str, float] = {}
            for k_raw, p in row.items():
                cell[band[k_raw]] = cell.get(band[k_raw], 0.0) + p
            out[_TENURE_BAND[t_raw]] = _normalised(cell)
        return out

    # TS046 cells are P(region | fuel): weight by the 12-level fuel marginal, band, condition on
    # region.
    fuel_share = {k: v["share"] for k, v in marg["heating_fuel_type"]["levels"].items()}
    fuel: Dict[str, Dict[str, float]] = {}
    national: Dict[str, float] = {}
    for f_raw, row in xt["heatingfuel_x_region"]["table"].items():
        f = _HEATING_FUEL_BAND[f_raw]
        national[f] = national.get(f, 0.0) + fuel_share[f_raw]
        for region, p_r_given_f in row.items():
            cell = fuel.setdefault(region, {})
            cell[f] = cell.get(f, 0.0) + p_r_given_f * fuel_share[f_raw]
    fuel = {r: _normalised(d) for r, d in fuel.items()}
    fuel["Scotland"] = _normalised(_HEATING_FUEL_SCOTLAND_UV407)

    return {
        "accommodation": {t: _normalised(d) for t, d in accom.items()},
        "cars": by_tenure(xt["tenure_x_cars"]["table"], _CARS_BAND),
        "nssec": by_tenure(xt["tenure_x_nssec"]["table"], _NSSEC_BAND),
        "heating_fuel": fuel,
        "heating_fuel_national": {"": _normalised(national)},
    }


def block_weights_for_tenure(trait: str, tenure: str) -> Dict[str, float]:
    """P(trait | cohort tenure) for trait in accommodation/cars/nssec, from the observed Census
    2021 cross-tab. An unknown tenure raises: every cohort tenure has an observed row."""
    return dict(_census_block_tables()[trait][tenure])


def heating_fuel_national_weights() -> Dict[str, float]:
    """The E&W Census 2021 TS046 fuel marginal, banded to the seven cohort levels."""
    return dict(_census_block_tables()["heating_fuel_national"][""])


def heating_fuel_weights_for_region(region: str) -> Dict[str, float]:
    """P(heating_fuel | region): the observed TS046 conditional for the nine English regions and
    Wales, UV407 shares for Scotland. A region with no observed row (the `UNKNOWN_SYNTHETIC`
    placeholder) draws on the E&W national marginal -- an observed shape, named here, never a
    tilt nobody measured. (Public so the company-discovery twin's own prior can be built
    consistently; per the WALL DISCIPLINE it derives its own copy rather than importing this.)"""
    fuel = _census_block_tables()["heating_fuel"]
    if region in fuel:
        return dict(fuel[region])
    return heating_fuel_national_weights()


# ---------------------------------------------------------------------------
# green_stance / price_sensitivity / channel_pref -- CROSSED (independent),
# drawn straight from the director curriculum marginals (R13). No basis to
# fuse these onto the block (fusion register: residual unmeasurable -> cross,
# the enforced FUSION_BAR_RESIDUAL_v1 gate).
# ---------------------------------------------------------------------------

_CURRICULUM_KEY_BY_AXIS: Dict[str, str] = {
    "green_stance": "green_stance_marginals",
    "price_sensitivity": "price_sensitivity_marginals",
    "channel_pref": "channel_pref_marginals",
}


def _draw_curriculum_axis(customer_id: str, base_seed: int, axis: str, curriculum: dict) -> str:
    marginals = curriculum[_CURRICULUM_KEY_BY_AXIS[axis]]["value"]
    if axis == "price_sensitivity" and sensitivity_level_draw() == "linked":
        return _level_by_engagement_rank(customer_id, marginals)
    rng = _cohort_substream(customer_id, base_seed, axis)
    return _weighted_choice(rng, marginals)


# ---------------------------------------------------------------------------
# Director, 2026-10-08: acquisition selects on each prospect's own responsiveness (option 1), and
# the sensitivity level is drawn either independently of engagement or by rank on it (option 2).
# Both switches live in one curriculum file and neither carries a number.
# ---------------------------------------------------------------------------
ACQUISITION_RESPONSIVENESS_PATH = (
    Path(__file__).resolve().parents[1]
    / "docs" / "design" / "curriculum" / "acquisition_selects_on_own_responsiveness.json"
)

SENSITIVITY_LEVEL_DRAWS: Tuple[str, ...] = ("independent", "linked")


@functools.lru_cache(maxsize=4)
def _acquisition_responsiveness(path: str) -> Tuple[bool, str]:
    """The two switches, read once per path per process. Cached because `_draw_curriculum_axis`
    is on the renewal hot path; the file is director-edited between runs, never mid-run.

    A missing file or an unreadable value RAISES: whether the world selects on responsiveness is
    the director's, and neither answer may be inferred from a file that does not say."""
    loaded = json.loads(Path(path).read_text(encoding="utf-8"))
    on = loaded["activated"]["value"]
    arm = loaded["sensitivity_level_draw"]["value"]
    if not isinstance(on, bool):
        raise ValueError(f"{path}: activated.value must be true or false, got {on!r}")
    if arm not in SENSITIVITY_LEVEL_DRAWS:
        raise ValueError(
            f"{path}: sensitivity_level_draw.value must be one of {SENSITIVITY_LEVEL_DRAWS}, "
            f"got {arm!r}")
    return on, arm


def acquisition_selects_on_own_responsiveness(path: Optional[Path] = None) -> bool:
    """Option 1: does the growth campaign select on each prospect's own engagement and elasticity?"""
    return _acquisition_responsiveness(str(path or ACQUISITION_RESPONSIVENESS_PATH))[0]


def sensitivity_level_draw(path: Optional[Path] = None) -> str:
    """Option 2: `independent` (the level crossed with engagement) or `linked` (by its rank)."""
    return _acquisition_responsiveness(str(path or ACQUISITION_RESPONSIVENESS_PATH))[1]


def _level_by_engagement_rank(customer_id: str, marginals: Mapping[str, float]) -> str:
    """Arm `linked`: the household's sensitivity LEVEL is its engagement percentile, cut at the
    curriculum's own marginals, most engaged = most price-sensitive.

    COMONOTONE, AND THE MARGINALS ARE EXACT BY CONSTRUCTION. `engagement_propensity_for_customer`
    is uniform on [0, 1) across the population (household_segments' own W2_14 note), so cutting it
    at the cumulative shares reproduces 0.30/0.45/0.25 exactly. `_within_segment_sigma` is a
    function of the shares and the weights only, so PRICE_ELASTICITY_SEGMENT_R2 and the 1.26x
    spread are unchanged: this re-orders WHICH households hold a level, never how many or how far.

    THE PROPENSITY, NOT THE PRODUCT WITH THE PAYMENT CHANNEL. The research note's wording is "by
    rank on the engagement propensity", and that is the named latent. Ranking the
    archetype x channel product instead would also hand the level a supplier-observable correlate
    (the payment method), which is a second decision the ruling did not make.

    ORDER DERIVED FROM THE WEIGHTS, never written down: the levels are walked in descending
    `PRICE_SENSITIVITY_WEIGHT`, so the coupling's direction is the evidenced one (CMA Appendix 9.1:
    price cited by 81% of all, 93% of recent shoppers) without a second copy of the level names.
    """
    from simulation.household import household_of
    from simulation.household_segments import engagement_propensity_for_customer
    from simulation.market_switching_propensity import PRICE_SENSITIVITY_WEIGHT

    # 0 = the most engaged household in the population, 1 = the least.
    rank = 1.0 - engagement_propensity_for_customer(household_of(customer_id))
    ordered = sorted(marginals, key=lambda level: -PRICE_SENSITIVITY_WEIGHT[level])
    total = sum(marginals[level] for level in ordered)
    cumulative = 0.0
    for level in ordered:
        cumulative += marginals[level] / total
        if rank <= cumulative:
            return level
    return ordered[-1]


def region_weights_from_curriculum(curriculum: Optional[dict] = None) -> Dict[str, float]:
    """The director-set synthetic-acquisition region marginal
    (curriculum key `region_marginal_synthetic_acquisitions`, R10-flagged
    'closer to FIDELITY than difficulty' in the curriculum file itself)."""
    c = curriculum if curriculum is not None else _load_cohort_curriculum()
    return c["region_marginal_synthetic_acquisitions"]["value"]


def draw_region_for_customer(
    customer_id: str, base_seed: int, curriculum: Optional[dict] = None
) -> str:
    """Draw `customer_id`'s region from the director-set curriculum marginal
    (`region_marginal_synthetic_acquisitions`, R13 — a ratified value, not one
    minted here), via this subsystem's own per-customer `region` substream
    (C-S2 isolation, keyed on customer_id so it is order-independent).

    This is the SINGLE region-draw mechanism: `assign_cohort()` (region=None)
    and `iter_acquisition_events(draw_region=True)` both route through it, so a
    customer's OBSERVABLE region (saas dict) and its cohort region are the SAME
    value by construction, never two independent draws that could disagree.
    Closes the 2026-07-13 R10 placeholder (`_PLACEHOLDER_REGION`): the curriculum
    marginal exists expressly so synthetic acquisitions stop defaulting to
    UNKNOWN_SYNTHETIC (see its own `basis` note)."""
    return _weighted_choice(
        _cohort_substream(customer_id, base_seed, "region"),
        region_weights_from_curriculum(curriculum),
    )


def price_sensitivity_for_customer(
    customer_id: str, base_seed: int, curriculum: Optional[dict] = None
) -> str:
    """Draw `customer_id`'s SEGMENT-LEVEL price sensitivity — the value `assign_cohort()` carries.

    NOT WHAT THE CHURN DECISION CALLS, AND SAYING SO IS THE POINT OF THIS PARAGRAPH. Since the
    2026-08-27 move to a continuous per-household elasticity, the price response in
    `customer_events.roll_lifecycle_event` reads `price_elasticity_for_customer` below. This
    function returns the three-level SEGMENT ("high"/"medium"/"low") and is retained as the
    accessor for that level and for the cohort-agreement controls over it — it is deliberately
    NOT re-wired into the elasticity path, which reaches `_draw_curriculum_axis` directly.

    A HARNESS THAT PATCHES THIS NAME EXPECTING TO MOVE THE PRICE RESPONSE WILL REACH NOTHING and
    report a spread of zero — a real defect, caught 2026-08-27 in the level-vs-selection noise
    floor, where it made every seed run a byte-identical world and returned the most flattering
    answer available. `tools.run_value_cycle_ab.resolve_elasticity_symbol` exists so no tool has
    to hardcode the choice between these two names; its R15 mutation is pointing it here.

    THE SINGLE MECHANISM, for the same reason `draw_region_for_customer` is: this delegates to
    `_draw_curriculum_axis`, which is the exact call `assign_cohort` makes, keyed on the same
    `(customer_id, base_seed, axis)` substream. Re-deriving the axis with a second draw here
    would give a customer one sensitivity in its cohort and a different one in its behaviour,
    which is the disagreement `draw_region_for_customer` exists to prevent.

    WHY IT NEEDED A PUBLIC ACCESSOR AT ALL. Until 2026-08-27 this axis was drawn, coverage-tested,
    walled off from the company and mutation-tested against leaks — and read by no live module.
    `assign_cohort()` is the only way to reach it and it draws the whole cohort (curriculum load,
    tenure, accommodation, cars, nssec, heating, region) to answer one question, at every renewal.
    See `docs/design/WHAT_A_HOUSEHOLD_DECIDES_ON.md`.
    """
    c = curriculum if curriculum is not None else _load_cohort_curriculum()
    return _draw_curriculum_axis(customer_id, base_seed, "price_sensitivity", c)


#: How much of a household's price elasticity its THREE-LEVEL segment explains. Everything else is
#: within-segment and orthogonal to it.
#:
#: WHY THIS EXISTS AT ALL (director, 2026-08-27): *"The Ofgem subgroup range is a between-group
#: statistic — it says nothing about spread between individuals, and elasticity is typically close
#: to orthogonal to observables. That's why couponing, time-limited offers and price walks work at
#: all: you can't tell in advance who responds."* The first version of this axis used the subgroup
#: means as if they were the whole distribution, which modelled a world where knowing a
#: household's segment told you its elasticity exactly. That is not a small spread — it is the
#: WRONG QUANTITY, and it understates per-household randomness to nearly nothing.
#:
#: THE VALUE IS ANCHORED, CONSERVATIVELY. Ofgem/BMG's own Table 3 puts the Spearman correlation
#: between energy SPEND and switching propensity at -0.07..+0.05, i.e. an observable explains
#: **under 0.5%** of the variance in propensity. 0.02 is four times MORE generous than that
#: measurement, and is the value chosen precisely because the honest read is ambiguous and the
#: director's standing rule is to *"choose the option that makes per-customer pricing harder to
#: win"* — more irreducible variance is that direction, and this errs against our own thesis.
PRICE_ELASTICITY_SEGMENT_R2 = 0.02


@functools.lru_cache(maxsize=8)
def _within_segment_sigma(r2: float, shares_key: Tuple[Tuple[str, float], ...]) -> float:
    """Lognormal sigma giving the within-segment variance implied by `r2`.

    DERIVED, NEVER WRITTEN DOWN, so a director change to the marginals or to the evidenced
    subgroup weights moves it rather than leaving a stale constant behind (the same discipline
    `_LAST_INFORMED_SLOPE_PER_GBP` uses).
    """
    from simulation.market_switching_propensity import PRICE_SENSITIVITY_WEIGHT

    shares = dict(shares_key)
    mean = sum(shares[k] * PRICE_SENSITIVITY_WEIGHT[k] for k in shares)
    var_between = sum(shares[k] * (PRICE_SENSITIVITY_WEIGHT[k] - mean) ** 2 for k in shares)
    var_within = var_between / r2 - var_between
    return math.sqrt(math.log1p(var_within / (mean * mean)))


def price_elasticity_for_customer(
    customer_id: str, base_seed: int, curriculum: Optional[dict] = None
) -> float:
    """THIS household's own price elasticity weight — segment mean times a within-segment draw.

    Mean 1.0 across the population, so it remains a mean-preserving spread and cannot re-level the
    book (see `market_switching_propensity.PRICE_SENSITIVITY_WEIGHT`). The lognormal keeps every
    weight strictly positive: a zero would make a household immune to price, and a negative one
    would make it leave BECAUSE the price fell.

    ITS OWN SUBSTREAM (C-S2), distinct from the `price_sensitivity` axis, so adding this cannot
    perturb the segment draw any customer already had -- the byte-identical-cohort control that
    `assign_cohort` rests on still holds.

    AND IT REFUSES A SUPPLY-POINT LEG, because nothing downstream can tell that it should have.
    This draw is a hash of the id, so it answers for ANY string: ask it for `NOT_A_REAL_ID` and it
    returns 1.4223 -- in range, right shape, drawn from nothing. A caller that asks the wrong
    question therefore gets a plausible trait and no signal, which is how `tools/r1_inference_ceiling`
    came to grade 87 of 264 rows against elasticities belonging to no household: a run output's
    `customer_id` is a SUPPLY POINT, and a household's gas leg is registered under its electricity
    point's id plus `GAS_LEG_ID_SUFFIX`. `C1g` came back 0.5255 while the world had given household
    `C1` a 1.6043, and every rung below was indistinguishable from the real thing.

    The world draws ONE elasticity per property, so a leg has no truth to be graded against and the
    only place that can be seen is here, where the id is still a string with structure in it. The
    simulation's own call sites already normalise (`customer_events` and `run_phase2b` each take
    `household_of(cid)` first), so this is a TRIPWIRE and fires nowhere in the world today --
    measured, not assumed, and the pre-registration that predicted it is
    `docs/staging/records/SEAT_PREREGISTRATION_DOES_THE_GROUND_TRUTH_ELASTICITY_LOOKUP_EVER_GET_ASKED_FOR_A_SUPPLY_POINT_LEG_2026-09-06.md`.

    AND IT REFUSES AN ID ON NO BOOK, which is the fail-open the leg guard above left open and is
    the larger half of the same defect. `household_of` is a STRING TRANSFORM, not a roster lookup:
    it catches the leg class and nothing else, so `NOT_A_REAL_ID` was its own household by that
    rule and went on being answered with 1.4223. A ground-truth lookup that fabricates a plausible
    trait for any string is how R1 came to publish a ceiling over a target column where 87 of 264
    rows belonged to no household -- and the leg fix alone would have met the next instrument the
    same way, because the next instrument will mis-key differently.

    THE ROSTER IS THE RUN'S LIVE BOOK, NEVER THE INITIAL DRAW, and that distinction is the whole
    difficulty. `live_population.is_on_the_live_book` resolves against all four registration books
    -- the hand-authored roster, successors, the run's fresh-market wins and the curriculum's drawn
    points -- and the last two are RUNTIME ACCUMULATORS. A plain membership test
    against the book as drawn would refuse a real household: a successor registration after a home
    move (`C3_2`) is a household THIS RUN created that the initial draw has never heard of, and
    `tools/r1_inference_ceiling.true_traits` records deleting exactly that check for exactly that
    reason. Measured, not assumed: `SYN-2021-001` is absent before `live_population()` and present
    after it, and every live entrypoint draws the book at module import, so a live decision point
    always asks against a populated roster.

    ORDER IS LOAD-BEARING: the leg guard runs FIRST because `C1g` IS on the book, so the roster
    test alone would pass it. Neither guard subsumes the other and each has its own reachable
    input -- `C1g` reaches the first, `NOT_A_REAL_ID` the second.

    AN UNWON PROSPECT IS REFUSED AND A WON ONE IS NOT, and the difference is the whole reason this
    was instrumented rather than reasoned about. Reading the call sites suggested prospects never
    reach this draw at all -- `net_new_acquisition` has no reference to the symbol. THAT WAS WRONG,
    and the prediction is kept here next to its refutation: a full `run_phase2b` with every ask
    logged made 110 asks over 69 distinct ids, and most of them ARE `PROS-*` ids. A won prospect
    keeps its prospect-shaped id and is registered onto the acquired book, so it is a household by
    the time anything asks. The measurement that matters is the other column: ASKS NOT IN ROSTER =
    0. Every id a real decade-long run asked about was already registered when it asked, so this
    guard refuses nothing the world does today -- measured over a whole run, not inferred from the
    call sites, which is what the call sites would have told me wrongly.
    """
    from simulation.household import household_of

    if household_of(customer_id) != customer_id:
        raise ValueError(
            f"price_elasticity_for_customer refuses {customer_id!r}: that is a supply-point leg of "
            f"household {household_of(customer_id)!r}, not a household. The world draws one "
            "elasticity per property, so this id has no trait to return and a hash of it would be "
            "a fabricated one. Pass simulation.household.household_of(<id>).")

    # THROUGH `live_population`, NEVER THE SEAM DIRECTLY, and the deferred form is required twice
    # over. `test_module_does_not_import_company_or_saas` is a wall control: this module may not
    # name `company` or `saas` anywhere, so the book lookup belongs in the sim module that already
    # binds the seam. And `live_population` imports THIS module, so the edge can only be a
    # call-time one -- the same deferred shape `customer_events` uses to take `run_base_seed`.
    from simulation.live_population import is_on_the_live_book

    if not is_on_the_live_book(customer_id):
        raise ValueError(
            f"price_elasticity_for_customer refuses {customer_id!r}: no supply point on this run's "
            "live book is registered to it, so the world has drawn no elasticity for it and a hash "
            "of the id would return a fabricated one -- in range, right shape, drawn from nothing. "
            "The roster is the LIVE book (registered + successors + this run's wins + drawn "
            "points), so a household this run created is present and only an id the world never "
            "registered is refused. If the book has not been assembled in this process yet, call "
            "simulation.live_population.live_population() first -- the id may be real and simply "
            "not drawn yet.")

    return _latent_price_elasticity(customer_id, base_seed, curriculum)


def _latent_price_elasticity(
    customer_id: str, base_seed: int, curriculum: Optional[dict] = None
) -> float:
    """The draw behind `price_elasticity_for_customer`, WITHOUT its two id guards.

    Private because it answers for any string. Its one production caller besides the guarded
    accessor is `net_new_acquisition.price_elasticity_for_prospect`, which brings its own guard: a
    prospect is a household the world drew into its market but has not registered, so the roster
    guard would refuse it, and the funnel must feel the price with the SAME weight that household
    carries once it is won and renews (one draw, two readers).
    """
    c = curriculum if curriculum is not None else _load_cohort_curriculum()
    from simulation.market_switching_propensity import PRICE_SENSITIVITY_WEIGHT

    level = _draw_curriculum_axis(customer_id, base_seed, "price_sensitivity", c)
    shares = c["price_sensitivity_marginals"]["value"]
    sigma = _within_segment_sigma(
        PRICE_ELASTICITY_SEGMENT_R2, tuple(sorted(shares.items())))
    rng = _cohort_substream(customer_id, base_seed, "price_elasticity_within")
    return PRICE_SENSITIVITY_WEIGHT[level] * math.exp(rng.gauss(-0.5 * sigma * sigma, sigma))


#: The three low-carbon assets whose adoption is tenure-gated per-asset. Kept in
#: sync with `simulation.life_events`' three gated adoption events (solar_install
#: -> solar_pv, ev_acquired -> ev, heat_pump_installed -> heat_pump).
ADOPTION_ASSETS = ("solar_pv", "ev", "heat_pump")


def low_carbon_adoption_eligibility_multiplier(
    cohort_tenure: str, asset: Optional[str] = None, curriculum: Optional[dict] = None
) -> float:
    """BUILD_PLAN step 2: the tenure→low-carbon-adoption gating STRENGTH,
    read live from the director curriculum (`tenure_adoption_gating_strength`,
    R13 -- never hardcoded here).

    ASSET-AGNOSTIC (asset=None, the original signature -- byte-identical): rented
    tenures (`gated_tenures`) get the scalar `renter_adoption_propensity_multiplier`
    (0.17 ≈ the 7%/42% owner-vs-renter agency ratio); all others get
    `owner_multiplier` (1.0). Unchanged so every existing caller/test is preserved.

    PER-ASSET (asset in ADOPTION_ASSETS -- director CONFIRMED 2026-07-22): reads
    `value["per_asset"][asset][cohort_tenure]`. Solar/EV/heat-pump gate rented
    tenures DIFFERENTLY (a roof-mod needs a landlord's permission; an EV only needs
    off-street parking, already carried by `has_driveway`; a heat pump is the
    landlord's capital call) -- so a single scalar over-collapses three physically
    distinct barriers. ASSERTED R13 curriculum, falsifiable (population register),
    NEVER tuned to company outcomes. If the per_asset table is absent or lacks this
    asset/tenure, FALLS BACK to the asset-agnostic scalar (fail-safe, never raises
    on a curriculum that predates this refinement).

    A pure function -- independently testable and wireable into any per-premise
    adoption draw (e.g. `simulation.life_events.generate_life_events`'s own optional
    `adoption_eligibility_multiplier`) without this module knowing about the caller.
    """
    c = curriculum if curriculum is not None else _load_cohort_curriculum()
    gating = c["tenure_adoption_gating_strength"]["value"]
    if asset is not None:
        per_asset = gating.get("per_asset") or {}
        asset_table = per_asset.get(asset)
        if isinstance(asset_table, dict) and cohort_tenure in asset_table:
            return float(asset_table[cohort_tenure])
        # fail-safe: an older curriculum without per_asset -> asset-agnostic scalar
    if cohort_tenure in gating["gated_tenures"]:
        return float(gating["renter_adoption_propensity_multiplier"])
    return float(gating["owner_multiplier"])


def low_carbon_adoption_eligibility_multipliers_by_asset(
    cohort_tenure: str, curriculum: Optional[dict] = None
) -> dict:
    """The full per-asset multiplier map for a tenure, ready to pass straight to
    `generate_life_events(adoption_eligibility_multiplier=...)`: one factor per
    asset in ADOPTION_ASSETS. Each entry resolves via the per-asset table with the
    asset-agnostic scalar as its fail-safe fallback (see the single-asset fn)."""
    return {
        asset: low_carbon_adoption_eligibility_multiplier(cohort_tenure, asset, curriculum)
        for asset in ADOPTION_ASSETS
    }


def nssec_band_population_shares() -> Dict[str, float]:
    """The population share of each NS-SEC band `nssec_band_for_customer` draws: the Census
    tenure-by-NS-SEC conditional weighted by the world's own tenure marginal, so it is the exact
    expectation of that draw, not a second source."""
    from simulation.household_segments import TENURE_POPULATION_SHARE

    tenure_share: Dict[str, float] = {}
    for base, share in TENURE_POPULATION_SHARE.items():
        if base in _TENURE_TYPE_TO_COHORT:
            tenure_share[_TENURE_TYPE_TO_COHORT[base]] = share
        else:
            tenure_share["own_outright"] = share * _OWNER_OUTRIGHT_SHARE_WITHIN_OWNERS
            tenure_share["own_mortgage"] = share * (1.0 - _OWNER_OUTRIGHT_SHARE_WITHIN_OWNERS)
    shares: Dict[str, float] = {}
    for tenure, weight in tenure_share.items():
        conditional = block_weights_for_tenure("nssec", tenure)
        total = sum(conditional.values())
        for band, w in conditional.items():
            shares[band] = shares.get(band, 0.0) + weight * w / total
    return shares


def nssec_band_for_customer(customer_id: str, base_seed: int) -> str:
    """The household's NS-SEC band, the one `assign_cohort` carries, without drawing the rest of the
    cohort. Engagement reads it on every renewal (`household_segments`), and the whole cohort costs a
    curriculum load and a region draw it does not need."""
    return _weighted_choice(
        _cohort_substream(customer_id, base_seed, "nssec"),
        block_weights_for_tenure("nssec", cohort_tenure_for_customer(customer_id, base_seed)),
    )


@dataclass(frozen=True)
class Cohort:
    """A customer's SIM-truth cohort cell (9 of the schema's 12 axes -- solar_PV/
    EV/home_battery are OUT OF SCOPE here, already generated elsewhere per the
    BUILD_PLAN's own verified inventory: `simulation.household`'s deterministic
    baseline + `simulation.adoption_geography`'s national/regional S-curves;
    home_battery has no generator anywhere yet, an explicit R10 gap, not
    silently fabricated here). HIDDEN SIM TRUTH -- see module-section docstring.
    """
    customer_id: str
    tenure: str              # 4-level (own_outright/own_mortgage/private_rent/social_rent)
    accommodation: str
    cars: str
    nssec: str
    heating_fuel: str
    region: str
    green_stance: str        # NO company observable -- hidden truth only, ever
    price_sensitivity: str
    channel_pref: str


def assign_cohort(customer_id: str, base_seed: int, *, region: Optional[str] = None,
                  curriculum: Optional[dict] = None) -> Cohort:
    """BUILD_PLAN step 1: draw `customer_id`'s SIM-truth cohort cell.

    Deterministic in (customer_id, base_seed) -- callable for ANY customer_id
    (hand-authored, SYN-*, or a future acquisition), not just the ones this
    module itself sequentially draws (C-S2: `_cohort_substream` keys directly
    on customer_id, no dependency on draw order). `region`, if given, PINS the
    region (e.g. to the value `iter_acquisition_events` already drew for this
    customer via a DIFFERENT mechanism) rather than drawing a second,
    possibly-conflicting one; if omitted, region is drawn from the curriculum's
    own synthetic-acquisition marginal.
    """
    c = curriculum if curriculum is not None else _load_cohort_curriculum()

    tenure = cohort_tenure_for_customer(customer_id, base_seed)

    accommodation = _weighted_choice(
        _cohort_substream(customer_id, base_seed, "accommodation"),
        block_weights_for_tenure("accommodation", tenure),
    )
    cars = _weighted_choice(
        _cohort_substream(customer_id, base_seed, "cars"),
        block_weights_for_tenure("cars", tenure),
    )
    nssec = nssec_band_for_customer(customer_id, base_seed)

    if region is None:
        region = draw_region_for_customer(customer_id, base_seed, c)

    heating_fuel = _weighted_choice(
        _cohort_substream(customer_id, base_seed, "heating_fuel"),
        heating_fuel_weights_for_region(region),
    )

    green_stance = _draw_curriculum_axis(customer_id, base_seed, "green_stance", c)
    price_sensitivity = _draw_curriculum_axis(customer_id, base_seed, "price_sensitivity", c)
    channel_pref = _draw_curriculum_axis(customer_id, base_seed, "channel_pref", c)

    return Cohort(
        customer_id=customer_id,
        tenure=tenure,
        accommodation=accommodation,
        cars=cars,
        nssec=nssec,
        heating_fuel=heating_fuel,
        region=region,
        green_stance=green_stance,
        price_sensitivity=price_sensitivity,
        channel_pref=channel_pref,
    )

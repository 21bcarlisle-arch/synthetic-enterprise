"""Anchored domain-invariants library -- Phase 2 of DOMAIN_SENSE_AND_COMPLIANCE.md.

UK domain law and market reality expressed as checkable data, so rendered
artefacts and data surfaces can be tested against real anchors rather than
"looks about right." Harness-side (outside the wall -- the harness plays
Ofgem/external auditor here, not the company).

Every invariant below is pulled from an anchor this codebase already
established (discovery-agent sourced, with its own provenance trail) rather
than freshly guessed for this module:
  - VAT rates, standing charges, non-commodity cost shares, margin and
    bad-debt ranges: docs/market_research/ASSUMPTIONS.md.
  - TDCV (Typical Domestic Consumption Value) bands: Ofgem TDCV review, via
    docs/market_research/ons_consumption_profiles.md.
  - Year-specific plausible unit-rate ranges: company/pricing/ofgem_price_cap.py's
    already-anchored annual cap tables (Phase 47a) -- reused here, not
    re-derived, so the two never drift apart.

This module seeds the library (>=20 invariants, DoD requirement) with
checkable predicates. It does not itself sample or gate anything -- Phase 3
(pre-bill validation gate) and Phase 5 (sanity daemon + population tests)
are the consumers.

R10 (CLAUDE.md): an absurdity-class defect (e.g. the C6 SME-as-Household
20%-VAT bill) closes by EXTENDING this library so the whole class fails
automatically thereafter, never by patching the one instance.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal
from math import isfinite
from typing import Optional

from company.billing.back_billing import (
    BackBillingAssessment,
    BackBillingReason,
    RecoveryPeriod,
    barred_unrecovered_gbp,
)
from company.billing.dual_fuel_bill import DOMESTIC_FUEL_VAT_EXCEPTIONS, VAT_RATES
from company.compliance.segment_debt_policy import (
    LPCDCA_EFFECTIVE_FROM,
)
from company.compliance.segment_debt_policy import (
    check_debt_terms_lawful_for_segment as _check_debt_terms_lawful_for_segment,
)
from company.compliance.segment_debt_policy import (
    select_debt_terms as _select_debt_terms,
)
from company.pricing.ofgem_price_cap import (
    get_cap_unit_rate_for_date,
    get_cap_unit_rate_gbp_per_mwh,
    get_multi_register_cap_unit_rate_for_date,
)

_CAP_ANCHOR_YEARS = range(2019, 2026)
_ELEC_CAP_BY_YEAR = {
    y: get_cap_unit_rate_gbp_per_mwh("electricity", y) for y in _CAP_ANCHOR_YEARS
}
_GAS_CAP_BY_YEAR = {
    y: get_cap_unit_rate_gbp_per_mwh("gas", y) for y in _CAP_ANCHOR_YEARS
}


# ADVISOR_STEER_BACKBILLING_GATE.md item 2 (2026-07-12, "jurisdiction
# discipline for the oracle... add a jurisdiction field to the invariants
# library schema so this is structural, not remembered"): every invariant
# in this library today is UK-specific (VAT rates, Ofgem TDCV bands, Ofgem
# price cap) but carried no explicit tag saying so. Defaults to "UK" for
# every existing invariant (all genuinely are) -- a future non-UK addition
# (AU/FR/BE, per REGULATORY_RULES_AS_FIDELITY_ORACLE.md's portability-lens
# register) must set this explicitly rather than silently inheriting a
# UK-only default, and any consumer validating UK output can assert
# jurisdiction == "UK" structurally rather than relying on someone
# remembering which invariants are which market's law.
_UK = "UK"


# REGULATION_COMMONS_DOCTRINE.md (2026-07-12) item 3: "law is time-indexed --
# the blindfold covers regulation itself... the library schema gains
# effective_from/effective_to." None means "no registered change of law
# within this codebase's evidence" (i.e. treat as in force for all modelled
# years), NOT "no effective date exists in reality" -- only backfilled where
# a specific date is actually anchored (see BACK_BILLING_CAP_RESPECTED
# below); fabricating a date for an invariant with no cited source would be
# worse than leaving it None.


@dataclass(frozen=True)
class RateInvariant:
    """An exact rate/proportion with a small tolerance (e.g. VAT -- there is
    no legitimate reason for a bill to charge 5.4% VAT for a residential
    customer)."""
    id: str
    description: str
    source: str
    value: float
    tolerance: float = 0.0005
    jurisdiction: str = _UK
    effective_from: Optional[date] = None
    effective_to: Optional[date] = None

    def check(self, actual: float) -> bool:
        return abs(actual - self.value) <= self.tolerance


@dataclass(frozen=True)
class RangeInvariant:
    """A plausible [low, high] envelope (e.g. standing charges, margins) --
    real values vary within a band, so exact-match would be wrong; falling
    outside the band is the absurdity signal."""
    id: str
    description: str
    source: str
    low: float
    high: float
    unit: str
    jurisdiction: str = _UK
    effective_from: Optional[date] = None
    effective_to: Optional[date] = None

    def check(self, actual: float) -> bool:
        return self.low <= actual <= self.high


@dataclass(frozen=True)
class YearlyRangeInvariant:
    """A plausible envelope around an anchored year-specific point value
    (e.g. the Ofgem domestic price cap). The cap is a CEILING, not a
    target -- a fixed-term customer locked in during a calmer market can
    legitimately sit well below a later-spiked cap, so the band is
    asymmetric: generous downside margin, tighter upside margin (still
    catches gross implausibilities -- order-of-magnitude errors, wrong-year
    rates). Years before `by_year`'s earliest key (e.g. pre-2019, before
    the Ofgem cap existed at all) have no valid anchor to compare against --
    `check()` always passes for those rather than extrapolating backwards
    from the nearest post-cap year, which found real false positives on
    genuine pre-cap competitive-market pricing (Phase 5, 2026-07-09)."""
    id: str
    description: str
    source: str
    by_year: dict
    unit: str
    low_margin: float = 0.6   # allow down to 40% of the anchor (fixed-term downside)
    high_margin: float = 0.5  # allow up to 150% of the anchor
    jurisdiction: str = _UK
    effective_from: Optional[date] = None
    effective_to: Optional[date] = None

    def plausible_range(self, year: int) -> tuple[float, float]:
        years = sorted(self.by_year)
        anchor_year = year if year in self.by_year else min(years, key=lambda y: abs(y - year))
        point = self.by_year[anchor_year]
        return point * (1 - self.low_margin), point * (1 + self.high_margin)

    def check(self, actual: float, year: int) -> bool:
        if year < min(self.by_year):
            return True  # no valid anchor pre-dating the cap -- can't check
        low, high = self.plausible_range(year)
        return low <= actual <= high


# --- Bill structure (docs/market_research/ASSUMPTIONS.md, "Bill Structure") ---

VAT_RESIDENTIAL = RateInvariant(
    id="vat_residential", description="VAT rate for residential energy supply",
    source="HMRC VAT Notice 701/19 (reduced domestic rate); gov.uk/vat-rates via the commons",
    value=VAT_RATES["reduced"],
)
VAT_SME = RateInvariant(
    id="vat_sme", description="VAT rate for SME/non-domestic energy supply",
    source="HMRC (standard rate; the de minimis is applied by check_vat when the volume is given); gov.uk/vat-rates via the commons",
    value=VAT_RATES["standard"],
)
STANDING_CHARGE_ELEC_RESI = RangeInvariant(
    id="standing_charge_elec_resi", description="Electricity standing charge, residential",
    source="Ofgem Price Cap Q1-Q4 2024", low=0.25, high=0.35, unit="GBP/day",
)
STANDING_CHARGE_ELEC_SME = RangeInvariant(
    id="standing_charge_elec_sme", description="Electricity standing charge, SME",
    source="Industry tariff survey", low=0.40, high=0.70, unit="GBP/day",
)
STANDING_CHARGE_GAS_RESI = RangeInvariant(
    id="standing_charge_gas_resi", description="Gas standing charge, residential",
    source="Ofgem Price Cap Q1-Q4 2024", low=0.22, high=0.32, unit="GBP/day",
)
STANDING_CHARGE_GAS_SME = RangeInvariant(
    id="standing_charge_gas_sme", description="Gas standing charge, SME",
    source="Industry", low=0.30, high=0.55, unit="GBP/day",
)
NON_COMMODITY_ELEC_RESI = RangeInvariant(
    id="non_commodity_elec_resi", description="Non-commodity cost, electricity residential",
    source="Ofgem energy price stats, Elexon charges", low=50.0, high=65.0, unit="GBP/MWh",
)
NON_COMMODITY_ELEC_SME = RangeInvariant(
    id="non_commodity_elec_sme", description="Non-commodity cost, electricity SME",
    source="Elexon, Ofgem", low=35.0, high=55.0, unit="GBP/MWh",
)
NON_COMMODITY_GAS_RESI = RangeInvariant(
    id="non_commodity_gas_resi", description="Non-commodity cost, gas residential",
    source="Ofgem, Xoserve", low=8.0, high=15.0, unit="GBP/MWh",
)
NON_COMMODITY_GAS_SME = RangeInvariant(
    id="non_commodity_gas_sme", description="Non-commodity cost, gas SME",
    source="Xoserve, industry", low=6.0, high=12.0, unit="GBP/MWh",
)
NON_COMMODITY_SHARE_OF_BILL = RangeInvariant(
    id="non_commodity_share_of_bill", description="Non-commodity as % of all-in bill",
    source="Ofgem Electricity/Gas Stats", low=0.30, high=0.45, unit="fraction",
)

# --- TDCV consumption bands (Ofgem TDCV review, via ons_consumption_profiles.md) ---

TDCV_ELEC_LOW = RangeInvariant(
    id="tdcv_elec_low", description="TDCV electricity Low band",
    source="Ofgem TDCV 2026 review", low=1400.0, high=1800.0, unit="kWh/year",
)
TDCV_ELEC_MEDIUM = RangeInvariant(
    id="tdcv_elec_medium", description="TDCV electricity Medium band",
    source="Ofgem TDCV 2026 review", low=2300.0, high=2700.0, unit="kWh/year",
)
TDCV_ELEC_HIGH = RangeInvariant(
    id="tdcv_elec_high", description="TDCV electricity High band",
    source="Ofgem TDCV 2026 review", low=3600.0, high=4000.0, unit="kWh/year",
)
TDCV_GAS_LOW = RangeInvariant(
    id="tdcv_gas_low", description="TDCV gas Low band",
    source="Ofgem TDCV 2026 review", low=5500.0, high=6500.0, unit="kWh/year",
)
TDCV_GAS_MEDIUM = RangeInvariant(
    id="tdcv_gas_medium", description="TDCV gas Medium band",
    source="Ofgem TDCV 2026 review", low=9000.0, high=10000.0, unit="kWh/year",
)
TDCV_GAS_HIGH = RangeInvariant(
    id="tdcv_gas_high", description="TDCV gas High band",
    source="Ofgem TDCV 2026 review", low=13000.0, high=15000.0, unit="kWh/year",
)
# Wide population-plausibility envelope (Phase 5/6's population tests): a
# resi customer's annual consumption should sit somewhere near the TDCV
# spread, not off by an order of magnitude (the C6 SME-as-Household class).
RESI_CONSUMPTION_ENVELOPE_ELEC = RangeInvariant(
    id="resi_consumption_envelope_elec", description="Plausible annual resi electricity consumption",
    # High bound widened from an initial 8,000 after Phase 5's population
    # check found real, legitimate HH-metered electric-heated resi
    # customers (C7/C8/C9) at 11,500-13,231 kWh/yr in this sim's own
    # verified-correct population (run_output_latest.json, 2026-07-09) --
    # standard Ofgem TDCV bands don't cover electric heating, a real
    # minority-but-present UK home-heating type this sim explicitly models.
    source="Derived from Ofgem TDCV Low/High with headroom for electric-heated homes",
    low=500.0, high=15000.0, unit="kWh/year",
)
# High bound RE-ANCHORED 2026-08-03 (W1_13) from 40,000 to 50,000 on an
# EXTERNAL published distribution, replacing a bound derived from this sim's
# own previous generator (observed max 35,913 kWh/yr, run_output_latest.json
# 2026-07-09). 50,000 is DESNZ's OWN validity threshold for a domestic gas
# record in NEED -- above it, the national statistics publisher removes the
# reading as too large (metadata: "removed due to being too large (over
# 50,000 kWh)"; validity flag G). That is the same KIND of object as this
# invariant: a published cut-off for domestic absurdity, chosen by the
# publisher for the same purpose.
#
# WHY IT HAD TO MOVE, independent of any sim output: NEED 2026 (England and
# Wales, 2024, weather-corrected) puts 1.02% of ALL gas-heated homes -- and
# 14.1% of pre-1930 DETACHED homes -- above the old 40,000 bound. An
# invariant whose job is to catch absurdity was flagging one in seven of a
# real, common dwelling class. Full workings, the censoring caveat and the
# R12 counterfactual: docs/market_research/need_domestic_gas_high_tail.md
#
# KNOWN WRONG SHAPE (registered, not fixed here): a single national scalar
# cannot be right for both a pre-1919 detached and a post-2000 flat. At
# 50,000 this is correctly loose for old detached stock and far too loose
# for a modern flat. The fix is a class-conditioned envelope keyed on
# dwelling type/age/floor area; the published distribution for it is in the
# doc above.
RESI_CONSUMPTION_ENVELOPE_GAS = RangeInvariant(
    id="resi_consumption_envelope_gas", description="Plausible annual resi gas consumption",
    source=(
        "DESNZ National Energy Efficiency Data-Framework (NEED) 2026, England and Wales, "
        "consumption year 2024 -- publisher's own domestic gas validity threshold (>50,000 "
        "kWh/yr removed as too large). docs/market_research/need_domestic_gas_high_tail.md"
    ),
    low=1500.0, high=50000.0, unit="kWh/year",
)

_DAYS_PER_MONTH = 30.44

# Per-bill (sub-annual period) plausibility. Deliberately NOT the annual
# envelope above scaled linearly by period length -- gas and electric-heated
# homes are heavily seasonal (a winter month can carry 20-25% of a whole
# year's gas use), so naively annualizing one month's figure massively
# overstates a true winter peak. Found live wiring Phase 3's gate: linear
# annualization held 401/1550 real, already-verified-correct bills (up to
# ~28,000 kWh/yr projected from a genuine ~2,200 kWh January gas bill).
# These monthly-equivalent bounds are calibrated with real headroom above
# the actual observed range in this sim's verified population (elec
# 52-1,945 kWh/month, gas 382-5,412 kWh/month, run_output_latest.json
# 2026-07-09) -- wide enough to tolerate real seasonal/electric-heating
# variation, narrow enough to still catch a genuine order-of-magnitude
# error (an SME-scale account on a resi record, the R10 C6 class).
# That purpose is a CEILING. There is no published per-bill FLOOR: a void home
# uses nothing and a summer gas month is only hot water and cooking, so `low`
# is physical zero. The old floors (15 / 100 kWh) were the sim's own minimum
# plus a margin and held 195 real summer gas bills, never issued (2026-09-28,
# docs/staging/SEAT_FINDING_THE_RESI_BILL_CONSUMPTION_FLOOR_HELD_195_REAL_SUMMER_GAS_BILLS_2026-09-28.md).
RESI_CONSUMPTION_ENVELOPE_ELEC_MONTHLY = RangeInvariant(
    id="resi_consumption_envelope_elec_monthly",
    description="Plausible per-bill (~30 day) resi electricity consumption",
    # High bound sits between the real observed resi max (1,945 kWh/month,
    # run_output_latest.json) and C6's real SME consumption (2,346.8
    # kWh/month, BILL_CORRECTNESS_ADDENDUM.md) -- comfortable margin above
    # genuine domestic variation, still catches that exact defect class
    # (an SME account mislabeled resi) if it recurs.
    # NAMED SIMPLIFICATION (2026-11-07): `high` is a population screen with no published source. It
    # is not what real validation compares a read against: BSCP504's data collector fails an advance
    # over twice the meter's OWN expected advance (READ_VALIDATION_EXPECTED_ADVANCE_THRESHOLD below).
    # To do it properly, the supplier would hold the data collector's current EAC (each D0019 moves
    # it); the company holds only the EAC it was handed at registration. So the meter's figure LIFTS
    # this screen (`domestic_bill_ceiling_kwh`) and never lowers it: lowered, it would hold the bills
    # of homes whose use has grown since registration (SYN-2016-050, SYN-2016-487 on the fd91027799
    # book). The error runs lenient for a meter registered light whose use has grown since.
    source=(
        "high: observed sim population + headroom, below C6's real SME 2,346.8 kWh/month (a named "
        "simplification; lifted per meter by its registered EAC, BSCP504 App. 4.2 step 5); "
        "low: no published per-bill floor exists, so physical zero"
    ),
    low=0.0, high=2100.0, unit="kWh/~30 days",
)
# BSCP504 v.2025-09-22 (Elexon, NHH data collection), the "Validate" appendix (4.2), step 5: "Check
# consumption/generation does not exceed twice the expected advance. (using the EAC times the Profile
# Coefficient, or some other equivalent method.)" Electricity only: the gas tolerances sit in the UNC
# Validation Rules document (TPD M5.3.3), not found -- a GAP. Knowledge page:
# docs/market_research/how_far_a_settled_eac_sits_from_next_years_use.md section 5.
READ_VALIDATION_EXPECTED_ADVANCE_THRESHOLD = 2.0
RESI_CONSUMPTION_ENVELOPE_GAS_MONTHLY = RangeInvariant(
    id="resi_consumption_envelope_gas_monthly",
    description="Plausible per-bill (~30 day) resi gas consumption",
    source=(
        "high: observed sim population + headroom; low: no published per-bill floor exists "
        "(NEED's 1,000 kWh/yr cut is a statistics filter, not a billing rule), so physical zero"
    ),
    low=0.0, high=8000.0, unit="kWh/~30 days",
)

# --- Year-specific unit-rate plausibility (company/pricing/ofgem_price_cap.py, Phase 47a) ---

UNIT_RATE_ELEC_RESI_BY_YEAR = YearlyRangeInvariant(
    id="unit_rate_elec_resi_by_year", description="Plausible resi electricity unit rate by year",
    source="company/pricing/ofgem_price_cap.py (Ofgem Default Tariff Cap, Phase 47a)",
    by_year=_ELEC_CAP_BY_YEAR, unit="GBP/MWh",
)
UNIT_RATE_GAS_RESI_BY_YEAR = YearlyRangeInvariant(
    id="unit_rate_gas_resi_by_year", description="Plausible resi gas unit rate by year",
    source="company/pricing/ofgem_price_cap.py (Ofgem Default Tariff Cap, Phase 47a)",
    by_year=_GAS_CAP_BY_YEAR, unit="GBP/MWh",
)

# --- Margin & bad-debt plausibility ---

NET_MARGIN_PCT_OF_REVENUE = RangeInvariant(
    id="net_margin_pct_of_revenue", description="Net margin as % of revenue",
    source="Ofgem Retail Market Report; Cornwall Insight", low=0.02, high=0.05, unit="fraction",
)
GROSS_MARGIN_PCT_OF_REVENUE = RangeInvariant(
    id="gross_margin_pct_of_revenue", description="Gross margin as % of revenue",
    source="Ofgem", low=0.08, high=0.15, unit="fraction",
)
BAD_DEBT_RATE_RESI = RangeInvariant(
    id="bad_debt_rate_resi", description="Bad debt rate, residential",
    source="Ofgem Annual Report; Cornwall Insight", low=0.01, high=0.03, unit="fraction",
)
BAD_DEBT_RATE_SME = RangeInvariant(
    id="bad_debt_rate_sme", description="Bad debt rate, SME",
    source="Industry", low=0.005, high=0.02, unit="fraction",
)


@dataclass(frozen=True)
class StructuralInvariant:
    """A named, sourced rule that isn't a single rate/range comparison --
    a compound/structural check over a bill-shaped dict (e.g. 'a capped
    back-billing amount was actually written off, not silently charged in
    full'). The predicate lives in a same-named check_*() function below
    (mirrors check_vat/check_resi_bill_consumption_plausible, which already
    pair a metadata object with a separate predicate function) rather than
    on the dataclass itself, since the input shape varies per rule."""
    id: str
    description: str
    source: str
    jurisdiction: str = _UK
    effective_from: Optional[date] = None
    effective_to: Optional[date] = None


# Ofgem publishes the default tariff cap INCLUSIVE of VAT; every rate the company sells is ex-VAT,
# with VAT added on the bill. A ceiling read straight off the published figure lets a sold rate sit
# 5% over the law, and the plausibility band above (up to 150% of the cap) cannot see it. That was
# 28 of 117 first terms in one world before 2026-10-01 (records/SEAT_FINDING_THE_28_ACCOUNTS_ABOVE_
# THE_CAP_ARE_EX_VAT_STRIKES_CEILINGED_AT_THE_INC_VAT_CAP_2026-10-01.md). Enforced by
# company/pricing/renewal_rate_chain.cap_ceiling_ex_vat(), the one ceiling the company strikes under:
# a second copy here had no caller and graded an SVT segment against the EPG it is paid above.
SOLD_UNIT_RATE_WITHIN_CAP_EX_VAT = StructuralInvariant(
    id="sold_unit_rate_within_cap_ex_vat",
    description=(
        "A capped domestic tariff's ex-VAT unit rate, once domestic VAT is added, does not exceed "
        "the default tariff cap in force on its date -- the multi-register benchmark for a ToU "
        "tariff, and the Ofgem level, not the EPG, for a default tariff the Treasury made whole"
    ),
    source="Ofgem SLC 28AD (default tariff cap, published inc-VAT); HMRC VAT Notice 701/19",
)


# THE HOUSEHOLD'S SIDE OF THE SAME CEILING. The rule above grades what the supplier RECEIVES, and
# during the EPG that is the Ofgem level because HM Treasury paid the gap. This one grades what the
# household is CHARGED on its invoice, and that is min(Ofgem cap, EPG): the household paid the EPG
# rate and never the Treasury's half. The two agree by construction, and an invoice that passes the
# first and fails this one is billing the household the Treasury's share. On the 19 Oct run that
# was 1,804 default-tariff invoices; 3,600 more were struck above the cap itself (an incoming
# occupant read as non-domestic). SEAT_FINDING_SVT_BILLS_ABOVE_THE_CAP_ARE_TWO_DEFECTS_NOT_A_
# GRADING_ARTEFACT_2026-10-23.md; the law, docs/market_research/default_tariff_cap_and_epg_on_the_bill.md.
DEFAULT_TARIFF_INVOICE_WITHIN_HOUSEHOLD_CEILING = StructuralInvariant(
    id="default_tariff_invoice_within_household_ceiling",
    description=(
        "A default-tariff invoice's all-in unit rate -- (commodity + non-commodity) x (1 + its own "
        "VAT rate) / kWh, standing charge excluded -- does not exceed min(Ofgem cap, EPG) for its "
        "period. A fixed term the household chose is outside the cap and passes."
    ),
    source="Ofgem SLC 28AD (default tariff cap); Energy Prices Act 2022 and the EPG scheme",
    effective_from=date(2019, 1, 1),
)

#: The products the cap binds that this company sells or deems: its standard variable tariff and a
#: deemed contract. Ofgem SLC 28AD names "Evergreen (SVT), Deemed, and default fixed-term" contracts.
DEFAULT_TARIFF_TYPES = ("svt", "deemed")

#: Absorbs the published cap rows' rounding to 0.1 GBP/MWh (Ofgem's p/kWh to one decimal place) and
#: an invoice's rounding to the penny, and nothing else: 0.5% is above both and far below any defect
#: this rule exists for. NAMED SIMPLIFICATION: to do it properly, carry Ofgem's unrounded levels.
DEFAULT_TARIFF_CAP_ROUNDING_TOLERANCE = 0.005


#: SLC 28AD.36(a): an Economy 7 tariff is graded at 58% day and 42% night, whatever the household's
#: own mix (`docs/domain_artefact_library/regulatory/slc_28ad_multi_register_cap_test.md`).
ECONOMY_7_ASSUMED_DAY_SHARE = 0.58
ECONOMY_7_REGISTER_LABELS = ("Day", "Night")


def _multi_register_energy_p_per_kwh(invoice: dict) -> Optional[float]:
    """A two-register bill's energy rate, ex-VAT p/kWh, at the split 28AD.36 grades it at; None for
    a single-register bill. Economy 7 takes the assumed 58/42. Any other multi-register tariff takes
    the bill's own mix, as 28AD.36(b)'s "historic consumption data" (one bill's mix stands for the
    history: a NAMED SIMPLIFICATION, and the E7 bills are every default two-register bill we print).
    """
    registers = [r for r in invoice.get("registers") or () if (r.get("consumption_kwh") or 0) > 0]
    if len(registers) < 2:
        return None
    rate = {r.get("label"): 100.0 * (r.get("commodity_amount_gbp") or 0.0) / r["consumption_kwh"]
            for r in registers}
    day, night = ECONOMY_7_REGISTER_LABELS
    if set(rate) == {day, night}:
        return ECONOMY_7_ASSUMED_DAY_SHARE * rate[day] + (1 - ECONOMY_7_ASSUMED_DAY_SHARE) * rate[night]
    kwh = sum(r["consumption_kwh"] for r in registers)
    return 100.0 * sum(r.get("commodity_amount_gbp") or 0.0 for r in registers) / kwh


def default_tariff_invoice_excess_p_per_kwh(invoice: dict, tariff_type: str) -> Optional[float]:
    """How far a default-tariff invoice's all-in unit rate sits above the household's ceiling, p/kWh.

    0.0 when within it, or when the tariff is not a default one. None when the invoice cannot be
    graded: no cap in force yet, no consumption, or a catch-up, whose charge covers earlier periods
    under earlier ceilings. GB-average levels: the regional cap is not in the commons (GAP).

    A two-register electricity bill is graded the way SLC 28AD.4 grades it: against the
    multi-register cap, at the assumed split. Graded at the single-rate cap and its own mix, 626
    Economy 7 bills on the b3ce2a4e73 book read as breaches that were at the cap (N19).
    """
    if tariff_type not in DEFAULT_TARIFF_TYPES:
        return 0.0
    kwh = invoice.get("consumption_kwh") or 0.0
    net = (invoice.get("amount_gbp") or 0.0) - (invoice.get("vat_gbp") or 0.0)
    if kwh <= 0 or net <= 0 or invoice.get("catchup_applied"):
        return None
    on = date.fromisoformat(str(invoice.get("period_start") or invoice["date"])[:10])
    commodity = invoice.get("commodity") or "electricity"
    energy = _multi_register_energy_p_per_kwh(invoice) if commodity == "electricity" else None
    if energy is None:
        ceiling = get_cap_unit_rate_for_date(commodity, on, net_of_epg=True)
        energy = 100.0 * (invoice.get("commodity_amount_gbp") or 0.0) / kwh
    else:
        # Under the EPG no multi-register household level was published: suppliers set the E7
        # discounts themselves (GOV.UK; R4 in a_storage_heated_homes_default_tariff_is_two_rate.md).
        # The EPG scaled by the cap's multi/single ratio was a bound of our own making, and it called
        # bills at the single-rate EPG breaches (N19 class B). GAP: the household-side E7 EPG level.
        # The published bound left is the multi-register cap itself.
        ceiling = get_multi_register_cap_unit_rate_for_date(on, net_of_epg=False)
    if ceiling is None:
        return None
    vat_rate = (invoice.get("vat_gbp") or 0.0) / net
    charged = (energy + 100.0 * (invoice.get("non_commodity_amount_gbp") or 0.0) / kwh) * (1.0 + vat_rate)
    ceiling_p = ceiling / 10.0
    return max(0.0, charged - ceiling_p) if charged > ceiling_p * (1 + DEFAULT_TARIFF_CAP_ROUNDING_TOLERANCE) else 0.0


def check_default_tariff_invoice_within_household_ceiling(invoice: dict, tariff_type: str) -> bool:
    """False only when the invoice is gradeable and above the ceiling; an ungradeable one is not a pass
    the caller can count -- ask `default_tariff_invoice_excess_p_per_kwh` for the None."""
    excess = default_tariff_invoice_excess_p_per_kwh(invoice, tariff_type)
    return excess is None or excess == 0.0


# ADVISOR_STEER_BACKBILLING_GATE.md item 1(c): "add the cap as a pre-bill
# Tier-1 invariant (a catch-up bill breaching 12 months without a recorded
# fault attribution is HELD)". Registered here as the named/sourced rule;
# enforced by check_back_billing_cap_respected() below and wired into the
# pre-bill validation gate (company/billing/pre_bill_validation.py).
BACK_BILLING_CAP_RESPECTED = StructuralInvariant(
    id="back_billing_cap_respected",
    description=(
        "A catch-up bill that breaches the SLC 21BA 12-month recovery "
        "window, with no recorded customer-fault attribution, must not "
        "charge the excess -- it must be written off, not billed"
    ),
    # Fresh Expert-Hour finding (2026-07-12): this previously said "domestic/
    # microbusiness", overclaiming coverage the mechanism doesn't enforce --
    # this check passes is_domestic = segment == "resi" and never supplies
    # `is_microbusiness` (back_billing.py has accepted it since 2026-10-05,
    # when its "SLC 31A, domestic-only" claim was corrected). Real UK back-billing rules DO also
    # protect microbusinesses -- that is a genuine, registered coverage gap
    # (PRIORITIES.md backlog), not something to paper over by citing a wider
    # source than what's actually enforced.
    source="Ofgem SLC 21BA (domestic back-billing protection -- microbusiness NOT yet enforced, see PRIORITIES.md)",
    # REGULATION_COMMONS_DOCTRINE.md item 3 backfill: the real anchor date,
    # matching company/billing/back_billing.py's own _BACK_BILLING_RULES_START
    # constant -- not fabricated, cited from the same source that constant
    # already carries. No effective_to: still in force.
    effective_from=date(2018, 5, 1),
)


# BILL_TO_LEDGER_LINKAGE.md (2026-07-12, P0): "for any period, revenue
# recognised on the billed clock == sum of bills issued (to the penny;
# divergence = held exception)". Investigation confirmed the board's
# published headline (total_net_gbp, saas/reporting/annual_report.py:581)
# is settlement-derived and structurally never reads bills at all -- a real,
# already-existing SEPARATE P&L view (saas/ledger.py's derive_pnl(),
# "financial.ledger.*"/"ledger_pnl" in the report) IS bill-derived (its
# billing_event.amount_gbp is literally bill["total_amount_gbp"]), but until
# this steer it recognised revenue for HELD bills too -- a bill the pre-bill
# Tier-1 gate has not cleared for issue, which is a real revenue-recognition
# error (you cannot recognise revenue for a bill you have not sent).
# simulation/run_phase4c_on_phase2b.py now filters to validate_bills()'s
# PASSING population before calling build_ledger() -- this check is the
# regression guard so a future refactor can't silently reintroduce the gap.
BILLED_CLOCK_RECONCILES_WITH_ISSUED_BILLS = StructuralInvariant(
    id="billed_clock_reconciles_with_issued_bills",
    description=(
        "The ledger's recognised billed revenue (sum of billing_event "
        "amounts) must equal the sum of total_amount_gbp across only the "
        "bills that actually passed the pre-bill Tier-1 gate (were "
        "genuinely issued) -- never bills still HELD in the exception queue"
    ),
    source="Real revenue-recognition principle: a supplier cannot book revenue for an unissued bill",
)


# INVARIANT_LIBRARY_REDTEAM.md (2026-07-13) C1: the flagship vat_by_segment
# control was a production tautology -- it checked the bill's VAT rate against
# the rate its own `segment` label implies, both derived from the same label,
# so it could never catch a MISLABEL (the C6 SME-as-Household class it is named
# for). This structural invariant registers the independent cross-check
# (enforced by check_vat_consistent_with_consumption() above and wired into the
# pre-bill validation gate): the applied VAT rate must be consistent with the
# segment IMPLIED BY METERED CONSUMPTION, not only with the declared label.
VAT_SEGMENT_MATCHES_CONSUMPTION = StructuralInvariant(
    id="vat_segment_matches_consumption",
    description=(
        "The VAT rate applied to a bill must be consistent with the segment "
        "IMPLIED BY METERED CONSUMPTION, not only with the bill's own declared "
        "segment label -- a domestic (5%) rate on an I&C-scale metered load is "
        "the C6 SME-as-Household mislabel. Independent of the label, so it "
        "catches a mislabel the arithmetic label-vs-rate check (a tautology) "
        "structurally cannot. One-directional: only a clearly non-domestic "
        "load contradicts a domestic rate; low consumption cannot refute a "
        "business label (a genuine microbusiness consumes domestic volumes)."
    ),
    source="HMRC VAT Notice 701/19 + Ofgem TDCV bands (INVARIANT_LIBRARY_REDTEAM.md C1; R10 C6 class)",
)


# --- Structural bill-integrity invariants (atom F6_rebuild) ---
#
# INVARIANT_LIBRARY_REDTEAM.md (2026-07-13) gaps 2-4: three load-bearing
# structural sanity controls any real biller has, absent until now. Registered
# as the named/sourced CLASS rules (R10 -- closure is the class, not the
# instance); enforced by the same-named check_*() predicates below and wired
# into the pre-bill validation gate. Each is mutation-tested (R15): inject its
# exact named defect and the control MUST fire. All fail CLOSED on
# missing/malformed input (an unverifiable value is a failed check, never a
# pass).
#
# REBUILD NOTE (F6_rebuild): the first F6 build was DROPPED because its footing
# check omitted catchup_adjustment_gbp from the total, so it HELD every
# legitimate back-billing catch-up bill -- moving 147 real bills out of the
# margin bridge's issued population and shifting its residual (41 -> 58). The
# catch-up adjustment is a legitimate component of a catch-up bill's printed
# total, stamped on OUTSIDE the four category line-item fields (verified against
# the real run population: total - sum(four line items) == catchup_adjustment_gbp
# to the penny for all 147 catch-up bills in run_output_latest.json; the margin
# bridge's Item 3 accounts for exactly this amount). So the footing component
# set here includes it.

BILL_FOOTS = StructuralInvariant(
    id="bill_foots",
    description=(
        "A bill's declared total (total_amount_gbp) must equal the sum of its "
        "own components -- commodity + non-commodity + standing charge + VAT, "
        "PLUS any catch-up (back-billing) adjustment stamped onto the total "
        "outside the four category fields -- to the penny. Named defect: a GBP "
        "999,999 total printed on GBP 88 of line items, which passed because the "
        "total was never asserted to foot. Not-applicable only when no total is "
        "declared (nothing to disagree with the components); a present-but-"
        "unreadable total fails CLOSED. Sign-invariant, so a legitimate credit "
        "note (total and components share sign) foots normally."
    ),
    source="Basic biller arithmetic footing (INVARIANT_LIBRARY_REDTEAM.md gap 2; R10)",
)

# D_money_boundary_reconciliation (2026-08-03), the R10 CLASS extension of
# BILL_FOOTS. BILL_FOOTS checks the COMPUTED bill -- full-precision floats
# straight out of saas/bill_generator.py, where footing holds trivially and to
# a 5p tolerance. Nothing checked the PRINTED bill, and that is where the real
# defect lived: tools/generate_billing_ledger.py rounded each of the four line
# items independently and rounded the raw total independently again, so
# 533/1441 bills in the 2026-07-28 measured run (37.0%), and 534/1603 printed
# invoices in the published docs/state/billing_ledger.json at the time of this
# build (33.3%),
# printed a column of figures that did not add up to their own total
# (docs/design/MONEY_REPRESENTATION_EVIDENCE.md §2).
#
# KEYSET GAP, NAMED NOT PAPERED OVER (2026-08-03 HARDEN walk of the deployed
# surface). This control's reach is exactly _FOOTING_COMPONENT_KEYS plus the
# declared total; it is structurally blind to every other printed figure on the
# same invoice, and the walk found two live populations it therefore passes:
#   (1) standing_charge_gbp_per_day prints raw float residue -- 0.24000000000000002,
#       0.23983870967741938 -- on 396/1603 indexed invoices. It is a rate, not a
#       penny figure (a real bill prints it as p/day to 2dp of a PENNY), so
#       quantizing it to _PENNY would be the WRONG fix and it is deliberately
#       not bolted on here; it needs a declared rate precision.
#   (2) commodity_amount_gbp cannot be re-derived from the printed
#       consumption_kwh x unit_rate_p_per_kwh on 1382/1603 indexed invoices,
#       because the printed unit rate is a 1dp rounding of a full-precision
#       rate (proportional, ~0.05%: worst case 20.86 on a 38,818.33 bill).
# Both are the SAME customer-facing class as the footing defect -- a figure on
# the face of the bill the customer cannot reproduce -- but neither is a
# footing defect, and widening this control to cover them would make one check
# answer two different questions. They are queued as their own atom
# (D_printed_figure_rederivation), per SELF-INTERRUPT DISCIPLINE.
#
# The class is "a quantized representation of a bill whose parts don't sum to
# its whole", and the tolerance must be ZERO here precisely because these are
# the printed values: a customer re-adding the column gets an exact answer or
# the bill is wrong. A penny-tolerant printed check would pass the very defect
# it exists to catch -- the entire observed population was off by 1-2p.
PRINTED_BILL_FOOTS_EXACTLY = StructuralInvariant(
    id="printed_bill_foots_exactly",
    description=(
        "A RENDERED invoice's printed line items must sum EXACTLY -- zero "
        "tolerance, to the penny as printed -- to the total printed on the "
        "same invoice, and every FOOTING figure -- the components it sums and "
        "the total itself -- must be penny-quantized. Named defect: line items "
        "94.50 + 34.15 + 8.36 + 6.85 "
        "printed against a total of 143.88 (they sum to 143.86), because the "
        "components and the total were each rounded independently from full-"
        "precision floats. Distinct from bill_foots, which checks the COMPUTED "
        "bill at full precision and 5p tolerance: a bill can foot as computed "
        "and still not foot as printed, which is what the customer sees. "
        "Sign-invariant (a credit note foots normally). A missing or "
        "unreadable printed total, an unreadable component, a non-finite "
        "figure, or a printed figure carrying sub-penny precision all fail "
        "CLOSED -- a printed figure that cannot be reconciled has already "
        "failed the only test that matters on a bill's face."
    ),
    source=(
        "SLC 6.7 billing accuracy / basic biller arithmetic footing at the print "
        "boundary (docs/design/MONEY_REPRESENTATION_EVIDENCE.md §2 [ACT]; R10 "
        "class extension of bill_foots)"
    ),
)

PRINTED_LINE_REDERIVES = StructuralInvariant(
    id="printed_line_rederives",
    description=(
        "Every printed line on a RENDERED invoice that shows a quantity and a "
        "rate must reproduce its own printed amount from them, exactly, at the "
        "precision printed: printed_quantity x printed_rate == printed_amount "
        "to the penny. Named defect: a bill printing '317.9 kWh x 11.90p = "
        "GBP 37.82' -- the product is 37.83, so the arithmetic on the face of "
        "the bill does not hold; 86.1% of rendered usage lines and 243 "
        "standing-charge lines failed this. Distinct from "
        "printed_bill_foots_exactly, which asks whether the COLUMN adds to the "
        "TOTAL: a bill can foot perfectly and still show a usage line whose "
        "own multiplication is wrong, which is the same customer test one "
        "level down. A line may legitimately print NO rate (an amount whose "
        "pricing no single unit rate generated); what it may not do is print a "
        "rate that does not reproduce the amount beside it. Fails CLOSED on a "
        "line that shows a rate but no quantity or no amount, on unreadable or "
        "non-finite figures, and on a printed rate carrying more precision "
        "than the display policy admits."
    ),
    source=(
        "SLC 6.7 billing accuracy / the customer's own arithmetic at the print "
        "boundary (maturity map D_printed_figure_rederivation; R10 class "
        "extension of printed_bill_foots_exactly)"
    ),
)

BILL_LINE_ITEMS_NON_NEGATIVE = StructuralInvariant(
    id="bill_line_items_non_negative",
    description=(
        "No bill line item (commodity, non-commodity, standing charge, VAT) may "
        "be negative -- a negative charge is an absurd bill. The ONE legitimate "
        "exception is a catch-up OVERCHARGE correction, a genuine CREDIT note "
        "whose amounts are correctly negative (D3_catchup_rebilling); it is "
        "exempted exactly as the pre-bill gate's subtotal check already exempts "
        "it, and its VAT rate is still validated on magnitudes. Malformed "
        "(non-numeric) amounts fail CLOSED."
    ),
    source="Basic biller sign sanity -- no negative charges (INVARIANT_LIBRARY_REDTEAM.md gap 3; R10)",
)

BILL_PERIOD_TEMPORAL_SANE = StructuralInvariant(
    id="bill_period_temporal_sane",
    description=(
        "A bill's period_start must not fall AFTER its period_end. Named defect: "
        "a reversed-date bill was silently CLAMPED to a 1-day period by "
        "_days_in_period() and issued, rather than REJECTED. Missing or "
        "unparseable period dates fail CLOSED -- a bill with no readable period "
        "cannot be validated (REJECT, never the previous silent clamp)."
    ),
    source="Basic biller temporal sanity -- dates make sense (INVARIANT_LIBRARY_REDTEAM.md gap 4; R10)",
)

SUPPLY_START_NOT_BEFORE_FIRST_OBSERVABLE = StructuralInvariant(
    id="supply_start_not_before_first_observable",
    description=(
        "A CRM account's recorded supply_start must not predate the earliest "
        "thing we ever observed about that account (its acquisition/registration "
        "event, first meter read, or first issued bill). Named defect: a "
        "re-contracted successor account had the PREDECESSOR's term anchor "
        "written into its supply_start column, stamping a relationship start "
        "~5 years before the customer existed and inflating every tenure-derived "
        "figure downstream. This closes the CLASS, not the instance: any account, "
        "any run, whose supply_start predates its own first observable FAILS. "
        "An explicitly UNKNOWN (None) supply_start PASSES -- an honest absence "
        "cannot claim a phantom tenure, and it is the required answer where the "
        "real date is unrecoverable. A record with NO observables at all FAILS: "
        "an unavailable check is a failed check, never a green one (R15 "
        "fail-open), as does a record missing the supply_start key entirely or "
        "carrying an unparseable date."
    ),
    source=(
        "CRM relationship-start truth -- coldwalk:c1_2_successor_acquisition_date_mismatch "
        "(adjudicated-real 2026-07-12); R10 class closure for "
        "C_supply_start_semantic_separation"
    ),
)

#: Observable fields a CRM account record may carry, any of which bounds the
#: earliest point we knew the account existed. Deliberately a fixed keyset: a
#: caller cannot pass an empty/unknown key and have the check quietly pass.
_SUPPLY_START_OBSERVABLE_FIELDS = (
    "acquisition_event_date",
    "first_meter_read_date",
    "first_issued_bill_date",
)


def check_supply_start_not_before_first_observable(record: dict) -> bool:
    """SUPPLY_START_NOT_BEFORE_FIRST_OBSERVABLE enforcement.

    Input is a CRM account record dict carrying `supply_start` plus whichever of
    `_SUPPLY_START_OBSERVABLE_FIELDS` are known. Passes iff supply_start is on
    or after the earliest known observable, or is explicitly UNKNOWN.

    R15 independence: this predicate re-derives the bound from the observables
    directly and deliberately does NOT import `company.crm.supply_start`. The
    checker must not borrow its answer from the code it audits -- if the
    derivation rule regresses, this must still fire.

    Fail-closed cases, each a fail-open pattern this control exists to resist:
      * `supply_start` key ABSENT -> False (a record that never declares the
        field is malformed; only an explicit None counts as honest UNKNOWN).
      * no observables present, or all None -> False (nothing to check against
        is a FAILED check, not a passed one).
      * any observable present but unparseable/non-string -> False.
      * `supply_start` present but unparseable -> False.
    """
    if "supply_start" not in record:
        return False  # fail closed: the field must be declared, even as UNKNOWN

    earliest = None
    for field in _SUPPLY_START_OBSERVABLE_FIELDS:
        raw = record.get(field)
        if raw is None:
            continue
        try:
            observed = date.fromisoformat(raw)
        except (ValueError, TypeError):
            return False  # fail closed: a corrupt observable is not a pass
        if earliest is None or observed < earliest:
            earliest = observed
    if earliest is None:
        return False  # fail closed: an unavailable check is a failed check

    supply_start = record["supply_start"]
    if supply_start is None:
        return True  # honest UNKNOWN -- no phantom tenure is being claimed
    try:
        started = date.fromisoformat(supply_start)
    except (ValueError, TypeError):
        return False  # fail closed: unparseable date
    return started >= earliest


# --- Segment debt T&C (atom C11_segment_debt_policy; world twin W2_9) ---
#
# The company applies debt terms & conditions from OBSERVABLE segment +
# PUBLISHED regulation only (company/compliance/segment_debt_policy.py). These
# three structural invariants register the law the company reads; the checker
# below (delegating to that module) is the Tier-1 control that FIRES when a
# wrong-segment T&C is applied. The correct-side is derived independently of
# the applied terms (anti-tautology, R15).

DEBT_INTEREST_BUSINESS_ONLY = StructuralInvariant(
    id="debt_interest_business_only",
    description=(
        "Statutory late-payment interest (base rate + 8pts) applies to BUSINESS "
        "debts only (SME/I&C) under LPCDCA 1998; it is EXCLUDED for domestic "
        "customers, whose energy debt is a consumer contract the Act does not "
        "cover. Charging a domestic arrears account statutory interest is the "
        "named wrong-segment defect this control fires on."
    ),
    source=(
        "Late Payment of Commercial Debts (Interest) Act 1998 (business "
        "statutory interest; domestic consumer debt excluded)"
    ),
    # REGULATION_COMMONS_DOCTRINE.md item 3 backfill: the Act's real
    # commencement date, cited not fabricated (initially small-business
    # creditors; extended to all B2B debt by 7 Aug 2002). No effective_to:
    # still in force.
    effective_from=LPCDCA_EFFECTIVE_FROM,
)

DEBT_NO_DOMESTIC_LATE_CHARGES = StructuralInvariant(
    id="debt_no_domestic_late_charges",
    description=(
        "A DOMESTIC arrears account carries NO late-payment charge -- domestic "
        "late-payment charges are largely regulated out under Ofgem SLC / "
        "Consumer Duty fairness. A late charge applied to a domestic account is "
        "the named wrong-segment defect this control fires on. Business "
        "commercial T&C may include a late charge, so this bites domestic only."
    ),
    source="Ofgem Standard Licence Conditions / Consumer Duty (domestic charge restrictions)",
    # effective_from left None per this module's own convention (no single
    # registered date anchored in this codebase's evidence; treat as in force
    # for all modelled years -- fabricating a date would be worse).
)

DEBT_TARIFF_ELIGIBILITY_PAYMENT_CONDITIONED = StructuralInvariant(
    id="debt_tariff_eligibility_payment_conditioned",
    description=(
        "Payment-conditioned tariff eligibility (DD-discount / good-payer "
        "gating) is LAWFUL for both segments, but constrained: a DD tariff must "
        "be set off a realistic consumption estimate and must not be used to "
        "over-collect credit (Ofgem Direct Debit Market Compliance Review). "
        "Modelled as a permitted-but-constrained policy flag, not a free "
        "parameter -- so 'good payer discount' cannot be read as licence to "
        "over-hold credit from the same reliable payers."
    ),
    source="Ofgem Direct Debit Market Compliance Review (active 2026 enforcement)",
)


def check_debt_terms_lawful_for_segment(segment, applied, as_of) -> bool:
    """Tier-1 control for the segment-debt-T&C invariants above: returns False
    (FIRES) when a wrong-segment debt T&C is applied (a domestic late charge,
    statutory interest on a domestic account, or a business interest charge at
    the wrong statutory rate). Independent of the applied terms and fails
    closed on missing/malformed input (R15). Delegates to
    company/compliance/segment_debt_policy.py -- the company's own reading of
    the law, never a SIM ground-truth read."""
    return _check_debt_terms_lawful_for_segment(segment, applied, as_of)


def correct_debt_terms_for_segment(segment, as_of):
    """The correct debt T&C the company should apply to a segment on a date --
    the company's OWN policy object (segment_debt_policy.select_debt_terms).
    Exposed here so consumers reach the whole segment-debt library through one
    module, matching vat_rate_for_segment's placement."""
    return _select_debt_terms(segment, as_of)


# --- Cross-surface payment-channel consistency (atom
# W2_payment_channel_dd_consistency_invariant) ---
#
# The absurdity: a customer recorded as paying by STANDARD CREDIT carries a
# "Direct debit returned" arrears stage. A COO reading that book stops reading.
#
# R10 forbids closing this with the C1g instance fix. The closure is the CLASS
# rule below, so any record pairing a non-DD method with a DD-only artefact
# fails automatically, on every surface, forever.
#
# MEASURED before landing (2026-08-03, the mint's own "bound the class size"
# requirement, real artefacts not fixtures):
#   * docs/state/billing_ledger.json -- 5 customers / 12 arrears cases
#     (C1g, C4, C5, C6, C8) carry a DD_FAILED stage on a standard_credit method.
#   * site/data/customer_sample.json -- 8 customers carry dd_failed > 0 on a
#     non-DD channel. The DISCOVER doc predicted 3, reasoning that SME/I&C
#     customers "carry no resi behavioural trajectory". They all do; see the
#     residual note on the atom.
PAYMENT_CHANNEL_DD_CONSISTENCY = StructuralInvariant(
    id="payment_channel_dd_consistency",
    description=(
        "A payment/arrears record whose method is not Direct Debit must carry "
        "ZERO Direct-Debit-only artefacts: no DD_FAILED arrears stage, no "
        "'Direct debit returned' note, no dd_failure_reason, no dd_failed "
        "count and no non-zero dd_fail_rate. Symmetric across the billing "
        "ledger and the behavioural/sample surface, because the absurdity is "
        "the pairing itself and does not care which generator emitted it. "
        "One-directional by design: it never asserts that a DD customer MUST "
        "fail, so a genuine Direct Debit failure passes untouched and real "
        "bad-debt signal is not deleted to make the count look better (R12)."
    ),
    # The mechanism, not a clause number invented to look authoritative: an
    # unpaid-Direct-Debit return is raised through the Bacs Direct Debit
    # Scheme against an active Direct Debit Instruction. A customer with no
    # DDI has nothing that can be returned -- the event is not merely unlikely
    # for them, it has no way to exist.
    source=(
        "Bacs Direct Debit Scheme -- an unpaid-DD return can only be raised "
        "against an active Direct Debit Instruction, so a customer with no DDI "
        "cannot generate one (R10 class closure for the C1g standard-credit "
        "'Direct debit returned' defect)"
    ),
)


# --- No dunning of a debt the ledger shows cleared (atom EP4, 2026-10-03) ---
#
# The collections journey (company/billing/collections_journey.py) now RECORDS each dunning step,
# dated, per account. Before that record existed this rule had nothing to read: the step was
# selected and thrown away. The harm is concrete -- a reminder, final notice or agency hand-over sent
# to a household that has paid -- and EP4's origin note binds R10: the class fails here, for every
# journey, rather than one selector being patched.
#
# THE WITNESS IS THE LEDGER'S BALANCE, NOT THE SELECTOR'S INPUT. `select_dunning_step` reads FIFO-
# aged items; this reads only the rolling balance on the step's date. A selector that dunned off a
# stale item list, a mis-dated item, or nothing at all is caught by a read it does not share.
DUNNING_REQUIRES_AN_UNCLEARED_DEBT = StructuralInvariant(
    id="dunning_requires_an_uncleared_debt",
    description=(
        "No dunning step -- reminder, notice, plan offer, agency or recovery step -- may be issued "
        "on a date when the company's own ledger shows the account owes nothing, and none may be "
        "issued on or after the date the same journey recorded the debt cured. One-directional: it "
        "never requires a step to be taken, so a hold or a forbearance passes untouched."
    ),
    # No clause number is invented here. A collection step presupposes a sum owed; a demand for
    # money not owed is information that is not accurate, which Ofgem's Standards of Conduct (SLC 0)
    # forbid. The commons holds no quoted text of SLC 0 or SLC 27 yet -- a named gap, not a citation.
    source=(
        "Ofgem SLC 0 Standards of Conduct (accurate, not misleading information) and SLC 27 "
        "(debt recovery presupposes a debt owed); statute text not yet in the regulation commons"
    ),
)

#: Journey stages that are not a step to collect: the opening, the hold, the exit.
#: A write-off is a release of the debt, not a demand for it, so it is not a dunning stage.
_NON_DUNNING_JOURNEY_STAGES = frozenset({"missed_payment", "moratorium_hold", "cured", "write_off"})


def dunning_of_a_cleared_debt(journey: dict, balance_on) -> list[dict]:
    """DUNNING_REQUIRES_AN_UNCLEARED_DEBT over one journey record: every dunning stage taken when
    the ledger shows the account owing nothing, or on/after the journey's own cure.

    `balance_on(account_id, date)` is the company ledger's rolling balance on that date. A penny or
    less reads as cleared -- the threshold `arrears_engine.age_balance` already treats as not in
    arrears. Returns findings, empty when lawful; `refuse_dunning_of_a_cleared_debt` raises on them.
    """
    account = journey["account_id"]
    cured_on = min((s["on"] for s in journey["stages"] if s["stage"] == "cured"), default=None)
    findings = []
    for s in journey["stages"]:
        if s["stage"] in _NON_DUNNING_JOURNEY_STAGES:
            continue
        balance = balance_on(account, date.fromisoformat(s["on"]))
        if balance <= 0.005 or (cured_on is not None and s["on"] >= cured_on):
            findings.append({
                "check": DUNNING_REQUIRES_AN_UNCLEARED_DEBT.id,
                "account_id": account, "stage": s["stage"], "on": s["on"],
                "ledger_balance_gbp": balance, "cured_on": cured_on,
            })
    return findings


class DunningOfAClearedDebtError(Exception):
    """A dunning step was issued to an account whose ledger shows the debt cleared."""


def refuse_dunning_of_a_cleared_debt(journey: dict, balance_on) -> None:
    """The preventive form: RAISES naming each step, its date and the balance the ledger held."""
    findings = dunning_of_a_cleared_debt(journey, balance_on)
    if findings:
        raise DunningOfAClearedDebtError("; ".join(
            f"{f['account_id']} {f['stage']} on {f['on']} with the ledger at "
            f"GBP {f['ledger_balance_gbp']} (cured {f['cured_on']})" for f in findings))


# --- No step at a premise this company no longer supplies (2026-11-23) ---
#
# The desk asked the world to fit a prepayment meter at ACC-SYN-2016-005 four months after the
# account closed (docs/staging/SEAT_FINDING_THE_DESK_OFFERS_A_PREPAYMENT_METER_TO_A_HOUSEHOLD_THAT_
# HAS_LEFT_2026-11-23.md). The gate's `account_still_supplied` column refuses it at the source; this
# reads the journey RECORD, so a premise stage added later by a route that skips the gate is caught
# by a read it does not share. The closure date is the company's own record, never the world's
# `churned_billing_accounts`.
NO_PREMISE_STEP_AFTER_SUPPLY_ENDED = StructuralInvariant(
    id="no_premise_step_after_supply_ended",
    description=(
        "No collections step taken AT THE PREMISE -- a prepayment meter offered or fitted, a remote "
        "switch, a warrant, a disconnection -- may be dated after the last day the company's own "
        "record holds it supplied the account. A closed account's debt goes to final-account "
        "recovery. One-directional: letters, write-off and agency placement are untouched."
    ),
    source=(
        "Logic, not a published sentence: a meter is fitted, and a supply cut, at a supplied premise "
        "(SLC 27.6(a)(iii), 28.22 presuppose one). Final-account route: "
        "docs/market_research/debt_and_collections.md, the closed-account write-off convention"
    ),
)

#: Journey stages that are a step taken at the premise. The 90-day rung itself
#: (`prepayment_or_debt_agency`) is a label that also names the agency route, so it is not one;
#: the offer it makes, and the meter fitted on it, are.
PREMISE_JOURNEY_STAGES = frozenset({"prepayment_offered", "prepayment"})


def premise_steps_after_supply_ended(journey: dict, supply_ended_on) -> list[dict]:
    """NO_PREMISE_STEP_AFTER_SUPPLY_ENDED over one journey record. `supply_ended_on` is the last day
    the company supplied the account, or None where it holds no closure. Returns findings."""
    if supply_ended_on is None:
        return []
    return [{"check": NO_PREMISE_STEP_AFTER_SUPPLY_ENDED.id, "account_id": journey["account_id"],
             "stage": s["stage"], "on": s["on"], "supply_ended_on": supply_ended_on.isoformat()}
            for s in journey["stages"]
            if s["stage"] in PREMISE_JOURNEY_STAGES
            and date.fromisoformat(s["on"]) > supply_ended_on]


class PremiseStepAfterSupplyEndedError(Exception):
    """A step was taken at a premise the company's own record says it no longer supplied."""


def refuse_premise_step_after_supply_ended(journey: dict, supply_ended_on) -> None:
    """The preventive form: RAISES naming each step, its date and the last day supplied."""
    findings = premise_steps_after_supply_ended(journey, supply_ended_on)
    if findings:
        raise PremiseStepAfterSupplyEndedError("; ".join(
            f"{f['account_id']} {f['stage']} on {f['on']}, supply ended {f['supply_ended_on']}"
            for f in findings))


# --- The Ban on Acquisition-only Tariffs (roadmap R4, 2026-08-28) ---
#
# WHY THIS IS BASELINE AND NOT CURRICULUM, stated because R13 turns on it. This registers a
# published licence condition with its real commencement date, decided from Ofgem's own text and
# blind to what it does to our P&L -- which is the fidelity half of the split, not the difficulty
# half. Nothing here is named, versioned or chosen: the law applied to every GB domestic supplier
# from 2022-04-01 whether or not it suited them, and a world in which it does not apply is a less
# accurate world rather than an easier one. The director's read, 2026-08-28, and mine.
#
# WHAT THE LAW SAYS. SLC 22B, in force 2022-04-01, prohibits a domestic supplier from offering a
# fixed-term tariff to prospective customers that is not also available to its existing ones. The
# escape is narrow and named: the BAT's Market-wide Derogation, which in Ofgem's words "enables
# suppliers to offer bespoke, retention-only deals to their existing customers when they are
# coming to the end of a fixed-term deal". So the asymmetry is ONE-DIRECTIONAL -- a deal only
# existing customers can have is lawful; a deal only new customers can have is not.
#
# WHY IT MATTERS HERE RATHER THAN BEING ONE MORE REGISTERED CLAUSE. Before April 2022 the cheapest
# prices in the GB market were acquisition-only, and that asymmetry is a large part of what drove
# the switching volumes this world's churn model is calibrated on. Our world applies ONE set of
# retention and acquisition physics across 2016-2025 and spans the discontinuity without noticing
# it. Registering the condition is the first step; the check below is what makes our own book
# answerable to it.
#
# The Market-wide Derogation was extended and the ban is proposed to run to 2027-03-31, so there
# is deliberately no `effective_to`: an end date nobody has legislated would be a fabricated one.
NO_ACQUISITION_ONLY_TARIFF = StructuralInvariant(
    id="no_acquisition_only_tariff",
    description=(
        "From 2022-04-01 a domestic fixed-term tariff offered to a NEW customer must also be "
        "available to existing customers. The reverse is lawful: a retention-only deal at the "
        "end of an existing customer's fixed term is expressly permitted by the BAT's "
        "Market-wide Derogation. One-directional by design -- this never asserts that existing "
        "and new customers must pay the SAME, only that nothing is offered to new customers "
        "alone. Domestic only; the condition does not reach non-domestic supply."
    ),
    source=(
        "Ofgem Standard Licence Condition 22B, Ban on Acquisition-only Tariffs, in force "
        "2022-04-01; retention deals permitted under the BAT Market-wide Derogation"
    ),
    effective_from=date(2022, 4, 1),
)


def acquisition_only_tariff_breaches(offers: list, as_of) -> dict:
    """Which of `offers` breach SLC 22B on `as_of`, and how many could not be read.

    An offer is `{"customer_class": "new"|"existing", "unit_rate_gbp_per_mwh": float,
    "segment": str, "commodity": str}`. Offers are compared within their own
    (segment, commodity) group, because a domestic electricity price says nothing about
    whether a gas price was acquisition-only.

    TWO FAILURE MODES ARE KEPT APART ON PURPOSE, and the distinction is the point of returning a
    dict rather than a bool. A BREACH is a claim about our conduct. An offer this function could
    not READ is a claim about the artefact. Collapsing them -- refusing on anything unreadable --
    is a control with a blast radius far wider than the defect it names, and this project found
    three of those in one day on 2026-08-27. So unreadable offers are counted and returned; they
    never become breaches, and they never silently vanish either.

    Returns `{"breaches": [...], "offers_that_could_not_be_read": int, "in_scope": int}`.
    """
    if as_of is None or as_of < NO_ACQUISITION_ONLY_TARIFF.effective_from:
        # Lawful before commencement, and this is the whole reason the invariant is time-indexed.
        # An acquisition-only tariff in 2019 is not a breach; it is what the market was.
        return {"breaches": [], "offers_that_could_not_be_read": 0, "in_scope": 0}

    unreadable = 0
    groups: dict = {}
    for offer in offers or []:
        try:
            klass = offer["customer_class"]
            rate = float(offer["unit_rate_gbp_per_mwh"])
            segment = offer.get("segment", "resi")
            commodity = offer.get("commodity", "electricity")
        except (KeyError, TypeError, ValueError):
            unreadable += 1
            continue
        if klass not in ("new", "existing") or rate <= 0:
            unreadable += 1
            continue
        if segment != "resi":
            continue  # the condition is domestic-only; out of scope is not a pass
        groups.setdefault((segment, commodity), []).append((klass, rate, offer))

    breaches = []
    in_scope = 0
    for (_segment, _commodity), rows in groups.items():
        existing = [r for k, r, _ in rows if k == "existing"]
        best_existing = min(existing) if existing else None
        for klass, rate, offer in rows:
            if klass != "new":
                continue
            in_scope += 1
            # A new-customer price no existing customer could have obtained that day. With no
            # existing-customer offer on record at all there is nothing the new price could have
            # matched, so it is acquisition-only by construction.
            if best_existing is None or rate < best_existing - 1e-9:
                breaches.append({
                    "offer": offer,
                    "new_customer_rate_gbp_per_mwh": rate,
                    "best_rate_available_to_existing": best_existing,
                })

    return {
        "breaches": breaches,
        "offers_that_could_not_be_read": unreadable,
        "in_scope": in_scope,
    }


def check_no_acquisition_only_tariff(offers: list, as_of) -> bool:
    """Tier-1 control for SLC 22B: False (FIRES) when a new-customer-only price was offered.

    Two ways to fire, and the second is the anti-fail-open leg: a real breach, or a population
    that was handed offers and could read NONE of them. The second is not a compliance claim --
    it is this control saying it has no evidence, which is a failed check rather than a pass
    (R15 FAIL-SILENT). A mixed population where SOME offers read is judged on those, with the
    unreadable count available from `acquisition_only_tariff_breaches`.
    """
    result = acquisition_only_tariff_breaches(offers, as_of)
    if offers and result["in_scope"] == 0 and result["offers_that_could_not_be_read"] == len(offers):
        return False
    return not result["breaches"]



# A DISCRETIONARY PRICE MOVE MAY COST MARGIN; IT MAY NEVER SELL BELOW COST. Not law: no licence
# condition sets a floor under a domestic fixed tariff (the cap is a ceiling, and SLC 4B asks a
# supplier to manage mutualisable costs responsibly, not to price at any level). It is this
# supplier's own rule, stated by its renewal desk (`renewal_desk._apply_competitive_ceiling`: "an
# undercut ceiling may cost margin, it may never force a sale below cost") and broken by the rate
# chain's portfolio premium on 15 of 18 electricity renewals to 2017-03-31
# (SEAT_FINDING_B8_Q5_WHY_THE_RENEWAL_FIX_SITS_BELOW_ITS_OWN_COST_FLOOR_2026-10-12.md).
# The floor counts only what the offer priced off -- the company's own forward and the policy and
# network costs it locked -- so a rate AT the floor still recovers no operating cost: the rule is
# the least a supplier could hold itself to, not a margin. Knowledge:
# site/data/knowledge_topics.json -> acquisition-and-retention-economics.
DISCRETIONARY_RATE_NOT_BELOW_OWN_COST_FLOOR = StructuralInvariant(
    id="discretionary_rate_not_below_own_cost_floor",
    description=(
        "A unit rate the supplier contracts after its own discretionary adjustments is not below "
        "its own cost floor for that term -- the forward it priced off plus the pass-through "
        "costs it locked -- unless the rate was struck below it before any adjustment or the "
        "default tariff cap clamped it there"
    ),
    source=(
        "Supplier's own pricing rule (company/pricing/renewal_desk.py, _apply_competitive_"
        "ceiling); context, not a price floor: Ofgem SLC 4B Financial Responsibility Principle"
    ),
)


def own_cost_floor(company_forward, locked_policy, locked_network) -> Optional[float]:
    """The term's own cost floor, GBP/MWh: its forward plus the two costs it locked. `None` when
    any of the three is unknown -- a partial sum would read as a floor and be one nobody struck."""
    if company_forward is None or locked_policy is None or locked_network is None:
        return None
    return company_forward + locked_policy + locked_network


def discretionary_rate_shortfall_below_own_cost_floor(
    contracted, *, entered, cost_floor, cap=None,
) -> Optional[float]:
    """How far, GBP/MWh, `contracted` sits below the lowest rate the rule allows; `None` if it does
    not, or if there is no rate or no floor to grade (nothing was discounted against cost)."""
    if contracted is None or cost_floor is None:
        return None
    allowed = cost_floor
    if entered is not None:
        allowed = min(allowed, entered)
    if cap is not None:
        allowed = min(allowed, cap)
    shortfall = allowed - contracted
    return shortfall if shortfall > 1e-9 else None


def check_discretionary_rate_not_below_own_cost_floor(contracted, *, entered, cost_floor,
                                                      cap=None) -> bool:
    return discretionary_rate_shortfall_below_own_cost_floor(
        contracted, entered=entered, cost_floor=cost_floor, cap=cap) is None


class DiscretionaryRateBelowOwnCostFloorError(Exception):
    pass


def refuse_discretionary_rate_below_own_cost_floor(contracted, *, entered, cost_floor, cap=None,
                                                   where: str = "") -> None:
    """Raise, naming the shortfall and its terms, where the rule is broken."""
    shortfall = discretionary_rate_shortfall_below_own_cost_floor(
        contracted, entered=entered, cost_floor=cost_floor, cap=cap)
    if shortfall is not None:
        raise DiscretionaryRateBelowOwnCostFloorError(
            f"{where}: contracted {contracted:.4f}/MWh is {shortfall:.4f} below what "
            f"{DISCRETIONARY_RATE_NOT_BELOW_OWN_COST_FLOOR.id} allows (cost floor "
            f"{cost_floor:.4f}, entered {entered}, cap {cap}): a discretionary writer in the "
            f"rate chain priced under the cost the desk struck over")

# An expected credit loss is a share of money billed that will not be collected: it lies in [0, 1].
# A REALISED bad-debt charge can be negative -- provision made on earlier consumption is released
# when the debt is paid -- but a belief about the loss on future billing cannot be, or a debtor
# prices as a source of value. `company/pricing/default_belief.py` learned exactly that on thin cells
# (GOOD -0.0083, POOR -0.0046 and -0.0053 in the retention-netting pair, `df9792c57`) because its
# observation counted the release of opening provision as negative loss. Knowledge:
# docs/market_research/bad_debt_provisioning.md, *The expected loss on new billing*.
EXPECTED_LOSS_BELIEF_WITHIN_ZERO_AND_ONE = StructuralInvariant(
    id="expected_loss_belief_within_zero_and_one",
    description=(
        "Any expected-credit-loss belief the supplier prices or values with -- a share of future "
        "billing it expects not to collect -- is finite and lies in [0, 1]. A negative belief "
        "would make an account in arrears add value; one above 1 would lose more than was billed. "
        "The realised charge, which nets releases of earlier provision, is not bound by this"
    ),
    source=(
        "IFRS 9 5.5.17 (an expected credit loss is a probability-weighted shortfall of cash "
        "flows, never a gain); Ofgem Decision App. 2 Debt-related costs, May 2025, s.4.29 "
        "(the charge mixes current consumption with changes to earlier provisions)"
    ),
)


def check_expected_loss_belief_within_zero_and_one(rate) -> bool:
    return rate is not None and isfinite(rate) and 0.0 <= rate <= 1.0


class ExpectedLossBeliefOutOfRangeError(Exception):
    pass


def refuse_expected_loss_belief_out_of_range(rate, *, where: str = "") -> None:
    """Raise, naming the belief and where it was built, unless it is a share in [0, 1]."""
    if not check_expected_loss_belief_within_zero_and_one(rate):
        raise ExpectedLossBeliefOutOfRangeError(
            f"{where}: expected-loss belief {rate!r} is outside [0, 1] "
            f"({EXPECTED_LOSS_BELIEF_WITHIN_ZERO_AND_ONE.id}); a negative one usually means a "
            f"release of earlier provision was learned as a loss on new billing")


ALL_INVARIANTS: list = [
    NO_ACQUISITION_ONLY_TARIFF,
    VAT_RESIDENTIAL, VAT_SME,
    STANDING_CHARGE_ELEC_RESI, STANDING_CHARGE_ELEC_SME,
    STANDING_CHARGE_GAS_RESI, STANDING_CHARGE_GAS_SME,
    NON_COMMODITY_ELEC_RESI, NON_COMMODITY_ELEC_SME,
    NON_COMMODITY_GAS_RESI, NON_COMMODITY_GAS_SME,
    NON_COMMODITY_SHARE_OF_BILL,
    TDCV_ELEC_LOW, TDCV_ELEC_MEDIUM, TDCV_ELEC_HIGH,
    TDCV_GAS_LOW, TDCV_GAS_MEDIUM, TDCV_GAS_HIGH,
    RESI_CONSUMPTION_ENVELOPE_ELEC, RESI_CONSUMPTION_ENVELOPE_GAS,
    RESI_CONSUMPTION_ENVELOPE_ELEC_MONTHLY, RESI_CONSUMPTION_ENVELOPE_GAS_MONTHLY,
    UNIT_RATE_ELEC_RESI_BY_YEAR, UNIT_RATE_GAS_RESI_BY_YEAR,
    NET_MARGIN_PCT_OF_REVENUE, GROSS_MARGIN_PCT_OF_REVENUE,
    BAD_DEBT_RATE_RESI, BAD_DEBT_RATE_SME,
    BACK_BILLING_CAP_RESPECTED,
    SOLD_UNIT_RATE_WITHIN_CAP_EX_VAT,
    DEFAULT_TARIFF_INVOICE_WITHIN_HOUSEHOLD_CEILING,
    DISCRETIONARY_RATE_NOT_BELOW_OWN_COST_FLOOR,
    BILLED_CLOCK_RECONCILES_WITH_ISSUED_BILLS,
    VAT_SEGMENT_MATCHES_CONSUMPTION,
    BILL_FOOTS,
    PRINTED_BILL_FOOTS_EXACTLY,
    PRINTED_LINE_REDERIVES,
    BILL_LINE_ITEMS_NON_NEGATIVE,
    BILL_PERIOD_TEMPORAL_SANE,
    DEBT_INTEREST_BUSINESS_ONLY,
    DEBT_NO_DOMESTIC_LATE_CHARGES,
    DEBT_TARIFF_ELIGIBILITY_PAYMENT_CONDITIONED,
    PAYMENT_CHANNEL_DD_CONSISTENCY,
    SUPPLY_START_NOT_BEFORE_FIRST_OBSERVABLE,
    DUNNING_REQUIRES_AN_UNCLEARED_DEBT,
    NO_PREMISE_STEP_AFTER_SUPPLY_ENDED,
    EXPECTED_LOSS_BELIEF_WITHIN_ZERO_AND_ONE,
]


def vat_rate_for_segment(
    segment: str, *, fuel: Optional[str] = None, on: Optional[date] = None,
) -> Optional[float]:
    """The VAT rate for a segment's supply: 'resi' -> the reduced rate, anything else (SME/I&C)
    -> the standard rate, before the SME de minimis (`check_vat`).

    Given `fuel` and `on`, a domestic supply also takes the commons' dated exceptions: domestic
    electricity in GB is zero-rated from 2026-10-01 to 2027-06-30 (SI 2026/987; Notice 701/19). Without them the
    answer is the undated band, which is right for every day of 2016-2025 and wrong for a forward
    electricity day in that window, so a caller pricing a forward year must pass both. One without
    the other is refused: half a date is how the undated reading survives looking dated."""
    if (fuel is None) != (on is None):
        raise ValueError(f"vat_rate_for_segment needs both fuel and on, or neither (got fuel={fuel!r}, on={on!r})")
    if segment == "resi" and fuel is not None:
        for ex_fuel, start, end, rate in DOMESTIC_FUEL_VAT_EXCEPTIONS:
            if ex_fuel == fuel and start <= on <= end:
                return rate
    return VAT_RESIDENTIAL.value if segment == "resi" else VAT_SME.value


def vat_rates_by_day(segment: str, *, fuel: str, start: date, days: int) -> list[float]:
    """The VAT rate in force on each of `days` days from `start`, for a figure that prices a
    PERIOD rather than one day (an annual DD estimate, a year's tariff comparison). One date is the
    wrong answer for a year that straddles a dated exception, so the year is read day by day;
    `start` and `fuel` are required, so this reader cannot be called undated."""
    return [vat_rate_for_segment(segment, fuel=fuel, on=start + timedelta(days=i))
            for i in range(max(0, int(days)))]


def check_vat(
    segment: str,
    actual_rate: float,
    *,
    commodity: Optional[str] = None,
    kwh: Optional[float] = None,
    days: Optional[float] = None,
    on: Optional[date] = None,
) -> bool:
    """Given the period's fuel and volume, an SME bill is checked against the de minimis reading
    the biller applies (`dual_fuel_bill.vat_rate_for_supply`); given its fuel and first day `on`, a
    domestic bill against the dated band the biller applies; without them, against the segment
    default. Checking an SME period below de minimis against the standard rate HOLDS a correct
    bill, and so does checking a zero-rated domestic electricity month against 5%."""
    expected = vat_rate_for_segment(segment)
    if segment == "SME" and commodity is not None and kwh is not None and days:
        from company.billing.dual_fuel_bill import vat_rate_for_supply
        expected = vat_rate_for_supply(segment, commodity, kwh, days, on=on)
        return abs(actual_rate - expected) <= VAT_SME.tolerance
    if segment == "resi" and commodity is not None and on is not None:
        expected = vat_rate_for_segment(segment, fuel=commodity, on=on)
        return abs(actual_rate - expected) <= VAT_RESIDENTIAL.tolerance
    invariant = VAT_RESIDENTIAL if segment == "resi" else VAT_SME
    return invariant.check(actual_rate) and abs(actual_rate - expected) <= invariant.tolerance


def domestic_bill_ceiling_kwh(
    commodity: str, days_in_period: float, expected_kwh: Optional[float] = None
) -> float:
    """The most kWh a domestic bill of this period passes the ceiling checks with.

    The population screen scaled to the period, lifted for electricity to twice the meter's own
    expected advance (`expected_kwh`: its registered EAC times the profile for these days) where that
    is higher -- BSCP504's read-validation rule. A storage-heated home's winter month is what its
    meter is registered to use, not a business (SYN-2016-175: 2,152 kWh in Dec 2016 on an EAC of
    18,721.5). Never lowered by the meter's figure (see the envelope's simplification note)."""
    envelope = (
        RESI_CONSUMPTION_ENVELOPE_ELEC_MONTHLY if commodity == "electricity"
        else RESI_CONSUMPTION_ENVELOPE_GAS_MONTHLY
    )
    screen = envelope.high * (days_in_period / _DAYS_PER_MONTH)
    if commodity == "electricity" and expected_kwh is not None and expected_kwh > 0:
        return max(screen, READ_VALIDATION_EXPECTED_ADVANCE_THRESHOLD * expected_kwh)
    return screen


def consumption_implied_vat_rate(
    commodity: str, kwh: float, days_in_period: float, expected_kwh: Optional[float] = None
) -> Optional[float]:
    """The VAT rate IMPLIED by metered consumption alone, independent of the
    bill's declared `segment` label -- the independent signal the vat_by_segment
    control needs so it stops checking the label against itself (C1 red-team,
    docs/design/INVARIANT_LIBRARY_REDTEAM.md 2026-07-13; R10 C6
    SME-as-Household class).

    Returns:
      - VAT_SME.value (0.20) when consumption is CLEARLY above the anchored
        domestic ceiling (Ofgem TDCV bands + electric-heating headroom; the
        RESI_CONSUMPTION_ENVELOPE_*_MONTHLY high bounds, calibrated with
        headroom above the real observed resi max of 1,945 kWh/mo elec) -- the
        load is I&C-scale, so a domestic 5% rate on it is the C6 mislabel.
      - VAT_RESIDENTIAL.value (0.05) when consumption sits within the domestic
        envelope. NOTE this does NOT prove the customer is domestic: a genuine
        small business (corner shop / microbusiness) legitimately consumes
        domestic volumes, and below the VAT de minimis pays the reduced rate
        too (VAT Notice 701/19; `check_vat` applies it). This branch is only
        ever used by the cross-check below to REFRAIN from flagging, never to
        force a 5% rate onto a business.
      - None when there is no usable signal (a non-elec/gas commodity, or a
        non-positive kwh / period -- the separate sign / period invariants own
        those cases, not this one).

    Deliberately ONE-DIRECTIONAL in strength: only HIGH consumption carries
    enough information to contradict a label; LOW consumption does not."""
    if commodity not in ("electricity", "gas"):
        return None
    if kwh <= 0 or days_in_period <= 0:
        return None
    if kwh > domestic_bill_ceiling_kwh(commodity, days_in_period, expected_kwh):
        return VAT_SME.value
    return VAT_RESIDENTIAL.value


def check_vat_consistent_with_consumption(
    segment: str,
    commodity: str,
    actual_vat_rate: float,
    kwh: float,
    days_in_period: float,
    expected_kwh: Optional[float] = None,
) -> bool:
    """Independent cross-check for the `vat_by_segment` Tier-1 control.

    `expected_kwh` (the meter's registered expectation for the period) is passed only for a supply
    address on the council tax list: a dwelling takes the reduced rate at any volume (HMRC Notice
    701/19 s.3.2.1), so there the volume can only say the meter is a heavy domestic one. Off the
    list it is not passed, so a business premise on a domestic label, whose registry figure is
    business-sized, is still caught by the screen (the C6 class).

    The arithmetic `check_vat()` above compares the bill's VAT rate to the rate
    its OWN `segment` label implies. Both sides are the same function of the
    same label, so it is a tautology: it passes every bill the generator can
    emit (`vat = subtotal * vat_rate(segment)`) and structurally CANNOT catch a
    MISLABEL -- the exact C6 SME-as-Household class it is named for
    (docs/design/INVARIANT_LIBRARY_REDTEAM.md C1, 2026-07-13). This check
    re-bases the expected rate on `consumption_implied_vat_rate()` -- a signal
    independent of the label -- so a mislabelled customer whose VAT is
    self-consistent with its WRONG label is still caught.

    Returns True (consistent / not-refutable) UNLESS the metered load is clearly
    I&C-scale (implied 20%) AND the bill applied a domestic (5%) rate -- the C6
    undercharge. The reverse (a business rate on domestic-scale consumption) is
    NEVER flagged: small businesses legitimately consume domestic volumes, so
    low consumption cannot refute a business label without false-positiving
    every microbusiness. Honest signal strength: strong in one direction only,
    which is why the flag is a hard HELD only for the well-anchored direction."""
    implied = consumption_implied_vat_rate(commodity, kwh, days_in_period, expected_kwh)
    if implied is None or implied == VAT_RESIDENTIAL.value:
        # No usable signal, or the weak (non-flaggable) direction: consumption
        # looks domestic, which a genuine small business also does.
        return True
    # implied == VAT_SME.value: consumption is clearly non-domestic. The applied
    # rate MUST be the business rate; a domestic (5%) rate here is the mislabel.
    return abs(actual_vat_rate - VAT_SME.value) <= VAT_SME.tolerance


def check_unit_rate_plausible(fuel: str, year: int, unit_rate_gbp_per_mwh: float) -> bool:
    invariant = UNIT_RATE_ELEC_RESI_BY_YEAR if fuel == "electricity" else UNIT_RATE_GAS_RESI_BY_YEAR
    return invariant.check(unit_rate_gbp_per_mwh, year)


def check_resi_consumption_plausible(fuel: str, annual_kwh: float) -> bool:
    """Population/annual-level check (Phase 5/6) -- use on a full year's
    total, never on a single sub-annual bill (see check_resi_bill_consumption_
    plausible for that -- linear annualization of one month badly distorts
    seasonal fuels, see that function's docstring)."""
    invariant = RESI_CONSUMPTION_ENVELOPE_ELEC if fuel == "electricity" else RESI_CONSUMPTION_ENVELOPE_GAS
    return invariant.check(annual_kwh)


def check_resi_bill_consumption_plausible(
    fuel: str, kwh: float, days_in_period: float, expected_kwh: Optional[float] = None
) -> bool:
    """Per-bill plausibility check for a sub-annual billing period. Scales
    the monthly-equivalent envelope by the period's actual length rather
    than annualizing the observed value and comparing to an annual band --
    annualizing (kwh * 365/days) would massively overstate a genuine winter
    gas/electric-heating peak as an implausible whole-year projection."""
    invariant = (
        RESI_CONSUMPTION_ENVELOPE_ELEC_MONTHLY if fuel == "electricity"
        else RESI_CONSUMPTION_ENVELOPE_GAS_MONTHLY
    )
    scale = days_in_period / _DAYS_PER_MONTH
    return (invariant.low * scale <= kwh
            <= domestic_bill_ceiling_kwh(fuel, days_in_period, expected_kwh))


_BACK_BILLING_LIMIT_DAYS = 365


def check_back_billing_cap_respected(bill: dict) -> bool:
    """ADVISOR_STEER_BACKBILLING_GATE.md item 1(c) enforcement: "a catch-up
    bill breaching 12 months without a recorded fault attribution is HELD."

    Deliberately does NOT trust `bill["catchup_back_billing_cap_applied"]`
    (the flag the assessment step already set) -- it independently
    re-derives the SLC 21BA 12-month test from the bill's own catch-up
    consumption period and accurate-bill date (`period_end`, the date this
    exact bill was issued -- the clock anchors on the accurate bill, not
    the read date, per the steer's element 2). A bill that breaches the
    window must show the excess as a genuine write-off, not silently
    charge it in full; that is what "HELD" means operationally here --
    the excess is blocked from recovery, not that the bill itself is
    withheld from the customer.

    Overcharges (credits owed to the customer) are correctly never capped
    (company/billing/back_billing.py's documented asymmetry) -- not a gap,
    passes trivially.

    R3/R4 self-correction (2026-07-12, invariant_redteam_2026-07-12.md,
    same-session adversarial red-team on this exact function): the first
    version had two real, executed-and-confirmed gaps this rewrite closes.
    (a) Finding 3 -- only checked `written_off_gbp > 0` (existence), never
    the MAGNITUDE, so a 1p token write-off against a five-year, £5,000
    breach passed as "cap respected." Now independently recomputes the
    expected write-off via `BackBillingAssessment` (the same real
    mechanism `_resolve_catchup` itself uses -- R3, reuse not reinvent)
    and compares magnitudes. (b) Finding 4 -- an unrecognised/missing
    `catchup_direction`, or a missing period/delta field, silently
    returned True (fail-OPEN). A Tier-1 compliance gate must fail CLOSED
    on data it cannot verify -- HELD, not silently passed -- so those
    paths now return False.
    """
    if not bill.get("catchup_applied"):
        return True

    # The comparator follows the payment method (2026-10-06): a direct-debit catch-up is held to
    # the old shortfall of collections against true charges, in either direction, re-derived from
    # the periods it carries by the same rule the assembly applied. Fail closed without them.
    if bill.get("catchup_back_billing_basis") == "direct_debit_true_vs_collected":
        return _dd_back_billing_respected(bill)
    # A direct-debit catch-up whose collections the assembly cannot see is a statement: the bar is
    # taken where the debit asks for the balance, so a write-off here is the double count.
    if bill.get("catchup_back_billing_basis") == "direct_debit_barred_at_the_charge_recovery_action":
        return bill.get("catchup_written_off_gbp", 0.0) == 0.0

    direction = bill.get("catchup_direction")
    if direction not in ("undercharge", "overcharge"):
        return False  # fail closed: unrecognised/missing direction
    if direction == "overcharge":
        return True  # credits are never capped -- correct, not a gap

    period_start_raw = bill.get("catchup_period_start")
    period_end_raw = bill.get("catchup_period_end")
    billing_date_raw = _catchup_billing_date(bill)
    raw_delta = bill.get("catchup_raw_delta_gbp")
    if not period_start_raw or not period_end_raw or not billing_date_raw or raw_delta is None:
        return False  # fail closed: cannot verify, so do not pass it

    # Fresh Expert-Hour finding (2026-07-12, HARDEN pass on the red-team fix
    # itself): a PRESENT-but-malformed date string (not just a missing one)
    # previously raised an uncaught ValueError here, which propagated all
    # the way up through validate_bills() and aborted validation of the
    # ENTIRE batch -- taking down every other, genuinely fine bill in the
    # same call, the exact "uncaught exception kills the loop" class
    # CLAUDE.md's key-learnings section names. Same fail-closed principle
    # as the missing-field case above, now applied to malformed values too.
    try:
        period_start = datetime.fromisoformat(period_start_raw).date()
        period_end = datetime.fromisoformat(period_end_raw).date()
        billing_date = datetime.fromisoformat(billing_date_raw).date()
    except (ValueError, TypeError):
        return False  # fail closed: cannot parse, so do not pass it

    assessment = BackBillingAssessment(
        account_id=bill.get("customer_id", ""),
        billing_date=billing_date,
        consumption_period_start=period_start,
        consumption_period_end=period_end,
        billed_amount_gbp=raw_delta,
        reason=BackBillingReason.ESTIMATED_READ_CORRECTED,
        is_domestic=bill.get("segment", "resi") == "resi",
    )
    if not assessment.cap_applies:
        return True  # genuinely doesn't breach the window -- nothing to write off

    expected_written_off = assessment.written_off_gbp
    actual_written_off = bill.get("catchup_written_off_gbp", 0.0)
    return abs(actual_written_off - expected_written_off) <= 0.05


def _catchup_billing_date(bill: dict) -> str | None:
    """The day the assembly counted the 12 months back from: the bill's issue date where billing was
    handed one (`catchup_billing_date`, back_billing_and_liability.md s.17). A bill without the stamp
    was capped at its period end, so that is the date to re-derive at."""
    return bill.get("catchup_billing_date") or bill.get("period_end")


def _dd_back_billing_respected(bill: dict) -> bool:
    periods = bill.get("catchup_recovery_periods")
    billing_date_raw = _catchup_billing_date(bill)
    if not periods or not billing_date_raw:
        return False
    try:
        expected = barred_unrecovered_gbp(
            [
                RecoveryPeriod(
                    period_start=datetime.fromisoformat(p["period_start"]).date(),
                    period_end=datetime.fromisoformat(p["period_end"]).date(),
                    true_charge_gbp=float(p["true_charge_gbp"]),
                    recovered_gbp=float(p["recovered_gbp"]),
                )
                for p in periods
            ],
            datetime.fromisoformat(billing_date_raw).date(),
            is_domestic=bill.get("segment", "resi") == "resi",
        )
    except (KeyError, ValueError, TypeError):
        return False
    return abs(bill.get("catchup_written_off_gbp", 0.0) - expected) <= 0.05


def check_billed_clock_reconciles(total_billed_gbp: float, issued_bills: list) -> bool:
    """`total_billed_gbp` is the ledger's own recognised-revenue figure
    (saas.ledger.derive_pnl()'s `total_billed_gbp`, built from
    billing_event amounts). `issued_bills` must be the population that
    ACTUALLY fed build_ledger() -- i.e. validate_bills()'s passing half,
    never the raw unfiltered bill list (which would include HELD bills
    that were never issued and must not count as recognised revenue).
    Exact-to-the-penny match expected by construction; a real divergence
    means something in the pipeline silently changed what feeds the
    ledger without updating this invariant -- fail loud, don't average
    over it."""
    expected = round(sum(b.get("total_amount_gbp", 0.0) for b in issued_bills), 2)
    return abs(round(total_billed_gbp, 2) - expected) <= 0.01


# --- Structural bill-integrity predicates (atom F6_rebuild) ---

# Penny-rounding headroom across several independently-rounded components.
_FOOTING_TOLERANCE_GBP = 0.05

# Maximum plausible span of a SINGLE bill's SERVICE period (period_start ->
# period_end). A real domestic/SME bill covers a month/quarter/year; the longest
# legitimate service period ever observed in this project's data is 30 days
# (monthly). A back-billing CATCH-UP carries its recovery window in the SEPARATE
# catchup_period_* fields (capped at 12 months by SLC 21BA), NOT in
# period_start/period_end, so this bound never touches a legitimate catch-up.
# Set at 2 years -- a ~24x margin over the observed max -- so it can only ever
# fire on an unambiguous temporal absurdity (a reversed/garbled or multi-decade
# span), never on a real annual bill. F6 HARDEN 2026-07-16: closes the fail-open
# where check_bill_period_sane accepted an ORDERED-but-absurdly-long period
# (e.g. 2024->2099 passed the "temporal sanity" control).
_MAX_BILL_PERIOD_DAYS = 731

# The four category charge lines that any bill carries and that must be
# non-negative on a non-credit bill.
_LINE_ITEM_KEYS = (
    "commodity_amount_gbp",
    "non_commodity_amount_gbp",
    "standing_charge_gbp",
    "vat_gbp",
)

# The full set of components that must foot to the printed total. catchup_
# adjustment_gbp is a legitimate FIFTH component on a back-billing catch-up
# bill -- it is added to total_amount_gbp OUTSIDE the four category fields (a
# genuine adjustment, positive on an undercharge, negative on an overcharge
# credit). Omitting it was the defect that sank the first F6 build (see the
# BILL_FOOTS docstring / rebuild note above): it must be in the footing sum so
# a real catch-up bill foots and is not wrongly HELD.
_FOOTING_COMPONENT_KEYS = _LINE_ITEM_KEYS + ("catchup_adjustment_gbp",)

#: Penny quantum for the PRINTED-representation check below. Kept local to this
#: module rather than imported from saas.money on purpose: the harness plays
#: the external auditor here, so its arithmetic must not be borrowed from the
#: code it audits (R15 TAUTOLOGY -- a check whose value derives from the same
#: source it checks cannot fail).
_PENNY = Decimal("0.01")


def is_credit_bill(bill: dict) -> bool:
    """A catch-up OVERCHARGE correction is a genuine CREDIT note whose monetary
    amounts are legitimately negative (D3_catchup_rebilling). The single, named,
    positive-indicator exemption to bill-sign sanity -- never a blanket negative
    pass. Shared by check_bill_line_items_non_negative() here and the pre-bill
    gate's subtotal check so the two can never diverge (identical to the
    predicate the gate already applied inline)."""
    return bool(bill.get("catchup_applied")) and bill.get("catchup_direction") == "overcharge"


def check_bill_foots(bill: dict) -> bool:
    """BILL_FOOTS enforcement: a declared total_amount_gbp must equal the sum of
    the bill's own components (commodity + non-commodity + standing + VAT + any
    catch-up adjustment) to within a penny-rounding tolerance.

    Not-applicable (True) only when NO total is declared -- there is then nothing
    to disagree with the components, and generate_billing_ledger recomputes the
    total from the same components downstream. A PRESENT but non-numeric total
    fails CLOSED (R15: a total we cannot read cannot be reconciled). A component
    that is present but non-numeric also fails CLOSED. A non-finite (NaN/Inf)
    total or component fails CLOSED explicitly -- a value we cannot arithmetic
    with cannot foot (F6 HARDEN 2026-07-27: previously this held only incidentally
    via nan/inf comparison arithmetic, and did not fire at all on the N/A path).
    Sign-invariant, so it holds equally for a legitimate credit note (total and
    components share sign)."""
    if "total_amount_gbp" not in bill:
        return True
    try:
        declared = float(bill.get("total_amount_gbp"))
    except (TypeError, ValueError):
        return False  # fail closed: a total we cannot read cannot be reconciled
    if not isfinite(declared):
        return False  # fail closed: a non-finite total cannot be reconciled
    footed = 0.0
    for key in _FOOTING_COMPONENT_KEYS:
        raw = bill.get(key, 0.0)
        if raw is None:
            raw = 0.0
        try:
            fval = float(raw)
        except (TypeError, ValueError):
            return False  # fail closed: a component we cannot read cannot foot
        if not isfinite(fval):
            return False  # fail closed: a non-finite component cannot foot
        footed += fval
    return abs(declared - footed) <= _FOOTING_TOLERANCE_GBP


def check_printed_bill_foots_exactly(inv: dict) -> bool:
    """PRINTED_BILL_FOOTS_EXACTLY enforcement: a RENDERED invoice's printed
    line items must sum exactly to its printed total.

    Input is a rendered invoice dict (the shape written into
    `docs/state/billing_ledger.json`), NOT the full-precision computed bill --
    `check_bill_foots` is the check for that. The two are deliberately
    different checks with different tolerances, because a bill can foot as
    computed and still not foot as printed; the printed one is what the
    customer re-adds.

    Zero tolerance BY DESIGN. The comparison is done in Decimal on the
    printed values so it asks the question a customer asks with a pen: do
    these figures, as written, add to that figure, as written? Any tolerance
    at all would pass the entire observed defect population (1-2p per bill).

    Fails CLOSED on: an absent printed total (unlike `check_bill_foots`, a
    rendered invoice with no total is not "nothing to disagree with" -- it is
    an invoice that cannot be paid); an unreadable or non-finite total or
    component; and a printed figure carrying sub-penny precision (e.g.
    143.8649), which cannot honestly appear on a bill and would otherwise let
    an unquantized figure through a sum that happens to reconcile.

    Sign-invariant: a credit note (negative total and negative components)
    foots by the same arithmetic.
    """
    if "total_amount_gbp" not in inv:
        return False  # fail closed: a rendered invoice must state its total

    def _penny_exact(value):
        """Return the value as a penny-quantized Decimal, or None if it is
        unreadable, non-finite, or carries sub-penny precision."""
        if isinstance(value, bool) or value is None:
            return None
        try:
            fval = float(value)
        except (TypeError, ValueError):
            return None
        if not isfinite(fval):
            return None
        dec = Decimal(str(fval))
        if dec != dec.quantize(_PENNY, rounding=ROUND_HALF_UP):
            return None  # sub-penny precision cannot be a printed money figure
        return dec.quantize(_PENNY, rounding=ROUND_HALF_UP)

    declared = _penny_exact(inv.get("total_amount_gbp"))
    if declared is None:
        return False

    footed = Decimal("0")
    for key in _FOOTING_COMPONENT_KEYS:
        if key not in inv or inv.get(key) is None:
            # A component absent from the rendered invoice is not printed, so
            # it is legitimately not part of the printed sum. This is the ONLY
            # permissive path, and it is the same one BILL_FOOTS relies on for
            # catchup_adjustment_gbp on an ordinary (non-catch-up) bill.
            continue
        component = _penny_exact(inv.get(key))
        if component is None:
            return False  # fail closed: an unreadable printed component
        footed += component
    return footed == declared


def check_bill_line_items_non_negative(bill: dict) -> bool:
    """BILL_LINE_ITEMS_NON_NEGATIVE enforcement: every category line item
    (commodity, non-commodity, standing charge, VAT) must be non-negative,
    EXCEPT for a legitimate credit note (is_credit_bill). A malformed
    (non-numeric) amount fails CLOSED. A non-finite (NaN/Inf) amount ALSO fails
    CLOSED, and finiteness is checked BEFORE the credit-note exemption --
    finiteness is orthogonal to sign, so you can neither bill NOR credit a
    customer NaN/Inf (F6 HARDEN 2026-07-27: closes a fail-open where a NaN/Inf
    charge slipped through because `nan < -0.05` and `inf < -0.05` are both
    False, and -- since this gate runs regardless of whether a total is
    declared -- was the reachable path a non-finite charge took to a customer).
    Uses the same penny tolerance so a -0.00x rounding artefact is not mistaken
    for a genuine negative charge."""
    credit = is_credit_bill(bill)
    for key in _LINE_ITEM_KEYS:
        raw = bill.get(key, 0.0)
        if raw is None:
            raw = 0.0
        try:
            val = float(raw)
        except (TypeError, ValueError):
            return False  # fail closed
        if not isfinite(val):
            return False  # fail closed: a NaN/Inf charge is structurally impossible
        if not credit and val < -_FOOTING_TOLERANCE_GBP:
            return False
    return True


def check_bill_period_sane(bill: dict) -> bool:
    """BILL_PERIOD_TEMPORAL_SANE enforcement: a bill's service period must be
    temporally possible. Two conditions, both REJECT (never the previous silent
    clamp-to-1-day in _days_in_period()):
      1. ORDER: period_start must not fall after period_end.
      2. SPAN:  period_end - period_start must not exceed _MAX_BILL_PERIOD_DAYS.
         An ordered-but-absurdly-long period (e.g. a 2024->2099 span) is just as
         temporally impossible for a single service period as a reversed one --
         F6 HARDEN closed this fail-open (the control previously accepted it).

    Missing or unparseable period dates fail CLOSED -- a bill must carry a
    readable, possible period.

    NAMED RESIDUAL (R10, not built this pass): a period wholly in the FUTURE
    with a normal span (e.g. 2050-01-01 -> 2050-01-31) is still absurd (you
    cannot meter consumption that has not happened) but is NOT caught here,
    because this predicate is intentionally clock-free (pure, deterministic,
    replay-safe -- C-S2). Catching it needs an as-of/issue-date reference passed
    in by the caller; registered as follow-up rather than smuggling a wall-clock
    read into an invariant."""
    start_raw = bill.get("period_start")
    end_raw = bill.get("period_end")
    if not start_raw or not end_raw:
        return False  # fail closed: a bill must carry a readable period
    try:
        start = date.fromisoformat(start_raw)
        end = date.fromisoformat(end_raw)
    except (ValueError, TypeError):
        return False  # fail closed: unparseable dates
    if start > end:
        return False
    return (end - start).days <= _MAX_BILL_PERIOD_DAYS


#: The printed lines this check knows how to re-derive, as
#: (rate_field, quantity_field, amount_field, rate_scale_to_gbp). `scale` turns
#: one unit of the rate into pounds: a p/kWh rate is a hundredth of a pound, a
#: GBP/day rate is already pounds.
_REDERIVABLE_PRINTED_LINES = (
    ("unit_rate_p_per_kwh", "consumption_kwh", "commodity_amount_gbp", Decimal("0.01")),
    ("standing_charge_gbp_per_day", "days_in_period", "standing_charge_gbp", Decimal("1")),
)

#: Most decimal places a printed rate may carry. A figure with more precision
#: than this is not a printed rate -- it is an unquantized float that reached
#: the page (0.23983870967741938 GBP/day was the observed defect), and it fails
#: this check even if it happens to multiply out correctly.
_MAX_PRINTED_RATE_DP = 6


def _printed_decimal(value):
    """Read a printed figure as a Decimal, or None if it cannot honestly be one.

    None for a bool, a None, an unreadable value, or a non-finite one. The
    non-finite test comes FIRST at every call site below, because every
    comparison in this module is NaN-blind and would otherwise silently report
    a clean pass for a corrupt figure.
    """
    if isinstance(value, bool) or value is None:
        return None
    try:
        fval = float(value)
    except (TypeError, ValueError):
        return None
    if not isfinite(fval):
        return None
    return Decimal(str(fval))


def check_printed_line_rederives(inv: dict) -> bool:
    """PRINTED_LINE_REDERIVES enforcement: every printed line that shows a rate
    must reproduce its own printed amount from its own printed figures.

    Input is a rendered invoice dict (the shape written into
    `docs/state/billing_ledger.json` and `site/data/customers/*.json`), not the
    full-precision computed bill.

    **This check deliberately re-implements the arithmetic.** It does not
    import `saas.money`, which is what PRINTS these figures. Asking the
    generator whether its own output reconciles is the R15 TAUTOLOGY pattern --
    it would pass by construction for any rate the generator chose, including a
    wrong one, and the control could never fire. The multiplication here is the
    one a customer does with a pen, written independently.

    A line with NO printed rate PASSES: an amount whose pricing no single unit
    rate generated is honestly presented without one (see
    `saas.money.minimal_display_rate`). What fails is printing a rate that does
    not reproduce the amount printed beside it.

    Fails CLOSED on a line that shows a rate but is missing its quantity or its
    amount -- a rate with nothing to multiply is exactly the defect, not an
    absence of evidence -- and on a rate carrying more precision than a printed
    figure can honestly have.
    """
    def _rederives(line, rate_field, qty_field, amount_field, scale):
        if line.get(rate_field) is None:
            return True  # no rate printed on this line: nothing is claimed
        rate = _printed_decimal(line.get(rate_field))
        if rate is None:
            return False  # fail closed: a printed rate we cannot read
        if -rate.as_tuple().exponent > _MAX_PRINTED_RATE_DP:
            return False  # fail closed: unquantized float residue on the page
        quantity = _printed_decimal(line.get(qty_field))
        amount = _printed_decimal(line.get(amount_field))
        if quantity is None or amount is None:
            return False  # fail closed: a rate with nothing to multiply
        reproduced = (quantity * rate * scale).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        return reproduced == amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    for spec in _REDERIVABLE_PRINTED_LINES:
        if not _rederives(inv, *spec):
            return False

    # Per-register usage lines. The portal renders ONE ROW PER REGISTER, so
    # these are printed lines in their own right -- checking only the invoice
    # summary would leave the rows a customer actually reads unchecked, and
    # would pass vacuously on any bill whose summary omits a rate.
    registers = inv.get("registers")
    if isinstance(registers, list):
        for reg in registers:
            if not isinstance(reg, dict):
                return False  # fail closed: an unreadable printed row
            if not _rederives(
                reg, "unit_rate_p_per_kwh", "consumption_kwh", "amount_gbp",
                Decimal("0.01"),
            ):
                return False
    return True



# --- PAYMENT_CHANNEL_DD_CONSISTENCY enforcement ---

#: The ONLY method for which a Direct-Debit return can physically exist.
DD_METHOD = "direct_debit"

#: Every method label reaching either surface that is NOT a Direct Debit.
#: `standard_credit` is `simulation.household_segments.PaymentChannel`'s other
#: value; `standing_order`/`card`/`prepayment` are
#: `simulation.payment_behaviour_source`'s finer non-DD split; `bacs`/`chaps`
#: are the corporate methods `simulation.arrears_engine.payment_method` emits.
NON_DD_METHODS = frozenset({
    "standard_credit", "prepayment", "standing_order", "card", "bacs", "chaps",
})

#: Artefacts that can only arise from a Direct Debit. `DD_FAILED` is the
#: arrears stage `simulation.arrears_engine.arrears_stages` opens a residential
#: case with; the note is the string it stamps beside it.
_DD_ONLY_STAGES = frozenset({"DD_FAILED"})
_DD_ONLY_NOTE_FRAGMENT = "direct debit returned"


def _dd_counter_is_positive_or_unreadable(value) -> bool:
    """True if a DD-failure COUNTER asserts a DD failure happened, OR cannot be
    read as a number at all.

    The second half is the point. `value > 0` is NaN-blind -- `float('nan') > 0`
    is False -- so a corrupt counter would sail through as "no DD failures
    here" and the control would report a clean pass on a record it could not
    actually read. An unverifiable value is a FAILED check (R15 fail-open
    pattern), so it counts as an artefact present.
    """
    if value is None or isinstance(value, bool):
        return False
    try:
        fval = float(value)
    except (TypeError, ValueError):
        return True  # unreadable: fail closed
    if not isfinite(fval):
        return True  # NaN/Inf: fail closed
    return fval > 0


def dd_artefact_fields_present(record: dict) -> bool:
    """Whether this record carries ANY of the fields the invariant inspects.

    Exists so a population test can prove the control is NOT VACUOUS. A
    per-record predicate that finds no fields to check returns True, and a
    whole population of such records reports 100% clean while checking
    literally nothing -- the exact fail-open that let a printed-bill control
    pass 1557/1557 on a book with the checked field absent. A population scan
    must assert this is True somewhere before believing a green result.
    """
    if not isinstance(record, dict):
        return False
    for field in ("dd_failure_reason", "dd_failed", "dd_fail_rate", "result"):
        if field in record:
            return True
    for field in ("stages", "arrears_stages", "payment_miss_trajectory"):
        value = record.get(field)
        if isinstance(value, list) and value:
            return True
    return False


def record_asserts_dd_failure(record: dict) -> bool:
    """Whether a record carries a Direct-Debit-ONLY artefact.

    Symmetric across both surfaces by inspecting every shape either emits: an
    arrears `stages` list (billing ledger), a `result` label and
    `dd_failure_reason` (payment event), and `dd_failed` / `dd_fail_rate` /
    `payment_miss_trajectory` counters (behavioural sample surface).
    """
    if not isinstance(record, dict):
        return True  # fail closed: an unreadable record is not a clean one

    if record.get("dd_failure_reason") is not None:
        return True
    if record.get("result") in _DD_ONLY_STAGES:
        return True
    if _dd_counter_is_positive_or_unreadable(record.get("dd_failed")):
        return True
    if _dd_counter_is_positive_or_unreadable(record.get("dd_fail_rate")):
        return True

    for field in ("stages", "arrears_stages"):
        stages = record.get(field)
        if not isinstance(stages, list):
            continue
        for stage in stages:
            if isinstance(stage, str):
                if stage in _DD_ONLY_STAGES:
                    return True
                continue
            if not isinstance(stage, dict):
                return True  # fail closed: an unreadable stage
            if stage.get("stage") in _DD_ONLY_STAGES:
                return True
            note = stage.get("note")
            if isinstance(note, str) and _DD_ONLY_NOTE_FRAGMENT in note.lower():
                return True

    trajectory = record.get("payment_miss_trajectory")
    if isinstance(trajectory, list):
        for year_bucket in trajectory:
            if not isinstance(year_bucket, dict):
                return True  # fail closed: an unreadable trajectory bucket
            if _dd_counter_is_positive_or_unreadable(year_bucket.get("dd_failed")):
                return True
    return False


def record_is_direct_debit(record: dict) -> bool:
    """Whether this record's payment method is established as Direct Debit.

    Deliberately NOT tri-state at the call site: anything that is not
    positively identifiable as `direct_debit` is treated as non-DD, so a
    missing, null, malformed or unrecognised method can never silently license
    a DD-only artefact. `payment_channel` is legitimately None for I&C/SME
    customers (the residential channel model does not apply to them) -- and
    those customers pay by bacs/chaps, so non-DD is also the CORRECT answer for
    them, not merely the safe one.
    """
    if not isinstance(record, dict):
        return False
    for field in ("method", "payment_channel", "payment_method"):
        value = record.get(field)
        if isinstance(value, str) and value:
            return value == DD_METHOD
    return False


def check_payment_channel_dd_consistency(record: dict) -> bool:
    """PAYMENT_CHANNEL_DD_CONSISTENCY enforcement: a non-Direct-Debit record
    must carry no Direct-Debit-only artefact.

    One-directional. A Direct Debit customer passes unconditionally -- with a
    real DD failure or without one -- because the invariant's job is to catch
    an IMPOSSIBLE event, not to require a possible one. Making it two-
    directional would over-block legitimate DD arrears and quietly delete real
    bad-debt signal from the book, which is the failure mode the atom's own
    R15 obligation names.
    """
    if record_is_direct_debit(record):
        return True
    return not record_asserts_dd_failure(record)


def scan_payment_channel_dd_consistency(records: list) -> list[dict]:
    """Population scan: every record violating PAYMENT_CHANNEL_DD_CONSISTENCY.

    Returns a finding per violating record naming the resolved method, so the
    output is diagnostic rather than a bare count (R12 -- the count is a
    diagnostic, never a target; no customer may be reclassified to shrink it).
    """
    findings: list[dict] = []
    for index, record in enumerate(records or []):
        if check_payment_channel_dd_consistency(record):
            continue
        method = None
        if isinstance(record, dict):
            for field in ("method", "payment_channel", "payment_method"):
                if record.get(field) is not None:
                    method = record.get(field)
                    break
        findings.append({
            "check": PAYMENT_CHANNEL_DD_CONSISTENCY.id,
            "index": index,
            "customer_id": record.get("customer_id") if isinstance(record, dict) else None,
            "case_id": record.get("case_id") if isinstance(record, dict) else None,
            "method": method,
            "detail": (
                "non-Direct-Debit record (method=%r) carries a Direct-Debit-only "
                "artefact" % (method,)
            ),
        })
    return findings


#: Ruling 2026-10-26 step 4, "duties firing when due". SLC 21B.4 asks for all reasonable steps to
#: get a read once a year; `read_duty_register` counts the years a run of 12 estimates passed
#: (`rows`) and those where the supplier took no step (`rows_without_step`). A visit that found no
#: read is a step taken and passes: the duty is of effort.
READ_DUTY_FIRES_WHEN_DUE = StructuralInvariant(
    id="read_duty_fires_when_due",
    description=(
        "Every year in which the SLC 21B.4 read duty applied to a credit account (12 estimated "
        "bills in a row), the supplier took a step to get a read: rows_without_step is 0"
    ),
    source="Ofgem SLC 21B.4 (reasonable steps to obtain a meter reading at least once a year); "
           "docs/market_research/read_access_and_theft_duties.md",
    effective_from=date(2016, 4, 1),
)
ALL_INVARIANTS.append(READ_DUTY_FIRES_WHEN_DUE)


def read_duty_firing(summary: dict) -> dict:
    """Per fuel, `breached` / `met` / `unreached`, over `read_duty_summary`'s output. `unreached`
    is a fuel where the duty never arose (0 rows): the check had nothing to test, so it is never
    reported as met. An unavailable summary returns `{"available": False}`, never a pass."""
    by_fuel = (summary or {}).get("by_fuel")
    if not by_fuel:
        return {"available": False, "fuels": {}, "clean": False}
    fuels = {}
    for fuel, row in by_fuel.items():
        rows, missed = row.get("rows", 0), row.get("rows_without_step", 0)
        fuels[fuel] = {"rows": rows, "rows_without_step": missed,
                       "status": "unreached" if not rows else "breached" if missed else "met"}
    return {"available": True, "fuels": fuels,
            "clean": not any(f["status"] == "breached" for f in fuels.values())}


def check_read_duty_fires_when_due(summary: dict) -> bool:
    """True only when the summary is available and no fuel has a year without a step."""
    return read_duty_firing(summary)["clean"]


#: Written blind (ruling 2026-10-26 step 4) from home_moves.md §8.8-8.8a and the page feed alone; the
#: refund code under test was not opened. Filed for a blind writer by e6c1c11b4, which saw six legs
#: on the 068b5e3cc8 book pushed into page debit by a refund and no row able to see it.
REFUND_WITHIN_THE_PAGE_CREDIT = StructuralInvariant(
    id="refund_within_the_page_credit",
    description=(
        "A refund never exceeds the credit the page shows on the day it is paid: each refund line on a "
        "leg's ledger pays at most the credit the page printed immediately before it"
    ),
    source="SLC 27.16 (a credit is payments in excess of the charges due under that contract); "
           "SLC 27.17 (the final bill is a statement of account); GSoP 2015 reg 6D (refund 'any "
           "outstanding credit balance'); docs/market_research/home_moves.md §8.8-8.8a ('the refund "
           "and the closing balance are the same figure')",
)
ALL_INVARIANTS.append(REFUND_WITHIN_THE_PAGE_CREDIT)

#: The page ledger's own name for money paid back to the customer (a debit, owed positive).
REFUND_LEDGER_TYPE = "refund_debit"
_REFUND_PENNY_TOLERANCE_GBP = 0.005


def refunds_beyond_the_page_credit(entries) -> list[dict]:
    """Each refund line on a page ledger (owed positive, credit negative) that pays more than the
    credit the page printed immediately before it: {date, refunded_gbp, credit_gbp, excess_gbp}.

    The credit before a refund line is its own printed balance with the refund taken back out,
    floored at nil, so a charge printed earlier the same day counts against it (one balance, SLC
    27.16) and a payment printed after it does not rescue it: a collection taken after a refund
    collects a debt the refund made. A refund to a leg in debt is all excess. A refund line that
    prints no balance is unread and returned with None, never passed."""
    out = []
    for day, refunded, balance_after in refund_lines(entries):
        if balance_after is None:
            out.append({"date": day, "refunded_gbp": round(refunded, 2), "credit_gbp": None, "excess_gbp": None})
            continue
        credit = max(0.0, -(balance_after - refunded))
        if refunded > credit + _REFUND_PENNY_TOLERANCE_GBP:
            out.append({"date": day, "refunded_gbp": round(refunded, 2), "credit_gbp": round(credit, 2),
                        "excess_gbp": round(refunded - credit, 2)})
    return out


def refund_lines(entries) -> list[tuple[str, float, Optional[float]]]:
    """(date, amount, the balance the page prints on that line) for each refund line, in page order."""
    return [(str(e["date"]), float(e.get("amount_gbp") or 0.0),
             None if e.get("running_balance_gbp") is None else float(e["running_balance_gbp"]))
            for e in entries or () if isinstance(e, dict) and e.get("date") and e.get("type") == REFUND_LEDGER_TYPE]


def check_refund_within_the_page_credit(entries) -> bool:
    return not refunds_beyond_the_page_credit(entries)


#: N28 (tenth and eleventh cold reads). The Explore cast narrated three sentences its own page
#: contradicted: "Your first electricity bill is ready" six years into supply, "the household's use
#: did not explain the change" over a 29% rise in use, and a GBP 916.14 ex-VAT catch-up printed
#: inside a VAT-inclusive total. One class: a narrated fact nobody derived from the fields the page
#: prints. The predicates below are what the cast now derives its sentences from, so the words and
#: the grade cannot disagree. YAML row INV_HOUSEHOLD_PAGE_NARRATED_FACT_IS_TRUE_OF_THE_ACCOUNT.
HOUSEHOLD_PAGE_NARRATED_FACT_IS_TRUE_OF_THE_ACCOUNT = StructuralInvariant(
    id="household_page_narrated_fact_is_true_of_the_account",
    description=(
        "Each narrated sentence on a household page is true of the account's own printed record: a "
        "'first bill' is the earliest bill on that fuel; 'use did not explain the change' holds only "
        "when the use part of the bill change is small; a catch-up figure inside a VAT-inclusive total "
        "is on the total's basis, or says it is before VAT"
    ),
    source="SLC 0 Standards of Conduct (information 'complete, accurate and not misleading'; "
           "docs/market_research/f2_explaining_what_we_do_simply.md §2b); SLC 31H.4 (the bill's "
           "year-on-year comparison); docs/market_research/what_bill_shock_is.md (the cause split)",
)
ALL_INVARIANTS.append(HOUSEHOLD_PAGE_NARRATED_FACT_IS_TRUE_OF_THE_ACCOUNT)

#: Stated belief, not a sourced figure (the YAML row's gap): "did not explain" is read as "explained
#: less than a quarter"; at a half, use is the larger cause and the claim is false.
USE_DID_NOT_EXPLAIN_SHARE_CEILING = 0.25
USE_EXPLAINS_SHARE_BREACH = 0.5
#: The row's second breach leg: use moved this much, the same way as the bill, year on year.
USE_CHANGE_BREACH_FRACTION = 0.25
_NARRATED_PENNY_GBP = 0.01
_ACTUAL_READS = frozenset({"A", "C", "actual", "customer"})


def _f(v) -> Optional[float]:
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    return x if isfinite(x) else None


def bill_change_split(before: dict, after: dict) -> Optional[dict]:
    """The change between two bills split into a use part and a price part by the midpoint
    (Marshall-Edgeworth) rule, which sums to the change with no residual. Pre-VAT charges only: the
    energy price p is (commodity + non-commodity) / kWh, the standing charge sits in the price part.
    None when either bill is unread (not an actual read) or lacks a field: the claim is then
    ungradable and the page must say it cannot tell, never print a cause."""
    if any(b.get("read_type") not in _ACTUAL_READS for b in (before, after)):
        return None
    vals = []
    for b in (before, after):
        q, c = _f(b.get("consumption_kwh")), _f(b.get("commodity_amount_gbp"))
        nc, s = _f(b.get("non_commodity_amount_gbp")) or 0.0, _f(b.get("standing_charge_gbp"))
        if q is None or q <= 0 or c is None or s is None:
            return None
        vals.append((q, (c + nc) / q, s))
    (q0, p0, s0), (q1, p1, s1) = vals
    use = (q1 - q0) * (p0 + p1) / 2
    price = (p1 - p0) * (q0 + q1) / 2 + (s1 - s0)
    change = use + price
    return {"use_part_gbp": round(use, 2), "price_part_gbp": round(price, 2), "change_gbp": round(change, 2),
            "use_share": (use / change) if abs(change) >= _NARRATED_PENNY_GBP else None,
            "use_change": (q1 - q0) / q0}


def use_did_not_explain_is_true(split: Optional[dict]) -> Optional[bool]:
    """True when a claim that use did not explain the change may print; False when it is a breach;
    None when the split is unreadable (say "we cannot tell"). The 0.25-0.5 band is the row's flag,
    and a flagged claim is not printed: a page states what it can stand behind."""
    if split is None or split["use_share"] is None:
        return None
    same_way = (split["use_part_gbp"] > 0) == (split["change_gbp"] > 0)
    if same_way and abs(split["use_change"]) >= USE_CHANGE_BREACH_FRACTION:
        return False
    return split["use_share"] < USE_DID_NOT_EXPLAIN_SHARE_CEILING


def catchup_on_the_bills_basis(inv: dict) -> Optional[tuple[float, str]]:
    """(what the catch-up moved the bill's total by, the basis to print beside it). With the bill's
    `catchup_vat_gbp` it is the line plus its VAT, on the total's own basis (basis ""). Without it the
    VAT on the line is not printed, so the figure is the line alone and says "before VAT". None when
    the bill carries no catch-up line."""
    adj = _f(inv.get("catchup_adjustment_gbp"))
    if not inv.get("catchup_applied") or not adj:
        return None
    vat = _f(inv.get("catchup_vat_gbp"))
    return (round(adj + vat, 2), "") if vat is not None else (round(adj, 2), "before VAT")


def _catchup_vat_inferred(inv: dict) -> Optional[float]:
    """The catch-up's VAT at the bill's own VAT rate over its VAT-able lines, for grading a page
    that does not print `catchup_vat_gbp`. None when the lines do not read."""
    adj = _f(inv.get("catchup_adjustment_gbp"))
    lines = [_f(inv.get(k)) for k in ("commodity_amount_gbp", "standing_charge_gbp")]
    vat = _f(inv.get("vat_gbp"))
    if adj is None or vat is None or None in lines:
        return None
    base = sum(lines) + (_f(inv.get("non_commodity_amount_gbp")) or 0.0) + adj
    return round(adj * vat / base, 2) if abs(base) >= _NARRATED_PENNY_GBP else None


_FIRST_BILL = re.compile(r"\b[Ff]irst (electricity|gas) bill(?! since)")
_USE_DID_NOT_EXPLAIN = re.compile(
    r"use did not explain|because energy prices have changed", re.I)
_CATCHUP_FIGURE = re.compile(
    r"(?:including a|corrects the estimates:|above the meter by|below the meter by) £([\d,]+\.\d\d)"
    r"(?: (?:charge|credited|credit|added))?( before VAT)?")


def _moment_texts(m: dict) -> list[str]:
    """Every narrated string a cast moment prints: its story, why, message and portal bill lines."""
    portal = m.get("portal") or {}
    out = [m.get("story"), m.get("why"), m.get("portal_message"), portal.get("message")]
    # Every line of every list the portal prints, not one named list: a sentence added to a new
    # list is graded without this reader learning its name.
    out += [r.get("amount") for v in portal.values() if isinstance(v, list) for r in v if isinstance(r, dict)]
    gap = m.get("gap") or {}
    out += [gap.get(k) for k in ("believed", "truth", "meant")] if isinstance(gap, dict) else []
    return [str(t) for t in out if t]


def narrated_fact_breaches(moments, invoices) -> list[dict]:
    """Each narrated sentence on one household's cast moments that its own page invoices contradict:
    {leg, iso, text, reason}. `invoices` is the household's page invoices, every fuel leg, each with
    `commodity` (or `fuel`). Legs: (a) first_bill, (b) use_did_not_explain, (c) catchup_basis. A
    sentence whose bill cannot be found is a breach with reason "unread", never a pass."""
    bills = [dict(i, fuel=i.get("fuel") or i.get("commodity")) for i in invoices or () if isinstance(i, dict)]
    out = []
    for m in moments or ():
        iso = str(m.get("iso") or "")[:10]
        texts = _moment_texts(m)
        for fuel in sorted({hit.group(1) for t in texts for hit in _FIRST_BILL.finditer(t)}):
            leg = sorted((b for b in bills if b["fuel"] == fuel and b.get("date")),
                         key=lambda b: b.get("period_start") or b["date"])
            this = next((b for b in leg if b["date"][:10] == iso), None)
            if this is None or leg[0] is not this:
                out.append({"leg": "first_bill", "iso": iso, "text": "first {} bill".format(fuel),
                            "reason": "unread" if this is None else "an earlier {} bill is dated {}".format(
                                fuel, leg[0]["date"][:10])})
        if any(_USE_DID_NOT_EXPLAIN.search(t) for t in texts):
            fuel = next((w for w in ("electricity", "gas") if w in str(m.get("story") or "")), None)
            now = next((b for b in bills if b["fuel"] == fuel and b.get("date", "")[:10] == iso
                        and not b.get("catchup_applied")), None)
            prev = next((b for b in bills if now and b["fuel"] == fuel and not b.get("catchup_applied")
                         and b.get("date", "")[:7] == "{}-{}".format(int(iso[:4]) - 1, iso[5:7])), None)
            split = bill_change_split(prev, now) if now and prev else None
            verdict = use_did_not_explain_is_true(split)
            if not verdict:
                out.append({"leg": "use_did_not_explain", "iso": iso, "text": "use did not explain the change",
                            "reason": "unread" if verdict is None else
                            "use moved {:+.0%} and is {:.0%} of the change".format(
                                split["use_change"], split["use_share"])})
        for t in texts:
            for hit in _CATCHUP_FIGURE.finditer(t):
                printed, before_vat = float(hit.group(1).replace(",", "")), bool(hit.group(2))
                ups = [b for b in bills if b.get("catchup_applied") and _f(b.get("catchup_adjustment_gbp"))]
                ex = [b for b in ups if abs(abs(_f(b["catchup_adjustment_gbp"])) - printed) < _NARRATED_PENNY_GBP]
                inc = [b for b in ups if abs(abs(_f(b["catchup_adjustment_gbp"]) + (
                    _f(b.get("catchup_vat_gbp")) if _f(b.get("catchup_vat_gbp")) is not None
                    else (_catchup_vat_inferred(b) or 0.0))) - printed) < _NARRATED_PENNY_GBP]
                if before_vat and ex or not before_vat and inc:
                    continue
                out.append({"leg": "catchup_basis", "iso": iso, "text": hit.group(0),
                            "reason": "the line before VAT, printed as if VAT-inclusive" if ex and not before_vat
                            else "unread"})
    return out


def check_household_page_narrated_fact_is_true(moments, invoices) -> bool:
    return not narrated_fact_breaches(moments, invoices)


def invariant_count() -> int:
    return len(ALL_INVARIANTS)

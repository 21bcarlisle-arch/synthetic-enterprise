"""Population-level statistical sanity checks -- Phase 5 of
DOMAIN_SENSE_AND_COMPLIANCE.md.

Director's principle 3: depth/frequency/visibility follow risk, and the
harness-side sanity daemon "continuously samples rendered artefacts and
data surfaces against the [invariants] library." These are the population-
level tests named in the doc explicitly: "consumption distributions vs
TDCV, revenue/customer vs cap-implied bands, estimated-read rates vs
industry norms." Per-bill checks already exist (company/billing/
pre_bill_validation.py, Phase 3) -- these are AGGREGATE checks across the
whole population, catching a different class of defect: not "this one bill
is wrong" but "the population as a whole doesn't look like a real UK
energy supplier's book" (e.g. everyone's consumption clustered at exactly
one implausible value, a broken read-generation path producing 0% or 100%
estimated reads, or the population's average unit rate drifting off the
real Ofgem cap band for its year).
"""
from __future__ import annotations

from collections import defaultdict

from company.compliance.domain_invariants import (
    check_resi_consumption_plausible,
    check_unit_rate_plausible,
)
from saas.bill_generator import CHARGED_AT_THE_METER

# A customer-year with less real billing history than this can't be
# meaningfully judged against a full annual envelope -- a partial-year
# joiner/leaver (a genuine, common real-world case) will always look
# implausibly LOW against a 500-15,000 kWh/year band no matter how normal
# their true per-day rate is. Confirmed real, not hypothetical (2026-07-11
# sanity triage, docs/design/SANITY_TRIAGE_2026_07_11.md): C1_2's very first
# bill is a 2-day stub period (2020-12-30 to 2020-12-31, 128.68 kWh, ~64.3
# kWh/day) that flagged as "implausibly low" for the whole of 2020 -- their
# own January 2021 rate (~52.3 kWh/day, a full month) confirms the 2-day
# figure was never anomalous once read as a partial period, not a full year.
# This is a defect in THIS CHECK, not in the customer's bill -- an R10 class
# fix (protects every future partial-year case, not just this one instance).
_MIN_DAYS_COVERAGE_FOR_ANNUAL_CHECK = 60


def check_consumption_distribution(bills: list) -> list[dict]:
    """Sum each resi customer's own bills into a real annual total and check
    it against the annual TDCV-derived envelope (domain_invariants.
    RESI_CONSUMPTION_ENVELOPE_*) -- catches a population-level version of
    the R10 C6 class that a single bill's per-period check might miss if
    spread thinly across many small anomalies."""
    by_customer_year: dict[tuple[str, int], float] = defaultdict(float)
    days_by_customer_year: dict[tuple[str, int], float] = defaultdict(float)
    commodity_by_customer: dict[str, str] = {}
    segment_by_customer: dict[str, str] = {}
    for bill in bills:
        if bill.get("segment", "resi") != "resi":
            continue
        cid = bill["customer_id"]
        year = int(bill["period_end"][:4])
        by_customer_year[(cid, year)] += bill.get("total_consumption_kwh", 0.0)
        days_by_customer_year[(cid, year)] += bill.get("days_in_period", 0.0)
        commodity_by_customer[cid] = bill.get("commodity", "electricity")
        segment_by_customer[cid] = "resi"

    findings = []
    for (cid, year), annual_kwh in by_customer_year.items():
        if days_by_customer_year[(cid, year)] < _MIN_DAYS_COVERAGE_FOR_ANNUAL_CHECK:
            continue  # insufficient real billing history for a full-year judgement
        commodity = commodity_by_customer[cid]
        if not check_resi_consumption_plausible(commodity, annual_kwh):
            findings.append({
                "check": "consumption_distribution_vs_tdcv",
                "customer_id": cid,
                "year": year,
                "detail": f"{cid} ({commodity}, resi) annual consumption {annual_kwh:.0f} kWh "
                          f"in {year} is implausible against the TDCV-derived envelope",
            })
    return findings


def check_unit_rate_bands(bills: list) -> list[dict]:
    """Each resi customer's own average unit rate for a year, checked
    against the real Ofgem-cap-derived plausible band for that year
    (domain_invariants.UNIT_RATE_*_RESI_BY_YEAR) -- catches a population
    drifting off real market pricing (e.g. a pricing bug applying a stale
    or wrong-year rate to everyone)."""
    totals: dict[tuple[str, int], list[float]] = defaultdict(lambda: [0.0, 0.0])
    commodity_by_customer: dict[str, str] = {}
    for bill in bills:
        if bill.get("segment", "resi") != "resi":
            continue
        cid = bill["customer_id"]
        year = int(bill["period_end"][:4])
        kwh = bill.get("total_consumption_kwh", 0.0)
        gbp = bill.get("commodity_amount_gbp", 0.0)
        totals[(cid, year)][0] += gbp
        totals[(cid, year)][1] += kwh
        commodity_by_customer[cid] = bill.get("commodity", "electricity")

    findings = []
    for (cid, year), (gbp, kwh) in totals.items():
        if kwh <= 0:
            continue
        avg_rate_gbp_per_mwh = gbp / (kwh / 1000)
        commodity = commodity_by_customer[cid]
        if not check_unit_rate_plausible(commodity, year, avg_rate_gbp_per_mwh):
            findings.append({
                "check": "unit_rate_vs_cap_band",
                "customer_id": cid,
                "year": year,
                "detail": f"{cid} ({commodity}, resi) average unit rate "
                          f"{avg_rate_gbp_per_mwh:.1f} GBP/MWh in {year} is implausible "
                          f"against the Ofgem-cap-derived band for that year",
            })
    return findings


# Wide sanity bound, not a tight target: catches complete breakage of the
# read-generation path (e.g. a bug making every read estimated, or every
# read actual), not fine-grained drift -- the population's true blended
# rate legitimately varies with its smart/traditional meter mix, which this
# check does not have visibility into per-customer.
_ESTIMATED_READ_RATE_SANITY_BAND = (0.02, 0.85)


def check_estimated_read_rate(meter_read_log: list) -> list[dict]:
    """Population-wide estimated-vs-actual read rate, sanity-bounded
    against simulation/meter_reads.py's own anchored constants (10% smart-
    meter non-communication, ~83% traditional non-actual-read rate) --
    if the whole population somehow shows ~0% or ~100% estimated, the
    read-generation mechanism itself is broken, not just one customer's
    data.

    R15 (KL-4 fix, 2026-07-13): a TOTAL absence of reads is the MOST-broken
    read-generation state, not a clean one -- an empty log previously read
    clean (FAIL-SILENT). A real book always produces reads (the live run
    carries 1,588), so an empty log means the read-generation mechanism
    produced nothing at all; it must FLAG, never pass silently. An empty
    check cannot be a passing check."""
    if not meter_read_log:
        return [{
            "check": "estimated_read_rate_vs_industry_norms",
            "customer_id": None,
            "year": None,
            "detail": "No meter reads present at all (0 reads) -- the read-generation "
                      "mechanism produced nothing, the most-broken state; a total absence "
                      "of reads cannot read clean (R15 fail-silent guard).",
        }]
    estimated = sum(1 for r in meter_read_log if r.get("status") == "estimated")
    rate = estimated / len(meter_read_log)
    low, high = _ESTIMATED_READ_RATE_SANITY_BAND
    if low <= rate <= high:
        return []
    return [{
        "check": "estimated_read_rate_vs_industry_norms",
        "customer_id": None,
        "year": None,
        "detail": f"Population estimated-read rate {rate:.1%} is outside the sanity band "
                  f"[{low:.0%}, {high:.0%}] -- the read-generation mechanism may be broken",
    }]


# Real anchor (DESNZ "Quarterly Energy Prices: June 2026", ASSUMPTIONS.md):
# DD share 72% electricity / 75% gas. This is a SANITY band, not a
# calibration check (the actual archetype logic lives in
# simulation/household_segments.py, already tested there for exact
# convergence) -- catches the generation mechanism itself being broken
# (e.g. everyone landing on one method), not fine calibration drift.
_DIRECT_DEBIT_SHARE_SANITY_BAND = (0.55, 0.90)


def check_payment_channel_mix(payments: list) -> list[dict]:
    """Population-wide resi Direct-Debit-vs-Standard-Credit split (2026-07-09,
    Layer 2 dimension 1) -- if the observed DD share across all real resi
    payment records falls outside a sane band around the DESNZ anchor, the
    payment-channel archetype mechanism itself may be broken (e.g. every
    customer landing on the same method)."""
    if not payments:
        return []
    dd_count = sum(1 for p in payments if p.get("method") == "direct_debit")
    non_dd_count = sum(1 for p in payments if p.get("method") == "standard_credit")
    total = dd_count + non_dd_count
    if total == 0:
        return []
    rate = dd_count / total
    low, high = _DIRECT_DEBIT_SHARE_SANITY_BAND
    if low <= rate <= high:
        return []
    return [{
        "check": "payment_channel_mix_vs_desnz_anchor",
        "customer_id": None,
        "year": None,
        "detail": f"Population resi Direct Debit share {rate:.1%} is outside the sanity band "
                  f"[{low:.0%}, {high:.0%}] around the DESNZ 72-75% anchor -- the payment-"
                  f"channel archetype mechanism may be broken",
    }]


def check_read_log_matches_billing_basis(bills: list, meter_read_log: list) -> list[dict]:
    """Every published bill's `billing_basis` must equal the published read
    log's `status` for the SAME (customer_id, period_end).

    R10 CLASS control (2026-08-15, EP8 finding "the meter seam is computed
    twice, the control named for their agreement measures cardinality
    instead"). The instance was three rows of the 2026-08-14 run where the
    read log said `estimated` for a churned account's final period whose own
    bill said `actual` -- the SLC 27.17 final-read override (cited as 21B) is applied by the
    billing call site, and the log was independently re-derived from the seed,
    which cannot see it. The class is WIDER than that instance: any future
    decision made on one side of the read seam and not the other lands here,
    whatever its cause, because this joins the two published streams row by
    row instead of counting them.

    The control it replaces asserted `len(log) == len(bills)`: cardinality,
    which every equal-length disagreement passes (R15 killer pattern 1 at the
    level of a whole control).

    NOT-APPLICABLE branch, asserted rather than hidden (R15 fail-open): the
    join needs `billing_basis` on the bill side and `customer_id`/`period_end`
    on both. A stream that carries none of those is a pre-D3 bill list, not a
    disagreeing one, and yields no findings. But a population where BOTH sides
    carry their keys and NOT ONE row joins is itself flagged -- that is the
    control losing its subject, which must not read clean.
    """
    # A period charged at a prepayment meter is charged on what was used whatever read arrived,
    # so it has no read status to agree with and is left out of the join.
    basis_by_key = {
        (b.get("customer_id"), b.get("period_end")): b["billing_basis"]
        for b in bills
        if b.get("billing_basis") not in (None, CHARGED_AT_THE_METER)
        and b.get("customer_id") is not None
        and b.get("period_end") is not None
    }
    keyed_reads = [
        r for r in meter_read_log
        if r.get("customer_id") is not None and r.get("period_end") is not None
    ]
    if not basis_by_key or not keyed_reads:
        return []

    findings = []
    joined = 0
    for read in keyed_reads:
        key = (read["customer_id"], read["period_end"])
        basis = basis_by_key.get(key)
        if basis is None:
            continue
        joined += 1
        if basis != read.get("status"):
            findings.append({
                "check": "read_log_status_vs_billing_basis",
                "customer_id": read["customer_id"],
                "year": str(read["period_end"])[:4],
                "detail": f"{read['customer_id']} {read['period_end']}: the bill was issued on "
                          f"basis '{basis}' but the published meter-read log says status "
                          f"'{read.get('status')}' -- the two sides of the read seam disagree "
                          f"about the same customer-period",
            })
    if joined == 0:
        return [{
            "check": "read_log_status_vs_billing_basis",
            "customer_id": None,
            "year": None,
            "detail": f"No (customer_id, period_end) key is shared by the {len(basis_by_key)} "
                      f"basis-carrying bills and the {len(keyed_reads)} keyed meter reads -- the "
                      f"agreement between bills and reads is unmeasurable, which cannot read "
                      f"clean (R15 fail-open guard).",
        }]
    return findings


def run_all_population_checks(bills: list, meter_read_log: list, payments: list | None = None) -> list[dict]:
    """Every population-level check, concatenated. Empty list means clean."""
    findings = []
    findings.extend(check_consumption_distribution(bills))
    findings.extend(check_unit_rate_bands(bills))
    findings.extend(check_estimated_read_rate(meter_read_log))
    findings.extend(check_read_log_matches_billing_basis(bills, meter_read_log))
    if payments:
        findings.extend(check_payment_channel_mix(payments))
    return findings

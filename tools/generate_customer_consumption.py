#!/usr/bin/env python3
"""Generate real per-fuel consumption series for the customer portal USAGE panel.

CUSTOMER_360_REDESIGN.md item 1 (USAGE VIZ) -- "the missing core noun":
site/data/customers/{cid}.json previously carried only money (invoices),
never the underlying kWh. This module patches in a real "consumption" key,
sourced entirely from data the simulation already produces -- no new
consumption model, no fabrication:

- Monthly kWh per fuel leg: `monthly_energy_used` over the page's own invoices,
  each catch-up line in the months it covers (the carbon panel reads the same
  series). Until 2026-12-07 this summed the run's bills, which put held
  estimates the supplier never sent on this panel and no catch-up anywhere.
- Daily kWh + load-shape (weekday/weekend/seasonal average 48-period profile):
  derived from sim/hh_data/{cid}.csv, the simulation's real half-hourly
  settlement output, for the customers that actually have it.

Daily/HH detail is genuinely not available for every customer, and that is
not a plumbing gap to "fix" -- in the real UK market, gas is AQ/EAC-read
based and never HH-settled. Electricity is more nuanced than this module's
earlier docstring claimed (corrected 2026-07-10, director challenge --
docs/market_research/ASSUMPTIONS.md "Smart Meter Half-Hourly Data Access:
Billing vs. Settlement Consent"): a DCC-enrolled smart meter in smart mode
(~90% of installed smart meters, DESNZ Q4 2024) routinely sends reads to
its OWN supplier for billing purposes BY DEFAULT, not as a rarely-taken
opt-in -- the only real "opt-out" is losing/declining smart functionality
(traditional mode). A separate, genuinely narrower opt-in (domestic) /
opt-out (microbusiness) consent regime does exist for using HH-granularity
data for market-wide SETTLEMENT purposes (Ofgem, 25 Jun 2019), but its real
uptake rate is unpublished. Under MHHS (began Sept 2025, due complete May
2027) that consent is NOT retired: SLC 47 as modified in 2022 makes HH the
default for domestic meters on the new arrangements, with an opt-out to
daily; old-arrangement domestic meters stay daily by default (corrected
25 Oct 2026 from "not a per-customer consent choice"; Ofgem, Decision on
modifying SLC 47, Sept 2022). sim/hh_data/ having a CSV for only C7/C8/C9 + every
HH-metered I&C account is therefore a SIMULATION DATA-AVAILABILITY choice
(not every customer's full half-hourly shape is simulated), not a modelled
real-world consent gate. Every other customer gets monthly bars only --
consumption["has_hh_data"] says which, honestly, rather than a fabricated
daily curve.

Output: patches a "consumption" key into each existing
site/data/customers/{cid}.json (same read-existing/patch-key pattern as
tools/generate_invoice_data.py).
"""
from __future__ import annotations

import csv
import json
import sys
from datetime import date, timedelta
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
RUN_OUTPUT = PROJECT / "docs" / "reports" / "run_output_latest.json"
CUSTOMERS_DIR = PROJECT / "site" / "data" / "customers"
HH_DATA_DIR = PROJECT / "sim" / "hh_data"

# Standard meteorological seasons (UK convention).
_SEASON_MONTHS = {
    "winter": {12, 1, 2},
    "spring": {3, 4, 5},
    "summer": {6, 7, 8},
    "autumn": {9, 10, 11},
}


def _spread(kwh, start, end, into):
    """Add `kwh` to `into` by calendar month, in proportion to the days of [start, end] (inclusive)
    that fall in each month. A month the period touches gets an entry even at 0 kWh."""
    s = date.fromisoformat(str(start)[:10])
    e = max(s, date.fromisoformat(str(end)[:10]))
    days = (e - s).days + 1
    d = s
    while d <= e:
        nxt = date(d.year + d.month // 12, d.month % 12 + 1, 1)
        span = (min(nxt, e + timedelta(days=1)) - d).days
        key = d.strftime("%Y-%m")
        into[key] = into.get(key, 0.0) + kwh * span / days
        d = nxt


def _months_of(start, end):
    """The calendar months [start, end] touches, as "YYYY-MM"."""
    probe = {}
    _spread(0.0, start, end, probe)
    return sorted(probe)


def monthly_energy_used(invoices):
    """{"YYYY-MM": kWh} from one leg's own invoices: what the supplier billed, in the months it was used.

    ONE SERIES FOR BOTH PANELS. The usage panel and the carbon panel read this, so they cannot print
    two figures for one quantity. Each bill's usage line is spread over its own period; each catch-up
    line over the period it covers (`catchup_period_start`..`catchup_period_end`), because a catch-up
    is the run's measured energy less what was already billed for it. A held run bills 0 kWh, so its
    energy arrives whole on the catch-up: PROS-2024-0325g gas, Jan-Feb 2025 held, +20,164 kWh on
    March's bill. Summing usage lines alone left it off the carbon panel; summing the run's bills put
    the held estimates on the usage panel. A catch-up with no span (its money rounded to nothing)
    stays on its own bill's period.

    THE SPLIT INSIDE A RUN IS NOT OBSERVED (household_carbon_and_the_measures_that_save_it.md section
    6b, GAP). Where every month of the run was billed, the catch-up scales those months, so the run
    keeps the estimates' own seasonal shape and sums to the register advance. Spread by days, a
    correction to an over-estimated gas run put summer months below zero (PROS-2017-0396g, -8,602
    kWh over Feb-Sep 2019). Where a month of the run billed nothing (held), the shape is unknown and
    the catch-up is spread by days.
    """
    base = {}
    catchups = []
    for inv in invoices or ():
        start, end = inv.get("period_start"), inv.get("period_end")
        if not start or not end:
            continue
        if inv.get("consumption_kwh") is not None:
            _spread(float(inv["consumption_kwh"]), start, end, base)
        if inv.get("catchup_kwh"):
            catchups.append((float(inv["catchup_kwh"]),
                             inv.get("catchup_period_start") or start,
                             inv.get("catchup_period_end") or end))
    out = dict(base)
    for kwh, start, end in catchups:
        months = _months_of(start, end)
        billed = [base.get(m, 0.0) for m in months]
        if all(b > 0 for b in billed):
            run = sum(billed)
            for m, b in zip(months, billed):
                out[m] += kwh * b / run
        else:
            _spread(kwh, start, end, out)
    return out


def _monthly_from_invoices(invoices):
    """[{"month": "YYYY-MM", "kwh": x}, ...] sorted, from `monthly_energy_used`."""
    months = monthly_energy_used(invoices)
    return [{"month": m, "kwh": round(months[m], 1)} for m in sorted(months)]


def _read_hh_rows(cid):
    path = HH_DATA_DIR / (cid + ".csv")
    if not path.exists():
        return None
    with open(path) as f:
        reader = csv.reader(f)
        next(reader, None)  # header
        return list(reader)


def load_shape_and_daily(cid):
    """Real daily totals + weekday/weekend/seasonal average 48-period shape.

    Returns None if sim/hh_data/{cid}.csv does not exist (no HH data for
    this customer -- an honest gap, not computed here).
    """
    rows = _read_hh_rows(cid)
    if not rows:
        return None

    daily = {}
    weekday_sum = [0.0] * 48
    weekend_sum = [0.0] * 48
    weekday_n = 0
    weekend_n = 0
    season_sum = {s: [0.0] * 48 for s in _SEASON_MONTHS}
    season_n = {s: 0 for s in _SEASON_MONTHS}

    for row in rows:
        if len(row) < 49:
            continue
        date_str = row[0]
        try:
            periods = [float(v) for v in row[1:49]]
            d = date.fromisoformat(date_str)
        except ValueError:
            continue
        daily[date_str] = round(sum(periods), 2)

        if d.weekday() >= 5:
            weekend_sum = [a + b for a, b in zip(weekend_sum, periods)]
            weekend_n += 1
        else:
            weekday_sum = [a + b for a, b in zip(weekday_sum, periods)]
            weekday_n += 1
        for season, months in _SEASON_MONTHS.items():
            if d.month in months:
                season_sum[season] = [a + b for a, b in zip(season_sum[season], periods)]
                season_n[season] += 1
                break

    weekday_avg = [round(v / weekday_n, 4) for v in weekday_sum] if weekday_n else [0.0] * 48
    weekend_avg = [round(v / weekend_n, 4) for v in weekend_sum] if weekend_n else [0.0] * 48
    seasonal_avg = {
        s: ([round(v / season_n[s], 4) for v in season_sum[s]] if season_n[s] else [0.0] * 48)
        for s in _SEASON_MONTHS
    }

    return {
        "daily_kwh": daily,
        "weekday_avg_kwh": weekday_avg,
        "weekend_avg_kwh": weekend_avg,
        "seasonal_avg_kwh": seasonal_avg,
    }


def generate(run_json_path=None):
    path = Path(run_json_path) if run_json_path else RUN_OUTPUT
    run = json.loads(path.read_text())
    # The run names who has bills; the kWh come from each page's own invoices (patched in by
    # generate_invoice_data, which runs first), the same record the carbon panel reads.
    cids = sorted({b["customer_id"] for b in run.get("bills", []) if b.get("customer_id")})

    updated = 0
    for cid in cids:
        cust_file = CUSTOMERS_DIR / (cid + ".json")
        if not cust_file.exists():
            continue
        existing = json.loads(cust_file.read_text())
        monthly = _monthly_from_invoices(existing.get("invoices"))
        shape = load_shape_and_daily(cid)
        consumption = {
            "unit": "kWh",
            "monthly": monthly,
            "has_hh_data": shape is not None,
        }
        if shape is not None:
            consumption["daily_kwh"] = shape["daily_kwh"]
            consumption["load_shape"] = {
                "weekday_avg_kwh": shape["weekday_avg_kwh"],
                "weekend_avg_kwh": shape["weekend_avg_kwh"],
                "seasonal_avg_kwh": shape["seasonal_avg_kwh"],
            }
        existing["consumption"] = consumption
        cust_file.write_text(json.dumps(existing, indent=2))
        updated += 1

    print("Updated", updated, "customer files with consumption data")
    return updated


if __name__ == "__main__":
    generate(sys.argv[1] if len(sys.argv) > 1 else None)

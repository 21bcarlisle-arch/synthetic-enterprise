"""A held-then-caught-up run prints the same kWh on the usage panel and the carbon panel.

INV_CARBON_PANEL_KWH_MATCHES_USAGE_PANEL breached on PROS-2024-0325g gas 2025: Jan and Feb were held
by `slc_6_7_billing_accuracy` and caught up on March's bill (+20,164 kWh). The carbon panel summed
each invoice's usage line, so it counted none of the run; the usage panel summed the run's bills, so
it printed the two held estimates. Both now read `monthly_energy_used` over the page's own invoices
(household_carbon_and_the_measures_that_save_it.md section 6b).

Controls, each run and reverted:
- drop the catch-up from `monthly_energy_used`: both panels lose the run together and
  `test_the_held_run_is_on_both_panels_at_the_measured_energy` reds on the expected total;
- put `_billed_by_year` back on usage lines alone: the same test reds on the carbon panel;
- spread every catch-up by days: `test_a_corrected_over_estimate_keeps_its_shape_and_no_month_goes_negative` reds.
"""
from __future__ import annotations

import json

from tools import generate_customer_consumption as gcc
from tools.generate_customer_consumption import monthly_energy_used
from tools.generate_explore_carbon import household_years

CID = "PROS-2024-0325g"


def _inv(start, end, kwh, read="A", **extra):
    return {"period_start": start, "period_end": end, "consumption_kwh": kwh, "read_type": read,
            **extra}


# The page as the ledger issues it: Jan and Feb were held, so they have no invoice.
INVOICES = [
    _inv("2024-12-01", "2024-12-31", 8230.8),
    _inv("2025-03-01", "2025-03-31", 7188.6, catchup_kwh=20164.4,
         catchup_period_start="2025-01-01", catchup_period_end="2025-02-28"),
] + [_inv("2025-%02d-01" % m, "2025-%02d-28" % m, 1000.0) for m in range(4, 13)]

# The run's bills still carry the held estimates; the usage panel used to sum these.
RUN_BILLS = [{"customer_id": CID, "period_start": i["period_start"], "period_end": i["period_end"],
              "total_consumption_kwh": i["consumption_kwh"]} for i in INVOICES] + [
    {"customer_id": CID, "period_start": "2025-01-01", "period_end": "2025-01-31",
     "total_consumption_kwh": 9736.4},
    {"customer_id": CID, "period_start": "2025-02-01", "period_end": "2025-02-28",
     "total_consumption_kwh": 7663.5},
]


def _both_panels(tmp_path, monkeypatch):
    customers = tmp_path / "customers"
    customers.mkdir()
    (customers / f"{CID}.json").write_text(json.dumps({"invoices": INVOICES}))
    run = tmp_path / "run.json"
    run.write_text(json.dumps({"bills": RUN_BILLS}))
    monkeypatch.setattr(gcc, "CUSTOMERS_DIR", customers)
    monkeypatch.setattr(gcc, "load_shape_and_daily", lambda cid: None)
    gcc.generate(str(run))
    page = json.loads((customers / f"{CID}.json").read_text())
    usage = {m["month"]: m["kwh"] for m in page["consumption"]["monthly"]}
    index = {"customers": [{"customer_group": "H1", "legs": {"gas": {"cid": CID}}}]}
    years = {r["year"]: r["gas"] for r in household_years(index, customers)["H1"]["years"]}
    return usage, years


def test_the_held_run_is_on_both_panels_at_the_measured_energy(tmp_path, monkeypatch):
    usage, carbon = _both_panels(tmp_path, monkeypatch)
    measured_2025 = 7188.6 + 20164.4 + 9 * 1000.0
    usage_2025 = sum(v for m, v in usage.items() if m.startswith("2025"))
    assert abs(usage_2025 - measured_2025) < 1.0, usage
    assert abs(carbon[2025]["kwh"] - measured_2025) < 1.0, carbon[2025]
    # Leg 2: the held months are billed months on both panels.
    assert {"2025-01", "2025-02"} <= set(usage)
    assert carbon[2025]["months_billed"] == sum(1 for m in usage if m.startswith("2025")) == 12
    # The held estimates the supplier never sent are on neither.
    assert usage["2025-01"] != 9736.4


def test_a_corrected_over_estimate_keeps_its_shape_and_no_month_goes_negative():
    # PROS-2017-0396g gas, Feb-Sep 2019: every month billed on an estimate, then -8,602 kWh at the read.
    billed = [2779.4, 2547.3, 1629.9, 849.2, 540.5, 482.6, 474.2, 710.4]
    invoices = [_inv("2019-%02d-01" % (m + 2), "2019-%02d-28" % (m + 2), k, "E")
                for m, k in enumerate(billed)]
    invoices.append(_inv("2019-10-01", "2019-10-31", 196.5, catchup_kwh=-8601.6,
                         catchup_period_start="2019-02-01", catchup_period_end="2019-09-30"))
    used = monthly_energy_used(invoices)
    run = [used["2019-%02d" % m] for m in range(2, 10)]
    assert abs(sum(run) - (sum(billed) - 8601.6)) < 0.01
    assert min(run) > 0, run
    assert run[0] > run[5], "the run keeps the estimates' seasonal shape"


def test_both_splits_are_reachable():
    """The proportional split and the by-days split each fire on some run."""
    held = monthly_energy_used(INVOICES)
    assert held["2025-01"] > 0 and held["2025-02"] > 0  # by days: neither month billed anything
    released = monthly_energy_used([
        _inv("2019-02-01", "2019-02-28", 300.0, "E"), _inv("2019-03-01", "2019-03-31", 100.0, "E"),
        _inv("2019-04-01", "2019-04-30", 50.0, catchup_kwh=-200.0,
             catchup_period_start="2019-02-01", catchup_period_end="2019-03-31")])
    assert abs(released["2019-02"] - 150.0) < 0.01 and abs(released["2019-03"] - 50.0) < 0.01


def test_a_catch_up_with_no_span_stays_on_its_own_bill():
    used = monthly_energy_used([_inv("2020-05-01", "2020-05-31", 100.0, catchup_kwh=3.0)])
    assert used == {"2020-05": 103.0}

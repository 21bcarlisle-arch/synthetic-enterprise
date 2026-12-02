"""Publish HH consumption data for smart meter customers — Phase 82.

Reads half-hourly consumption profiles from sim/hh_data/{customer_id}.csv
and publishes recent periods to docs/market_data/consumption_feed.json.
Called by process_run_complete.py after each sim run.

Architecture: SIM layer reads raw HH data and writes the feed.
Company layer reads the feed — no direct SIM imports.

A CSV row is 48 LOCAL-clock half hours (column p1 = 00:00 local). The feed publishes SETTLEMENT
periods, so a day has 46, 48 or 50 records and each reads the local half hour it falls in
(`sim.settlement_clock.local_slot`): on the spring clock change 01:00-02:00 is not published, on
the autumn one it is published twice. The declared convention is
docs/market_research/gb_time_convention_and_clock_change_days_2026-12-02.md.
"""
import csv
import json
from datetime import datetime, timezone
from pathlib import Path

from sim.settlement_clock import local_slot, periods_on

HH_DATA_DIR = Path("sim/hh_data")
FEED_PATH = Path("docs/market_data/consumption_feed.json")
HH_CUSTOMERS = ("C7", "C8", "C9")


def read_hh_data(customer_id: str, n_days: int = 2) -> list[dict]:
    """Return last n_days of half-hourly consumption for one HH customer.

    Returns list of {customer_id, date, period (1..46/48/50), kwh, hour} dicts, where `hour` is
    the local clock time the period starts at, as a decimal hour.
    """
    path = HH_DATA_DIR / f"{customer_id}.csv"
    if not path.exists():
        return []
    rows: list[list[str]] = []
    with open(path) as f:
        reader = csv.reader(f)
        header = next(reader, None)
        for row in reader:
            if row:
                rows.append(row)
    recent = rows[-n_days:]
    records: list[dict] = []
    for row in recent:
        if len(row) < 49:
            continue
        date_str = row[0]
        for period in range(1, periods_on(date_str) + 1):
            slot = local_slot(date_str, period)
            try:
                kwh = float(row[slot + 1])
            except (ValueError, IndexError):
                kwh = 0.0
            records.append({
                "customer_id": customer_id,
                "date": date_str,
                "period": period,
                "kwh": round(kwh, 4),
                "hour": slot * 0.5,  # local decimal hour (0.0 = 00:00, 23.5 = 23:30)
            })
    return records


def publish_consumption(
    hh_customers: tuple = HH_CUSTOMERS,
    n_days: int = 2,
    output_path: Path = FEED_PATH,
) -> None:
    """Build consumption feed and write to output_path."""
    all_records: list[dict] = []
    for cid in hh_customers:
        all_records.extend(read_hh_data(cid, n_days=n_days))
    output_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "published_at": datetime.now(timezone.utc).isoformat(),
        "records": all_records,
    }
    with open(output_path, "w") as f:
        json.dump(payload, f)

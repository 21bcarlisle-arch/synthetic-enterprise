"""Publish market price feed from real Elexon SSP + NBP data — Phase 80.

Called by background/process_run_complete.py after each simulation run to
make the M3 market data feed live with the most recent market prices.

Architecture: SIM layer reads raw market data and writes the feed file.
Company layer (PriceFeed) reads the file — no direct SIM imports needed.

The publication call crosses the wall at the SANCTIONED SEAM
(`company.interfaces.market_feed_publication`), not into `company/market/`
internals — KNIFE pass 3, design B8_market_feed_is_the_observable. The direction
here was always right (the world publishes prices, the supplier observes them);
what was wrong was that the entry point sat inside a company module, making a
legitimate crossing indistinguishable from an illegitimate one.
"""
import json
from pathlib import Path

from company.interfaces.market_feed_publication import publish_feed

SSP_CACHE = Path("sim/cache/elexon_ssp_full.json")
FEED_PATH = Path("docs/market_data/price_feed.json")


def build_feed_prices(n_elec_periods: int = 48, n_gas_days: int = 10) -> list[dict]:
    """Return recent spot prices from SIM data sources.

    Electricity: last n_elec_periods (48 = 24h) from Elexon SSP.
    Gas: the last n_gas_days of the world's gas record, through `load_nbp_history()` so the feed
    follows S7 (`WORLD_GAS_RECORD_IS_SPLICED_SAP`): daily SAP when on. It used to read the monthly
    TTF proxy file directly, so its "daily SAP" was one month's proxy repeated.
    """
    prices: list[dict] = []

    if SSP_CACHE.exists():
        ssp = json.loads(SSP_CACHE.read_text())
        for record in (ssp[-n_elec_periods:] if n_elec_periods > 0 else []):
            prices.append({
                "fuel": "electricity",
                "period": record.get("startTime", ""),
                "price_gbp_per_mwh": record.get("systemSellPrice", 0.0),
            })

    from sim.gas_prices_history import load_nbp_history

    for record in (load_nbp_history()[-n_gas_days:] if n_gas_days > 0 else []):
        prices.append({
            "fuel": "gas",
            "period": record["settlementDate"] + "T00:00:00Z",
            "price_gbp_per_mwh": float(record["systemSellPrice"]),
        })

    return prices


def publish(output_path: Path = FEED_PATH) -> None:
    """Build price feed from SIM data and write to output_path."""
    prices = build_feed_prices()
    publish_feed(prices, output_path)

"""Phase 80 tests: market price feed publication."""
import json
from pathlib import Path

import pytest

from company.market.price_feed import PriceFeed
from simulation.publish_market_feed import build_feed_prices, publish


def test_build_feed_prices_returns_nonempty():
    prices = build_feed_prices(n_elec_periods=4, n_gas_days=2)
    assert len(prices) > 0


def test_build_feed_prices_contains_electricity():
    prices = build_feed_prices(n_elec_periods=4, n_gas_days=0)
    fuels = {p["fuel"] for p in prices}
    assert "electricity" in fuels


def test_build_feed_prices_contains_gas():
    prices = build_feed_prices(n_elec_periods=0, n_gas_days=2)
    fuels = {p["fuel"] for p in prices}
    assert "gas" in fuels


def test_build_feed_prices_elec_count_matches_request():
    prices = build_feed_prices(n_elec_periods=6, n_gas_days=0)
    elec = [p for p in prices if p["fuel"] == "electricity"]
    assert len(elec) == 6


def test_build_feed_prices_gas_count_matches_request():
    prices = build_feed_prices(n_elec_periods=0, n_gas_days=3)
    gas = [p for p in prices if p["fuel"] == "gas"]
    assert len(gas) == 3


def test_build_feed_prices_elec_has_valid_price():
    prices = build_feed_prices(n_elec_periods=4, n_gas_days=0)
    elec = [p for p in prices if p["fuel"] == "electricity"]
    for p in elec:
        assert p["price_gbp_per_mwh"] > 0
        assert p["period"]  # non-empty period


def test_build_feed_prices_gas_has_valid_price():
    prices = build_feed_prices(n_elec_periods=0, n_gas_days=2)
    gas_prices = [p for p in prices if p["fuel"] == "gas"]
    for p in gas_prices:
        assert p["price_gbp_per_mwh"] > 0


def test_publish_creates_feed_file(tmp_path):
    output = tmp_path / "test_feed.json"
    publish(output)
    assert output.exists()


def test_publish_creates_valid_json(tmp_path):
    output = tmp_path / "test_feed.json"
    publish(output)
    data = json.loads(output.read_text())
    assert "published_at" in data
    assert "prices" in data
    assert len(data["prices"]) > 0


def test_published_feed_readable_by_price_feed_class(tmp_path):
    output = tmp_path / "price_feed.json"
    publish(output)
    feed = PriceFeed(output)
    assert feed.is_available()
    latest = feed.get_latest_spot("electricity")
    assert latest is not None and latest > 0


def test_published_feed_gas_readable(tmp_path):
    output = tmp_path / "price_feed.json"
    publish(output)
    feed = PriceFeed(output)
    latest_gas = feed.get_latest_spot("gas")
    assert latest_gas is not None and latest_gas > 0


def test_build_feed_prices_returns_list():
    prices = build_feed_prices(n_elec_periods=2, n_gas_days=1)
    assert isinstance(prices, list)


def test_build_feed_prices_elec_has_period_field():
    prices = build_feed_prices(n_elec_periods=2, n_gas_days=0)
    elec = [p for p in prices if p["fuel"] == "electricity"]
    for p in elec:
        assert "period" in p


def test_build_feed_mixed_elec_and_gas():
    prices = build_feed_prices(n_elec_periods=3, n_gas_days=2)
    fuels = [p["fuel"] for p in prices]
    assert fuels.count("electricity") == 3
    assert fuels.count("gas") == 2


def test_the_feeds_gas_follows_the_worlds_gas_switch(monkeypatch):
    """Defect: the feed read the monthly TTF proxy file directly, so S7's flip to daily SAP never
    reached it. Each position of the switch must serve its own record's tail."""
    import sim.gas_prices_history as g

    served = {}
    for on in (False, True):
        monkeypatch.setattr(g, "WORLD_GAS_RECORD_IS_SPLICED_SAP", on)
        served[on] = [p["price_gbp_per_mwh"] for p in build_feed_prices(n_elec_periods=0, n_gas_days=5)]
    assert served[False] == [r["systemSellPrice"] for r in g.load_ttf_proxy_history()[-5:]]
    assert served[True] == [r["systemSellPrice"] for r in g.load_gas_baseline_spliced()[-5:]]
    assert served[False] != served[True]


def test_zero_gas_days_serves_no_gas():
    """Defect: rows[-0:] is the whole record, so a count of 0 published every period held, on
    either fuel."""
    assert [p for p in build_feed_prices(n_elec_periods=2, n_gas_days=0) if p["fuel"] == "gas"] == []
    assert [p for p in build_feed_prices(n_elec_periods=0, n_gas_days=2) if p["fuel"] != "gas"] == []

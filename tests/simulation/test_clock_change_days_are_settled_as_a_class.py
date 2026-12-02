"""Every path that turns time into settlement periods, run over the clock-change days as one class.

Defect this catches: a path that assumes 48 periods a day, or numbers periods by the local clock.
Before 2026-12-02 the settlement writers walked periods 1..48 on every day: each autumn day lost
periods 49 and 50 (an hour of consumption, cost and revenue the published price record carries),
and on both clock-change days every period after 01:00 GMT read the wrong hour of demand.

The declared convention is docs/market_research/gb_time_convention_and_clock_change_days_2026-12-02.md;
its inventory names each path below, and a path the inventory names that this file does not run is
listed there as unreached.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

import pytest

from sim import settlement_clock as clock
from sim.elexon_fuel_outturn import row_settlement_key
from sim.grid_carbon_history import settlement_periods_on
from sim.neso_carbon_intensity import settlement_key
from simulation.hedged_settlement import run_deemed_term, run_flex_term, run_hedged_term
from simulation.policy_costs import (
    get_electricity_network_fixed_per_day,
    get_electricity_standing_charge_per_day,
)
from simulation.settlement import run_settlement

# Two years, both transitions, and an ordinary day so the 48 branch is in the partition too.
DAYS = {
    "2019-03-31": 46, "2019-10-27": 50,
    "2022-03-27": 46, "2022-10-30": 50,
    "2022-06-15": 48,
}


def test_the_partition_holds_a_short_a_long_and_an_ordinary_day():
    assert {46, 48, 50} == set(DAYS.values())
    assert [clock.periods_on(d) for d in DAYS] == list(DAYS.values())


@pytest.mark.parametrize("day,n", DAYS.items())
def test_the_world_readers_agree_on_the_count_and_the_utc_instants(day, n):
    assert settlement_periods_on(day) == n
    starts = [clock.period_start_utc(day, p) for p in range(1, n + 1)]
    # Contiguous half hours from local midnight to the next local midnight, in UTC.
    assert all(b - a == timedelta(minutes=30) for a, b in zip(starts, starts[1:]))
    next_midnight = clock.period_start_utc(
        (date.fromisoformat(day) + timedelta(days=1)).isoformat(), 1)
    assert starts[-1] + timedelta(minutes=30) == next_midnight
    for p, instant in enumerate(starts, start=1):
        assert settlement_key(instant) == (day, p)
        stamp = instant.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        assert row_settlement_key({"startTime": stamp, "settlementDate": "x", "settlementPeriod": 0}) == (day, p)
    with pytest.raises(ValueError):
        clock.period_start_utc(day, n + 1)


@pytest.mark.parametrize("day,n", DAYS.items())
def test_local_slot_skips_the_spring_hour_and_repeats_the_autumn_one(day, n):
    slots = [clock.local_slot(day, p) for p in range(1, n + 1)]
    for p, slot in enumerate(slots, start=1):
        local = clock.period_start_utc(day, p).astimezone(clock.LONDON)
        assert slot == local.hour * 2 + local.minute // 30
    expected = list(range(48))
    if n == 46:
        expected = [s for s in expected if s not in (2, 3)]
    elif n == 50:
        expected = sorted(expected + [2, 3])
    assert sorted(slots) == expected


def _shape(_day):
    return [float(s + 1) for s in range(48)]  # each local half hour distinct, so a mis-pairing shows


def _lived_kwh(n):
    lived = sum(_shape(None))
    return lived - 3.0 - 4.0 if n == 46 else lived + 3.0 + 4.0 if n == 50 else lived


def _prices(day, n):
    return [{"settlementDate": day, "settlementPeriod": p, "systemSellPrice": 60.0 + p}
            for p in range(1, n + 1)]


def _writers(day, n):
    nxt = (date.fromisoformat(day) + timedelta(days=1)).isoformat()
    prices = _prices(day, n)
    yield "run_hedged_term", run_hedged_term(
        "c1", day, nxt, 200.0, 70.0, 0.8, 0.0, _shape, prices)
    yield "run_hedged_term/tou", run_hedged_term(
        "c1", day, nxt, 200.0, 70.0, 0.8, 0.0, _shape, prices, tou_rates=(300.0, 100.0))
    yield "run_hedged_term/settled_shape", run_hedged_term(
        "c1", day, nxt, 200.0, 70.0, 0.8, 0.0, _shape, prices, settled_shape=_shape)
    yield "run_deemed_term", run_deemed_term("c1", day, nxt, 0.1, _shape, prices)
    yield "run_flex_term", run_flex_term("c1", day, nxt, 5.0, _shape, prices)
    yield "run_settlement", run_settlement(
        [{"customer_id": "c1", "acquisition_date": day, "unit_rate_gbp_per_mwh": 200.0}],
        day, day, _shape, prices)


@pytest.mark.parametrize("day,n", DAYS.items())
def test_every_settlement_writer_settles_each_period_once_on_its_own_hour(day, n):
    for name, records in _writers(day, n):
        periods = [r["settlement_period"] for r in records if r["settlement_date"] == day]
        assert sorted(periods) == list(range(1, n + 1)), name
        got = sum(r["consumption_kwh"] for r in records if r["settlement_date"] == day)
        assert got == pytest.approx(_lived_kwh(n)), name
        for r in records:
            p = r["settlement_period"]
            assert r["consumption_kwh"] == _shape(None)[clock.local_slot(day, p)], (name, p)


@pytest.mark.parametrize("day,n", DAYS.items())
def test_a_fixed_daily_charge_is_recovered_whole_whatever_the_day_length(day, n):
    """The standing charge and the network's fixed share are per day: 46 or 50 periods share one day's."""
    nxt = (date.fromisoformat(day) + timedelta(days=1)).isoformat()
    records = run_hedged_term("c1", day, nxt, 200.0, 70.0, 0.8, 0.0, _shape, _prices(day, n))
    assert sum(r["standing_charge_gbp"] for r in records) == pytest.approx(
        get_electricity_standing_charge_per_day(day, "resi"))
    assert sum(r["network_fixed_gbp"] for r in records) == pytest.approx(
        get_electricity_network_fixed_per_day(day, "resi"))


def test_this_control_can_fail(monkeypatch):
    """Mutation: drop one period on a short day. The writer must then disagree with the record."""
    real = clock.periods_on.__wrapped__

    def short_by_one(day):
        n = real(day)
        return n - 1 if n == 46 else n

    import simulation.hedged_settlement as hs
    monkeypatch.setattr(hs, "periods_on", short_by_one)
    _, records = next(_writers("2022-03-27", 46))
    assert sorted(r["settlement_period"] for r in records) != list(range(1, 47))


@pytest.mark.parametrize("day,n", DAYS.items())
def test_the_company_reads_the_same_local_half_hour_from_the_published_clock(day, n):
    """The company bands its own report rows (`saas/reporting/annual_report.py`) and may not import
    sim/, so `company.market.tou_periods.local_slot` reads the GB clock itself. It must agree with
    the world's mapping on every period, and refuse a period the day does not have.

    Both peak-band copies now band by this slot. On the clock-change days themselves the peak band
    is inert, because those days are Sundays and the band is weekday-only; so the mapping, not the
    band, is what can fail here."""
    from company.market.tou_periods import is_peak_period as company_peak
    from company.market.tou_periods import local_slot as company_slot
    from simulation.tou_periods import is_peak_period as world_peak

    assert [company_slot(day, p) for p in range(1, n + 1)] == [
        clock.local_slot(day, p) for p in range(1, n + 1)]
    assert [company_peak(day, p) for p in range(1, n + 1)] == [
        world_peak(day, p) for p in range(1, n + 1)]
    with pytest.raises(ValueError):
        company_slot(day, n + 1)


@pytest.mark.parametrize("day,n", DAYS.items())
def test_the_consumption_feed_publishes_each_settlement_period_from_its_own_hour(
        day, n, tmp_path, monkeypatch):
    """`simulation/publish_consumption_data.py` walked 1..48 and labelled CSV column p as period p."""
    import csv

    import simulation.publish_consumption_data as pcd

    monkeypatch.setattr(pcd, "HH_DATA_DIR", tmp_path)
    with open(tmp_path / "C7.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["date"] + [f"p{s}" for s in range(1, 49)])
        w.writerow([day] + _shape(None))
    recs = pcd.read_hh_data("C7", n_days=1)
    assert [r["period"] for r in recs] == list(range(1, n + 1))
    assert sum(r["kwh"] for r in recs) == pytest.approx(_lived_kwh(n))
    for r in recs:
        slot = clock.local_slot(day, r["period"])
        assert r["kwh"] == _shape(None)[slot] and r["hour"] == slot * 0.5

"""A heat pump fitted mid-term reaches the gas meter on the install day, not at the next term.

The defect this names: the run loop read `gas_eac_multiplier_for_date` once at TERM START, so
PROS-2017-0396g's heat pump (installed 2018-04-07) reached its gas meter on 2019-01-01, 269 days
late, while its electricity rose on the install day
(docs/staging/SEAT_FINDING_PROS_2017_0396G_IS_THE_WORLDS_A_GAS_LEGS_HEAT_PUMP_REACHES_ITS_METER_AT_THE_NEXT_TERM_NOT_THE_INSTALL_2026-12-07.md;
knowledge: docs/market_research/heat_pumps_and_fabric_measures_2026-10-25.md, "When a measure
reaches the meter").
"""
from __future__ import annotations

import ast
from datetime import date, timedelta
from pathlib import Path

from simulation.gas_settlement import run_gas_term

_INSTALL = "2018-04-07"
_BEFORE, _AFTER = 12_000, 1_440  # a 12 MWh home, then the 0.12 cooking-only residual


def _prices(start: str, end: str) -> list[dict]:
    d, e, out = date.fromisoformat(start), date.fromisoformat(end), []
    while d <= e:
        out.append({"settlementDate": d.isoformat(), "systemSellPrice": 30.0})
        d += timedelta(days=1)
    return out


def _term(aq_on=None):
    return run_gas_term(
        "NO_WEATHER_FILE_CID", "2017-12-28", "2019-01-01", _BEFORE, 30.0, 0.0, 30.0, 1.0,
        _prices("2017-12-28", "2019-01-01"), aq_on=aq_on,
    )


def _stepped(day: str) -> int:
    return _AFTER if day >= _INSTALL else _BEFORE


def test_the_step_can_be_seen_at_all():
    """The partition control: with no step the two halves settle on one level (the same day of
    the year settles the same), so the test below is not passing on a level that was always low."""
    flat = {r["settlement_date"]: r["daily_kwh"] for r in _term()}
    stepped = {r["settlement_date"]: r["daily_kwh"] for r in _term(aq_on=_stepped)}
    assert flat["2018-01-15"] == stepped["2018-01-15"]
    assert flat["2018-10-15"] > 5 * stepped["2018-10-15"]


def test_the_gas_meter_drops_on_the_install_day():
    rows = {r["settlement_date"]: r["daily_kwh"] for r in _term(aq_on=_stepped)}
    day_before = rows["2018-04-06"]
    day_of = rows["2018-04-07"]
    # Adjacent April days differ by HDD alone (well under 2x); the install cuts the level to 0.12.
    assert day_of < 0.25 * day_before, (day_before, day_of)


def test_the_run_loop_settles_gas_on_the_days_multiplier_not_the_terms():
    """The wiring: the world's run loop hands `run_gas_term` a per-day AQ. Without it the unit
    above is true of a function nobody calls with a step, and the per-term read is back."""
    tree = ast.parse(Path("simulation/run_phase2b.py").read_text())
    calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call)
             and getattr(n.func, "id", None) == "run_gas_term"]
    assert calls, "run_phase2b no longer calls run_gas_term: re-point this control"
    for call in calls:
        kw = {k.arg: k.value for k in call.keywords}
        assert "aq_on" in kw and not (isinstance(kw["aq_on"], ast.Constant)
                                      and kw["aq_on"].value is None), (
            "the run loop settles gas on the term-start multiplier: a mid-term heat pump "
            "reaches the meter at the next term")

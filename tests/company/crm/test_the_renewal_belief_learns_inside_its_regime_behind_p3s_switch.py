"""P3: behind a default-off switch, the renewal belief's two learners read only closed years inside
the current regime, restarting at each published break (the cap's start, the best-deal gap reaching
or leaving zero), never pooling across them.

Why: docs/market_research/what_a_household_compares_a_fix_renewal_against_and_where_the_renewal_belief_learns_its_level_2026-12-06.md
s.3(b). B8's third Expert Hour (docs/staging/WORKER_FINDING_B8_THIRD_EXPERT_HOUR_..._2026-12-11.md,
Q3): `closed_slope_sums` summed every year before the one priced, so 2017's over-belief priced 2022.
The policy switch is witnessed end to end in tests/company/policy/test_policy_field_consumption.py
(`renewal_belief_regime_window`).
"""
import dataclasses
import datetime as dt

from company.crm.competitive_pressure import (
    CompetitivePressureLedger,
    pressure_ledger_scope,
    published_regime_breaks,
    regime_window_start,
)
from company.policy.decision_policy import VALUE_ARM_LEARNED_POLICY, policy_scope

WINDOWED = dataclasses.replace(VALUE_ARM_LEARNED_POLICY, name="value_arm_learned_windowed",
                               renewal_belief_regime_window=True)
YEARS = range(2016, 2026)


def _ledger() -> CompetitivePressureLedger:
    """One channel, one fuel; year y books 2**(y-2016) renewals, so a sum names the years in it."""
    ledger = CompetitivePressureLedger()
    ledger.arm_loss_reporting()
    for y in YEARS:
        for i in range(2 ** (y - 2016)):
            ledger.observe_renewal_decision(y, 0.2)
            ledger.observe_price_response(y, "direct_debit", "electricity", f"{y}-{i}", 0.1, 0.2)
    return ledger


def _years_in(n: int) -> set[int]:
    return {y for y in YEARS if n >> (y - 2016) & 1}


def _read(policy, renewal_year: int) -> tuple[set[int], set[int]]:
    """(years in the slope's sums, years in the level's window) for a belief priced in that year."""
    ledger = _ledger()
    with policy_scope(policy), pressure_ledger_scope(ledger):
        slope = ledger.closed_slope_sums("direct_debit", "electricity", renewal_year)["n"]
        level = ledger.reading(renewal_year).decisions
    return _years_in(slope), _years_in(level)


def test_the_windowed_belief_never_pools_across_the_2019_or_2022_break():
    """THE CONTROL. Switch on, a belief priced in 2020 reads no pre-cap year, and one priced in 2023
    reads no year before the crisis. The mutation that drops the window from either learner (or
    reads no break from the series) leaves 2018 or 2021 in the sum, and this names it."""
    for renewal_year, refused, kept in ((2020, {2016, 2017, 2018}, {2019}),
                                        (2023, {2019, 2020, 2021}, {2022})):
        for learner, years in zip(("slope", "level"), _read(WINDOWED, renewal_year)):
            assert not years & refused, (learner, renewal_year, sorted(years & refused))
            assert kept <= years, (learner, renewal_year, sorted(years))


def test_every_branch_of_the_window_can_be_taken():
    """The partition, asserted taken before what it does: switch off pools every closed year; on,
    a year opening a regime reads nothing (prior only), and a later year reads its regime."""
    off = {y: _read(VALUE_ARM_LEARNED_POLICY, y) for y in (2020, 2023)}
    on = {y: _read(WINDOWED, y) for y in (2019, 2020, 2024, 2025)}
    assert off[2020] == ({2016, 2017, 2018, 2019},) * 2
    assert off[2023] == (set(range(2016, 2023)),) * 2
    assert on[2019] == (set(), set()) and on[2024] == (set(), set())
    assert on[2020] == ({2019},) * 2 and on[2025] == ({2024},) * 2


def test_no_contributing_year_straddles_a_published_break():
    """Keyed to the property, not today's years: for every year priced, every year read starts on
    or after the latest break at or before 1 January of the priced year, and the window never reads
    a break the company could not yet see."""
    breaks = [day for day, _why in published_regime_breaks()]
    assert len(breaks) >= 2, breaks
    for renewal_year in YEARS:
        slope, level = _read(WINDOWED, renewal_year)
        for y in slope | level:
            assert y < renewal_year
            assert not any(dt.date(y, 1, 1) < d <= dt.date(renewal_year, 1, 1) for d in breaks), (
                renewal_year, y)
        first, why = regime_window_start(renewal_year)
        assert why and (first is None or first <= renewal_year)

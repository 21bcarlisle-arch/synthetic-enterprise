"""Tests for Phase OI: Climate Change Levy (CCL) Observatory."""
import pytest
from company.regulatory.ccl_ledger import (
    CCLLedger,
    CCLFuel,
    CCLCharge,
    CCLExemptReason,
    CCLQuarterlyReturn,
    _CCL_ELECTRICITY_P_KWH,
    _CCL_GAS_P_KWH,
)
import datetime as dt


class TestCCLRateHistory:
    def test_2019_electricity_rate_spike(self):
        """2019: electricity CCL +45% per Budget 2018."""
        assert _CCL_ELECTRICITY_P_KWH[2019] == pytest.approx(0.847)
        assert _CCL_ELECTRICITY_P_KWH[2018] == pytest.approx(0.583)

    def test_2019_gas_rate_spike(self):
        """2019: gas CCL +67% per Budget 2018."""
        assert _CCL_GAS_P_KWH[2019] == pytest.approx(0.339)
        assert _CCL_GAS_P_KWH[2018] == pytest.approx(0.203)

    def test_2021_to_2025_electricity_stable(self):
        for yr in [2021, 2022, 2023, 2024, 2025]:
            assert _CCL_ELECTRICITY_P_KWH[yr] == pytest.approx(0.775)

    def test_gas_rises_to_parity_with_electricity(self):
        """CORRECTED 2026-08-18. This asserted gas was STABLE at 0.465 from 2021 to 2025,
        which pinned the defect: gas CCL rose each April toward parity with electricity and
        reached it in April 2024. A test that asserts a table equals itself cannot notice the
        table is wrong -- and this one made the wrong value look deliberate for months."""
        assert _CCL_GAS_P_KWH[2021] == pytest.approx(0.465)
        assert _CCL_GAS_P_KWH[2023] == pytest.approx(0.672)
        assert _CCL_GAS_P_KWH[2024] == pytest.approx(0.775)
        assert _CCL_GAS_P_KWH[2025] == pytest.approx(0.775)
        assert _CCL_GAS_P_KWH[2024] == _CCL_ELECTRICITY_P_KWH[2024], "parity from April 2024"


class TestCCLMatchesTheStatute:
    """The class fix. The instance repair alone would breach R10: the same
    mis-transcription can recur on any year, and nothing would notice. This asserts the
    shipped table against the statutory commons -- THE LAW, in the statute's own unit --
    on every year the commons carries at PRIMARY provenance.

    Deliberately scoped to primary years. Where the commons itself records a rate as
    `recalled` rather than fetched, it is not authoritative enough to assert against, and
    forcing agreement there would manufacture a false precision in the direction of
    whichever side was written last. Those years are published as disputed instead.
    """

    @staticmethod
    def _commons():
        import json
        from pathlib import Path as _P
        root = _P(__file__).resolve().parents[2]
        return json.loads(
            (root / "docs/domain_artefact_library/regulatory/ccl_main_rates.json").read_text()
        )

    def test_every_primary_year_matches_the_statute(self):
        from company.regulatory.ccl_ledger import CCL_DISPUTED_YEARS
        tables = {"electricity": _CCL_ELECTRICITY_P_KWH, "gas": _CCL_GAS_P_KWH}
        checked = 0
        for row in self._commons()["rates"]:
            if row["provenance"] != "primary":
                continue
            year, commodity = int(row["from"][:4]), row["commodity"]
            table = tables[commodity]
            if year not in table or (year, commodity) in CCL_DISPUTED_YEARS:
                continue
            checked += 1
            assert table[year] == pytest.approx(row["gbp_per_kwh"] * 100), (
                f"{year} {commodity}: shipped {table[year]} vs statute "
                f"{row['gbp_per_kwh'] * 100:.3f} p/kWh ({row.get('source_label')})"
            )
        assert checked >= 8, f"only {checked} primary years checked -- the commons is not being read"

    def test_every_disputed_year_really_does_disagree(self):
        """Shrink-only: a year listed as disputed that no longer disagrees is stale credit,
        and would let the list become a place to park inconvenient figures."""
        from company.regulatory.ccl_ledger import CCL_DISPUTED_YEARS
        tables = {"electricity": _CCL_ELECTRICITY_P_KWH, "gas": _CCL_GAS_P_KWH}
        commons = {(int(r["from"][:4]), r["commodity"]): r for r in self._commons()["rates"]}
        for key, note in CCL_DISPUTED_YEARS.items():
            row = commons.get(key)
            assert row is not None, f"{key} is disputed against a commons row that does not exist"
            assert tables[key[1]][key[0]] != pytest.approx(row["gbp_per_kwh"] * 100), (
                f"{key} is listed as disputed but the two now agree -- remove the entry"
            )
            assert row["provenance"] != "primary", (
                f"{key} is listed as disputed while the commons carries it at PRIMARY "
                f"provenance -- the source settles it, so correct the table instead"
            )
            assert note


class TestCCLLedgerRateForYear:
    def test_rate_for_electricity_2019(self):
        ledger = CCLLedger()
        assert ledger.rate_for_year(2019, CCLFuel.ELECTRICITY) == pytest.approx(0.847)

    def test_rate_for_gas_2022(self):
        ledger = CCLLedger()
        assert ledger.rate_for_year(2022, CCLFuel.GAS) == pytest.approx(0.465)

    def test_rate_for_unknown_year_closest(self):
        """A year past the table's end is served the LAST TABULATED rate.

        RE-KEYED 2026-09-07 TO THE PROPERTY, NOT TO TODAY'S ANSWER. This asserted
        `_CCL_ELECTRICITY_P_KWH[2025]` by literal year, so it went RED the moment the table
        was extended to the published 2026 and 2027 columns -- red because the table became
        MORE honest, which is exactly backwards, and it would have stayed green if the clamp
        had silently stopped working. The clamp's contract is "the newest rate we hold", and
        `max(...)` is what states it.
        """
        ledger = CCLLedger()
        last_tabulated = max(_CCL_ELECTRICITY_P_KWH)
        assert 2030 > last_tabulated, "2030 must be past the table's end for this to test a clamp"
        rate = ledger.rate_for_year(2030, CCLFuel.ELECTRICITY)
        assert rate == pytest.approx(_CCL_ELECTRICITY_P_KWH[last_tabulated])


class TestCCLChargeCalculation:
    def test_business_customer_pays(self):
        ledger = CCLLedger()
        charge = ledger.record_charge(
            "IC-001", 2022, CCLFuel.ELECTRICITY, 100000.0,
            is_business=True
        )
        expected = round(100000.0 * 0.775 / 100, 2)
        assert charge.charge_gbp == pytest.approx(expected)

    def test_residential_exempt(self):
        ledger = CCLLedger()
        charge = ledger.record_charge(
            "R-001", 2022, CCLFuel.ELECTRICITY, 100000.0,
            is_business=False
        )
        assert charge.is_exempt
        assert charge.charge_gbp == pytest.approx(0.0)

    def test_lec_covered_exempt(self):
        ledger = CCLLedger()
        charge = ledger.record_charge(
            "IC-002", 2022, CCLFuel.ELECTRICITY, 100000.0,
            is_business=True, lec_covered=True
        )
        assert charge.is_exempt
        assert charge.charge_gbp == pytest.approx(0.0)

    def test_charge_proportional_to_consumption(self):
        ledger = CCLLedger()
        c1 = ledger.record_charge("IC-003", 2020, CCLFuel.ELECTRICITY, 50000.0, is_business=True)
        c2 = ledger.record_charge("IC-004", 2020, CCLFuel.ELECTRICITY, 100000.0, is_business=True)
        assert c2.charge_gbp == pytest.approx(2 * c1.charge_gbp, rel=1e-4)


class TestCCLQuarterlyReturn:
    def test_total_due(self):
        r = CCLQuarterlyReturn(
            quarter_end=dt.date(2022, 3, 31),
            electricity_kwh=500000.0,
            gas_kwh=100000.0,
            electricity_due_gbp=3875.0,
            gas_due_gbp=465.0,
        )
        assert r.total_due_gbp == pytest.approx(4340.0)

    def test_nil_return_flag(self):
        r = CCLQuarterlyReturn(
            quarter_end=dt.date(2022, 3, 31),
            electricity_kwh=0.0, gas_kwh=0.0,
            electricity_due_gbp=0.0, gas_due_gbp=0.0,
        )
        assert r.is_nil_return


class TestCCLBoardSection:
    def _make_data(self):
        return {
            "ccl_summary": {
                "total_ccl_gbp": 28600.0,
                "per_year": {
                    "2018": {
                        "elec_kwh": 2000000, "gas_kwh": 0,
                        "elec_rate_p_per_kwh": 0.583, "gas_rate_p_per_kwh": 0.203,
                        "ccl_elec_gbp": 11660.0, "ccl_gas_gbp": 0.0, "ccl_total_gbp": 11660.0,
                    },
                    "2019": {
                        "elec_kwh": 2000000, "gas_kwh": 0,
                        "elec_rate_p_per_kwh": 0.847, "gas_rate_p_per_kwh": 0.339,
                        "ccl_elec_gbp": 16940.0, "ccl_gas_gbp": 0.0, "ccl_total_gbp": 16940.0,
                    },
                },
            },
            "management_accounts": {},
        }

    def _render(self):
        from saas.reporting.annual_report import _section_ccl_levy
        return _section_ccl_levy(self._make_data())

    def test_section_renders(self):
        assert "Climate Change Levy" in self._render()

    def test_section_shows_2019_spike_marker(self):
        assert "(*)" in self._render()

    def test_section_shows_pass_through_note(self):
        assert "pass-through" in self._render()

    def test_section_shows_total_row(self):
        assert "Total" in self._render()

    def test_section_empty_without_data(self):
        from saas.reporting.annual_report import _section_ccl_levy
        assert _section_ccl_levy({}) == ""

    def test_section_shows_rate_spike_explanation(self):
        # Both rates also print in the CCL rate table, so the footnote itself is read.
        assert "electricity CCL +45% (0.583->0.847p/kWh)" in self._render()

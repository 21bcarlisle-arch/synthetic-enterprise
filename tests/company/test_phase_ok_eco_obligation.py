"""Tests for Phase OK: Energy Company Obligation (ECO) Observatory."""
import pytest
from company.regulatory.eco_obligation import (
    ECOObligationBook,
    ECODelivery,
    ECOPhase,
    MeasureCategory,
    _ECO_OBLIGATION_COST_PER_MWH,
    _ECO_PHASE_YEARS,
)


class TestECOPhaseYears:
    def test_eco2_years(self):
        start, end = _ECO_PHASE_YEARS["ECO2"]
        assert start == 2015 and end == 2018

    def test_eco3_years(self):
        start, end = _ECO_PHASE_YEARS["ECO3"]
        assert start == 2018 and end == 2022

    def test_eco4_years(self):
        start, end = _ECO_PHASE_YEARS["ECO4"]
        assert start == 2022 and end == 2026

    def test_rates_increase_across_phases(self):
        r2 = _ECO_OBLIGATION_COST_PER_MWH["ECO2"]
        r3 = _ECO_OBLIGATION_COST_PER_MWH["ECO3"]
        r4 = _ECO_OBLIGATION_COST_PER_MWH["ECO4"]
        assert r2 < r3 < r4

    def test_eco4_rate(self):
        assert _ECO_OBLIGATION_COST_PER_MWH["ECO4"] == pytest.approx(6.80)


class TestECODelivery:
    def test_cost_per_tonne_co2(self):
        d = ECODelivery(
            delivery_id="D001",
            phase=ECOPhase.ECO4,
            delivery_year=2023,
            customer_id="C1",
            category=MeasureCategory.INSULATION,
            co2_saved_tonnes=5.0,
            cost_gbp=250.0,
            is_fuel_poor=True,
        )
        assert d.cost_per_tonne_co2 == pytest.approx(50.0)

    def test_zero_co2_does_not_crash(self):
        d = ECODelivery(
            delivery_id="D002",
            phase=ECOPhase.ECO3,
            delivery_year=2020,
            customer_id="C2",
            category=MeasureCategory.HEATING,
            co2_saved_tonnes=0.0,
            cost_gbp=100.0,
            is_fuel_poor=False,
        )
        assert d.cost_per_tonne_co2 == pytest.approx(0.0)


class TestECOObligationBook:
    def test_estimated_annual_obligation_eco4(self):
        book = ECOObligationBook(annual_electricity_supplied_mwh=5000.0)
        charge = book.estimated_annual_obligation_gbp(ECOPhase.ECO4)
        assert charge == pytest.approx(5000.0 * 6.80)

    def test_estimated_annual_obligation_eco3(self):
        book = ECOObligationBook(annual_electricity_supplied_mwh=10000.0)
        assert book.estimated_annual_obligation_gbp(ECOPhase.ECO3) == pytest.approx(10000.0 * 4.50)

    def test_total_cost_sums_deliveries(self):
        book = ECOObligationBook()
        book.record_delivery(ECODelivery("D1", ECOPhase.ECO4, 2023, "C1", MeasureCategory.INSULATION, 3.0, 200.0, True))
        book.record_delivery(ECODelivery("D2", ECOPhase.ECO4, 2023, "C2", MeasureCategory.HEATING, 2.0, 150.0, False))
        assert book.total_cost_gbp() == pytest.approx(350.0)

    def test_fuel_poor_pct(self):
        book = ECOObligationBook()
        book.record_delivery(ECODelivery("D1", ECOPhase.ECO4, 2023, "C1", MeasureCategory.INSULATION, 3.0, 200.0, True))
        book.record_delivery(ECODelivery("D2", ECOPhase.ECO4, 2023, "C2", MeasureCategory.HEATING, 2.0, 150.0, False))
        assert book.fuel_poor_delivery_pct() == pytest.approx(50.0)

    def test_deliveries_for_phase_filtered(self):
        book = ECOObligationBook()
        book.record_delivery(ECODelivery("D1", ECOPhase.ECO3, 2021, "C1", MeasureCategory.INSULATION, 3.0, 100.0, False))
        book.record_delivery(ECODelivery("D2", ECOPhase.ECO4, 2023, "C2", MeasureCategory.HEATING, 2.0, 150.0, True))
        assert len(book.deliveries_for_phase(ECOPhase.ECO3)) == 1
        assert len(book.deliveries_for_phase(ECOPhase.ECO4)) == 1

    def test_eco_summary_dict_keys(self):
        book = ECOObligationBook(annual_electricity_supplied_mwh=5000.0)
        summary = book.eco_summary()
        assert "total_deliveries" in summary
        assert "eco4_estimated_annual_gbp" in summary


class TestECOBoardSection:
    def _make_data(self):
        return {
            "years": {
                "2020": {"active_customer_ids": ["C1", "C2", "C_IC1", "C_IC2"]},
                "2023": {"active_customer_ids": ["C1", "C_IC1", "C_IC2", "C_IC3"]},
            },
            "management_accounts": {
                "2020": {"income_statement": {"revenue_gbp": 1200000.0}},
                "2023": {"income_statement": {"revenue_gbp": 1800000.0}},
            },
        }

    def _render(self):
        from saas.reporting.annual_report import _section_eco_obligation
        return _section_eco_obligation(self._make_data())

    def test_section_renders(self):
        assert "Energy Company Obligation" in self._render()

    def test_section_shows_eco_phases(self):
        out = self._render()
        assert "ECO3" in out and "ECO4" in out

    def test_section_shows_exempt(self):
        assert "exempt" in self._render().lower()

    def test_section_shows_counterfactual(self):
        assert "Counterfactual" in self._render()

    def test_section_shows_nil_actual_liability(self):
        assert "NIL" in self._render()

    def test_section_empty_without_data(self):
        from saas.reporting.annual_report import _section_eco_obligation
        assert _section_eco_obligation({}) == ""


class TestECOThresholdByScheme:
    """The threshold is the one in force that year, not one figure for 2016-2025.

    Defect it names: `_section_eco_obligation` held 150,000 for every year, so a supplier with
    200,000 domestic customers read MANDATORY in 2017, when ECO2t's threshold was 250,000. The
    figures are SI 2018/1183 art 3(5) and docs/market_research/supplier_financial_reporting.md
    "Gap 4 settled"; this test reads them from the published Order, not from the module.
    """

    def _render_one(self, year: int, customers: int) -> str:
        from saas.reporting.annual_report import _section_eco_obligation
        ids = [f"C{i}" for i in range(customers)]
        return _section_eco_obligation({"years": {str(year): {"active_customer_ids": ids}}})

    def _row(self, out: str, year: int) -> str:
        return next(ln for ln in out.splitlines() if ln.startswith(f"| {year} |"))

    def test_each_side_of_every_edge_can_be_taken(self):
        # One control over the partition: both verdicts are reachable, and from the same count.
        rows = {
            (2017, 200_000): "exempt",   # ECO2t: 250,000
            (2019, 200_000): "OVER",     # ECO3 phase 2 from 1 Apr 2019: 200,000
            (2019, 199_999): "exempt",
            (2020, 150_000): "OVER",     # ECO3 phase 3 from 1 Apr 2020: 150,000
            (2018, 249_999): "exempt",   # ECO2t and ECO3 phase 1: both 250,000
            (2025, 149_999): "exempt",   # ECO4: 150,000
        }
        for (year, n), want in rows.items():
            row = self._row(self._render_one(year, n), year)
            assert want in row, (year, n, row)

    def test_a_year_outside_every_scheme_period_is_not_called_exempt(self):
        from company.regulatory.eco_obligation import eco_lowest_threshold_in_year
        assert eco_lowest_threshold_in_year(2014) is None
        out = self._render_one(2014, 3)
        assert "exempt" not in self._row(out, 2014)
        assert "NOT SHOWN NIL" in out

    def test_nil_is_said_only_when_every_year_is_under(self):
        assert "Actual ECO liability: NIL" in self._render_one(2023, 497)
        assert "Actual ECO liability: NIL" not in self._render_one(2020, 150_000)

    def test_the_table_matches_the_published_order(self):
        from company.regulatory.eco_obligation import (
            ECO_OBLIGATION_THRESHOLD_DOMESTIC_CUSTOMERS as T,
        )
        by_scheme = {s: t for s, _, _, t in T}
        assert [by_scheme[f"ECO3 phase {i}"] for i in (1, 2, 3, 4)] == [250_000, 200_000, 150_000, 150_000]
        # Periods never overlap and run in order; the only gap is 1 Oct - 2 Dec 2018.
        for (_, _, end, _), (_, start, _, _) in zip(T, T[1:]):
            assert start > end
            if (start - end).days > 1:
                assert (end.isoformat(), start.isoformat()) == ("2018-09-30", "2018-12-03")

"""Tests for Phase OJ: Warm Home Discount (WHD) Liability Observatory."""
import pytest
from company.regulatory.warm_home_discount import (
    WHDBook,
    WHDRecord,
    WHDEligibilityBasis,
    _CORE_DISCOUNT,
    _BROADER_DISCOUNT,
)


class TestWHDDiscountRates:
    def test_core_discount_2016(self):
        assert _CORE_DISCOUNT[2016] == pytest.approx(140.0)

    def test_core_discount_2022_rises(self):
        assert _CORE_DISCOUNT[2022] == pytest.approx(150.0)

    def test_broader_matches_core_2019(self):
        assert _BROADER_DISCOUNT[2019] == pytest.approx(_CORE_DISCOUNT[2019])


class TestWHDBookOperations:
    def test_record_discount_core(self):
        book = WHDBook()
        rec = book.record_discount("C1", 2022, WHDEligibilityBasis.CORE_GROUP, "2022-02")
        assert rec.discount_gbp == pytest.approx(150.0)
        assert rec.is_core_group

    def test_record_discount_broader(self):
        book = WHDBook()
        rec = book.record_discount("C2", 2020, WHDEligibilityBasis.BROADER_GROUP, "2020-02")
        assert rec.discount_gbp == pytest.approx(140.0)
        assert not rec.is_core_group

    def test_has_received_whd(self):
        book = WHDBook()
        book.record_discount("C3", 2021, WHDEligibilityBasis.CORE_GROUP, "2021-02")
        assert book.has_received_whd("C3", 2021)
        assert not book.has_received_whd("C3", 2020)

    def test_total_discounted_gbp(self):
        book = WHDBook()
        book.record_discount("C1", 2022, WHDEligibilityBasis.CORE_GROUP, "2022-02")
        book.record_discount("C2", 2022, WHDEligibilityBasis.BROADER_GROUP, "2022-02")
        assert book.total_discounted_gbp(2022) == pytest.approx(300.0)

    def test_core_group_count(self):
        book = WHDBook()
        book.record_discount("C1", 2020, WHDEligibilityBasis.CORE_GROUP, "2020-02")
        book.record_discount("C2", 2020, WHDEligibilityBasis.BROADER_GROUP, "2020-02")
        assert book.core_group_count(2020) == 1
        assert book.broader_group_count(2020) == 1

    def test_levy_recoverable_initially(self):
        book = WHDBook()
        book.record_discount("C1", 2022, WHDEligibilityBasis.CORE_GROUP, "2022-02")
        assert book.levy_recoverable_gbp() == pytest.approx(150.0)

    def test_mark_levy_recovered(self):
        book = WHDBook()
        book.record_discount("C1", 2022, WHDEligibilityBasis.CORE_GROUP, "2022-02")
        n = book.mark_levy_recovered(2022)
        assert n == 1
        assert book.levy_recoverable_gbp() == pytest.approx(0.0)


class TestWHDThresholdByScheme:
    """The threshold is the one in force that year, not one figure for 2016-2025.

    Defect it names: `_section_whd_liability` held 150,000 for every year, and this class held its
    own copy of 150,000, so the two could never disagree. The production figure was wrong for
    2016-2019 (250,000/200,000) and 2022-2025 (50,000, then 1,000). The figures here are read from
    docs/market_research/supplier_financial_reporting.md "Gap 4 settled", not from the module.
    """

    def _render_one(self, year: int, customers: int) -> str:
        from saas.reporting.annual_report import _section_whd_liability
        ids = [f"C{i}" for i in range(customers)] + ["C_IC1"]
        return _section_whd_liability({"years": {str(year): {"active_customer_ids": ids}}})

    def _row(self, out: str, year: int) -> str:
        return next(ln for ln in out.splitlines() if ln.startswith(f"| {year} |"))

    def test_each_side_of_every_edge_can_be_taken(self):
        rows = {
            (2017, 200_000): "exempt",   # SY1-SY8: 250,000
            (2019, 199_999): "exempt",   # SY9 from 1 Apr 2019: 200,000
            (2019, 200_000): "OVER",
            (2020, 150_000): "OVER",     # SY10: 150,000
            (2022, 49_999): "exempt",    # SY12 from 1 Apr 2022: 50,000
            (2022, 50_000): "OVER",
            (2023, 999): "exempt",       # SY13 from 1 Apr 2023: 1,000
            (2025, 1_000): "OVER",
        }
        for (year, n), want in rows.items():
            row = self._row(self._render_one(year, n), year)
            assert want in row, (year, n, row)

    def test_over_the_threshold_prints_no_invented_liability(self):
        row = self._row(self._render_one(2024, 1_000), 2024)
        assert "not computed" in row and "NIL" not in row

    def test_a_year_outside_every_scheme_year_is_not_called_exempt(self):
        from company.regulatory.warm_home_discount import whd_lowest_threshold_in_year
        assert whd_lowest_threshold_in_year(2010) is None
        out = self._render_one(2010, 3)
        assert "exempt" not in self._row(out, 2010)
        assert "NOT SHOWN NIL" in out

    def test_the_table_is_contiguous_april_to_march(self):
        from company.regulatory.warm_home_discount import (
            WHD_OBLIGATION_THRESHOLD_DOMESTIC_CUSTOMERS as T,
        )
        for (_, _, end, _), (_, start, _, _) in zip(T, T[1:]):
            assert (start - end).days == 1 and start.month == 4 and start.day == 1


class TestWHDBoardSection:
    def _make_data(self):
        return {
            "years": {
                "2022": {"active_customer_ids": ["C1", "C2", "C3", "C_IC1", "C_IC2"]},
                "2023": {"active_customer_ids": ["C1", "C2", "C_IC1", "C_IC2", "C_IC3"]},
            }
        }

    def _render(self):
        from saas.reporting.annual_report import _section_whd_liability
        return _section_whd_liability(self._make_data())

    def test_section_renders(self):
        assert "Warm Home Discount" in self._render()

    def test_section_shows_exempt_status(self):
        out = self._render()
        assert "exempt" in out.lower() or "EXEMPT" in out

    def test_section_shows_nil_liability(self):
        assert "NIL" in self._render()

    def test_section_shows_the_threshold_in_force(self):
        out = self._render()
        assert "| 2022 | 3 | 50,000 |" in out
        assert "| 2023 | 2 | 1,000 |" in out

    def test_section_shows_growth_warning(self):
        assert "1,000 domestic customers" in self._render()

    def test_section_empty_without_data(self):
        from saas.reporting.annual_report import _section_whd_liability
        assert _section_whd_liability({}) == ""

"""The domain-invariant runner (ruling of 26 Oct, step 4): every evaluator can fire, nothing unrun reads clean, and it reads only the raw export.

The defects these tests name:
  * an evaluator that never reports (a guard that passes everything passes every "does it refuse
    correctly" test), so one broken book must make every registered evaluator report, and one clean
    book must reach every one of them without a breach;
  * an invariant the file marks uncheckable, one whose field the export lacks, or one with no
    evaluator, read as zero breaches;
  * every ID in the committed invariants file has a disposition here, so a new row cannot sit unrun;
  * the runner importing the biller or the pricing tables, and agreeing with them by construction.
"""
from __future__ import annotations

import ast
import json
from pathlib import Path

import yaml

from tools import domain_invariant_runner as runner

RUNNER = Path(runner.__file__)


def _row(lower, upper, **kw):
    return dict({"from": "2020-01-01", "to": "2020-12-31", "lower": lower, "upper": upper}, **kw)


INVARIANTS = [
    {"id": "INV_UNIT_RATE_SVT_ELEC", "tolerance": {"upper_relative": 0.015},
     "rows": [_row(5.0, 18.0, upper_standard_credit=19.0, upper_prepayment=17.0)]},
    {"id": "INV_UNIT_RATE_SVT_ELEC_PRE_CAP", "rows": [_row(5.0, None)]},
    {"id": "INV_UNIT_RATE_SVT_GAS", "rows": [_row(0.0, 4.0)]},
    {"id": "INV_UNIT_RATE_SVT_GAS_PRE_CAP", "rows": [_row(0.0, None)]},
    {"id": "INV_UNIT_RATE_SVT_ELEC_MULTI_REGISTER", "rows": [_row(None, 16.0)]},
    {"id": "INV_UNIT_RATE_FIXED", "rows": [_row(5.0, None)]},
    {"id": "INV_STANDING_CHARGE_SVT_ELEC", "rows": [_row(0.0, 0.30)]},
    {"id": "INV_STANDING_CHARGE_SVT_GAS", "rows": [_row(0.0, 0.30)]},
    {"id": "INV_STANDING_CHARGE_FIXED", "lower": 0.0, "upper": None},
    {"id": "INV_ANNUAL_USE_ELEC_ACCOUNT", "lower": 0.0, "upper": 201480,
     "flag_bands": [{"class": "all domestic", "flag_lower": 500, "flag_upper_p99": 14300}]},
    {"id": "INV_ANNUAL_USE_GAS_ACCOUNT", "lower": 0.0, "upper": None, "hard_flag": {"upper": 50000},
     "flag_bands": [{"class": "all gas-heated", "flag_lower": 1000, "flag_upper_p99": 34300}]},
    {"id": "INV_READ_DUTY_ANNUAL", "lower": 0, "upper": 365, "tolerance": {"upper_days": 1}},
    {"id": "INV_SETTLEMENT_ACTUAL_SHARE_ELEC", "lower": 0.97, "upper": 1.0},
    {"id": "INV_BILL_AT_LEAST_TWICE_YEARLY", "lower": 1, "upper": 184},
    {"id": "INV_OPENING_READ", "rows": [{"commodity": "electricity", "lower": -5, "upper": 8},
                                        {"commodity": "gas", "lower": -5, "upper": 10}]},
    {"id": "INV_PAYMENT_PPM_AND_DD_NOT_CONCURRENT"},
    {"id": "INV_PAYMENT_AMOUNT_SIGN"},
    {"id": "INV_DD_CADENCE", "upper": 2},
    {"id": "INV_DD_STEP_CHANGE", "upper": 2.0},
    {"id": "INV_FUEL_IDENTIFIER"},
    {"id": "INV_GAS_SINGLE_REGISTER"},
    {"id": "INV_PERIODS_CONTIGUOUS"},
    {"id": "INV_BACK_BILLING_12M"},
    {"id": "INV_PERIOD_CONSUMPTION_NON_NEGATIVE"},
    {"id": "INV_READ_MONOTONIC"},
    {"id": "INV_PERIOD_MATCHES_READS", "lower": -1, "upper": 1},
    {"id": "INV_OPENING_IS_THE_PREVIOUS_CLOSING", "lower": -0.1, "upper": 0.1},
    {"id": "INV_VAT_RATE", "rows": [
        {"commodity": c, "segment": "domestic", "from": "2016-01-01", "to": "2027-03-31",
         "lower": 0.05, "upper": 0.05} for c in ("electricity", "gas")] + [
        {"commodity": "electricity", "segment": "sme/non-domestic", "from": "2016-01-01",
         "to": "2027-03-31", "lower": 0.05, "upper": 0.2,
         "rule": "0.05 if consumption_kwh/days_in_period <= 33 else 0.20"}]},
    {"id": "INV_NON_COMMODITY_WITHIN_ALL_IN"},
    {"id": "INV_PPM_NOT_CREDIT_BILLED"},
    {"id": "INV_REGISTER_ID_ONE_LABEL"},
    {"id": "INV_SERIAL_REGISTER_COUNT_STABLE"},
    {"id": "INV_EBSS_CREDIT_EACH_MONTH_OCT22_MAR23"},
    {"id": "INV_MPAN_CORE_FORMAT"},
]
#: Evaluators this fixture does not reach, each with why. Neither may grow without a reason.
NOT_REACHED_BY_THE_FIXTURE = {
    "INV_NO_ARREARS_NOTICE_WHILE_THE_HOUSEHOLD_IS_IN_CREDIT": "reads two fuel legs' printed pages; every leg "
    "tested in tests/tools/test_an_arrears_notice_is_never_sent_while_the_household_is_in_credit.py",
    "INV_ANNUAL_USE_BOOK_MEDIAN": "a book median needs ten account-years per TDCV row",
    "INV_CROSS_FUEL_PRICE_SCALE": "it takes its rows from the two SVT invariants; tested on its own below",
    "INV_RENEWAL_NOTICE_42_TO_49_DAYS": "reads the company's statements; every leg tested on its own below",
    "INV_COLLECTIONS_EVENTS_ORDERED": "reads the collections journeys; every leg tested on its own below",
    "INV_OVERDUE_WITHIN_BALANCE": "reads the collections journeys; every leg tested on its own below",
    "INV_STATUTE_BARRED_WRITE_OFF_AGE": "needs a six-year-old debt; every leg tested on its own below",
    "INV_EBSS_CREDIT_ON_THE_BILL": "reads the printed page; every leg tested on its own below",
    "INV_OVERDUE_WITHIN_PAGE_BALANCE": "reads the printed page; every leg tested on its own below",
    "INV_BILLED_EX_VAT_RECONCILES_TO_REVENUE": "reads the printed page; every leg tested on its own below",
    "INV_PAYMENT_RECORD_RECONCILES_TO_COLLECTIONS_DUE": "reads the printed page; every leg tested on its own below",
    "INV_CLOSED_ACCOUNT_BALANCE_REACHES_ZERO": "reads the printed page; every leg tested in tests/tools/test_a_closed_accounts_balance_reaches_zero.py",
    "INV_REFUND_WITHIN_THE_PAGE_CREDIT": "reads the printed page; every leg tested in tests/tools/test_a_refund_never_exceeds_the_credit_the_page_shows.py",
    "INV_A_CLOSING_REFUND_IS_WITHIN_THE_HOUSEHOLD_CREDIT": "reads two fuel legs' printed pages; every leg tested in tests/tools/test_a_closing_refund_is_within_the_household_credit.py",
    "INV_CARBON_PANEL_KWH_MATCHES_USAGE_PANEL": "reads the printed page; every leg tested on its own below",
    "INV_SMART_METER_BILLED_ON_ITS_OWN_READS": "reads the printed page; every leg tested on its own below",
    "INV_DUAL_FUEL_TRADITIONAL_READS_TAKEN_TOGETHER": "reads two fuel legs' printed pages; every leg tested on its own below",
    "INV_METER_TYPE_ONE_VALUE_PER_SUPPLY_POINT": "reads the printed page; every leg tested on its own below",
    "INV_ESTIMATE_FOLLOWS_THE_LATEST_ACTUAL_READS": "reads the printed page; every leg tested on its own below",
    "INV_ESTIMATED_RUN_CONSISTENT_WITH_THE_METER": "reads the printed page; every leg tested on its own below",
    "INV_TOU_BANDS_SUM_TO_THE_TOTAL": "needs a ToU stretch; every leg tested in test_the_tou_bands_sum_to_the_total.py",
    "INV_SVT_ONE_PRICE_PER_REGION_METHOD_WINDOW": "compares accounts with each other; every leg tested on its own below",
    "INV_UNIT_RATE_EPG_HOUSEHOLD": "needs the EPG windows of 2022-23; every leg tested on its own below",
    "INV_ESTIMATE_RUN_WITHIN_TENURE": "reads the printed page; every leg tested on its own below",
    "INV_METER_SERIAL_ONE_SUPPLY_POINT": "compares accounts with each other; every leg tested in test_one_meter_serial_sits_on_one_supply_point.py",
    "INV_E7_METER_BILLED_ON_TWO_REGISTERS": "needs a registered profile class; every leg tested in test_an_economy_7_meter_is_billed_on_two_registers.py",
    "INV_GAS_READ_IS_A_VOLUME_CONVERTED_AT_CV_AND_CF": "needs a gas volume register; every leg tested in tests/company/billing/test_a_gas_read_is_a_volume_and_the_bill_converts_it.py",
    "INV_BACK_BILLING_ON_RECEIPT_FROM_ISSUE": "reads the bill record; every leg tested in test_a_catch_up_paid_on_receipt_is_barred_from_its_issue_date.py",
    "INV_PLAN_REOFFER_FOLLOWS_A_MISSED_BILL": "reads the bill record; every leg tested in test_a_plan_reoffer_follows_a_bill_not_paid_in_its_window.py",
    "INV_CAST_TARIFF_LABEL_IS_THE_BILLED_TERM": "reads the Explore cast; every leg tested in test_a_printed_explore_tariff_is_the_term_the_bill_records.py",
    "INV_UNIT_RATE_SVT_GAS_PRE_CAP_ALL_IN_FLOOR": "the pre-cap gas evaluator, reached above; every leg tested in test_a_pre_cap_default_sits_over_its_pass_through_cost_and_follows_the_published_bill.py",
    "INV_UNIT_RATE_SVT_ELEC_PRE_CAP_ALL_IN_FLOOR": "the pre-cap electricity evaluator, reached above; every leg tested in test_a_pre_cap_default_sits_over_its_pass_through_cost_and_follows_the_published_bill.py",
    "INV_DEFAULT_DUAL_FUEL_COST_FOLLOWS_THE_PUBLISHED_DEFAULT_BILL": "needs two priced years; every leg tested in test_a_pre_cap_default_sits_over_its_pass_through_cost_and_follows_the_published_bill.py",
    "INV_DEFAULT_TARIFF_TWO_REGISTER_INVOICE_WITHIN_MULTI_REGISTER_CAP": "reads printed Day/Night bills; every outcome tested in test_an_economy_7_default_bill_and_its_page_note_are_graded_on_the_multi_register_cap.py",
    "INV_DD_COLLECTIONS_EQUAL_TO_THE_BILL_WITHIN_THE_VARIABLE_DD_SHARE": "needs ten accounts' bill records; Leg A tested in test_a_level_direct_debit_row_grades_leg_a.py",
    "INV_GAS_MONTHLY_USE_DOES_NOT_REPEAT_LAST_YEAR": "needs month-pairs a year apart; every leg tested in test_a_metered_month_moves_from_last_years_like_a_household.py",
    "INV_ELEC_MONTHLY_USE_MOVES_YEAR_ON_YEAR_LIKE_A_HOUSEHOLD": "needs month-pairs a year apart; every leg tested in test_a_metered_month_moves_from_last_years_like_a_household.py",
    "INV_PAGE_CAP_BREACH_NOTE_AGREES_WITH_THE_MULTI_REGISTER_GRADE": "reads printed Day/Night bills; every case tested in test_an_economy_7_default_bill_and_its_page_note_are_graded_on_the_multi_register_cap.py",
    "INV_HOUSEHOLD_PAGE_TARIFF_IS_THE_BILLED_TERM": "reads printed household pages; every leg tested in test_a_household_page_prints_the_billed_term_and_counts_only_unsettled_bills_missed.py",
    "INV_HOUSEHOLD_PAGE_MISSED_BILL_WAS_NOT_SETTLED": "reads the Explore cast's printed tallies; every leg tested in test_a_household_page_prints_the_billed_term_and_counts_only_unsettled_bills_missed.py",
    "INV_DD_COLLECTION_IS_DATED_ON_A_BACS_PROCESSING_DAY": "the fixture collects on the 15th, a weekend in some months; every leg tested in tests/simulation/test_a_direct_debit_lands_on_a_bacs_processing_day_and_not_before_supply.py",
    "INV_FIRST_LEVEL_DD_IS_NOT_COLLECTED_BEFORE_SUPPLY_START": "every leg tested in tests/simulation/test_a_direct_debit_lands_on_a_bacs_processing_day_and_not_before_supply.py",
}


#: Thirteen digits, Eastern (10), and its check digit (0) by the published weights.
VALID_MPAN = "1000000000110"


def _months(year=2020):
    out = []
    for m in range(1, 13):
        start = "{}-{:02d}-01".format(year, m)
        nxt = "{}-{:02d}-01".format(year + (m == 12), 1 if m == 12 else m + 1)
        end = runner._d(nxt).fromordinal(runner._d(nxt).toordinal() - 1).isoformat()
        out.append((start, end))
    return out


def _account(cid, fuel, *, rate, tariff="svt", sc=0.25, kwh_per_month=250.0, method="direct_debit",
             registers=("1",), read_type="A", start_read=1000.0, year=2020, opening_type="D"):
    """`opening_type` is the supply start's own read, typed, on the first period: the record a
    correct export would carry (None gives today's export, whose first period opens only on the
    carried-forward read)."""
    periods, reading = [], start_read
    for start, end in _months(year):
        reads = []
        if not periods and opening_type:
            reads += [{"register_id": reg, "read_date": start, "read_kwh": reading,
                       "read_type": opening_type} for reg in registers]
        for reg in registers:
            reads += [{"register_id": reg, "read_date": start, "read_kwh": reading,
                       "read_type": "carried_forward"},
                      {"register_id": reg, "read_date": end, "read_kwh": reading + kwh_per_month,
                       "read_type": read_type}]
        reading += kwh_per_month
        periods.append({
            "commodity": fuel, "period_start": start, "period_end": end,
            "days_in_period": (runner._d(end) - runner._d(start)).days + 1,
            "mpan": VALID_MPAN if fuel == "electricity" else None, "mprn": "2" if fuel == "gas" else None,
            "meter_serial": "M" + cid, "standing_charge_gbp_per_day": sc, "reads": reads,
            "volume_basis": "reads", "consumption_kwh": kwh_per_month * len(registers),
            "unit_rate_p_per_kwh": rate, "vat_rate": 0.05, "document_type": "bill",
            "non_commodity_rate_gbp_per_mwh": 50.0 if fuel == "electricity" else 10.0,
            "contracted_terms": [{"tariff_effective_from": "{}-01-01".format(year),
                                  "tariff_effective_to": "{}-01-01".format(year + 1),
                                  "tariff_type": tariff, "unit_rate_p_per_kwh": rate}],
        })
    payments = [{"payment_date": s[:8] + "15", "payment_amount_gbp": 60.0, "payment_method": method}
                for s, _ in _months(year)]
    return {"customer_id": cid, "segment": "resi", "periods": periods, "payments": payments}


def _clean_book():
    book = {
        "E": _account("E", "electricity", rate=15.0),
        "G": _account("G", "gas", rate=3.0, kwh_per_month=900.0),
        "M": _account("M", "electricity", rate=15.0, registers=("1", "2")),
        "F": _account("F", "electricity", rate=12.0, tariff="fixed"),
        "FG": _account("FG", "gas", rate=3.0, tariff="fixed", kwh_per_month=900.0),
        # old enough for its kWh to have settled (14 months before the book's end)
        "OLD": _account("OLD", "electricity", rate=15.0, year=2018),
        "P": _account("P", "electricity", rate=15.0, method="prepayment"),
    }
    for p in book["P"]["periods"]:
        p["document_type"] = "prepayment_statement"
    book.update(_ebss_pair())
    return book


def _ebss_pair():
    """A household on supply through 2022 into 2023: electricity credited each month, gas nothing.
    Each credit is dated in the month after, so the row's overlapping windows hold two months."""
    elec = _account("EB", "electricity", rate=15.0, year=2022)
    gas = _account("GB", "gas", rate=3.0, kwh_per_month=900.0, year=2022)
    for acct in (elec, gas):
        more = _account(acct["customer_id"], acct["periods"][0]["commodity"],
                        rate=acct["periods"][0]["unit_rate_p_per_kwh"], year=2023,
                        start_read=acct["periods"][-1]["reads"][1]["read_kwh"],
                        kwh_per_month=900.0 if acct is gas else 250.0)
        acct["periods"] += more["periods"][:3]
        acct["payments"] += more["payments"][:3]
        acct["adjustments"] = []
    elec["adjustments"] = [{"adjustment_date": d, "adjustment_amount_gbp": a,
                            "adjustment_reason": "scheme_credit"}
                           for d, a in (("2022-11-05", 66.0), ("2022-12-05", 66.0), ("2023-01-05", 67.0),
                                        ("2023-02-05", 67.0), ("2023-03-05", 67.0), ("2023-04-05", 67.0))]
    return {"EB": elec, "GB": gas}


def _late_reader():
    """Read once in January, estimated after, then caught up 400 days on, far above its average."""
    acct = _account("L", "electricity", rate=15.0, read_type="E")
    acct["periods"][0]["reads"][-1]["read_type"] = "A"
    last = acct["periods"][-1]["reads"][1]
    acct["periods"].append(dict(
        acct["periods"][-1], period_start="2021-01-01", period_end="2021-02-10", days_in_period=41,
        contracted_terms=[], reads=[
            dict(last, read_date="2021-01-01", read_type="carried_forward"),
            dict(last, read_date="2021-02-10", read_type="A", read_kwh=last["read_kwh"] + 9000.0)]))
    return acct


def _labelled(acct, label="Anytime"):
    for p in acct["periods"]:
        for r in p["reads"]:
            r["register_label"] = label
    return acct


def _relabelled():
    """Register 1 is the total from January to June and Peak from July, its index carried straight
    across: the 67a893e749 shape. In March a second register is read on the closing date only."""
    acct = _labelled(_account("R", "electricity", rate=15.0))
    for p in acct["periods"][6:]:
        for r in p["reads"]:
            r["register_label"] = "Peak"
    march = acct["periods"][2]
    march["reads"].append(dict(march["reads"][1], register_id="2", register_label="Off-peak"))
    return acct


def _broken_book():
    book = _clean_book()
    e, g, m, f = (book[k]["periods"] for k in ("E", "G", "M", "F"))
    for p in e:
        p["contracted_terms"][0]["unit_rate_p_per_kwh"] = 19.0     # SVT elec above the cap
        p["standing_charge_gbp_per_day"] = 0.40                     # SC elec above
    e[2]["mprn"] = "9"                                              # FUEL: both supply points
    for p in g:
        p["contracted_terms"][0]["unit_rate_p_per_kwh"] = -1.0      # gas rate not positive
        p["standing_charge_gbp_per_day"] = 0.40                     # SC gas above
        p["reads"].append(dict(p["reads"][1], register_id="2"))     # gas meter, two registers
    for p in m:
        p["contracted_terms"][0]["unit_rate_p_per_kwh"] = 17.0      # multi-register above
    for p in f:
        p["contracted_terms"][0]["unit_rate_p_per_kwh"] = 4.0       # fixed below its floor (flag)
        p["standing_charge_gbp_per_day"] = -0.01                    # fixed SC negative
        for r in p["reads"]:
            if r["read_type"] == "A":
                r["read_type"] = "E"                                # read duty; settlement share
    f[5]["days_in_period"] = 200                                    # day count; over 184 days
    f[3]["reads"][1]["read_kwh"] = 0.0                              # negative consumption
    for p in e:
        for r in p["reads"]:
            r["read_kwh"] *= 10.0                                   # 30,000 kWh a year: flag
    m[6]["reads"][1]["read_kwh"] = 0.0                              # an actual read goes backwards
    f[7]["period_start"] = "2020-08-03"                             # a gap between bills
    for p in book["FG"]["periods"]:
        for r in p["reads"]:
            r["read_kwh"] *= 6.0                                    # 64,800 kWh gas: hard flag
    book["E"]["payments"] += [
        {"payment_date": "2020-03-20", "payment_amount_gbp": 500.0, "payment_method": "direct_debit"},
        {"payment_date": "2020-03-25", "payment_amount_gbp": None, "payment_method": "direct_debit"},
        {"payment_date": "2020-03-26", "payment_amount_gbp": 1.0, "payment_method": "direct_debit"},
        {"payment_date": "2020-05-20", "payment_amount_gbp": 9.0, "payment_method": "prepayment"},
        {"payment_date": "2020-06-20", "payment_amount_gbp": 9.0, "payment_method": "prepayment"},
    ]
    g[0]["reads"][0]["read_date"] = "2020-01-13"                    # typed opening read 12 days late
    for p in book["OLD"]["periods"][1:]:
        for r in p["reads"]:
            if r["read_type"] == "A":
                r["read_type"] = "E"                                # settled kWh not bounded by a read
    book["L"] = _late_reader()
    book["LOW"] = _account("LOW", "electricity", rate=3.0)         # SVT under the floor (flag);
    #                                                                 and under its own levies
    g[1]["consumption_kwh"] += 50.0                                 # billed more than was read
    e[0]["vat_rate"] = 0.20                                         # domestic at the standard rate
    book["EB"]["adjustments"].pop(2)                                # Dec 2022's credit never arrives
    book["GB"]["adjustments"] = [dict(book["EB"]["adjustments"][0])]  # a gas account credited
    for p in e:
        p["mpan"] = "1000000000116"                                 # check digit 6, not 0
    book["R"] = _relabelled()                                       # one register, two identities;
    #                                                                 a register set moving mid-period
    return book                                                     # E's prepayment months were
    #                                                                 sent credit bills


def _results(book, invariants=INVARIANTS):
    return {r["id"]: r for r in runner.run(invariants, book)}


def test_a_clean_book_reaches_every_evaluator_and_breaches_and_flags_nothing():
    results = _results(_clean_book())
    off = {i: (r["status"], r.get("breach_examples"), r.get("flag_examples"))
           for i, r in results.items() if r["status"] != "CLEAN"}
    assert not off, off


#: The invariants whose file severity is a flag on every side the broken book breaks. Every other
#: one must come back BREACHED, so a hard side that stopped firing cannot hide behind a flag.
FLAG_ONLY = {"INV_UNIT_RATE_SVT_ELEC_PRE_CAP", "INV_UNIT_RATE_FIXED", "INV_ANNUAL_USE_ELEC_ACCOUNT",
             "INV_ANNUAL_USE_GAS_ACCOUNT", "INV_READ_DUTY_ANNUAL", "INV_SETTLEMENT_ACTUAL_SHARE_ELEC",
             "INV_BILL_AT_LEAST_TWICE_YEARLY", "INV_OPENING_READ", "INV_DD_CADENCE",
             "INV_DD_STEP_CHANGE", "INV_BACK_BILLING_12M"}


def test_every_evaluator_reports_on_one_broken_book_at_the_files_severity():
    results = _results(_broken_book())
    got = {i: r["status"] for i, r in results.items()}
    want = {i: "FLAGGED" if i in FLAG_ONLY else "BREACHED" for i in got}
    assert got == want, {i: (got[i], want[i]) for i in got if got[i] != want[i]}


def test_the_cross_fuel_scale_reads_both_svt_invariants_rows():
    invs = [INVARIANTS[0], INVARIANTS[2], {"id": "INV_CROSS_FUEL_PRICE_SCALE"}]
    assert _results(_clean_book(), invs)["INV_CROSS_FUEL_PRICE_SCALE"]["status"] == "CLEAN"
    book = _clean_book()
    for p in book["G"]["periods"]:
        p["contracted_terms"][0]["unit_rate_p_per_kwh"] = 15.0      # gas priced like electricity
    assert _results(book, invs)["INV_CROSS_FUEL_PRICE_SCALE"]["status"] == "BREACHED"


def test_every_evaluator_is_exercised_here_or_named_with_why_not():
    covered = {i["id"] for i in INVARIANTS} | set(NOT_REACHED_BY_THE_FIXTURE)
    evaluated = {i for i, (fn, _needs) in runner.EVALUATORS.items() if fn is not None}
    assert evaluated <= covered, evaluated - covered


def test_an_unrun_invariant_is_never_reported_clean():
    book = _clean_book()
    for acct in book.values():
        for p in acct["periods"]:
            del p["vat_rate"]
    results = runner.run([
        {"id": "INV_UNIT_RATE_SVT_ELEC", "checkable": False, "gap": "no source"},
        {"id": "INV_VAT_RATE"},
        {"id": "INV_SOMETHING_NEW"},
        {"id": "INV_UNIT_RATE_SVT_ELEC", "rows": [_row(None, None)]},
    ], book)
    assert [r["status"] for r in results] == ["UNCHECKABLE", "NOT_IN_EXPORT", "NO_EVALUATOR", "UNREACHED"]
    assert results[0]["reason"] == "no source" and results[3]["unbounded"] > 0


def test_the_payment_method_picks_the_cap_column():
    row = _row(5.0, 18.0, upper_standard_credit=19.0, upper_prepayment=17.0)
    pick = runner._upper_for_methods
    assert (pick(row, {"direct_debit"}), pick(row, {"prepayment", "direct_debit"}),
            pick(row, {"standard_credit"}), pick(row, {"direct_debit", "standard_credit"}),
            pick(row, set())) == (18.0, 17.0, 19.0, 19.0, 19.0)


def test_every_id_in_the_committed_file_has_a_disposition():
    ids = {i["id"] for i in yaml.safe_load(runner.INVARIANTS_PATH.read_text())["invariants"]
           if i.get("checkable", True)}
    assert ids <= set(runner.EVALUATORS), ids - set(runner.EVALUATORS)


def test_the_committed_file_cites_a_source_or_a_gap_for_every_invariant():
    for inv in yaml.safe_load(runner.INVARIANTS_PATH.read_text())["invariants"]:
        assert inv.get("source") or inv.get("gap"), inv["id"]


def test_the_runner_imports_nothing_from_the_repository_but_the_raw_export():
    mods = set()
    for node in ast.walk(ast.parse(RUNNER.read_text())):
        if isinstance(node, ast.Import):
            mods |= {a.name for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            mods.add(node.module or "")
    repo = {m for m in mods if m.split(".")[0] in {"company", "saas", "simulation", "sim", "tools",
                                                   "background", "site"}}
    assert repo == {"company.billing.raw_account_export"}, repo


def test_gas_grades_each_payment_method_against_its_own_column_and_flags_under_the_floor():
    """The gas rows carry per-method columns and a commodity floor since 2026-10-27. Defects named:
    a gas evaluator still reading the DD column for a prepayment account, and a floor nobody reads."""
    inv = [{"id": "INV_UNIT_RATE_SVT_GAS", "tolerance": {"upper_relative": 0.005},
            "rows": [_row(2.0, 4.0, upper_standard_credit=4.2, upper_prepayment=3.9)]}]

    def verdict(**kw):
        result = runner.run(inv, {"G": _account("G", "gas", kwh_per_month=900.0, **kw)})[0]
        return result["breached"], result["flagged"]

    outcomes = {
        "dd_at_dd_cap": verdict(rate=4.0),
        "pp_at_dd_cap": verdict(rate=4.0, method="prepayment"),
        "sc_at_dd_cap": verdict(rate=4.0, method="standard_credit"),
        "under_floor": verdict(rate=1.5),
    }
    assert outcomes["dd_at_dd_cap"] == (0, 0)
    assert outcomes["pp_at_dd_cap"][0] > 0
    assert outcomes["sc_at_dd_cap"] == (0, 0)
    assert outcomes["under_floor"][0] == 0 and outcomes["under_floor"][1] > 0


def test_a_gas_fix_is_floored_on_the_gas_svt_row_of_the_window_it_was_struck_in():
    """Defect named: INV_UNIT_RATE_FIXED grading a gas fix positive-only when the commons carries
    a gas commodity floor (2026-10-27). A fix under that floor flags (lawful loss-leading, never a
    breach); a fix struck where no gas row covers it falls back to positive-only."""
    gas_svt = {"id": "INV_UNIT_RATE_SVT_GAS", "rows": [_row(2.0, 4.0)]}
    fixed = {"id": "INV_UNIT_RATE_FIXED", "rows": [_row(5.0, None)]}

    def verdict(rate, year=2020):
        acct = _account("G", "gas", rate=rate, tariff="fixed", kwh_per_month=900.0, year=year)
        r = next(r for r in runner.run([gas_svt, fixed], {"G": acct})
                 if r["id"] == "INV_UNIT_RATE_FIXED")
        return r["breached"], r["flagged"]

    under, over, uncovered = verdict(1.5), verdict(2.5), verdict(1.5, year=2021)
    assert under[1] and not over[1] and not uncovered[1], (under, over, uncovered)
    assert under[0] == over[0] == uncovered[0] == 0


def test_the_meter_class_is_the_terms_own_not_the_accounts():
    """SLC 28AD grades by tariff. Defect named: an account that changes from single-rate to two
    registers mid-life had its single-rate SVT spell graded against the multi-register cap (and
    dropped from the single-rate one), because the class was read off every register the account
    ever printed. Each term is graded by the registers its own periods print."""
    single, multi = _account("S", "electricity", rate=17.0), _account("S", "electricity", rate=17.0,
                                                                       registers=("1", "2"))
    acct = single
    for i in range(6, 12):                      # second half of the year: a two-register spell
        p = dict(multi["periods"][i])
        p["contracted_terms"] = [dict(p["contracted_terms"][0], tariff_effective_from="2020-07-01",
                                      tariff_effective_to="2021-01-01", unit_rate_p_per_kwh=17.0)]
        acct["periods"][i] = p
    for p in acct["periods"][:6]:
        p["contracted_terms"][0]["tariff_effective_to"] = "2020-07-01"
    inv = [{"id": "INV_UNIT_RATE_SVT_ELEC", "rows": [_row(5.0, 18.0)]},
           {"id": "INV_UNIT_RATE_SVT_ELEC_MULTI_REGISTER", "rows": [_row(None, 16.0)]}]
    res = {r["id"]: r for r in runner.run(inv, {"S": acct})}
    # the single-register spell is checked against the single-rate cap, the two-register one against
    # the multi-register cap: one term each, and only the multi-register one (17 > 16) breaches
    assert res["INV_UNIT_RATE_SVT_ELEC"]["checked"] == 1 and res["INV_UNIT_RATE_SVT_ELEC"]["breached"] == 0
    assert res["INV_UNIT_RATE_SVT_ELEC_MULTI_REGISTER"]["checked"] == 1
    assert res["INV_UNIT_RATE_SVT_ELEC_MULTI_REGISTER"]["breached"] == 1


def test_a_business_period_is_graded_by_its_de_minimis():
    """The VAT rule for business supply: 5% at or under the fuel's daily average, 20% above."""
    inv = [i for i in INVARIANTS if i["id"] == "INV_VAT_RATE"]

    def breached(kwh_per_month, rate):
        acct = _account("S", "electricity", rate=15.0, kwh_per_month=kwh_per_month)
        acct["segment"] = "SME"
        for p in acct["periods"]:
            p["vat_rate"] = rate
        return runner.run(inv, {"S": acct})[0]["breached"]

    assert (breached(500.0, 0.05), breached(500.0, 0.20),
            breached(3000.0, 0.20), breached(3000.0, 0.05)) == (0, 12, 0, 12)


def test_a_standing_charge_is_graded_to_the_penny_over_the_period_not_the_printed_day():
    """Catches the per-day tolerance read alone. The bill rounds days x rate to the penny and prints
    the shortest per-day rate that reproduces it, so a household charged exactly the cap can print
    up to 1p/days over it: all 2,237 SVT standing-charge breaches on the 871f674a2 book. Both legs:
    a printed rate under a penny over the period is clean, and one 2p over it still breaches, so a
    tolerance wide enough to pass everything fails here too."""
    inv = {"id": "INV_STANDING_CHARGE_SVT_ELEC", "rows": [_row(0.0, 0.2153)],
           "tolerance": {"upper_absolute_gbp_per_day": 0.0001, "upper_absolute_gbp_per_period": 0.01}}
    # 31 days at the cap is 6.6743, billed 6.67; but a printed 0.2154 sits 0.31p over it.
    rounded = runner.Account("R", _account("R", "electricity", rate=15.0, sc=0.2154))
    over = runner.Account("O", _account("O", "electricity", rate=15.0, sc=0.2153 + 0.02 / 28))
    per_day_only = dict(inv, tolerance={"upper_absolute_gbp_per_day": 0.0001})
    assert len(runner.ev_standing_charge_svt_elec(per_day_only, [rounded]).breaches) == 12, (
        "the per-day tolerance alone passes the rounded rate, so this control proves nothing")
    assert runner.ev_standing_charge_svt_elec(inv, [rounded]).breaches == []
    assert len(runner.ev_standing_charge_svt_elec(inv, [over]).breaches) == 12


def test_an_enforced_verdict_says_refused_only_when_it_refuses():
    """Catches the verdict line keyed to `enforce` alone: the 871f674a2 re-grade, 0 unexcepted and
    4 excepted, printed "the publish is refused" into the run report while the gate let it stand."""
    results = [{"id": "INV_X", "breached": 3}]
    exc = {"invariant": "INV_X", "scope": "s", "reason": "r", "filed": "2026-10-27", "retired_by": "f"}
    clear = runner.render_verdict(runner.gate(results, {"enforce": True, "exceptions": [exc]}))
    refused = runner.render_verdict(runner.gate(results, {"enforce": True, "exceptions": []}))
    assert "refused" not in clear.splitlines()[0] and "stands" in clear.splitlines()[0], clear
    assert "the publish is refused" in refused.splitlines()[0], refused


def _two_periods(n1, n2, *, term_change, label2="Anytime", carried=True, serial2=None):
    """Two months on one serial with n1 then n2 registers; the second month's term starts on its
    first day when `term_change`."""
    acct = _labelled(_account("T", "electricity", rate=15.0, registers=tuple(map(str, range(1, n1 + 1)))))
    acct["periods"] = acct["periods"][:2]
    second = _labelled(_account("T", "electricity", rate=15.0,
                                registers=tuple(map(str, range(1, n2 + 1)))), label2)["periods"][1]
    if not carried:
        for r in second["reads"]:
            r["read_kwh"] += 77.0
    if term_change:
        second["contracted_terms"] = [dict(second["contracted_terms"][0], tariff_type="fixed",
                                           tariff_effective_from=second["period_start"])]
    if serial2:
        second["meter_serial"] = serial2
    acct["periods"][1] = second
    return {"T": acct}


def _one(inv_id, book):
    return _results(book, [{"id": inv_id}])[inv_id]


def test_every_leg_of_the_register_count_row_is_reachable():
    """MUTATION -- the blind INV_SERIAL_REGISTER_COUNT_STABLE row. Each leg is reached before any
    is asserted, so an evaluator that flags everything, or nothing, cannot pass."""
    legs = {
        "flag": _one("INV_SERIAL_REGISTER_COUNT_STABLE", _two_periods(1, 2, term_change=False)),
        "pass_at_term": _one("INV_SERIAL_REGISTER_COUNT_STABLE", _two_periods(1, 2, term_change=True)),
        "pass_at_exchange": _one("INV_SERIAL_REGISTER_COUNT_STABLE",
                                 _two_periods(1, 2, term_change=False, serial2="MNEW")),
        "steady": _one("INV_SERIAL_REGISTER_COUNT_STABLE", _two_periods(2, 2, term_change=False)),
    }
    assert {k: r["status"] for k, r in legs.items()} == {
        "flag": "FLAGGED", "pass_at_term": "CLEAN", "pass_at_exchange": "CLEAN", "steady": "CLEAN"}
    assert legs["pass_at_term"]["book"]["count_changes_at_a_tariff_change"] == 1
    assert legs["steady"]["book"]["count_changes_at_a_tariff_change"] == 0


def test_every_leg_of_the_one_label_row_is_reachable():
    """MUTATION -- the blind INV_REGISTER_ID_ONE_LABEL row: a total relabelled as a band with its
    index carried is one register under two identities (the 39 of the 67a893e749 book); the same
    relabel with a fresh index at a tariff change is a lawful reconfiguration; with neither, a flag."""
    legs = {
        "one_series": _one("INV_REGISTER_ID_ONE_LABEL",
                           _two_periods(1, 1, term_change=True, label2="Peak")),
        "reconfigured": _one("INV_REGISTER_ID_ONE_LABEL",
                             _two_periods(1, 1, term_change=True, label2="Peak", carried=False)),
        "unexplained": _one("INV_REGISTER_ID_ONE_LABEL",
                            _two_periods(1, 1, term_change=False, label2="Peak", carried=False)),
        "steady": _one("INV_REGISTER_ID_ONE_LABEL", _two_periods(1, 1, term_change=False)),
    }
    assert {k: r["status"] for k, r in legs.items()} == {
        "one_series": "BREACHED", "reconfigured": "CLEAN", "unexplained": "FLAGGED", "steady": "CLEAN"}


def test_a_held_month_the_next_bill_takes_up_closes_the_gap_and_an_untaken_one_does_not():
    """MUTATION -- INV_PERIODS_CONTIGUOUS against a pre-bill hold. A month the gate held is billed
    by the catch-up at the next actual read, which names it (`held_periods_reconciled`); the same
    gap with nothing naming it is still a breach, and a name that misses the gap does not close it."""
    def held(named):
        acct = _account("H", "electricity", rate=15.0)
        acct["periods"] = [p for p in acct["periods"] if p["period_start"][5:7] not in ("03", "04")]
        if named is not None:
            acct["periods"][2]["held_periods_reconciled"] = named
        return {"H": acct}
    march_april = [{"period_start": "2020-03-01", "period_end": "2020-03-31"},
                   {"period_start": "2020-04-01", "period_end": "2020-04-30"}]
    legs = {
        "taken_up": _one("INV_PERIODS_CONTIGUOUS", held(march_april)),
        "unnamed": _one("INV_PERIODS_CONTIGUOUS", held(None)),
        "half_named": _one("INV_PERIODS_CONTIGUOUS", held(march_april[:1])),
    }
    assert {k: r["status"] for k, r in legs.items()} == {
        "taken_up": "CLEAN", "unnamed": "BREACHED", "half_named": "BREACHED"}


def test_every_leg_of_the_ebss_row_is_reachable():
    """A credit short, a credit doubled, a gas credit and a prepayment month each grade apart."""
    inv = [{"id": "INV_EBSS_CREDIT_EACH_MONTH_OCT22_MAR23"}]
    book = _ebss_pair()
    clean = _results(book, inv)["INV_EBSS_CREDIT_EACH_MONTH_OCT22_MAR23"]
    assert (clean["status"], clean["checked"]) == ("CLEAN", 12), clean
    book["EB"]["adjustments"][0]["adjustment_amount_gbp"] = 40.0         # Oct short
    book["EB"]["adjustments"].append(dict(book["EB"]["adjustments"][3]))  # Jan doubled
    book["GB"]["adjustments"] = [dict(book["EB"]["adjustments"][1])]      # gas credited
    sides = sorted((b["where"].split()[1], b["side"])
                   for b in runner.ev_ebss_credit(None, [runner.Account(k, v) for k, v in book.items()]).breaches)
    assert sides == [("electricity", "above"), ("electricity", "below"), ("gas", "above")], sides
    book = _ebss_pair()
    book["EB"]["payments"] = [dict(p, payment_method="prepayment") for p in book["EB"]["payments"]]
    pp = _results(book, inv)["INV_EBSS_CREDIT_EACH_MONTH_OCT22_MAR23"]
    assert (pp["checked"], pp["unbounded"]) == (6, 6), pp                # the row's own GAP
    book = _ebss_pair()                                                  # joined 12 Nov 2022:
    book["EB"]["periods"] = [p for p in book["EB"]["periods"] if p["period_start"] >= "2022-11-01"]
    book["EB"]["periods"][0]["period_start"] = "2022-11-12"              # November is not owed
    joiner = runner.ev_ebss_credit(None, [runner.Account("EB", book["EB"])])
    assert [b["side"] for b in joiner.breaches] == ["above"], joiner.breaches  # so its £66 is extra


def test_every_leg_of_the_mpan_row_is_reachable():
    def grade(core):
        acct = _account("X", "electricity", rate=15.0)
        for p in acct["periods"]:
            p["mpan"] = core
        return [b["side"] for b in runner.ev_mpan_core_format(None, [runner.Account("X", acct)]).breaches]
    assert grade(VALID_MPAN) == []
    assert grade("19494047720") == ["format"]                            # O31: eleven digits
    assert grade("0900000000010") == ["format"]                          # no distributor 09
    assert grade("2400000000013") == []                                  # an IDNO, 24 upward
    assert grade("1000000000116") == ["check digit"]
    assert runner.mpan_check_digit("100000000011") == 0


def test_an_electricity_account_takes_its_households_heating_band_through_the_billing_account():
    """The heating-class proxy ("also holds gas") read through `billing_account_id`, both legs: a
    household holding gas flags above the gas-heated p99, one holding none only above the higher
    p99, and an export without the id keeps the all-domestic band."""
    inv = {"id": "INV_ANNUAL_USE_ELEC_ACCOUNT", "lower": 0.0, "upper": 201480, "flag_bands": [
        {"class": "all domestic", "flag_lower": 500, "flag_upper_p99": 14300},
        {"class": "gas-heated (proxy)", "flag_upper_p99": 12200},
        {"class": "gas not main heating fuel (proxy)", "flag_upper_p99": 18200}]}

    def flags(kwh_year, *, holds_gas, with_id=True):
        e = _account("E", "electricity", rate=15.0, kwh_per_month=kwh_year / 12)
        g = _account("G", "gas", rate=3.0, kwh_per_month=900.0)
        if with_id:
            e["billing_account_id"] = "H1"
            g["billing_account_id"] = "H1" if holds_gas else "H2"
        book = [runner.Account(c, r) for c, r in {"E": e, "G": g}.items()]
        return len(runner.ev_annual_use_elec(inv, book).flags)

    assert flags(13000, holds_gas=True) and not flags(13000, holds_gas=False)
    assert flags(16000, holds_gas=True) and not flags(16000, holds_gas=False)
    assert not flags(13000, holds_gas=True, with_id=False) and flags(16000, holds_gas=False, with_id=False)
    assert flags(400, holds_gas=True) and flags(400, holds_gas=False)


LIMITATION = "limitation_act_1980_s5_six_years_from_due_and_from_the_last_payment"


def _bills(acct, *, unpaid=()):
    """Each period due 14 days after it ends and collected that day, except the months in `unpaid`."""
    out = []
    for p in acct["periods"]:
        due = (runner._d(p["period_end"]) + runner.timedelta(days=14)).isoformat()
        out.append({"due_date": due, "settled_date": None if p["period_start"][:7] in unpaid else due})
    return out


def _journey(*steps, exit="cured"):
    return {"journey_exit": exit, "events": [dict({"event": k, "event_date": d}, **(
        {"event_rule": LIMITATION} if k == "write_off" else {})) for k, d in steps]}


def _household(*, journeys=(), unpaid=(), offers=(), tariff="svt", year=2020, payments=True):
    acct = _account("H", "electricity", rate=15.0, tariff=tariff, year=year)
    acct["billing_account_id"] = "H"
    acct["events"] = {"bills": _bills(acct, unpaid=unpaid), "collections_journeys": list(journeys),
                      "renewal_offers": [{"offer_date": d, "commodity": "electricity"} for d in offers]}
    if not payments:
        acct["payments"] = []
    return [runner.Account("H", acct)]


def test_every_leg_of_the_renewal_notice_row_is_reachable():
    """The fix ends on 1 Jan 2021 (exclusive). An offer 47 days before is inside 42-49; one on the
    day (O6) is above; one 60 days before is below; none at all is missing, as no notice is kept."""
    inv = {"lower": -49, "upper": -42}

    def grade(*offers, tariff="fixed"):
        t = runner.ev_renewal_notice(inv, _household(offers=offers, tariff=tariff))
        return t.checked, [b["side"] for b in t.breaches]
    assert grade("2020-11-15") == (1, [])
    assert grade("2021-01-01") == (1, ["above"])
    assert grade("2020-11-02") == (1, ["below"])
    assert grade() == (1, ["missing"])
    assert grade(tariff="svt") == (0, [])                               # a default tariff has no end


def _with_statements(book, *dates, fixed_term_end=None, cut_to=None, segment="resi"):
    """The same household on a book whose run sends the SLC 22C statement (`renewal_notices`)."""
    acct = book[0]
    acct.notices = [{"notice_date": d, "fixed_term_end": fixed_term_end or "2021-01-01"} for d in dates]
    acct.segment = segment
    for p in acct.periods:
        for t in p["contracted_terms"]:
            if fixed_term_end:
                t["fixed_term_end"] = fixed_term_end
            if cut_to:
                t["tariff_effective_to"] = cut_to
    if cut_to:
        acct.periods[:] = [p for p in acct.periods if p["period_start"] < cut_to]
        acct.end = runner._d(acct.periods[-1]["period_end"])
    return book


def test_the_statement_is_graded_where_the_book_carries_it_and_the_offer_is_not():
    """DEFECT: the evaluator still grades the offer on a book that records statements, so an offer
    on the day the fix ends (O6) breaches a term whose statement went out on day 42; or it grades
    a statement outside 42-49 as clean. The fix ends 1 Jan 2021 (exclusive)."""
    inv = {"lower": -49, "upper": -42}

    def grade(*dates, offers=("2021-01-01",), **kw):
        t = runner.ev_renewal_notice(inv, _with_statements(_household(offers=offers, tariff="fixed"),
                                                           *dates, **kw))
        return t.checked, [b["side"] for b in t.breaches]
    assert grade("2020-11-20") == (1, [])                               # day 42, the run's choice
    assert grade("2020-11-13") == (1, [])                               # day 49
    assert grade("2020-11-21") == (1, ["above"])                        # day 41: late
    assert grade("2020-11-12") == (1, ["below"])                        # day 50: early
    assert grade() == (1, ["missing"])                                  # none sent, offer ignored


def test_a_statement_is_owed_only_where_the_account_is_supplied_on_its_last_day():
    """The partition first: owed and not owed must both be reachable. A fix to 1 Jan 2021 cut by a
    move on 1 Oct 2020 was gone before 20 Nov and is owed none; one cut on 1 Dec was supplied on 20
    Nov and is owed one, graded against the contract's end, not the move. A business account is
    outside 22C."""
    inv = {"lower": -49, "upper": -42}

    def grade(*dates, **kw):
        t = runner.ev_renewal_notice(inv, _with_statements(_household(tariff="fixed"), *dates,
                                                           fixed_term_end="2021-01-01", **kw))
        return t.checked, [b["side"] for b in t.breaches]
    assert grade(cut_to="2020-10-01") == (0, [])
    assert grade(cut_to="2020-12-01") == (1, ["missing"])
    assert grade("2020-11-20", cut_to="2020-12-01") == (1, [])
    assert grade(segment="sme") == (0, [])


def test_every_leg_of_the_collections_order_row_is_reachable():
    def grade(*steps):
        return [b["side"] for b in runner.ev_collections_ordered(None, _household(
            journeys=[_journey(*steps)])).breaches]
    ordered = (("missed_payment", "2020-03-17"), ("reminder", "2020-03-20"),
               ("repayment_plan_offer", "2020-04-01"), ("cured", "2020-04-10"))
    assert grade(*ordered) == []
    assert grade(*ordered[1:]) == ["no opening"]
    assert grade(("reminder", "2020-03-10"), *ordered) == ["before opening"]
    assert grade(ordered[0], ("repayment_plan_offer", "2020-03-18"), ordered[1]) == ["plan before reminder"]


def test_an_open_debt_stage_needs_a_bill_unpaid_past_its_due_date():
    """O18's class: a journey opened when every bill due by then had been collected."""
    journey = [_journey(("missed_payment", "2020-03-17"), ("cured", "2020-04-10"))]
    feb_unpaid = runner.ev_overdue_within_balance(None, _household(journeys=journey, unpaid={"2020-02"}))
    all_paid = runner.ev_overdue_within_balance(None, _household(journeys=journey))
    assert (feb_unpaid.checked, len(feb_unpaid.breaches)) == (1, 0)
    assert [b["side"] for b in all_paid.breaches] == ["nothing overdue"]


def test_every_leg_of_the_statute_bar_row_is_reachable():
    """2010's December bill (due 14 Jan 2011) is never collected. Written off on 1 Jun 2017 it is
    barred; on 1 Dec 2016 it is not yet six years old; and a payment after the bar restarts it."""
    def grade(when, *, payments=False):
        h = _household(journeys=[_journey(("missed_payment", "2011-01-15"), ("write_off", when),
                                          exit="write_off")],
                       unpaid={"2010-12"}, year=2010, payments=payments)
        if payments:
            h[0].payments.append({"payment_date": "2012-01-10", "payment_amount_gbp": 5.0,
                                  "payment_method": "standard_credit"})
        t = runner.ev_statute_barred_write_off(None, h)
        return t.checked, [b["side"] for b in t.breaches]
    assert grade("2017-06-01") == (1, [])
    assert grade("2016-12-01") == (1, ["no bill old enough"])
    assert grade("2017-06-01", payments=True) == (1, ["payment after the bar"])


# ── the twins graded on what the page prints (second cold read, N1) ─────────────────────────────

def _printed_bills(acct, credit=True):
    """One page bill per period, each showing its month's EBSS credit where one is owed."""
    owed = {m.isoformat()[:7]: amt for m, amt in runner.EBSS_CREDIT_GBP}
    return [{"period_start": p["period_start"], "period_end": p["period_end"],
             "scheme_credit_gbp": owed.get(p["period_start"][:7]) if credit else None}
            for p in acct["periods"]]


def test_every_leg_of_the_ebss_bill_row_is_reachable():
    """A bill short of its credit, a month no bill covers and a credited gas bill each grade apart,
    and a book read without its pages is never clean."""
    inv = [{"id": "INV_EBSS_CREDIT_ON_THE_BILL"}]
    book = _ebss_pair()
    assert _results(book, inv)["INV_EBSS_CREDIT_ON_THE_BILL"]["status"] == "NOT_IN_EXPORT"
    book["EB"]["printed"] = {"invoices": _printed_bills(book["EB"])}
    book["GB"]["printed"] = {"invoices": _printed_bills(book["GB"], credit=False)}
    clean = _results(book, inv)["INV_EBSS_CREDIT_ON_THE_BILL"]
    assert (clean["status"], clean["checked"]) == ("CLEAN", 12), clean
    bills = book["EB"]["printed"]["invoices"]
    next(b for b in bills if b["period_start"] == "2022-12-01")["scheme_credit_gbp"] = None  # Dec not shown
    bills.remove(next(b for b in bills if b["period_start"] == "2023-02-01"))                # Feb: no bill
    next(b for b in book["GB"]["printed"]["invoices"]
         if b["period_start"] == "2022-10-01")["scheme_credit_gbp"] = 66.0                   # gas credited
    sides = sorted((b["where"].split()[1], b["side"]) for b in runner.ev_ebss_credit_on_the_bill(
        None, [runner.Account(k, v) for k, v in book.items()]).breaches)
    assert sides == [("electricity", "below"), ("electricity", "missing"), ("gas", "above")], sides
    book = _ebss_pair()                                                  # one account has no page
    book["EB"]["printed"] = {"invoices": _printed_bills(book["EB"])}
    one = runner.ev_ebss_credit_on_the_bill(None, [runner.Account(k, v) for k, v in book.items()])
    assert (one.checked, one.unbounded, one.breaches) == (6, 6, []), one.__dict__


def _page(cid, entries, steps=()):
    return {"customer_id": cid, "billing_account_id": "BA", "segment": "resi", "periods": [],
            "payments": [], "printed": {"page_ledger": [{"date": d, "running_balance_gbp": b}
                                                        for d, b in entries],
                                        "page_steps": list(steps)}}


def _step(on, amount, kind="missed_payment"):
    return {"date": on, "event_type": "collections_" + kind, "amount_gbp": amount}


def test_every_leg_of_the_page_overdue_row_is_reachable():
    """Overdue within the household's balance across both fuel pages, graded once per step; above
    it and below nothing each breach; a cure and a write-off print no overdue figure."""
    def grade(*steps, gas_steps=()):
        book = {"E": _page("E", [("2020-03-01", 40.0), ("2020-03-20", 0.0)], steps),
                "Eg": _page("Eg", [("2020-03-02", 30.0)], gas_steps)}
        r = _results(book, [{"id": "INV_OVERDUE_WITHIN_PAGE_BALANCE"}])["INV_OVERDUE_WITHIN_PAGE_BALANCE"]
        return r["status"], r["checked"], sorted(b["side"] for b in r["breach_examples"])
    within = _step("2020-03-17", 70.0)                                   # 40 + 30, both fuels
    assert grade(within, gas_steps=[within]) == ("CLEAN", 1, [])         # one step, two pages
    assert grade(_step("2020-03-17", 70.02)) == ("BREACHED", 1, ["above"])
    assert grade(_step("2020-03-25", 30.0), _step("2020-03-26", -1.0, "reminder")) == (
        "BREACHED", 2, ["below"])                                        # E paid off by the 20th
    assert grade(_step("2020-02-20", 5.0)) == ("BREACHED", 1, ["above"])  # nothing owed yet
    assert grade(_step("2020-03-25", 0, "cured"), _step("2020-03-26", 99.0, "write_off"))[1] == 0
    no_page = runner.run([{"id": "INV_OVERDUE_WITHIN_PAGE_BALANCE"}], _ebss_pair())
    assert no_page[0]["status"] == "NOT_IN_EXPORT", no_page


def test_the_exports_carried_forward_read_is_never_graded_as_the_opening_read():
    """Today's export opens every first period on a `carried_forward` read dated period_start, with
    nothing to carry it from. The row graded that read and was CLEAN on 1,293 of 1,293 accounts
    (e6de8acf7). It is a record of no read, so the row says the read is not in the record."""
    book = {"E": _account("E", "electricity", rate=15.0, opening_type=None),
            "G": _account("G", "gas", rate=3.0, kwh_per_month=900.0, opening_type=None)}
    opening = [next(i for i in INVARIANTS if i["id"] == "INV_OPENING_READ")]
    row = _results(book, opening)["INV_OPENING_READ"]
    assert row["status"] == "FLAGGED" and row["flagged"] == row["checked"] == 2, row
    assert all(f["side"].startswith("not in the record") for f in row["flag_examples"])
    # The first CLOSING read is not an opening read either, however early it falls.
    assert row["flag_examples"][0]["value"] is None
    # And the row can be CLEAN: a typed read at supply start is graded.
    typed = {"E": _account("E", "electricity", rate=15.0)}
    assert _results(typed, opening)["INV_OPENING_READ"]["status"] == "CLEAN"


def test_a_catch_up_is_expected_at_its_inclusive_day_count():
    """The prior daily average divides by inclusive days, so the catch-up's days are inclusive too:
    41 days at Jan's 250/31 is 330.6 kWh. 326 kWh is within it; an exclusive count (322.6) flagged it."""
    acct = _late_reader()
    close = acct["periods"][-1]["reads"][-1]
    close["read_kwh"] = acct["periods"][-1]["reads"][0]["read_kwh"] + 326.0
    acct["periods"][-1]["consumption_kwh"] = 326.0
    row = _results({"L": acct}, [{"id": "INV_BACK_BILLING_12M"}])["INV_BACK_BILLING_12M"]
    assert row["status"] == "CLEAN", row["flag_examples"]
    close["read_kwh"] += 6.0                                        # 332 kWh: above 330.6
    row = _results({"L": acct}, [{"id": "INV_BACK_BILLING_12M"}])["INV_BACK_BILLING_12M"]
    assert row["status"] == "FLAGGED", row


def test_the_book_median_classes_an_account_year_by_its_own_registers():
    """A household single-rate in 2020 and two-rate from 2021 is single-rate in 2020. The pooled
    life-time set classed its 2020 as multi-register, so the single-rate row saw none of them."""
    book = {}
    for i in range(10):
        acct = _account("H{}".format(i), "electricity", rate=15.0)
        later = _account("H{}".format(i), "electricity", rate=15.0, year=2021, registers=("1", "2"),
                         start_read=4000.0, opening_type=None)
        acct["periods"] += later["periods"]
        book[acct["customer_id"]] = acct
    inv = {"id": "INV_ANNUAL_USE_BOOK_MEDIAN", "rows": [
        {"from": "2020-01-01", "to": "2020-12-31", "class": "electricity single-rate",
         "lower": 1000, "upper": 2000}]}
    row = _results(book, [inv])["INV_ANNUAL_USE_BOOK_MEDIAN"]
    # Ten single-rate 2020s at 3,000 kWh, above the row's 2,000: graded, and breached.
    assert row["checked"] == 1 and row["status"] == "BREACHED", row


# ── the second cold read's six rows (2026-10-28): each can pass, and each side can fire ──────────

def _printed_account(cid, fuel, printed):
    return {"customer_id": cid, "segment": "resi", "payments": [], "printed": printed,
            "periods": [{"period_start": "2020-01-01", "period_end": "2020-01-31", "commodity": fuel}]}


def _grade_one(inv_id, *accounts, inv=None):
    book = {a["customer_id"]: a for a in accounts}
    r = runner.run([dict(inv or {}, id=inv_id)], book)[0]
    return r["status"], sorted(b["side"] for b in r.get("breach_examples") or ()), r.get("flagged")


def _bill(start, end, kwh=0.0, read="A", close=None, amount=0.0, vat=0.0, **kw):
    return dict(period_start=start, period_end=end, consumption_kwh=kwh, read_type=read,
                closing_read_kwh=close, amount_gbp=amount, vat_gbp=vat, meter_serial="M1", **kw)


def test_every_leg_of_the_revenue_row_is_reachable():
    """Bills before VAT within 1% of the page's revenue pass. Short of it breaches, unless the
    account carries a write-off, which flags, or a catch-up's SLC 21BA bar (W) covers it."""
    def acct(billed, written_off=0.0):
        return _printed_account("R", "electricity", {
            "lifetime_revenue_gbp": 100.0, "page_totals": {"total_written_off_gross_gbp": written_off},
            "invoices": [_bill("2020-01-01", "2020-01-31", amount=billed * 1.05, vat=billed * 0.05)]})
    i = "INV_BILLED_EX_VAT_RECONCILES_TO_REVENUE"
    assert _grade_one(i, acct(100.0))[:2] == ("CLEAN", [])
    assert _grade_one(i, acct(80.0))[:2] == ("BREACHED", ["below"])
    assert _grade_one(i, acct(120.0))[:2] == ("BREACHED", ["above"])
    assert _grade_one(i, acct(80.0, written_off=20.0))[0] == "FLAGGED"
    # W: a catch-up SLC 21BA capped. The page prints the bar gross on the bill; 21.00 gross at the
    # catch-up's 5% is 20 before VAT, so bills of 80 reconcile to revenue of 100. The ledger's
    # write-off total never holds a bar, so without W this breached (OCC-cc0c78690877g, f7e17b1316).
    capped = _printed_account("R", "gas", {
        "lifetime_revenue_gbp": 100.0, "page_totals": {"total_written_off_gross_gbp": 0.0},
        "invoices": [_bill("2020-01-01", "2020-01-31", amount=84.0, vat=4.0, catchup_written_off_gbp=21.0,
                           catchup_adjustment_gbp=10.0, catchup_vat_gbp=0.5)]})
    assert _grade_one(i, capped)[:2] == ("CLEAN", [])
    # ...and W is before VAT: the same bar read gross would hide a shortfall of 1 that is real.
    short = _printed_account("R", "gas", {
        "lifetime_revenue_gbp": 100.0, "page_totals": {"total_written_off_gross_gbp": 0.0},
        "invoices": [_bill("2020-01-01", "2020-01-31", amount=81.9, vat=3.9, catchup_written_off_gbp=21.0,
                           catchup_adjustment_gbp=10.0, catchup_vat_gbp=0.5)]})
    assert _grade_one(i, short)[:2] == ("BREACHED", ["below"])
    # E: the Energy Price Guarantee support the government paid is revenue the household was not
    # billed, so bills of 60 with 40 of support reconcile to revenue of 100 (residual R2, 2026-10-28).
    crisis = _printed_account("R", "electricity", {
        "lifetime_revenue_gbp": 100.0, "page_totals": {"total_written_off_gross_gbp": 0.0},
        "invoices": [_bill("2023-01-01", "2023-01-31", amount=63.0, vat=3.0, epg_support_gbp=40.0)]})
    assert _grade_one(i, crisis)[:2] == ("CLEAN", [])


def test_a_shortfall_in_an_open_estimated_run_flags_and_a_closed_one_still_breaches():
    """U bounds an estimated run by its own size, which nothing establishes (K2: billed differs from
    consumed "until the next actual read", no magnitude). On an account still supplied at the
    record's end, a shortfall inside that unread run is a flag (PROS-2025-0095g, f7e17b1316: a 1-7
    Jun estimate 178% short). A final bill closes the run, and an actual last bill leaves no run, so
    both still breach. One control over the partition: the flag, the closed breach and the read
    breach are all reachable from the same shortfall."""
    def acct(last_read, final_bills=()):
        return _printed_account("P", "gas", {
            "lifetime_revenue_gbp": 100.0, "page_totals": {"total_written_off_gross_gbp": 0.0},
            "final_bills": list(final_bills),
            "invoices": [_bill("2020-01-01", "2020-01-31", amount=73.5, vat=3.5),
                         _bill("2020-02-01", "2020-02-07", read=last_read, amount=10.5, vat=0.5)]})
    i = "INV_BILLED_EX_VAT_RECONCILES_TO_REVENUE"
    graded = {"open": _grade_one(i, acct("E")), "closed": _grade_one(i, acct("E", ["2020-02-07"])),
              "read": _grade_one(i, acct("A"))}
    assert graded == {"open": ("FLAGGED", [], 1), "closed": ("BREACHED", ["below"], 0),
                      "read": ("BREACHED", ["below"], 0)}


def test_every_leg_of_the_payment_record_row_is_reachable():
    """Paid plus missed equal to the bills due passes. A counter of rows, or a missed direct debit
    with no return, breaches."""
    def acct(**rec):
        bills = [_bill("2020-0%d-01" % m, "2020-0%d-28" % m, invoice_number=m, due_date="2020-0%d-15" % (m + 1))
                 for m in (1, 2, 3)]
        return _printed_account("P", "electricity", {
            "invoices": bills, "payment_record": rec, "page_totals": {"as_of_date": "2020-12-31"},
            "page_ledger": [{"invoice_number": m, "method": "direct_debit"} for m in (1, 2, 3)]})
    i = "INV_PAYMENT_RECORD_RECONCILES_TO_COLLECTIONS_DUE"
    assert _grade_one(i, acct(payments=2, missed=1, returned=1, missed_dd=1))[:2] == ("CLEAN", [])
    assert _grade_one(i, acct(payments=3, missed=4, returned=0))[:2] == ("BREACHED", ["paid + missed != due"])
    assert _grade_one(i, acct(payments=2, missed=1, returned=10))[:2] == (
        "BREACHED", ["returns over three per DD collection"])
    assert _grade_one(i, acct(payments=2, missed=1, returned=0, missed_dd=1))[:2] == (
        "BREACHED", ["missed DD without a return"])


def test_a_direct_debit_due_on_a_weekend_is_due_from_the_day_after_the_next_bacs_day():
    """The defect: on the 4456eac706 book (as of Mon 23 Jun 2025) the row counted DDs due Sat 21 and
    Sun 22 Jun as due, and the page, which rolls them to Monday, did not: 99 breaches, all this case.
    One bill due Sat 18 Apr 2020. By DD it is not yet due on Monday 20th and is due on Tuesday 21st.
    Paid by standard credit it is due on Monday already. All three sides are reachable."""
    def acct(method, as_of, payments):
        return _printed_account("P", "electricity", {
            "invoices": [_bill("2020-03-01", "2020-03-31", invoice_number=1, due_date="2020-04-18")],
            "payment_record": {"payments": payments, "missed": 0, "returned": 0},
            "page_totals": {"as_of_date": as_of},
            "page_ledger": [{"invoice_number": 1, "method": method}]})
    i = "INV_PAYMENT_RECORD_RECONCILES_TO_COLLECTIONS_DUE"
    assert _grade_one(i, acct("direct_debit", "2020-04-20", 0))[0] == "UNREACHED"
    assert _grade_one(i, acct("direct_debit", "2020-04-20", 1))[0] == "UNREACHED"
    assert _grade_one(i, acct("direct_debit", "2020-04-21", 1))[:2] == ("CLEAN", [])
    assert _grade_one(i, acct("direct_debit", "2020-04-21", 0))[:2] == ("BREACHED", ["paid + missed != due"])
    assert _grade_one(i, acct("standard_credit", "2020-04-20", 1))[:2] == ("CLEAN", [])


def test_every_leg_of_the_carbon_and_usage_row_is_reachable():
    def acct(kwh, months):
        return _printed_account("C", "gas", {
            "carbon_years": {2020: {"kwh": kwh, "months_billed": months}},
            "usage_monthly": [{"month": "2020-01", "kwh": 600.0}, {"month": "2020-02", "kwh": 600.0}]})
    i = "INV_CARBON_PANEL_KWH_MATCHES_USAGE_PANEL"
    assert _grade_one(i, acct(1205.0, 2))[:2] == ("CLEAN", [])
    assert _grade_one(i, acct(1000.0, 2))[:2] == ("BREACHED", ["below"])
    assert _grade_one(i, acct(1205.0, 3))[:2] == ("BREACHED", ["months"])


def test_leg_three_of_the_carbon_row_breaches_a_part_year_that_prints_a_figure():
    """A whole year printing its kg passes, and so does a part year printing none. A part year
    printing a kg breaches, whether the leg says `full_year` false or (a panel from before the
    field) only its months say so. The partition has a pass on each side and a breach on each."""
    def acct(year_leg):
        return _printed_account("C", "electricity", {"carbon_years": {2020: year_leg}})
    i = "INV_CARBON_PANEL_KWH_MATCHES_USAGE_PANEL"
    whole = {"kwh": 2700.0, "months_billed": 12, "full_year": True, "co2e_kg": 450.0}
    assert _grade_one(i, acct(whole))[:2] == ("CLEAN", [])
    assert _grade_one(i, acct(dict(whole, months_billed=4, full_year=False, co2e_kg=None)))[0] == "UNREACHED"
    assert _grade_one(i, acct(dict(whole, months_billed=4, full_year=False)))[:2] == (
        "BREACHED", ["part year prints a figure"])
    old_panel = {"kwh": 900.0, "months_billed": 4, "co2e_kg": 150.0}
    assert _grade_one(i, acct(old_panel))[:2] == ("BREACHED", ["part year prints a figure"])


def test_every_leg_of_the_smart_meter_row_is_reachable():
    """A Smart account's estimated share within its band passes; above it breaches; none at all
    flags; a traditional meter is not graded; the first bill is not counted."""
    def acct(reads, meter="Smart"):
        bills = [_bill("2020-%02d-01" % m, "2020-%02d-28" % m, read=r) for m, r in enumerate(reads, 1)]
        return _printed_account("S", "electricity", {"meter_type": meter, "invoices": bills})
    i, inv = "INV_SMART_METER_BILLED_ON_ITS_OWN_READS", {"lower": 0.01, "upper": {"electricity": 0.15}}
    assert _grade_one(i, acct("E" + "A" * 9 + "E"), inv=inv)[:2] == ("CLEAN", [])
    assert _grade_one(i, acct("AEEEAAAAAA"), inv=inv)[:2] == ("BREACHED", ["above"])
    assert _grade_one(i, acct("AAAAAAAAAA"), inv=inv)[0] == "FLAGGED"
    assert _grade_one(i, acct("EEEEEEEEEE", meter="Traditional"), inv=inv)[0] == "UNREACHED"


def test_a_smart_share_counts_only_bills_read_from_the_smart_meter():
    """An exchanged supply point prints Smart, but its bills before the exchange were read from the
    traditional meter. Defect this catches: the share read the header, so the 195 exchanged points of
    the a2e997fff2 book put their traditional estimates into 14 fuel-years' Smart share. Mutation,
    reds this: drop the per-bill type test in `ev_smart_billed_on_reads`."""
    reads, types = "EEEE" + "AAAAAAAE", ["traditional"] * 4 + ["smart"] * 8
    bills = [_bill("2020-%02d-01" % m, "2020-%02d-28" % m, read=r) for m, r in enumerate(reads, 1)]
    a = _printed_account("X", "electricity", {"meter_type": "Smart", "invoices": bills})
    a["periods"] = [{"period_start": b["period_start"], "period_end": b["period_end"], "commodity": "electricity",
                     "meter_type": t} for b, t in zip(bills, types)]
    inv = {"lower": 0.01, "upper": {"electricity": 0.15}}
    assert _grade_one("INV_SMART_METER_BILLED_ON_ITS_OWN_READS", a, inv=inv)[:2] == ("CLEAN", [])
    a["periods"] = [dict(p, meter_type="smart") for p in a["periods"]]
    assert _grade_one("INV_SMART_METER_BILLED_ON_ITS_OWN_READS", a, inv=inv)[:2] == ("BREACHED", ["above"])


def test_every_leg_of_the_dual_fuel_reads_together_row_is_reachable():
    """Cold read N30. Two Traditional legs read in the same periods pass; read in alternate
    periods breach above; read together every time flag below; a Smart leg, or a household with
    one fuel, is not graded. A control on the share must be able to say each of the three."""
    def home(e_reads, g_reads, g_meter="Traditional", fuels=("electricity", "gas")):
        def leg(cid, fuel, reads, meter):
            bills = [_bill("2020-%02d-01" % m, "2020-%02d-28" % m, read=r) for m, r in enumerate(reads, 1)]
            return _printed_account(cid, fuel, {"meter_type": meter, "household": "H",
                                                "commodity": fuel, "invoices": bills})
        legs = [leg("H", fuels[0], e_reads, "Traditional")]
        if len(fuels) > 1:
            legs.append(leg("Hg", fuels[1], g_reads, g_meter))
        return legs
    i, inv = "INV_DUAL_FUEL_TRADITIONAL_READS_TAKEN_TOGETHER", {"lower": 0.09, "upper": 0.5}
    together = "AEAEAEAEAEAA"
    # Both read in 5 periods, the electricity alone in 2: 2 of 7 (0.29) sits inside the band.
    assert _grade_one(i, *home(together, "AEAEAEAEAEEE"), inv=inv)[:2] == ("CLEAN", [])
    assert _grade_one(i, *home("AEAEAEAEAEAE", "EAEAEAEAEAEA"), inv=inv)[:2] == ("BREACHED", ["above"])
    assert _grade_one(i, *home(together * 20, together * 20), inv=inv)[0] == "FLAGGED"
    assert _grade_one(i, *home(together, "EAEAEAEAEAEA", g_meter="Smart"), inv=inv)[0] == "UNREACHED"
    assert _grade_one(i, *home(together, "", fuels=("electricity",)), inv=inv)[0] == "UNREACHED"


def test_every_leg_of_the_meter_type_row_is_reachable():
    """The panels agreeing passes (a dash, 'Not recorded' and a null are one state, and HH sits beside
    it); a panel contradicting the header breaches, and so does a missing type rendered as a value
    (omission is not neutrality); a header unlike the meter its reads were taken on breaches; a
    page printing no meter type is not graded. Leg 2 reads the bills' own `meter_type`: a header
    unlike the latest bill's breaches, and so does a type that changes between bills other than the
    one traditional -> smart exchange. The control: the partition has both a pass and a breach."""
    def acct(header, sample, cast=None, bills=None):
        pm = {"header": header, "sample": sample}
        if cast is not None:
            pm["cast"] = cast
        a = _printed_account("M", "electricity", {"meter_type": header, "panel_meters": pm})
        if bills is not None:
            a["periods"] = [{"period_start": "2020-%02d-01" % m, "period_end": "2020-%02d-28" % m,
                             "commodity": "electricity", "meter_type": t} for m, t in enumerate(bills, 1)]
        return a
    i = "INV_METER_TYPE_ONE_VALUE_PER_SUPPLY_POINT"
    assert _grade_one(i, acct("Smart", True, ["Yes", "Yes"], ["smart", "smart"]))[:2] == ("CLEAN", [])
    assert _grade_one(i, acct(None, None, None, [None]))[:2] == ("CLEAN", [])
    assert _grade_one(i, acct(None, None, ["Not recorded"]))[:2] == ("CLEAN", [])
    assert _grade_one(i, acct("HH", None, ["Not recorded"]))[:2] == ("CLEAN", [])
    assert _grade_one(i, acct("Traditional", True))[:2] == ("BREACHED", ["above"])
    assert _grade_one(i, acct("Smart", True, ["Yes", "No"]))[:2] == ("BREACHED", ["above"])
    assert _grade_one(i, acct(None, False))[:2] == ("BREACHED", ["above"])
    assert _grade_one(i, acct("HH", True))[:2] == ("BREACHED", ["above"])
    assert _grade_one(i, acct("Traditional", False, None, ["smart"]))[:2] == ("BREACHED", ["above"])
    # The exchange (41edb5fcd): one traditional -> smart change, dated by the first smart bill, passes.
    # A reversal, or a second change, has no exchange behind it and breaches. Partition control:
    # the same leg holds a pass and a breach.
    assert _grade_one(i, acct("Smart", True, None, ["traditional", "smart"]))[:2] == ("CLEAN", [])
    assert _grade_one(i, acct("Traditional", False, None, ["smart", "traditional"]))[:2] == (
        "BREACHED", ["above"])
    assert _grade_one(i, acct("Smart", True, None, ["traditional", "smart", "traditional", "smart"]))[:2] == (
        "BREACHED", ["above", "above"])
    assert _grade_one(i, acct("HH", None, None, ["traditional", "traditional"]))[:2] == ("CLEAN", [])
    assert _grade_one(i, _printed_account("M", "electricity", {"invoices": []}))[0] == "NOT_IN_EXPORT"
    # A book whose bills predate the field (every period None) skips leg 2. One typed bill anywhere
    # in the book and an untyped bill under a Smart header is a breach again.
    old_book = acct("Smart", True, None, [None, None])
    assert _grade_one(i, old_book)[:2] == ("CLEAN", [])
    typed = dict(acct("Smart", True, None, ["smart"]), customer_id="T")
    assert _grade_one(i, old_book, typed)[:2] == ("BREACHED", ["above"])


def test_where_the_record_dates_its_exchanges_an_undated_first_change_breaches_again():
    """A book whose bills carry `meter_exchanged_on` (the supplier's record of the visit, 7 Dec) must
    date its one traditional -> smart change inside that bill's window. Undated or out of window it
    breaches; in a book with no dates at all the first-smart-bill reading still stands. So the
    permission cannot pass a relabel that has no exchange behind it, once the record can say so.

    Mutation, run and reverted 2026-12-07: dropping the window test (`continue` whenever the book
    dates exchanges) reds the second and third asserts."""
    def acct(cid, exchanged=None):
        pm = {"header": "Smart"}
        a = dict(_printed_account(cid, "electricity", {"meter_type": "Smart", "panel_meters": pm}), customer_id=cid)
        a["periods"] = [{"period_start": "2020-%02d-01" % m, "period_end": "2020-%02d-28" % m,
                         "commodity": "electricity", "meter_type": t,
                         "meter_exchanged_on": exchanged if m >= 2 else None}
                        for m, t in enumerate(["traditional", "smart", "smart"], 1)]
        return a
    i = "INV_METER_TYPE_ONE_VALUE_PER_SUPPLY_POINT"
    dated = acct("D", "2020-02-10")
    assert _grade_one(i, dated)[:2] == ("CLEAN", [])
    assert _grade_one(i, dated, acct("U"))[:2] == ("BREACHED", ["above"])
    assert _grade_one(i, acct("O", "2020-03-10"))[:2] == ("BREACHED", ["above"])
    assert _grade_one(i, acct("U"))[:2] == ("CLEAN", [])


def test_every_leg_of_the_estimate_follows_the_reads_row_is_reachable():
    """On the reads rung (the supplier's reads span the declared switch from the supply start), an
    estimate at the rate the last reads show passes and three times it breaches; a single quote-rung
    bill is not graded."""
    def acct(est_kwh_per_day):
        bills = [_bill("2019-07-01", "2020-01-31", 2150.0, "A", close=2150.0),
                 _bill("2020-02-01", "2020-02-29", 290.0, "A", close=2440.0),
                 _bill("2020-03-01", "2020-03-31", est_kwh_per_day * 31, "E", days_in_period=31)]
        return _printed_account("E", "electricity", {"invoices": bills})
    i = "INV_ESTIMATE_FOLLOWS_THE_LATEST_ACTUAL_READS"
    assert _grade_one(i, acct(10.0))[:2] == ("CLEAN", [])
    assert _grade_one(i, acct(30.0))[:2] == ("BREACHED", ["above"])
    assert _grade_one(i, acct(1.0))[:2] == ("BREACHED", ["below"])
    one = _printed_account("E", "electricity", {"invoices": [
        _bill("2020-01-01", "2020-01-31", 310.0, "A", close=310.0),
        _bill("2020-02-01", "2020-02-29", 999.0, "E", days_in_period=29)]})
    assert _grade_one(i, one)[0] == "UNREACHED"


def test_the_estimate_row_grades_both_rungs_of_the_declared_policy():
    """The director's ruling of 2026-10-30: the row grades an estimate against the policy the
    supplier declares, not one method. Before its reads span the switch, a new account bills the
    quote's one figure spread by the shape, so a quote-rung bill off its meter's own figure breaches
    while one far from its short reads does not (the 179 E1 bills on the 209c3350ab book). Both
    rungs must be reachable on one book: a policy grade that sends every bill to one rung passes
    every test of that rung."""
    from company.billing.unread_month_estimate import MIN_ADVANCE_DAYS
    i = "INV_ESTIMATE_FOLLOWS_THE_LATEST_ACTUAL_READS"
    inv = next(r for r in runner.load_invariants() if r["id"] == i)
    assert inv["declared_policy"]["switch_days"] == MIN_ADVANCE_DAYS

    def quote(annual, march_annual=None):
        def e(start, end, a):
            d = runner._d
            return runner._shape("electricity", d(start), d(end)) * a * ((d(end) - d(start)).days + 1)
        # A first read in January says 2 kWh a day; the quote's 3,650 kWh a year is billed on.
        return _printed_account("Q", "electricity", {"invoices": [
            _bill("2020-01-01", "2020-01-31", 62.0, "A", close=62.0, opening_read_kwh=0.0),
            _bill("2020-02-01", "2020-02-29", e("2020-02-01", "2020-02-29", annual), "E", days_in_period=29),
            _bill("2020-03-01", "2020-03-31", e("2020-03-01", "2020-03-31", march_annual or annual), "E",
                  days_in_period=31),
            _bill("2020-04-01", "2020-04-30", e("2020-04-01", "2020-04-30", annual), "E", days_in_period=30)]})
    assert _grade_one(i, quote(3650.0))[:2] == ("CLEAN", [])
    assert _grade_one(i, quote(3650.0, march_annual=4500.0))[:2] == ("BREACHED", ["above"])
    assert _grade_one(i, quote(3650.0, march_annual=3000.0))[:2] == ("BREACHED", ["below"])
    # One book, both rungs taken: the quote account above, and a reads-rung account off its reads.
    reads = _printed_account("R", "electricity", {"invoices": [
        _bill("2019-07-01", "2020-01-31", 2150.0, "A", close=2150.0),
        _bill("2020-02-01", "2020-02-29", 290.0, "A", close=2440.0),
        _bill("2020-03-01", "2020-03-31", 30.0 * 31, "E", days_in_period=31)]})
    tally = runner.EVALUATORS[i][0](inv, [runner.Account(c["customer_id"], c) for c in (
        dict(quote(3650.0, march_annual=4500.0), customer_id="Q"), dict(reads, customer_id="R"))])
    hit = {b["where"].split()[0] for b in tally.breaches}
    assert hit == {"Q", "R"}, hit


def test_a_read_moves_the_quote_figure_where_the_supplier_blends_the_eac_toward_it(tmp_path):
    """Since 2026-11-20 the company bills a hold-route electricity month on PC1 or PC3 from the
    registry EAC blended toward each read it holds (FYC x SPAR, BSC Annex S-2 4.3.7). So a first read
    90 days in moves the quote figure. Graded as one figure per meter, that step breached 44 bills on
    the cb93f7760c book. The row grades one figure per read segment where the policy declares it.
    A step inside a segment still breaches, gas is not declared and still grades one figure, and the
    declaration is held equal to the company's switch and classes. Mutation: keying every bill to
    one segment reds the first assert, and keying each bill to its own segment reds the second."""
    import dataclasses

    from company.billing.unread_month_estimate import BSC_BLEND_PROFILE_CLASSES
    from company.policy.decision_policy import DecisionPolicy
    i = "INV_ESTIMATE_FOLLOWS_THE_LATEST_ACTUAL_READS"
    inv = next(r for r in runner.load_invariants() if r["id"] == i)
    moves = inv["declared_policy"]["quote_figure_moves_at_each_read"]
    spar = next(f.default for f in dataclasses.fields(DecisionPolicy) if f.name == "bill_estimate_blends_the_eac_at_spar")
    assert (moves["fuels"] == ["electricity"]) == (spar is not None)
    assert tuple(moves["profile_classes"]) == tuple(BSC_BLEND_PROFILE_CLASSES)

    def acct(fuel, after, may=None, pc=1):
        d = runner._d

        def e(start, end, a):
            return runner._shape(fuel, d(start), d(end)) * a * ((d(end) - d(start)).days + 1)
        return _printed_account("B", fuel, {"profile_class": pc, "invoices": [
            _bill("2020-01-01", "2020-01-31", e("2020-01-01", "2020-01-31", 3650.0), "E",
                  opening_read_kwh=0.0, days_in_period=31),
            _bill("2020-02-01", "2020-02-29", e("2020-02-01", "2020-02-29", 3650.0), "E", days_in_period=29),
            _bill("2020-03-01", "2020-03-31", 250.0, "A", close=800.0),
            _bill("2020-04-01", "2020-04-30", e("2020-04-01", "2020-04-30", after), "E", days_in_period=30),
            _bill("2020-05-01", "2020-05-31", e("2020-05-01", "2020-05-31", may or after), "E", days_in_period=31)]})
    assert _grade_one(i, acct("electricity", 3000.0), inv=inv)[:2] == ("CLEAN", [])
    assert _grade_one(i, acct("electricity", 3000.0, may=3600.0), inv=inv)[:2] == ("BREACHED", ["above", "below"])
    assert _grade_one(i, acct("electricity", 3000.0, pc=2), inv=inv)[0] == "BREACHED"
    assert _grade_one(i, acct("gas", 3000.0), inv=inv)[0] == "BREACHED"
    (tmp_path / "B.json").write_text(json.dumps({"profile_class": 3, "invoices": []}))
    assert runner.load_printed(tmp_path)["B"]["profile_class"] == 3


def test_the_estimate_row_dates_the_switch_from_the_supply_start_when_the_first_bills_were_held(tmp_path):
    """SYN-2016-582 on the 08f267b666 book: supplied from 10 Dec 2016, its Dec-Mar bills held before
    issue, so the page's bills start in April. Its 31 Jul read is 234 days into the supply, so its
    supplier estimates Aug on the reads rung; dated from the first printed bill it is 122 days in, and
    the row graded Aug on the quote rung, 8% under April to June's figure (2 breaches). With the
    page's acquisition date the switch is taken from the supply start and Aug is not a quote bill.
    Mutation: dropping the `min` reds the first assert, and dropping `acquisition_date` from
    `load_printed` reds the last; the second shows the quote rung still breaches when the supply did
    start in April."""
    def acct(acquired):
        def e(start, end, a):
            d = runner._d
            return runner._shape("electricity", d(start), d(end)) * a * ((d(end) - d(start)).days + 1)
        bills = [_bill("2017-%02d-01" % m, "2017-%02d-%02d" % (m, n), e("2017-%02d-01" % m, "2017-%02d-%02d" % (m, n),
                       8000.0), "E", days_in_period=n, **({"opening_read_kwh": 0.0} if m == 4 else {}))
                 for m, n in ((4, 30), (5, 31), (6, 30))]
        bills.append(_bill("2017-07-01", "2017-07-31", 600.0, "A", close=8000.0))
        bills.append(_bill("2017-08-01", "2017-08-31", e("2017-08-01", "2017-08-31", 7300.0), "E", days_in_period=31))
        return _printed_account("H", "electricity", {"invoices": bills, "acquisition_date": acquired})
    i = "INV_ESTIMATE_FOLLOWS_THE_LATEST_ACTUAL_READS"
    assert _grade_one(i, acct("2016-12-10"))[:2] == ("CLEAN", [])
    assert _grade_one(i, acct("2017-04-01"))[:2] == ("BREACHED", ["below"])
    assert _grade_one(i, acct(None))[:2] == ("BREACHED", ["below"])
    (tmp_path / "H.json").write_text(json.dumps({"acquisition_date": "2016-12-10", "invoices": []}))
    assert runner.load_printed(tmp_path)["H"]["acquisition_date"] == "2016-12-10"


def test_the_estimate_row_holds_every_advance_the_published_methods_allow_and_none_past_them():
    """The row's long reference is an advance of six months (the AA) to 36 months (Xoserve's AQ),
    from an actual read or the change-of-supply opening read: an estimate following a 425-day
    advance, or one opening on the change-of-supply read, is lawful. The row used to stop at 365
    days and at actual reads, and breached 67 such bills on the 209c3350ab book. Past 36 months the
    old level is no reference, and the same estimate still breaches."""
    i = "INV_ESTIMATE_FOLLOWS_THE_LATEST_ACTUAL_READS"

    def over_a_year(first_read_day):
        # 10 kWh a day from the first read, then a month at 2: the estimate follows the long advance.
        days = (runner._d("2020-02-29") - runner._d(first_read_day)).days
        return _printed_account("Y", "electricity", {"invoices": [
            _bill(first_read_day[:8] + "01", first_read_day, 310.0, "A", close=20000.0 - 10.0 * days),
            _bill("2020-02-01", "2020-02-29", 290.0, "A", close=20000.0),
            _bill("2020-03-01", "2020-03-31", 62.0, "A", close=20062.0),
            _bill("2020-04-01", "2020-04-30", 8.0 * 30, "E", days_in_period=30)]})
    assert _grade_one(i, over_a_year("2019-01-31"))[:2] == ("CLEAN", [])
    assert _grade_one(i, over_a_year("2016-12-31"))[:2] == ("BREACHED", ["above"])
    from_the_switch = _printed_account("C", "electricity", {"invoices": [
        _bill("2019-09-01", "2019-09-30", 300.0, "E", opening_read_kwh=0.0, days_in_period=30),
        _bill("2019-10-01", "2020-02-29", 1500.0, "A", close=1800.0),
        _bill("2020-03-01", "2020-03-31", 62.0, "A", close=1862.0),
        _bill("2020-04-01", "2020-04-30", 8.0 * 30, "E", days_in_period=30)]})
    assert _grade_one(i, from_the_switch)[:2] == ("CLEAN", [])
    from_the_switch["printed"]["invoices"][0]["opening_read_kwh"] = None
    assert _grade_one(i, from_the_switch)[:2] == ("BREACHED", ["above"])


def test_the_estimate_row_reshapes_a_bill_printing_day_and_night_on_pc2s_registers():
    """A storage home's supplier estimates each register on PC2's shape, so the row reshapes on it.
    The home follows PC2's register shares exactly, 70% of its year at night: read in summer, its
    January estimate is PC2's January and passes. On the domestic total's shape the August read
    puts January at 21 kWh a day against PC2's 39, and it breached: the cd4fc5b8d8 book's 170
    (winter high, summer low). The same reads printed as one
    Anytime register still grade on the total's shape and breach: the PC2 branch can be taken and
    so can the other. Mutation: `pc2 = False` in ev_estimate_follows_reads reds the first assert."""
    import calendar
    share = runner.PC2_REGISTER_SHARE
    night_of_year = {"Day": 0.3, "Night": 0.7}

    def used(k, m):  # a month's kWh on register k, on PC2's shape, 10,000 kWh a year
        return 10000.0 * night_of_year[k] * share[k][m - 1] / sum(share[k])

    def bill(start_month, end_month, read, opening, two_registers, year=2019):
        closing = {k: opening[k] + sum(used(k, m) for m in range(start_month, end_month + 1)) for k in opening}
        regs = ([{"label": k, "opening_read_kwh": opening[k], "closing_read_kwh": closing[k]} for k in opening]
                if two_registers else [{"label": "Anytime"}])
        end = "%d-%02d-%02d" % (year, end_month, calendar.monthrange(year, end_month)[1])
        kwh = sum(closing.values()) - sum(opening.values())
        if read == "E":
            return _bill("%d-%02d-01" % (year, start_month), end, kwh, "E", days_in_period=31, registers=regs), opening
        return _bill("%d-%02d-01" % (year, start_month), end, kwh, "A", close=sum(closing.values()),
                     opening_read_kwh=sum(opening.values()), registers=regs), closing

    def acct(two_registers):
        b1, c1 = bill(2, 7, "A", {"Day": 0.0, "Night": 0.0}, two_registers)
        b2, c2 = bill(8, 8, "A", c1, two_registers)
        b3, _ = bill(1, 1, "E", c2, two_registers, year=2020)
        b1["opening_read_kwh"] = None  # no change-of-supply reference: the summer reads alone bound it
        return _printed_account("P", "electricity", {"invoices": [b1, b2, b3]})
    i = "INV_ESTIMATE_FOLLOWS_THE_LATEST_ACTUAL_READS"
    assert _grade_one(i, acct(True))[:2] == ("CLEAN", [])
    assert _grade_one(i, acct(False))[:2] == ("BREACHED", ["above"])


def test_every_leg_of_the_estimated_run_against_the_meter_row_is_reachable():
    """A run billed near the meter's own rate passes; a run at zero while the meter advanced (the
    occupier's zero window) breaches; twice the meter only flags; a single estimate is not a run."""
    def acct(per_day, n=2):
        bills = [_bill("2020-01-01", "2020-01-31", 310.0, "A", close=310.0)]
        bills += [_bill("2020-%02d-01" % m, "2020-%02d-28" % m, per_day * 28, "E") for m in range(2, 2 + n)]
        bills += [_bill("2020-%02d-01" % (2 + n), "2020-%02d-28" % (2 + n), 0.0, "A",
                        close=310.0 + 10.0 * (28 * (n + 1) + 3))]
        return _printed_account("M", "electricity", {"invoices": bills})
    i = "INV_ESTIMATED_RUN_CONSISTENT_WITH_THE_METER"
    assert _grade_one(i, acct(10.0))[:2] == ("CLEAN", [])
    assert _grade_one(i, acct(0.0))[:2] == ("BREACHED", ["below"])
    assert _grade_one(i, acct(22.0))[0] == "FLAGGED"
    assert _grade_one(i, acct(0.0, n=1))[0] == "UNREACHED"


# ── the five rows the raw export could not grade (2026-10-30): each can pass, and each leg can fire ──

def _count(inv_id, *accounts, inv=None):
    """(status, breaches, the sides breached): the count, since the examples stop at five."""
    r = runner.run([dict(inv or {}, id=inv_id)], {a["customer_id"]: a for a in accounts})[0]
    return r["status"], r.get("breached"), {b["side"] for b in r.get("breach_examples") or ()}


def test_every_leg_of_the_svt_one_price_row_is_reachable():
    row = "INV_SVT_ONE_PRICE_PER_REGION_METHOD_WINDOW"
    same = [_account(c, "electricity", rate=15.0) for c in ("A", "B", "C")]
    assert _grade_one(row, *same)[0] == "CLEAN"
    assert _count(row, *same, _account("D", "electricity", rate=16.0)) == ("BREACHED", 12, {"above"})
    assert _count(row, *same, _account("D", "electricity", rate=15.0, sc=0.30)) == ("BREACHED", 12, {"above"})
    # Another payment method is another price, and an account alone in its group is not compared.
    assert _grade_one(row, *same, _account("P", "electricity", rate=16.0, method="prepayment"))[0] == "CLEAN"
    assert _grade_one(row, *same, _account("F", "electricity", rate=16.0, tariff="fixed"))[0] == "CLEAN"


def test_an_economy_7_svt_is_priced_against_its_own_metering_arrangement_not_single_rate():
    """Catches the single-rate and multi-register SVTs pooled into one group: on the cd4fc5b8d8 book,
    690 breaches, every one an E7 SVT's Day/Night blend below the single-rate median. Two E7 homes at
    their own price are clean beside three single-rate ones; an E7 home off its own class's price
    still breaches."""
    row = "INV_SVT_ONE_PRICE_PER_REGION_METHOD_WINDOW"
    single = [_account(c, "electricity", rate=15.0) for c in ("A", "B", "C")]
    e7 = [_account(c, "electricity", rate=14.0, registers=("Day", "Night")) for c in ("D", "N")]
    assert _grade_one(row, *single, *e7)[0] == "CLEAN"
    off = _account("X", "electricity", rate=16.0, registers=("Day", "Night"))
    assert _count(row, *single, *e7, off) == ("BREACHED", 12, {"above"})


def test_the_svt_one_price_standing_charge_is_graded_to_the_penny_over_a_one_day_bill():
    """Catches the half-penny-a-day tolerance read alone. The 3dc5a92948 book's one SVT breach after
    the writers-1-2 gate was SYN-2016-101g's one-day final gas bill: 0.215 x 1 day billed 0.22, printed
    0.22/day. Both legs: that print is clean, and the same one-day bill 2p over the period breaches."""
    row = "INV_SVT_ONE_PRICE_PER_REGION_METHOD_WINDOW"
    same = [_account(c, "gas", rate=2.5714, sc=0.215) for c in ("A", "B", "C")]

    def one_day(sc):
        acct = _account("D", "gas", rate=2.5714, sc=0.215)
        p = acct["periods"][2]
        p.update(period_end=p["period_start"], days_in_period=1, standing_charge_gbp_per_day=sc)
        return acct
    assert _grade_one(row, *same, one_day(0.22))[0] == "CLEAN"
    assert _count(row, *same, one_day(0.235)) == ("BREACHED", 1, {"above"})


def test_every_leg_of_the_epg_row_is_reachable():
    inv = {"rows": [{"from": "2022-10-01", "to": "2023-06-30", "commodity": "electricity", "upper": 32.381}]}
    row = "INV_UNIT_RATE_EPG_HOUSEHOLD"
    # The fixture's network and policy rate is 50 GBP/MWh, 5p: the household's all-in rate is rate + 5.
    assert _grade_one(row, _account("E", "electricity", rate=27.38, year=2022), inv=inv)[0] == "CLEAN"
    assert _count(row, _account("E", "electricity", rate=27.5, year=2022), inv=inv) == ("BREACHED", 3, {"above"})
    assert _grade_one(row, _account("E", "electricity", rate=27.5, year=2022, tariff="fixed"), inv=inv)[0] == "UNREACHED"
    assert _grade_one(row, _account("E", "electricity", rate=27.5, year=2021), inv=inv)[0] == "UNREACHED"


def test_an_epg_breach_is_labelled_read_tenths_only_inside_the_tenths():
    """Catches the class being written on every breach, or on none. 250 kWh at 27.39p + 5p is 32.39p,
    past the print tolerance over 32.381p and inside 0.1 kWh x 27.39p / 250 kWh (0.011p): labelled,
    and the class exception lifts it. 27.41p is past the tenths: no class, and the gate refuses."""
    inv = {"rows": [{"from": "2022-10-01", "to": "2023-06-30", "commodity": "electricity", "upper": 32.381}]}
    row = "INV_UNIT_RATE_EPG_HOUSEHOLD"
    exception = {"exceptions": [{**{f: "x" for f in runner.EXCEPTION_FIELDS},
                                 "invariant": row, "class": runner.PRINTED_KWH_READ_TENTHS}]}

    def graded(rate):
        r = runner.run([dict(inv, id=row)], {"E": _account("E", "electricity", rate=rate, year=2022)})
        return r[0].get("breached"), r[0].get("breached_by_class"), runner.gate(r, exception)["refuse"]
    assert graded(27.39) == (3, {runner.PRINTED_KWH_READ_TENTHS: 3}, False)
    assert graded(27.41) == (3, None, True)


def _estimated(runs, actual_month=None):
    acct = _account("G", "gas", rate=3.0, read_type="E", kwh_per_month=900.0)
    if actual_month is not None:
        p = acct["periods"][actual_month]
        next(r for r in p["reads"] if r["read_date"] == p["period_end"])["read_type"] = "A"
    acct["printed"] = {"estimate_runs": [dict(n=n, iso=iso, never_read=never) for n, iso, never in runs]}
    return acct


def test_every_leg_of_the_estimate_run_row_is_reachable():
    row = "INV_ESTIMATE_RUN_WITHIN_TENURE"
    assert _grade_one(row, _estimated([(12, "2020-12-31", True)]))[0] == "CLEAN"
    assert _grade_one(row, _estimated([(12, "2020-06-30", False)]))[1] == ["above bills issued"]
    assert _grade_one(row, _estimated([(9, "2020-12-31", False)], actual_month=2))[0] == "CLEAN"
    assert _grade_one(row, _estimated([(10, "2020-12-31", False)], actual_month=2))[1] == [
        "above the longest estimated run"]
    assert _grade_one(row, _estimated([(9, "2020-12-31", True)], actual_month=2))[1] == [
        "actual reads on a leg printed as never read"]
    # Without the page the row is unrun, never clean.
    bare = _estimated([])
    bare["printed"] = {}
    assert _grade_one(row, bare)[0] == "NOT_IN_EXPORT"


def test_a_month_a_deemed_account_held_on_its_1st_is_not_owed_to_the_payer():
    """The EBSS rows read who held 00:00 on the 1st from the export's deemed accounts. Every leg
    of the partition is taken: a void 1st (owed nothing), a 1st wholly the occupier's account's
    (owed, its own bill carries it), a 1st the occupier's account held before the payer was named
    (the payer is owed nothing), and a deemed period after a named one (graded as the payer's)."""
    from datetime import date
    book = _ebss_pair()                                    # the account opens on 1 Oct, at a move-out
    book["EB"]["periods"] = [p for p in book["EB"]["periods"] if p["period_start"] >= "2022-10-01"]
    by_start = {p["period_start"][:7]: p for p in book["EB"]["periods"]}
    by_start["2022-10"].update(deemed_accounts=["owner", "occupier"], deemed_part="whole")
    by_start["2022-11"].update(deemed_accounts=["occupier"], deemed_part="whole")
    by_start["2022-12"].update(deemed_accounts=["occupier"], deemed_part="part")
    by_start["2023-01"].update(deemed_accounts=["occupier"], deemed_part="part")  # named in December
    by_start["2023-02"].update(deemed_accounts=["occupier"], deemed_part="part")  # after a named one
    held = runner._held_by_a_deemed_account(runner.Account("EB", book["EB"]))
    assert held == {date(2022, 10, 1), date(2022, 12, 1)}, held
    # The two exempt months' credits withdrawn: clean, because the payer was owed neither.
    book["EB"]["adjustments"] = [a for a in book["EB"]["adjustments"]
                                 if a["adjustment_date"] not in ("2022-11-05", "2023-01-05")]
    assert not runner.ev_ebss_credit(None, [runner.Account("EB", book["EB"])]).breaches
    # The same record read without the deemed accounts: both months are short again.
    for p in book["EB"]["periods"]:
        p.pop("deemed_accounts", None), p.pop("deemed_part", None)
    short = runner.ev_ebss_credit(None, [runner.Account("EB", book["EB"])]).breaches
    assert [b["side"] for b in short] and {b["side"] for b in short} == {"below"}, short


def test_the_raw_export_says_which_deemed_accounts_a_period_was_billed_to():
    from company.billing.raw_account_export import derived_leaks, raw_account
    base = {"period_start": "2023-02-01", "period_end": "2023-02-28", "commodity": "electricity"}
    rec = {"invoices": [dict(base, billed_to="occupier", deemed_accounts=["owner", "occupier"]),
                        dict(base, deemed_share_to="occupier"), dict(base)]}
    periods = raw_account("X", rec)["periods"]
    assert [(p.get("deemed_accounts"), p.get("deemed_part")) for p in periods] == [
        (["owner", "occupier"], "whole"), (["occupier"], "part"), (None, None)]
    assert not derived_leaks(raw_account("X", rec))

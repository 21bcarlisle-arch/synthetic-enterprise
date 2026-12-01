"""A printed bill's VAT line is the VAT on the lines printed above it (N31, twelfth cold read O15).

The ledger charges VAT on the whole net, catch-up adjustment included. The Explore bill printed the
catch-up BELOW the VAT line, so a reader checking VAT against the lines above it found it wrong on
every catch-up bill: OCC-a097d0031a9f-INV5940 (April 2023) printed £74.73 + £8.32 + £14.53 = £97.58
above a VAT line of £5.96, which is 5% of £97.58 + £21.57, with the £21.57 catch-up below it.

Drives the page's own `billEquationHtml()` through `_bill_render_harness.mjs` over the committed
per-customer ledger extract, so the control is the rendered text, not the record. The defect named:
any charge line that VAT is charged on printing below the VAT line.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from decimal import Decimal
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
PAGE = HERE / "index.html"
HARNESS = HERE / "_bill_render_harness.mjs"
CUSTOMERS = HERE.parent / "data" / "customers"
NODE = shutil.which("node")
ROW = re.compile(r'<div class="row"[^>]*><span class="rl">(.*?)</span><span>(.*?)</span></div>', re.S)
MONEY = re.compile(r"-?£[\d,]+\.\d{2}")
PENNY = Decimal("0.01")

pytestmark = pytest.mark.skipif(NODE is None, reason="node is not installed; the page cannot be driven")


def _rows(screen: str) -> list[tuple[str, Decimal]]:
    out = []
    for label, cell in ROW.findall(screen):
        tokens = MONEY.findall(cell)
        if tokens:
            out.append((label, Decimal(tokens[-1].replace("£", "").replace(",", ""))))
    return out


def _render(paths: list[Path]) -> dict[str, tuple[dict, list[tuple[str, Decimal]]]]:
    proc = subprocess.run([NODE, str(HARNESS), str(PAGE), *map(str, paths)],
                          capture_output=True, text=True, timeout=300)
    assert proc.returncode == 0, proc.stderr[-2000:]
    records = {i["id"]: i for p in paths for i in json.loads(p.read_text())["invoices"]}
    return {inv["id"]: (records[inv["id"]], _rows(inv["screen"]))
            for acct in json.loads(proc.stdout)["accounts"] for inv in acct["invoices"]}


def _vat_and_lines_above(rows):
    labels = [label for label, _ in rows]
    assert labels.count("+ VAT") == 1, labels
    at = labels.index("+ VAT")
    return rows[at][1], sum((amount for _, amount in rows[:at]), Decimal("0")), labels[at + 1:]


def _first_resi_catch_up_bill() -> tuple[Path, str]:
    """The first residential page file (by name) holding a bill with a catch-up of £1 or more and VAT.

    The account is chosen from the book being published, never named: OCC-a097d0031a9f, the account
    INV5940 came from, is not in the 372beda92f book, and a test naming it refused that book's
    publish on 1 Dec. Before that, an invoice-number pin and a pence pin each refused one."""
    for path in sorted(CUSTOMERS.glob("*.json")):
        data = json.loads(path.read_text())
        if not isinstance(data, dict) or data.get("segment") != "resi":
            continue
        for inv in data.get("invoices") or []:
            if (Decimal(str(inv.get("catchup_adjustment_gbp") or 0)) >= 1
                    and Decimal(str(inv.get("vat_gbp") or 0)) > 0):
                return path, inv["id"]
    raise AssertionError("no residential bill in the book carries a catch-up of £1 or more with VAT")


def test_a_catch_up_bill_prints_its_catch_up_above_a_vat_line_that_is_5pc_of_the_lines_above_it():
    path, inv_id = _first_resi_catch_up_bill()
    record, rows = _render([path])[inv_id]
    catch_up = Decimal(str(record["catchup_adjustment_gbp"]))
    assert catch_up >= 1, f"the bill this test is about no longer carries a catch-up: {record}"
    labels = [label for label, _ in rows]
    vat, above, below = _vat_and_lines_above(rows)
    at_catch_up = next(i for i, label in enumerate(labels) if "Catch-up adjustment" in label)
    assert at_catch_up < labels.index("+ VAT"), f"the catch-up printed below the VAT line: {labels}"
    # Lines round to the penny before they print, so the bill chosen can drift a penny or two (C2's
    # May 2016 bill: 5% of £32.94 is £1.65, VAT £1.64). The defect is the VAT on a catch-up of £1
    # or more, at least 5p, so the population test's 3p tolerance still catches it.
    assert abs(above * Decimal("0.05") - vat) <= Decimal("0.03"), rows
    assert vat == Decimal(str(record["vat_gbp"])), (vat, record)
    assert below == ["= Total"], f"a line printed between VAT and the total: {below}"


def test_every_catch_up_bills_vat_line_is_the_vat_on_the_lines_above_it():
    files = [p for p in sorted(CUSTOMERS.glob("*.json"))
             if isinstance(d := json.loads(p.read_text()), dict) and d.get("segment") == "resi"
             and any(i.get("catchup_adjustment_gbp") for i in d.get("invoices") or [])]
    bills = _render(files)
    caught = {k: v for k, v in bills.items() if Decimal(str(v[0].get("catchup_adjustment_gbp") or 0))
              and Decimal(str(v[0].get("vat_gbp") or 0))}
    # The branch this control is about must be reachable, or every assertion below is vacuous.
    assert len(caught) >= 100, f"only {len(caught)} catch-up bills with VAT rendered"
    wrong = []
    for inv_id, (record, rows) in caught.items():
        vat, above, below = _vat_and_lines_above(rows)
        # Domestic fuel is VAT at 5% (VATA 1994 Sch 7A). Business accounts are left out on purpose:
        # an SME bill can carry 5% de minimis on this period and 20% on the period its catch-up
        # corrects, so one rate times the lines above it is not the identity there. The page
        # prints that VAT in its two parts instead (the C5-INV113 test below).
        rate = Decimal("0.05")
        # Each line is rounded to the penny before it prints, so a few pence of drift is rounding;
        # the defect is the whole catch-up's VAT (5% of a catch-up of £1 or more) missing.
        if abs((above * rate) - vat) > Decimal("0.03") or below != ["= Total"]:
            wrong.append((inv_id, str(vat), str(above), below))
    assert not wrong, f"{len(wrong)} of {len(caught)} catch-up bills: VAT not the VAT on the lines above it, e.g. {wrong[:5]}"


def test_c5_inv113_prints_its_vat_as_this_months_and_the_catch_ups_each_at_its_own_rate(tmp_path):
    """C5-INV113 (SME, September 2016) printed VAT -£20.02, which is no rate of anything above it
    (a seat finding of 2026-11-13, closed by this test). The ledger is right: August
    was estimated at 40.8 kWh/day, over the 33 kWh/day business de minimis, and billed 20%; read at
    28.5 kWh/day it is 5%, so the catch-up reverses £31.50 and charges £5.62 (back_billing_and_
    liability.md section 15). The page's defect was one VAT figure with no split.

    Reads the committed page file as published (the 18 Nov publish carries `catchup_vat_gbp`).
    Fails if the VAT cell stops naming its two parts, or if either part stops fitting its own base."""
    page_file = json.loads((CUSTOMERS / "C5.json").read_text())
    record = next(i for i in page_file["invoices"] if i["id"] == "C5-INV113")
    assert record.get("catchup_vat_gbp") == -25.88, record.get("catchup_vat_gbp")
    page_file["invoices"] = [record]
    scratch = tmp_path / "C5.json"
    scratch.write_text(json.dumps(page_file))

    proc = subprocess.run([NODE, str(HARNESS), str(PAGE), str(scratch)],
                          capture_output=True, text=True, timeout=120)
    assert proc.returncode == 0, proc.stderr[-2000:]
    screen = json.loads(proc.stdout)["accounts"][0]["invoices"][0]["screen"]
    cell = dict(ROW.findall(screen))["+ VAT"]
    assert "£5.86 on this month + -£25.88 on the catch-up = -£20.02" in cell, cell

    month_lines = Decimal("71.47") + Decimal("8.72") + Decimal("37.04")
    assert (month_lines * Decimal("0.05")).quantize(PENNY) == Decimal("5.86")
    # The catch-up's VAT is August's true VAT (5% of £112.49) less its billed VAT (20% of £157.51).
    assert (Decimal("112.49") * Decimal("0.05")).quantize(PENNY) - Decimal("31.50") == Decimal("-25.88")
    assert Decimal("112.49") - Decimal("157.51") == Decimal(str(record["catchup_adjustment_gbp"]))


def _render_c5_inv113(tmp_path, **hypothetical):
    """Renders C5-INV113 from the committed page file. Fields passed are a hypothetical laid over the
    published record, for a shape the book does not carry; with none, the page file is read as is."""
    page_file = json.loads((CUSTOMERS / "C5.json").read_text())
    record = next(i for i in page_file["invoices"] if i["id"] == "C5-INV113")
    record.update(hypothetical)
    page_file["invoices"] = [record]
    scratch = tmp_path / "C5.json"
    scratch.write_text(json.dumps(page_file))
    proc = subprocess.run([NODE, str(HARNESS), str(PAGE), str(scratch)],
                          capture_output=True, text=True, timeout=120)
    assert proc.returncode == 0, proc.stderr[-2000:]
    screen = json.loads(proc.stdout)["accounts"][0]["invoices"][0]["screen"]
    return record, ROW.findall(screen), _rows(screen)


# What the assembly writes for C5-INV113 (`_catchup_lines_by_rate`, pinned at these figures in
# tests/company/billing/test_a_catch_up_is_one_line_per_vat_rate.py). The page file is checked
# against it below; it is never injected.
C5_INV113_LINES = [{"rate": 0.2, "net_gbp": -157.51, "vat_gbp": -31.5},
                   {"rate": 0.05, "net_gbp": 112.49, "vat_gbp": 5.62}]


def test_c5_inv113_prints_its_catch_up_as_one_row_per_vat_rate_naming_the_invoice_it_corrects(tmp_path):
    """VAT Notice 700 s16.3.1 asks for a rate on every line; s18.2.3-18.2.5 a rate and VAT on a credit
    or debit note, at the original supply's rate, and the original invoice's number. C5-INV113's
    catch-up is a 20% credit and a 5% debit, which printed as one line at no rate. Fails if the rows
    stop being one per rate, stop naming the rate or C5-INV112, or stop adding to the catch-up."""
    record, raw, rows = _render_c5_inv113(tmp_path)
    assert record.get("catchup_lines_by_rate") == C5_INV113_LINES, record.get("catchup_lines_by_rate")
    assert record.get("catchup_corrects_invoices") == ["C5-INV112"], record.get("catchup_corrects_invoices")
    catch_up = [(label, amount) for label, amount in rows if "Catch-up adjustment" in label]
    assert [amount for _, amount in catch_up] == [Decimal("-157.51"), Decimal("112.49")], catch_up
    assert "VAT at 20%" in catch_up[0][0] and "-£31.50" in catch_up[0][0], catch_up[0][0]
    assert "VAT at 5%" in catch_up[1][0] and "£5.62" in catch_up[1][0], catch_up[1][0]
    assert all("corrects C5-INV112" in label for label, _ in catch_up), catch_up
    assert sum(amount for _, amount in catch_up) == Decimal(str(record["catchup_adjustment_gbp"]))
    # Each row's VAT is its rate of its own line: the identity one line at no rate could not meet.
    for line in C5_INV113_LINES:
        assert abs(Decimal(str(line["net_gbp"])) * Decimal(str(line["rate"]))
                   - Decimal(str(line["vat_gbp"]))) <= PENNY
    vat, above, below = _vat_and_lines_above(rows)
    assert vat == Decimal("-20.02") and below == ["= Total"]


def test_a_one_rate_catch_up_keeps_one_row_and_names_its_rate(tmp_path):
    """The split is taken only at more than one rate: a catch-up at one rate stays one row (the
    ledger's own `catchup_adjustment_gbp`, which the footing controls read), with its rate."""
    _, _, rows = _render_c5_inv113(
        tmp_path,
        catchup_lines_by_rate=[{"rate": 0.05, "net_gbp": -45.02, "vat_gbp": -2.25}],
        catchup_corrects_invoices=["C5-INV112"])
    catch_up = [(label, amount) for label, amount in rows if "Catch-up adjustment" in label]
    assert [amount for _, amount in catch_up] == [Decimal("-45.02")], catch_up
    assert "VAT at 5%;" in catch_up[0][0] and "corrects C5-INV112" in catch_up[0][0]


def test_a_bill_without_a_catch_up_vat_prints_its_vat_line_alone():
    """The split is taken only when there is something to split: the plain VAT row must still be
    one figure, or every ordinary bill grows a '£0.00 on the catch-up' clause."""
    bills = _render([CUSTOMERS / "C5.json"])
    record, rows = bills["C5-INV111"]
    assert not record.get("catchup_applied")
    screen_vat = [amount for label, amount in rows if label == "+ VAT"]
    assert screen_vat == [Decimal("5.66")]

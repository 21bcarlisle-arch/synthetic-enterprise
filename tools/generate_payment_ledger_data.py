#!/usr/bin/env python3
"""BILLING_AND_PAYMENTS_LEDGER.md (Phase RP) -- per-account chronological
payment ledger for the customer portal's Statement/Cashflow views.

docs/state/billing_ledger.json (tools/generate_billing_ledger.py) already
carries real invoices, payments (with real payment_date = due_date +
days_late, method, outcome), and arrears_history (dated dunning cascades
from simulation/arrears_engine.py, now including a structured amount_gbp
on the terminal RECOVERED/SOLD stages -- previously that figure only lived
inside a prose note string). This module turns that raw record into a
chronological ledger per account: one entry per invoice/payment/notice/
write-off/recovery, with a running balance, patched onto each customer's
site/data/customers/{cid}.json under a new "ledger" key.

Point-in-time honesty: `as_of` is the latest invoice issue_date anywhere in
the whole ledger (i.e. "today" for this closed historical book). Any arrears
stage dated after `as_of` is withheld -- the ledger only ever shows what has
actually happened by the book's own reference date, never a scheduled-but-
not-yet-occurred escalation. This is what lets some recent invoices still
show a genuinely open balance instead of every account trivially settling
to zero.

Reconciliation identity (holds by construction, every invoice's total ends
up in exactly one bucket): total_billed_gbp == total_collected_gbp +
current_balance_gbp (still open) + total_written_off_gross_gbp. DCA/debt-sale
recovery after a write-off is shown as an informational "recovery_note"
entry (total_recovered_gbp) -- it does not reopen or reduce the ledger
balance a second time, since the write-off already closed that invoice's
line from the customer's own statement perspective.

Output: patches "ledger" onto each existing site/data/customers/{cid}.json
(same read-existing/patch-key pattern as tools/generate_invoice_data.py).
"""
import json
from pathlib import Path

from company.analytics.decision_event_ledger import desk_runs

PROJECT = Path(__file__).resolve().parent.parent
LEDGER_PATH = PROJECT / "docs" / "state" / "billing_ledger.json"
CUSTOMERS_DIR = PROJECT / "site" / "data" / "customers"

_NOTE_STAGES = {"DD_FAILED": "payment_failed", "INVOICE_DISPUTED": "invoice_disputed",
                "FIRST_NOTICE": "notice", "SECOND_NOTICE": "notice", "DISPUTE_NOTICE": "notice",
                # The credit invoice already reduced the balance; this says which arrears it met.
                "CREDIT_APPLIED": "credit_applied"}
_RESOLVED_STAGES = {"RESOLVED", "PAYMENT_PLAN_AGREED"}
#: The ledger's per-bill letters that yield to the desk where it runs on the account. The I&C
#: DISPUTE_NOTICE is no desk rung (GAP B1) and stays.
_DESK_LETTERS = {"FIRST_NOTICE", "SECOND_NOTICE"}
_TYPE_ORDER = {"invoice_raised": 0, "payment_failed": 1, "invoice_disputed": 1,
               "payment_received": 1, "deemed_account": 1, "set_off": 2, "refund_debit": 3, "scheme_credit": 1, "notice": 2, "credit_applied": 2,
               "arrears_resolved": 3, "write_off": 3, "recovery_note": 4}


def _book_as_of_date(ledger_customers):
    dates = [inv["issue_date"] for cust in ledger_customers.values() for inv in cust.get("invoices", [])]
    return max(dates) if dates else None


def build_account_ledger(cust, as_of, *, desk_in_book=False):
    """Build the chronological entries + summary totals for one account
    (one entry per docs/state/billing_ledger.json customer record).

    `desk_in_book`: the book carries the desk's journeys on some account, so the desk walked every
    account and its letters are the only ones sent (`book_carries_the_desk`)."""
    invoices = {inv["invoice_number"]: inv for inv in cust.get("invoices", [])}
    payments = {p["invoice_number"]: p for p in cust.get("payments", [])}
    arrears = {a["invoice_number"]: a for a in cust.get("arrears_history", [])}
    # One supplier has one dunning run per account. Where the desk runs, its letters are the
    # household's, and a per-bill letter here is one the company never sent: SYN-2016-253 was
    # GBP 155.55 in credit on 24 Jun 2024 and the statement printed "First overdue notice --
    # GBP52.89 outstanding" (42 such on level legs, 6fe7827ab2 book). An account with no journey in
    # a book that has them is one the desk walked and found nothing to chase (SYN-2016-310 at
    # GBP 0.00). company_debt_management.md, "The statement's notice lines yield too".
    desk_letters_only = desk_in_book or desk_runs(cust.get("collections_desk_journeys"))

    entries = []
    for num, inv in invoices.items():
        entries.append({
            "date": inv["issue_date"], "type": "invoice_raised", "invoice_number": num,
            "amount_gbp": round(inv["total_amount_gbp"], 2), "info_amount_gbp": None,
            "method": None, "description": "Invoice INV%d raised" % num,
        })
        arr = arrears.get(num)
        pay = payments.get(num)
        # The government's bill credit (EBSS) the account received for this bill. Not money the
        # household paid, so it lowers the balance without counting as collected. Without it a
        # bill the credit settled whole stood owed for ever, and one it covered in part was paid
        # in full (the 2026-10-27 finding). A ledger from before carried the credit as the amount.
        # The month's WHOLE credit, where the ledger carries it, as the raw export posts it: the
        # payment's share is capped at the bill, and the rest is the account's credit that later
        # bills draw on (`credit_applied_gbp`). Posting only the share left the bills that credit
        # settled standing owed for ever (cold read O27, OCC-f6813bf9f05e: £92.19 of 2023 bills).
        scheme = inv.get("scheme_credit_month_gbp") or (pay and (
            pay.get("scheme_credit_gbp")
            or (pay["amount_gbp"] if pay.get("method") == "scheme_credit" else 0.0)))
        # A bill billed to the deemed account takes its EBSS with it: the credit was the deemed
        # account's, and posting it here left the payer in credit by GBP 67 a month for a month it
        # never held (OCC-bec72a04dec8, once the window share counts the credit-paid days).
        if scheme and inv["issue_date"] <= as_of and not inv.get("billed_to"):
            entries.append({
                "date": inv["issue_date"], "type": "scheme_credit", "invoice_number": num,
                "amount_gbp": round(-scheme, 2), "info_amount_gbp": None,
                "method": None, "description": "Energy Bills Support Scheme credit",
            })
        if inv.get("billed_to"):
            # Billed to the unnamed occupier's or the owner's deemed account, never asked of this
            # payer (B7): the run booked it as their debt, so the whole bill, and any EBSS credit
            # the deemed account held, leave this balance on issue.
            entries.append({
                "date": inv["issue_date"], "type": "deemed_account", "invoice_number": num,
                "amount_gbp": round(-inv["total_amount_gbp"], 2), "info_amount_gbp": None,
                "method": None, "description": "Billed to the %s's deemed account" % inv["billed_to"],
            })
            continue
        if inv.get("deemed_share_gbp"):
            # The part of a bill inside the window or the void: the deemed account's, never asked
            # of this payer, so it leaves this balance on issue as the whole bill does above.
            entries.append({
                "date": inv["issue_date"], "type": "deemed_account", "invoice_number": num,
                "amount_gbp": round(-inv["deemed_share_gbp"], 2), "info_amount_gbp": None,
                "method": None,
                "description": "Days billed to the %s's deemed account" % inv["deemed_share_to"],
            })
        # Money the household did pay on a failed collection, whether or not the desk opened a case
        # for the rest: a level DD part paid with nothing short opens none, and the page dropped it
        # (OCC-cede70b10116 INV7336, GBP 52.46 received and printed as owed; 4dee9854a4 book).
        if pay and pay.get("part_paid_gbp") and pay["payment_date"] <= as_of:
            entries.append({
                "date": pay["payment_date"], "type": "payment_received", "invoice_number": num,
                "amount_gbp": round(-pay["part_paid_gbp"], 2), "info_amount_gbp": None,
                "method": pay["method"], "description": "Part payment received",
            })
        # The household's repayment of a level return that opened no case (`repayments`).
        for rep in (pay or {}).get("repayments") or []:
            if rep["date"] <= as_of:
                entries.append({
                    "date": rep["date"], "type": "payment_received", "invoice_number": num,
                    "amount_gbp": round(-rep["amount_gbp"], 2), "info_amount_gbp": None,
                    "method": None, "description": "Payment received towards a returned collection",
                })
        if arr is None:
            # A bill the account's credit wholly covered asked for nothing, so nothing was received.
            if (pay and pay["outcome"] == "success" and pay["payment_date"] <= as_of
                    and pay["amount_gbp"] > 0):
                entries.append({
                    "date": pay["payment_date"], "type": "payment_received", "invoice_number": num,
                    "amount_gbp": round(-pay["amount_gbp"], 2), "info_amount_gbp": None,
                    "method": pay["method"], "description": "Payment received",
                    # A level collection lands on the schedule's day, not by the bill's due date.
                    **({"level_dd": True} if pay.get("level_dd") else {}),
                })
            continue
        method = pay["method"] if pay else None
        for stage in arr["stages"]:
            if stage["date"] > as_of:
                break
            name = stage["stage"]
            if name in _DESK_LETTERS and desk_letters_only:
                continue
            if name in _NOTE_STAGES:
                entries.append({
                    "date": stage["date"], "type": _NOTE_STAGES[name], "invoice_number": num,
                    "amount_gbp": 0.0, "info_amount_gbp": None, "method": method,
                    "description": stage["note"],
                })
            elif name == "ARREARS_REPAID":
                # The household's own repayment (the world's payment truth): money in.
                entries.append({
                    "date": stage["date"], "type": "payment_received", "invoice_number": num,
                    "amount_gbp": round(-stage["amount_gbp"], 2), "info_amount_gbp": None,
                    "method": None, "description": stage["note"],
                })
            elif name in _RESOLVED_STAGES:
                entries.append({
                    "date": stage["date"], "type": "arrears_resolved", "invoice_number": num,
                    "amount_gbp": round(-arr["arrears_gbp"], 2), "info_amount_gbp": None,
                    "method": "payment_plan", "description": stage["note"],
                })
            elif name == "WRITTEN_OFF":
                # What was written off, which a level-DD leaver's over-collection can make less
                # than the case (home_moves.md s.8.8b choice 4).
                entries.append({
                    "date": stage["date"], "type": "write_off", "invoice_number": num,
                    "amount_gbp": round(-stage.get("amount_gbp", arr["arrears_gbp"]), 2),
                    "info_amount_gbp": None,
                    "method": None, "description": stage["note"],
                })
            elif name in ("RECOVERED", "SOLD"):
                entries.append({
                    "date": stage["date"], "type": "recovery_note", "invoice_number": num,
                    "amount_gbp": 0.0, "info_amount_gbp": round(stage.get("amount_gbp", 0.0), 2),
                    "method": "dca" if name == "RECOVERED" else "debt_sale",
                    "description": stage["note"],
                })

    # A case on no bill (invoice 0): a level leaver's shortfall, written off and placed at close
    # (EH-M3). The per-invoice loop above never reaches it, so its write-off and what the agency
    # brought in are posted here, and the desk's posting below nets it as the same closing event.
    for arr in cust.get("arrears_history", []):
        if arr["invoice_number"] != 0:
            continue
        for stage in arr["stages"]:
            if stage["date"] > as_of:
                break
            if stage["stage"] == "WRITTEN_OFF":
                entries.append({
                    "date": stage["date"], "type": "write_off", "invoice_number": 0,
                    "amount_gbp": round(-stage["amount_gbp"], 2), "info_amount_gbp": None,
                    "method": None, "description": stage["note"],
                })
            elif stage["stage"] in ("RECOVERED", "SOLD"):
                entries.append({
                    "date": stage["date"], "type": "recovery_note", "invoice_number": 0,
                    "amount_gbp": 0.0, "info_amount_gbp": round(stage.get("amount_gbp", 0.0), 2),
                    "method": "dca" if stage["stage"] == "RECOVERED" else "debt_sale",
                    "description": stage["note"],
                })

    # The desk's write-off of the closed account, this leg's share of what the page had not already
    # written off that day (`desk_write_off_postings`). Without it 121 accounts the company wrote off
    # printed GBP 17,782.71 the page never wrote off (4dee9854a4 book).
    for wo in cust.get("desk_write_offs", []):
        if wo["date"] <= as_of:
            entries.append({
                "date": wo["date"], "type": "write_off", "invoice_number": 0,
                "amount_gbp": round(-wo["amount_gbp"], 2), "info_amount_gbp": None,
                "method": None,
                "description": "Closed-account balance written off (GBP %.2f on the account)"
                               % wo["account_write_off_gbp"],
            })

    # A closing household's credit on one fuel paid its other fuel's closing debt (home_moves.md
    # s.8.8e): owed positive on the leg whose credit left, negative on the leg it paid. It posts
    # before the same day's refund, which pays only what is left.
    for so in cust.get("set_offs", []):
        if so["date"] <= as_of:
            entries.append({
                "date": so["date"], "type": "set_off", "invoice_number": 0,
                "amount_gbp": round(so["amount_gbp"], 2), "info_amount_gbp": None,
                "method": None,
                "description": ("Credit used to pay the closing balance on %s" if so["amount_gbp"] > 0
                                else "Paid from the closing credit on %s") % so["other_leg"],
            })

    # Reg 6D: the credit a leaver's final bill closed in, paid back on the day the company pays it.
    for ref in cust.get("refunds", []):
        if ref["paid_date"] <= as_of:
            entries.append({
                "date": ref["paid_date"], "type": "refund_debit", "invoice_number": 0,
                "amount_gbp": round(ref["amount_gbp"], 2), "info_amount_gbp": None,
                "method": None, "description": "Credit balance refunded on closing the account",
            })

    entries.sort(key=lambda e: (e["date"], e["invoice_number"], _TYPE_ORDER.get(e["type"], 9)))

    running = 0.0
    for e in entries:
        running = round(running + e["amount_gbp"], 2)
        e["running_balance_gbp"] = running

    total_billed = round(sum(inv["total_amount_gbp"] for inv in invoices.values()), 2)
    # Collected is what the supplier kept: a refunded credit was paid in and paid back, so it nets
    # off and billed = collected + scheme credit + balance + written off still foots. A set-off is
    # money one leg collected for the other, so it moves between the legs' collected figures.
    total_refunded = round(sum(e["amount_gbp"] for e in entries if e["type"] == "refund_debit"), 2)
    total_collected = round(sum(-e["amount_gbp"] for e in entries
                                 if e["type"] in ("payment_received", "arrears_resolved",
                                                  "refund_debit", "set_off")), 2)
    total_written_off = round(sum(-e["amount_gbp"] for e in entries if e["type"] == "write_off"), 2)
    total_scheme_credit = round(sum(-e["amount_gbp"] for e in entries if e["type"] == "scheme_credit"),
                                2)
    total_deemed = round(sum(-e["amount_gbp"] for e in entries if e["type"] == "deemed_account"), 2)
    total_recovered = round(sum(e["info_amount_gbp"] or 0.0 for e in entries
                                 if e["type"] == "recovery_note"), 2)
    current_balance = entries[-1]["running_balance_gbp"] if entries else 0.0
    # The Energy Price Guarantee the government paid the supplier for this account's energy, before
    # VAT. Not the household's money and no ledger movement, so it is outside the footing above;
    # it is printed so that revenue above what was billed has its line.
    total_epg_support = round(sum(inv.get("epg_support_gbp") or 0.0 for inv in invoices.values()), 2)

    return {
        "as_of_date": as_of,
        "entries": entries,
        "current_balance_gbp": current_balance,
        "total_billed_gbp": total_billed,
        "total_collected_gbp": total_collected,
        "total_written_off_gross_gbp": total_written_off,
        # Billed = collected + scheme credit + balance + written off + deemed.
        "total_scheme_credit_gbp": total_scheme_credit,
        "total_deemed_gbp": total_deemed,
        "total_refunded_gbp": total_refunded,
        "total_recovered_gbp": total_recovered,
        "total_epg_support_gbp": total_epg_support,
    }


def desk_write_off_postings(legs, as_of):
    """Split each account-level write-off the collections desk made across the account's fuel legs.

    `legs` maps customer id to ledger record for the legs of ONE billing account; each carries the
    account's `collections_desk_journeys`. Returns `({cid: [posting]}, [unposted])`.

    The engine's per-invoice write-offs dated after the account's last bill and on or before the
    desk's day are the same closing event, so the page posts only what the desk wrote off beyond
    them. That remainder goes to the legs that owe on
    the day, largest debit first, each up to what it owes. A desk figure above what the page shows
    owed is not posted, since it would print a credit the household never held. It is returned as
    unposted so the disagreement can be counted. A desk figure below leaves the rest owed.
    (`docs/market_research/bad_debt_provisioning.md`, "How the company's write-off reaches the
    account page".)"""
    first = legs[min(legs)]
    stages = sorted((s for j in first.get("collections_desk_journeys") or [] for s in j["stages"]
                     if s["stage"] == "write_off" and s["on"] <= as_of), key=lambda s: s["on"])
    postings = {cid: [] for cid in legs}
    unposted = []
    netted = set()  # (leg, entry index) of each engine write-off an earlier stage already netted
    for stage in stages:
        day, desk = stage["on"], round(stage.get("written_off_gbp") or 0.0, 2)
        owed, already = {}, 0.0
        for cid, rec in legs.items():
            entries = build_account_ledger({**rec, "desk_write_offs": postings[cid]}, as_of)["entries"]
            owed[cid] = round(sum(e["amount_gbp"] for e in entries if e["date"] <= day), 2)
        # The engine dates a leg's closing write-off from THAT leg's final bill, the desk from the
        # account's last bill: on a dual-fuel account the same debt is written off days apart
        # (SYN-2016-285: 41.95 on 31 Mar 2019 and on 4 Apr 2019), so the window is the closing one.
        engine = {cid: build_account_ledger({**rec, "desk_write_offs": []}, as_of)["entries"]
                  for cid, rec in legs.items()}
        last_bill = max((e["date"] for entries in engine.values() for e in entries
                         if e["type"] == "invoice_raised" and e["date"] <= day), default="")
        for cid, entries in engine.items():
            for n, e in enumerate(entries):
                key = (cid, n)
                if (e["type"] == "write_off" and last_bill < e["date"] <= day
                        and key not in netted):
                    netted.add(key)
                    already += -e["amount_gbp"]
        left = round(desk - already, 2)
        for cid in sorted(owed, key=lambda c: (-owed[c], c)):
            take = round(min(left, owed[cid]), 2)
            if take < 0.005:
                break
            postings[cid].append({"date": day, "amount_gbp": take, "account_write_off_gbp": desk,
                                  "rule": stage.get("rule")})
            left = round(left - take, 2)
        if left >= 0.005:
            unposted.append({"account_id": first["collections_desk_journeys"][0]["account_id"],
                             "date": day, "desk_gbp": desk, "unposted_gbp": left})
    return postings, unposted


def book_carries_the_desk(ledger_customers) -> bool:
    """Whether the run behind this ledger ran the collections desk: a journey on any leg. A book
    published before the desk carried none, and there the ledger's letters are the only record."""
    return any(desk_runs(c.get("collections_desk_journeys")) for c in ledger_customers.values())


def generate(customers_dir=None, ledger_path=None):
    customers_dir = Path(customers_dir) if customers_dir else CUSTOMERS_DIR
    ledger_path = Path(ledger_path) if ledger_path else LEDGER_PATH
    from company.billing.ledger_store import load_ledger, resolve_ledger

    if resolve_ledger(ledger_path) is None:
        print("Skipped: no billing ledger at", str(ledger_path))
        return 0
    ledger = load_ledger(ledger_path)
    ledger_customers = ledger.get("customers", dict())
    as_of = _book_as_of_date(ledger_customers)
    if as_of is None:
        print("Skipped: billing ledger has no invoices")
        return 0

    # Lazy: the cast module imports the collections journey, which only this patch needs.
    from tools.generate_explore_cast import payment_record

    desk_in_book = book_carries_the_desk(ledger_customers)

    count = 0
    for cid, cust in ledger_customers.items():
        cust_file = customers_dir / (cid + ".json")
        if not cust_file.exists():
            continue
        existing = json.loads(cust_file.read_text())
        existing["ledger"] = build_account_ledger(cust, as_of, desk_in_book=desk_in_book)
        # The account's "N of D bills paid, R returned, M missed" at the ledger's as-of date, by the
        # function the Explore cast prints it with, over this file's own bills (patched in earlier by
        # generate_invoice_data) and ledger. The publisher's invariant gate reads it from here; the
        # runner may not import the code under test.
        if existing.get("invoices") is not None:
            existing["payment_record"] = payment_record(existing["ledger"]["entries"], existing["invoices"],
                                                        existing["ledger"]["as_of_date"])
        else:
            existing.pop("payment_record", None)
        cust_file.write_text(json.dumps(existing, indent=2))
        count += 1
    print("Updated", count, "customer ledgers (as of", as_of, ")")
    return count


if __name__ == "__main__":
    generate()

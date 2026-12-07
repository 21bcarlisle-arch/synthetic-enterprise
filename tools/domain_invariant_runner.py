#!/usr/bin/env python3
"""THE DOMAIN-INVARIANT RUNNER — every account of a book against `DOMAIN_INVARIANTS.yaml`.

Director ruling of 26 Oct (`DIRECTOR_RULING_CORRECTNESS_BEFORE_THE_NEXT_FEATURE_2026-10-26`), step 4:
two-sided ranges per quantity per period, written from the knowledge pages by an agent that had not
read the code under test, run over every household. The invariants file is that agent's; this
module is the other half. It reads the file and the published raw export and prints, per
invariant, what it checked, what breached, what it only flags, and the unit it counted.

## WHAT IT READS, AND WHY ONLY THAT

The raw export (`company.billing.raw_account_export`): reads, contracted terms, payments, nothing
derived. That module is the runner's only repository import, used only for `--ledger`. A runner
that imported the biller or the pricing tables would share their beliefs and agree with them by
construction, which is how the Explore errors passed every test written by the code's own authors.

## HOW THE FILE'S WORDS ARE READ HERE

Each invariant carries its own predicate in prose, so evaluators are registered by invariant ID.
Five statuses are never "clean":
  UNCHECKABLE    the file says the export cannot answer it, with its reason;
  NOT_IN_EXPORT  the file says it can, but the field it needs is on no period of this export;
  NO_EVALUATOR   an ID this runner has no code for: a new row shows up as unrun, not as passing;
  UNREACHED      an evaluator ran and found nothing it applied to;
  FLAGGED        only the file's `flag` severities fired. A flag is evidence to explain; a
                 BREACH is the file's `breach` severity, and is what the ruling's gate counts.

Readings this runner makes where the file's text leaves a choice, each named where it is used:
  * `tariff_effective_to` is EXCLUSIVE: on the books measured, every successive term starts on the
    previous term's `tariff_effective_to`.
  * an ACCOUNT is one `customer_id`, one fuel. The file's heating-class proxy ("same customer_id
    also holds gas") is read through the export's `billing_account_id`, which both fuels of one
    household share: an electricity account whose billing account also holds gas takes the
    gas-heated band, one whose billing account holds none takes the not-gas-heated band. An
    export without `billing_account_id` falls back to the all-domestic band.
  * the read duty also counts the run from the last actual read to the end of supply: the duty
    runs for as long as the account is supplied.

## THE GATE

The ruling says a breach blocks the publish or is a named, dated exception. `gate` reads the
exceptions register (`DOMAIN_INVARIANT_EXCEPTIONS.yaml`) and names every invariant whose BREACHED
count no valid exception covers. `background/process_run_complete.py` grades every completed run's
book with it and refuses the publish only while the register says `enforce: true`; until the fresh
run's grade lands it is report-only, and the count goes into `docs/reports/DOMAIN_INVARIANTS.md`.
`--strict` returns 1 on any unexcepted BREACH.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import statistics
import sys
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
INVARIANTS_PATH = PROJECT / "docs" / "design" / "DOMAIN_INVARIANTS.yaml"
EXCEPTIONS_PATH = PROJECT / "docs" / "design" / "DOMAIN_INVARIANT_EXCEPTIONS.yaml"
#: What an exception must say to lift anything. One missing and it lifts nothing, and says so.
EXCEPTION_FIELDS = ("invariant", "scope", "reason", "filed", "retired_by")

#: How the raw export spells a reading of the register (the read duty counts a customer's own read).
ACTUAL_READ_TYPES = {"A", "actual", "C", "customer"}
OPENING = "carried_forward"
PREPAYMENT, DIRECT_DEBIT = "prepayment", "direct_debit"
DOMESTIC_SEGMENTS = {"resi", "domestic"}
#: The EPG windows the file's cross-fuel invariant excludes, by its own text.
EPG_FROM, EPG_TO = date(2022, 10, 1), date(2023, 6, 30)


def _d(s) -> date:
    return date.fromisoformat(str(s)[:10])


def _num(v):
    return None if v is None or v == "None" else float(v)


def load_invariants(path: Path = INVARIANTS_PATH) -> list[dict]:
    import yaml
    return yaml.safe_load(path.read_text())["invariants"]


_TALLY = re.compile(r"(\d+) of (\d+) bills paid, (\d+) returned, (\d+) missed")


def load_printed(customers_dir: Path) -> dict[str, dict]:
    """customer_id -> what the customer page prints for it, read from the published per-customer
    files (`site/data/customers/<id>.json`), not rebuilt: the bills as the page renders them, the
    page ledger's dated balances, and each figure its collections steps print. A row whose
    `grades` is `invoice` or `page` reads only this; one graded on the ledger never does."""
    out = {}
    for f in sorted(Path(customers_dir).glob("*.json")):
        try:
            d = json.loads(f.read_text())
        except (json.JSONDecodeError, UnicodeDecodeError):
            continue
        if not isinstance(d, dict):
            continue
        out[f.stem] = {
            "invoices": d.get("invoices"),
            "page_ledger": (d.get("ledger") or {}).get("entries"),
            "page_steps": [e for e in d.get("reaction_chain") or ()
                           if isinstance(e, dict) and str(e.get("event_type", "")).startswith("collections_")],
            "page_totals": {k: v for k, v in (d.get("ledger") or {}).items() if k != "entries"},
            "lifetime_revenue_gbp": d.get("lifetime_revenue_gbp"),
            "usage_monthly": (d.get("consumption") or {}).get("monthly"),
            "meter_type": d.get("meter_type"),
            "commodity": d.get("commodity"),
            "household": d.get("base_account_id"),
            "acquisition_date": d.get("acquisition_date"),
            "profile_class": d.get("profile_class"),
            # "N of D bills paid, R returned, M missed" at the page's as-of date, as the page file
            # carries it (`generate_payment_ledger_data`). Before 2026-11-08 nothing built it here,
            # so INV_PAYMENT_RECORD_RECONCILES_TO_COLLECTIONS_DUE read NOT_IN_EXPORT on every book.
            "payment_record": d.get("payment_record"),
            # The dates the page says supply closed: its timeline's final bills, one per fuel leg.
            # Before 2026-11-08 nothing read them, so no row could grade a closed account's balance.
            "final_bills": sorted(e["date"] for e in d.get("timeline") or ()
                                  if isinstance(e, dict) and e.get("type") == "final_bill" and e.get("date")),
        }
    # The carbon panel is its own file, per household and year, one leg per fuel.
    carbon = Path(customers_dir).parent / "explore_carbon.json"
    if carbon.exists():
        households = (json.loads(carbon.read_text()) or {}).get("households") or {}
        for pr in out.values():
            years = (households.get(pr.get("household")) or {}).get("years") or ()
            legs = {y["year"]: y.get(pr.get("commodity")) for y in years if y.get(pr.get("commodity"))}
            pr["carbon_years"] = {y: leg for y, leg in legs.items() if leg.get("status") == "billed"}
    # The meter type is printed in three more places than the page header: the sample record's
    # `smart_meter` and the cast's "Smart meter" truth row (one per moment of a cast household).
    # `panel_meters` is every claim the household's pages make, as the page spells it.
    sample, cast = (Path(customers_dir).parent / n for n in ("customer_sample.json", "explore_cast.json"))
    sample_rows = (json.loads(sample.read_text()).get("customers") or {}) if sample.exists() else {}
    cast_rows = defaultdict(list)
    for slot in ((json.loads(cast.read_text()).get("slots") or ()) if cast.exists() else ()):
        for m in slot.get("moments") or ():
            for row in m.get("truth") or ():
                if row.get("k") == "Smart meter":
                    cast_rows[slot.get("household")].append(row.get("v"))
    # The cast's estimate runs, each onto the leg its story names ("12 gas bills in a row ...").
    runs = defaultdict(list)
    for slot in ((json.loads(cast.read_text()).get("slots") or ()) if cast.exists() else ()):
        for m in slot.get("moments") or ():
            words = str(m.get("story") or "").split()
            if m.get("kind") == "estimate_run" and len(words) > 1 and words[0].isdigit():
                runs[(slot.get("household"), words[1])].append(
                    {"n": int(words[0]), "iso": m.get("iso"),
                     "never_read": "since the household joined" in str((m.get("gap") or {}).get("truth"))})
    # The cast's "N of D bills paid, R returned, M missed", per moment, on the household's page.
    tallies = defaultdict(list)
    for slot in ((json.loads(cast.read_text()).get("slots") or ()) if cast.exists() else ()):
        for m in slot.get("moments") or ():
            for row in [r for v in m.values() if isinstance(v, list) for r in v if isinstance(r, dict)]:
                hit = _TALLY.match(str(row.get("v") or "")) if row.get("k") == "Payment record" else None
                if hit:
                    tallies[slot.get("household")].append({"iso": m.get("iso"), "missed": int(hit.group(4))})
                    break
    for cid, pr in out.items():
        if cid == pr.get("household") and tallies.get(cid):
            pr["payment_tallies"] = tallies[cid]
        pr["estimate_runs"] = runs.get((pr.get("household"), pr.get("commodity")), [])
        pr["panel_meters"] = {"header": pr.get("meter_type")}
        if cid in sample_rows:
            pr["panel_meters"]["sample"] = sample_rows[cid].get("smart_meter")
        if cid == pr.get("household") and cid in cast_rows:
            pr["panel_meters"]["cast"] = cast_rows[cid]
    return out


#: The bill's own dated record, read from the ledger by name for the rows the raw export cannot
#: answer: it carries no issue date (a bill's demand date under SLC 21BA.1), no window a catch-up
#: says it recovers, and no invoice a payment was posted against. Each field is a date, an amount
#: printed on the bill or a payment received. The one figure the company worked out is
#: `catchup_written_off_gbp`, read as the act it is (what the bill did not demand), never as a bound.
BILL_RECORD_FIELDS = ("invoice_number", "document_type", "issue_date", "due_date", "period_start",
                      "period_end", "total_amount_gbp", "credit_applied_gbp", "catchup_adjustment_gbp",
                      "catchup_raw_delta_gbp", "catchup_written_off_gbp", "catchup_period_start",
                      "catchup_period_end")
PAYMENT_RECORD_FIELDS = ("invoice_number", "payment_date", "amount_gbp", "method", "outcome",
                         "scheme_credit_gbp", "part_paid_gbp", "credit_applied_gbp", "level_dd")


def bill_record(rec: dict) -> dict:
    """One ledger customer's bills and payments, the named fields only."""
    return {"invoices": [{k: i.get(k) for k in BILL_RECORD_FIELDS} for i in rec.get("invoices") or ()],
            "payments": [{k: p.get(k) for k in PAYMENT_RECORD_FIELDS} for p in rec.get("payments") or ()]}


def load_cast_tariffs(cast_path: Path) -> dict[str, list[dict]]:
    """household -> each Explore cast moment that prints a tariff label: its date, kind and every
    label it prints, as (panel, text). A moment prints the supplier panel's "Tariff" row and the
    portal's `tariff`; both are kept, since either can be the one that is wrong."""
    out = defaultdict(list)
    for slot in (json.loads(Path(cast_path).read_text()).get("slots") or ()):
        for m in slot.get("moments") or ():
            labels = [("supplier", r.get("v")) for r in m.get("supplier") or () if r.get("k") == "Tariff"]
            if (m.get("portal") or {}).get("tariff"):
                labels.append(("portal", m["portal"]["tariff"]))
            if labels and m.get("iso") and slot.get("household"):
                out[slot["household"]].append({"iso": m["iso"], "kind": m.get("kind"),
                                               "fuels": slot.get("fuels"), "labels": labels})
    return dict(out)


def load_book(raw_path: Path | None = None, ledger_path: Path | None = None,
              events_path: Path | None = None, printed_path: Path | None = None,
              cast_path: Path | None = None) -> dict[str, dict]:
    """customer_id -> raw export, its `events` (the company's dated acts) beside it where known.
    From a bundle the export wrote, or produced from a ledger here, where each account also carries
    its `bill_record`. With `printed_path`, each account also carries `printed`, what its page shows
    (`load_printed`). With `cast_path` (by default the `explore_cast.json` beside `printed_path`),
    each account also carries its household's `cast_tariffs`."""
    printed = load_printed(printed_path) if printed_path is not None else {}
    if cast_path is None and printed_path is not None:
        cast_path = Path(printed_path).parent / "explore_cast.json"
    cast = load_cast_tariffs(cast_path) if cast_path is not None and Path(cast_path).exists() else {}
    book = _load_raw(raw_path, ledger_path, events_path, printed)
    for cid, raw in book.items():
        moments = cast.get(raw.get("billing_account_id") or cid)
        if moments:
            raw["cast_tariffs"] = moments
    return book


def _load_raw(raw_path, ledger_path, events_path, printed) -> dict[str, dict]:
    if raw_path is not None:
        book = json.loads(raw_path.read_text())
        if events_path is not None:
            for cid, ev in json.loads(events_path.read_text()).items():
                if book.get(cid) is not None:
                    book[cid]["events"] = ev
        for cid, pr in printed.items():
            if book.get(cid) is not None:
                book[cid]["printed"] = pr
        return book
    # load_ledger through the raw export, the runner's one repo import: it reads the plain ledger
    # or, in a checkout that has only the committed one, its gz.
    from company.billing.raw_account_export import (
        account_events,
        derived_leaks,
        load_ledger,
        raw_account,
    )
    ledger = load_ledger(ledger_path)
    out = {}
    for cid, rec in (ledger.get("customers") or {}).items():
        r, ev = raw_account(cid, rec), account_events(cid, rec)
        leaks = derived_leaks(r) + derived_leaks(ev)
        if leaks:
            raise ValueError("the raw export for {} carries derived fields: {}".format(cid, leaks[:3]))
        out[cid] = dict(r, events=ev, bill_record=bill_record(rec),
                        **({"printed": printed[cid]} if cid in printed else {}))
    return out


# ── the book, read as accounts ──────────────────────────────────────────────────────────────

class Account:
    def __init__(self, cid: str, raw: dict):
        self.cid, self.segment = cid, raw.get("segment")
        self.billing_account = raw.get("billing_account_id")
        self.periods = sorted(raw.get("periods", ()), key=lambda p: p["period_start"])
        self.fuel = self.periods[0]["commodity"] if self.periods else None
        self.payments = sorted((p for p in raw.get("payments", ()) if p.get("payment_date")),
                               key=lambda p: p["payment_date"])
        self.adjustments = raw.get("adjustments") or ()
        # The company's dated acts (`raw_account_export.account_events`), where the book has them.
        events = raw.get("events") or {}
        self.bills = events.get("bills") or ()
        self.journeys = events.get("collections_journeys") or ()
        self.renewals = events.get("renewal_offers") or ()
        # None, not empty, on a book whose run predates the SLC 22C statement.
        self.notices = events.get("renewal_notices")
        # What the page prints (`load_printed`); None where the book was read without it.
        self.printed = raw.get("printed")
        # The bill's own dated record (`bill_record`), where the book was read from a ledger.
        self.bill_record = raw.get("bill_record")
        # The Explore cast's printed tariff labels for this account's household (`load_cast_tariffs`).
        self.cast_tariffs = raw.get("cast_tariffs")
        self.registers = {r.get("register_id") for p in self.periods for r in p.get("reads", ())}
        self.start = _d(self.periods[0]["period_start"]) if self.periods else None
        self.end = _d(self.periods[-1]["period_end"]) if self.periods else None

    @property
    def domestic(self) -> bool:
        return self.segment in DOMESTIC_SEGMENTS

    def methods_between(self, a: date, b: date) -> set:
        return {p.get("payment_method") for p in self.payments if a <= _d(p["payment_date"]) <= b}

    @property
    def prepayment(self) -> bool:
        return any(p.get("payment_method") == PREPAYMENT for p in self.payments)

    def terms(self):
        """Each distinct contracted term once, its end exclusive, open terms ending with supply."""
        seen = {}
        for p in self.periods:
            regs = {r.get("register_id") for r in p.get("reads", ())}
            for t in p.get("contracted_terms") or ():
                key = (t["tariff_effective_from"], t.get("tariff_effective_to"), t.get("tariff_type"))
                if key not in seen:
                    end = (_d(t["tariff_effective_to"]) - timedelta(days=1)
                           if t.get("tariff_effective_to") else self.end)
                    seen[key] = dict(t, _from=_d(t["tariff_effective_from"]), _last=end,
                                     _registers=set())
                seen[key]["_registers"] |= regs
        return list(seen.values())


def period_kwh(p: dict) -> float | None:
    """Closing minus opening read, summed over registers; the exported volume where no pair exists."""
    by_reg = defaultdict(list)
    for r in p.get("reads", ()):
        by_reg[r.get("register_id")].append(r)
    total, pairs = 0.0, 0
    for reads in by_reg.values():
        opening = [r for r in reads if r.get("read_type") == OPENING]
        closing = [r for r in reads if r.get("read_type") != OPENING]
        if opening and closing:
            total += float(closing[-1]["read_kwh"]) - float(opening[0]["read_kwh"])
            pairs += 1
    if pairs:
        # The period's own use: after an estimated run the reads also span the catch-up (§13).
        return total - (_num(p.get("catchup_kwh")) or 0.0)
    return _num(p.get("consumption_kwh"))


class Tally:
    def __init__(self, unit: str):
        self.unit, self.checked, self.unbounded = unit, 0, 0
        self.breaches, self.flags = [], []

    def hit(self, severity: str, where: str, value, bound, side: str):
        (self.breaches if severity == "breach" else self.flags).append(
            {"where": where, "value": value, "bound": bound, "side": side})

    def band(self, where, value, lower, upper, *, below="breach", above="breach",
             tol_rel=0.0, tol_abs=0.0):
        """One two-sided check. A side with no bound is not checked; neither bound is UNBOUNDED."""
        if lower is None and upper is None:
            self.unbounded += 1
            return
        self.checked += 1
        if value is None:
            self.hit("breach", where, None, (lower, upper), "missing")
        elif lower is not None and value < lower - tol_abs:
            self.hit(below, where, value, lower, "below")
        elif upper is not None and value > upper * (1 + tol_rel) + tol_abs:
            self.hit(above, where, value, upper, "above")


def _rows(inv) -> list[dict]:
    return [dict(r, _from=_d(r["from"]), _to=_d(r["to"])) for r in inv.get("rows") or ()
            if r.get("from") and r.get("to")]


def _row_on(rows, on: date):
    return next((r for r in rows if r["_from"] <= on <= r["_to"]), None)


def _tol(inv, key) -> float:
    return float((inv.get("tolerance") or {}).get(key) or 0.0)


def _upper_for_methods(row: dict, methods: set):
    """The file's column rule: any prepayment -> prepayment; all DD -> DD; else standard credit;
    no payments in the window -> the largest of the three."""
    cols = {"dd": _num(row.get("upper")), "sc": _num(row.get("upper_standard_credit")),
            "pp": _num(row.get("upper_prepayment"))}
    methods = methods - {None}
    if not methods:
        known = [v for v in cols.values() if v is not None]
        return max(known) if known else None
    if PREPAYMENT in methods:
        return cols["pp"] if cols["pp"] is not None else cols["dd"]
    if methods == {DIRECT_DEBIT}:
        return cols["dd"]
    return cols["sc"] if cols["sc"] is not None else cols["dd"]


# ── evaluators, by invariant ID ─────────────────────────────────────────────────────────────

def _svt_term_windows(inv, book, fuel, meter):
    """(account, term, row) for every SVT term and every cap-window row the term overlaps."""
    rows = _rows(inv)
    for a in book:
        if a.fuel != fuel or not a.domestic:
            continue
        for t in a.terms():
            if t.get("tariff_type") != "svt" or t["_last"] is None:
                continue
            # The meter class is the term's own: the registers its periods print. A household that
            # changes meter mid-account has an SVT spell of each class (SLC 28AD grades by tariff).
            # A term whose periods print no read has no class of its own; it takes the account's.
            n = len(t["_registers"] or a.registers)
            if meter == "single" and n != 1 or meter == "multi" and n < 2:
                continue
            for row in rows:
                if t["_from"] <= row["_to"] and t["_last"] >= row["_from"]:
                    yield a, t, row


def ev_unit_rate_svt_elec(inv, book):
    tally = Tally("SVT term x cap window it overlaps (single-register electricity)")
    tol = _tol(inv, "upper_relative")
    for a, t, row in _svt_term_windows(inv, book, "electricity", "single"):
        upper = _upper_for_methods(row, a.methods_between(row["_from"], row["_to"]))
        tally.band("{} {} from {}".format(a.cid, row["from"], t["tariff_effective_from"]),
                   _num(t.get("unit_rate_p_per_kwh")), _num(row.get("lower")), upper,
                   below="flag", above="breach", tol_rel=tol)
    return tally


def ev_unit_rate_svt_elec_pre_cap(inv, book):
    tally = Tally("SVT term x pre-cap half-year it overlaps (single-register electricity)")
    for a, t, row in _svt_term_windows(inv, book, "electricity", "single"):
        tally.band("{} {} from {}".format(a.cid, row["from"], t["tariff_effective_from"]),
                   _num(t.get("unit_rate_p_per_kwh")), _num(row.get("lower")), None, below="flag")
    return tally


def ev_unit_rate_svt_gas(inv, book):
    """The electricity column rule, since the commons carries gas per payment method (2026-10-27).
    Under the commodity floor is a flag; a rate that is not positive stays a breach."""
    tally = Tally("SVT term x cap window it overlaps (gas)")
    tol = _tol(inv, "upper_relative")
    for a, t, row in _svt_term_windows(inv, book, "gas", None):
        rate = _num(t.get("unit_rate_p_per_kwh"))
        where = "{} {} from {}".format(a.cid, row["from"], t["tariff_effective_from"])
        if rate is not None and rate <= 0:
            tally.band(where, rate, 0.0, None, tol_abs=-1e-12)
            continue
        upper = _upper_for_methods(row, a.methods_between(row["_from"], row["_to"]))
        tally.band(where, rate, _num(row.get("lower")), upper, below="flag", tol_rel=tol)
    return tally


def ev_unit_rate_svt_gas_pre_cap(inv, book):
    tally = Tally("SVT term x pre-cap half-year it overlaps (gas)")
    for a, t, row in _svt_term_windows(inv, book, "gas", None):
        rate = _num(t.get("unit_rate_p_per_kwh"))
        where = "{} {} from {}".format(a.cid, row["from"], t["tariff_effective_from"])
        if rate is not None and rate <= 0:
            tally.band(where, rate, 0.0, None, tol_abs=-1e-12)
        else:
            tally.band(where, rate, _num(row.get("lower")), None, below="flag")
    return tally


def ev_unit_rate_svt_elec_multi(inv, book):
    """The term's single rate is read as the tariff's assumed-split blend; where the term carries the
    peak/off-peak or Economy 7 Day/Night pair, that pair is weighted 0.58/0.42 as the file says
    (SLC 28AD.36(a))."""
    tally = Tally("SVT term x cap window it overlaps (multi-register electricity)")
    tol = _tol(inv, "upper_relative")
    for a, t, row in _svt_term_windows(inv, book, "electricity", "multi"):
        rate = _num(t.get("unit_rate_p_per_kwh"))
        pair = {x["register_label"]: x["unit_rate_p_per_kwh"] for x in t.get("tou_unit_rates") or ()}
        if "Peak" in pair and "Off-peak" in pair:
            rate = 0.58 * pair["Peak"] + 0.42 * pair["Off-peak"]
        elif "Day" in pair and "Night" in pair:
            rate = 0.58 * pair["Day"] + 0.42 * pair["Night"]
        tally.band("{} {} from {}".format(a.cid, row["from"], t["tariff_effective_from"]),
                   rate, None, _num(row.get("upper")), tol_rel=tol)
    return tally


def ev_unit_rate_fixed(inv, book, pre_cap_rows=(), gas_rows=()):
    """Floor of the window the fix was STRUCK in, over the whole term (flag). A fix struck before
    2019 takes the pre-cap back-cast floor, the same quantity for that window. Gas reads the gas SVT
    rows' commodity floor (the commons has carried it since 2026-10-27); a gas fix struck where no
    gas row covers it is graded positive only."""
    tally = Tally("fixed term, graded once at the window it was struck in")
    rows = _rows(inv) + list(pre_cap_rows)
    for a in book:
        if not a.domestic:
            continue
        for t in a.terms():
            if t.get("tariff_type") != "fixed":
                continue
            rate = _num(t.get("unit_rate_p_per_kwh"))
            where = "{} {} fixed from {}".format(a.cid, a.fuel, t["tariff_effective_from"])
            if a.fuel == "gas":
                row = _row_on(gas_rows, t["_from"])
                if row is None:
                    tally.band(where, rate, 0.0, None, tol_abs=-1e-12)
                    continue
            else:
                row = _row_on(rows, t["_from"])
            tally.band(where, rate, None if row is None else _num(row.get("lower")), None,
                       below="flag")
    return tally


def _sc_periods(inv, book, fuel, tariff):
    rows = _rows(inv)
    for a in book:
        if (fuel and a.fuel != fuel) or not a.domestic:
            continue
        for p in a.periods:
            kinds = {t.get("tariff_type") for t in p.get("contracted_terms") or ()}
            if tariff not in kinds:
                continue
            yield a, p, _row_on(rows, _d(p["period_start"]))


def _sc_tol(inv, p) -> float:
    """The per-day tolerance, or a penny over the period where the file gives one: the bill rounds
    the period's charge to the penny and prints the shortest per-day rate that reproduces it."""
    per_period, days = _tol(inv, "upper_absolute_gbp_per_period"), _num(p.get("days_in_period"))
    per_day = _tol(inv, "upper_absolute_gbp_per_day")
    return max(per_day, per_period / days) if per_period and days else per_day


def ev_standing_charge_svt_elec(inv, book):
    tally = Tally("SVT bill period (electricity)")
    for a, p, row in _sc_periods(inv, book, "electricity", "svt"):
        if row is None:
            continue
        upper = _upper_for_methods(row, a.methods_between(row["_from"], row["_to"]))
        tally.band("{} {}".format(a.cid, p["period_start"]), _num(p.get("standing_charge_gbp_per_day")),
                   _num(row.get("lower")), upper, tol_abs=_sc_tol(inv, p))
    return tally


def ev_standing_charge_svt_gas(inv, book):
    tally = Tally("SVT bill period (gas; ceiling in DD-only windows)")
    for a, p, row in _sc_periods(inv, book, "gas", "svt"):
        if row is None:
            continue
        dd_only = a.methods_between(row["_from"], row["_to"]) - {None} == {DIRECT_DEBIT}
        tally.band("{} {}".format(a.cid, p["period_start"]), _num(p.get("standing_charge_gbp_per_day")),
                   _num(row.get("lower")), _num(row.get("upper")) if dd_only else None,
                   tol_abs=_sc_tol(inv, p))
    return tally


def ev_standing_charge_fixed(inv, book):
    tally = Tally("fixed bill period")
    for a in book:
        if not a.domestic:
            continue
        for p in a.periods:
            if "fixed" in {t.get("tariff_type") for t in p.get("contracted_terms") or ()}:
                tally.band("{} {} {}".format(a.cid, a.fuel, p["period_start"]),
                           _num(p.get("standing_charge_gbp_per_day")), _num(inv.get("lower")),
                           _num(inv.get("upper")))
    return tally


def account_years(book, fuel):
    """(account, year, kWh) for calendar years an account was supplied in full with a volume for
    every period. The file asks for complete 365-day runs; a calendar year is one such run."""
    for a in book:
        if a.fuel != fuel or not a.domestic:
            continue
        by_year = defaultdict(lambda: [0, 0.0, True])
        for p in a.periods:
            y = by_year[_d(p["period_start"]).year]
            y[0] += int(p.get("days_in_period") or 0)
            kwh = period_kwh(p)
            if kwh is None:
                y[2] = False
            else:
                y[1] += kwh
        for year, (days, kwh, complete) in sorted(by_year.items()):
            if complete and days >= 365:
                yield a, year, kwh


def _binomial_upper(n: int, p: float, z: float = 3.09) -> float:
    """One-sided 99.9% normal-approximation upper bound on a share, for the file's book-level check."""
    return p + z * math.sqrt(p * (1 - p) / n) if n else 1.0


def _heating_band(inv, a, gas_billing_accounts):
    """The flag band for this account's heating class (the runner's reading, module docstring)."""
    bands = inv.get("flag_bands") or ()

    def starting(prefix):
        return next((b for b in bands if str(b.get("class", "")).startswith(prefix)), None)

    every = starting("all") or {}
    if a.fuel != "electricity" or not a.billing_account:
        return every
    cls = starting("gas-heated") if a.billing_account in gas_billing_accounts else starting("gas not")
    # a class band carries only its own percentiles; the 500 kWh floor is the all-domestic band's
    return dict(every, **(cls or {}))


def _annual_use(inv, book, fuel, hard_flag_upper=None):
    tally = Tally("complete calendar account-year ({})".format(fuel))
    gas_billing_accounts = {a.billing_account for a in book if a.fuel == "gas" and a.billing_account}
    years = list(account_years(book, fuel))
    above_p99 = 0
    for a, year, kwh in years:
        band = _heating_band(inv, a, gas_billing_accounts)
        where = "{} {} {:.0f} kWh".format(a.cid, year, kwh)
        tally.band(where, kwh, _num(inv.get("lower")), _num(inv.get("upper")))
        lo, hi = _num(band.get("flag_lower")), _num(band.get("flag_upper_p99"))
        if lo is not None and kwh < lo:
            tally.hit("flag", where, kwh, lo, "below the flag band")
        if hi is not None and kwh > hi:
            above_p99 += 1
            tally.hit("flag", where, kwh, hi, "above the class p99")
        if hard_flag_upper is not None and kwh > hard_flag_upper:
            tally.hit("flag", where, kwh, hard_flag_upper, "above the hard flag")
    if years and any(b.get("flag_upper_p99") is not None for b in inv.get("flag_bands") or ()):
        share, bound = above_p99 / len(years), _binomial_upper(len(years), 0.01)
        tally.book = {"above_p99": above_p99, "of": len(years), "share": round(share, 4),
                      "upper_999": round(bound, 4), "flag": share > bound}
    return tally


def ev_annual_use_elec(inv, book):
    return _annual_use(inv, book, "electricity")


def ev_annual_use_gas(inv, book):
    return _annual_use(inv, book, "gas",
                       hard_flag_upper=_num((inv.get("hard_flag") or {}).get("upper")))


def _year_registers(a: Account, year: int) -> set:
    """The registers this account-year's own periods print: a household that moved to a two-rate
    meter in a later year is single-rate in the years before it (the pooled set classed it as
    multi-rate for its whole life)."""
    return {r.get("register_id") for p in a.periods if _d(p["period_start"]).year == year
            for r in p.get("reads", ())}


def ev_annual_use_book_median(inv, book):
    """Per TDCV row: the median of complete account-years whose midpoint (1 July) falls in the
    row, with its order-statistic 95% CI; a breach only if the whole CI lies outside [low, high]."""
    tally = Tally("TDCV row x fuel class (book median)")
    years = {"gas": list(account_years(book, "gas")), "electricity": list(account_years(book, "electricity"))}
    for row in _rows(inv):
        cls = str(row.get("class", ""))
        fuel = "gas" if cls.startswith("gas") else "electricity"
        multi = "multi" in cls
        xs = sorted(kwh for a, y, kwh in years[fuel]
                    if row["_from"] <= date(y, 7, 1) <= row["_to"]
                    and (fuel == "gas" or (len(_year_registers(a, y)) >= 2) == multi))
        where = "{} {}..{} n={}".format(cls, row["from"], row["to"], len(xs))
        if len(xs) < 10:
            tally.unbounded += 1
            continue
        n = len(xs)
        k = max(0, int(n / 2 - 1.96 * math.sqrt(n) / 2))
        ci = (xs[k], xs[min(n - 1, n - 1 - k)])
        lo, hi = _num(row.get("lower")), _num(row.get("upper"))
        tally.checked += 1
        median = xs[n // 2]
        if lo is not None and ci[1] < lo:
            tally.hit("breach", where, median, lo, "below (whole CI {:.0f}-{:.0f})".format(*ci))
        elif hi is not None and ci[0] > hi:
            tally.hit("breach", where, median, hi, "above (whole CI {:.0f}-{:.0f})".format(*ci))
    return tally


def ev_read_duty_annual(inv, book):
    tally = Tally("credit account (prepayment excluded): longest run without an actual read")
    upper = _num(inv.get("upper")) + _tol(inv, "upper_days")
    for a in book:
        if not a.domestic or a.prepayment or not a.periods:
            continue
        actual = sorted({_d(r["read_date"]) for p in a.periods for r in p.get("reads", ())
                         if r.get("read_type") in ACTUAL_READ_TYPES})
        marks = [a.start] + [x for x in actual if a.start <= x <= a.end] + [a.end]
        gap = max((y - x).days for x, y in zip(marks, marks[1:]))
        tally.band("{} {} {}..{}".format(a.cid, a.fuel, a.start, a.end), gap, None, upper, above="flag")
    return tally


def ev_settlement_actual_share(inv, book):
    """Book-level: of electricity kWh in periods ending at least 14 months before the export's end,
    the share in periods ending on or before the account's latest actual read."""
    tally = Tally("book (electricity kWh)")
    ends = [a.end for a in book if a.end]
    if not ends:
        return tally
    cutoff = max(ends) - timedelta(days=426)
    bounded = total = 0.0
    for a in book:
        if a.fuel != "electricity":
            continue
        actual = [_d(r["read_date"]) for p in a.periods for r in p.get("reads", ())
                  if r.get("read_type") in ACTUAL_READ_TYPES]
        last = max(actual) if actual else None
        for p in a.periods:
            if _d(p["period_end"]) > cutoff:
                continue
            kwh = max(0.0, period_kwh(p) or 0.0)
            total += kwh
            if last is not None and _d(p["period_end"]) <= last:
                bounded += kwh
    if not total:
        return tally                                  # no kWh old enough to have settled: unreached
    share = bounded / total
    tally.band("book share {:.4f} of {:.0f} kWh".format(share, total), share,
               _num(inv.get("lower")), _num(inv.get("upper")), below="flag")
    return tally


def ev_bill_twice_yearly(inv, book):
    tally = Tally("bill period of a domestic credit account")
    for a in book:
        if not a.domestic or a.prepayment:
            continue
        for p in a.periods:
            tally.band("{} {} {}".format(a.cid, a.fuel, p["period_start"]), p.get("days_in_period"),
                       _num(inv.get("lower")), _num(inv.get("upper")), above="flag")
    return tally


def ev_opening_read(inv, book):
    """The opening read is a TYPED read in the first period, before its closing read.

    The export dates a `carried_forward` read on every period_start, the first included, where there
    is no previous period to carry from: grading it made this row 0 days on every account (1,293 of
    1,293 on the 1691ec0ecd book, two blind readers, e6de8acf7). Measuring to the first typed read
    instead measures the first CLOSING read, a month in. So an account whose first period opens
    only on the carried-forward read has no opening read in the record, and is flagged as that."""
    tally = Tally("account: days from first period_start to its typed opening read")
    rows = {r.get("commodity"): r for r in inv.get("rows") or ()}
    for a in book:
        row = rows.get(a.fuel)
        if row is None or not a.periods:
            continue
        first = a.periods[0]
        typed = [_d(r["read_date"]) for r in first.get("reads", ())
                 if r.get("read_type") != OPENING and r.get("read_date")
                 and _d(r["read_date"]) < _d(first["period_end"])]
        where = "{} {}".format(a.cid, a.start)
        if not typed:
            tally.checked += 1
            tally.hit("flag", where, None, None, "not in the record: the first period opens on the "
                      "export's carried-forward read, and no typed opening read precedes its close")
            continue
        tally.band(where, (min(typed) - a.start).days,
                   _num(row.get("lower")), _num(row.get("upper")), below="flag", above="flag")
    return tally


def _months(a: Account):
    by = defaultdict(set)
    for p in a.payments:
        by[p["payment_date"][:7]].add(p.get("payment_method"))
    return by


def ev_ppm_dd_concurrent(inv, book):
    tally = Tally("account")
    for a in book:
        both = sorted(m for m, ms in _months(a).items() if {PREPAYMENT, DIRECT_DEBIT} <= ms)
        tally.checked += 1
        run = best = 0
        prev = None
        for m in both:
            y, mo = map(int, m.split("-"))
            run = run + 1 if prev == (y, mo - 1) or prev == (y - 1, 12) and mo == 1 else 1
            best, prev = max(best, run), (y, mo)
        if best >= 2:
            tally.hit("breach", a.cid, best, 1, "consecutive months paying by both")
        elif best == 1:
            tally.hit("flag", a.cid, best, 0, "a month paying by both")
    return tally


def ev_payment_amount_sign(inv, book):
    """DD and prepayment payments are positive. A payment with no amount is a breach; a negative DD is
    reported as a flag, because the file names the export's encoding of a DD return as unknown."""
    tally = Tally("DD or prepayment payment")
    for a in book:
        for p in a.payments:
            if p.get("payment_method") not in (DIRECT_DEBIT, PREPAYMENT):
                continue
            amt = _num(p.get("payment_amount_gbp"))
            where = "{} {} {}".format(a.cid, p["payment_date"], p.get("payment_method"))
            tally.checked += 1
            if amt is None:
                tally.hit("breach", where, None, 0, "no amount")
            elif amt <= 0:
                tally.hit("flag" if p.get("payment_method") == DIRECT_DEBIT else "breach",
                          where, amt, 0, "not positive")
    return tally


def ev_dd_cadence(inv, book):
    tally = Tally("account-month with a DD payment")
    for a in book:
        counts = defaultdict(int)
        for p in a.payments:
            if p.get("payment_method") == DIRECT_DEBIT:
                counts[p["payment_date"][:7]] += 1
        for m, n in counts.items():
            tally.band("{} {}".format(a.cid, m), n, None, _num(inv.get("upper")), above="flag")
    return tally


def ev_dd_step_change(inv, book):
    tally = Tally("successive pair of positive DD collections")
    for a in book:
        dds = [p for p in a.payments if p.get("payment_method") == DIRECT_DEBIT
               and (_num(p.get("payment_amount_gbp")) or 0) > 0]
        for x, y in zip(dds, dds[1:]):
            ratio = _num(y["payment_amount_gbp"]) / _num(x["payment_amount_gbp"])
            tally.band("{} {}->{}".format(a.cid, x["payment_date"], y["payment_date"]), round(ratio, 3),
                       None, _num(inv.get("upper")), above="flag")
    return tally


#: The published England and Wales calendar, read here from the commons and not through the world's
#: or the company's reading of it (`simulation.bacs_processing_day`, `company.compliance.working_days`).
BANK_HOLIDAYS_PATH = (PROJECT / "docs" / "domain_artefact_library" / "regulatory"
                      / "england_and_wales_bank_holidays.json")


def _bank_holiday_dates() -> frozenset:
    return frozenset(_d(h["date"]) for h in json.loads(BANK_HOLIDAYS_PATH.read_text())["holidays"])


def _non_processing_kind(d: date, bank_holiday_dates: frozenset) -> str | None:
    """None on a Bacs processing day; else what kind of non-processing day it is."""
    if d.weekday() == 5:
        return "saturday"
    if d.weekday() == 6:
        return "sunday"
    return "bank_holiday" if d in bank_holiday_dates else None


def ev_dd_on_a_processing_day(inv, book):
    """Every DD received is dated on a Bacs processing day (Mon-Fri, not an E&W bank holiday)."""
    holidays = _bank_holiday_dates()
    tally = Tally("direct debit collection")
    for a in book:
        for p in a.payments:
            if p.get("payment_method") != DIRECT_DEBIT:
                continue
            tally.checked += 1
            kind = _non_processing_kind(_d(p["payment_date"]), holidays)
            if kind:
                tally.hit("breach", "{} {}".format(a.cid, p["payment_date"]), kind, "processing day",
                          kind)
    return tally


def ev_first_dd_not_before_supply(inv, book):
    """An account whose first payment is a DD (a mandate from the start) takes it no earlier than its
    supply start, the first period's start. More than 3 days before is a breach, 1-3 days a flag, and
    more than `upper` days after a flag, as the file says."""
    tally = Tally("account paying by direct debit from its first payment")
    upper = _num(inv.get("upper"))
    for a in book:
        if not a.payments or a.start is None or a.payments[0].get("payment_method") != DIRECT_DEBIT:
            continue
        delta = (_d(a.payments[0]["payment_date"]) - a.start).days
        tally.checked += 1
        where = "{} first DD {} supply {}".format(a.cid, a.payments[0]["payment_date"], a.start)
        if delta < -3:
            tally.hit("breach", where, delta, 0, "before supply")
        elif delta < 0:
            tally.hit("flag", where, delta, 0, "1-3 days before supply")
        elif upper is not None and delta > upper:
            tally.hit("flag", where, delta, upper, "late first collection")
    return tally

def ev_fuel_identifier(inv, book):
    tally = Tally("bill period")
    for a in book:
        for p in a.periods:
            ok = ((p["commodity"] == "electricity" and p.get("mpan") and not p.get("mprn"))
                  or (p["commodity"] == "gas" and p.get("mprn") and not p.get("mpan")))
            tally.checked += 1
            if not ok:
                tally.hit("breach", "{} {}".format(a.cid, p["period_start"]), p["commodity"], None,
                          "wrong supply-point identifier")
    return tally


def ev_gas_single_register(inv, book):
    tally = Tally("gas meter (account x meter_serial)")
    for a in book:
        if a.fuel != "gas":
            continue
        regs = defaultdict(set)
        for p in a.periods:
            regs[p.get("meter_serial")] |= {r.get("register_id") for r in p.get("reads", ())}
        for serial, rs in regs.items():
            tally.band("{} {}".format(a.cid, serial), len(rs), 1, 1)
    return tally


#: Cubic metres in a hundred cubic feet (100 x 0.3048^3, a unit identity) and MJ in a kWh.
M3_PER_HCF, MJ_PER_KWH = 100 * 0.3048 ** 3, 3.6


def ev_gas_read_is_a_volume(inv, book):
    """Each gas period's reads hold a volume in m3 or hcf, it carries the CV and correction factor it
    was converted at, and the kWh its reads span is that volume converted within print precision.

    Tolerance, from what the record prints: two kWh reads at 1dp, two volume reads at 3dp, the CV at
    1dp and the factor at 5dp. The row's own predicate counts no volume rounding; this export prints
    the register to 3dp, so its half-unit at each end is added rather than ignored."""
    tally = Tally("gas read/bill record (one period's register advance)")
    for a in book:
        if a.fuel != "gas":
            continue
        for p in a.periods:
            reads = [r for r in p.get("reads", ()) if r.get("read_kwh") is not None]
            if len(reads) < 2:
                continue
            where = "{} {}".format(a.cid, p.get("period_end"))
            opening = next((r for r in reads if r.get("read_type") == OPENING), None)
            closing = next((r for r in reads if r.get("read_type") != OPENING), None)
            unit = closing.get("read_unit") if closing else None
            cv, cf = _num(p.get("calorific_value_mj_per_m3")), _num(p.get("correction_factor"))
            # The row's severities: a register with no volume, or a flag that disagrees with its
            # unit, is a breach; a volume present without the CV or factor it converted at, a flag.
            if (opening is None or unit not in ("m3", "hcf")
                    or opening.get("read_volume") is None or closing.get("read_volume") is None
                    or p.get("imperial_meter", unit == "hcf") != (unit == "hcf")):
                tally.band(where, None, 0.0, 0.0)
                continue
            if cv is None or cf is None:
                tally.checked += 1
                tally.hit("flag", where, None, (0.0, 0.0), "conversion fields missing")
                continue
            volume = float(closing["read_volume"]) - float(opening["read_volume"])
            computed = volume * (M3_PER_HCF if unit == "hcf" else 1.0) * cf * cv / MJ_PER_KWH
            spanned = float(closing["read_kwh"]) - float(opening["read_kwh"])
            per_m3 = cf * cv / MJ_PER_KWH * (M3_PER_HCF if unit == "hcf" else 1.0)
            tol = (2 * 0.05 + abs(computed) * (0.05 / cv + 0.000005 / cf) + 2 * 0.0005 * per_m3)
            tally.band(where, spanned - computed, -tol, tol)
    return tally


#: An Economy 7 meter's register labels, and the profile class that registers one.
E7_LABELS = frozenset({"Day", "Night"})
E7_PROFILE_CLASS = 2


def _printed_labels(p: dict) -> set:
    """The register labels a period prints: its registers where it has more than one, else its reads'."""
    labels = {r.get("register_label") for r in p.get("registers") or ()}
    labels |= {r.get("register_label") for r in p.get("reads", ())}
    return labels - {None}


def ev_e7_meter_two_registers(inv, book):
    """The row's partition: PC2 printing no Day/Night breaches, one of the two flags; PC1 printing
    either breaches. Gas, other or no class, a Peak/Off-peak period and a period printing no
    register label are not graded."""
    tally = Tally("electricity period on profile class 1 or 2")
    for a in book:
        if a.fuel != "electricity":
            continue
        for p in a.periods:
            pc, labels = p.get("profile_class"), _printed_labels(p)
            if pc not in (1, E7_PROFILE_CLASS) or not labels or labels & {"Peak", "Off-peak"}:
                continue
            tally.checked += 1
            where = "{} {} PC{} {}".format(a.cid, p["period_start"], pc, sorted(labels))
            e7 = labels & E7_LABELS
            if pc == E7_PROFILE_CLASS and not e7:
                tally.hit("breach", where, sorted(labels), sorted(E7_LABELS), "single-rate on an E7 meter")
            elif pc == E7_PROFILE_CLASS and len(e7) == 1:
                tally.hit("flag", where, sorted(labels), sorted(E7_LABELS), "one of the two E7 registers")
            elif pc == 1 and e7:
                tally.hit("breach", where, sorted(labels), "no Day/Night", "E7 registers on PC1")
    return tally


def ev_cross_fuel_price_scale(inv, book, gas_rows=(), elec_rows=()):
    """SVT gas within the gas row's ceiling; SVT electricity above the electricity floor outside the
    EPG windows. The file gives this no severity, so it is read as a breach."""
    tally = Tally("SVT term x cap window it overlaps (both fuels)")
    for a in book:
        if not a.domestic:
            continue
        rows = gas_rows if a.fuel == "gas" else elec_rows
        for t in a.terms():
            if t.get("tariff_type") != "svt" or t["_last"] is None:
                continue
            for row in rows:
                if not (t["_from"] <= row["_to"] and t["_last"] >= row["_from"]):
                    continue
                rate = _num(t.get("unit_rate_p_per_kwh"))
                where = "{} {} {}".format(a.cid, a.fuel, row["from"])
                if a.fuel == "gas":
                    tally.band(where, rate, None, _num(row.get("upper")), tol_rel=0.005)
                elif not (EPG_FROM <= row["_from"] <= EPG_TO):
                    tally.band(where, rate, _num(row.get("lower")), None)
    return tally


def ev_periods_contiguous(inv, book):
    """Inclusive ends, as the export's own days_in_period shows; a gap or overlap is a breach.

    A period a later bill names as taken up by its catch-up (`held_periods_reconciled`) is billed,
    on that later bill, so it is one of the account's periods here."""
    tally = Tally("bill period (day count) and successive pair (contiguity)")
    for a in book:
        for p in a.periods:
            span = (_d(p["period_end"]) - _d(p["period_start"])).days + 1
            tally.band("{} {} days".format(a.cid, p["period_start"]), p.get("days_in_period"), span, span)
        spans = sorted(a.periods + [h for p in a.periods for h in p.get("held_periods_reconciled", ())],
                       key=lambda p: p["period_start"])
        for x, y in zip(spans, spans[1:]):
            step = (_d(y["period_start"]) - _d(x["period_end"])).days
            tally.band("{} {}->{}".format(a.cid, x["period_end"], y["period_start"]), step, 1, 1)
    return tally


def ev_back_billing(inv, book):
    """The file's PROXY, as a flag: (a) a period longer than 365 days; (b) a catch-up period, closed
    by an actual read more than 365 days after the previous one, charging more than its days at the
    account's prior actual-to-actual daily average (the export carries no adjustments to offset)."""
    tally = Tally("bill period of a domestic account from 2018-05-01")
    for a in book:
        if not a.domestic:
            continue
        last_actual, prior_kwh, prior_days = a.start, 0.0, 0
        for p in a.periods:
            ps, pe = _d(p["period_start"]), _d(p["period_end"])
            kwh = period_kwh(p) or 0.0
            actual = any(r.get("read_type") in ACTUAL_READ_TYPES for r in p.get("reads", ()))
            if pe >= date(2018, 5, 1):
                tally.checked += 1
                where = "{} {} {}".format(a.cid, a.fuel, p["period_start"])
                if int(p.get("days_in_period") or 0) > 365:
                    tally.hit("flag", where, p["days_in_period"], 365, "period over a year")
                elif actual and (pe - last_actual).days > 365 and prior_days:
                    # Inclusive, like prior_days: an exclusive count fell a day short every time.
                    expected = ((pe - ps).days + 1) * prior_kwh / prior_days
                    if kwh > expected:
                        tally.hit("flag", where, round(kwh, 1), round(expected, 1),
                                  "catch-up after {} days unread".format((pe - last_actual).days))
            if actual:
                if (pe - last_actual).days <= 365:
                    prior_kwh += kwh
                    prior_days += (pe - ps).days + 1
                last_actual = pe
    return tally


def ev_consumption_non_negative(inv, book):
    tally = Tally("register-period")
    for a in book:
        for p in a.periods:
            by_reg = defaultdict(list)
            for r in p.get("reads", ()):
                by_reg[(r.get("register_id"), r.get("register_label"))].append(r)
            # A multi-register period exports each register's share of the catch-up.
            shares = {r.get("register_id"): _num(r.get("catchup_kwh")) or 0.0
                      for r in p.get("registers") or ()}
            for (reg, label), reads in by_reg.items():
                if "export" in str(label).lower():
                    continue
                opening = [r for r in reads if r.get("read_type") == OPENING]
                closing = [r for r in reads if r.get("read_type") != OPENING]
                if opening and closing:
                    # Less the catch-up: an over-estimated run's actual read sits below the last
                    # estimate, which is the estimate's error and not the meter running back.
                    tally.band("{} {} reg {}".format(a.cid, p["period_start"], reg),
                               round(float(closing[-1]["read_kwh"]) - float(opening[0]["read_kwh"])
                                     - (shares[reg] if reg in shares
                                        else _num(p.get("catchup_kwh")) or 0.0), 3),
                               0.0, None)
    return tally


def ev_read_monotonic(inv, book):
    tally = Tally("successive pair of actual reads on one register")
    for a in book:
        reads = defaultdict(list)
        for p in a.periods:
            for r in p.get("reads", ()):
                if r.get("read_type") in ACTUAL_READ_TYPES:
                    reads[(p.get("meter_serial"), r.get("register_id"))].append(
                        (r["read_date"], float(r["read_kwh"]), r.get("read_type")))
        for key, rs in reads.items():
            rs = sorted(set(rs))
            for x, y in zip(rs, rs[1:]):
                customer = {x[2], y[2]} & {"C", "customer"}
                tally.band("{} {} {}->{}".format(a.cid, key[1], x[0], y[0]), y[1] - x[1], 0.0, None,
                           below="flag" if customer else "breach")
    return tally


#: The file's total/cumulative labels; every other label is a time band.
TOTAL_LABELS = {"total", "anytime", "single rate", "unrestricted"}


def _serial_runs(a):
    """Consecutive periods on one meter serial. A serial that returns after another is a new life."""
    run = []
    for p in a.periods:
        if run and p.get("meter_serial") != run[-1].get("meter_serial"):
            yield run
            run = []
        run.append(p)
    if run:
        yield run


def _term_changes_between(p1, p2) -> bool:
    """A term begins at the boundary: the two periods print different (type, start) sets."""
    def terms(p):
        return {(t.get("tariff_type"), t.get("tariff_effective_from"))
                for t in p.get("contracted_terms") or ()}
    return terms(p1) != terms(p2)


def _labels(p) -> dict:
    out = defaultdict(set)
    for r in list(p.get("registers") or ()) + list(p.get("reads") or ()):
        out[r.get("register_id")].add(r.get("register_label"))
    return out


def _band_kind(label) -> str:
    return "total" if str(label).strip().lower() in TOTAL_LABELS else "band"


def ev_register_id_one_label(inv, book):
    """(a) two labels on one id inside a period; (b) one id carrying a total label and a band label
    on one serial with its index carried straight across the relabel (one series, two identities);
    (c) a relabel between periods with no tariff change at the boundary, a flag."""
    tally = Tally("register id on one period, and each relabel between periods on one serial")
    for a in book:
        for run in _serial_runs(a):
            for p in run:
                for reg, labels in _labels(p).items():
                    tally.checked += 1
                    if len(labels) > 1:
                        tally.hit("breach", "{} {} reg {}".format(a.cid, p["period_start"], reg),
                                  sorted(map(str, labels)), 1, "two labels in one period")
            for p1, p2 in zip(run, run[1:]):
                l1, l2 = _labels(p1), _labels(p2)
                for reg in set(l1) & set(l2):
                    if l1[reg] == l2[reg] or len(l1[reg]) != 1 or len(l2[reg]) != 1:
                        continue
                    tally.checked += 1
                    (x,), (y,) = l1[reg], l2[reg]
                    closing = [r["read_kwh"] for r in p1.get("reads") or ()
                               if r.get("register_id") == reg and r.get("read_type") != OPENING]
                    opening = [r["read_kwh"] for r in p2.get("reads") or ()
                               if r.get("register_id") == reg and r.get("read_type") == OPENING]
                    where = "{} {} reg {} {}->{}".format(a.cid, p2["period_start"], reg, x, y)
                    if (_band_kind(x) != _band_kind(y) and closing and opening
                            and abs(float(opening[0]) - float(closing[-1])) < 1e-6):
                        tally.hit("breach", where, opening[0], closing[-1], "one series, two identities")
                    elif not _term_changes_between(p1, p2):
                        tally.hit("flag", where, y, x, "relabelled without visible reconfiguration")
    return tally


def ev_serial_register_count_stable(inv, book):
    """(b) the register set changes between read dates inside one period, a breach; (a) the count
    changes between periods on one serial with no tariff change at the boundary, a flag. A count
    change at a tariff change, or across a serial change, passes; the first is counted in `book`."""
    tally = Tally("period, and each successive pair of periods on one serial")
    at_term, serials = 0, set()
    for a in book:
        for run in _serial_runs(a):
            for p in run:
                tally.checked += 1
                by_date = defaultdict(set)
                for r in p.get("reads") or ():
                    by_date[r.get("read_date")].add(r.get("register_id"))
                if len({frozenset(s) for s in by_date.values()}) > 1:
                    tally.hit("breach", "{} {}".format(a.cid, p["period_start"]),
                              sorted(len(s) for s in by_date.values()), 1, "count changes in a period")
            for p1, p2 in zip(run, run[1:]):
                n1, n2 = len(_labels(p1)), len(_labels(p2))
                tally.checked += 1
                if n1 == n2:
                    continue
                if _term_changes_between(p1, p2):
                    at_term += 1
                    serials.add((a.cid, p1.get("meter_serial")))
                else:
                    tally.hit("flag", "{} {} {}".format(a.cid, p1.get("meter_serial"), p2["period_start"]),
                              n2, n1, "count changed without a tariff change")
    tally.book = {"count_changes_at_a_tariff_change": at_term, "serials": len(serials)}
    return tally


def ev_period_matches_reads(inv, book):
    """Billed volume against the advance of the period's own readings, summed over registers."""
    tally = Tally("period billed on reads")
    lo, hi = _num(inv.get("lower")), _num(inv.get("upper"))
    for a in book:
        for p in a.periods:
            if p.get("volume_basis") != "reads":
                continue
            by_reg = defaultdict(list)
            for r in p.get("reads", ()):
                by_reg[r.get("register_id")].append(r)
            pairs = [(o, c) for rs in by_reg.values()
                     for o in [next((r for r in rs if r.get("read_type") == OPENING), None)]
                     for c in [next((r for r in reversed(rs) if r.get("read_type") != OPENING), None)]
                     if o and c]
            billed = _num(p.get("consumption_kwh"))
            if not pairs or billed is None:
                tally.unbounded += 1
                continue
            advance = sum(float(c["read_kwh"]) - float(o["read_kwh"]) for o, c in pairs)
            # After an estimated run the reads also span the catch-up line's kWh (§13).
            billed += _num(p.get("catchup_kwh")) or 0.0
            tally.band("{} {}".format(a.cid, p["period_start"]), round(billed - advance, 3),
                       lo * len(pairs), hi * len(pairs))
    return tally


def ev_opening_is_previous_closing(inv, book):
    """Each period's opening reading is the previous period's closing reading on the same meter and
    register: the reading the customer was last shown, actual or estimated, never a new one."""
    tally = Tally("successive pair of periods on one meter register")
    tol = _num(inv.get("upper")) or 0.0
    for a in book:
        for run in _serial_runs(a):
            last = {}
            for p in run:
                by_reg = defaultdict(list)
                for r in p.get("reads", ()):
                    by_reg[r.get("register_id")].append(r)
                # A register the previous period did not print may have moved unread: a single rate
                # advances the first band register, and a ToU stretch the total
                # (a_multi_register_meters_bands_add_up_to_its_total.md §2).
                # INV_TOU_BANDS_SUM_TO_THE_TOTAL grades the meter across that seam.
                last = {reg: v for reg, v in last.items() if reg in by_reg}
                for reg, rs in by_reg.items():
                    o = next((r for r in rs if r.get("read_type") == OPENING), None)
                    c = next((r for r in reversed(rs) if r.get("read_type") != OPENING), None)
                    if o is not None and reg in last and _num(o.get("read_kwh")) is not None:
                        tally.band("{} {} {}".format(a.cid, reg, p["period_start"]),
                                   round(_num(o["read_kwh"]) - last[reg], 3), -tol, tol)
                    if c is not None and _num(c.get("read_kwh")) is not None:
                        last[reg] = _num(c["read_kwh"])
    return tally


def _register_sum(p, read_type_is_opening: bool):
    """The sum of a period's opening (or closing) readings over its registers, and how many."""
    vals = [_num(r.get("read_kwh")) for r in p.get("reads") or ()
            if (r.get("read_type") == OPENING) == read_type_is_opening]
    return (None, 0) if not vals or any(v is None for v in vals) else (sum(vals), len(vals))


def ev_tou_bands_sum_to_total(inv, book):
    """Where the printed register set changes on one serial (the total "1" on one side, the bands
    on the other), the readings either side of the seam are one meter's import: the bands' sum
    meets the total's reading. The row's predicate names the shared date as the first period's
    end; the export opens the next period on the day after, so contiguous periods are read."""
    tally = Tally("change of printed register set between contiguous periods on one serial")
    lo, hi = _num(inv.get("lower")), _num(inv.get("upper"))
    for a in book:
        for run in _serial_runs(a):
            # A one-band stub prints one band of the meter's set, so its sum is not the meter's.
            bands = {r.get("register_id") for p in run for r in p.get("reads") or ()} - {"1"}
            for p1, p2 in zip(run, run[1:]):
                if p1.get("commodity") != "electricity" or p2.get("commodity") != "electricity":
                    continue
                if _d(p2["period_start"]) != _d(p1["period_end"]) + timedelta(days=1):
                    continue
                total1 = {r.get("register_id") for r in p1.get("reads") or ()} == {"1"}
                total2 = {r.get("register_id") for r in p2.get("reads") or ()} == {"1"}
                if total1 == total2:
                    continue
                if {r.get("register_id") for r in (p2 if total1 else p1).get("reads") or ()} != bands:
                    tally.unbounded += 1
                    continue
                closing, _ = _register_sum(p1, False)
                opening, _ = _register_sum(p2, True)
                if closing is None or opening is None:
                    tally.unbounded += 1
                    continue
                tally.band("{} {} {}".format(a.cid, p1.get("meter_serial"), p2["period_start"]),
                           round(opening - closing, 3), lo, hi)
    return tally


def _vat_segment(segment) -> str:
    return "domestic" if segment in DOMESTIC_SEGMENTS else "sme/non-domestic"


def _de_minimis_kwh_per_day(rule: str | None) -> float | None:
    """The file writes the business rule as prose: '0.05 if consumption_kwh/days_in_period <= 33 ...'."""
    import re
    m = re.search(r"<=\s*([0-9.]+)", rule or "")
    return float(m.group(1)) if m else None


def ev_vat_rate(inv, book):
    """The statutory rate for the period's segment, fuel and date; a business period by its de
    minimis. A period crossing a row boundary is a flag: the file says it may be split by date."""
    tally = Tally("period")
    rows = _rows(inv)
    for a in book:
        seg = _vat_segment(a.segment)
        for p in a.periods:
            where = "{} {}".format(a.cid, p["period_start"])
            mine = [r for r in rows if r["commodity"] == p.get("commodity") and r["segment"] == seg]
            first, last = _row_on(mine, _d(p["period_start"])), _row_on(mine, _d(p["period_end"]))
            if first is None:
                tally.unbounded += 1
                continue
            rate = _num(p.get("vat_rate"))
            if first is not last:
                tally.checked += 1
                tally.hit("flag", where, rate, None, "period crosses a VAT row boundary")
                continue
            lower, upper = _num(first.get("lower")), _num(first.get("upper"))
            limit = _de_minimis_kwh_per_day(first.get("rule"))
            if limit is not None:
                kwh, days = _num(p.get("consumption_kwh")), _num(p.get("days_in_period"))
                if kwh is None or not days:
                    tally.unbounded += 1
                    continue
                lower = upper = lower if kwh / days <= limit else upper
            tally.band(where, rate, lower, upper, tol_abs=_tol(inv, "absolute"))
    return tally


def ev_non_commodity_within_all_in(inv, book):
    """0 <= non-commodity GBP/MWh <= the all-in unit rate x 10.

    The ALL-IN rate is the contracted term's, not the period's printed `unit_rate_p_per_kwh`: the
    bill prints network and policy as its own line, so the printed rate is the energy line's alone
    (on 4ae8da9b0f, 2,647 periods breached against it and 0 against the terms). A two-rate term is
    graded at the flat rate its pair was struck from; the pass-through is flat per kWh here, so an
    off-peak rate below it is the flat-levy model's, not a pricing error.
    """
    tally = Tally("period")
    for a in book:
        for p in a.periods:
            rates = [_num(t.get("unit_rate_p_per_kwh")) for t in p.get("contracted_terms") or ()]
            rates = [r for r in rates or [_num(p.get("unit_rate_p_per_kwh"))] if r is not None]
            if not rates:
                tally.unbounded += 1
                continue
            tally.band("{} {}".format(a.cid, p["period_start"]),
                       _num(p.get("non_commodity_rate_gbp_per_mwh")), 0.0, min(rates) * 10)
    return tally


#: The export's spelling of a credit bill (`document_type`); a prepayment meter's is a statement.
CREDIT_BILL = "bill"
#: How long after a period its payment can land and still say how that period was paid.
PAYMENT_WINDOW = timedelta(days=60)


def ev_ppm_not_credit_billed(inv, book):
    tally = Tally("period on a prepayment account")
    for a in book:
        for p in a.periods:
            start, end = _d(p["period_start"]), _d(p["period_end"])
            if PREPAYMENT not in a.methods_between(start, end + PAYMENT_WINDOW):
                continue
            tally.checked += 1
            if p.get("document_type") is None:
                tally.hit("breach", "{} {}".format(a.cid, start), None, None, "missing")
            elif p["document_type"] == CREDIT_BILL:
                closing = [r.get("read_type") for r in p.get("reads", ()) if r.get("read_type") != OPENING]
                tally.hit("breach", "{} {} read {}".format(a.cid, start, closing[-1] if closing else "-"),
                          p["document_type"], None, "credit bill to a prepayment account")
    return tally


#: The export's reason for a government credit to the account (`raw_account_export.SCHEME_CREDIT`).
#: From Oct 2022 to Mar 2023 the only such scheme is the EBSS.
SCHEME_CREDIT = "scheme_credit"
#: The row's own figures: £66 in Oct and Nov 2022, £67 from Dec 2022 to Mar 2023 (£400 in all).
EBSS_CREDIT_GBP = ((date(2022, 10, 1), 66.0), (date(2022, 11, 1), 66.0), (date(2022, 12, 1), 67.0),
                   (date(2023, 1, 1), 67.0), (date(2023, 2, 1), 67.0), (date(2023, 3, 1), 67.0))
#: How late a month's credit can be dated and still be that month's: the row's "m end + 31 days".
EBSS_LAG = timedelta(days=31)


def _month_end(m: date) -> date:
    return date(m.year + (m.month == 12), m.month % 12 + 1, 1) - timedelta(days=1)


def _held_by_a_deemed_account(a) -> set:
    """The EBSS months this record owes nothing, because a deemed account, not the named payer,
    held 00:00 on the 1st (guidance 5.4 and 5.8): read from the export's `deemed_accounts` and
    `deemed_part`.

    At a vacated premise the days run void (the owner's account), then an unnamed occupant (the
    occupier's), then the named payer; so a period's 1st is held by the first of those it was
    billed to. That order is checked, not assumed: a deemed period after one billed to a named
    payer is graded as the payer's. A part period not starting on the 1st is too, since the
    export says which accounts, not which days.

    - A void 1st is owed nothing at all (Annex C's vacant exception).
    - A 1st the occupier's account held on a period it shares with the payer is owed to that
      account, which this export does not post; the payer named later is owed nothing.
    - A period wholly the occupier's from its 1st is NOT in the set: its bill is the deemed
      account's own, on this record, and carries the month's credit."""
    held, named = set(), False
    for p in a.periods:
        ps, part = _d(p["period_start"]), p.get("deemed_part")
        if part is None:
            named = True
            continue
        void_first = (p.get("deemed_accounts") or [None])[0] == "owner"
        if not named:
            held |= {m for m, _ in EBSS_CREDIT_GBP if m == ps and (void_first or part == "part")}
        if part == "part":
            named = True
    return held


def ev_ebss_credit(inv, book):
    """Each month's credit once. The row's windows ([m start, m end + 31 days]) overlap, so summing
    every credit in each window would count a December-dated November credit twice. Each credit is
    taken, in date order, by the earliest supplied month whose window holds it and which is still
    owed; a credit no month is owed goes to the earliest window, where it reads as an overpayment.
    A gas account is owed nothing, so any credit on it breaches. A month paid by prepayment is not
    graded: the row's GAP (a traditional meter's voucher may expire unredeemed), and the export
    cannot tell a smart meter from a traditional one."""
    return _ebss_tally(book, lambda a: sorted(
        (_d(x["adjustment_date"]), float(x["adjustment_amount_gbp"]))
        for x in a.adjustments if x.get("adjustment_reason") == SCHEME_CREDIT
        and x.get("adjustment_date") and x.get("adjustment_amount_gbp") is not None))


def ev_ebss_credit_on_the_bill(inv, book):
    """The ledger row's twin on the record the customer reads, graded per bill: each bill on the
    page shows the credit for every qualifying 1st its period covers (`scheme_credit_gbp`, within
    GBP 1 of the months' sum), and a qualifying month no page bill covers has shown nothing. Who
    is owed which month, and the prepayment GAP, are the ledger row's (`ev_ebss_credit`). A gas
    bill is owed none. An account with no page is not graded (UNBOUNDED, never clean)."""
    tally = Tally("bill covering a qualifying 1st, Oct 2022 to Mar 2023")
    for a in book:
        if not a.domestic or a.start is None:
            continue
        deemed = _held_by_a_deemed_account(a)
        owed = {m: (0.0 if a.fuel == "gas" or m in deemed else amt) for m, amt in EBSS_CREDIT_GBP
                if a.start <= m <= a.end}
        if not owed:
            continue
        if a.printed is None:
            tally.unbounded += len(owed)
            continue
        if a.fuel != "gas":
            for m in [m for m in owed if PREPAYMENT in a.methods_between(m, _month_end(m) + PAYMENT_WINDOW)]:
                tally.unbounded += 1
                del owed[m]
        covered = set()
        for i in a.printed.get("invoices") or ():
            if not (i.get("period_start") and i.get("period_end")):
                continue
            ms = [m for m in owed if _d(i["period_start"]) <= m <= _d(i["period_end"])]
            if not ms:
                continue
            covered |= set(ms)
            due = sum(owed[m] for m in ms)
            shown = float(i.get("scheme_credit_gbp") or 0.0)
            tally.band("{} {} bill {} to {}".format(a.cid, a.fuel, i["period_start"], i["period_end"]),
                       round(shown, 2), max(due - 1, 0.0), due + 1 if due else 0.0)
        for m in sorted(set(owed) - covered):
            if owed[m]:
                tally.checked += 1
                tally.hit("breach", "{} {} {} no bill".format(a.cid, a.fuel, m.isoformat()[:7]),
                          None, owed[m], "missing")
    return tally


def _ebss_tally(book, credits_of):
    tally = Tally("account-month on supply, Oct 2022 to Mar 2023")
    for a in book:
        if not a.domestic or a.start is None:
            continue
        # Owed to whoever held the account at 00:00 on the 1st (guidance 5.4 and 5.8, as the row
        # now reads): a joiner's first part-month is owed nothing.
        deemed = _held_by_a_deemed_account(a)
        months = [(m, 0.0 if a.fuel == "gas" or m in deemed else amt) for m, amt in EBSS_CREDIT_GBP
                  if a.start <= m <= a.end]
        if not months:
            continue
        got = {m: 0.0 for m, _ in months}
        credits = credits_of(a)
        for when, amount in credits:
            holds = [(m, owed) for m, owed in months if m <= when <= _month_end(m) + EBSS_LAG]
            if not holds:
                continue
            m = next((m for m, owed in holds if got[m] < owed - 1), holds[0][0])
            got[m] += amount
        for m, owed in months:
            where = "{} {} {}".format(a.cid, a.fuel, m.isoformat()[:7])
            if a.fuel != "gas" and PREPAYMENT in a.methods_between(m, _month_end(m) + PAYMENT_WINDOW):
                tally.unbounded += 1
                continue
            tally.band(where, round(got[m], 2), max(owed - 1, 0.0), owed + 1 if owed else 0.0)
    return tally


#: The MPAN core: 13 digits, a distributor ID first (10-23 a DNO, 24 upward an IDNO, with no
#: published upper bound), and a check digit last over the twelve before it, weighted by these
#: primes, sum mod 11 mod 10 (docs/domain_artefact_library/regulatory/mpan_core_structure_and_check_digit.md).
MPAN_CORE = re.compile(r"[1-9][0-9]{12}")
MPAN_WEIGHTS = (3, 5, 7, 13, 17, 19, 23, 29, 31, 37, 41, 43)


def mpan_check_digit(first_twelve: str) -> int:
    return sum(int(c) * w for c, w in zip(first_twelve, MPAN_WEIGHTS)) % 11 % 10


def ev_mpan_core_format(inv, book):
    tally = Tally("electricity supply point (account, MPAN core)")
    for a in book:
        cores = {}
        for p in a.periods:
            if p.get("commodity") == "electricity":
                cores.setdefault(str(p.get("mpan") or "").strip(), p["period_start"])
        for core, first in cores.items():
            tally.checked += 1
            where = "{} {} from {}".format(a.cid, core or "-", first)
            if not MPAN_CORE.fullmatch(core):
                tally.hit("breach", where, core, "13 digits, distributor 10 upward", "format")
            elif int(core[-1]) != mpan_check_digit(core[:12]):
                tally.hit("breach", where, core[-1], mpan_check_digit(core[:12]), "check digit")
    return tally


def _merged(spans):
    """Inclusive (start, end) spans, each run of back-to-back ones joined."""
    out = []
    for s, e in sorted(spans):
        if out and s <= out[-1][1] + timedelta(days=1):
            out[-1] = (out[-1][0], max(out[-1][1], e))
        else:
            out.append((s, e))
    return out


def ev_meter_serial_one_supply_point(inv, book):
    """One (commodity, serial) on one supply point at a time. The account is not in the key: occupiers
    in turn at one supply point share its meter. A move to another electricity region is excused only by
    the row's exchange proxy: a new serial on the earlier point and an old one leaving the later point,
    both between the two periods (GAP 5)."""
    tally = Tally("bill period (commodity, meter_serial, supply point)")
    recs, on_k, on_sp = [], defaultdict(lambda: defaultdict(list)), defaultdict(list)
    for a in book:
        for p in a.periods:
            fuel, serial = p.get("commodity"), p.get("meter_serial")
            sp = p.get("mpan") if fuel == "electricity" else p.get("mprn")
            s, e = _d(p["period_start"]), _d(p["period_end"])
            on_sp[(fuel, sp)].append((s, e, serial))
            if serial:
                recs.append((fuel, serial, sp, s, e, "{} {} {}".format(a.cid, serial, p["period_start"])))
                on_k[(fuel, serial)][sp].append((s, e))
    spans = {k: {sp: _merged(v) for sp, v in by_sp.items()} for k, by_sp in on_k.items()}

    def exchanged(fuel, serial, early_sp, early_end, late_sp, late_start):
        swaps = on_sp[(fuel, early_sp)], on_sp[(fuel, late_sp)]
        return (any(x != serial and early_end <= s <= late_start for s, _e, x in swaps[0])
                and any(x != serial and early_end <= e <= late_start for _s, e, x in swaps[1]))

    for fuel, serial, sp, s, e, where in recs:
        tally.checked += 1
        others = [(o, os, oe) for o, sps in spans[(fuel, serial)].items() if o != sp for os, oe in sps]
        if any(os <= e and s <= oe for _o, os, oe in others):
            tally.hit("breach", where, serial, sp, "simultaneous_two_supply_points")
            continue
        unexcused = [o for o, os, oe in others if not (
            exchanged(fuel, serial, o, oe, sp, s) if oe < s else exchanged(fuel, serial, sp, e, o, os))]
        if fuel == "electricity" and any(str(o)[:2] != str(sp)[:2] for o in unexcused):
            tally.hit("breach", where, serial, sp, "two_regions_no_exchange")
        elif unexcused:
            tally.hit("flag", where, serial, sp, "sequential_same_region_no_exchange")
    return tally


def _households(book) -> dict:
    """billing account -> its accounts, one per fuel. An export without the id is its own household."""
    out = defaultdict(list)
    for a in book:
        out[a.billing_account or a.cid].append(a)
    return out


def _journeys(accts) -> list[dict]:
    """The billing account's collections journeys, once: each fuel's record carries the same list."""
    return list(next((a.journeys for a in accts if a.journeys), ()))


def _bills(accts) -> list[tuple[date, date | None]]:
    """(due date, the day its collection succeeded or None) for every bill the household was sent."""
    return [(_d(b["due_date"]), _d(b["settled_date"]) if b.get("settled_date") else None)
            for a in accts for b in a.bills if b.get("due_date")]


def _events(journey) -> list[tuple[str, date]]:
    return sorted(((e.get("event"), _d(e["event_date"])) for e in journey.get("events") or ()
                   if e.get("event_date")), key=lambda x: x[1])


#: How the company's collections journey names its steps (`raw_account_export._journey_events`).
OPENING_EVENTS = {"missed_payment"}
REMINDER_EVENTS = {"reminder", "reminder_2"}
PLAN_EVENTS = {"repayment_plan_offer", "repayment_plan_reoffer", "arrangement_offered"}
WRITE_OFF_EVENT = "write_off"


def _opened(events):
    return next((d for k, d in events if k in OPENING_EVENTS), None)


def ev_renewal_notice(inv, book):
    """Each domestic fixed term owed an SLC 22C statement, against the company's statement for it.

    E is the term's `fixed_term_end` where the export has it (the contract's end, which a move or a
    switch can pre-empt), else its `tariff_effective_to`; both exclusive. A statement is owed when
    the account was supplied on E - 42, the window's last day: a term cut short before then is owed
    none (22C.4(a) runs to "the fixed term period [...] is due to end"). 22C binds Domestic
    Customers only, so a non-domestic account is not graded.

    The act graded is the statement (`renewal_notices`). A book whose run predates it carries no
    such key, and there the company's nearest renewal act is its retention offer, as before: an act
    more than 90 days before E or 31 after belongs to no term this row can see, so a term with none
    in that span grades missing. Where the book carries statements, the offer is not read: the text
    dates the statement, and does not date an offer of a new contract (22C.8(c); the tariffs page,
    2026-10-27)."""
    lo, hi = int(inv.get("lower", -49)), int(inv.get("upper", -42))
    tally = Tally("domestic fixed term owed a statement")
    for a in book:
        if a.end is None or not a.domestic:
            continue
        if a.notices is not None:
            acts = sorted(_d(r["notice_date"]) for r in a.notices if r.get("notice_date"))
        else:
            acts = sorted(_d(r["offer_date"]) for r in a.renewals
                          if r.get("offer_date") and r.get("commodity") in (None, a.fuel))
        for t in a.terms():
            if t.get("tariff_type") != "fixed" or not t.get("tariff_effective_to"):
                continue
            end = _d(t.get("fixed_term_end") or t["tariff_effective_to"])
            due = end + timedelta(days=hi)
            supplied_to = min(_d(t["tariff_effective_to"]), a.end + timedelta(days=1))
            if not (a.start <= due < supplied_to):
                continue
            near = [d for d in acts if end - timedelta(days=90) <= d <= end + timedelta(days=31)]
            offset = min(((d - end).days for d in near), key=abs) if near else None
            tally.band("{} {} term to {}".format(a.cid, a.fuel, end), offset, lo, hi)
    return tally


def ev_collections_ordered(inv, book):
    """Each journey once per household: it has an opening event, no step dated before it, and its
    first reminder no later than its first plan offer (the row's order)."""
    tally = Tally("collections journey")
    for ba, accts in _households(book).items():
        for i, j in enumerate(_journeys(accts)):
            ev = _events(j)
            if not ev:
                continue
            tally.checked += 1
            opened = _opened(ev)
            where = "{} journey {} from {}".format(ba, i, ev[0][1])
            first = {kinds: min((d for k, d in ev if k in kinds), default=None)
                     for kinds in (frozenset(REMINDER_EVENTS), frozenset(PLAN_EVENTS))}
            reminder, plan = first[frozenset(REMINDER_EVENTS)], first[frozenset(PLAN_EVENTS)]
            if opened is None:
                tally.hit("breach", where, ev[0][0], "a missed payment opens it", "no opening")
            elif ev[0][1] < opened:
                tally.hit("breach", where, ev[0][1], opened, "before opening")
            elif reminder and plan and plan < reminder:
                tally.hit("breach", where, plan, reminder, "plan before reminder")
    return tally


def _level_leg(a, on: date) -> bool:
    """Whether leg `a` is collected by a level direct debit on `on`, read from its own payment record:
    its latest bill issued by `on` that asked something was met by a level collection, or, before any
    such bill, a level collection has been presented. This is the same reading as the desk's
    `arrears_engine.on_level_dd`, made from the record rather than by calling it."""
    rec = a.bill_record or {}
    level = [p for p in rec.get("payments") or () if p.get("level_dd") and p.get("payment_date")]
    if not any(_d(p["payment_date"]) <= on for p in level):
        return False
    asked = [b for b in rec.get("invoices") or ()
             if b.get("issue_date") and _d(b["issue_date"]) <= on and (_num(b.get("total_amount_gbp")) or 0.0) > 0.005]
    if not asked:
        return True
    latest = max(asked, key=lambda b: _d(b["issue_date"]))
    return latest.get("invoice_number") in {p.get("invoice_number") for p in level}


def _level_owed(a, opened: date) -> str | None:
    """What level leg `a` owes on the day a journey opens, or None. A level instalment presented
    before that day and returned is owed unless cash other than a scheduled instalment landed on the
    leg after the return, by that day, to at least its amount. A leg that collects nothing level after
    that day has ended its scheme, and its debit (its bills less what landed on it, by that day) is
    owed once demanded ("Leaving level direct debit with a debit")."""
    rec = a.bill_record or {}
    pays = [p for p in rec.get("payments") or () if p.get("payment_date")]
    for f in pays:
        if not (f.get("level_dd") and f.get("outcome") == "failed" and _d(f["payment_date"]) < opened):
            continue
        later = sum(_cash(p) for p in pays if not p.get("level_dd")
                    and _d(f["payment_date"]) < _d(p["payment_date"]) <= opened)
        if later < (_num(f.get("amount_gbp")) or 0.0) - 0.005:
            return "returned instalment"
    if any(p.get("level_dd") and _d(p["payment_date"]) > opened for p in pays):
        return None
    billed = sum(_num(b.get("total_amount_gbp")) or 0.0 for b in rec.get("invoices") or ()
                 if b.get("issue_date") and _d(b["issue_date"]) <= opened)
    landed = sum(_cash(p) for p in pays if _d(p["payment_date"]) <= opened)
    return "debit left by an ended scheme" if billed - landed > 0.005 else None


#: The term of the closing statement a leg that leaves level direct debit with a debit is sent: the
#: licence's own clock ("Outstanding Charges": demanded in writing at least 28 days previously, Electricity
#: Supply SLC definitions) and Budget Energy's published four weeks, the upper edge of the 14-28 day range
#: (payments_and_direct_debit_2026-10-25.md, "Leaving level direct debit with a debit"; GAP 1 there).
LEFT_LEVEL_TERM_DAYS = 28


def _left_level_owed(a, opened: date) -> bool:
    """Whether a leg that has LEFT level direct debit by the day a journey opens still owes the debit
    its scheme left. It has left when a level collection was presented by that day but its latest bill
    that asked something was not met by one. It left on the issue of the first such bill after the last
    level-met bill. The debit is demanded then and falls due `LEFT_LEVEL_TERM_DAYS` later, so it is owed
    only on a day after that, and only while the leg's bills by that day exceed what landed on it."""
    rec = a.bill_record or {}
    pays = [p for p in rec.get("payments") or () if p.get("payment_date")]
    met = {p.get("invoice_number") for p in pays if p.get("level_dd") and _d(p["payment_date"]) <= opened}
    if not met:
        return False
    asked = [_d(b["issue_date"]) for b in rec.get("invoices") or ()
             if b.get("issue_date") and _d(b["issue_date"]) <= opened and (_num(b.get("total_amount_gbp")) or 0.0) > 0.005]
    level_met = [_d(b["issue_date"]) for b in rec.get("invoices") or ()
                 if b.get("issue_date") and _d(b["issue_date"]) <= opened and b.get("invoice_number") in met]
    after = [d for d in asked if not level_met or d > max(level_met)]
    if not after:
        return False
    # A leg that leaves on its FINAL bill was demanded the debit by that bill, due on its own due date
    # (home_moves.md s.8.8f choice 27); the 28-day closing statement is for a leg still supplied (S7).
    # "Final" is the leg's last asking bill in the whole record, so a leg billed again is not read so.
    asking = [b for b in rec.get("invoices") or ()
              if b.get("issue_date") and (_num(b.get("total_amount_gbp")) or 0.0) > 0.005]
    last = max(asking, key=lambda b: _d(b["issue_date"]))
    if _d(last["issue_date"]) == min(after) and last.get("due_date"):
        demanded_until = _d(last["due_date"])
    else:
        demanded_until = min(after) + timedelta(days=LEFT_LEVEL_TERM_DAYS)
    if opened <= demanded_until:
        return False
    billed = sum(_num(b.get("total_amount_gbp")) or 0.0 for b in rec.get("invoices") or ()
                 if b.get("issue_date") and _d(b["issue_date"]) <= opened)
    return billed - sum(_cash(p) for p in pays if _d(p["payment_date"]) <= opened) > 0.005


def _leg_owes(a, opened: date) -> bool:
    """Whether one leg owes something on the day a journey opens. A leg a level direct debit collects
    is read on its schedule (`_level_owed`): no bill on it is due by direct debit. Any other leg owes
    when one of its bills fell due before that day and no collection for it had succeeded by then; a
    bill whose collection never succeeded stays unpaid to the end, so this is lenient after a leg's
    first failure. A leg that has left level also owes its scheme's debit once its closing statement
    has fallen due (`_left_level_owed`): the bills the scheme sat on were met by their collections, so
    the bill reading alone calls that debit paid."""
    if _level_leg(a, opened):
        return _level_owed(a, opened) is not None
    return (any(due < opened and (settled is None or settled >= opened) for due, settled in _bills([a]))
            or _left_level_owed(a, opened))


def ev_overdue_within_balance(inv, book):
    """The row's second leg only: an open debt stage has something the household defaulted on, on
    at least one of its legs (`_leg_owes`), read at each journey's opening. The journey is the billing
    account's, so a household with one leg on level direct debit and one paying its bills owes when
    either does. The first leg (overdue within the balance) compares two sums the company worked
    out, which the export does not carry by design."""
    tally = Tally("collections journey opening")
    for ba, accts in _households(book).items():
        if not _bills(accts):
            continue
        for i, j in enumerate(_journeys(accts)):
            opened = _opened(_events(j))
            if opened is None:
                continue
            tally.checked += 1
            if not any(_leg_owes(a, opened) for a in accts):
                level = any(_level_leg(a, opened) for a in accts)
                tally.hit("breach", "{} journey {} opened {}".format(ba, i, opened), opened,
                          "a returned level instalment, an ended scheme's debit, or a bill unpaid past its due date",
                          "nothing defaulted on" if level else "nothing overdue")
    return tally


def ev_overdue_within_page_balance(inv, book):
    """The row's first leg, which the export cannot carry, graded on the page: every overdue
    figure a collections step prints ("-- GBP71.73 overdue", the step's `amount_gbp`) is at least
    nothing and at most what the household's pages say is owed at the end of that day. The desk's
    journey is the billing account's, both fuels, so owed is the sum over the household's fuel
    pages of each one's last `running_balance_gbp` dated on or before the step (nothing before its
    first entry), and a step both pages print is graded once. A write-off and a cure print no
    overdue figure, so they are not graded."""
    tally = Tally("household collections step printing an overdue figure")
    for ba, accts in _households(book).items():
        pages = [a.printed for a in accts if a.printed is not None]
        if not pages:
            continue
        ledgers = [[e for e in p.get("page_ledger") or () if e.get("date")] for p in pages]
        steps = {(st.get("date"), st.get("event_type", ""), st.get("amount_gbp"))
                 for p in pages for st in p.get("page_steps") or ()}
        for on, et, overdue in sorted(steps, key=lambda t: (str(t[0]), t[1])):
            if et in ("collections_cured", "collections_write_off") or overdue is None or not on:
                continue
            owed = 0.0
            for entries in ledgers:
                last = 0.0
                for e in entries:
                    if e["date"] <= on and e.get("running_balance_gbp") is not None:
                        last = float(e["running_balance_gbp"])
                owed += last
            tally.band("{} {} {}".format(ba, on, et[len("collections_"):]),
                       round(float(overdue), 2), 0.0, round(max(owed, 0.0), 2), tol_abs=0.01)
    return tally


def ev_no_arrears_notice_while_in_credit(inv, book):
    """Every arrears notice line a page's statement prints (a ledger entry of type `notice`) is dated
    on a day the household owes. Owed is the billing account's, both fuels: the sum over the
    household's fuel pages of each one's last `running_balance_gbp` dated on or before the notice
    (nothing before its first entry). A notice dated while that sum is nil or a credit tells a
    household in credit that it owes. Each page's notice is its own letter, so a notice both pages
    print is graded on each."""
    severity = (inv.get("severity") or {}).get("violation", "breach")
    tally = Tally("arrears notice line a fuel page prints")
    for ba, accts in _households(book).items():
        legs = [(a.cid, sorted((e for e in a.printed.get("page_ledger") or () if e.get("date")),
                               key=lambda e: e["date"]))
                for a in accts if a.printed is not None]
        for cid, entries in legs:
            for e in entries:
                if e.get("type") != "notice":
                    continue
                on = str(e["date"])[:10]
                owed = round(sum(_balance_at(es, on) for _c, es in legs), 2)
                tally.checked += 1
                if owed <= 0.005:
                    tally.hit(severity, "{} {} {}".format(ba, cid, on), owed, 0.005, "household_not_owing")
    return tally


#: England and Wales bank holidays, from the commons (GOV.UK's published calendar). Reg 6D counts
#: working days; the export carries no jurisdiction, so the E&W calendar is the one applied.
_BANK_HOLIDAYS_FILE = PROJECT / "docs/domain_artefact_library/regulatory/england_and_wales_bank_holidays.json"
#: GSoP 2015 reg 6D (SI 2019/218 reg 3): a credit on the final bill is refunded within 10 working
#: days of its issue. In force from 1 May 2019; a final bill before then owed no refund by a deadline.
REFUND_WORKING_DAYS = 10
REG_6D_IN_FORCE = date(2019, 5, 1)


def _bank_holidays() -> frozenset:
    try:
        rows = json.loads(_BANK_HOLIDAYS_FILE.read_text()).get("holidays") or ()
    except (OSError, json.JSONDecodeError):
        return frozenset()
    return frozenset(_d(r["date"]) for r in rows if r.get("date"))


def _working_days_after(start: date, n: int, holidays) -> date:
    d = start
    while n > 0:
        d += timedelta(days=1)
        if d.weekday() < 5 and d not in holidays:
            n -= 1
    return d


def _balance_at(entries, on: str) -> float:
    """The page ledger's last running balance dated on or before `on`; nothing before its first entry."""
    last = 0.0
    for e in entries:
        if e["date"] <= on and e.get("running_balance_gbp") is not None:
            last = float(e["running_balance_gbp"])
    return last


def ev_closed_account_balance(inv, book):
    """A closed account's one balance, on the page ledger (owed positive, credit negative).

    An account is closed on its page's last final bill F when no bill on the page is dated after F.
    Leg 1 (domestic, F on or after 1 May 2019): the balance at the end of the 10th E&W working day
    after F -- or after the last bill posted or payment taken, if later -- is not a credit.
    Leg 2: every write-off on a closed account releases at most what the page says was owed the day
    before it, so a write-off on an account in credit or settled breaches.
    Leg 3 (the file's `flag`): a debt still standing at the page's as-of date. No rule sets a window
    for collecting it, so it is evidence to explain, not a breach."""
    tally = Tally("closed account (one fuel leg) and each write-off on one")
    holidays = _bank_holidays()
    for a in book:
        pr = a.printed
        if not pr or not pr.get("final_bills"):
            continue
        closed_on = pr["final_bills"][-1]
        if any(str(i.get("date") or "") > closed_on for i in pr.get("invoices") or ()):
            continue
        entries = sorted((e for e in pr.get("page_ledger") or () if e.get("date")), key=lambda e: e["date"])
        if not entries:
            continue
        as_of = str((pr.get("page_totals") or {}).get("as_of_date") or entries[-1]["date"])
        if a.domestic and _d(closed_on) >= REG_6D_IN_FORCE:
            # The clock runs from the final bill, or from the last bill posted or cash taken after it:
            # an instalment collected after the final bill turns a debt into a credit, which is
            # owed back on the same terms (a corrected final bill restarts reg 6D's clock).
            last = max([closed_on] + [e["date"] for e in entries
                                      if e.get("type") in ("invoice_raised", "payment_received")])
            graded_on = _working_days_after(_d(last), REFUND_WORKING_DAYS, holidays).isoformat()
            if graded_on <= as_of:
                tally.band("{} credit unrefunded on {} (final bill {})".format(a.cid, graded_on, closed_on),
                           round(_balance_at(entries, graded_on), 2), 0.0, None, tol_abs=0.005)
        for i, e in enumerate(entries):
            if e.get("type") != "write_off":
                continue
            owed = max(float(entries[i - 1].get("running_balance_gbp") or 0.0), 0.0) if i else 0.0
            tally.band("{} write-off on {}".format(a.cid, e["date"]),
                       round(-float(e.get("amount_gbp") or 0.0), 2), None, round(owed, 2), tol_abs=0.005)
        tally.band("{} debt standing on {} (final bill {})".format(a.cid, as_of, closed_on),
                   round(_balance_at(entries, as_of), 2), None, 0.0, above="flag", tol_abs=0.005)
    return tally


#: The page ledger's name for money paid back to the customer (a debit, owed positive).
REFUND_LEDGER_TYPE = "refund_debit"


def ev_refund_within_page_credit(inv, book):
    """Each refund line on a leg's page ledger pays at most the credit the page printed immediately
    before it: its own printed balance with the refund taken back out, floored at nil. A charge
    printed earlier the same day counts against the credit; a payment printed after the refund does
    not rescue it. A refund line that prints no balance is a `missing` breach. The invariant library
    states the same predicate (`company.compliance.domain_invariants.refunds_beyond_the_page_credit`);
    this runner imports no company code, so
    tests/tools/test_a_refund_never_exceeds_the_credit_the_page_shows.py holds the two to the same
    verdict on every leg of one fixture."""
    tally = Tally("refund line on one fuel leg's page ledger")
    for a in book:
        for e in (a.printed or {}).get("page_ledger") or ():
            if e.get("type") != REFUND_LEDGER_TYPE or not e.get("date"):
                continue
            refunded = round(float(e.get("amount_gbp") or 0.0), 2)
            after = e.get("running_balance_gbp")
            where = "{} refund on {}".format(a.cid, e["date"])
            if after is None:
                tally.band(where, None, None, 0.0)
                continue
            tally.band(where, refunded, None, round(max(0.0, -(float(after) - refunded)), 2), tol_abs=0.005)
    return tally



def _household_legs(book) -> dict:
    """household -> its fuel legs that print a page. The page names the household
    (`base_account_id`, printed as `household`); a book read with the export also carries the
    billing account, and a leg naming neither is its own household."""
    out = defaultdict(list)
    for a in book:
        if a.printed is not None:
            out[a.printed.get("household") or a.billing_account or a.cid].append(a)
    return out


def ev_closing_refund_within_household_credit(inv, book):
    """A refund on one fuel leg pays at most the household's credit across its closing fuel legs on
    the refund day (home_moves.md §8.8e choices 21-24): this leg's credit before the refund less
    what the household's other closing legs owe at the end of that day, floored at nil.

    This leg's credit is the lesser of the balance printed immediately before the refund and its
    end-of-day balance with the day's refunds from this line on taken back out, so a set-off or
    charge printed after the refund the same day still counts against it and a payment printed
    after it does not raise it. The other leg's debt is its end-of-day balance, so the set-off
    choice 23 posts on both legs on the refund day is counted once, whichever order the legs print
    it. A leg in credit lends nothing to this one. An other leg still on supply on the refund day
    (no final bill on or before it, or a bill raised after it) is not set against (choice 24): the
    refund line is counted unbounded, never clean."""
    tally = Tally("refund line on a fuel leg whose household prints another fuel leg")
    for legs in _household_legs(book).values():
        if len(legs) < 2:
            continue
        ledgers = {a.cid: sorted((e for e in a.printed.get("page_ledger") or () if e.get("date")),
                                 key=lambda e: e["date"]) for a in legs}
        for a in legs:
            entries = ledgers[a.cid]
            for i, e in enumerate(entries):
                if e.get("type") != REFUND_LEDGER_TYPE:
                    continue
                on, refunded = e["date"], round(float(e.get("amount_gbp") or 0.0), 2)
                where = "{} refund on {}".format(a.cid, on)
                others = [o for o in legs if o is not a]
                closing = [o for o in others
                           if any(f <= on for f in o.printed.get("final_bills") or ())
                           and not any(x.get("type") == "invoice_raised" and x["date"] > on
                                       for x in ledgers[o.cid])]
                if len(closing) < len(others):
                    tally.band(where, refunded, None, None)
                    continue
                if e.get("running_balance_gbp") is None:
                    tally.band(where, None, None, 0.0)
                    continue
                before = float(e["running_balance_gbp"]) - refunded
                later = [x for x in entries[i:] if x["date"] == on]
                end_of_day = next((float(x["running_balance_gbp"]) for x in reversed(later)
                                   if x.get("running_balance_gbp") is not None), before + refunded)
                day_refunds = sum(float(x.get("amount_gbp") or 0.0) for x in later
                                  if x.get("type") == REFUND_LEDGER_TYPE)
                credit = max(0.0, min(-before, -(end_of_day - day_refunds)))
                owed = sum(max(0.0, _balance_at(ledgers[o.cid], on)) for o in closing)
                bound = round(max(0.0, credit - owed), 2)
                n = len(tally.breaches)
                tally.band(where, refunded, None, bound, tol_abs=0.005)
                hit = tally.breaches[-1] if len(tally.breaches) > n else None
                if hit and hit["side"] == "above" and _owed_is_collected_after(closing, ledgers, on,
                                                                               refunded - bound):
                    hit["cls"] = COLLECTED_AFTER_THE_REFUND
    return tally


#: A closing-refund breach whose whole excess is debt the other closing leg owed at the end of the
#: refund day and paid in full with its next payment: the world's set-off read that leg's later
#: collection as already made (the N29 class,
#: docs/staging/done/SEAT_FINDING_THE_N29_BLIND_ROWS_23_ARE_ONE_CLASS_THE_SET_OFF_NETS_ONLY_DEBT_THE_HOUSEHOLD_NEVER_PAYS_2026-11-16.md).
#: The household is refunded and debited days later: a money-order defect, not lost money.
COLLECTED_AFTER_THE_REFUND = "other_leg_debt_collected_after_the_refund"


def _owed_is_collected_after(closing, ledgers, on: str, excess: float) -> bool:
    """The other legs' end-of-day debt covers `excess`, and each leg that owes clears exactly that
    debt with its first payment after the refund day. A debt written off, still open, or paid in a
    different sum is outside the class."""
    owed = 0.0
    for o in closing:
        debt = _balance_at(ledgers[o.cid], on)
        if debt <= 0.005:
            continue
        nxt = next((x for x in ledgers[o.cid] if x["date"] > on and x.get("type") == "payment_received"), None)
        if nxt is None or abs(-float(nxt.get("amount_gbp") or 0.0) - debt) >= 0.01:
            return False
        owed += debt
    return owed > 0.0 and excess <= owed + 0.005

def _years_before(d: date, n: int) -> date:
    try:
        return d.replace(year=d.year - n)
    except ValueError:                                  # 29 Feb
        return d.replace(year=d.year - n, day=28)


#: Limitation Act 1980 s.5: six years from the cause of action (England and Wales; the export
#: carries no jurisdiction, so Scotland's five is not applied).
STATUTE_BAR_YEARS = 6


def ev_statute_barred_write_off(inv, book):
    """The row's necessary condition at each statute-barred write-off on W: some bill in it is
    barred, i.e. fell due by W - 6 years, was not collected by W, and no payment received on the
    household's account after its due date is later than W - 6 years (a part-payment restarts the
    clock). The per-bill form, that EVERY bill written off is barred, needs the write-off to name its
    bills; the company's record posts a sum, so that leg is the row's GAP."""
    tally = Tally("statute-barred write-off")
    for ba, accts in _households(book).items():
        bills = _bills(accts)
        paid = sorted(_d(p["payment_date"]) for a in accts for p in a.payments)
        for j in _journeys(accts):
            for e in j.get("events") or ():
                if (e.get("event") != WRITE_OFF_EVENT or not e.get("event_date")
                        or "limitation" not in str(e.get("event_rule") or "")):
                    continue
                when = _d(e["event_date"])
                bar = _years_before(when, STATUTE_BAR_YEARS)
                tally.checked += 1
                restarted = any(bar < d <= when for d in paid)
                barred = not restarted and any(due <= bar and (settled is None or settled > when)
                                               for due, settled in bills)
                if not barred:
                    tally.hit("breach", "{} write-off {}".format(ba, when), when,
                              "a bill due by {} and unpaid since".format(bar),
                              "payment after the bar" if restarted else "no bill old enough")
    return tally


# ── the second cold read's classes (2026-10-28): N2, N3, N5, N6, N7 and estimate-against-meter ──

def _printed_bills(a) -> list[dict]:
    """The page's bills in period order, each with a period and its days."""
    return sorted((i for i in (a.printed or {}).get("invoices") or ()
                   if i.get("period_start") and i.get("period_end")), key=lambda i: i["period_start"])


#: SLC 28AD.36(a), as the multi-register invoice row states it: Day 58%, Night 42%.
E7_ASSUMED_SPLIT = {"Day": 0.58, "Night": 0.42}


def _e7_invoice_grade(inv, a, i):
    """The multi-register invoice row's outcome on one printed bill: (outcome, R, C, reason).
    outcome is OVER, WITHIN_TOLERANCE, WITHIN, STRADDLE_FLAG or NOT_GRADED. R is the all-in rate at
    58/42 ex-VAT, C the ceiling (the highest overlapped window's on a straddling bill).

    One reading the row leaves open, made here: a bill whose period a contracted term starts inside
    is NOT GRADED. Its register rates blend two tariffs, so they are not the default tariff's rate.
    On 4669d77ddd two such SVT-then-fixed bills read as breaches, and each one's SVT part sat at the
    cap (SYN-2016-592 Dec 2023, SYN-2016-380 Aug 2024)."""
    if i.get("commodity", a.fuel) != "electricity":
        return "NOT_GRADED", None, None, "not electricity"
    if i.get("term_tariff_type") not in ("svt", "deemed"):
        return "NOT_GRADED", None, None, "not a default term"
    regs = {r.get("label"): r for r in i.get("registers") or ()}
    if set(regs) != set(E7_ASSUMED_SPLIT) or any(_num(r.get("unit_rate_p_per_kwh")) is None
                                                 for r in regs.values()):
        return "NOT_GRADED", None, None, "not a Day/Night pair with rates"
    kwh = _num(i.get("consumption_kwh")) or 0.0
    if kwh <= 0:
        return "NOT_GRADED", None, None, "no kWh"
    if abs(sum(_num(r.get("amount_gbp")) or 0.0 for r in regs.values())
           - (_num(i.get("commodity_amount_gbp")) or 0.0)) > 0.01 * len(regs) + 1e-9:
        return "NOT_GRADED", None, None, "registers do not sum to the energy line"
    ps, pe = _d(i["period_start"]), _d(i["period_end"])
    if any(ps < t["_from"] <= pe for t in a.terms()):
        return "NOT_GRADED", None, None, "spans a term change"
    rows = [dict(r, _from=_d(r["from"]), _to=_d(r["to"]) if r.get("to") else date.max)
            for r in inv.get("rows") or ()]
    rows = [r for r in rows if r["_from"] <= pe and ps <= r["_to"]]
    if not rows or any(_num(r.get("upper")) is None for r in rows):
        return "NOT_GRADED", None, None, "pre-cap" if pe < date(2019, 1, 1) else "no ceiling in the window"
    r_all_in = (sum(share * _num(regs[k]["unit_rate_p_per_kwh"]) for k, share in E7_ASSUMED_SPLIT.items())
                + 100.0 * (_num(i.get("non_commodity_amount_gbp")) or 0.0) / kwh)
    tol, pennies = _tol(inv, "upper_relative"), 0.5 / kwh
    c = max(_num(r["upper"]) for r in rows)
    if r_all_in > c * (1 + tol) + pennies:
        return "OVER", r_all_in, c, None
    if len(rows) > 1:
        days = [((min(pe, r["_to"]) - max(ps, r["_from"])).days + 1, _num(r["upper"])) for r in rows]
        mean = sum(n * u for n, u in days) / sum(n for n, _ in days)
        if r_all_in > mean * (1 + tol):
            return "STRADDLE_FLAG", r_all_in, mean, None
    return ("WITHIN_TOLERANCE" if r_all_in > c else "WITHIN"), r_all_in, c, None


def _two_register_page_bills(book):
    for a in book:
        if not a.domestic or a.printed is None:
            continue
        for i in _printed_bills(a):
            if {r.get("label") for r in i.get("registers") or ()} == set(E7_ASSUMED_SPLIT):
                yield a, i


def ev_e7_default_invoice_within_multi_register_cap(inv, book):
    """Each printed Day/Night default-tariff bill, its all-in rate at 58/42 against the multi-register
    ceiling (`_e7_invoice_grade`). A bill not graded is UNBOUNDED, and the unit names how many there
    were for each reason, so zero breaches over zero graded bills cannot read as a pass."""
    reasons = defaultdict(int)
    tally = Tally("")
    for a, i in _two_register_page_bills(book):
        outcome, r, c, why = _e7_invoice_grade(inv, a, i)
        where = "{} bill {} to {}".format(a.cid, i["period_start"], i["period_end"])
        if outcome == "NOT_GRADED":
            reasons[why] += 1
            tally.unbounded += 1
            continue
        tally.checked += 1
        if outcome == "OVER":
            tally.hit("breach", where, round(r, 4), c, "above by {:.4f}p".format(r - c))
        elif outcome == "STRADDLE_FLAG":
            tally.hit("flag", where, round(r, 4), round(c, 4), "above the day-weighted ceiling")
    tally.unit = "printed Day/Night bill on a default term (not graded: {})".format(
        ", ".join("{} {}".format(n, k) for k, n in sorted(reasons.items())) or "none")
    return tally


def ev_page_cap_note_agrees_with_e7_grade(inv, book):
    """The page's printed excess on each Day/Night bill against the invoice row's own grade, by the
    row's cases (a)-(g). The unit counts every case, the two agreeing ones included, so a book that
    reaches neither agreeing case is visibly unexercised."""
    # The twin row is read from the file unless the caller hands it over (a fixture does).
    twin = inv.get("_twin") or next((r for r in load_invariants() if r["id"] == inv.get("twin_of")), None)
    if twin is None:
        tally = Tally("printed Day/Night bill (the twin row is missing from the file)")
        return tally
    cases = defaultdict(int)
    tally = Tally("")
    for a, i in _two_register_page_bills(book):
        x = _num(i.get("default_tariff_excess_p_per_kwh")) or 0.0
        outcome, r, c, why = _e7_invoice_grade(twin, a, i)
        where = "{} bill {} to {}".format(a.cid, i["period_start"], i["period_end"])
        if x > 0 and _d(i["period_end"]) < date(2019, 1, 1):
            case = "b"
        elif x > 0 and i.get("term_tariff_type") == "fixed":
            case = "e"
        elif outcome in ("NOT_GRADED", "STRADDLE_FLAG"):
            case = "g"
        elif x > 0 and outcome == "WITHIN":
            case = "a"
        elif x > 0 and outcome == "WITHIN_TOLERANCE":
            case = "d"
        elif x > 0:
            agree = c * _tol(twin, "upper_relative") + 0.5 / float(i["consumption_kwh"]) + 0.00005
            case = "agreeing note" if abs(x - (r - c)) <= agree else "c"
        elif outcome == "OVER":
            case = "f"
        else:
            case = "no note, within"
        cases[case] += 1
        if case == "g":
            tally.unbounded += 1
            continue
        tally.checked += 1
        if case in ("a", "b", "c"):
            tally.hit("breach", where, x, None if r is None else round(r - c, 4),
                      "({}) printed excess against the multi-register grade".format(case))
        elif case in ("d", "e", "f"):
            tally.hit("flag", where, x, None if r is None else round(r - c, 4), "({})".format(case))
    tally.unit = "printed Day/Night bill ({})".format(
        ", ".join("{} {}".format(k, n) for k, n in sorted(cases.items())) or "none")
    return tally


def ev_billed_ex_vat_reconciles(inv, book):
    """Per account: B, the page's bills before VAT (amount less `vat_gbp`, so each bill grades on
    its own VAT), against R, the page's "Revenue, before VAT". U is the before-VAT amount of every
    bill after the last bill on an actual read. T, the unbilled tail, is zero here: the account's
    end is its last billed day on this record, so no tail can be measured. W, the back-billing write-off,
    is not identifiable on the page (the row's GAP), so a shortfall below the lower side on an
    account with any write-off is a flag, never a breach; so is one on an account whose estimated run
    is still open at the record's end (`_estimated_run_open`). E, the Energy Price Guarantee support the
    government paid on the settled volume (each bill's `epg_support_gbp`), is revenue the household
    was never billed, so B + E is graded; a book whose page predates the field reads E as 0."""
    tally = Tally("account (page revenue against page bills before VAT)")
    tol = float(inv.get("tolerance_share") or 0.01)
    for a in book:
        pr = a.printed
        if pr is None or not pr.get("lifetime_revenue_gbp"):
            continue
        r = float(pr["lifetime_revenue_gbp"])
        bills = _printed_bills(a)
        if not bills:
            continue
        ex = [float(i.get("amount_gbp") or 0.0) - float(i.get("vat_gbp") or 0.0) for i in bills]
        last_a = max((n for n, i in enumerate(bills) if i.get("read_type") in ACTUAL_READ_TYPES), default=-1)
        u = sum(ex[last_a + 1:])
        e = sum(float(i.get("epg_support_gbp") or 0.0) for i in bills)
        b = round(sum(ex) + e, 2)
        w = sum(_barred_before_vat(i) for i in bills)
        written_off = float((pr.get("page_totals") or {}).get("total_written_off_gross_gbp") or 0.0)
        tally.band("{} {} R {:.2f}".format(a.cid, a.fuel, r), b, round(r - u - w - tol * r, 2),
                   round(r + u + tol * r, 2),
                   below="flag" if written_off > 0 or _estimated_run_open(bills, last_a, pr) else "breach")
    return tally


def _estimated_run_open(bills, last_a: int, pr) -> bool:
    """True when the account's estimated run is still unread at the record's end: a bill after its
    last actual read, and no final bill closing the account on or after the last bill. U bounds such
    a run's error by its own size, which nothing establishes: the knowledge page's K2 says billed
    differs from consumed "until the next actual read", either sign, with no magnitude. So a shortfall
    there is evidence, not an error the record can show (PROS-2025-0095g, f7e17b1316: a 1-7 Jun
    estimate 178% short of the settled week). A closed account's estimated final bill closed its run,
    and keeps its breach."""
    if last_a >= len(bills) - 1:
        return False
    last = str(bills[-1].get("date") or bills[-1].get("period_end") or "")
    return not any(f >= last for f in pr.get("final_bills") or ())


def _barred_before_vat(bill) -> float:
    """W's share on one bill: what SLC 21BA barred from its catch-up, before VAT. The page prints the
    bar (`catchup_written_off_gbp`) gross, as the assembly takes it from the gross raw delta; the
    ledger's `total_written_off_gross_gbp` never holds it, so before this the row read W as 0 and a
    capped catch-up breached below (OCC-cc0c78690877g, f7e17b1316: 28.26 barred, 30.20 short). It is
    taken to before-VAT at the catch-up's own net share, or the bill's where the catch-up has none."""
    barred = _num(bill.get("catchup_written_off_gbp")) or 0.0
    if barred <= 0:
        return 0.0
    net, vat = _num(bill.get("catchup_adjustment_gbp")), _num(bill.get("catchup_vat_gbp"))
    if not net or vat is None:
        net, vat = float(bill.get("amount_gbp") or 0.0) - float(bill.get("vat_gbp") or 0.0), _num(bill.get("vat_gbp"))
    return barred * net / (net + vat) if net and vat is not None and net + vat else barred


#: The row's MISSED: a collection not paid by its due date counts from the day after it. (It read the
#: 30-day Bacs re-presentation window until 2026-10-29; that window is a retry, not a miss.)
COLLECTION_WINDOW = timedelta(days=1)


def _last_day_to_pay(due: date, method, holidays: frozenset) -> date:
    """A direct debit due on a weekend or bank holiday is collected on the next Bacs processing day,
    and that day is on time (`payments_and_direct_debit_2026-10-25.md`, "The day a collection
    lands"). The page counts such a bill from the day after it, so the row must too: on the
    4456eac706 book, as of Monday 23 Jun 2025, all 99 breaches were DDs due Sat 21 or Sun 22 Jun,
    counted due here and not yet missable on the page. Any other method keeps its due date."""
    while method == DIRECT_DEBIT and _non_processing_kind(due, holidays):
        due += timedelta(days=1)
    return due


def ev_payment_record(inv, book):
    """Per account, the page's printed counter ("N payments, R returned, M missed", `payment_record`)
    against the collections due: every bill sent for collection, by direct debit or standard
    credit, whose due date has passed by the page's as-of date. A prepayment
    statement is no collection. Breach unless N + M equals the count due, and unless R is at most
    three per DD collection due and M_dd at most R."""
    tally = Tally("account (printed payment counter against collections due)")
    holidays = _bank_holiday_dates()
    for a in book:
        pr = a.printed
        rec = (pr or {}).get("payment_record")
        if pr is None or rec is None:
            continue
        as_of = (pr.get("page_totals") or {}).get("as_of_date")
        if not as_of:
            continue
        as_of = _d(as_of)
        method = {}
        for e in pr.get("page_ledger") or ():
            if e.get("invoice_number") is not None and e.get("method"):
                method.setdefault(e["invoice_number"], e["method"])
        due = [i for i in _printed_bills(a) if i.get("document_type", "bill") == "bill" and i.get("due_date")
               and _last_day_to_pay(_d(i["due_date"]), method.get(i.get("invoice_number")), holidays)
               + COLLECTION_WINDOW <= as_of
               and method.get(i.get("invoice_number")) != PREPAYMENT]
        if not due:
            continue
        n, r, m = (int(rec.get(k) or 0) for k in ("payments", "returned", "missed"))
        dd = sum(1 for i in due if method.get(i.get("invoice_number")) == DIRECT_DEBIT)
        where = "{} {} {} payments, {} returned, {} missed; {} due".format(a.cid, a.fuel, n, r, m, len(due))
        tally.checked += 1
        if n + m != len(due):
            tally.hit("breach", where, n + m, len(due), "paid + missed != due")
        elif r > 3 * dd:
            tally.hit("breach", where, r, 3 * dd, "returns over three per DD collection")
        elif int(rec.get("missed_dd") or 0) > r:
            tally.hit("breach", where, rec.get("missed_dd"), r, "missed DD without a return")
    return tally


#: Leg 3's month cut: CalTRACK's 365-day baseline less its 37 missing days (10%), read in months.
CARBON_FULL_YEAR_MIN_MONTHS = 11


def ev_carbon_matches_usage(inv, book):
    """Per account-year, legs 1 and 2: the carbon panel's kWh against the usage panel's months of
    the same year (within max(12 kWh, 1%)), and its months billed against the usage panel's months.
    Leg 3, per fuel-year: a printed `co2e_kg` beside the leg's own `full_year` false, or beside fewer
    than 11 months billed, breaches. A panel that predates the per-leg `full_year` is graded on the
    months alone."""
    tally = Tally("account-year on both panels")
    for a in book:
        pr = a.printed
        if pr is None or not pr.get("carbon_years"):
            continue
        usage = defaultdict(list)
        for m in pr.get("usage_monthly") or ():
            usage[int(m["month"][:4])].append(float(m.get("kwh") or 0.0))
        for y, leg in sorted(pr["carbon_years"].items()):
            y = int(y)
            if leg.get("co2e_kg") is not None:
                tally.checked += 1
                months = leg.get("months_billed")
                if leg.get("full_year") is False or (
                        months is not None and int(months) < CARBON_FULL_YEAR_MIN_MONTHS):
                    tally.hit("breach", "{} {} {} part year".format(a.cid, a.fuel, y),
                              leg["co2e_kg"], None, "part year prints a figure")
            if y not in usage:
                continue
            ku, kc = sum(usage[y]), float(leg.get("kwh") or 0.0)
            where = "{} {} {}".format(a.cid, a.fuel, y)
            tol = max(12.0, 0.01 * ku)
            tally.band(where, round(kc, 1), round(ku - tol, 1), round(ku + tol, 1))
            if leg.get("months_billed") is not None and int(leg["months_billed"]) != len(usage[y]):
                tally.hit("breach", where + " months", leg["months_billed"], len(usage[y]), "months")
    return tally


def ev_smart_billed_on_reads(inv, book):
    """Book leg: per fuel-year, the share of Smart accounts' bills read from a smart meter that are on
    an estimate (each account's first bill excluded), within [lower, upper(fuel)]. Account leg, flag: more than six estimated
    bills in a row on a Smart account."""
    tally = Tally("fuel-year of Smart bills")
    upper = inv.get("upper") or {}
    lower = float(inv.get("lower") or 0.0)
    counts = defaultdict(lambda: [0, 0])
    # A Smart bill is one read from a smart meter. The header is the type at the page's date, so on an
    # exchanged supply point it would count the traditional meter's bills as Smart ones: 14 fuel-years
    # breached on the a2e997fff2 book, all of them the 195 exchanged points. A book whose bills carry
    # no type falls back to the header.
    typed = any(p.get("meter_type") is not None for a in book for p in a.periods)
    for a in book:
        pr = a.printed
        if pr is None or pr.get("meter_type") != "Smart":
            continue
        own = {p["period_start"]: p.get("meter_type") for p in a.periods if p.get("period_start")}
        run = 0
        for i in _printed_bills(a)[1:]:
            if typed and own.get(i["period_start"]) != "smart":
                run = 0
                continue
            c = counts[(a.fuel, int(i["period_start"][:4]))]
            c[1] += 1
            if i.get("read_type") == "E":
                c[0] += 1
                run += 1
                if run == 7:
                    tally.hit("flag", "{} {} from {}".format(a.cid, a.fuel, i["period_start"]), run, 6, "run")
            else:
                run = 0
    for (fuel, y), (e, n) in sorted(counts.items()):
        tally.band("{} {} ({} of {})".format(fuel, y, e, n), round(e / n, 4), lower,
                   float(upper.get(fuel)) if upper.get(fuel) is not None else None, below="flag")
    if not counts:
        tally.unbounded += 1
    return tally


def ev_dual_fuel_reads_together(inv, book):
    """Book leg: over every bill period a household's two Traditional legs both bill, the share of
    periods with an actual read on either that have it on one fuel only, within [lower, upper]
    widened by the book's own sampling bound. Above breaches (the meters read apart); below flags."""
    tally = Tally("book of traditional dual-fuel bill periods")
    read = {"A", "M", "C"}
    both = one = 0
    for legs in _household_legs(book).values():
        fuel = {a.printed.get("commodity"): a for a in legs if a.printed.get("meter_type") == "Traditional"}
        if set(fuel) != {"electricity", "gas"} or len(legs) != 2:
            continue
        by_end = [{i["period_end"]: i.get("read_type") in read for i in _printed_bills(fuel[f])
                   if i.get("document_type", "bill") == "bill"} for f in ("electricity", "gas")]
        for end in by_end[0].keys() & by_end[1].keys():
            e, g = by_end[0][end], by_end[1][end]
            both += e and g
            one += e != g
    n = both + one
    if not n:
        tally.unbounded += 1
        return tally
    lower, upper = float(inv.get("lower") or 0.0), float(inv["upper"])
    # Each side widened by its own sampling bound: at the floor the spread is the floor's, not the ceiling's.
    tally.band("one fuel read of {} periods with a read".format(n), round(one / n, 4),
               max(0.0, 2 * lower - _binomial_upper(n, lower)), _binomial_upper(n, upper), below="flag")
    return tally


def _meter_word(panel: str, v):
    """One printed meter-type rendering as a word: smart / traditional / hh / none (not recorded)."""
    if panel == "header":
        return {"Smart": "smart", "Traditional": "traditional", "HH": "hh"}.get(v, "none")
    if panel == "cast":
        return {"Yes": "smart", "No": "traditional"}.get(v, "none")
    return {True: "smart", False: "traditional"}.get(v, "none")


def ev_meter_type_one_value(inv, book):
    """Per account (one supply point), every meter-type rendering the household's pages print is one
    value (leg 1, breach). Leg 2 reads the bills' own `meter_type` from the export: the header equals
    the latest bill's, and the type changes between bills only once, traditional to smart: the exchange,
    dated by the first bill read from the new meter. A reversal or a second change breaches. A book whose periods predate the
    field skips leg 2. An HH header is a settlement class and sits beside 'none'.
    Leg 3 (the day-clock sentence) is drawn by the browser from the header, so it has no data here."""
    tally = Tally("supply points printing a meter type")
    # The export writes `meter_type` on every period, None where the ledger has none. So "predates the
    # field" is a fact about the book, not the period: re-grading a 37abacdf42 book breached 1,293 of
    # 1,293 on bills that could not carry a type. One typed bill anywhere and None means unknown.
    book_carries_the_field = any(p.get("meter_type") is not None for a in book for p in a.periods)
    book_dates_exchanges = any(p.get("meter_exchanged_on") for a in book for p in a.periods)
    for a in book:
        pm = (a.printed or {}).get("panel_meters")
        if not pm:
            continue
        words = {}
        for panel, v in pm.items():
            for n, one in enumerate(v if isinstance(v, list) else [v]):
                words["{}[{}]".format(panel, n) if isinstance(v, list) else panel] = _meter_word(panel, one)
        tally.checked += 1
        header = words.get("header")
        others = {k: w for k, w in words.items() if k != "header"}
        if header == "hh":
            bad = {k: w for k, w in others.items() if w != "none"}
        else:
            bad = {k: w for k, w in others.items() if w != header}
        if bad:
            tally.hit("breach", "{} {} header={} but {}".format(a.cid, a.fuel, header, bad), 1, 0, "above")
        billed = [(p["period_start"], _meter_word("bill", {"smart": True, "traditional": False}.get(p["meter_type"])))
                  for p in a.periods if book_carries_the_field and "meter_type" in p]
        ends = {p["period_start"]: (p.get("period_end"), p.get("meter_exchanged_on")) for p in a.periods}
        if not billed:
            continue
        if header != "hh" and header != billed[-1][1]:
            tally.hit("breach", "{} {} header={} but its latest bill holds {}".format(
                a.cid, a.fuel, header, billed[-1][1]), 1, 0, "above")
        changes = [(prev, when, was, now) for (prev, was), (when, now) in zip(billed, billed[1:]) if now != was]
        for k, (prev, when, was, now) in enumerate(changes):
            # One traditional -> smart change is the exchange (41edb5fcd put it in the world), dated
            # by the first bill read from the new meter: the observable unbilled_energy_and_revenue_
            # assurance.md s.4e names. Anything else is a type that moved with no exchange behind it.
            # A book whose bills carry `meter_exchanged_on` (the supplier's own record of the visit)
            # must also date that change inside the bill's window, so a relabel with no exchange behind
            # it breaches again rather than passing as the first change.
            if k == 0 and (was, now) == ("traditional", "smart"):
                if not book_dates_exchanges:
                    continue
                was_end, now_end, on = ends[prev][0], ends[when][0], ends[when][1]
                if on and was_end and now_end and str(was_end)[:10] < str(on)[:10] <= str(now_end)[:10]:
                    continue
            tally.hit("breach", "{} {} the bill from {} holds {} after {}, with no exchange date".format(
                a.cid, a.fuel, when, now, was), 1, 0, "above")
    return tally


#: Monthly shares of domestic use, DESNZ Energy Trends Table 5.5 (electricity, "Domestic sales")
#: and Table 4.2 (gas, "Domestic"), 2023-2025 averages, as the shaping note tabulates them
#: (docs/market_research/how_a_supplier_shapes_an_estimate_for_an_unread_month.md §2 and §4).
MONTHLY_SHARE = {
    "electricity": (10.81, 8.87, 9.12, 8.14, 7.25, 6.73, 6.78, 6.96, 7.30, 8.18, 9.65, 10.22),
    "gas": (17.05, 13.42, 12.30, 7.87, 4.10, 2.61, 2.33, 2.29, 3.43, 7.13, 12.24, 15.22),
}


#: A Profile Class 2 (Economy 7) meter's monthly share of a year's use per register, % (UKERC's
#: ProfileClass2.csv split at the 00:30-07:30 Night window, as
#: docs/market_research/a_storage_heated_homes_default_tariff_is_two_rate.md tabulates it). A bill printing
#: Day and Night is reshaped on these, not on the domestic total's shape: Night's January is 4.1 times its
#: August, the total's 1.4.
PC2_REGISTER_SHARE = {
    "Day": (5.564, 5.077, 5.395, 4.172, 3.943, 3.603, 3.693, 3.627, 4.143, 4.508, 5.381, 5.566),
    "Night": (5.930, 5.413, 5.637, 3.557, 2.631, 1.910, 1.798, 1.438, 2.373, 2.974, 5.738, 5.929),
}
PC2_TOTAL_SHARE = tuple(d + n for d, n in zip(*PC2_REGISTER_SHARE.values()))


def _days_in_month(d: date) -> int:
    return (_month_end(date(d.year, d.month, 1)) - date(d.year, d.month, 1)).days + 1


def _shape(fuel: str, a: date, b: date, share: tuple[float, ...] | None = None) -> float:
    """Mean daily share of the year's use over [a, b] inclusive, on `share` (default: the fuel's)."""
    share, d, n, total = share or MONTHLY_SHARE[fuel], a, 0, 0.0
    while d <= b:
        total += share[d.month - 1] / _days_in_month(d)
        n += 1
        d += timedelta(days=1)
    return total / n if n else 0.0


def _meter_reads(bills) -> list[tuple[int, date, float]]:
    """(bill index, read day, closing read) for every bill on an actual read."""
    return [(n, _d(i["period_end"]), float(i["closing_read_kwh"])) for n, i in enumerate(bills)
            if i.get("read_type") in ACTUAL_READ_TYPES and i.get("closing_read_kwh") is not None]


def _register_reads(i, which: str = "closing_read_kwh") -> dict[str, float] | None:
    """{Day, Night: read} when the bill prints both Economy 7 registers with their reads, else None."""
    regs = {r.get("label"): r.get(which) for r in i.get("registers") or ()}
    if set(regs) != set(PC2_REGISTER_SHARE) or any(v is None for v in regs.values()):
        return None
    return {k: float(v) for k, v in regs.items()}


def _by_serial(a):
    out = defaultdict(list)
    for i in _printed_bills(a):
        out[i.get("meter_serial")].append(i)
    return out


def _daily(i) -> float | None:
    days = i.get("days_in_period") or ((_d(i["period_end"]) - _d(i["period_start"])).days + 1)
    return float(i["consumption_kwh"]) / days if days and i.get("consumption_kwh") is not None else None


def ev_estimate_follows_reads(inv, book):
    """Per estimated bill, against the estimation policy the supplier declares (the row's
    `declared_policy`). On the quote rung, before the supplier's own reads span `switch_days` from
    the change-of-supply day, the estimate is one annual figure spread by the shape: each bill's
    implied annual (daily use over the mean daily share) within `quote_q` of its meter's median, on
    meters with two or more such bills. On the reads rung, with two actual reads before it: its daily
    use against the shaped short reference (the last two reads) and every long reference (a window of
    182 days to 36 months ending at the last read, from an actual read or the change-of-supply opening
    read), within (1 - t) x the least and (1 + t) x the greatest. Flag an estimate that went the wrong
    way after a read-confirmed change, against the longest 182-365-day window from actual reads."""
    t_of = {"electricity": 0.30, "gas": 0.40}
    t_of.update(inv.get("t") or {})
    policy = inv.get("declared_policy") or {}
    switch_days = int(policy.get("switch_days", 182))
    quote_q = float(policy.get("quote_q", 0.05))
    # Where the supplier blends its registry figure toward each read it holds (the BSC's FYC*SPAR
    # weight), the quote rung's one figure holds only between two reads: a read moves it. Graded as one
    # figure per meter, the blend's step at the first read breached 44 bills on 17 cb93f7760c accounts.
    moves = policy.get("quote_figure_moves_at_each_read") or {}
    moves_fuels = set(moves.get("fuels") or ())
    moves_classes = {str(c) for c in moves.get("profile_classes") or ()}
    tally = Tally("estimated bill on a rung its declared policy grades")
    for a in book:
        if a.printed is None or a.fuel not in MONTHLY_SHARE:
            continue
        t = float(t_of[a.fuel])
        first_bill = _printed_bills(a)[0]["period_start"] if _printed_bills(a) else None
        acquired = a.printed.get("acquisition_date")
        figure_moves = a.fuel in moves_fuels and str(a.printed.get("profile_class")) in moves_classes
        for serial, bills in _by_serial(a).items():
            reads = _meter_reads(bills)
            # The supply starts on the page's acquisition date where that is earlier than the first
            # bill printed: a bill held before issue is not on the page, but the supply it billed is,
            # and the supplier's register log opens on it. SYN-2016-582's Dec-Mar bills were held,
            # and dated from April its Aug and Sep reads-rung estimates graded on the quote rung.
            start_day = _d(bills[0]["period_start"])
            if acquired and bills[0]["period_start"] == first_bill:
                start_day = min(start_day, _d(acquired))
            supply_start = start_day - timedelta(days=1)
            opening = bills[0].get("opening_read_kwh")
            switch = ([(supply_start, float(opening))] if opening is not None else [])
            # Each actual read's register reads, by read day, so a reference can be taken per register.
            by_register = {_d(i["period_end"]): _register_reads(i) for i in bills
                           if i.get("read_type") in ACTUAL_READ_TYPES}
            by_register[supply_start] = _register_reads(bills[0], "opening_read_kwh")
            quote = defaultdict(list)
            for n, i in enumerate(bills):
                if i.get("read_type") != "E":
                    continue
                start = _d(i["period_start"])
                held = [r for r in reads if r[1] <= start and r[0] < n]
                e = _daily(i)
                if e is None:
                    continue
                # A bill printing Day and Night is a PC2 meter: its supplier estimates each register on
                # PC2's shape, so the row reshapes on it too (graded on PC1's, a storage home's winter
                # estimate read high and its summer low: 170 breaches on the cd4fc5b8d8 book).
                pc2 = _register_reads(i) is not None
                total_share = PC2_TOTAL_SHARE if pc2 else None
                if not held or (held[-1][1] - supply_start).days < switch_days:
                    here = _shape(a.fuel, start, _d(i["period_end"]), total_share)
                    if here > 0:
                        quote[held[-1][1] if figure_moves and held else None].append(("{} {} {} bill {} to {}".format(
                            a.cid, a.fuel, serial, i["period_start"], i["period_end"]), e / here))
                    continue
                if len(held) < 2:
                    continue
                (_, d1, c1), (_, d2, c2) = held[-2], held[-1]
                if d2 <= d1:
                    continue
                here = _shape(a.fuel, start, _d(i["period_end"]), total_share)

                def shaped(da, ca):
                    ra, r2 = by_register.get(da), by_register.get(d2)
                    if pc2 and ra and r2:
                        return sum((r2[k] - ra[k]) / (d2 - da).days
                                   * _shape(a.fuel, start, _d(i["period_end"]), PC2_REGISTER_SHARE[k])
                                   / _shape(a.fuel, da + timedelta(days=1), d2, PC2_REGISTER_SHARE[k])
                                   for k in PC2_REGISTER_SHARE)
                    return (c2 - ca) / (d2 - da).days * here / _shape(
                        a.fuel, da + timedelta(days=1), d2, total_share)
                s_short = shaped(d1, c1)
                longs = [(da, ca) for _, da, ca in held[:-1] if 182 <= (d2 - da).days <= 365]
                s_long = shaped(*longs[0]) if longs else s_short
                # Which advance a bill estimate follows is the row's GAP; the published methods bound
                # it: six months (the AA) to 36 months (Xoserve's AQ), from any read the supplier holds.
                lawful = [shaped(da, ca) for da, ca in switch + [(da, ca) for _, da, ca in held[:-1]]
                          if 182 <= (d2 - da).days <= 1095]
                where = "{} {} {} bill {} to {}".format(a.cid, a.fuel, serial, i["period_start"], i["period_end"])
                lo, hi = (1 - t) * min([s_short, *lawful]), (1 + t) * max([s_short, *lawful])
                before = len(tally.breaches)
                tally.band(where, round(e, 3), round(lo, 3), round(hi, 3))
                if len(tally.breaches) == before and (
                        (s_short > s_long and e < 0.9 * s_long) or (s_short < s_long and e > 1.1 * s_long)):
                    tally.hit("flag", where, round(e, 3), round(s_long, 3), "wrong direction")
            for figure in quote.values():
                if len(figure) < 2:
                    continue
                med = statistics.median(v for _, v in figure)
                for where, v in figure:
                    tally.band(where, round(v, 1), round((1 - quote_q) * med, 1), round((1 + quote_q) * med, 1))
    return tally


def ev_estimated_run_vs_meter(inv, book):
    """Per run of two or more consecutive estimated bills on one meter with an actual read on the
    bill before it and on the bill after it: the run's daily use over the meter's own daily use
    between those reads, shaped to the run's days. Flag outside [0.5, 2], breach outside [1/3, 3]."""
    lo_b, hi_b = (inv.get("lower") or {}).get("breach", 1 / 3), (inv.get("upper") or {}).get("breach", 3.0)
    lo_f, hi_f = (inv.get("lower") or {}).get("flag", 0.5), (inv.get("upper") or {}).get("flag", 2.0)
    tally = Tally("run of estimated bills bounded by actual reads")
    for a in book:
        if a.printed is None or a.fuel not in MONTHLY_SHARE:
            continue
        for serial, bills in _by_serial(a).items():
            n = 0
            while n < len(bills):
                if bills[n].get("read_type") != "E":
                    n += 1
                    continue
                m = n
                while m < len(bills) and bills[m].get("read_type") == "E":
                    m += 1
                run, n = bills[n:m], m
                before, after = (bills[m - len(run) - 1] if m - len(run) >= 1 else None), (bills[m] if m < len(bills) else None)
                if len(run) < 2 or before is None or after is None or not all(
                        b.get("read_type") in ACTUAL_READ_TYPES and b.get("closing_read_kwh") is not None
                        for b in (before, after)):
                    continue
                d1, d2 = _d(before["period_end"]), _d(after["period_end"])
                days = sum((_d(b["period_end"]) - _d(b["period_start"])).days + 1 for b in run)
                if d2 <= d1 or not days:
                    continue
                meter = ((float(after["closing_read_kwh"]) - float(before["closing_read_kwh"])) / (d2 - d1).days
                         * _shape(a.fuel, _d(run[0]["period_start"]), _d(run[-1]["period_end"]))
                         / _shape(a.fuel, d1 + timedelta(days=1), d2))
                e_run = sum(float(b.get("consumption_kwh") or 0.0) for b in run) / days
                where = "{} {} {} run {} to {} ({} bills)".format(a.cid, a.fuel, serial, run[0]["period_start"],
                                                                  run[-1]["period_end"], len(run))
                ratio = e_run / meter if meter > 0 else math.inf
                tally.checked += 1
                if not (lo_b <= ratio <= hi_b):
                    tally.hit("breach", where, round(ratio, 3), (lo_b, hi_b), "below" if ratio < lo_b else "above")
                elif not (lo_f <= ratio <= hi_f):
                    tally.hit("flag", where, round(ratio, 3), (lo_f, hi_f), "below" if ratio < lo_f else "above")
    return tally



def _median(xs):
    xs = sorted(xs)
    n = len(xs)
    return xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2


def _next_month(d: date) -> date:
    return date(d.year + (d.month == 12), d.month % 12 + 1, 1)


def _svt_month_units(book):
    """(account, term, 1st of month, the month's one payment method or None, meter class, the SVT
    period holding that 1st or None) for each domestic account on an SVT term on the 1st of a month."""
    for a in book:
        if not a.domestic:
            continue
        for t in a.terms():
            if t.get("tariff_type") != "svt" or t["_last"] is None:
                continue
            meter = "single" if len(t["_registers"] or a.registers) == 1 else "multi"
            d = date(t["_from"].year, t["_from"].month, 1)
            if d < t["_from"]:
                d = _next_month(d)
            while d <= t["_last"]:
                methods = a.methods_between(d, _month_end(d)) - {None}
                p = next((p for p in a.periods if _d(p["period_start"]) <= d <= _d(p["period_end"])
                          and [x.get("tariff_type") for x in p.get("contracted_terms") or ()] == ["svt"]),
                         None)
                yield a, t, d, (methods.pop() if len(methods) == 1 else None), meter, p
                d = _next_month(d)


def ev_svt_one_price(inv, book):
    """One SVT price per fuel, payment method and date. Each domestic account on an SVT term on the
    1st of a month is one unit, grouped with every other account on the SVT for that fuel, month and
    payment method; its term's unit rate is graded against the group's median (0.5%), and the
    standing charge of the period holding that 1st against the group's (half a penny a day, the
    file's "equal to the penny", or a penny over the period where that is wider: the bill rounds
    days x rate to the penny, so a one-day final bill at 0.215/day prints 0.22). A unit alone in its
    group, or whose month's payments name no one method, has nothing to be compared with and is
    counted unbounded, not passed.

    Region and tariff name are read from what the company holds, which is no region and one SVT
    product per fuel (`tariff_type: svt`); so the book is one region by the company's own record,
    and a region that priced differently would show here as a breach, not hide. The one split the
    record does carry is the metering arrangement: the cap sets single-rate and multi-register
    electricity each its own level (SLC 28AD), so an Economy 7 SVT is its own tariff and is grouped
    by the registers its term prints, as `_svt_term_windows` classes it. Without that split the
    cd4fc5b8d8 book read 690 breaches, every one an E7 SVT's Day/Night blend against the
    single-rate median, and 0 within either class."""
    tally = Tally("domestic account on an SVT term on the 1st of a month (unit rate; standing charge)")
    groups = defaultdict(list)
    for a, t, d, method, meter, p in _svt_month_units(book):
        if method is None:
            tally.unbounded += 1
            continue
        days = _num(p.get("days_in_period")) if p else None
        groups[(a.fuel, method, meter, d)].append(
            (a.cid, _num(t.get("unit_rate_p_per_kwh")),
             _num(p.get("standing_charge_gbp_per_day")) if p else None,
             max(0.005, 0.01 / days) if days else 0.005))
    for (fuel, method, meter, d), units in sorted(groups.items()):
        if len(units) < 2:
            tally.unbounded += len(units)
            continue
        rates = [r for _, r, _, _ in units if r is not None]
        scs = [s for _, _, s, _ in units if s is not None]
        rate_mid = _median(rates) if rates else None
        sc_mid = _median(scs) if len(scs) > 1 else None
        for cid, rate, sc, sc_tol in units:
            where = "{} {} {} {}".format(cid, fuel, method, d.isoformat())
            tally.checked += 1
            if rate is None:
                tally.hit("breach", where, None, rate_mid, "missing")
            elif rate_mid and abs(rate - rate_mid) > 0.005 * rate_mid:
                tally.hit("breach", where + " unit rate", rate, rate_mid,
                          "above" if rate > rate_mid else "below")
            elif sc is not None and sc_mid is not None and abs(sc - sc_mid) > sc_tol:
                tally.hit("breach", where + " standing charge", sc, sc_mid,
                          "above" if sc > sc_mid else "below")
    return tally


def ev_default_dual_fuel_follows_published(inv, book):
    """The book's DD default dual-fuel cost at the benchmark, year on year, against the sign of the
    published default bill's move. A month's price per fuel is the median over the domestic accounts
    paying by DD on a single-rate SVT on its 1st (`ev_svt_one_price` holds them to one price); a
    year's cost is the mean over the months that price both fuels, so a year it prices only in part
    is graded on the months it has, and the unit names how many."""
    e_kwh, g_kwh = (float(inv["benchmark_kwh"][k]) for k in ("electricity", "gas"))
    prices = defaultdict(lambda: defaultdict(list))
    for a, t, d, method, meter, p in _svt_month_units(book):
        if method == DIRECT_DEBIT and meter == "single" and p is not None:
            prices[d][a.fuel].append((_num(t.get("unit_rate_p_per_kwh")),
                                      _num(p.get("standing_charge_gbp_per_day"))))
    by_year = defaultdict(list)
    for d, fuels in prices.items():
        legs = []
        for fuel, kwh in (("electricity", e_kwh), ("gas", g_kwh)):
            units = [(r, s) for r, s in fuels.get(fuel, ()) if r is not None and s is not None]
            if not units:
                break
            legs.append(kwh * _median([r for r, _ in units]) / 100
                        + 365 * _median([s for _, s in units]))
        else:
            by_year[d.year].append(sum(legs))
    months = {y: len(v) for y, v in by_year.items()}
    tally = Tally("year on year, DD default dual fuel at {:g}/{:g} kWh (months priced: {})".format(
        e_kwh, g_kwh, ", ".join("{} {}".format(y, n) for y, n in sorted(months.items())) or "none"))
    for row in _rows(inv):
        y = row["_from"].year
        if not by_year.get(y) or not by_year.get(y - 1):
            tally.unbounded += 1
            continue
        ratio = (sum(by_year[y]) / len(by_year[y])) / (sum(by_year[y - 1]) / len(by_year[y - 1]))
        tally.band("{} -> {} (published {})".format(y - 1, y, row.get("published_change")),
                   round(ratio, 4), _num(row.get("lower")), _num(row.get("upper")),
                   below="flag", above="flag", tol_abs=-1e-12)
    return tally


def ev_unit_rate_epg_household(inv, book):
    """The rate the household was charged, against the EPG, on every domestic SVT period inside a
    row's window. The export's period `unit_rate_p_per_kwh` is the energy line the household was
    charged over its kWh, after the Treasury's EPG share and before network and policy costs (the
    export's FIELDS say so), so the all-in household rate is it plus `non_commodity_rate / 10`.
    Tolerance is the print's own: half a penny over the period's kWh (the energy line is printed to
    the penny), half the last digit the printed rate carries (two to four decimals, whichever
    reproduces its line), and half the bound's own last digit (the file's three decimals). A period with no single rate (two
    registers), no kWh, or partly outside the window is counted unbounded, not passed."""
    rows = _rows(inv)
    tally = Tally("domestic SVT bill period inside an EPG window (household all-in rate, ex-VAT)")
    for a in book:
        if not a.domestic:
            continue
        for p in a.periods:
            start, end = _d(p["period_start"]), _d(p["period_end"])
            row = next((r for r in rows if r.get("commodity") == p.get("commodity")
                        and r["_from"] <= end and start <= r["_to"]), None)
            if row is None or [x.get("tariff_type") for x in p.get("contracted_terms") or ()] != ["svt"]:
                continue
            rate, nc, kwh = (_num(p.get("unit_rate_p_per_kwh")), _num(p.get("non_commodity_rate_gbp_per_mwh")),
                             _num(p.get("consumption_kwh")))
            if not (row["_from"] <= start and end <= row["_to"]) or rate is None or nc is None or not kwh:
                tally.unbounded += 1
                continue
            tol = 0.5 / kwh + _half_last_digit(p.get("unit_rate_p_per_kwh")) + 0.0005
            before = len(tally.breaches)
            tally.band("{} {} {}".format(a.cid, p["commodity"], p["period_start"]), rate + nc / 10.0,
                       _num(row.get("lower")), _num(row.get("upper")), tol_abs=tol)
            hit = tally.breaches[before] if len(tally.breaches) > before else None
            if hit and hit["side"] == "above" and hit["value"] <= hit["bound"] + tol + READ_TENTHS_KWH * rate / kwh:
                hit["cls"] = PRINTED_KWH_READ_TENTHS
    return tally


#: The printed kWh is the difference of two reads each printed to a tenth, so it can sit up to 0.1
#: kWh off the volume the energy line was priced on, and the printed rate (line over printed kWh)
#: moves by up to the rate x 0.1 / kWh. A breach no larger is that quantisation, not a price over
#: the EPG: all 362 of the 3d3a8ee691 book's 362 sit inside it (26 Nov). Labelled, never passed:
#: the row still grades the bill as printed, and a breach past the tenths carries no class.
READ_TENTHS_KWH = 0.1
PRINTED_KWH_READ_TENTHS = "printed_kwh_off_the_priced_kwh_by_the_two_read_tenths"


def _half_last_digit(v) -> float:
    """Half a unit of the last decimal a printed figure carries (25.08 -> 0.005)."""
    text = repr(float(v))
    return 0.5 * 10 ** -len(text.split(".")[1].rstrip("0") or "") if "." in text else 0.5


def _closing_type(p) -> str | None:
    closing = [r for r in p.get("reads", ()) if r.get("read_type") != OPENING
               and str(r.get("read_date"))[:10] == str(p["period_end"])[:10]]
    return closing[-1].get("read_type") if closing else None


def ev_estimate_run_within_tenure(inv, book):
    """Each estimate run the page prints (the Explore cast's `estimate_run` moments, read onto the
    leg they name) against that leg's exported bills up to the moment's date: the count is at most
    the bills the leg had by then, and at most the longest run of consecutive estimated bills it
    had by then; a run printed as unread "since the household joined" has no actual read on the leg
    by then. A bill is estimated where its closing read is not an actual or customer read."""
    tally = Tally("estimate run printed on the page, against its leg's bills by the moment's date")
    for a in book:
        for m in (a.printed or {}).get("estimate_runs") or ():
            on = _d(m["iso"])
            bills = [p for p in a.periods if _d(p["period_end"]) <= on]
            longest = run = actual = 0
            for p in bills:
                kind = _closing_type(p)
                actual += kind in ACTUAL_READ_TYPES
                run = 0 if kind in ACTUAL_READ_TYPES or kind is None else run + 1
                longest = max(longest, run)
            where = "{} {} run of {} on {}".format(a.cid, a.fuel, m["n"], m["iso"])
            tally.checked += 1
            if m["n"] > len(bills):
                tally.hit("breach", where, m["n"], len(bills), "above bills issued")
            elif m["n"] > longest:
                tally.hit("breach", where, m["n"], longest, "above the longest estimated run")
            elif m.get("never_read") and actual:
                tally.hit("breach", where, actual, 0, "actual reads on a leg printed as never read")
    return tally


# ── N14: a catch-up on a bill paid on receipt is the demand, dated by its issue (2026-11-04) ──────

#: SLC 21BA in force: Part A (domestic) from 1 May 2018, Part B (microbusiness) from 1 Nov 2018
#: (21BA.9(b)). The export cannot tell a microbusiness from a larger business, so every non-domestic
#: account takes Part B's date: it over-grades a larger business, the safe direction (F11).
BACK_BILLING_IN_FORCE = {"domestic": date(2018, 5, 1), "business": date(2018, 11, 1)}
#: The government's scheme credit is posted as a payment against a bill; it is no way of paying.
SCHEME_CREDIT_METHOD = "scheme_credit"


def ev_back_billing_on_receipt(inv, book):
    """Each undercharge catch-up on a credit bill the household pays on receipt, issued once 21BA is
    in force for its segment. Such a bill is the charge recovery action, so its 12 months run back
    from its ISSUE date. A bill is paid on receipt when every payment posted against it is by a way
    other than direct debit; one with no payment posted says nothing about how it was paid and is
    unbounded, and one collected by direct debit is the DD case, which this row does not grade.

    Graded where the window the catch-up says it recovers starts before issue less 12 calendar
    months. The days share of the catch-up's (VAT-inclusive) raw delta that falls before that date
    is what 21BA.1 bars on the days apportionment. A bill that bars nothing of it, where that share is
    at least a penny, breaches. A bill that bars something but less than that share is a flag: 21BA
    asks for units "reasonably considered" consumed in the window, and a profile apportionment can
    move the share, so the days share is not a bound (back_billing_and_liability.md §5, code gap 3)."""
    tally = Tally("undercharge catch-up on a credit bill paid on receipt, issued with 21BA in force")
    for a in book:
        if not a.bill_record:
            continue
        start = BACK_BILLING_IN_FORCE["domestic" if a.domestic else "business"]
        methods = defaultdict(set)
        for p in a.bill_record.get("payments") or ():
            if p.get("method") and p.get("method") != SCHEME_CREDIT_METHOD:
                methods[p.get("invoice_number")].add(p["method"])
        for b in a.bill_record.get("invoices") or ():
            if (b.get("document_type") != CREDIT_BILL or not b.get("catchup_period_start")
                    or not b.get("issue_date") or (_num(b.get("catchup_adjustment_gbp")) or 0.0) <= 0):
                continue
            issued = _d(b["issue_date"])
            paid_by = methods.get(b.get("invoice_number"), set())
            if issued < start or DIRECT_DEBIT in paid_by:
                continue
            if not paid_by:
                tally.unbounded += 1
                continue
            tally.checked += 1
            bound = _years_before(issued, 1)
            first = _d(b["catchup_period_start"])
            last = _d(b.get("catchup_period_end") or b["period_end"])
            if first >= bound:
                continue
            old_days = (min(last, bound - timedelta(days=1)) - first).days + 1
            delta = _num(b.get("catchup_raw_delta_gbp"))
            delta = _num(b.get("catchup_adjustment_gbp")) if delta is None else delta
            share = round(delta * old_days / ((last - first).days + 1), 2)
            barred = _num(b.get("catchup_written_off_gbp")) or 0.0
            where = "{} {} bill issued {} recovers from {} ({} days before issue)".format(
                a.cid, a.fuel, b["issue_date"], b["catchup_period_start"], (issued - first).days)
            if barred <= 0 and share >= 0.01:
                tally.hit("breach", where, 0.0, share, "nothing barred")
            elif 0 < barred < share - 0.01:
                tally.hit("flag", where, barred, share, "barred less than the days share")
    return tally


# ── N15: "a further bill missed" follows a bill not paid in its window (2026-11-04) ─────────────

#: The desk's plan offers, and the one that says a further bill was missed.
PLAN_OFFER = "repayment_plan_offer"
PLAN_REOFFER = "repayment_plan_reoffer"
#: Payment outcomes that put money on the account.
PAID_OUTCOMES = {"success", "credit"}


def _cash(p) -> float:
    """What one payment record put on the account: the money received, any scheme credit it carried,
    any account credit netted on it, and the part of a failed collection that was paid."""
    cash = 0.0
    if p.get("outcome") in PAID_OUTCOMES:
        cash += (_num(p.get("amount_gbp")) or 0.0) + (_num(p.get("credit_applied_gbp")) or 0.0)
        if p.get("method") != SCHEME_CREDIT_METHOD:
            cash += _num(p.get("scheme_credit_gbp")) or 0.0
    return cash + (_num(p.get("part_paid_gbp")) or 0.0)


def _bills_missed(accts) -> list[tuple[date, bool]]:
    """(due date, missed) for every credit bill of the household. Missed when what landed on the bill's
    own leg between its issue and its due date, both inclusive, is short of it: a bill is missed when it
    is not paid by its due date (company_debt_management.md, the 2026-11-03 section and "Paid means what
    the bill asked (2026-11-04)"). What landed is read from the payment records posted against this bill,
    or against no bill: cash, scheme credit, and account credit netted on a payment that went through,
    each on the record's own date. The bill's `credit_applied_gbp` is not read: on a returned collection
    it is a credit bill that settled the debt months later, which does not un-miss it. A payment posted
    against an older bill pays that bill, not this one (the payment names its bill, the remittance of
    account_hierarchy_payment_allocation.md s.1; oldest-first would give it to the older bill too).
    A bill of nothing or less is never missed."""
    out = []
    for a in accts:
        rec = a.bill_record or {}
        pays = [(p.get("invoice_number"), _d(p["payment_date"]), _cash(p))
                for p in rec.get("payments") or () if p.get("payment_date")]
        for b in rec.get("invoices") or ():
            if b.get("document_type") != CREDIT_BILL or not (b.get("issue_date") and b.get("due_date")):
                continue
            issued, due, n = _d(b["issue_date"]), _d(b["due_date"]), b.get("invoice_number")
            total = _num(b.get("total_amount_gbp")) or 0.0
            landed = sum(x for m, d, x in pays if m in (n, None) and issued <= d <= due)
            out.append((due, total > 0.005 and landed < total - 0.005))
    return out


#: A returned direct debit may be re-presented up to twice within 30 days, for the same amount (Bacs;
#: how_a_gb_supplier_decides_to_write_off_a_failed_payment.md (a)). A failure of the same instalment
#: within this many days of its first failure is a re-presentation: the same scheduled payment.
REPRESENTATION_DAYS = 30


def _instalments_missed(accts) -> list[tuple[date, bool]]:
    """(collection date, missed) for every level-DD instalment of the household, both legs
    (company_debt_management.md, "A returned level instalment is a missed scheduled payment, and the bill
    it pays is not (2026-11-11)"). An instalment is one leg's level collections against one invoice
    number: its failures within `REPRESENTATION_DAYS` of the first are its re-presentations and count
    once, on the first failure's date. It is missed when that first failure's paid part is short of
    what it asked (`amount_gbp`) by more than half a penny; a failure that asked nothing is not missed.
    A failed level record naming no invoice cannot be matched to a first failure, so each is its own
    instalment. A level collection that went through is an instalment paid, read only so a breach can say
    that something fell due."""
    out = []
    for a in accts:
        firsts: dict = {}
        for p in sorted((p for p in (a.bill_record or {}).get("payments") or ()
                         if p.get("level_dd") and p.get("payment_date")), key=lambda p: p["payment_date"]):
            on, n = _d(p["payment_date"]), p.get("invoice_number")
            if p.get("outcome") != "failed":
                out.append((on, False))
                continue
            first = firsts.get(n) if n is not None else None
            if first is not None and on <= first + timedelta(days=REPRESENTATION_DAYS):
                continue                                        # a re-presentation of the same payment
            firsts[n] = on
            asked = _num(p.get("amount_gbp"))
            out.append((on, asked is None or (_num(p.get("part_paid_gbp")) or 0.0) < asked - 0.005))
    return out


def ev_reoffer_follows_a_missed_bill(inv, book):
    """Each re-offer of the repayment plan, the desk's "a further bill missed", once per household
    journey. A FURTHER missed payment is one the previous plan offer did not answer, so the re-offer
    needs, on or after the journey's previous plan offer or re-offer and on or before the re-offer
    itself, either a bill of the household falling due that was missed, or a level-DD instalment of
    the household whose collection was returned (its first failure, not a re-presentation). Nothing
    due, or everything due paid, breaches. A household whose legs carry no bill record is unbounded."""
    tally = Tally("re-offer of the repayment plan (a further bill missed)")
    for ba, accts in _households(book).items():
        journeys = _journeys(accts)
        if not journeys:
            continue
        if not any(a.bill_record for a in accts):
            tally.unbounded += sum(k == PLAN_REOFFER for j in journeys for k, _ in _events(j))
            continue
        due = _bills_missed(accts) + _instalments_missed(accts)
        for i, j in enumerate(journeys):
            previous = None
            for kind, on in _events(j):
                if kind not in (PLAN_OFFER, PLAN_REOFFER):
                    continue
                if kind == PLAN_REOFFER:
                    tally.checked += 1
                    window = [missed for d, missed in due
                              if (previous is None or previous <= d) and d <= on]
                    if not any(window):
                        tally.hit("breach", "{} journey {} re-offer {} (previous offer {})".format(
                            ba, i, on, previous), len(window),
                            "a bill or level instalment due since the previous offer, missed",
                            "every bill and level instalment due since the previous offer paid" if window
                            else "no bill or level instalment due since the previous offer")
                previous = on
    return tally


# ── N16: the tariff Explore prints is the term the bill records (2026-11-04) ────────────────────

#: How the cast spells a term's kind, and the date it prints beside it ("Fixed from 24 Jan 2024",
#: "Standard variable since 1 Feb 2020"); "Electricity: ...; Gas: ..." names each fuel's.
TARIFF_KINDS = (("fixed", "fixed"), ("standard variable", "svt"))
LABEL_DATE = re.compile(r"\b(?:from|since) (\d{1,2} [A-Z][a-z]{2} \d{4})")
LABEL_FUEL = re.compile(r"^(Electricity|Gas):\s*")


def _label_claims(text: str) -> list[tuple[str | None, str | None, date | None]]:
    """(fuel or None for every fuel, kind or None if unread, printed date or None) per claim."""
    from datetime import datetime
    out = []
    for part in str(text or "").split(";"):
        part, fuel = part.strip(), None
        m = LABEL_FUEL.match(part)
        if m:
            fuel, part = m.group(1).lower(), part[m.end():]
        kind = next((k for word, k in TARIFF_KINDS if part.lower().startswith(word)), None)
        d = LABEL_DATE.search(part)
        out.append((fuel, kind, datetime.strptime(d.group(1), "%d %b %Y").date() if d else None))
    return out


def _svt_since(terms, term) -> date:
    """The first day of the unbroken run of SVT terms that holds `term`: the default tariff's terms
    are cut at every cap window, so one stay on it is several terms."""
    start = term["_from"]
    for t in sorted(terms, key=lambda t: t["_from"], reverse=True):
        if t.get("tariff_type") == "svt" and t["_last"] is not None and t["_last"] + timedelta(days=1) == start:
            start = t["_from"]
    return start


def ev_cast_tariff_label(inv, book):
    """Each Explore cast moment, per fuel leg it speaks for, against the contracted term the leg's
    bills record for the moment's date (on or after the leg's last supplied day, the term it ended
    on; before its first, unbounded). The moment's two printed labels are both read. A printed kind
    other than the term's, or a fixed term printed from a day other than its start, breaches. A
    default tariff printed "since" a day other than the start of its unbroken SVT run is a flag: the
    page may date the stay by its first whole bill, and that reading is not the row's to rule out.
    So is the kind of the term that ended the day before, on a moment dated the day a term starts,
    and a label the row cannot read. One hit per moment and leg, the breach first."""
    tally = Tally("Explore cast moment x fuel leg it prints a tariff for")
    for a in book:
        if not a.cast_tariffs or a.start is None:
            continue
        terms = a.terms()
        for m in a.cast_tariffs:
            on = _d(m["iso"])
            claims = [(panel, kind, printed) for panel, text in m["labels"]
                      for fuel, kind, printed in _label_claims(text) if fuel in (None, a.fuel)]
            if not claims:
                continue
            if on < a.start:
                tally.unbounded += 1
                continue
            day = min(on, a.end)
            held = next((t for t in terms if t["_from"] <= day <= (t["_last"] or a.end)), None)
            if held is None:
                tally.unbounded += 1
                continue
            tally.checked += 1
            where = "{} {} {} {}".format(a.cid, a.fuel, m["iso"], m.get("kind"))
            billed = held.get("tariff_type")
            starts = _svt_since(terms, held) if billed == "svt" else held["_from"]
            wrong = [(p, k, d) for p, k, d in claims if k is not None and k != billed]
            dated = [(p, k, d) for p, k, d in claims if k == billed and d is not None and d != starts]
            # A moment dated on the day a term starts may show the household as it stood up to it
            # (a renewal decision is dated by the term it begins): the kind of the term that ended
            # the day before is a flag there, not a breach.
            before = next((t for t in terms if t["_last"] == day - timedelta(days=1)), None)
            if wrong and held["_from"] == day and before is not None and all(
                    k == before.get("tariff_type") for _, k, _ in wrong):
                tally.hit("flag", where, wrong[0][1], billed, "term boundary")
            elif wrong:
                tally.hit("breach", where + " " + ",".join(sorted({p for p, _, _ in wrong})),
                          wrong[0][1], billed, "kind")
            elif dated and billed == "fixed":
                tally.hit("breach", where, dated[0][2].isoformat(), starts.isoformat(), "fixed start")
            elif dated:
                tally.hit("flag", where, dated[0][2].isoformat(), starts.isoformat(), "svt since")
            elif any(k is None for _, k, _ in claims):
                tally.hit("flag", where, None, billed, "label not read")
    return tally


def grade_cast_tariff_labels(cast_path: Path, raw_book: dict[str, dict]) -> Tally:
    """INV_CAST_TARIFF_LABEL_IS_THE_BILLED_TERM on one cast file against one book (`load_book`)."""
    cast = load_cast_tariffs(cast_path)
    accounts = []
    for cid, raw in raw_book.items():
        moments = cast.get(raw.get("billing_account_id") or cid)
        accounts.append(Account(cid, dict(raw, cast_tariffs=moments) if moments else raw))
    return ev_cast_tariff_label(None, accounts)


_PRINTED_KIND = (("standard variable", "svt"), ("fixed", "fixed"), ("deemed", "deemed"),
                 ("flexible", "flex"), ("pass-through", "pass_through"))


def ev_page_tariff_label(inv, book):
    """Each printed bill against the contracted terms the export records over its period. Breach: the
    bill's own `term_tariff_type`, or the kind its `tariff_name` prints, is not a term in force over
    the period, or the label names another fuel. Flag: the period crosses a term change and the
    label names one term; the term is deemed, flex or pass-through (no source sets their printed
    name); the label cannot be read. A bill with no label or no term over its period is not graded."""
    tally = Tally("printed bill with a tariff label")
    for a in book:
        if not a.printed or a.start is None:
            continue
        terms = a.terms()
        for b in a.printed.get("invoices") or ():
            label = b.get("tariff_name")
            if not label or (b.get("document_type") or "bill") != "bill":
                continue
            lo, hi = _d(b.get("period_start") or b["date"]), _d(b.get("period_end") or b["date"])
            held = {t.get("tariff_type") for t in terms if t["_from"] <= hi and lo <= (t["_last"] or a.end)}
            if not held:
                tally.unbounded += 1
                continue
            tally.checked += 1
            where = "{} {} {}".format(a.cid, b.get("date"), label)
            kind = next((k for w, k in _PRINTED_KIND if str(label).lower().startswith(w)), None)
            fuel = str(b.get("commodity") or a.fuel or "")
            if b.get("term_tariff_type") not in held:
                tally.hit("breach", where, b.get("term_tariff_type"), sorted(held), "term not in force")
            elif kind is not None and kind not in held:
                tally.hit("breach", where, kind, sorted(held), "printed name")
            elif fuel and "({})".format(fuel.capitalize()) not in label:
                tally.hit("breach", where, label, fuel, "fuel")
            elif kind is None:
                tally.hit("flag", where, label, sorted(held), "label not read")
            elif len(held) > 1:
                tally.hit("flag", where, kind, sorted(held), "term changed mid-bill")
            elif kind in ("deemed", "flex", "pass_through"):
                tally.hit("flag", where, kind, sorted(held), "name unmapped")
    return tally


def _unsettled_by(accts, on: date) -> tuple[int, int]:
    """(bills that asked a positive sum and were not met by their due date, part-paid ones among
    them) across a household's legs, for bills due before `on`. Met = cash that landed on the bill
    from issue to due date, both inclusive, plus scheme credit dated by the due date, plus the
    credit netted onto it unless a collection on it failed (then that credit is a later credit
    bill's, `company_debt_management.md`)."""
    missed = part = 0
    for a in accts:
        rec = a.bill_record or {}
        pays = defaultdict(list)
        for p in rec.get("payments") or ():
            pays[p.get("invoice_number")].append(p)
        for b in rec.get("invoices") or ():
            if (b.get("document_type") or "bill") != "bill" or not b.get("due_date") or not b.get("issue_date"):
                continue
            due, issued = _d(b["due_date"]), _d(b["issue_date"])
            if due >= on:
                continue
            rows = pays.get(b.get("invoice_number"), ())
            asked = b.get("total_amount_gbp") or 0.0
            if not any(p.get("outcome") == "failed" for p in rows):
                asked -= b.get("credit_applied_gbp") or 0.0
            asked -= sum(p.get("scheme_credit_gbp") or 0.0 for p in rows if _d(p["payment_date"]) <= due)
            if asked <= 0.005:
                continue
            cash = sum(p.get("amount_gbp") or 0.0 for p in rows
                       if p.get("outcome") == "success" and issued <= _d(p["payment_date"]) <= due)
            if cash < asked - 0.005:
                missed += 1
                part += cash > 0.005
    return missed, part


def ev_page_missed_bill_unsettled(inv, book):
    """Each printed "M missed" on a household's cast moments against the household's bills that were
    unsettled at their due date, dated before the moment. More printed than unsettled breaches;
    fewer is a flag, and so is a moment where a part-paid bill makes the count ambiguous (GAP)."""
    tally = Tally("Explore cast moment printing a household payment tally")
    by_hh = defaultdict(list)
    for a in book:
        if a.printed:
            by_hh[a.printed.get("household")].append(a)
    for hh, accts in by_hh.items():
        home = next((a for a in accts if a.cid == hh), None)
        if home is None or not home.printed.get("payment_tallies"):
            continue
        if not all(a.bill_record for a in accts):
            tally.unbounded += len(home.printed["payment_tallies"])
            continue
        for t in home.printed["payment_tallies"]:
            tally.checked += 1
            unsettled, part = _unsettled_by(accts, _d(t["iso"]))
            where = "{} {}".format(hh, t["iso"])
            if t["missed"] > unsettled:
                tally.hit("breach", where, t["missed"], unsettled, "counted missed when settled")
            elif t["missed"] < unsettled:
                tally.hit("flag", where, t["missed"], unsettled, "fewer missed than unsettled")
            elif part:
                tally.hit("flag", where, t["missed"], unsettled, "part-paid in window")
    return tally


#: invariant ID -> (evaluator, the export field it needs on some period or account, or None)
def _wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    centre, half = (k + z * z / 2) / (n + z * z), z * math.sqrt(k * (n - k) / n + z * z / 4) / (n + z * z)
    return centre - half, centre + half


def ev_dd_collections_equal_to_the_bill(inv, book):
    """Leg A only: the book's share of graded successful DD collections that track their bill
    (equal to it, gross or net of scheme credit, and not a repeated level amount), at most `upper`,
    by a 95% Wilson interval whose n is the accounts contributing. Exclusions x1-x4 as the row
    states. Legs B and C and the class partition are not built here: the row reads FLAGGED at
    best until they are, never clean on Leg A alone. Fewer than 10 accounts is not graded."""
    tally = Tally("book: its successful DD collections, graded on Leg A")
    upper, e = inv.get("upper", 0.30), 0.01
    recs = [a.bill_record for a in book if a.bill_record]
    last_month = max((str(i.get("period_end") or "")[:7] for r in recs for i in r.get("invoices") or ()), default="")
    tracking = graded_n = accounts = 0
    for rec in recs:
        invs = {i.get("invoice_number"): i for i in rec.get("invoices") or ()}
        order = sorted(invs.values(), key=lambda i: str(i.get("period_start") or ""))
        if not order:
            continue
        first, last = order[0].get("invoice_number"), order[-1]
        pays = sorted((p for p in rec.get("payments") or ()
                       if p.get("method") == "direct_debit" and p.get("outcome") == "success"),
                      key=lambda p: str(p.get("payment_date")))
        graded = []
        for k, p in enumerate(pays):
            i = invs.get(p.get("invoice_number"))
            amount, total = p.get("amount_gbp") or 0.0, (i or {}).get("total_amount_gbp") or 0.0
            if i is None or amount <= 0 or total <= 0 or k == 0 or p.get("invoice_number") == first:
                continue
            if (p.get("invoice_number") == last.get("invoice_number")
                    and str(last.get("period_end") or "")[:7] < last_month):
                continue
            s = p.get("scheme_credit_gbp") or 0.0
            graded.append((amount, abs(amount - total) <= e or (s > 0 and abs(amount - (total - s)) <= e)))
        for j, (amount, equal) in enumerate(graded):
            level = any(abs(amount - graded[n][0]) <= e for n in (j - 1, j + 1) if 0 <= n < len(graded))
            tracking += equal and not level
        graded_n += len(graded)
        accounts += bool(graded)
    if accounts < 10:
        tally.unbounded += 1
        return tally
    tally.checked += 1
    q = tracking / graded_n
    lo, hi = _wilson(round(q * accounts), accounts)
    where = "book: {} of {} graded DD collections track the bill ({:.3f}), {} accounts".format(
        tracking, graded_n, q, accounts)
    if lo > upper:
        tally.hit("breach", where, round(q, 3), upper, "Leg A")
    elif q > upper:
        tally.hit("flag", where, round(q, 3), upper, "Leg A cannot tell")
    else:
        tally.hit("flag", where, round(q, 3), upper, "Legs B and C not built")
    return tally


# ── month on the same month a year earlier (N13 gas, N17 electricity) ───────────────────────

#: A closing read the household's meter gave: actual, customer, or the prepayment meter's own (M).
_MEASURED = ACTUAL_READ_TYPES | {"M", "prepayment"}
_WINTER = {11, 12, 1, 2, 3}


def _calendar_month(p) -> date | None:
    a, b = _d(p["period_start"]), _d(p["period_end"])
    return a if a.day == 1 and b == _month_end(a) else None


def _measured_months(a: Account) -> dict[tuple, dict[date, float]]:
    """leg (meter point x serial) -> {month: kWh} for whole calendar months whose kWh rests on
    measured reads at both ends: this period's closing read, and the previous period's closing read
    on the same leg (the opening read is that one carried forward). Estimated or deemed at either
    end, a part month, or a period with no volume is not a measured month."""
    legs, last = defaultdict(dict), {}
    for p in a.periods:
        leg = (p.get("mprn") or p.get("mpan"), p.get("meter_serial"))
        closing = _closing_type(p)
        month, kwh = _calendar_month(p), period_kwh(p)
        if (month is not None and kwh is not None and closing in _MEASURED
                and last.get(leg) in _MEASURED):
            legs[leg][month] = kwh
        last[leg] = closing
    return legs


def _year_on_year(book, fuel):
    """(account, leg, [(month, kWh, kWh a year earlier)]) on measured months of domestic legs, both
    months at or above the leg's zero-use floor z = half its July-August median, at least 1 kWh."""
    for a in book:
        if a.fuel != fuel or not a.domestic:
            continue
        for leg, months in _measured_months(a).items():
            summer = [k for m, k in months.items() if m.month in (7, 8)]
            z = max(1.0, 0.5 * _median(summer)) if summer else 1.0
            pairs = [(m, k, months[m.replace(year=m.year - 1)]) for m, k in sorted(months.items())
                     if m.replace(year=m.year - 1) in months
                     and k >= z and months[m.replace(year=m.year - 1)] >= z]
            if pairs:
                yield a, leg, months, pairs


#: Two monthly totals held to one decimal place are the same reading within half a unit each side.
_REPEAT_TOL = 0.05 + 1e-9


def ev_gas_monthly_use_repeat(inv, book):
    """The row's legs A and B per gas leg, and its book-level repeat share."""
    tally = Tally("gas leg with a measured month a year after another")
    repeats = pairs_n = 0
    for a, leg, months, pairs in _year_on_year(book, "gas"):
        tally.checked += 1
        where = "{} {}".format(a.cid, leg[1])
        hits = [m for m, k, k0 in pairs if abs(k - k0) <= _REPEAT_TOL]
        repeats, pairs_n = repeats + len(hits), pairs_n + len(pairs)
        run = [m for m in hits if m.month in _WINTER and m.replace(year=m.year - 2) in months
               and abs(months[m] - months[m.replace(year=m.year - 2)]) <= _REPEAT_TOL]
        if len(hits) >= 3 or run:
            tally.hit("breach", where, len(hits), 1, "repeats" if not run else "winter run " + str(run[0]))
        elif len(hits) == 2:
            tally.hit("flag", where, 2, 1, "exactly two repeats")
        winter = [abs(k / k0 - 1) for m, k, k0 in pairs if m.month in _WINTER]
        if len(winter) >= 3 and _median(winter) < 0.01:
            tally.hit("flag", where, round(_median(winter), 4), 0.01, "winter dispersion below floor")
    share = repeats / pairs_n if pairs_n else None
    tally.book = {"repeats": repeats, "pairs": pairs_n, "share": share and round(share, 4),
                  "upper": 0.01, "breach": bool(share and share > 0.01)}
    if tally.book["breach"]:
        tally.hit("breach", "book", round(share, 4), 0.01, "book repeat share")
    return tally


def ev_elec_monthly_use_moves(inv, book):
    """Book level, two legs. (A) the median |r-1| over measured month-pairs lies inside [lower,
    upper]. (B) chance: within 1 kWh of last year's month, the share within 0.1 kWh is no more than
    a locally flat spread gives at one decimal (3 of the 21 values), at the 99.9% binomial bound.
    Per leg, three or more repeats within 0.1 kWh is flagged so the book breach can be traced."""
    tally = Tally("electricity book (measured month-pairs)")
    ratios, near, exact = [], 0, 0
    for a, leg, _months, pairs in _year_on_year(book, "electricity"):
        hits = 0
        for m, k, k0 in pairs:
            ratios.append(abs(k / k0 - 1))
            d = abs(k - k0)
            near += d <= 1.0 + 1e-9
            if d <= 0.1 + 1e-9:
                exact, hits = exact + 1, hits + 1
        if hits >= 3:
            tally.hit("flag", "{} {}".format(a.cid, leg[1]), hits, 2, "leg repeats within 0.1 kWh")
    if not ratios:
        return tally
    lo, hi = _num(inv.get("lower")), _num(inv.get("upper"))
    median = _median(ratios)
    tally.band("book median |r-1| n={}".format(len(ratios)), round(median, 4), lo, hi)
    tally.checked = 1
    chance = 3 / 21
    bound = _binomial_upper(near, chance)
    share = exact / near if near else 0.0
    if near and share > bound:
        tally.hit("breach", "book within 0.1 kWh of {} within 1 kWh".format(near), round(share, 4),
                  round(bound, 4), "above chance")
    tally.book = {"pairs": len(ratios), "median_abs_r_minus_1": round(median, 4), "band": [lo, hi],
                  "within_1_kwh": near, "within_0_1_kwh": exact, "share": round(share, 4),
                  "chance": round(chance, 4), "upper_999": round(bound, 4)}
    return tally


EVALUATORS = {
    "INV_UNIT_RATE_SVT_ELEC": (ev_unit_rate_svt_elec, None),
    "INV_UNIT_RATE_SVT_ELEC_PRE_CAP": (ev_unit_rate_svt_elec_pre_cap, None),
    "INV_UNIT_RATE_SVT_GAS": (ev_unit_rate_svt_gas, None),
    "INV_UNIT_RATE_SVT_GAS_PRE_CAP": (ev_unit_rate_svt_gas_pre_cap, None),
    "INV_UNIT_RATE_SVT_ELEC_PRE_CAP_ALL_IN_FLOOR": (ev_unit_rate_svt_elec_pre_cap, None),
    "INV_UNIT_RATE_SVT_GAS_PRE_CAP_ALL_IN_FLOOR": (ev_unit_rate_svt_gas_pre_cap, None),
    "INV_UNIT_RATE_SVT_ELEC_MULTI_REGISTER": (ev_unit_rate_svt_elec_multi, None),
    "INV_UNIT_RATE_FIXED": (ev_unit_rate_fixed, None),
    "INV_STANDING_CHARGE_SVT_ELEC": (ev_standing_charge_svt_elec, None),
    "INV_STANDING_CHARGE_SVT_GAS": (ev_standing_charge_svt_gas, None),
    "INV_STANDING_CHARGE_FIXED": (ev_standing_charge_fixed, None),
    "INV_ANNUAL_USE_ELEC_ACCOUNT": (ev_annual_use_elec, None),
    "INV_ANNUAL_USE_GAS_ACCOUNT": (ev_annual_use_gas, None),
    "INV_ANNUAL_USE_BOOK_MEDIAN": (ev_annual_use_book_median, None),
    "INV_READ_DUTY_ANNUAL": (ev_read_duty_annual, None),
    "INV_SETTLEMENT_ACTUAL_SHARE_ELEC": (ev_settlement_actual_share, None),
    "INV_BILL_AT_LEAST_TWICE_YEARLY": (ev_bill_twice_yearly, None),
    "INV_OPENING_READ": (ev_opening_read, None),
    "INV_PAYMENT_PPM_AND_DD_NOT_CONCURRENT": (ev_ppm_dd_concurrent, None),
    "INV_PAYMENT_AMOUNT_SIGN": (ev_payment_amount_sign, None),
    "INV_DD_CADENCE": (ev_dd_cadence, None),
    "INV_DD_STEP_CHANGE": (ev_dd_step_change, None),
    "INV_FUEL_IDENTIFIER": (ev_fuel_identifier, None),
    "INV_GAS_SINGLE_REGISTER": (ev_gas_single_register, None),
    "INV_GAS_READ_IS_A_VOLUME_CONVERTED_AT_CV_AND_CF": (ev_gas_read_is_a_volume, None),
    "INV_E7_METER_BILLED_ON_TWO_REGISTERS": (ev_e7_meter_two_registers, "profile_class"),
    "INV_CROSS_FUEL_PRICE_SCALE": (ev_cross_fuel_price_scale, None),
    "INV_PERIODS_CONTIGUOUS": (ev_periods_contiguous, None),
    "INV_BACK_BILLING_12M": (ev_back_billing, None),
    "INV_PERIOD_CONSUMPTION_NON_NEGATIVE": (ev_consumption_non_negative, None),
    "INV_READ_MONOTONIC": (ev_read_monotonic, None),
    "INV_PERIOD_MATCHES_READS": (ev_period_matches_reads, "consumption_kwh"),
    "INV_OPENING_IS_THE_PREVIOUS_CLOSING": (ev_opening_is_previous_closing, None),
    "INV_TOU_BANDS_SUM_TO_THE_TOTAL": (ev_tou_bands_sum_to_total, None),
    "INV_VAT_RATE": (ev_vat_rate, "vat_rate"),
    "INV_NON_COMMODITY_WITHIN_ALL_IN": (ev_non_commodity_within_all_in,
                                        "non_commodity_rate_gbp_per_mwh"),
    "INV_PPM_NOT_CREDIT_BILLED": (ev_ppm_not_credit_billed, "document_type"),
    "INV_REGISTER_ID_ONE_LABEL": (ev_register_id_one_label, None),
    "INV_SERIAL_REGISTER_COUNT_STABLE": (ev_serial_register_count_stable, None),
    "INV_EBSS_CREDIT_EACH_MONTH_OCT22_MAR23": (ev_ebss_credit, None),
    "INV_EBSS_CREDIT_ON_THE_BILL": (ev_ebss_credit_on_the_bill, "printed_invoices"),
    "INV_DEFAULT_TARIFF_TWO_REGISTER_INVOICE_WITHIN_MULTI_REGISTER_CAP": (
        ev_e7_default_invoice_within_multi_register_cap, "printed_invoices"),
    "INV_PAGE_CAP_BREACH_NOTE_AGREES_WITH_THE_MULTI_REGISTER_GRADE": (
        ev_page_cap_note_agrees_with_e7_grade, "printed_invoices"),
    "INV_MPAN_CORE_FORMAT": (ev_mpan_core_format, "mpan"),
    "INV_METER_SERIAL_ONE_SUPPLY_POINT": (ev_meter_serial_one_supply_point, "meter_serial"),
    "INV_RENEWAL_NOTICE_42_TO_49_DAYS": (ev_renewal_notice, "bills"),
    "INV_COLLECTIONS_EVENTS_ORDERED": (ev_collections_ordered, "collections_journeys"),
    "INV_OVERDUE_WITHIN_BALANCE": (ev_overdue_within_balance, "bills"),
    "INV_OVERDUE_WITHIN_PAGE_BALANCE": (ev_overdue_within_page_balance, "page_steps"),
    "INV_NO_ARREARS_NOTICE_WHILE_THE_HOUSEHOLD_IS_IN_CREDIT": (
        ev_no_arrears_notice_while_in_credit, "page_ledger"),
    "INV_STATUTE_BARRED_WRITE_OFF_AGE": (ev_statute_barred_write_off, "bills"),
    "INV_BILLED_EX_VAT_RECONCILES_TO_REVENUE": (ev_billed_ex_vat_reconciles, "lifetime_revenue_gbp"),
    "INV_PAYMENT_RECORD_RECONCILES_TO_COLLECTIONS_DUE": (ev_payment_record, "payment_record"),
    "INV_CLOSED_ACCOUNT_BALANCE_REACHES_ZERO": (ev_closed_account_balance, "final_bills"),
    "INV_REFUND_WITHIN_THE_PAGE_CREDIT": (ev_refund_within_page_credit, "page_ledger"),
    "INV_A_CLOSING_REFUND_IS_WITHIN_THE_HOUSEHOLD_CREDIT": (
        ev_closing_refund_within_household_credit, "page_ledger"),
    "INV_CARBON_PANEL_KWH_MATCHES_USAGE_PANEL": (ev_carbon_matches_usage, "carbon_years"),
    "INV_SMART_METER_BILLED_ON_ITS_OWN_READS": (ev_smart_billed_on_reads, "meter_type"),
    "INV_DUAL_FUEL_TRADITIONAL_READS_TAKEN_TOGETHER": (ev_dual_fuel_reads_together, "meter_type"),
    "INV_METER_TYPE_ONE_VALUE_PER_SUPPLY_POINT": (ev_meter_type_one_value, "panel_meters"),
    "INV_ESTIMATE_FOLLOWS_THE_LATEST_ACTUAL_READS": (ev_estimate_follows_reads, "printed_invoices"),
    "INV_ESTIMATED_RUN_CONSISTENT_WITH_THE_METER": (ev_estimated_run_vs_meter, "printed_invoices"),
    "INV_SVT_ONE_PRICE_PER_REGION_METHOD_WINDOW": (ev_svt_one_price, None),
    "INV_DEFAULT_DUAL_FUEL_COST_FOLLOWS_THE_PUBLISHED_DEFAULT_BILL": (ev_default_dual_fuel_follows_published, None),
    "INV_UNIT_RATE_EPG_HOUSEHOLD": (ev_unit_rate_epg_household, "non_commodity_rate_gbp_per_mwh"),
    "INV_ESTIMATE_RUN_WITHIN_TENURE": (ev_estimate_run_within_tenure, "estimate_runs"),
    "INV_BACK_BILLING_ON_RECEIPT_FROM_ISSUE": (ev_back_billing_on_receipt, "bill_record"),
    "INV_PLAN_REOFFER_FOLLOWS_A_MISSED_BILL": (ev_reoffer_follows_a_missed_bill, "bill_record"),
    "INV_CAST_TARIFF_LABEL_IS_THE_BILLED_TERM": (ev_cast_tariff_label, "cast_tariffs"),
    "INV_DD_COLLECTIONS_EQUAL_TO_THE_BILL_WITHIN_THE_VARIABLE_DD_SHARE": (ev_dd_collections_equal_to_the_bill, "bill_record"),
    "INV_GAS_MONTHLY_USE_DOES_NOT_REPEAT_LAST_YEAR": (ev_gas_monthly_use_repeat, None),
    "INV_ELEC_MONTHLY_USE_MOVES_YEAR_ON_YEAR_LIKE_A_HOUSEHOLD": (ev_elec_monthly_use_moves, None),
    "INV_HOUSEHOLD_PAGE_TARIFF_IS_THE_BILLED_TERM": (ev_page_tariff_label, "printed_invoices"),
    "INV_HOUSEHOLD_PAGE_MISSED_BILL_WAS_NOT_SETTLED": (ev_page_missed_bill_unsettled, "payment_tallies"),
    "INV_DD_COLLECTION_IS_DATED_ON_A_BACS_PROCESSING_DAY": (ev_dd_on_a_processing_day, None),
    "INV_FIRST_LEVEL_DD_IS_NOT_COLLECTED_BEFORE_SUPPLY_START": (ev_first_dd_not_before_supply, None),
}


def run(invariants: list[dict], raw_book: dict[str, dict]) -> list[dict]:
    book = [Account(cid, raw) for cid, raw in raw_book.items()]
    by_id = {i["id"]: i for i in invariants}
    fields = {k for a in raw_book.values() for p in a.get("periods", ()) for k, v in p.items()
              if v is not None}
    fields |= {k for a in raw_book.values() for k, v in (a.get("events") or {}).items() if v}
    # Read beside the export, never part of it: the bill's own record and the cast's labels.
    fields |= {k for a in raw_book.values() for k in ("bill_record", "cast_tariffs") if a.get(k)}
    # The page's records, named apart from the export's: a row graded on the page reads NOT_IN_EXPORT
    # on a book read without `--printed`, never clean.
    fields |= {"printed_" + k if k == "invoices" else k for a in raw_book.values()
               for k, v in (a.get("printed") or {}).items() if v}
    extra = {
        "INV_UNIT_RATE_FIXED": {"pre_cap_rows": _rows(by_id.get("INV_UNIT_RATE_SVT_ELEC_PRE_CAP", {})),
                                "gas_rows": _rows(by_id.get("INV_UNIT_RATE_SVT_GAS", {}))
                                + _rows(by_id.get("INV_UNIT_RATE_SVT_GAS_PRE_CAP", {}))},
        "INV_CROSS_FUEL_PRICE_SCALE": {"gas_rows": _rows(by_id.get("INV_UNIT_RATE_SVT_GAS", {})),
                                       "elec_rows": _rows(by_id.get("INV_UNIT_RATE_SVT_ELEC", {}))},
    }
    out = []
    for inv in invariants:
        row = {"id": inv["id"], "family": inv.get("family"), "source": inv.get("source")}
        evaluator, needs = EVALUATORS.get(inv["id"], (None, None))
        if not inv.get("checkable", True):
            row.update(status="UNCHECKABLE", reason=inv.get("gap") or "the file marks it uncheckable")
        elif needs and needs not in fields:
            row.update(status="NOT_IN_EXPORT",
                       reason="needs `{}`, which no period of this export carries".format(needs))
        elif evaluator is None:
            row.update(status="NO_EVALUATOR", reason="no evaluator for {}".format(inv["id"]))
        else:
            t = evaluator(inv, book, **extra.get(inv["id"], {}))
            status = ("BREACHED" if t.breaches else "FLAGGED" if t.flags
                      else "CLEAN" if t.checked else "UNREACHED")
            row.update(status=status, unit=t.unit, checked=t.checked, breached=len(t.breaches),
                       flagged=len(t.flags), unbounded=t.unbounded,
                       breach_examples=t.breaches[:5], flag_examples=t.flags[:5],
                       book=getattr(t, "book", None))
            classes = Counter(b["cls"] for b in t.breaches if b.get("cls"))
            if classes:
                row["breached_by_class"] = dict(classes)
        out.append(row)
    return out


def _share(r: dict, key: str) -> str:
    return "{} ({:.1%})".format(r[key], r[key] / r["checked"]) if r["checked"] else str(r[key])


def render(results: list[dict], accounts: int) -> str:
    lines = ["Domain invariants over {} accounts".format(accounts), "",
             "| invariant | status | breached | flagged | checked | unit |", "|---|---|---|---|---|---|"]
    for r in results:
        if "checked" in r:
            lines.append("| {} | {} | {} | {} | {} | {} |".format(
                r["id"], r["status"], _share(r, "breached"), _share(r, "flagged"), r["checked"], r["unit"]))
        else:
            lines.append("| {} | {} | | | | {} |".format(r["id"], r["status"], r["reason"][:140]))
    return "\n".join(lines)


def load_exceptions(path: Path = EXCEPTIONS_PATH) -> dict:
    import yaml
    return yaml.safe_load(path.read_text()) or {}


def gate(results: list[dict], register: dict) -> dict:
    """Which breaches no exception covers. `refuse` is the verdict whatever `enforce` says, so the
    report-only surface prints the refusal the enforced gate would have made.

    An exception lifts one invariant's breaches when it carries every `EXCEPTION_FIELDS` entry and,
    if it names `max_breached`, the count is within it: a ceiling, so an excepted defect that grows
    comes back as a refusal rather than hiding behind the exception filed for its smaller self.

    An exception naming `class` lifts only the breaches its evaluator labelled with that class
    (`breached_by_class`); one breach outside it refuses, so the exception is keyed to the cause it
    explains rather than to one book's count, and `max_breached`, if also named, caps the class."""
    valid, invalid = {}, []
    for e in register.get("exceptions") or ():
        missing = [f for f in EXCEPTION_FIELDS if not e.get(f)]
        if missing:
            invalid.append({"invariant": e.get("invariant"), "missing": missing})
        else:
            valid[e["invariant"]] = e
    unexcepted, excepted = [], []
    for r in results:
        n = r.get("breached") or 0
        if not n:
            continue
        e = valid.get(r["id"])
        cap = e.get("max_breached") if e else None
        cls = e.get("class") if e else None
        outside = n - (r.get("breached_by_class") or {}).get(cls, 0) if cls else 0
        if outside:
            unexcepted.append({"id": r["id"], "breached": n, "why": "{} of {} breaches are outside the exception's "
                               "class {}".format(outside, n, cls)})
        elif e and (cap is None or n <= cap):
            excepted.append({"id": r["id"], "breached": n, "retired_by": e["retired_by"]})
        else:
            why = ("no exception" if e is None else
                   "{} breaches exceed the exception's max_breached {}".format(n, cap))
            unexcepted.append({"id": r["id"], "breached": n, "why": why})
    enforce = register.get("enforce") is True
    refusal = "; ".join("{} {} ({})".format(u["id"], u["breached"], u["why"]) for u in unexcepted)
    return {"enforce": enforce, "refuse": bool(unexcepted), "unexcepted": unexcepted,
            "excepted": excepted, "invalid_exceptions": invalid,
            "report_only_because": None if enforce else register.get("report_only_because"),
            "refusal": refusal or None}


#: How long one rule's sentence may run on the site's status line before it is cut at a word.
#: A layout bound, not a domain quantity: the line sits in a banner a reader takes in at a glance.
PLAIN_STATEMENT_CHARS = 200


def plain_refusal(verdict: dict, results: list[dict], invariants: list[dict],
                  limit: int | None = None) -> str | None:
    """The refusal in a reader's words, for the site's status line: which gate, which rules, how
    many of what. None when the gate does not refuse.

    Director, 7 Nov: if no book passes the gate, "say on the site's status line which gate is
    refusing and why. Not updated should never be silent." `verdict["refusal"]` names IDs and
    "no exception", which is the publisher's why, not the reader's; the reader's why is the rule
    the book broke, so each row is told by its own `statement` from DOMAIN_INVARIANTS.yaml, with
    the count over what was checked and the unit counted. The ID stays in brackets so the line can
    be traced to docs/reports/DOMAIN_INVARIANTS.md.

    `limit` is the status line's room. The sentence is FITTED to it, never cut by it: the first
    live refusal (9 Nov 04:18, three rules) ran past the store's 900-character slice and the line
    ended mid-unit, "(unit: book: its successful DD collections,". What must survive is every
    rule's ID and count, so the statements shorten first, then go, and only then are rules past
    the first few counted rather than named."""
    if not verdict.get("refuse"):
        return None
    statements = {i["id"]: str(i.get("statement") or "").strip() for i in invariants}
    graded = {r["id"]: r for r in results}
    rows = []
    for u in verdict["unexcepted"]:
        rule = re.split(r"(?<=\.)\s", statements.get(u["id"]) or "")[0].rstrip(".")
        r = graded.get(u["id"]) or {}
        count = ("{:,} of {:,} checked (unit: {})".format(int(u["breached"]), int(r["checked"]), r.get("unit"))
                 if r.get("checked") else "{:,}".format(int(u["breached"])))
        rows.append((rule, u["id"], count))
    n = len(rows)

    def told(rule, chars):
        if chars <= 0:
            return ""
        if len(rule) > chars:
            rule = rule[:chars].rsplit(" ", 1)[0].rstrip(",;:") + "\u2026"
        return (rule or "a rule with no statement") + " "

    def sentence(chars, shown):
        parts = ["{}[{}]: broken on {}".format(told(rule, chars), rid, count)
                 for rule, rid, count in rows[:shown]]
        if shown < n:
            parts.append("and {} more, named in docs/reports/DOMAIN_INVARIANTS.md".format(n - shown))
        return ("Refused by the domain-invariant check: {} of its rules {} broken and no dated "
                "exception covers {}. {}.").format(
            n, "is" if n == 1 else "are", "it" if n == 1 else "them", "; ".join(parts))

    for chars in (PLAIN_STATEMENT_CHARS, 150, 100, 60, 0):
        line = sentence(chars, n)
        if limit is None or len(line) <= limit:
            return line
    for shown in range(n - 1, 0, -1):
        line = sentence(0, shown)
        if len(line) <= limit:
            return line
    return line[:limit]


def render_verdict(verdict: dict) -> str:
    n = sum(u["breached"] for u in verdict["unexcepted"])
    mode = (("ENFORCED: the publish is refused" if verdict["refuse"] else
             "ENFORCED: nothing unexcepted, so the publish stands") if verdict["enforce"] else
            "REPORT-ONLY: the publish is not refused ({})".format(
                verdict.get("report_only_because") or "the register does not say enforce: true"))
    lines = ["**{} unexcepted breach(es) across {} invariant(s); {} excepted. {}.**".format(
        n, len(verdict["unexcepted"]), len(verdict["excepted"]), mode)]
    lines += ["- {} {}: {}".format(u["id"], u["breached"], u["why"]) for u in verdict["unexcepted"]]
    lines += ["- {} {}: excepted until {}".format(x["id"], x["breached"], x["retired_by"])
              for x in verdict["excepted"]]
    lines += ["- an exception for {} lifts nothing: it lacks {}".format(
        i["invariant"], ", ".join(i["missing"])) for i in verdict["invalid_exceptions"]]
    return "\n".join(lines)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--raw", type=Path, help="a JSON bundle: customer_id -> raw export")
    src.add_argument("--ledger", type=Path, help="a billing ledger; the raw export is produced from it")
    ap.add_argument("--events", type=Path, help="with --raw: customer_id -> the account's events")
    ap.add_argument("--printed", type=Path,
                    help="the published per-customer files (site/data/customers), for the rows graded on the invoice or the page")
    ap.add_argument("--cast", type=Path,
                    help="an Explore cast (explore_cast.json) whose printed tariff labels to grade; default the one beside --printed")
    ap.add_argument("--invariants", type=Path, default=INVARIANTS_PATH)
    ap.add_argument("--json", type=Path, help="also write the full result, examples included")
    ap.add_argument("--strict", action="store_true", help="return 1 on any BREACH")
    ap.add_argument("--exceptions", type=Path, default=EXCEPTIONS_PATH)
    args = ap.parse_args(argv)
    raw = load_book(args.raw, args.ledger, args.events, args.printed, args.cast)
    results = run(load_invariants(args.invariants), raw)
    verdict = gate(results, load_exceptions(args.exceptions))
    print(render(results, len(raw)))
    print()
    print(render_verdict(verdict))
    if args.json:
        args.json.write_text(json.dumps(results, indent=1, default=str) + "\n")
    return 1 if args.strict and verdict["refuse"] else 0


if __name__ == "__main__":
    sys.exit(main())

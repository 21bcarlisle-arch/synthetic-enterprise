"""COUPLED-TRIAD runner for B7 (home moves) <-> D48 (billing accuracy): what a move bill charged
against what the household used.

HARNESS code, outside the wall: it holds the world's metered use (`meter_read_log[].true_consumption_kwh`)
beside what the company billed. Nothing here is imported by `company/`.

THE BILLS GRADED. A home move bills at both ends of the premise's tenancy:
  - move-out: the `final_bill` of an account in `home_move_outs`, ending the day before the move;
  - move-in: the first bill of the successor account in `occupier_successions` (the new occupier,
    opened on the move date).
A move-out whose final bill does not end the day before the move, or a successor with no bill, is
counted out and reported, never guessed.

THE GAP. Per move bill:
  - truth  = the world's metered use over the bill's days;
  - belief = the kWh the company billed (`total_consumption_kwh`): the read where one arrived, the
    company's seasonally shaped estimate where none did;
  - no-skill = the company's FLAT estimate where there was no read: the meter's registry annual
    quantity (`registry_annual_kwh`, the EAC/AQ the company holds on every estimated bill) times
    days/365. No season and nothing about the move. Where a read exists the baseline uses it too,
    so a read bill adds 0 to both sides and the gap is the estimated move bills' alone.
  gap = sum|billed - true| / sum|flat - true|, with an account-clustered bootstrap interval. The rest
  of the book (every non-move bill) is graded the same way, so "moves bill worse" is a comparison of
  like with like.

Why the registry figure and not the estimator's own flat control (trailing reads over their days):
a move-in has no trailing reads of its occupier, so that control does not exist on half the
population; the registry figure exists on every estimated bill and is what a supplier with no shape
at all would bill.
"""
from __future__ import annotations

import argparse
import json
import subprocess
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import numpy as np

from background.gap_metric import _normalise, write_gap_entry
from tools.couple_d48_billing_gap import _clustered, _ratio_ci

WORLD = "B7_customer_state_layer_moves_and_shocks"
TWIN = "D48_billing_accuracy_the_company_measures_what_it_billed_against_what_was_used"


def move_bills(book: dict) -> tuple[dict, dict]:
    """{id(bill): 'move_out'|'move_in'} and the counts left out, with their reasons."""
    by_acct = defaultdict(list)
    for b in book["bills"]:
        by_acct[b["customer_id"]].append(b)
    tagged, out = {}, defaultdict(int)
    for m in {(m["customer_id"], m["move_date"]) for m in book.get("home_move_outs", [])}:
        day_before = (date.fromisoformat(m[1]) - timedelta(days=1)).isoformat()
        finals = [b for b in by_acct[m[0]] if b.get("final_bill") and b["period_end"] == day_before]
        if finals:
            tagged[id(finals[0])] = "move_out"
        else:
            out["move_out_no_final_bill_ending_the_day_before_the_move"] += 1
    for s in book.get("occupier_successions", []):
        bills = sorted(by_acct[s["account_id"]], key=lambda b: b["period_start"])
        if bills and bills[0]["period_start"] == s["account_opened"]:
            tagged[id(bills[0])] = "move_in"
        else:
            out["move_in_no_bill_from_the_opening_day"] += 1
    return tagged, dict(out)


def rows(book: dict) -> list:
    """(account, kind, basis, days, billed, true, flat, fuel) for every bill with a world read."""
    reads = {(r["customer_id"], r["period_end"]): r for r in book["meter_read_log"]}
    tagged, _ = move_bills(book)
    out = []
    for b in book["bills"]:
        r = reads.get((b["customer_id"], b["period_end"]))
        if r is None or r.get("true_consumption_kwh") is None:
            continue
        billed, true = b["total_consumption_kwh"], r["true_consumption_kwh"]
        days = (date.fromisoformat(b["period_end"]) - date.fromisoformat(b["period_start"])).days + 1
        if b["billing_basis"] == "estimated":
            flat = b["registry_annual_kwh"] * days / 365.0
        else:
            flat = billed
        out.append((b["customer_id"], tagged.get(id(b), "rest"), b["billing_basis"], days,
                    billed, true, flat, b["commodity"]))
    return out


def grade(sel: list, label: str) -> dict:
    num, den, sgn, perday = (defaultdict(list) for _ in range(4))
    est = 0
    for acct, _k, basis, days, billed, true, flat, _fuel in sel:
        num[acct].append(abs(billed - true))
        den[acct].append(abs(flat - true))
        if basis == "estimated":
            est += 1
            sgn[acct].append(billed - true)
            perday[acct].append(abs(billed - true) / days)
    accts = sorted(num)
    if not accts or sum(map(sum, den.values())) == 0:
        return {"gap": None, "gap_ci95": None, "n_bills": len(sel), "n_estimated_bills": est,
                "why_no_gap": "no flat-estimate error to divide by: no estimated bill in this population"}
    gap, ci = _ratio_ci([np.array(num[a]) for a in accts], [np.array(den[a]) for a in accts],
                        f"B7_D48_{label}")
    out = {"gap": round(gap, 4), "gap_ci95": ci, "n_bills": len(sel), "n_estimated_bills": est,
           "n_accounts": len(accts), "sum_abs_billed_minus_true_kwh": round(sum(map(sum, num.values())), 1),
           "sum_abs_flat_minus_true_kwh": round(sum(map(sum, den.values())), 1)}
    if est:
        s, sci = _clustered([np.array(v) for v in sgn.values()], f"B7_D48_{label}_signed")
        p, pci = _clustered([np.array(v) for v in perday.values()], f"B7_D48_{label}_perday")
        out.update({"estimated_mean_signed_kwh": round(s, 2), "estimated_mean_signed_ci95": sci,
                    "estimated_mean_abs_kwh_per_day": round(p, 4),
                    "estimated_mean_abs_kwh_per_day_ci95": pci,
                    "estimated_mean_days": round(np.mean([r[3] for r in sel if r[2] == "estimated"]), 1)})
    return out


def measure(book: dict):
    rs = rows(book)
    _, left_out = move_bills(book)
    moves = [r for r in rs if r[1] != "rest"]
    parts = {"moves": grade(moves, "moves"),
             "move_out": grade([r for r in rs if r[1] == "move_out"], "move_out"),
             "move_in": grade([r for r in rs if r[1] == "move_in"], "move_in"),
             "rest_of_book": grade([r for r in rs if r[1] == "rest"], "rest")}
    for fuel in ("electricity", "gas"):
        parts[f"moves_{fuel}"] = grade([r for r in moves if r[7] == fuel], f"moves_{fuel}")
    basis_mix = defaultdict(lambda: defaultdict(int))
    for r in rs:
        basis_mix["moves" if r[1] != "rest" else "rest_of_book"][r[2]] += 1
    m = parts["moves"]
    commit = (book.get("producing_commit") or {}).get("commit")
    return _normalise(
        m["sum_abs_billed_minus_true_kwh"] / m["n_bills"], m["sum_abs_flat_minus_true_kwh"] / m["n_bills"],
        ("no-skill = the company's flat estimate where it had no read: the meter's registry annual "
         "quantity (registry_annual_kwh, held on every estimated bill) x days/365, no season and "
         "nothing about the move; where a read exists the baseline bills the read too. Chosen over the "
         "estimator's own trailing-reads control because a move-in has no reads of its occupier. "
         f"MAE_noskill={m['sum_abs_flat_minus_true_kwh'] / m['n_bills']:.2f} kWh per move bill"),
        "prediction",
        components={
            "definition": ("move bills = the final bill of each home_move_outs account ending the day "
                           "before the move, and the first bill of each occupier_successions account; "
                           "truth = meter_read_log true_consumption_kwh over the bill's days; belief = "
                           "billed kWh; gap = sum|billed-true| / sum|flat-true| over move bills"),
            **parts, "basis_mix": {k: dict(v) for k, v in basis_mix.items()},
            "left_out": left_out, "book_producing_commit": commit,
        },
        note=("billed-against-used on home-move bills (move-out final, move-in first) against a flat "
              "EAC pro-rata. Read bills bill what was metered, so the gap is the estimated move bills'."),
    )


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--book", required=True)
    ap.add_argument("--write-ledger", action="store_true")
    args = ap.parse_args()
    book = json.loads(Path(args.book).read_text(encoding="utf-8"))
    res = measure(book)
    print(json.dumps({"gap": res.gap, "raw_gap": res.raw_gap, "g0": res.g0,
                      **res.components}, indent=1, default=str))
    if args.write_ledger:
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
        write_gap_entry(WORLD, TWIN, res, measured_at=datetime.now(timezone.utc).isoformat(),
                        run_git_commit=commit)
        print(f"ledger written: {WORLD} gap={res.gap:.4f}")


if __name__ == "__main__":
    main()

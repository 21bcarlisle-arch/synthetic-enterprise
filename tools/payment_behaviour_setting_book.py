"""The shipped book at one row of the household payment-behaviour register: low or high.

REUSE: tools/payment_behaviour_setting_book.py
CLASS: CUSTOM
INDEX: searched "payment behaviour setting book", "assumption toggle low high run" -- no row runs
       a book with the payment-behaviour toggles set. The 12 Oct freeze ran its low/high books
       through a throwaway `/var/tmp/wp_run.py` that no longer exists. Reused: the published run's
       own path, `tools.run_annual_report` (`run_phase4c_on_phase2b`, `extract_report_data`,
       `reconcile_and_stamp`, `dump_run_output`), and the register rows each mechanism reads itself
       (`basis_at`, `MethodStrengths.at`, `DDShockStrengths.at`, `DateChangeStrength.at`,
       `early_contact_share_at`). New: only the setting of those module attributes, and the counts.

WHY. EP4's L3 (director's row answered yes by delegation, 10 Dec): the collections desk is graded
across the household take-up range, never at one rate, because no take-up is published and the
shipped world keeps every toggle off (every plan offer answered None). Each run here is the SHIPPED
book -- same founders, same budget, same seed -- with only the world's household responses moved to
the register's `low` or `high` row (`docs/staging/done/WORLD_FREEZE_HOUSEHOLD_PAYMENT_BEHAVIOUR_2026-10-12.md`).
Nothing the company does is changed.

It does not write `ledger_latest.json` or send the run-complete message: this is an analysis book,
not the published one, and must not displace it.

Writes, under --out: `run_output.json` (the run as the publisher would read it) and
`payment_behaviour_counts.json` (the counts the prereg names, last; its presence means done).
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import json
from pathlib import Path

SETTINGS = ("low", "high")
_PAST_DAY = 28


def apply_setting(setting: str) -> dict:
    """Set every payment-behaviour mechanism's module attribute to the register's row."""
    from simulation import contact_response as cr
    from simulation import dd_shock_response as dsr
    from simulation import payment_method_dynamics as pmd
    from simulation import plan_offer_response as por
    por.BASIS = por.basis_at(setting)
    pmd.STRENGTHS = pmd.MethodStrengths.at(setting)
    dsr.STRENGTHS = dsr.DDShockStrengths.at(setting)
    dsr.DATE_CHANGE = dsr.DateChangeStrength.at(setting)
    cr.EARLY_CONTACT_SHARE = cr.early_contact_share_at(setting)
    return {"plan_basis": repr(por.BASIS), "method": repr(pmd.STRENGTHS),
            "dd_shock": repr(dsr.STRENGTHS), "date_change": repr(dsr.DATE_CHANGE),
            "early_contact_share": cr.EARLY_CONTACT_SHARE}


def journey_counts(journeys: list) -> dict:
    """What the prereg reads off the company's own journeys."""
    def has(j, stage):
        return any(s["stage"] == stage for s in j["stages"])
    exits = collections.Counter(j.get("exit") or "open" for j in journeys)
    return {
        "journeys": len(journeys),
        "exits": dict(exits),
        "past_day_28": sum(1 for j in journeys
                           if any((s.get("days_overdue") or 0) > _PAST_DAY for s in j["stages"])),
        "first_plan_offers": sum(1 for j in journeys if has(j, "repayment_plan_offer")),
        "re_offers": sum(1 for j in journeys for s in j["stages"]
                         if s["stage"] == "repayment_plan_reoffer"),
        "final_notice": sum(1 for j in journeys if has(j, "final_notice")),
        "prepayment_or_agency_rung": sum(1 for j in journeys if has(j, "prepayment_or_debt_agency")),
        "prepayment_offered": sum(1 for j in journeys if has(j, "prepayment_offered")),
        "prepayment_exit": exits.get("prepayment", 0),
        "prepayment_withheld": sum(1 for j in journeys if has(j, "prepayment_withheld")),
        "offers_answered_yes": sum(1 for j in journeys for s in j["stages"]
                                   if s["stage"] == "arrangement_offered"
                                   and s.get("household_acceptance") is True),
        "offers_answered_no": sum(1 for j in journeys for s in j["stages"]
                                  if s["stage"] == "arrangement_offered"
                                  and s.get("household_acceptance") is False),
        "offers_unanswered": sum(1 for j in journeys for s in j["stages"]
                                 if s["stage"] == "arrangement_offered"
                                 and s.get("household_acceptance") is None),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--setting", choices=SETTINGS, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args(argv)
    args.out.mkdir(parents=True, exist_ok=True)

    from background import live_payment_triad as lpt
    triads: list = []
    original_init = lpt.LivePaymentTriad.__init__

    def _capturing_init(self, *a, **k):
        original_init(self, *a, **k)
        triads.append(self)
    lpt.LivePaymentTriad.__init__ = _capturing_init

    applied = apply_setting(args.setting)
    print(f"[SETTING] {args.setting}: {applied}", flush=True)

    from simulation import payment_method_dynamics as pmd
    from simulation import plan_offer_response as por
    from tools import run_annual_report as rar
    code_commit = rar._git_commit_hash()
    code_commit_at = dt.datetime.now(dt.timezone.utc)
    raw = rar.run_phase4c_on_phase2b(report_end=None)
    data = rar.reconcile_and_stamp(
        rar.extract_report_data(raw), code_commit=code_commit, report_end=None,
        imports_off_commit=rar._imports_off_commit_at_start(code_commit),
        code_commit_at=code_commit_at)
    (args.out / "run_output.json").write_text(rar.dump_run_output(data))

    journeys = data.get("collections_journeys") or raw.get("collections_journeys") or []
    triad = triads[-1] if triads else None
    from simulation.run_phase2b import effective_report_end
    end = dt.date.fromisoformat(str(effective_report_end(None))[:10])
    counts = {
        "setting": args.setting, "code_commit": code_commit, "applied": applied,
        "journey": journey_counts(journeys),
        "world_offer_book": triad._household_plans.summary() if triad else None,
        "world_plan_outcomes": (por.plan_outcomes(triad._household_plans, end)
                                if triad else None),
        "world_method_acts": dict(pmd.LAST_SUMMARY),
        "later_settlements": raw.get("later_settlements") or data.get("later_settlements"),
        "escalations_held": dict(collections.Counter(
            h.get("ground") for h in (data.get("collections_escalations_held")
                                      or raw.get("collections_escalations_held") or []))),
        "total_bad_debt_gbp": data.get("total_bad_debt_gbp"),
        "total_net_gbp": data.get("total_net_gbp"),
        "agency_remittances": len(((data.get("company_debt_recovery") or {})
                                   .get("agency_remittances")) or []),
    }
    (args.out / "payment_behaviour_counts.json").write_text(json.dumps(counts, indent=2, default=str))
    print(f"[DONE] {args.out / 'payment_behaviour_counts.json'}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

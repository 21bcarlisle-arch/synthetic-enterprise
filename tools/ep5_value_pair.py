"""The EP5 value pair, in the tree: value arm against the flat-rules twin (and the level arm) inside one run.

Until this module, every value pair ran from a hand-written driver under /var/tmp, copied and edited per
run (/var/tmp/se-valuepair-EP5-after-driver/driver.py is this one's parent). Two defects of that shape are
held here by refusal rather than by a worker remembering:

- the `ep5` block must carry `ep5_cost_by_month` (booked cost by month, the runs published by the close,
  each account's monthly cost: `simulation/run_phase4c_on_phase2b.py::ep5_cost_by_month`). Without it S2-b,
  the S2-a attribution and the one-account 2022 table cannot be read (the grade in
  docs/staging/records/SEAT_GRADE_THE_EP5_VALUE_PAIR_AT_F429381E26_2026-12-11.md). `ep5_block` refuses an
  arm whose result lacks it, so the run stops instead of writing a pair that cannot be graded.
- the member and control files must carry the same pin. Both now record the tree patch; `check_pins`
  refuses a pair whose files disagree, and `pair_done.txt` is written only after it passes.

Usage (from a worktree at --base; the tree's diff from --base over the code dirs must hash to the pin):

    python3 tools/ep5_value_pair.py --base <sha> --pin <file> --out <dir> [--book 61118]
        [--seeds 13131 14141] [--switch NAME=VALUE ...] [--phase2b NAME=VALUE ...] [--config default]
    python3 tools/ep5_value_pair.py --write-pin <file> --base <sha>      # record the tree's diff hash
    python3 tools/ep5_value_pair.py --dry ...                             # import the book, run nothing

--switch sets a DecisionPolicy field on BOTH arms (the pair stays within-run); --phase2b sets a module
flag on simulation.run_phase2b before the run (the after leg's PRIOR_TERM_MARGIN_AT_PUBLISHED_RUNS).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

CODE = ["company", "saas", "sim", "simulation", "tools", "tests"]
KEY = "churn_roll"


class Refused(Exception):
    """A pair that cannot be graded, stopped before anything is written. The message names why."""


def _value(text: str):
    low = text.lower()
    if low in ("true", "false"):
        return low == "true"
    try:
        return int(text)
    except ValueError:
        try:
            return float(text)
        except ValueError:
            return text


def _pairs(items: list[str]) -> dict:
    out = {}
    for it in items or []:
        name, sep, val = it.partition("=")
        if not sep or not name:
            raise Refused(f"{it!r} is not NAME=VALUE")
        out[name] = _value(val)
    return out


def tree_patch(base: str, cwd: str | None = None) -> dict:
    diff = subprocess.run(["git", "diff", "--binary", base, "--", *CODE], capture_output=True,
                          check=True, cwd=cwd).stdout
    return {"base": base, "diff_sha256": hashlib.sha256(diff).hexdigest()}


def _by_month(records: list[dict]) -> dict:
    out: dict = {}
    for r in records:
        mo = str(r.get("settlement_date", ""))[:7]
        out[mo] = out.get(mo, 0.0) + float(r.get("wholesale_cost_gbp", 0) or 0)
    return dict(sorted(out.items()))


def ep5_block(res: dict, without_runs: dict | None) -> dict:
    """The EP5 figures one arm's run_phase4c result is graded on. Refuses an arm without ep5_cost_by_month."""
    cbm = res.get("ep5_cost_by_month")
    if not isinstance(cbm, dict) or not cbm.get("booked_by_month"):
        raise Refused("the arm's result carries no ep5_cost_by_month.booked_by_month: this base predates "
                      "75136a29d or the field was dropped, and S2-b / the 2022 table could not be read")
    p2 = res.get("phase2b") or {}
    elec = [r for r in (p2.get("all_records") or []) if r.get("commodity", "electricity") != "gas"]
    return {"settlement_position": (res.get("ledger_meta") or {}).get("settlement_position"),
            "ep5_cost_by_month": cbm,
            "ledger_wholesale_cost_gbp": (res.get("ledger_pnl") or {}).get("wholesale_cost_gbp"),
            "records_elec_wholesale_cost_gbp": sum(float(r.get("wholesale_cost_gbp", 0) or 0) for r in elec),
            "records_elec_wholesale_cost_by_month": _by_month(elec),
            "settlement_true_up_by_customer": res.get("settlement_true_up_by_customer"),
            "cost_to_serve_portfolio": (res.get("cost_to_serve") or {}).get("portfolio"),
            "three_horizon_clv": res.get("three_horizon_clv"),
            "enterprise_value": res.get("enterprise_value"),
            "without_settlement_runs": without_runs}


_DECOMPOSITION_FIELDS = ("customer_id", "billing_account", "commodity", "term_start", "unit_rate_original",
                         "unit_rate_contracted", "components")


def arm_keep(res: dict, without_runs: dict | None) -> dict:
    """What one arm's run keeps: the EP5 block (refusing without ep5_cost_by_month) and the desk's logs."""
    p2 = res.get("phase2b") or {}
    return {"ep5": ep5_block(res, without_runs),
            "prior_term_margin_log": p2.get("prior_term_margin_log"),
            "margin_feedback_log": p2.get("margin_feedback_log"), "retention_log": p2.get("retention_log"),
            "retention_offer_channel_log": p2.get("retention_offer_channel_log"),
            "rank_gate_log": p2.get("rank_gate_log"),
            "value_arm_log": [{f: e.get(f) for f in ("customer_id", "commodity", "term_start", "arm", "declined",
                                                     "believed_p_retain", "chosen_margin_gbp_per_mwh",
                                                     "offered_rate_gbp_per_mwh")}
                              for e in (p2.get("value_arm_log") or [])],
            # Writer 1 (portfolio_premium) on a control renewal with no writer 2 is readable only here: the
            # chain's decomposition is the one place every writer's move is named per renewal. The whole
            # component list is kept so the order the causes fired in, and the cap after them, survive.
            "rate_decomposition_log": [{f: e.get(f) for f in _DECOMPOSITION_FIELDS}
                                       for e in (p2.get("rate_decomposition_log") or [])]}


def seed_keep(r: dict) -> dict:
    """What one seed's three-arm run keeps beside the arms."""
    c = r.get("control_arm") or {}
    return {"control_net_by_account_gbp": c.get("net_by_billing_account_gbp"),
            "control_decisions_by_account": c.get("decisions_by_billing_account"),
            "value_decisions_by_account": (r.get("value_arm") or {}).get("decisions_by_billing_account"),
            "belief_against_control_outcomes": r.get("belief_against_control_outcomes"),
            "household_side": r.get("household_side"),
            "household_years_by_arm": {arm: (side or {}).get("customer_years")
                                       for arm, side in (r.get("household_side") or {}).items()
                                       if isinstance(side, dict)},
            "level_vs_selection": r.get("level_vs_selection"), "producing_commit": r.get("producing_commit"),
            "world_identity": r.get("world_identity"), "arm_identity": r.get("arm_identity"),
            "desk_belief_by_arm": r.get("desk_belief_by_arm")}


def check_pins(member: dict, control: dict) -> dict:
    """The one pin both files were produced under. Refuses a member/control pair that disagrees."""
    pin = member.get("tree_patch")
    if not isinstance(pin, dict) or not pin.get("diff_sha256"):
        raise Refused("the member file carries no tree_patch: its pin cannot be compared")
    if not control:
        raise Refused("the control file holds no seed")
    for seed, kept in control.items():
        other = (kept or {}).get("tree_patch") or {}
        if (other.get("base"), other.get("diff_sha256")) != (pin.get("base"), pin["diff_sha256"]):
            raise Refused(f"seed {seed}'s control pin {other.get('base')}/{other.get('diff_sha256')} is not "
                          f"the member's {pin.get('base')}/{pin['diff_sha256']}: the two files are different trees")
    return pin


def _set_up(spec: dict):
    """Import the run on the book, set the switches on both arms and the run_phase2b flags. Refuses by name."""
    book = spec["book"]
    assert os.environ.get("SE_POPULATION_SEED") == str(book), "the book seed must be set before import"
    sys.path.insert(0, os.getcwd())
    from dataclasses import fields, replace

    import simulation.live_population as lp
    import simulation.run_phase2b as rp
    import simulation.run_phase4c_on_phase2b as p4c
    import tools.run_value_cycle_ab as m
    m.CURRENT_POLICY = replace(m.CURRENT_POLICY, **spec["switches"])
    m.VALUE_ARM_POLICY = replace(m.VALUE_ARM_POLICY, **spec["switches"])
    if lp._RUN_BASE_SEED != book:
        raise Refused(f"the book drawn at import is seed {lp._RUN_BASE_SEED!r}, not {book}")
    differ = [f.name for f in fields(m.VALUE_ARM_POLICY) if f.name not in ("name", "renewal_margin_arm")
              and getattr(m.CURRENT_POLICY, f.name) != getattr(m.VALUE_ARM_POLICY, f.name)]
    if differ:
        raise Refused(f"the value arm and the flat arm differ on {differ}: not a within-run pair")
    for name, val in spec["phase2b"].items():
        if not hasattr(rp, name):
            raise Refused(f"simulation.run_phase2b has no {name}")
        setattr(rp, name, val)
    return m, lp, rp, p4c


def child(spec: dict, member: str | None, sidecar: str | None, dry: bool = False) -> int:
    book, seeds = spec["book"], spec["seeds"]
    switches, flags = spec["switches"], spec["phase2b"]
    try:
        m, lp, rp, p4c = _set_up(spec)
    except Refused as exc:
        print(f"REFUSED: {exc}; nothing run", flush=True)
        return 4
    founders = sorted(c["customer_id"] for c in lp.founder_book(book))
    book_ids = sorted(c["customer_id"] for c in rp.CUSTOMERS)
    if dry:
        print(json.dumps({"config": spec["config"], "run_base_seed": lp._RUN_BASE_SEED,
                          "book_accounts": len(book_ids), "founders": len(founders),
                          "switches": switches, "phase2b": flags}), flush=True)
        return 0
    patch = tree_patch(spec["base"])
    kept, offers, no_runs = [], {}, []
    _bcvv = p4c.build_customer_value_view

    def bcvv_also_without_runs(records, customers, pct, settlement_runs=None):
        view = _bcvv(records, customers, pct, settlement_runs=settlement_runs)
        try:
            bare = _bcvv(records, customers, pct, settlement_runs=None)
            no_runs.append({"cost_to_serve_portfolio": bare.cost_to_serve.get("portfolio"),
                            "three_horizon_clv": bare.three_horizon_clv.as_published_dict(),
                            "enterprise_value": bare.enterprise_value})
        except Exception as exc:  # the extra read must never cost the arm
            no_runs.append({"error": repr(exc)})
        return view
    p4c.build_customer_value_view = bcvv_also_without_runs
    _run4c = m.run_phase4c

    def run4c_keeping_offers(*a, **k):
        res = _run4c(*a, **k)
        offers[k["policy"].name] = arm_keep(res, no_runs[-1] if no_runs else None)
        return res
    m.run_phase4c = run4c_keeping_offers

    def runner():
        offers.clear()
        r = m.run_value_cycle_ab(report_end=None, level_arm=True)
        kept.append(dict(seed_keep(r), config=spec["config"], book_seed=book,
                         run_base_seed_after_run=lp._RUN_BASE_SEED, founder_ids=founders,
                         book_ids_at_import=book_ids, tree_patch=patch, switches=switches, phase2b=flags,
                         offers_by_arm_policy=dict(offers)))
        return r

    floor = m.noise_floor(seeds, report_end=None, runner=runner, redraw_key=KEY)
    if len(kept) != len(seeds) or any(k["run_base_seed_after_run"] != book for k in kept):
        print(f"REFUSED: {len(kept)} runs kept for {len(seeds)} seeds, or a run left book {book}; nothing written",
              flush=True)
        return 3
    floor["tree_patch"] = patch
    control = {str(s): k for s, k in zip(seeds, kept)}
    check_pins(floor, control)
    Path(member).write_text(json.dumps(floor, indent=2, default=str), encoding="utf-8")
    Path(sidecar).write_text(json.dumps(control, indent=2, default=str), encoding="utf-8")
    print(f"{spec['config']} on book {book}, pair {seeds} done -> {member}", flush=True)
    return 0


def parent(spec: dict, pin_file: Path, out: Path) -> int:
    want = pin_file.read_text().split()[0]
    got = tree_patch(spec["base"])["diff_sha256"]
    if got != want:
        print(f"REFUSED: the tree's diff from {spec['base']} is {got}, pinned {want}; nothing run", flush=True)
        return 5
    tag = "_".join(map(str, spec["seeds"]))
    d = out / spec["config"]
    d.mkdir(parents=True, exist_ok=True)
    member, sidecar = d / f"member_{tag}.json", d / f"control_{tag}.json"
    if not (member.exists() and sidecar.exists()):
        spec_path = d / "spec.json"
        spec_path.write_text(json.dumps(spec, indent=2), encoding="utf-8")
        env = dict(os.environ, SE_POPULATION_SEED=str(spec["book"]))
        print(f"{spec['config']}: starting on book {spec['book']}, pair {spec['seeds']}", flush=True)
        rc = subprocess.call([sys.executable, __file__, "--child", str(spec_path), str(member), str(sidecar)],
                             env=env)
        if rc:
            print(f"{spec['config']}: child exited {rc}", flush=True)
            return rc
    try:
        pin = check_pins(json.loads(member.read_text()), json.loads(sidecar.read_text()))
    except Refused as exc:
        print(f"REFUSED: {exc}; no pair_done.txt", flush=True)
        return 6
    head = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    (out / "pair_done.txt").write_text(f"{head}\n{pin['diff_sha256']}\n", encoding="utf-8")
    return 0


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["--child"]:
        spec = json.loads(Path(argv[1]).read_text())
        try:
            return child(spec, argv[2], argv[3])
        except Refused as exc:
            print(f"REFUSED: {exc}; nothing written", flush=True)
            return 6
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--base", required=True)
    ap.add_argument("--pin", type=Path)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--book", type=int, default=61118)
    ap.add_argument("--seeds", type=int, nargs="+", default=[13131, 14141])
    ap.add_argument("--switch", action="append", default=[])
    ap.add_argument("--phase2b", action="append", default=[])
    ap.add_argument("--config", default="default")
    ap.add_argument("--write-pin", type=Path)
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args(argv)
    spec = {"base": a.base, "book": a.book, "seeds": a.seeds, "config": a.config,
            "switches": _pairs(a.switch), "phase2b": _pairs(a.phase2b)}
    if a.write_pin:
        a.write_pin.write_text(f"{tree_patch(a.base)['diff_sha256']}  {a.base}\n", encoding="utf-8")
        return 0
    if a.dry:
        os.environ["SE_POPULATION_SEED"] = str(a.book)
        return child(spec, None, None, dry=True)
    if not (a.pin and a.out):
        ap.error("--pin and --out are required to run")
    return parent(spec, a.pin, a.out)


if __name__ == "__main__":
    sys.exit(main())

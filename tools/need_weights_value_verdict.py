#!/usr/bin/env python3
"""Score a value run's arms household by household through the hidden need weights (canon M3, ruled 10 Dec).

Reads a three-arm artefact (`docs/observability/value_cycle_ab_s1_three_arm_*.json`, written by
`tools/run_value_cycle_ab.py`) and gives the verdict `simulation.household_need_weights.verdict`
returns on the arm-minus-control vector of every household the two arms can be compared on.

WHAT IS REPORTED (design §6, `docs/design/HOUSEHOLD_UTILITY_DRIVES_BEHAVIOUR_DESIGN_2026-12-10.md`): floor
breaches first, then per sweep world the share of households better, unchanged and worse, overall and by
precarity band and payment channel, then the median and quartiles of the money-metric view (each
household's ΔU over its own utility of £1, derived). Utils are pinned per household and never summed.

WHAT IS COMPARED. A household-year enters only where both arms settled it over the same volume
(`household_paid_by_customer_year`, equal MWh to 1e-6 relative). Equal volume is the fingerprint of
the same supplied days: a household that left earlier in one arm, or joined later, settled a
different volume, and differencing what it paid would be a coverage gap wearing a cost's name.
Excluded household-years are counted by reason, never dropped silently. Only `resi` accounts are
households; an account whose settled rows carry no segment is excluded and counted.

WHAT IS MEASURED. Cost: `cost_gbp` = paid in the arm minus paid under control, same days. Carbon,
where the run wrote `household_kg_co2_by_customer_year`: control kg minus arm kg over the same
volume with the same kWh unpriced (`paired_carbon_saved`). Cash flow, certainty, control and missed
DDs, where the run wrote `household_payment_by_customer_year`, on years with the same bill months in
both arms (`paired_payment_needs`; definitions and their simplifications in
`tools/run_price_ladder._payment_by_customer_year`). The floor, where the run wrote its basket record:
a household-year the arm made go without more of the core basket than control is a breach
(`paired_floor_breach`); every other year stays None, because under-heating and self-disconnection
are not written in a form that reads the bill. Time is not on the artefact. Each None is named as
unmeasured (K2: never 0). So the verdict cannot be "better" on this reader; it can be "worse", or
"we cannot tell" with the gaps named.

PUBLISHED COMPACT, AS A DIAGNOSTIC (R12). `tools/generate_value_arms_data._need_weights` puts each
arm's verdict, its unmeasured needs and per-world shares beside the household column on the
capabilities page; `--write` keeps the full per-segment output in `docs/observability/`.
`NEED_WEIGHTS_SCORED_IN_RUNS` stays off: no run's own output changes.

REUSE: the index returned `tools/generate_value_arms_data.py` (publishes the arms' book-level
nets to the site; its subject is the supplier, not the household) and `tools/run_price_ladder.
household_side` (the per-customer saving column, which is summed over periods that may differ
between arms, so it cannot be differenced). The scorer itself is reused whole from
`simulation.household_need_weights`; this file only assembles its input.

    python3 -m tools.need_weights_value_verdict [ARTEFACT] [--arm value_arm] [--write]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from simulation import household_need_weights as H

ROOT = Path(__file__).resolve().parents[1]
OBS = ROOT / "docs" / "observability"

#: Relative volume agreement that counts as the same supplied days. Settled volume is world-drawn
#: per day and identical across arms on a shared day, so equal days agree to rounding (1e-9 MWh in
#: the column); a single extra day moves a year's volume by ~0.3%, three orders above this.
SAME_DAYS_REL_TOL = 1e-6

CONTROL = "control_arm"
HOUSEHOLD_SEGMENT = "resi"


def latest_artefact() -> Optional[Path]:
    found = sorted(OBS.glob("value_cycle_ab_s1_three_arm_*.json"), key=lambda p: p.stat().st_mtime)
    return found[-1] if found else None


def _same_days(a_mwh: float, b_mwh: float) -> bool:
    return abs(a_mwh - b_mwh) <= SAME_DAYS_REL_TOL * max(1.0, abs(a_mwh), abs(b_mwh))


def paired_cost_deltas(side: dict, arm: str) -> Tuple[Dict[Tuple[str, int], float], Dict[str, int]]:
    """(customer, year) -> arm paid minus control paid over the same days, plus exclusion counts."""
    ctl, alt = side.get(CONTROL) or {}, side.get(arm) or {}
    cp, ap = ctl.get("household_paid_by_customer_year"), alt.get("household_paid_by_customer_year")
    if cp is None or ap is None:
        raise LookupError(f"the artefact carries no household_paid_by_customer_year for {CONTROL} and "
                          f"{arm}: it predates the column (tools/run_price_ladder.household_side)")
    segments = {**(ctl.get("segment_by_customer") or {}), **(alt.get("segment_by_customer") or {})}
    excluded = {"not_a_household": 0, "segment_not_on_the_book": 0, "in_one_arm_only": 0,
                "different_days": 0}
    out: Dict[Tuple[str, int], float] = {}
    for cid in sorted(set(cp) | set(ap)):
        seg = segments.get(cid)
        years = set(cp.get(cid, {})) | set(ap.get(cid, {}))
        if seg is None:
            excluded["segment_not_on_the_book"] += len(years)
            continue
        if seg != HOUSEHOLD_SEGMENT:
            excluded["not_a_household"] += len(years)
            continue
        for y in sorted(years):
            c, a = cp.get(cid, {}).get(y), ap.get(cid, {}).get(y)
            if c is None or a is None:
                excluded["in_one_arm_only"] += 1
            elif not _same_days(c[1], a[1]):
                excluded["different_days"] += 1
            else:
                out[(cid, int(y))] = a[0] - c[0]
    return out, excluded


def paired_carbon_saved(side: dict, arm: str, paired: Dict[Tuple[str, int], float]
                        ) -> Tuple[Dict[Tuple[str, int], float], Dict[str, int]]:
    """(customer, year) -> control kg CO2 minus arm kg CO2, for household-years `paired` on cost.

    Measured only where both arms carry the column, settled the same volume in it (its own rows are
    all settled rows, not only the comparable ones `paid` reads) and left the SAME kWh unpriced.
    Equal unpriced kWh on the same days is the same gap half-hours and the same 2022 gas (one annual
    factor, so its share of the difference is exactly 0); refusing every year with any gap would
    leave carbon unmeasured in six of ten years, where NESO's series misses 1-5 half-hours a year.
    Unequal unpriced kWh is refused, never summed partially. Everything absent is counted by reason.
    """
    ck = (side.get(CONTROL) or {}).get("household_kg_co2_by_customer_year")
    ak = (side.get(arm) or {}).get("household_kg_co2_by_customer_year")
    excluded = {"column_absent": 0, "in_one_arm_only": 0, "different_days": 0,
                "unpriced_kwh_differs": 0}
    if ck is None or ak is None:
        excluded["column_absent"] = len(paired)
        return {}, excluded
    out: Dict[Tuple[str, int], float] = {}
    for cid, year in sorted(paired):
        c, a = ck.get(cid, {}).get(str(year)), ak.get(cid, {}).get(str(year))
        if c is None or a is None:
            excluded["in_one_arm_only"] += 1
        elif not _same_days(c[1], a[1]):
            excluded["different_days"] += 1
        elif not _same_days(c[2], a[2]):
            excluded["unpriced_kwh_differs"] += 1
        else:
            out[(cid, year)] = c[0] - a[0]
    return out, excluded


#: A shortfall moves the floor only past a penny: the record is rounded to pence.
FLOOR_PENNY_GBP = 0.01


def paired_floor_breach(side: dict, arm: str, paired: Dict[Tuple[str, int], float]
                        ) -> Tuple[Dict[Tuple[str, int], bool], Dict[str, int]]:
    """(customer, year) -> True where the arm made the household go without more of the core basket
    than control did, for household-years `paired` on cost; plus counts.

    The record (`run_price_ladder._basket_gone_without`) is per household, so a supply point reads
    its household's (`household_of`: `C1g` is `C1`'s). Absent from a record that exists means nothing
    was gone without. Only True is ever returned: under-heating and prepayment self-disconnection are
    not written in a form that reads the bill, so no new basket shortfall is not "no new floor
    breach" and the caller leaves those years None (K2). Definitions and P13-P15: the step-1 prereg,
    increment 4. Prepayers are never settled through the budget, so they read 0 in both arms here.
    """
    from simulation.household import household_of

    cb = (side.get(CONTROL) or {}).get("household_basket_gone_without_by_household_year")
    ab = (side.get(arm) or {}).get("household_basket_gone_without_by_household_year")
    counts = {"column_absent": 0, "new": 0, "deepened": 0, "lifted": 0, "unchanged": 0}
    if cb is None or ab is None:
        counts["column_absent"] = len(paired)
        return {}, counts
    out: Dict[Tuple[str, int], bool] = {}
    for cid, year in sorted(paired):
        hh = household_of(cid)
        c = cb.get(hh, {}).get(str(year), 0.0)
        a = ab.get(hh, {}).get(str(year), 0.0)
        if a > c + FLOOR_PENNY_GBP:
            counts["new" if c <= FLOOR_PENNY_GBP else "deepened"] += 1
            out[(cid, year)] = True
        elif a < c - FLOOR_PENNY_GBP:
            counts["lifted"] += 1
        else:
            counts["unchanged"] += 1
    return out, counts


#: The arm-minus-control payment needs of one household-year, in `HouseholdArmOutcome`'s units.
PaymentNeeds = Dict[str, Optional[float]]


def paired_payment_needs(side: dict, arm: str, paired: Dict[Tuple[str, int], float]
                         ) -> Tuple[Dict[Tuple[str, int], PaymentNeeds], Dict[str, int]]:
    """(customer, year) -> arm minus control of cash flow, certainty, control and missed DDs, for
    household-years `paired` on cost whose bill months are the same in both arms.

    The folds are `tools/run_price_ladder._payment_by_customer_year`'s. Certainty is None for a year
    either arm did not collect wholly as a level DD (its expectation is a GAP there), and that year is
    counted under `certainty_not_whole_year_level`; the other three needs are still measured on it.
    """
    cp = (side.get(CONTROL) or {}).get("household_payment_by_customer_year")
    ap = (side.get(arm) or {}).get("household_payment_by_customer_year")
    excluded = {"column_absent": 0, "in_one_arm_only": 0, "different_bill_months": 0,
                "certainty_not_whole_year_level": 0}
    if cp is None or ap is None:
        excluded["column_absent"] = len(paired)
        return {}, excluded
    out: Dict[Tuple[str, int], PaymentNeeds] = {}
    for cid, year in sorted(paired):
        c, a = cp.get(cid, {}).get(str(year)), ap.get(cid, {}).get(str(year))
        if c is None or a is None:
            excluded["in_one_arm_only"] += 1
            continue
        if c[0] != a[0]:
            excluded["different_bill_months"] += 1
            continue
        surprise = None if c[2] is None or a[2] is None else a[2] - c[2]
        excluded["certainty_not_whole_year_level"] += surprise is None
        out[(cid, year)] = {"cash_flow_gbp_months": a[3] - c[3], "downside_surprise_gbp": surprise,
                            "control_years": (a[1] - c[1]) / 12.0, "missed_dd_events": float(a[4] - c[4])}
    return out, excluded


def outcomes_for(deltas: Dict[Tuple[str, int], float], base_seed: int = 0,
                 carbon: Optional[Dict[Tuple[str, int], float]] = None,
                 payment: Optional[Dict[Tuple[str, int], PaymentNeeds]] = None,
                 floor: Optional[Dict[Tuple[str, int], bool]] = None
                 ) -> List[H.HouseholdArmOutcome]:
    draws: Dict[str, H.HouseholdNeedDraw] = {}
    carbon, payment, floor = carbon or {}, payment or {}, floor or {}
    out = []
    for (cid, year), cost in sorted(deltas.items()):
        if cid not in draws:
            draws[cid] = H.draw_need_weights(H.attributes_for_customer(cid, base_seed), base_seed)
        pay = payment.get((cid, year)) or {}
        out.append(H.HouseholdArmOutcome(
            draw=draws[cid], year=year, new_floor_breach=floor.get((cid, year)), cost_gbp=cost,
            cash_flow_gbp_months=pay.get("cash_flow_gbp_months"),
            downside_surprise_gbp=pay.get("downside_surprise_gbp"),
            control_years=pay.get("control_years"), missed_dd_events=pay.get("missed_dd_events"),
            time_minutes=None, carbon_kg_saved=carbon.get((cid, year))))
    return out


def verdict_for(artefact: dict, arm: str, base_seed: int = 0) -> dict:
    side = artefact.get("household_side") or {}
    try:
        deltas, excluded = paired_cost_deltas(side, arm)
    except LookupError as e:
        return {"available": False, "reason": str(e), "arm": arm, "against": CONTROL}
    if not deltas:
        return {"available": False, "arm": arm, "against": CONTROL, "excluded_household_years": excluded,
                "reason": "no household-year was settled over the same days in both arms"}
    carbon, carbon_excluded = paired_carbon_saved(side, arm, deltas)
    payment, payment_excluded = paired_payment_needs(side, arm, deltas)
    floor, floor_counts = paired_floor_breach(side, arm, deltas)
    v = H.verdict(outcomes_for(deltas, base_seed, carbon, payment, floor))
    return {
        "available": True,
        "arm": arm,
        "against": CONTROL,
        "unit": v.unit,
        "verdict": v.verdict,
        "reason": v.reason,
        "breaches": v.breaches,
        "flipped_by": list(v.flipped_by),
        "household_years_compared": len(deltas),
        "households_compared": len({c for c, _y in deltas}),
        "excluded_household_years": excluded,
        "cost_delta_gbp_sum": round(sum(deltas.values()), 2),
        "carbon_household_years_measured": len(carbon),
        "carbon_excluded_household_years": carbon_excluded,
        "carbon_kg_saved_nonzero_household_years": sum(
            1 for k in carbon.values() if abs(k) > SAME_DAYS_REL_TOL * max(1.0, abs(k))),
        # The floor's basket leg: breaches are True years; the rest stay None (floor unmeasured).
        "floor_basket_household_years": floor_counts,
        "payment_household_years_measured": len(payment),
        "payment_excluded_household_years": payment_excluded,
        "payment_nonzero_household_years": {
            k: sum(1 for p in payment.values() if p[k] is not None and abs(p[k]) > 1e-9)
            for k in ("cash_flow_gbp_months", "downside_surprise_gbp", "control_years", "missed_dd_events")},
        "worlds": [{
            "world": {k: getattr(r.world, k) for k in r.world.__dataclass_fields__},
            "share_better": r.share_better, "share_equal": r.share_equal, "share_worse": r.share_worse,
            "by_segment": {seg: {k: vars(sh) for k, sh in groups.items()}
                           for seg, groups in r.by_segment.items()},
            "median_money_metric_gbp": r.median_money_metric_gbp,
            "quartiles_money_metric_gbp": r.quartiles_money_metric_gbp,
            "transfer_component_gbp": r.transfer_component_gbp,
            "unmeasured_needs": list(r.unmeasured_needs), "unpriced_needs": list(r.unpriced_needs),
        } for r in v.worlds],
        "what_this_is_not": ("NOT a published figure and NOT value created: time and the floor's "
                             "heating and self-disconnection legs are not written by the run, "
                             "and any need a household-year could not pair is named unmeasured, never 0. "
                             "No total of utils is formed: each household's utils are its own."),
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("artefact", nargs="?", type=Path)
    ap.add_argument("--arm", default="value_arm")
    ap.add_argument("--write", action="store_true", help="write the verdict beside the artefact")
    a = ap.parse_args(argv)
    path = a.artefact or latest_artefact()
    if path is None:
        print("no three-arm artefact under docs/observability/", file=sys.stderr)
        return 2
    result = {"artefact": str(path.relative_to(ROOT) if path.is_absolute() and ROOT in path.parents
                              else path),
              **verdict_for(json.loads(path.read_text()), a.arm)}
    text = json.dumps(result, indent=1, default=str)
    if a.write:
        out = path.with_name(path.stem + f"__need_weights_{a.arm}.json")
        out.write_text(text + "\n")
        print(out)
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

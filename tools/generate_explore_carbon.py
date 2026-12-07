#!/usr/bin/env python3
"""The carbon layer on the half-hourly day Explore already shows.

REUSE: tools/generate_explore_carbon.py
CLASS: CUSTOM
INDEX: searched "explore", "carbon", "generate", "hh_day", "footprint", "intensity". Three
       organs came back and all three are called rather than copied. `tools/
       generate_explore_hh_day.py` already picks the DAYS and names which accounts have a
       half-hourly record and which do not -- this reads its output rather than re-deciding,
       so the two panels on the page can never name different days or disagree about who has a
       meter. `company/carbon/half_hourly_footprint.py` does the arithmetic.
       `docs/market_data/grid_intensity_feed.json` supplies the shape. Nothing here computes
       an emission.

WHY IT SITS ON EXPLORE. Explore stage 3 already renders C7, C8 and C9's electricity across a
real dated day, half hour by half hour. Those are the same three accounts -- the only three --
whose carbon can be measured rather than estimated. Putting the emissions beside the
consumption that produced them, on the same day, in the same place, is the shortest route from
"here is what this household drew" to "here is what that cost the atmosphere". A separate page
would have been a fourth surface saying a fifth of what this one already says, and the
five-tabs ruling of 2026-08-20 is what that costs.

WHAT IT PUBLISHES, AND WHAT IT REFUSES TO. Emissions, with their basis, their sample size and
their period. Not abatement: there is no counterfactual anywhere in this pipeline, the
advisor's scope brief of 2026-08-04 ranks the four bases that could supply one and says plainly
that at this book size none of the credible three is viable. The site's `NOT YET MEASURED` tag
on £/tCO2e abated is therefore CORRECT and stays. This is the layer underneath it.

Run:  python3 -m tools.generate_explore_carbon
"""
from __future__ import annotations

import json
import subprocess
from collections.abc import Mapping, Sequence
from datetime import datetime, timezone
from pathlib import Path

from company.carbon.half_hourly_footprint import (
    CHANGE_BASIS,
    ELECTRICITY_LEG_BASIS,
    EMBEDDED_THERMAL_BASIS,
    FOOTPRINT_BASIS,
    GAS_LEG_BASIS,
    MEASURED,
    NOT_INCLUDED,
    PROFILED,
    TD_LOSSES_BASIS,
    TOTAL_BASIS,
    UNCOVERED,
    UNKNOWN,
    BookFootprint,
    FootprintUnavailable,
    HouseholdFootprint,
    electricity_leg,
    gas_closure_cause,
    gas_leg,
    household_change,
    load_shape,
    measured_footprint,
)
from simulation.demand_model import HEATING_PERIOD_WEIGHTS
from tools.generate_customer_consumption import monthly_energy_used

PROJECT = Path(__file__).resolve().parent.parent
HH_DAYS = PROJECT / "site" / "data" / "explore_hh_days.json"
CUSTOMER_DETAIL = PROJECT / "site" / "data" / "customers"
CUSTOMER_INDEX = PROJECT / "site" / "data" / "customers.json"
INTENSITY_FEED = PROJECT / "docs" / "market_data" / "grid_intensity_feed.json"
OUT_PATH = PROJECT / "site" / "data" / "explore_carbon.json"

#: Every tracked file the page is computed from. A page built from a working copy that differs
#: from HEAD cannot be rebuilt from the repository: e816040ce8 published counts that only an
#: uncommitted grid_intensity_feed.json reproduced, and a clean regeneration read 0 measured.
INPUTS = (INTENSITY_FEED, HH_DAYS, CUSTOMER_INDEX, CUSTOMER_DETAIL)


class UncommittedInput(RuntimeError):
    """A tracked input differs from HEAD, so the page would not be reproducible."""


def uncommitted_inputs(paths=INPUTS, repo: Path = PROJECT) -> list[str]:
    """Repo-relative tracked inputs whose working copy differs from HEAD. Untracked files are
    not asked about. Raises when git cannot answer: "cannot tell" is not "clean"."""
    rel = [str(Path(p).resolve().relative_to(Path(repo).resolve())) for p in paths]
    out = subprocess.run(["git", "diff", "--name-only", "HEAD", "--", *rel], cwd=str(repo),
                         capture_output=True, text=True, timeout=120)
    if out.returncode != 0:
        raise UncommittedInput("cannot tell whether the inputs match HEAD (git rc={}): {}".format(
            out.returncode, out.stderr.strip()))
    return sorted(line for line in out.stdout.splitlines() if line)

PERIODS = 48

#: The feed's source tags that are a NESO series or NESO's own arithmetic, as
#: `tools/generate_grid_intensity_feed.NESO_SHAPE_SOURCES` publishes them. Restated rather than
#: imported because this generator reads the feed FILE and nothing on the world side.
NESO_SHAPE_SOURCES = ("neso_historic_mix", "fuelmix_fill")


def _clock(period: int) -> str:
    minutes = (period - 1) * 30
    return "{:02d}:{:02d}".format(minutes // 60, minutes % 60)


def _load(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _panels(day_record: dict) -> list[tuple[str, dict]]:
    """(panel name, panel) for each dated day an account's record carries.

    `generate_explore_hh_day` keys an account's days by what each one is FOR -- `hardest_day`,
    `summer_day` -- and that naming is the point of the panel, so it is carried through rather
    than flattened into an anonymous list. Anything without a date and a period series is not a
    day and is skipped.
    """
    return [
        (str(name), panel)
        for name, panel in sorted(day_record.items())
        if isinstance(panel, dict) and panel.get("date") and panel.get("periods")
    ]


def _reads_from_day(panel: dict) -> list[dict]:
    """One panel -> half-hourly read dicts.

    Reads the SAME `periods` array the consumption chart renders, so a reader comparing the two
    panels is comparing one set of numbers rather than two that happen to agree today.
    """
    date_str = panel.get("date")
    periods = panel.get("periods") or []
    if not date_str or not periods:
        return []
    return [
        {"date": str(date_str), "period": i + 1, "kwh": float(v)}
        for i, v in enumerate(periods[:PERIODS])
        if v is not None
    ]


#: Meter types that can record a half hour at all. Same set as `generate_explore_hh_day`'s,
#: and it is the CAPABILITY that decides the ceiling on how much of the mission is measurable.
_HALF_HOURLY_CAPABLE = frozenset({"smart", "hh"})


def modelled_load_windows() -> list[int]:
    """The settlement periods the WORLD's demand model places all heating load in.

    DERIVED FROM THE PRODUCER, never restated here. `HEATING_PERIOD_WEIGHTS` is a single
    module-level constant in `simulation/demand_model.py`: uniform weight over periods 13-20
    and 34-44, zero elsewhere, identical for every premise in the country. Reading it rather
    than copying "06:00-10:00 and 16:30-22:00" into this file means that when
    `W1_11_fabric_physics_core` lands a per-home shape, the sentence this feeds follows the
    model instead of going quietly stale while still sounding measured.
    """
    return [p for p, w in enumerate(HEATING_PERIOD_WEIGHTS, start=1) if w > 0]


def shape_provenance(reads: Sequence[Mapping]) -> dict:
    """How much of this day's kWh the world MODELLED into that fixed window.

    WHY A CUSTOMER-FACING PANEL CARRIES THIS. The timing effect is a product of two series --
    the grid's shape and the household's -- and the panel attributes it to the household in as
    many words. On the days this page prices, 86-95% of the day's kWh sits inside the two
    windows above, which are also the two windows the grid is dirtiest in. So the figure is
    substantially a property of a national template that does not vary between households, and
    a page that says "when this household drew" without saying so is attributing to a home
    something a constant decided. MEASURED per day rather than asserted once, because the share
    differs by household and the honest correction is the one this home's own numbers support.
    """
    windows = set(modelled_load_windows())
    total = sum(float(r["kwh"]) for r in reads)
    if total <= 0:
        return {"available": False, "why": "The day's metered total is zero, so no share of it can be attributed."}
    inside = sum(float(r["kwh"]) for r in reads if int(r["period"]) in windows)
    return {
        "available": True,
        "modelled_window_periods": sorted(windows),
        "modelled_window_clock": _window_clock(sorted(windows)),
        "share_in_modelled_window": round(inside / total, 4),
        "periods_in_window": len(windows),
        "periods_in_day": PERIODS,
        "owning_defect": "W1_11_fabric_physics_core",
    }


def _window_clock(periods: Sequence[int]) -> list[str]:
    """Contiguous runs of settlement periods -> human clock ranges, for the page to print."""
    runs: list[list[int]] = []
    for p in periods:
        if runs and p == runs[-1][-1] + 1:
            runs[-1].append(p)
        else:
            runs.append([p])
    return [f"{_clock(r[0])}-{_clock(r[-1] + 1)}" for r in runs]


def _meter_counts(detail_dir: Path) -> dict:
    """{accounts, half_hourly_capable} from the meter types the company holds.

    COUNTED SEPARATELY FROM WHO HAS A READ TODAY, because they are two different holes and a
    single number hides one of them: 14 accounts have a meter that COULD record a half hour and
    7 have a published half-hourly day. This repo has already filed the page that told three
    households they had no smart meter when they did.
    """
    capable = total = 0
    if not detail_dir.is_dir():
        return {"half_hourly_capable": 0, "accounts": 0}
    for path in sorted(detail_dir.glob("*.json")):
        if path.name.startswith("_"):
            continue
        detail = _load(path)
        if not isinstance(detail, dict) or not detail.get("account_id"):
            continue
        total += 1
        if str(detail.get("meter_type") or "").strip().lower() in _HALF_HOURLY_CAPABLE:
            capable += 1
    return {"half_hourly_capable": capable, "accounts": total}


def _why_unavailable(date_str: str, feed: dict) -> str:
    """Which KIND of absence this is, in the reader's words.

    "No data" covers two situations a reader must not have to guess between: a day before the
    published series begins at all, and a gap INSIDE it. Both produced an UNAVAILABLE on this
    page's first run -- 2016-01-01 is two months before Elexon's outturn coverage starts, and
    2022-06-24 falls in a stretch where the wind-and-solar outturn is missing so the half hour
    is skipped rather than treated as windless. Naming which is which is the difference between
    a known limit and a suspected bug.
    """
    covers = feed.get("series_covers") or {}
    first, last = covers.get("from"), covers.get("to")
    if first and last and not (first <= date_str <= last):
        return (
            "This day is outside the published grid-intensity series entirely, which runs "
            "{}..{} -- Elexon's half-hourly outturn does not go back further.".format(first, last)
        )
    return (
        "This day falls inside the published series but has no half hours in it: neither "
        "NESO's published value nor Elexon's fuel mix is usable for them, and a missing reading "
        "is not a clean grid, so they are absent rather than estimated."
    )


def published_shape_from_feed(feed: dict) -> dict:
    """{(date, period): NESO's published shape} out of the feed's own records.

    Read from the SAME records the company's shape is read from, so a half hour cannot appear on
    one side of the comparison and not the other for a reason to do with file layout.
    """
    return {
        (str(r["date"]), int(r["period"])): float(r["published"])
        for r in (feed.get("records") or [])
        if r.get("date") is not None and r.get("period") is not None
        and r.get("published") is not None
    }


def sources_from_feed(feed: dict) -> dict:
    """{(date, period): source tag} from the feed's records -- which series each value is."""
    return {
        (str(r["date"]), int(r["period"])): r.get("source")
        for r in (feed.get("records") or [])
        if r.get("date") is not None and r.get("period") is not None
    }


def belief_versus_truth(
    reads: Sequence[Mapping],
    shape: Mapping[tuple[str, int], float],
    published: Mapping[tuple[str, int], float],
    feed: dict,
    year: str,
    sources: Mapping[tuple[str, int], str] | None = None,
) -> dict:
    """THIS household's timing effect computed twice: through the company's shape, and through
    NESO's published series. The coupled-triad rung, at the grain a reader can check.

    SINCE 2026-10-05 THE COMPANY'S SHAPE IS NESO'S HISTORIC GB GENERATION MIX, and the other side
    is NESO's Carbon Intensity API, so this is two NESO series side by side (`shape_is_neso`), not
    a model measured against NESO. What follows describes the comparison as it was while the shape
    was EP13's reconstruction; the arithmetic is unchanged.

    WHY THIS IS NOT THE SPREAD RATIO ALREADY ON THE PAGE. The feed says this model overstates
    the grid's total range by about 3.2x, and until now the page asked the reader to discount
    every household figure by that factor himself. A range ratio does not translate into a
    household's answer: it depends entirely on WHEN that household drew. Measured, the two
    disagree by anything from a quarter of a percentage point to twenty-eight, and on at least
    one real household-day THE SIGN IS DIFFERENT -- the company believes the home drew dirtier
    than average and the published grid says it drew cleaner. No discount factor recovers that.

    BOTH SIDES RE-NORMALISED over the half hours the two series share in this calendar year,
    using the divisors `compare_shapes` computed, because each series arrives normalised over
    its own coverage and comparing them raw measures the coverage. Recomputing the divisors here
    from the feed's trimmed records would be a different normalisation wearing the same name.

    REFUSED, never approximated, when the year is one the headline itself excludes. 2018 shares
    exactly ONE half hour with the published series in this tree; a divisor from one half hour
    is not a year's mean, and this project has already published a figure that was wrong by 10%
    for precisely that reason. A refusal says which of the two series was missing.
    """
    year_row = ((feed.get("versus_published") or {}).get("by_year") or {}).get(year) or {}
    if not year_row.get("counts_toward_headline"):
        return {
            "available": False,
            "why": (
                "{} shares too few half hours with NESO's published series for a year mean, so "
                "there is nothing to re-normalise this household against. The comparison is "
                "absent rather than approximated.".format(year)
            ),
        }
    ours_divisor = year_row.get("reconstructed_renormalisation_divisor")
    theirs_divisor = year_row.get("published_renormalisation_divisor")
    if not ours_divisor or not theirs_divisor:
        return {"available": False,
                "why": "the feed carries no re-normalisation divisor for {}".format(year)}

    kwh = belief = truth = 0.0
    used = missing = 0
    from_published = from_neso = 0
    for read in reads:
        key = (str(read.get("date") or ""), int(read.get("period") or 0))
        our_value, their_value = shape.get(key), published.get(key)
        if our_value is None or their_value is None or read.get("kwh") is None:
            missing += 1
            continue
        k = float(read["kwh"])
        kwh += k
        belief += k * (our_value / ours_divisor)
        truth += k * (their_value / theirs_divisor)
        used += 1
        from_published += (sources or {}).get(key) == "neso_published"
        from_neso += (sources or {}).get(key) in NESO_SHAPE_SOURCES

    if used == 0 or kwh <= 0.0:
        return {
            "available": False,
            "why": (
                "no half hour of this day appears in BOTH series, so the two answers cannot be "
                "put beside each other. NESO publishes from 2018 and the cached series is "
                "shorter still; this is an absence, not an agreement."
            ),
        }

    belief_pct = 100.0 * (belief / kwh - 1.0)
    truth_pct = 100.0 * (truth / kwh - 1.0)
    return {
        "available": True,
        "belief_pct": round(belief_pct, 2),
        "truth_pct": round(truth_pct, 2),
        "gap_pp": round(belief_pct - truth_pct, 2),
        "sign_differs": (belief_pct >= 0.0) != (truth_pct >= 0.0),
        "half_hours": used,
        "half_hours_without_published": missing,
        # TRUE when every half hour compared came from NESO's published series in the feed, so
        # BELIEF and TRUTH are the same numbers and the gap is zero BY CONSTRUCTION (since
        # 2026-10-05). Keyed to the feed's own source tags and not to the gap being small, so a
        # real disagreement can never be relabelled as agreement.
        "by_construction": used > 0 and from_published == used,
        # TRUE when every half hour compared came from a NESO series or NESO's own arithmetic in
        # the feed (`NESO_SHAPE_SOURCES`), so BELIEF is NESO's historic mix and TRUTH NESO's API.
        "shape_is_neso": used > 0 and from_neso == used,
        "basis": (
            "Both figures are this household's own metered half hours weighted by a grid shape "
            "and compared with the flat annual method. BELIEF uses the shape the company is "
            "published (since 2026-10-05, NESO's Historic GB Generation Mix); TRUTH uses NESO's "
            "Carbon Intensity API half-hourly outturn. Both series re-normalised over "
            "the half hours they share in {}, so the difference is physics and not "
            "coverage.".format(year)
        ),
    }


def _household_gap_summary(accounts: list) -> dict:
    """The book-level reading of the per-household gaps, counts first.

    THE COUNTS LEAD because most panels cannot be compared at all: NESO's cached series starts
    in 2019 and half the days this page shows are older. A mean gap quoted without saying it is
    a mean over six panels of fourteen is the same defect as a margin quoted without its book.
    """
    measured = [
        row["belief_vs_truth"] for row in accounts
        if isinstance(row.get("belief_vs_truth"), dict) and row["belief_vs_truth"].get("available")
    ]
    total = sum(1 for row in accounts if "belief_vs_truth" in row)
    if not measured:
        return {
            "available": False,
            "panels_on_page": total,
            "why": (
                "no household-day on this page has half hours in BOTH the company's shape and "
                "NESO's published series, so the company's belief has not been measured against "
                "the published grid at this grain. Unmeasured, not agreed."
            ),
        }
    gaps = [row["gap_pp"] for row in measured]
    overstated = sum(1 for g in gaps if g > 0.0)
    flips = sum(1 for row in measured if row["sign_differs"])
    agreed = sum(1 for row in measured if row.get("by_construction"))
    neso = sum(1 for row in measured if row.get("shape_is_neso"))
    if neso == len(measured):
        # SINCE 2026-10-05 the company's shape is NESO's Historic GB Generation Mix and the other
        # side is NESO's Carbon Intensity API: two NESO series, so nothing here scores a model.
        statement = (
            "On {} of {} household-days this page shows, the company's grid shape is NESO's "
            "Historic GB Generation Mix and is checked against NESO's other published series, "
            "the Carbon Intensity API. The two give timing effects within {} percentage points "
            "of each other at the widest and {} on average. There is no company model to score; "
            "this is how far two NESO series differ in shape. The other days fall where the API "
            "published nothing usable (it starts in 2018)."
        ).format(len(measured), total, round(abs(max(gaps, key=abs)), 1),
                 round(sum(abs(g) for g in gaps) / len(gaps), 1))
    elif agreed == len(measured):
        # SINCE 2026-10-05 the company reads NESO's published series for history, so on these
        # days there is no company model left to score. Saying "the gap IS the score" over a
        # gap of zero would publish a perfect score for a comparison of a series with itself.
        statement = (
            "On {} of {} household-days this page shows, the company's grid shape IS NESO's "
            "published series, so the two agree by construction (the largest difference is {} "
            "percentage points, from each side's year divisor). There is no company model left "
            "to score on these days. The other days fall before NESO began publishing, or where "
            "it published nothing usable, and their grid figures are an estimate from Elexon's "
            "fuel mix."
        ).format(len(measured), total, round(max(gaps, key=abs), 1))
    else:
        statement = (
            "On {} of {} household-days this page shows, the company's grid shape can be "
            "checked against NESO's published series, and on {} of them the shape IS that "
            "series. It overstates the timing effect on {} of them, by {} percentage points on "
            "average and {} at the widest{}."
        ).format(
            len(measured), total, agreed, overstated,
            round(sum(gaps) / len(gaps), 1), round(max(gaps, key=abs), 1),
            (", and on {} the two disagree about whether the household drew cleaner or dirtier "
             "than average at all".format(flips)) if flips else "",
        )
    return {
        "available": True,
        "panels_measured": len(measured),
        "panels_on_page": total,
        "panels_without_published_series": total - len(measured),
        "mean_gap_pp": round(sum(gaps) / len(gaps), 2),
        "max_gap_pp": round(max(gaps, key=abs), 2),
        "belief_overstates_on": overstated,
        "sign_flips": flips,
        "panels_by_construction": agreed,
        "panels_neso_against_neso": neso,
        "statement": statement,
    }


def _billed_by_year(detail: dict | None) -> tuple[dict[int, float], dict[int, int], str | None]:
    """({year: billed kWh}, {year: months billed}, last billed day) from one leg's own invoices.

    THE COMPANY'S OWN BILLS, not the world's meter, and THE USAGE PANEL'S OWN SERIES
    (`monthly_energy_used`): each bill's usage in the months of its period, each catch-up line in
    the months it covers. Summing usage lines alone left a held-then-caught-up run off this panel
    while the usage panel showed it (PROS-2024-0325g gas 2025: +20,164 kWh for Jan-Feb on March's
    bill; household_carbon_and_the_measures_that_save_it.md section 6b).
    """
    invoices = (detail or {}).get("invoices") or []
    kwh: dict[int, float] = {}
    months: dict[int, int] = {}
    for month, k in monthly_energy_used(invoices).items():
        year = int(month[:4])
        kwh[year] = kwh.get(year, 0.0) + k
        months[year] = months.get(year, 0) + 1
    ends = [str(i.get("period_end") or "") for i in invoices
            if i.get("period_start") and i.get("consumption_kwh") is not None]
    return kwh, months, max(ends) if ends else None


def _lost_on_or_after(detail: dict | None, closed_on: str) -> bool:
    """Did this account's own record carry a departure dated on or after `closed_on`?

    The book carries a lost account as a dated `churned` entry on that account's timeline -- what
    a supplier learns from the registration-loss notice on the point (one notice per supply point
    of every departing account: tests/simulation/test_registration_loss_feed.py). It says THAT the
    point was lost and when, never why. A departure dated BEFORE the last bill did not end it.
    """
    return any(e.get("type") == "churned" and str(e.get("date") or "") >= closed_on
               for e in (detail or {}).get("timeline") or [])


def household_years(index: dict, detail_dir: Path) -> dict:
    """{household: {years, headline, change}} -- electricity, gas and total for every year billed.

    THE HOUSEHOLD IS THE INDEX'S `customer_group` and its legs, exactly as the page groups them,
    so the figure under a household's name is built from the same two accounts the page loads.
    A gas leg whose last bill ended before the electricity leg's is a CLOSED gas account: the
    supplier still serves the home and has stopped billing it gas. WHY it closed is read from each
    account's own departure record (`_lost_on_or_after`) and never from the electricity bill: a
    rise in electricity beside a closure is what a heat pump AND a switch-away-then-new-kettle
    look like. No record identifies a meter removal (`REMOVAL_RECORD_GAP`), so `removed` is never
    produced here.
    """
    out: dict = {}
    for customer in (index or {}).get("customers") or []:
        group = customer.get("customer_group")
        legs = customer.get("legs") or {}
        if not group:
            continue
        billed, details = {}, {}
        for fuel in ("electricity", "gas"):
            cid = (legs.get(fuel) or {}).get("cid")
            details[fuel] = _load(detail_dir / f"{cid}.json") if cid else None
            billed[fuel] = _billed_by_year(details[fuel]) if cid else None
        elec, gas = billed["electricity"], billed["gas"]
        closed_on, cause = None, None
        if elec and gas and gas[2] and elec[2] and gas[2] < elec[2]:
            closed_on = gas[2]
            cause = gas_closure_cause(
                gas_point_lost=_lost_on_or_after(details["gas"], closed_on),
                household_left=(_lost_on_or_after(details["gas"], closed_on)
                                and _lost_on_or_after(details["electricity"], closed_on)),
                removal_ordered=False,  # REMOVAL_RECORD_GAP: no record can say so
            )
        years = sorted((elec or gas or ({},))[0])
        rows = []
        for year in years:
            e_leg = (electricity_leg(year, elec[0].get(year, 0.0), elec[1].get(year, 0))
                     if elec else electricity_leg(year, None, 0))
            g_leg = (gas_leg(year, gas[0].get(year, 0.0), gas[1].get(year, 0), closed_on,
                             cause or UNKNOWN)
                     if gas else gas_leg(year, None, 0))
            rows.append(HouseholdFootprint(group, year, e_leg, g_leg))
        # A WHOLE YEAR WITH BOTH LEGS KNOWN heads the panel; a 2022 gas year (no DESNZ factor
        # established) stays in `years` with its reason and never becomes the headline.
        whole = [r for r in rows if r.full_year and None not in (r.electricity.co2e_kg, r.gas.co2e_kg)]
        change = None
        if len(whole) >= 2:
            try:
                change = household_change(whole[-2], whole[-1])
            except FootprintUnavailable as exc:
                change = {"available": False, "why": str(exc)}
        out[group] = {
            "headline_year": (whole[-1] if whole else rows[-1]).year if rows else None,
            "years": [r.as_dict() for r in rows],
            "change": change,
        }
    return out


def build(hh_days: dict, shape: dict, feed: dict, meter: dict,
          households: dict | None = None) -> dict:
    accounts = []
    published = published_shape_from_feed(feed)
    sources = sources_from_feed(feed)
    for account_id, day_record in sorted((hh_days.get("accounts") or {}).items()):
        if not isinstance(day_record, dict):
            continue
        for panel_name, panel in _panels(day_record):
            reads = _reads_from_day(panel)
            if not reads:
                continue
            try:
                fp = measured_footprint(account_id, reads, shape)
            except FootprintUnavailable as exc:
                # NAMED, not dropped. A day the page shows consumption for and carbon for is a
                # promise; a day it shows consumption for and silently no carbon for leaves a
                # reader deciding for himself whether the number is zero.
                accounts.append({
                    "account_id": account_id, "panel": panel_name,
                    "date": panel.get("date"),
                    "unavailable": _why_unavailable(str(panel.get("date") or ""), feed),
                    "detail": str(exc),
                })
                continue
            half_hours = [
                {
                    "period": r["period"],
                    "clock": _clock(r["period"]),
                    "kwh": round(r["kwh"], 4),
                    "shape": round(shape[(r["date"], r["period"])], 4),
                }
                for r in reads if (r["date"], r["period"]) in shape
            ]
            # THE SPREAD BELONGS TO THE PANEL'S OWN YEAR, NOT THE PAGE'S NEWEST. The first
            # version put one `year_stats` block at the top of the file, taken from the latest
            # dated day on the whole page -- so C7's panel showed a February 2021 day and the
            # sentence under it quoted 2025's spread. A figure quoted against a period that is
            # not its own is the R14 defect one level up from the clock.
            row_year = str(fp.period_from)[:4]
            accounts.append({
                "account_id": account_id,
                "panel": panel_name,
                "date": fp.period_from,
                "year": row_year,
                "belief_vs_truth": belief_versus_truth(reads, shape, published, feed, row_year,
                                                       sources),
                # THE OTHER HALF OF THE MULTIPLICATION. `belief_vs_truth` measures the GRID
                # side's error; this measures how much of the answer the CONSUMPTION side's
                # national template placed. Both, or the page corrects one of two overstatements
                # and reads as if it had corrected the figure.
                "shape_provenance": shape_provenance(reads),
                "year_stats": (feed.get("by_year") or {}).get(row_year),
                # A PART YEAR IS NAMED AS ITS SPAN, never as "the year". The flat comparator and
                # `year_stats` are normalised over the same half hours (both 7,582 in 2025), so
                # one span labels both. None: the level is a whole calendar year's.
                "level_covers": ({"from": fp.partial_level_spans[0][0],
                                  "to": fp.partial_level_spans[0][1]}
                                 if fp.partial_level_spans else None),
                "kwh": fp.kwh,
                "co2e_kg_timed": fp.co2e_kg_timed,
                "co2e_kg_flat": fp.co2e_kg_flat,
                "timing_effect_pct": round(fp.timing_effect_pct, 2),
                "half_hours": fp.half_hours,
                "cleanest": min(half_hours, key=lambda h: h["shape"], default=None),
                "dirtiest": max(half_hours, key=lambda h: h["shape"], default=None),
                "profile": half_hours,
            })

    measured_ids = {a["account_id"] for a in accounts if "co2e_kg_timed" in a}
    total_accounts = meter.get("accounts") or 0
    counts = {
        MEASURED: len(measured_ids),
        PROFILED: max(0, total_accounts - len(measured_ids)),
        UNCOVERED: 0,
    }
    book = BookFootprint(accounts=(), counts=counts)

    year = max((a.get("date") or "0000")[:4] for a in accounts) if accounts else None
    year_stats = (feed.get("by_year") or {}).get(year) if year else None

    return {
        "generated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "basis": FOOTPRINT_BASIS,
        "not_included": NOT_INCLUDED,
        "coverage_statement": book.coverage_statement(),
        # TOP LEVEL, not inside `grid` and not per account-day: it is a property of the SHAPE
        # every panel is computed from, and the page's control refuses to render a spread
        # without it. Nested one level deeper on the first pass, which rendered as the spread
        # silently VANISHING -- the correct failure direction, and the reason the render check
        # caught it where the unit test had passed on its own skip path.
        "versus_published": (feed.get("versus_published") or {}),
        # THE SAME COMPARISON ONE GRAIN DOWN. `versus_published` is a fact about two SERIES;
        # this is a fact about the HOUSEHOLDS this page actually shows, and it is the one the
        # mission's number is made of. Published even when it is unavailable, for the same
        # reason the series-level one is: a missing gap reads as a gap of zero.
        "versus_published_households": _household_gap_summary(accounts),
        "counts": counts,
        "half_hourly_capable_meters": meter.get("half_hourly_capable", 0),
        "accounts_on_book": total_accounts,
        "grid": {
            "year": year,
            "published_at": feed.get("published_at"),
            "source": feed.get("source"),
            "error_direction": feed.get("error_direction"),
            "named_gaps": feed.get("named_gaps") or [],
            "shape_basis": feed.get("basis"),
            "year_stats": year_stats,
            "typical_day": (feed.get("typical_day") or {}).get(year),
        },
        "abatement": {
            "measured": False,
            "why": (
                "Abatement is what a household did NOT emit because of something the supplier "
                "did, which requires a claim about a world that did not happen. The credible "
                "bases for that claim are a randomised holdout, a matched comparison, or a "
                "weather-normalised before-and-after, and at three measured households none of "
                "them is viable. So the score in pounds per tonne abated stays NOT YET "
                "MEASURED, and what is published here is emissions."
            ),
        },
        "accounts": accounts,
        # THE HOUSEHOLD'S CARBON, as distinct from the electricity day panels above it. Until
        # 2026-10-05 this feed carried electricity only, which for a gas-heated home is about a
        # sixth of its carbon and would show a heat pump as an increase.
        "household_basis": {"electricity": ELECTRICITY_LEG_BASIS, "gas": GAS_LEG_BASIS,
                            "td_losses": TD_LOSSES_BASIS,
                            "embedded_thermal": EMBEDDED_THERMAL_BASIS,
                            "total": TOTAL_BASIS, "change": CHANGE_BASIS},
        "households": households or {},
    }


def generate(out_path: Path | None = None, *, inputs_ride_with_the_page: bool = False) -> dict:
    """Build the page. Refuses, naming the paths, when a tracked input differs from HEAD --
    unless the caller commits those inputs in the same commit as the page, which the publisher
    does (`process_run_complete.TRACKED_PUBLISH_DIRS`) and says so."""
    if not inputs_ride_with_the_page:
        dirty = uncommitted_inputs()
        if dirty:
            raise UncommittedInput(
                "refusing to build {} from {} tracked input(s) that differ from HEAD, because the "
                "page could not be rebuilt from the repository: {}{}. Commit them, or regenerate "
                "from a clean checkout.".format(
                    OUT_PATH.name, len(dirty), ", ".join(dirty[:5]),
                    " and {} more".format(len(dirty) - 5) if len(dirty) > 5 else ""))
    shape, _typical = load_shape(INTENSITY_FEED)
    feed = _load(INTENSITY_FEED) or {}
    data = build(_load(HH_DAYS) or {}, shape, feed, _meter_counts(CUSTOMER_DETAIL),
                 household_years(_load(CUSTOMER_INDEX) or {}, CUSTOMER_DETAIL))
    dest = OUT_PATH if out_path is None else out_path
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")
    return data


if __name__ == "__main__":
    d = generate()
    print("wrote {} ({} measured account-day(s); {} of {} accounts have a capable meter)".format(
        OUT_PATH, len([a for a in d["accounts"] if "co2e_kg_timed" in a]),
        d["half_hourly_capable_meters"], d["accounts_on_book"]))

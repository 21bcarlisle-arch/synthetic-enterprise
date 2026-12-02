"""The publisher's own published bytes: the results block it writes into docs/status/LATEST.md.

Everything else the publish cycle puts on a surface is written by a producer the publisher
imports (`publish_scope.PUBLISH_PATH_SOURCES`). This block was the one exception, computed
inline in `process_run_complete.py`. Living there, it was the only reason a defect in the
publisher could make a published figure wrong, and so the only argument for counting the
publisher's alarm, census and git tests in the blocking publish scope. 141 of 348 blocking
files reached the scope through the publisher, not through a figure (OPS6, 2026-11-09).

The path is a parameter, not a module constant: `process_run_complete.LATEST_MD` stays the
one name every test patches, and the publisher's `update_latest_md` passes it in.

REUSE: background/publish_content.py
CLASS: CUSTOM
INDEX: searched "publish content", "latest md" -- the matches are the publisher itself (the
       function's former home) and `background/status_honesty.py`, which only describes the
       block. Nothing else writes it, so this is a move, not a second implementation.
"""
from __future__ import annotations

import re
from datetime import datetime, timezone
from pathlib import Path

RESULTS_BLOCK_START = "**Latest simulation results"

PROJECT = Path(__file__).resolve().parent.parent
#: The published feed whose own history says which run was published before this one.
PUBLISHED_FEED = PROJECT / "site" / "data" / "dashboard.json"

# BOOK SIZE, AND WHY IT IS THE FIRST YEAR'S BOOK (director's ruling, 2 Dec 2026: "when two
# published runs differ in book size, say so beside the headline figure ... A scale change must
# not read as the supplier doing better or worse. That is a label, not a new figure", and never
# profit per home). What the label guards against is a change of SCALE: on 27 Nov production went
# from 400 households to 400 supply points and published net fell 39%, about three-quarters of it
# the smaller book. The run output does not record the founder setting, so the size is read from
# what every published feed already carries: the supply points (electricity and gas accounts,
# a dual-fuel home is two) on the book in the run's FIRST year, `customers.book_annual[0]`.
# The LAST year's book is the wrong one: it moves with churn and wins, which is the performance
# the label must not be confused with. Measured over the last five publishes, the first-year
# book read 765, 765, 762, 743, 441, and the last-year book 453, 468, 469, 530, 441.
# Any difference is labelled, small ones too: erring toward "not comparable" is the safe side.


def book_size_from_run(data: dict) -> int | None:
    """Supply points on the book in the run's first year, from a run output. None if it has no
    years. Equal by construction to `book_size_from_feed` on the feed built from it: the feed
    splits these same ids into electricity and gas."""
    years = (data or {}).get("years") or {}
    if not years:
        return None
    return len(years[sorted(years)[0]].get("active_customer_ids") or [])


def book_size_from_feed(feed: dict) -> int | None:
    """Supply points on the book in the run's first year, from a published dashboard feed."""
    rows = ((feed or {}).get("customers") or {}).get("book_annual") or []
    if not rows:
        return None
    return int(rows[0].get("active_elec") or 0) + int(rows[0].get("active_gas") or 0)


def _feed_revisions(feed_path: Path, limit: int):
    """The feed as it stands, then its committed revisions, newest first."""
    import json
    import subprocess

    try:
        yield json.loads(feed_path.read_text())
    except (OSError, ValueError):
        pass
    try:
        rel = feed_path.resolve().relative_to(PROJECT)
    except ValueError:
        return  # a feed outside this repository has no history here to read
    try:
        shas = subprocess.run(
            ["git", "-C", str(PROJECT), "log", "--format=%H", "-n", str(limit), "--", str(rel)],
            capture_output=True, text=True, timeout=60).stdout.split()
    except (OSError, subprocess.SubprocessError):
        return
    for sha in shas:
        try:
            out = subprocess.run(["git", "-C", str(PROJECT), "show", "{}:{}".format(sha, rel)],
                                 capture_output=True, text=True, timeout=60)
            yield json.loads(out.stdout)
        except (OSError, subprocess.SubprocessError, ValueError):
            continue


def previous_published_book(current_run: str, feed_path: Path | None = None,
                            limit: int = 20) -> dict | None:
    """`{"run", "book_size"}` for the newest published feed from a run other than `current_run`
    (a run output's file name), or None when none can be read."""
    for feed in _feed_revisions(feed_path or PUBLISHED_FEED, limit):
        run = (feed.get("meta") or {}).get("source_file")
        if not run or run == current_run or run.startswith(current_run + "_"):
            continue
        return {"run": run, "book_size": book_size_from_feed(feed)}
    return None


def book_size_change(current_run: str, current_size: int | None,
                     previous: dict | None) -> dict:
    """The comparison the label is drawn from. `changed` is None when either size cannot be
    read, and then `label` says we cannot tell rather than nothing."""
    prev_size = (previous or {}).get("book_size")
    if current_size is None or prev_size is None:
        changed, label = None, (
            "we cannot tell whether book size changed since the previous published run: "
            + ("no previous published run could be read" if previous is None
               else "a run's first-year book could not be read"))
    else:
        changed = current_size != prev_size
        label = ("book size changed from {:,} to {:,} supply points; totals are not comparable"
                 .format(prev_size, current_size)) if changed else None
    return {
        "definition": "supply points (electricity and gas accounts) on the book in the run's "
                      "first year",
        "current": {"run": current_run, "book_size": current_size},
        "previous": previous,
        "changed": changed,
        "label": label,
    }


def render_results_block(data: dict, elapsed_s: float, git_hash: str, date_str: str,
                         size_change: dict | None = None) -> str:
    """The block's text. It carries its own clock (run and date): this is the only live £ on
    the status page, and undated it cannot be told from the dated records of earlier runs in
    the same file (2026-09-19)."""
    ledger = data.get("_ledger_headline", {})
    net = data.get("total_net_gbp", ledger.get("net_margin_gbp", 0))  # includes bad debt + hedging
    gross = ledger.get("gross_margin_gbp", data.get("total_gross_gbp", 0))
    ret_log = data.get("retention_log", [])
    offers = len(ret_log)
    size_note = ""
    if size_change and size_change.get("label"):
        size_note = " ({})".format(size_change["label"])
    retained = sum(1 for r in ret_log if r.get("outcome") == "retained")
    return "\n".join([
        "**Latest simulation results (2016–2025)** — auto-processed ({:.0f}s / {:.0f} min)"
        " // run {}, {}:".format(elapsed_s, elapsed_s / 60, git_hash, date_str),
        "- Net margin: \xa3{:,.2f}{} | Gross: \xa3{:,.2f} | Capital: \xa3{:,.0f}".format(
            net, size_note, gross, data.get("total_capital_gbp", 0)),
        "- Treasury: \xa3{:,.0f} → \xa3{:,.0f} | {} committee interventions | {} bills issued"
        .format(
            data.get("starting_treasury_gbp", 0), data.get("final_treasury_gbp", 0),
            data.get("committee_wake_ups_total", 0), data.get("bills_total", 0)),
        "- Enterprise value: \xa3{:,.2f} | Net after CTS: \xa3{:,.0f}".format(
            data.get("enterprise_value_gbp", 0), data.get("net_margin_after_cost_to_serve_gbp", 0)),
        "- Retention: {} offers, {}/{} retained | {} no-offer churns | {} total churned accounts"
        .format(
            offers, retained, offers, len(data.get("no_offer_churn_log", [])),
            len(data.get("churned_billing_accounts", []))),
    ])


def write_latest_results(path: Path, data: dict, elapsed_s: float, git_hash: str = "unknown",
                         *, now: datetime | None = None, feed_path: Path | None = None,
                         run_name: str | None = None) -> bool:
    """Replace the results block in `path` in place, or append it. Returns True iff the block
    was absent and has been created (the caller logs that)."""
    now = now or datetime.now(timezone.utc)
    text = path.read_text()
    stamp = "Last updated: {}".format(now.strftime("%Y-%m-%dT%H:%M:%SZ"))
    text = re.sub(r"Last updated: \S+", stamp, text)
    # Read BEFORE the site build overwrites the feed, so the feed on disk is the previous
    # publish; its git history covers a re-publish of the same run.
    size = book_size_from_run(data)
    size_change = None
    if size is not None:
        # The run output's file name is what the feed records as `meta.source_file`; without it
        # a re-publish of the same run is only recognised by its commit.
        run = run_name or "run_output_{}".format(git_hash)
        size_change = book_size_change(run, size, previous_published_book(run, feed_path))
    block = render_results_block(data, elapsed_s, git_hash, now.strftime("%Y-%m-%d"), size_change)
    start = text.find(RESULTS_BLOCK_START)
    created = start == -1
    if created:
        text = text.rstrip() + "\n\n" + block + "\n"
    else:
        end = text.find("\n\n", start)
        text = text[:start] + block + text[len(text) if end == -1 else end:]
    path.write_text(text)
    return created


"""The LATEST.md results block, the one figure the publisher used to compute inline (OPS6).

It lives in a declared publish-path source so that its guard blocks a publish while the
publisher's bookkeeping tests only annotate. The last test is what holds that: if the module
leaves the declaration, or the publisher writes the block itself again, this file leaves the
blocking scope and the test says so."""
from __future__ import annotations

from datetime import datetime, timezone

from background import publish_content, publish_scope

DATA = {
    "total_net_gbp": -8317.21, "total_gross_gbp": -7089.58, "total_capital_gbp": 1228.0,
    "starting_treasury_gbp": 29846.0, "final_treasury_gbp": 11131.0,
    "committee_wake_ups_total": 323, "bills_total": 1117, "enterprise_value_gbp": -20661.90,
    "net_margin_after_cost_to_serve_gbp": -23569.0,
    "retention_log": [{"outcome": "retained"}, {"outcome": "lost"}],
    "no_offer_churn_log": [{}] * 3, "churned_billing_accounts": ["C1", "C2"],
}
NOW = datetime(2026, 11, 9, 8, 0, tzinfo=timezone.utc)


def test_the_block_is_replaced_in_place_and_its_neighbours_survive(tmp_path):
    latest = tmp_path / "LATEST.md"
    latest.write_text("Last updated: 2026-01-01T00:00:00Z\n\n"
                      "**Latest simulation results (2016-2025)** - old:\n- Net margin: old data\n\n"
                      "**Some other section** here\n")
    created = publish_content.write_latest_results(latest, DATA, 1870.0, "abc1234", now=NOW)
    text = latest.read_text()
    assert not created
    assert "Net margin: \xa3-8,317.21" in text and "old data" not in text
    assert "1/2 retained | 3 no-offer churns | 2 total churned accounts" in text
    assert "**Some other section** here" in text
    assert "Last updated: 2026-11-09T08:00:00Z" in text


def test_the_block_carries_its_run_and_date(tmp_path):
    """The only live £ on the status page; undated, it cannot be told from earlier runs'."""
    latest = tmp_path / "LATEST.md"
    latest.write_text("Last updated: x\n")
    assert publish_content.write_latest_results(latest, DATA, 1870.0, "abc1234", now=NOW)
    assert "// run abc1234, 2026-11-09:" in latest.read_text()


def test_the_publisher_writes_the_block_through_this_module(tmp_path, monkeypatch):
    """The publisher's wrapper still writes to the path tests patch on it."""
    from background import process_run_complete as prc
    latest = tmp_path / "LATEST.md"
    latest.write_text("Last updated: x\n")
    monkeypatch.setattr(prc, "LATEST_MD", latest)
    monkeypatch.setattr(prc, "log", lambda msg: None)
    calls = []
    real = publish_content.write_latest_results
    monkeypatch.setattr(publish_content, "write_latest_results",
                        lambda *a, **k: calls.append(a[0]) or real(*a, **k))
    prc.update_latest_md(DATA, 60.0, "abc1234")
    assert calls == [latest] and "Net margin: \xa3-8,317.21" in latest.read_text()


def test_this_guard_blocks_the_publish():
    scope = publish_scope.resolve_scope()
    assert not scope["full_suite"], scope["reason"]
    assert "tests/background/test_publish_content.py" in scope["tests"], (
        "the LATEST.md figure's guard is outside the blocking scope: a wrong results block "
        "would publish")


# --- the book-size label beside the headline (director's ruling, 2 Dec 2026) -------------------

def _run_with_book(n_elec, n_gas):
    ids = ["E{}".format(i) for i in range(n_elec)] + ["G{}g".format(i) for i in range(n_gas)]
    return {**DATA, "years": {"2016": {"active_customer_ids": ids},
                              "2017": {"active_customer_ids": ids[:1]}}}


def _feed(tmp_path, run, n_elec, n_gas):
    import json
    feed = tmp_path / "dashboard.json"
    feed.write_text(json.dumps({"meta": {"source_file": run}, "customers": {"book_annual": [
        {"year": 2016, "active_elec": n_elec, "active_gas": n_gas},
        {"year": 2017, "active_elec": 1, "active_gas": 0}]}}))
    return feed


def _block(tmp_path, data, feed):
    latest = tmp_path / "LATEST.md"
    latest.write_text("Last updated: x\n")
    publish_content.write_latest_results(latest, data, 60.0, "abc1234", now=NOW, feed_path=feed,
                                         run_name="run_output_abc1234_20261202T000000Z.json")
    return next(line for line in latest.read_text().splitlines() if "Net margin" in line)


def test_a_book_size_change_is_labelled_beside_the_net_and_an_unchanged_book_is_not(tmp_path):
    """MUTATION: drop `size_note` from the Net margin line, or make `changed` always False, and the
    first leg fires; label every run and the second does. Both legs together prove the label is
    neither suppressed nor stuck on, which is the whole partition. The size is the FIRST year's
    book: 743 -> 441 is the 27 Nov to 1 Dec publish, when production went from 400 households to
    400 supply points and net fell 39% without the page saying the business had shrunk."""
    prev = "run_output_601887d76a_20261126T232042Z.json"
    changed = _block(tmp_path, _run_with_book(256, 185), _feed(tmp_path, prev, 430, 313))
    assert ("Net margin: \xa3-8,317.21 (book size changed from 743 to 441 supply points; "
            "totals are not comparable) |") in changed
    same = _block(tmp_path, _run_with_book(256, 185), _feed(tmp_path, prev, 256, 185))
    assert "book size" not in same and "Net margin: \xa3-8,317.21 |" in same


def test_the_same_run_republished_is_compared_with_the_run_before_it_not_itself(tmp_path):
    """MUTATION: drop the `run == current_run` skip and the feed on disk (this same run) is its
    own comparison, so a re-publish after a scale change loses the label."""
    feed = _feed(tmp_path, "run_output_abc1234_20261202T000000Z.json", 256, 185)
    assert publish_content.previous_published_book(
        "run_output_abc1234_20261202T000000Z.json", feed) is None
    assert "we cannot tell whether book size changed" in _block(
        tmp_path, _run_with_book(256, 185), feed)


def test_an_unreadable_previous_book_says_it_cannot_tell(tmp_path):
    """Fail closed on the surface: no readable previous publish is "we cannot tell", not silence."""
    line = _block(tmp_path, _run_with_book(3, 2), tmp_path / "absent.json")
    assert "we cannot tell whether book size changed since the previous published run" in line


def test_the_run_and_the_feed_count_the_same_book():
    """The label reads the current run from the run output and the previous one from a feed;
    if the two readers counted different things every label would be a false change."""
    from tools.generate_dashboard_data import extract_customers
    data = {"years": _run_with_book(7, 4)["years"]}
    feed = {"customers": {"book_annual": extract_customers(data)["book_annual"]}}
    assert publish_content.book_size_from_run(data) == publish_content.book_size_from_feed(feed) == 11

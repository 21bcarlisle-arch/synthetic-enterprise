"""World-side wiring of a real settled book into the settlement-run revision
timetable (W3_2_settlement_timetable, L2 integration step).

simulation/settlement_timetable.py::emit_settlement_timetable() is the pure
MECHANISM -- given a delivery-time (initial) figure and the true final
figure, it emits the R1/R2/R3/RF revision sequence on the bitemporal spine.
This module is the ORCHESTRATION that feeds it REAL settled data (matching
simulation/README.md's "room with the clock on the wall" pattern -- code
here may read both sides of the seam, as long as it only ever hands over
what was knowable at the simulated moment).

WHERE THE REVISION GAP COMES FROM (real, not fabricated -- Historical
Ground Truth / R12 / R13):
UK settlement reconciliation restates a supplier's BILLED figure as
estimated consumption is replaced by actual metered consumption over the
R1..RF runs (company/regulatory/settlement_reconciliation.py's own words:
"Outstanding reconciliation pool: billed revenue still subject to
adjustment"; "actual < estimated consumption -> net credit in late
reconciliation"). The sim already produces BOTH figures from real,
independent mechanisms:

  * the TRUE final settled figure -- simulation/settlement.py::run_settlement
    (and the hedge-aware generators) settle from the customer's TRUE
    consumption shape; this is the RF / true-final value, UNCHANGED.
  * the DELIVERY-TIME estimate -- the published read log carries, per bill
    period, the `estimated_consumption_kwh` the supplier billed, built ONLY
    from that customer's own prior CONFIRMED actual reads
    (company/billing/unread_month_estimate.py; the feed reports status only) (never this period's true value -- the
    blindfold applied to billing). When a read arrives late/missing the
    bill is estimated; that estimate is exactly the delivery-time figure the
    initial settlement run would have used.

So the initial/final gap is a genuine, pre-existing consequence of the
meter-read model, NOT a number invented here and NOT tuned toward any P&L
target. This module only READS those two existing outputs and derives the
initial figure by scaling the true settled value by the book's own
estimated/true consumption ratio for the period -- it never mutates a
settled record, never changes a final settled figure or final margin. The
RF value the timetable resolves to is, by construction, the untouched true
settled figure (final-value-neutral -- proven in
tests/simulation/test_settlement_run_series.py::TestFinalValueNeutrality).

GRANULARITY (documented simplification, R10): real Elexon runs are keyed
per settlement DAY; the meter-read estimate is a per-bill-MONTH figure. This
module aggregates the settled book to the (book, bill-month) level and emits
ONE timetable per month, valid_time = that month's last settled date -- the
honest match to where the estimate's own granularity lives, and the same
book/monthly aggregation the company-side reconciliation exposure model
already uses. Per-settlement-day emission would require distributing the
monthly estimate across days by a proxy shape; deferred as an L3 refinement.
"""
from __future__ import annotations

import datetime as dt
from collections import defaultdict
from dataclasses import dataclass

from company.interfaces.bitemporal_event_log import BitemporalEventLog
from simulation.settlement_timetable import (
    MeterType,
    SettlementRunEvent,
    emit_settlement_timetable,
    is_gap_out_of_band,
    variance_band_limit,
)


@dataclass(frozen=True)
class OutOfBandMonth:
    """A per-month diagnostic: this (book, bill-month)'s REAL aggregated
    estimated-vs-true revision gap exceeded the meter type's variance band.
    Over real settled + meter-read aggregates this is a genuine observed
    consequence (a small book, or one badly-estimated customer, legitimately
    drifts out of band) -- a real settlement mechanism reconciles the month
    regardless, so build_settlement_revision_log emits it and records this
    flag rather than aborting. Surfacing it (never silently swallowing) is
    what lets a downstream still distinguish a legitimate large gap from a
    genuinely-broken meter-read feed."""
    month: str
    gap: float
    band_limit: float
    initial_value: float
    true_final_value: float
    meter_type: MeterType


def _month_key(date_str: str) -> str:
    """'YYYY-MM-DD' -> 'YYYY-MM' (the bill-month bucket)."""
    return date_str[:7]


def _estimated_consumption_for_period(event: dict) -> float | None:
    """The delivery-time consumption figure a bill for this meter-read event
    would have settled on. An 'actual' read has no estimation gap (the true
    value was known in time); an 'estimated' read carries its own estimate.
    Returns None if this event carries no usable figure."""
    if event.get("status") == "estimated" and event.get("estimated_consumption_kwh") is not None:
        return float(event["estimated_consumption_kwh"])
    if event.get("status") == "actual" and event.get("true_consumption_kwh") is not None:
        # An actual read settles at the true value -- no revision gap.
        return float(event["true_consumption_kwh"])
    return None


def build_settlement_revision_log(
    settled_records: list[dict],
    meter_read_log: list[dict],
    *,
    book_id: str = "book",
    value_field: str = "revenue_gbp",
    consumption_field: str = "consumption_kwh",
    meter_type: MeterType = "non_HH",
    log: BitemporalEventLog | None = None,
    strict_out_of_band: bool = False,
) -> tuple[
    BitemporalEventLog,
    dict[str, list[SettlementRunEvent]],
    dict[str, OutOfBandMonth],
]:
    """Emit the real R1/R2/R3/RF revision sequence for a settled book, one
    timetable per bill-month, into a bitemporal log.

    `settled_records` -- the real output of a settlement generator
    (simulation/settlement.py::run_settlement etc.): a flat list of dicts
    each carrying at least `customer_id`, `settlement_date` ('YYYY-MM-DD'),
    `consumption_field` and `value_field`. This is the TRUE, final book.
    It is only READ here, never mutated.

    `meter_read_log` -- the real output of
    simulation/meter_reads.py::generate_meter_read_log: one event per
    (customer, bill period_end) carrying the delivery-time
    `estimated_consumption_kwh` (when the bill was estimated) and the
    `true_consumption_kwh`. This supplies the genuine delivery-time estimate.

    For each (book, bill-month):
      true_final = sum of `value_field` over the month's settled records
                   (the UNCHANGED true settled figure -> becomes RF exactly)
      ratio      = book estimated consumption / book true consumption
                   for the month (1.0 when every read was actual, or when a
                   customer-month has no meter-read event)
      initial    = true_final * ratio   (the delivery-time estimated figure)

    `emit_settlement_timetable` then produces the initial + R1/R2/R3/RF
    records; RF resolves EXACTLY to `true_final` (final-value-neutral).

    OUT-OF-BAND MONTHS (2026-07-28, W3_2 HARDEN -- fidelity/robustness fix to
    the whole-book abort registered by the 2026-07-27 red-team pass): the
    +-0.5%/+-4% variance band is a sound plausibility guard on
    emit_settlement_timetable's HAND-CHOSEN scenario inputs, but over REAL
    settled + meter-read aggregates a gap larger than the band is a genuine
    observed consequence, not an unrealistic scenario. Previously this method
    passed the band as a HARD gate to every month, so a SINGLE out-of-band
    book-month raised ValueError and aborted the ENTIRE multi-month book (all
    sibling months lost) -- a fidelity gap, since a real settlement mechanism
    reconciles every month regardless of gap size. This method now ALWAYS
    emits every month's timetable (each month reconciles to its own true
    final -- final-value-neutrality unaffected) and RECORDS any out-of-band
    month in the returned `out_of_band` map rather than aborting -- flagged,
    never silently swallowed, so a downstream can still tell a legitimate
    large gap from a broken meter-read feed. Pass `strict_out_of_band=True`
    to opt back into rejection, which then raises ONCE listing ALL offending
    months (an aggregate diagnostic, not the old first-fail/nuke-the-rest
    abort).

    Returns (log, {month_key: [SettlementRunEvent, ...]},
             {month_key: OutOfBandMonth}); the third map is empty when every
    month's real gap is within band.
    """
    if log is None:
        log = BitemporalEventLog()

    # (customer_id, month) -> delivery-time estimated consumption for that bill.
    est_by_cust_month: dict[tuple[str, str], float] = {}
    for event in meter_read_log:
        cid = event.get("customer_id")
        period_end = event.get("period_end")
        if cid is None or period_end is None:
            continue
        est = _estimated_consumption_for_period(event)
        if est is not None:
            est_by_cust_month[(cid, _month_key(period_end))] = est

    # Aggregate the settled book per month: true consumption (per customer, so
    # we can pair it with each customer's own estimate), true settled value,
    # and the delivery anchor date (the month's last settled date).
    month_true_cons: dict[str, dict[str, float]] = defaultdict(lambda: defaultdict(float))
    month_value: dict[str, float] = defaultdict(float)
    month_anchor: dict[str, str] = {}
    for rec in settled_records:
        cid = rec["customer_id"]
        sdate = rec["settlement_date"]
        mkey = _month_key(sdate)
        month_true_cons[mkey][cid] += float(rec[consumption_field])
        month_value[mkey] += float(rec[value_field])
        if mkey not in month_anchor or sdate > month_anchor[mkey]:
            month_anchor[mkey] = sdate

    events_by_month: dict[str, list[SettlementRunEvent]] = {}
    out_of_band: dict[str, OutOfBandMonth] = {}
    for mkey in sorted(month_value.keys()):
        true_final_value = month_value[mkey]

        book_true = 0.0
        book_est = 0.0
        for cid, true_cons in month_true_cons[mkey].items():
            book_true += true_cons
            # A customer-month with no meter-read event settles at its true
            # value (no revision) -- honest default, never a fabricated gap.
            book_est += est_by_cust_month.get((cid, mkey), true_cons)

        ratio = (book_est / book_true) if book_true else 1.0
        initial_value = true_final_value * ratio

        # Real-data path: a gap wider than the band is a genuine observed
        # consequence, not an unrealistic scenario -- reconcile the month
        # regardless and FLAG it, never abort the book (the whole-book-abort
        # fidelity gap this fix closes). The band decision is single-sourced
        # from settlement_timetable.is_gap_out_of_band so it can never drift
        # from emit's own input guard.
        if is_gap_out_of_band(initial_value, true_final_value, meter_type):
            out_of_band[mkey] = OutOfBandMonth(
                month=mkey,
                gap=true_final_value - initial_value,
                band_limit=variance_band_limit(initial_value, true_final_value, meter_type),
                initial_value=initial_value,
                true_final_value=true_final_value,
                meter_type=meter_type,
            )

        delivery_date = dt.date.fromisoformat(month_anchor[mkey])
        events = emit_settlement_timetable(
            log,
            entity_id=book_id,
            fact_type=f"settlement_{value_field}",
            delivery_date=delivery_date,
            initial_value=initial_value,
            true_final_value=true_final_value,
            meter_type=meter_type,
            # Always emit the month; band membership is diagnosed above, not
            # gated here (emit's own finite-check still rejects NaN/inf).
            allow_out_of_band=True,
        )
        events_by_month[mkey] = events

    if strict_out_of_band and out_of_band:
        offenders = ", ".join(
            f"{m} (gap {o.gap:.4f} vs +-{o.band_limit:.4f})"
            for m, o in sorted(out_of_band.items())
        )
        raise ValueError(
            f"{len(out_of_band)} book-month(s) exceed the {meter_type} settlement "
            f"variance band under strict_out_of_band=True: {offenders}. Drop "
            f"strict_out_of_band to emit these months flagged instead of raising."
        )

    return log, events_by_month, out_of_band


def bills_from_settled_records(
    settled_records: list[dict],
    *,
    consumption_field: str = "consumption_kwh",
) -> list[dict]:
    """Roll a flat settled series up into the monthly-bill shape
    simulation/meter_reads.py::generate_meter_read_log consumes: one dict
    per (customer, bill-month) with `customer_id`, `period_end` (the month's
    last settled date) and `total_consumption_kwh`, chronologically ordered
    per customer. This is the same aggregation the real bill pipeline
    performs -- provided here so a settled book can be turned into a
    meter-read log (and hence a revision log) without reaching into the
    Phase-4 bill machinery. `total_consumption_kwh` is the customer's TRUE
    monthly consumption. The estimate is the supplier's, not meter_reads.py's
    (D48 slice 4): the log published from a bill run carries it."""
    by_cust_month: dict[tuple[str, str], dict] = {}
    for rec in settled_records:
        cid = rec["customer_id"]
        sdate = rec["settlement_date"]
        mkey = _month_key(sdate)
        key = (cid, mkey)
        bucket = by_cust_month.get(key)
        if bucket is None:
            by_cust_month[key] = {
                "customer_id": cid,
                "period_end": sdate,
                "total_consumption_kwh": float(rec[consumption_field]),
            }
        else:
            bucket["total_consumption_kwh"] += float(rec[consumption_field])
            if sdate > bucket["period_end"]:
                bucket["period_end"] = sdate
    # Chronological per customer (meter_reads.py threads trailing history in order).
    return sorted(by_cust_month.values(), key=lambda b: (b["customer_id"], b["period_end"]))


class InLoopSettlementRuns:
    """The settlement runs a supplier holds at a renewal, built as the run settles (EP5 item 3).

    The post-run feed (`build_settlement_revision_log`) needs the whole book and the whole meter-read
    log, so it cannot exist while the loop runs. This holds the one quantity that feed derives per
    book-month, the estimate-to-true consumption ratio, from what has settled so far. A term's
    electricity rows and the supplier's own bills over that account's rows to date are observed at
    term end, and a month's ratio is kept the first time a renewal reads it.

    Why the ratio is enough: the initial run is `true x ratio` and R1/R2/R3 move linearly to RF, so
    every run's figure over RF depends on the ratio alone. The estimates are the same bills the
    post-run feed is built from, assembled by the same door (`StopNoticeBoard.bills_before`), so
    there is no second estimator.

    The loop settles terms in term-start order, so a month's ratio here is read on the accounts
    settled by then, not the month's whole book. It is kept on first read, and its drift from the
    post-run figure is a measured gap. Knowledge: `docs/market_research/
    elexon_settlement_run_timetable_verified.md`, "What a supplier holds at a renewal".
    """

    def __init__(self, meter_type: MeterType = "non_HH") -> None:
        self._meter_type = meter_type
        # (customer, month) -> (true kWh, delivery-time kWh) as last observed for that account.
        self._held: dict[tuple[str, str], tuple[float, float]] = {}
        self._true: dict[str, float] = defaultdict(float)
        self._est: dict[str, float] = defaultdict(float)
        self._anchor: dict[str, str] = {}
        self._kept: dict[str, list[SettlementRunEvent]] = {}

    def observe(self, customer_id: str, term_records: list[dict], bills: list[dict]) -> None:
        """A term's electricity rows for one account, and the supplier's bills over its rows so far.

        A month split across two terms is observed twice: the second observation holds both
        parts and the bill over both, and replaces the first.
        """
        true_by_month: dict[str, float] = defaultdict(float)
        for rec in term_records:
            mkey = _month_key(rec["settlement_date"])
            true_by_month[mkey] += float(rec["consumption_kwh"])
            if rec["settlement_date"] > self._anchor.get(mkey, ""):
                self._anchor[mkey] = rec["settlement_date"][:10]
        # The bill's own delivery-time figure, read as the post-run log reads it.
        est_by_month = {
            _month_key(b["period_end"]): float(b["estimated_consumption_kwh"])
            for b in bills
            if b.get("billing_basis") == "estimated" and b.get("estimated_consumption_kwh") is not None
        }
        for mkey, true_kwh in true_by_month.items():
            prior_true, prior_est = self._held.get((customer_id, mkey), (0.0, 0.0))
            held_true = prior_true + true_kwh
            held_est = est_by_month.get(mkey, held_true)
            self._held[(customer_id, mkey)] = (held_true, held_est)
            self._true[mkey] += held_true - prior_true
            self._est[mkey] += held_est - prior_est

    def runs_for(self, month: str) -> list[SettlementRunEvent]:
        """The month's runs as fractions of its final (RF) figure, kept from the first read."""
        runs = self._kept.get(month)
        if runs is None:
            if month not in self._anchor:
                raise KeyError(f"no electricity settled for {month} yet: nothing to publish")
            book_true = self._true[month]
            ratio = self._est[month] / book_true if book_true else 1.0
            runs = sorted(emit_settlement_timetable(
                BitemporalEventLog(), entity_id="book", fact_type="settlement_fraction_of_rf",
                delivery_date=dt.date.fromisoformat(self._anchor[month]),
                initial_value=ratio, true_final_value=1.0, meter_type=self._meter_type,
                allow_out_of_band=True,
            ), key=lambda e: e.publication_date)
            self._kept[month] = runs
        return runs

    def run_held(self, month: str, as_at: dt.date) -> SettlementRunEvent:
        """The latest run published by `as_at`. Before any run, the initial (the supplier's own
        billed volume is all it holds), never RF."""
        runs = self.runs_for(month)
        published = [e for e in runs if e.publication_date <= as_at]
        return published[-1] if published else runs[0]

    def booked_fraction(self, month: str, as_at: dt.date) -> float:
        """The run held at `as_at`, over RF."""
        return self.run_held(month, as_at).value

    def booked_margin(self, net_margin: float, cost_by_month: dict[str, float],
                      as_at: dt.date) -> float:
        """A term's net margin with each month's electricity cost at the run published by `as_at`."""
        return net_margin - sum(
            cost * (self.booked_fraction(month, as_at) - 1.0)
            for month, cost in cost_by_month.items())

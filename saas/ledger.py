"""Phase 7a/7b/8a/9a — The Ledger.

A pure-function ledger that derives a chronological transaction log from
existing simulation outputs. Nine event types:

Phase 7a:
- billing_event: total customer bill (cash in, all-in including non-commodity + VAT from 9a)
- settlement_event: wholesale cost paid to grid (cash out) — one per HH period
- capital_charge_event: VaR-based capital charge (cash out) — one per HH period

Phase 7b (payment lifecycle):
- payment_received_event: cash actually collected (revenue minus bad debt provision)
- bad_debt_event: provision written off (cash out) — only when provision > 0

Phase 8a (growth mandate):
- acquisition_spend_event: cost of a fresh market acquisition attempt (cash out)
- fixed_cost_event: monthly operating overhead (cash out)

CTS reconciliation fix (docs/staging/drafts/NEXT_PHASE.md option B):
- cost_to_serve_event: monthly per-account cost-to-serve, fixed overhead only
  (cash out) — distinct from fixed_cost_event, account 6100 not 6200.

Phase 9a (bill structure — non-commodity + VAT):
- non_commodity_cost_event: network/levy pass-through remitted to network operators (cash out)
- vat_remittance_event: VAT collected from customer, remitted to HMRC (cash out)

P&L accounting (Phase 9a):
- revenue_gbp = billing - vat = ex-VAT revenue (commodity + non-commodity + standing)
- gross_margin_gbp = revenue - wholesale - non_commodity = commodity margin + standing
- Non-commodity and VAT events cancel out their billing-event counterparts so
  the net cash position reflects only supplier-owned margin.

All amounts use the sign convention: positive = cash in, negative = cash out.
Transaction IDs are deterministic UUIDs (uuid5) so the same inputs always
produce the same IDs — the ledger is idempotent and auditable.

Phase 7b: pass a `payment_behaviour` module (or duck-typed equivalent with
`CREDIT_RISK_BY_CUSTOMER`, `DEFAULT_CREDIT_RISK`, `bad_debt_provision_gbp()`,
`expected_payment_date()`) as the third argument to `build_ledger()` to add
payment lifecycle events. Omit it (or pass None) for Phase 7a behaviour.

Phase 8a: pass `extra_events` (list of acquisition_spend_event and
fixed_cost_event dicts) as the fourth argument to `build_ledger()`. These are
generated upstream by the simulation loop and merged into the sorted output.
"""

import uuid
from datetime import date, datetime, time, timedelta, timezone
from typing import Any

from company.governance.decision_rights import DecisionClass, log_decision_event

_NAMESPACE = uuid.UUID("6ba7b810-9dad-11d1-80b4-00c04fd430c8")  # uuid.NAMESPACE_URL


def _tid(namespace: str, *parts: str) -> str:
    """Deterministic UUID from namespace + content parts."""
    key = f"{namespace}:" + "|".join(parts)
    return str(uuid.uuid5(_NAMESPACE, key))


def make_billing_event(
    customer_id: str,
    commodity: str,
    billing_period: str,
    amount_gbp: float,
    total_consumption_kwh: float,
) -> dict[str, Any]:
    return {
        "transaction_id": _tid("billing", customer_id, commodity, billing_period),
        "event_type": "billing_event",
        "timestamp": billing_period,
        "customer_id": customer_id,
        "commodity": commodity,
        "amount_gbp": amount_gbp,
        "total_consumption_kwh": total_consumption_kwh,
    }


def make_settlement_event(record: dict[str, Any]) -> dict[str, Any]:
    return {
        "transaction_id": _tid(
            "settlement",
            record["customer_id"],
            record["settlement_date"],
            str(record["settlement_period"]),
        ),
        "event_type": "settlement_event",
        "timestamp": record["settlement_date"],
        "settlement_period": record["settlement_period"],
        "customer_id": record["customer_id"],
        "commodity": record.get("commodity", "electricity"),
        "amount_gbp": -record["wholesale_cost_gbp"],
        "volume_kwh": record["consumption_kwh"],
        "unit_rate_gbp_per_mwh": record["unit_rate_gbp_per_mwh"],
    }


def make_settlement_true_up_event(
    month: str, run: str, published_on: str, amount_gbp: float
) -> dict[str, Any]:
    """Cash out (or in): one settlement run's movement of a delivery month's electricity cost.

    A `settlement_event` on purpose, so the P&L and the journal count it as wholesale cost (5001)
    with the per-half-hour lines it adjusts. `amount_gbp` is the cost added by the run: the
    initial run's figure less the records' cost, then each later run less the one before. Dated
    on the day the run was published, which is the period the true-up lands in (EP5).
    """
    return {
        "transaction_id": _tid("settlement_true_up", month, run),
        "event_type": "settlement_event",
        "timestamp": published_on,
        "month": month,
        "settlement_run": run,
        "commodity": "electricity",
        "amount_gbp": -amount_gbp,
    }


def make_capital_charge_event(record: dict[str, Any]) -> dict[str, Any]:
    return {
        "transaction_id": _tid(
            "capital",
            record["customer_id"],
            record["settlement_date"],
            str(record["settlement_period"]),
        ),
        "event_type": "capital_charge_event",
        "timestamp": record["settlement_date"],
        "settlement_period": record["settlement_period"],
        "customer_id": record["customer_id"],
        "commodity": record.get("commodity", "electricity"),
        "amount_gbp": -record["capital_cost_gbp"],
    }


def make_payment_received_event(
    bill: dict[str, Any],
    provision_gbp: float,
    payment_date: str,
    collected_gbp: float | None = None,
) -> dict[str, Any]:
    """Cash collected against a bill: total billed minus bad-debt provision.

    `collected_gbp` is the level direct debit collected in the bill's month, where the household
    pays one: the cash is that amount, not the bill, less the provision in the same proportion. A
    simplification: the provision is the bill's expected loss, and scaling it to the collection
    keeps it per bill rather than re-modelling loss on a running balance."""
    amount = bill["total_amount_gbp"] - provision_gbp
    if collected_gbp is not None:
        total = bill["total_amount_gbp"]
        amount = collected_gbp * (amount / total) if total > 0 else collected_gbp - provision_gbp
    return {
        "transaction_id": _tid("payment_received", bill["customer_id"], bill["period_end"]),
        "event_type": "payment_received_event",
        "timestamp": payment_date,
        "customer_id": bill["customer_id"],
        "bill_period_end": bill["period_end"],
        "amount_gbp": amount,
    }


def make_bad_debt_event(
    bill: dict[str, Any],
    provision_gbp: float,
    payment_date: str,
) -> dict[str, Any]:
    """Bad-debt write-off: provision posted 30 days after expected payment date."""
    write_off_date = (date.fromisoformat(payment_date) + timedelta(days=30)).isoformat()
    return {
        "transaction_id": _tid("bad_debt", bill["customer_id"], bill["period_end"]),
        "event_type": "bad_debt_event",
        "timestamp": write_off_date,
        "customer_id": bill["customer_id"],
        "bill_period_end": bill["period_end"],
        "amount_gbp": -provision_gbp,
    }


def make_acquisition_spend_event(
    billing_account: str,
    event_date: str,
    amount_gbp: float,
    won: bool,
    segment: str,
) -> dict[str, Any]:
    """Cash out: cost of a fresh market acquisition attempt (win or loss)."""
    return {
        "transaction_id": _tid("acquisition_spend", billing_account, event_date),
        "event_type": "acquisition_spend_event",
        "timestamp": event_date,
        "billing_account": billing_account,
        "segment": segment,
        "amount_gbp": -amount_gbp,
        "acquisition_won": won,
    }



def make_market_stabilisation_charge_event(
    billing_account: str,
    event_date: str,
    fuel: str,
    amount_gbp: float,
) -> dict[str, Any]:
    """Cash out: the Market Stabilisation Charge (SLC 24A) owed on one fuel of one domestic win.

    Its own event type, booked to the same account as acquisition spend because it is a cost of
    winning the customer, and kept apart because it is levied, not chosen: a reader is entitled to
    tell what the company spent from what the rules charged it.
    """
    return {
        "transaction_id": _tid("market_stabilisation_charge", f"{billing_account}_{fuel}", event_date),
        "event_type": "market_stabilisation_charge_event",
        "timestamp": event_date,
        "billing_account": billing_account,
        "fuel": fuel,
        "amount_gbp": -amount_gbp,
    }


def make_retention_cost_event(
    billing_account: str,
    event_date: str,
    cost_gbp: float,
    company_churn_estimate: float,
) -> dict[str, Any]:
    return {
        'transaction_id': _tid('retention_cost', billing_account, event_date),
        'event_type': 'retention_cost_event',
        'timestamp': event_date,
        'billing_account': billing_account,
        'company_churn_estimate': company_churn_estimate,
        'amount_gbp': -cost_gbp,
    }

def make_broker_commission_event(month: str, amount_gbp: float) -> dict[str, Any]:
    """Cash out: the month's accrued broker trail commission on business volume.

    Books to account 6300 alongside `acquisition_spend_event` — it IS acquisition cost, and
    the only difference is that it is ongoing and per-kWh rather than one-off at signup
    (`saas.opex_ledger.build_broker_commission_ledger_events`, sourced to
    `docs/market_research/B2_CATEGORY6_CAC_ANCHORS.md`). Keyed by month, not by billing
    account, for the same reason `fixed_cost_event` is: the schedule it comes from is
    already aggregated.
    """
    return {
        "transaction_id": _tid("broker_commission", month),
        "event_type": "broker_commission_event",
        "timestamp": month + "-01",
        "month": month,
        "amount_gbp": -amount_gbp,
    }


def make_fixed_cost_event(month: str, amount_gbp: float) -> dict[str, Any]:
    """Cash out: monthly operating overhead (metering admin, licensing, ops)."""
    return {
        "transaction_id": _tid("fixed_cost", month),
        "event_type": "fixed_cost_event",
        "timestamp": month + "-01",
        "month": month,
        "amount_gbp": -amount_gbp,
    }


def make_cost_to_serve_event(month: str, amount_gbp: float) -> dict[str, Any]:
    """Cash out: monthly per-account cost-to-serve (billing/IT/smart-meter
    fixed overhead, `saas.cost_to_serve.build_cost_to_serve_ledger_events()`).

    Distinct from `fixed_cost_event` (company-wide flat overhead, account
    6200) — this is account 6100, the per-account operational cost the
    customer-value/pricing layer already computes. Bad debt is deliberately
    excluded (see `saas.cost_to_serve` module docstring) — that is
    `bad_debt_event`/account 6001 alone.
    """
    return {
        "transaction_id": _tid("cost_to_serve", month),
        "event_type": "cost_to_serve_event",
        "timestamp": month + "-01",
        "month": month,
        "amount_gbp": -amount_gbp,
    }


def make_read_visit_cost_event(month: str, amount_gbp: float) -> dict[str, Any]:
    """Cash out: the month's instructed meter-read visits, the SLC 21B.4 step
    (`company.billing.read_duty_register.read_visit_cost_schedule`). Account 6100 beside
    `cost_to_serve_event`, with its own type so the P&L can show what the duty costs."""
    return {
        "transaction_id": _tid("read_visit_cost", month),
        "event_type": "read_visit_cost_event",
        "timestamp": month + "-01",
        "month": month,
        "amount_gbp": -amount_gbp,
    }


def make_non_commodity_cost_event(bill: dict[str, Any]) -> dict[str, Any]:
    """Cash out: network/levy pass-through remitted to network operators.

    Offsets the non-commodity portion of the billing_event — zero net margin
    on this component. Only generated when bill has non_commodity_amount_gbp.
    """
    return {
        "transaction_id": _tid("non_commodity", bill["customer_id"], bill["period_start"]),
        "event_type": "non_commodity_cost_event",
        "timestamp": bill["period_start"],
        "customer_id": bill["customer_id"],
        "commodity": bill.get("commodity", "electricity"),
        "amount_gbp": -bill["non_commodity_amount_gbp"],
    }


def make_back_billing_write_off_event(bill: dict[str, Any]) -> dict[str, Any]:
    """ADVISOR_STEER_BACKBILLING_GATE.md item 1: a named, visible P&L line
    for the SLC 21BA back-billing cap's unrecoverable tranche -- "the
    excess becomes a supplier loss (write-off ledger event), not revenue"
    (REGULATORY_RULES_AS_FIDELITY_ORACLE.md finding #1).

    `amount_gbp` is deliberately 0.0 -- this is a MEMO/visibility event, not
    a second cash-impact event. The real cash effect already happened
    correctly and silently: `bill["total_amount_gbp"]` (the billing_event
    this bill produces) was built from `catchup["chargeable_gbp"]`, the
    CAPPED amount, never the full raw delta -- so revenue already excludes
    the written-off tranche, while `settlement_event` still charges the
    company the true wholesale cost of the energy actually consumed. That
    gap IS the write-off's margin impact, and it already flows correctly
    through `derive_pnl`'s wholesale/revenue arithmetic. Adding a second
    negative-amount event here would double-count it. What was missing
    before this steer was not the cash effect but a NAMED, auditable line
    saying why -- `write_off_amount_gbp` carries that figure for reporting.
    """
    return {
        "transaction_id": _tid("back_billing_write_off", bill["customer_id"], bill["period_end"]),
        "event_type": "back_billing_write_off_event",
        "timestamp": bill["period_end"],
        "customer_id": bill["customer_id"],
        "amount_gbp": 0.0,
        "write_off_amount_gbp": bill.get("catchup_written_off_gbp", 0.0),
        "adjustment_id": bill.get("catchup_write_off_adjustment_id", ""),
        "reason": bill.get("catchup_write_off_adjustment_reason", ""),
    }


def make_dd_back_billing_write_off_event(bar: dict[str, Any]) -> dict[str, Any]:
    """SLC 21BA's bar on a direct-debit account, written off where the debit asked for the balance.

    Unlike `make_back_billing_write_off_event` this one carries cash: a direct-debit statement is
    not a demand, so the catch-up bill was billed in full, and the barred part of the balance is
    revenue the supplier recognised and may not collect. `bar` is one of the DD balance book's
    `bar_actions` rows. The figure is gross of VAT; VAT relief on it is not modelled.
    """
    return {
        "transaction_id": _tid("dd_back_billing_write_off", bar["customer_id"], bar["date"],
                               bar["action"]),
        "event_type": "dd_back_billing_write_off_event",
        "timestamp": bar["date"],
        "customer_id": bar["customer_id"],
        "amount_gbp": -float(bar["amount_gbp"]),
        "action": bar["action"],
    }


def make_revenue_restatement_event(bill: dict[str, Any]) -> dict[str, Any]:
    """E3_accrual_restatement: a named, visible P&L line for D3's own real
    catch-up-rebilling delta -- accrual accounting requires that estimated-
    basis revenue recognised in one period, then corrected against an
    actual read in a later period, is traceable as a RESTATEMENT of prior
    accrued revenue, not indistinguishable from ordinary new-period revenue.

    `amount_gbp` is deliberately 0.0 -- this is a MEMO/visibility event, same
    pattern as `make_back_billing_write_off_event`. The real cash effect
    already happened correctly via the resolving bill's own
    `total_amount_gbp` (which already folds in `catchup_adjustment_gbp`) --
    a second cash-impact event here would double-count it. This event
    exists purely to make the restatement NAMED and auditable: how much of
    today's billed revenue is a correction of a PRIOR period's estimate,
    in which direction, and covering how many prior periods.
    """
    return {
        "transaction_id": _tid("revenue_restatement", bill["customer_id"], bill["period_end"]),
        "event_type": "revenue_restatement_event",
        "timestamp": bill["period_end"],
        "customer_id": bill["customer_id"],
        "amount_gbp": 0.0,
        "restated_gbp": bill.get("catchup_raw_delta_gbp", 0.0),
        # Gross, like `restated_gbp`: the catch-up line is before VAT and its VAT is on the VAT line.
        "chargeable_gbp": round(bill.get("catchup_adjustment_gbp", 0.0)
                                + (bill.get("catchup_vat_gbp") or 0.0), 2),
        "direction": bill.get("catchup_direction", ""),
        "periods_covered": bill.get("catchup_periods_covered", 0),
    }


#: Why `unbilled_revenue_gbp` is None in `estimated_billing_outstanding`'s result.
UNBILLED_REVENUE_NOT_COMPUTED = (
    "not computed here: unbilled revenue is energy USED but not yet BILLED, priced; nothing here "
    "measures consumption since each account's last bill. The figure beside it counts bills "
    "ISSUED on an estimate and not yet trued up, which is a different quantity. Unbilled energy is "
    "company.billing.billing_accuracy.unbilled_accrual"
)


def open_estimated_bills(bills: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The estimated bills in `bills` whose run no read has ended: no bill for the same customer has
    a `catchup_applied` range covering the period, no later bill for it is on an actual read, and
    the account has not closed on them (`estimates_closed_by_final_bill`).

    The one statement of "a read ends the run", read by `estimated_billing_outstanding` (the whole
    issued set) and by `company.billing.billing_accuracy.unbilled_accrual` (the estimates the
    pre-bill gate held, against every read the company received).
    """
    by_customer_estimated: dict[str, list[dict[str, Any]]] = {}
    resolved_ranges: dict[str, list[tuple[str, str]]] = {}
    last_read: dict[str, str] = {}
    for b in bills:
        cid = b["customer_id"]
        if b.get("billing_basis") == "estimated":
            by_customer_estimated.setdefault(cid, []).append(b)
        elif b.get("billing_basis") == "actual":
            last_read[cid] = max(last_read.get(cid, ""), b.get("period_end", ""))
        if b.get("catchup_applied"):
            resolved_ranges.setdefault(cid, []).append(
                (b.get("catchup_period_start", ""), b.get("catchup_period_end", ""))
            )
    closed = {id(b) for b in estimates_closed_by_final_bill(bills)}
    open_bills = []
    for cid, est_bills in by_customer_estimated.items():
        ranges = resolved_ranges.get(cid, [])
        for b in est_bills:
            period_end = b.get("period_end", "")
            if not (any(start <= period_end <= end for start, end in ranges)
                    or period_end < last_read.get(cid, "") or id(b) in closed):
                open_bills.append(b)
    return open_bills


def estimates_closed_by_final_bill(bills: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The estimated bills an account closed on: its final bill is an estimate, and these are that
    bill and the estimates before it back to the last actual read or catch-up.

    No read will end such a run. After the exit this supplier never reads the meter for the account
    again, and the closing estimate is the deemed read it is billed and settled on, revisable only
    by a dispute nobody is obliged to raise (unbilled_energy_and_revenue_assurance.md, "An
    estimated final bill closes its run"). Counted as awaiting a read, the run stays outstanding for
    ever, and the position grows with every leaver: 298 of the 348 never-read electricity runs in
    the 2024-12 position on run 904a091f7b.
    """
    by_customer: dict[str, list[dict[str, Any]]] = {}
    for b in bills:
        by_customer.setdefault(b["customer_id"], []).append(b)
    closed: list[dict[str, Any]] = []
    for cust_bills in by_customer.values():
        cust_bills = sorted(cust_bills, key=lambda b: b.get("period_end", ""))
        finals = [i for i, b in enumerate(cust_bills) if b.get("final_bill")]
        if not finals or cust_bills[finals[-1]].get("billing_basis") != "estimated":
            continue
        run: list[dict[str, Any]] = []
        for b in cust_bills[:finals[-1] + 1]:
            if b.get("billing_basis") != "estimated" or b.get("catchup_applied"):
                run = []
                continue
            run.append(b)
        closed.extend(run)
    return closed


def estimated_billing_outstanding(bills: list[dict[str, Any]]) -> dict[str, Any]:
    """The WHOLE VALUE of every estimated bill not yet trued up by a catch-up -- "billed on estimate".

    RENAMED 2026-10-05 from `unbilled_revenue_accrual`, and its total from `unbilled_revenue_gbp`
    to `estimated_billing_outstanding_gbp`, because that is what it has always counted. Unbilled
    revenue is energy consumed and not yet billed; this is energy BILLED, on an estimate, whose
    read has not arrived. It is the billed-on-estimate half of what Centrica reports as "unread
    revenue", and it is not the estimate's error either (a bill within 1p of the truth still counts
    in full until the catch-up lands). docs/market_research/unbilled_energy_and_revenue_assurance.md
    K1. True unbilled revenue is NOT computed: `unbilled_revenue_gbp` is returned as None with
    `unbilled_revenue_reason`, so no reader can mistake this total for it.

    E3_accrual_restatement: the accrual-side view of the D3 customer-facing catch-up mechanism.
    An estimated-basis bill's revenue is already recognised in full via its own billing_event
    (Phase 7a); this says how much of that recognised revenue rests on an estimate.

    A bill is OUTSTANDING if it is `billing_basis == "estimated"`, no bill for the same customer
    has a `catchup_applied` covering its period (`catchup_period_start` <= this bill's `period_end`
    <= `catchup_period_end`, the range D3's own `_resolve_catchup()` stamps), and no later bill for
    the customer is on an actual read. The last leg was added 2026-10-05 (D48 slice 2):
    `catchup_applied` was then set only for a correction of £5 or more, so a run an actual read closed
    with a smaller one stayed "outstanding" for ever. Since 2026-10-29 it is unset only for a
    correction that rounds to 0.00. On the decade run that was 83% of
    the £93,059 the annual report printed. A read ends the run whether or not the correction is
    billed. A final bill on an estimate ends it too (2026-10-24, `estimates_closed_by_final_bill`):
    no read will come, and the grade counts those bills beside the position, not in it.
    `company.billing.billing_accuracy.estimated_billing_outstanding_grade` splits and
    grades the same position.

    Returns a dict: `estimated_billing_outstanding_gbp` (portfolio total), `outstanding_bill_count`,
    `by_customer` (customer_id -> outstanding GBP, only customers with a non-zero balance),
    `unbilled_revenue_gbp` (None) and `unbilled_revenue_reason`.
    """
    open_bills = open_estimated_bills(bills)
    per_customer: dict[str, float] = {}
    for b in open_bills:
        cid = b["customer_id"]
        per_customer[cid] = per_customer.get(cid, 0.0) + b.get("total_amount_gbp", 0.0)
    unbilled_total = 0.0
    by_customer: dict[str, float] = {}
    for cid, customer_total in per_customer.items():
        if customer_total:
            by_customer[cid] = round(customer_total, 2)
            unbilled_total += customer_total
    outstanding_count = len(open_bills)

    return {
        "estimated_billing_outstanding_gbp": round(unbilled_total, 2),
        "outstanding_bill_count": outstanding_count,
        "by_customer": by_customer,
        "unbilled_revenue_gbp": None,
        "unbilled_revenue_reason": UNBILLED_REVENUE_NOT_COMPUTED,
    }


def make_vat_remittance_event(bill: dict[str, Any]) -> dict[str, Any]:
    """Cash out: VAT collected from customer, remitted to HMRC.

    Offsets the VAT portion of the billing_event — VAT is not supplier income.
    Only generated when bill has vat_gbp.
    """
    return {
        "transaction_id": _tid("vat_remittance", bill["customer_id"], bill["period_start"]),
        "event_type": "vat_remittance_event",
        "timestamp": bill["period_start"],
        "customer_id": bill["customer_id"],
        "amount_gbp": -bill["vat_gbp"],
    }


def make_epg_receipt_event(bill: dict[str, Any]) -> dict[str, Any]:
    """Cash in: HM Treasury's Energy Price Guarantee share of a default-tariff bill, ex-VAT.

    The household's `total_amount_gbp` excludes it (`saas.bill_generator`), so without this event
    the supplier's revenue in Oct 2022-Jun 2023 would lose what the Treasury paid. Only generated
    when the bill carries `hmt_epg_receipt_gbp`. The amount is `epg_support_gbp`, the share on the
    settled volume the scheme paid on, where the bill carries it: on an estimated bill the billed
    share is the household's discount on kWh nobody used.
    """
    return {
        "transaction_id": _tid("epg_receipt", bill["customer_id"], bill["period_start"]),
        "event_type": "epg_receipt_event",
        "timestamp": bill["period_start"],
        "customer_id": bill["customer_id"],
        "amount_gbp": bill.get("epg_support_gbp", bill.get("hmt_epg_receipt_gbp", 0.0)),
    }


def build_ledger(
    all_records: list[dict[str, Any]],
    bills: list[dict[str, Any]],
    payment_behaviour: Any = None,
    extra_events: list[dict[str, Any]] | None = None,
    level_dd_collections: dict[str, list[dict[str, Any]]] | None = None,
) -> list[dict[str, Any]]:
    """Derive the full transaction log from simulation outputs.

    `all_records` — settlement records from run_phase2b (one per HH period)
    `bills` — monthly bills from build_monthly_bills (one per customer-month)
    `payment_behaviour` — optional module (or duck-typed equivalent) with
        `CREDIT_RISK_BY_CUSTOMER`, `DEFAULT_CREDIT_RISK`,
        `bad_debt_provision_gbp()`, `expected_payment_date()`.
        When provided, adds payment_received_event and bad_debt_event entries.
    `extra_events` — optional list of pre-built events (Phase 8a acquisition_spend_event
        and fixed_cost_event dicts) to merge into the sorted output.

    `level_dd_collections` — the level direct-debit schedule the page ledger collects
        (`{customer_id: [{month, collection_date, amount_gbp}]}`, the run's
        `level_dd_collections`). A bill in a month the schedule covers is paid that month's
        level amount on its collection date, paired in period order exactly as
        `tools/generate_billing_ledger` pairs them; every other bill pays itself.

    Returns events sorted chronologically.
    """
    events: list[dict[str, Any]] = []
    level_for: dict[tuple[str, str], dict[str, Any]] = {}
    if level_dd_collections:
        month_bills: dict[tuple[str, str], list[str]] = {}
        for b in sorted(bills, key=lambda b: (b["customer_id"], b["period_end"])):
            if b["customer_id"] in level_dd_collections:
                month_bills.setdefault((b["customer_id"], b["period_end"][:7]), []).append(
                    b["period_end"])
        for cid, cols in level_dd_collections.items():
            by_month: dict[str, list[dict[str, Any]]] = {}
            for col in cols:
                by_month.setdefault(col["month"], []).append(col)
            for month, month_cols in by_month.items():
                for period_end, col in zip(month_bills.get((cid, month), ()), month_cols):
                    level_for[(cid, period_end)] = col

    # Infer commodity per customer from settlement records (needed for billing events
    # because generate_bill() doesn't carry the commodity field).
    customer_commodity: dict[str, str] = {}
    for r in all_records:
        cid = r["customer_id"]
        if cid not in customer_commodity:
            customer_commodity[cid] = r.get("commodity", "electricity")

    # One settlement_event + one capital_charge_event per settlement record
    for r in all_records:
        events.append(make_settlement_event(r))
        cap = r.get("capital_cost_gbp", 0.0)
        if cap:
            events.append(make_capital_charge_event(r))

    for b in bills:
        cid = b["customer_id"]
        commodity = customer_commodity.get(cid, "electricity")
        events.append(make_billing_event(
            cid,
            commodity,
            b["period_start"],
            b["total_amount_gbp"],
            b["total_consumption_kwh"],
        ))

        # Phase 9a: non-commodity pass-through and VAT offsets
        if b.get("non_commodity_amount_gbp"):
            events.append(make_non_commodity_cost_event(b))
        if b.get("vat_gbp"):
            events.append(make_vat_remittance_event(b))
        if b.get("hmt_epg_receipt_gbp") or b.get("epg_support_gbp"):
            events.append(make_epg_receipt_event(b))
        if b.get("catchup_written_off_gbp", 0.0) > 0:
            events.append(make_back_billing_write_off_event(b))
        if b.get("catchup_applied"):
            events.append(make_revenue_restatement_event(b))

        if payment_behaviour is not None:
            credit_risk = payment_behaviour.CREDIT_RISK_BY_CUSTOMER.get(
                cid, payment_behaviour.DEFAULT_CREDIT_RISK
            )
            provision = payment_behaviour.bad_debt_provision_gbp(
                credit_risk, b["total_amount_gbp"]
            )
            payment_date = payment_behaviour.expected_payment_date(
                b["period_end"], credit_risk
            )
            level = level_for.get((cid, b["period_end"]))
            if level is not None:
                payment_date = level["collection_date"]
            events.append(make_payment_received_event(
                b, provision, payment_date,
                collected_gbp=None if level is None else level["amount_gbp"]))
            if provision > 0:
                events.append(make_bad_debt_event(b, provision, payment_date))
                # A2_decision_rights_register (2026-07-12): CREDIT_COLLECTIONS_
                # POLICY's real, already-existing decision instance -- the
                # company writing off a provisioned amount against this
                # account's arrears, per payment_behaviour's credit-risk
                # model, for every bill across the full historical replay.
                # Same "log each real instance, not a change to the policy
                # itself" pattern PRICING_MOVE already established.
                log_decision_event(
                    DecisionClass.CREDIT_COLLECTIONS_POLICY,
                    entity_id=cid,
                    request={
                        "bill_period_end": b["period_end"],
                        "total_amount_gbp": b["total_amount_gbp"],
                    },
                    context={"credit_risk": credit_risk, "provision_gbp": provision},
                    decision={"write_off_gbp": provision},
                    rationale=(
                        "bad-debt provision applied per payment_behaviour's "
                        "credit-risk model for this account/bill"
                    ),
                    valid_time=date.fromisoformat(payment_date),
                    # recorded on the day it was booked, on the run's clock -- the same
                    # convention renewal_desk uses for its pricing decisions
                    transaction_time=datetime.combine(
                        date.fromisoformat(payment_date), time(), tzinfo=timezone.utc),
                )

    if extra_events:
        events.extend(extra_events)

    events.sort(key=lambda e: (e["timestamp"], e.get("settlement_period", 0), e["event_type"]))
    return events


def derive_pnl(events: list[dict[str, Any]]) -> dict[str, float]:
    """Aggregate ledger events to P&L. Pure function — no simulation state.

    Phase 9a accounting:
    - revenue_gbp = total billed - VAT remittance (ex-VAT supplier revenue)
    - gross_margin_gbp = revenue - wholesale - non_commodity (commodity + standing margin)
    When no Phase 9a events exist (pre-9a ledgers), behaviour is unchanged.

    When payment lifecycle events are present (Phase 7b), also computes
    `cash_collected_gbp`, `bad_debt_gbp`, and `cash_net_margin_gbp`.
    """
    total_billed = sum(e["amount_gbp"] for e in events if e["event_type"] == "billing_event")
    wholesale = -sum(e["amount_gbp"] for e in events if e["event_type"] == "settlement_event")
    capital = -sum(e["amount_gbp"] for e in events if e["event_type"] == "capital_charge_event")

    # Phase 9a: VAT is not supplier income; non-commodity is a pass-through cost
    vat_events = [e for e in events if e["event_type"] == "vat_remittance_event"]
    nc_events = [e for e in events if e["event_type"] == "non_commodity_cost_event"]
    vat_remittance = -sum(e["amount_gbp"] for e in vat_events)       # positive (cash out)
    non_commodity_cost = -sum(e["amount_gbp"] for e in nc_events)     # positive (cash out)

    # A direct-debit balance the back-billing limit bars was billed and will not be collected.
    dd_barred = -sum(
        e["amount_gbp"] for e in events if e["event_type"] == "dd_back_billing_write_off_event"
    )
    # The Treasury's EPG share is supplier revenue the household was not billed for.
    epg_receipt = sum(e["amount_gbp"] for e in events if e["event_type"] == "epg_receipt_event")
    revenue = total_billed - vat_remittance - dd_barred + epg_receipt  # ex-VAT revenue (supplier's reported revenue)
    gross = revenue - wholesale - non_commodity_cost  # margin on commodity + standing
    net = gross - capital
    result: dict[str, float] = {
        "revenue_gbp": revenue,
        "wholesale_cost_gbp": wholesale,
        "gross_margin_gbp": gross,
        "capital_cost_gbp": capital,
        "net_margin_gbp": net,
    }

    if epg_receipt:
        result["epg_receipt_gbp"] = epg_receipt
    if vat_events or nc_events:
        result["total_billed_gbp"] = total_billed
        if vat_events:
            result["vat_remittance_gbp"] = vat_remittance
        if nc_events:
            result["non_commodity_cost_gbp"] = non_commodity_cost

    payment_events = [e for e in events if e["event_type"] == "payment_received_event"]
    if payment_events:
        cash_collected = sum(e["amount_gbp"] for e in payment_events) - dd_barred + epg_receipt
        bad_debt = -sum(
            e["amount_gbp"] for e in events if e["event_type"] == "bad_debt_event"
        )
        result["cash_collected_gbp"] = cash_collected
        result["bad_debt_gbp"] = bad_debt
        result["cash_net_margin_gbp"] = cash_collected - wholesale - capital - non_commodity_cost

    acq_events = [e for e in events if e["event_type"] == "acquisition_spend_event"]
    if acq_events:
        acq_spend = -sum(e["amount_gbp"] for e in acq_events)
        result["acquisition_spend_gbp"] = acq_spend

    fixed_events = [e for e in events if e["event_type"] == "fixed_cost_event"]
    if fixed_events:
        fixed_cost = -sum(e["amount_gbp"] for e in fixed_events)
        result["fixed_cost_gbp"] = fixed_cost

    cts_events = [e for e in events if e["event_type"] == "cost_to_serve_event"]
    if cts_events:
        cts_cost = -sum(e["amount_gbp"] for e in cts_events)
        result["cost_to_serve_gbp"] = cts_cost

    visit_events = [e for e in events if e["event_type"] == "read_visit_cost_event"]
    if visit_events:
        result["read_visit_cost_gbp"] = -sum(e["amount_gbp"] for e in visit_events)

    write_off_events = [e for e in events if e["event_type"] == "back_billing_write_off_event"]
    if write_off_events or dd_barred:
        result["back_billing_write_off_gbp"] = sum(
            e["write_off_amount_gbp"] for e in write_off_events
        ) + dd_barred

    restatement_events = [e for e in events if e["event_type"] == "revenue_restatement_event"]
    if restatement_events:
        result["revenue_restated_gbp"] = sum(e["restated_gbp"] for e in restatement_events)
        result["revenue_restatement_count"] = len(restatement_events)

    msc_events = [e for e in events if e["event_type"] == "market_stabilisation_charge_event"]
    if msc_events:
        result["market_stabilisation_charge_gbp"] = -sum(e["amount_gbp"] for e in msc_events)

    if acq_events or fixed_events or cts_events or visit_events or msc_events:
        acq = result.get("acquisition_spend_gbp", 0.0)
        fixed = result.get("fixed_cost_gbp", 0.0)
        cts = result.get("cost_to_serve_gbp", 0.0)
        visits = result.get("read_visit_cost_gbp", 0.0)
        msc = result.get("market_stabilisation_charge_gbp", 0.0)
        result["operating_net_margin_gbp"] = net - acq - fixed - cts - visits - msc

    return result


def derive_cash_position(starting_treasury: float, events: list[dict[str, Any]]) -> float:
    """Ending cash = starting treasury + sum of all event amounts."""
    return starting_treasury + sum(e["amount_gbp"] for e in events)


def ledger_summary(events: list[dict[str, Any]]) -> dict[str, Any]:
    """High-level summary for the report section."""
    by_type: dict[str, int] = {}
    for e in events:
        by_type[e["event_type"]] = by_type.get(e["event_type"], 0) + 1
    pnl = derive_pnl(events)
    return {
        "event_count": len(events),
        "by_type": by_type,
        "pnl": pnl,
    }


def build_payment_behaviour_map(payment_behaviour: Any) -> dict[str, Any]:
    """Extract per-customer credit-risk and provision data for reporting.

    Returns a dict keyed by customer_id with credit_risk segment.
    Used by the annual report's Transaction Log section.
    """
    return {
        cid: seg
        for cid, seg in payment_behaviour.CREDIT_RISK_BY_CUSTOMER.items()
    }

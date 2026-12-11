"""Non/partial-payment physics — one engine, segment-parameterised. M2 (D5).

Sits on top of company/billing/account_ledger.py (the model-agnostic event
stream) and drives the collections lifecycle identically for both accounting
models:

  1. AGEING — 30 / 60 / 90+ day buckets over undisputed outstanding. Balance-based
     accounts age their rolling arrears from the oldest unpaid bill; open-item
     accounts age each undisputed open invoice by its own due date. Disputed
     invoices are EXCLUDED from ageing while held (they don't dun, don't accrue
     statutory interest) — the same rule the I&C dispute register already encodes.
  2. DUNNING — segment-specific step sequences (a resi path bounded by Ofgem SLC
     27 ability-to-pay duties; a B2B path that escalates to commercial recovery).
  3. STATUTORY LATE-PAYMENT INTEREST — B2B ONLY, under the Late Payment of
     Commercial Debts (Interest) Act 1998: 8 percentage points above the Bank of
     England base rate, plus fixed compensation (£40/£70/£100 by debt size).
     Residential debt accrues NO statutory interest. The s.5A fixed sum is a
     ONE-OFF per qualifying debt, NOT charged again per accrual period — recurring
     interest accrual passes include_fixed_compensation=False after the first
     accrual (guarded by assert_fixed_compensation_once). Anchors:
     docs/market_research/account_hierarchy_payment_allocation.md.
  4. WRITE-OFFS — dated, reasoned, P&L-visible ledger events (WRITE_OFF_CREDIT),
     never a silent status flip.

Epistemic wall: arrears, dunning steps, statutory interest and write-offs are all
the supplier's own operational actions and published statute. No sim internals.

NAMED SIMPLIFICATION (R10 — deliberate L2 gap, to close at the seam-crossing atom):
  (4) The resi/micro-SME dunning path ENCODES the Ofgem SLC 27 ability-to-pay
      shape (a repayment-plan offer before any enforcement), but the SLC 27 duty
      is NOT live-verified against a real customer vulnerability/ability-to-pay
      signal — there is no live recall of an SLC-27 hold here. The step sequence
      is the correct shape; the per-customer verification is future wiring.
  (5) A DEBT RESPITE MORATORIUM HOLDS THE WHOLE ACCOUNT. SI 2020/1311 forbids any
      step to collect a moratorium debt -- reg 7(7)(a) makes "a step to collect"
      itself enforcement action and reg 11(1) forbids contact "to demand payment"
      -- so `select_dunning_step` cannot run without being told whether the
      account is in one, and while it is, every step is held, the trigger-0
      reminder included. The hold is ACCOUNT-level, which over-protects: energy
      used DURING the moratorium is an ongoing liability (reg 2(1)), not
      moratorium debt (reg 6), and the law lets a supplier pursue it. Separating
      the two needs the debt as it stood at the application date, which no
      notification reaching this company carries yet. The law is read from
      `docs/domain_artefact_library/regulatory/debt_respite_breathing_space_moratorium.json`.
"""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass
from enum import Enum
from typing import Callable, Dict, List, Optional, Sequence

from company.billing.account_ledger import (
    AccountLedger,
    LedgerBook,
    LedgerEvent,
    LedgerEventType,
)
from company.crm.account_hierarchy import Segment

# ---------------------------------------------------------------------------
# 1. Ageing
# ---------------------------------------------------------------------------

AGE_BUCKETS = ("current", "30-60", "60-90", "90+")


def age_bucket(days_overdue: int) -> str:
    """30 / 60 / 90+ day ageing. days_overdue is days PAST the due date, and it
    is SIGNED (atom D24): a bill not yet due reads NEGATIVE, and every negative
    day falls in "current" exactly as day 0 does. The bucketing is unchanged by
    D24 -- no published bucket moved -- but the DOMAIN is now the whole integer
    line, which is why `assert_age_buckets_partition` probes below zero."""
    if days_overdue >= 90:
        return "90+"
    if days_overdue >= 60:
        return "60-90"
    if days_overdue >= 30:
        return "30-60"
    return "current"


@dataclass(frozen=True)
class AgedItem:
    reference: str          # invoice_ref (open-item) or account_id (balance-based)
    outstanding_gbp: float
    due_date: dt.date
    # SIGNED days past the due date (atom D24, 2026-08-10): negative BEFORE the
    # bill falls due, 0 ON the due date, positive after. It was `max(0, days)`,
    # which made "issued today, due in a fortnight" and "due today" ONE reading
    # -- see `assert_overdue_clock_resolves_before_due` for the class and
    # `is_overdue` for the predicate callers should use instead of `> 0`.
    days_overdue: int
    disputed: bool = False

    @property
    def bucket(self) -> str:
        return age_bucket(self.days_overdue)

    @property
    def is_overdue(self) -> bool:
        """Past its due date. The due date itself is the last day to pay, so
        day 0 is NOT yet overdue -- the same convention the dunning path's
        trigger 0 ("reminder" on the due date) already encoded."""
        return self.days_overdue > 0


def age_open_items(
    ledger: AccountLedger,
    as_of: dt.date,
    payment_terms_days: int = 14,
    disputed_refs: Sequence[str] = (),
) -> List[AgedItem]:
    """Open-item ageing: one AgedItem per undisputed open invoice, aged from its
    due date (issue_date + payment_terms_days). Disputed invoices are returned
    with disputed=True but callers exclude them from ageing/dunning.

    THE CLOCK IS SIGNED (atom D24, 2026-08-10). It was `max(0, days)`. A floor
    at zero is not a smaller reading, it is a COLLAPSE: an invoice issued today
    and due in a fortnight published the same `days_overdue` as one due today,
    so nothing downstream could tell "not yet due" from "due now". Two live
    consequences, both measured before the change and both real:

      * `collections_snapshot` selected the dunning path's trigger-0 step from
        the moment a bill was ISSUED -- the company chased a residential
        customer for a bill it had given them 14 days to pay (an SLC-27-shaped
        misstep, and the sort of thing a real supplier is fined for);
      * `PaymentObservationConsumer.expected_collection_misses` compares this
        number against its reconciliation grace, so every company with a grace
        of zero or less fired on the issue date. A -5d detector and a -20d
        detector -- a fortnight apart in fact -- published ONE latency and ONE
        detection gap (`ORGAN_QUERY_GRID`, atom D23, which declared the floor
        as this organ's debt rather than its own grid's).

    Nothing at the SHIPPED parameters moves: a positive grace and a bucket
    scheme whose lowest band is "current" both read a negative day exactly as
    they read zero. What changes is that the organ can now be asked a question
    about the days BEFORE the due date and answer it (R12: the clock was
    repaired, no output was tuned).

    The floor that REMAINS is the company's own and is not this organ's to
    lift: nothing here exists before the invoice is issued, so no detector can
    be dated earlier however fast it reconciles."""
    alloc = ledger.allocate(disputed_refs=disputed_refs, as_of=as_of)
    items: List[AgedItem] = []
    for oi in alloc.open_items:
        if oi.is_settled:
            continue
        due = oi.issue_date + dt.timedelta(days=payment_terms_days)
        items.append(AgedItem(
            reference=oi.invoice_ref,
            outstanding_gbp=oi.outstanding_gbp,
            due_date=due,
            days_overdue=(as_of - due).days,
            disputed=oi.disputed,
        ))
    return items


def oldest_unpaid_bill_date(
    ledger: AccountLedger,
    as_of: dt.date,
) -> Optional[dt.date]:
    """FIFO appropriation for a balance-based (rolling) account: apply every credit
    (payments, write-offs, credit adjustments) against bill debits OLDEST-FIRST, and
    return the valid_time of the oldest bill NOT yet fully covered — the oldest bill
    the outstanding balance actually still owes. Returns None if every bill is
    covered (any residual balance is non-bill: interest/debit-adjustment).

    This is the FIFO a rolling balance IMPLIES: a payment reduces the oldest debt
    first, so once early bills are settled the arrears age from a LATER bill, not
    from the account's first-ever bill. Pure function of the event set (C-S2)."""
    unpaid = fifo_unpaid_bills(ledger, as_of)
    return unpaid[0][0] if unpaid else None  # None: every bill fully covered by credits


def fifo_unpaid_bills(
    ledger: AccountLedger,
    as_of: dt.date,
) -> List[tuple]:
    """`(bill date, unpaid GBP)` for every bill a rolling balance still owes, oldest first.

    THE SAME FIFO WALK `oldest_unpaid_bill_date` takes -- it now reads the first row of this --
    carried on past the first uncovered bill. A balance aged whole from its oldest bill puts last
    month's bill in the 90+ band beside the one that is really that old, and a provision rate
    keyed to age then charges the recent money at the old money's rate.
    """
    # The ledger's replay order is (valid_time, event_id), so its prefix to `as_of` is already
    # the bills in FIFO order and the credits in the order the sum below has always taken them.
    return _fifo_unpaid(ledger.events_through(as_of))


def _fifo_unpaid(events: Sequence[LedgerEvent]) -> List[tuple]:
    """`fifo_unpaid_bills` over an event list already in replay order."""
    bills = [e for e in events if e.event_type == LedgerEventType.BILL_DEBIT]
    # Total credit magnitude available to appropriate against bills, oldest-first.
    credit = round(sum(e.amount_gbp for e in events if not e.event_type.is_debit), 2)
    unpaid: List[tuple] = []
    for b in bills:
        if credit >= round(b.amount_gbp, 2) - 0.005:
            credit = round(credit - b.amount_gbp, 2)
            continue
        # this bill is only partially (or not) covered; the credit is spent from here on
        unpaid.append((b.valid_time, round(b.amount_gbp - credit, 2)))
        credit = 0.0
    return unpaid


def set_aside_oldest(unpaid: List[tuple], gbp: float) -> List[tuple]:
    """`fifo_unpaid_bills` rows with `gbp` taken off the oldest first. Debt moved onto a
    prepayment meter is the oldest arrears (it was the overdue balance on the day of the move), and
    the meter, not the credit ladder, recovers it (debt_and_collections.md, "Debt moved onto a
    prepayment meter", choice 1)."""
    left, out = round(gbp, 2), []
    for bill, owed in unpaid:
        if left >= owed - 0.005:
            left = round(left - owed, 2)
            continue
        out.append((bill, round(owed - left, 2)))
        left = 0.0
    return out


def age_balance(
    ledger: AccountLedger,
    as_of: dt.date,
    payment_terms_days: int = 14,
    set_aside_gbp: float = 0.0,
) -> Optional[AgedItem]:
    """Balance-based ageing: the whole positive rolling balance, aged from the
    OLDEST unpaid bill's due date (FIFO — payments reduce the oldest debt first,
    which is what a rolling balance implies). Returns None if not in arrears.

    HARDENED (D5 red-team): the anchor is the oldest bill still UNPAID under FIFO
    appropriation, NOT the account's oldest bill ever. Anchoring to the first-ever
    bill OVER-AGED a recent arrears whose earlier bills had been paid off (a £X
    balance from last month's bill was aged into 90+ and over-dunned — an SLC-27
    hazard for resi). If the residual balance owes no bill (all bills covered by
    credits; the balance is interest/adjustment), it ages from as_of (current).

    `set_aside_gbp` is debt a meter carries: it comes off the balance and off the oldest bills
    (`set_aside_oldest`), so what is left is aged from the oldest bill the meter does not carry."""
    bal = round(ledger.balance(as_of) - set_aside_gbp, 2)
    if bal <= 0.005:
        return None
    oldest = (oldest_unpaid_bill_date(ledger, as_of) if set_aside_gbp <= 0.005
              else next(iter(set_aside_oldest(fifo_unpaid_bills(ledger, as_of), set_aside_gbp)),
                        (None,))[0])
    if oldest is None:
        oldest = as_of  # residual is non-bill (interest/adjustment); not an aged bill
    due = oldest + dt.timedelta(days=payment_terms_days)
    return AgedItem(
        reference=ledger.account_id,
        outstanding_gbp=round(bal, 2),
        due_date=due,
        # SIGNED, the same clock as `age_open_items` (atom D24) -- a balance
        # whose oldest unpaid bill is not yet due is not "0 days overdue".
        days_overdue=(as_of - due).days,
        disputed=False,
    )


@dataclass(frozen=True)
class LevelSchedule:
    """What this company asked of a level direct debit account, from its own records only.

    `requests` are the level collections it submitted, `(collection date, GBP, invoice ref)`.
    `other_asks` are bills on the account no level collection paid for (a leg off DD, a final
    bill), `(due date, GBP asked)`. Both come from the company's own acts: it set the level amount
    and it issued the bills. Which collections came back is read off the ARUDD returns."""
    requests: tuple
    other_asks: tuple = ()
    #: Refs of bills that asked nothing (a scheme credit covered them, or the level amount was nothing).
    #: They are no evidence of how the leg pays (`_shows_how_it_pays`).
    nil_refs: frozenset = frozenset()


def _shows_how_it_pays(e: LedgerEvent, schedule: LevelSchedule) -> bool:
    """Whether bill `e` says anything about how its leg pays. A bill that asked nothing does not: no
    collection is presented for it, level or otherwise, and nothing ended the arrangement. The EBSS
    credit covered whole bills on level accounts that went on collecting level, which then read as
    leavers (6 accounts, 359 account-days on the 505df564e3 page ledger;
    payments_and_direct_debit_2026-10-25.md, "A month the level schedule asks nothing of is not a
    departure"). A GBP 0 bill is in `nil_refs` too: what
    it asked is its face (`PaymentObservationConsumer.level_schedule_of`)."""
    return e.invoice_ref not in schedule.nil_refs


def on_level_dd(ledger: AccountLedger, schedule: LevelSchedule, on: dt.date) -> bool:
    """Whether the account is still collected by a level direct debit on `on`: some supply leg's
    latest bill issued by `on` that asked something is one a level collection paid for. A leg is the
    bill reference before its first `::` (one leg when there is none). A bill that asked nothing
    leaves the leg as its previous bill read (`_shows_how_it_pays`).

    An account that has left level DD owes its bills again, the debit its scheme ran up included,
    so it is dunned on them, not on a schedule that stopped asking (SYN-2016-549 on 298149a1fc: 150
    of 151 journeys cured after leaving level read no shortfall while its failed bills stood
    unpaid). Per leg, because 61 accounts on that book mix a level leg with a non-level one."""
    level_refs = {ref for _d, _g, ref in schedule.requests}
    latest: Dict[str, LedgerEvent] = {}
    for e in ledger.events_through(on):
        if e.event_type != LedgerEventType.BILL_DEBIT or not _shows_how_it_pays(e, schedule):
            continue
        ref = e.invoice_ref or ""
        leg = ref.partition("::")[0] if "::" in ref else ""
        if leg not in latest or e.valid_time >= latest[leg].valid_time:
            latest[leg] = e
    if not latest:
        return any(d <= on for d, _g, _r in schedule.requests)
    return any(e.invoice_ref in level_refs for e in latest.values())


def level_shortfall(ledger: AccountLedger, schedule: LevelSchedule, as_of: dt.date
                    ) -> Optional[AgedItem]:
    """What a level DD account owes past its schedule on `as_of`, aged from the oldest request the
    cash has not met, or None.

    `max(0, min(requested to date - received to date, debit balance))`: Ofgem counts a DD customer
    in debt only "by defaulting on one or more payments", not one "with a debit at the end of a
    payment scheme" (letter of 20 Sep 2011, App. 2 para 2.8;
    `docs/market_research/payments_and_direct_debit_2026-10-25.md`, "What is owed"). A seasonal debit
    with every collection taken is therefore nothing overdue, and a shortfall in credit is nothing
    owed. Received is every payment on the account: a repayment of a returned collection meets it.

    A leg that has left level DD while another leg stays on it owes its scheme's debit on its own
    closing statement (`leg_statement_asks`), and that is asked here too. Without it the schedule
    read only the level leg's requests and the leaver's later bills: SYN-2016-536 was cured on 16 Feb
    2023 while its gas leg owed GBP 132.02, the GBP 112.14 statement included, because no ask held
    the gas scheme's debit and that day's on-receipt gas payment met the electricity schedule's
    missed requests."""
    # Every ask counts from its own day, as the cash paid that day does. Counted only after its due
    # date, a bill paid on that date was cash with nothing to meet but an older missed request: the
    # desk cured SYN-2016-536 on 16 Feb 2023, the day its gas leg paid a GBP 101.73 bill on time.
    asked = sorted([(d, gbp) for d, gbp, _ref in schedule.requests if d <= as_of]
                   + [(d, gbp) for d, gbp in schedule.other_asks if d <= as_of]
                   + [(d, gbp) for d, gbp in leg_statement_asks(ledger, schedule, as_of)
                      if d <= as_of])
    received = round(sum(e.amount_gbp for e in ledger.events_through(as_of)
                         if e.event_type == LedgerEventType.PAYMENT_CREDIT), 2)
    short = round(min(sum(g for _d, g in asked) - received, ledger.balance(as_of)), 2)
    if short <= 0.005:
        return None
    met = received
    due = as_of
    for d, gbp in asked:  # the cash meets the oldest request first
        if met + 0.005 < gbp:
            due = d
            break
        met -= gbp
    return AgedItem(reference=ledger.account_id, outstanding_gbp=short, due_date=due,
                    days_overdue=(as_of - due).days, disputed=False)


#: The term of the closing statement a household leaving level DD with a debit is sent. Cited: the
#: licence counts an unpaid charge against the customer 28 days after a written demand (ESSC
#: definitions, "Outstanding Charges"), and Budget Energy asks a leaver to clear the balance "within
#: four weeks". GAP 1 of `docs/market_research/payments_and_direct_debit_2026-10-25.md`, "Leaving
#: level direct debit with a debit": the range is 14 to 28 days, and the upper edge errs against our
#: thesis (F11), being the slower cash.
CLOSING_STATEMENT_TERM_DAYS = 28


def left_level_on(ledger: AccountLedger, schedule: LevelSchedule, as_of: dt.date
                  ) -> Optional[dt.date]:
    """The day this account last left level DD, on or before `as_of`, or None while it is still on it
    or never was. That is the first bill date on which `on_level_dd` reads False after reading True
    with a level-paid bill seen; a return to level clears it. One pass over the bills."""
    leaves = level_leave_dates(ledger, schedule, as_of)
    return leaves[-1] if leaves and leaves[-1] is not None else None


def level_leave_dates(ledger: AccountLedger, schedule: LevelSchedule, as_of: dt.date) -> List:
    """Every day on or before `as_of` this account left level DD, in order, with a trailing None if it
    is back on it. The desk opens a leaver's journey only on a closing statement's due date, so it
    needs each of them, not only the last."""
    level_refs = {ref for _d, _g, ref in schedule.requests}
    latest: Dict[str, LedgerEvent] = {}
    state = False
    leaves: List = []
    bills = [e for e in ledger.events_through(as_of) if e.event_type == LedgerEventType.BILL_DEBIT
             and _shows_how_it_pays(e, schedule)]
    for i, e in enumerate(bills):
        ref = e.invoice_ref or ""
        leg = ref.partition("::")[0] if "::" in ref else ""
        if leg not in latest or e.valid_time >= latest[leg].valid_time:
            latest[leg] = e
        if i + 1 < len(bills) and bills[i + 1].valid_time == e.valid_time:
            continue  # read the state once a day's bills are all in, as `on_level_dd` does
        now = any(b.invoice_ref in level_refs for b in latest.values())
        if state and not now:
            leaves.append(e.valid_time)
        elif now and not state and leaves:
            leaves.append(None)
        state = now
    return leaves


def _leg_of(ref: Optional[str]) -> str:
    """The supply leg of a bill reference: the part before its first `::`, or "" when there is none."""
    ref = ref or ""
    return ref.partition("::")[0] if "::" in ref else ""


#: The event id prefix of a credit bill's note (`background.live_payment_triad`: `credit:<leg>:<period>`).
#: The note carries no invoice reference, so its leg is read from the id this company gave it.
CREDIT_NOTE_EVENT_PREFIX = "credit:"


def _credit_note_leg(e: LedgerEvent) -> Optional[str]:
    if e.event_type != LedgerEventType.ADJUSTMENT_CREDIT or not e.event_id.startswith(
            CREDIT_NOTE_EVENT_PREFIX):
        return None
    return e.event_id[len(CREDIT_NOTE_EVENT_PREFIX):].rpartition(":")[0] or None


@dataclass(frozen=True)
class LegLeft:
    """One supply leg's last leaving of level DD (`leg_leave_dates`): the day it left, and the GBP its
    scheme left owing beyond what the schedule asked of it (0 when the scheme left it in credit)."""
    leg: str
    left: dt.date
    scheme_debit_gbp: float


def leg_leave_dates(ledger: AccountLedger, schedule: LevelSchedule, as_of: dt.date
                    ) -> Dict[str, LegLeft]:
    """Per supply leg that has left level DD by `as_of` and not come back: when, and its scheme debit.

    A leg leaves on the first bill, after one a level collection paid, that is not level-paid; a bill
    that asked nothing leaves it as it was (`_shows_how_it_pays`), as `on_level_dd` reads the account.
    The scheme debit is what the leg's bills from its last joining to its leaving charged, less its
    own credit notes over the same span and less what its level collections asked for those bills.
    The returned or unpaid part of those requests is not in it: the schedule already asks them
    (`level_shortfall`). So the requests' shortfall plus this is the leg's whole debit, counted once."""
    level_refs = {ref for _d, _g, ref in schedule.requests}
    requested: Dict[str, float] = {}
    for _d, gbp, ref in schedule.requests:
        requested[ref] = round(requested.get(ref, 0.0) + gbp, 2)
    events = ledger.events_through(as_of)
    bills: Dict[str, List[LedgerEvent]] = {}
    for e in events:
        if e.event_type == LedgerEventType.BILL_DEBIT:
            bills.setdefault(_leg_of(e.invoice_ref), []).append(e)
    notes: Dict[str, List[LedgerEvent]] = {}
    for e in events:
        leg = _credit_note_leg(e)
        if leg is not None:
            notes.setdefault(leg, []).append(e)
    out: Dict[str, LegLeft] = {}
    for leg, legs_bills in bills.items():
        state, joined, left = False, None, None
        for e in legs_bills:
            if not _shows_how_it_pays(e, schedule):
                continue
            now = e.invoice_ref in level_refs
            if now and not state:
                joined, left = e.valid_time, None
            elif state and not now:
                left = e.valid_time
            state = now
        if left is None or joined is None:
            continue
        era = [e for e in legs_bills if joined <= e.valid_time < left]
        charged = sum(e.amount_gbp for e in era if e.invoice_ref in level_refs
                      or e.invoice_ref in schedule.nil_refs)
        asked = sum(requested.get(e.invoice_ref, 0.0) for e in era)
        credited = sum(n.amount_gbp for n in notes.get(leg, []) if joined <= n.valid_time < left)
        out[leg] = LegLeft(leg=leg, left=left,
                           scheme_debit_gbp=max(0.0, round(charged - credited - asked, 2)))
    return out


def leg_statement_asks(ledger: AccountLedger, schedule: LevelSchedule, as_of: dt.date
                       ) -> List[tuple]:
    """`(due date, GBP)` of the closing statement of every leg that left level DD in debit while
    another leg stayed on it, due `CLOSING_STATEMENT_TERM_DAYS` after the leg's own leaving.

    The account-wide statement (`left_level_asks`) is sent only once the account's last level leg
    leaves, so until then nothing asked a leaver's scheme debit. Each leg demands its own debit when
    it leaves (payments_and_direct_debit_2026-10-25.md, "The debit a leaver owes is its leg's").
    `level_shortfall` is read only while the account is on level DD, and on the day it leaves (the
    `missed` carve in `left_level_asks`), when the last leg's statement is not yet due, so no leg is
    asked here and on the account statement at once. Excluding the last leg instead would drop a left
    leg's debit from an account that left whole and came back to level DD."""
    asks = []
    for one in leg_leave_dates(ledger, schedule, as_of).values():
        if one.scheme_debit_gbp > 0.005:
            asks.append((one.left + dt.timedelta(days=CLOSING_STATEMENT_TERM_DAYS),
                         one.scheme_debit_gbp))
    return sorted(asks)


def observed_cash_event_id(correlation_id: str) -> str:
    """The ledger event id of cash this company observed for crossing `correlation_id`
    (`PaymentObservationConsumer._post_cash`)."""
    return f"payobs:{correlation_id}"


def cash_leg(e: LedgerEvent) -> Optional[str]:
    """The supply leg a credit was paid to, or None where it names none. A crossing's reference starts
    with the leg, as a bill's does (`on_level_dd`): a direct debit's is the invoice it collects, and a
    push payment's is the leg's own account reference, invoice-ambiguous by design but not
    leg-ambiguous. A credit bill's note names the leg it was issued on (`_credit_note_leg`), as the
    triad's own leg balance already reads it. Pooled, SYN-2016-107's gas credit of GBP 31.70 met the
    electricity scheme debit, which then fell due with the gas final bill on 15 Oct 2018 rather than
    on its closing statement on 4 Nov, and the desk opened a journey on 16 Oct (cb93f7760c,
    INV_OVERDUE_WITHIN_BALANCE). A plan instalment or a write-off names no leg."""
    note_leg = _credit_note_leg(e)
    if note_leg is not None:
        return note_leg
    ref = e.remittance[0] if e.remittance else ""
    if not ref and e.event_type == LedgerEventType.PAYMENT_CREDIT and e.event_id.startswith(
            observed_cash_event_id("")):
        ref = e.event_id[len(observed_cash_event_id("")):]
    return (ref.partition("::")[0] or None) if "::" in ref else None


@dataclass(frozen=True)
class LeftLevel:
    """What an account that has left level DD owes and from when (`left_level_asks`).

    `asks` are `(due date, GBP)` in due order: what the bills issued before `left` still owed on that
    day once its cash had met them oldest bill first (`_fifo_unpaid`), with a level-paid remainder
    owed from the missed instalment's date up to the shortfall and from the closing statement's due
    date beyond it; then every bill issued from `left` on, at its own due date. Cash after `left`
    meets the earliest due first, with `carried_credit` (a credit standing on the day of leaving)."""
    left: dt.date
    asks: tuple
    carried_credit: float = 0.0


def left_level_asks(ledger: AccountLedger, schedule: LevelSchedule, as_of: dt.date,
                    payment_terms_days: int = 14,
                    dunned_at: Optional[Callable[[dt.date], bool]] = None) -> Optional[LeftLevel]:
    """What an account that has left level DD was asked, or None for one still on it or never on it.

    The debit the scheme leaves is demanded once, on a closing statement issued the day the account
    left, due `CLOSING_STATEMENT_TERM_DAYS` later. It replaces the level-paid bills as the demand, so
    they are not aged from their own due dates: no one asked for them as debts (Ofgem 2011 App. 2
    para 2.8). Where a journey was already open over a missed instalment on the day of leaving
    (`dunned_at(left)`), that shortfall stays owed from the request it missed (`level_shortfall`):
    leaving does not cure a case being dunned. A shortfall no journey held -- the household was in
    credit on the day its collection came back -- was never pursued, so it goes on the statement with
    the rest: dated from the request, SYN-2016-217's first contact on the 9d7dcfc19c book came 130 days
    overdue, on the prepayment rung. Every other bill is an on-receipt bill, owed from its own due date.

    Cash taken up to the day of leaving meets its own supply leg's bills first, oldest first, then
    what cash names no leg, with any leg's surplus, meets what is left, oldest first (`cash_leg`). One
    account-wide pool put a leg's scheme debit on the other leg's paid bills, which then aged from
    their own due dates: on the 78f82e4242 book SYN-2016-007 was dunned GBP 9.20 the day after paying
    it, and SYN-2016-496 GBP 45.48 from electricity bills its standing credit had paid. Cash after
    leaving pays the earliest due first, so a household that pays its first on-receipt bill on time is
    not read as having missed it because the payment went to the statement not yet due."""
    left = left_level_on(ledger, schedule, as_of)
    if left is None:
        return None
    level_refs = {ref for _d, _g, ref in schedule.requests}
    terms = dt.timedelta(days=payment_terms_days)
    events = ledger.events_through(as_of)
    before = [e for e in events if e.event_type == LedgerEventType.BILL_DEBIT and e.valid_time < left]
    own: Dict[Optional[str], float] = {}
    for e in events:
        if not e.event_type.is_debit and e.valid_time <= left:
            leg = cash_leg(e)
            own[leg] = round(own.get(leg, 0.0) + e.amount_gbp, 2)
    owed_after_own: List[tuple] = []
    for e in before:
        ref = e.invoice_ref or ""
        leg = ref.partition("::")[0] if "::" in ref else ""
        gbp, have = round(e.amount_gbp, 2), (own.get(leg, 0.0) if leg else 0.0)
        take = min(have, gbp)
        if leg:
            own[leg] = round(have - take, 2)
        owed_after_own.append((e, round(gbp - take, 2)))
    credit = round(sum(own.values()), 2)
    missed = (level_shortfall(ledger, schedule, left)
              if dunned_at is not None and dunned_at(left) else None)
    missed_left = round(missed.outstanding_gbp, 2) if missed is not None else 0.0
    statement_due = left + dt.timedelta(days=CLOSING_STATEMENT_TERM_DAYS)
    # Each leg's remainder is due on its own statement: a leg that left before the account did was
    # demanded from its own leaving (SYN-2016-345's electricity leg on 24 Jan 2018, not 15 Feb).
    leg_due = {leg: one.left + dt.timedelta(days=CLOSING_STATEMENT_TERM_DAYS)
               for leg, one in leg_leave_dates(ledger, schedule, left).items()}
    asks: List[tuple] = []
    for e, gbp in owed_after_own:
        if gbp <= 0.005:
            continue
        if credit >= gbp - 0.005:
            credit = round(credit - gbp, 2)
            continue
        owed, credit = round(gbp - credit, 2), 0.0
        if e.invoice_ref not in level_refs:
            asks.append((e.valid_time + terms, owed))
            continue
        carve = round(min(owed, missed_left), 2)
        if carve > 0.005:
            asks.append((missed.due_date, carve))
            missed_left = round(missed_left - carve, 2)
        if owed - carve > 0.005:
            asks.append((min(leg_due.get(_leg_of(e.invoice_ref), statement_due), statement_due),
                         round(owed - carve, 2)))
    asks += [(e.valid_time + terms, round(e.amount_gbp, 2)) for e in events
             if e.event_type == LedgerEventType.BILL_DEBIT and e.valid_time >= left]
    return LeftLevel(left=left, asks=tuple(sorted(asks, key=lambda a: a[0])), carried_credit=credit)


def unpaid_asks(ledger: AccountLedger, left: LeftLevel, as_of: dt.date) -> List[tuple]:
    """`(due date, unpaid GBP)` for what an account that left level DD still owes on `as_of`: the
    cash after leaving, with any credit carried, meets `left.asks` earliest due first."""
    credit = round(left.carried_credit + sum(
        e.amount_gbp for e in ledger.events_through(as_of)
        if not e.event_type.is_debit and e.valid_time > left.left), 2)
    unpaid: List[tuple] = []
    for due, gbp in left.asks:
        if credit >= gbp - 0.005:
            credit = round(credit - gbp, 2)
            continue
        unpaid.append((due, round(gbp - credit, 2)))
        credit = 0.0
    return unpaid


def age_left_level(ledger: AccountLedger, left: LeftLevel, as_of: dt.date) -> List[AgedItem]:
    """`age_balance` for an account that has left level DD, in two items: what is past its due date,
    aged from the earliest such date, and the rest of a positive balance, current. One item aged
    whole would print a closing statement not yet due as overdue beside a missed on-receipt bill."""
    bal = round(ledger.balance(as_of), 2)
    if bal <= 0.005:
        return []
    unpaid = unpaid_asks(ledger, left, as_of)
    past = [(d, g) for d, g in unpaid if d < as_of]
    past_gbp = round(min(sum(g for _d, g in past), bal), 2)
    items = []
    if past_gbp > 0.005:
        due = min(d for d, _g in past)
        items.append(AgedItem(reference=ledger.account_id, outstanding_gbp=past_gbp, due_date=due,
                              days_overdue=(as_of - due).days, disputed=False))
    if bal - past_gbp > 0.005:
        due = min((d for d, _g in unpaid if d >= as_of), default=as_of)
        items.append(AgedItem(reference=ledger.account_id, outstanding_gbp=round(bal - past_gbp, 2),
                              due_date=due, days_overdue=(as_of - due).days, disputed=False))
    return items


def ageing_buckets(items: Sequence[AgedItem]) -> Dict[str, Dict[str, float]]:
    """Aggregate AgedItems into 30/60/90+ buckets, EXCLUDING disputed items."""
    buckets: Dict[str, Dict[str, float]] = {
        b: {"count": 0, "amount_gbp": 0.0} for b in AGE_BUCKETS
    }
    for it in items:
        if it.disputed:
            continue
        b = buckets[it.bucket]
        b["count"] += 1
        b["amount_gbp"] = round(b["amount_gbp"] + it.outstanding_gbp, 2)
    return buckets


# ---------------------------------------------------------------------------
# 2. Dunning (segment-parameterised)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class DunningStep:
    trigger_days_overdue: int
    action: str
    channel: str


#: The residential first reminder, in days past the due date: the LOWER bound of the row
#: "Overdue / first reminder | T+7-14d post-due" in docs/market_research/company_debt_management.md
#: section 1 (sources there: Ofgem debt/arrears indicators, Citizens Advice, Watt-Logic; SLC 27).
#: It was 0, and a day-0 trigger dunned ordinary late payment: a household paying four days late
#: was reminded the day after its due date. DOMESTIC ONLY -- that table describes domestic supply
#: under SLC 27, and nothing in the tree gives a micro-business first-reminder day, so MICRO_SME
#: keeps its day-0 trigger as an unestablished value rather than borrowing the domestic one.
RESIDENTIAL_FIRST_REMINDER_THRESHOLD_DAYS = 7

# Resi/micro-SME: Ofgem SLC 27 (ability-to-pay) shapes the path — reminder,
# then a proactive contact / repayment-plan offer BEFORE any enforcement, and no
# statutory interest. B2B: commercial recovery, faster, interest-bearing.
#
# THE REST OF THE RESIDENTIAL LADDER, READ AGAINST THE SAME TABLE (2026-10-04); none of it is
# contradicted, so none of it moved. `reminder_2` (14) has no row. The plan offer (28) precedes
# every enforcement step, as SLC 27.8 orders. `final_notice` (56) is at least 28 days after any
# written demand the ladder could have sent by day 28 (the table's "demand + 28d"). The agency /
# prepayment step (90) is past final notice + 7 and inside "External DCA referral ~60-90 days".
# The table's "Formal written demand ~T+3-4 weeks" names a step this ladder has no action for: it
# is recorded here, not invented as a new rung.
_DUNNING_PATHS: Dict[Segment, List[DunningStep]] = {
    Segment.RESIDENTIAL: [
        DunningStep(RESIDENTIAL_FIRST_REMINDER_THRESHOLD_DAYS, "reminder", "email/sms"),
        DunningStep(14, "reminder_2", "letter"),
        DunningStep(28, "repayment_plan_offer", "phone/letter"),   # SLC 27 ability-to-pay
        DunningStep(56, "final_notice", "letter"),
        DunningStep(90, "prepayment_or_debt_agency", "field/agency"),
    ],
    Segment.MICRO_SME: [
        DunningStep(0, "reminder", "email"),
        DunningStep(14, "reminder_2", "email/phone"),
        DunningStep(28, "repayment_plan_offer", "phone"),
        DunningStep(56, "final_notice", "letter"),
        DunningStep(75, "disconnection_warning_or_agency", "letter/agency"),
    ],
    Segment.SME: [
        DunningStep(0, "reminder", "email"),
        DunningStep(7, "statement_of_account", "email"),
        DunningStep(30, "interest_notice", "letter"),               # LPCDA notice
        DunningStep(45, "final_demand", "letter"),
        DunningStep(60, "debt_recovery", "agency/legal"),
    ],
    Segment.IC: [
        DunningStep(0, "reminder", "email/account_manager"),
        DunningStep(7, "interest_notice", "letter"),                # LPCDA notice
        DunningStep(21, "final_demand", "letter/legal"),
        DunningStep(35, "commercial_recovery", "legal"),
    ],
}


#: What `select_dunning_step` returns for an overdue account inside a Debt Respite moratorium.
#: A STEP, not `None`, on purpose: `None` already means "nothing is overdue enough to dun", and a
#: held account owes money -- the two must not read as one (the same sentinel collision D24 lifted
#: out of the overdue clock).
MORATORIUM_HOLD = DunningStep(0, "moratorium_hold", "none")


def _rung_day(segment: Segment, action: str) -> int:
    return next(st.trigger_days_overdue for st in _DUNNING_PATHS[segment] if st.action == action)


#: THE NOTICES THE BILLING LEDGER RECORDS AGAINST A MISSED BILL: which letter, sent how many days
#: past the due date, worded how. Moved here from `simulation/arrears_engine.arrears_stages`
#: (2026-10-12, director: "the DD review and dunning moved out of world files"): when to remind a
#: customer is the supplier's dunning decision, and the world was taking it. The domestic days are
#: the desk's own rungs, read off `_DUNNING_PATHS` (2026-10-24): the ledger offered its plan at day 21
#: and the desk at 28, two ladders for one act, and the desk's reasoned day won.
#: `docs/market_research/company_debt_management.md`, "One ladder for one act". `domestic` is every
#: non-I&C bill; `commercial` the I&C one, whose dispute notice is no desk rung (GAP B1 there).
LEDGER_NOTICES = {
    "domestic": (
        ("FIRST_NOTICE", _rung_day(Segment.RESIDENTIAL, "reminder"),
         "First overdue notice -- GBP%.2f outstanding"),
        ("SECOND_NOTICE", _rung_day(Segment.RESIDENTIAL, "repayment_plan_offer"),
         "Second notice -- payment plan offered"),
    ),
    "commercial": (
        ("DISPUTE_NOTICE", 14, "Dispute notice raised -- escalated to accounts receivable"),
    ),
}

#: Days past the due date at which the ledger dates a write-off when the run's balance rule gave no
#: date (`final_bill_outcome`'s callers). Moved with the notices, for the same reason: when to stop
#: chasing is the supplier's call. Unsourced, as it was in the world: C4 records that no published
#: source gives an industry clock from due date to write-off.
LEDGER_WRITE_OFF_FALLBACK_DAYS = {"domestic": 90, "commercial": 60}


def ledger_notices(due_date: dt.date, owed: float, *, commercial: bool = False) -> List[dict]:
    """The ledger's notice stages for a bill missed on `due_date` with `owed` outstanding."""
    out = []
    for stage, days, wording in LEDGER_NOTICES["commercial" if commercial else "domestic"]:
        out.append({"stage": stage, "date": (due_date + dt.timedelta(days=days)).isoformat(),
                    "note": wording % owed if "%" in wording else wording})
    return out


def ledger_notice_wording(stage: str) -> Optional[str]:
    """The wording template of ledger notice `stage`, or None if the ledger sends no such notice."""
    for notices in LEDGER_NOTICES.values():
        for name, _days, wording in notices:
            if name == stage:
                return wording
    return None


def ledger_write_off_fallback(due_date: dt.date, *, commercial: bool = False) -> dt.date:
    """The write-off date the ledger uses when no balance rule dated one."""
    return due_date + dt.timedelta(days=LEDGER_WRITE_OFF_FALLBACK_DAYS[
        "commercial" if commercial else "domestic"])


def dunning_path(segment: Segment) -> List[DunningStep]:
    return list(_DUNNING_PATHS[segment])


def current_dunning_step(segment: Segment, days_overdue: int) -> Optional[DunningStep]:
    """The furthest dunning step whose trigger has been reached. None if not yet
    overdue enough to dun.

    HARDENED: selects the reached step with the LARGEST trigger rather than
    breaking on the first unreached one — so a mis-ordered path can never SILENTLY
    skip a step (the old early-break assumed the path was sorted ascending, a
    fail-silent dependence on data order). `assert_dunning_path_valid` still guards
    the data shape, but the selection itself is now order-independent."""
    reached = [s for s in _DUNNING_PATHS[segment] if days_overdue >= s.trigger_days_overdue]
    if not reached:
        return None
    return max(reached, key=lambda s: s.trigger_days_overdue)


# ---------------------------------------------------------------------------
# R15 CONTROLS for the collections physics.
#
# Each is INDEPENDENT of the thing it checks (it re-derives or externally probes,
# never re-reads the same computed value) and FAIL-CLOSED (an empty/missing/
# malformed input RAISES, it does not pass on absence). See CONTROLS_THAT_CANNOT
# _FAIL.md (R15). The ageing/dunning/interest/write-off invariants were previously
# only implicit; these make them able to fire on their own named defect.
# ---------------------------------------------------------------------------

_AGE_SEVERITY = {b: i for i, b in enumerate(AGE_BUCKETS)}


class AgeingPartitionError(Exception):
    """Raised when the 30/60/90+ ageing scheme fails to PARTITION days-overdue
    (a gap, an overlap, an out-of-set bucket) or when bucket aggregation loses
    money relative to the underlying items."""


class OverdueClockFloorError(Exception):
    """Raised when the organ's overdue clock FLOORS -- when two `as_of` dates a
    day apart publish one `days_overdue`, so two companies whose collections
    differ by a day are one reading (atom D24)."""


class DunningWithoutAnItemError(Exception):
    """Raised when a dunning step is selected with no overdue item behind it --
    the sentinel-zero shape, where "nothing here" and "due today" are both 0 and
    the trigger-0 step fires on an account that owes nothing yet (atom D24)."""


class DunningThroughAMoratoriumError(Exception):
    """Raised when the dunning selector can collect from an account inside a Debt Respite
    moratorium (SI 2020/1311 reg 7), OR cannot select a collection step at all -- a selector that
    holds everything passes the first check vacuously (atom C33)."""


class DunningPathError(Exception):
    """Raised when a segment's dunning path is empty or its triggers are not
    strictly ascending (which would make step selection order-dependent)."""


class StatutoryInterestScopeError(Exception):
    """Raised when non-zero statutory interest is attributed to a NON-business
    (B2C) account — LPCDA 1998 is B2B only."""


class DunningScopeError(Exception):
    """Raised when a B2C (non-business) segment's dunning path ADVERTISES a
    statutory late-payment-interest action — LPCDA 1998 is B2B only, and serving a
    domestic customer an interest notice is a compliance misstatement even when no
    interest £ is charged (the money side is separately guarded by
    assert_interest_is_b2b_only)."""


class WriteOffAuditError(Exception):
    """Raised when a write-off is not a dated, reasoned, P&L-visible credit
    event (a silent status flip)."""


def assert_age_buckets_partition(
    bucket_fn=age_bucket, max_days: int = 400, min_days: int = -400,
) -> None:
    """R15 CONTROL — the ageing buckets must PARTITION days-overdue: every day maps
    to exactly one bucket in AGE_BUCKETS (exhaustive + in-set), and severity is
    monotonic non-decreasing as days rise (no overlap / no regression).

    Independent: it PROBES the bucket function across the whole domain rather than
    trusting its boundaries. Fail-closed: an out-of-set or non-monotonic result
    RAISES. Mutation defect this fires on: a bucket function with a gap (a day in
    no bucket) or an overlap (severity going backwards).

    THE DOMAIN NOW STARTS BELOW ZERO (atom D24, R10 — the class, not the
    instance). Until the clock was signed this control could only ever be handed
    non-negative days, so a bucket function that fell off the end of the world on
    a not-yet-due invoice (a `KeyError`, an out-of-set label, a severity that
    regressed below zero) was unreachable BY CONSTRUCTION rather than by proof.
    The clamp was the only thing holding that domain shut; lifting it without
    widening this probe would have moved an untested region into production."""
    last_sev = -1
    for d in range(min_days, max_days + 1):
        b = bucket_fn(d)
        if b not in _AGE_SEVERITY:
            raise AgeingPartitionError(f"day {d} → out-of-set bucket {b!r} (gap)")
        sev = _AGE_SEVERITY[b]
        if sev < last_sev:
            raise AgeingPartitionError(
                f"day {d} → bucket {b!r} regresses severity (overlap/non-monotonic)"
            )
        last_sev = sev


def assert_ageing_conserves_value(items, aggregator=ageing_buckets) -> None:
    """R15 CONTROL — aggregating AgedItems into buckets must CONSERVE the undisputed
    outstanding value and item count (no drop, no double-count).

    Independent: the control sums the items directly and compares against whatever
    `aggregator` produces — so a faulty aggregator (dropping an item, mis-handling
    the disputed exclusion, double-counting) makes the two totals disagree and this
    RAISES. Fail-closed on mismatch. Mutation defect: an aggregator that loses or
    duplicates an item's amount."""
    direct_total = round(sum(it.outstanding_gbp for it in items if not it.disputed), 2)
    direct_count = sum(1 for it in items if not it.disputed)
    buckets = aggregator(items)
    agg_total = round(sum(v["amount_gbp"] for v in buckets.values()), 2)
    agg_count = sum(v["count"] for v in buckets.values())
    if abs(direct_total - agg_total) > 0.005:
        raise AgeingPartitionError(
            f"ageing value not conserved: items {direct_total} != buckets {agg_total}"
        )
    if direct_count != agg_count:
        raise AgeingPartitionError(
            f"ageing count not conserved: items {direct_count} != buckets {agg_count}"
        )


_CLOCK_PROBE_ISSUE_DATE = dt.date(2024, 1, 1)   # fixed: the probe is deterministic (C-S2)


def assert_overdue_clock_resolves_before_due(
    clock=age_open_items, payment_terms_days: int = 14, span_days: int = 3,
) -> None:
    """R15 CONTROL — the organ's overdue clock must RESOLVE ONE DAY EVERYWHERE in
    its domain: a day of elapsed time moves `days_overdue` by exactly one day on
    the days BEFORE the bill falls due as much as on the days after (atom D24).

    THE DEFECT IT FIRES ON, which shipped: `days_overdue=max(0, days)`. Under a
    floor the pre-due deltas are all ZERO, so every `as_of` from the issue date to
    the due date publishes one number and no consumer can tell a bill issued today
    from a bill due today. That collapse reached the dunning selector (the
    trigger-0 step fired from the ISSUE date) and `expected_collection_misses`
    (every grace <= 0 fired from the issue date, so detectors a fortnight apart
    published one latency and one detection gap).

    INDEPENDENT, and this is the whole reason the control is shaped as a
    DIFFERENCE: it never re-derives `due = issue + terms` or the day count -- a
    harness copy of the organ's arithmetic is R15's TAUTOLOGY pattern and could
    not fail if the organ's rule changed. It asserts the reading against ELAPSED
    CALENDAR TIME, which it holds independently, so it fires on any floor, cap,
    rounding or quantisation the clock might grow, not just on this `max(0, …)`.

    FAIL-CLOSED: a probe that yields no aged item, or a domain with fewer than two
    pre-due sample points (which would make the pre-due claim vacuous), RAISES --
    an unrunnable check is a FAILED check, never a pass.

    WHAT IT DOES NOT ASSERT, because the company genuinely cannot: anything before
    the invoice EXISTS. The probe starts at the issue date, and no organ can be
    dated earlier however fast it reconciles -- that floor is a bound on the
    company's knowledge, not a defect in its clock."""
    issue = _CLOCK_PROBE_ISSUE_DATE
    due = issue + dt.timedelta(days=payment_terms_days)
    ledger = AccountLedger("__clock_probe__")
    ledger.post(LedgerEvent(
        "__clock_probe_bill__", "__clock_probe__", LedgerEventType.BILL_DEBIT,
        100.0, issue, dt.datetime(2024, 1, 1, 0, 0, 0), invoice_ref="__PROBE__",
    ))
    sweep = [issue + dt.timedelta(days=i)
             for i in range(payment_terms_days + span_days + 1)]
    readings: List[int] = []
    for as_of in sweep:
        items = [it for it in clock(ledger, as_of, payment_terms_days) if not it.disputed]
        if len(items) != 1:
            raise OverdueClockFloorError(
                f"overdue-clock probe yielded {len(items)} open items at {as_of} "
                "-- the probe cannot evidence a floor either way (fail-closed)"
            )
        readings.append(items[0].days_overdue)
    pre_due = [i for i, as_of in enumerate(sweep) if as_of < due]
    if len(pre_due) < 2:
        raise OverdueClockFloorError(
            f"overdue-clock probe has {len(pre_due)} sample point(s) before the "
            "due date -- the pre-due claim would be vacuous (fail-closed)"
        )
    for (a, b), as_of in zip(zip(readings, readings[1:]), sweep):
        if b - a != 1:
            raise OverdueClockFloorError(
                f"the overdue clock does not resolve a day at {as_of}: one day of "
                f"elapsed time moved it {a} -> {b}. Two companies whose "
                "collections differ by a day are ONE reading here"
            )


def select_dunning_step(
    items: Sequence[AgedItem], segment: Segment, *, moratorium_active: bool,
) -> tuple:
    """The dunning selection, as ONE function of the aged items rather than an
    expression inside `collections_snapshot` -- so it can be PROBED by a control
    (atom D24). Returns `(max_days_overdue, step)`, both None when no undisputed
    item is present.

    `moratorium_active` IS REQUIRED AND HAS NO DEFAULT (atom C33). Whether the account is inside
    a Debt Respite moratorium is the one fact that turns every step into an offence, so a caller
    that has not asked the register cannot get a step out of this function. While one is active an
    overdue account gets `MORATORIUM_HOLD` -- see NAMED SIMPLIFICATION (5).

    NONE, NOT ZERO, when there is nothing to dun. `max(..., default=0)` made
    "this account has no open items" indistinguishable from "an item falls due
    today", and the trigger-0 step then fired on an account that owed nothing --
    the same sentinel collision D24 lifted out of the clock itself, one layer up.
    """
    undisputed = [it for it in items if not it.disputed]
    if not undisputed:
        return None, None
    max_overdue = max(it.days_overdue for it in undisputed)
    step = current_dunning_step(segment, max_overdue)
    if step is not None and moratorium_active:
        return max_overdue, MORATORIUM_HOLD
    return max_overdue, step


def assert_no_dunning_through_a_moratorium(
    selector=select_dunning_step, segment: Segment = Segment.RESIDENTIAL,
) -> None:
    """R15 CONTROL -- no collection step is selected for an account inside a moratorium, over the
    WHOLE partition and reachability first (atom C33):

      1. outside a moratorium, an item past every trigger CAN select a real collection step --
         else a selector that holds everything would pass leg 2 vacuously;
      2. inside one, an item at EVERY trigger of the path selects `MORATORIUM_HOLD` -- the
         trigger-0 reminder too, because reg 7(7)(a) forbids "a step to collect", not only the
         enforcement end of the ladder;
      3. inside one, an account owing nothing is still "nothing to dun" (None), never a hold.
    """
    due = _CLOCK_PROBE_ISSUE_DATE + dt.timedelta(days=14)

    def _items(days: int) -> list:
        return [AgedItem("__PROBE__", 100.0, due, days, False)]

    path = _DUNNING_PATHS[segment]
    deepest = max(s.trigger_days_overdue for s in path)
    _, free = selector(_items(deepest), segment, moratorium_active=False)
    if free is None or free == MORATORIUM_HOLD:
        raise DunningThroughAMoratoriumError(
            f"outside any moratorium, an item {deepest} days overdue selected {free!r} -- the "
            "selector cannot collect at all, so its refusal inside one proves nothing"
        )
    for s in path:
        _, held = selector(_items(s.trigger_days_overdue), segment, moratorium_active=True)
        if held != MORATORIUM_HOLD:
            raise DunningThroughAMoratoriumError(
                f"inside a moratorium, an item {s.trigger_days_overdue} days overdue selected "
                f"{held!r} -- SI 2020/1311 reg 7(7)(a) forbids any step to collect moratorium debt"
            )
    _, nothing = selector([], segment, moratorium_active=True)
    if nothing is not None:
        raise DunningThroughAMoratoriumError(
            f"inside a moratorium, an account owing nothing selected {nothing!r}"
        )


def assert_dunning_requires_an_item(
    selector=select_dunning_step, segment: Segment = Segment.RESIDENTIAL,
) -> None:
    """R15 CONTROL — a dunning step must never be selected without an undisputed
    item that has actually reached its trigger (atom D24).

    Three defects it fires on, each of which has been live in this module:
      * NO items at all selecting the trigger-0 step (the `default=0` sentinel);
      * only DISPUTED items selecting a step (a held dispute does not dun);
      * a NOT-YET-DUE item selecting the trigger-0 step (the clamped clock).

    Independent: it constructs its own aged items and probes the selector, rather
    than re-reading a selection made elsewhere. FAIL-CLOSED, with a VACUITY GUARD
    that is the point of the last check -- a selector that returned `(None, None)`
    for everything would satisfy the three negatives trivially, so a genuinely
    overdue item MUST select a step or this raises."""
    due = _CLOCK_PROBE_ISSUE_DATE + dt.timedelta(days=14)

    def _item(days: int, disputed: bool = False) -> AgedItem:
        return AgedItem("__PROBE__", 100.0, due, days, disputed)

    for label, items in (
        ("no items at all", []),
        ("only a disputed item", [_item(120, disputed=True)]),
        ("an item that is not yet due", [_item(-1)]),
    ):
        max_overdue, step = selector(items, segment, moratorium_active=False)
        if step is not None:
            raise DunningWithoutAnItemError(
                f"dunning step {step.action!r} selected with {label} "
                f"(max_days_overdue={max_overdue!r})"
            )
    max_overdue, step = selector([_item(120)], segment, moratorium_active=False)
    if step is None:
        raise DunningWithoutAnItemError(
            "the dunning selector returned NO step for an item 120 days overdue "
            "-- an inert selector passes the negative checks vacuously"
        )


def assert_dunning_path_valid(segment: Segment, path=None) -> None:
    """R15 CONTROL — a segment's dunning path must be non-empty with STRICTLY
    ascending triggers, so step selection is well defined. Fail-closed: an empty
    path raises. Mutation defect: a path with a descending/duplicate trigger."""
    steps = list(_DUNNING_PATHS[segment]) if path is None else list(path)
    if not steps:
        raise DunningPathError(f"segment {segment.value} has no dunning path")
    triggers = [s.trigger_days_overdue for s in steps]
    for a, b in zip(triggers, triggers[1:]):
        if b <= a:
            raise DunningPathError(
                f"segment {segment.value} triggers not strictly ascending: {triggers}"
            )


# A dunning action naming statutory interest advertises an LPCDA 1998 charge. Kept
# as one marker so the B2C-scope control cannot drift from how actions are named.
_INTEREST_ACTION_MARKER = "interest"


def assert_dunning_path_scope_valid(segment: Segment, path=None) -> None:
    """R15 CONTROL — the SIBLING half of assert_interest_is_b2b_only: a B2C
    (non-business) segment's dunning path must not ADVERTISE a statutory-interest
    action. LPCDA 1998 is B2B only; a residential path that duns via an
    'interest_notice' misstates the law to a domestic customer (and is an SLC-27
    hazard) even though statutory_interest_gbp separately returns 0 for B2C — the
    money guard alone leaves the MESSAGING half unprotected.

    Independent: it inspects the path's own actions, not the interest figure.
    Fail-closed: an empty path RAISES (an unformed path is a failed check, not a
    silent pass). Mutation defect this fires on: an 'interest_notice' step inserted
    into a residential/B2C dunning path."""
    steps = list(_DUNNING_PATHS[segment]) if path is None else list(path)
    if not steps:
        raise DunningScopeError(f"segment {segment.value} has no dunning path")
    if segment.is_business:
        return
    for s in steps:
        if _INTEREST_ACTION_MARKER in (s.action or "").lower():
            raise DunningScopeError(
                f"B2C segment {segment.value} dunning step {s.action!r} advertises "
                f"statutory interest: LPCDA 1998 is B2B only"
            )


def assert_interest_is_b2b_only(segment: Segment, interest_gbp: float) -> None:
    """R15 CONTROL — statutory (LPCDA 1998) interest may attach ONLY to a business
    account. Fires if a positive amount is attributed to a B2C/residential segment.
    Independent of statutory_interest_gbp's own guard (a second, downstream check on
    the produced figure). Mutation defect: interest applied to a RESIDENTIAL account."""
    if round(interest_gbp, 2) > 0.005 and not segment.is_business:
        raise StatutoryInterestScopeError(
            f"statutory interest £{round(interest_gbp, 2)} attributed to non-business "
            f"segment {segment.value}: LPCDA 1998 is B2B only"
        )


def assert_fixed_compensation_once(interest_events) -> None:
    """R15 CONTROL — the LPCDA 1998 s.5A fixed statutory sum is recoverable ONCE per
    qualifying debt, never per accrual period. Given the INTEREST_DEBIT events for a
    SINGLE debt, fires if more than one carries the fixed sum.

    Independent: it inspects the EMITTED events' reason markers (what actually
    posted to the ledger), not the include_fixed_compensation flag the producer was
    handed — so a caller that forgets to suppress the fixed sum on a re-accrual is
    caught from the ledger side. FAIL-CLOSED: a non-INTEREST_DEBIT event in the set
    RAISES (a mis-scoped input is a failed check, not a silent pass). Mutation
    defect: a recurring accrual that re-charges the £40/£70/£100 fixed sum every
    period (multiplying a statutory one-off)."""
    charged = 0
    for e in interest_events:
        if e.event_type != LedgerEventType.INTEREST_DEBIT:
            raise FixedCompensationError(
                f"event {e.event_id} is {e.event_type.value}, not an interest accrual "
                f"— assert_fixed_compensation_once needs one debt's interest events"
            )
        if _FIXED_COMP_MARKER in (e.reason or ""):
            charged += 1
    if charged > 1:
        raise FixedCompensationError(
            f"s.5A fixed compensation charged {charged} times on one debt "
            f"(LPCDA 1998 allows the fixed sum once per qualifying debt)"
        )


def assert_write_off_audited(event: LedgerEvent) -> None:
    """R15 CONTROL — a write-off must be a dated, reasoned, P&L-visible credit event,
    never a silent status flip. Fires on the wrong type, a missing/blank reason, a
    missing date, or a non-positive amount. Mutation defect: a WRITE_OFF_CREDIT with
    an empty reason (unaudited write-off)."""
    if event.event_type != LedgerEventType.WRITE_OFF_CREDIT:
        raise WriteOffAuditError(
            f"event {event.event_id} is {event.event_type.value}, not a write-off"
        )
    if not event.affects_pnl:
        raise WriteOffAuditError(f"write-off {event.event_id} is not P&L-visible")
    if not (event.reason and event.reason.strip()):
        raise WriteOffAuditError(
            f"write-off {event.event_id} has no reason (silent status flip)"
        )
    if event.valid_time is None:
        raise WriteOffAuditError(f"write-off {event.event_id} is undated")
    if event.amount_gbp <= 0:
        raise WriteOffAuditError(f"write-off {event.event_id} has non-positive amount")


# ---------------------------------------------------------------------------
# 3. Statutory late-payment interest — B2B ONLY (LPCDA 1998)
# ---------------------------------------------------------------------------

LPCDA_MARGIN = 0.08  # 8 percentage points above BoE base rate

# Stable marker written into an interest event's reason WHENEVER the s.5A fixed
# sum is included — used by assert_fixed_compensation_once to detect a debt whose
# one-off statutory sum has been charged more than once. Kept as one constant so
# the producer (build_interest_event) and the control cannot drift apart.
_FIXED_COMP_MARKER = "s.5A fixed compensation"


class FixedCompensationError(Exception):
    """Raised when the LPCDA 1998 s.5A fixed statutory sum — recoverable ONCE per
    qualifying debt — is charged on more than one of a debt's interest accruals."""


def lpcda_fixed_compensation_gbp(debt_gbp: float) -> float:
    """Fixed sum recoverable under s.5A LPCDA 1998, by debt size band."""
    if debt_gbp < 1000:
        return 40.0
    if debt_gbp < 10000:
        return 70.0
    return 100.0


def statutory_interest_gbp(
    segment: Segment,
    principal_gbp: float,
    days_late: int,
    boe_base_rate: float,
    include_fixed_compensation: bool = True,
) -> float:
    """Late-payment interest under the Late Payment of Commercial Debts (Interest)
    Act 1998. B2B ONLY — residential debt returns 0.0 (no statutory interest on
    domestic energy arrears). Simple interest at (BoE base + 8%) pro-rata by days,
    plus the fixed statutory compensation. days_late/principal <= 0 ⇒ 0.0."""
    if not segment.is_business:
        return 0.0
    if principal_gbp <= 0 or days_late <= 0:
        return 0.0
    annual_rate = boe_base_rate + LPCDA_MARGIN
    interest = principal_gbp * annual_rate * (days_late / 365.0)
    if include_fixed_compensation:
        interest += lpcda_fixed_compensation_gbp(principal_gbp)
    return round(interest, 2)


def build_interest_event(
    account_id: str,
    segment: Segment,
    principal_gbp: float,
    days_late: int,
    boe_base_rate: float,
    as_of: dt.date,
    transaction_time: dt.datetime,
    invoice_ref: Optional[str] = None,
    event_id: Optional[str] = None,
    include_fixed_compensation: bool = True,
) -> Optional[LedgerEvent]:
    """Produce an INTEREST_DEBIT LedgerEvent for B2B late interest, or None if not
    applicable (residential, or nothing due). The event feeds the SAME ledger.

    The s.5A fixed statutory sum (£40/£70/£100) is recoverable ONCE per qualifying
    debt, not per accrual period. A caller that accrues interest across multiple
    as_of dates for the SAME debt must pass include_fixed_compensation=False on
    every accrual after the first, or it re-charges the one-off sum each period
    (assert_fixed_compensation_once catches that across the debt's events)."""
    amount = statutory_interest_gbp(
        segment, principal_gbp, days_late, boe_base_rate,
        include_fixed_compensation=include_fixed_compensation,
    )
    # R15 WIRING — the scope control now RUNS on every live interest calculation:
    # a positive figure on a non-business segment RAISES here (fail-closed), rather
    # than the invariant only being checkable on demand. Independent of the
    # producer's own guard (a second check on the produced figure).
    assert_interest_is_b2b_only(segment, amount)
    if amount <= 0:
        return None
    eid = event_id or f"INT-{account_id}-{invoice_ref or 'BAL'}-{as_of.isoformat()}"
    rate_pct = (boe_base_rate + LPCDA_MARGIN) * 100
    if include_fixed_compensation:
        reason = (
            f"LPCDA 1998 statutory interest: {days_late}d @ {rate_pct:.2f}% + "
            f"{_FIXED_COMP_MARKER} £{lpcda_fixed_compensation_gbp(principal_gbp):.2f}"
        )
    else:
        reason = (
            f"LPCDA 1998 statutory interest: {days_late}d @ {rate_pct:.2f}% "
            f"(interest only — s.5A fixed sum already charged on this debt)"
        )
    return LedgerEvent(
        event_id=eid,
        account_id=account_id,
        event_type=LedgerEventType.INTEREST_DEBIT,
        amount_gbp=amount,
        valid_time=as_of,
        transaction_time=transaction_time,
        invoice_ref=invoice_ref,
        reason=reason,
    )


# ---------------------------------------------------------------------------
# 4. Write-offs — dated, reasoned, P&L-visible
# ---------------------------------------------------------------------------

class WriteOffReason(str, Enum):
    GONE_AWAY = "gone_away"                  # customer untraceable
    INSOLVENCY = "insolvency"                # bankruptcy / liquidation
    DECEASED_NO_ESTATE = "deceased_no_estate"
    UNECONOMIC_TO_PURSUE = "uneconomic_to_pursue"
    STATUTE_BARRED = "statute_barred"        # >6y, Limitation Act 1980
    GOODWILL = "goodwill"


def build_write_off_event(
    account_id: str,
    amount_gbp: float,
    reason: WriteOffReason,
    as_of: dt.date,
    transaction_time: dt.datetime,
    invoice_ref: Optional[str] = None,
    event_id: Optional[str] = None,
    note: str = "",
) -> LedgerEvent:
    """Produce a WRITE_OFF_CREDIT LedgerEvent. A write-off is a P&L expense the
    moment it posts (affects_pnl=True on the event) and is fully audited (dated +
    reasoned) — never a silent status change."""
    if amount_gbp <= 0:
        raise ValueError("write-off amount must be positive")
    eid = event_id or f"WO-{account_id}-{invoice_ref or 'BAL'}-{as_of.isoformat()}"
    detail = f"write-off ({reason.value})" + (f": {note}" if note else "")
    event = LedgerEvent(
        event_id=eid,
        account_id=account_id,
        event_type=LedgerEventType.WRITE_OFF_CREDIT,
        amount_gbp=round(amount_gbp, 2),
        valid_time=as_of,
        transaction_time=transaction_time,
        invoice_ref=invoice_ref,
        reason=detail,
    )
    # R15 WIRING — the audit control now RUNS on every write-off the engine mints:
    # an undated/unreasoned/not-P&L-visible write-off RAISES here (fail-closed), so
    # a silent status flip can never leave this factory unaudited.
    assert_write_off_audited(event)
    return event


#: Days after a closed account's final bill at which the company writes off what is still unpaid.
#: A labelled CONVENTION, not an estimate: no supplier publishes the close-to-write-off clock (C4;
#: Ofgem App. 2 Dec 2024 s.2.22). It is the far end of Centrica's published default range ("six to
#: twelve months from the issuance of a final bill"), and a write-off follows default. The bounds
#: are 182 days and the six-year statute bar. The choice moves the charge very little: closed debt
#: over 90 days is already provisioned at 87.8%, so a write-off adds only the other 12.2% of its face
#: (`docs/market_research/bad_debt_provisioning.md`, section "When the company writes off its own
#: closed-account debt", 2026-10-15). Live arrears are never written off on a clock.
CLOSED_ACCOUNT_WRITE_OFF_AFTER_FINAL_BILL_DAYS = 365
#: The rule a closed account's write-off is recorded under, on the desk's journey as on the ledger.
CLOSED_ACCOUNT_RULE = "closed_account_unpaid_a_year_after_its_final_bill"


def closed_account_write_off_date(final_bill_issued: dt.date,
                                  after_final_bill_days: int = CLOSED_ACCOUNT_WRITE_OFF_AFTER_FINAL_BILL_DAYS
                                  ) -> dt.date:
    """The day the company writes off what a closed account still owes: the ONE write-off date for
    a leaver's debt, which the page's arrears history, the P&L and the collections desk all read
    (`docs/market_research/debt_and_collections.md` s.7.3)."""
    return final_bill_issued + dt.timedelta(days=after_final_bill_days)


def closed_balance_due_for_write_off(
    ledger: AccountLedger,
    on: dt.date,
    after_final_bill_days: int = CLOSED_ACCOUNT_WRITE_OFF_AFTER_FINAL_BILL_DAYS,
) -> Optional[tuple]:
    """`(GBP owed, final bill date)` when this account is closed by `on` and still owes, else None.
    Read off the ledger as it stood on `on`: an event dated by then but recorded later (a
    late-crossing settlement) is not seen."""
    events = [e for e in ledger.events_through(on) if e.transaction_time.date() <= on]
    bills = [e.valid_time for e in events if e.event_type == LedgerEventType.BILL_DEBIT]
    if not bills or on < closed_account_write_off_date(max(bills), after_final_bill_days):
        return None
    owed = round(sum(g for _d, g in _fifo_unpaid(events)), 2)
    return (owed, max(bills)) if owed > 0.005 else None


def owed_by_invoice(ledger: AccountLedger, on: dt.date, owed: float) -> List[tuple]:
    """`(invoice_ref or None, GBP)` pieces summing to `owed`, the closed balance written off on `on`.

    One piece per invoice the ledger's own allocation (remittance-else-oldest-first) still has open,
    so cash after the write-off can be earmarked to the debt it pays and the debt's age read off its
    own bill (`cash_forecast_provision._written_off` drops a write-off with no ref). Where the open
    invoices hold more than `owed` (a credit note or unplaced cash nets the balance down), the
    excess comes off the oldest first, as the FIFO balance takes credit. Where they hold less (bills
    with no ref), the rest is one piece with no ref. Newest invoice first. Read, like the balance, off
    the events recorded by `on`, so a sweep run late splits as a sweep on the day would have."""
    seen = AccountLedger(ledger.account_id)
    for e in ledger.events_through(on):
        if e.transaction_time.date() <= on:
            seen.post(e)
    pieces: List[tuple] = []
    left = round(owed, 2)
    open_items = [oi for oi in seen.allocate(as_of=on).open_items if oi.outstanding_gbp > 0.005]
    for oi in sorted(open_items, key=lambda oi: (oi.issue_date, oi.invoice_ref), reverse=True):
        if left <= 0.005:
            break
        take = round(min(oi.outstanding_gbp, left), 2)
        pieces.append((oi.invoice_ref, take))
        left = round(left - take, 2)
    if left > 0.005:
        pieces.append((None, left))
    return pieces


def closed_balance_write_offs(
    book: LedgerBook,
    on: dt.date,
    transaction_time: dt.datetime,
    after_final_bill_days: int = CLOSED_ACCOUNT_WRITE_OFF_AFTER_FINAL_BILL_DAYS,
) -> List[LedgerEvent]:
    """Write off, dated `on`, the unpaid balance of every account whose final bill is at least
    `after_final_bill_days` old, and return what was posted. The account counts as closed because it
    has not been billed since then. It is read off the company's own ledger, as the ledger stood on
    `on`: an event dated by then but recorded later (a late-crossing settlement) is not seen, so a
    sweep run after the fact decides exactly what a sweep on the day would have. Idempotent: a
    written-off account owes nothing, so a second sweep posts nothing."""
    posted: List[LedgerEvent] = []
    for account in book.accounts():
        due = closed_balance_due_for_write_off(book.ledger(account), on, after_final_bill_days)
        if due is None:
            continue
        owed, final_bill = due
        for ref, gbp in owed_by_invoice(book.ledger(account), on, owed):
            event = build_write_off_event(
                account, gbp, WriteOffReason.UNECONOMIC_TO_PURSUE, on, transaction_time,
                invoice_ref=ref,
                note=f"closed-account balance unpaid {(on - final_bill).days} days after the final "
                     f"bill of {final_bill.isoformat()}")
            if book.post(event):
                posted.append(event)
    return posted


def written_off_and_recovered(ledger: AccountLedger, on: dt.date) -> tuple:
    """`(GBP written off, GBP recovered)` on this account through `on`. A recovery is cash RECORDED
    after a write-off was, up to the amount written off so far, so the order is transaction time.
    NAMED SIMPLIFICATION: cash that pays a bill raised after the write-off (a reopened account) is
    also counted, so the recovery can only be overstated. Done properly, cash would be matched to
    the written-off invoices."""
    written_off = recovered = 0.0
    for e in sorted(ledger.events_through(on), key=lambda e: (e.transaction_time, e.event_id)):
        if e.event_type == LedgerEventType.WRITE_OFF_CREDIT:
            written_off += e.amount_gbp
        elif e.event_type == LedgerEventType.PAYMENT_CREDIT and written_off > recovered:
            recovered += min(e.amount_gbp, written_off - recovered)
    return round(written_off, 2), round(recovered, 2)


# ---------------------------------------------------------------------------
# Account-level collections snapshot
# ---------------------------------------------------------------------------

def collections_snapshot(
    ledger: AccountLedger,
    segment: Segment,
    accounting_model_is_open_item: bool,
    as_of: dt.date,
    payment_terms_days: int = 14,
    disputed_refs: Sequence[str] = (),
    *,
    moratorium_active: bool,
    level_schedule: Optional[LevelSchedule] = None,
    left_level: Optional[LeftLevel] = None,
    meter_carried_gbp: float = 0.0,
) -> dict:
    """One collections view over either accounting model. Returns ageing buckets,
    the current dunning step, and the undisputed overdue total that would bear
    statutory interest (B2B).

    `moratorium_active` is REQUIRED (atom C33): the caller answers it from the company's
    `BreathingSpaceRegister`. A moratorium changes the step, never the money -- the overdue total
    is still owed and still read by the churn and pricing beliefs.

    `meter_carried_gbp` is debt the company moved onto a prepayment meter and the meter has not yet
    recovered. It leaves the balance-based view (`age_balance`) only. The open-item, level and
    left-level views do not read it yet: a named limit (EP4 B1b), not a finding that none is fitted."""
    if accounting_model_is_open_item:
        items = age_open_items(ledger, as_of, payment_terms_days, disputed_refs)
    elif level_schedule is not None:
        # A level DD account owes its schedule, not its bills (`level_shortfall`).
        one = level_shortfall(ledger, level_schedule, as_of)
        items = [one] if one is not None else []
    elif left_level is not None:
        # An account that left level DD owes its closing statement and its later bills
        # (`left_level_asks`), not the level-paid bills' own due dates.
        items = age_left_level(ledger, left_level, as_of)
    else:
        one = age_balance(ledger, as_of, payment_terms_days, set_aside_gbp=meter_carried_gbp)
        items = [one] if one is not None else []

    # R15 WIRING — the collections controls now RUN on every live snapshot, so an
    # ageing/dunning defect surfaces (raises) at read time rather than the
    # invariants only being checkable on demand:
    #   - the 30/60/90+ scheme still PARTITIONS days-overdue (no gap/overlap);
    #   - bucketing these very items CONSERVES their undisputed value + count;
    #   - this segment's dunning path is well-formed before a step is selected;
    #   - a B2C segment's path advertises NO statutory-interest action (LPCDA B2B-only);
    #   - the overdue clock still RESOLVES A DAY before the due date (atom D24);
    #   - no dunning step is selected without an item that reached its trigger (D24);
    #   - no collection step is selected inside a Debt Respite moratorium, and one CAN be outside (C33).
    assert_age_buckets_partition(age_bucket)
    assert_ageing_conserves_value(items, aggregator=ageing_buckets)
    assert_dunning_path_valid(segment)
    assert_dunning_path_scope_valid(segment)
    assert_overdue_clock_resolves_before_due(
        age_open_items, payment_terms_days=payment_terms_days)
    assert_dunning_requires_an_item(select_dunning_step, segment=segment)
    assert_no_dunning_through_a_moratorium(select_dunning_step, segment=segment)

    undisputed = [it for it in items if not it.disputed]
    max_overdue, step = select_dunning_step(
        items, segment, moratorium_active=moratorium_active)
    total_undisputed_overdue = round(
        sum(it.outstanding_gbp for it in undisputed if it.is_overdue), 2
    )
    return {
        "account_id": ledger.account_id,
        "segment": segment.value,
        "accounting_model": "open_item" if accounting_model_is_open_item else "balance_based",
        "as_of": as_of.isoformat(),
        "ageing": ageing_buckets(items),
        "undisputed_overdue_gbp": total_undisputed_overdue,
        "disputed_excluded_count": sum(1 for it in items if it.disputed),
        "max_days_overdue": max_overdue,
        "dunning_action": step.action if step else None,
        "dunning_channel": step.channel if step else None,
        "moratorium_active": moratorium_active,
        "interest_bearing": segment.is_business,
    }

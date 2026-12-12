"""The collections journey: debt as a dated road per account, not a balance (atom EP4).

WHAT THIS ADDS AND WHAT IT DOES NOT. Before this module the company already chose a dunning step
on every collections read (`arrears_engine.collections_snapshot`, live since e0370bf94) -- but only
as a READ, taken at a renewal to feed the churn and pricing beliefs, and thrown away. Nothing kept
the step, its date, or what happened next, so no run could say "this account was reminded on the
1st, sent a final notice on the 26th and paid on the 30th". This desk keeps that record. It decides
nothing new: every step is the one `collections_snapshot` selects, Breathing Space hold included.

WHEN THE DESK LOOKS. A real supplier runs its collections batch daily. Stepping every account every
day is the honest cadence and too slow for a ten-year book, so the desk evaluates only on the dates
the ladder CAN change -- which, for a ledger-driven selector, are fully enumerable from the ledger:

  * every ledger event's value date (a payment landing can cure; a reversal can reopen);
  * every bill's due date plus each trigger of the segment's dunning path (a trigger crossing is
    the only way a step advances), with the day-0 trigger read as `missed_on(due)`, because the due
    date is the last day to pay and the journey opens on a MISSED payment, not on one still in time.

Between two such dates the selector's inputs do not move, so nothing is lost. An account with no
open journey is evaluated only where it could open one (each bill's due + 1, and any non-bill debit).

WHAT ENDS A JOURNEY. `cured` is reached from the company's own records: the overdue balance is
cleared on the ledger, and no bill due on or before that day is still owed (`_owes_a_bill_due_by`). `arrangement` is reached when the household AGREES an offered plan, a fact
the world answers through the seam. `prepayment` is reached when the world changes the meter on the
Consent offer the 90-day rung makes (W2_42). The other exits the atom names are listed in `UNREACHED_EXITS`
with the reason each cannot happen yet. A journey still open at the run's end carries `exit: None`
-- "we cannot tell how it ends" -- and is never coerced into an exit.

THE HOUSEHOLD ANSWERS THE OFFER, THROUGH THE SEAM. When the selector reaches the plan-offer step
the desk puts an offer on its `PaymentPlanBook`, asks `plan_offers.answer_plan_offer` (the
SimInterface), and records `arrangement_offered` straight after the step with the answer:
  * agreed -- the plan goes ACTIVE at the household's instalment, and the journey ends on the
    `arrangement` exit: the debt has left the dunning ladder for an agreed plan, which is also the
    line Ofgem draws between "in arrears" and "in debt";
  * declined, or no answer (`household_acceptance: None` with the WORLD's reason) -- the journey
    goes on exactly as the ledger dictates.
While a plan is ACTIVE no new journey opens on the account. Each instalment is read from the seam
once its date has passed, and a plan the company's own rule defaults (`payment_plan
._DEFAULT_THRESHOLD` misses) stops holding the account, so the next missed bill opens a new
journey: a broken plan sends the household back into collections.

PLAN CASH IS CASH. Each instalment the seam reports PAID is posted to the company ledger as an
ordinary received payment, through the consumer's own cash seam (`post_cash`), on the instalment's
due date and for the amount the plan book took. A domestic account is balance-based and ages FIFO
(`docs/market_research/account_hierarchy_payment_allocation.md` s1), so plan cash discharges the
oldest arrears first -- the debt the plan was agreed against -- with no matching to the plan needed.
A plan repaid in full therefore leaves the ledger showing that debt cleared, stops holding the
account, and only a bill missed since can open a new journey. A missed instalment posts nothing.

TODAY EVERY ANSWER IS None: no published rate of take-up or keeping exists
(`docs/market_research/domestic_repayment_plan_take_up_and_keep_rates.md`), so the world answers
None and names why. The agreed branch is reachable through an injected world only.

NAMED SIMPLIFICATIONS.
  (1) Value time, not knowledge time: the ledger's existing reads filter on `valid_time` only, so a
      payment the bank reported late is known on its value date. That is `collections_snapshot`'s
      reading and this desk inherits it rather than forking a second one.
  (2) A moratorium starting between two evaluation dates is seen at the next one. The register's
      start and end notices cross the seam (`live_payment_triad`, W2_44/W2_45, since 4d2da3fb8c), so a
      live account can enter `moratorium_hold`; the 2026-12-08 Expert Hour read none in the published
      book, which is a count to explain, not a wiring gap.
  (3) A plan instalment is read at the next evaluation date on or after it falls due, not on the
      day, so a default is seen up to one ladder-trigger later than a daily batch would see it.
  (4) The plan's debt is fixed at the overdue sum on the offer date and is not re-stated when
      other payments land meanwhile. A household that also pays down the same arrears by its
      ordinary payments ends its plan with the ledger in credit; a real desk would re-state the plan.
  (5) The PSR hold reads the register the desk is handed (`psr_record`). A run hands the company's
      own register, filled only by framed disclosures on each point's first supplied day, and reads
      it per billing account (`PaymentObservationConsumer._psr_record_of_account`). A run with the
      hidden vulnerability state off hands none, and then no PSR household is held.
      The small-balance level is None, so it is off everywhere (`SMALL_BALANCE_LEVEL_GAP`).
"""
from __future__ import annotations

import bisect
import datetime as dt
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional

from company.billing import winter_moratorium as _gate
from company.billing.account_ledger import AccountLedger, LedgerEvent, LedgerEventType
from company.billing.arrears_engine import (
    CLOSED_ACCOUNT_RULE,
    CLOSING_STATEMENT_TERM_DAYS,
    MORATORIUM_HOLD,
    closed_account_write_off_date,
    closed_balance_due_for_write_off,
    dunning_path,
    fifo_unpaid_bills,
    left_level_asks,
    leg_statement_asks,
    level_leave_dates,
    level_shortfall,
    on_level_dd,
    owed_by_invoice,
    set_aside_oldest,
    unpaid_asks,
)
from company.billing.payment_plan import PaymentPlanBook, PaymentPlanStatus
from company.compliance.working_days import is_working_day
from company.crm.account_hierarchy import AccountingModel, Segment, default_accounting_model
from company.regulatory.priority_services_register import ProtectionRecord

MISSED_PAYMENT = "missed_payment"


def missed_on(due: dt.date) -> dt.date:
    """The day a bill not paid by its due date counts as missed: the day after it. The due date is
    the last day to pay. This is the one definition: the desk opens its journey on it, and the
    household summary's payment record counts the bill missed from it
    (`tools/generate_explore_cast.payment_record`). The 30-day Bacs window is when a returned DD may
    be presented again, not when it counts as missed (`debt_and_collections.md` s.7.5)."""
    return due + dt.timedelta(days=1)


def last_day_to_pay(due: dt.date, *, by_direct_debit: bool = False) -> dt.date:
    """The last day a payment on a bill due on `due` is on time. A direct debit due on a weekend or
    bank holiday is collected on the next Bacs processing day, never the one before, so that day is
    on time (`docs/market_research/payments_and_direct_debit_2026-10-25.md`, "The day a collection
    lands"). Until 2026-11-09 a DD due Sunday 8 May 2016 and collected Monday 9 May read "missed DD
    without a return": 194 accounts on the e50e7b8f68 book. Any other method keeps its due date
    (GAP on that page: no source read says a pay-on-receipt payment rolls too)."""
    d = due
    while by_direct_debit and not is_working_day(d):
        d += dt.timedelta(days=1)
    return d


def bill_missed(due: dt.date, first_paid: Optional[dt.date], as_of: dt.date, *,
                by_direct_debit: bool = False) -> Optional[bool]:
    """Whether a bill due on `due` is missed as read on `as_of`: None while it is not yet missable,
    else True unless a payment landed on it by its `last_day_to_pay`. A payment after that day does
    not un-miss it, though it can cure the journey."""
    last = last_day_to_pay(due, by_direct_debit=by_direct_debit)
    if missed_on(last) > as_of:
        return None
    return first_paid is None or first_paid > last


def bill_paid_in_its_window(payments: List[tuple], issued: dt.date, amount_gbp: float,
                            payment_terms_days: int = 14, *, by_direct_debit: bool = False) -> bool:
    """Whether the cash that landed on the account from a bill's issue to its `last_day_to_pay`, both
    inclusive, covers the bill. `payments` is the account's `(value date, GBP)` received cash, in date
    order.

    This is what "a further bill missed" asks. Oldest-first allocation ages a balance-based account and
    moves an on-time payment onto the standing arrear, so it cannot say whether THIS bill was paid.
    Cash for an older debt in the window counts towards the bill, which errs away from claiming a miss
    (SLC 0: contact "complete, accurate and not misleading"; GAP A6).
    `docs/market_research/company_debt_management.md`, "A further bill missed"."""
    due = last_day_to_pay(issued + dt.timedelta(days=payment_terms_days),
                          by_direct_debit=by_direct_debit)
    lo = bisect.bisect_left(payments, (issued,))
    hi = bisect.bisect_left(payments, (due + dt.timedelta(days=1),))
    return sum(gbp for _on, gbp in payments[lo:hi]) >= round(amount_gbp, 2) - 0.005


CURED = "cured"
#: THE SMALL-BALANCE LEVEL (EP4 EH-M1, 2026-12-08). Below it a journey does not escalate. No
#: published level exists: `company_debt_management.md`, "Small balances and households on the PSR".
#: None is off, and leaves the level at zero -- the value a practitioner calls wrong (K2), held open
#: rather than filled with a number that would read as established.
SMALL_BALANCE_LEVEL_GBP: Optional[float] = None
#: EP4 B1b, choice 1 of debt_and_collections.md "Debt moved onto a prepayment meter": debt this desk
#: moved onto a meter, less what the meter has recovered, leaves the ladder's view. The ladder sees
#: only what the meter does not carry, aged from the oldest bill it does not carry. Off: the whole
#: balance is dunned once it passes what the meter carries (`_held_by_meter`). Default off because it
#: changes what the desk counts as overdue; the ledger, the provision and the page are not touched.
METER_DEBT_LEAVES_THE_LADDER: bool = False
SMALL_BALANCE_LEVEL_GAP = (
    "GAP: no licence condition, Ofgem guidance or published supplier policy gives a balance below "
    "which a GB domestic supplier stops short of a final notice or an agency referral "
    "(company_debt_management.md, 'Small balances and households on the PSR')")
#: The grounds an escalation is withheld on, recorded in `CollectionsJourneyDesk.escalations_held`.
HELD_SMALL_BALANCE = "small_balance"
HELD_PSR = "priority_services_register"
#: A closed account (the company's own record, `note_supply_ended`) leaves the on-supply ladder the
#: day after its last day supplied: the final notice and the prepayment-or-agency rung are steps
#: towards action at a premise it no longer supplies (EH-M5). Its debt goes the leaver's way --
#: letters and the SLC 27.8 offer still run, then the closed-account write-off and placement
#: (`_write_off_if_closed`, `dca_placement_date`, EH-M4). `company_debt_management.md`, "A leaver's
#: debt leaves the on-supply ladder".
HELD_SUPPLY_ENDED = "supply_ended"
#: The ladder step on which SLC 27.8 has the company offer an affordable arrangement.
PLAN_OFFER_STEP = "repayment_plan_offer"
#: The residential rung on which the company asks for a prepayment meter by Consent (W2_42), the offer
#: it records straight after, and the exit taken when the world changes the meter.
PREPAYMENT_STEP = "prepayment_or_debt_agency"
PREPAYMENT_OFFERED = "prepayment_offered"
PREPAYMENT = "prepayment"
#: Recorded after the rung instead of the offer when no positive safe-and-reasonably-practicable
#: finding is held for the account: SLC 27.6(a)(iii) offers a PPM only where it is, and the household's
#: Consent is not that finding (`company_debt_management.md`, amendment 2026-11-15).
PREPAYMENT_WITHHELD = "prepayment_withheld"
#: The gate's own reasons, re-exported: the offer is withheld for every ground the enforcement table
#: (`winter_moratorium.ENFORCEMENT_TABLE`, Consent row) finds refusing, each named.
NO_SUITABILITY_FINDING = _gate.NO_SUITABILITY_FINDING
NOT_SUITABLE = _gate.NOT_SUITABLE
NO_SELF_DISCONNECTION_WATCH = _gate.NO_SELF_DISCONNECTION_WATCH
#: Why a prepayment offer is recorded unanswered when the desk has no seam to ask.
#: The 27A watch's record lapses the day after its last read: the meter's reports are dated to the
#: day, so a watch that has not read through a day cannot say it watched it (commons s.5, "The
#: PPM's supply events"). The watch's own cadence, a design choice; no period is published.
WATCH_READ_INTERVAL_DAYS = 1
#: The 27A.5 response to an interruption the watch sees (C36; commons s.5, "The 27A.5 response").
#: Amounts are not published: Ofgem refused to set emergency or friendly credit (decision s.3.11),
#: and what suppliers offer as ASC is E6 (`company_debt_management.md`, "Self-disconnection and
#: self-rationing"). The offer is made and recorded; its amount is None, with these reasons.
EMERGENCY_CREDIT_AMOUNT_GAP = ("no amount or hours are prescribed: Ofgem refused to set them "
                               "(Self-disconnection decision 2020, s.3.11)")
ASC_AMOUNT_GAP = ("GAP E6: ASC amounts and frequencies suppliers offer are not published, so no "
                  "amount is offered and no 27.8 repayment instalment can be sized")
#: Guidance 9.1: "multiple attempts to contact the customer using various contact channels". No
#: number is published. Design choice: one attempt on each channel this desk's residential
#: ladder already uses (`arrears_engine` dunning path), so "multiple" and "various" both hold.
SELF_DISCONNECTION_CONTACT_CHANNELS = ("email", "sms", "phone", "letter")
CONTACT_RESPONSE_GAP = ("what the household does when contacted about a self-disconnection is not "
                        "modelled: no world door answers this contact")
#: Guidance 9.1(b): self-disconnection "frequent or prolonged" makes the supplier re-assess S&RP.
#: No frequency is published. Design choice, erring toward protection: the earliest reading of
#: "frequent", a second interruption seen on the meter. "Prolonged" cannot be read: the meter's
#: feed carries no duration (commons s.5, "The PPM's supply events").
REASSESS_ON_INTERRUPTION_COUNT = 2
REASSESSMENT_FOR_A_PERSON = ("the S&RP re-assessment after repeated self-disconnection stays human "
                             "(company_debt_management.md, 'Must stay human'); this company has no "
                             "assessor, so the referral stays open and no meter is moved back "
                             "(28.2(c) is not built)")
PROLONGED_NOT_OBSERVED = "the meter's feed carries no interruption duration, so 'prolonged' is not read"
#: The arrangement stage in the only state the company can reach alone: OFFERED. Entered on the
#: same date as `PLAN_OFFER_STEP` and only straight after it, with the offer kept in the desk's
#: `PaymentPlanBook`. The household's acceptance is not observed -- see ARRANGEMENT_ACCEPTANCE_GAP.
ARRANGEMENT_OFFERED = "arrangement_offered"
#: The exit taken when the household agrees an offered plan: the debt leaves the dunning ladder.
ARRANGEMENT = "arrangement"
#: Why an offered arrangement carries `household_acceptance: None` when the desk has no seam to ask.
#: With one, the reason recorded is the world's own.
ARRANGEMENT_ACCEPTANCE_GAP = (
    "this desk was built with no seam to ask, so no household answer to the offer reaches the "
    "company: neither the instalment it can afford (SLC 27.8) nor whether it agrees")
#: Why a refused recovery could not be paused: the desk's world door has no pause (C37).
NO_PAUSE_DOOR = ("this desk's world door has no way to pause the meter's deduction, so the refusal is "
                 "recorded and the deductions the meter takes are still posted")
#: The METER_RECOVERY grounds that are moratoria, held from their first day (_pause_recovery).
_MORATORIUM_GROUNDS = frozenset({"breathing_space", "own_hold_winter_moratorium"})


#: THE STEP AFTER THE OFFER (2026-10-24). Once a journey stands on the plan-offer rung or above it
#: (first: the last rung only; widened with `climbs_per_case`), each further bill that falls overdue
#: re-offers an affordable arrangement through the same door: every
#: missed bill is a fresh SLC 27.5 "reason to believe", so the 27.6 offer is owed again. Keyed to the
#: missed bill, never to an interval, because no published cadence exists (GAP A1).
#: `docs/market_research/company_debt_management.md`, "After the last rung".
PLAN_REOFFER_STEP = "repayment_plan_reoffer"
#: The one rule that writes off a LIVE account's debt: Limitation Act 1980 s.5, restarted by any
#: payment (s.29(5)). A bill is barred once it is six years past due AND nothing has been paid on the
#: account for six years. The exit is taken when the write-off leaves nothing overdue.
WRITE_OFF = "write_off"
STATUTE_BAR_YEARS = 6
STATUTE_BAR_RULE = "limitation_act_1980_s5_six_years_from_due_and_from_the_last_payment"


def climbs_per_case(segment: Segment) -> bool:
    """Whether this segment's rung never falls inside an open journey (2026-10-24). On a balance-based
    account FIFO payment makes the oldest bill younger, so a rung chosen from its age walks back down
    ("final notice, then second reminder"). The case keeps its highest rung until it cures.
    Open-item accounts are dunned invoice by invoice and are left as they were (GAP C2).
    `docs/market_research/company_debt_management.md`, "One case, one climb"."""
    return default_accounting_model(segment) == AccountingModel.BALANCE_BASED


def _reoffer_rungs(segment: Segment) -> frozenset:
    """The rungs on which a newly missed bill re-makes the SLC 27.6 offer: the plan-offer rung and
    every rung above it, once the offer has been made once in the case."""
    ladder = ladder_actions(segment)
    if PLAN_OFFER_STEP not in ladder:
        return frozenset()
    return frozenset(ladder[ladder.index(PLAN_OFFER_STEP):])


def _years_after(d: dt.date, years: int) -> dt.date:
    try:
        return d.replace(year=d.year + years)
    except ValueError:  # 29 Feb
        return d.replace(year=d.year + years, day=28)


def statute_barred_write_off_date(due: dt.date, last_payment: Optional[dt.date] = None) -> dt.date:
    """The day the company writes a live account's unpaid bill off as statute-barred: six years past
    its due date, or past the last payment on the account if that came later (Limitation Act 1980
    s.5, restarted by s.29(5)). Its own accounting act, read off its own ledger: the bill's due date
    and the date money last arrived. The settlement walk (`simulation/arrears_engine.py`) reads the
    date here and keeps only the payments (KNIFE3, 2026-11-19)."""
    clock = due if last_payment is None else max(due, last_payment)
    return _years_after(clock, STATUTE_BAR_YEARS)


def closing_write_off_by_bill(outstanding_gbp: List[float],
                              one_balance_gbp: Optional[float] = None) -> List[tuple]:
    """What the company writes off at close on each bill a leaver still owes, as `(index, GBP)` in
    the order it writes them, `index` into `outstanding_gbp` (what each bill still owes, oldest
    first). Its own accounting act on its own ledger (home_moves.md s.8.8b choice 4,
    LEVEL_DD_AREA_MAP S10). Off a level schedule every outstanding bill is written off whole. On one,
    `one_balance_gbp` is the account's one closing balance, and exactly that is written off: newest
    bill first, because an over-collection discharges the oldest first, and what the open bills
    cannot hold (a level shortfall, which sits on no bill) as one last piece with index None, as
    `arrears_engine.owed_by_invoice` posts it on the desk's ledger. Capping at the open bills dropped
    that piece from the debt placed with the agency while the desk wrote it off: 434.66 of 518.02 on
    OCC-00909e50a521 (EH-M3, company_debt_management.md "one debt"). The settlement walk
    (`simulation/arrears_engine.py`) keeps the bills and the date (KNIFE3, 2026-11-19)."""
    if one_balance_gbp is None:
        return list(enumerate(outstanding_gbp))
    owed = max(0.0, one_balance_gbp)
    out: List[tuple] = []
    for i in reversed(range(len(outstanding_gbp))):
        take = round(min(outstanding_gbp[i], owed), 2)
        owed = round(owed - take, 2)
        if take > 0.005:
            out.append((i, take))
    if owed > 0.005:
        out.append((None, owed))
    return out


def bill_falls_due(issued: dt.date) -> dt.date:
    """The day a bill issued on `issued` falls due: the company's own payment terms
    (`company/billing/invoice.PAYMENT_TERMS_DAYS`), printed on its bill. The world issues the bill
    and dates the payment; it no longer holds the terms (KNIFE3, 2026-11-19)."""
    from company.billing.invoice import PAYMENT_TERMS_DAYS
    return issued + dt.timedelta(days=PAYMENT_TERMS_DAYS)


def bill_issued_for(due: dt.date) -> dt.date:
    """The day the bill falling due on `due` was issued: `bill_falls_due`'s inverse, for a walk that
    kept only the due date (the close leg's write-off clock runs from the final bill's issue)."""
    from company.billing.invoice import PAYMENT_TERMS_DAYS
    return due - dt.timedelta(days=PAYMENT_TERMS_DAYS)

#: Days from a closed account's write-off to its placement with a debt collection agency. The
#: company's own collections timing (KNIFE3, 2026-11-19: the world held it as its own until then).
#: SIMPLIFICATION, not a benchmark, and the ORDER is a GAP too (EH-M4, company_debt_management.md
#: "A leaver's debt: placed with an agency before or after it is written off?"). No licence condition
#: or published GB source sets when a closed account's debt is placed, or whether before or after
#: write-off: Ofgem describes recovery before write-off (App. 2, Dec 2024, s.2.6), Centrica enforcement
#: after it (AR 2025 note 17). The "60-90 days" practitioner figure has no published source. Kept
#: after write-off because, if the practitioner is right, recovery lands about a year late, which
#: understates CLV rather than flattering it (F11). The GAP closing moves the clock to the final bill.
DCA_PLACEMENT_DAYS = 30


def dca_placement_date(written_off: dt.date) -> dt.date:
    """The day the company places a debt written off on `written_off` with a collection agency.
    The world asks and keeps what the agency then recovers, and when."""
    return written_off + dt.timedelta(days=DCA_PLACEMENT_DAYS)


def expected_post_close_recovery(ledger: AccountLedger, closed_on: dt.date,
                                 rates=None, bill_on: dt.date | None = None) -> float:
    """What the company expects to recover per GBP on a written-off debt of this closed account:
    the cash its book's resolved write-offs in the same `PostCloseCell` (the bill over or under a
    year past due at the last bill, `closed_on`) brought in after write-off, over the amount written
    off, shrunk to the book-wide figure, which is itself shrunk to the published prior. With
    `bill_on`, the debt is that bill; without, it is everything unpaid at `closed_on`, weighted by
    GBP. `rates` is the company's `RollRates`; without one, or before the book has resolved a
    write-off, it is `PRIOR_POST_CLOSE_RECOVERY` for every debt. Read off the company's own ledger
    only (KNIFE3, 2026-11-20; debt_and_collections.md s.7.7)."""
    from company.finance.cash_forecast_provision import (
        PRIOR_POST_CLOSE_RECOVERY,
        bill_cell,
        debt_cells,
    )
    if rates is None:
        return PRIOR_POST_CLOSE_RECOVERY
    if bill_on is not None:
        return rates.written_off_recovery_for(bill_cell(bill_on, closed_on))
    owed = debt_cells(ledger, closed_on)
    total = sum(g for _d, g, _c in owed)
    if total <= 0:
        return rates.written_off_recovery
    return sum(g * rates.written_off_recovery_for(c) for _d, g, c in owed) / total


def sells_written_off_debt(offered_price_share: float | None,
                           expected_recovery: float | None = None, *,
                           sensitive: bool = False) -> bool:
    """Whether the company sells a written-off debt to a purchaser offering `offered_price_share` per
    GBP of face value, rather than having an agency work it. With no offer it is worked.

    It sells only when the offer is above what the company itself expects to recover per GBP on
    this debt: `expected_recovery`, from `expected_post_close_recovery`, or the book-wide
    `PRIOR_POST_CLOSE_RECOVERY` when the caller has no per-debt figure. No household attribute is
    read. Agency commission is a GAP and is not deducted, so this sells less often than a supplier
    who knew its commission would (debt_and_collections.md s.7.7).

    A debt the company knows is in sensitive circumstances (`sensitive`: on its own Priority
    Services Register or vulnerability record) is never sold, whatever the offer: sellers exclude
    "accounts not eligible for sale due to sensitive circumstances" (TDX Group, Equifax, debt-sale
    brochure; s.7.7)."""
    if offered_price_share is None or sensitive:
        return False
    if expected_recovery is None:
        from company.finance.cash_forecast_provision import PRIOR_POST_CLOSE_RECOVERY
        expected_recovery = PRIOR_POST_CLOSE_RECOVERY
    return offered_price_share > expected_recovery


def statute_barred_gbp(ledger: AccountLedger, on: dt.date, payment_terms_days: int = 14) -> float:
    """What this account owes on `on` that is statute-barred: the FIFO-unpaid bills due at least six
    years before `on`, and only if no payment has landed on the account in those six years. Read off
    the company's own ledger only."""
    from company.billing.arrears_engine import _fifo_unpaid
    events = ledger.events_through(on)
    bar = _years_after(on, -STATUTE_BAR_YEARS)
    paid = [e.valid_time for e in events if e.event_type == LedgerEventType.PAYMENT_CREDIT]
    if paid and max(paid) > bar:
        return 0.0
    return round(sum(g for billed, g in _fifo_unpaid(events)
                     if billed + dt.timedelta(days=payment_terms_days) <= bar), 2)


#: The exits the atom names that the company's own records cannot reach yet, and why. A journey is
#: never closed on one of these by inference.
UNREACHED_EXITS = {
    "arrangement": ("reachable when the world agrees an offer, and unreached live: the world answers "
                    "every offer None, because no published rate of plan take-up exists (simulation/"
                    "plan_offer_response.py)"),
    "disconnection_equivalent": ("no prepayment-under-warrant or agency hand-over is taken live; a "
                                 "meter changed by Consent is the separate `prepayment` exit"),
    "prepayment": ("reachable when a safe-and-reasonably-practicable finding is held and the world "
                   "changes the meter on a Consent offer; unreached live: no company path records "
                   "that finding, so every offer is withheld (and the take-up share ships at 0)"),
}


def _owes_a_bill_due_by(ledger: AccountLedger, on: dt.date, payment_terms_days: int,
                        left_level: Optional[Any] = None, meter_carried_gbp: float = 0.0) -> bool:
    """Whether, with `on`'s cash landed, a bill due on or before `on` is still owed oldest-first.
    For an account that has left level DD, `left_level` is what it was asked (`left_level_asks`):
    its scheme's bills are owed from the closing statement's due date, not their own.

    The journey may cure only when this is False. A balance read on a due date reads 0 days overdue
    when FIFO has moved the old debt onto the bill due that day, yet that bill is missed at midnight
    and nothing more can land on it: a household one bill behind that pays each new bill on its due
    date "cured" monthly with its balance never lower (debt_and_collections.md s.7.6). Debt a meter
    carries (`meter_carried_gbp`) is owed on the meter, not by a bill: it is set aside oldest-first."""
    if left_level is not None:
        return any(due <= on for due, _gbp in unpaid_asks(ledger, left_level, on))
    return any(bill + dt.timedelta(days=payment_terms_days) <= on
               for bill, _gbp in set_aside_oldest(fifo_unpaid_bills(ledger, on),
                                                   meter_carried_gbp))


def ladder_actions(segment: Segment) -> tuple:
    """The dunning actions of this segment's path, in trigger order."""
    return tuple(s.action for s in dunning_path(segment))


def escalation_rungs(segment: Segment) -> tuple:
    """The rungs a hold withholds: the last two of the segment's path, its final demand and its
    enforcement (residential: `final_notice`, `prepayment_or_debt_agency`). Reminders and the
    SLC 27.8 offer below them still run -- the licence requires them (27.5B, 27.6, 27.8)."""
    return ladder_actions(segment)[-2:]


def lawful_successors(segment: Segment) -> Dict[Optional[str], frozenset]:
    """Which stage may follow which, for one segment. `None` is the journey's start.

    A journey opens on a missed payment; it then moves between ladder steps, into and out of a
    moratorium hold, and ends on a cure. On an open-item segment a step may go DOWN as well as up (a
    payment that clears the oldest invoice re-ages from a younger one); on a balance-based segment
    the order check refuses a fall (`climbs_per_case`), which this pairwise table cannot express. Nothing follows a cure: a later miss opens a NEW
    journey, so a cured account is never dunned inside the journey that recorded its cure.

    The offered arrangement follows the plan-offer step and nothing else, and is followed by what
    could have followed that step -- the journey resumes on the ladder, holds, or cures -- or by
    the `arrangement` exit when the household agrees. Nothing follows that exit."""
    ladder = frozenset(ladder_actions(segment))
    working = ladder | {MORATORIUM_HOLD.action, CURED}
    table: Dict[Optional[str], frozenset] = {None: frozenset({MISSED_PAYMENT}),
                                             MISSED_PAYMENT: working, CURED: frozenset()}
    for stage in ladder | {MORATORIUM_HOLD.action}:
        table[stage] = working - {stage}
    if PLAN_OFFER_STEP in ladder:
        table[PLAN_OFFER_STEP] = table[PLAN_OFFER_STEP] | {ARRANGEMENT_OFFERED}
        table[ARRANGEMENT_OFFERED] = (working - {PLAN_OFFER_STEP}) | {ARRANGEMENT}
        table[ARRANGEMENT] = frozenset()
    if PREPAYMENT_STEP in ladder:
        table[PREPAYMENT_STEP] = table[PREPAYMENT_STEP] | {PREPAYMENT_OFFERED, PREPAYMENT_WITHHELD}
        table[PREPAYMENT_OFFERED] = (working - {PREPAYMENT_STEP}) | {PREPAYMENT}
        table[PREPAYMENT_WITHHELD] = working - {PREPAYMENT_STEP}
        table[PREPAYMENT] = frozenset()
    if PLAN_OFFER_STEP in ladder:
        # The re-offer follows any rung from the plan offer up, the offer such a rung made, or an
        # earlier re-offer's offer, and is followed by the offer it made.
        rungs = _reoffer_rungs(segment)
        for before in rungs | {ARRANGEMENT_OFFERED} | (
                {PREPAYMENT_OFFERED, PREPAYMENT_WITHHELD} if PREPAYMENT_STEP in rungs
                else frozenset()):
            table[before] = table[before] | {PLAN_REOFFER_STEP}
        table[PLAN_REOFFER_STEP] = frozenset({ARRANGEMENT_OFFERED})
        if PREPAYMENT_STEP in rungs:
            # A declined re-offer at the 90-day rung is followed by that rung's Consent decision,
            # taken again; the leg in `assert_journey_order_lawful` holds it to that rung.
            table[ARRANGEMENT_OFFERED] = table[ARRANGEMENT_OFFERED] | {
                PREPAYMENT_OFFERED, PREPAYMENT_WITHHELD}
    # A write-off may follow any open stage. When debt younger than the bar is still owed, the
    # journey goes on from it (to the ladder, or to another write-off a year on); otherwise it is
    # the exit, and the exit is the last stage.
    for stage in list(table):
        if stage not in (None, CURED, ARRANGEMENT, PREPAYMENT, PLAN_REOFFER_STEP):
            table[stage] = table[stage] | {WRITE_OFF}
    table[WRITE_OFF] = working | {WRITE_OFF} | (
        {PLAN_REOFFER_STEP} if PLAN_OFFER_STEP in ladder else frozenset())
    return table


def _current_rung(stages: list) -> Optional[str]:
    """The last selector step among `stages`, read as `_Journey.current_step` reads it."""
    steps = [s["stage"] for s in stages
             if s["stage"] not in (ARRANGEMENT_OFFERED, PREPAYMENT_OFFERED, PREPAYMENT_WITHHELD,
                                   PLAN_REOFFER_STEP, WRITE_OFF)]
    return steps[-1] if steps else None


class UnlawfulJourneyOrderError(Exception):
    """A journey's stages are not a walk the collections road allows."""


def assert_journey_order_lawful(journey: dict, segment: Segment) -> None:
    """R15 CONTROL -- every stage of `journey` is a lawful successor of the one before it, dates
    never run backwards, an exit is the last stage, and every plan-offer step is followed by the
    offer it made (a step that SAYS a plan was offered with no offer on the book is the SLC 27.8
    failure this stage exists to rule out). FAIL-CLOSED on an empty journey: a journey with no
    stages is not a journey that took no wrong turn."""
    stages = journey.get("stages") or []
    if not stages:
        raise UnlawfulJourneyOrderError(f"{journey.get('account_id')}: a journey with no stages")
    table = lawful_successors(segment)
    for s, following in zip(stages, list(stages[1:]) + [None]):
        if s["stage"] == PLAN_OFFER_STEP and (
                following is None or following["stage"] != ARRANGEMENT_OFFERED):
            raise UnlawfulJourneyOrderError(
                f"{journey.get('account_id')}: {PLAN_OFFER_STEP} on {s['on']} with no "
                f"{ARRANGEMENT_OFFERED} recorded after it")
        if s["stage"] == PLAN_REOFFER_STEP and (
                following is None or following["stage"] != ARRANGEMENT_OFFERED):
            raise UnlawfulJourneyOrderError(
                f"{journey.get('account_id')}: {PLAN_REOFFER_STEP} on {s['on']} with no "
                f"{ARRANGEMENT_OFFERED} recorded after it")
        if s["stage"] == PREPAYMENT_STEP and (
                following is None
                or following["stage"] not in (PREPAYMENT_OFFERED, PREPAYMENT_WITHHELD)):
            raise UnlawfulJourneyOrderError(
                f"{journey.get('account_id')}: {PREPAYMENT_STEP} on {s['on']} with no "
                f"{PREPAYMENT_OFFERED} or {PREPAYMENT_WITHHELD} recorded after it")
    for i, s in enumerate(stages[2:], start=2):
        offer, step = stages[i - 1], stages[i - 2]
        if (s["stage"] in (PREPAYMENT_OFFERED, PREPAYMENT_WITHHELD)
                and offer["stage"] == ARRANGEMENT_OFFERED
                and (step["stage"] != PLAN_REOFFER_STEP or offer.get("household_acceptance") is not False
                     or _current_rung(stages[:i - 2]) != PREPAYMENT_STEP)):
            raise UnlawfulJourneyOrderError(
                f"{journey.get('account_id')}: a Consent decision on {s['on']} after an arrangement "
                f"offer that was not a declined re-offer at the {PREPAYMENT_STEP} rung")
    previous, previous_on = None, None
    for s in stages:
        if s["stage"] not in table.get(previous, frozenset()):
            raise UnlawfulJourneyOrderError(
                f"{journey['account_id']}: {s['stage']!r} cannot follow {previous!r}")
        if previous_on is not None and s["on"] < previous_on:
            raise UnlawfulJourneyOrderError(
                f"{journey['account_id']}: {s['stage']!r} on {s['on']} is dated before "
                f"{previous!r} on {previous_on}")
        previous, previous_on = s["stage"], s["on"]
    if climbs_per_case(segment):
        ladder, highest = ladder_actions(segment), -1
        for s in stages:
            if s["stage"] not in ladder:
                continue
            if ladder.index(s["stage"]) < highest:
                raise UnlawfulJourneyOrderError(
                    f"{journey['account_id']}: {s['stage']!r} on {s['on']} walks back down from "
                    f"{ladder[highest]!r} inside one open case")
            highest = ladder.index(s["stage"])
    if journey.get("exit") is not None and journey["exit"] != previous:
        raise UnlawfulJourneyOrderError(
            f"{journey['account_id']}: exit {journey['exit']!r} is not its last stage {previous!r}")


@dataclass
class _Journey:
    account_id: str
    segment: Segment
    stages: List[dict] = field(default_factory=list)
    exit: Optional[str] = None

    @property
    def current_step(self) -> Optional[str]:
        """The stage the SELECTOR last put this journey in. An offered arrangement is recorded
        beside its plan-offer step, not instead of it, so it is skipped: reading it as the current
        step would make the next read of the same step look like a new one, and re-offer daily."""
        steps = [s["stage"] for s in self.stages
                 if s["stage"] not in (ARRANGEMENT_OFFERED, PREPAYMENT_OFFERED, PREPAYMENT_WITHHELD,
                                       PLAN_REOFFER_STEP,
                                       WRITE_OFF)]
        return steps[-1] if steps else None

    @property
    def highest_rung(self) -> Optional[str]:
        """The highest ladder rung this journey has entered, or None before the first."""
        ladder = ladder_actions(self.segment)
        reached = [ladder.index(s["stage"]) for s in self.stages if s["stage"] in ladder]
        return ladder[max(reached)] if reached else None

    def enter(self, stage: str, on: dt.date, decision: str, view: dict, **extra) -> None:
        self.stages.append({
            "stage": stage,
            "on": on.isoformat(),
            "decision": decision,
            "overdue_gbp": view.get("undisputed_overdue_gbp"),
            "days_overdue": view.get("max_days_overdue"),
            **extra,
        })

    def as_record(self) -> dict:
        return {"account_id": self.account_id, "segment": self.segment.value,
                "stages": list(self.stages), "exit": self.exit}


#: Why a plan-offer step offered no plan: nothing undisputed is owed and no level shortfall stands.
NOTHING_TO_ARRANGE = ("no arrangement offered: nothing undisputed is overdue and no level DD "
                      "shortfall stands, so there is no sum to spread")


def _level_owed(ledger: Optional[AccountLedger], level: Optional[Any], on: dt.date
                ) -> Optional[float]:
    """A level DD account's shortfall against its schedule on `on`, or None off level DD."""
    if ledger is None or level is None:
        return None
    short = level_shortfall(ledger, level, on)
    return None if short is None else short.outstanding_gbp


def _arrangement_answered(journey) -> bool:
    """Whether the household answered an arrangement offer on this journey: agreed or declined.
    An unanswered offer carries no instalment, so no ability-to-pay sum was ever put (27.8)."""
    return any(s["stage"] == ARRANGEMENT_OFFERED and s.get("household_acceptance") is not None
               for s in journey.stages)


class CollectionsJourneyDesk:
    """Per-account collections journeys, advanced on the company's own ledger.

    `view_at(account_id, segment, as_of)` is the company's collections view -- in a run, the
    consumer's own `collections_snapshot` read, with the Breathing Space register asked. The desk
    is handed it rather than building one so there is ONE collections view in the company.

    `refuse_dunning_of_cleared_debt(journey_record, account_id)` is the R10 obligation check, run
    on every journey each time a stage is entered (domain_invariants
    `DUNNING_REQUIRES_AN_UNCLEARED_DEBT`). It RAISES: dunning a household whose ledger shows the
    debt cleared is a real-world harm, and a run that did it must not report a result.
    """

    def __init__(self, view_at: Callable[[str, Segment, dt.date], dict],
                 refuse_dunning_of_cleared_debt: Callable[[dict, str], None],
                 plan_offers: Optional[Any] = None,
                 post_cash: Optional[Callable[[str, float, dt.date, str], None]] = None,
                 post_write_off: Optional[Callable[..., None]] = None,
                 level_of: Optional[Callable[[str], Optional[tuple]]] = None,
                 prepayment_suitability: Optional[
                     Callable[[str, dt.date], Optional[Any]]] = None,
                 psr_record: Optional[Callable[[str], Optional[Any]]] = None,
                 small_balance_level_gbp: Optional[float] = SMALL_BALANCE_LEVEL_GBP,
                 ) -> None:
        if plan_offers is not None and post_cash is None:
            raise ValueError(
                "a desk that can agree plans needs the cash seam to post their instalments: "
                "without it a repaid plan's debt would still read overdue and be dunned")
        self._view_at = view_at
        self._refuse = refuse_dunning_of_cleared_debt
        #: The seam a plan offer is answered through (`SimInterface.answer_plan_offer` and
        #: `get_plan_instalments`). None: offers are recorded unanswered, ARRANGEMENT_ACCEPTANCE_GAP.
        self._plan_offers = plan_offers
        #: `post_cash(account_id, amount_gbp, value_date, reference)`: the consumer's received-cash
        #: seam, idempotent on `reference`. Every paid plan instalment goes through it.
        self._post_cash = post_cash
        #: `post_write_off(account_id, amount_gbp, on, rule, invoice_ref=None)`: posts a write-off to
        #: the company ledger under `rule` (`STATUTE_BAR_RULE` or `CLOSED_ACCOUNT_RULE`), against
        #: `invoice_ref` when it is one invoice's (a closed account is written off one invoice at a
        #: time, `arrears_engine.owed_by_invoice`). None: a barred debt is still
        #: recorded as a `write_off` stage, unposted, and a closed account is left to the sweep.
        self._post_write_off = post_write_off
        #: `prepayment_suitability(account_id, on)`: the company's dated safe-and-reasonably-practicable
        #: finding (`ProtectionRecord`, `company/billing/prepayment_suitability.py`), or None where
        #: none is held. None as a whole: no finding exists, so every Consent offer is withheld.
        self.prepayment_suitability = prepayment_suitability
        #: `self_disconnection_watch(account_id, on)`: the dated `ProtectionRecord` of the watch that
        #: would cover a household moved to a prepayment meter, or None where none is held. A bare
        #: True carries no date, so the gate cannot say whether it was in effect (ninth pass, item 3;
        #: SLC 27A.1 watches from the day the household is on a meter). With a world door it is this
        #: desk's own watch on the meter's reports (`watch_self_disconnection`, W2_43); with none, no
        #: watch exists and no Consent offer is made. `company/crm/self_rationing_detector.py` is NOT
        #: this watch: it reads credit customers' annual reads and stands aside on open arrears.
        self.self_disconnection_watch: Optional[Callable[[str, dt.date], Any]] = (
            None if plan_offers is None else self.watch_self_disconnection)
        #: account -> [the last day the meter's reports were read through, interruption dates seen]
        self._watched: Dict[str, List] = {}
        #: account -> the 27A response this desk made, one row per interruption answered, in order
        #: (`_answer_self_disconnection`). The meter's move adds the 27A.2/27A.8 row first.
        self.self_disconnection_support: Dict[str, List[dict]] = {}
        #: account -> the pause this desk lodged on its meter's debt deduction, with the gate's
        #: grounds and the world door's answer (`_pause_recovery`, C37). One per account.
        self.meter_recovery_paused: Dict[str, dict] = {}
        #: This supplier's own holds (`WinterMoratoriumRegister`). None: no company path places one.
        self.own_holds: Optional[Any] = None
        #: Every arrangement this desk has offered, and what became of each.
        self.arrangements = PaymentPlanBook()
        self._instalments_read: Dict[int, int] = {}
        #: Every ACTIVE plan a missed ONGOING bill broke: `{account_id, plan_id, agreed_on, on}`. A
        #: plan covers its debt plus ongoing use, so a bill missed after it was agreed is a breach
        #: (`debt_and_collections.md`, "What a repayment plan covers"; EP4 B2).
        self.plans_broken_by_ongoing_use: List[dict] = []
        #: account -> [date the meter was changed, debt carried onto it, deductions already posted,
        #: GBP those deductions recovered]. Debt carried onto a meter is recovered on the meter and
        #: holds no credit journey (`_held_by_meter`, EP4 B1).
        self._meters: Dict[str, List] = {}
        #: account -> (value date, GBP) of each meter deduction posted. A walk reads the meter through
        #: its end before it steps, so the carried debt at a step is the debt less those dated by it.
        self._meter_deductions: Dict[str, List[tuple]] = {}
        self._open: Dict[str, _Journey] = {}
        self._closed: List[_Journey] = []
        self._through: Dict[str, dt.date] = {}
        #: invoice_ref -> what the bill asked, where a credit bill was netted off it (SLC 31H.12).
        #: The ledger keeps the bill whole and the credit as an unearmarked note, which oldest-first
        #: allocation hands to any older arrear, so the face is not what the household was asked.
        self._asked: Dict[str, float] = {}
        #: `level_of(account_id)` -> `(LevelSchedule, [return dates])` for an account this company
        #: collects a level direct debit from, else None. Such an account owes its schedule, not its
        #: bills: its journey opens only on a returned collection, and cures when the shortfall
        #: against the schedule is met (`arrears_engine.level_shortfall`, Ofgem 2011 para 2.8).
        self._level_of = level_of
        #: invoice refs this company asked the bank to collect by direct debit
        #: (`note_bill_collected_by_direct_debit`).
        self._by_dd: set = set()
        #: Every dunning step that was lawful when issued and that a credit posted LATER, value-dated
        #: on or before it, has since cleared on the ledger: `{account_id, stage, on,
        #: ledger_balance_gbp, found_on}`, read when the journey cures. A step is judged once, on the
        #: ledger the desk held when it issued it (`_refuse_issued`); this is what the re-read would
        #: have refused, kept so the late credits stay countable rather than silently forgiven.
        self.steps_cleared_after_issue: List[dict] = []
        #: account -> the last day this company supplied it, told when its own record closes the
        #: account (`note_supply_ended`). Never the world's `churned_billing_accounts`.
        self._supply_ended: Dict[str, dt.date] = {}
        #: `psr_record(account_id)`: the company's OWN Priority Services Register record for the
        #: account (`PriorityServicesRegister.get_record`), or None. Never the world's vulnerability
        #: state. None as a whole: no register is handed to the desk, so no PSR hold can be placed.
        self._psr_record = psr_record
        #: Below this undisputed overdue balance no escalation rung is entered. None: off (GAP).
        self.small_balance_level_gbp = small_balance_level_gbp
        #: Every escalation withheld: `{account_id, on, rung, ground, overdue_gbp}`, once per
        #: journey, rung and ground, so the hold's reach can be counted (design choice 4 of
        #: `company_debt_management.md`, "Small balances and households on the PSR").
        self.escalations_held: List[dict] = []

    def _refuse_issued(self, journey: "_Journey", judged: int, account_id: str,
                       ledger: Optional[AccountLedger]) -> None:
        """Run the R10 refusal over the stages issued at this step, `journey.stages[judged:]`, with
        any cure the journey holds. The stages before `judged` were refused or passed when they were
        issued; re-reading them here would judge a letter already sent on a ledger a later,
        back-valued credit has rewritten (ACC-SYN-2016-239 on book 61118: reminder_2 on 2020-12-15
        passed, a credit dated by 12-15 crossed after the walk passed it, and the cure the next day
        re-read 12-15 at GBP -22.53 and stopped the run). What that re-read finds is recorded in
        `steps_cleared_after_issue` when the journey cures."""
        record = journey.as_record()
        from company.compliance.domain_invariants import refuse_premise_step_after_supply_ended
        refuse_premise_step_after_supply_ended(
            {**record, "stages": record["stages"][judged:]}, self._supply_ended.get(account_id))
        earlier = record["stages"][:judged]
        record["stages"] = ([s for s in earlier if s["stage"] == CURED]
                            + record["stages"][judged:])
        self._refuse(record, account_id)
        if journey.exit == CURED and ledger is not None:
            from company.compliance.domain_invariants import dunning_of_a_cleared_debt
            found_on = record["stages"][-1]["on"]
            before = {**journey.as_record(), "stages": [s for s in earlier if s["stage"] != CURED]}
            for f in dunning_of_a_cleared_debt(before, lambda _a, on: ledger.balance(on)):
                self.steps_cleared_after_issue.append({
                    "account_id": f["account_id"], "stage": f["stage"], "on": f["on"],
                    "ledger_balance_gbp": f["ledger_balance_gbp"], "found_on": found_on})

    def note_supply_ended(self, account_id: str, last_supplied: dt.date) -> None:
        """Record that this company's own record holds `account_id` closed, last supplied on
        `last_supplied` (it issued the final bill and lost the registration). From the day after,
        no step is taken at the premise: the gate's `account_still_supplied` column refuses it and
        the debt goes to the final-account route (`_write_off_if_closed`). The earliest closure
        told is kept: a re-told closure never re-opens a supplied window."""
        held = self._supply_ended.get(account_id)
        self._supply_ended[account_id] = last_supplied if held is None else min(held, last_supplied)

    def dunning_at_leaving(self, account_id: str) -> Callable[[dt.date], bool]:
        """`dunned_at(left)` for `arrears_engine.left_level_asks`: whether this account's open journey
        was already open on the day it left level DD, so the shortfall it holds keeps its date."""
        def dunned_at(left: dt.date) -> bool:
            journey = self._open.get(account_id)
            return journey is not None and dt.date.fromisoformat(journey.stages[0]["on"]) <= left
        return dunned_at

    def asked_of(self, invoice_ref: str, face_gbp: float) -> float:
        """What the bill `invoice_ref` asked: its face, less any credit netted off it."""
        return self._asked.get(invoice_ref, round(face_gbp, 2))

    def note_bill_asked(self, invoice_ref: str, asked_gbp: float) -> None:
        """Record that the bill `invoice_ref` asked `asked_gbp`: its charges less the credit this
        company netted off it. A bill never noted asked its face."""
        self._asked[invoice_ref] = round(max(0.0, asked_gbp), 2)

    def note_bill_collected_by_direct_debit(self, invoice_ref: str) -> None:
        """Record that this company submitted the bill `invoice_ref` for collection by direct debit:
        its own act, so known before any cash arrives. Such a bill due on a weekend or bank holiday
        is on time if paid by the next working day (`last_day_to_pay`), and the desk reads it so."""
        self._by_dd.add(invoice_ref)

    def advance(self, ledger: AccountLedger, segment: Segment, through: dt.date,
                payment_terms_days: int = 14) -> None:
        """Walk this account's journey forward to `through`, inclusive, on every date its ladder
        could have changed since the last call. The caller guarantees the ledger is complete for
        value dates up to `through`."""
        account_id = ledger.account_id
        after = self._through.get(account_id)
        if after is not None and through <= after:
            return
        self._read_meter_recoveries(account_id, through, segment, ledger)
        triggers = sorted({max(s.trigger_days_overdue, 1) for s in dunning_path(segment)})
        events = ledger.events()
        bill_dues = [e.valid_time + dt.timedelta(days=payment_terms_days)
                     for e in events if e.event_type == LedgerEventType.BILL_DEBIT]
        level = self._level_of(account_id) if self._level_of is not None else None
        # A bill a level collection paid for is not asked on its due date, so it opens nothing.
        level_refs = ({ref for _d, _g, ref in level[0].requests} if level is not None
                      else frozenset())
        # A returned collection counts as missed the day after its date, as a bill does after its due.
        returns = {missed_on(d) for d in level[1]} if level is not None else set()
        # A re-offer needs a bill falling missed that day AND not paid: the day alone fired it after
        # bills paid in full on their due date, 4,742 times on 0a6391d186 (N15). Paid means what the
        # bill ASKED: judged on its face, a bill a credit bill had paid down read missed, 7 of the
        # 11 re-offers the blind row found on b3ce2a4e73.
        payments = sorted((e.valid_time, e.amount_gbp) for e in events
                          if e.event_type == LedgerEventType.PAYMENT_CREDIT)
        # A DD bill due on a weekend or bank holiday is collected, on time, the next working day, so
        # it falls missed the day after that, never the day after its due date. Read from its due
        # date, 9 of 2,459 such bills opened a journey on a household that paid on time
        # (e50e7b8f68).
        def _missed_on(e: LedgerEvent) -> dt.date:
            return missed_on(last_day_to_pay(e.valid_time + dt.timedelta(days=payment_terms_days),
                                             by_direct_debit=e.invoice_ref in self._by_dd))
        unpaid_on = {_missed_on(e)
                     for e in events if e.event_type == LedgerEventType.BILL_DEBIT
                     and e.invoice_ref not in level_refs
                     and not bill_paid_in_its_window(
                         payments, e.valid_time, self._asked.get(e.invoice_ref, e.amount_gbp),
                         payment_terms_days, by_direct_debit=e.invoice_ref in self._by_dd)} | returns
        missed = {_missed_on(e)
                  for e in events if e.event_type == LedgerEventType.BILL_DEBIT
                  and e.invoice_ref not in level_refs} | returns
        # A household that left level DD with a debit is sent one closing statement for it, due
        # CLOSING_STATEMENT_TERM_DAYS later; its journey can open only once that is missed.
        # A leg that leaves while another stays on level DD is sent its own (`leg_statement_asks`).
        statements = ({d + dt.timedelta(days=CLOSING_STATEMENT_TERM_DAYS)
                       for d in level_leave_dates(ledger, level[0], through) if d is not None}
                      | {d for d, _g in leg_statement_asks(ledger, level[0], through)}
                      if level is not None else set())
        missed |= {missed_on(d) for d in statements}
        openers = missed | {
            e.valid_time for e in events
            if e.event_type.is_debit and e.event_type != LedgerEventType.BILL_DEBIT}
        # A bar can only fall six years after a due date or after a payment.
        bars = {_years_after(e.valid_time, STATUTE_BAR_YEARS) for e in events
                if e.event_type == LedgerEventType.PAYMENT_CREDIT} | {
            _years_after(d, STATUTE_BAR_YEARS) for d in bill_dues}
        # The company writes a closed account off a year after its final bill: the one write-off
        # date the page and the P&L also read (debt_and_collections.md s.7.3).
        bills = sorted(e.valid_time for e in events if e.event_type == LedgerEventType.BILL_DEBIT)
        if bills:
            bars.add(closed_account_write_off_date(bills[-1]))

        def _closed_by(on: dt.date) -> bool:
            # Cheap: only a day a year past the latest bill up to it can be a closed account's.
            last = bills[bisect.bisect_right(bills, on) - 1] if bills and bills[0] <= on else None
            return last is not None and on >= closed_account_write_off_date(last)
        movers = openers | bars | {e.valid_time for e in events} | {
            d + dt.timedelta(days=t) for d in [*bill_dues, *statements] for t in triggers}
        if level is not None:
            # A level shortfall ages from the request the cash has not met.
            movers |= {d + dt.timedelta(days=t) for d, _g, _r in level[0].requests for t in triggers}

        def _in_window(d: dt.date) -> bool:
            return (after is None or d > after) and d <= through

        for on in sorted(d for d in movers if _in_window(d)):
            # A meter fitted earlier in THIS walk missed the read above, and the one below comes after
            # every step: a write-off a year on counted its deductions as owed (EP4 A, 7 of 8 harness
            # accounts wrote off exactly what the meter took).
            # Not past the day before `through`: a moratorium the end asks about pauses from then.
            self._post_meter_deductions(account_id, min(on, through - dt.timedelta(days=1)), ledger)
            if _closed_by(on) and self._write_off_if_closed(account_id, segment, ledger, on):
                continue
            if account_id not in self._open and on not in openers:
                continue
            on_level = level is not None and on_level_dd(ledger, level[0], on)
            self._step(account_id, segment, on, ledger=ledger, bill_missed=on in unpaid_on,
                       payment_terms_days=payment_terms_days,
                       level=level[0] if on_level else None,
                       left_level=(left_level_asks(ledger, level[0], on, payment_terms_days,
                                                   self.dunning_at_leaving(account_id))
                                   if level is not None and not on_level else None))
        self._read_meter_recoveries(account_id, through, segment, ledger)  # a meter fitted in this walk
        self._through[account_id] = through

    def _step(self, account_id: str, segment: Segment, on: dt.date, *,
              ledger: Optional[AccountLedger] = None, bill_missed: bool = False,
              payment_terms_days: int = 14, level: Optional[Any] = None,
              left_level: Optional[Any] = None) -> None:
        """`level` is the account's `LevelSchedule` while it is collected by a level DD on `on`
        (`on_level_dd`), else None: an account that has left level DD is walked on its bills, and its
        scheme's debit on the closing statement (`left_level`, from `left_level_asks`)."""
        held_by_plan = self._read_instalments(account_id, on)
        broken = self._break_plans_on_ongoing_miss(account_id, on) if (
            held_by_plan and bill_missed) else []
        held_by_plan = held_by_plan and not broken
        aside = self._meter_carried(account_id, on) if METER_DEBT_LEAVES_THE_LADDER else 0.0
        view = (self._view_at(account_id, segment, on) if aside <= 0.005
                else self._view_at(account_id, segment, on, meter_carried_gbp=aside))
        overdue = (view.get("max_days_overdue") or 0) > 0 and (
            view.get("undisputed_overdue_gbp") or 0.0) > 0
        journey = self._open.get(account_id)
        # What this step issues is judged; what earlier steps issued already was (`_refuse_issued`).
        judged = 0 if journey is None else len(journey.stages)
        if journey is None:
            if not overdue or held_by_plan or (not METER_DEBT_LEAVES_THE_LADDER
                                               and self._held_by_meter(account_id, view, on)):
                return
            journey = self._open[account_id] = _Journey(account_id, segment)
            journey.enter(MISSED_PAYMENT, on, "journey opened: a bill is unpaid past its due date",
                          view, **({"plan_broken": broken} if broken else {}))
        # A level account owes its schedule: a bill unpaid by its due date is the seasonal debit
        # the schedule carries, so only the shortfall holds a journey open -- the shortfall itself,
        # not the view's overdue. Oldest-first, the next instalment's cash meets the failed one and
        # moves the shortfall onto the request presented that day, which ages 0 days: read as
        # overdue, the journey cured though the missed instalment was never made good (43 of the 88
        # level-at-cure cures held over a debt on 298149a1fc; SYN-2016-549 on 4 May 2018, GBP 45).
        elif not overdue and (
                (level is not None and ledger is not None
                 and level_shortfall(ledger, level, on) is None)
                or (level is None and not (ledger is not None
                                           and _owes_a_bill_due_by(ledger, on, payment_terms_days,
                                                                       left_level, aside)))):
            journey.enter(CURED, on, "overdue balance cleared on the ledger", view)
            journey.exit = CURED
            self._refuse_issued(journey, judged, account_id, ledger)
            self._closed.append(self._open.pop(account_id))
            return
        if ledger is not None and self._write_off_if_barred(journey, ledger, on, view,
                                                            payment_terms_days):
            return
        action = view.get("dunning_action")
        ladder = ladder_actions(segment)
        highest = journey.highest_rung
        # No rung at all is a fall too: once FIFO has cleared every older bill, the bill just missed
        # is a day overdue and below the first trigger, yet the case is still open.
        if (climbs_per_case(segment) and highest is not None
                and (action is None or (action in ladder
                                        and ladder.index(action) < ladder.index(highest)))):
            action = highest
        action = self._hold_escalation(journey, segment, on, action, view)
        if action is not None and action != journey.current_step:
            journey.enter(action, on, f"{action} by {view.get('dunning_channel')}", view)
            if action == PLAN_OFFER_STEP:
                self._offer_arrangement(journey, on, view, _level_owed(ledger, level, on))
            elif action == PREPAYMENT_STEP:
                self._offer_prepayment(journey, on, view)
        elif (bill_missed and action is not None and action == journey.current_step
              and action in _reoffer_rungs(segment)):
            journey.enter(PLAN_REOFFER_STEP, on,
                          "a further bill missed once the plan was offered: the SLC 27.6 offer again",
                          view)
            self._offer_arrangement(journey, on, view, _level_owed(ledger, level, on))
            # At the 90-day rung the Consent decision was taken before this answer existed: a journey
            # first seen past day 28 reaches the rung with no plan offered, so 27.8 withheld it. A
            # declined offer is an answered one, so the rung is decided again now. 5 of the 6 rung
            # decisions in the 2017 answered window were of that shape, and none was ever retaken.
            if action == PREPAYMENT_STEP and journey.stages[-1].get("household_acceptance") is False:
                self._offer_prepayment(journey, on, view)
        self._refuse_issued(journey, judged, account_id, ledger)
        if journey.exit in (ARRANGEMENT, PREPAYMENT):
            self._closed.append(self._open.pop(account_id))

    def _escalation_grounds(self, account_id: str, on: dt.date, view: dict) -> List[str]:
        """Why this account may not escalate on `on`, or [] where nothing holds it."""
        grounds = []
        ended = self._supply_ended.get(account_id)
        if ended is not None and on > ended:
            grounds.append(HELD_SUPPLY_ENDED)
        level = self.small_balance_level_gbp
        if level is not None and (view.get("undisputed_overdue_gbp") or 0.0) < level:
            grounds.append(HELD_SMALL_BALANCE)
        record = None if self._psr_record is None else self._psr_record(account_id)
        if (record is not None and getattr(record, "is_active", False)
                and record.registration_date <= on):
            grounds.append(HELD_PSR)
        return grounds

    def _hold_escalation(self, journey: "_Journey", segment: Segment, on: dt.date,
                         action: Optional[str], view: dict) -> Optional[str]:
        """The rung to act on once the holds are read: `action`, unless it is an escalation rung and
        a ground holds the account, in which case the journey stays where it stands, or climbs only
        to the rung below the escalation rungs (the plan offer, on a residential path). It never
        walks a journey down."""
        held = escalation_rungs(segment)
        if action not in held or action == journey.current_step:
            return action
        grounds = self._escalation_grounds(journey.account_id, on, view)
        if not grounds:
            return action
        ladder = ladder_actions(segment)
        cap = ladder[ladder.index(held[0]) - 1] if ladder.index(held[0]) > 0 else None
        current = journey.current_step
        stay = current if current in ladder and (
            cap is None or ladder.index(current) >= ladder.index(cap)) else cap
        opened = journey.stages[0]["on"]
        seen = {(r["rung"], r["ground"]) for r in self.escalations_held
                if r["account_id"] == journey.account_id and r["journey_opened"] == opened}
        for ground in grounds:
            if (action, ground) not in seen:
                self.escalations_held.append({
                    "account_id": journey.account_id, "journey_opened": opened,
                    "on": on.isoformat(), "rung": action, "ground": ground,
                    "overdue_gbp": view.get("undisputed_overdue_gbp")})
        return stay

    def _write_off_if_closed(self, account_id: str, segment: Segment, ledger: AccountLedger,
                             on: dt.date) -> bool:
        """Write off what a closed account still owes on the company's own write-off date, whether
        or not a journey is open on it, and end any open journey on the `write_off` exit. Returns
        whether it wrote anything off. A desk with no ledger seam writes nothing off."""
        if self._post_write_off is None:
            return False
        due = closed_balance_due_for_write_off(ledger, on)
        if due is None:
            return False
        owed, _final_bill = due
        view = self._view_at(account_id, segment, on)
        for ref, gbp in owed_by_invoice(ledger, on, owed):
            self._post_write_off(account_id, gbp, on, CLOSED_ACCOUNT_RULE, invoice_ref=ref)
        journey = self._open.pop(account_id, None)
        if journey is not None:
            journey.enter(WRITE_OFF, on, f"written off by rule {CLOSED_ACCOUNT_RULE}", view,
                          written_off_gbp=owed, rule=CLOSED_ACCOUNT_RULE)
            journey.exit = WRITE_OFF
            self._closed.append(journey)
        return True

    def _write_off_if_barred(self, journey: _Journey, ledger: AccountLedger, on: dt.date,
                             view: dict, payment_terms_days: int) -> bool:
        """Write off, on the company ledger, what the statute bar covers. Bills younger than the bar
        stay owed and the journey goes on; it ends on the `write_off` exit only when nothing is left
        overdue. Returns whether it ended. A desk with no ledger seam writes nothing off."""
        if self._post_write_off is None:
            return False
        barred = statute_barred_gbp(ledger, on, payment_terms_days)
        if barred <= 0.005:
            return False
        self._post_write_off(journey.account_id, barred, on, STATUTE_BAR_RULE)
        journey.enter(WRITE_OFF, on, f"written off by rule {STATUTE_BAR_RULE}", view,
                      written_off_gbp=barred, rule=STATUTE_BAR_RULE)
        after = self._view_at(journey.account_id, journey.segment, on)
        if (after.get("max_days_overdue") or 0) > 0 and (after.get("undisputed_overdue_gbp") or 0) > 0:
            return False
        journey.exit = WRITE_OFF
        self._closed.append(self._open.pop(journey.account_id))
        return True

    def ask_prepayment_suitability(self, account_id: str, on: dt.date) -> dict:
        """The household's answers to the S&RP questions, asked through this desk's world door
        (W2_43). No door: no conversation, said so."""
        if self._plan_offers is None or not hasattr(self._plan_offers, "ask_prepayment_suitability"):
            return {"answers": None,
                    "reason": "this desk was built with no seam to ask, so no household was asked"}
        return self._plan_offers.ask_prepayment_suitability(account_id, on.isoformat())

    def _read_supply_events(self, account_id: str, through: dt.date) -> bool:
        """Read what the account's meter reported by `through` (SLC 27A.1), keeping every
        credit-exhausted interruption seen. False where the door cannot report: nothing is read,
        and the watch's last read stands, to lapse."""
        if self._plan_offers is None or not hasattr(self._plan_offers, "get_meter_supply_events"):
            return False
        feed = self._plan_offers.get_meter_supply_events(account_id, through.isoformat())
        if feed.get("interruptions") is None:
            return False
        seen = sorted({dt.date.fromisoformat(e["on"]) for e in feed["interruptions"]})
        watched = self._watched.setdefault(account_id, [through, []])
        watched[0] = max(watched[0], through)
        new = sorted(set(seen) - set(watched[1]))
        watched[1] = sorted(set(watched[1]) | set(seen))
        if account_id in self._meters:
            for on in new:
                self._answer_self_disconnection(account_id, on, through)
        return True

    def _answer_self_disconnection(self, account_id: str, interrupted_on: dt.date,
                                   seen_on: dt.date) -> None:
        """SLC 27A.5-6 and guidance 9.1, on each interruption the watch sees on a meter this desk
        fitted, answered the day it is read. ASC is offered on every occasion: 27A.5 binds for a
        household "in a Vulnerable Situation", which the company cannot see on a meter it fitted for
        90-day debt, so it errs toward protection and never declines (the 27A.7 decline is a human
        judgement). Amounts are GAP (`ASC_AMOUNT_GAP`), so the offer carries None, not a number."""
        rows = self.self_disconnection_support.setdefault(account_id, [])
        count = sum(1 for r in rows if r["kind"] == "interruption_answered") + 1
        reassess = None
        if count >= REASSESS_ON_INTERRUPTION_COUNT:
            reassess = {"referred": True, "decided": None, "reason": REASSESSMENT_FOR_A_PERSON,
                        "interruptions_seen": count, "prolonged": None,
                        "prolonged_reason": PROLONGED_NOT_OBSERVED,
                        "rule": "PPM guidance 9.1(b)"}
        rows.append({
            "kind": "interruption_answered", "interrupted_on": interrupted_on.isoformat(),
            "answered_on": seen_on.isoformat(), "days_to_answer": (seen_on - interrupted_on).days,
            "additional_support_credit": {
                "offered": True, "amount_gbp": None, "amount_gap": ASC_AMOUNT_GAP,
                "repayment": "assessed under SLC 27.8 (27A.6)", "instalment_gbp": None,
                "rule": "SLC 27A.5"},
            "contact": {"channels": list(SELF_DISCONNECTION_CONTACT_CHANNELS),
                        "outcome": None, "outcome_gap": CONTACT_RESPONSE_GAP,
                        "rule": "PPM guidance 9.1"},
            "suitability_reassessment": reassess,
        })

    def _note_meter_fitted(self, account_id: str, on: dt.date) -> None:
        """27A.2 and 27A.8 at the move: emergency and friendly-hours credit are available on the
        meter, and the household is told what each is and how it is repaid (28.1(bb))."""
        self.self_disconnection_support.setdefault(account_id, []).insert(0, {
            "kind": "credit_facilities_on_meter", "on": on.isoformat(),
            "emergency_credit": {"available": True, "amount_gbp": None,
                                 "amount_gap": EMERGENCY_CREDIT_AMOUNT_GAP, "rule": "SLC 27A.2"},
            "friendly_hours_credit": {"available": True, "amount_gbp": None,
                                      "amount_gap": EMERGENCY_CREDIT_AMOUNT_GAP,
                                      "rule": "SLC 27A.2"},
            "repayment": "assessed under SLC 27.8 where the household is in difficulty (27A.4)",
            "told": {"what_each_is_and_how_repaid": True, "rule": "SLC 27A.8, 28.1(bb)"},
        })

    def watch_self_disconnection(self, account_id: str, on: dt.date):
        """The 27A watch's dated record on `on`: read through `on` now, learned on the last day it
        read through, lapsing the day after (`WATCH_READ_INTERVAL_DAYS`). Evidence: every
        interruption seen. None where the meter's door has never answered for this account."""
        self._read_supply_events(account_id, on)
        watched = self._watched.get(account_id)
        if watched is None:
            return None
        return ProtectionRecord(_gate.SELF_DISCONNECTION_WATCH, watched[0],
                                watched[0] + dt.timedelta(days=WATCH_READ_INTERVAL_DAYS),
                                met=True, evidence=tuple(watched[1]))

    def self_disconnections(self, account_id: str) -> List[dt.date]:
        """Every credit-exhausted interruption this desk's watch has seen on the account. Each one
        seen on a meter this desk fitted is answered (`self_disconnection_support`, C36)."""
        watched = self._watched.get(account_id)
        return [] if watched is None else list(watched[1])

    def _meter_carried(self, account_id: str, on: dt.date) -> float:
        """Debt this desk moved onto the account's meter, less the deductions valued by `on`. Not
        `meter[3]`: that counts every deduction read through the walk's end, which a step earlier in
        the walk has not yet seen on its ledger, so the carried debt read low and the hold let go."""
        meter = self._meters.get(account_id)
        if meter is None:
            return 0.0
        taken = sum(gbp for d, gbp in self._meter_deductions.get(account_id, ()) if d <= on)
        return max(0.0, round(meter[1] - taken, 2))

    def _held_by_meter(self, account_id: str, view: dict, on: dt.date) -> bool:
        """Whether the account's overdue balance is debt this desk moved onto a meter and the meter
        has not yet recovered. That debt is recovered by the meter's deductions; dunning it on the
        credit ladder as well recovers it twice (EP4 B1: ACC-SYN-2016-012, low book, a journey
        reopened two days after the meter was fitted at GBP 384.11 and a plan was agreed on it).
        Only the uncovered excess -- a balance above what the meter still carries -- opens one."""
        if account_id not in self._meters:
            return False
        return ((view.get("undisputed_overdue_gbp") or 0.0)
                <= self._meter_carried(account_id, on) + 0.005)

    def _read_meter_recoveries(self, account_id: str, through: dt.date,
                               segment: Optional[Segment] = None,
                               ledger: Optional[AccountLedger] = None) -> None:
        """Post each weekly deduction the account's meter took by `through` to the ledger as cash,
        each once. Read at every advance, not only at a missed bill: a household on a meter misses
        none, so nothing else would bring this desk back to the account. Before reading, the
        recovery row is asked; refused, the deduction is paused first (`_pause_recovery`, C37)."""
        meter = self._meters.get(account_id)
        if meter is None or self._plan_offers is None:
            return
        moved_on, debt, read, _recovered = meter
        self._read_supply_events(account_id, through)  # 27A.1: read at every advance on the meter
        if account_id not in self.meter_recovery_paused:
            self._pause_recovery(account_id, through, segment)
        self._post_meter_deductions(account_id, through, ledger)

    def _post_meter_deductions(self, account_id: str, through: dt.date,
                               ledger: Optional[AccountLedger] = None) -> None:
        """Post each deduction the meter took by `through` that is not yet posted, each once. No pause
        is asked: a step inside a walk posts only cash valued by its own day, and the walk's end
        asks the pause after, and a step posts no later than the day before the end, which is the
        earliest day that pause can stop."""
        meter = self._meters.get(account_id)
        if meter is None or self._plan_offers is None:
            return
        moved_on, debt, read, recovered = meter
        if ledger is not None:
            # The meter never takes the account into credit. Cash paid by another route after the
            # move -- a pre-move bill's late payment -- pays the same debt, so the meter is told less
            # (EP4 B1c: RESI00012 paid three pre-move bills late, GBP 360, and its meter took 43
            # deductions with the account already in credit, ending GBP 253.02 over).
            # debt_and_collections.md, "The meter never recovers more than the account owes".
            owed = max(0.0, ledger.balance(through))
            debt = min(debt, round(recovered + owed, 2))
        rows = self._plan_offers.get_meter_recoveries(
            account_id, moved_on.isoformat(), debt, through.isoformat())
        for n, row in enumerate(rows[read:], read + 1):
            due = dt.date.fromisoformat(row["due"])
            self._post_cash(account_id, row["amount_gbp"], due, f"meter:{account_id}:{n}")
            self._meter_deductions.setdefault(account_id, []).append((due, row["amount_gbp"]))
            meter[3] += row["amount_gbp"]
        # Never backwards: a step reads to an earlier day than the walk's top did, and a cursor set
        # back to that shorter count posted the same deductions again (GBP 170 on a GBP 100 debt).
        meter[2] = max(read, len(rows))

    def _pause_recovery(self, account_id: str, on: dt.date, segment: Optional[Segment]) -> None:
        """Ask `may_take(METER_RECOVERY)` on `on`; refused, lodge a pause through the world door
        so no deduction falls due after `on`, and record it with every ground. Deductions due by
        `on` were taken before the desk could act (the lag is the read interval). One pause per
        account, never lifted: the 27.8A(d)(iv) review that re-instates is a person's and not built.
        Without a segment the arrears view cannot be read, so Breathing Space is read as held
        (erring toward the pause, F11)."""
        view = {} if segment is None else self._view_at(account_id, segment, on)
        gate = _gate.may_take(_gate.EnforcementAction.METER_RECOVERY, _gate.EnforcementCase(
            account_id=account_id, as_of=on,
            own_hold=(self.own_holds is not None and self.own_holds.is_protected(account_id, on)),
            breathing_space=True if segment is None else bool(view.get("moratorium_active")),
            self_disconnection_watch=(None if self.self_disconnection_watch is None
                                      else self.self_disconnection_watch(account_id, on))))
        if gate.permitted:
            return
        grounds = [g for g, _r in gate.refusals]
        # A moratorium is held from its first day (BS reg 26(1); the notice comes the day before,
        # reg 25(2)(b)), so the deduction due on the day it is first seen is a step to collect
        # (reg 7(7)(a)): pause from the day before. 27A is seen only once the meter reports.
        after = on - dt.timedelta(days=1) if set(grounds) & _MORATORIUM_GROUNDS else on
        if hasattr(self._plan_offers, "suspend_deduction"):
            answer = self._plan_offers.suspend_deduction(account_id, after.isoformat(), gate.reason)
        else:
            answer = {"suspended": False, "reason": NO_PAUSE_DOOR}
        self.meter_recovery_paused[account_id] = {
            "on": on.isoformat(), "after": after.isoformat(), "grounds": grounds,
            "reason": gate.reason,
            "suspended": answer["suspended"], "door_reason": answer["reason"],
            "rule": "SLC 27A.1(b), 27.8A(d)(iv)"}

    def _break_plans_on_ongoing_miss(self, account_id: str, on: dt.date) -> List[int]:
        """Break every ACTIVE plan on `on`, the day a bill fell missed, and return their ids. The
        plan's own debt was overdue when it was agreed, so a bill missing after that is ongoing use
        the plan assumed paid: holding the desk off it let 21 of 39 kept plans (low take-up) build
        new arrears unseen, one to GBP 1,619 by day 336 (EP4 B2, 11 Dec 2026). No date test is
        needed: `_step` reads this before the day's offer, so a plan is never ACTIVE on its own
        first day here (a `start_date < on` guard was mutated to `<=` and nothing moved)."""
        broken = []
        for plan in self.arrangements.plans_for_customer(account_id):
            if plan.status == PaymentPlanStatus.ACTIVE:
                plan.status = PaymentPlanStatus.DEFAULTED
                broken.append(plan.plan_id)
                self.plans_broken_by_ongoing_use.append({
                    "account_id": account_id, "plan_id": plan.plan_id,
                    "agreed_on": plan.start_date.isoformat(), "on": on.isoformat()})
        return broken

    def _read_instalments(self, account_id: str, on: dt.date) -> bool:
        """Post every instalment of this account's ACTIVE plans that fell due by `on` to the plan
        book, each once, and each PAID one to the ledger as cash. Returns whether an ACTIVE plan
        still holds the account."""
        held = False
        for plan in self.arrangements.plans_for_customer(account_id):
            if plan.status != PaymentPlanStatus.ACTIVE:
                continue
            due = self._plan_offers.get_plan_instalments(account_id, plan.start_date, on)
            already = self._instalments_read.get(plan.plan_id, 0)
            for n, instalment in enumerate(due[already:], already + 1):
                if instalment["paid"]:
                    paid_on = dt.date.fromisoformat(instalment["due"])
                    before = plan.total_paid_gbp
                    self.arrangements.record_payment(plan.plan_id, paid_on)
                    self._post_cash(account_id, round(plan.total_paid_gbp - before, 2), paid_on,
                                    f"plan:{account_id}:{plan.plan_id}:{n}")
                else:
                    self.arrangements.record_missed(plan.plan_id)
                if plan.status != PaymentPlanStatus.ACTIVE:
                    break
            self._instalments_read[plan.plan_id] = len(due)
            held = held or plan.status == PaymentPlanStatus.ACTIVE
        return held

    def _offer_arrangement(self, journey: _Journey, on: dt.date, view: dict,
                           level_owed: Optional[float] = None) -> None:
        """SLC 27.8: the plan-offer step makes an offer, and the offer goes on the plan book.

        What the company knows here is what it did: the date, the overdue sum it offered against,
        the plan id. The instalment and the household's answer are carried as None with the reason
        -- they are the household's, and nothing brings them back across the wall today.

        The sum is the undisputed overdue, or on a level DD account its shortfall against the
        schedule (`level_owed`): that is what holds a level journey open while the view's overdue
        reads 0. With neither, no plan is offered -- a plan against nothing is agreed at GBP 0.00 and
        never repays (both EP4 L3 books died on one, plan 245 and plan 291, 10 Dec 2026)."""
        debt = round(view.get("undisputed_overdue_gbp") or 0.0, 2)
        if debt <= 0 and level_owed is not None:
            debt = round(level_owed, 2)
        if debt <= 0:
            journey.stages[-1]["arrangement_withheld"] = NOTHING_TO_ARRANGE
            return
        plan = self.arrangements.offer_plan(journey.account_id, debt, on)
        if self._plan_offers is None:
            answer = {"accepted": None, "instalment": None,
                      "reason": ARRANGEMENT_ACCEPTANCE_GAP}
        else:
            answer = self._plan_offers.answer_plan_offer(journey.account_id, on, debt)
        accepted = answer["accepted"]
        journey.enter(ARRANGEMENT_OFFERED, on, "affordable arrangement offered (SLC 27.8)", view,
                      plan_id=plan.plan_id, instalment_gbp=answer["instalment"],
                      household_acceptance=accepted,
                      acceptance_gap=answer["reason"] if accepted is None else None)
        if accepted is True:
            self.arrangements.accept_offer(plan.plan_id, answer["instalment"])
            journey.enter(ARRANGEMENT, on, answer["reason"], view, plan_id=plan.plan_id)
            journey.exit = ARRANGEMENT
        elif accepted is False:
            self.arrangements.cancel_plan(plan.plan_id)

    def _offer_prepayment(self, journey: _Journey, on: dt.date, view: dict) -> None:
        """W2_42: the 90-day rung asks for a prepayment meter by the household's explicit Consent
        (SLC 28.22), never involuntarily, and records the world's answer -- but only where the
        company holds a positive safe-and-reasonably-practicable finding (27.6(a)(iii)); otherwise
        it records `prepayment_withheld` and asks nothing (C32 eighth Expert Hour, item 1). A changed meter ends the
        journey on the `prepayment` exit. Life on the meter (debt recovered from top-ups) is not
        recovered from the weekly deductions `_read_meter_recoveries` posts."""
        finding = (None if self.prepayment_suitability is None
                   else self.prepayment_suitability(journey.account_id, on))
        gate = _gate.may_take(_gate.EnforcementAction.CONSENT_PPM_OFFER, _gate.EnforcementCase(
            account_id=journey.account_id, as_of=on, suitability=finding,
            own_hold=(self.own_holds is not None
                      and self.own_holds.is_protected(journey.account_id, on)),
            breathing_space=bool(view.get("moratorium_active")),
            arrangement_offered=_arrangement_answered(journey),
            # What the desk holds is the meters it moved. No payment-method read reaches it, so a
            # household that prepaid before it joined reads False: a GAP, named in the commons s.5.
            on_prepayment=journey.account_id in self._meters,
            supply_ended_on=self._supply_ended.get(journey.account_id),
            self_disconnection_watch=(None if self.self_disconnection_watch is None
                                      else self.self_disconnection_watch(journey.account_id, on))))
        if not gate.permitted:
            journey.enter(PREPAYMENT_WITHHELD, on, gate.reason, view)
            return
        debt = view.get("undisputed_overdue_gbp") or 0.0
        days = view.get("max_days_overdue") or 0
        # A desk with no seam cannot reach here: the gate's 27.8 column needs an answered
        # arrangement offer, and only the seam answers one (C32 tenth pass, item 5).
        answer = self._plan_offers.request_prepayment_move(
            journey.account_id, on.isoformat(), debt, days // 30)
        journey.enter(PREPAYMENT_OFFERED, on, "prepayment meter offered by Consent (SLC 28.22)",
                      view, meter_moved=answer["moved"], move_reason=answer["reason"])
        if answer["moved"]:
            self._meters[journey.account_id] = [on, debt, 0, 0.0]
            self._note_meter_fitted(journey.account_id, on)
            journey.enter(PREPAYMENT, on, answer["reason"], view)
            journey.exit = PREPAYMENT

    def walked_through(self, account_id: str) -> Optional[dt.date]:
        """The last day this account's journey has been walked through, or None before any walk."""
        return self._through.get(account_id)

    def late_credit_record(self) -> dict:
        """How often a dunning step was lawful when issued and a credit posted later, value-dated on
        or before it, has since cleared it: `steps_cleared_after_issue` over every dunning step this
        desk issued (the stages `dunning_of_a_cleared_debt` judges). Read after the last walk."""
        from company.compliance.domain_invariants import _NON_DUNNING_JOURNEY_STAGES
        issued = sum(1 for j in self.journeys() for s in j["stages"]
                     if s["stage"] not in _NON_DUNNING_JOURNEY_STAGES)
        cleared = self.steps_cleared_after_issue
        return {"steps_cleared_after_issue": len(cleared), "dunning_steps_issued": issued,
                "accounts": len({r["account_id"] for r in cleared}), "rows": list(cleared)}

    def journeys(self) -> List[dict]:
        """Every journey this desk has recorded, closed first then open, as plain records."""
        return [j.as_record() for j in self._closed] + [
            self._open[a].as_record() for a in sorted(self._open)]

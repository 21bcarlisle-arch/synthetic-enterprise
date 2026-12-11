"""Company Layer — SIM/Company Interface Seam.

Formal boundary between the simulation and the company layer. The company
layer must only access simulation data through these methods — it cannot
read simulation internals directly.

Phase 8a: stub implementations that return sensible defaults. The point is
to establish the boundary so future company-layer work always goes through
this seam, not to import simulation internals directly.

When the functional separation is built (later phase), these stubs will be
replaced with real implementations that call the simulation layer.
"""

import datetime as dt
import os
from typing import Any, Optional

from company.crm.churn_model import estimate_churn_probability
from company.crm.enriched_churn_estimate import enriched_churn_estimate
from company.crm.payment_behaviour_analytics import BehaviourScore
from company.pricing.tariff_engine import CompanyTariffEngine


class FlexVenueUnreachable(RuntimeError):
    """This seam holds no flex counterparty clock, so no enrolment can be
    answered at all.

    RAISED RATHER THAN FALLING BACK TO THE SENDER'S `as_of`, which is the
    obvious convenience and is the defect `sim.flex_dispatch` names in its own
    registration-desk comment: a window-closed refusal keyed on a timestamp the
    SENDER controls is a refusal the sender can switch off. An unavailable
    counterparty is a FAILED crossing, not a silently accepted one (R15
    fail-silent).
    """


class _FlexEnrolmentDesk:
    """The flex enrolment exchange as the SEAM runs it: the company's book on
    one side, the counterparty's registration desk on the other, and BYTES in
    between.

    TWO BOOKS IN ONE OBJECT, AND NEITHER READS THE OTHER. `_book` is the
    COMPANY's (`FlexEnrolmentBook`): what it asked for, and the only admissible
    evidence that an acceptance describes its own offer. `_venue_desk` is the
    COUNTERPARTY's (`VenueRegistrations`): who is registered here. They sit in
    one process because this seam's counterparty is a mock, which is precisely
    the thing EP6 exists to make invisible to the company -- so the company's
    view of the exchange is exactly what came back off the wire, and nothing on
    this class's public surface hands out the venue's book
    (`tests/company/interfaces/test_sim_interface.py::
    test_the_seam_publishes_no_door_onto_the_VENUES_OWN_book`).

    THE VENUE CLOCK IS WORLD STATE, held here and never accepted from the
    caller: a real venue timestamps the enrolments it receives and the company
    has no say in it. A seam built without one refuses to answer
    (`FlexVenueUnreachable`) instead of judging the window on the sender's own
    clock.

    SO IS THE VENUE'S BOOK, WHICH IS WHY IT IS NOW INJECTABLE (EP6 pass 57).
    Minting `VenueRegistrations` in here made the counterparty's state be born
    inside a COMPANY module and die with the seam object, so nothing else in
    the world could consult it -- and the world's dispatch legs must, or a unit
    nobody registered stays dispatchable. `venue_desk` lets the layer that
    holds the world (the harness) own that book and hand the same one to the
    venue's dispatch emitters. Injecting it changes nothing the company can
    reach: this class still publishes no door onto it, and `venue_desk=None`
    keeps the previous behaviour for every caller that has no world to speak
    of.
    """

    def __init__(self, venue_clock=None, venue_desk=None):
        self._venue_clock = venue_clock
        self._book = None
        self._venue_desk = venue_desk

    def _open(self):
        # Deferred: keeps `sim.flex_dispatch` (numpy, the whole dispatch model)
        # off this module's import path, matching how LiveSimInterface reaches
        # its price history.
        if self._book is None:
            from company.market.flex_participation import FlexEnrolmentBook
            from sim.flex_dispatch import VenueRegistrations
            self._book = FlexEnrolmentBook()
            if self._venue_desk is None:
                self._venue_desk = VenueRegistrations()
        return self._book

    def enrol(self, enrolment, *, as_of):
        """Leg 1 out, leg 2 back: encode, hand to the venue, read the answer
        against our OWN submission. Every step is the shipped one -- the
        company's encoder, the venue's independent decoder, the company's
        outcome reader -- so a green result here is the round trip and not a
        handshake with a fixture."""
        from sim.flex_dispatch import answer_enrolment

        if self._venue_clock is None:
            raise FlexVenueUnreachable(
                "this SimInterface holds no flex venue clock, so there is no counterparty to "
                "register with -- build it with `venue_clock=` (the WORLD's read time). "
                "Answering on the submitter's own `as_of` would make WINDOW_ALREADY_CLOSED a "
                "refusal the submitter can switch off"
            )
        book = self._open()
        wire = book.submit_enrolment(enrolment, as_of=as_of)
        answer = answer_enrolment(
            wire, venue_clock=self._venue_clock, registrations=self._venue_desk
        )
        return book.observe_outcome(answer)

    def references(self) -> tuple:
        """Every venue reference this company holds. Empty until something is
        accepted -- and empty is not "no venue": a refusal RAISED."""
        if self._book is None:
            return ()
        return self._book.registered_references()

    def awaiting_answer(self) -> tuple:
        if self._book is None:
            return ()
        return self._book.awaiting_answer()

    def company_book(self):
        """The COMPANY'S own enrolment book, or None if nothing was ever asked.

        THE VENUE'S BOOK IS THE ONE THIS SEAM MAY NOT PUBLISH, and this is the
        other one: what WE submitted and what came back to us, which is company
        state by construction and was already reachable field-by-field through
        `references()`. It is handed out whole because a caller reading its own
        feed needs the registrations, not just the reference strings -- a
        reference cannot say which window we made ourselves available over
        (`FlexEnrolmentBook.observe_feed`, EP6 pass 64).

        None rather than an empty book when nothing was asked, so a caller
        cannot quietly treat "this seam never enrolled" as "this company holds
        no registrations" -- one is a seam that was never used and the other is
        a company that was refused.
        """
        return self._book


class UnpublishedSettlementRun(LookupError):
    """A settlement run was asked for before Elexon had published it."""


class SettlementRunFeed:
    """The supplier's settlement runs per delivery month, as Elexon publishes them (EP5 step 2).

    A real supplier is sent its settled cost per run (SF/R1/R2/R3/RF) for its whole book, per BM
    unit and GSP group, not per meter point, and each run arrives on its timetabled date. This feed holds
    the world's revision log (`simulation.settlement_run_series.build_settlement_revision_log`)
    and answers only for runs published on or before the date asked about. Asking for a run not
    yet published raises `UnpublishedSettlementRun`, by name: the close would otherwise book the
    final cost fourteen months before any supplier could know it.

    `events_by_month` is `{"YYYY-MM": [event, ...]}`, each event carrying `run`,
    `publication_date` and `value`. Knowledge: `docs/market_research/
    elexon_settlement_run_timetable_verified.md`, "What the initial run's volume is".
    """

    def __init__(self, events_by_month):
        self._runs = {
            month: tuple(
                (str(e.run), e.publication_date, float(e.value))
                for e in sorted(events, key=lambda e: e.publication_date)
            )
            for month, events in events_by_month.items()
        }

    def months(self) -> list[str]:
        return sorted(self._runs)

    def published(self, month: str, as_of: dt.date) -> list[dict]:
        """The runs for `month` published by `as_of`, oldest first. Empty before the first."""
        return [
            {"run": run, "published_on": day.isoformat(), "cost": value}
            for run, day, value in self._runs.get(month, ())
            if day <= as_of
        ]

    def run_cost(self, month: str, run: str, as_of: dt.date) -> float:
        """One run's figure for `month`, refused if it was not published by `as_of`."""
        for name, day, value in self._runs.get(month, ()):
            if name == run:
                if day > as_of:
                    raise UnpublishedSettlementRun(
                        f"{run} for {month} is published on {day.isoformat()}, after "
                        f"{as_of.isoformat()}: no supplier holds it yet")
                return value
        raise KeyError(f"no {run} run for {month} in the feed")


def _settlement_read(feed, book_id: str, period: str, as_of) -> dict[str, Any]:
    """`get_settlement_data`'s one body: the book's runs for `period`'s month as at `as_of`."""
    month = period[:7]
    if feed is None:
        return {"book_id": book_id, "period": month, "available": False,
                "reason": "no settlement run feed attached: the world sent no runs"}
    if as_of is None:
        return {"book_id": book_id, "period": month, "available": False,
                "reason": "as_of is required: a read without a date could reach unpublished runs"}
    as_of = as_of if isinstance(as_of, dt.date) else dt.date.fromisoformat(str(as_of)[:10])
    runs = feed.published(month, as_of)
    return {
        "book_id": book_id, "period": month, "as_of": as_of.isoformat(), "available": bool(runs),
        "runs": runs,
        "latest_run": runs[-1]["run"] if runs else None,
        "cost": runs[-1]["cost"] if runs else None,
    }


class SimInterface:
    """Formal interface between the company layer and the simulation.

    All methods raise NotImplementedError in the base class. Use
    StubSimInterface for testing and development until functional separation
    is built.
    """

    def get_settlement_data(self, book_id: str, period: str, as_of=None) -> dict[str, Any]:
        """What had settlement charged the book for this delivery month, as at `as_of`?

        book_id: the book. Elexon settles a supplier per BM unit, not per meter point.
        period: ISO date ('YYYY-MM-DD'); its month is the delivery month.
        Returns `{book_id, period, as_of, available, runs, latest_run, cost}` with only the
        runs published by `as_of` (`SettlementRunFeed`), or `available: False` with a reason.
        """
        raise NotImplementedError

    def get_forward_price(self, fuel: str, as_of: str, term_months: int = 12) -> float:
        """What forward price would the company estimate for this fuel, on the day `as_of`?

        fuel: 'electricity' or 'gas'
        as_of: ISO date of the DECISION. It is the information cutoff: nothing on or after it is
            read. Named `delivery_date` until 10 Dec 2026, which invited a caller to pass a future
            delivery start and read the spot in between (stochastic-model page E.3, point 2).
        term_months: contract duration (default 12); longer terms command a term-structure premium
        Returns: forward price in £/MWh
        """
        raise NotImplementedError

    def get_customer_status(self, account_id: str) -> str:
        """Is this customer still on supply?

        Returns: 'active', 'churned', or 'unknown'
        """
        raise NotImplementedError

    def get_payment_method(self, account_id: str, fuel: str = "electricity",
                           as_of: str | None = None) -> str:
        """How does this customer pay? 'direct_debit', 'standard_credit' or 'prepayment'.

        OBSERVABLE, and among the least arguable things on this seam: a supplier SET THIS
        ARRANGEMENT UP. The mandate was signed with it, it bills against it, it prices for it --
        payment method is a column on the published tariff table, and Ofgem's own cap is set
        per payment method. A supplier that could not see its own payment channels could not bill.

        It crosses BECAUSE R1 needs it to. `simulation/household_segments.py` now gives renewal
        engagement an antecedent in this field (Ofgem CIM w6: standard credit 5.7%, prepayment
        3.1%, against a 5.3% base), which made engagement recoverable in the world -- held-out
        +0.1192 against a null of 0.0403, where the pre-PB4 world scored -0.0106 and did not
        clear. A trait that is learnable in the world and invisible at the wall satisfies the
        letter of R1's claim and none of its point: the company would face a world it could in
        principle learn from and still have nothing to learn it with.

        `as_of` (PB8 L2): on that date. A household whose DD the supplier had stopped by then pays
        on receipt, which is standard credit. Without it, the arrangement the account was set up on.

        Returns: one of 'direct_debit', 'standard_credit', 'prepayment'.
        """
        raise NotImplementedError

    def get_gas_charging_area(self, account_id: str) -> str | None:
        """The gas distribution charging area (LDZ) of this account's gas supply point, or None.

        OBSERVABLE: a supplier holds the MPRN, and the MPRN's LDZ comes with it. It crosses because
        the bill's gas CV is the published daily value for THAT area (SI 1996/439; C6 of
        `docs/market_research/a_gas_read_is_a_volume_and_the_bill_converts_it.md`), and the ONS
        region is not the area (London is NT, SE and EA). None where the supply point has no area
        on the transporters' list (mostly off-grid). The five independent networks (LC, LO, LS, LT,
        LW) come back as their own codes, which carry no published CV.
        """
        raise NotImplementedError

    def notify_churn(
        self,
        account_id: str,
        event_date: str,
        *,
        reason: str = "non-renewal",
        sim_churn_probability = None,
        company_churn_estimate = None,
    ) -> None:
        """Notify that a customer has left supply.

        account_id: customer identifier
        event_date: ISO date string of the churn event
        reason: human-readable departure reason (default: non-renewal)
        sim_churn_probability: SIM ground-truth churn probability at this renewal
        company_churn_estimate: company observable-data estimate at this renewal
        """
        raise NotImplementedError

    def notify_acquisition(
        self,
        account_id: str,
        event_date: str,
        *,
        channel: str = "market-acquisition",
        predecessor_id = None,
    ) -> None:
        """Notify that a new customer has been activated.

        account_id: customer identifier
        event_date: ISO date string of the activation
        channel: acquisition channel (e.g. home-move-win, market-acquisition)
        predecessor_id: account_id of the account that churned, if applicable
        """
        raise NotImplementedError

    def get_churn_estimate(
        self,
        account_id: str,
        old_rate_gbp_per_mwh: float,
        new_rate_gbp_per_mwh: float,
        tenure_years: float,
        annual_consumption_kwh: float = 0.0,
        *,
        bill_shock_count: int = 0,
        behaviour_score: Optional[BehaviourScore] = None,
        satisfaction_score: Optional[float] = None,
    ) -> float:
        """Company observable-data churn probability estimate for a renewal.

        Combines rate-sensitivity model with payment-behaviour signals (Phase NC).
        Returns max(rate_model, payment_behaviour_model), capped at 0.95.
        All inputs are company observables -- no SIM internals.
        Returns: estimated churn probability in [0.0, 0.95]
        """
        raise NotImplementedError

    def enrol_flex(self, enrolment, *, as_of) -> Any:
        """Submit a flexibility offer into a venue and read the venue's ANSWER
        (COMPANY -> WORLD -> COMPANY).

        W1_9 (L1) / EP6. `enrolment` is an
        `interface.contracts.flex_observable_seam.FlexEnrolment` (the company's
        OWN participation-size decision + declared window) and `as_of` is the
        COMPANY'S submission clock -- never the venue's, which is a world fact
        this side of the seam may not supply.

        Returns the venue's `FlexEnrolmentOutcome`, carrying the reference IT
        minted. Raises `FlexEnrolmentRefused` when the venue understood and
        declined, so a rejected registration can never read as a quiet absence
        of flex; `FlexVenueUnreachable` when this seam has no counterparty to
        ask at all.

        WHAT THIS IS NOT ANY MORE. Until EP6 pass 54 this returned the REQUEST
        envelope -- the company's own outbound message handed straight back to
        it -- so "did the venue register us?" had no answer anywhere in the
        build, and the venue went on dispatching a `unit_id` keyword default
        nobody had enrolled. A door that returns your own question is not a
        crossing.
        """
        raise NotImplementedError

    def flex_enrolment_book(self):
        """This company's own flex enrolment book (EP6 pass 64) -- the standing
        a caller checks its dispatch and settlement feeds against.

        Declared on the base for the reason `enrol_flex` is: an implementation
        that silently lacked it would send its caller back to the unchecked
        module-level reader, which is the hole this method exists to close.
        """
        raise NotImplementedError

    def get_flex_settlement_lines(self, unit_id: str) -> list:
        """The unit's OBSERVABLE flex settlement lines (WORLD -> COMPANY).

        W1_9 (L1). Returns a list of
        `interface.contracts.flex_observable_seam.FlexSettlementWallResponse`
        -- metered delivery + utilisation payment off the settlement statement.
        OBSERVABLE ONLY: never the SIM's true baseline or true system need. The
        company's inference of WHEN flex is worth bidding lives on the far side
        of this seam (`company/market/flex_participation.py`), driven by the
        observed price, never by anything read here.
        """
        raise NotImplementedError

    def answer_plan_offer(self, account_id: str, offered_on, debt: float, *,
                          offer: Optional[dict] = None) -> dict:
        """The household's answer to a payment-arrangement offer (WORLD -> COMPANY, atom EP4).

        OBSERVABLE: a supplier that offers an arrangement (SLC 27.8) learns in that conversation
        whether the household agrees and at what instalment. Never why, nor what it could really
        afford. Returns ``{"accepted": bool | None, "instalment": float | None, "reason": str}``, the
        instalment in the account's billing currency;
        ``accepted`` None means the world cannot answer, and ``reason`` says why.

        ``offer`` is what the household is told, in the supplier's own terms: None is an
        arrangement with the instalment left to the household; ``{"kind": "repayment_plan",
        "monthly_gbp": x}`` names the instalment; ``{"kind": "lower_payment", "monthly_gbp": x,
        "usual_monthly_gbp": y, "months": n}`` and ``{"kind": "pause", "months": n}`` are the other
        two shapes the world answers (`simulation/plan_offer_response.py`).
        """
        raise NotImplementedError

    def request_prepayment_move(self, account_id: str, requested_on, debt: float,
                                months_outstanding: int) -> dict:
        """Ask for this account's meter to be changed to prepayment to recover its debt, by the
        household's explicit Consent (WORLD -> COMPANY, atom W2_42).

        OBSERVABLE: a supplier that asks learns whether the meter is changed, and the reason the
        conversation gives. Never the household's vulnerability state, nor why it declined.
        Returns ``{"moved": bool, "reason": str}``; ``debt`` is in the account's billing currency.
        Consent is the only route this door takes: an involuntary move is never automated.
        """
        raise NotImplementedError

    def ask_prepayment_suitability(self, account_id: str, asked_on) -> dict:
        """Ask the household the safe-and-reasonably-practicable questions (WORLD -> COMPANY, W2_43).

        OBSERVABLE: a supplier that asks learns what the household SAYS, question by question, as
        ``{"answers": {question: bool | None} | None, "reason": str}``: True a ground applies, None
        not answered. ``answers`` None means no conversation took place. Never the household's
        circumstances themselves, nor whether it held one back (commons s.5, "The S&RP conversation").
        """
        raise NotImplementedError

    def get_meter_supply_events(self, account_id: str, through) -> dict:
        """What this account's smart prepayment meter has reported by `through` (WORLD -> COMPANY,
        W2_43): ``{"interruptions": [{"on": iso date}] | None, "top_ups": list | None,
        "top_ups_reason": str, "on_meter": bool, "reason": str}``. Each interruption is one the
        meter logged because its credit ran out (SLC 27A.9). OBSERVABLE: a smart PPM reports these
        to its supplier. ``interruptions`` None means the seam cannot report; an empty list on an
        account with no meter is a door that answers. Never why, nor the household's state."""
        raise NotImplementedError

    def get_meter_recoveries(self, account_id: str, moved_on, debt: float, through) -> list[dict]:
        """Each weekly deduction from top-ups that fell due after the meter was changed for debt
        and by `through`, as ``{"due": iso date, "amount_gbp": x}`` (WORLD -> COMPANY). OBSERVABLE:
        a supplier sees the money its meter collects. Empty while no meter was changed."""
        raise NotImplementedError

    def suspend_deduction(self, account_id: str, after, reason: str) -> dict:
        """COMPANY -> WORLD (C37): the supplier pauses the debt deduction its meter takes, so none
        falls due after `after` (SLC 27.8A(d)(iv)); the debt stays owed. ``{"suspended": bool,
        "reason": str}``. The supplier's own act on its own meter; nothing about the household
        crosses back."""
        raise NotImplementedError

    def get_plan_instalments(self, account_id: str, agreed_on, through) -> list[dict]:
        """Each instalment of an agreed plan that fell due after `agreed_on` and by `through`, as
        ``{"due": iso date, "paid": bool}`` -- what the supplier's own collection records show.
        Nothing after `through` crosses."""
        raise NotImplementedError

    def send_contact(self, account_id: str, sent_on, instrument: str) -> dict:
        """The supplier writes to a household (COMPANY -> WORLD, atom W2_39).

        `instrument` is the kind of contact the supplier chose to send. What comes back is only
        what a sender knows: whether it went. ``{"sent": bool, "reason": str}``. Whether it woke
        anybody is never answered here; the supplier learns that the way a real one does, from
        who later chose and what they chose.
        """
        raise NotImplementedError


class StubSimInterface(SimInterface):
    """Stub implementation for testing and development.

    Returns sensible defaults for all interface methods. Tracks notify calls
    so tests can assert on them.
    """

    def __init__(self, *, flex_venue_clock=None, flex_registrations=None, settlement_runs=None):
        self._settlement_runs = settlement_runs
        self._churn_notifications: list[dict] = []
        self._acquisition_notifications: list[dict] = []
        self._retention_notifications: list[dict] = []
        self._customer_statuses: dict[str, str] = {}
        self._payment_methods: dict[str, str] = {}
        self._flex_desk = _FlexEnrolmentDesk(flex_venue_clock, flex_registrations)

    def get_settlement_data(self, book_id: str, period: str, as_of=None) -> dict[str, Any]:
        return _settlement_read(self._settlement_runs, book_id, period, as_of)

    def get_forward_price(self, fuel: str, as_of: str, term_months: int = 12) -> float:
        defaults = {"electricity": 120.0, "gas": 50.0}
        return defaults.get(fuel, 100.0)

    def get_customer_status(self, account_id: str) -> str:
        return self._customer_statuses.get(account_id, "active")

    def get_payment_method(self, account_id: str, fuel: str = "electricity",
                           as_of: str | None = None) -> str:
        """Settable, defaulting to direct debit -- the majority channel (72% electricity).

        A stub that returned a FIXED method for every account would make every test of a
        payment-method-conditioned decision pass while proving the decision never varies, which is
        the exact failure this seam exists to make visible. So it is a dict a test can populate.
        """
        return self._payment_methods.get(account_id, "direct_debit")

    def get_gas_charging_area(self, account_id: str) -> str | None:
        return None

    def notify_churn(self, account_id, event_date, *, reason="non-renewal",
                 sim_churn_probability=None, company_churn_estimate=None):
        self._churn_notifications.append({
            "account_id": account_id, "event_date": event_date,
            "reason": reason, "sim_churn_probability": sim_churn_probability,
            "company_churn_estimate": company_churn_estimate,
        })
        self._customer_statuses[account_id] = "churned"

    def notify_acquisition(self, account_id, event_date, *, channel="market-acquisition",
                       predecessor_id=None):
        self._acquisition_notifications.append({
            "account_id": account_id, "event_date": event_date,
            "channel": channel, "predecessor_id": predecessor_id,
        })
        self._customer_statuses[account_id] = "active"


    def get_churn_estimate(
        self,
        account_id: str,
        old_rate_gbp_per_mwh: float,
        new_rate_gbp_per_mwh: float,
        tenure_years: float,
        annual_consumption_kwh: float = 0.0,
        *,
        bill_shock_count: int = 0,
        behaviour_score: Optional[BehaviourScore] = None,
        satisfaction_score: Optional[float] = None,
    ) -> float:
        return enriched_churn_estimate(
            old_rate_gbp_per_mwh, new_rate_gbp_per_mwh, tenure_years, annual_consumption_kwh,
            bill_shock_count=bill_shock_count,
            behaviour_score=behaviour_score,
            satisfaction_score=satisfaction_score,
        )

    def notify_retention_attempt(self, account_id, event_date, company_churn_estimate, discount_pct, outcome='pending'):
        self._retention_notifications.append({
            'account_id': account_id, 'event_date': event_date,
            'company_churn_estimate': company_churn_estimate,
            'discount_pct': discount_pct, 'outcome': outcome,
        })

    def enrol_flex(self, enrolment, *, as_of) -> Any:
        return self._flex_desk.enrol(enrolment, as_of=as_of)

    def answer_plan_offer(self, account_id, offered_on, debt, *, offer=None) -> dict:
        return {"accepted": None, "instalment": None,
                "reason": "stub seam: no household behind it to answer"}

    def request_prepayment_move(self, account_id, requested_on, debt, months_outstanding) -> dict:
        return {"moved": False, "reason": "stub seam: no household behind it to answer"}

    def ask_prepayment_suitability(self, account_id, asked_on) -> dict:
        return {"answers": None, "reason": "stub seam: no household behind it to answer"}

    def get_meter_supply_events(self, account_id, through) -> dict:
        return {"interruptions": None, "top_ups": None, "top_ups_reason": "stub seam",
                "on_meter": False, "reason": "stub seam: no meter behind it to report"}

    def get_meter_recoveries(self, account_id, moved_on, debt, through) -> list[dict]:
        return []

    def suspend_deduction(self, account_id, after, reason) -> dict:
        return {"suspended": False, "reason": "stub seam: no meter behind it to pause"}

    def get_plan_instalments(self, account_id, agreed_on, through) -> list[dict]:
        return []

    def send_contact(self, account_id, sent_on, instrument) -> dict:
        return {"sent": False, "reason": "stub seam: no household behind it to receive"}

    def get_flex_settlement_lines(self, unit_id: str) -> list:
        # Stub: no flex settlement feed.
        # The real settlement lines are produced SIM-side by
        # sim.flex_dispatch.emit_settlement_lines and measured by the harness.
        return []

    @property
    def flex_registrations(self) -> tuple:
        """The venue references this company holds -- the only registrations it
        has standing to be dispatched against.

        Replaces `flex_enrolments`, which handed back the company's own OUTBOUND
        envelopes: a list of things we said, published as if it were a list of
        things that happened."""
        return self._flex_desk.references()

    @property
    def flex_awaiting_answer(self) -> tuple:
        """Enrolments submitted and not yet answered -- what a real party
        chases. A response-driven company could not produce this list."""
        return self._flex_desk.awaiting_answer()

    def flex_enrolment_book(self):
        """This company's own flex enrolment book -- see
        `_FlexEnrolmentDesk.company_book`. A METHOD and not a property beside
        its two neighbours, deliberately: those read out a value, this hands
        over the live object a caller then reads its feed against."""
        return self._flex_desk.company_book()

    @property
    def churn_notifications(self) -> list[dict]:
        return list(self._churn_notifications)

    @property
    def acquisition_notifications(self) -> list[dict]:
        return list(self._acquisition_notifications)

    @property
    def retention_notifications(self) -> list[dict]:
        return list(self._retention_notifications)


class LiveSimInterface(SimInterface):
    """Live SimInterface — company makes all decisions from observable data only.

    Observability audit (Phase 12e) — every value the company receives:

    get_forward_price(fuel, as_of, term_months=12)
        OBSERVABLE. Calls CompanyTariffEngine which reads Elexon spot price
        history and NBP TTF proxy — both available to any market participant.
        Uses a 120-day rolling mean + risk premium + term-length premium (Phase 48a).
        No SIM forward curve internals accessed.

    monthly_wholesale_prices(fuel, *, as_of)
        OBSERVABLE. The same published price history `get_forward_price` reads, as one mean
        per calendar month, for the months complete before `as_of` only.

    get_settlement_data(book_id, period, as_of)
        OBSERVABLE — the runs Elexon had published for the book by `as_of`, from the
        `SettlementRunFeed` the world attached; refuses by name with no feed or no date.

    get_customer_status(account_id)
        STUB — hardcoded "active". In production would be observable (CRM).

    get_payment_method(account_id, fuel="electricity")
        OBSERVABLE — the supplier's own billing arrangement. It set the mandate up, bills
        against it, and prices for it; Ofgem's cap is itself set per payment method. Reads
        the world's household channel because that is where the book is drawn, not because
        any SIM internal is being reached for: the value is one a real supplier holds on its
        own customer record.

    notify_churn(..., sim_churn_probability, company_churn_estimate)
        sim_churn_probability: SIM INTERNAL — passed in for divergence audit
        only. The company stores but does NOT use this value to make decisions.
        company_churn_estimate: OBSERVABLE — derived from rate change % and
        tenure, both known to the company.

    notify_acquisition(..., channel, predecessor_id)
        OBSERVABLE — company records its own customer onboarding events.

    notify_retention_attempt(..., company_churn_estimate, discount_pct)
        OBSERVABLE — company records its own retention decisions.

    get_churn_estimate(account_id, old_rate, new_rate, tenure_years)
        OBSERVABLE — estimate_churn_probability() uses only rate change % and
        customer tenure. No SIM bill-shock model parameters accessed.

    _load_price_records(fuel)
        Uses sim.cache_store / sim.system_prices_history as a data access
        layer for Elexon/NBP data. The UNDERLYING DATA is observable (public
        market data); the access path goes through SIM modules as an
        infrastructure convenience, not for SIM internals.
    """

    def __init__(self, *, flex_venue_clock=None, flex_registrations=None, household_plans=None,
                 contacts_received=None, settlement_runs=None):
        from company.crm.event_log import CompanyEventLog
        # The world's settlement runs (`SettlementRunFeed`); read only through its as-of bound.
        self._settlement_runs = settlement_runs
        # The world's record of what reached each household
        # (`simulation.contact_response.ContactsReceived`). Written here, never read company-side.
        self._contacts_received = contacts_received
        # The world's book of agreed plans (`simulation.plan_offer_response.HouseholdPlanBook`):
        # a yes answered here is recorded there, so the world's other repayment route knows the
        # arrears are being repaid through the plan. Never read company-side.
        self._household_plans = household_plans
        self._engine = CompanyTariffEngine()
        self._price_cache: dict[str, list[dict]] = {}
        self._event_log = CompanyEventLog()
        self._flex_desk = _FlexEnrolmentDesk(flex_venue_clock, flex_registrations)

    @property
    def event_log(self):
        return self._event_log

    def _load_price_records(self, fuel: str) -> list[dict]:
        if fuel not in self._price_cache:
            if fuel == "electricity":
                from sim.cache_store import get_cached_prices
                from sim.system_prices_history import get_system_prices_range
                records = get_cached_prices("2015-11-07", "2025-06-07")
                if records is None:
                    records = get_system_prices_range("2015-11-07", "2025-06-07")
                self._price_cache[fuel] = records
            elif fuel == "gas":
                from sim.gas_prices_history import load_nbp_history
                self._price_cache[fuel] = load_nbp_history()
            else:
                raise ValueError(f"Unknown fuel: {fuel}")
        return self._price_cache[fuel]

    def monthly_wholesale_prices(self, fuel: str, *, as_of: str) -> dict[str, float]:
        """`{"YYYY-MM": mean price that month}` for every month that ENDED before `as_of`.

        `as_of` is required (stochastic-model page E.3, point 3): with none, this returned the
        whole history, which in a generated world would include the world's future. The month
        holding `as_of` is left out rather than averaged to date, because a part-month mean is a
        different quantity from a month's mean and a caller differencing the two would not know.
        """
        cutoff = as_of[:7]
        by_month: dict[str, list[float]] = {}
        for r in self._load_price_records(fuel):
            month = r["settlementDate"][:7]
            if month < cutoff:
                by_month.setdefault(month, []).append(float(r["systemSellPrice"]))
        return {ym: sum(v) / len(v) for ym, v in sorted(by_month.items())}

    def get_forward_price(self, fuel: str, as_of: str, term_months: int = 12) -> float:
        records = self._load_price_records(fuel)
        return self._engine.get_forward_price(fuel, as_of, records, term_months=term_months)

    def get_settlement_data(self, book_id: str, period: str, as_of=None) -> dict[str, Any]:
        return _settlement_read(self._settlement_runs, book_id, period, as_of)

    def get_customer_status(self, account_id: str) -> str:
        return "active"

    def get_payment_method(self, account_id: str, fuel: str = "electricity",
                           as_of: str | None = None) -> str:
        """The customer's own billing arrangement. See the observability audit above.

        Deferred import, matching how this class reaches its price history: it keeps
        `simulation.household_segments` off this module's import path for every consumer that
        never asks about payment.

        REFUSES A LOOKUP WITH NO ACCOUNT, rather than answering direct debit (PB6 EH-5,
        2026-09-30). This used to fall to the majority channel on any exception, on the argument
        that a broken CRM record is still a billed customer. But this world models no CRM miss:
        every string id resolves, so the only thing the fallback could ever catch was a caller
        passing no id at all. It answered that silently, and the answer entered the engagement
        ledger as a direct-debit renewal. Its own control never reached it either: `None` on the
        electricity leg resolves through the ordinary draw, and that draw happens to be direct
        debit. If a CRM miss is ever modelled, it gets its own path and its own count here.
        """
        if not isinstance(account_id, str) or not account_id:
            raise ValueError(
                f"get_payment_method({account_id!r}): not an account id. A supplier holds a "
                "payment method for every account it bills, so a lookup with no account is a "
                "caller defect, not a CRM miss -- refusing rather than booking it as direct debit")
        from simulation.household_segments import payment_channel_for_customer
        drawn = payment_channel_for_customer(account_id, fuel).value
        if as_of is None or drawn != "direct_debit":
            return drawn
        # PB8 L2: the supplier's own collections desk may have stopped this DD, and told the
        # household. Asked of the run's board, cut at `as_of`, so nothing after the date leaks in.
        # REFUSES with no board rather than answering the drawn method: a date was asked about, and
        # "direct debit" would be a claim that no stop had happened, which nothing here checked.
        from simulation.arrears_engine import PAY_ON_RECEIPT_METHOD
        from simulation.dd_collection_book import active_stop_notice_board
        from simulation.household import household_of
        board = active_stop_notice_board()
        if board is None:
            raise ValueError(
                f"get_payment_method({account_id!r}, as_of={as_of!r}): no run has installed a DD "
                "stop-notice board, so whether the supplier had stopped this DD by then cannot be "
                "said. Ask without as_of for the arrangement the account was set up on.")
        # The gas leg is the one the run BILLED, asked of the board, not `household + "g"`: a
        # gas-only household's only leg has no suffix, so spelling it missed every such stop.
        supply_point = (board.supply_point_billed(household_of(account_id), "gas")
                        if fuel == "gas" else account_id)
        if supply_point is not None and board.notice_as_of(supply_point, as_of) is not None:
            return PAY_ON_RECEIPT_METHOD
        return drawn

    def get_gas_charging_area(self, account_id: str) -> str | None:
        """The LDZ of the account's gas supply point, from the home's output area. See the base class.

        Raises for an account the world drew no home for: a supplier holds an area for every point it
        bills, so an unknown id is a caller defect and is not booked as 'no area'."""
        from sim.ldz_calorific_value import ldz_for_output_area
        from simulation.live_population import live_drawn_households
        homes = live_drawn_households()
        if account_id not in homes:
            raise ValueError(f"get_gas_charging_area({account_id!r}): the world drew no home under "
                             "that id, so its charging area cannot be said")
        return ldz_for_output_area(homes[account_id].output_area)

    def notify_churn(self, account_id, event_date, *, reason="non-renewal",
                 sim_churn_probability=None, company_churn_estimate=None):
        from company.crm.event_log import ChurnEvent
        self._event_log.record_churn(ChurnEvent(
            customer_id=account_id,
            event_date=event_date,
            reason=reason,
            sim_churn_probability=sim_churn_probability,
            company_churn_estimate=company_churn_estimate,
        ))

    def notify_acquisition(self, account_id, event_date, *, channel="market-acquisition",
                       predecessor_id=None):
        from company.crm.event_log import AcquisitionEvent
        self._event_log.record_acquisition(AcquisitionEvent(
            customer_id=account_id,
            event_date=event_date,
            channel=channel,
            predecessor_id=predecessor_id,
        ))


    def notify_retention_attempt(self, account_id, event_date, company_churn_estimate, discount_pct, outcome='pending'):
        from company.crm.event_log import RetentionEvent
        self._event_log.record_retention(RetentionEvent(
            customer_id=account_id,
            event_date=event_date,
            company_churn_estimate=company_churn_estimate,
            discount_pct=discount_pct,
            outcome=outcome,
        ))

    def get_churn_estimate(
        self,
        account_id: str,
        old_rate_gbp_per_mwh: float,
        new_rate_gbp_per_mwh: float,
        tenure_years: float,
        annual_consumption_kwh: float = 0.0,
    ) -> float:
        return estimate_churn_probability(old_rate_gbp_per_mwh, new_rate_gbp_per_mwh, tenure_years, annual_consumption_kwh)

    def answer_plan_offer(self, account_id, offered_on, debt, *, offer=None) -> dict:
        """The world's answer, reduced to what the conversation tells a supplier. Deferred import,
        as for the price history. While the take-up toggle is off the answer is None with the
        world's named reason (`simulation/plan_offer_response.py`)."""
        from simulation.plan_offer_response import answer_plan_offer
        answer = answer_plan_offer(account_id, offered_on, debt, offer=offer,
                                   agreements=self._household_plans)
        return {"accepted": answer.accepted, "instalment": answer.instalment,
                "reason": answer.reason}

    def request_prepayment_move(self, account_id, requested_on, debt, months_outstanding) -> dict:
        """The world's lawful route, reduced to what the conversation tells a supplier. The
        Consent route never reads the household's vulnerability state, so none is passed."""
        from simulation.payment_method_dynamics import (
            ROUTE_CONSENT,
            PrepaymentForDebtRequest,
            move_to_prepayment_for_debt,
        )
        move = move_to_prepayment_for_debt(
            PrepaymentForDebtRequest(account_id, "account", str(requested_on), ROUTE_CONSENT,
                                     debt, months_outstanding, explicit_consent_recorded=True),
            psr_type_vulnerable=False)
        if self._household_plans is not None:
            # World-side: the offer is counted against the household's hidden state at run end
            # (`consent_offers_to_concealing_households`). Nothing of it returns to the company.
            self._household_plans.record_consent_offer(
                account_id, dt.date.fromisoformat(str(requested_on)), move.moved)
        if move.moved and self._household_plans is not None:
            self._household_plans.record_meter(
                account_id, dt.date.fromisoformat(str(requested_on)), debt)
        return {"moved": move.moved, "reason": move.reason}

    def ask_prepayment_suitability(self, account_id, asked_on) -> dict:
        """The household's answers, from its own hidden state at the run's seed. Only the answers
        and the reason cross; the latent state stays in the world."""
        from simulation.live_population import run_base_seed
        from simulation.payment_method_dynamics import answer_suitability_questions
        said = answer_suitability_questions(account_id, dt.date.fromisoformat(str(asked_on)),
                                            run_base_seed())
        return {"answers": None if said["answers"] is None else dict(said["answers"]),
                "reason": said["reason"]}

    def get_meter_supply_events(self, account_id, through) -> dict:
        """The world's meter book says whether and when the meter changed; the company does not
        tell it. No book: this seam cannot report, said so."""
        if self._household_plans is None:
            return {"interruptions": None, "top_ups": None, "top_ups_reason": "no meter book",
                    "on_meter": False, "reason": "no world book of meters behind this seam"}
        from simulation.live_population import run_base_seed
        from simulation.payment_method_dynamics import meter_supply_events
        through_day = dt.date.fromisoformat(str(through))
        # A meter fitted for debt, or the meter a prepaying household already had when we began to
        # supply it: the supplier knows both of its own meters (energy_vulnerability_observables
        # s.7a).
        since = self._household_plans.reporting_meter_from(account_id)
        if since is not None and since > through_day:
            since = None  # a meter not yet reporting by `through` is not yet a fact
        events = meter_supply_events(account_id, since, through_day, base_seed=run_base_seed())
        return {**events, "reason": "the meter's own reports" if since else "no meter on this account"}

    def get_meter_recoveries(self, account_id, moved_on, debt, through) -> list[dict]:
        from simulation.payment_method_dynamics import meter_recoveries
        fuel = (self._household_plans.fuel_of(account_id) if self._household_plans is not None
                else "electricity")
        # A pause, or the household leaving supply: no deduction falls due after either (EP4 B1d).
        paused = (None if self._household_plans is None
                  else self._household_plans.recovery_ends_after(account_id))
        return meter_recoveries(debt, dt.date.fromisoformat(str(moved_on)),
                                dt.date.fromisoformat(str(through)), fuel, suspended_after=paused)

    def suspend_deduction(self, account_id, after, reason) -> dict:
        if self._household_plans is None:
            return {"suspended": False, "reason": "no world behind this seam holds a meter"}
        if not self._household_plans.suspend_recovery(account_id, dt.date.fromisoformat(str(after))):
            return {"suspended": False, "reason": "no meter was changed on this account by then"}
        return {"suspended": True, "reason": reason}

    def get_plan_instalments(self, account_id, agreed_on, through) -> list[dict]:
        from simulation.plan_offer_response import plan_instalments
        return plan_instalments(account_id, agreed_on, through, agreements=self._household_plans)

    def send_contact(self, account_id, sent_on, instrument) -> dict:
        if self._contacts_received is None:
            return {"sent": False, "reason": "no world behind this seam to receive a contact"}
        self._contacts_received.receive(account_id, sent_on, instrument)
        return {"sent": True, "reason": "sent"}

    def enrol_flex(self, enrolment, *, as_of) -> Any:
        """The SAME exchange the stub runs, deliberately -- one desk, one codec
        pair, one correlation-id grammar. `LiveSimInterface` did not implement
        this method at ALL until EP6 pass 54, so a live company could not enrol
        into a flex venue; the stub's private near-copy was the only sender, and
        it never sent anything."""
        return self._flex_desk.enrol(enrolment, as_of=as_of)

    @property
    def flex_registrations(self) -> tuple:
        return self._flex_desk.references()

    @property
    def flex_awaiting_answer(self) -> tuple:
        return self._flex_desk.awaiting_answer()

    def flex_enrolment_book(self):
        return self._flex_desk.company_book()


def build_sim_interface(
    live: bool = False, *, flex_venue_clock=None, flex_registrations=None
) -> SimInterface:
    """Factory function. Returns LiveSimInterface when live=True (Phase 11a+).

    `flex_venue_clock` is the WORLD's read time for the flex enrolment desk
    (EP6). Left None, `enrol_flex` refuses rather than judging an availability
    window on the submitter's own clock -- so a caller who has no world clock
    gets a failed crossing, never a silently accepted registration.

    `flex_registrations` is the venue's OWN registration book (EP6 pass 57).
    Left None the seam mints a private one, which is right for a caller with no
    world to speak of; a caller that HOLDS the world passes the same book it
    will hand the venue's dispatch emitters, so what the venue registered and
    what the venue is willing to call are one fact rather than two.

    ARCH1 hook (docs/design/ARCH1_FRAME.md §4): if the `SIM_RECORDED_TRACE`
    env var points at a recorded exogenous observable trace, return a
    `RecordedSimInterface` bound to it — the company then replays the expensive
    exogenous world at low memory instead of reconstructing it (~5.67 GB/life),
    so `tournament_runner`'s memory cap stops throttling parallelism. Activation
    is by env var ONLY (no code edit anywhere in the run path or the tournament
    runner); the import is deferred so this factory has no import-time dependency
    on the mock. Every WALL is preserved: the mock is a seam impl (epistemic wall
    intact), replay is blindfold-gated (`observed_at > as_of` -> NOT_KNOWABLE_YET,
    fail-closed) and draws zero RNG.
    """
    trace_path = os.environ.get("SIM_RECORDED_TRACE")
    if trace_path:
        from company.interfaces.recorded_sim_interface import RecordedSimInterface
        return RecordedSimInterface.from_path(trace_path)
    if live:
        return LiveSimInterface(
            flex_venue_clock=flex_venue_clock, flex_registrations=flex_registrations
        )
    return StubSimInterface(
        flex_venue_clock=flex_venue_clock, flex_registrations=flex_registrations
    )


#: B8: what the company may read of one coin-drawn renewal decision -- its own account, the date,
#: which arm its own coin put the household in, the rate it offered, whether the household stayed,
#: how it pays, the bills it sent and the kWh it billed. An ALLOW-list, so a truth field added to the world's row
#: (`simulation.coin_drawn_decision_set`: the world's P(stay) at either offer, the roll) cannot
#: cross by default; it has to be named here.
#: The last three are the positions a save offer may vary by (director, 2026-10-08): the route the
#: account joined by, its days on the default tariff before this decision, and whether it has ever
#: renewed actively. All three are the company's own records of its own account. None where the
#: set cannot say.
HOLDOUT_OBSERVABLE_FIELDS = (
    "account", "decision_date", "arm", "offer_unit_rate", "stayed", "payment_method",
    "monthly_bills", "billed_kwh",
    "acquisition_route", "days_on_default", "ever_actively_renewed",
)


def holdout_decision_observations(world_rows) -> list[dict]:
    """The company's view of a coin-drawn decision set: each row projected onto
    `HOLDOUT_OBSERVABLE_FIELDS`. A row missing one of them is refused by name rather than passed
    short, because an estimator reading a half-filled row would count it in neither arm."""
    out = []
    for row in world_rows:
        missing = [k for k in HOLDOUT_OBSERVABLE_FIELDS if k not in row]
        if missing:
            raise KeyError(f"a holdout decision row lacks the observable(s) {missing}: "
                           "the company cannot see a decision it was not told about")
        out.append({k: row[k] for k in HOLDOUT_OBSERVABLE_FIELDS})
    return out


def supplier_annual_volume_kwh(fuel: str, register_reads, registry_kwh) -> dict:
    """The annual volume the company believes an account uses, from what a supplier holds.

    THE HEDGE'S VOLUME CROSSES HERE, and only these cross: the register reads that ARRIVED --
    (read date, register kWh), the opening read at change of supply among them -- and the annual
    figure the registry handed over at registration. Until 2026-10-11 the world computed the volume
    itself, from the settled fold's true kWh (including months the company billed as estimates)
    and the household's own EV, solar, heat-pump and EPC multipliers, none of which a supplier can
    see (docs/staging/SEAT_FINDING_SEVERAL_CONSUMPTION_FORECASTS_A_WALL_LEAK_IN_HEDGE_VOLUME_AND_THE_CAPITAL_TARGET_IS_115_2026-10-11.md
    section 2).

    Returns {"kwh", "basis", "from", "to"}: an annualised advance where the reads span long enough,
    else the registry figure, else 0.0 with basis "none" -- the caller's existing `> 0` guard
    already declines to hedge a volume nobody holds.
    """
    from company.billing.unread_month_estimate import annualised_advance_kwh

    advance = annualised_advance_kwh(fuel, list(register_reads or ()))
    if advance is not None and advance[0] > 0:
        kwh, opened, closed = advance
        return {"kwh": kwh, "basis": "annualised_advance",
                "from": opened.isoformat(), "to": closed.isoformat()}
    if registry_kwh:
        return {"kwh": float(registry_kwh), "basis": "registry", "from": None, "to": None}
    return {"kwh": 0.0, "basis": "none", "from": None, "to": None}

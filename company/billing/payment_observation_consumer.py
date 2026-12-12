"""D5 payment-observation consumer -- the COMPANY-side reader of the payment
seam. Atom D5_payment_observation_consumer, the CONSUMPTION third of the D5
payment coupled-triad (W2_11 source / W4_4 seam / D5 consumption / H27 gap,
COUPLED_TRIAD_DESIGN.md).

WHAT THIS IS: a real UK energy supplier's payment-operations brain, reading
ONLY its own bank/Bacs feed (`interface/contracts/payment_observable_seam.py`,
wrapped in `interface/contracts/wall_envelope.py`'s `WallResponse`) and
turning that feed into the company's BELIEF about cash received, allocation,
ageing and arrears/mandate risk. It never sees the W2_11 generator's ground
truth (true failure cause, segment, hardship state) -- H27_payment_belief_gap
measures the gap between this module's belief and that truth. Every belief
field below is explicitly an INFERENCE, not a fact, and IS ALLOWED TO BE
WRONG -- do not read "plausible" fields here as an attempt to be "correct".

THE EPISTEMIC WALL, enforced by construction:
  * this module imports NOTHING from `sim` or `simulation` -- proven by
    `tests/company/billing/test_payment_observation_consumer.py::
    test_no_sim_or_generator_import` (an AST parse of this file's own
    import statements, not a substring grep).
  * every observation this module reads is a `WallResponse`-wrapped payload
    from `payment_observable_seam.py` -- itself guaranteed (by that module's
    own epistemic test) to carry no generator-internal field. A failed
    `BacsArruddOutcome`'s `reason_category` is the BANK'S own reported code,
    taken here strictly AT FACE VALUE; any arrears-risk inference this module
    forms from a PATTERN of such codes is explicitly tagged `*_belief` /
    `ArrearsRiskBelief` -- the company's own guess, never re-derived truth.

SIMPLICITY GUARD -- reuse, not a second engine: this module holds NO ledger
logic of its own. Cash observations become `company.billing.account_ledger`
`LedgerEvent`s posted through the existing `LedgerBook`/`AccountLedger`
(allocation is `AccountLedger.allocate()`, unchanged); ageing reuses
`company.billing.arrears_engine`'s existing `age_open_items`/`age_balance`/
`ageing_buckets`. This module ADDS: (a) the seam->LedgerEvent translation,
(b) the non-cash beliefs a ledger event can't represent (DD-failure
observations, mandate state) that the ledger has no slot for.

C-S1 (event-arrival tolerance) / C-S3 (async wall contracts): `observe()` is
called once per `WallResponse`, in ANY order, with any gap between calls, and
for a payment that never arrives, simply never called at all for it (the
no-remittance blind spot below). Every belief-producing computation
(`_arrears_risk_belief`, `_update_mandate_belief`'s tie-break, ledger
ageing/allocation itself) is a PURE function of the full observed SET, sorted
by a deterministic key (never by call/arrival order) -- proven by the
order-independence tests.

C-S2 (idempotent + deterministic replay): `observe()` dedups on
`response.correlation_id` (mirrors `AccountLedger.post`'s own event_id dedup
contract: returns True if newly processed, False if already seen) and every
`LedgerEvent` this module posts derives its `event_id` deterministically from
`correlation_id` alone, so double-posting the same seam response is harmless
even if the outer dedup were ever bypassed (defence in depth, same idiom the
ledger already uses).

C-S4 (persistence behind an interface): cash/allocation state lives entirely
in `AccountLedger`'s existing event store; the only state this module adds
(`_dd_failures`, `_mandate_beliefs`) is itself a small append/overwrite-only
observation list read fresh at snapshot time -- no ad-hoc mutable ledger.

THE NO-REMITTANCE BLIND SPOT (binding, C-S1): a payment that never arrives is
not an error status this module can react to -- it is the ABSENCE of a
`WallResponse` (payment_observable_seam.py's own docstring). This module
manufactures NO synthetic "still pending" fact for it. The only degradation
available is what the ledger already gives for free: an invoice with no
`PAYMENT_CREDIT` posted against it simply stays open and ages via
`arrears_engine.age_open_items`/`age_balance` as time passes -- this module
never assumes completeness (a missing payment is never read as "must have
been paid", it is read as "no cash observed yet", full stop). Note the
DELIBERATE gap this leaves open: an unpaid invoice with NO Bacs failure
report at all (e.g. a standing order simply never instructed) ages
identically to one explained by an observed DD failure but carries no DD
failure observation at all, so `arrears_risk_belief` stays NORMAL even
though the account is genuinely arrears-aged -- exactly the kind of
plausible-but-wrong belief H27 is built to catch (see `snapshot()`'s
`cash_position_note` vs `arrears_risk_belief` divergence in that case).

EXPECTED-COLLECTION RECONCILIATION (director ruling 2026-07-25 §2, the narrow
sensing carve-out): the blind spot above is a blind spot of the FAILURE-EVENT
channel only. A real supplier ALSO notices a missed push payment WITHOUT any
rail event -- by reconciling what it billed against what cash arrived: an
invoice due, past a grace window, with no matching credit, is itself the
observable. `expected_collection_misses()` / the snapshot's
`detected_collection_misses` implement exactly this, from the company's OWN
ledger only. It is DETECTION (a sensing organ) and is DELIBERATELY NOT wired
into `arrears_risk_belief` or any action -- dunning, vulnerability/PSR flags,
arrears-driven pricing and bad-debt provisioning are all RESERVED to the
director's forthcoming dunning/debt/provisioning session (ruling §3). It
NARROWS the push-channel detection gap; it never closes it (residual: a
late-but-eventual payment that arrives before `as_of` is correctly NOT flagged
-> detection LATENCY; an ambiguous non-DD `correlation_id` -> oldest-first
allocation can mis-attribute which invoice is the miss; a genuine partial
payment leaves a residual shortfall). R12 honesty guard: a smaller MEASURED
gap, never a company that believes it catches everything.

NAMED SIMPLIFICATIONS (R10):
  * `SettlementConfirmation` is treated as a CONFIRMING note on cash already
    recognised via `RemittanceAdvice`/a successful `BacsArruddOutcome`/a
    successful `PaymentNotification` (matched by `reference`/`bank_reference`
    string equality) -- it does NOT post a second cash event for an
    already-recognised reference, avoiding double counting. If the reference
    was never previously recognised (e.g. a rail whose only advice IS the
    settlement confirmation), it posts its own cash event. Real supplier
    systems vary by rail on which event is THE cash-recognition point; this
    module does not model that per-rail distinction beyond the reference-dedup
    rule above -- future wiring, not asserted here as complete.
  * `PaymentNotification(status=FAILURE)` (card/SO/open-banking decline) has
    no `BacsReasonCategory` on the contract (only Bacs ARUDD carries a reason
    code), so it contributes to `arrears_risk_belief` only as an undifferentiated
    failure count, never a reason-coded `DDFailureObservation` -- a coarser
    signal than a Bacs failure, faithfully reflecting that a real supplier's
    card-decline feed is itself coarser than its Bacs ARUDD report.
  * `arrears_risk_belief`'s thresholds (WATCH/ELEVATED/HIGH at 1/2/3+ recent
    failures, `INSUFFICIENT_FUNDS` treated as the one "hardship-suggestive"
    category) are a DELIBERATELY NAIVE, invented heuristic -- there is no
    externally-calibrated collections-risk model behind it. It exists so
    H27 has a belief surface to score, not because these thresholds are
    claimed realistic.
  * `dd_failure_window_days=90`, how long one observed failure counts towards
    that belief, is the COMPANY'S OWN ASSUMPTION of the same status. It is a
    memory length, and nothing published sets it: the nearby 30d (Bacs
    re-presentation), 91d (Ofgem arrears) and 30-90d (Centrica Note 17 ageing)
    figures all age a BALANCE or bound a retry. GAP, which way the error runs
    unknown: docs/market_research/company_debt_management.md, "How long a
    returned direct debit stays in a supplier's risk view".
"""
from __future__ import annotations

import datetime as dt
from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import Enum
from typing import (
    Any,
    Dict,
    Iterable,
    List,
    Optional,
    Sequence,
    Set,
    Tuple,
    get_type_hints,
)

from company.billing.account_ledger import (
    AccountLedger,
    AllocationResult,
    LedgerBook,
    LedgerEvent,
    LedgerEventType,
)
from company.billing.arrears_engine import (
    AgedItem,
    LevelSchedule,
    age_balance,
    age_open_items,
    ageing_buckets,
    collections_snapshot,
    fifo_unpaid_bills,
    left_level_asks,
    observed_cash_event_id,
    on_level_dd,
)
from company.billing.breathing_space_register import BreathingSpaceRegister, BreathingSpaceType
from company.billing.collections_journey import CollectionsJourneyDesk
from company.billing.prepayment_suitability import (
    FINDING_LAPSE_DAYS,
    SuitabilityAnswers,
    assess_prepayment_suitability,
)
from company.compliance.domain_invariants import refuse_dunning_of_a_cleared_debt
from company.crm.account_hierarchy import Segment
from company.crm.churn_model import (
    ARREARS_STATE_UNKNOWN,
    arrears_state_from_collections,
)
from company.interfaces.crossing_conversation import (
    ConversationRegister,
    CrossingConversation,
)
from company.interfaces.crossing_silence import (
    SilenceConclusion,
    SilenceOrigin,
    conclude_silence,
)
from company.interfaces.wall_protocol import (
    DECLARED_POSTURE,
    WallProtocolError,
    assert_registry_fit_for_posture,
    decode_frame_hand_over,
    decode_framed_interim,
    decode_framed_notification,
    decode_framed_response,
)
from interface.contracts.debt_respite_seam import (
    BREATHING_SPACE_REGISTER_SENDER,
    MORATORIUM_END_NOTIFICATION_TYPE,
    MORATORIUM_START_NOTIFICATION_TYPE,
    MoratoriumEndNotice,
    MoratoriumStartNotice,
    MoratoriumType,
    NotifiedDebt,
)
from interface.contracts.debt_respite_seam import (
    FORBIDDEN_TRUTH_FIELDS as MORATORIUM_TRUTH_FIELDS,
)
from interface.contracts.debt_respite_seam import (
    OBSERVABLE_PAYLOAD_FIELDS as MORATORIUM_PAYLOAD_FIELDS,
)
from interface.contracts.payment_observable_seam import (
    FORBIDDEN_TRUTH_FIELDS,
    INTERIM_PAYLOAD_TYPES,
    OBSERVABLE_RESPONSE_PAYLOAD_TYPES,
    UNSOLICITED_PAYLOAD_TYPES,
    AddacsAdvice,
    AddacsAdviceType,
    AruddReasonCode,
    AuddisReport,
    AuddisStatus,
    BacsArruddOutcome,
    BacsReasonCategory,
    DDOutcomeStatus,
    PaymentNotification,
    PaymentRail,
    RemittanceAdvice,
    SettlementConfirmation,
    arudd_reason_code_for,
)
from interface.contracts.wall_envelope import (
    WallInterim,
    WallNotification,
    WallRequest,
    WallResponse,
    WallStatus,
)

# ---------------------------------------------------------------------------
# Belief types -- every one of these is the COMPANY'S OWN INFERENCE, built
# solely from the observable seam. None is, or may become, ground truth.
# ---------------------------------------------------------------------------


class MandateBeliefState(str, Enum):
    """The company's INFERRED Direct Debit mandate status -- never a read of
    the true mandate state, only what AUDDIS/ADDACS/ARUDD advices imply."""

    UNKNOWN = "unknown"                    # nothing observed yet for this mandate
    ACTIVE_BELIEVED = "active_believed"
    AT_RISK_BELIEVED = "at_risk_believed"       # transient friction observed
    LIKELY_DEAD_BELIEVED = "likely_dead_believed"  # a terminal-sounding advice observed


# Deterministic severity order used ONLY to break a same-value_date tie when
# two conflicting advices carry the identical valid_time -- this makes
# `_update_mandate_belief` a function of the observed SET, never of arrival
# order (C-S1/C-S2).
_MANDATE_SEVERITY: Dict[MandateBeliefState, int] = {
    MandateBeliefState.UNKNOWN: 0,
    MandateBeliefState.ACTIVE_BELIEVED: 1,
    MandateBeliefState.AT_RISK_BELIEVED: 2,
    MandateBeliefState.LIKELY_DEAD_BELIEVED: 3,
}

# ARUDD reason categories this module coarsely reads as mandate-terminal --
# still a GUESS (e.g. ACCOUNT_CLOSED could be temporary account migration in
# truth; this module cannot know that, and must not pretend to).
_MANDATE_TERMINAL_ARRUDD_REASONS: Set[BacsReasonCategory] = {
    BacsReasonCategory.ACCOUNT_CLOSED,
    BacsReasonCategory.NO_ACCOUNT,
    BacsReasonCategory.PAYER_DECEASED,
    BacsReasonCategory.INSTRUCTION_CANCELLED,
}

_ADDACS_TERMINAL: Set[AddacsAdviceType] = {
    AddacsAdviceType.PAYER_CANCELLED,
    AddacsAdviceType.ACCOUNT_CLOSED,
    AddacsAdviceType.PAYER_DECEASED,
    AddacsAdviceType.TRANSFERRED,
}

# The one reason category this module's naive heuristic treats as
# "hardship-suggestive" -- an invented, uncalibrated signal (see module
# docstring's NAMED SIMPLIFICATIONS).
_HARDSHIP_SUGGESTIVE_REASONS: Set[BacsReasonCategory] = {
    BacsReasonCategory.INSUFFICIENT_FUNDS,
}


class ArrearsRiskBelief(str, Enum):
    """COMPANY INFERENCE ONLY, never ground truth: a coarse guess at rising
    payment risk built purely from the PATTERN of observed DD/rail failures.
    This is exactly the belief H27_payment_belief_gap measures against
    W2_11's ground truth -- it is EXPECTED to be wrong sometimes, including
    systematically (e.g. it cannot see a failure with no bounce report at
    all, per the no-remittance blind spot)."""

    NORMAL = "normal"
    WATCH = "watch"
    ELEVATED = "elevated"
    HIGH = "high"


@dataclass(frozen=True)
class DDFailureObservation:
    """One raw, face-value record of an OBSERVED Bacs DD failure -- never a
    ledger event (no cash moved). `reason_category`/`reason_text` are the
    bank's own reported code/text, carried verbatim; this module forms no
    belief about the TRUE cause here, only later, coarsely, in aggregate
    (`ArrearsRiskBelief`)."""

    mandate_ref: str
    account_id: str
    amount_gbp: float
    reason_category: BacsReasonCategory
    reason_text: str
    value_date: dt.date
    observed_at: dt.datetime


def is_refer_to_payer(observation: DDFailureObservation) -> bool:
    """The bank returned this collection with ARUDD code 0, "refer to payer": the one return
    about money. Read off the real code the reason denotes, so no other code joins it."""
    return arudd_reason_code_for(observation.reason_category) == AruddReasonCode.REFER_TO_PAYER


@dataclass(frozen=True)
class RailFailureNote:
    """A non-Bacs rail decline (card/SO/open-banking) -- coarser than a
    `DDFailureObservation` because `PaymentNotification` carries no reason
    category on the contract (NAMED SIMPLIFICATION, module docstring)."""

    account_id: str
    reference: str
    amount_gbp: float
    value_date: dt.date
    observed_at: dt.datetime


# The expected-collection reconciliation grace window: a real supplier does not
# declare a collection "missed" the instant a due date passes -- a bank credit
# can be in transit / clearing. It reconciles received cash against issued bills
# and declares a shortfall only once the invoice is `grace_days` past due with
# no matching cash observed. This is a DELIBERATELY UNCALIBRATED bank-clearing
# window (same status as `_arrears_risk_belief`'s invented thresholds), NOT a
# knob tuned toward any gap number (R12) -- the honest number is whatever the
# reconciliation measures, never a target. It sets the detection LATENCY for
# push-channel failures (director ruling 2026-07-25 §1: register the latency,
# do not compress it to zero).
DEFAULT_RECONCILIATION_GRACE_DAYS = 5


@dataclass(frozen=True)
class ExpectedCollectionMiss:
    """A DETECTED expected-collection shortfall (director ruling 2026-07-25 §2,
    the narrow sensing carve-out): an invoice the company ISSUED, now
    `days_latency` past its due date + grace, against which it has observed
    INSUFFICIENT cash on its OWN bank/ledger feed. This is the through-the-wall
    mechanism a real supplier uses to notice a *missed customer-initiated push
    payment* that emits no rail failure event at all (standing order / card /
    prepayment) -- the absence of expected cash by due date is itself the
    observable, no ARUDD/Bacs message required.

    EPISTEMIC WALL: derived PURELY from the company's own `AccountLedger`
    (issued `BILL_DEBIT`s and observed `PAYMENT_CREDIT`s), never from
    `PaymentEvent.result` or any generator internal. It is still a BELIEF -- the
    cash may yet arrive late (the residual latency below), the shortfall may be
    a mis-allocated payment (ambiguous non-DD `correlation_id` -> oldest-first),
    or a genuine partial payment; the detector NARROWS the push-channel blind
    spot, it never closes it (R12 honesty guard: a smaller MEASURED gap, never a
    company that believes it catches everything -- which, because the detection
    metric is pure recall, would be a fail-open flagging-everyone, a WIDER hidden
    gap wearing a better number).

    SENSING ONLY (ruling §2, binding): this is a detection observable. It
    licenses NO acting organ -- no dunning, no vulnerability/PSR flag, no
    arrears-driven pricing or provisioning. Those are RESERVED to the director's
    forthcoming dunning/debt/provisioning session; building an action on top of
    this would foreclose its choices."""

    account_id: str
    invoice_ref: str
    billed_gbp: float
    received_gbp: float          # cash observed & allocated to this invoice by as_of
    shortfall_gbp: float         # billed - received (the observed unpaid amount)
    due_date: dt.date
    detected_as_of: dt.date
    days_latency: int            # detected_as_of - due_date (the observability lag)


@dataclass(frozen=True)
class MisdirectedObservation:
    """A well-formed observation about an account this company DOES NOT SUPPLY.

    WHAT FOUND THIS (atom EP6, pass 42, the blind review's Q6). Pass 42 gave the
    stand-in the ability to emit spec-violating traffic on purpose
    (`simulation.payment_seam_adapter.SpecViolation`). The first thing it emitted
    -- a remittance mis-keyed to another supplier's account reference, the
    payment-seam form of the reviewer's "readings for MPANs you don't supply" --
    went straight through: `LedgerBook.ledger()` creates an account on first
    sight, so the cash CREATED a phantom account and posted into it. Measured on
    three well-formed messages, the company's `portfolio_balance_gbp` came out
    BIT-IDENTICAL to the well-behaved hand-over. The aggregate could not tell
    its own customers' cash from a stranger's.

    THE REAL-WORLD NAME FOR THIS IS SUSPENSE, and that is what this register is:
    cash (or an advice) that arrived, is not refused -- it is a perfectly valid
    message and refusing it would lose the fact -- and may not touch a customer
    ledger, because the company has no customer to touch. A real supplier's
    receivables function books it to an unapplied/suspense account and works it
    off manually.

    SENSING ONLY, same clause as `ExpectedCollectionMiss`: this register
    RECORDS. It returns nothing to the counterparty, raises no query, writes off
    nothing -- those are acting organs, RESERVED to the director's
    dunning/debt/provisioning session (ruling 2026-07-25 §2).

    ONLY POPULATED WHEN THE COMPANY HOLDS A ROSTER. A consumer built without
    `supplied_accounts` cannot ask the question at all, and this register stays
    empty -- see `PaymentObservationConsumer.holds_account_roster`, which exists
    so that "empty" and "unasked" are distinguishable to a reader."""

    correlation_id: str
    account_id: str              # the account named on the wire -- NOT one of ours
    payload_type: str
    amount_gbp: Optional[float]  # None where the payload carries no amount
    observed_at: dt.datetime


@dataclass(frozen=True)
class UnresolvedCrossing:
    """A crossing this company was EXPLICITLY told is not yet resolved -- the
    company-side reading of a non-OK `WallResponse`, and the thing that was
    being thrown away before atom EP6's pass 36.

    WHY IT IS A BELIEF TYPE AND NOT A LOG LINE. `NOT_KNOWABLE_YET` is the one
    answer the envelope's own docstring is proudest of (`WallStatus`: "a
    first-class, honest answer") and the company was collapsing it into the
    same nothing as `TIMEOUT`, `ERROR`, and never hearing at all. Those are
    four different situations for a real accounts-receivable function -- "the
    counterparty says this is under review" is not "the line went quiet" -- and
    a supplier that cannot tell them apart cannot tell an invoice under formal
    dispute from one nobody has answered for. This type is that distinction
    made storable.

    STILL A BELIEF, never truth: it records what the seam SAID and when, never
    why. `status` is the counterparty's word for its own state; nothing here
    claims the underlying fact is a dispute, a delay, or a failure -- that
    reading belongs to whoever consumes it, and the seam does not supply it.

    A crossing leaves this register only when an OK response for the same
    `correlation_id` arrives (see `observe`), which is the envelope's own
    restatement rule -- never by expiry, never by assumption."""

    correlation_id: str
    status: WallStatus           # the counterparty's own word: NOT_KNOWABLE_YET / TIMEOUT / ERROR
    observed_at: dt.datetime     # transaction time of the LATEST non-OK answer for this crossing

    @property
    def awaiting_resolution(self) -> bool:
        """True only for `NOT_KNOWABLE_YET` -- THE distinction this type exists
        to draw, and deliberately the ONLY status branch in this module.

        `NOT_KNOWABLE_YET` is the one non-OK answer that says something about
        the FACT: the counterparty has it and it is not resolvable yet, so an
        answer is still owed and the company is right to keep waiting. The
        others say something about the EXCHANGE (`TIMEOUT`: the answer did not
        arrive, the fact may be perfectly well resolved; `ERROR`: the exchange
        itself failed) and license no such expectation.

        NO BRANCH FOR THOSE TWO *HERE*, and the reason CHANGED at pass 41.
        Until then the honest answer was that nothing in this build could SAY
        `TIMEOUT` or `ERROR` (`tools.wall_channel_census`
        `status_liveness_conformance` reported both UNINHABITED), so a reader
        keyed on either would have been a dead arm. That is no longer true:
        `simulation.payment_seam_adapter.TransportFault` writes both and
        `status_liveness_conformance` now reads 4 of 4.

        The branch still does not belong on THIS property, which is about
        whether the counterparty owes an answer -- and neither of those two
        says it does. What they need is a reader that acts on the difference,
        and it exists: `company.interfaces.crossing_silence.SilenceConclusion`
        (`next_move`), reached from this class via
        `PaymentObservationConsumer.silence_ladder`. This property stays
        deliberately single-branched so the two questions -- "is an answer
        owed?" and "what do I do about it?" -- do not collapse into one."""
        return self.status == WallStatus.NOT_KNOWABLE_YET


@dataclass(frozen=True)
class InboundStreamState:
    """What this company can say about ONE counterparty's unsolicited feed --
    the read-out of the ordering rule `WallNotification.sequence` makes
    possible (blind review Q2, atom EP6).

    WHY THIS EXISTS AT ALL. Every other belief in this module is built from
    messages that ARRIVED. The one question none of them can answer is what
    DIDN'T -- and for a solicited crossing that is tolerable, because the
    company knows what it asked and `crossing_silence` ages the unanswered.
    For unsolicited inbound there is no request to go missing from, so a lost
    ADDACS advice is simply a mandate the company still believes is alive. This
    type is the company noticing.

    `missing_sequences` IS INTERIOR-ONLY, and the limit is real rather than an
    implementation shortcut: gaps are counted strictly BETWEEN the lowest and
    highest sequence observed. A company that joins a feed at sequence 40 has
    not lost 0-39, it was not listening, and reporting them as losses would
    manufacture 40 phantom incidents on the first message of every run.
    THE COST, STATED: a notification lost BEFORE the first one ever seen is
    undetectable here, and no reading of this stream will ever show it.

    `out_of_order_arrivals` is kept SEPARATE from the gap count on purpose. A
    real feed redelivers late far more often than it loses, so a sequence
    arriving below the high-water mark is the NORMAL case, not an incident; a
    single counter mixing the two would read as loss every time the transport
    behaved exactly as expected. A gap that later fills is not a loss at all,
    and `missing_sequences` recomputes from the observed set so it shrinks when
    the straggler lands."""

    sender: str
    received: int
    first_sequence: Optional[int]
    last_sequence: Optional[int]
    missing_sequences: Tuple[int, ...]
    out_of_order_arrivals: int
    duplicates_suppressed: int

    @property
    def has_gap(self) -> bool:
        """Whether this company is missing at least one message it can PROVE
        it was sent -- the question the primitive was built to make askable."""
        return bool(self.missing_sequences)


@dataclass
class MandateBelief:
    """The company's current inferred state for one mandate, and the single
    observation that most recently justified it (by valid_time, not arrival
    order -- see `_update_mandate_belief`)."""

    mandate_ref: str
    account_id: str
    state: MandateBeliefState = MandateBeliefState.UNKNOWN
    last_advice_text: str = ""
    last_value_date: dt.date = field(default_factory=lambda: dt.date.min)


@dataclass
class PaymentBeliefSnapshot:
    """The full read-out of the company's payment belief for ONE account, as
    of one date -- the surface H27's gap scorer reads and compares against
    W2_11 ground truth. EVERY field is a company inference built only from
    the observable seam (the `allocation`/`aged_items`/`balance_summary`
    fields are downstream of real posted cash events, so they are as
    'factual' as this module's own bookkeeping gets -- but that bookkeeping
    itself only ever reflects what was OBSERVED, never what truly happened;
    `arrears_risk_belief` and `mandate_beliefs` are explicit guesses on top
    of that)."""

    account_id: str
    as_of: dt.date
    allocation: AllocationResult
    aged_items: List[AgedItem]                 # open-item view (empty if none apply)
    balance_aged_item: Optional[AgedItem]       # balance-based view (None if not in arrears)
    ageing_buckets: Dict[str, Dict[str, float]]
    balance_summary: dict
    mandate_beliefs: Dict[str, MandateBelief]
    arrears_risk_belief: ArrearsRiskBelief       # <-- COMPANY GUESS, never truth
    recent_dd_failures: List[DDFailureObservation]
    recent_rail_failures: List[RailFailureNote]
    # DETECTED expected-collection shortfalls (ruling 2026-07-25 §2): the
    # through-the-wall detection of missed push payments (all channels), from
    # own bills vs own observed cash. A BELIEF, not truth (may resolve late).
    detected_collection_misses: List[ExpectedCollectionMiss]
    # Crossings this account was TOLD are unresolved (atom EP6, pass 36), by
    # `observed_at <= as_of` (the Blindfold applies to the register exactly as
    # it applies to every other field here). Attributed to an account ONLY by
    # EXACT equality between a crossing's `correlation_id` and one of this
    # account's own billed `invoice_ref`s -- see `unresolved_crossings`.
    unresolved_crossings: List[UnresolvedCrossing]
    cash_position_note: str


def _billed_by_invoice(ledger: AccountLedger, as_of: dt.date) -> Dict[str, float]:
    """Total billed (BILL_DEBIT + any debit adjustment) per invoice_ref, as of
    `as_of` -- read from the company's OWN ledger events, for the
    ExpectedCollectionMiss `billed_gbp` context field only. Pure, no beliefs."""
    out: Dict[str, float] = {}
    for e in ledger.events_through(as_of):
        if not e.invoice_ref:
            continue
        if e.event_type in (LedgerEventType.BILL_DEBIT, LedgerEventType.ADJUSTMENT_DEBIT):
            out[e.invoice_ref] = round(out.get(e.invoice_ref, 0.0) + e.amount_gbp, 2)
    return out


def _cash_position_note(bal_summary: dict) -> str:
    if bal_summary["in_arrears"]:
        return (
            f"BELIEF: account appears in arrears, GBP {bal_summary['arrears_gbp']:.2f} "
            "outstanding (observed billed-vs-cash-received only; not verified against "
            "true customer circumstance)"
        )
    if bal_summary["in_credit"]:
        return f"BELIEF: account appears in credit, GBP {bal_summary['credit_gbp']:.2f}"
    return "BELIEF: account appears settled/current"


# ---------------------------------------------------------------------------
# OFF THE WIRE (atom EP6_wall_protocol_typing, 2026-08-19) -- the company's
# payload decoder for this crossing.
#
# `company.interfaces.wall_protocol` decodes the ENVELOPE and treats `payload`
# as opaque on purpose: its payload codec is a required function argument with
# no default, so nothing can be deserialised by accident and a new crossing
# never edits it. This function is THIS crossing's half of that bargain.
#
# It is deliberately not the inverse of `simulation.payment_seam_adapter.
# encode_observable_payload` written by reading that function. Both are written
# against `interface.contracts.payment_observable_seam` -- the payload
# dataclasses and their declared field types -- which is what a real supplier
# has: the published schema, not the counterparty's source. So the field set
# and types below come from `get_type_hints`, an INDEPENDENT source from
# anything the sender emitted, and a payload the contract does not define is
# refused rather than accepted as an untyped dict.
#
# ABSENCE IS NEVER AGREEMENT, at payload depth too: the field set must match
# the contract EXACTLY. A missing field is not defaulted (the company would
# then post a belief the bank never advised) and an unknown field is not
# tolerated (a schema that grew is announced by its version, never by a key
# appearing quietly).
# ---------------------------------------------------------------------------

_OBSERVABLE_PAYLOAD_TYPES = {t.__name__: t for t in OBSERVABLE_RESPONSE_PAYLOAD_TYPES}
_OBSERVABLE_PAYLOAD_HINTS = {
    t.__name__: get_type_hints(t) for t in OBSERVABLE_RESPONSE_PAYLOAD_TYPES
}

# THE OTHER TWO LEGS DECODE AGAINST THEIR OWN DECLARED SETS (atom
# EP6_wall_protocol_typing, pass 50), rather than all three sharing one
# permissive table. The leg is a claim about WHAT KIND OF THING ARRIVED --
# an answer, an acknowledgement, an unbidden advice -- and a decoder that
# accepted any of this seam's payloads in any envelope would let that claim be
# false without refusing anything: a counterparty could ship its outcome as an
# acknowledgement, or a mandate advice as a response to a question nobody asked,
# and every check between here and belief would still pass. Both tuples are
# DECLARED in the contract, so neither is computed from what the adapter sends.
_INTERIM_PAYLOAD_TYPES_BY_TAG = {t.__name__: t for t in INTERIM_PAYLOAD_TYPES}
_INTERIM_PAYLOAD_HINTS = {
    t.__name__: get_type_hints(t) for t in INTERIM_PAYLOAD_TYPES
}
_UNSOLICITED_PAYLOAD_TYPES_BY_TAG = {t.__name__: t for t in UNSOLICITED_PAYLOAD_TYPES}
_UNSOLICITED_PAYLOAD_HINTS = {
    t.__name__: get_type_hints(t) for t in UNSOLICITED_PAYLOAD_TYPES
}


def _decode_payload_field(raw: Any, declared: type, where: str) -> Any:
    """Decode one payload field to the type THE CONTRACT declares for it."""
    if isinstance(declared, type) and issubclass(declared, Enum):
        try:
            return declared(raw)
        except ValueError as exc:
            raise WallProtocolError(
                "MALFORMED_FIELD",
                f"{where}: {raw!r} is not one of "
                f"{[m.value for m in declared]}",
            ) from exc
    if declared is dt.date:
        if not isinstance(raw, str):
            raise WallProtocolError(
                "MALFORMED_FIELD", f"{where} must be an ISO-8601 date str, got {raw!r}"
            )
        try:
            return dt.date.fromisoformat(raw)
        except ValueError as exc:
            raise WallProtocolError(
                "MALFORMED_FIELD", f"{where} is not an ISO date: {raw!r}"
            ) from exc
    if declared is str:
        if not isinstance(raw, str):
            raise WallProtocolError(
                "MALFORMED_FIELD", f"{where} must be a str, got {raw!r}"
            )
        return raw
    if declared is float:
        # bool is an int subclass; a True amount is malformed, not 1.0.
        if isinstance(raw, bool) or not isinstance(raw, (int, float)):
            raise WallProtocolError(
                "MALFORMED_FIELD", f"{where} must be a number, got {raw!r}"
            )
        return float(raw)
    if declared is int:
        # A COUNT IS NOT A ROUNDED FLOAT (atom EP6, pass 50). The interim leg
        # was the first payload on this seam to carry an int at all -- Bacs
        # file-level item counts -- and until this branch existed the decode leg
        # REFUSED it, so a leg the contract declared could never actually cross.
        # 38.0 is NOT accepted as 38: a float arriving where the contract
        # declares a count means the two sides disagree about the field, and
        # coercing it would hide exactly that. bool is refused for `float`'s
        # reason -- a True item count is malformed, not 1.
        if isinstance(raw, bool) or not isinstance(raw, int):
            raise WallProtocolError(
                "MALFORMED_FIELD", f"{where} must be an int, got {raw!r}"
            )
        return raw
    raise WallProtocolError(
        "CONTRACT_VIOLATION",
        f"{where}: this seam has no decoder for declared type {declared!r} -- a "
        "field type was added to the contract without deciding how it crosses",
    )


def decode_observable_payload(
    raw: Any, *, types: Any = None, hints: Any = None
) -> Any:
    """Rebuild one observable payload off the wire, or refuse it.

    `types`/`hints` name THE LEG this payload arrived on and default to the
    RESPONSE leg, which is what every pre-pass-50 caller meant. They are read at
    call time from the module tables so a test can still substitute a payload
    class in place, and there is no value of them meaning "accept anything" --
    an empty table refuses everything rather than everything passing.

    THE WALL IS CHECKED HERE TOO, AND THIS LEG NEEDS IT MORE THAN THE OTHER ONE.
    `expected` below is `get_type_hints(t)` of the contract's own dataclasses --
    it WIDENS whenever they widen, so it is an R15 TAUTOLOGY for the question
    "could a real supplier know this". The encode leg has a non-derived answer
    (the contract's `OBSERVABLE_PAYLOAD_FIELDS`, declared independently of the
    dataclasses); until EP6 pass 27 this leg had none at all.
    That gap is not theoretical, because of what this seam is FOR: at go-live
    the encoder belongs to a bank and this leg is the only side of the crossing
    the company still owns. A counterparty that started shipping the hidden
    ability/willingness quadrant, or the TRUE reason a Direct Debit failed,
    would produce a perfectly well-formed envelope -- and a company that folded
    those in would be READING the answer key rather than inferring it, which is
    the one thing the D5/H27 gap exists to measure. Refused BY NAME from the
    contract's own `FORBIDDEN_TRUTH_FIELDS`, so the class fails rather than the
    instance somebody remembered (R10).
    """
    if not isinstance(raw, Mapping):
        raise WallProtocolError(
            "NOT_A_MESSAGE", f"payload must be a mapping, got {type(raw).__name__}"
        )
    missing = sorted({"payload_type", "fields"} - set(raw))
    if missing:
        raise WallProtocolError(
            "MISSING_FIELD",
            f"payload omits {missing} -- an untagged payload cannot be routed to "
            "one of this seam's six observable types",
        )
    unknown_keys = sorted(set(raw) - {"payload_type", "fields"})
    if unknown_keys:
        raise WallProtocolError(
            "UNKNOWN_FIELD", f"payload carries undefined key(s) {unknown_keys}"
        )
    permitted = _OBSERVABLE_PAYLOAD_TYPES if types is None else types
    hint_table = _OBSERVABLE_PAYLOAD_HINTS if hints is None else hints
    tag = raw["payload_type"]
    if tag not in permitted:
        raise WallProtocolError(
            "UNKNOWN_FIELD",
            f"payload_type {tag!r} is not one of the payload types this seam "
            f"declares for this leg {sorted(permitted)}",
        )
    payload_type = permitted[tag]
    body = raw["fields"]
    if not isinstance(body, Mapping):
        raise WallProtocolError(
            "NOT_A_MESSAGE", f"{tag}.fields must be a mapping, got {type(body).__name__}"
        )
    field_hints = hint_table[tag]
    expected = set(field_hints)
    # DENYLIST FIRST -- same ordering, same reason, as the encode leg and as
    # `company/market/flex_participation.py`: the truth-leak message is the more
    # diagnostic of the two, and the ordering keeps each belt separately observable.
    leaking = sorted(set(body) & set(FORBIDDEN_TRUTH_FIELDS))
    if leaking:
        raise WallProtocolError(
            "CONTRACT_VIOLATION",
            f"{tag} carries world-internal truth field(s) {leaking} -- this company "
            "infers ability-to-pay and the reason behind a failed collection from "
            "observables, and may never be handed them",
        )
    absent = sorted(expected - set(body))
    if absent:
        raise WallProtocolError(
            "MISSING_FIELD",
            f"{tag} omits required field(s) {absent} -- never defaulted; the "
            "company would otherwise post a belief the bank did not advise",
        )
    extra = sorted(set(body) - expected)
    if extra:
        raise WallProtocolError(
            "UNKNOWN_FIELD",
            f"{tag} carries field(s) {extra} the contract does not define",
        )
    return payload_type(
        **{
            name: _decode_payload_field(body[name], declared, f"{tag}.{name}")
            for name, declared in field_hints.items()
        }
    )


def decode_interim_payload(raw: Any) -> Any:
    """Rebuild the payload of an INTERIM leg, or refuse it -- the interim leg's
    own declared set, not the response leg's."""
    return decode_observable_payload(
        raw, types=_INTERIM_PAYLOAD_TYPES_BY_TAG, hints=_INTERIM_PAYLOAD_HINTS
    )


def decode_unsolicited_payload(raw: Any) -> Any:
    """Rebuild the payload of an unsolicited NOTIFICATION, or refuse it -- the
    unsolicited leg's own declared set, not the response leg's."""
    return decode_observable_payload(
        raw,
        types=_UNSOLICITED_PAYLOAD_TYPES_BY_TAG,
        hints=_UNSOLICITED_PAYLOAD_HINTS,
    )


#: How long a fact may sit with the bureau before passing it on counts as
#: HELD rather than delivered (atom EP6, pass 49 -- the blind review's Q6).
#:
#: One working day, and the number has a domain reason rather than a tuned
#: one: Bacs is a three-day cycle whose reports are made available daily, so a
#: bureau that has had an outcome for more than a day and not passed it on is
#: sitting on it. It is a DIAGNOSTIC threshold in the R12 sense -- it decides
#: what gets NAMED, never what the company believes, and no ledger figure moves
#: on it.
BUREAU_PROMPTNESS = dt.timedelta(days=1)


@dataclass(frozen=True)
class HandOverAssessment:
    """What the company noticed about a DELIVERY, as distinct from the facts
    inside it (atom EP6, pass 49 -- the blind review's Q6).

    Every field here is about transport. None of them moves a belief, and that
    separation is deliberate: a backlog burst tells the company something is
    wrong with its COUNTERPARTY, not something new about its customers' money.
    The books come out identical either way, which is why this is a read-out
    rather than a branch in `observe`.
    """

    #: How many messages arrived in this hand-over.
    message_count: int
    #: The single instant the counterparty declared, where it declared one for
    #: every message; None where the hand-over carried more than one.
    declared_release_at: Optional[dt.datetime]
    #: The oldest fact in the batch, measured against the company's OWN receipt
    #: clock -- never against anything on the wire.
    worst_staleness: Optional[dt.timedelta]
    #: True where two or more messages were released together carrying facts
    #: the counterparty had held past `BUREAU_PROMPTNESS`.
    is_backlog_burst: bool
    #: True where the counterparty's declared hand-over is LATER than the
    #: moment the company actually received it -- a clock that cannot be right.
    declared_after_receipt: bool
    #: True where the counterparty declared a prompt hand-over for a fact the
    #: company received far later. The counterparty's own account of its
    #: promptness is contradicted by the company's receipt clock.
    understated_delay: bool

    def __post_init__(self) -> None:
        if self.message_count < 0:
            raise ValueError(
                "payment_observation_consumer: a hand-over cannot carry a "
                f"negative number of messages, got {self.message_count}"
            )


def decode_moratorium_start_payload(raw: Any) -> MoratoriumStartNotice:
    """A Breathing Space start notice off the wire, or a refusal that says why (W2_44). THE
    COMPANY'S BELT: a world-truth field is refused as a leak BEFORE the closed-set check."""
    if not isinstance(raw, Mapping):
        raise ValueError(f"moratorium payload must be a mapping, got {type(raw).__name__}")
    leaking = sorted(set(raw) & set(MORATORIUM_TRUTH_FIELDS))
    if leaking:
        raise ValueError(f"a moratorium start notice carried world truth: {leaking}")
    expected = set(MORATORIUM_PAYLOAD_FIELDS["MoratoriumStartNotice"])
    if set(raw) != expected:
        raise ValueError(f"moratorium payload fields {sorted(raw)} are not the contract's "
                         f"{sorted(expected)}")
    dob = raw["debtor_date_of_birth"]
    return MoratoriumStartNotice(
        register_entry_ref=str(raw["register_entry_ref"]),
        moratorium_type=MoratoriumType(raw["moratorium_type"]),
        start_date=dt.date.fromisoformat(raw["start_date"]),
        debtor_full_name=raw["debtor_full_name"],
        debtor_date_of_birth=None if dob is None else dt.date.fromisoformat(dob),
        debtor_address=raw["debtor_address"],
        debts=tuple(NotifiedDebt(creditor_account_ref=str(d["creditor_account_ref"]))
                    for d in raw["debts"]),
    )


def decode_moratorium_end_payload(raw: Any) -> MoratoriumEndNotice:
    """A register end notice off the wire (reg 32(2)(a) for an MHCM, W2_45), or a refusal that
    says why. The same two belts as the start notice."""
    if not isinstance(raw, Mapping):
        raise ValueError(f"moratorium payload must be a mapping, got {type(raw).__name__}")
    leaking = sorted(set(raw) & set(MORATORIUM_TRUTH_FIELDS))
    if leaking:
        raise ValueError(f"a moratorium end notice carried world truth: {leaking}")
    expected = set(MORATORIUM_PAYLOAD_FIELDS["MoratoriumEndNotice"])
    if set(raw) != expected:
        raise ValueError(f"moratorium end payload fields {sorted(raw)} are not the contract's "
                         f"{sorted(expected)}")
    reason = raw["reason_text"]
    return MoratoriumEndNotice(
        register_entry_ref=str(raw["register_entry_ref"]),
        end_date=dt.date.fromisoformat(raw["end_date"]),
        reason_text=None if reason is None else str(reason),
    )


class PaymentObservationConsumer:
    """Consumes a stream of `WallResponse`-wrapped payment observables one at
    a time (any order, any lateness, possibly never for a given payment) and
    maintains the company's payment belief across however many accounts
    appear in that stream.

    Public API:
      * `observe(response) -> bool`        -- process one WallResponse.
      * `snapshot(account_id, as_of, ...) -> PaymentBeliefSnapshot`
                                            -- the belief read-out for one
                                               account (H27's scoring surface).
      * `mandate_belief(mandate_ref)`      -- the belief for one mandate.
    """

    def __init__(
        self,
        ledger_book: Optional[LedgerBook] = None,
        dd_failure_window_days: int = 90,  # company's own assumption; GAP, module docstring
        posture: Any = DECLARED_POSTURE,
        supplied_accounts: Optional[Iterable[str]] = None,
        breathing_space: Optional[BreathingSpaceRegister] = None,
        plan_offers: Any = None,
        psr_register: Any = None,
    ) -> None:
        # THE STARTUP ASSERTION (atom EP6, pass 40 -- the blind review's Q14).
        # This constructor is the startup of the only framed crossing the
        # company has, so it is where "may a stand-in speak to this build"
        # gets asked -- once, before any wire is read, rather than per message.
        # It refuses under a production posture while the counterparty registry
        # still carries a stand-in; see `assert_registry_fit_for_posture` for
        # why an unrecognised posture counts as production.
        assert_registry_fit_for_posture(posture)
        self.ledger_book: LedgerBook = ledger_book if ledger_book is not None else LedgerBook()
        # THE DEBT RESPITE REGISTER (atom C33). Every collections view this consumer takes asks it
        # whether the account is inside a moratorium, because the dunning selector will not pick a
        # step without the answer. It is filled by the Secretary of State's start
        # notices (`observe_moratorium_start`, W2_44), which the world draws
        # (`simulation/debt_respite_draw.py`).
        self.breathing_space: BreathingSpaceRegister = (
            breathing_space if breathing_space is not None else BreathingSpaceRegister()
        )
        self._moratorium_notices_seen: set = set()
        # register_entry_ref -> this register's record ids, so an end notice finds what it ends.
        self._moratorium_records_by_ref: dict = {}
        #: Every received credit valued on or before the day this company's collections desk had
        #: already walked its account through when the credit posted: `{account_id, value_date,
        #: walked_through, amount_gbp, correlation_id}`, once per ledger event. The desk is promised
        #: a ledger complete to each walk's end; each row is that promise broken, by the company's
        #: own clock (its walk) and its own cash. `CollectionsJourneyDesk.late_credit_record`.
        self.credits_behind_the_walk: List[dict] = []
        self._behind_the_walk_ids: set = set()
        # THE COLLECTIONS JOURNEY (atom EP4). It reads the SAME collections view the arrears state
        # reads, so the step a journey records is the step this company would have selected, and it
        # refuses any step the ledger says is taken against a cleared debt.
        self.collections_journeys = CollectionsJourneyDesk(
            view_at=self._collections_view,
            refuse_dunning_of_cleared_debt=lambda journey, _account: (
                refuse_dunning_of_a_cleared_debt(
                    journey, lambda acc, on: self.ledger_book.ledger(acc).balance(on))),
            # The seam a plan offer is answered through (`SimInterface.answer_plan_offer`). None
            # records each offer unanswered, with the reason saying so.
            plan_offers=plan_offers,
            # A paid plan instalment is received cash like any other, so it posts through the
            # same seam and allocates by the same ledger rule.
            post_cash=self._post_plan_instalment if plan_offers is not None else None,
            # A statute-barred debt on a live account, and a closed account's balance a year after
            # its final bill, are written off on this ledger under their named rules.
            post_write_off=self._post_desk_write_off,
            # A level DD account is dunned on its schedule's shortfall, opened only by a return.
            level_of=lambda account_id: (
                None if account_id not in self._level_requests
                else (self.level_schedule_of(account_id), self.level_returns_of(account_id))),
            # SLC 27.6(a)(iii): the company's S&RP finding, from the dated suitability conversation
            # it holds, asked through the seam at the Consent rung when none is current (W2_43;
            # commons s.5, "The S&RP conversation").
            prepayment_suitability=self._prepayment_suitability,
            # EP4 EH-M2: the company's OWN Priority Services Register, filled only by the
            # households' framed disclosures. None as a whole holds no PSR account.
            psr_record=None if psr_register is None else self._psr_record_of_account,
        )
        #: The company's Priority Services Register (`company.regulatory.priority_services_register`),
        #: or None where the run hands none. Keyed by supply point, read here by billing account.
        self.psr_register = psr_register
        #: account -> the household's answers on its latest S&RP conversation (`SuitabilityAnswers`).
        self.suitability_answers: Dict[str, Any] = {}
        self._dd_failures: Dict[str, List[DDFailureObservation]] = {}
        #: account -> the level collections this company submitted, `(date, GBP, invoice ref)`.
        #: Its own act: it set the amount (`note_level_collection_request`).
        self._level_requests: Dict[str, List[tuple]] = {}
        self._rail_failures: Dict[str, List[RailFailureNote]] = {}
        self._mandate_beliefs: Dict[str, MandateBelief] = {}
        self._recognised_cash_refs: Set[str] = set()
        # SPLIT IN TWO (atom EP6, pass 36), and the split IS the repair: one
        # set for crossings an OK answer has RESOLVED (a fact is in hand, and
        # a re-delivery of it must be a no-op -- C-S2), one map for crossings
        # whose latest answer was non-OK (still open, and a later OK for the
        # same `correlation_id` must still be able to land). A single
        # processed-set could not tell those apart, so the honest "not yet"
        # burned the id and the resolution was silently dropped.
        self._resolved_correlation_ids: Set[str] = set()
        self._unresolved: Dict[str, UnresolvedCrossing] = {}
        self._dd_failure_window_days = dd_failure_window_days
        # THE ACCOUNT ROSTER (atom EP6, pass 42 -- the blind review's Q6).
        # WHO THIS COMPANY SUPPLIES, held as the company's OWN fact and never
        # read off the wire: a message naming an account cannot be the evidence
        # that the account is ours, which is the R15 TAUTOLOGY this check would
        # otherwise be.
        #
        # `None` MEANS UNASKED, NOT EMPTY, and the distinction is the whole of
        # why this is optional. Every caller that existed before pass 42 gets
        # bit-identical behaviour, because a company with no roster has no
        # grounds to reject anything -- but `holds_account_roster` says so, so a
        # reader of an empty `misdirected_observations()` can tell "nothing was
        # misdirected" from "nobody could tell". An empty ROSTER (`set()`) is a
        # different and legitimate statement: a company that supplies nobody,
        # for which every observation is misdirected.
        self._supplied_accounts: Optional[frozenset] = (
            None if supplied_accounts is None else frozenset(supplied_accounts)
        )
        self._misdirected: List[MisdirectedObservation] = []
        # THE CONVERSATION REGISTER (atom EP6, pass 44 -- the blind review's Q3).
        # WHAT THE COMPANY ASKED, held from the moment it asked. Every other
        # register on this consumer is written when something ARRIVES, which is
        # why the company could hold no clock against a crossing whose first
        # message never came (Q5's own row records that as invisible, and Q6's
        # backlog burst has the same missing structure behind it). This one is
        # written on EMISSION. See `company.interfaces.crossing_conversation`.
        self._conversations = ConversationRegister()
        # THE UNSOLICITED INBOUND REGISTER (atom EP6 -- the blind review's Q2).
        # Keyed by SENDER, because `WallNotification.sequence` is a position in
        # one counterparty's stream and comparing two senders' numbering would
        # invent gaps out of nothing. Ids are held per-sender for the same
        # reason: two feeds are entitled to reuse a message id.
        self._notification_ids: Dict[str, Set[str]] = {}
        self._notification_sequences: Dict[str, Set[int]] = {}
        self._notification_out_of_order: Dict[str, int] = {}
        self._notification_duplicates: Dict[str, int] = {}

    @property
    def dd_failure_window_days(self) -> int:
        """How far back this company still counts an observed collection
        failure -- the ONE company parameter the belief dimensions depend on.

        Read-only, and public since 2026-08-18 for one measured reason: every
        instrument that published this company's place in the belief band read
        the HARNESS's module constant instead, because the private attribute
        was the only route to the real value. The census then reported 400d of
        memory for the shipped 90d company and for the live 6000d one alike --
        bit-identical across a 120x sweep of the very parameter it named. A
        company knows its own configured lookback; nothing about exposing it
        crosses the wall (it is not a read of the world), and leaving it
        private is what forced the readers to guess."""
        return self._dd_failure_window_days

    # -----------------------------------------------------------------
    # Ingest -- idempotent (C-S2), order-independent (C-S1/C-S3)
    # -----------------------------------------------------------------

    def observe_wire(self, wire: Any) -> bool:
        """Process one observation that arrived AS A WIRE MESSAGE -- the entry
        point a real bank/Bacs feed reaches, and the one the live triad now
        uses (atom EP6_wall_protocol_typing).

        This is the whole of EP6's claim made concrete for this crossing: a
        real counterparty hands over bytes and a mock hands over an object, and
        that is the ONLY place the two observably differ. Coming through here
        they are the same, because the message has passed the same envelope
        refusals and the same payload refusals either way.

        Raises `WallProtocolError` on anything malformed -- one exception type
        at the seam, and never a half-built object reaching the belief code
        below. A refusal is NOT an observation: nothing is marked processed,
        because refusing a message the company could not read is not the same
        as having read it, and a corrected re-delivery of the same
        `correlation_id` must still be able to land.

        WHO SENT IT IS CHECKED FIRST (atom EP6, pass 39). The message arrives
        inside a transport frame naming its participant, and
        `decode_framed_response` refuses an unregistered sender, a wrong
        credential, or a release this counterparty is not on -- before the
        envelope is read and long before any belief moves. Until pass 39 this
        line decoded a well-formed envelope from anybody, which is the blind
        review's Q13: the company could not tell a stand-in from a real
        counterparty because the identity check was absent from the path, not
        because the abstraction was good.

        The verified sender is currently DISCARDED here, and that is a stated
        limit rather than an oversight: this consumer has exactly one
        counterparty, so a per-sender belief has nothing to distinguish yet.
        The day a second bank feed exists, the fact is available at this line
        instead of having to be reconstructed.
        """
        _sender, response = decode_framed_response(
            wire, decode_payload=decode_observable_payload
        )
        return self.observe(response)

    def observe_hand_over(
        self, wire_messages: Sequence[Any], *, received_at: dt.datetime
    ) -> HandOverAssessment:
        """Take delivery of a BATCH of framed messages and say what the
        DELIVERY looked like, having observed every message in it.

        THE QUESTION THIS ANSWERS (atom EP6, pass 49 -- the blind review's Q6:
        "can it emit spec-violating traffic ... a backlog burst?"). Until this
        existed the stand-in could emit `BACKLOG_BURST` and the company could
        not name it, because `observe_wire` sees one message at a time and a
        burst is a property of a SET. A per-message entry point can no more
        detect a burst than a per-word reader can detect a sentence.

        `received_at` IS THE CALLER'S CLOCK AND IS REQUIRED. It is the whole
        reason this is not a tautology, and it is the same discipline the
        account roster follows (pass 42): the counterparty's own
        `handed_over_at` is a CLAIM, and a claim checked only against other
        fields of the same message is checked against its author. The company
        supplies the one fact the counterparty cannot author -- when the bytes
        actually turned up -- so `understated_delay` and `declared_after_receipt`
        below are findings the counterparty cannot suppress by lying
        consistently.

        WHY IT IS NOT DEFAULTED TO `utcnow()`. A default would read the wall
        clock of whichever process happened to run, so a replay of a 2026 batch
        in 2027 would report every message as a year stale. The caller knows
        what "now" means for the run it is driving; this method does not.

        NO BELIEF MOVES ON ANY OF THIS. Each message is observed exactly as
        `observe_wire` would have observed it, in the order given, and the
        returned assessment is a read-out beside the books rather than a gate
        in front of them -- delivery timing is a fact about the counterparty,
        and R12 says a diagnostic is never a target.

        A REFUSED MESSAGE STILL REFUSES. This does not catch `WallProtocolError`:
        a hand-over containing a message the company cannot read is not a
        delivery it can assess, and swallowing that to return a tidy verdict
        would make the frame refusals fail-open for anyone who batched them.
        """
        if not isinstance(received_at, dt.datetime):
            raise ValueError(
                "payment_observation_consumer: a hand-over must be received at "
                f"a datetime the company itself holds, got {received_at!r}"
            )
        messages = list(wire_messages)

        declared: List[dt.datetime] = []
        observed: List[dt.datetime] = []
        for message in messages:
            _sender, handed_over_at = decode_frame_hand_over(message)
            _s, response = decode_framed_response(
                message, decode_payload=decode_observable_payload
            )
            self.observe(response)
            declared.append(handed_over_at)
            observed.append(response.observed_at)

        release_instants = set(declared)
        released_together = len(messages) >= 2 and len(release_instants) == 1
        declared_release_at = declared[0] if len(release_instants) == 1 else None

        # THE COMPANY'S OWN MEASURE: how old the fact was when the bytes
        # actually turned up. Uses `received_at`, so nothing on the wire can
        # move it.
        staleness = [received_at - when for when in observed]
        worst_staleness = max(staleness) if staleness else None

        # WHAT THE COUNTERPARTY ADMITS: the gap between when it says it handed
        # a message over and when it says the fact happened. Both terms are its
        # own, so this is the half a liar controls.
        admitted_delay = [
            handed - when for handed, when in zip(declared, observed)
        ]
        worst_admitted = max(admitted_delay) if admitted_delay else dt.timedelta(0)

        is_backlog_burst = released_together and worst_admitted > BUREAU_PROMPTNESS

        # WHAT THE COMPANY'S OWN CLOCK SAYS, which the counterparty cannot
        # author. A declared hand-over after the bytes arrived is impossible; a
        # prompt-looking declaration on a fact that reached us far later means
        # the delay happened somewhere the counterparty is not admitting to.
        declared_after_receipt = any(instant > received_at for instant in declared)
        understated_delay = any(
            (received_at - instant) > BUREAU_PROMPTNESS
            and admitted <= BUREAU_PROMPTNESS
            for instant, admitted in zip(declared, admitted_delay)
        )

        return HandOverAssessment(
            message_count=len(messages),
            declared_release_at=declared_release_at,
            worst_staleness=worst_staleness,
            is_backlog_burst=is_backlog_burst,
            declared_after_receipt=declared_after_receipt,
            understated_delay=understated_delay,
        )

    def observe(self, response: WallResponse) -> bool:
        """Process one `WallResponse`. Returns True if newly processed,
        False if `response.correlation_id` was already seen (idempotent
        re-delivery is a harmless no-op -- mirrors `AccountLedger.post`'s
        own True/False dedup contract).

        A non-OK response (`NOT_KNOWABLE_YET`/`TIMEOUT`/`ERROR`) carries no
        payload by construction (`WallResponse.__post_init__`) -- an honest
        non-update, never an assumed value. It is RECORDED as an
        `UnresolvedCrossing` (readable via `unresolved_crossings`) and it does
        NOT close the crossing.

        WHAT THIS USED TO DO AND WHY IT WAS WRONG (measured, atom EP6 pass 36).
        Every response marked its `correlation_id` processed, whatever its
        status, and the docstring here claimed that was safe because "a
        resolved response uses a fresh, later `WallResponse`". Fresh RESPONSE,
        yes -- fresh CORRELATION ID, no: `WallResponse` is "matched to its
        request ONLY by `correlation_id`", and a restatement is defined there
        as "a NEW `WallResponse` with a later `observed_at`" for the same
        crossing. So the resolution of a disputed payment arrives on the id
        the "not yet" already burned, and was dropped as a duplicate: an
        `observe` returning False and GBP of received cash never posted, while
        the identical response landed normally on a consumer that had never
        heard the pending answer. The honest answer was the one answer that
        made a fact permanently unhearable.

        THE RULE NOW, and each limb is a different obligation:
          * an id an OK has already resolved -> False, unchanged. C-S2: a
            duplicated delivery of a fact in hand must never post twice.
          * a non-OK whose `observed_at` is not later than the latest non-OK
            already held for that id -> False. Same message redelivered (or
            an older one arriving late, C-S1) is not new information.
          * a later non-OK -> True, and it SUPERSEDES the held one: the
            register carries the counterparty's most recent word, never a
            history (bitemporal restatement, not mutation-in-place of a fact).
          * an OK -> resolves the crossing, clears any unresolved entry, and
            posts as normal, whether or not a non-OK preceded it.

        A non-OK NEVER un-resolves a resolved crossing (limb 1 wins over limb
        3): a response with no payload cannot restate a value, so treating
        "not yet" as revoking cash already observed would be inventing a
        reversal the seam never sent. That is also the conservative direction
        -- it is exactly what this method did before."""
        cid = response.correlation_id
        if cid in self._resolved_correlation_ids:
            return False
        if response.status != WallStatus.OK:
            held = self._unresolved.get(cid)
            if held is not None and response.observed_at <= held.observed_at:
                return False
            self._unresolved[cid] = UnresolvedCrossing(
                correlation_id=cid,
                status=response.status,
                observed_at=response.observed_at,
            )
            return True
        self._unresolved.pop(cid, None)
        self._resolved_correlation_ids.add(cid)
        payload = response.payload
        # THE TERMINAL LEG (Q3). Only an OK closes a conversation, which is the
        # SAME rule this method already applies two branches up: a non-OK is
        # recorded as an `UnresolvedCrossing` and explicitly does not close the
        # crossing, so a register that closed on one would contradict the
        # consumer it lives in.
        #
        # THE LIMIT, named rather than papered over: an input-validation
        # rejection genuinely ends its exchange -- no outcome will ever follow --
        # and it arrives as `WallResponse(status=ERROR)`, which is
        # indistinguishable at this branch from an ERROR the transport raised on
        # a collection still perfectly alive at the bureau. The wire carries an
        # `ErrorDetail.code` that could separate them, but keying the register on
        # a code string would be attribution by spelling, and the company acting
        # on the difference is `crossing_silence`'s question, not this one. So a
        # terminating rejection stays OPEN here and is aged by the ladder, which
        # is the conservative direction: the company keeps expecting an answer
        # it will not get, and can say so, rather than quietly concluding.
        self._conversations.record_terminal(
            correlation_id=cid,
            message_type=type(payload).__name__,
            status=response.status,
            observed_at=response.observed_at,
        )
        if self._is_misdirected(payload):
            # SUSPENSE, not refusal and not a ledger post. The crossing is
            # marked resolved above and stays so: the message arrived, was read
            # and was answered, so a re-delivery of it must remain the same
            # no-op it is for any other observation (C-S2).
            self._misdirected.append(
                MisdirectedObservation(
                    correlation_id=cid,
                    account_id=payload.account_id,
                    payload_type=type(payload).__name__,
                    amount_gbp=getattr(payload, "amount_gbp", None),
                    observed_at=response.observed_at,
                )
            )
            return True
        if isinstance(payload, RemittanceAdvice):
            self._observe_remittance(payload, response)
        elif isinstance(payload, BacsArruddOutcome):
            self._observe_arrudd(payload, response)
        elif isinstance(payload, PaymentNotification):
            self._observe_notification(payload, response)
        elif isinstance(payload, SettlementConfirmation):
            self._observe_settlement(payload, response)
        elif isinstance(payload, AddacsAdvice):
            self._observe_addacs(payload, response)
        elif isinstance(payload, AuddisReport):
            self._observe_auddis(payload, response)
        else:
            raise ValueError(
                f"payment_observation_consumer: unrecognised observable payload "
                f"type {type(payload)!r} -- not one of "
                "OBSERVABLE_RESPONSE_PAYLOAD_TYPES"
            )
        return True

    def note_collection_request(self, request: WallRequest) -> None:
        """Record that the company SUBMITTED a collection -- leg 1 (Q3).

        Called at EMISSION, by the caller that sent the request, and this is the
        structural change pass 44 makes: until now every register on this
        consumer was written by an arrival, so a crossing existed, as far as the
        company was concerned, only once something came back about it. A
        collection lost on the way to the bureau and a collection never
        submitted read identically, and so did a collection still in the
        three-day cycle.

        NOT AN OBSERVATION, which is why it is a separate method and not a
        branch of `observe`. Nothing crossed the wall inbound here; this is the
        company writing down its own act, and it is the only admissible evidence
        that the act happened (see `ConversationRegister`'s docstring on why a
        message can never supply it).

        Idempotent on `correlation_id` (C-S2): re-submitting is the same
        exchange, and re-opening would discard legs already heard on it."""
        self._conversations.open_conversation(
            correlation_id=request.correlation_id,
            request_type=request.request_type,
            emitted_at=request.emitted_at,
        )
        # A DD collection's correlation id is the invoice it collects, so the desk knows which
        # bills it asked the bank for, and reads one due on a non-working day as on time if
        # collected the next working day.
        if getattr(request.payload, "rail", None) == PaymentRail.BACS_DIRECT_DEBIT:
            self.collections_journeys.note_bill_collected_by_direct_debit(request.correlation_id)

    def note_level_collection_request(self, request: WallRequest) -> None:
        """Record that the company submitted a LEVEL direct debit collection: the amount it set for
        the account, on the payment day, whatever the month's bill is. Leg 1 as
        `note_collection_request` records it, and the account's collections view reads it from then
        on as a level account (`arrears_engine.level_shortfall`)."""
        self.note_collection_request(request)
        payload = request.payload
        self._level_requests.setdefault(payload.account_id, []).append(
            (payload.requested_collection_date, round(payload.amount_gbp, 2),
             request.correlation_id))

    def level_schedule_of(self, account_id: str, payment_terms_days: int = 14
                          ) -> Optional[LevelSchedule]:
        """The account's level schedule as this company knows it, or None for an account it never
        collected a level amount from. A bill no level collection paid for (a leg off DD, a final
        bill) is asked on its own due date, at what it asked once a credit came off it."""
        requests = self._level_requests.get(account_id)
        if not requests:
            return None
        level_refs = {ref for _d, _g, ref in requests}
        asked = self.collections_journeys.asked_of
        bills = [(e, asked(e.invoice_ref, e.amount_gbp))
                 for e in self.ledger_book.ledger(account_id).events()
                 if e.event_type == LedgerEventType.BILL_DEBIT and e.invoice_ref not in level_refs]
        other = tuple((e.valid_time + dt.timedelta(days=payment_terms_days), gbp) for e, gbp in bills)
        return LevelSchedule(requests=tuple(requests), other_asks=other,
                             nil_refs=frozenset(e.invoice_ref for e, gbp in bills if gbp <= 0.005))

    def level_returns_of(self, account_id: str) -> List[dt.date]:
        """The value dates of the collections the bank returned on a level account (ARUDD): the only
        days its collections journey can open on a level collection."""
        if account_id not in self._level_requests:
            return []
        return sorted({f.value_date for f in self._dd_failures.get(account_id, [])})

    def observe_interim(self, interim: WallInterim) -> bool:
        """Process one NON-TERMINAL leg -- leg 2 of a multi-leg exchange (Q3).

        Returns True if newly filed, False for a redelivery of a leg already
        held: the same C-S2 dedup contract `observe`/`observe_unsolicited` use,
        so a transport that delivers twice cannot inflate `leg_count` into a
        measure of itself.

        RAISES `UnaskedLeg` for a `correlation_id` this company never opened.
        That refusal is deliberate and is the R15 clause of this leg -- see
        `ConversationRegister.record_interim`. It does NOT touch the ledger, the
        cash position, or any belief: an acknowledgement resolves nothing, so a
        version of this that moved a figure would be reading a resolution into
        the one message defined by not being one.

        REFUSES a payload the contract does not declare for THIS LEG (pass 50),
        matching `observe_unsolicited`'s final refusal and for the same reason:
        an outcome arriving as an acknowledgement is a routing error, and filing
        it would let a payload skip the response leg's checks by turning up in
        another envelope."""
        payload = interim.payload
        if not isinstance(payload, INTERIM_PAYLOAD_TYPES):
            raise ValueError(
                f"payment_observation_consumer: {type(payload).__name__!r} arrived "
                "on the interim leg but this seam does not declare it so -- "
                "see INTERIM_PAYLOAD_TYPES"
            )
        return self._conversations.record_interim(interim)

    def observe_wire_interim(self, wire: Any) -> bool:
        """`observe_interim`, for an interim leg that arrived AS BYTES inside a
        transport frame -- the form a real bureau delivers (atom EP6, pass 50).

        WHO SENT IT IS CHECKED FIRST, exactly as on the response leg. Until this
        existed the interim leg was live and UNFRAMED: an acknowledgement was
        accepted from anybody, on a crossing whose response leg had been
        authenticated since pass 39. That asymmetry is worse than an unbuilt
        leg, because the crossing looks authenticated when read from the
        response leg alone.

        TWO VERSION REFUSALS STACK BELOW THIS LINE and they catch different
        counterparties -- see `decode_framed_interim`: an interim stamped v1 is
        refused because that RELEASE has no such message, and one stamped v2
        from a participant the registry has on v1 only is refused because THAT
        COUNTERPARTY has not cut over.
        """
        _sender, interim = decode_framed_interim(
            wire, decode_payload=decode_interim_payload
        )
        return self.observe_interim(interim)

    def observe_wire_unsolicited(self, wire: Any) -> bool:
        """`observe_unsolicited`, for an advice that arrived AS BYTES inside a
        transport frame -- the form a real ADDACS feed delivers (atom EP6,
        pass 50).

        THIS IS THE LEG THE GAP MATTERED MOST ON. An ADDACS advice moves mandate
        belief, and until this existed it reached that belief from any caller at
        all: no participant named, no credential presented, no per-counterparty
        release check. The blind review's Q13 names exactly this shape -- an
        identity check absent from the path is "a control gap, not an
        abstraction".

        THE SENDER IS CHECKED TWICE OVER, and the second check exists only here.
        `decode_framed_notification` refuses a message whose document `sender`
        disagrees with the authenticated frame, because `sequence` is a position
        in ONE counterparty's stream: a participant relaying another's stream
        position would corrupt the very gap detector the field exists for, and
        the object-level entry point cannot see the difference because it has no
        frame to compare against.
        """
        _sender, notification = decode_framed_notification(
            wire, decode_payload=decode_unsolicited_payload
        )
        return self.observe_unsolicited(notification)

    def observe_moratorium_start_wire(self, wire: Any) -> Tuple[str, ...]:
        """Enter a Debt Respite moratorium the Secretary of State notified (SI 2020/1311 reg
        25(2)(b), W2_44) on this company's register, once per named account. Returns the record ids
        entered; a redelivered notice (same `notification_id`) enters nothing (C-S2).

        TRANSPORT: framed, authenticated against the Breathing Space register's fingerprint and
        version-checked (`decode_framed_notification`), from that sender only.

        THE FROZEN DEBT IS THIS COMPANY'S READING, not the notice's: the contract carries no amount,
        and moratorium debt is what was owed when the application was made (reg 6), so it is the
        account's own ledger balance on the day before the start. An account this company has never
        billed is still entered, at nothing owed: reg 14 makes the creditor search, and the hold
        has to be in place whatever the search finds."""
        sender, notification = decode_framed_notification(
            wire, decode_payload=decode_moratorium_start_payload)
        if (sender != BREATHING_SPACE_REGISTER_SENDER
                or notification.notification_type != MORATORIUM_START_NOTIFICATION_TYPE):
            raise ValueError(f"{sender!r}/{notification.notification_type!r} is not the Breathing "
                             "Space register's start notice, so it cannot open a moratorium")
        if notification.notification_id in self._moratorium_notices_seen:
            return ()
        self._moratorium_notices_seen.add(notification.notification_id)
        notice = notification.payload
        bs_type = BreathingSpaceType(notice.moratorium_type.value)
        applied_on = notice.start_date - dt.timedelta(days=1)
        entered = []
        for debt in notice.debts:
            account = debt.creditor_account_ref
            owed = (max(0.0, self.ledger_book.ledger(account).balance(applied_on))
                    if account in self.ledger_book.accounts() else 0.0)
            entered.append(self.breathing_space.register_entry(
                account, bs_type, notice.start_date, debt_frozen_gbp=round(owed, 2)).record_id)
        self._moratorium_records_by_ref[notice.register_entry_ref] = tuple(entered)
        return tuple(entered)

    def observe_moratorium_end_wire(self, wire: Any) -> Tuple[str, ...]:
        """Close the register records a Secretary of State end notice names (W2_45): the only way
        a mental health crisis moratorium, which has no fixed end, stops holding collections.
        Returns the record ids completed; a redelivered notice completes nothing.

        REFUSES an end notice for an entry this company never received a start for, naming it:
        an end with nothing to end is a broken stream, and guessing the account would close a
        moratorium the register never told us about."""
        sender, notification = decode_framed_notification(
            wire, decode_payload=decode_moratorium_end_payload)
        if (sender != BREATHING_SPACE_REGISTER_SENDER
                or notification.notification_type != MORATORIUM_END_NOTIFICATION_TYPE):
            raise ValueError(f"{sender!r}/{notification.notification_type!r} is not the Breathing "
                             "Space register's end notice, so it cannot end a moratorium")
        if notification.notification_id in self._moratorium_notices_seen:
            return ()
        notice = notification.payload
        records = self._moratorium_records_by_ref.get(notice.register_entry_ref)
        if records is None:
            raise ValueError(f"end notice for register entry {notice.register_entry_ref!r}, "
                             "which no start notice opened on this register")
        self._moratorium_notices_seen.add(notification.notification_id)
        for record_id in records:
            self.breathing_space.complete(record_id, notice.end_date)
        return records

    def conversation(self, correlation_id: str) -> Optional[CrossingConversation]:
        """The exchange behind one correlation id, or `None` where this company
        has no record of one at all."""
        return self._conversations.conversation(correlation_id)

    def conversations(self) -> Tuple[CrossingConversation, ...]:
        """Every exchange this company has a record of, oldest first."""
        return self._conversations.conversations()

    def open_conversations(self) -> Tuple[CrossingConversation, ...]:
        """Exchanges asked about and not yet terminally answered -- INCLUDING
        those nothing has come back on, the reading that did not exist before
        the request register."""
        return self._conversations.open_conversations()

    def multi_leg_conversations(self) -> Tuple[CrossingConversation, ...]:
        """Exchanges that got past the trivial ask/answer pair. Q3's own
        subject, made countable on a live run."""
        return self._conversations.multi_leg_conversations()

    def observe_unsolicited(self, notification: WallNotification) -> bool:
        """Process one UNSOLICITED inbound message (blind review Q2).

        Returns True if newly processed, False if this `(sender,
        notification_id)` has been seen before -- the same True/False dedup
        contract `observe` uses, for the same C-S2 reason.

        WHY THIS IS A SEPARATE ENTRY POINT AND NOT A BRANCH IN `observe`. The
        two primitives have genuinely different rules, and collapsing them
        would mean picking one set and being wrong for the other:

          * IDENTITY. `observe` dedups on `correlation_id` -- the company's own
            key for a thing it asked. There is no such key here, so identity is
            the SENDER's `notification_id`, scoped per sender.
          * RESOLUTION. A response can be superseded by a later answer on the
            same id (`_unresolved`); a notification resolves nothing and
            supersedes nothing. It is a fact that happened, not an answer that
            improved.
          * ORDER. A response set is deliberately order-blind. A notification
            stream is ORDERED, and the ordering carries the one fact this
            company could not otherwise have: what it never received.

        BELIEF IS STILL ORDER-INDEPENDENT. The sequence bookkeeping records
        arrival order, but the mandate belief this feeds is updated through
        `_update_mandate_belief`, which is a pure function of the observed set
        by `value_date`. So a stream replayed in any order reaches the same
        belief and the same gap reading -- the sequence tells the company what
        is MISSING, never what is TRUE.

        REFUSES rather than guesses on a notification this seam does not
        define, matching `observe`'s final `else`: a payload type the contract
        never declared unsolicited is a routing error, and accepting it here
        would let any payload skip the response leg's checks by arriving in the
        other envelope.
        """
        payload = notification.payload
        if not isinstance(payload, UNSOLICITED_PAYLOAD_TYPES):
            raise ValueError(
                f"payment_observation_consumer: {type(payload).__name__!r} arrived "
                "as unsolicited inbound but this seam does not declare it so -- "
                "see UNSOLICITED_PAYLOAD_TYPES"
            )
        sender = notification.sender
        seen_ids = self._notification_ids.setdefault(sender, set())
        if notification.notification_id in seen_ids:
            # C-S2: at-least-once delivery. A redelivery is a no-op and must
            # NOT re-count in the stream stats, or a chatty transport would
            # look like a busy counterparty.
            self._notification_duplicates[sender] = (
                self._notification_duplicates.get(sender, 0) + 1
            )
            return False
        seen_ids.add(notification.notification_id)

        sequences = self._notification_sequences.setdefault(sender, set())
        if sequences and notification.sequence < max(sequences):
            # C-S1: late arrival, the expected case. Recorded, never treated
            # as an error -- see `InboundStreamState.out_of_order_arrivals`.
            self._notification_out_of_order[sender] = (
                self._notification_out_of_order.get(sender, 0) + 1
            )
        sequences.add(notification.sequence)

        if self._is_misdirected(payload):
            # Same suspense answer the response leg gives (Q6): the message was
            # read and is accounted for in this stream's numbering -- a gap
            # must not open just because the advice was about a stranger's
            # mandate -- but it moves no belief of ours.
            self._misdirected.append(
                MisdirectedObservation(
                    correlation_id=notification.notification_id,
                    account_id=payload.account_id,
                    payload_type=type(payload).__name__,
                    amount_gbp=getattr(payload, "amount_gbp", None),
                    observed_at=notification.observed_at,
                )
            )
            return True

        self._observe_addacs(payload, notification)
        return True

    def inbound_stream(self, sender: str) -> InboundStreamState:
        """This company's reading of one counterparty's unsolicited feed.

        Recomputed from the observed set on every call rather than maintained
        incrementally, so a late straggler filling a hole makes the gap
        disappear without anyone having to remember to un-count it."""
        sequences = self._notification_sequences.get(sender, set())
        if not sequences:
            return InboundStreamState(
                sender=sender,
                received=0,
                first_sequence=None,
                last_sequence=None,
                missing_sequences=(),
                out_of_order_arrivals=self._notification_out_of_order.get(sender, 0),
                duplicates_suppressed=self._notification_duplicates.get(sender, 0),
            )
        low, high = min(sequences), max(sequences)
        return InboundStreamState(
            sender=sender,
            received=len(sequences),
            first_sequence=low,
            last_sequence=high,
            missing_sequences=tuple(sorted(set(range(low, high + 1)) - sequences)),
            out_of_order_arrivals=self._notification_out_of_order.get(sender, 0),
            duplicates_suppressed=self._notification_duplicates.get(sender, 0),
        )

    def inbound_senders(self) -> Tuple[str, ...]:
        """Every counterparty this company has heard unsolicited traffic from.

        Present so a caller can reach `inbound_stream` without already knowing
        the sender id -- an instrument that has to be told which feed to ask
        about can only ever check the feeds someone remembered to name."""
        return tuple(sorted(self._notification_sequences))

    @property
    def holds_account_roster(self) -> bool:
        """Whether this company can tell its own accounts from a stranger's.

        Public so that an empty `misdirected_observations()` is readable: False
        here means the question was never askable, which is a different fact
        from "nothing arrived for an account we do not supply" and must not be
        reported as the same clean bill."""
        return self._supplied_accounts is not None

    @property
    def supplied_accounts(self) -> Optional[frozenset]:
        """The roster itself, or None where none is held.

        Public for the reason `dd_failure_window_days` was made public: when the
        private attribute is the only route to a value, every instrument that
        needs it reaches for a constant somewhere else and reports the wrong
        company. A supplier knows its own account list; nothing here crosses the
        wall, because it is the company's own fact and not a read of the world."""
        return self._supplied_accounts

    def note_supplied_account(self, account_id: str) -> None:
        """Record that this company now supplies `account_id`.

        THE ROSTER GROWS, because a real supplier's does. The constructor form
        suits a harness that knows its whole book up front; a RUNNING company
        learns of an account when it acquires and bills one, which is what this
        is called at. It is the company writing down its OWN fact -- never a
        read of the world, and never derived from anything that arrived on the
        wire, which is the property that keeps the misdirection check from
        being a tautology.

        CALLING THIS STARTS A ROSTER on a consumer that held none: the company
        moves from "cannot tell whose account this is" to "can", and
        `holds_account_roster` flips with it. That is the intended transition
        and the reason the method exists rather than the roster being
        constructor-only."""
        if not isinstance(account_id, str) or not account_id:
            raise ValueError(
                "payment_observation_consumer: an account this company supplies "
                f"must be a non-empty id, got {account_id!r}"
            )
        current = self._supplied_accounts or frozenset()
        self._supplied_accounts = current | {account_id}

    def misdirected_observations(self) -> Tuple[MisdirectedObservation, ...]:
        """Everything that arrived, well-formed, about an account this company
        does not supply -- the suspense register (atom EP6, Q6). Empty and
        meaningless unless `holds_account_roster`."""
        return tuple(self._misdirected)

    def misdirected_cash_gbp(self) -> float:
        """Cash this company was told about that belongs to nobody it supplies,
        and therefore did NOT post. The figure that was invisible before pass
        42: it used to land in `portfolio_balance_gbp` under a phantom account
        and move no headline at all."""
        return round(
            sum(m.amount_gbp for m in self._misdirected if m.amount_gbp is not None), 2
        )

    def _is_misdirected(self, payload: Any) -> bool:
        """Is this payload about an account we do not supply?

        FAILS CLOSED IN BOTH DIRECTIONS THAT MATTER. With no roster held the
        answer is False -- the company genuinely cannot tell, and inventing a
        rejection would be worse than the gap `holds_account_roster` publishes.
        With a roster held, a payload carrying NO `account_id` RAISES rather
        than passing: every one of this seam's six response payload types
        declares `account_id` (`OBSERVABLE_PAYLOAD_FIELDS`), so an object
        without one is not a payload this consumer understands, and treating it
        as "not misdirected" would be the FAIL-OPEN-on-malformed pattern R15
        names."""
        if self._supplied_accounts is None:
            return False
        account_id = getattr(payload, "account_id", None)
        if not isinstance(account_id, str):
            raise ValueError(
                "payment_observation_consumer: an account roster is held but "
                f"payload {type(payload).__name__!r} carries no account_id -- "
                "this seam's payload types all declare one, so the roster check "
                "cannot be skipped for it"
            )
        return account_id not in self._supplied_accounts

    def _post_cash(
        self,
        *,
        account_id: str,
        amount_gbp: float,
        value_date: dt.date,
        observed_at: dt.datetime,
        correlation_id: str,
        remittance_ref: Optional[str],
    ) -> None:
        """Post ONE received-cash `LedgerEvent`, allocated via the ledger's
        existing remittance-else-oldest-first logic (`AccountLedger.allocate`,
        unchanged). `event_id` is derived deterministically from
        `correlation_id` alone -- a second post of the identical response is
        harmless (the ledger's own idempotent dedup), defence in depth on top
        of `observe()`'s own correlation-id gate."""
        event = LedgerEvent(
            event_id=observed_cash_event_id(correlation_id),
            account_id=account_id,
            event_type=LedgerEventType.PAYMENT_CREDIT,
            amount_gbp=round(amount_gbp, 2),
            valid_time=value_date,
            transaction_time=observed_at,
            remittance=(remittance_ref,) if remittance_ref else (),
        )
        walked = self.collections_journeys.walked_through(account_id)
        if (walked is not None and value_date <= walked
                and event.event_id not in self._behind_the_walk_ids):
            # Cash valued on a day this desk has already walked past: a step that day read the
            # balance without it. Counted, never refused -- the step was lawful on the ledger it read.
            self._behind_the_walk_ids.add(event.event_id)
            self.credits_behind_the_walk.append({
                "account_id": account_id, "value_date": value_date.isoformat(),
                "walked_through": walked.isoformat(), "amount_gbp": event.amount_gbp,
                "correlation_id": correlation_id})
        self.ledger_book.post(event)
        if remittance_ref:
            self._recognised_cash_refs.add(remittance_ref)

    def _prepayment_suitability(self, account_id: str, on: dt.date):
        """The S&RP finding on `on`. Asks the household first (`ask_prepayment_suitability`)
        unless answers from the last year are held (SLC 28.3), and records what it says. A seam
        that cannot answer records nothing, so the finding is "never asked"."""
        held = self.suitability_answers.get(account_id)
        current = (held is not None and held.asked_on <= on
                   and on < held.asked_on + dt.timedelta(days=FINDING_LAPSE_DAYS))
        if not current:
            said = self.collections_journeys.ask_prepayment_suitability(account_id, on)
            if said.get("answers") is not None:
                self.suitability_answers[account_id] = SuitabilityAnswers(
                    asked_on=on, **said["answers"])
        return assess_prepayment_suitability(on, answers=self.suitability_answers.get(account_id))

    def _post_plan_instalment(self, account_id: str, amount_gbp: float, value_date: dt.date,
                              reference: str) -> None:
        """A paid plan instalment, as the collections desk read it from the seam. Known on its
        value date (the desk's simplification 1) and earmarked to no invoice: it is a payment
        against the account's balance."""
        self._post_cash(account_id=account_id, amount_gbp=amount_gbp, value_date=value_date,
                        observed_at=dt.datetime.combine(value_date, dt.time(0, 0)),
                        correlation_id=reference, remittance_ref=None)

    def _psr_record_of_account(self, account_id: str) -> Optional[Any]:
        """The register's record for a billing account: the earliest active registration on any
        of its supply points. The register holds disclosures by point and the desk walks billing
        accounts, and one household's need covers both its fuels."""
        from company.billing.dd_review import billing_account_of

        household = account_id.removeprefix("ACC-")
        held = [r for r in self.psr_register.active_records
                if billing_account_of(r.account_id) == household]
        return min(held, key=lambda r: r.registration_date, default=None)

    def _post_desk_write_off(self, account_id: str, amount_gbp: float, on: dt.date,
                             rule: str, invoice_ref: Optional[str] = None) -> None:
        """The collections desk's write-off, posted on the day it is decided: statute-barred, or
        the closed-account write-off the month-end sweep would otherwise post later, one invoice
        at a time."""
        from company.billing.arrears_engine import (
            CLOSED_ACCOUNT_RULE,
            WriteOffReason,
            build_write_off_event,
        )
        reason = (WriteOffReason.UNECONOMIC_TO_PURSUE if rule == CLOSED_ACCOUNT_RULE
                  else WriteOffReason.STATUTE_BARRED)
        self.ledger_book.post(build_write_off_event(
            account_id, amount_gbp, reason, on,
            dt.datetime.combine(on, dt.time(23, 59)), invoice_ref=invoice_ref, note=rule))

    def _observe_remittance(self, payload: RemittanceAdvice, response: WallResponse) -> None:
        self._post_cash(
            account_id=payload.account_id,
            amount_gbp=payload.amount_gbp,
            value_date=payload.value_date,
            observed_at=response.observed_at,
            correlation_id=response.correlation_id,
            remittance_ref=payload.bank_reference,
        )

    def _observe_arrudd(self, payload: BacsArruddOutcome, response: WallResponse) -> None:
        if payload.outcome == DDOutcomeStatus.SUCCESS:
            self._post_cash(
                account_id=payload.account_id,
                amount_gbp=payload.amount_gbp,
                value_date=payload.value_date,
                observed_at=response.observed_at,
                correlation_id=response.correlation_id,
                remittance_ref=None,   # a DD collection is against the account, not one invoice ref
            )
            return
        # FAILURE: no cash moved. Recorded at FACE VALUE only -- see module
        # docstring on the epistemic-wall guarantee.
        obs = DDFailureObservation(
            mandate_ref=payload.mandate_ref,
            account_id=payload.account_id,
            amount_gbp=payload.amount_gbp,
            reason_category=payload.reason_category,
            reason_text=payload.reason_text,
            value_date=payload.value_date,
            observed_at=response.observed_at,
        )
        self._dd_failures.setdefault(payload.account_id, []).append(obs)
        if payload.reason_category in _MANDATE_TERMINAL_ARRUDD_REASONS:
            self._update_mandate_belief(
                mandate_ref=payload.mandate_ref,
                account_id=payload.account_id,
                state=MandateBeliefState.LIKELY_DEAD_BELIEVED,
                note=payload.reason_text,
                value_date=payload.value_date,
            )

    def _observe_notification(self, payload: PaymentNotification, response: WallResponse) -> None:
        if payload.status == DDOutcomeStatus.SUCCESS:
            self._post_cash(
                account_id=payload.account_id,
                amount_gbp=payload.amount_gbp,
                value_date=payload.value_date,
                observed_at=response.observed_at,
                correlation_id=response.correlation_id,
                remittance_ref=payload.reference,
            )
            return
        self._rail_failures.setdefault(payload.account_id, []).append(
            RailFailureNote(
                account_id=payload.account_id,
                reference=payload.reference,
                amount_gbp=payload.amount_gbp,
                value_date=payload.value_date,
                observed_at=response.observed_at,
            )
        )

    def _observe_settlement(self, payload: SettlementConfirmation, response: WallResponse) -> None:
        # Confirming note only -- do not double-count cash already recognised
        # via RemittanceAdvice/a successful ARUDD/PaymentNotification for the
        # same reference (NAMED SIMPLIFICATION, module docstring).
        if payload.reference in self._recognised_cash_refs:
            return
        self._post_cash(
            account_id=payload.account_id,
            amount_gbp=payload.amount_gbp,
            value_date=payload.cleared_value_date,
            observed_at=response.observed_at,
            correlation_id=response.correlation_id,
            remittance_ref=payload.reference,
        )

    def _observe_addacs(self, payload: AddacsAdvice, envelope: Any = None) -> None:
        # `envelope` is the WallResponse or WallNotification this advice
        # arrived in, and is deliberately UNUSED: the mandate belief is a pure
        # function of the payload's own `advice_type` and `value_date`, so the
        # same advice moves the belief identically whichever primitive carried
        # it. Kept in the signature because the sibling `_observe_*` handlers
        # all take it and a reader comparing them should see one shape.
        if payload.advice_type in _ADDACS_TERMINAL:
            state = MandateBeliefState.LIKELY_DEAD_BELIEVED
        else:  # PAYER_AMENDED / OTHER -- friction observed, not (believed) terminal
            state = MandateBeliefState.AT_RISK_BELIEVED
        self._update_mandate_belief(
            mandate_ref=payload.mandate_ref,
            account_id=payload.account_id,
            state=state,
            note=payload.advice_text,
            value_date=payload.value_date,
        )

    def _observe_auddis(self, payload: AuddisReport, response: WallResponse) -> None:
        if payload.status == AuddisStatus.NEW_INSTRUCTION_ACCEPTED:
            state = MandateBeliefState.ACTIVE_BELIEVED
        else:  # INSTRUCTION_REJECTED / CANCELLED
            state = MandateBeliefState.LIKELY_DEAD_BELIEVED
        self._update_mandate_belief(
            mandate_ref=payload.mandate_ref,
            account_id=payload.account_id,
            state=state,
            note=payload.status_text,
            value_date=payload.value_date,
        )

    def _update_mandate_belief(
        self,
        *,
        mandate_ref: str,
        account_id: str,
        state: MandateBeliefState,
        note: str,
        value_date: dt.date,
    ) -> None:
        """Overwrite the mandate belief ONLY if this observation is about a
        later (or equal, more-severe-wins-tie) `value_date` than whatever
        currently holds the belief -- a pure function of the observed SET,
        never of `observe()` call order (C-S1/C-S2 order-independence)."""
        existing = self._mandate_beliefs.get(mandate_ref)
        if existing is None or value_date > existing.last_value_date or (
            value_date == existing.last_value_date
            and _MANDATE_SEVERITY[state] >= _MANDATE_SEVERITY[existing.state]
        ):
            self._mandate_beliefs[mandate_ref] = MandateBelief(
                mandate_ref=mandate_ref,
                account_id=account_id,
                state=state,
                last_advice_text=note,
                last_value_date=value_date,
            )

    # -----------------------------------------------------------------
    # Belief read-out -- pure functions of the observed set (order-independent)
    # -----------------------------------------------------------------

    def mandate_belief(self, mandate_ref: str) -> MandateBelief:
        return self._mandate_beliefs.get(
            mandate_ref,
            MandateBelief(mandate_ref=mandate_ref, account_id="", state=MandateBeliefState.UNKNOWN),
        )

    def _arrears_risk_belief(self, account_id: str, as_of: dt.date) -> ArrearsRiskBelief:
        """COMPANY INFERENCE, never ground truth -- see module docstring's
        NAMED SIMPLIFICATIONS on how naive this heuristic deliberately is."""
        dd_failures = [
            f for f in self._dd_failures.get(account_id, [])
            if f.value_date <= as_of and (as_of - f.value_date).days <= self._dd_failure_window_days
        ]
        rail_failures = [
            f for f in self._rail_failures.get(account_id, [])
            if f.value_date <= as_of and (as_of - f.value_date).days <= self._dd_failure_window_days
        ]
        n = len(dd_failures) + len(rail_failures)
        hardship_suggestive = sum(
            1 for f in dd_failures if f.reason_category in _HARDSHIP_SUGGESTIVE_REASONS
        )
        # Tiered PURELY on repeat count -- a single observed failure (of any
        # reason) is noise, not a pattern (module docstring: "repeated
        # INSUFFICIENT_FUNDS -> rising belief", not a single occurrence).
        # `hardship_suggestive` only AMPLIFIES an already-repeated pattern
        # (n==2) from ELEVATED to HIGH; it never on its own turns a single
        # observation into more than WATCH.
        if n == 0:
            return ArrearsRiskBelief.NORMAL
        if n == 1:
            return ArrearsRiskBelief.WATCH
        if n == 2:
            return ArrearsRiskBelief.HIGH if hardship_suggestive >= 2 else ArrearsRiskBelief.ELEVATED
        return ArrearsRiskBelief.HIGH

    def expected_collection_misses(
        self,
        account_id: str,
        as_of: dt.date,
        grace_days: int = DEFAULT_RECONCILIATION_GRACE_DAYS,
        payment_terms_days: int = 14,
        disputed_refs: Sequence[str] = (),
    ) -> List[ExpectedCollectionMiss]:
        """DETECT missed expected collections by reconciling the company's OWN
        issued bills against its OWN observed cash (ruling 2026-07-25 §2). Returns
        one `ExpectedCollectionMiss` per undisputed open invoice that is
        `grace_days` past its due date with a positive outstanding balance --
        the through-the-wall signal for a missed push payment that emits no rail
        failure event.

        WHY THIS IS THROUGH THE WALL: it reads ONLY `age_open_items`, itself a
        pure function of this account's `AccountLedger` (issued `BILL_DEBIT`s and
        observed `PAYMENT_CREDIT`s posted from `WallResponse`s). It never touches
        `PaymentEvent.result`, channel, stress or segment -- exactly like a real
        supplier that knows what it billed and what cash arrived, and nothing
        about WHY a payment did not turn up.

        WHY IT CANNOT FAIL OPEN (R15, ruling §2): it keys on the ledger's actual
        `outstanding_gbp` at `as_of`, so an invoice paid LATE (cash arrived by
        `as_of`) has `outstanding == 0` and is NOT flagged. A detector that
        flagged every ever-overdue invoice regardless of received cash would
        drive the pure-recall detection gap toward zero by flagging everyone --
        the fail-open failure mode. Reading real cash is the guard; the mutation
        test `test_reconciliation_cannot_fail_open` proves a cash-blind variant
        wrongly flags a paid-late invoice while this one does not.

        DETECTION LATENCY (ruling §1): `grace_days` is the observability lag for
        a push-channel miss -- the detector is deliberately SILENT until an
        invoice is `grace_days` past due, so the residual latency is registered,
        never compressed to zero. Order-independent / replay-deterministic
        (C-S1/C-S2): a pure function of the observed ledger set at `as_of`."""
        ledger = self.ledger_book.ledger(account_id)
        aged = age_open_items(
            ledger,
            as_of=as_of,
            payment_terms_days=payment_terms_days,
            disputed_refs=disputed_refs,
        )
        billed_by_ref = _billed_by_invoice(ledger, as_of)
        misses: List[ExpectedCollectionMiss] = []
        for item in aged:
            if item.disputed:
                continue  # a held dispute does not dun and is not a "miss"
            if item.days_overdue < grace_days:
                continue  # within the reconciliation grace window -- not yet observable
            if item.outstanding_gbp <= 0:
                continue  # cash reconciled -- nothing missed (fail-open guard)
            billed = billed_by_ref.get(item.reference, item.outstanding_gbp)
            misses.append(ExpectedCollectionMiss(
                account_id=account_id,
                invoice_ref=item.reference,
                billed_gbp=billed,
                received_gbp=round(max(0.0, billed - item.outstanding_gbp), 2),
                shortfall_gbp=round(item.outstanding_gbp, 2),
                due_date=item.due_date,
                detected_as_of=as_of,
                days_latency=item.days_overdue,
            ))
        misses.sort(key=lambda m: (m.due_date, m.invoice_ref))
        return misses

    def unresolved_crossings(
        self,
        account_id: Optional[str] = None,
        as_of: Optional[dt.date] = None,
    ) -> List[UnresolvedCrossing]:
        """Crossings whose latest answer was non-OK -- what the company was
        TOLD it does not yet have, as distinct from what it never heard about.

        `as_of` applies the Blindfold to the register itself: a crossing whose
        answer arrived after the decision clock is not knowable at `as_of` and
        is excluded, exactly as `snapshot`'s other fields are filtered.

        ATTRIBUTION, and its limit stated rather than implied. A non-OK
        response carries NO payload by construction, so it carries no
        `account_id` -- the correlation id is the whole of what arrived. With
        `account_id` given, a crossing is attributed by EXACT equality between
        its `correlation_id` and one of that account's own billed
        `invoice_ref`s. That join is exact where the caller sets
        `correlation_id == invoice_ref` (the DD path in the live triad) and
        matches NOTHING otherwise -- deliberately: a customer-initiated push
        payment quotes no invoice reference, and inferring the account by
        parsing the id would be attribution by substring, which is wrong more
        quietly than it is right. Unattributable crossings are still visible in
        the account-less call, which is the register's complete reading."""
        crossings = [
            c for c in self._unresolved.values()
            if as_of is None or c.observed_at.date() <= as_of
        ]
        if account_id is not None:
            billed_refs = set(_billed_by_invoice(
                self.ledger_book.ledger(account_id),
                as_of if as_of is not None else dt.date.max,
            ))
            crossings = [c for c in crossings if c.correlation_id in billed_refs]
        crossings.sort(key=lambda c: (c.observed_at, c.correlation_id))
        return crossings

    def silence_ladder(
        self,
        as_of: dt.datetime,
        account_id: Optional[str] = None,
    ) -> List[SilenceConclusion]:
        """Every open crossing, AGED -- how long it has been since the company
        last heard anything, and what it therefore owes (atom EP6, pass 41, the
        blind review's Q5).

        THE GAP THIS CLOSES. `unresolved_crossings` answers "what am I waiting
        for"; nothing answered "how long have I been waiting, and is that too
        long". A crossing the counterparty said 'not yet' to and then never
        mentioned again read identically at one minute and at one year, because
        the register has no clock in it. This method is that clock, and
        `company.interfaces.crossing_silence` is where the horizons and the
        obligation at each one are defined -- deliberately not here, because the
        ladder is a property of the WALL and not of payments.

        NOTHING MOVES. This is a pure read: no crossing is evicted, no status is
        rewritten, and calling it twice changes nothing. A crossing does not
        leave the register by expiry (`UnresolvedCrossing`'s own rule, which
        pass 41 preserves deliberately) -- ageing out is not being answered, and
        a company that dropped the crossing at five working days would be
        assuming a resolution the seam never sent.

        THE CONCLUSION IS THE COMPANY'S, NEVER THE COUNTERPARTY'S. At the
        abandonment horizon a `SilenceConclusion` carries
        `concluded_status=WallStatus.TIMEOUT` -- manufactured by this company's
        own clock, because no message will ever bring it. The counterparty's own
        last word stays in `heard_status`, and the register keeps it unaltered.
        A real counterparty that has gone quiet cannot send you a TIMEOUT; if
        the company wrote one into the register it would be inventing a message
        it never received.

        SENSING ONLY (ruling 2026-07-25 s2). The obligations returned are
        strings naming what SHOULD happen. Nothing here dunns, flags, prices,
        provisions, or re-requests -- those remain the director's reserved
        dunning/debt/provisioning decisions.

        `as_of` is a datetime, not a date, because the first horizon is one
        MINUTE and a date cannot express it. It applies the Blindfold exactly as
        `unresolved_crossings` does: a crossing heard after the decision clock
        is not visible here either.

        TWO BOOKS, ONE LADDER (pass 46), and the second one is the whole reason
        this method changed. Until now it read only `_unresolved` -- crossings
        the counterparty had SPOKEN about -- so a collection submitted and never
        answered at all was not aged, it was ABSENT. That is the gap pass 41
        recorded against itself ("initial silence is invisible... nothing
        records that the company asked") and pass 44 removed the cause of by
        opening a conversation at emission. Both books are read here:

          * `_unresolved` -- the counterparty answered, non-OK. Receipt is
            proven by the answer, so `SilenceOrigin.ANSWER`.
          * `_conversations` -- the company asked. If an interim came back,
            `ACKNOWLEDGEMENT`; if nothing has, `OUR_OWN_REQUEST`, and the
            obligation the conclusion carries is the one that refuses a re-send
            (`crossing_silence.UNRECEIPTED_OBLIGATION`).

        THE SAME CROSSING CAN BE IN BOTH, and it is deduplicated by
        `correlation_id` with the unresolved entry winning, because a status is
        the richer word: a non-OK response does NOT close a conversation (see
        `observe`), so a crossing answered "not yet" sits in the open register
        AND in the open conversation book, and counting it twice would report
        one silence as two.

        WHICHEVER SPOKE LAST STARTS THE CLOCK. An interim arriving after a "not
        yet" is the counterparty speaking more recently than its own last
        status, so the silence began at the interim -- taking the older instant
        would report a longer silence than the company actually experienced.
        The status stays the counterparty's last STATUS word either way; the two
        fields answer different questions and are not merged.
        """
        # (status, silent_since, origin) per crossing. The unresolved register
        # is loaded first so the conversation pass can see what it must not
        # duplicate.
        aged: Dict[str, Tuple[Optional[WallStatus], dt.datetime, SilenceOrigin]] = {}
        for crossing in self.unresolved_crossings(as_of=as_of.date()):
            if crossing.observed_at <= as_of:
                aged[crossing.correlation_id] = (
                    crossing.status,
                    crossing.observed_at,
                    SilenceOrigin.ANSWER,
                )
        for conversation in self._conversations.conversations():
            if not conversation.is_open_at(as_of):
                continue
            cid = conversation.correlation_id
            silent_since = conversation.silent_since(as_of=as_of)
            acknowledged = conversation.acknowledged(as_of=as_of)
            held = aged.get(cid)
            if held is not None:
                status, heard_at, _origin = held
                # Only an acknowledgement can move the clock forward off a
                # status. Guarding on it rather than on the instant alone
                # matters: `silent_since` falls back to the company's own
                # emission, and a response timestamped before it (clock skew on
                # the wire) would otherwise relabel a crossing nothing
                # acknowledged as acknowledged.
                if acknowledged and silent_since > heard_at:
                    aged[cid] = (status, silent_since, SilenceOrigin.ACKNOWLEDGEMENT)
                continue
            aged[cid] = (
                None,
                silent_since,
                SilenceOrigin.ACKNOWLEDGEMENT if acknowledged
                else SilenceOrigin.OUR_OWN_REQUEST,
            )
        if account_id is not None:
            # The same exact-equality join `unresolved_crossings` documents and
            # for the same reason -- a correlation id is attributable to an
            # account only where the caller set it to that account's own invoice
            # ref, and inferring one by parsing the id would be attribution by
            # substring.
            billed_refs = set(_billed_by_invoice(
                self.ledger_book.ledger(account_id), as_of.date()
            ))
            aged = {cid: v for cid, v in aged.items() if cid in billed_refs}
        return [
            conclude_silence(
                correlation_id=cid,
                heard_status=status,
                silent_since=silent_since,
                as_of=as_of,
                origin=origin,
            )
            for cid, (status, silent_since, origin) in sorted(
                aged.items(), key=lambda item: (item[1][1], item[0])
            )
        ]

    #: How a run's segment string names itself to `collections_snapshot`. RESIDENTIAL is the
    #: fallback because this book is overwhelmingly domestic AND because the segment only selects a
    #: DUNNING PATH here -- it does not touch `undisputed_overdue_gbp`, which is the one field the
    #: arrears state reads, so an unrecognised segment cannot change the answer.
    _AR_SEGMENTS = {
        "resi": Segment.RESIDENTIAL,
        "residential": Segment.RESIDENTIAL,
        "micro_sme": Segment.MICRO_SME,
        "sme": Segment.SME,
        "SME": Segment.SME,
        "ic": Segment.IC,
        "I&C": Segment.IC,
    }

    def arrears_state(
        self,
        account_id: str,
        as_of: dt.date,
        previous_as_of: dt.date,
        segment: str = "resi",
    ) -> str:
        """Where this account stands on THIS COMPANY's receivable, as one of
        `churn_model.ARREARS_STATES`.

        THE READ LIVES HERE AND NOT IN THE HARNESS, and that is an epistemic-wall fact rather
        than a filing preference. A bridge module that imported `arrears_engine` and `churn_model`
        to do this itself would create `simulation.run_phase2b -> company.billing.arrears_engine`
        and `-> company.crm.churn_model` -- two edges the wall-crossing register has already
        RULED CUT, one of which died in `15125f388` and would have come back. Inside `company/`
        the same three imports are company-to-company and cross nothing. The harness asks; it does
        not assemble.

        `previous_as_of` IS REQUIRED AND HAS NO DEFAULT. Ofgem CIM w6 Table 56's positive column
        is "keeping up is getting HARDER" -- a DIRECTION, which no single reading of any ledger
        can be (`churn_model.arrears_state_from_collections`). What the right interval is depends
        on how often the caller's book bills, which this class does not know and must not guess: a
        default here would be a window nobody chose, applied to every caller. The SAME ledger is
        read at both dates rather than a stored copy, so the two readings are one bookkeeping on
        two clocks.

        An account this company holds no ledger for returns `unknown`. An empty ledger reads zero
        overdue, and calling that `no_debt` would hand Table 56's 0.79x -- a claim that this
        household shops LESS than average -- to a household nobody has ever billed.
        """
        if account_id not in self.ledger_book.accounts():
            return ARREARS_STATE_UNKNOWN
        ar_segment = self._AR_SEGMENTS.get(segment, Segment.RESIDENTIAL)
        return arrears_state_from_collections(
            self._collections_view(account_id, ar_segment, as_of),
            self._collections_view(account_id, ar_segment, previous_as_of),
        )

    def unpaid_bills_by_age(
        self, account_id: str, as_of: dt.date, segment: str = "resi",
    ) -> Optional[Tuple[Tuple[float, int], ...]]:
        """`(unpaid GBP, days since the bill)` for every bill this company is still owed on this
        account at `as_of`, oldest first, off its OWN ledger -- or `None` for an account it holds
        no ledger for, which is "never billed" and not "owes nothing".

        DAYS SINCE THE BILL, not days past due, because that is the clock the published provision
        rates are stated on ("days beyond invoice date", Centrica ARA 2025 Note 17) and the pricing
        arm prices against those rates. Each accounting model is read its own way, as
        `collections_snapshot` reads it: a rolling (residential) balance by FIFO, bill by bill, and
        an open-item (business) account invoice by invoice, disputed invoices left out.
        """
        if account_id not in self.ledger_book.accounts():
            return None
        ledger = self.ledger_book.ledger(account_id)
        if self._AR_SEGMENTS.get(segment, Segment.RESIDENTIAL).is_business:
            terms = 14  # `collections_snapshot`'s own default, so due - terms is the issue date
            return tuple(
                (it.outstanding_gbp, it.days_overdue + terms)
                for it in age_open_items(ledger, as_of, terms)
                if not it.disputed and it.outstanding_gbp > 0.005
            )
        return tuple(
            (gbp, (as_of - billed).days)
            for billed, gbp in fifo_unpaid_bills(ledger, as_of)
            if gbp > 0.005
        )

    def billed_gbp_between(self, account_id: str, start: dt.date, end: dt.date) -> Optional[float]:
        """Money this company BILLED this account in `(start, end]`, off its own ledger -- the
        denominator a non-payment share is taken over, read from the same book as its numerator.
        `None` for an account it holds no ledger for."""
        if account_id not in self.ledger_book.accounts():
            return None
        return round(sum(
            e.amount_gbp for e in self.ledger_book.ledger(account_id).events()
            if e.event_type == LedgerEventType.BILL_DEBIT and start < e.valid_time <= end
        ), 2)

    def default_belief_rate(
        self,
        as_of: dt.date,
        arrears_state: str,
        *,
        payment_method_of,
        arrears_state_at,
        prior_by_arrears_state: bool = False,
    ) -> float:
        """The expected bad-debt charge per GBP billed for a renewal on `as_of` by an account in
        `arrears_state`, learned from THIS company's own book (`company.pricing.default_belief`),
        from outcomes it knew before then. Not keyed on the account's payment method: the price
        it feeds may not depend on how a household pays.

        The read lives here for the reason `arrears_state` does: the ledger is this class's, and a
        bridge that assembled it would import the pricing package across the wall. The two
        callables are what this class cannot know: which method each account paid by on a date (the
        company's own register, held outside the ledger, and needed only to read each charge on
        its published provision row) and the arrears clock (the caller's
        billing cadence). Each account-year is read once and kept, so asking at every renewal
        costs one walk of each resolved year.
        """
        from company.pricing.default_belief import default_belief, observe_book

        memo = self.__dict__.setdefault("_default_belief_memo", {})
        observations = observe_book(
            self.ledger_book, as_of=as_of, payment_method_of=payment_method_of,
            arrears_state_at=arrears_state_at, memo=memo)
        return default_belief(observations, decided_on=as_of, arrears_state=arrears_state,
                              held_on_a_save=self.__dict__.get("_held_on_a_save", {}),
                              prior_by_arrears_state=prior_by_arrears_state).rate

    def account_held_on_a_save(self, account_id: str, saved_from: dt.date) -> None:
        """Record that THIS company held `account_id` on a save whose first saved term starts on
        `saved_from`. A supplier knows whom it saved. The belief stops reading that account's
        outcomes from then (`default_belief`, "a save does not teach the bad-debt rate"); the first
        save's date is kept, as a later save starts inside an already-saved account's record."""
        held = self.__dict__.setdefault("_held_on_a_save", {})
        if account_id not in held or saved_from < held[account_id]:
            held[account_id] = saved_from

    def provision_stock(self, on: dt.date, *, payment_method_of, crisis_overlay: bool = False,
                        arrears_overlay: bool = False) -> dict:
        """The bad-debt provision this company holds on `on` against its own receivables, by footing
        and age band (`company.pricing.default_belief.provision_stock`). Read off this class's
        ledger for the reason `default_belief_rate` is; `payment_method_of(account, date)` is the
        company's own method register, which this class does not hold. `crisis_overlay` grosses
        the forward-looking overlay onto the stock (`bad_debt_provision.with_crisis_overlay`);
        `arrears_overlay` takes it as the larger of the cap term and the arrears term read off this
        ledger (`bad_debt_provision.arrears_overlay_share`), and implies the overlay."""
        from company.finance import bad_debt_provision
        from company.pricing.default_belief import provision_stock

        out = provision_stock(self.ledger_book, on=on, payment_method_of=payment_method_of)
        if bad_debt_provision.FORECAST_PROVISION_CHARGE:
            out = bad_debt_provision.with_forecast_provision(
                out, self.ledger_book, on=on, payment_method_of=payment_method_of)
            if out["provision_gbp"] is None:
                # Nothing to gross an overlay onto: the stock says it cannot tell, and why.
                crisis_overlay = arrears_overlay = False
        if arrears_overlay:
            arrears = bad_debt_provision.arrears_overlay_share(
                self.ledger_book, on, memo=self.__dict__.setdefault("_arrears_series_memo", {}))
            out = bad_debt_provision.with_crisis_overlay(out, on, arrears)
        elif crisis_overlay:
            out = bad_debt_provision.with_crisis_overlay(out, on)
        if bad_debt_provision.ROLL_RATE_PROVISION:
            out["roll_rate"] = bad_debt_provision.roll_rate_provision_stock(
                self.ledger_book, on=on, payment_method_of=payment_method_of,
                memo=self.__dict__.setdefault("_roll_rate_memo", {}))
        return out

    def debt_recovery_record(self, on: dt.date, *, payment_method_of,
                             offers: Sequence[float] = ()) -> dict:
        """What this company's own books say about its written-off debt on `on`, for publishing at a
        run's end (KNIFE3; debt_and_collections.md s.7.7): every write-off with its GBP and
        `invoice_ref`, the per-debt learner's reading (`cash_forecast_provision.learn`), and, for each
        written-off debt the learner can see, whether `sells_written_off_debt` would sell it at each
        offered price per GBP in `offers`. Ledger and register only; nothing of the world's is read.

        The sale decisions pass `sensitive=False`: this ledger does not hold the vulnerability
        register, so a debt the rule would refuse to sell as sensitive is shown as its price
        decision. The learner sees a write-off only if its ref names a bill on the same ledger;
        `write_offs` lists them all, so the two counts differ by exactly the ones it cannot see."""
        from company.billing.collections_journey import sells_written_off_debt
        from company.finance.cash_forecast_provision import _written_off, learn

        rows, debts = [], []
        for account in self.ledger_book.accounts():
            ledger = self.ledger_book.ledger(account)
            for e in ledger.events_through(on):
                if e.event_type == LedgerEventType.WRITE_OFF_CREDIT:
                    rows.append({"account": account, "date": e.valid_time.isoformat(),
                                 "gbp": round(float(e.amount_gbp), 2),
                                 "invoice_ref": e.invoice_ref or None, "reason": e.reason})
            debts.extend((account, *d) for d in _written_off(ledger, on))
        rates = learn(self.ledger_book, as_of=on, payment_method_of=payment_method_of)
        total = sum(r["gbp"] for r in rows)
        with_ref = sum(r["gbp"] for r in rows if r["invoice_ref"])
        cells = {}
        for cell, (wo, got, n) in sorted(rates.written_off_by_cell.items()):
            cells["over_a_year_past_due" if cell.over_a_year_past_due else "under_a_year_past_due"] = {
                "written_off_gbp": round(wo, 2), "recovered_gbp": round(got, 2), "debts": n,
                "expected_recovery": round(rates.written_off_recovery_for(cell), 4)}
        sales = []
        for account, wo_on, gbp, cell, _cash in debts:
            expected = rates.written_off_recovery_for(cell)
            sales.append({"account": account, "written_off_on": wo_on.isoformat(),
                          "gbp": round(gbp, 2), "over_a_year_past_due": cell.over_a_year_past_due,
                          "expected_recovery": round(expected, 4),
                          "sold_at": {f"{o:.3f}": sells_written_off_debt(o, expected) for o in offers}})
        return {
            "as_of": on.isoformat(),
            "write_offs": rows,
            "written_off_gbp": round(total, 2),
            "written_off_gbp_with_invoice_ref": round(with_ref, 2),
            "share_of_gbp_with_invoice_ref": round(with_ref / total, 4) if total > 0 else None,
            "learned": {
                "remittance_lag_days": rates.remittance_lag_days,
                "written_off_gbp": round(rates.written_off_gbp, 2),
                "recovered_gbp": round(rates.written_off_recovered_gbp, 2),
                "debts": rates.written_off_debts,
                "written_off_recovery": round(rates.written_off_recovery, 4),
                "by_cell": cells},
            "sale_decisions": sales,
        }

    def write_off_closed_balances(self, on: dt.date) -> List[LedgerEvent]:
        """Write off what each closed account still owes once its final bill is a year old
        (`arrears_engine.closed_balance_write_offs`), reading this class's ledger as it stood on
        `on`, and return the write-offs posted."""
        from company.billing.arrears_engine import closed_balance_write_offs

        return closed_balance_write_offs(
            self.ledger_book, on, dt.datetime.combine(on, dt.time(23, 59)))

    def advance_collections_journey(
        self, account_id: str, through: dt.date, segment: str = "resi",
    ) -> None:
        """Walk this account's collections journey forward to `through` on its own ledger (EP4).

        The caller guarantees every event with a value date up to `through` has been posted -- the
        same no-look-ahead the arrears state keeps. An account this company has never billed has no
        journey and is left alone."""
        if account_id not in self.ledger_book.accounts():
            return
        ar_segment = self._AR_SEGMENTS.get(segment, Segment.RESIDENTIAL)
        self.collections_journeys.advance(
            self.ledger_book.ledger(account_id), ar_segment, through)

    def _collections_view(self, account_id: str, segment: Segment, as_of: dt.date,
                          meter_carried_gbp: float = 0.0) -> dict:
        """This account's collections snapshot at one date, off this company's own ledger. A level
        DD account is read on its schedule only while it is still collected that way (`on_level_dd`).
        `meter_carried_gbp`: the desk's ladder view leaves out debt a meter carries (EP4 B1b)."""
        ledger = self.ledger_book.ledger(account_id)
        schedule = self.level_schedule_of(account_id)
        on_level = schedule is not None and on_level_dd(ledger, schedule, as_of)
        return collections_snapshot(
            ledger,
            segment,
            accounting_model_is_open_item=segment.is_business,
            as_of=as_of,
            moratorium_active=self.breathing_space.moratorium_active(account_id, as_of),
            level_schedule=schedule if on_level else None,
            # One that has left it owes a closing statement for the scheme's debit (`left_level_asks`).
            left_level=(left_level_asks(ledger, schedule, as_of, dunned_at=self.collections_journeys
                                        .dunning_at_leaving(account_id))
                        if schedule is not None and not on_level else None),
            meter_carried_gbp=meter_carried_gbp,
        )

    def snapshot(
        self,
        account_id: str,
        as_of: dt.date,
        disputed_refs: Sequence[str] = (),
        payment_terms_days: int = 14,
        reconciliation_grace_days: int = DEFAULT_RECONCILIATION_GRACE_DAYS,
    ) -> PaymentBeliefSnapshot:
        """The belief read-out for one account -- H27's gap-scoring surface.
        Pure function of everything `observe()`d so far for this account
        (order-independent, replay-deterministic): calling this twice with
        the same `as_of` after the same set of `observe()` calls (in any
        order) returns an equal snapshot.

        `as_of` is the run's decision date and is REQUIRED; None is refused. It used to fall back
        to `dt.date.today()`, so a caller that forgot it aged a 2019 book against the machine's
        calendar and every open item read as years overdue."""
        if as_of is None:
            raise ValueError(
                f"{account_id}: snapshot needs the run's as_of date; there is no wall-clock "
                "default, because a simulated run must never read today's date"
            )
        ledger: AccountLedger = self.ledger_book.ledger(account_id)
        allocation = ledger.allocate(disputed_refs=disputed_refs, as_of=as_of)
        aged_items = age_open_items(
            ledger, as_of=as_of, payment_terms_days=payment_terms_days, disputed_refs=disputed_refs
        )
        balance_aged = age_balance(ledger, as_of=as_of, payment_terms_days=payment_terms_days)
        buckets = ageing_buckets(aged_items)
        bal_summary = ledger.balance_summary(as_of=as_of)
        mandates = {
            mr: mb for mr, mb in self._mandate_beliefs.items() if mb.account_id == account_id
        }
        dd_failures = sorted(
            (f for f in self._dd_failures.get(account_id, []) if f.value_date <= as_of),
            key=lambda f: (f.value_date, f.mandate_ref),
        )
        rail_failures = sorted(
            (f for f in self._rail_failures.get(account_id, []) if f.value_date <= as_of),
            key=lambda f: (f.value_date, f.reference),
        )
        collection_misses = self.expected_collection_misses(
            account_id,
            as_of=as_of,
            grace_days=reconciliation_grace_days,
            payment_terms_days=payment_terms_days,
            disputed_refs=disputed_refs,
        )
        return PaymentBeliefSnapshot(
            account_id=account_id,
            as_of=as_of,
            allocation=allocation,
            aged_items=aged_items,
            balance_aged_item=balance_aged,
            ageing_buckets=buckets,
            balance_summary=bal_summary,
            mandate_beliefs=mandates,
            arrears_risk_belief=self._arrears_risk_belief(account_id, as_of),
            recent_dd_failures=dd_failures,
            recent_rail_failures=rail_failures,
            detected_collection_misses=collection_misses,
            unresolved_crossings=self.unresolved_crossings(account_id, as_of=as_of),
            cash_position_note=_cash_position_note(bal_summary),
        )

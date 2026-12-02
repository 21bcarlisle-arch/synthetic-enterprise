"""COUPLED-TRIAD runner for the W2_11 <-> D5 pair -- payment belief-vs-truth
(atom H27_payment_belief_gap). Fourth piece of the D5 decomposition: W2_11
source / W4_4 seam / D5 consumption / **H27 gap (this module)**.

This is HARNESS code. It sits OUTSIDE the epistemic wall by design and is the
ONLY layer permitted to hold the hidden SIM truth (`PaymentEvent`, generated
straight from `simulation.payment_behaviour_source`) and the company's
observable-only belief (`PaymentBeliefSnapshot`, built by
`company.billing.payment_observation_consumer.PaymentObservationConsumer`
from nothing but `WallResponse`s crossing the W4_4 seam) side by side to
compute the belief-vs-truth GAP (COUPLED_TRIAD_DESIGN.md 1.3). It lives in
tools/ -- NOT under company/ or saas/ -- so it is not scanned by the
epistemic verifier and may legitimately import ``simulation.*``.

THE COUPLED LOOP (3 loops):

  1. SIM adds depth   -- `simulation.payment_behaviour_source` generates each
                         customer's payment TRUTH (on-time / late / DD-failed
                         / non-DD-failed, and the true DD-failure reason)
                         from a stress-varying resi population.
  2. COMPANY copes    -- the truth crosses the W4_4 seam
                         (`simulation.payment_seam_adapter.emit_wall_responses`)
                         into `WallResponse`s -- the ONLY thing the company
                         ever sees. `PaymentObservationConsumer` turns that
                         stream into belief: cash allocation (via the shared
                         ledger), ageing, and a naive `arrears_risk_belief`
                         built purely from OBSERVED DD-failure/rail-failure
                         counts.
  3. HARNESS measures -- this module scores the gap on THREE dimensions
                         (detection, belief, ageing -- see METRIC CHOICE
                         below), using `background.gap_metric`'s existing
                         scorers, never a bespoke metric.

THE BLIND SPOT THIS SCENARIO IS BUILT TO EXPOSE (C-S1, adapter docstring):
a FAILED non-Direct-Debit payment (standing_order/card/prepayment) produces
NO WallResponse at all -- a real supplier's bank feed has nothing to report
for a missed push-payment. `PaymentObservationConsumer.arrears_risk_belief`
is built ONLY from OBSERVED DD/rail failures, so it structurally CANNOT see
these. Truth still contains them (this harness reads `PaymentEvent.result`
directly). That structural asymmetry is what the detection and belief gaps
below measure -- and per R12/R13 a near-zero gap here would be a RED FLAG
(a leak), never a success.

METRIC CHOICE per dimension (design section 1.4, "pick the shape that fits"):
  * DD-failure detection -> `detection_gap` (formula d). truth_set = every
    (customer, period) that TRULY failed to pay (any channel -- DD or not);
    flagged_set = every (customer, period) the company's belief shows as an
    OBSERVED DD failure (`PaymentBeliefSnapshot.recent_dd_failures`, matched
    back to its period by `value_date`). The no-remittance blind spot means
    every non-DD failure is a guaranteed miss -> gap > 0 by construction, not
    by tuning (R12).
  * arrears/cash-position -> `belief_gap` (formula c, TV distance). Each
    customer gets a FOUR-LEVEL severity label (normal/watch/elevated/high)
    computed by the SAME thresholding shape `PaymentObservationConsumer.
    _arrears_risk_belief` uses (count of unresolved failures, amplified by a
    hardship-suggestive reason) -- applied TWICE, independently: once to the
    TRUTH's full failure count (every channel, this harness's own read of
    `PaymentEvent`), once read straight off the company's own
    `arrears_risk_belief` (DD/rail-observed count only). Same rule, two
    different-coverage inputs -- the R15 independence pattern the W2_9<->C11
    pair already established, not a tautology (the rule is not re-deriving
    its own answer from its own inputs).
  * ageing -> `ageing_gap` (formula g, atom D7_ageing_gap_metric_reshape).
    Per invoice, the TRUE 30/60/90+ bucket (this module's own `_ageing_bucket`,
    applied to the true "did this genuinely resolve by as_of" fact) vs the
    BELIEF bucket read off the company's own open-item ageing
    (`PaymentObservationConsumer.snapshot().aged_items`).
    THE TWO SIDES RUN THE SAME RULE OVER DIFFERENT COVERAGE, and until
    2026-08-10 they ran the same rule because the truth side IMPORTED the
    organ's `age_bucket` (atom D21, H27 Expert Hour #5). That made the
    dimension whose subject is debt DATING structurally unable to see a
    company dating error -- `wrong_bucket` was 0 by construction, not by luck
    -- and it sat under a `COVERAGE_ONLY_CLAIM_CONTRACT` exemption asserting
    the opposite of this paragraph. The rule is now harness-owned and pinned
    against the organ's; the dimension is enrolled in the coverage-only
    control, where it measures a residual of exactly 0 and an organ-only
    dating drift takes it off 0.
    THIS DIMENSION USED `misapplication_gap` AND NO LONGER DOES. The D6
    DISCOVER (docs/design/D6_PAYMENT_AGEING_GAP_VALIDITY_DISCOVER.md) refuted
    that shape three ways against the unchanged criterion: gap>1 did NOT mean
    worse-than-no-skill; prevalence alone swung the score twentyfold with the
    company held literally fixed; and a Hamming error rate is blind to bucket
    ORDER (believing a 90+ debt is 60-90 scored the same as not seeing it).
    The buckets are ORDERED, so the dimension now reports date DISPLACEMENT
    plus the two error directions on their own denominators -- understated
    (debt believed settled) and overstated (the ageing REPORT's overstatement
    at `as_of`; NOT the wrongful-dunning exposure, which the detection
    dimension publishes -- atom D16) -- and carries no prevalence-shaped
    baseline at all. Both directions are scored over the SAME never-flaggable
    band the detection dimension uses, since D16.
  * allocation -- ATTEMPTED, HONESTLY DROPPED (see module note "ON
    ALLOCATION" below): `misapplication_gap`'s no-skill baseline needs a
    SMALL shared label space; a per-invoice `invoice_ref` is effectively
    unique per (customer, period), so a "majority class" over that space is
    meaningless (every class has count 1). Rather than force an ill-fitting
    metric, this scenario still SEEDS the real-world mechanism that would
    drive an allocation gap (non-DD payments carry an AMBIGUOUS,
    account-level `correlation_id` -- no invoice-specific remittance advice,
    same as a real standing-order/card payment that quotes no reference --
    forcing the ledger's oldest-first fallback, `AccountLedger.allocate`)
    and its real-world CONSEQUENCE surfaces honestly in the ageing gap above
    (a misallocated payment shows one invoice believed-settled that's truly
    still open, or vice versa). See `measure()`'s returned `notes` for the
    honest flag.

R15 INDEPENDENCE. `PaymentObservationConsumer` never receives `PaymentEvent`,
`stress`, `segment`, or any generator-internal field -- ONLY `WallResponse`
objects produced by `emit_wall_responses` (itself proven non-invertible by
`payment_seam_adapter.py`'s own docstring/tests). This harness never reads
`PaymentBeliefSnapshot` back into anything the generator consumes. The two
severity-threshold applications above use the SAME rule shape on DIFFERENT
COVERAGE inputs (truth sees every channel; belief sees only what the wall
lets through) -- independence via differing information, not a checked value
derived from the same source it grades (`tests/tools/
test_couple_w2_11_d5.py::test_consumer_never_receives_theta` proves the
harness's own usage, on top of the consumer module's own existing AST-based
import-freedom test).

DETERMINISM (C-S2). `--seed` salts the CUSTOMER_ID NAMESPACE this module
generates (`H27S<seed>C<i>`), never `payment_behaviour_source`'s own `seed`
parameter -- that module's `_base_seed_for` treats an explicit non-None seed
as a GLOBAL override (every customer would collapse onto the identical
base_seed, and therefore the identical draw per period, breaking the exact
per-customer C-S2 isolation this module must preserve). Every generator call
here leaves `seed=None`, so each customer still gets its own stable
hash-of-customer_id substream -- salting only the namespace still gives
`--seed` a real, reproducible effect on which population is drawn. No
wall-clock, no unseeded randomness anywhere in this module's own
scenario-building or gap math; `measured_at`/`run_git_commit` for the ledger
are gathered here (gap_metric never calls a clock).

R13 CURRICULUM NOTE. The stress-tier population mix below (`_STRESS_MIX`) is
a frozen, illustrative harness population (matching the style the W2_9<->C11
runner already uses for its segment mix) -- not a director-authored
curriculum artefact, and not tuned toward any gap number (R12/R13); it exists
only to generate a population with a real mixture of on-time / DD-failed /
non-DD-failed cases so the mechanism above has something to measure.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import html as html_lib
import importlib
import inspect
import json
import math
import random
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
from datetime import date, datetime, time, timedelta, timezone
from html.parser import HTMLParser
from pathlib import Path
from typing import Callable, Dict, Iterable, List, Optional, Sequence, Tuple

from background.gap_metric import (
    NORMALISATION_NONE,
    GapResult,
    ageing_gap,
    belief_gap,
    belief_measures,
    detection_measures,
    format_ageing_summary,
    format_belief_summary,
    format_detection_summary,
    write_gap_entry,
)

# The shared-quantity CLASS register (R10) lives outside this module on purpose
# -- see its own docstring. Re-exported here because this triad is its first
# registrant and its consumers read it through the pair.
from background.shared_quantity_contract import (  # noqa: F401
    SHARED_QUANTITY_CONTRACT,
    shared_quantity_measurements,
)
from company.billing.account_ledger import (
    LedgerBook,
    LedgerEvent,
    LedgerEventType,
)
from company.billing.payment_observation_consumer import (
    DEFAULT_RECONCILIATION_GRACE_DAYS,
    PaymentObservationConsumer,
)
from simulation.household_segments import DIRECT_DEBIT_SHARE_BY_FUEL, NON_DD_PREPAYMENT_SHARE
from simulation.payment_behaviour_source import (
    _STANDARD_CREDIT_SUBMETHOD_SHARE,
    CARD,
    DIRECT_DEBIT,
    INSUFFICIENT_FUNDS,
    PREPAYMENT,
    STANDING_ORDER,
    _base_seed_for,
    _substream,
    generate_payment_event,
)
from simulation.payment_seam_adapter import SeamAdapterInput, emit_wall_responses

WORLD_ATOM_ID = "W2_11_payment_behaviour_source"
TWIN_ATOM_ID = "D5_account_hierarchy_payments"

# ---------------------------------------------------------------------------
# Scenario constants -- frozen, illustrative harness scaffolding (R13-style;
# not a baseline-world fidelity claim, not director curriculum).
# ---------------------------------------------------------------------------

N_PERIODS = 3
PERIOD_SPACING_DAYS = 21
FIRST_DUE_DATE = date(2024, 1, 15)
PAYMENT_TERMS_DAYS = 14          # matches account_ledger/arrears_engine's own default
BILL_AMOUNT_GBP = 120.0
AS_OF_BUFFER_DAYS = 30           # comfortably past payment_terms + the ARUDD lag window
# `DD_FAILURE_WINDOW_DAYS` -- the company's failure memory -- is assigned
# below `organ_default_failure_window_days()`, because it IS that value.

# ---------------------------------------------------------------------------
# THE ORIGIN, AND WHY IT IS NOT A BAND CONSTANT (atom D27)
# ---------------------------------------------------------------------------
# `DD_FAILURE_WINDOW_DAYS` is the ORIGIN every memory-drift declaration in this
# file is measured from -- `organ_failure_window_drift_days == 0` IS this value,
# and the register's bands are stated in that coordinate. So it is not one
# constant among five: it is the zero of the axis two published figures declare
# their resolution along, and moving it re-declares every band (which is why
# the 400 -> organ-default flip re-derived the whole register in one commit).
#
# WHY THE ORGAN'S OWN DEFAULT. A scored company whose memory outruns the book
# cannot be told from one that never forgets, and the only non-arbitrary memory
# to score is the one the company actually ships with. Derived from the organ's
# signature, never hand-typed: a hand-copy is the D20 defect one field over.
# `SCENARIO_CONSTANT_CENSUS["DD_FAILURE_WINDOW_DAYS"]["measured_divergence"]`
# carries what the old 400 cost, measured, and `check_scored_window_provenance`
# re-derives its live fields on every run.
#
# R12: 90 was fixed as the candidate before any figure at it was read; nothing
# here is chosen for its output.

_ORGAN_WINDOW_PARAM = "dd_failure_window_days"


def organ_default_failure_window_days() -> int:
    """The DD/rail failure lookback the COMPANY ORGAN itself ships with.

    DERIVED FROM THE ORGAN'S OWN SIGNATURE, never hand-typed. A hand-typed
    copy of this number is the D20 defect one field over: the organ's default
    moves, the harness's copy does not, and the gap between the scored company
    and the shipped one silently re-opens while every control stays green.
    `PaymentObservationConsumer.dd_failure_window_days` was made public in
    2026-08-18 for the same reason one register over -- when the private
    attribute is the only route to a value, every instrument reaches for a
    constant somewhere else and reports the wrong company.

    FAIL-CLOSED (R15). A missing parameter, an absent default, a bool or a
    non-int RAISES rather than falling back to a literal. The fallback IS the
    hand-copy this derivation exists to refuse: it would keep the harness
    running while the two sides diverged, which is the fail-open shape, not a
    convenience. An unreadable organ default is a FAILED read, not a default.
    """
    params = inspect.signature(PaymentObservationConsumer.__init__).parameters
    if _ORGAN_WINDOW_PARAM not in params:
        raise RuntimeError(
            f"`PaymentObservationConsumer.__init__` has no "
            f"`{_ORGAN_WINDOW_PARAM}` parameter -- the harness cannot read the "
            "organ's own memory default, and substituting a literal here is "
            "the hand-copy this function exists to refuse (atom D27)"
        )
    default = params[_ORGAN_WINDOW_PARAM].default
    if (default is inspect.Parameter.empty or isinstance(default, bool)
            or not isinstance(default, int)):
        raise RuntimeError(
            f"`PaymentObservationConsumer.__init__`'s `{_ORGAN_WINDOW_PARAM}` "
            f"default is {default!r} -- the harness needs an int day count to "
            "state where the scored company sits relative to the shipped one, "
            "and guessing one would be the D20 hand-copy (atom D27)"
        )
    return int(default)


# The scored company remembers a failed collection for exactly as long as the
# organ it is built from does (atom D27). It was 400 until 2026-10-03 --
# "generous on purpose", so the belief's recency decay could not confound the
# CHANNEL blind spot -- and that put the company 308 days past the oldest
# failure on the book: the two belief figures read the never-forgets company
# and resolved no memory error at all. The confound the 400 removed is now
# PUBLISHED instead (`recency_contribution`, and the coverage-only control's
# `memory_share`), which is the honest place for it.
DD_FAILURE_WINDOW_DAYS = organ_default_failure_window_days()


# ---------------------------------------------------------------------------
# THE ONE READING PREDICATE (atom D33; closes
# WORKER_FINDING_A_NAN_GAP_DEFEATS_THE_UNDEFINED_READING_GUARD_2026-08-17)
# ---------------------------------------------------------------------------
# WHY THIS IS ONE FUNCTION AND NOT EIGHT COMPARISONS. Every claim this module
# makes about two counterfactual companies -- collapsed / distinct / moved /
# unmoved / saturated -- reduces to "are these two readings ONE reading". Until
# this existed that question was answered EIGHT times in this file, as TWO
# different predicates: `_measure_collapse_runs` grouped on `repr()`, the other
# seven sites compared raw floats with `==`/`!=`. Measured on the shipped
# functions at HEAD 95cc1be06 (`observed-with-evidence`, no scenario built),
# they disagree on both degenerate float values, in OPPOSITE directions:
#
#     readings (0.0, -0.0):  repr() -> DISTINCT (two companies)
#                            ==     -> COLLAPSED (one company)
#     readings (nan, nan):   repr() -> COLLAPSED (one company)
#                            ==     -> DISTINCT, and distinct_from_baseline too
#
# THE NaN ROW IS THE FAIL-OPEN, and it walks through this module's own guard.
# `undefined_readings` exists precisely so that "an instrument that has stopped
# reading at all" is not counted as resolution (the D28 fail-open) -- but it
# tested for `None`, and NaN is the OTHER value a stopped instrument publishes.
# A dimension publishing NaN was recorded by one derivation as two companies
# collapsing and by the other as two companies DISTINCT FROM BASELINE: a claim
# of resolution manufactured out of an absent measurement.
#
# THE RULE, stated once so it cannot be half-applied: a reading is UNDEFINED if
# it is `None` or a non-finite float (NaN, +/-inf). Undefined readings never
# stand in a resolution claim -- they are routed to `undefined_readings`, which
# every register must DECLARE. Two defined readings are ONE reading iff they
# compare equal, with `+0.0` and `-0.0` normalised to one key so the sign of a
# zero cannot mint a counterfactual company.
#
# BLAST RADIUS, measured before the change rather than asserted after it (the
# `a blast radius counted is not a blast radius measured` class): the 2026-08-17
# D33 sweep read 2,264 pairwise comparisons across both dense sweeps (n=300,
# seeds 7/11/23) and found EVERY non-difference to be exactly zero and every
# difference to be 7x-17x the reader's own step. There is no `-0.0` and no
# non-finite reading on this book, so reconciling the two predicates moves ZERO
# of the 45 declared edges and ZERO of the 17 band declarations. This lands as
# a guard against a reachable fail-open, NOT as a re-derivation of the book.

_READING_UNDEFINED = "undefined"


def _reading_key(value):
    """The single canonical comparison key for one dimension reading.

    Hashable, so `_measure_collapse_runs` can group on it directly -- which is
    the reason the `repr()` predicate existed at all, and the reason it drifted
    from `==` (a raw float key is unusable for grouping: `nan != nan`, so a NaN
    reading never matches its own group).
    """
    if value is None:
        return (_READING_UNDEFINED, "None")
    if isinstance(value, float):
        if math.isnan(value):
            # ALL NaNs are ONE undefined reading. Not "equal" -- undefined.
            return (_READING_UNDEFINED, "nan")
        if math.isinf(value):
            return (_READING_UNDEFINED, repr(value))
        if value == 0.0:
            # +0.0 and -0.0 are one reading. `repr()` said otherwise.
            return ("reading", 0.0)
    return ("reading", value)


def _is_undefined_reading(value) -> bool:
    """Whether this reading is an ABSENT measurement rather than a number.

    The D28 guard's subject, widened from `None` alone to every value an
    instrument that has stopped reading can publish.
    """
    return _reading_key(value)[0] == _READING_UNDEFINED


def _same_reading(left, right) -> bool:
    """Whether two readings are ONE reading -- the module's ONLY equality on a
    published figure. Two undefined readings are the same *undefined* reading;
    they are still undefined, and the caller must route them to
    `undefined_readings` rather than publish either answer as resolution."""
    return _reading_key(left) == _reading_key(right)


# ---------------------------------------------------------------------------
# THE STAGGERED BILLING BOOK (atom D25_ageing_resolution_is_the_harness_calendar)
# ---------------------------------------------------------------------------
# WHY THIS EXISTS, and it is a RESOLUTION change, never a tuning (R12). Before
# this constant every customer in the book fell due on the SAME three dates, so
# at `as_of` every truly-overdue invoice sat at exactly one of {30, 51, 72}
# days overdue -- three distances, all of them arithmetic over FIRST_DUE_DATE,
# PERIOD_SPACING_DAYS, N_PERIODS and AS_OF_BUFFER_DAYS. The AGEING dimension
# publishes BUCKETS of ordinal displacement (30/60/90), so it can only see a
# company's dating error where that error carries an invoice ACROSS a bucket
# boundary -- and against a book with three ages, that made the smallest
# visible company error a property of the HARNESS's calendar rather than of the
# company being graded. Measured under the declared `organ_terms_drift_days`
# counterfactual (Expert Hour #8, seeds 7/11/23, bit-identical): a supplier
# dating every debt 1 TO 8 DAYS OLDER than the world did -- over-ageing, the
# direction that posts an early dunning letter -- published a BIT-IDENTICAL
# headline, and companies +1d and +12d out published ONE number.
#
# The real-world twin is the whole point: a collections MI pack built from one
# month-end snapshot of a book that all falls due on the same day cannot tell a
# team dating its debts a week early from one dating them right. Real suppliers
# do not bill like that -- a domestic book is spread across the billing cycle,
# one cohort of accounts per working day -- so the fidelity fix and the
# resolution fix are the same change: give each account its own place in the
# cycle. The book then presents a CONTIGUOUS span of ages at `as_of` instead of
# three, every bucket boundary has invoices sitting next to it, and a one-day
# dating error moves the published figure in both directions.
#
# NOT A DIAL ON THE OUTPUT. The spread is the cycle length itself -- accounts
# are distributed over exactly one `PERIOD_SPACING_DAYS` window, the only
# non-arbitrary choice available -- and it was fixed before any post-reshape
# figure was read. R13: this changes the harness's illustrative scaffolding
# (which customers get billed when), not a baseline-world fidelity claim and
# not director curriculum.
BILLING_CYCLE_SPREAD_DAYS = PERIOD_SPACING_DAYS


def _calibration_book_method(customer_id: str) -> str:
    """The payment method of one account in THIS HARNESS's synthetic book.

    NOT A HOUSEHOLD'S METHOD IN THE WORLD, and that is why it is not `generate_payment_method`.
    That function became the world's one draw on 2026-10-03, so the run's ledger is paid by the
    method the seam reports. These `H27S...` ids are never billed by a run and nothing asks the seam
    about them, so no seam can disagree with them. What they are is the sample that every
    register in this module was measured over: re-drawing them moved 36 of those measured counts.
    This keeps that sample byte-identical (the pre-2026-10-03 rule on its own streams), reading the
    world's anchors, so the mix still follows the world. Re-drawing the book through the world's
    draw is a re-calibration of those registers, owed separately and named in
    `SEAT_FINDING_THE_LEDGER_PAYS_BY_ONE_METHOD_DRAW_AND_THE_SEAM_REPORTS_ANOTHER_2026-10-03.md`.
    """
    base_seed = _base_seed_for(f"{customer_id}::electricity", None)
    r_method = _substream(base_seed, "payment_method")
    if r_method.random() < DIRECT_DEBIT_SHARE_BY_FUEL["electricity"]:
        return DIRECT_DEBIT
    if r_method.random() < NON_DD_PREPAYMENT_SHARE:
        return PREPAYMENT
    r_sub = _substream(base_seed, "payment_method_submethod")
    return (STANDING_ORDER if r_sub.random() < _STANDARD_CREDIT_SUBMETHOD_SHARE[STANDING_ORDER]
            else CARD)


def _billing_cycle_offset(customer_id: str, spread_days: int) -> int:
    """This account's place in the billing cycle, in days after
    `FIRST_DUE_DATE` -- a deterministic per-customer draw from its OWN named
    substream (C-S2), so adding it never shifts `_pick_stress`,
    `_calibration_book_method` or `generate_payment_event`'s draws.

    `spread_days == 1` is the FLAT BOOK: every account falls due on the same
    three dates, which is the pre-D25 scenario and is kept reachable as a
    DECLARED counterfactual population (see `build_scenario`'s
    `cycle_spread_days`) so the resolution this atom bought can be measured
    against the book that did not have it."""
    key = f"h27_billing_cycle:{customer_id}"
    draw = int.from_bytes(hashlib.sha256(key.encode()).digest()[:8], "big")
    return draw % spread_days

# Illustrative stress-tier population mix (harness scaffolding, see module
# docstring's R13 CURRICULUM NOTE) -- gives a real mixture of on-time /
# DD-failed / non-DD-failed cases across the population.
_STRESS_MIX = (("low", 0.55), ("moderate", 0.30), ("high", 0.15))

#: The book's DD failure tiers: the world's pre-2026-10-09 3%/12%/35%, NOT its sourced level
#: (`arrears_engine._DD_FAILURE_PROB`, about 3.4x lower). Scaffolding with the same status as
#: `_STRESS_MIX`: this harness measures the company's detection instrument and needs failures to
#: measure. At the world's level its 300-400-account books held too few and 52 of its tests'
#: populations thinned or vanished (`docs/staging/SEAT_FINDING_THE_DD_FAILURE_CORRECTION_MOVED_
#: MEASURED_FACTS_2026-10-09.md`). Its figures are about the instrument on a failure-dense book,
#: never about how often the world's households fail.
HARNESS_BOOK_DD_FAILURE_PROB = {"LOW": 0.03, "MODERATE": 0.12, "HIGH": 0.35}

#: The book's DDs can be late, as the world's could before 2026-10-28
#: (`arrears_engine.A_DD_IS_NEVER_LATE`). This is scaffolding with the same status as the tiers above. The
#: detection dimension, its drift register and its door render sites were all measured on a book
#: where a stressed DD pays 14-90 days late. On the corrected world, 14 of this harness's tests go
#: red. Its figures describe the instrument on this book, not the world. Re-measuring
#: H27 on a book whose DDs are collected or returned is filed:
#: `docs/staging/SEAT_FINDING_THE_PAYMENT_BELIEF_HARNESS_DETECTS_LATE_DDS_THE_WORLD_NO_LONGER_HAS_2026-10-28.md`.
HARNESS_BOOK_DD_NEVER_LATE = False

_SEVERITY_ORDER = ("normal", "watch", "elevated", "high")


def _pick_stress(customer_id: str) -> str:
    """Deterministic stress-tier draw from `_STRESS_MIX`, seeded per customer
    (C-S2, named substream -- independent of payment_behaviour_source's own
    substreams, this harness's own draw)."""
    key = f"h27_stress_mix:{customer_id}"
    draw = int.from_bytes(hashlib.sha256(key.encode()).digest()[:8], "big") / float(1 << 64)
    cum = 0.0
    for tier, share in _STRESS_MIX:
        cum += share
        if draw < cum:
            return tier
    return _STRESS_MIX[-1][0]


def _severity_label(n_unresolved: int, n_hardship: int) -> str:
    """The SAME thresholding shape
    `PaymentObservationConsumer._arrears_risk_belief` uses, applied here to
    whatever (unresolved-count, hardship-count) pair the caller supplies --
    the TRUTH side feeds it the full-channel count; the BELIEF side reads the
    company's own `arrears_risk_belief` directly (see `measure()`). Mirroring
    the rule, not re-deriving the answer from the same inputs, is the R15
    independence pattern (identical to the W2_9<->C11 pair: same rule,
    different-coverage source)."""
    if n_unresolved == 0:
        return "normal"
    if n_unresolved == 1:
        return "watch"
    if n_unresolved == 2:
        return "high" if n_hardship >= 2 else "elevated"
    return "high"


def _ageing_bucket(days_overdue: int) -> str:
    """The HARNESS's own 30/60/90+ dating rule for the ageing dimension's TRUTH
    side (atom `D21`, H27 Expert Hour #5, 2026-08-10).

    Until this function existed the truth side CALLED
    `company.billing.arrears_engine.age_bucket` -- the company organ's own
    function, imported at module scope -- against a `days_overdue` the scenario
    constructs to be the same integer the organ computes (world
    `issue = due - PAYMENT_TERMS_DAYS`; organ `due = issue_date +
    payment_terms_days`, same 14). Same rule, same input: the two sides could
    not disagree about the bucket of an invoice they both held open, and
    `wrong_bucket` measured 0 at every seed and under every drift tried because
    it was 0 by construction. Worse than the D20 hand-copy, which could at
    least drift apart and be caught: an EDIT to the organ's `age_bucket` moved
    the harness's notion of ground truth with it, so the harness would have
    certified the company's dating correct by definition -- R15's TAUTOLOGY
    pattern, the checked value derived from the source it checks.

    `background.gap_metric` had already written this discipline down for the
    bucket ORDER -- "Redeclared here rather than imported: `background/` is
    harness code and must not take a company import for a constant", pinned
    against the company's by `test_d7_ageing_measures.py` -- and the same
    dimension imported the bucket RULE anyway.

    So: redeclared here, and PINNED against the organ's rule by
    `test_the_truth_side_dating_rule_is_pinned_against_the_organs`, which fails
    loudly and NAMES the divergence if either side moves. R12: logically
    identical to the organ's rule at HEAD, so no published number moves.
    """
    if days_overdue >= 90:
        return "90+"
    if days_overdue >= 60:
        return "60-90"
    if days_overdue >= 30:
        return "30-60"
    return "current"


def _severity_distribution(labels: List[str]) -> List[float]:
    counts = {s: 0 for s in _SEVERITY_ORDER}
    for lbl in labels:
        counts[lbl] += 1
    n = len(labels)
    return [counts[s] / n for s in _SEVERITY_ORDER]


class PeriodRecord:
    """One (customer, period) case's TRUTH -- harness-only, never handed to
    the consumer directly. Only the `WallResponse`(s) built from it cross the
    wall."""

    __slots__ = (
        "customer_id", "period_index", "invoice_ref", "account_id",
        "due_date", "issue_date", "payment_method", "result",
        "dd_failure_reason", "correlation_id", "days_late", "settled_on",
    )

    def __init__(self, customer_id, period_index, invoice_ref, account_id,
                 due_date, issue_date, payment_method, result,
                 dd_failure_reason, correlation_id, days_late=None, settled_on=None):
        self.customer_id = customer_id
        self.period_index = period_index
        self.invoice_ref = invoice_ref
        self.account_id = account_id
        self.due_date = due_date
        self.issue_date = issue_date
        self.payment_method = payment_method
        self.result = result
        self.dd_failure_reason = dd_failure_reason
        self.correlation_id = correlation_id
        # HOW LATE the cash actually arrived, days after `due_date` (atom D11).
        # Carried because the detection dimension's FALSE-FLAG denominator needs
        # it: an invoice paid 20 days late was genuinely unpaid past its grace
        # date, so the company flagging it was CORRECT, not wrongful dunning --
        # and scoring it as a false flag would punish the company for being
        # right. `None` means UNKNOWN, never "paid on time": an unknown case is
        # excluded from the denominator with a published witness rather than
        # quietly counted as one the company should not have flagged.
        self.days_late = days_late
        # THE DAY A FAILED BILL WAS PAID OFF AFTER ALL, or None if the world never pays it
        # (`payment_behaviour_source.later_settlement_date`, 2026-10-04). A failure is still a
        # failure -- detection is about the day it happened -- but it is no longer OWED after this.
        self.settled_on = settled_on

    def is_unpaid_at(self, as_of) -> bool:
        """True iff this is a failed bill still owed on `as_of` (its later settlement, if any, is
        after `as_of`)."""
        return self.result == "failed" and (self.settled_on is None or self.settled_on > as_of)


def build_scenario(
    n_customers: int, seed: Optional[int] = None,
    force_payment_method: Optional[str] = None,
    cycle_spread_days: Optional[int] = None,
    organ_failure_window_drift_days: int = 0,
    force_income_stress: Optional[str] = None,
) -> Tuple[List[PeriodRecord], PaymentObservationConsumer, LedgerBook, date]:
    """Run the coupled loop over `n_customers` resi households x `N_PERIODS`
    billing periods each. Returns (truth_records, consumer, ledger_book,
    as_of). The consumer is fed EXCLUSIVELY through
    `simulation.payment_seam_adapter.emit_wall_responses` -- it never sees a
    `PeriodRecord`/`PaymentEvent` (R15 independence, proven in the test
    suite's `test_consumer_never_receives_theta`).

    `force_payment_method` overrides `_calibration_book_method` for every
    customer. It exists for ONE named purpose -- the COUNTERFACTUAL population
    `measure_coverage_only_residual` needs (atom `D20`), on which the company
    observes every failure channel -- and is never used by the scored
    population. It is a declared parameter rather than a monkeypatch precisely
    so the counterfactual is legible in the repo (IaC) instead of living in a
    test's `setattr`. R13: it does NOT change the baseline world; it builds a
    SECOND, explicitly-labelled world used only to isolate one term.

    `cycle_spread_days` overrides `BILLING_CYCLE_SPREAD_DAYS` -- how many days
    of the billing cycle the book is spread over. It exists for ONE named
    purpose too: `cycle_spread_days=1` is the FLAT BOOK, every account due on
    the same three dates, which is the population this pair scored before atom
    D25 and the one whose ageing headline could not see a working week of
    over-ageing. `measure_ageing_resolution` is run against BOTH so the
    resolution claim is differential rather than a bare assertion about the
    shipped book. Declared here rather than monkeypatched for the same D20
    reason as `force_payment_method`. Never used by the scored population.

    `force_income_stress` pins every customer to ONE stress tier instead of
    drawing from `_STRESS_MIX`. It is the FOURTH declared counterfactual
    population and it exists for one named purpose (atom D28, 2026-08-18): the
    stress mix is the axis the detection reading's QUANTISATION lives on, and
    until this parameter existed the only book in the repo that varied it was
    `_publish_one_book`'s -- built by hand, all-high, and never swept. On an
    all-high book `days_late` takes no value below 30, so nobody pays mildly
    late, so the scored `k*` multiset has a hole and the reading has a hole in
    its resolution: 6 of the 7 runs `ORGAN_QUERY_GRID` declares inside
    [-10, +40] are read APART there. `measure_recon_collapsed_runs_stress_axis`
    is the sweep that puts the declaration on trial along it. The draw-size
    axis built earlier the same day cannot reach this: it varies `n_customers`
    and the seed, which is exactly the axis this defect is INVARIANT along.
    R13: it does not touch the baseline world -- it builds a second, explicitly
    labelled one, used only by that axis. Never used by the scored population.

    `organ_failure_window_drift_days` is the THIRD declared counterfactual
    company (atom D27, Expert Hour #9): the supplier holds the wrong DD/rail
    FAILURE LOOKBACK WINDOW -- how far back its arrears-severity belief
    remembers a failed collection -- so it counts `DD_FAILURE_WINDOW_DAYS + k`
    days of history instead of the harness's declared window. k < 0 is a
    supplier that FORGETS sooner; k > 0 one that never lets a failure go (the
    direction that keeps a recovered customer in collections). It is the only
    counterfactual in this harness that reaches the two BELIEF dimensions'
    organ: `_arrears_risk_belief` counts observed failure EVENTS inside this
    window and reads no dating at all, which is why the terms drift (D25) and
    the reconciliation drift (D23) both leave it untouched -- and why, until
    this knob existed, those two dimensions had NO graded probe and no measured
    resolution at all. It lives on the CONSTRUCTOR rather than on `score_triad`
    because the window is a property of the consumer, not of a read taken from
    it -- so this counterfactual company must be BUILT, and the world it is
    built over comes out bit-identical (asserted by
    `measure_own_drift_resolution`; R13: a second labelled COMPANY, never a
    second world). Default 0 -- the scored book is never drifted."""
    spread = (BILLING_CYCLE_SPREAD_DAYS if cycle_spread_days is None
              else cycle_spread_days)
    if spread < 1:
        raise ValueError(f"cycle_spread_days must be >= 1, got {spread}")
    window_days = DD_FAILURE_WINDOW_DAYS + organ_failure_window_drift_days
    if window_days < 0:
        raise ValueError(
            f"organ_failure_window_drift_days="
            f"{organ_failure_window_drift_days} takes the company's lookback "
            f"window to {window_days} days -- a negative memory is not a "
            "company this harness can build"
        )
    ledger_book = LedgerBook()
    consumer = PaymentObservationConsumer(
        ledger_book=ledger_book, dd_failure_window_days=window_days
    )
    records: List[PeriodRecord] = []

    # `seed` salts the CUSTOMER_ID NAMESPACE only -- it is never forwarded as
    # payment_behaviour_source's own `seed` argument. That module's
    # `_base_seed_for` treats an explicit non-None seed as a GLOBAL override
    # (every customer would collapse onto the SAME base_seed, and therefore
    # the SAME draw per period regardless of customer -- the exact C-S2
    # per-customer isolation this harness must not break). Leaving
    # `seed=None` on every generator call keeps its own hash-of-customer_id
    # fallback (stable across processes), and salting the namespace here
    # gives `--seed` real, reproducible effect on WHICH population is drawn
    # without touching the generator's isolation contract -- the same
    # pattern the W2_7<->C9 / W2_9<->C11 template runners rely on.
    namespace = f"H27S{seed if seed is not None else 0}"

    for i in range(n_customers):
        cid = f"{namespace}C{i:06d}"
        stress = (force_income_stress if force_income_stress is not None
                  else _pick_stress(cid))
        method = (force_payment_method if force_payment_method is not None
                  else _calibration_book_method(cid))
        account_id = f"ACC-{cid}"

        # This account's place in the billing cycle (atom D25): the book is
        # spread across one cycle rather than all falling due on the same day,
        # so the ages the ageing dimension reads at `as_of` are a contiguous
        # span and not three harness constants.
        cycle_offset = _billing_cycle_offset(cid, spread)

        for p in range(N_PERIODS):
            due = FIRST_DUE_DATE + timedelta(
                days=PERIOD_SPACING_DAYS * p + cycle_offset)
            issue = due - timedelta(days=PAYMENT_TERMS_DAYS)
            invoice_ref = f"{cid}::{p}"

            event = generate_payment_event(
                cid, p, due, BILL_AMOUNT_GBP, stress, method,
                segment="resi", dd_failure_prob=HARNESS_BOOK_DD_FAILURE_PROB,
                dd_never_late=HARNESS_BOOK_DD_NEVER_LATE,
            )

            ledger_book.post(LedgerEvent(
                event_id=f"bill:{cid}:{p}",
                account_id=account_id,
                event_type=LedgerEventType.BILL_DEBIT,
                amount_gbp=BILL_AMOUNT_GBP,
                valid_time=issue,
                transaction_time=datetime.combine(issue, time(0, 0)),
                invoice_ref=invoice_ref,
            ))

            # DD payments carry a period-specific remittance (a real DD
            # mandate collects against a specific billed amount/date), so
            # `correlation_id == invoice_ref` and remittance-directed
            # allocation matches the true invoice exactly. Non-DD methods
            # (standing_order/card/prepayment) carry a STILL-UNIQUE-per-
            # period correlation_id (idempotent dedup, C-S2, needs a fresh
            # id per event -- reusing one across periods would silently
            # drop repeat payments, not model ambiguity) that deliberately
            # does NOT match any real `invoice_ref` string -- no
            # invoice-specific remittance advice, matching a real
            # customer-initiated push payment that quotes no reference.
            # This is the seed for the ledger's oldest-first fallback (see
            # module docstring's "ON ALLOCATION" note); it is NOT a change
            # to the adapter's own truth->observable mapping, only to the
            # caller-supplied identifiers the adapter accepts.
            if method == DIRECT_DEBIT:
                correlation_id = invoice_ref
            else:
                correlation_id = f"{cid}::p{p}::ambiguous"
            seam_input = SeamAdapterInput(account_id=account_id, correlation_id=correlation_id)

            for response in emit_wall_responses(event, seam_input):
                consumer.observe(response)

            records.append(PeriodRecord(
                customer_id=cid, period_index=p, invoice_ref=invoice_ref,
                account_id=account_id, due_date=due, issue_date=issue,
                payment_method=method, result=event.result,
                dd_failure_reason=event.dd_failure_reason,
                correlation_id=correlation_id,
                days_late=event.days_late,
            ))

    # `as_of` is taken from the LATEST due date the cycle can produce, not from
    # the latest one this draw happened to produce: AS_OF_BUFFER_DAYS means
    # "every account's newest invoice is at least this far past due" (its stated
    # job -- clearing payment_terms + the ARUDD lag window for everyone), and a
    # population-dependent `as_of` would quietly shorten that for a small n and
    # make the reading depend on how many customers were drawn.
    last_due = FIRST_DUE_DATE + timedelta(
        days=PERIOD_SPACING_DAYS * (N_PERIODS - 1) + spread - 1)
    as_of = last_due + timedelta(days=AS_OF_BUFFER_DAYS)
    return records, consumer, ledger_book, as_of


# ---------------------------------------------------------------------------
# DETECTION LATENCY (atom D10_detection_headline_is_single_channel)
# ---------------------------------------------------------------------------
# WHY THIS DIMENSION EXISTS. The 2026-08-08 HARDEN pass measured that the
# published DETECTION headline is insensitive to the entire DD-observation
# channel: `flagged_set` is a UNION, `n_flagged_via_dd_channel_only == 0`, so
# deleting the DD channel outright leaves the number bit-identical. That is
# structurally correct -- a rail failure means the cash did not arrive, which
# expected-collection reconciliation also sees -- but it means pure
# set-membership cannot express the only thing the DD channel actually buys:
# EARLIER detection. This dimension gives that a shape.
#
# CORRECTION TO THE 2026-08-08 RESIDUAL (D10, measured not argued). That pass
# recorded, in this atom's simplification register and in its `channel_contri-
# bution` note, that "DD latency cannot be honestly measured in this scenario
# because the adapter emits `value_date == due_date` with no ARUDD lag". That
# claim is FALSE at HEAD and was a misread of the seam: `value_date` is the
# collection date, but `WallResponse.observed_at` -- carried verbatim onto
# `DDFailureObservation.observed_at` -- is the BANK-FEED REPORT date, and
# `payment_seam_adapter` already lags it by a per-case draw of
# `0..ARUDD_NOTIFICATION_LAG_DAYS` (simulation/bacs_rails.py, a cited real
# Bacs constant). Measured DD lags on this population are {0, 1, 2} days. The
# residual was named against the wrong field, so the measurement was available
# all along.
#
# NO NORMALISER, DELIBERATELY (the D7 lesson, applied before it could bite).
# D7 caught, by mutation, that any denominator counting the truth's class
# balance re-imports the prevalence defect whatever the numerator's shape. So
# the headline here is an ABSOLUTE mean in DAYS over the detected population,
# with no no-skill divisor at all, and the coverage witnesses ride beside it
# rather than inside it: an undetected failure is COUNTED, never imputed into
# the mean at some invented cap (that would let a collapse in detection buy a
# better-looking latency).
DETECTION_LATENCY_HEADLINE_UNITS = (
    "days from an invoice's due date to the company's FIRST knowledge of the "
    "shortfall, whichever channel got there first"
)
DETECTION_LATENCY_NO_NORMALISER_REASON = (
    "NONE. An absolute mean in days -- there is no no-skill divisor and no "
    "class-balance denominator anywhere in this measure (D7's mutation-caught "
    "trap: any normaliser counting the truth's class balance re-imports the "
    "prevalence defect whatever the numerator's shape). Undetected failures are "
    "reported as a COUNT beside the mean, never imputed into it."
)


def detection_latency_gap(
    dd_lag_days: Dict[Tuple[str, int], int],
    recon_lag_days: Dict[Tuple[str, int], int],
    *,
    n_true_failures: int,
    n_recon_detected_undated: int = 0,
    n_dd_observed_after_as_of: int = 0,
    n_recon_dated_at_issue_floor: int = 0,
) -> GapResult:
    """How LATE the company learns about a true payment failure, in days, and
    what the DD-observation channel buys in days (formula: absolute mean, no
    baseline).

    `dd_lag_days` / `recon_lag_days` map a truly-failed (customer, period) case
    to the days between its due date and that CHANNEL's first knowledge of it.
    The DD channel's date is `DDFailureObservation.observed_at` (the bank-feed
    report date, ARUDD-lagged at the seam); reconciliation's is the earliest
    date at which the company's OWN `expected_collection_misses` organ returns
    the invoice -- asked of the organ itself, never re-derived here (R15
    independence: a harness re-implementation of `due + grace` would be a
    tautology that could not fail if the organ's rule changed).

    WHAT "ASKED OF THE ORGAN" IS WORTH IS THE GRID IT IS ASKED ON (atom D23,
    2026-08-10). Until this tick that claim was true in FORM and empty in
    VALUE: the organ was asked at exactly ONE date per period, and that date
    was the harness's own `due + grace`, so every faster company published the
    `grace` PARAMETER back and a one-day-slower one was published as +21 days.
    The grid is now DAILY from the invoice's ISSUE date to `as_of`
    (`organ_query_dates`) -- 1-day resolution, and a lower bound that is the
    COMPANY's (it cannot know an unissued bill went unpaid) rather than the
    harness's. `n_recon_dated_at_issue_floor` counts the cases sitting on that
    floor, which are "at or before", not exact. `ORGAN_QUERY_GRID` re-measures
    what the reading can and cannot resolve on every run.

    THE POPULATION IS THE COMPARABLE ONE, and the exclusion is published, not
    silent: the headline and its counterfactual are both means over the cases
    reconciliation dates, so `mean_lag_days` and `mean_lag_days_without_dd_
    channel` differ ONLY in the channel, never in the population. A case only
    the DD channel detects would be lost entirely in the counterfactual world,
    so it is excluded from both means and reported as
    `n_detected_dd_channel_only` (measured 0 today -- it is the same quantity
    the set-membership headline's `n_flagged_via_dd_channel_only` reports).

    FAIL LOUD / VACUITY EXPLICIT (R15): with no dated detected failures the
    means are `None`, not 0.0, and `gap` is `None`. A vacuous population is not
    an instantaneous one.
    """
    dd_only = set(dd_lag_days) - set(recon_lag_days)
    population = sorted(set(recon_lag_days))
    n_pop = len(population)

    def _mean(values: List[int]) -> Optional[float]:
        return round(sum(values) / len(values), 6) if values else None

    with_dd = [
        min(recon_lag_days[c], dd_lag_days[c]) if c in dd_lag_days else recon_lag_days[c]
        for c in population
    ]
    without_dd = [recon_lag_days[c] for c in population]
    earlier_via_dd = [c for c in population
                      if c in dd_lag_days and dd_lag_days[c] < recon_lag_days[c]]

    mean_with = _mean(with_dd)
    mean_without = _mean(without_dd)
    days_earlier = (None if mean_with is None or mean_without is None
                    else round(mean_without - mean_with, 6))

    components: Dict[str, object] = {
        "mean_lag_days": mean_with,
        "median_lag_days": (sorted(with_dd)[len(with_dd) // 2] if with_dd else None),
        "max_lag_days": (max(with_dd) if with_dd else None),
        # THE COUNTERFACTUAL -- the whole point of the dimension. Same cases,
        # same organ, DD channel deleted. `detection_gap` moves by exactly zero
        # under this deletion; this moves by `dd_channel_days_earlier`.
        "mean_lag_days_without_dd_channel": mean_without,
        "dd_channel_days_earlier": days_earlier,
        "n_earliest_via_dd_channel": len(earlier_via_dd),
        # THE DD CHANNEL'S OWN LAG, published separately -- this is the ARUDD
        # notification window as the company actually experiences it, and it is
        # what makes the counterfactual above a reading rather than a constant.
        # A degenerate all-zero distribution here means the scorer has gone back
        # to reading `value_date` (the collection date) instead of `observed_at`
        # (the bank-feed report date) -- the exact misread that made the
        # 2026-08-08 pass believe this was unmeasurable.
        "dd_lag_days_mean": _mean([dd_lag_days[c] for c in sorted(dd_lag_days)]),
        "dd_lag_days_max": (max(dd_lag_days.values()) if dd_lag_days else None),
        "dd_lag_days_min": (min(dd_lag_days.values()) if dd_lag_days else None),
        # COVERAGE WITNESSES -- beside the mean, never inside it. A mean over a
        # collapsing detected population would otherwise improve as detection
        # got worse (fail-open).
        "n_true_failures": int(n_true_failures),
        "n_latency_population": n_pop,
        "n_undetected": int(n_true_failures) - n_pop - len(dd_only),
        "n_detected_dd_channel_only": len(dd_only),
        # PRECISION WITNESS: a case reconciliation reports at `as_of` but at
        # none of its candidate dates (an allocation reshuffle could do it).
        # Excluded from the means rather than dated by guess.
        "n_recon_detected_undated": int(n_recon_detected_undated),
        # FLOOR WITNESS (atom D23): cases first known on the invoice's own ISSUE
        # date -- the earliest a supplier can hold the belief at all. Those
        # readings are "at or before", so a mean over a mostly-floored
        # population is an UPPER bound on the company's speed, not a reading of
        # it. Beside the mean, never inside it.
        "n_recon_dated_at_issue_floor": int(n_recon_dated_at_issue_floor),
        # POINT-IN-TIME WITNESS: a DD failure whose bank-feed report date falls
        # AFTER `as_of` is not yet knowable and is not counted as knowledge.
        "n_dd_observed_after_as_of": int(n_dd_observed_after_as_of),
        "headline_units": DETECTION_LATENCY_HEADLINE_UNITS,
        # `normalisation_absent_reason`, NOT `normalisation` (H27 Hour #30):
        # the entry-level `normalisation` is the DECLARED KIND from a closed
        # vocabulary; this is the REASON no divisor exists. Both are rendered by
        # name in one door row, so one word cannot carry both.
        "normalisation_absent_reason": DETECTION_LATENCY_NO_NORMALISER_REASON,
        # GRID RESOLUTION (atom D23) -- stamped AT SOURCE, so it reaches every
        # caller of this scorer rather than only the one whose Hour found it.
        # The recon arm resolves the organ to the DAY in both directions, and
        # since atom D24 that holds on both sides of the due date too (the
        # organ's clock is signed). What it cannot resolve is a detector faster
        # than the invoice's own ISSUE date -- a bound on what the company can
        # know, owned as such in the register rather than filed as a debt
        # nobody can close. Measured, not asserted --
        # `ORGAN_QUERY_GRID` and its control re-derive every number here on
        # every run, and `organ_improvement_is_visible` is READ FROM the
        # register rather than typed, so a reshape that lost the property again
        # could not leave this claim standing.
        # ...AND IN THIS FIGURE'S OWN UNITS, NOT THE SUB-READING'S (atom D32,
        # Expert Hour #14). The register measures
        # `mean_lag_days_without_dd_channel` and resolves it day for day; this
        # headline is `mean_lag_days` and moves about a THIRD of that, because
        # a case the DD channel saw first does not move when the reconciliation
        # detector does. The caveat used to report the 1.0 as what "is
        # published", so a reader converting a movement into days of company
        # error understated it threefold.
        "organ_query_grid_caveat": organ_query_grid_caveat(
            published_step=predict_published_latency_step_days(
                n_pop, len(earlier_via_dd))),
        # The step BESIDE the sentence, so the number a reader converts with is
        # falsifiable rather than buried in prose (the D22 stamping rule) --
        # and so `check_published_figure_caveat_coverage` has something to hold
        # against a real sweep. Predicted from this book's own coverage
        # witnesses: no seed, no re-scoring, no sweep.
        "published_headline_step_days": predict_published_latency_step_days(
            n_pop, len(earlier_via_dd)),
        # AND WHERE THAT DAY-FOR-DAY TRACKING STOPS (atom D31). The step is a
        # property of the grid; the FLOOR is a property of two harness
        # constants (`PAYMENT_TERMS_DAYS + DEFAULT_RECONCILIATION_GRACE_DAYS`),
        # and a reader given the step without the floor is told the resolution
        # and not its range.
        "organ_query_saturation_caveat": organ_query_grid_saturation_caveat(),
        # THE SECOND KNOB THAT MOVES THIS FIGURE (atom D32). Declared on-path
        # in `DIMENSION_DRIFT_RESOLUTION` since D28, measured, and stamped on
        # nothing until Expert Hour #14 asked whether every knob that moves a
        # published figure reaches its reader.
        "terms_resolution_caveat": latency_terms_resolution_caveat(),
        "organ_query_floor_drift_days": (
            ORGAN_QUERY_GRID["recon_lag_days"]["saturates_below"]),
        "organ_query_floor_constants": tuple(
            ORGAN_QUERY_GRID["recon_lag_days"]["edge_constants"]),
        "organ_query_grid_step_days": (
            ORGAN_QUERY_GRID["recon_lag_days"]["reported_days_for_a_one_day_drift"]),
        "organ_improvement_is_visible": (
            -1 in tuple(ORGAN_QUERY_GRID["recon_lag_days"]["visible_drifts"])),
    }
    if n_pop == 0:
        components["vacuity"] = (
            "NO dated detected failures in this population: the latency means "
            "are UNDEFINED (None), not 0.0. A population nothing was detected "
            "in is not one that was detected instantly."
        )

    return GapResult(
        metric="detection_latency",
        gap=mean_with,
        raw_gap=float(mean_with) if mean_with is not None else 0.0,
        g0=0.0,
        # Hour #28 / atom D44: the kind is DECLARED, not left for a reader of the
        # Proof door to guess from `g0`. This dimension is in DAYS -- there is no
        # numerator/divisor pair and `raw_gap` IS the headline.
        normalisation=NORMALISATION_NONE,
        normalisation_reason=DETECTION_LATENCY_NO_NORMALISER_REASON,
        raw_gap_is=(
            "the headline itself -- mean DAYS from due date to first company "
            "knowledge. g0=0.0 so no reader can divide by it."
        ),
        baseline=(
            "NONE -- absolute mean in DAYS from due date to the company's first "
            "knowledge; there is no no-skill divisor here and 1.0 does not mean "
            "'no better than blind' (it means one day)."
        ),
        note=(
            "detection LATENCY of the W2_11<->D5 triad: how late the company "
            "learns a payment failed, and what the DD-observation channel buys "
            "in days. Exists because the set-membership DETECTION headline is "
            "insensitive to that channel by construction (`flagged_set` is a "
            "UNION) -- atom D10. R12: a diagnostic in days, never a target."
        ),
        components=components,
    )


def format_detection_latency_summary(result: GapResult) -> str:
    """Render a `detection_latency_gap` result for a log line / ledger note in
    DAYS with its counterfactual, never as a bare scalar.

    Anti-decay, the same mechanism D7's `format_ageing_summary` is: the reason
    this dimension exists is that a bare number could not express a channel's
    contribution, so no consumer of this module prints the headline without the
    counterfactual and the coverage beside it."""
    c = result.components
    mean = c.get("mean_lag_days")
    without = c.get("mean_lag_days_without_dd_channel")
    earlier = c.get("dd_channel_days_earlier")
    if mean is None:
        return (
            "detection latency UNDEFINED (no dated detected failures in this "
            f"population; {c.get('n_true_failures')} true failures, "
            f"{c.get('n_undetected')} undetected) -- not 0 days"
        )
    return (
        f"detection latency {mean:.2f} days mean "
        f"(without the DD-observation channel {without:.2f} days -- the channel "
        f"buys {earlier:.2f} days EARLIER detection on "
        f"{c.get('n_earliest_via_dd_channel')} of {c.get('n_latency_population')} "
        f"dated cases, while moving the set-membership detection gap by exactly "
        f"zero); {c.get('n_undetected')} of {c.get('n_true_failures')} true "
        "failures never detected at all"
    )


# ---------------------------------------------------------------------------
# THE as_of CONTRACT (atom D11, minted by the H27 Expert-Hour pass 2026-08-09)
# ---------------------------------------------------------------------------
# WHY THIS EXISTS. `score_triad` publishes four numbers, each scored against a
# harness-held TRUTH. Some of those truths genuinely move as the clock moves --
# an unpaid invoice really does age -- and some do not: whether a payment
# FAILED is a fact about the payment, settled forever the moment it happened.
#
# THE CLASS INVARIANT, and it is deliberately DIFFERENTIAL rather than a
# blanket "nothing may move with as_of" (which would fire on the ageing
# dimension, where movement is the correct behaviour, and be a false positive
# that jams the gate):
#
#     if a dimension's TRUTH side is invariant under `as_of`,
#     its published gap MUST be invariant under `as_of` too.
#
# A number that moves while the thing it measures stands still is an artefact
# of the question's timing, not a measurement of the company. This is the same
# defect the RETIRED `detection_latency_days` key was (D10) and the same defect
# D6 found in the ageing scalar's prevalence dependence (D7): a published
# figure moving for a reason that has nothing to do with the company's skill.
# R10 says an absurdity-class defect may not be closed with an instance fix --
# so the property is declared here, for every dimension, and
# `tests/tools/test_couple_w2_11_d5.py` MEASURES the declaration by actually
# moving `as_of` rather than trusting it.
#
# `truth_is_as_of_invariant` is the DECLARATION. The test derives the truth
# signatures independently from `records`, so a wrong declaration fails.
#
# `gap_invariance_condition` narrows `gap_is_as_of_invariant` to the scenarios
# where a named property holds; `as_of_gap_invariance_expected` evaluates it.
# The one kind today is D27's: a company-side WINDOW is itself a clock, so the
# belief gaps are invariant only while no observed failure can age out of it
# between the two reading dates.
COMPANY_WINDOW_COVERS_THE_BOOK = "company_failure_window_covers_the_book"

DIMENSION_AS_OF_CONTRACT: Dict[str, Dict[str, object]] = {
    "detection": {
        "truth_is_as_of_invariant": True,
        "truth": "result == 'failed' -- a settled fact about the payment",
        "gap_is_as_of_invariant": True,
        "why": (
            "HOLDS SINCE 2026-08-09 (atom D11). It did NOT hold before: "
            "`flagged_set` was the company's belief held AT as_of, so a case "
            "detected on time and later un-flagged (an ambiguous non-DD payment "
            "allocated oldest-first onto the failed invoice, Clayton's Case) "
            "left the set purely because the clock moved -- measured seed 7 at "
            "0.0725 at as_of and 0.1232 at as_of+60 with company and world "
            "byte-identical. The population is now EVER-FLAGGED, the shape "
            "detection_latency was already built on, and a detection is a fact "
            "about the day it happened."
        ),
    },
    "detection_latency": {
        "truth_is_as_of_invariant": True,
        "truth": "due dates of truly-failed invoices -- fixed at issue",
        "gap_is_as_of_invariant": True,
        "why": ("HOLDS. Built on an EVER-KNEW population precisely so the "
                "answer is a property of the observation, not of when it was "
                "asked for (D10)."),
    },
    "belief": {
        "truth_is_as_of_invariant": True,
        "truth": "per-account count of unresolved true failures -- as_of-free",
        "gap_is_as_of_invariant": True,
        "gap_invariance_condition": COMPANY_WINDOW_COVERS_THE_BOOK,
        "why": ("HOLDS ONLY WHILE THE COMPANY'S FAILURE WINDOW COVERS THE BOOK "
                "(atom D27). The truth side is severity labels over settled "
                "facts and does not move. The company side counts observed "
                "failures inside `dd_failure_window_days`, and that window is a "
                "clock: once the oldest observed failure ages past it, moving "
                "the reading date drops it and the gap moves. That movement is "
                "the company's memory being measured, not a timing artefact. "
                "Measured n=250 seeds 101/7/11/23: invariant at the 400d window, "
                "0.1866 -> 0.4925 over 60 days at the organ's own 90d (seed "
                "101). The D19 reshape (2026-08-10) changed what is done with "
                "the two label lists and not when either is true."),
    },
    "belief_population_mix": {
        "truth_is_as_of_invariant": True,
        "truth": "per-account count of unresolved true failures -- as_of-free",
        "gap_is_as_of_invariant": True,
        "gap_invariance_condition": COMPANY_WINDOW_COVERS_THE_BOOK,
        "why": ("HOLDS ON THE SAME CONDITION as `belief` -- it is scored "
                "from the identical two label lists (atom D19). It gets its own "
                "entry rather than an exemption because no published number "
                "escapes this control, and a dimension that shares another's "
                "inputs is exactly the one an author is tempted to assume "
                "inherits its declaration."),
    },
    "ageing": {
        "truth_is_as_of_invariant": False,
        "truth": "30/60/90+ bucket of (as_of - due_date) -- genuinely a clock fact",
        "gap_is_as_of_invariant": False,
        "why": ("EXEMPT, and this is why the invariant is differential: an "
                "invoice really does age, so the truth moves and the gap "
                "following it is correct behaviour, not an artefact."),
        # D16 ASKED WHETHER THIS EXEMPTION IS BROADER THAN ITS JUSTIFICATION,
        # and the answer is YES -- it is recorded here rather than left as the
        # comfortable reading. The justification ("an invoice really does age")
        # licenses the TRUTH side moving with the clock. It says nothing about
        # the BELIEF side, which here is the `as_of` SNAPSHOT of the company's
        # open-item report: an invoice the company chased in month one and
        # dropped from the report by month three leaves this dimension's
        # numerator purely because the clock moved, exactly the way the
        # detection headline's did before D11 made it EVER-FLAGGED. The
        # exemption is therefore kept but NARROWED in what it is allowed to
        # excuse: it covers truth-side ageing, and the belief side's as_of
        # dependence is a REAL property that must be named wherever this rate is
        # published rather than absorbed into the exemption.
        "belief_side_is_as_of_dependent": True,
        "belief_side_note": (
            "The belief is the open-item report AS AT `as_of`, not an "
            "ever-chased population. That is the RIGHT shape for the question "
            "this dimension asks -- is the company's ageing report overstated "
            "today -- and the WRONG shape for the question its rate used to be "
            "named after (was this customer ever wrongly chased), which is why "
            "D16 moved the wrongful-dunning name to the detection dimension "
            "rather than aligning the two belief sides. Aligning them would "
            "have destroyed the misstatement measure to manufacture agreement "
            "between two numbers -- a fix chosen for making the instrument look "
            "consistent, which is the goal-seek R12 forbids."
        ),
    },
}


def as_of_gap_invariance_expected(
    dim: str,
    records: Sequence["PeriodRecord"],
    consumer: PaymentObservationConsumer,
    later: date,
    contract: Optional[Dict[str, Dict[str, object]]] = None,
) -> bool:
    """Whether `dim`'s gap must be identical at `as_of` and at `later`, on THIS
    scenario. An unconditional declaration answers for itself; a conditional
    one is evaluated here, from the book and the company's own window.

    COMPANY_WINDOW_COVERS_THE_BOOK is read at `later`, the older of the two
    ages: if the oldest observed failure is still inside the window then, it
    was inside at `as_of` too, and no failure changed side. A book with no
    failure has nothing to age out, so it is covered."""
    entry = (DIMENSION_AS_OF_CONTRACT if contract is None else contract)[dim]
    if not entry["gap_is_as_of_invariant"]:
        return False
    condition = entry.get("gap_invariance_condition")
    if condition is None:
        return True
    if condition == COMPANY_WINDOW_COVERS_THE_BOOK:
        saturated = measure_belief_window_resolution(
            records, later, consumer.dd_failure_window_days)["saturated"]
        return saturated is not False
    raise ValueError(
        f"{dim}: unknown gap_invariance_condition {condition!r} -- a condition "
        f"nobody can evaluate would read as unconditional")


# ---------------------------------------------------------------------------
# WHO OWNS THE TRUTH SIDE (atom D21, H27 Expert Hour #5, 2026-08-10)
# ---------------------------------------------------------------------------
# WHY THIS EXISTS. D20 found the belief dimension's truth-side rule was a
# hand-copy of the company organ's rule, asserted as "coverage-only" and
# measured nowhere. Expert Hour #5 asked the obvious next question -- which
# OTHER truth sides are the company's own code? -- and found the ageing
# dimension is not a copy of the organ's dating rule but literally IS it:
# `from company.billing.arrears_engine import age_bucket as company_age_bucket`
# at module scope, called to build `true_ageing_labels`.
#
# That is the R15 TAUTOLOGY pattern in the direction nobody checks. The
# epistemic wall is normally enforced company -> sim (can the company see
# something a real supplier could not?). This is the harness -> company
# direction: the GROUND TRUTH a dimension grades against being computed by the
# thing it is grading. A supplier ageing its debt from the wrong date is the
# commonest real ageing-report failure there is, and this dimension -- the one
# whose whole subject is debt DATING -- could not see it, because any edit to
# `age_bucket` moved both sides together.
#
# THE CLASS CONTROL, and it is a call path rather than a declaration (the D19
# lesson: a hand-maintained register skips exactly the entry nobody added).
# `score_triad` resolves its truth-side labelling rules THROUGH this register,
# so `rule.__module__` is a fact about what actually ran, not about what an
# author wrote down. The invariant:
#
#     no dimension's TRUTH-side labelling rule may be owned by `company.*`
#
# `rule: None` is the honest entry for a dimension whose truth is a raw world
# fact with no labelling rule to own -- it is spelled out rather than omitted,
# because an absent entry is how a register fails silent.
#
# NOTE the mutation that reinstates this defect moves NO published number at
# all (the two rules are logically identical at HEAD). That is precisely why
# nothing caught it for the instrument's whole life, and why the control has to
# be about ownership rather than about a value.
TRUTH_SIDE_RULE_OWNERSHIP: Dict[str, Dict[str, object]] = {
    "ageing": {
        "rule": _ageing_bucket,
        "labels": "the TRUE 30/60/90+ bucket of (as_of - due_date)",
        "why": (
            "HARNESS-OWNED SINCE 2026-08-10 (atom D21). It was "
            "`company.billing.arrears_engine.age_bucket` -- the organ's own "
            "function on an input the scenario constructs to be the organ's "
            "own integer, so `wrong_bucket` was 0 by construction at every "
            "seed and the dimension could not see a company dating error at "
            "all. Now redeclared here and PINNED against the organ's rule so "
            "a drift on either side fails loudly and by name."
        ),
    },
    "belief": {
        "rule": _severity_label,
        "labels": "the TRUE arrears severity from the all-channel failure count",
        "why": (
            "HARNESS-OWNED. A deliberate mirror of the organ's thresholding "
            "shape over a different-coverage input, which is what makes the "
            "number a measure of the wall -- and the mirror is MEASURED, not "
            "asserted, by the coverage-only residual (atom D20)."
        ),
    },
    "belief_population_mix": {
        "rule": _severity_label,
        "labels": "the same truth labels as `belief` (atom D19)",
        "why": (
            "HARNESS-OWNED, via the identical label list. It gets its own "
            "entry rather than an exemption for the reason it does in the "
            "other two contracts: a dimension sharing another's inputs is the "
            "one an author assumes inherits a declaration."
        ),
    },
    "detection": {
        "rule": None,
        "labels": "`result == 'failed'` -- a raw world fact, no labelling rule",
        "why": ("NO RULE TO OWN. The truth side is a field on the world's own "
                "`PaymentEvent`, read directly. Recorded as None rather than "
                "omitted: an absent entry is how a register fails silent."),
    },
    "detection_latency": {
        "rule": None,
        "labels": "due dates of truly-failed invoices -- raw world facts",
        "why": ("NO RULE TO OWN. Days between two dates the world fixed; "
                "there is no label to derive and so no rule to own."),
    },
}


def truth_side_rule(dimension: str):
    """Resolve a dimension's truth-side labelling rule THROUGH the ownership
    register, so the register is the call path and not a parallel declaration
    that can quietly stop describing the code (atom D21)."""
    try:
        entry = TRUTH_SIDE_RULE_OWNERSHIP[dimension]
    except KeyError:
        raise KeyError(
            f"no TRUTH_SIDE_RULE_OWNERSHIP entry for '{dimension}' -- a "
            "dimension scoring truth labels through an unregistered rule is "
            "the fail-silent shape this register exists to close"
        ) from None
    rule = entry["rule"]
    if rule is None:
        raise ValueError(
            f"'{dimension}' declares no truth-side labelling rule (its truth "
            "is a raw world fact); asking for one means the scorer and the "
            "register disagree about what this dimension does"
        )
    return rule


# ---------------------------------------------------------------------------
# THE COVERAGE-ONLY CLAIM (atom D20_belief_truth_rule_is_an_unmeasured_mirror)
# ---------------------------------------------------------------------------
# WHAT THE DEFECT WAS. The belief dimension publishes its two sides as "same
# threshold shape, different-coverage inputs": the TRUTH side is
# `_severity_label` (this module) and the BELIEF side is
# `PaymentObservationConsumer._arrears_risk_belief` (the company organ), and
# the claim is that the ONLY difference between them is which failures the
# company got to see. That claim is what makes the published number a measure
# of the WALL. It was asserted in a docstring and in the ledger note the Proof
# door reads, and nothing measured it -- `_severity_label` was a HAND-COPY of
# the organ's thresholds with no test naming the pair (H27 Expert Hour #4,
# 2026-08-10).
#
# MEASURED, not argued. Three plausible drifts of the organ's own rule, applied
# to the organ ALONE, with the world and the truth-side rule untouched:
#
#   organ drift (company rule only)      published belief headline   what fired
#   -----------------------------------  -------------------------  -------------------------
#   one failure no longer raises WATCH   0.1424 -> 0.4146 (2.9x)    a permutation-probe
#                                                                   VACUITY guard
#   hardship amplification 2 -> 1        0.1424 -> (overcall > 0)   "this book's company now
#                                                                   over-calls" -- a POPULATION
#                                                                   premise, not the rule
#   HIGH bar 3+ -> 4+                    0.1424 -> 0.1551           the WALL-LEAK R15 control
#
# Exactly one test fired each time and not one of them named the divergence;
# two gave an actively wrong diagnosis (a weak probe; an epistemic-wall leak).
# A reader would have chased the wrong organ while the headline silently became
# a mixture of coverage loss and rule divergence, still published as coverage.
#
# THE CONTROL. Equalise the coverage and the residual must be ZERO. On a
# counterfactual population where every customer pays by DIRECT DEBIT the
# company observes every failure, so any surviving gap is rule divergence by
# construction -- and it needs no copy of either rule to say so, which is the
# R15 independence a threshold-table test could not have had.
COVERAGE_ONLY_CLAIM_PHRASE = "different-coverage"

COVERAGE_ONLY_CLAIM_CONTRACT: Dict[str, Dict[str, object]] = {
    "belief": {
        "claims_coverage_only": True,
        "why": (
            "Its two sides run the SAME thresholding shape (`_severity_label` "
            "mirrors `PaymentObservationConsumer._arrears_risk_belief`) over "
            "different-coverage counts: all-channel unresolved failures on the "
            "truth side, DD/rail-OBSERVED failures on the belief side. The "
            "company's count is also bounded by its MEMORY "
            "(`_dd_failure_window_days`) and the truth side's is not, so the "
            "two sides differ in coverage AND memory (atom D27, frame s29). "
            "With both equalised the residual must be exactly 0; with "
            "coverage alone equalised what survives is the memory's share, "
            "published as `memory_share`. At a 400d origin the memory covers "
            "the book and that share is 0; at the organ's 90d it is not "
            "(seed 7: 0.0191), and the claim read as coverage-only would be "
            "false there."
        ),
        "reads_company_memory": True,
    },
    "belief_population_mix": {
        "claims_coverage_only": True,
        "why": (
            "Scored from the IDENTICAL two label lists as `belief` (atom D19), "
            "so it inherits the claim in substance. It gets its own entry "
            "rather than an exemption for the same reason it does in "
            "`DIMENSION_AS_OF_CONTRACT`: a dimension that shares another's "
            "inputs is exactly the one an author assumes inherits a declaration."
            " It reads the company's memory for the same reason `belief` "
            "does (seed 7 at 90d: 0.0050 coverage-equalised, 0 with the "
            "memory equalised too)."
        ),
        "reads_company_memory": True,
    },
    "detection": {
        "claims_coverage_only": False,
        "why": (
            "EXEMPT: its two sides are not one rule over two coverages at all "
            "-- truth is `result == 'failed'` and belief is an ever-flagged set "
            "built by expected-collection reconciliation, a DIFFERENT rule. It "
            "HAPPENS to measure 0.0000 on the all-DD counterfactual (seeds "
            "7/11/23), and that coincidence is exactly why the exemption is "
            "recorded rather than inferred from the number: a control that read "
            "the residual and concluded the claim would license this dimension "
            "into a claim it does not make. Nothing here may assert on it."
        ),
        "reads_company_memory": False,
    },
    "detection_latency": {
        "claims_coverage_only": False,
        "why": ("EXEMPT. An absolute mean in DAYS with no truth-side label to "
                "agree with -- there is no 'same rule' to hold. It is also the "
                "LIVE SIDE of this control's differential: it reads ~0.93-1.07 "
                "on the counterfactual (seeds 7/11/23), which is what stops a "
                "population that collapsed every dimension to 0 -- a broken "
                "build, an empty book -- from passing as agreement."),
        "reads_company_memory": False,
    },
    "ageing": {
        "claims_coverage_only": True,
        "why": (
            "ENROLLED 2026-08-10 (atom D21). It was EXEMPT, on the stated "
            "ground that 'truth is a clock fact about the due date and belief "
            "is the open-item report; two different rules, not one rule over "
            "two coverages'. Both clauses were false, and this module's own "
            "docstring said so four hundred lines up ('Both sides use the "
            "IDENTICAL bucket function') -- the control believed the "
            "exemption. The two sides run ONE rule (`_ageing_bucket`, which "
            "until D21 was the organ's own `age_bucket`) over ONE integer the "
            "scenario constructs identically on both sides; the only "
            "difference is WHICH invoices the company holds open, which is "
            "coverage exactly. Measured, and this is the signature the "
            "exemption was hiding: residual 0.000000 on the all-DD "
            "counterfactual at seeds 7/11/23, non-vacuous. So the one control "
            "in the repository able to catch the D20 class was switched off "
            "for the dimension with the strongest mirror of the three."
        ),
        "reads_company_memory": False,
    },
}


def measure_coverage_only_residual(
    n_customers: int = 800, seed: Optional[int] = None,
) -> Dict[str, object]:
    """Score the COUNTERFACTUAL all-Direct-Debit population and report, per
    dimension, the gap that survives when coverage loss is removed.

    For a dimension declaring `claims_coverage_only`, that residual IS its
    rule divergence: the truth-side rule and the company organ's rule
    disagreeing on inputs they both fully saw. It must be 0.

    INDEPENDENCE (R15 tautology): nothing here re-derives, copies or inspects
    either side's thresholds. Both labels come out of the shipped code paths --
    `_severity_label` on the harness side, `consumer.snapshot(...)` on the
    company side -- over a population built by `build_scenario` and fed through
    the real seam. The control can only be satisfied by the two rules actually
    agreeing.

    VACUITY (R15 fail-open): a residual of 0 proves nothing unless the
    counterfactual really did remove coverage loss that really was there. Both
    halves travel in `witnesses`, and `is_vacuous` is True if either fails --
    the caller must assert on it, because "0" on a population with no coverage
    loss to remove, or with no possible-error population at all, is the
    strongest possible claim handed out for free."""
    cf_records, cf_consumer, _cf_ledger, cf_as_of = build_scenario(
        n_customers, seed=seed, force_payment_method=DIRECT_DEBIT)
    cf = score_triad(cf_records, cf_consumer, cf_as_of)
    # THE MEMORY LEG (atom D27, frame s29). For a dimension that reads the
    # company's failure window, equalising coverage is not enough: the truth
    # side forgets nothing, so a company whose memory stops short of the cf
    # book's oldest failure still disagrees on inputs it once saw. The second
    # company is the NEVER-FORGETS one on THIS book (derived from its oldest
    # observed failure, never from the origin literal). Where the scored
    # company already never forgets the drift is 0 and no second build is made.
    cf_nf_drift = never_forgets_drift_days(
        cf_records, cf_as_of, window_days=cf_consumer.dd_failure_window_days)
    if cf_nf_drift:
        nf_records, nf_consumer, _nf_ledger, nf_as_of = build_scenario(
            n_customers, seed=seed, force_payment_method=DIRECT_DEBIT,
            organ_failure_window_drift_days=cf_nf_drift)
        cf_nf = score_triad(nf_records, nf_consumer, nf_as_of)
    else:
        cf_nf = cf

    real_records, real_consumer, _r_ledger, real_as_of = build_scenario(
        n_customers, seed=seed)
    real = score_triad(real_records, real_consumer, real_as_of)

    residuals: Dict[str, Dict[str, object]] = {}
    for dim, decl in COVERAGE_ONLY_CLAIM_CONTRACT.items():
        reads_memory = bool(decl["reads_company_memory"])
        equalised = cf_nf if reads_memory else cf
        residuals[dim] = {
            "claims_coverage_only": bool(decl["claims_coverage_only"]),
            "reads_company_memory": reads_memory,
            "residual": equalised[dim].gap,
            # The coverage-equalised gap minus the coverage-AND-memory one: the
            # whole of what the company's forgetting costs on the cf book. None
            # for a dimension that does not read the window, which has no
            # memory to share out.
            "memory_share": (cf[dim].gap - cf_nf[dim].gap
                             if reads_memory else None),
            "gap_on_the_scored_book": real[dim].gap,
        }

    witnesses = _coverage_residual_witnesses(cf, real, residuals)
    return {
        "residuals": residuals,
        "witnesses": witnesses,
        # ONE PREDICATE FOLDING ALL FOUR, so a witness that is gathered but
        # never consulted cannot exist -- a reported witness nobody reads is a
        # report, not a control. Written out rather than derived from the key
        # names: witness (2) is the one whose healthy value IS zero, and a fold
        # that inferred polarity from a naming convention would silently invert
        # the next witness someone adds.
        "is_vacuous": (
            witnesses["coverage_loss_removed"] == 0
            or witnesses["cf_non_dd_failures"] != 0
            or witnesses["cf_undercall_population"] == 0
            or witnesses["cf_overcall_population"] == 0
            or witnesses["n_exempt_dimensions_nonzero"] == 0
        ),
        "cf_never_forgets_drift_days": cf_nf_drift,
        "n_customers": n_customers,
        "seed": seed,
    }


def _coverage_residual_witnesses(
    cf: Dict[str, object], real: Dict[str, object],
    residuals: Dict[str, Dict[str, object]],
) -> Dict[str, int]:
    """The VACUITY APPARATUS for `measure_coverage_only_residual`, kept as one
    named unit because its healthy reading is a ZERO and a zero is what a dead
    control returns too. Four counts, every one of which must be non-degenerate
    before the residual means anything.

    They live beside the measurement rather than in the test file for the reason
    R15 keeps naming: a guard a caller can forget to apply is a guard that gets
    forgotten. `measure_coverage_only_residual` folds all four into a single
    `is_vacuous`, so there is nothing to remember."""
    cf_bel = cf["belief"].components
    return {
        # (1) THE COUNTERFACTUAL REMOVED SOMETHING REAL. The scored population
        # must genuinely carry the coverage loss the claim is about: a failed
        # push payment emits no rail event at all, so it is invisible to the
        # company's severity count. If the real book had none, equalising
        # coverage is a no-op and a zero residual means nothing.
        "coverage_loss_removed": int(real["stats"]["n_true_non_dd_failures"]),
        # (2) IT REALLY DID CLOSE THE CHANNEL. Zero non-DD failures in the
        # counterfactual is what "the company saw everything" means here -- and
        # this is the one witness whose healthy value IS 0, which is why the
        # vacuity fold treats it as the exception rather than reading it the
        # same way as the other three.
        "cf_non_dd_failures": int(cf["stats"]["n_true_non_dd_failures"]),
        # (3) THE COUNTERFACTUAL IS NOT VACUOUSLY ERROR-FREE. Both belief error
        # directions need a non-empty possible-error population there, or a 0
        # residual is arithmetic rather than agreement.
        "cf_undercall_population": int(cf_bel["n_undercall_population"]),
        "cf_overcall_population": int(cf_bel["n_overcall_population"]),
        # (4) THE DIFFERENTIAL. A counterfactual on which EVERY dimension read 0
        # would satisfy the claiming dimensions for a reason that has nothing to
        # do with the two rules agreeing (an empty book, a scorer returning
        # zeros, a build that no longer runs). At least one EXEMPT dimension
        # must come out non-zero on the same population, or the zeros are a
        # property of the run rather than of the rules.
        "n_exempt_dimensions_nonzero": sum(
            1 for v in residuals.values()
            if not v["claims_coverage_only"] and v["residual"]
        ),
    }


# THE AGEING EXCLUSION BAND'S PUBLISHED REASON (atom D16). One constant, so the
# offline scorer, the live scorer and any future ageing caller cannot drift into
# publishing different reasons for the same excluded case -- the same discipline
# `_CELL_EXCLUSION_REASON` carries for the detection cells, and `ageing_gap`
# RAISES if it is missing (D10: the exclusion is published, not silent).
AGEING_EXCLUSION_REASON = (
    "cases in NEITHER ageing population (atom D16, carrying D11's rule across "
    "from the detection dimension of this same instrument): a payment that "
    "eventually succeeded but arrived more than {grace} days (the reconciliation "
    "grace) after its due date really WAS unpaid past grace, so the company "
    "carrying it as owed was CORRECT even though the truth bucket at `as_of` "
    "reads `current`; an unresolved dispute is not a settled success either; and "
    "a record carrying no `days_late` truth is UNKNOWN, never assumed paid on "
    "time. Until this band existed, 94 of this dimension's 101 false ageings "
    "were cases its sibling dimension holds the company was RIGHT about."
)


# ---------------------------------------------------------------------------
# THE ERROR-DIRECTION CONTRACT (atom D11, the R10 half)
# ---------------------------------------------------------------------------
# WHY THIS EXISTS AND WHY IT IS NOT JUST A FIXED FUNCTION. R10: an absurdity-class
# defect may not be closed with an instance fix. The instance was the payment
# triad's detection headline scoring a company 0.0725 -- "nearly perfect" -- while
# 44-51% of everything it flagged was an invoice that had been paid. The CLASS is
# every published set-membership detection score in this repo, because they all
# share one property:
#
#     a one-directional detection score cannot distinguish a precise company
#     from an indiscriminate one, so it MUST either measure both directions or
#     name the atom that will make it
#
# Four dimensions published one direction when this register was written. THREE
# are now fixed (the headline, D11; the regime-partitioned cell grid, D12; the
# W2_5<->C7 life-event pair, D15) and ONE is NAMED DEBT with a reason and an
# owner -- a dated liability, not a silent survivor. The survivor is NOT the same
# problem as the three that were fixed -- and, per the D13 DISCOVER
# (2026-08-09), the two self-rationing pairs were never the same problem as EACH
# OTHER either; bracketing them under one atom was the error, and D15 closing
# while D14 stays open is that finding paying off.
# The premise this comment used to carry -- that "a household that is not
# self-rationing" is a continuum the harness labels by threshold -- was measured
# and is FALSE for both. W2_8 stamps RationingLabel.NOT_RATIONING from a
# Bernoulli onset; W2_5 runs a discrete LOW/MODERATE/HIGH income_stress state
# machine. Both negatives are settled facts. They remain debt for OPPOSITE
# reasons, each carried by its own atom: W2_8's measure is VACUOUS (0 of 3752
# non-rationers have any drop, so the rate is 0.0000 for any detector --
# `D14_w2_8_needs_negative_drops`, a WORLD gap, still open), while W2_5's was
# live and consequential (the exclusion boundary swings it x2.88 because
# income_stress PERSISTS past the event year) and is now published under a NAMED
# exclusion basis with all three candidate rates travelling beside it
# (`D15_w2_5_false_flag_direction_r13_choice`, landed). D11 measured what a
# careless denominator is worth --
# it moved the payment triad's wrongful-dunning rate tenfold -- so neither is
# closed by inventing one to empty this register faster.
# `tests/tools/test_couple_w2_11_d5.py` MEASURES this register rather than
# trusting it: for each entry it actually scores the flag-EVERYTHING degenerate
# through that entry's own scorer and asserts the declared behaviour -- a
# two-directional dimension must NOT hand it a perfect score, a recall-only one
# must (that is what makes it debt). A dimension added without an entry fails the
# control, and an entry claiming to be two-directional while still scoring the
# degenerate perfectly fails it too.
DETECTION_DIRECTION_CONTRACT: Dict[str, Dict[str, object]] = {
    "score_triad.detection": {
        "counts_both_error_directions": True,
        "scorer": "background.gap_metric.detection_measures",
        "why": (
            "FIXED 2026-08-09 (atom D11). Balanced error over both directions on "
            "their own denominators; flag-nobody and flag-EVERYTHING both score "
            "g0 = 0.5."
        ),
        "debt_atom": None,
    },
    "score_detection_by_partition": {
        "counts_both_error_directions": True,
        "scorer": "background.gap_metric.detection_measures",
        "why": (
            "FIXED 2026-08-09 (atom D12). The cells were the recall-only "
            "shape; they now score both directions on their own PER-CELL "
            "denominators. No denominator was invented: the negative "
            "population is the same never-flaggable set the headline uses "
            "(cash within the reconciliation grace), PARTITIONED, because it "
            "is a per-record property. The band was re-derived in the same "
            "change per the atom's own instruction -- the lit cell moved "
            "0.1031 -> 0.0584 on the live fixture with no change in company "
            "behaviour, so every ledger record now names its `detection_"
            "measure` and both direction rates travel with the headline."
        ),
        "debt_atom": None,
    },
    "couple_w2_5_c7.detection": {
        "counts_both_error_directions": True,
        "scorer": "background.gap_metric.detection_measures",
        "why": (
            "FIXED 2026-08-09 (atom D15, on the D13 DISCOVER's finding). The "
            "settled-fact negative the DISCOVER named is now built and scored: "
            "income_stress is a discrete LOW/MODERATE/HIGH state machine, so "
            "'LOW at both year ends' is a state, not a threshold. What made this "
            "publishable rather than merely computable is that the exclusion is "
            "NAMED: `tools.couple_w2_5_c7.EXCLUSION_BASES` enumerates all three "
            "candidate negatives, EVERY run scores all three (0.1661 / 0.1491 / "
            "0.0576 at the reference population -- a x2.88 swing with company "
            "behaviour literally fixed), and the published one is a single "
            "constant the director moves in one edit. The recommendation is "
            "PROVISIONAL and its R12 hazard is stated where a reader sees it: it "
            "produces the LOWEST of the three, and the reason is the SET (the "
            "miss direction's truth is EVENT-shaped, the detector's claim is "
            "STATE-shaped, and the carried-distress band is exactly where they "
            "disagree), never the number. Director's call: docs/design/"
            "D15_FALSE_FLAG_EXCLUSION_R13_CHOICE.md."
        ),
        "debt_atom": None,
    },
    "couple_w2_8_c10.detection": {
        "counts_both_error_directions": True,
        "scorer": "background.gap_metric.detection_measures",
        "why": (
            "FIXED 2026-08-09 (atom D14) -- and fixed in the WORLD first, which "
            "is why it took a second atom rather than a denominator edit. The "
            "D13 DISCOVER measured this measure as VACUOUS: 0 of 3752 "
            "non-rationers had ANY consumption drop, so the false-flag rate was "
            "0.0000 for any drop-based detector -- a property of the world "
            "published as detector precision (R12). D14 added the missing world "
            "depth (`simulation.self_rationing.DropConfounder`: house moves, "
            "voids, retrofits and voluntary cuts now cut consumption with NO "
            "hardship behind them, drawn independently of the rationing label "
            "and anchored to external rates fixed BEFORE the resulting rate was "
            "measured). 695 of 3752 non-rationers now really do drop, and the "
            "detector false-flags 0.0560 of the settled negative -- a rate that "
            "can now move because the world can now produce the error. The "
            "denominator defect the DISCOVER found here is fixed in the same "
            "change: the 43 households that ARE rationing but sit above the "
            "floor are EXCLUDED (a flag on them is right), and both the settled "
            "and the naive rate are published every run via "
            "`tools.couple_w2_8_c10.NEGATIVE_BASES` so the defect cannot return "
            "unnoticed."
        ),
        "debt_atom": None,
    },
}


# ---------------------------------------------------------------------------
# THE AGGREGATE-SCORING CLASS (2026-08-10, H27 Expert-Hour pass #3, atom D19)
# ---------------------------------------------------------------------------
# THE CLASS: a dimension scored on POPULATION AGGREGATES is blind to per-case
# assignment. The company gets the MIX right and every INDIVIDUAL wrong, and the
# published number does not move. `DETECTION_DIRECTION_CONTRACT` above swept the
# four DETECTION dimensions for their degenerate (flag EVERYTHING); it is keyed
# to detection scorers, so the BELIEF dimension -- a total-variation distance
# between two severity distributions -- was never swept, and carries the same
# shape with a different degenerate strategy.
#
# Measured, seed 7 at n=600: permuting the company's per-case severity beliefs
# among cases takes per-case agreement 0.9300 -> 0.6333 and moves the published
# belief gap 0.0700 -> 0.0700, identical to machine precision. Seeds 11 and 23
# agree. What made it invisible is that on this book the company's errors run
# ONE WAY (it under-calls severity), and on a one-directional book TV is
# arithmetically EQUAL to the per-case disagreement rate -- 0.0700/0.0700,
# 0.1033/0.1033, 0.0733/0.0733. The number reads as a per-case error rate and
# numerically IS one here, while being a quantity a permutation leaves alone.
#
# DIFFERENTIAL ON PURPOSE, the DIMENSION_AS_OF_CONTRACT lesson: a blanket "no
# dimension may be permutation-invariant" would fire on `belief` as a DESIGN
# FACT rather than a defect (a distribution distance is supposed to be a
# distribution distance) and on nothing else usefully. What the control asserts
# is the DECLARATION: a dimension declared per-case-sensitive must really move
# under a permutation, and one declared aggregate-only must really not -- and
# must carry a live `witness_key` naming where a reader finds the direction it
# cannot see. A register entry is a claim the control puts on trial.
#
# THE DEFECT IS NOW FIXED (atom D19, landed 2026-08-10), and the register is
# what makes the fix checkable rather than claimed. The belief HEADLINE moved to
# `gap_metric.belief_measures` -- balanced per-case error, both directions on
# their own denominators -- and its declaration flipped to per-case-sensitive,
# so the control now FAILS if that dimension ever goes blind again. The TV
# figure did not disappear: it is published as its own dimension,
# `belief_population_mix`, under a name that says it is about the MIX, which is
# also what keeps the differential honest (a register where every entry landed
# on one side is a blanket rule wearing a register's clothes).
AGGREGATE_SCORING_CONTRACT: Dict[str, Dict[str, object]] = {
    "belief": {
        "is_aggregate_only": False,
        "scorer": "background.gap_metric.belief_measures",
        "witness_key": None,
        "why": (
            "FIXED 2026-08-10 (atom D19), the reshape H27's Expert Hour #3 "
            "named. The headline is now the BALANCED PER-CASE severity error "
            "-- undercall_rate over the accounts that could be under-called, "
            "overcall_rate over those that could be over-called -- so "
            "permuting which account holds which belief really does move it, "
            "and the 'right mix, every individual wrong' degenerate scores g0 "
            "= 0.5 like every other severity-blind rule. R12: the reshape was "
            "designed from the defect, never fitted to a value; the number "
            "moved (0.0713 -> the balanced error) because the measure was "
            "wrong, not because it looked wrong. This entry is the side that "
            "must FAIL if the permutation probe goes inert."
        ),
        "debt_atom": None,
    },
    "belief_population_mix": {
        "is_aggregate_only": True,
        "scorer": "background.gap_metric.belief_gap",
        "witness_key": "per_case_disagreement_rate",
        "why": (
            "DESIGN FACT, and now published under a name that says so (atom "
            "D19). This is the RETIRED headline's own number, kept rather than "
            "deleted because 'does the company have the right MIX?' is a real "
            "question about the book -- a portfolio-level severity view is what "
            "a credit committee actually reads. What was wrong was publishing "
            "it as 'the belief gap', a name that reads as a per-case error "
            "rate; on a one-directional book it even EQUALS one, which is what "
            "hid it. Permutation-invariance is correct behaviour HERE, which is "
            "what keeps this control differential rather than a blanket ban. "
            "The two other pairs still calling `belief_gap` as their headline "
            "(W2_4<->C6, couple_cohort) are NAMED DEBT carried at source in "
            "gap_metric.BELIEF_GAP_PERMUTATION_CAVEAT: they hold distributions "
            "with no per-case pairing, so the reshape needs a per-case join "
            "they do not have, not a scorer swap."
        ),
        "debt_atom": None,
    },
    "ageing": {
        "is_aggregate_only": False,
        "scorer": "background.gap_metric.ageing_gap",
        "witness_key": None,
        "why": (
            "PER-CASE by construction: `ageing_gap` walks truth and belief "
            "bucket labels PAIRWISE per invoice and scores the bucket "
            "DISTANCE, so a permutation really does move it. This entry is "
            "what makes the control differential rather than a blanket ban -- "
            "it is the side that must FAIL if the permutation probe is inert."
        ),
        "debt_atom": None,
    },
    "detection": {
        "is_aggregate_only": False,
        "scorer": "background.gap_metric.detection_measures",
        "witness_key": None,
        "why": (
            "PER-CASE: scored on SET MEMBERSHIP (truth_set vs flagged_set over "
            "(customer, period) keys), so moving a flag from one case to "
            "another changes both direction rates. Its own degenerate is the "
            "flag-EVERYTHING strategy, swept by "
            "DETECTION_DIRECTION_CONTRACT above -- a different blindness, "
            "which is why it needs an entry in BOTH registers."
        ),
        "debt_atom": None,
    },
}


# ---------------------------------------------------------------------------
# THE HEADLINE-DIRECTION CLASS (2026-08-10, H27 Expert-Hour pass #6, atom D22)
# ---------------------------------------------------------------------------
# THE CLASS is the one `DETECTION_DIRECTION_CONTRACT` above already states:
#
#     a one-directional score cannot distinguish a precise company from an
#     indiscriminate one, so it MUST either measure both directions or name
#     the atom that will make it
#
# That register swept the DETECTION dimensions and D11/D12/D14/D15 fixed four.
# D19 then found the same class had escaped into `belief`, because the register
# is KEYED TO DETECTION SCORERS, and fixed it. This is the third time the class
# has been found somewhere the sweep could not reach -- so the sweep, not the
# instance, is what is wrong, and this register is the sweep with the keying
# removed: its keyset is DERIVED from the dimensions `score_triad` actually
# publishes, so a dimension cannot escape by not being a detection scorer, by
# being ordinal instead of a rate, or by being added later.
#
# WHAT IT MEASURES, per published dimension: score that dimension's own
# INDISCRIMINATE DEGENERATE -- the strategy that is PERFECT in the direction the
# headline counts and maximally wrong in the other -- through the dimension's
# OWN shipped scorer, beside a company that is perfect in both. A headline that
# counts both directions must tell those two apart. One that does not is DEBT,
# and must name the atom that will make it.
#
# MEASURED 2026-08-10 (n=4000, seeds 7/11/23), perfect -> degenerate:
#     detection              0.0 -> 0.5      distinguishes
#     belief                 0.0 -> 0.5      distinguishes
#     belief_population_mix  0.0 -> ~0.96    distinguishes
#     ageing                 0.0 -> 0.0      DOES NOT -- 10,758 cases changed
#                                            and the number did not move
#                            0.0 -> 1.5      distinguishes, after D22 landed
# The ageing entry is the finding this register was built for: its ORDINAL
# headline was taken over the truly-overdue alone, so a company that dated every
# overdue invoice perfectly and put its entire current book in `90+` scored a
# perfect 0.000000. Its over-ageing direction was never unmeasured -- the
# DIMENSION publishes `overstated_arrears_rate` -- but the ORDINAL severity,
# which is the whole of what this dimension adds over a rate, existed in one
# direction only. D22 reshaped the headline onto the BALANCED displacement (the
# mean of the two directions, each on its own denominator: `gap_metric`'s own
# comment carries the measurement that rejected the pooled-mean alternative for
# re-importing D6's prevalence sensitivity). The register caught its own entry
# rotting the moment the reshape landed, which is the behaviour the second rule
# in `_check_one_entry` exists for -- and the published offline headline moved
# 0.178744 -> 0.095732 at seed 7, which is why this was a mint and not a fix on
# sight.
#
# THE THIRD STATE, and why it is not a loophole. `detection_latency` is honestly
# conditional: it is a mean over cases the company DID detect, so an
# indiscriminate flagger's extra flags never enter its population at all. Its
# entry therefore names a SIBLING dimension that counts the direction it cannot
# (`detection`, made two-directional by D11) -- and the control MEASURES that
# claim rather than accepting it: the named sibling must itself be a
# both-directions entry that really does tell the degenerate apart, and the
# latency population must really contain no truly-current case. `ageing` may NOT
# claim the same cover, and the reason is already measured: D16 established that
# detection's false_flag_rate and ageing's overstated_arrears_rate are DIFFERENT
# quantities over different populations (that was the "one name, two numbers"
# finding), so nothing in this instrument sees over-ageing SEVERITY.
_DEGENERATE_STRATEGIES: Dict[str, object] = {
    # Perfect on the truly-overdue book; every truly-current invoice dumped in
    # the oldest arrears bucket -- maximal wrongful ageing, zero missed debt.
    "age_the_current_book_at_90_plus":
        lambda true_l: [t if t != "current" else "90+" for t in true_l],
    # Every account graded at the top severity -- no under-call is possible, and
    # every over-call is made.
    "call_every_account_max_severity":
        lambda true_l: [_SEVERITY_ORDER[-1]] * len(true_l),
    # The flag-EVERYTHING strategy DETECTION_DIRECTION_CONTRACT already sweeps,
    # re-expressed in per-case labels so it runs through the same probe as the
    # others rather than through a second copy of the idea.
    "flag_every_case":
        lambda true_l: ["positive"] * len(true_l),
}

HEADLINE_DIRECTION_COVERAGE: Dict[str, Dict[str, object]] = {
    "detection": {
        "headline_counts_both_directions": True,
        "degenerate": "flag_every_case",
        "covered_by": None,
        "debt_atom": None,
        "why": (
            "FIXED 2026-08-09 (atom D11) and re-proven here through a second, "
            "independently-built probe: balanced error over both directions on "
            "their own denominators, so flag-nobody and flag-EVERYTHING both "
            "score 0.5. This entry is one of the sides that must FAIL if the "
            "probe ever goes inert -- a register whose every entry sits on the "
            "debt side is a blanket rule wearing a register's clothes."
        ),
    },
    "belief": {
        "headline_counts_both_directions": True,
        "degenerate": "call_every_account_max_severity",
        "covered_by": None,
        "debt_atom": None,
        "why": (
            "FIXED 2026-08-10 (atom D19). Balanced per-case severity error -- "
            "undercall_rate over the accounts that could be under-called, "
            "overcall_rate over those that could be over-called -- so grading "
            "every account `high` scores 0.5, not 0."
        ),
    },
    "belief_population_mix": {
        "headline_counts_both_directions": True,
        "degenerate": "call_every_account_max_severity",
        "covered_by": None,
        "debt_atom": None,
        "why": (
            "A total-variation distance between two severity DISTRIBUTIONS is "
            "symmetric in the error direction by construction: collapsing the "
            "book onto one severity moves the mix as far as it can go "
            "(~0.96). It is blind to per-case ASSIGNMENT, which is a different "
            "blindness, declared and swept by AGGREGATE_SCORING_CONTRACT -- "
            "which is why this dimension needs an entry in both registers."
        ),
    },
    "ageing": {
        "headline_counts_both_directions": True,
        "degenerate": "age_the_current_book_at_90_plus",
        "covered_by": None,
        "debt_atom": None,
        "why": (
            "FIXED 2026-08-10 (atom D22), the debt this register was built to "
            "find and the entry it then caught rotting. The headline was "
            "`mean_bucket_displacement`, a mean over the TRULY-OVERDUE "
            "population, so no amount of over-ageing could move it: a company "
            "dating its whole current book at `90+` scored 0.000000, "
            "bit-identical to a perfect dater, at seeds 7/11/23 with 10,758 "
            "cases changed. The dimension was never blind to that direction "
            "(it publishes `overstated_arrears_rate`), but its ORDINAL term "
            "was, and the ordinal term is the whole of what this dimension "
            "adds over a rate -- so its own docstring's claim to 'distinguish "
            "off-by-one from stone-blind, which an error rate cannot' held in "
            "one direction only. It is now the BALANCED displacement: the "
            "mean of the two directions, each on its own denominator, so this "
            "degenerate scores 1.5 against a perfect dater's 0.0 and the "
            "pooled-mean alternative -- which would have re-imported D6's "
            "prevalence sensitivity, measured at a 5.05x swing with company "
            "behaviour held fixed -- is pinned as a rejected mutant in "
            "tests/tools/test_d7_ageing_measures.py. NO SIBLING COVER WAS "
            "EVER AVAILABLE HERE, which is why the fix had to be the "
            "headline's own: D16 measured that detection's false_flag_rate is "
            "a DIFFERENT quantity over a different population from this "
            "dimension's overstatement, so nothing else in this instrument "
            "sees over-ageing SEVERITY."
        ),
    },
    "detection_latency": {
        "headline_counts_both_directions": False,
        "degenerate": None,
        "covered_by": "detection",
        "debt_atom": None,
        "why": (
            "HONESTLY CONDITIONAL, and the condition is checked rather than "
            "asserted. The headline is a mean over cases the company DID "
            "detect and that are truly failures, so an indiscriminate "
            "flagger's extra flags never enter its population -- there is no "
            "belief-side degenerate that can move it, which is why this entry "
            "carries no strategy. That is not licence: the control asserts "
            "(a) the named sibling `detection` is itself a both-directions "
            "entry that really does tell its own degenerate apart, and (b) "
            "the latency population really does contain no truly-current "
            "case, so the direction this headline cannot see is the direction "
            "the sibling counts. If either stops holding, this entry is a lie "
            "and the control fails."
        ),
    },
}


def published_dimensions(result: Dict[str, object]) -> List[str]:
    """The dimensions `score_triad` actually PUBLISHES, derived from the result
    rather than listed -- so a dimension added later cannot escape the
    direction sweep by not being written down (the D19 lesson, and the reason
    this register is not keyed to a scorer family the way its predecessor was).
    """
    return sorted(k for k, v in result.items() if isinstance(v, GapResult))


def measure_headline_direction_coverage(
    result: Dict[str, object],
    contract: Optional[Dict[str, Dict[str, object]]] = None,
) -> Dict[str, Dict[str, object]]:
    """MEASURE `HEADLINE_DIRECTION_COVERAGE` rather than trust it: for every
    published dimension, score its INDISCRIMINATE DEGENERATE and a PERFECT
    company through that dimension's OWN shipped scorer and report whether the
    headline tells them apart.

    Returns {dimension: {"declared_counts_both_directions", "perfect_gap",
    "degenerate_gap", "distinguishes", "probe_bit", "covered_by",
    "cover_is_two_directional", "debt_atom"}}.

    `probe_bit` is the VACUITY guard: the degenerate must actually differ from
    the perfect company per-case. A probe that changed nothing proves nothing
    in EITHER direction -- it would hand a silent pass to a both-directions
    claim and a silent failure to a debt entry.

    FAIL LOUD (R15): a published dimension with no register entry, a register
    entry for a dimension that is not published, a `covered_by` naming an
    unregistered dimension, and an entry whose declared degenerate strategy
    does not exist all RAISE at the point of use -- every one of them is a
    shape in which this control would quietly stop covering something.
    """
    contract = HEADLINE_DIRECTION_COVERAGE if contract is None else contract
    _validate_direction_register(contract, set(published_dimensions(result)))

    out: Dict[str, Dict[str, object]] = {}
    for dim in sorted(contract):
        out[dim] = _probe_one_dimension(dim, contract, result)

    # The cover claims are resolved AFTER every row is measured, because a
    # cover is a statement about the sibling's MEASURED behaviour, not about
    # its declaration.
    for row in out.values():
        cover = row.get("covered_by")
        row["cover_is_two_directional"] = (
            None if cover is None
            else bool(out[cover].get("distinguishes"))
        )
    return out


def _validate_direction_register(
    contract: Dict[str, Dict[str, object]], published: set
) -> None:
    """Both keyset directions, each a way this control could stop covering
    something: a published dimension nobody registered is one whose headline has
    never been checked, and a registered dimension nobody publishes is a
    register describing coverage it is not providing."""
    registered = set(contract)
    if published - registered:
        raise ValueError(
            f"HEADLINE_DIRECTION_COVERAGE has no entry for published "
            f"dimension(s) {sorted(published - registered)} -- an unregistered "
            "dimension is one whose headline nobody has checked for direction "
            "coverage, and dropping it silently is how this class escaped the "
            "detection-keyed register twice"
        )
    if registered - published:
        raise ValueError(
            f"HEADLINE_DIRECTION_COVERAGE registers {sorted(registered - published)} "
            "which `score_triad` does not publish -- a register describing a "
            "dimension that no longer exists reads as coverage it is not "
            "providing"
        )


def _probe_one_dimension(
    dim: str, contract: Dict[str, Dict[str, object]], result: Dict[str, object]
) -> Dict[str, object]:
    """Score ONE dimension's indiscriminate degenerate against a perfect company
    through that dimension's own shipped scorer."""
    decl = contract[dim]
    cover = decl.get("covered_by")
    if cover is not None and cover not in contract:
        raise ValueError(
            f"'{dim}' declares its direction is covered by '{cover}', "
            "which is not a registered dimension -- a cover claim naming "
            "nothing is the fail-open shape this third state could take"
        )
    row: Dict[str, object] = {
        "declared_counts_both_directions": bool(
            decl["headline_counts_both_directions"]),
        "covered_by": cover,
        "debt_atom": decl.get("debt_atom"),
    }

    strategy_name = decl.get("degenerate")
    if strategy_name is None:
        # The conditional-population case: there is no belief-side degenerate,
        # so what is measured instead is the CONDITION -- that no truly-current
        # case can reach this headline's population.
        row.update(_measure_conditional_population(dim, result))
        return row

    if strategy_name not in _DEGENERATE_STRATEGIES:
        raise ValueError(
            f"'{dim}' declares degenerate strategy '{strategy_name}', which "
            "is not in `_DEGENERATE_STRATEGIES` -- the register would name a "
            "probe that never runs"
        )
    true_l = (result.get("labels") or {}).get(f"{dim}_truth")
    if true_l is None:
        raise ValueError(
            f"HEADLINE_DIRECTION_COVERAGE declares a degenerate for '{dim}' "
            "but `score_triad` publishes no per-case truth labels for it -- "
            "the control cannot be run on a declaration it cannot reach"
        )
    true_l = list(true_l)
    degenerate = list(_DEGENERATE_STRATEGIES[strategy_name](true_l))
    perfect_gap = _rescore_dimension(dim, list(true_l), list(true_l), result)
    degenerate_gap = _rescore_dimension(dim, list(true_l), degenerate, result)
    n_changed = sum(1 for a, b in zip(true_l, degenerate) if a != b)
    row.update({
        "degenerate_strategy": strategy_name,
        "perfect_gap": perfect_gap,
        "degenerate_gap": degenerate_gap,
        "distinguishes": (
            perfect_gap is not None and degenerate_gap is not None
            and abs(perfect_gap - degenerate_gap) > 1e-12),
        "probe_bit": n_changed > 0,
        "n_cases_changed": n_changed,
    })
    return row


def check_headline_direction_coverage(
    measured: Dict[str, Dict[str, object]],
    contract: Optional[Dict[str, Dict[str, object]]] = None,
) -> List[str]:
    """Put every declaration in `HEADLINE_DIRECTION_COVERAGE` on trial against
    the measurement and return the VIOLATIONS (empty = the register is honest).

    Separate from `measure_...` so the CLI can print the rows every run without
    raising, and so the test suite asserts on named violations rather than on a
    traceback. Each rule below closes a shape in which this register could stop
    describing the code:

      * a both-directions claim that does NOT tell its degenerate apart is the
        original defect, wearing a register entry;
      * a debt entry that DOES tell them apart has been fixed and the entry has
        rotted -- it must be re-derived, not left claiming a blindness the code
        no longer has (the D10 lesson: a characterization note that outlives the
        thing it characterises misleads worse than none);
      * a one-directional entry with neither a `debt_atom` nor a `covered_by` is
        an unowned hole -- the register's own class statement says it MUST name
        the atom that will make it;
      * a `covered_by` whose sibling does not itself count both directions is a
        cover claim covering nothing;
      * a vacuous probe (`probe_bit` false) proves NOTHING in either direction
        and must never be read as a pass.
    """
    contract = HEADLINE_DIRECTION_COVERAGE if contract is None else contract
    violations: List[str] = []
    for dim in sorted(measured):
        violations.extend(_check_one_entry(dim, measured[dim], contract[dim]))
    return violations


def _check_one_entry(
    dim: str, row: Dict[str, object], decl: Dict[str, object]
) -> List[str]:
    """One entry's declaration against its measurement. Split out of
    `check_headline_direction_coverage` so each rule reads on its own."""
    violations: List[str] = []
    both = bool(decl["headline_counts_both_directions"])
    if not row.get("probe_bit"):
        return [
            f"{dim}: the direction probe is VACUOUS (it changed nothing / "
            "scored an empty population), so it proves nothing in either "
            "direction and must not be read as a pass"
        ]
    if both and not row["distinguishes"]:
        violations.append(
            f"{dim}: declared to count BOTH error directions, but its "
            f"indiscriminate degenerate scores {row['degenerate_gap']} -- "
            f"identical to a perfect company ({row['perfect_gap']}). A "
            "one-directional headline cannot tell a precise company from "
            "an indiscriminate one"
        )
    if not both and row["distinguishes"]:
        violations.append(
            f"{dim}: declared ONE-DIRECTIONAL (debt "
            f"{decl.get('debt_atom')!r}), but it DOES tell its degenerate "
            f"apart ({row['perfect_gap']} -> {row['degenerate_gap']}). The "
            "entry has rotted and must be re-derived"
        )
    if not both and not decl.get("debt_atom") and not decl.get("covered_by"):
        violations.append(
            f"{dim}: one-directional with neither a `debt_atom` nor a "
            "`covered_by` -- an unowned hole. This register's own class "
            "statement requires it to measure both directions or NAME the "
            "atom that will make it"
        )
    if decl.get("covered_by") and not row.get("cover_is_two_directional"):
        violations.append(
            f"{dim}: claims its direction is covered by "
            f"'{decl['covered_by']}', which does not itself count both "
            "directions -- a cover claim covering nothing"
        )
    if dim == "detection_latency" and row.get("n_truly_current_in_population"):
        violations.append(
            f"{dim}: {row['n_truly_current_in_population']} truly-current "
            "case(s) reached the latency population, so the headline is no "
            "longer truth-conditioned and its cover claim (the sibling "
            "counts the over-flagging direction) no longer holds"
        )
    return violations


def _measure_conditional_population(
    dim: str, result: Dict[str, object]
) -> Dict[str, object]:
    """The probe for a dimension whose population is TRUTH-CONDITIONED, so no
    belief-side degenerate exists (`detection_latency`). What is measurable is
    the CONDITION: that no truly-current case can reach the headline at all,
    which is what makes 'the sibling counts that direction' a division of
    labour rather than a hole."""
    if dim != "detection_latency":
        raise ValueError(
            f"no conditional-population probe for '{dim}' -- an entry with no "
            "degenerate strategy and no probe would be unmeasured"
        )
    inputs = result.get("latency_inputs")
    if not inputs:
        raise ValueError(
            "score_triad published no `latency_inputs`, so the latency "
            "dimension's population claim cannot be checked -- an unreachable "
            "entry reads exactly like a clean one"
        )
    scored = set(inputs["recon_lag_days"]) | set(inputs["dd_lag_days"])
    truly_failed = set(inputs["truly_failed_keys"])
    intruders = scored - truly_failed
    return {
        "degenerate_strategy": None,
        "perfect_gap": None,
        "degenerate_gap": None,
        # A truth-conditioned headline cannot tell a precise company from an
        # indiscriminate one BY CONSTRUCTION -- stated as the measurement it is,
        # not left absent.
        "distinguishes": False,
        "n_latency_population": len(scored),
        "n_truly_current_in_population": len(intruders),
        # The probe is vacuous if the population is empty: nothing was checked.
        "probe_bit": len(scored) > 0,
        "n_cases_changed": 0,
    }


# ---------------------------------------------------------------------------
# ORGAN_QUERY_GRID -- can this instrument RESOLVE what it publishes? (atom D23,
# H27 Expert Hour #7, 2026-08-10)
#
# THE CLASS. Two of this module's readings are not computed from the company's
# output at all: they are taken by ASKING the company's organ a yes/no question
# on a grid of candidate DATES that the harness builds itself, from the organ's
# own rule (`candidates = {r.due_date + reconciliation_grace_days}`). Wherever a
# harness reads a QUANTITY by querying an organ on a grid of its own making, the
# reading is QUANTISED TO THAT GRID -- and the resolution is a property of the
# harness, not of the company. `detection_latency_gap`'s own docstring claimed
# the opposite in as many words ("asked of the organ itself, never re-derived
# here (R15 independence -- a harness re-implementation of `due + grace` would
# be a tautology that could not fail if the organ's rule changed)"). The organ
# was indeed asked; it was asked at exactly ONE date per period, and that date
# was the harness's re-derivation of `due + grace`. Independent in FORM,
# tautologous in VALUE.
#
# THE GENERAL RULE THIS LEAVES, which outlives the instance: asking an organ is
# not independence. A grid reading's RESOLUTION and its RANGE are properties of
# the harness, so both have to be declared and re-measured beside the number,
# and a grid whose bounds are the organ's own rule reads that rule back whatever
# the organ does. Only a bound the COMPANY imposes (here: it cannot know an
# unissued bill went unpaid) is a bound on the company.
#
# AS FOUND, 2026-08-10 (n=300/600, seeds 7/11/23, via the declared
# `organ_reconciliation_drift_days` counterfactual -- world and every truth-side
# rule untouched, so all movement is the company's detector moving). The grid
# was `sorted({r.due_date + reconciliation_grace_days})`, one candidate per
# period:
#
#   organ drift    recon first-knowledge mean    latency headline    detection
#     -20 d (flags 15 days BEFORE due)   5.0        2.132353          0.012100
#      -5 d (flags the day it is due)    5.0        2.132353          0.012100
#      -1 d                              5.0        2.132353          0.012100
#       0 d (as shipped)                 5.0        2.132353          0.012100
#      +1 d                             26.0        7.124088          0.024362
#      +7 d                             26.0        7.124088          0.024362
#     +21 d                             26.0        7.124088          0.024362
#
# IMPROVEMENT was UNBOUNDED-BLIND (`recon_lag_days` the CONSTANT 5 for all 204
# dated cases: `reconciliation_grace_days`, a harness input parameter, echoed
# back) and DEGRADATION was QUANTISED TO 21 DAYS (`PERIOD_SPACING_DAYS`): a
# one-day-later detector missed its period's only candidate and was next dated
# at the NEXT period's, so +1/+7/+21 were one number and the last period's cases
# left the population entirely (undated 0 -> 59 at seed 7, n=600).
#
# AS RESHAPED, same probe, same seeds (atom D23, this tick). The grid is DAILY
# from the invoice's ISSUE date to `as_of` (`organ_query_dates`):
#
#   organ drift    recon first-knowledge mean    latency headline    detection
#      -20 d                             -14.0      -14.000000        0.500000
#       -5 d                             -14.0      -14.000000        0.500000
#       -1 d                               4.0        2.019608        0.018771
#        0 d (as shipped)                  5.0        2.343137        0.014505
#       +1 d                               6.0        2.666667        0.014505
#       +7 d                              12.0        4.607843        0.009386
#      +21 d                              26.0        8.268041        0.029629
#
# A one-day company movement is now published as one day, in BOTH directions,
# and the same shape holds at seeds 11 and 23 (baseline 5.0, -1d -> 4.0,
# +1d -> 6.0 at all three). `n_recon_detected_undated` is 0 everywhere: no case
# leaves the population for want of a candidate.
#
# THE RESIDUAL WAS THE COMPANY'S FLOOR, NOT THE GRID'S, and it is why this
# register survived its own repair rather than being deleted. Every drift of -5
# or beyond read -14.0 -- one number for companies 15 days apart -- because
# `age_open_items` clamped `days_overdue=max(0, days)`, so any grace <= 0 fired
# from the day the invoice was issued and no earlier detector was representable.
# That was a question about the ORGAN, filed as atom D24, and no candidate grid
# could answer it: the register declared COLLAPSED PAIRS (two different
# companies that must read alike) where it used to declare invisibilities.
#
# ------------------------------------------------------------------------
# AND THEN D24 LANDED, SAME DAY (2026-08-10), and this register's own control
# fired BY NAME the moment it did -- a declared collapse whose two companies
# now read differently is a debt entry outliving its debt. What follows is the
# re-derivation the control demanded, measured on the same probe (n=300, seeds
# 7/11/23), and the shape it leaves is the general lesson:
#
#   organ drift    recon first-knowledge mean    detection    at-issue-floor
#      -30 d                     -14.0            0.500000     102 of 102
#      -20 d                     -14.0            0.500000     102 of 102
#      -15 d                     -10.0            0.500000       0
#       -5 d                       0.0            0.025597       0
#       -1 d                       4.0            0.018771       0
#        0 d (as shipped)          5.0            0.014505       0
#       +1 d                       6.0            0.014505       0
#       +7 d                      12.0            0.009386       0
#
# The -5d/-20d pair is fifteen days apart in fact and is now fifteen days apart
# in BOTH readings. It is therefore declared as a DISTINCT PAIR: two companies
# that must NOT read alike. That declaration is the only thing in this file
# that fails if the clamp comes back, and it is the direction the old register
# could not check -- `collapsed_pairs` could only catch the repair, never the
# reversion.
#
# NOT EVERY RESIDUAL IS A DEBT, and conflating the two is how a register like
# this rots. Three residuals are left and they are three DIFFERENT kinds:
#
#   * -20d and -30d read alike in both readings, and the witness says why:
#     `n_recon_dated_at_issue_floor` is the WHOLE population for both and zero
#     at the baseline. Nothing exists to be reconciled before the invoice is
#     issued, so no company can be built that resolves them. That is a bound on
#     the COMPANY'S KNOWLEDGE, not a debt -- no atom will ever close it, and an
#     entry naming an atom for it would be a promise nobody can keep.
#   * -15d and -20d read alike in the SET reading (both 0.500000: each flags
#     every invoice by `as_of`) while the DATE reading separates them (-10.0 vs
#     -14.0). That is a property of the READING'S SHAPE -- a saturated set has
#     nowhere further to go -- and the sibling entry is its witness.
#   * +1d moves the DATE reading and not the SET one, for the same reason.
#
# So each residual now carries an OWNERSHIP RECORD naming which of the three it
# is, and the control refuses a claim it cannot witness: a "company knowledge"
# bound whose readings are NOT at the floor is a debt in disguise, and a
# "reading shape" bound the sibling reading is equally blind to is a dead
# instrument in disguise. `debt_atom` survives for residuals that ARE debts;
# both entries now carry None, because none of what is left is one.
#
# THE ENTRIES ARE STILL DIFFERENTIAL, and now in two directions rather than
# one: the +1d company moves the DATE reading and leaves the SET reading where
# it was, and the -15d company moves the DATE reading while the SET reading has
# already saturated. They collapse together only at the point where the company
# itself goes blind.
# The atom whose landing separated the pair this register used to declare as a
# collapse. Named in the DISTINCT-pair violation so a reversion says whose
# repair it is reverting, not merely that two numbers agree.
ORGAN_CLOCK_REPAIR_ATOM = "D24_the_latency_floor_is_the_organs_clamped_overdue"

# The witness for a COMPANY-KNOWLEDGE bound on these two readings: a case first
# known on the invoice's own issue date is at the earliest date the company
# could possibly hold the invoice at all. Saturation of this witness (the whole
# latency population sitting on it) is what tells a bound from a debt.
_AT_ISSUE_FLOOR_WITNESS = {
    "dimension": "detection_latency",
    "key": "n_recon_dated_at_issue_floor",
    "population_key": "n_latency_population",
}

# EVERY GROUP OF COUNTERFACTUAL COMPANIES THE SET READING PUBLISHES AS ONE
# NUMBER (atom D31), measured on the book-derived grid at n=300, seeds 7/11/23
# and bit-identical on all three. Written out rather than summarised because
# the rule is EXACTNESS: an undeclared collapse is the blindness a
# register-derived grid could not reach, and a declared collapse the sweep
# reads apart is a debt entry outliving its debt. The first run is the tail the
# two declared pairs sampled; the rest were invisible to this register.
# PREPAYMENT CORRECTION 2026-10-08: 16 runs -> 21, upper tail (82..88) -> (80..88). Re-measured because a
# prepayment period no longer fails or lates, so the book's non-DD population the
# set reading counts is the standing-order/card accounts only.
_RECON_SET_COLLAPSED_RUNS = (
    (-30, -20, -19, -18, -17, -16, -15, -14, -13, -12, -11, -10, -9, -8, -7, -6),
    (-4, -3), (0, 1), (2, 3), (4, 5), (6, 7), (8, 9, 10, 11, 12, 13),
    (17, 18, 19, 20, 21, 22, 23, 24, 25), (28, 29, 30, 31), (33, 34),
    (40, 41), (42, 43), (44, 45, 46), (48, 49, 50, 51, 52, 53), (54, 55),
    (57, 58, 59), (60, 61, 62), (63, 64), (65, 66, 67, 68, 69, 70, 71, 72, 73, 74),
    (76, 77, 78, 79), (80, 81, 82, 83, 84, 85, 86, 87, 88),
)


ORGAN_QUERY_GRID: Dict[str, Dict[str, object]] = {
    "recon_lag_days": {
        "reading": "date",
        "feeds": "detection_latency",
        "headline_key": "mean_lag_days_without_dd_channel",
        # Drifts of the COMPANY's own detector that must move the reading by
        # EXACTLY ZERO, and those that must move it.
        "invisible_drifts": (),
        "visible_drifts": (-15, -5, -1, 1),
        # Two DIFFERENT companies that must read ALIKE. What is left after D24
        # is where the company itself goes blind: a detector wanting to fire
        # more than a payment term before the due date is asking about an
        # invoice that has not been issued.
        "collapsed_pairs": ((-20, -30),),
        # Two different companies that must NOT read alike -- the D24 repair,
        # and the only declaration here that fails if the clamp comes back.
        # `collapsed_pairs` can catch a residual being fixed; only this catches
        # a fix being undone.
        "distinct_pairs": ((-5, -20),),
        # The measured quantisation: what a ONE-day company degradation is
        # published as.
        "reported_days_for_a_one_day_drift": 1.0,
        # WHERE THE READING STOPS RESOLVING THE COMPANY (atom D31), measured on
        # a grid derived from the BOOK rather than from the four lines above.
        # One run, and it is the tail: -19 is
        # `-(PAYMENT_TERMS_DAYS + DEFAULT_RECONCILIATION_GRACE_DAYS)`, the day
        # the drifted detector reaches the invoice's own issue date, and every
        # faster company reads -14.0 with the WHOLE latency population sitting
        # on `n_recon_dated_at_issue_floor`. The register's own grid held one
        # PAIR here (-20, -30) and could confirm neither the edge nor its cause.
        "collapsed_runs": ((-30, -20, -19),),
        "saturates_below": -19,
        "saturates_above": None,
        "saturation_atom": "BOUND:the invoice's own issue date",
        "saturation_atom_below": "BOUND:the invoice's own issue date",
        "saturation_atom_above": None,
        # THE CONSTANTS THAT SET THAT EDGE, and the census answer D30 pointed
        # at without giving: `predict_recon_floor_from_constants` reproduces
        # -19 from these two alone, so the attribution is arithmetic rather
        # than a restatement of the reading (the D30 rule, one band over).
        "edge_constants": ("PAYMENT_TERMS_DAYS",
                           "DEFAULT_RECONCILIATION_GRACE_DAYS"),
        # WHERE THE INSTRUMENT STOPS READING AT ALL. Beyond +86 no failure is
        # detected before `as_of` on every seed, the latency population empties
        # and the mean is None -- and `None != baseline` read as MOVEMENT in
        # the measurement this atom replaced, i.e. an instrument that had
        # stopped reading counted as resolution (the D28 fail-open, live here).
        # Declared WITH its witness: the population itself, which must be 0.
        "undefined_drifts": (87, 88),
        "undefined_witness_key": ("detection_latency", "n_latency_population"),
        "debt_atom": None,   # nothing left here is a debt -- see the ownership
        "residual_ownership": {
            (-20, -30): {
                "kind": "company_knowledge",
                "witness": _AT_ISSUE_FLOOR_WITNESS,
                "why": (
                    "Both read -14.0 because both are dated at the invoice's "
                    "own ISSUE date, and `n_recon_dated_at_issue_floor` is the "
                    "whole latency population for both against 0 at the "
                    "baseline. `expected_collection_misses` reads "
                    "`age_open_items`, which holds nothing for an invoice that "
                    "has not been issued, so no company can be built that "
                    "separates them. A bound on what the company can KNOW, "
                    "never a debt: naming an atom for it would be promising a "
                    "fix nobody can write."
                ),
            },
        },
        "why": (
            "The grid is DAILY from the invoice's issue date to `as_of` (D23), "
            "and since D24 the ORGAN's own overdue clock is signed, so the "
            "reading tracks the company day for day in both directions across "
            "the due date: -15d reads -10.0, -5d reads 0.0, -1d reads 4.0 and "
            "+1d reads 6.0 against a 5.0 baseline. What it cannot resolve is "
            "two detectors that both want to fire before the invoice exists."
        ),
    },
    "flagged_via_reconciliation": {
        "reading": "set_membership",
        "feeds": "detection",
        "headline_key": None,   # the dimension's own `gap`
        # A SET IS NOT A CLOCK, and that is the whole difference between the
        # two entries: the date reading moves on a +1d company and this one
        # does not, because a detector one day slower still flags the SAME
        # invoices by `as_of`. That is a true property of a membership reading,
        # not a grid defect -- and it is why this entry keeps the register from
        # being a rule about days.
        "invisible_drifts": (1,),
        # +7 WAS HERE AND WAS THIS ENTRY'S EVIDENCE OF RESOLUTION (atom D31).
        # The book-derived sweep reads +6 and +7 as ONE number on every seed,
        # so it differs from the baseline and not from the company beside it --
        # D29's rule, one register over, unenforced because this register never
        # routed through the shared saturation check. Replaced by +8, which the
        # sweep reads APART from both its neighbours.
        # PREPAYMENT CORRECTION 2026-10-08: (-1, 8) -> (-1, 14). +8 now sits inside the run (8..13); by
        # the same rule the smallest positive drift read apart from both
        # neighbours is +14. Follows the prepayment correction.
        "visible_drifts": (-1, 14),
        # TWO collapses of two different kinds, which is what makes this entry
        # worth keeping: one where the READING saturates and the sibling can
        # still tell the companies apart, one where the COMPANY goes blind and
        # neither can.
        "collapsed_pairs": ((-15, -20), (-20, -30)),
        "distinct_pairs": ((-5, -20),),
        "reported_days_for_a_one_day_drift": None,   # not a reading in days
        # PROSE BELOW PREDATES THE PREPAYMENT CORRECTION (2026-10-08): it is
        # now 21 groups and the upper edge is +80; the fields are current.
        # SIXTEEN GROUPS OF COMPANIES PUBLISHING ONE FIGURE (atom D31), of
        # which the two declared pairs above were a 2-point sample of the first.
        # BELOW -6 every company has flagged every invoice and the gap is the
        # no-skill 0.5; ABOVE +82 nothing further is detected before `as_of`.
        # The interior runs are the quantisation: this reading is not
        # continuous in days anywhere.
        "collapsed_runs": _RECON_SET_COLLAPSED_RUNS,
        # AND THE INTERIOR CARRIES ITS SCOPE TOO (atom D28, 2026-08-18). The
        # edges got a scope, an axis, a sweep, a control and a per-run
        # derivation that morning; this literal sat in the same dict and got
        # none of them, while being the thing the stamped sentence sends the
        # reader to. `n_customers`/`seeds` are the sibling's; `stress_mix` is
        # the axis the draw-size sweep is INVARIANT along and therefore could
        # never have found. The three measured figures are the counterexample
        # itself, held here so `check_recon_collapsed_runs_stress_axis` can put
        # the declaration on trial against a re-measurement rather than against
        # a copy of itself.
        "collapsed_runs_scope": {
            "atom": "D28_the_detection_gap_is_quantised_by_this_books_placement",
            "n_customers": 300,
            "seeds": (7, 11, 23),
            "stress_mix": "build_scenario's own `_STRESS_MIX`",
            "window": (-10, 40),
            # PREPAYMENT CORRECTION 2026-10-08: 7 -> 9 declared runs in the
            # window, and 6 -> 5 read apart on `moderate`, which is still the
            # worst tier; both follow the re-derived `_RECON_SET_COLLAPSED_RUNS`.
            "declared_in_window": 9,
            # The worst tier on the axis and what it does to the declaration --
            # RE-DERIVED by the control, never read back from here (a count
            # nobody re-measures is the D22/D25 decay this register keeps
            # catching). `moderate` reads 6 of the 7 declared runs APART and
            # leaves the baseline company in no run at all.
            "worst_tier": "moderate",
            "read_apart_on_worst_tier": 5,
        },
        # THE AXIS THE DECLARATION IS FALSE ALONG, declared so the control has
        # something to fail against. `force_income_stress` builds each book;
        # "mix" is the shipped `_STRESS_MIX` and is the null control -- it must
        # REPRODUCE the run at the origin, or the all-high result below is
        # reading noise rather than a scope error.
        "stress_mix_axis": {
            "atom": "D28_the_detection_gap_is_quantised_by_this_books_placement",
            "tiers": ("mix", "low", "moderate", "high"),
            "n_customers": 300,
            "seeds": (7, 11, 23),
            "null_control_tier": "mix",
            # THE NULL CONTROL'S OWN FIGURE. On `build_scenario`'s shipped mix
            # the declaration reproduces EXACTLY inside the window, both
            # directions, and the baseline company sits in the declared `(0, 1)`
            # -- so what the three pinned tiers below show is a scope error and
            # not draw noise.
            "run_at_origin_on_mix": (0, 1),
            # ALL THREE PINNED TIERS FALSIFY IT, in both directions and for one
            # reason: pinning the tier puts a hole in `days_late`, and `k*` on a
            # negative is `days_late - grace`, so a hole in `days_late` is a hole
            # in the resolution. `low` collapses 16 boundaries the register says
            # resolve two companies (the run at the origin is 16 days wide
            # against a declared 2); `high` collapses 13 and splits 2; `moderate`
            # splits 8, reading 6 of the 7 declared runs apart and leaving the
            # baseline in no run at all. Measured 2026-08-18.
            "tiers_disagreeing_with_the_declaration": ("low", "moderate",
                                                       "high"),
        },
        "saturates_below": -6,
        # PREPAYMENT CORRECTION 2026-10-08: 82 -> 80, follows the prepayment correction.
        "saturates_above": 80,
        "saturation_atom": "BOUND:the flag-everything set",
        "saturation_atom_below": "BOUND:the flag-everything set",
        "saturation_atom_above": (
            "D31_the_recon_grid_saturates_beyond_this_books_window"),
        # THE TWO EDGES ARE DIFFERENT KINDS OF OBJECT (atom D28, 2026-08-18).
        # Both were declared as bare integers and the pair was stamped onto
        # every scored book, which read as though each were a property of the
        # instrument. Only the lower one is:
        #
        #   * BELOW is arithmetic -- `-(grace + 1)`, attained by any invoice
        #     paid on its due date (`cover = due` gives `k* = -grace`), so every
        #     book has hundreds of witnesses. Invariant on 25 books.
        #   * ABOVE is a DRAW. It is `max(k*)` over the scored non-DD cases and
        #     is attained by the single luckiest one -- a failure never covered
        #     inside the book at the smallest cycle offset -- so whether it
        #     exists at all depends on HOW MANY CUSTOMERS WERE DRAWN. Measured
        #     70..88 across 25 books with the book's SHAPE held fixed, and still
        #     moving at the swept grid's last point on 3 of 5 seeds at n=2400.
        #
        # `saturates_above` therefore carries its SCOPE. It is still a real
        # measurement -- of the n=300 book the register was authored on -- and
        # `measure_recon_band_population_axis` puts the scope itself on trial.
        # The published component no longer reads this literal at all: it is
        # derived per run by `predict_recon_saturation_band`.
        "saturates_below_closed_form": (
            "-(DEFAULT_RECONCILIATION_GRACE_DAYS + 1)"),
        "saturates_above_scope": {"n_customers": 300, "seeds": (7, 11, 23)},
        "draw_size_axis": {
            "atom": "D28_the_detection_gap_is_quantised_by_this_books_placement",
            # THE FLOOR IS DERIVED, NOT CHOSEN (2026-08-19, the repair
            # WORKER_FINDING_THE_SIBLING_AXIS_FLOOR_IS_A_FREE_LITERAL_AND_ITS_
            # CONTROL_CANNOT_FAIL_ON_IT asked for). This axis shipped with a
            # floor of 150 and nothing beside it derived 150 from anything; no
            # note anywhere stated what 150 was the smallest n OF. It is the
            # same artefact the belief axis's 24 was, one register over -- the
            # fourth consecutive time this class was found beside where it was
            # last fixed -- and it was doing the same work: measured over the
            # books n >= 4 admits, 126 of 295 upper-edge readings fall OUTSIDE
            # the (70, 88) this entry declared. The floor decided the verdict.
            #
            # AND `lower_edge_invariant` CANNOT DERIVE IT, which is the part
            # the finding got wrong and is recorded so it is not retried. It
            # reads as the obvious null control -- it is this axis's declared
            # one -- but it is a BOUND attained by any invoice paid on its due
            # date, so every book has hundreds of witnesses and it is green
            # from n = 4 across all five seeds. A control that never breaks in
            # the probe range has no break for a search to find, and
            # `check_axis_floor_is_derived`'s TRUNCATED rule says exactly that
            # about it. It stays as the soundness null control it always was
            # (`check_recon_band_population_axis` fires on it); it is not the
            # floor-finder.
            #
            # WHAT DOES BREAK is the LAW-side invariant, and it is the same one
            # the belief axis floors on: the drawn book must present the invoice
            # span the four scenario constants predict, which
            # `predict_event_age_span_from_constants` computes with no draw, no
            # seed and no register read. Below that the sweep is moving the LAW
            # (this book is not yet the book the constants describe) rather than
            # the sample. On these five seeds it first holds and keeps holding
            # at n = 51 -- per-seed 8/14/17/51/13, seed 3 binding -- against the
            # belief axis's 17 on its own three. One law-side invariant now
            # floors every draw-size axis over this builder, which is what makes
            # a fourth axis covered by construction rather than by memory.
            "n_customers": (51, 150, 300, 600, 1200, 2400),
            "seeds": (7, 11, 23, 3, 41),
            # WIDENED (70 -> 49) BY THE FLOOR MOVE, and the order is the whole
            # point (R12): the band is whatever the derived floor admits, never
            # the floor whatever makes the band true. 49 is seed 41's reading at
            # n = 51 and 55 is seed 7's; both sit on books the null control
            # passes, and both were excluded by the shipped floor. Nothing was
            # tuned -- this is the measurement the old floor was hiding.
            # PREPAYMENT CORRECTION 2026-10-08: (49, 88) -> (48, 88), follows the prepayment
            # correction; the floor (51) and the null controls did not move.
            "upper_edge_range": (48, 88),
            "lower_edge_invariant": -6,
            # THE LAW-SIDE NULL CONTROL, declared under the SAME key the belief
            # axis uses so the derived population can floor both without knowing
            # which register it is walking.
            "invoice_span_invariant": (30, 92),
            # WHERE THE FLOOR IS SEARCHED FOR, inclusive both ends. Its own
            # bottom must be RED or the derivation returns its starting point;
            # n = 20 is red on four of five seeds.
            "floor_probe_range": (20, 90),
        },
        "undefined_drifts": (),
        "debt_atom": None,
        "residual_ownership": {
            1: {
                "kind": "reading_shape",
                "witness": {"entry": "recon_lag_days"},
                "why": (
                    "A detector one day slower still flags the same invoices "
                    "by `as_of`, so the SET is identical while the DATE "
                    "reading moves 5.0 -> 6.0 on the same drift and the same "
                    "population. The sibling entry is the witness: if it were "
                    "blind here too, this would be a dead instrument rather "
                    "than a property of a membership reading."
                ),
            },
            (-15, -20): {
                "kind": "reading_shape",
                "witness": {"entry": "recon_lag_days"},
                "why": (
                    "Both read 0.500000 -- the flag-everything gap. A company "
                    "flagging from ten days before due and one flagging from "
                    "the issue date have both flagged every invoice by "
                    "`as_of`, so a SET has nowhere further to go. The DATE "
                    "reading separates the same pair (-10.0 vs -14.0), which "
                    "is what proves this is saturation of this reading rather "
                    "than the instrument or the company going blind."
                ),
            },
            (-20, -30): {
                "kind": "company_knowledge",
                "witness": _AT_ISSUE_FLOOR_WITNESS,
                "why": (
                    "The one collapse the two readings SHARE, and the witness "
                    "is the same: the whole population dated at the invoice's "
                    "issue date. Neither reading can separate them because the "
                    "company cannot."
                ),
            },
        },
        "why": (
            "SET membership off the same grid, and it is the DIFFERENTIAL "
            "entry that keeps this register from being a rule about one "
            "reading. It parts company with the date reading in BOTH "
            "directions -- upward at +1d (a set is not a clock) and downward "
            "at -15d (a saturated set has nowhere to go) -- and joins it only "
            "at the issue-date floor, where the company itself is blind."
        ),
    },
}


def measure_organ_query_grid_resolution(
    *,
    n_customers: int = 300,
    seed: int = 7,
    register: Optional[Dict[str, Dict[str, object]]] = None,
    runner: Optional[Callable[[int], Dict[str, object]]] = None,
) -> Dict[str, Dict[str, object]]:
    """MEASURE `ORGAN_QUERY_GRID` rather than trust it: re-score the SAME
    population against a counterfactual COMPANY whose reconciliation detector is
    drifted by each declared number of days, and record which drifts the reading
    actually saw.

    Returns {reading: {"baseline", "by_drift", "moved", "unmoved",
    "one_day_report", "probe_bit"}}.

    `probe_bit` is the VACUITY guard on the probe ITSELF: at least one declared
    drift must move SOMETHING somewhere in the register. A drift parameter that
    had silently stopped drifting the company would otherwise hand every
    `invisible_drifts` declaration a free pass -- the fail-silent shape this
    instrument has now produced five times, most recently inside the control
    written to close the previous one.
    """
    register = ORGAN_QUERY_GRID if register is None else register
    if runner is None:
        def runner(k: int) -> Dict[str, object]:
            return measure(n_customers=n_customers, seed=seed,
                           organ_reconciliation_drift_days=k)

    drifts = sorted(
        {0, 1}
        | {k for e in register.values()
           for k in tuple(e["invisible_drifts"]) + tuple(e["visible_drifts"])}
        # The collapse members are scored too, or a declared collapse would be
        # checked against readings that were never taken (atom D23's reshape).
        | {k for e in register.values()
           for pair in tuple(e.get("collapsed_pairs") or ()) for k in pair}
        # ...and the DISTINCT members likewise (atom D24's re-derivation).
        | {k for e in register.values()
           for pair in tuple(e.get("distinct_pairs") or ()) for k in pair}
    )
    scored = {k: runner(k) for k in drifts}

    def _read(entry: Dict[str, object], result: Dict[str, object]) -> object:
        dim = result[str(entry["feeds"])]
        key = entry["headline_key"]
        return dim.gap if key is None else dim.components[str(key)]

    def _component(result: Dict[str, object], dimension: str, key: str) -> object:
        return result[dimension].components[key]

    out: Dict[str, Dict[str, object]] = {}
    any_movement = False
    for name in sorted(register):
        entry = register[name]
        base = _read(entry, scored[0])
        by_drift = {k: _read(entry, scored[k]) for k in drifts if k != 0}
        moved = sorted(k for k, v in by_drift.items()
                       if not _same_reading(v, base))
        unmoved = sorted(k for k, v in by_drift.items()
                         if _same_reading(v, base))
        any_movement = any_movement or bool(moved)
        one_day = by_drift.get(1)
        all_readings = {**by_drift, 0: base}
        out[name] = {
            "baseline": base,
            "by_drift": by_drift,
            "moved": moved,
            "unmoved": unmoved,
            # Which declared collapses actually collapsed (atom D23's reshape):
            # the pair's two readings, and whether they are one number.
            "collapses": {
                pair: {
                    "readings": (all_readings.get(pair[0]), all_readings.get(pair[1])),
                    "collapsed": _same_reading(all_readings.get(pair[0]),
                                               all_readings.get(pair[1])),
                    "distinct_from_baseline": not _same_reading(
                        all_readings.get(pair[0]), base),
                }
                for pair in tuple(entry.get("collapsed_pairs") or ())
            },
            # Which declared DISTINCTIONS actually hold (atom D24): two
            # companies the register says must NOT read alike.
            "distinctions": {
                pair: {
                    "readings": (all_readings.get(pair[0]), all_readings.get(pair[1])),
                    "distinct": not _same_reading(all_readings.get(pair[0]),
                                                  all_readings.get(pair[1])),
                }
                for pair in tuple(entry.get("distinct_pairs") or ())
            },
            # The WITNESS behind every COMPANY-KNOWLEDGE ownership claim, read
            # per drift as (witness, population) so the control can tell a
            # bound (saturated for the residual, not at the baseline) from a
            # debt wearing a bound's clothes (atom D24).
            "bound_witness": {
                res_key: {
                    k: (_component(scored[k], rec["witness"]["dimension"],
                                   rec["witness"]["key"]),
                        _component(scored[k], rec["witness"]["dimension"],
                                   rec["witness"]["population_key"]))
                    for k in all_readings
                }
                for res_key, rec in (entry.get("residual_ownership") or {}).items()
                if rec.get("kind") == "company_knowledge"
            },
            # How many DAYS a one-day company degradation is published as --
            # None where the reading is not in days, or where either side is.
            "one_day_report": (
                None if entry["reported_days_for_a_one_day_drift"] is None
                or base is None or one_day is None
                else round(float(one_day) - float(base), 6)
            ),
        }
    for row in out.values():
        row["probe_bit"] = any_movement
    return out


def _reading_at(row: Dict[str, object], k: int) -> object:
    """One measured row's reading at drift `k` (0 is the baseline)."""
    return row["baseline"] if k == 0 else row["by_drift"].get(k)


def _check_residual_ownership(
    name: str,
    entry: Dict[str, object],
    row: Dict[str, object],
    measured: Dict[str, Dict[str, object]],
) -> List[str]:
    """Every DECLARED residual must say which KIND of residual it is, and the
    claim must be WITNESSED (atom D24).

    Before this, every residual in the register was a debt: it named an atom
    that would close it. That was true while one was outstanding and false the
    moment D24 landed, because what D24 left behind is not closeable by anyone
    -- nothing exists to reconcile before the invoice is issued. A register with
    only a debt shape has two bad options at that point: name an atom for a
    residual no atom can close (a promise nobody can keep), or delete the entry
    (and lose the only declaration that would catch the repair being undone).

    So a residual is owned as one of three kinds, and NONE of them is takeable
    on trust -- each has a measurement that refutes it:

      * `debt` -- names the atom that will close it (the pre-D24 shape);
      * `company_knowledge` -- no company can resolve it. Refuted unless the
        readings sit ON the company's floor, witnessed by a counter that is NOT
        saturated at the baseline (else the witness is a constant, and a
        constant witnesses nothing);
      * `reading_shape` -- this reading cannot express it. Refuted unless a
        SIBLING reading, on the same grid and the same population, CAN separate
        exactly what this one cannot. Two readings blind to the same thing are
        a dead instrument, not a property of either reading.
    """
    out: List[str] = []
    owned = entry.get("residual_ownership") or {}
    declared = (list(tuple(entry["invisible_drifts"]))
                + list(tuple(entry.get("collapsed_pairs") or ())))
    for res in declared:
        rec = owned.get(res)
        if rec is None:
            if entry.get("debt_atom"):
                continue        # entry-level debt ownership, the pre-D24 shape
            out.append(
                f"{name}: residual {res!r} has no `debt_atom` and no ownership "
                "record -- an unowned hole; say whether it is a DEBT (name the "
                "atom), a bound on what the COMPANY can know, or a property of "
                "this READING's shape, and let the control test the claim"
            )
            continue
        kind = rec.get("kind")
        if kind == "debt":
            if not rec.get("atom"):
                out.append(
                    f"{name}: residual {res!r} is owned as a DEBT with no atom "
                    "named -- an unowned hole"
                )
        elif kind == "company_knowledge":
            witness = row["bound_witness"].get(res) or {}
            members = res if isinstance(res, tuple) else (res,)
            base = witness.get(0)
            if not witness or base is None or base[1] in (None, 0):
                out.append(
                    f"{name}: residual {res!r} claims a bound on what the "
                    "COMPANY can know, but its witness was not measured (or its "
                    "population is empty) -- an unwitnessed bound is a FAILED "
                    "check, never a pass"
                )
                continue
            if base[0] >= base[1]:
                out.append(
                    f"{name}: residual {res!r} claims a COMPANY-KNOWLEDGE bound "
                    f"whose witness is already saturated at the BASELINE "
                    f"({base[0]}/{base[1]}) -- a constant witnesses nothing; the "
                    "bound is unproven"
                )
                continue
            for k in members:
                wit = witness.get(k)
                if wit is None or wit[1] in (None, 0) or wit[0] != wit[1]:
                    out.append(
                        f"{name}: residual {res!r} is owned as a bound on what "
                        f"the COMPANY can know, but drift {k:+d}d reads "
                        f"{wit!r} against that floor rather than sitting ON it. "
                        "It is a DEBT wearing a bound's clothes -- name the "
                        "atom that will close it"
                    )
        elif kind == "reading_shape":
            sib_name = str((rec.get("witness") or {}).get("entry"))
            sib = measured.get(sib_name)
            if sib is None:
                out.append(
                    f"{name}: residual {res!r} claims a property of this "
                    f"READING's shape witnessed by `{sib_name}`, which was not "
                    "measured -- an unwitnessed bound is a FAILED check"
                )
                continue
            if isinstance(res, tuple):
                readings = tuple(_reading_at(sib, k) for k in res)
                if readings[0] == readings[1]:
                    out.append(
                        f"{name}: residual {res!r} is owned as a property of "
                        f"this READING's shape, but `{sib_name}` cannot "
                        f"separate those companies either ({readings!r}). Two "
                        "readings blind to the same thing are a dead "
                        "instrument, not a shape"
                    )
            elif res not in sib["moved"]:
                out.append(
                    f"{name}: drift {res:+d}d is owned as a property of this "
                    f"READING's shape, but `{sib_name}` did not move on it "
                    "either. Two readings blind to the same thing are a dead "
                    "instrument, not a shape"
                )
        else:
            out.append(
                f"{name}: residual {res!r} is owned as {kind!r}, which is not a "
                "kind this control can put on trial -- an ownership claim "
                "nothing checks is worse than none"
            )
    return out


def check_organ_query_grid_resolution(
    measured: Dict[str, Dict[str, object]],
    register: Optional[Dict[str, Dict[str, object]]] = None,
) -> List[str]:
    """Put every `ORGAN_QUERY_GRID` declaration on trial against the measurement
    and return the VIOLATIONS (empty = the register is honest).

    Each rule closes a shape in which this register could stop describing the
    code:

      * a drift declared INVISIBLE that moves the reading means the blindness
        has been REPAIRED (D23 landing is the expected cause) and the entry has
        rotted -- it must be re-derived, never left claiming a blindness the
        code no longer has;
      * a drift declared VISIBLE that moves nothing means the reading has gone
        blinder than the register admits, or the probe is dead;
      * a declared COLLAPSE whose two companies now read DIFFERENTLY has been
        resolved -- the same rot as a repaired invisibility, in the shape this
        register needed once D23 left no invisibility on the date reading;
      * a declared collapse whose two companies read the BASELINE is not a
        collapse at all, it is plain invisibility wearing a pair's clothes,
        and would let an entry claim a falsifiable residual it does not have;
      * a declared DISTINCTION whose two companies read ALIKE means a repair
        this register recorded has been REVERTED (atom D24's clock going back
        behind its clamp is the named cause) -- the direction `collapsed_pairs`
        structurally cannot check, since a collapse rule only ever fires when a
        residual is FIXED;
      * a residual owned as a COMPANY-KNOWLEDGE bound whose readings are not
        actually at the company's floor -- or whose witness is saturated at the
        BASELINE too, so it is a constant rather than a reading -- is a debt
        wearing a bound's clothes, and "no atom can close this" is the one
        claim in a register that must never be takeable on trust;
      * a residual owned as a READING-SHAPE bound that the SIBLING reading is
        equally blind to is a dead instrument wearing a shape's clothes;
      * a residual owned as a DEBT with no atom named is the unowned hole the
        `debt_atom` rule has always caught, now keyed per residual;
      * an entry declaring NEITHER an invisibility NOR a collapse is
        all-visible and cannot fail on the defect this register exists for --
        the same vacuity the all-invisible blanket claim is, from the other
        end;
      * a `reported_days_for_a_one_day_drift` that no longer matches the
        measurement means the quantisation moved and the published caveat, which
        interpolates this number, is now wrong;
      * a vacuous probe (`probe_bit` false) proves NOTHING in either direction
        and must never be read as a pass;
      * a declared blindness with no `debt_atom` is an unowned hole.
    """
    register = ORGAN_QUERY_GRID if register is None else register
    violations: List[str] = []

    def _owner(entry: Dict[str, object], res_key) -> str:
        """Who owns this residual, for the RE-DERIVE diagnostics. An entry-level
        `debt_atom` still answers where one is declared; otherwise the residual's
        own ownership record does."""
        rec = (entry.get("residual_ownership") or {}).get(res_key) or {}
        return str(rec.get("atom") or entry.get("debt_atom")
                   or f"the {rec.get('kind') or 'unrecorded'} residual owner")

    for name in sorted(measured):
        row, entry = measured[name], register[name]
        if not row["probe_bit"]:
            violations.append(
                f"{name}: the drift probe moved NOTHING anywhere in the "
                "register -- an inert counterfactual company cannot evidence "
                "either a blindness or a repair"
            )
        for k in entry["invisible_drifts"]:
            if k in row["moved"]:
                violations.append(
                    f"{name}: drift {k:+d}d is declared INVISIBLE but moved the "
                    f"reading {row['baseline']!r} -> {row['by_drift'][k]!r}. If "
                    f"{_owner(entry, k)} has landed, RE-DERIVE this entry; a "
                    "debt entry outliving its debt misleads worse than none"
                )
        for k in entry["visible_drifts"]:
            if k in row["unmoved"]:
                violations.append(
                    f"{name}: drift {k:+d}d is declared VISIBLE but left the "
                    f"reading at {row['baseline']!r} -- the reading is blinder "
                    "than this register admits"
                )
        pairs = tuple(entry.get("collapsed_pairs") or ())
        if not pairs and not tuple(entry["invisible_drifts"]):
            violations.append(
                f"{name}: declares NO invisibility and NO collapse -- an "
                "all-visible entry cannot fail on the defect this register "
                "exists for; state the residual or delete the entry"
            )
        for pair in pairs:
            got = row["collapses"].get(pair, {})
            if not got.get("collapsed"):
                violations.append(
                    f"{name}: drifts {pair[0]:+d}d and {pair[1]:+d}d are "
                    f"declared to COLLAPSE to one reading but read "
                    f"{got.get('readings')!r}. If "
                    f"{_owner(entry, pair)} has landed, RE-DERIVE this entry; a "
                    "debt entry outliving its debt misleads worse than none"
                )
            elif not got.get("distinct_from_baseline"):
                violations.append(
                    f"{name}: drifts {pair[0]:+d}d and {pair[1]:+d}d read the "
                    f"BASELINE {row['baseline']!r} -- that is an INVISIBILITY, "
                    "not a collapse; declare it in `invisible_drifts` where "
                    "the rule that checks it lives"
                )
        # THE REVERSION DIRECTION (atom D24). A collapse rule fires when a
        # residual is FIXED; nothing here fired when a fix was UNDONE.
        for pair in tuple(entry.get("distinct_pairs") or ()):
            got = row["distinctions"].get(pair, {})
            if not got.get("distinct"):
                violations.append(
                    f"{name}: drifts {pair[0]:+d}d and {pair[1]:+d}d are "
                    f"declared DISTINCT -- two companies {abs(pair[0] - pair[1])} "
                    f"days apart -- but both read {got.get('readings')!r}. The "
                    f"repair recorded by {ORGAN_CLOCK_REPAIR_ATOM} has been "
                    "REVERTED, or this reading has re-collapsed some other way"
                )
        violations.extend(_check_residual_ownership(name, entry, row, measured))
        expected = entry["reported_days_for_a_one_day_drift"]
        if expected is not None and row["one_day_report"] != expected:
            violations.append(
                f"{name}: a one-day company degradation is published as "
                f"{row['one_day_report']} days, not the declared {expected} -- "
                "the grid's quantisation has moved and the caveat travelling "
                "with the number now states the wrong step"
            )
        # The per-residual ownership check above covers the DECLARED residuals.
        # This is the entry-level remainder: a reading whose quantisation is
        # coarser than a day, or which sits blind on drifts it never declared,
        # still owes an owner and has no residual key to hang one on.
        if ((row["unmoved"] or expected not in (None, 1.0))
                and not entry["debt_atom"]
                and not (entry.get("residual_ownership") or {})):
            violations.append(
                f"{name}: declares a blindness with no `debt_atom` and no "
                "ownership record -- an unowned hole; name the atom that will "
                "close it, or the bound that means nobody can"
            )
    return violations


def predict_published_latency_step_days(
    n_latency_population: Optional[int],
    n_earliest_via_dd_channel: Optional[int],
) -> Optional[float]:
    """How far the PUBLISHED `detection_latency` headline moves for one day of
    reconciliation-detector drift, predicted from THIS BOOK's own coverage
    witnesses (atom D32, Expert Hour #14). Reads no sweep, no seed and no
    re-scoring -- the D25/D30 population-side-predictor pattern.

    WHY IT IS NOT 1.0. `ORGAN_QUERY_GRID["recon_lag_days"]` measures
    `mean_lag_days_without_dd_channel` -- the DD-channel-DELETED counterfactual
    -- and resolves it day for day, which is true OF THAT READING. The
    published headline is `mean_lag_days`, a mean over the WHOLE latency
    population, and a case whose earliest knowledge came from the DD channel
    does not move when the reconciliation detector does. So the headline moves
    by the recon arm's SHARE of that population, which is a property of the
    book's payment-method mix and not a constant: 0.32/0.36/0.27 on seeds
    7/11/23 of the offline scenario.

    Returns None when the population is empty -- a book nothing was detected in
    has no step, and a 0.0 there would read as "the headline is inert", which
    is the strongest possible claim handed out for free.
    """
    if not n_latency_population:
        return None
    n_recon_earliest = int(n_latency_population) - int(n_earliest_via_dd_channel or 0)
    return n_recon_earliest / float(n_latency_population)


def organ_query_grid_caveat(one_day_report: Optional[float] = None,
                            published_step: Optional[float] = None) -> str:
    """The resolution caveat that travels WITH the latency number, interpolated
    from the measurement rather than written as prose (the D19/D20/D22 pattern:
    a caveat nobody re-derives decays into a claim).

    `published_step` is atom D32's correction, and it is the whole reason this
    signature grew. Until Expert Hour #14 this sentence reported the register's
    `reported_days_for_a_one_day_drift` -- 1.0 -- as what "is published", while
    the register's own `headline_key` names a SUB-READING and the figure the
    reader is looking at moves about a third of that. A caveat stamped on a
    number must state that NUMBER's resolution; stating an adjacent reading's
    is how a reader converts a movement into three times too few days of
    company error.
    """
    step = (ORGAN_QUERY_GRID["recon_lag_days"]["reported_days_for_a_one_day_drift"]
            if one_day_report is None else one_day_report)
    subject = ORGAN_QUERY_GRID["recon_lag_days"]["headline_key"]
    if published_step is None:
        headline = (
            "THE PUBLISHED HEADLINE'S OWN STEP IS NOT MEASURED ON THIS CALL "
            "-- read it as the sub-reading's, never as this figure's. "
        )
    else:
        headline = (
            f"THAT IS THE STEP OF `{subject}`, THE DD-CHANNEL-DELETED "
            "SUB-READING THE REGISTER MEASURES -- NOT OF THE FIGURE THIS "
            "CAVEAT IS STAMPED ON (atom D32). The published headline is "
            f"`mean_lag_days`, and it moves {published_step:.6f} days per day "
            "of detector drift on THIS book, because a case whose earliest "
            "knowledge came from the DD channel does not move when the "
            "reconciliation detector does. The ratio is the recon arm's share "
            "of the latency population -- a property of this book's "
            "payment-method mix, not a constant (0.32/0.36/0.27 on seeds "
            "7/11/23). A reader converting a movement in this headline into "
            "days of company error with the 1.0 above understates it by about "
            "three times. "
        )
    return (
        "GRID RESOLUTION (atom D23, reshaped and re-measured 2026-08-10): the "
        "reconciliation first-knowledge date behind this number is read by "
        "asking the company's organ on a DAILY grid of candidate dates, from "
        "the invoice's own ISSUE date to `as_of`. So it tracks the company "
        f"day for day: a one-day-slower detector is read as {step} days "
        "later, and a one-day-faster one a day earlier. " + headline
        + "It replaced a grid of "
        "ONE candidate per period at the harness's own `due + grace`, which "
        "published that PARAMETER back for every faster company and reported a "
        "one-day degradation as 21 days. THE REMAINING FLOOR IS THE COMPANY'S, "
        "NOT THE GRID'S, and since atom D24 it is only that: the organ's own "
        "overdue clock no longer clamps at zero, so a detector that fires "
        "BEFORE the due date is read as firing before the due date (a company "
        "flagging on the due date reads 0.0, one flagging ten days early reads "
        "-10.0). What no reading can separate is two detectors that would both "
        "fire before the invoice was ISSUED, because nothing exists to "
        "reconcile until it is. Cases sitting on that floor are counted in "
        "`n_recon_dated_at_issue_floor` and are 'at or before', never exact. "
        "R12: a diagnostic in days, never a target."
    )


# ---------------------------------------------------------------------------
# DIMENSION_DRIFT_RESOLUTION -- what is the SMALLEST company error each
# PUBLISHED dimension can see? (atom D25, H27 Expert Hour #8, 2026-08-10)
#
# THE CLASS, ONE KEYING WIDER THAN D23's. `ORGAN_QUERY_GRID` asks whether a
# reading taken on a grid of the HARNESS's own making is quantised to that
# grid, and answers it for the two readings off the RECONCILIATION candidate
# grid. Every dimension owes that question, and the grid is not always made of
# dates: the AGEING dimension's grid is where this population's invoices SIT
# relative to the 30/60/90 bucket boundaries, and that placement is built
# entirely from harness constants -- `FIRST_DUE_DATE`, `PERIOD_SPACING_DAYS`,
# `N_PERIODS`, `AS_OF_BUFFER_DAYS`. Every truly-overdue invoice in the scenario
# is 30, 51 or 72 days overdue at `as_of`; nothing else exists. Keyed to the
# reconciliation grid, D23's register could not reach that -- the THIRD time a
# register of this instrument has been escaped by its own keying (D19 out of
# the detection scorers, D22 out of the rate-shaped dimensions, this out of the
# date-grid readings).
#
# So the keyset is DERIVED from `published_dimensions`, exactly as
# `HEADLINE_DIRECTION_COVERAGE`'s is, and the perturbation is a DECLARED
# COUNTERFACTUAL COMPANY (`organ_terms_drift_days`) rather than a test's
# monkeypatch (the D20 rule: a counterfactual a reader cannot find in the repo
# is not part of the design).
#
# THREE STATES, CHECKED SEPARATELY -- a register whose entries all land on one
# side is a blanket claim wearing a register's clothes (the Hour #6 lesson):
#   * ON PATH AND BLIND -- declares the drifts it cannot see, and OWES a
#     `debt_atom`;
#   * ON PATH AND SIGHTED -- no blindness at all, which is what keeps the
#     register from being an excuse;
#   * OFF PATH -- the drift has no causal route to this dimension's organ at
#     all. That is the exemption shape D21 was hidden by, so it is the one
#     state that must name ANOTHER probe and have it MEASURED to move the
#     dimension: an unexercised dimension is unfalsifiable, not exempt.
# ---------------------------------------------------------------------------

RESOLUTION_SEEDS = (7, 11, 23)

# ---------------------------------------------------------------------------
# THE GRID THE REGISTER DID NOT CHOOSE
# (atom D28_the_detection_gap_is_quantised_by_this_books_placement, Expert Hour #10)
# ---------------------------------------------------------------------------
# THE DEFECT THIS CONSTANT EXISTS TO STOP, and it is D23's class escaped into
# the register built to close a resolution hole. `check_dimension_drift_
# resolution` DERIVES ITS KEYSET from what `score_triad` publishes -- that
# keying was removed in D25 and a dimension nobody sweeps now RAISES. Its GRID
# was still built the other way round:
#
#     drifts = {0} | declared invisible | declared visible | declared collapses
#
# so the exactness rule the register exists to enforce ("a band that may only
# shrink is the decay this register exists to stop") was only ever applied AT
# THE POINTS THE BAND ALREADY NAMED. The register was asked exactly where it
# had already answered. A blindness nobody guessed at was unreachable, and two
# undeclared companies publishing ONE number could not be seen at all.
#
# MEASURED (Expert Hour #10, n=300, seeds 7/11/23, all-seed agreement): the
# sparse grid touched {-8,-1,0,+1,+12} and declared `detection` blind to {+1},
# sighted at {-1}, collapsing nowhere. On this grid the same dimension has
# SEVEN groups of companies publishing one bit-identical figure and BOTH TAILS
# ARE SATURATED -- every supplier holding terms 6 TO 21 DAYS SHORTER than the
# world publishes ONE number (sixteen companies, one figure, every seed), as
# does every supplier 17 to 21 days LONGER. Below -6 the detection gap cannot
# tell a supplier a week short on its terms from one three weeks short: the
# direction that flags a paying customer as in arrears and posts the dunning
# letter. The register read -8 as MOVED -- as resolution -- because -8 happened
# to be in the *ageing* band and nothing beside it ever was.
#
# THE FIX IS THE GRID'S PROVENANCE, not its width. It is derived from the
# BOOK's calendar -- and `dense_drift_grid` may never read the register
# (asserted against its AST). The declared drifts are still UNIONED IN so a
# declaration outside the grid is scored rather than silently skipped; they no
# longer DEFINE what gets asked.
#
# ---------------------------------------------------------------------------
# AND THE EXTENT WAS STILL A DECLARATION
# (the GRID-EXTENT FINDING, 2026-08-13)
# ---------------------------------------------------------------------------
# D28 derived this grid's DENSITY from the book -- one integer per day -- and
# left its WIDTH a harness constant, `DRIFT_GRID_SPAN_DAYS = PERIOD_SPACING_
# DAYS = 21`. So `_measure_collapse_runs`, which reads saturation off a run
# TOUCHING AN END OF THE GRID, was reading a property of where the sweep
# happened to stop. `detection` declared `saturates_above: 17` on the run
# `(17..21)` whose right end IS +21, and `detection_resolution_caveat`
# interpolated that number into a sentence stamped on every published detection
# figure: "the reading SATURATES ... above +17d ... Do not read a movement in
# this number as days of company error."
#
# MEASURED, and it is false: the same scorer reads +17 and +30 and +60 and +82
# apart (gap 0.02963 -> 0.04838 -> 0.13725 -> 0.16176 on seed 7), so the caveat
# told the reader a movement was unreadable across a 65-day region where it is
# readable -- worse than no caveat. The true edge is +82, all three seeds.
#
# THE WITNESS THAT THIS WAS ALWAYS AVAILABLE IN-REPO: `ORGAN_QUERY_GRID`'s
# `flagged_via_reconciliation` -- the SAME reading, off the SAME book, swept on
# the SAME detector line by the sibling knob -- has declared `saturates_below:
# -6, saturates_above: 82` since D31, because ITS grid (`book_recon_drift_grid`)
# derives both ends from the records. Two registers over one quantity in one
# module, agreeing on the edge only where the grid was allowed to reach it.
#
# So the extent is now the SAME derivation, and it is the same derivation
# because it is the same identity: the reconciliation knob moves the detector's
# fire date to `due + grace + k` directly, and the terms knob moves the
# company's BELIEVED due date by `k`, putting its fire date at `due + k +
# grace`. One line, moved by one integer, by either knob. A reading can
# therefore change only while that line lies between the earliest date the
# organ is asked (the invoice's own ISSUE date -- nothing exists to reconcile
# before it) and the last (`as_of`). Both ends are the BOOK's, and past either
# one every further company publishes one number BECAUSE THE BOOK HAS RUN OUT,
# which is a saturation a reader may rely on rather than one the sweep invented.
#
# There is no `DRIFT_GRID_SPAN_DAYS` any more, deliberately: it was the whole
# defect, and leaving it as an unused module constant leaves the next grid a
# declaration to reach for.


def dense_drift_grid(records: Sequence["PeriodRecord"], as_of: date,
                     grace_days: Optional[int] = None) -> Tuple[int, ...]:
    """Every integer company terms-drift at which this book's readings can
    change, one per day, from the earliest to the latest the organ is asked.

    DERIVED FROM THE BOOK IN BOTH DENSITY AND EXTENT, NEVER FROM THE REGISTER
    (atom D28 for the first, the 2026-08-13 grid-extent finding for the
    second; asserted against its own AST never to reach one). Delegates to
    `book_recon_drift_grid` because the two counterfactual knobs move the SAME
    detector line over the SAME dates: the
    reconciliation drift shifts the fire date to `due + grace + k`, the terms
    drift shifts the believed due date by `k` and so puts the fire date at
    `due + k + grace`. The range of drifts the book can answer about is one
    range, so it is derived in one place -- the D28 class rule (a rule that
    exists once cannot exist on one side of a split and not the other) applied
    to the grid that rule was measured on.
    """
    return book_recon_drift_grid(records, as_of, grace_days)


# THE SAME DEFECT, ON THE HALF D28 DID NOT REACH (atom D29, Expert Hour #11).
# D28 fixed the provenance of the TERMS grid and left its own lead standing:
# `measure_own_drift_resolution` still built the memory sweep from
# `own_invisible_drifts | own_visible_drifts`, so the belief saturation edge at
# -308 was an artefact of where D27 happened to sweep rather than a measured
# boundary. Seventh escape of a register's own keying, and this one was named
# in the previous Hour's leads -- a lead is not a control.
#
# The memory knob admits a grid that is not merely dense but COMPLETE. An event
# at age `a` is counted iff `a <= window`, so the counted set -- and therefore
# every reading -- can only change as the window crosses an event age. Between
# two adjacent event ages the reading is constant BY CONSTRUCTION, so scoring
# `{a, a-1 : a in ages}` plus the two extremes measures resolution exactly over
# the whole real line, not just over the swept points. That is strictly
# stronger than the terms grid's density argument, and it is cheaper: 62-66
# points per seed (measured: 65/66/62 on seeds 7/11/23, 70 once the three
# seeds' grids and the register's declarations are unioned) instead of an
# integer sweep from total amnesia to infinity. The count is a property of the
# BOOK, not a constant -- a book with more distinct failure ages scores more
# companies, which is the whole point of deriving it from the book.


def book_memory_grid(records: Sequence["PeriodRecord"], as_of: date,
                     window_days: Optional[int] = None) -> Tuple[int, ...]:
    """Every company MEMORY drift at which this book's reading can change.

    DERIVED FROM THE BOOK, NEVER FROM THE REGISTER (atom D29), and asserted
    against its own AST never to reach one. The drift is
    `organ_failure_window_drift_days`, i.e. `window - DD_FAILURE_WINDOW_DAYS`.

    Three parts, each non-arbitrary:

    * `a` and `a - 1` for every observed failure age `a` -- the window values
      either side of each event's boundary. These are the ONLY places the
      counted set changes, so the grid is complete rather than dense.
    * TOTAL AMNESIA (`window == 0`), the extreme of the parameter: without a
      second point below the newest event, the low tail holds one grid point
      and a collapsed run needs two, which is exactly why D27 measured
      `saturates_below = None` on a book that saturates below.
    * The NEVER-FORGETS WITNESS, `oldest - window + 1` -- the same argument at
      the TOP, and the half D29 did not reach (atom D27, BUILD pass 4). The
      grid's own top point is `oldest - window`, which IS the saturation drift:
      the point where the window first covers the whole book. A run needs two,
      so without a point above it this grid can only ever measure
      `saturates_above = None` on a book that provably saturates above -- D29's
      finding at the other edge, and one this grid INTRODUCES rather than
      inherits. At the shipped origin the register's own `+1`/`+500`
      declarations supplied that second point BY ACCIDENT, which is why the
      defect stayed invisible; at the organ's own default (D27's candidate
      origin) they do not, and the edge measures `None`.
      ONE point suffices, and that is provable rather than swept: an event at
      age `a` is counted iff `a <= window`, and no event is older than
      `oldest`, so every window at or above `oldest` counts the same set and
      the whole never-forgets family is bit-identical BY CONSTRUCTION.
      NOT `never_forgets_drift_days() + 1`, which is the same quantity CLAMPED
      at 0: that clamp is a statement about the SCORED company ("it already
      never forgets"), and taking the grid point from it would put the witness
      at `+1` -- far above the edge, and exactly the accident above, dressed as
      a derivation.
    * The SHIPPED company (`drift == 0`), the reading everything is compared
      against.
    """
    window = DD_FAILURE_WINDOW_DAYS if window_days is None else window_days
    ages = sorted({(as_of - r.due_date).days
                   for r in records if r.result == "failed"})
    grid = {0, -int(window)}
    for a in ages:
        grid.add(int(a) - window)
        grid.add(int(a) - 1 - window)
    if ages:
        grid.add(int(ages[-1]) - int(window) + 1)
    return tuple(sorted(grid))


# WHICH KNOB GETS WHICH BOOK-DERIVED GRID. A knob absent from this mapping
# RAISES rather than falling back to the register's declarations: the fallback
# IS the defect, and a silent one would put the next off-path entry straight
# back where D27's was (atom D29).
OWN_DRIFT_BOOK_GRIDS: Dict[str, Callable[..., Tuple[int, ...]]] = {
    "organ_failure_window_drift_days": book_memory_grid,
}


# ---------------------------------------------------------------------------
# THE SAME DEFECT, ON THE REGISTER THAT FOUND IT
# (atom D31_the_recon_grid_saturates_beyond_this_books_window, Expert Hour #13)
# ---------------------------------------------------------------------------
# D28 fixed the provenance of the TERMS grid; D29 fixed the MEMORY grid and put
# both through ONE shared rule, `_check_saturation_and_collapse`, "so a
# saturation rule can no longer exist on one side of `in_causal_path` and not
# the other". There are THREE counterfactual company knobs in this harness and
# the shared rule reached two. `ORGAN_QUERY_GRID` -- atom D23's register, the
# one that FOUND this class -- still built its sweep the original way:
#
#     drifts = {0, 1} | invisible | visible | collapsed pairs | distinct pairs
#
# so every claim it makes about what the reconciliation readings can resolve was
# checked at exactly the points it had already named, and it had no notion of a
# collapsed RUN, a saturation EDGE, or an UNDEFINED reading at all. Eighth
# escape of a register's own keying, and this time it is the origin register.
#
# MEASURED (Expert Hour #13, n=300, seeds 7/11/23, every seed identical) on the
# grid below:
#
#   * the DATE reading (`recon_lag_days`) saturates BELOW at -19 and publishes
#     NO READING at +87/+88, where the latency population is empty on two of
#     three seeds. `None != baseline`, so the old measurement counted an
#     instrument that had stopped reading as RESOLUTION -- the fail-open D28
#     closed for the other two registers, live here;
#   * the SET reading (`flagged_via_reconciliation`, which IS the published
#     `detection` gap) has SIXTEEN groups of companies publishing one
#     bit-identical figure on every seed, saturating below at -6 (fifteen
#     companies on the flag-everything 0.5) and above at +82. The register
#     declared TWO 2-point pairs out of that;
#   * and +7 -- declared VISIBLE, i.e. offered as this entry's evidence of
#     resolution -- sits inside the collapsed run (+6, +7). That is D29's own
#     rule ("resolution is being told apart from your NEIGHBOURS"), unenforced
#     one register over because this register never routed through it.
#
# THE FIX IS THE ROUTE, not another rule: the knob set is derived from source,
# every knob must name a BOOK-DERIVED grid and a checker, and that checker is
# AST-verified to CALL the shared rule. A fourth knob cannot arrive without one.
RECON_DRIFT_KNOB = "organ_reconciliation_drift_days"


def book_recon_drift_grid(records: Sequence["PeriodRecord"], as_of: date,
                          grace_days: Optional[int] = None) -> Tuple[int, ...]:
    """Every reconciliation-detector drift at which this book's readings can
    change.

    DERIVED FROM THE BOOK, NEVER FROM THE REGISTER (atom D31), and asserted
    against its own AST never to reach one. The drift is
    `organ_reconciliation_drift_days`: the company's detector fires at
    `due + grace + k` instead of `due + grace`.

    COMPLETE, not merely dense, and the argument is `organ_query_dates`'s: the
    organ is asked on a DAILY grid from the invoice's own ISSUE date to
    `as_of`, so a detector wanting to fire before the issue date is read AT the
    issue date (constant below `issue - due - grace`) and one wanting to fire
    after `as_of` is not read at all (constant above `as_of - due - grace`).
    One integer per day between those two crossings -- plus one step outside
    each -- therefore measures resolution over the whole real line. Both ends
    are the BOOK's: the earliest issue relative to its due date, and the oldest
    invoice's distance to `as_of`.
    """
    grace = (DEFAULT_RECONCILIATION_GRACE_DAYS if grace_days is None
             else int(grace_days))
    if not records:
        return (0,)
    lo = min((r.issue_date - r.due_date).days for r in records) - grace - 1
    hi = max((as_of - r.due_date).days for r in records) - grace + 1
    return tuple(range(int(lo), int(hi) + 1))


def predict_recon_floor_from_constants(
    *,
    terms_days: Optional[int] = None,
    grace_days: Optional[int] = None,
) -> int:
    """The drift at which the DATE reading stops resolving the company, from
    the CONSTANTS alone (atom D31) -- reads no book, no draw and no seed.

    THE CENSUS ANSWER D30 POINTED AT AND DID NOT GIVE. `SCENARIO_CONSTANT_CENSUS`
    censuses `PAYMENT_TERMS_DAYS` as `bounds_resolution: False` -- true of the
    invoice-AGE band it measures -- and discharges it with "it bounds the
    DETECTION-LATENCY dimension instead (D23/D24) ... and is registered there".
    It was not registered there: `ORGAN_QUERY_GRID` named no constant at all,
    and the other half of this edge (`DEFAULT_RECONCILIATION_GRACE_DAYS`) is not
    even in the census's subject, which is derived from `build_scenario`'s AST
    while the grace window enters at `score_triad`. A constant discharged onto a
    register that never received it is unowned twice over.

    The identity, straight off `organ_query_dates` and `build_scenario`: the
    organ can first be asked on the invoice's ISSUE date, which is
    `PAYMENT_TERMS_DAYS` before its due date, and the shipped detector fires at
    `due + grace`, so a detector drifted by `-(terms + grace)` days or more is
    read at the floor and every faster company publishes one number.
    """
    terms = PAYMENT_TERMS_DAYS if terms_days is None else int(terms_days)
    grace = (DEFAULT_RECONCILIATION_GRACE_DAYS if grace_days is None
             else int(grace_days))
    return -(terms + grace)


# WHICH COUNTERFACTUAL KNOB IS SWEPT ON WHICH GRID, AND WHOSE CHECKER PUTS ITS
# READINGS THROUGH THE SHARED SATURATION RULE (atom D31). The keyset is DERIVED
# (`counterfactual_knobs`), so a knob added to the harness and left out of this
# route RAISES; and `check_counterfactual_knob_route` reads each named
# checker's AST, because naming a checker is not calling one -- Hour #11's "a
# lead is not a control", in the shape this route could otherwise take.
COUNTERFACTUAL_KNOB_ROUTE: Dict[str, Dict[str, object]] = {
    "organ_reconciliation_drift_days": {
        "grid": "book_recon_drift_grid",
        "checker": "check_organ_query_grid_saturation",
        "register": "ORGAN_QUERY_GRID",
        "why": (
            "The company's reconciliation detector. Swept from D23 and NEVER "
            "on a book-derived grid until D31 -- the register that found this "
            "class was the last to be put through it."
        ),
    },
    "organ_terms_drift_days": {
        "grid": "dense_drift_grid",
        "checker": "check_dimension_drift_resolution",
        "register": "DIMENSION_DRIFT_RESOLUTION",
        "why": "The company's payment terms, on-path for ageing and detection (D28).",
    },
    "organ_failure_window_drift_days": {
        "grid": "book_memory_grid",
        "checker": "check_own_drift_resolution",
        "register": "DIMENSION_DRIFT_RESOLUTION",
        "why": "The company's memory of observed failures, off-path (D29).",
    },
}


def counterfactual_knobs() -> Tuple[str, ...]:
    """THE ROUTE'S SUBJECT, DERIVED FROM SOURCE (atom D31): every counterfactual
    COMPANY knob this harness can build, off the signatures of `score_triad`
    and `build_scenario` rather than a hand-typed list.

    A hand-typed list is the defect the route exists to stop -- the knob nobody
    thought of is exactly the one whose sweep is still the register's own
    claims.
    """
    module_src = inspect.getsource(sys.modules[__name__])
    tree = ast.parse(module_src)
    out: set = set()
    for fn in ("score_triad", "build_scenario"):
        node = next(n for n in tree.body
                    if isinstance(n, ast.FunctionDef) and n.name == fn)
        args = node.args
        for a in list(args.args) + list(args.kwonlyargs):
            if a.arg.endswith("_drift_days"):
                out.add(a.arg)
    return tuple(sorted(out))


def check_counterfactual_knob_route() -> List[str]:
    """Put the ROUTE on trial (atom D31). Returns violations; empty = every
    counterfactual knob in this harness is swept on a grid it did not choose and
    its readings reach the ONE shared saturation rule.

      * a knob with no route entry RAISES rather than returning a violation --
        the fallback IS the defect (the D29 rule, one level up);
      * a route naming a grid function that can reach a register is the D28/D29
        defect arriving by declaration;
      * a route naming a checker that does not CALL
        `_check_saturation_and_collapse` is the pre-D31 state of this very
        register: a rule that exists for two of three sweeps.
    """
    module = sys.modules[__name__]
    violations: List[str] = []
    knobs = counterfactual_knobs()
    missing = [k for k in knobs if k not in COUNTERFACTUAL_KNOB_ROUTE]
    if missing:
        raise AssertionError(
            f"counterfactual knob(s) {missing} have no entry in "
            "COUNTERFACTUAL_KNOB_ROUTE -- a knob swept on the register's own "
            "declarations is the atom D28/D29/D31 defect, so this raises "
            "rather than measuring a band exactly where the band answered"
        )
    for knob, row in sorted(COUNTERFACTUAL_KNOB_ROUTE.items()):
        if knob not in knobs:
            violations.append(
                f"{knob}: routed but is not a counterfactual knob of "
                "`score_triad` or `build_scenario` -- a route entry outliving "
                "its knob misleads worse than none"
            )
            continue
        grid_fn = getattr(module, str(row["grid"]), None)
        checker = getattr(module, str(row["checker"]), None)
        if grid_fn is None or checker is None:
            violations.append(
                f"{knob}: names grid `{row['grid']}` / checker "
                f"`{row['checker']}` and this module has no such function"
            )
            continue
        reached = sorted(_names_in(grid_fn) & _register_names())
        if reached:
            violations.append(
                f"{knob}: its grid `{row['grid']}` reads {reached} -- a grid "
                "derived from the register can only ask it what it already "
                "answered"
            )
        if not _reaches(checker, "_check_saturation_and_collapse"):
            violations.append(
                f"{knob}: its checker `{row['checker']}` never calls "
                "`_check_saturation_and_collapse` -- naming the shared rule is "
                "not running it, and a saturation rule that exists for two of "
                "three sweeps is how `ORGAN_QUERY_GRID` kept sixteen collapses "
                "(atom D31)"
            )
    return violations


def _names_in(fn: Callable) -> set:
    """Every NAME and attribute reachable in a function's own source, minus its
    docstring -- the AST test D28 earned, factored so the route can run it on
    functions it was handed rather than on ones a test hard-coded."""
    tree = ast.parse(textwrap.dedent(inspect.getsource(fn)))
    body = tree.body[0]
    if ast.get_docstring(body):
        body.body.pop(0)
    return ({n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
            | {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)})


def _reaches(fn: Callable, target: str, depth: int = 4) -> bool:
    """Whether `fn` reaches `target` through this module's own helpers.

    TRANSITIVE ON PURPOSE (atom D31). The two older checkers reach the shared
    saturation rule through `_check_on_path_entry` / `_check_own_band`, so a
    one-level name check would have called them defective and taught the next
    reader to weaken the rule rather than route through it. What must not pass
    is a checker that reaches it through NOTHING.
    """
    module = sys.modules[__name__]
    seen: set = set()
    frontier = [fn]
    for _ in range(depth):
        names: set = set()
        for f in frontier:
            names |= _names_in(f)
        if target in names:
            return True
        frontier = []
        for n in sorted(names - seen):
            seen.add(n)
            nxt = getattr(module, n, None)
            if callable(nxt) and getattr(nxt, "__module__", None) == __name__:
                frontier.append(nxt)
        if not frontier:
            break
    return False


def _register_names() -> set:
    """The module's own resolution REGISTERS, by name, derived rather than
    typed -- a new register must not be able to hide from the grid check by
    being new."""
    return {r["register"] for r in COUNTERFACTUAL_KNOB_ROUTE.values()} | {
        "ORGAN_QUERY_GRID", "DIMENSION_DRIFT_RESOLUTION"}


# WHICH CONSTANT REACHES THE FLOOR PREDICTOR THROUGH WHICH KEYWORD -- the
# `_SPAN_PREDICTOR_KNOBS` shape one band over (atom D30/D31). The census
# answers "does this constant bound the reading" by MOVING it, never by reading
# a declaration, and a constant with no knob here cannot be declared to own the
# edge.
_RECON_FLOOR_KNOBS: Dict[str, str] = {
    "PAYMENT_TERMS_DAYS": "terms_days",
    "DEFAULT_RECONCILIATION_GRACE_DAYS": "grace_days",
}


def _predict_declared_edge(constants: Tuple[str, ...]) -> Dict[str, object]:
    """The lower edge predicted from the constants THE ENTRY NAMES, plus the
    one-day perturbation of each (atom D31).

    Returns `predicted_saturates_below` (None where a named constant reaches no
    knob of the predictor, or where a knob is unnamed -- an edge attributed to
    a SUBSET of the constants that set it is the D30 defect), and
    `edge_constants_move` -- which of the named constants actually move the
    prediction. Both are measurements; neither reads the register.
    """
    if not constants:
        return {"predicted_saturates_below": None, "edge_constants_move": {}}
    unknown = [c for c in constants if c not in _RECON_FLOOR_KNOBS]
    missing = [c for c in _RECON_FLOOR_KNOBS if c not in constants]
    if unknown or missing:
        return {
            "predicted_saturates_below": None,
            "edge_constants_move": {},
            "edge_constants_unknown": tuple(unknown),
            "edge_constants_missing": tuple(missing),
        }
    base = predict_recon_floor_from_constants()
    moves = {
        c: predict_recon_floor_from_constants(
            **{_RECON_FLOOR_KNOBS[c]: _current_floor_constant(c) + 1}) != base
        for c in constants
    }
    return {"predicted_saturates_below": base, "edge_constants_move": moves}


def _current_floor_constant(name: str) -> int:
    """The shipped value of a floor constant, read off the module rather than
    re-typed beside the perturbation."""
    return int(globals()[name])


_RECON_RESOLUTION_SCORES: Dict[tuple, tuple] = {}


def measure_organ_query_grid_saturation(
    *,
    n_customers: int = 300,
    seeds: Sequence[int] = RESOLUTION_SEEDS,
    register: Optional[Dict[str, Dict[str, object]]] = None,
    runner: Optional[Callable[[int, int], tuple]] = None,
) -> Dict[str, Dict[str, object]]:
    """SWEEP THE RECONCILIATION KNOB ON THE BOOK'S GRID (atom D31) and produce
    the same row shape `_check_saturation_and_collapse` reads for the other two
    knobs: collapsed runs, both saturation edges, and the undefined readings.

    Returns {reading: {...}} for every `ORGAN_QUERY_GRID` entry.

    COST, MEASURED RATHER THAN WAVED AT (the D23 precedent). The grid is 109
    integers on this scenario (-20..+88) against the 8 points the register's own
    declarations produced, so this is 109 x 3 scorings of a 300-account book:
    ~100s wall-clock, cached per (n, seed, drift) for the process. It buys the
    only measurement that can find a collapse nobody declared, which is the
    whole of atom D31 -- and the sixteen it found on its first run are the
    number to weigh a shorter grid against.
    """
    register = ORGAN_QUERY_GRID if register is None else register
    route = COUNTERFACTUAL_KNOB_ROUTE.get(RECON_DRIFT_KNOB)
    if route is None:
        raise AssertionError(
            f"`{RECON_DRIFT_KNOB}` has no entry in COUNTERFACTUAL_KNOB_ROUTE "
            "-- falling back to the register's own declarations is the atom "
            "D31 defect itself, so this raises"
        )
    grid_fn = globals()[str(route["grid"])]
    if runner is None:
        def runner(seed: int, k: int) -> tuple:
            key = (n_customers, seed, k)
            if key not in _RECON_RESOLUTION_SCORES:
                recs, cons, _ledger, as_of = build_scenario(
                    n_customers, seed=seed)
                _RECON_RESOLUTION_SCORES[key] = (
                    recs,
                    score_triad(recs, cons, as_of,
                                organ_reconciliation_drift_days=k),
                    as_of,
                )
            return _RECON_RESOLUTION_SCORES[key]

    # THE UNDRIFTED BOOK FIRST: the grid is a property of the book it will be
    # swept over, and nothing else knows where the issue dates are.
    base_scored = {(s, 0): runner(s, 0) for s in seeds}
    grid: set = set()
    for s in seeds:
        grid |= set(grid_fn(base_scored[(s, 0)][0], base_scored[(s, 0)][2]))
    # The DECLARATIONS are still unioned in -- a declaration outside the grid
    # must be scored rather than skipped into a free pass (atom D28's rule).
    for entry in register.values():
        for k in (tuple(entry.get("invisible_drifts") or ())
                  + tuple(entry.get("visible_drifts") or ())):
            grid.add(int(k))
        for pair in (tuple(entry.get("collapsed_pairs") or ())
                     + tuple(entry.get("distinct_pairs") or ())):
            grid.update(int(k) for k in pair)
    # `collapsed_runs` and `undefined_drifts` are deliberately NOT unioned in:
    # they are what this sweep is FOR, and a grid that adopted them would put
    # the answer back into the question -- the register choosing where it gets
    # asked, one field later. Both siblings union only the older declarations
    # for the same reason. A run outside the book's grid therefore fails as
    # unconfirmable rather than passing on a point it supplied itself.
    grid.add(0)
    drifts = sorted(grid)
    scored = dict(base_scored)
    scored.update({(s, k): runner(s, k)
                   for s in seeds for k in drifts if k != 0})

    def _read(entry: Dict[str, object], result: Dict[str, object]) -> object:
        dim = result[str(entry["feeds"])]
        key = entry["headline_key"]
        return dim.gap if key is None else dim.components[str(key)]

    out: Dict[str, Dict[str, object]] = {}
    for name in sorted(register):
        entry = register[name]
        by_seed: Dict[int, Dict[str, object]] = {}
        for s in seeds:
            base = _read(entry, scored[(s, 0)][1])
            by_drift = {k: _read(entry, scored[(s, k)][1])
                        for k in drifts if k != 0}
            by_seed[s] = {"baseline": base, "by_drift": by_drift}
        runs = _measure_collapse_runs(by_seed, drifts, seeds)
        wit_key = entry.get("undefined_witness_key")
        witness: Dict[int, tuple] = {}
        if wit_key:
            dim_name, comp = str(wit_key[0]), str(wit_key[1])
            # (is_the_reading_absent, the population it was read over) per seed:
            # the pair is the witness, because an absent reading over a
            # NON-empty population is an instrument that stopped for some other
            # reason -- which is the thing worth failing on.
            witness = {
                k: tuple(
                    (_is_undefined_reading(
                        by_seed[s]["by_drift"][k] if k != 0
                        else by_seed[s]["baseline"]),
                     scored[(s, k)][1][dim_name].components.get(comp))
                    for s in seeds)
                for k in runs["undefined_readings"]
            }
        out[name] = {
            "knob": RECON_DRIFT_KNOB,
            "seeds": tuple(seeds),
            "drifts": tuple(drifts),
            "by_seed": by_seed,
            "baseline": by_seed[seeds[0]]["baseline"],
            "undefined_witness": witness,
            # THE CONSTANT-SIDE SECOND OPINION on the edge this book's calendar
            # sets, built from the constants the ENTRY names -- never from a
            # fixed call, which would make `edge_constants` a label rather than
            # a claim (a declaration that cannot be wrong is not a control).
            # The prediction is None where a named constant reaches no knob of
            # the predictor, and the perturbation below answers "does this
            # constant move the edge" by MOVING IT (the D30 census shape).
            **_predict_declared_edge(tuple(entry.get("edge_constants") or ())),
            **runs,
        }
    return out


def check_organ_query_grid_saturation(
    measured: Dict[str, Dict[str, object]],
    register: Optional[Dict[str, Dict[str, object]]] = None,
) -> List[str]:
    """Put the reconciliation register's COLLAPSE and SATURATION declarations on
    trial against the book-derived sweep (atom D31).

    The body is the SHARED rule -- the same `_check_saturation_and_collapse`
    both other knobs run -- plus the one thing only this edge can carry: a
    saturation edge whose owning CONSTANTS are declared must be reproduced by
    `predict_recon_floor_from_constants`, which reads the constants and never
    the sweep. An edge nobody can predict from outside the measurement is a
    debt; this one is arithmetic, and saying so is what makes it a bound.
    """
    register = ORGAN_QUERY_GRID if register is None else register
    violations: List[str] = []
    for name in sorted(measured):
        row, entry = measured[name], register[name]
        violations.extend(
            _check_saturation_and_collapse(name, row, entry, ""))
        consts = tuple(entry.get("edge_constants") or ())
        if not consts:
            continue
        # PREDICTED FROM THE CHECKED ENTRY'S OWN CONSTANTS, not from the row:
        # the measurement carries the shipped register's prediction, so reading
        # it here would make `edge_constants` unfalsifiable -- a declaration
        # that cannot be wrong is not a control (R15, caught on this Hour's
        # own first draft).
        pred = _predict_declared_edge(consts)
        unknown = tuple(pred.get("edge_constants_unknown") or ())
        missing = tuple(pred.get("edge_constants_missing") or ())
        if unknown:
            violations.append(
                f"{name}: declares its lower edge owned by {list(unknown)}, "
                "which reach no knob of `predict_recon_floor_from_constants` "
                "-- an attribution nobody can perturb is a label, not a claim"
            )
        if missing:
            violations.append(
                f"{name}: names some of the constants that set its lower edge "
                f"and not {list(missing)} -- an edge attributed to a SUBSET of "
                "its owners reads as though the rest were inert (the D30 class)"
            )
        inert = sorted(c for c, moved in
                       (pred.get("edge_constants_move") or {}).items()
                       if not moved)
        if inert:
            violations.append(
                f"{name}: declares {inert} to own its lower edge and moving "
                "them one day moves the prediction by nothing -- a constant "
                "that cannot move the edge does not set it"
            )
        predicted = pred.get("predicted_saturates_below")
        measured_edge = row.get("saturates_below")
        if predicted != measured_edge:
            violations.append(
                f"{name}: declares its lower edge owned by {list(consts)} and "
                f"the constants predict {predicted!r} while the sweep measured "
                f"{measured_edge!r} -- an attribution to a harness constant is "
                "worth having only while the arithmetic reproduces the reading"
            )
    return violations


def measure_recon_band_population_axis(
    *,
    n_customers: Optional[Sequence[int]] = None,
    seeds: Optional[Sequence[int]] = None,
    builder: Optional[Callable[[int, int], tuple]] = None,
) -> Dict[str, object]:
    """SWEEP THE SATURATION BAND ACROSS THE POPULATION AXIS (atom D28), the axis
    `measure_organ_query_grid_saturation` cannot reach because it takes one
    `n_customers` and defaults it to the draw size the declaration was authored
    at.

    THE R15 PATTERN THIS EXISTS FOR is not tautology and not fail-open. The
    sibling control genuinely measures and would genuinely fire if the
    declaration were wrong AT n=300 -- its defect is that a HARNESS CONVENIENCE
    chose its subject, so the only population it can fail on is the one that
    produced the declaration. Widening the grid (D31) and densifying it (D28)
    both moved the GRID and neither moved the BOOK.

    Predictor-only: no `score_triad` call anywhere, so the 25 books cost ~3s
    against the ~100s the sibling spends on one. That is the whole reason this
    axis is now askable at all -- it was not affordable as a re-scoring.

    Returns per (n, seed) the band `predict_recon_saturation_band` derives,
    plus the two axis summaries `check_recon_band_population_axis` puts the
    register's `draw_size_axis` declaration on trial against."""
    entry = ORGAN_QUERY_GRID["flagged_via_reconciliation"]
    axis = entry["draw_size_axis"]
    ns = tuple(axis["n_customers"]) if n_customers is None else tuple(n_customers)
    ss = tuple(axis["seeds"]) if seeds is None else tuple(seeds)
    build = builder if builder is not None else (
        lambda n, s: build_scenario(n, seed=s))
    by_book: Dict[tuple, Dict[str, object]] = {}
    for n in ns:
        for s in ss:
            records, consumer, _ledger_book, as_of = build(n, s)
            by_book[(n, s)] = predict_recon_saturation_band(
                records, consumer, as_of)
    uppers = [b["saturates_above"] for b in by_book.values()]
    lowers = [b["saturates_below"] for b in by_book.values()]
    present = [u for u in uppers if u is not None]
    return {
        "n_customers": ns,
        "seeds": ss,
        "by_book": by_book,
        "n_books": len(by_book),
        "lower_edges": tuple(sorted(set(lowers))),
        "upper_edges": tuple(sorted(set(present))),
        "upper_edge_range": ((min(present), max(present)) if present else None),
        # PER-SEED SPREAD ALONG THE POPULATION AXIS ALONE. This is the figure
        # that makes the finding: the same seed, the same book shape, only the
        # draw size moving. A spread of 0 on every seed would mean the upper
        # edge really were a property of the instrument.
        "upper_spread_by_seed": {
            s: (max(v) - min(v) if (v := [by_book[(n, s)]["saturates_above"]
                                          for n in ns
                                          if by_book[(n, s)]["saturates_above"]
                                          is not None]) else None)
            for s in ss
        },
    }


def check_recon_band_population_axis(
    measured: Dict[str, object],
    register: Optional[Dict[str, Dict[str, object]]] = None,
) -> List[str]:
    """Put the DRAW-SIZE declaration on trial, both ways (R15).

    Four violations, and each one names a way this class comes back:

      * the LOWER edge is declared a bound with a closed form, so it must be
        that closed form on EVERY book swept -- the null control. If it moved
        with the draw size too, this measurement would be reading draw noise
        rather than a scope error, and the finding it came from would be wrong.
      * the UPPER edge must actually MOVE along this axis. A declaration that
        the edge is draw-dependent is as much a claim as one that it is not,
        and if the spread collapsed to zero the register should go back to
        declaring a bare number.
      * the declared `upper_edge_range` must contain what the sweep measured --
        the same rule every other declaration in this register lives under.
      * `saturates_above` must carry its SCOPE, and that scope must be a draw
        size this sweep actually visited. An unscoped literal here is the
        shipped defect returning."""
    register = ORGAN_QUERY_GRID if register is None else register
    entry = register["flagged_via_reconciliation"]
    axis = entry.get("draw_size_axis") or {}
    violations: List[str] = []

    declared_lo = axis.get("lower_edge_invariant")
    off = sorted(v for v in measured["lower_edges"] if v != declared_lo)
    if off:
        violations.append(
            f"flagged_via_reconciliation: declares its lower edge the "
            f"invariant {declared_lo!r} and the population sweep read {off} as "
            "well -- an edge that moves with the draw size is not a bound, and "
            "the upper edge's scope finding rests on this one holding"
        )
    spread = {s: v for s, v in measured["upper_spread_by_seed"].items() if v}
    if not spread:
        violations.append(
            "flagged_via_reconciliation: declares its upper edge draw-size "
            "dependent and no seed's edge moved across "
            f"{list(measured['n_customers'])} -- a scoped declaration whose "
            "scope turns out not to matter should go back to a bare number"
        )
    declared_range = tuple(axis.get("upper_edge_range") or ())
    seen = measured["upper_edge_range"]
    if declared_range and seen and (seen[0] < declared_range[0]
                                    or seen[1] > declared_range[1]):
        violations.append(
            f"flagged_via_reconciliation: declares its upper edge inside "
            f"{list(declared_range)} across this axis and the sweep read "
            f"{list(seen)}"
        )
    scope = entry.get("saturates_above_scope") or {}
    if entry.get("saturates_above") is not None and not scope:
        violations.append(
            "flagged_via_reconciliation: declares `saturates_above` and no "
            "scope -- the draw size it was measured at IS part of the claim "
            "(this is the shipped defect: the pair rode every book the scorer "
            "was run over, including one publishing seven figures inside it)"
        )
    elif scope and scope.get("n_customers") not in measured["n_customers"]:
        violations.append(
            f"flagged_via_reconciliation: scopes its upper edge to "
            f"n={scope.get('n_customers')}, which this axis never visits -- a "
            "scope nobody measures at is a label, not a claim"
        )
    return violations


def measure_recon_collapsed_runs_stress_axis(
    *,
    tiers: Optional[Sequence[str]] = None,
    n_customers: Optional[int] = None,
    seeds: Optional[Sequence[int]] = None,
    builder: Optional[Callable[[int, int, Optional[str]], tuple]] = None,
) -> Dict[str, object]:
    """SWEEP THE INTERIOR ACROSS THE STRESS MIX (atom D28, 2026-08-18), the axis
    neither sibling control can reach.

    `measure_organ_query_grid_saturation` sweeps the GRID and takes one
    population; `measure_recon_band_population_axis` sweeps the DRAW SIZE and
    takes `build_scenario`'s stress mix. `collapsed_runs` is invariant along the
    second and false along a third nobody had built -- which is the R15 shape
    here: not tautology, not fail-open, a HARNESS CONVENIENCE choosing the
    subject, one field over from where the same shape was caught that morning.

    SEED SEMANTICS ARE THE REGISTER'S, not one book's. A declared run is a group
    reading bit-identical on EVERY seed, so the exits are UNIONED across seeds
    before the runs are derived: a case exiting at `k+1` on any seed splits the
    run there. That makes this measurement and the declaration the same kind of
    object, which is the only way one can fail against the other.

    Predictor-only -- no `score_triad` call anywhere, so the whole axis costs
    what one drift of the sibling sweep costs.
    """
    entry = ORGAN_QUERY_GRID["flagged_via_reconciliation"]
    axis = entry["stress_mix_axis"]
    ts = tuple(axis["tiers"]) if tiers is None else tuple(tiers)
    n = int(axis["n_customers"]) if n_customers is None else int(n_customers)
    ss = tuple(axis["seeds"]) if seeds is None else tuple(seeds)
    null_tier = str(axis["null_control_tier"])
    build = builder if builder is not None else (
        lambda nn, s, tier: build_scenario(
            nn, seed=s,
            force_income_stress=(None if tier == null_tier else tier)))

    declared = tuple(tuple(r) for r in entry["collapsed_runs"])
    lo_w, hi_w = tuple(entry["collapsed_runs_scope"]["window"])
    in_window = tuple(r for r in declared
                      if all(lo_w <= k <= hi_w for k in r))
    # THE COMPARISON IS OVER BOUNDARIES, NOT OVER RUN TUPLES, and the register's
    # own first run is why. `_RECON_SET_COLLAPSED_RUNS[0]` is
    # `(-30, -20, -19, ... -6)` -- NON-CONTIGUOUS, because `-30` is a declared
    # `collapsed_pairs` member unioned into the sweep's grid from outside the
    # book's own range. A tuple-equality test calls that run undeclared on every
    # tier including the null control, which is a red null control for a reason
    # that has nothing to do with the stress mix.
    #
    # A run list read as an EXHAUSTIVE claim (which is the rule
    # `_check_saturation_and_collapse` holds it to) says exactly which
    # boundaries are non-exits: `k` is a non-exit iff `k` and `k-1` sit in one
    # declared run. Everything else in the window the register is claiming IS an
    # exit. So the two structures are compared as sets of boundaries, and the
    # disagreement splits cleanly into the two directions.
    boundaries = tuple(range(lo_w + 1, hi_w + 1))
    declared_non_exits = {k for r in declared for k in r[1:] if k - 1 in r}
    declared_non_exits &= set(boundaries)

    by_tier: Dict[str, Dict[str, object]] = {}
    for tier in ts:
        exits: set = set()
        grid: set = set()
        for s in ss:
            records, consumer, _ledger_book, as_of = build(n, s, tier)
            thresholds = predict_recon_exit_thresholds(records, consumer, as_of)
            scored = ((set(never_flaggable_band(
                records, DEFAULT_RECONCILIATION_GRACE_DAYS))
                | {(r.customer_id, r.period_index)
                   for r in records if r.result == "failed"})
                & set(thresholds))
            dd = observed_dd_flagged_set(records, consumer, as_of)
            exits |= {thresholds[c] for c in scored if c not in dd}
            grid |= set(book_recon_drift_grid(records, as_of))
        runs = collapsed_runs_from_thresholds(sorted(grid), exits)
        # EXACTNESS BOTH WAYS, which is the rule `_check_saturation_and_collapse`
        # already holds these runs to, and the reason this is two figures and
        # not one:
        #
        #   * SPLIT -- a declared run read APART here, iff some case exits at
        #     one of its own interior boundaries. Derived from the exits
        #     directly, so the answer never depends on where this sweep's grid
        #     stops.
        #   * JOIN -- a run here that the register does not declare. This is
        #     the direction the finding's own headline is in: `(0, 1)` is
        #     declared as a MAXIMAL collapse of two companies, and on a book
        #     with a hole in `days_late` the baseline sits in a run 7 days
        #     wide. A split predicate alone reads that as agreement, because
        #     the declared pair is still inside one run -- so a predicate that
        #     only splits would have passed on the very book that produced the
        #     finding. Both directions or neither.
        split_at = tuple(sorted(declared_non_exits & exits))
        joined_at = tuple(sorted(
            k for k in boundaries
            if k not in declared_non_exits and k not in exits))
        apart = tuple(r for r in in_window
                      if any(k in exits for k in r[1:]))
        by_tier[tier] = {
            "collapsed_runs": runs,
            "n_collapsed_runs": len(runs),
            "run_at_origin": next((r for r in runs if 0 in r), None),
            # The declared runs this tier reads APART, and where.
            "declared_read_apart": apart,
            "n_declared_read_apart": len(apart),
            "split_boundaries": split_at,
            # The boundaries the register claims resolve two companies and this
            # tier collapses -- the JOIN direction, the finding's own headline.
            "joined_boundaries": joined_at,
            "n_joined_boundaries": len(joined_at),
            "reproduces_declaration_in_window": not split_at and not joined_at,
        }
    return {
        "tiers": ts,
        "n_customers": n,
        "seeds": ss,
        "null_control_tier": null_tier,
        "by_tier": by_tier,
        "declared_in_window": in_window,
        "n_declared_in_window": len(in_window),
        "window": (lo_w, hi_w),
        "disagreeing_tiers": tuple(
            t for t in ts
            if not by_tier[t]["reproduces_declaration_in_window"]),
    }


def check_recon_collapsed_runs_stress_axis(
    measured: Dict[str, object],
    register: Optional[Dict[str, Dict[str, object]]] = None,
) -> List[str]:
    """Put the INTERIOR declaration on trial, both ways (R15).

    Five violations, each naming a way this class comes back:

      * the literal must carry a SCOPE at all. Its two siblings in the same
        dict got one on 2026-08-18 and it did not, which is the shipped defect.
      * the NULL CONTROL must stay green: on `build_scenario`'s own stress mix
        the declaration must reproduce. If the run at the origin moved on the
        mix book too, this axis would be reading draw noise rather than a scope
        error and the finding it came from would be wrong.
      * some tier must actually DISAGREE. A declaration that the runs are
        mix-dependent is as much a claim as one that they are not; if every
        tier reproduced, the register should go back to declaring them
        unscoped.
      * the declared disagreeing set must be EXACT, both ways -- a tier
        declared to disagree that reproduces is a debt outliving its debt, and
        one that disagrees undeclared is a blindness. Same rule the runs
        themselves are held to.
      * the scope's own COUNTS must survive re-measurement. `6 of 7` is a
        measurement, and a measurement nobody re-derives decays into a claim
        (the D22/D25 rule that put the caveat here in the first place).
    """
    register = ORGAN_QUERY_GRID if register is None else register
    entry = register["flagged_via_reconciliation"]
    out: List[str] = []
    scope = entry.get("collapsed_runs_scope")
    if not scope:
        out.append(
            "flagged_via_reconciliation: declares `collapsed_runs` and no "
            "scope -- the stress mix it was measured on IS part of the claim "
            "(this is the shipped defect: the runs rode every book the scorer "
            "was run over, including one this module builds where 6 of the 7 "
            "declared runs in the window are read apart)"
        )
        return out

    by_tier = measured["by_tier"]
    null_tier = str(measured["null_control_tier"])
    null_row = by_tier.get(null_tier)
    if null_row is None:
        out.append(
            f"flagged_via_reconciliation: the null control tier `{null_tier}` "
            "was never measured -- an axis without its null control cannot "
            "tell a scope error from draw noise"
        )
    elif not null_row["reproduces_declaration_in_window"]:
        out.append(
            f"flagged_via_reconciliation: THE NULL CONTROL IS RED -- on "
            f"`{null_tier}`, the population the declaration was authored on, "
            f"{null_row['n_declared_read_apart']} declared run(s) are read "
            f"apart and {null_row['n_joined_boundaries']} boundary(ies) it "
            "says resolve two companies are collapsed. Either the declaration "
            "is wrong on its own book or this axis is measuring noise; both "
            "make the stress-mix finding unreadable until diagnosed"
        )
    if null_row is not None:
        dec_origin = (entry.get("stress_mix_axis") or {}).get(
            "run_at_origin_on_mix")
        got_origin = null_row["run_at_origin"]
        if (dec_origin is not None
                and tuple(dec_origin) != tuple(got_origin or ())):
            out.append(
                f"flagged_via_reconciliation: declares the baseline company "
                f"sits in run {tuple(dec_origin)} on `{null_tier}` and this "
                f"sweep measures {got_origin} -- the run a reader moving the "
                "published figure by a day is STANDING IN, re-derived and "
                "disagreeing"
            )

    disagreeing = tuple(measured["disagreeing_tiers"])
    if not disagreeing:
        out.append(
            "flagged_via_reconciliation: `collapsed_runs` scoped to a stress "
            "mix, and no tier on this axis disagrees with it -- a scope nobody "
            "can fail on is a label, not a claim; drop the scope or widen the "
            "axis"
        )
    axis = entry.get("stress_mix_axis") or {}
    dec_dis = tuple(axis.get("tiers_disagreeing_with_the_declaration") or ())
    if set(dec_dis) - set(disagreeing):
        out.append(
            f"flagged_via_reconciliation: declares tier(s) "
            f"{sorted(set(dec_dis) - set(disagreeing))} disagree with "
            "`collapsed_runs` and this sweep reads them as REPRODUCING it -- a "
            "debt entry outliving its debt"
        )
    if set(disagreeing) - set(dec_dis):
        out.append(
            f"flagged_via_reconciliation: tier(s) "
            f"{sorted(set(disagreeing) - set(dec_dis))} are read apart from "
            "`collapsed_runs` and the register does not name them -- an "
            "undeclared disagreement is the blindness this axis exists to find"
        )

    if int(scope.get("declared_in_window") or 0) != int(
            measured["n_declared_in_window"]):
        out.append(
            f"flagged_via_reconciliation: scope says "
            f"{scope.get('declared_in_window')} declared run(s) inside "
            f"{list(measured['window'])} and the register holds "
            f"{measured['n_declared_in_window']} -- a count nobody re-derives"
        )
    worst_tier = max(by_tier, key=lambda t: by_tier[t]["n_declared_read_apart"],
                     default=None)
    worst = (by_tier[worst_tier]["n_declared_read_apart"]
             if worst_tier is not None else 0)
    if scope.get("worst_tier") != worst_tier:
        out.append(
            f"flagged_via_reconciliation: scope names `{scope.get('worst_tier')}"
            f"` as the tier that reads most of the declaration apart and this "
            f"sweep measures `{worst_tier}` -- the caveat quotes this tier by "
            "name, so a stale one sends the reader to the wrong book"
        )
    if int(scope.get("read_apart_on_worst_tier") or 0) != worst:
        out.append(
            f"flagged_via_reconciliation: scope says "
            f"{scope.get('read_apart_on_worst_tier')} declared run(s) are read "
            f"apart on the worst tier and this sweep measures {worst} -- the "
            "figure the published caveat quotes must be the measured one"
        )
    return out


def organ_query_grid_saturation_caveat(
    measured: Optional[Dict[str, Dict[str, object]]] = None,
    book_band: Optional[Dict[str, object]] = None,
) -> str:
    """The saturation caveat that travels WITH the latency and detection
    numbers, interpolated from the register (atom D31, the D22/D25 rule: a
    caveat nobody re-derives decays into a claim).

    `book_band` is the band `predict_recon_saturation_band` derived from the
    book actually being scored (atom D28). Given it, the sentence stops being
    solely about the register's n=300 declaration and states THIS book's upper
    edge and the fact that that edge moves with the draw size -- because two
    numbers claiming one label is how this caveat would otherwise read once the
    component beside it became per-run."""
    src = (ORGAN_QUERY_GRID if measured is None
           else {k: dict(ORGAN_QUERY_GRID[k], **{
               "saturates_below": v.get("saturates_below"),
               "saturates_above": v.get("saturates_above"),
           }) for k, v in measured.items()})
    def _d(v: object) -> str:
        # A missing edge prints as UNMEASURED rather than crashing or reading
        # like a zero: an edge nobody measured is not an edge at the origin.
        return "UNMEASURED" if v is None else f"{int(v):+d}"

    date_lo = _d(src["recon_lag_days"]["saturates_below"])
    set_lo = _d(src["flagged_via_reconciliation"]["saturates_below"])
    set_hi = _d(src["flagged_via_reconciliation"]["saturates_above"])
    # THIS BOOK'S OWN UPPER EDGE (atom D28), appended rather than substituted:
    # the register's declaration and the scored book's band are two different
    # claims about two different populations, and collapsing them into one
    # number is the defect the sentence is being extended to report.
    book_note = ""
    if book_band is not None:
        entry = ORGAN_QUERY_GRID["flagged_via_reconciliation"]
        scope = entry["saturates_above_scope"]
        axis = entry["draw_size_axis"]
        lo_edge, hi_edge = axis["upper_edge_range"]
        n_books = len(axis["n_customers"]) * len(axis["seeds"])
        book_note = (
            " AND THE UPPER EDGE IS A PROPERTY OF THE DRAW, NOT OF THE BOOK'S "
            f"SHAPE (atom D28). The {set_hi}d above was measured on ONE draw "
            f"size (n={scope['n_customers']}, seeds {list(scope['seeds'])}); "
            f"across {n_books} books -- same one-cycle spread, same `as_of`, "
            "same grace line, same terms, only how many customers were drawn "
            f"-- it moves {lo_edge:+d}..{hi_edge:+d}, and on the largest draws "
            "there is no upper saturation inside the swept grid at all. THE "
            "BAND STAMPED BESIDE THIS NUMBER IS THIS BOOK'S OWN, derived from "
            f"its {book_band.get('n_scored')} scored cases: "
            f"{_d(book_band.get('saturates_below'))}d to "
            f"{_d(book_band.get('saturates_above'))}d. Only the LOWER edge is "
            f"a bound -- {book_band.get('below_closed_form'):+d} is the closed "
            f"form `{entry['saturates_below_closed_form']}`, attained by any "
            f"invoice paid on its due date and invariant on all {n_books}. The "
            "upper edge is attained by the single luckiest case, a non-DD "
            "failure never covered inside the book; the "
            f"{book_band.get('n_held_by_dd_channel')} scored cases the DD "
            "channel holds flagged at every drift set no edge at all."
        )
        # AND THE INTERIOR, which is what the sentence above actually defers to
        # (atom D28). Appended rather than substituted for the same reason the
        # edges were: the register's runs and this book's runs are two claims
        # about two populations, and printing one number for both is the defect.
        runs = tuple(book_band.get("collapsed_runs") or ())
        origin = book_band.get("run_at_origin")
        grid = book_band.get("drift_grid")
        scope_runs = entry["collapsed_runs_scope"]
        book_note += (
            " AND THE RUNS THE SENTENCE ABOVE DEFERS TO ARE THIS BOOK'S OWN, "
            f"NOT THE REGISTER'S (atom D28). The {len(entry['collapsed_runs'])} "
            "runs declared there were measured at "
            f"n={scope_runs['n_customers']}, seeds {list(scope_runs['seeds'])} "
            f"and on {scope_runs['stress_mix']} -- and the STRESS MIX is the "
            "axis this quantisation lives on, which is why neither the grid "
            "sweep nor the draw-size axis could ever have found it. A book "
            "pinning every customer to one stress tier has a hole in "
            "`days_late`, and since `k*` on a negative is `days_late - grace`, "
            "a hole in `days_late` is a hole in the resolution: on the "
            f"`{scope_runs['worst_tier']}`-pinned book "
            f"{scope_runs['read_apart_on_worst_tier']} of the "
            f"{scope_runs['declared_in_window']} runs declared inside "
            f"{list(scope_runs['window'])} are read APART, and on the all-high "
            "book this module itself builds the baseline company sits in a run "
            "7 days wide against a declared 2. THIS BOOK publishes "
            f"{len(runs)} run(s) over its own grid"
            f"{'' if not grid else f' ({grid[0]:+d}..{grid[1]:+d})'}, and the "
            "baseline company sits in "
            + ("NO run at all -- its reading is distinct from both neighbours"
               if not origin
               else f"the run {origin[0]:+d}..{origin[-1]:+d}, "
                    f"{len(origin)} days wide")
            + ". Movement in this headline is not readable as days of company "
            "error inside that run."
        )
    return (
        "SATURATION (atom D31, measured on a grid derived from the BOOK, "
        f"n=300, seeds {list(RESOLUTION_SEEDS)}): resolution is not the whole "
        "real line. The first-knowledge DATE reading resolves the company day "
        f"for day down to {date_lo}d and no further -- a detector that "
        "would fire before the invoice was ISSUED is read at the issue date, "
        "which is `PAYMENT_TERMS_DAYS + DEFAULT_RECONCILIATION_GRACE_DAYS` and "
        "a bound on what any supplier can know. The SET reading behind the "
        f"published detection gap saturates BELOW {set_lo}d, where every "
        "company has already flagged every invoice and the gap is the no-skill "
        f"0.5, and ABOVE {set_hi}d, where nothing further is detected "
        "before `as_of`. Between them it is quantised, not continuous: "
        "movement in these headlines is not readable as days of company error "
        # WHICH RUNS THE READER IS SENT TO (atom D28). Left as "the declared
        # runs" when no book is in hand -- that is genuinely what this sentence
        # can defer to then -- and pointed at the stamped, per-book list the
        # moment there is one, because "the declared runs" was measured on ONE
        # stress mix and is false on books this module builds.
        + ("outside the declared runs. " if book_band is None else
           "outside the runs stamped beside it. ")
        + "R12: a diagnostic, never a target."
        + book_note
    )


def latency_terms_resolution_caveat() -> str:
    """The TERMS-knob limit that travels with the latency number (atom D32).

    THE COVERAGE HOLE Expert Hour #14 found. `DIMENSION_DRIFT_RESOLUTION`
    declares `detection_latency` `in_causal_path: True` for
    `organ_terms_drift_days` and measures its band -- and not one word of that
    reached the published figure, whose two stamped caveats are both about the
    RECONCILIATION detector. Measured on this book the two knobs are
    indistinguishable in this dimension (a supplier holding terms k days long
    and one whose detector fires k days late publish a bit-identical latency
    figure on every seed), so a reader given only the recon caveat attributes
    the whole reading to a detector fault it may have no part in.

    Interpolated from the register on every call, never typed once -- the
    D19/D20/D22/D23/D25 rule.
    """
    e = DIMENSION_DRIFT_RESOLUTION["detection_latency"]
    lo = e.get("saturates_below")
    return (
        "AND THE SAME READING MOVES UNDER A SECOND COMPANY ERROR (atom D32). "
        f"`{e['drift']}` -- the supplier holding the wrong payment terms -- is "
        "ON this dimension's causal path, and on the offline scenario it moves "
        "this headline BIT-IDENTICALLY to the reconciliation drift above "
        "(seeds " + "/".join(str(s) for s in RESOLUTION_SEEDS) + "). This "
        "number therefore does not attribute: a movement in it is days of "
        "detector error OR days of terms error and the figure cannot say "
        f"which. It saturates below {lo:+d}d, where every debt is dated before "
        "the earliest candidate the detector has. Residual owned by "
        f"{e.get('saturation_atom')}. R12: a diagnostic, never a target."
    )


# ---------------------------------------------------------------------------
# PUBLISHED_FIGURE_CAVEAT_CONTRACT -- does the caveat a published figure
# carries describe THAT figure, under every knob that moves it?
# (atom D32, H27 Expert Hour #14, 2026-08-11)
#
# THE CLASS, ONE LAYER ABOVE `COUNTERFACTUAL_KNOB_ROUTE`. D31's route proved
# every counterfactual knob is SWEPT on a book-derived grid and reaches the one
# saturation rule. What no control asked is whether the resolution those sweeps
# measure ever reaches the READER of the number -- and asking it found two
# failures at once, in the same dimension:
#
#   * WRONG SUBJECT. `ORGAN_QUERY_GRID["recon_lag_days"]` names
#     `mean_lag_days_without_dd_channel` in `headline_key` and resolves it day
#     for day. `organ_query_grid_caveat` reported that 1.0 as what "is
#     published" -- onto `detection_latency`, whose published figure is
#     `mean_lag_days` and moves 0.32/0.36/0.27 per drift day on seeds 7/11/23.
#     A register may absolutely measure a cleaner sub-reading; what it may not
#     do is let that reading's number be stamped on a different one.
#   * MISSING KNOB. `detection_latency` moves under the TERMS knob too --
#     declared in `DIMENSION_DRIFT_RESOLUTION`, measured, and bit-identical to
#     the recon knob -- and carried no terms caveat at all.
#
# So the keyset is DERIVED both ways: `published_dimensions` x
# `counterfactual_knobs`, and which cells MOVE is MEASURED, never declared. A
# cell that moves and carries no caveat is a violation; a cell whose caveat
# states a step is checked against the PUBLISHED figure's own measured step.
# Nine of the fifteen cells are inert and must be measured inert -- an
# unmeasured cell reads exactly like an inert one, which is the fail-open this
# instrument has now produced in six registers.
# ---------------------------------------------------------------------------

PUBLISHED_FIGURE_CAVEAT_CONTRACT: Dict[str, Dict[str, object]] = {
    "detection": {
        "organ_terms_drift_days": {
            "moves": True,
            "caveat_component": "drift_resolution_caveat",
            "number_source": ("DIMENSION_DRIFT_RESOLUTION", "detection"),
        },
        "organ_reconciliation_drift_days": {
            "moves": True,
            "caveat_component": "recon_saturation_caveat",
            # `headline_key: None` on that entry means "the dimension's own
            # gap", and `feeds` names this dimension -- so the edges this
            # sentence states were swept on the figure it rides on.
            "number_source": ("ORGAN_QUERY_GRID", "flagged_via_reconciliation"),
        },
        "organ_failure_window_drift_days": {"moves": False},
    },
    "detection_latency": {
        # THE TWO CELLS ATOM D32 FIXED. The recon cell carried a caveat whose
        # number belonged to a sub-reading; the terms cell carried nothing.
        "organ_terms_drift_days": {
            "moves": True,
            "caveat_component": "terms_resolution_caveat",
            "number_source": ("DIMENSION_DRIFT_RESOLUTION", "detection_latency"),
        },
        "organ_reconciliation_drift_days": {
            "moves": True,
            "caveat_component": "organ_query_grid_caveat",
            # THE SUB-READING, DECLARED AS ONE (atom D32): this entry's
            # `headline_key` is `mean_lag_days_without_dd_channel`, not this
            # dimension's published figure, so the cell owes a number measured
            # on the PUBLISHED headline as well -- which is what
            # `published_step_component` is.
            "number_source": ("ORGAN_QUERY_GRID", "recon_lag_days"),
            "published_step_component": "published_headline_step_days",
        },
        "organ_failure_window_drift_days": {"moves": False},
    },
    "belief": {
        "organ_terms_drift_days": {"moves": False},
        "organ_reconciliation_drift_days": {"moves": False},
        "organ_failure_window_drift_days": {
            "moves": True,
            "caveat_component": "belief_resolution_caveat",
            # THE CELL EXPERT HOUR #15 FOUND (atom D33). The caveat's number was
            # the BOOK's -- `measure_belief_window_resolution`, which is not
            # keyed by dimension at all and cannot be, so the cell owes a
            # per-figure floor measured through this dimension's own scorer.
            "number_source": ("BOOK", "measure_belief_window_resolution"),
            "published_floor_component": "measured_resolution_floor_days",
        },
    },
    "belief_population_mix": {
        "organ_terms_drift_days": {"moves": False},
        "organ_reconciliation_drift_days": {"moves": False},
        "organ_failure_window_drift_days": {
            "moves": True,
            "caveat_component": "belief_resolution_caveat",
            # THE SAME BOOK NUMBER, ON A FIGURE FOUR DAYS BLUNTER (atom D33):
            # this is the cell where sharing one sentence cost the reader five
            # days on seed 11.
            "number_source": ("BOOK", "measure_belief_window_resolution"),
            "published_floor_component": "measured_resolution_floor_days",
        },
    },
    "ageing": {
        "organ_terms_drift_days": {
            "moves": True,
            "caveat_component": "drift_resolution_caveat",
            "number_source": ("DIMENSION_DRIFT_RESOLUTION", "ageing"),
        },
        # MEASURED INERT, not assumed. The reconciliation detector sets which
        # invoices the company CHASES; the ageing report is built from the
        # ledger's own dating, so no detector drift reaches it.
        "organ_reconciliation_drift_days": {"moves": False},
        "organ_failure_window_drift_days": {"moves": False},
    },
}

# WHOSE NUMBER IS IT? (atom D33, Expert Hour #15.) A moving cell's caveat puts a
# number in the reader's hands, and D32 checked exactly one of them -- the only
# day-linear cell -- against the published figure. The other six state BANDS and
# EDGES, and the two belief cells turned out to be stating the BOOK's bound as
# the figure's own resolution. So every moving cell must now declare WHERE its
# number comes from, and the subject of that source is CHECKED:
#
#   * `DIMENSION_DRIFT_RESOLUTION` -- keyed BY dimension, and the key must be
#     this dimension. A cell pointing at a sibling's entry is the D32 wrong-
#     subject defect and now fails by name.
#   * `ORGAN_QUERY_GRID` -- keyed by READING. The entry must `feed` this
#     dimension, and if its `headline_key` names a sub-reading rather than the
#     dimension's own gap, the cell owes a number measured on the PUBLISHED
#     figure (`published_step_component`).
#   * `BOOK` -- a population-side predictor, which by construction knows nothing
#     about which figure is reading it. Never sufficient on its own: the cell
#     owes a `published_floor_component`, measured per dimension through its own
#     shipped scorer.
_CAVEAT_NUMBER_SOURCE_KINDS = ("DIMENSION_DRIFT_RESOLUTION", "ORGAN_QUERY_GRID",
                               "BOOK")

# Both published gaps are rounded before they are compared, so a difference
# this small is the rounding and not a reading. It is FAR below the defect this
# control exists to catch -- atom D32's mis-stamped step was 1.0 against a
# measured 0.32, a gap of 0.68 -- so the slack cannot swallow the class.
_ROUNDING_SLACK = 1e-5

# The drifts each knob is probed at. Small and either side of zero: this
# register asks REACH ("does the reader owe a caveat here at all"), not band --
# the bands are `DIMENSION_DRIFT_RESOLUTION`'s and `ORGAN_QUERY_GRID`'s, swept
# on book-derived grids. A cell declared inert must be inert at EVERY probe.
CAVEAT_COVERAGE_PROBES: Dict[str, Tuple[int, ...]] = {
    "organ_terms_drift_days": (-1, 1, 5),
    "organ_reconciliation_drift_days": (-1, 1, 5),
    # A MATCHED PAIR WITH THE ORIGIN (atom D27, FRAME 19.4): at the organ's
    # default the memory knob reaches both belief figures within a day, so it
    # takes the same small grid as its siblings. At the old 400 origin this
    # grid was (-370, -350, -310), because there everything from -308 up was
    # one number; each grid is invalid at the other's origin.
    "organ_failure_window_drift_days": (-1, 1, 5),
}


def measure_published_figure_caveat_coverage(
    *,
    n_customers: int = 300,
    seeds: Tuple[int, ...] = RESOLUTION_SEEDS,
    probes: Optional[Dict[str, Tuple[int, ...]]] = None,
) -> Dict[str, Dict[str, object]]:
    """MEASURE which knobs move which PUBLISHED figures, and how far (atom
    D32). Returns {dimension: {knob: {"moves", "moved_at", "step_days",
    "probe_bit"}}}.

    `step_days` is the published headline's OWN movement per day of drift,
    taken at +-1 and only where the two agree to a day-linear reading -- it is
    what the caveat's number is checked against. `probe_bit` is the vacuity
    guard on the knob itself: a knob that has silently stopped drifting the
    company would otherwise certify every `moves: False` cell in its column.
    """
    probes = CAVEAT_COVERAGE_PROBES if probes is None else probes
    dims: Optional[List[str]] = None
    base: Dict[int, Dict[str, object]] = {}
    out: Dict[str, Dict[str, object]] = {}

    def _score(seed: int, knob: str, k: int) -> Dict[str, object]:
        memory = k if knob == "organ_failure_window_drift_days" else 0
        records, consumer, _book, as_of = build_scenario(
            n_customers, seed=seed, organ_failure_window_drift_days=memory)
        kwargs = {n: (k if n == knob else 0)
                  for n in ("organ_reconciliation_drift_days",
                            "organ_terms_drift_days")}
        return score_triad(records, consumer, as_of, **kwargs)

    for seed in seeds:
        records, consumer, _book, as_of = build_scenario(n_customers, seed=seed)
        base[seed] = score_triad(records, consumer, as_of)
        if dims is None:
            dims = published_dimensions(base[seed])
    assert dims is not None
    # WHAT A CONSUMER ACTUALLY RENDERS, per seed -- the subject of the caveat
    # half of this control. It is kept per seed because the published step is a
    # property of the BOOK (0.32/0.36/0.27 across these three), so a single
    # rendering checked against every seed's measurement would fail on two of
    # them for the right reason and the wrong one.
    for dim in dims:
        out.setdefault(dim, {})["_rendered"] = {
            seed: dict(base[seed][dim].components) for seed in seeds
        }

    for knob in sorted(probes):
        readings = {(seed, k): _score(seed, knob, k)
                    for seed in seeds for k in probes[knob]}
        for dim in dims:
            row = out.setdefault(dim, {})
            moved_at = sorted({
                k for (seed, k), res in readings.items()
                if not _same_reading(res[dim].gap, base[seed][dim].gap)
            })
            step = None
            if -1 in probes[knob] and 1 in probes[knob]:
                ups = [readings[(s, 1)][dim].gap - base[s][dim].gap
                       for s in seeds]
                downs = [base[s][dim].gap - readings[(s, -1)][dim].gap
                         for s in seeds]
                # DAY-LINEAR ONLY. A step is meaningful only where the reading
                # moves the same amount either way; where it does not (the
                # ageing headline), None is the honest answer and the caveat
                # owes no step. The tolerance is `_ROUNDING_SLACK` because
                # both gaps are published rounded, not because the reading is
                # approximate.
                if all(isinstance(u, float) for u in ups) and \
                        all(abs(u - d) < _ROUNDING_SLACK
                            for u, d in zip(ups, downs)):
                    step = {s: u for s, u in zip(seeds, ups)}
            row[knob] = {
                "moves": bool(moved_at),
                "moved_at": tuple(moved_at),
                "step_days": step,
                "probes": tuple(probes[knob]),
            }
        # The knob moved SOMETHING somewhere, or every inert cell below it is
        # certified by a probe that does nothing.
        probe_bit = any(out[d][knob]["moves"] for d in dims)
        for dim in dims:
            out[dim][knob]["probe_bit"] = probe_bit
    return out


def _check_caveat_number_subject(dim: str, knob: str,
                                 entry: Dict[str, object]) -> List[str]:
    """WHOSE NUMBER THE CAVEAT STATES, checked against the source it declares
    (atom D33).

    This is D32's finding made general. D32 caught one wrong subject with one
    step check; the rule is that a caveat number's SOURCE must be about the
    figure it is stamped on, and where the source cannot be (a sub-reading, or
    the book), the cell owes a number measured on the published figure itself.
    """
    out: List[str] = []
    src = entry.get("number_source")
    if not (isinstance(src, (tuple, list)) and len(src) == 2
            and src[0] in _CAVEAT_NUMBER_SOURCE_KINDS):
        raise AssertionError(
            f"{dim}/{knob}: this knob MOVES the published figure and the entry "
            f"declares no usable `number_source` (got {src!r}, want one of "
            f"{_CAVEAT_NUMBER_SOURCE_KINDS}) -- a caveat number whose subject "
            "nobody states is how the belief figures published the BOOK's bound "
            "as their own resolution for six Hours (atom D33)"
        )
    kind, key = src[0], src[1]
    if kind == "DIMENSION_DRIFT_RESOLUTION":
        if key != dim:
            out.append(
                f"{dim}/{knob}: its caveat's number comes from "
                f"DIMENSION_DRIFT_RESOLUTION[{key!r}] -- a register keyed BY "
                f"dimension, pointed at a different one. A band measured on "
                "`{key}`'s figure is not this figure's (atom D32's wrong "
                "subject, generalised)"
            )
        elif key not in DIMENSION_DRIFT_RESOLUTION:
            out.append(
                f"{dim}/{knob}: names DIMENSION_DRIFT_RESOLUTION[{key!r}], "
                "which does not exist -- a caveat sourced from nothing"
            )
    elif kind == "ORGAN_QUERY_GRID":
        entry_src = ORGAN_QUERY_GRID.get(key)
        if entry_src is None:
            out.append(
                f"{dim}/{knob}: names ORGAN_QUERY_GRID[{key!r}], which does "
                "not exist -- a caveat sourced from nothing"
            )
        else:
            if entry_src.get("feeds") != dim:
                out.append(
                    f"{dim}/{knob}: its caveat's number comes from "
                    f"ORGAN_QUERY_GRID[{key!r}], which feeds "
                    f"`{entry_src.get('feeds')}` -- another dimension's reading"
                )
            if (entry_src.get("headline_key") is not None
                    and not entry.get("published_step_component")):
                out.append(
                    f"{dim}/{knob}: its caveat's number is measured on the "
                    f"SUB-READING `{entry_src.get('headline_key')}` and the "
                    "cell declares no `published_step_component` -- publishing "
                    "a sub-reading's resolution as the headline's is atom D32's "
                    "finding, restated"
                )
    elif kind == "BOOK":
        if not entry.get("published_floor_component"):
            out.append(
                f"{dim}/{knob}: its caveat's number comes from the BOOK "
                f"({key}), a population-side predictor that cannot know which "
                "figure is reading it, and the cell declares no "
                "`published_floor_component` -- so a bound on what ANY figure "
                "here could resolve stands where this figure's own resolution "
                "goes (atom D33)"
            )
    return out


def _check_rendered_floor(dim: str, knob: str, floor_key: str,
                          by_seed: Dict[int, Dict[str, object]],
                          floors: Optional[Dict[str, Dict[str, object]]],
                          ) -> List[str]:
    """The per-figure floor a BOOK-sourced cell owes: RENDERED by a real
    `score_triad`, equal to what the sweep measures for THIS dimension, and
    actually present in the caveat sentence the reader meets (atom D33).

    `floors` is the independent side -- `measure_published_resolution_floor`,
    which re-scores the book through each dimension's own shipped scorer and
    never reads this register. Absent, the coverage is UNVERIFIED and says so:
    an unavailable check is a failed check (R15 fail-silent).
    """
    out: List[str] = []
    for seed, comps in sorted(by_seed.items()):
        if floor_key not in comps:
            out.append(
                f"{dim}/{knob}: declares a per-figure resolution floor and a "
                f"real `score_triad` publishes no `{floor_key}` on `{dim}` "
                f"(seed {seed}) -- the reader then has only the book's bound, "
                "which is not this figure's resolution (atom D33)"
            )
            continue
        got = comps[floor_key]
        if got is None:
            out.append(
                f"{dim}/{knob}: publishes `{floor_key}`=None (seed {seed}) -- a "
                "figure whose resolution is unmeasured must say so in the "
                "sentence, not hand the reader a blank where a number goes"
            )
            continue
        caveat = comps.get("belief_resolution_caveat")
        # THE PHRASE THE READER CONVERTS, not merely the digits anywhere in the
        # sentence: the caveat also names the SIBLING's floor (as the sibling's),
        # so "the number appears somewhere" would pass on the exact confusion
        # this atom closes.
        claim = f"smaller than {int(got)}d of forgetting"
        if isinstance(caveat, str) and claim not in caveat:
            out.append(
                f"{dim}/{knob}: publishes `{floor_key}`={got} as a component "
                "and the caveat SENTENCE beside it never states it (seed "
                f"{seed}) -- naming a number is not stamping one (Hour #11)"
            )
    if floors is None:
        out.append(
            f"{dim}/{knob}: its per-figure floor was compared against NOTHING "
            "-- `measure_published_resolution_floor` was not supplied, and an "
            "unavailable check is a failed one (R15 fail-silent)"
        )
        return out
    row = floors.get(dim)
    if row is None:
        out.append(
            f"{dim}/{knob}: declares a per-figure floor and the floor sweep "
            f"never measured `{dim}` -- an unmeasured floor reads exactly like "
            "a verified one"
        )
        return out
    for seed, comps in sorted(by_seed.items()):
        got = comps.get(floor_key)
        if got is None:
            continue
        if int(got) != int(row["floor_days"]):
            out.append(
                f"{dim}/{knob}: publishes a resolution floor of {got}d and the "
                f"sweep measures {row['floor_days']}d for `{dim}` (per seed "
                f"{row['per_seed_floor_days']}) -- a number that is not this "
                "figure's resolution is atom D33's finding"
            )
            break
    return out


def check_published_figure_caveat_coverage(
    measured: Dict[str, Dict[str, object]],
    register: Optional[Dict[str, Dict[str, object]]] = None,
    rendered: Optional[Dict[str, Dict[str, object]]] = None,
    floors: Optional[Dict[str, Dict[str, object]]] = None,
) -> List[str]:
    """Put `PUBLISHED_FIGURE_CAVEAT_CONTRACT` on trial against the measurement
    and the RENDERED components, and return the violations (atom D32).

    `rendered` is {dimension: {seed: components}} from a real `score_triad` --
    the artefact the ledger writer, the live wiring and the dashboard actually
    read. It defaults to the one the MEASUREMENT rendered, so the subject is a
    real consumer's view by construction; checking the register against itself
    would be the tautology this instrument has produced five times. The
    parameter exists so a mutation can hand it a rendering with the caveat
    stripped.

    Both keysets RAISE rather than returning a violation, because a cell that
    was never asked reads exactly like a clean one -- which is the whole
    finding.
    """
    register = PUBLISHED_FIGURE_CAVEAT_CONTRACT if register is None else register
    if rendered is None:
        rendered = {d: row.get("_rendered", {}) for d, row in measured.items()}
    knobs = set(counterfactual_knobs())
    missing = sorted(set(measured) - set(register))
    if missing:
        raise AssertionError(
            f"published dimensions with no PUBLISHED_FIGURE_CAVEAT_CONTRACT "
            f"entry: {missing} -- a dimension whose caveat coverage nobody "
            "asks about is exactly how `detection_latency` carried a "
            "sub-reading's resolution for two Hours"
        )
    orphan = sorted(set(register) - set(measured))
    if orphan:
        raise AssertionError(
            f"PUBLISHED_FIGURE_CAVEAT_CONTRACT entries for dimensions nobody "
            f"publishes: {orphan} -- an unreachable entry reads like a clean one"
        )
    for dim in sorted(register):
        unrouted = sorted(knobs - set(register[dim]))
        if unrouted:
            raise AssertionError(
                f"{dim}: no caveat-coverage declaration for knob(s) "
                f"{unrouted} -- an undeclared cell is not an inert one, and "
                "the fallback IS the defect (the D29/D31 rule, one layer up)"
            )

    violations: List[str] = []
    for dim in sorted(measured):
        for knob in sorted(knobs):
            row, entry = measured[dim][knob], register[dim][knob]
            if not row["probe_bit"]:
                violations.append(
                    f"{dim}/{knob}: the probe moved NOTHING on any published "
                    "dimension -- an inert counterfactual company certifies "
                    "every `moves: False` in its column for free"
                )
            if bool(row["moves"]) != bool(entry.get("moves")):
                violations.append(
                    f"{dim}/{knob}: declared moves={entry.get('moves')} but "
                    f"MEASURED moves={row['moves']} at {row['moved_at']} "
                    f"(probes {row['probes']})"
                )
                continue
            if not row["moves"]:
                continue
            key = entry.get("caveat_component")
            if not key:
                violations.append(
                    f"{dim}/{knob}: this knob MOVES the published figure at "
                    f"{row['moved_at']} and the entry names no caveat "
                    "component -- a resolution measured by a sweep and never "
                    "stamped on the number is one no reader of the number "
                    "ever meets (atom D32)"
                )
                continue
            by_seed = rendered.get(dim, {})
            unstamped = sorted(s for s, comps in by_seed.items()
                               if str(key) not in comps)
            if unstamped:
                violations.append(
                    f"{dim}/{knob}: names caveat component `{key}` and a real "
                    f"`score_triad` publishes no such key on `{dim}` (seeds "
                    f"{unstamped}) -- a caveat the consumer does not render is "
                    "not stamped"
                )
                continue
            # WHOSE NUMBER IS IN THE SENTENCE (atom D33), before any of the
            # number checks below: a component that renders is not a component
            # about this figure.
            violations.extend(_check_caveat_number_subject(dim, knob, entry))
            floor_key = entry.get("published_floor_component")
            if floor_key is not None:
                violations.extend(_check_rendered_floor(
                    dim, knob, floor_key, by_seed, floors))
            step_key = entry.get("published_step_component")
            if step_key is None:
                continue
            for seed, step in sorted((row["step_days"] or {}).items()):
                published = by_seed.get(seed, {}).get(str(step_key))
                if published is None:
                    violations.append(
                        f"{dim}/{knob}: declares its caveat states a step and "
                        f"publishes no `{step_key}` beside it (seed {seed}) -- "
                        "the number a reader converts a movement with is then "
                        "unfalsifiable"
                    )
                    continue
                if abs(float(published) - float(step)) > _ROUNDING_SLACK:
                    violations.append(
                        f"{dim}/{knob}: publishes step {published} while the "
                        f"PUBLISHED headline measurably moves {step} per drift "
                        f"day (seed {seed}) -- a caveat stating an adjacent "
                        "reading's resolution is atom D32's finding, restated"
                    )
    return violations


# EVERY GROUP OF COUNTERFACTUAL COMPANIES THE DETECTION GAP PUBLISHES AS ONE
# NUMBER (the grid-extent finding, 2026-08-13), measured on the book-derived
# grid at n=300, seeds 7/11/23
# and bit-identical on all three. Written out rather than summarised for the
# same reason the sibling register's is: the rule is EXACTNESS, so an
# undeclared collapse is a blindness and a declared one the sweep reads apart
# is a debt entry outliving its debt. The first and last runs are the two
# saturated tails; the fourteen between them are the quantisation.
# PREPAYMENT CORRECTION 2026-10-08: 16 runs -> 21, upper tail (82..88) -> (80..88); follows the
# prepayment correction (the same re-measurement as `_RECON_SET_COLLAPSED_RUNS`).
_DETECTION_COLLAPSED_RUNS = (
    (-20, -19, -18, -17, -16, -15, -14, -13, -12, -11, -10, -9, -8, -7, -6),
    (-4, -3), (0, 1), (2, 3), (4, 5), (6, 7), (8, 9, 10, 11, 12, 13),
    (17, 18, 19, 20, 21, 22, 23, 24, 25), (28, 29, 30, 31), (33, 34),
    (40, 41), (42, 43), (44, 45, 46), (48, 49, 50, 51, 52, 53), (54, 55),
    (57, 58, 59), (60, 61, 62), (63, 64), (65, 66, 67, 68, 69, 70, 71, 72, 73, 74),
    (76, 77, 78, 79), (80, 81, 82, 83, 84, 85, 86, 87, 88),
)

DIMENSION_DRIFT_RESOLUTION: Dict[str, Dict[str, object]] = {
    "ageing": {
        "drift": "organ_terms_drift_days",
        "in_causal_path": True,
        # RE-DERIVED 2026-08-10 WHEN D25 LANDED, which is what the debt entry
        # it replaces demanded. On the staggered book nothing is invisible and
        # nothing collapses: the headline moves on every declared drift in
        # both directions, down to the one-day error the flat book could not
        # see eight days of.
        "invisible_drifts": (),
        "visible_drifts": (-8, -1, 1, 12),
        "collapsed_pairs": (),
        "structural": True,
        "debt_atom": None,
        # THE DIFFERENTIAL WITNESS OF ATOM D28, RE-MEASURED ON THE BOOK'S OWN
        # EXTENT (the grid-extent finding) -- and this is what that extent
        # cost the entry, so
        # it is worth stating plainly. On D28's +/-21 grid this dimension
        # published 43 distinct readings, collapsed NOWHERE and saturated in
        # neither tail, and that clean sheet was the register's whole defence
        # against being an "everything is quantised" excuse. On the book's own
        # -20..+88 it saturates ABOVE +63: a company under-ageing by more than
        # nine weeks has carried every invoice in the book below the 30-day
        # bucket floor, so there is no boundary left for a further day of error
        # to move anything across. The clean sheet was therefore bought by the
        # grid stopping at +21, exactly as `detection`'s false upper edge was
        # -- one arbitrary width, two registers misled. What survives, and what
        # `_check_register_is_differential` now asks for, is the stronger
        # property: this dimension tells EVERY pair of adjacent companies apart
        # across its whole defined interior, from -20 up to the tail.
        # PREPAYMENT CORRECTION 2026-10-08: one run -> two; (38, 39) is new and INTERIOR. Follows the
        # prepayment correction. The differential witness of interior
        # resolution is now `detection_latency` alone.
        "collapsed_runs": (
            (38, 39),
            (63, 64, 65, 66, 67, 68, 69, 70, 71, 72, 73, 74, 75, 76, 77, 78,
             79, 80, 81, 82, 83, 84, 85, 86, 87, 88),
        ),
        "saturates_below": None,
        "saturates_above": 63,
        "saturation_atom": "D31_the_recon_grid_saturates_beyond_this_books_window",
        "saturation_atom_above": (
            "D31_the_recon_grid_saturates_beyond_this_books_window"),
        "why": (
            "THE ENTRY D25 RE-DERIVED. The headline is BUCKETS of ordinal "
            "displacement, so a dating error is visible only where it carries "
            "an invoice across a 30/60/90 boundary -- which makes what it can "
            "resolve a property of where the BOOK's invoices sit. On the flat "
            "book (every account due on the same three dates) that was three "
            "distances, 30/51/72 days overdue at `as_of`, all arithmetic over "
            "FIRST_DUE_DATE + PERIOD_SPACING_DAYS x N_PERIODS and "
            "AS_OF_BUFFER_DAYS: 1 day of under-ageing moved it while EIGHT "
            "days of over-ageing -- the direction that posts an early dunning "
            "letter -- moved nothing, and a company 1 day out and one 12 days "
            "out published ONE number. D25 spread the book across one billing "
            "cycle (`BILLING_CYCLE_SPREAD_DAYS`, the real-world twin: a "
            "domestic book is billed a cohort a day, not all on one date), so "
            "the ages are contiguous and every boundary is straddled. The four "
            "drifts declared visible here are exactly the four the flat book "
            "could not tell apart, kept as the band so a future flattening "
            "fails BY NAME rather than quietly narrowing the caveat. The flat "
            "book stays reachable as `build_scenario(cycle_spread_days=1)` and "
            "`check_ageing_resolution` measures both. R12: nothing was tuned "
            "-- the reshape moves every published ageing figure on this pair "
            "and not one of them was chosen."
        ),
    },
    "detection": {
        "drift": "organ_terms_drift_days",
        "in_causal_path": True,
        "invisible_drifts": (1,),
        "visible_drifts": (-1,),
        "collapsed_pairs": (),
        "structural": True,
        # ONE FLAG WAS COVERING TWO PROVENANCES (atom D26, 2026-08-19).
        # `structural` in this register means "follows from the scenario
        # calendar", and only the +1 EDGE does: it holds 10/10 seeds and it
        # moves with the reading date exactly as the calendar says it should.
        # The band BEHIND it does not -- the smallest visible over-drift at the
        # shipped date is +2..+8 across those same seeds while the number of
        # invoices sitting one day past the line varies only 1..7, because what
        # sets it there is the D8 mis-allocation draw (a case wrongly flagged
        # crossing BACK), not the calendar. Declared per edge so a reader
        # cannot take the band for a property of the instrument.
        "structural_scope": {
            "+1_edge": "calendar -- holds 10/10 seeds, moves with the reading "
                       "date (atom D26)",
            "band_behind_it": "a DRAW -- the D8 mis-allocation channel; "
                              "+2..+8 over the same ten seeds",
        },
        # RE-POINTED WHEN D25 LANDED. This entry cited D25 while D25 was the
        # ageing dimension's reshape; a debt entry outliving its debt is the
        # rot this register's own mutation suite fires on, so the residual has
        # been re-owned rather than left pointing at a closed atom.
        "debt_atom": "D26_detection_grace_line_has_no_book_beside_it",
        # MEASURED ON THE BOOK-DERIVED GRID (atom D28 for the density, the
        # 2026-08-13 grid-extent finding for the extent; n=300, seeds 7/11/23,
        # every run identical on all three). Three grids have now asked this
        # dimension the same question and got three answers, and the answer
        # moved with the GRID each time:
        # the register-derived grid {-8,-1,0,+1,+12} reported it blind to {+1}
        # and collapsing NOWHERE; D28's dense +/-21 grid found seven collapses
        # and read the run `(17..21)` as an upper saturation; the book's own
        # extent (-20..+88) reads SIXTEEN collapses and puts the upper edge at
        # +82. `(17..24)` is an interior collapse -- eight companies publishing
        # one figure in the middle of a region where the reading still moves --
        # and calling it saturation cost the reader 65 days of readable
        # movement (see the grid-extent block above `dense_drift_grid`).
        "collapsed_runs": _DETECTION_COLLAPSED_RUNS,
        # THE DIMENSION'S OWN READING DATE (atom D26, 2026-08-19). The +1d
        # blindness above is a property of WHEN this reading is taken, not of
        # the book: at `last_due + DEFAULT_RECONCILIATION_GRACE_DAYS` -- the
        # earliest date every invoice has reached its own grace line -- the
        # smallest visible over-drift falls from +2..+8 to +1..+2 while all
        # four as_of-invariant figures come out BIT-IDENTICAL (ten seeds,
        # n=300). `AS_OF_BUFFER_DAYS` is NOT lowered to get it: that constant is
        # load-bearing for the ageing dimension (D25), which moves at the
        # earlier date, so the answer is a per-dimension reading date and the
        # ageing move is this claim's null control. Re-derived every run by
        # `measure_detection_resolution`; never read back from here.
        "own_reading_buffer_days_closed_form": (
            "DEFAULT_RECONCILIATION_GRACE_DAYS"),
        "own_smallest_visible_over_drift_band": (1, 2),
        "shipped_smallest_visible_over_drift_band": (2, 8),
        "own_reading_scope": {
            "atom": "D26_detection_grace_line_has_no_book_beside_it",
            "n_customers": 300,
            "seeds": (7, 11, 23, 1, 2, 3, 5, 13, 29, 31),
        },
        "reshape_atom": "D26_detection_grace_line_has_no_book_beside_it",
        "saturates_below": -6,
        # PREPAYMENT CORRECTION 2026-10-08: 82 -> 80, follows the prepayment correction.
        "saturates_above": 80,
        "saturation_atom": "D28_the_detection_gap_is_quantised_by_this_books_placement",
        # AN OWNER PER EDGE (atom D29), and the two edges are two KINDS of
        # object -- the repair its sibling `recon_lag_days` got on 2026-08-18
        # and this entry did not (atom D26, 2026-08-19). BELOW is ARITHMETIC:
        # `-(grace + 1)`, attained in any book by any invoice paid on its due
        # date, so it is a BOUND and not a property of this population --
        # differentially proven over `grace` in {2,5,10} at both reading dates,
        # 18/18. It is NOT, as this field said until today, "the book sits
        # nowhere near the grace line": the book sits AGAINST the line (4/3/3
        # invoices one day past it on seeds 7/11/23) and the edge would be the
        # same if it did not. ABOVE is a DRAW, and a different kind of stop --
        # not the instrument going blind but this book's luckiest case running
        # out. D28 named itself here only because its grid stopped at +21 and
        # it never saw the real edge; one field naming both was the shape D29
        # built this pair to break.
        "saturation_atom_below": "BOUND:the flag-everything set",
        "saturates_below_closed_form": (
            "-(DEFAULT_RECONCILIATION_GRACE_DAYS + 1)"),
        # THE UPPER EDGE CARRIES ITS SCOPE, and it has no predictor (atom D26).
        # The obvious book-side candidate -- the last truly-failed invoice
        # leaving the flagged set at `max{as_of - due : failed} - grace + 1` --
        # OVER-PREDICTS on 3/3 seeds (+87 vs +80, +88 vs +82, +88 vs +75). At
        # seed 7's real edge the oldest true failure is still five days inside
        # its line and the reading has been pinned for two days: the reading
        # stops resolving BEFORE the book runs out, which is not what the `why`
        # below used to say. +82 is also the ALL-SEED intersection edge and seed
        # 11's own, seven days beyond seed 23's -- a live reader holding one
        # book is being told a limit measured on the intersection of three.
        "saturates_above_scope": {"n_customers": 300, "seeds": (7, 11, 23),
                                  "is_the_seed_intersection": True},
        "saturation_atom_above": "D31_the_recon_grid_saturates_beyond_this_books_window",
        # WHY THE INTERIOR IS QUANTISED, MEASURED RATHER THAN BLAMED ON THE
        # BOOK'S PLACEMENT (2026-08-14 BLOCKING finding, atom D28). The
        # entry and the caveat both used to say the interior collapses
        # "because the number of invoices sitting BESIDE the grace line at any
        # one distance is small". Checkable, and false: over the readable
        # interior the flagged set steps at 62/63/61 of the 86 adjacent pairs
        # on the EXCLUDED band alone. What is small is the part of that traffic
        # this headline's DENOMINATORS count. Declared here as bands across
        # seeds 7/11/23 and re-derived every run by
        # `check_detection_interior_change_points` -- an asserted cause is
        # exactly what decayed into a false sentence the first time.
        # PREPAYMENT CORRECTION 2026-10-08: 86 -> 84 (the upper edge moved
        # 82 -> 80, so the readable interior is two pairs shorter).
        "interior_pairs": 84,
        # PREPAYMENT CORRECTION 2026-10-08: counted (32, 38) -> (14, 23), excluded (61, 63) -> (58, 60),
        # silent set moves (34, 40) -> (42, 50); follows the prepayment
        # correction (fewer non-DD failures in `S`, so fewer counted steps).
        "interior_counted_change_points": (14, 23),
        "interior_excluded_change_points": (58, 60),
        "interior_silent_set_moves": (42, 50),
        "interior_quantisation_atom": (
            "D28_the_detection_gap_is_quantised_by_this_books_placement"),
        # THE FIGURES IN THIS PROSE (+82, fourteen interior collapses, 61-63 /
        # 32-38 / 34-40, 331 -> 327, 4/3/3) were measured before the prepayment
        # correction of 2026-10-08. The machine-read fields above are current,
        # and they -- not this prose -- are what the published caveat
        # interpolates. Kept as the dated record rather than retyped unmeasured.
        "why": (
            "SET membership by `as_of`, and it is now the register's ONLY "
            "on-path blindness -- D25 spread the book across the billing "
            "cycle, which fixed the ageing dimension's placement problem and "
            "left this one untouched, because this blindness is the GRACE "
            "LINE and not the bucket grid. WHY, CORRECTED 2026-08-19 (atom "
            "D26, measured): this entry used to say the book has no invoice "
            "sitting BESIDE the line this dimension reads. It is checkable and "
            "it is FALSE -- 4/3/3 invoices on seeds 7/11/23 sit exactly one "
            "day past the company's line, and the flagged SET moves on them "
            "(seed 7, 331 -> 327 at +1d). The headline does not move because "
            "the EXCLUSION boundary and the DETECTOR line are keyed on the "
            "same quantity: the never-flaggable band is `days_late <= grace` "
            "and the company's line at drift k is `days_late <= grace + k`, so "
            "the cases a small over-drift can carry across the line are BY "
            "CONSTRUCTION the cases this headline declines to score. Crowding "
            "the book against the line buys nothing; what buys resolution is "
            "the READING DATE, and it is free -- the youngest true failure "
            "sits AS_OF_BUFFER_DAYS - grace = 25 days inside the line at the "
            "shipped `as_of`, and reading the same book at "
            "`last_due + grace` takes the smallest visible over-drift from "
            "+2..+8 to +1..+2 with every as_of-invariant figure bit-identical "
            "(ten seeds; atom D26's reshape, `own_reading_buffer_days_closed_"
            "form`). The residual D26 still owns is that the PUBLISHED figure "
            "is read at the shipped date, so this band is what a live reader "
            "gets. A reader must not take the ageing "
            "headline as covering this direction (the D16 rule -- aligned "
            "denominators are still different questions). AND IT SATURATES IN "
            "BOTH TAILS, AND THEY ARE TWO KINDS OF OBJECT (D26, 2026-08-19): "
            "below -6d EVERY book flags every invoice, because -(grace+1) puts "
            "the company's line on `due - 1` -- arithmetic over the grace "
            "window, proven differentially over grace in {2,5,10}, not a fact "
            "about this population; above +82d the reading is pinned by THIS "
            "DRAW's luckiest case, and NOT because the book has run out -- at "
            "the real edge the oldest true failure is still five days inside "
            "its line, so the book-side candidate over-predicts by 6-13 days "
            "on 3/3 seeds and the edge carries a scope instead of a reason. "
            "The sweep's own end was a third story again: D28 read this tail as "
            "stopping at +17d because +21d was the last company it scored, and "
            "the sixty-five days between +17 and +82 -- where the figure moves "
            "0.0296 -> 0.1618 -- were published as unreadable. In between the "
            "reading is quantised rather than continuous (fourteen interior "
            "collapses), AND THE CAUSE IS THE DENOMINATORS, NOT THE BOOK'S "
            "PLACEMENT (2026-08-14, measured). This entry used to say the "
            "interior collapses because few invoices sit beside the grace line "
            "at any one distance; that is checkable and it is false. Across "
            "the readable interior the flagged set steps at 61-63 of its 86 "
            "adjacent pairs on the EXCLUDED band alone -- an invoice paid late "
            "but past grace, in neither `S` nor `N` by the D10/D11 rule, which "
            "the company was RIGHT to chase -- and the counted populations "
            "step at only 32-38. So crossing the grace line is NECESSARY AND "
            "NOT SUFFICIENT, and 34-40 pairs move the set while the figure "
            "stands still. What is thin here is not the book beside the line "
            "but the part of that traffic this headline counts. A movement in "
            "this "
            "headline is therefore not readable as days of terms error, and a "
            "supplier flagging paying customers as in arrears -- the -6d "
            "direction, the one that posts the dunning letter -- is "
            "indistinguishable here from one three weeks out."
        ),
    },
    "detection_latency": {
        "drift": "organ_terms_drift_days",
        "in_causal_path": True,
        # THE SIGHTED ENTRY. Without one, this register would be a blanket
        # 'everything is quantised' claim and could not fail.
        "invisible_drifts": (),
        "visible_drifts": (-1, 1),
        "collapsed_pairs": (),
        "structural": True,
        "debt_atom": None,
        # ATOM D28: sighted to the day across the whole grid EXCEPT its far
        # negative tail. A supplier dating every debt 19 or more days early
        # flags every invoice at the earliest candidate its detector has, so
        # -19 and everything below it are one number. Small, but declared: the
        # entry the register leans on as its sighted witness is exactly the one
        # whose unexamined tail would be worth most to a decaying band.
        #
        # THIS IS THE REGISTER'S DIFFERENTIAL WITNESS (grid-extent finding).
        # Its ONLY
        # collapse is its own saturated tail: across the entire interior --
        # -18 through +86, 105 counterfactual companies -- it reads every
        # neighbouring pair APART. That is a stronger claim than the clean
        # sheet D28's narrow grid handed the `ageing` entry, and unlike that
        # one it cannot be bought by shrinking the sweep, because the sweep's
        # ends are now the book's.
        "collapsed_runs": ((-20, -19),),
        "saturates_below": -19,
        "saturates_above": None,
        # AND ITS UPPER END IS A BOUND, NOT A BLINDNESS (grid-extent finding).
        # Past +86
        # the company dates nothing at all before `as_of`, so the dimension
        # publishes no reading rather than a repeated one. `None != baseline`
        # would otherwise score an instrument that has STOPPED as one that
        # resolved the company -- the fail-open D28 named and this register's
        # 21-day grid was too narrow to ever reach. Witnessed, not asserted:
        # the reading is absent exactly where the latency population is empty,
        # checked per seed (seed 23 still reads at +87 off a population of 1,
        # and the witness holds because it is a PAIR).
        "undefined_drifts": (87, 88),
        "undefined_witness_key": ("detection_latency", "n_latency_population"),
        "saturation_atom": "D28_the_detection_gap_is_quantised_by_this_books_placement",
        "saturation_atom_below": "D28_the_detection_gap_is_quantised_by_this_books_placement",
        "why": (
            "The one dimension that resolves this company to the DAY in both "
            "directions, because D23 gave it a DAILY candidate grid rather "
            "than one date per period. It is the evidence that the ageing "
            "blindness above is the population's placement and not something "
            "inherent to reading a company through this wall -- and it is the "
            "entry this register cannot do without: an all-blind register is "
            "an excuse, not a control. Its own tail is declared above: the "
            "day-resolution runs out at -19d, where every debt is dated before "
            "the earliest candidate the detector has."
        ),
    },
    "belief": {
        "drift": "organ_terms_drift_days",
        "in_causal_path": False,
        "invisible_drifts": (),
        "visible_drifts": (),
        "collapsed_pairs": (),
        "structural": True,
        "debt_atom": None,
        "exercised_by": "HEADLINE_DIRECTION_COVERAGE",
        # ITS OWN GRADED KNOB (atom D27, Expert Hour #9). Until this existed,
        # `exercised_by` above was the ENTIRE evidence for this entry -- and an
        # indiscriminate degenerate is the LARGEST error there is, so it
        # established non-inertness and measured no resolution whatever. Both
        # belief dimensions were off-path for the register's single drift, so
        # two of five published dimensions had no measured resolution at all.
        "own_drift": "organ_failure_window_drift_days",
        # RE-DERIVED AT THE ORGAN'S OWN DEFAULT (atom D27, 2026-10-03), on the
        # book-derived memory grid, n=300, seeds 7/11/23 (FRAME sections 14.2,
        # 15.2). At the old 400 origin this entry declared a blind band from
        # -308 to infinity with the scored company inside it; at 90 the band is
        # EMPTY -- no drift near the scored company is invisible on every seed.
        "own_invisible_drifts": (),
        # -60 is the first drift outside the low saturated run [-90, -61] (the
        # same reason -370 replaced -380 at the old origin, atom D29), and -4
        # is the readable floor below.
        "own_visible_drifts": (-60, -45, -30, -4),
        "own_debt_atom": "D27_belief_window_saturates_on_this_book",
        # (2, 3) is the never-forgets run: 2 is seed 11/23's oldest failure
        # (92d) minus the window, and 3 the witness point `book_memory_grid`
        # adds above it so a run of two can be seen at all (FRAME 9.3).
        "own_collapsed_runs": (
            (-90, -61), (-48, -47, -46), (-23, -22), (-21, -20), (2, 3),
        ),
        "own_saturates_below": -61,
        "own_saturates_above": 2,
        # Both edges are the large-n asymptote of a quantity the draw size
        # moves (atom D30): the span is read off OBSERVED failures, and one has
        # to land on the extreme invoice for the span to reach it.
        "own_saturation_scope": {
            "atom": "D30_the_belief_band_is_this_books_length",
            "n_customers": 300,
            "seeds": (7, 11, 23),
        },
        "own_draw_size_axis": {
            "atom": "D30_the_belief_band_is_this_books_length",
            # 17 is RE-DERIVED on every run by
            # `measure_belief_axis_null_control_floor`, and
            # `check_belief_axis_floor_is_derived` fires if this tuple's
            # smallest n is anything else -- a floor pushed up until the band
            # comes true, or one admitting books where the sweep moves the law.
            "n_customers": (17, 24, 40, 60, 120, 300, 600, 1200),
            "seeds": (7, 11, 23),
            # The origin move shifts both ranges and moves neither the floor
            # (17) nor the invoice span (30, 92): the law is the book's, the
            # coordinate is the company's (FRAME 16.1).
            "above_edge_range": (-23, 2),
            "below_edge_range": (-61, -32),
            # THE NULL CONTROL: the INVOICE-side span must NOT move along this
            # axis, or the sweep is moving the law rather than the sample.
            "invoice_span_invariant": (30, 92),
            # Searched inclusive; the checker refuses a range whose bottom
            # already satisfies the null control (a search that starts above
            # the break returns its own starting point).
            "floor_probe_range": (10, 30),
        },
        "own_saturation_atom": "D27_belief_window_saturates_on_this_book",
        # TWO TAILS, TWO OWNERS. Below: `as_of` sits AS_OF_BUFFER_DAYS past the
        # last event, so nothing is young enough to survive a short memory
        # (D29). Above: the book stops at 92 days because of the harness
        # calendar, not the company (D30); `_check_edge_owners_are_censused`
        # refuses an owner outside SCENARIO_CONSTANT_CENSUS.
        "own_saturation_atom_below": "D29_the_as_of_buffer_floors_the_memory_grid",
        "own_saturation_atom_above": "D30_the_belief_band_is_this_books_length",
        # THIS FIGURE'S OWN RESOLUTION (atom D33), through its own shipped
        # scorer at the 4dp every consumer renders: 4 days (310 at the old
        # origin). Bit-equality agrees.
        "own_readable_resolution_floor_days": 4,
        "own_bit_equality_floor_days": 4,
        "own_floor_predicate_atom": None,
        "own_why": (
            "READABLE AT THE SCORED COMPANY: a 4-day memory error moves this "
            "figure on every seed. The harness builds the company at the "
            "organ's own shipped default (90d) against a book whose oldest "
            "observed failure is 91/92/92d old at `as_of`, so the company "
            "forgets the oldest failures and a longer or shorter memory "
            "publishes a different number. Until 2026-10-03 it was built at "
            "400d, every window from 92d to infinity published one figure, "
            "and this dimension could not tell the scored company from one "
            "that never forgets (atom D27). The band is still bounded both "
            "ways by the harness: every memory of 29 days or less counts "
            "nothing (AS_OF_BUFFER_DAYS, atom D29) and every memory from the "
            "oldest failure up counts everything (the book's length, atom "
            "D30), and the interior collapses ({-48,-47,-46}, {-23,-22}, "
            "{-21,-20}) are window values where this book has no event."
        ),
        "why": (
            "OFF PATH FOR THE TERMS DRIFT -- which is a claim about the "
            "ORGAN's inputs, not an exemption, and (since D27) no longer the "
            "whole entry: see `own_drift` for the graded knob that DOES reach "
            "this organ and the band it measured. "
            "`PaymentObservationConsumer._arrears_risk_belief` "
            "counts observed DD/rail FAILURE EVENTS and never reads the "
            "ledger's dating, so no terms drift can reach it -- measured "
            "unmoved at every drift on every seed, including drifts that take "
            "the detection dimension to its flag-everything degenerate. An "
            "off-path entry is where D21's defect hid (a control that "
            "BELIEVED an exemption), so this one must name a probe that DOES "
            "move the dimension and have it measured -- its own indiscriminate "
            "degenerate, scored through its own shipped scorer."
        ),
    },
    "belief_population_mix": {
        "drift": "organ_terms_drift_days",
        "in_causal_path": False,
        "invisible_drifts": (),
        "visible_drifts": (),
        "collapsed_pairs": (),
        "structural": True,
        "debt_atom": None,
        "exercised_by": "HEADLINE_DIRECTION_COVERAGE",
        "own_drift": "organ_failure_window_drift_days",
        # RE-DERIVED AT THE ORGAN'S OWN DEFAULT with its sibling (atom D27).
        # -1 is invisible here on every seed while `belief` moves on one:
        # dropping the oldest events moves an account's tier without always
        # moving the population MIX. That is this dimension's own bluntness
        # (atom D19), and it is why the bands are per-entry.
        # PREPAYMENT CORRECTION 2026-10-08: own_invisible_drifts (-1,) -> (); own_collapsed_runs lose
        # (-1, 0) and (1, 2, 3) becomes (2, 3); own_saturates_above 1 -> 2. A
        # one-day shortening now moves the mix on every seed. Follows the
        # prepayment correction (the failure-event population changed).
        "own_invisible_drifts": (),
        "own_visible_drifts": (-60, -45, -30, -4),
        "own_debt_atom": "D27_belief_window_saturates_on_this_book",
        "own_collapsed_runs": (
            (-90, -61), (-23, -22), (2, 3),
        ),
        "own_saturates_below": -61,
        "own_saturates_above": 2,
        # SCOPED PER ENTRY because the edge is this dimension's own on the
        # n=300 book; the AXIS is shared, because both read the same
        # observed-failure span (atom D30).
        "own_saturation_scope": {
            "atom": "D30_the_belief_band_is_this_books_length",
            "n_customers": 300,
            "seeds": (7, 11, 23),
        },
        "own_draw_size_axis": {
            "atom": "D30_the_belief_band_is_this_books_length",
            # THE SAME DERIVED FLOOR: `check_belief_axis_floor_is_derived` puts
            # both entries on trial against one derivation.
            "n_customers": (17, 24, 40, 60, 120, 300, 600, 1200),
            "seeds": (7, 11, 23),
            "above_edge_range": (-23, 2),
            "below_edge_range": (-61, -32),
            "invoice_span_invariant": (30, 92),
            "floor_probe_range": (10, 30),
        },
        "own_saturation_atom": "D27_belief_window_saturates_on_this_book",
        "own_saturation_atom_below": "D29_the_as_of_buffer_floors_the_memory_grid",
        "own_saturation_atom_above": "D30_the_belief_band_is_this_books_length",
        # 4 days, and bit-equality agrees. At the old 400 origin this read 314
        # against a bit-equality 312 -- a 1.4e-17 wobble counted as resolution
        # because the only drifts reaching the figure were 310 days out -- and
        # this entry named D33 as its predicate atom. At the organ default the
        # wobble is nowhere near the floor and the two predicates agree, so
        # D33's witness on this pair does not survive the reshape (FRAME 15.3).
        "own_readable_resolution_floor_days": 4,
        "own_bit_equality_floor_days": 4,
        "own_floor_predicate_atom": None,
        "own_why": (
            "READABLE AT THE SCORED COMPANY for the same reason as `belief`, "
            "and a step blunter: it is the same labels under a distribution "
            "distance (atom D19), so it needs dropped events to move the "
            "population MIX, not merely one account's tier -- a one-day "
            "shortening moves `belief` on one seed and this figure on none. "
            "Both resolve a 4-day memory error on every seed. It saturates "
            "BELOW at the same -61d for the same AS_OF_BUFFER_DAYS reason "
            "(atom D29), and ABOVE at +1, a day before its sibling."
        ),
        "why": (
            "OFF PATH FOR THE TERMS DRIFT for the same organ reason as "
            "`belief` -- it is the same labels under a distribution distance "
            "(atom D19). Its exercising probe is the one that separated the "
            "two dimensions in the first place: the indiscriminate degenerate "
            "moves it, a per-case permutation deliberately does not. Its "
            "graded resolution is measured against `own_drift`, as D27 "
            "requires of every off-path entry."
        ),
    },
}


def measure_dimension_drift_resolution(
    *,
    n_customers: int = 300,
    seeds: Sequence[int] = RESOLUTION_SEEDS,
    register: Optional[Dict[str, Dict[str, object]]] = None,
    runner: Optional[Callable[[int, int], Dict[str, object]]] = None,
) -> Dict[str, Dict[str, object]]:
    """MEASURE `DIMENSION_DRIFT_RESOLUTION` rather than trust it: re-score the
    SAME population against a counterfactual COMPANY holding the wrong payment
    terms, and record which drifts each published dimension's OWN shipped
    scorer actually saw.

    Returns {dimension: {"by_seed", "unmoved", "moved", "collapses",
    "probe_bit", "exercised", "seeds"}} where `unmoved`/`moved` are the drifts
    that behaved that way on EVERY measured seed -- the register's claims are
    structural (they follow from the scenario calendar), so a band that holds
    on one seed and not another is a claim this register must refuse.

    `probe_bit` is the vacuity guard on the probe ITSELF: the counterfactual
    company must move SOMETHING somewhere, or every invisibility declaration in
    the register is being handed a free pass by a drift parameter that has
    silently stopped drifting -- the fail-silent shape this instrument has now
    produced six times, twice inside the control written to close the previous
    one.
    """
    register = DIMENSION_DRIFT_RESOLUTION if register is None else register
    # THE GRID IS THE BOOK'S, AND THE DECLARATIONS ARE ONLY UNIONED IN (atom
    # D28). Deriving it from the register meant the exactness rule was applied
    # exactly where the band had already answered; the declared drifts stay in
    # the union so a declaration OUTSIDE the grid is still scored rather than
    # skipped into a free pass.
    #
    # BUILT FROM THE POPULATION, NOT FROM A CONSTANT (grid-extent finding).
    # The extent is
    # a property of THIS book's dates, so it is read off the drawn scenario --
    # via `_resolution_population` and never via `runner`, because a test may
    # inject a runner and the grid must not become whatever the runner felt
    # like answering. The union across seeds is deliberate: one grid for all
    # seeds keeps the all-seed intersection below comparing like with like,
    # and a seed whose book is shorter simply saturates earlier on it.
    grid: set = set()
    for s in seeds:
        recs, _cons, _ledger, as_of = _resolution_population(n_customers, s)
        grid |= set(dense_drift_grid(recs, as_of))
    drifts = sorted(
        grid
        | {0}
        | {k for e in register.values()
           for k in tuple(e["invisible_drifts"]) + tuple(e["visible_drifts"])}
        | {k for e in register.values()
           for pair in tuple(e.get("collapsed_pairs") or ()) for k in pair}
    )
    if runner is None:
        def runner(seed: int, k: int) -> Dict[str, object]:
            # ONE population per seed, re-scored per drift: the counterfactual
            # is a different COMPANY over the same world, never a different
            # world (R13). Cached per (n, seed, k) because the dense grid is
            # swept by several controls and by the CLI in one process.
            key = (n_customers, seed, k)
            if key not in _RESOLUTION_SCORES:
                recs, cons, _ledger, as_of = _resolution_population(
                    n_customers, seed)
                _RESOLUTION_SCORES[key] = score_triad(
                    recs, cons, as_of, organ_terms_drift_days=k)
            return _RESOLUTION_SCORES[key]

    scored = {(s, k): runner(s, k) for s in seeds for k in drifts}
    dims = published_dimensions(scored[(seeds[0], 0)])
    out: Dict[str, Dict[str, object]] = {}
    any_movement = False
    for dim in dims:
        by_seed: Dict[int, Dict[str, object]] = {}
        for s in seeds:
            base = scored[(s, 0)][dim].gap
            by_drift = {k: scored[(s, k)][dim].gap for k in drifts if k != 0}
            by_seed[s] = {
                "baseline": base,
                "by_drift": by_drift,
                "moved": sorted(k for k, v in by_drift.items()
                                if not _same_reading(v, base)),
                "unmoved": sorted(k for k, v in by_drift.items()
                                  if _same_reading(v, base)),
            }
        moved = sorted(set.intersection(
            *[set(by_seed[s]["moved"]) for s in seeds]))
        unmoved = sorted(set.intersection(
            *[set(by_seed[s]["unmoved"]) for s in seeds]))
        any_movement = any_movement or bool(moved)
        runs = _measure_collapse_runs(by_seed, drifts, seeds)
        # THE WITNESS FOR AN ABSENT READING (grid-extent finding), the sibling
        # register's
        # shape brought over. `_check_saturation_and_collapse` has required
        # since D31 that a declared `undefined_drifts` be witnessed by the
        # population it was read over being EMPTY -- an absent reading is a
        # BOUND only while there is nothing left to read, and an instrument
        # that stopped for any other reason is the thing worth failing on.
        # This register never supplied the witness because its 21-day grid
        # never reached a drift that empties a population; the book's own
        # extent does (`detection_latency` dates nothing at +87/+88).
        wit_key = (register.get(dim) or {}).get("undefined_witness_key")
        witness: Dict[int, tuple] = {}
        if wit_key:
            wit_dim, comp = str(wit_key[0]), str(wit_key[1])
            witness = {
                k: tuple(
                    (_is_undefined_reading(
                        by_seed[s]["by_drift"][k] if k != 0
                        else by_seed[s]["baseline"]),
                     scored[(s, k)][wit_dim].components.get(comp))
                    for s in seeds)
                for k in runs["undefined_readings"]
            }
        out[dim] = {
            "seeds": tuple(seeds),
            "drifts": tuple(drifts),
            "by_seed": by_seed,
            "moved": moved,
            "unmoved": unmoved,
            "exercised": None,
            "undefined_witness": witness,
            **runs,
        }
    for dim in dims:
        out[dim]["collapses"] = {
            pair: _collapse_state(out[dim], pair)
            for pair in tuple(
                (register.get(dim) or {}).get("collapsed_pairs") or ())
            if _collapse_state(out[dim], pair) is not None
        }
    # THE OFF-PATH ENTRIES' OTHER PROBE, measured rather than believed: a
    # dimension nothing in this register can move must still be moved by
    # SOMETHING, or its entry is an exemption no evidence can ever remove.
    hdc = measure_headline_direction_coverage(scored[(seeds[0], 0)])
    for dim, row in out.items():
        row["probe_bit"] = any_movement
        named = (register.get(dim) or {}).get("exercised_by")
        if named == "HEADLINE_DIRECTION_COVERAGE" and dim in hdc:
            row["exercised"] = bool(hdc[dim].get("distinguishes"))
    return out


def _resolution_population(n_customers: int, seed: int):
    """One built scenario per (n, seed), cached: the resolution sweep re-scores
    the SAME population once per drift, and rebuilding it per drift would make
    a slow control slower without changing a single number."""
    key = (n_customers, seed)
    if key not in _RESOLUTION_POPULATIONS:
        _RESOLUTION_POPULATIONS[key] = build_scenario(n_customers, seed=seed)
    return _RESOLUTION_POPULATIONS[key]


_RESOLUTION_POPULATIONS: Dict[tuple, tuple] = {}
_RESOLUTION_SCORES: Dict[tuple, Dict[str, object]] = {}
# The memory sweep BUILDS a company per drift, so its cache holds the world it
# was built over too -- the R13 fingerprint is taken off it (atom D29).
_OWN_RESOLUTION_SCORES: Dict[tuple, tuple] = {}


def _measure_collapse_runs(by_seed: Dict[int, Dict[str, object]],
                           drifts: Sequence[int],
                           seeds: Sequence[int]) -> Dict[str, object]:
    """WHERE THIS DIMENSION STOPS TELLING TWO COMPANIES APART, derived from the
    readings rather than from anybody's declaration (atom D28).

    A COLLAPSED RUN is any group of two or more counterfactual companies on the
    swept grid whose readings are bit-identical ON EVERY SEED -- the register's
    claims are structural, so a coincidence on one seed is not one of these. A
    run touching an END of the grid is SATURATION: resolution has stopped in
    that tail and every company further out reads the same, which is the shape
    D27 found on the belief window and could only ask of an off-path entry.

    `undefined_readings` is the fail-open this measurement would otherwise
    have: a dimension whose population empties under a drift publishes no
    number, and "no number != baseline" reads as MOVEMENT -- an instrument that
    has stopped reading at all, counted as resolution.

    THE GUARD'S SUBJECT IS EVERY ABSENT READING, not `None` alone (2026-08-17).
    It tested `is None` for its first nine months, and NaN is the other value a
    stopped instrument publishes -- so a NaN reading walked straight through the
    guard written to catch exactly it. `_is_undefined_reading` is now the one
    definition, shared with `_collapse_state`, which used to disagree with this
    function about NaN in the opposite direction.
    """
    def reading(s: int, k: int):
        return by_seed[s]["baseline"] if k == 0 else by_seed[s]["by_drift"][k]

    ks = sorted(drifts)
    undefined = tuple(k for k in ks
                      if any(_is_undefined_reading(reading(s, k))
                             for s in seeds))
    groups: Dict[tuple, List[int]] = {}
    for k in ks:
        # `_reading_key`, NOT `repr()`: the two differed on `-0.0` (repr splits
        # one company into two) and the sole reason `repr()` was ever used here
        # -- that a raw float key cannot group a NaN with itself -- is now
        # handled inside the shared key.
        groups.setdefault(tuple(_reading_key(reading(s, k)) for s in seeds),
                          []).append(k)
    runs = tuple(sorted(tuple(v) for v in groups.values() if len(v) > 1))
    lo, hi = ks[0], ks[-1]
    return {
        "collapsed_runs": runs,
        "saturates_below": next((max(r) for r in runs if lo in r), None),
        "saturates_above": next((min(r) for r in runs if hi in r), None),
        "undefined_readings": undefined,
    }


def _collapse_state(row: Dict[str, object], pair: Tuple[int, int]):
    """Whether a declared pair of counterfactual companies really do publish ONE
    reading, on EVERY measured seed -- re-derived from the raw per-seed readings.
    `None` where either member was never scored, OR where either member's
    reading is UNDEFINED on any seat -- an absent measurement cannot witness a
    collapse or a distinction, and before 2026-08-17 this function answered
    `collapsed: False, distinct_from_baseline: True` for a pair reading
    (nan, nan): the D28 fail-open, arriving through the one value the guard did
    not name, while `_measure_collapse_runs` called the same pair collapsed."""
    states = []
    for s in row["seeds"]:
        readings = {**row["by_seed"][s]["by_drift"],
                    0: row["by_seed"][s]["baseline"]}
        if pair[0] not in readings or pair[1] not in readings:
            return None
        if any(_is_undefined_reading(readings[p]) for p in pair) \
                or _is_undefined_reading(row["by_seed"][s]["baseline"]):
            return None
        states.append((_same_reading(readings[pair[0]], readings[pair[1]]),
                       not _same_reading(readings[pair[0]],
                                         row["by_seed"][s]["baseline"]),
                       (readings[pair[0]], readings[pair[1]])))
    return {
        "collapsed": all(s[0] for s in states),
        "distinct_from_baseline": all(s[1] for s in states),
        "readings": states[0][2],
    }


def check_dimension_drift_resolution(
    measured: Dict[str, Dict[str, object]],
    register: Optional[Dict[str, Dict[str, object]]] = None,
) -> List[str]:
    """Put every `DIMENSION_DRIFT_RESOLUTION` declaration on trial against the
    measurement and return the VIOLATIONS (empty = the register is honest).

    The keyset is DERIVED, so the two ways a register stops describing the code
    both RAISE rather than passing quietly: a dimension published with no entry
    would be swept by nothing (how this class escaped D23's register), and an
    entry for a dimension nobody publishes reads exactly like a clean one.
    """
    register = DIMENSION_DRIFT_RESOLUTION if register is None else register
    missing = sorted(set(measured) - set(register))
    if missing:
        raise AssertionError(
            f"published dimensions with no DIMENSION_DRIFT_RESOLUTION entry: "
            f"{missing} -- a dimension nothing sweeps is exactly how this class "
            "escaped the register before it"
        )
    orphan = sorted(set(register) - set(measured))
    if orphan:
        raise AssertionError(
            f"DIMENSION_DRIFT_RESOLUTION entries for dimensions nobody "
            f"publishes: {orphan} -- an unreachable register entry reads like a "
            "clean one"
        )
    violations: List[str] = []
    for dim in sorted(measured):
        row, entry = measured[dim], register[dim]
        if not row["probe_bit"]:
            violations.append(
                f"{dim}: the terms-drift probe moved NOTHING anywhere in the "
                "register -- an inert counterfactual company cannot evidence "
                "either a blindness or a resolution"
            )
        if not entry["in_causal_path"]:
            violations.extend(_check_off_path_entry(dim, row, entry))
        else:
            violations.extend(_check_on_path_entry(dim, row, entry))
    violations.extend(_check_register_is_differential(register))
    return violations


def _check_off_path_entry(dim: str, row: Dict[str, object],
                          entry: Dict[str, object]) -> List[str]:
    """An entry claiming the drift has no causal route to this dimension's
    organ. It is the EXEMPTION shape D21 hid behind for five Hours, so it earns
    three rules of its own: the claim must still be false-ifiable by
    measurement, the dimension must be moved by SOMETHING, and -- since atom
    D27 -- it must name a GRADED knob on its own organ path and have the band
    measured. The third rule is the one this state was missing: `exercised_by`
    names an INDISCRIMINATE DEGENERATE, the largest error there is, so it
    proves non-inertness and measures no resolution at all. Two of five
    published dimensions sat in this state, and when the graded knob was
    finally built one of them turned out to be unbounded-blind with the
    shipped company 308 days inside its own blind band."""
    out: List[str] = []
    if row["moved"]:
        out.append(
            f"{dim}: declared OFF the drift's causal path but drifts "
            f"{row['moved']} moved it -- the entry has rotted; "
            "re-derive it as an on-path entry with a measured band"
        )
    if not entry.get("exercised_by"):
        out.append(
            f"{dim}: declared off-path and names no `exercised_by` "
            "probe -- a dimension nothing in this repo can move is "
            "unfalsifiable, not exempt"
        )
    elif row["exercised"] is not True:
        out.append(
            f"{dim}: its declared `exercised_by` probe "
            f"({entry['exercised_by']}) did NOT move it "
            f"(exercised={row['exercised']!r}) -- the exemption is "
            "believed, which is the shape D21 hid behind"
        )
    if not entry.get("own_drift"):
        out.append(
            f"{dim}: declared off-path and names no `own_drift` -- an "
            "indiscriminate degenerate establishes that the dimension is not "
            "inert and measures NO resolution; name the graded counterfactual "
            "company on this dimension's own organ path (atom D27)"
        )
    return out


# ---------------------------------------------------------------------------
# THE OFF-PATH ENTRIES' OWN GRADED KNOB (atom D27, H27 Expert Hour #9)
# ---------------------------------------------------------------------------
# THE CLASS, one state wider than D25's. `DIMENSION_DRIFT_RESOLUTION` asks what
# the SMALLEST company error each published dimension can see, and answers it
# for the dimensions the register's single drift happens to reach. The other
# state -- OFF PATH -- was allowed to discharge itself with `exercised_by`, a
# BINARY reading against an indiscriminate degenerate: it says the dimension
# is not inert and says nothing whatever about resolution. Both belief
# dimensions sat there, so 2 of 5 published dimensions had no measured
# resolution, and the hole was in the shape the register was built to close.
#
# So an off-path entry now owes the same graded band as an on-path one, against
# a knob that reaches ITS organ. The measurement is DIFFERENTIAL on purpose:
# the knob must move the dimensions that declare it and NOT the ones that do
# not, which is what makes it evidence about this organ rather than a second
# global perturbation. And because a memory window is a CONSTRUCTOR argument,
# the counterfactual company must be BUILT rather than re-scored -- so the
# world it is built over is compared record by record against the undrifted
# one, and an entry whose world moved is refused (R13: a second company, never
# a second world).
# ---------------------------------------------------------------------------


def measure_own_drift_resolution(
    *,
    n_customers: int = 300,
    seeds: Sequence[int] = RESOLUTION_SEEDS,
    register: Optional[Dict[str, Dict[str, object]]] = None,
    runner: Optional[Callable[[str, int, int], tuple]] = None,
) -> Dict[str, Dict[str, object]]:
    """MEASURE every `own_drift` declaration in the register rather than trust
    it: build the counterfactual COMPANY each off-path dimension names, re-score
    the same world, and record which graded drifts that dimension's OWN shipped
    scorer actually saw.

    Returns {dimension: {...}} for every entry declaring an `own_drift`, plus
    the differential (`off_target`: dimensions that moved under a knob they do
    not declare) and the world-invariance witness.

    THE GRID IS THE BOOK'S (atom D29). D28 fixed that for the terms sweep and
    left this half building its grid from `own_invisible_drifts |
    own_visible_drifts` -- the register asked exactly where it had already
    answered, so D27's saturation edge was a property of where D27 swept. The
    declarations are still UNIONED IN so a declaration outside the grid is
    scored rather than skipped into a free pass; they no longer DEFINE it."""
    register = DIMENSION_DRIFT_RESOLUTION if register is None else register
    knobs: Dict[str, List[int]] = {}
    for entry in register.values():
        knob = entry.get("own_drift")
        if not knob:
            continue
        drifts = knobs.setdefault(str(knob), [0])
        for k in (tuple(entry.get("own_invisible_drifts") or ())
                  + tuple(entry.get("own_visible_drifts") or ())):
            if k not in drifts:
                drifts.append(int(k))
    if runner is None:
        def runner(knob: str, seed: int, k: int) -> tuple:
            # Cached per (n, seed, knob, k): the CLI and several controls sweep
            # the same book-derived grid inside one process, and a company is
            # BUILT per drift here (the window is a constructor argument).
            # `k` is a drift FROM the origin, so the origin is in the key: a
            # process that substitutes it (the D27 flip is measured that way)
            # must not be handed the company built at the old one.
            key = (n_customers, seed, knob, k, DD_FAILURE_WINDOW_DAYS)
            if key not in _OWN_RESOLUTION_SCORES:
                recs, cons, _ledger, as_of = build_scenario(
                    n_customers, seed=seed, **{knob: k})
                _OWN_RESOLUTION_SCORES[key] = (
                    recs, score_triad(recs, cons, as_of), as_of)
            return _OWN_RESOLUTION_SCORES[key]

    out: Dict[str, Dict[str, object]] = {}
    for knob, drifts in knobs.items():
        if knob not in OWN_DRIFT_BOOK_GRIDS:
            raise AssertionError(
                f"`{knob}` has no book-derived grid in OWN_DRIFT_BOOK_GRIDS -- "
                "falling back to the register's own declarations is the atom "
                "D29 defect itself, so this raises rather than measuring the "
                "band exactly where the band already answered"
            )
        # THE UNDRIFTED COMPANY FIRST, because the grid is a property of the
        # book it will be swept over and nothing else knows the event ages.
        scored: Dict[tuple, tuple] = {
            (s, 0): runner(knob, s, 0) for s in seeds}
        grid: set = set(drifts)
        for s in seeds:
            grid |= set(OWN_DRIFT_BOOK_GRIDS[knob](
                scored[(s, 0)][0], scored[(s, 0)][2]))
        drifts = sorted(grid)
        scored.update({(s, k): runner(knob, s, k)
                       for s in seeds for k in drifts if k != 0})
        dims = published_dimensions(scored[(seeds[0], 0)][1])
        # R13 WITNESS. A knob that moved the WORLD would make every reading
        # below a comparison between two different books, and the whole point
        # of a counterfactual COMPANY is that it does not.
        world_identical = all(
            _world_fingerprint(scored[(s, k)][0])
            == _world_fingerprint(scored[(s, 0)][0])
            for s in seeds for k in drifts)
        moved_any: Dict[str, List[int]] = {}
        for dim in dims:
            by_seed: Dict[int, Dict[str, object]] = {}
            for s in seeds:
                base = scored[(s, 0)][1][dim].gap
                by_drift = {k: scored[(s, k)][1][dim].gap
                            for k in drifts if k != 0}
                by_seed[s] = {
                    "baseline": base,
                    "by_drift": by_drift,
                    "moved": sorted(k for k, v in by_drift.items()
                                    if not _same_reading(v, base)),
                    "unmoved": sorted(k for k, v in by_drift.items()
                                      if _same_reading(v, base)),
                }
            moved = sorted(set.intersection(
                *[set(by_seed[s]["moved"]) for s in seeds]))
            unmoved = sorted(set.intersection(
                *[set(by_seed[s]["unmoved"]) for s in seeds]))
            moved_any[dim] = sorted(
                {k for s in seeds for k in by_seed[s]["moved"]})
            if (register.get(dim) or {}).get("own_drift") != knob:
                continue
            out[dim] = {
                "knob": knob,
                "seeds": tuple(seeds),
                "drifts": tuple(drifts),
                "by_seed": by_seed,
                "moved": moved,
                "unmoved": unmoved,
                "world_identical": world_identical,
                # The book's own prediction, taken on the UNDRIFTED company --
                # the claim the sweep is cross-checked against.
                "book": measure_belief_window_resolution(
                    scored[(seeds[0], 0)][0], scored[(seeds[0], 0)][2]),
                # AND ON EVERY SEED (atom D29). Both saturation edges are
                # all-seed claims, so predicting them from one seed's book
                # would make the cross-check depend on which seed came first.
                "books": {s: measure_belief_window_resolution(
                    scored[(s, 0)][0], scored[(s, 0)][2]) for s in seeds},
                # atom D28: the same collapse/saturation measurement the terms
                # grid gets, so the shared checker has something to try here.
                **_measure_collapse_runs(by_seed, drifts, seeds),
            }
        for dim in out:
            if out[dim]["knob"] != knob:
                continue
            # THE DIFFERENTIAL. A knob that moves everything is a second global
            # perturbation, not evidence about one organ.
            out[dim]["off_target"] = {
                d: moved_any[d] for d in dims
                if (register.get(d) or {}).get("own_drift") != knob
                and moved_any[d]
            }
            out[dim]["probe_bit"] = any(moved_any[d] for d in dims)
    return out


def _world_fingerprint(records: Sequence["PeriodRecord"]) -> tuple:
    """The TRUTH side, reduced to a comparable value. Every field the scorers
    read off a `PeriodRecord`, so a counterfactual company that quietly moved
    the world cannot come out equal here."""
    return tuple(sorted(
        (r.customer_id, r.period_index, r.result, r.issue_date, r.due_date,
         r.invoice_ref, r.payment_method, r.days_late)
        for r in records))


def check_own_drift_resolution(
    measured: Dict[str, Dict[str, object]],
    register: Optional[Dict[str, Dict[str, object]]] = None,
) -> List[str]:
    """Put every `own_drift` declaration on trial against the measurement and
    return the VIOLATIONS (empty = the register is honest about what its
    off-path dimensions can resolve)."""
    register = DIMENSION_DRIFT_RESOLUTION if register is None else register
    declared = {d for d, e in register.items() if e.get("own_drift")}
    missing = sorted(declared - set(measured))
    if missing:
        raise AssertionError(
            f"dimensions declaring an `own_drift` that were never measured: "
            f"{missing} -- an unmeasured band reads exactly like a clean one, "
            "which is the fail-silent shape this register exists to refuse"
        )
    orphan = sorted(set(measured) - declared)
    if orphan:
        raise AssertionError(
            f"own-drift measurements for dimensions declaring no `own_drift`: "
            f"{orphan}"
        )
    violations: List[str] = []
    for dim in sorted(measured):
        row, entry = measured[dim], register[dim]
        if not row.get("world_identical"):
            violations.append(
                f"{dim}: the `{row['knob']}` counterfactual CHANGED THE WORLD "
                "-- every reading under it compares two different books, so it "
                "evidences nothing about the company (R13)"
            )
        if not row.get("probe_bit"):
            violations.append(
                f"{dim}: the `{row['knob']}` probe moved NOTHING on any "
                "dimension -- an inert counterfactual company hands every "
                "invisibility declaration below it a free pass"
            )
        if row.get("off_target"):
            violations.append(
                f"{dim}: `{row['knob']}` also moved {sorted(row['off_target'])}"
                ", which do not declare it -- a knob that moves dimensions off "
                "its own organ path is a second global perturbation, not "
                "evidence about this one"
            )
        violations.extend(_check_own_band(dim, row, entry))
    return violations


def _check_own_band(dim: str, row: Dict[str, object],
                    entry: Dict[str, object]) -> List[str]:
    """The declared graded band, on trial -- the same EXACTNESS rule the
    on-path entries earned in D25 (a band that may only shrink is the decay the
    register exists to stop), plus the two rules an off-path entry needs."""
    out: List[str] = []
    swept = set(row["drifts"])
    for k in (tuple(entry.get("own_invisible_drifts") or ())
              + tuple(entry.get("own_visible_drifts") or ())):
        if k not in swept:
            # A declaration checked against a reading nobody took passes for
            # the wrong reason -- the same hole `_check_declared_collapses`
            # names one control over.
            out.append(
                f"{dim}: memory drift {k:+d}d is declared but was never "
                "scored -- a declaration checked against readings nobody took"
            )
    for k in tuple(entry.get("own_invisible_drifts") or ()):
        if k in swept and k not in row["unmoved"]:
            seen = {s: (row["by_seed"][s]["baseline"],
                        row["by_seed"][s]["by_drift"][k]) for s in row["seeds"]}
            out.append(
                f"{dim}: memory drift {k:+d}d is declared INVISIBLE but moved "
                f"the reading on at least one seed ({seen}). If "
                f"{entry.get('own_debt_atom')} has landed, RE-DERIVE this band"
            )
    for k in tuple(entry.get("own_visible_drifts") or ()):
        if k in swept and k not in row["moved"]:
            out.append(
                f"{dim}: memory drift {k:+d}d is declared VISIBLE but left the "
                "reading where it was on at least one seed -- the dimension is "
                "blinder than this register admits"
            )
    undeclared = [k for k in row["unmoved"]
                  if k not in tuple(entry.get("own_invisible_drifts") or ())]
    if undeclared:
        out.append(
            f"{dim}: memory drifts {undeclared} were MEASURED invisible and "
            "are not declared -- the band understates the blindness, and the "
            "caveat that interpolates it publishes a narrower blind spot than "
            "the instrument has"
        )
    blind = tuple(entry.get("own_invisible_drifts") or ())
    if blind and not entry.get("own_debt_atom"):
        out.append(
            f"{dim}: declares a memory blindness with no `own_debt_atom` -- an "
            "unowned hole; name the atom that will close it"
        )
    if not blind and not tuple(entry.get("own_visible_drifts") or ()):
        out.append(
            f"{dim}: declares neither a memory blindness nor a drift it must "
            "see -- an entry that cannot fail either way"
        )
    # THE SHARED RULE (atom D28). This is the same function the on-path entries
    # go through -- there is only one of it, so a saturation rule can no longer
    # exist on one side of `in_causal_path` and not the other.
    out.extend(_check_saturation_and_collapse(dim, row, entry, "own_"))
    # UNBOUNDED ABOVE is its own rule, and it is the D27 defect itself: a
    # blindness declared only over the drifts somebody happened to sweep reads
    # as a bounded band. If a POSITIVE drift is invisible, the parameter is
    # saturated and EVERY larger one is invisible too -- to infinity -- so the
    # band must say so and the book must agree.
    if any(k > 0 for k in blind):
        book = row.get("book") or {}
        if book.get("saturated") is not True:
            out.append(
                f"{dim}: declares a POSITIVE memory drift invisible (band "
                f"{list(blind)}) while the book predicts saturated="
                f"{book.get('saturated')!r} -- the sweep and the "
                "population-side predictor describe different instruments"
            )
        # THE CROSS-CHECK, in the direction the predictor can prove: no drift
        # that leaves the window above the oldest event may move the reading.
        headroom = book.get("headroom_days")
        if headroom is not None:
            for k in row["moved"]:
                if k >= -headroom:
                    out.append(
                        f"{dim}: memory drift {k:+d}d MOVED the reading while "
                        f"leaving {headroom + k}d of headroom above the "
                        f"oldest event ({book.get('oldest_event_age_days')}d)"
                        " -- no event changed side, so something other than "
                        "the window is reading this company's memory"
                    )
    out.extend(_check_book_predicts_both_edges(dim, row))
    return out


def _check_book_predicts_both_edges(dim: str,
                                    row: Dict[str, object]) -> List[str]:
    """BOTH saturation edges, predicted from the population and measured
    through the organ (atom D29) -- an independent pair, not a restatement.

    The predictor reads the WORLD's own event dates and the declared window; it
    never touches `_arrears_risk_belief` (asserted against its AST). The sweep
    re-scores the same book through the dimension's own shipped scorer. So a
    disagreement means one of the two is describing an instrument that is not
    there -- which is exactly how D27's `saturates_below = None` survived: no
    predictor existed for that edge to disagree with.

    Both edges are ALL-SEED claims, so the provable region is bounded by the
    tightest seed: no seed's counted set may change (`min` of the per-seed
    floors, `max` of the per-seed ceilings).

    The claim is ONE-DIRECTIONAL, like the predictor it comes from. Beyond the
    predicted edge NO event changes side, so a sweep that still reads movement
    there is reading something other than the window -- a violation. Inside it
    the dimension may saturate EARLIER (the dropped events did not move that
    particular statistic), which is a real, blinder reading and not a lie: it
    is measured, declared, and left to the register's exactness rule.
    """
    books = row.get("books") or {}
    if not books or any(b.get("saturated") is None for b in books.values()):
        return []
    out: List[str] = []
    for edge, key, agg, worse, label in (
        ("saturates_below", "predicted_saturates_below_drift", min, -1,
         "no event in this book is young enough to count"),
        ("saturates_above", "predicted_saturates_above_drift", max, +1,
         "no event in this book is old enough to fall out"),
    ):
        predicted = agg(b[key] for b in books.values())
        got = row.get(edge)
        if got is None:
            out.append(
                f"{dim}: the book proves resolution stops at {predicted:+d}d "
                f"({label} beyond it) and the sweep measured {edge}=None -- an "
                "unmeasured edge reads exactly like an absent one, which is "
                "how D27 declared a bounded band on a book that saturates"
            )
        elif (got - predicted) * worse > 0:
            out.append(
                f"{dim}: the sweep measured {edge}={got:+d}d and the book "
                f"proves it stops by {predicted:+d}d ({label} beyond it) -- so "
                "the reading moved where no event can change side, and "
                "something other than the memory window is reading this "
                "company"
            )
    return out


def _check_saturation_and_collapse(dim: str, row: Dict[str, object],
                                   entry: Dict[str, object],
                                   prefix: str) -> List[str]:
    """THE RULE THAT MUST NOT BE KEYED TO A REGISTER STATE (atom D28).

    D27 built the saturation rule and put it inside `_check_own_band`, which is
    reached only from `check_own_drift_resolution`, which iterates only the
    entries declaring an `own_drift` -- the OFF-PATH ones. So the register that
    refuses an unbounded-blind band off the causal path accepted one ON it, and
    `detection` had TWO saturated tails nobody had asked about. That is the
    same keying, in the control written to close the previous keying.

    This function is therefore called from BOTH checkers, once per entry, on
    the knob that actually reaches that entry's organ: the terms grid for an
    on-path entry (`prefix=""`), the entry's own graded knob for an off-path
    one (`prefix="own_"`). The rule cannot exist on one side and not the other
    because there is only one of it.

    Every collapse is DERIVED from the readings and must be declared EXACTLY --
    an undeclared collapse is the blindness the sparse grid hid, and a declared
    collapse the sweep cannot find is a debt entry outliving its debt.
    """
    out: List[str] = []
    # AN UNDEFINED READING IS A FAIL-OPEN UNLESS IT IS DECLARED AND WITNESSED
    # (atom D28, extended by D31). The rule was absolute because the two knobs
    # it ran on never emptied a population; the reconciliation knob does, at
    # the far end where no failure is detected before `as_of` at all. That is a
    # BOUND, and D24's distinction applies: a bound is only a bound with a
    # witness. So a declared region must be witnessed by the population itself
    # -- `reading is None` exactly where the population is empty -- and an
    # UNdeclared one is the fail-open it always was.
    undefined = tuple(row.get("undefined_readings") or ())
    declared_undefined = tuple(entry.get(f"{prefix}undefined_drifts") or ())
    undeclared = [k for k in undefined if k not in declared_undefined]
    if undeclared:
        out.append(
            f"{dim}: published NO reading at drifts "
            f"{undeclared} -- an absent reading compares "
            "unequal to the baseline and is therefore counted as RESOLUTION by "
            "every band below; an instrument that stopped reading is not one "
            "that saw the company move"
        )
    for k in declared_undefined:
        if k not in tuple(row.get("drifts") or (k,)):
            out.append(
                f"{dim}: declares NO reading at drift {k:+d}d and the sweep "
                "never scored it -- a declaration checked against readings "
                "nobody took is the D23 shape, one field over"
            )
        elif k not in undefined:
            out.append(
                f"{dim}: declares NO reading at drift {k:+d}d and the sweep "
                "read one -- a debt entry outliving its debt misleads worse "
                "than none; RE-DERIVE it"
            )
            continue
        witness = (row.get("undefined_witness") or {}).get(k)
        if not witness or not all(is_none == (pop == 0)
                                  for is_none, pop in witness):
            out.append(
                f"{dim}: declares NO reading at drift {k:+d}d and the witness "
                f"is {witness!r} -- an absent reading is a BOUND only while "
                "the population it was read over is empty; unwitnessed, it is "
                "an instrument that stopped for some other reason"
            )
    measured = {tuple(r) for r in (row.get("collapsed_runs") or ())}
    declared = {tuple(r) for r in (entry.get(f"{prefix}collapsed_runs") or ())}
    for run in sorted(measured - declared):
        out.append(
            f"{dim}: companies {list(run)} publish ONE bit-identical reading "
            "on every seed and the register declares no such collapse -- this "
            "is the blindness a grid derived from the register's own claims "
            "could not reach (atom D28)"
        )
    for run in sorted(declared - measured):
        out.append(
            f"{dim}: declares companies {list(run)} COLLAPSE and the sweep "
            "reads them apart -- a debt entry outliving its debt misleads "
            "worse than none; RE-DERIVE it"
        )
    for edge, label, worse in (("saturates_below", "BELOW", "shorter"),
                               ("saturates_above", "ABOVE", "longer")):
        got, said = row.get(edge), entry.get(f"{prefix}{edge}")
        if got != said:
            out.append(
                f"{dim}: measured {edge}={got!r} and declares {said!r} -- "
                f"resolution stops {label} that edge, so every company further "
                f"{worse} than it publishes ONE number and the register must "
                "say so"
            )
    # A DRIFT DECLARED SIGHTED THAT SITS INSIDE A COLLAPSED RUN (atom D29).
    # D28 saw this in prose -- "the -8 the old grid read as MOVED, as evidence
    # of resolution, sits inside the saturated tail" -- and built no rule, so
    # the same shape survived one register field over: `belief` declared -380d
    # VISIBLE while a company that forgets everything and one that remembers 20
    # days publish one number. Differing from the baseline is not resolution;
    # resolution is being told apart from your NEIGHBOURS.
    for k in tuple(entry.get(f"{prefix}visible_drifts") or ()):
        for run in sorted(measured):
            if k in run:
                out.append(
                    f"{dim}: drift {k:+d}d is declared VISIBLE and sits inside "
                    f"the collapsed run {list(run)} -- it differs from the "
                    "baseline but not from the companies beside it, so it "
                    "evidences no resolution; declare a drift the sweep reads "
                    "APART from its neighbours"
                )
                break
    saturated = (row.get("saturates_below") is not None
                 or row.get("saturates_above") is not None)
    if (measured or saturated) and not entry.get(f"{prefix}saturation_atom"):
        out.append(
            f"{dim}: has a measured collapse or saturation and names no "
            f"`{prefix}saturation_atom` -- an unowned hole; name the atom that "
            "will close it (and never the atom that owns a DIFFERENT residual "
            "of the same dimension)"
        )
    # AND AN OWNER PER EDGE (atom D29). One `saturation_atom` for both tails is
    # what made two holes with two different causes look like one: the belief
    # dimensions saturate ABOVE because the company's memory outruns the book
    # (D27) and BELOW because `as_of` sits a month past the last event (D29),
    # and a single field could only ever name one of them.
    for edge, field in (("saturates_below", f"{prefix}saturation_atom_below"),
                        ("saturates_above", f"{prefix}saturation_atom_above")):
        if row.get(edge) is not None and not entry.get(field):
            out.append(
                f"{dim}: measured {edge}={row[edge]!r} and names no `{field}` "
                "-- two tails can stop for two different reasons, so each "
                "names the atom that owns IT"
            )
    return out


def _check_on_path_entry(dim: str, row: Dict[str, object],
                         entry: Dict[str, object]) -> List[str]:
    """An entry the drift can actually reach: its declared band, its declared
    sight, and its declared collapses all go on trial against the readings."""
    out: List[str] = []
    for k in entry["invisible_drifts"]:
        if k not in row["unmoved"]:
            seen = {s: (row["by_seed"][s]["baseline"],
                        row["by_seed"][s]["by_drift"][k]) for s in row["seeds"]}
            out.append(
                f"{dim}: drift {k:+d}d is declared INVISIBLE but moved the "
                f"reading on at least one seed ({seen}). "
                f"If {entry['debt_atom']} has landed, RE-DERIVE this entry; "
                "a debt entry outliving its debt misleads worse than none"
            )
    for k in entry["visible_drifts"]:
        if k not in row["moved"]:
            out.append(
                f"{dim}: drift {k:+d}d is declared VISIBLE but left the "
                "reading where it was on at least one seed -- the "
                "dimension is blinder than this register admits"
            )
    # THE BAND MUST BE EXACT, NOT MERELY TRUE. Caught by this sweep on its own
    # first draft: with only the two rules above, UNDER-stating the blindness
    # passed silently -- drop -1 from the ageing band and every declaration
    # still held, while `ageing_resolution_caveat` (which interpolates the band)
    # went on publishing a narrower blind spot than the instrument has. A caveat
    # that can only shrink is the decay this register exists to stop.
    undeclared = [k for k in row["unmoved"]
                  if k not in tuple(entry["invisible_drifts"])]
    if undeclared:
        out.append(
            f"{dim}: drifts {undeclared} were MEASURED invisible and are "
            "not declared -- the band understates the blindness, and the "
            "caveat that interpolates it now publishes a narrower blind "
            "spot than the instrument has"
        )
    out.extend(_check_declared_collapses(dim, row, entry))
    # THE SAME RULE THE OFF-PATH ENTRIES GET, on this entry's own knob (atom
    # D28). It lived only on the other side of the register's `in_causal_path`
    # split until Expert Hour #10.
    out.extend(_check_saturation_and_collapse(dim, row, entry, ""))
    blind = bool(tuple(entry["invisible_drifts"])
                 or tuple(entry.get("collapsed_pairs") or ()))
    if blind and not entry["debt_atom"]:
        out.append(
            f"{dim}: declares a blindness with no `debt_atom` -- an "
            "unowned hole; name the atom that will close it"
        )
    if not blind and not tuple(entry["visible_drifts"]):
        out.append(
            f"{dim}: on-path and declares neither a blindness nor a drift "
            "it must see -- an entry that cannot fail either way"
        )
    return out


def _check_declared_collapses(dim: str, row: Dict[str, object],
                              entry: Dict[str, object]) -> List[str]:
    """Two DIFFERENT companies declared to publish ONE reading. Re-derived from
    the RAW readings rather than read out of the measurement's own summary, so a
    claim is never checked against a reading that was never taken: `measure` is
    told the register only to choose which drifts to score."""
    out: List[str] = []
    for pair in tuple(entry.get("collapsed_pairs") or ()):
        got = _collapse_state(row, pair)
        if got is None:
            out.append(
                f"{dim}: drifts {pair[0]:+d}d and {pair[1]:+d}d are "
                "declared to COLLAPSE but carry no usable reading -- either "
                "never scored, or scored to an UNDEFINED value (None or "
                "non-finite) on some seat. A declaration checked against "
                "readings nobody took, or against an instrument that had "
                "stopped reading"
            )
        elif not got.get("collapsed"):
            out.append(
                f"{dim}: drifts {pair[0]:+d}d and {pair[1]:+d}d are "
                f"declared to COLLAPSE to one reading but read "
                f"{got.get('readings')!r}. If {entry['debt_atom']} has "
                "landed, RE-DERIVE this entry"
            )
        elif not got.get("distinct_from_baseline"):
            out.append(
                f"{dim}: drifts {pair[0]:+d}d and {pair[1]:+d}d read the "
                "BASELINE -- that is an INVISIBILITY, not a collapse; "
                "declare it where the rule that checks it lives"
            )
    return out


def _interior_collapsed_runs(entry: Dict[str, object],
                             prefix: str = "") -> Tuple[tuple, ...]:
    """The declared collapses that are NOT one of this entry's own saturated
    tails (the grid-extent finding).

    A run whose far end IS the saturation edge is the tail itself -- the book
    running out, not the instrument going blind mid-range. Everything else is
    quantisation inside the readable region, which is the thing a reader
    quoting a movement needs to be told about.

    ONE DEFINITION, TWO CONSUMERS: `_check_register_is_differential` asks for
    an entry with none of these, and `detection_resolution_caveat` publishes
    the count and the list. They were separate expressions of the same idea
    until this atom, which is how a caveat and the rule that guards it drift
    apart.
    """
    lo = entry.get(f"{prefix}saturates_below")
    hi = entry.get(f"{prefix}saturates_above")
    return tuple(
        tuple(r) for r in tuple(entry.get(f"{prefix}collapsed_runs") or ())
        if not (lo is not None and max(r) == lo)
        and not (hi is not None and min(r) == hi)
    )


def _check_register_is_differential(
        register: Dict[str, Dict[str, object]]) -> List[str]:
    """All three declared states must be OCCUPIED. A register whose entries all
    land on one side is a blanket claim wearing a register's clothes -- it would
    pass whatever the instrument did."""
    kinds = {
        (bool(e["in_causal_path"]),
         bool(tuple(e["invisible_drifts"]) or tuple(e.get("collapsed_pairs") or ())))
        for e in register.values()
    }
    out: List[str] = []
    # ATOM D28's DIFFERENTIAL, RE-DERIVED ON THE BOOK'S OWN EXTENT (2026-08-13).
    # It is a different question from the three states below: those ask whether
    # the register's DECLARED kinds are all occupied, this asks whether the
    # sweep found any dimension it could not collapse. A register in which
    # every dimension is quantised everywhere is an "everything is quantised"
    # claim that would pass whatever the instrument did.
    #
    # D28 WROTE THIS RULE AS "an entry with no collapse ANYWHERE", and that
    # form was satisfiable only while the grid was too narrow to reach a tail.
    # Once the extent came from the book, every dimension saturated at the ends
    # -- necessarily, because past the last date the book contains there is
    # nothing left for a further day of company error to move -- and the rule
    # as written would have failed on a register that had just got MORE honest.
    # A control whose only satisfying state is an under-swept grid is a control
    # that rewards under-sweeping.
    #
    # So the witness is now INTERIOR resolution: some on-path dimension must
    # tell every pair of ADJACENT companies apart across its whole defined
    # interior, with its only collapses being its own saturated tails. That is
    # strictly stronger where the old rule was satisfiable at all, it survives
    # the honest grid, and it cannot be bought back by shrinking the sweep --
    # narrowing the grid turns interior collapses into edge runs, but the grid
    # is `dense_drift_grid`, derived from the book and AST-guarded against
    # reading this register.
    if not any(not _interior_collapsed_runs(e)
               for e in register.values() if e["in_causal_path"]):
        out.append(
            "register: every on-path dimension collapses somewhere INSIDE its "
            "own saturated tails -- with no entry that resolves adjacent "
            "companies apart across its interior, this is a blanket 'the "
            "instrument is quantised' claim and could not fail"
        )
    for want, label in (((True, True), "on-path and BLIND"),
                        ((True, False), "on-path and SIGHTED"),
                        ((False, False), "OFF-path")):
        if want not in kinds:
            out.append(
                f"register: no {label} entry -- with every entry on one side "
                "this is a blanket claim wearing a register's clothes, and it "
                "would pass whatever the instrument did"
            )
    return out


# ---------------------------------------------------------------------------
# AGEING RESOLUTION -- what THIS book can resolve, predicted from the book
# (atom D25_ageing_resolution_is_the_harness_calendar)
# ---------------------------------------------------------------------------
# THE POINT OF THE PREDICTOR, and why it is not the drift sweep again. The sweep
# above ANSWERS "did drift k move the reading" by re-scoring; it can only ever
# report on the drifts somebody thought to declare, and it needs the scorer to
# run. This predicts the same answer from the POPULATION and the TRUTH-SIDE
# BUCKET RULE alone -- no scorer, no consumer, no organ -- so the two are
# genuinely independent computations of one quantity and `check_ageing_
# resolution` can put them against each other (R15 independence: a checker
# derived from the thing it checks cannot fail).
#
# The arithmetic is the whole finding in three lines. The organ's dating drift
# `k` shifts what the COMPANY thinks each open invoice's age is (`k < 0` ->
# `age + |k|`, over-ageing; `k > 0` -> `age - k`, under-ageing) while the truth
# side ages from the world's own due date. An ordinal bucket headline changes
# only when some invoice's believed age crosses a bucket BOUNDARY. So the
# smallest company dating error this book can resolve is simply the smallest
# distance from any invoice to the next boundary -- in each direction.
#
# On the flat book that is 9 days one way and 1 the other, which is exactly the
# asymmetry Expert Hour #8 measured by re-scoring. That agreement, checked in
# both directions on both books, is what makes the predictor trustworthy enough
# to travel with a live population whose calendar nobody has swept.
AGEING_RESOLUTION_TARGET_DAYS = 1


def ageing_bucket_boundaries(max_days: int = 400) -> Tuple[int, ...]:
    """The days at which the TRUTH-side dating rule changes bucket, DERIVED by
    walking `truth_side_rule("ageing")` rather than hand-listed as (30, 60, 90).

    Hand-listing them would be the D21 tautology in miniature: an edit to the
    bucket rule would move the boundaries the resolution is measured against
    without moving this list, and the predictor would go on certifying a
    resolution the instrument no longer has."""
    rule = truth_side_rule("ageing")
    out: List[int] = []
    prev = rule(0)
    for d in range(1, max_days + 1):
        cur = rule(d)
        if cur != prev:
            out.append(d)
            prev = cur
    return tuple(out)


def measure_ageing_resolution(
    records: Sequence[PeriodRecord],
    as_of: date,
    boundaries: Optional[Sequence[int]] = None,
) -> Dict[str, object]:
    """The smallest company dating error THIS book's ageing headline could
    resolve, in each direction, predicted from the population alone.

    Returns `{"over_ageing_days", "under_ageing_days", "n_aged", "ages",
    "boundaries"}`. `over_ageing_days` is `k < 0` (the company believes every
    debt is older -- the direction that posts an early dunning letter);
    `under_ageing_days` is `k > 0`. Either is `None` where no invoice in the
    book has a boundary on that side at all, which is a book that cannot
    resolve ANY error in that direction -- distinct from a small number, and
    the callers must not silently read it as one (a fail-open None is the
    shape R15 names third)."""
    bounds = tuple(sorted(ageing_bucket_boundaries() if boundaries is None
                          else boundaries))
    # The set the ageing truth side actually ages: the failed invoices still
    # OWED at `as_of` (`score_triad` labels every other case "current" without
    # consulting a date, so no dating drift can move them across a boundary).
    # THE SCORER'S OWN PREDICATE, called rather than copied: a bare
    # `result == "failed"` here outlived the scorer's switch to `is_unpaid_at`
    # (471ab8960) and aged bills paid off later, which can only make the
    # predicted resolution FINER than the scored figure has -- the fail-open
    # direction for a caveat.
    ages = sorted((as_of - r.due_date).days
                  for r in records if r.is_unpaid_at(as_of))
    over: List[int] = []
    under: List[int] = []
    for a in ages:
        above = [b for b in bounds if b > a]
        if above:
            over.append(min(above) - a)
        at_or_below = [b for b in bounds if b <= a]
        if at_or_below:
            under.append(a - max(at_or_below) + 1)
    return {
        "over_ageing_days": min(over) if over else None,
        "under_ageing_days": min(under) if under else None,
        "n_aged": len(ages),
        "n_distinct_ages": len(set(ages)),
        "age_span_days": (max(ages) - min(ages)) if ages else None,
        "ages": tuple(sorted(set(ages))),
        "boundaries": bounds,
    }


def check_ageing_resolution(
    resolution: Dict[str, object],
    drift_measurement: Optional[Dict[str, Dict[str, object]]] = None,
    target_days: int = AGEING_RESOLUTION_TARGET_DAYS,
) -> List[str]:
    """Put the predicted resolution on trial and return the VIOLATIONS.

    Two rules, and the second is the one that makes the first mean anything:

    1. THE DELIVERABLE. Atom D25 exists to give the ageing dimension a book
       that resolves a `target_days` dating error in BOTH directions. A book
       that cannot -- the flat book, or a future edit that flattens this one
       back -- fails here by name.
    2. THE AGREEMENT. The prediction must match what the drift sweep MEASURED
       by re-scoring: every declared drift at least as large as the predicted
       resolution must have MOVED the reading, and every declared drift smaller
       than it must NOT have. Two independent computations of one quantity
       disagreeing means one of them is wrong, and neither is allowed to be the
       one that is believed.

    A vacuous book (nothing aged) is a VIOLATION, not a pass -- an empty
    population is exactly how a resolution claim fail-opens.
    """
    out: List[str] = []
    if not resolution["n_aged"]:
        return ["ageing resolution measured over an EMPTY book -- a resolution "
                "claim over no invoices is vacuous, not satisfied"]
    for key, label in (("over_ageing_days", "OVER-ageing (k<0, the early "
                        "dunning letter)"),
                       ("under_ageing_days", "UNDER-ageing (k>0)")):
        got = resolution[key]
        if got is None:
            out.append(
                f"ageing resolution: this book has NO invoice with a bucket "
                f"boundary on the {label} side, so no dating error in that "
                "direction can ever move the headline")
        elif got > target_days:
            out.append(
                f"ageing resolution: the smallest {label} error this book can "
                f"resolve is {got}d, worse than the {target_days}d target -- "
                "the headline is quantised to the harness's calendar again "
                "(atom D25); spread the book across the billing cycle")
    if drift_measurement is None or "ageing" not in drift_measurement:
        return out
    row = drift_measurement["ageing"]
    for k in sorted(set(row["moved"]) | set(row["unmoved"])):
        predicted = resolution["over_ageing_days" if k < 0
                               else "under_ageing_days"]
        if predicted is None:
            continue
        should_move = abs(k) >= predicted
        did_move = k in row["moved"]
        if should_move != did_move:
            out.append(
                f"ageing resolution: drift {k:+d}d was PREDICTED "
                f"{'visible' if should_move else 'invisible'} from this book's "
                f"{predicted}d resolution but MEASURED "
                f"{'visible' if did_move else 'invisible'} by re-scoring -- "
                "the population-side predictor and the drift sweep disagree, "
                "so one of them is describing an instrument that is not there")
    return out


# ---------------------------------------------------------------------------
# DETECTION RESOLUTION -- the dimension's OWN READING DATE
# (atom D26_detection_grace_line_has_no_book_beside_it, 2026-08-19)
# ---------------------------------------------------------------------------
# THE ATOM'S OWN NAME IS THE REFUTED CLAIM, and it is left alone on purpose.
# `D26_detection_grace_line_has_no_book_beside_it` is a LIVE VALUE -- it is what
# `DIMENSION_DRIFT_RESOLUTION["detection"]["debt_atom"]` points at -- so
# renaming it to match the finding would break the debt pointer whose rot this
# register's mutation suite exists to fire on. The correction lives here and in
# the entry's `why`, never in the id.
#
# WHAT WAS MEASURED, AND WHAT IT REFUTES (n=300, ten seeds, shipped
# `build_scenario`/`score_triad`, nothing monkeypatched). The register said this
# dimension cannot see a +1d terms error because "the book has no invoice
# sitting BESIDE the boundary this dimension reads". Checkable, and false: at
# the shipped reading date 4/3/3 invoices on seeds 7/11/23 sit at exactly one
# day past the company's line, and the flagged SET moves on them (seed 7,
# `flagged_size` 331 -> 327 at +1d). The headline still does not move, and the
# reason is the PARTITION, not the placement:
#
#     the exclusion boundary is `days_late <= grace`,
#     the company's line at drift k is `days_late <= grace + k`,
#
# so the cases a small over-drift can carry across the line are BY
# CONSTRUCTION the cases the headline declines to score (D10/D11's
# never-flaggable band, which is right). Crowding the book against the line
# buys nothing; the register's stated cause bought the instrument a compliment
# it had not earned.
#
# WHAT DOES BUY RESOLUTION IS THE READING DATE, and it is free. A truly-failed
# invoice is `as_of - due` days past due, and the shipped `as_of` is
# `AS_OF_BUFFER_DAYS` (30) past the last due date the cycle can produce -- so
# the youngest true failure sits 25 days INSIDE the company's line and no small
# terms error can carry it out. Read the same book at
# `last_due + DEFAULT_RECONCILIATION_GRACE_DAYS` instead -- the earliest date at
# which every invoice in it has reached its own grace line -- and the smallest
# visible over-drift falls from +2..+8 to +1..+2 on ten seeds, while the figure
# itself does not move by a digit.
#
# WHY A SECOND READING DATE IS LEGAL AT ALL, and it is the whole of the design:
# `DIMENSION_AS_OF_CONTRACT` DECLARES this dimension's gap invariant under
# `as_of` (atom D11, and the population is EVER-FLAGGED precisely so). A
# dimension whose published figure does not depend on when it is asked may be
# asked EARLIER for free. That is measured here per run, never assumed --
# `co_read_dimensions_identical` re-scores all four as_of-invariant dimensions
# at both dates and `check_detection_resolution` fires if any of them moves.
#
# AND IT MAY NOT BE A GLOBAL BUFFER CHANGE. `AS_OF_BUFFER_DAYS` is load-bearing
# for the SIBLING dimension: at the earlier date the whole book sits below the
# 30-day bucket floor and the ageing headline moves (0.1130 -> 0.0802 on seed 7,
# same shape on every seed). Lowering the constant would green this atom's
# criterion by destroying the atom it depends on -- the "exit criterion greened
# by the move it forbids" shape D29 found one atom over. So the ageing figure
# MOVING between the two dates is this control's null control: it is what proves
# the two dates are genuinely different and that every identity above is a
# measurement rather than a comparison of a number with itself.
DETECTION_RESOLUTION_TARGET_DAYS = 1

# THE CEILING IS THE WORST READING OVER THE DECLARED SCOPE, NOT A TARGET (R12).
# The atom's ambition is the 1-day error; measured, the own reading date reaches
# it on 8 of 10 seeds and reads +2 on the other two (23 and 3, whose newest true
# failure is a day behind the cycle's last due date). Declaring 1 would red the
# shipped book; declaring 2 and calling it the target would tune the target to
# the measurement. So the target stays 1, the ceiling is declared separately as
# the worst reading the scope admits, and `check_detection_resolution` RE-DERIVES
# it -- a seed reading +3 fails rather than widening the band.
DETECTION_RESOLUTION_CEILING_DAYS = 2

# The four dimensions `DIMENSION_AS_OF_CONTRACT` declares as_of-invariant --
# derived from the contract, never hand-listed, so a fifth dimension declared
# invariant is co-read without anyone remembering to add it here.
DETECTION_CO_READ_DIMENSIONS = tuple(
    d for d, c in DIMENSION_AS_OF_CONTRACT.items()
    if c.get("gap_is_as_of_invariant"))


def predict_detection_saturates_below(
    reconciliation_grace_days: Optional[int] = None,
) -> int:
    """The detection reading's LOWER saturation edge, from the grace window
    alone -- no book, no draw, no seed (atom D26).

    `-(grace + 1)`. At that drift the company's line falls on `due - 1`, every
    record in any book has `days_late >= 0` or is unpaid, so every invoice
    flags and the reading pins at its flag-everything value however much
    shorter the supplier's terms get.

    This discharges HALF of the residual `detection_resolution_caveat` has
    carried since D28 -- "no population-side predictor of those edges has been
    built". The lower edge needs no population at all. The UPPER edge still has
    none: the obvious book-side candidate (`max{as_of - due : failed} - grace +
    1`) over-predicts by 6-13 days on 3/3 seeds, because the reading stops
    resolving before the book runs out.

    Differentially proven over `grace` in {2, 5, 10} at both reading dates,
    18/18 -- a predictor that only ever answers at the shipped grace window is
    the D21 tautology in miniature."""
    grace = (DEFAULT_RECONCILIATION_GRACE_DAYS
             if reconciliation_grace_days is None else reconciliation_grace_days)
    return -(grace + 1)


def detection_reading_date(
    records: Sequence[PeriodRecord],
    reconciliation_grace_days: Optional[int] = None,
) -> Optional[date]:
    """The date the DETECTION dimension's own reading is taken at (atom D26).

    `max(due_date) + grace`: the EARLIEST date at which every invoice this book
    presents has reached its own reconciliation grace line. Earlier than that
    and the reading is taken before some accounts are chaseable at all, which
    moves the figure (measured: at `last_due + 4` seed 7 publishes 0.0194
    against the shipped 0.0145, and its latency moves too) -- so this is a
    FLOOR, derived, not a buffer somebody liked the size of.

    It is `DEFAULT_RECONCILIATION_GRACE_DAYS` and not a new literal on purpose.
    A free literal here would be the class this module has now found four times
    (`draw_size_axis`'s 150, the belief axis's 24): a number in the position
    that decides the verdict, with nothing beside it deriving the number.

    Returns None on a book with no invoices -- an empty population has no
    reading date, and a caller reading None as "the shipped date" is the
    fail-open shape R15 names third."""
    grace = (DEFAULT_RECONCILIATION_GRACE_DAYS
             if reconciliation_grace_days is None else reconciliation_grace_days)
    dues = [r.due_date for r in records]
    if not dues:
        return None
    return max(dues) + timedelta(days=grace)


def measure_detection_resolution(
    records: Sequence[PeriodRecord],
    consumer: "PaymentObservationConsumer",
    as_of: date,
    reconciliation_grace_days: Optional[int] = None,
    max_drift: int = 8,
) -> Dict[str, object]:
    """Re-score this book's detection headline at BOTH reading dates and report
    what each can resolve (atom D26).

    Measured, never declared: the smallest visible over-drift at the shipped
    `as_of` and at this dimension's own reading date, the lower saturation edge
    against its closed-form prediction, the calendar term the book supplies,
    and -- the leg that makes the second date legal -- whether the four
    as_of-invariant dimensions publish the same figures at both.

    THE CALENDAR TERM IS REPORTED, NOT BELIEVED. `min(as_of - due : failed) -
    grace + 1` is the distance from the youngest true failure to the company's
    line, and it is the only part of the answer that comes off the population.
    It is NOT the resolution: measured over ten seeds it over-predicts on two
    (the D8 mis-allocation channel resolves finer than the calendar does) and
    under-predicts on one (the boundary case was DD-observed, and the DD
    channel is drift-inert by D10, so the flagged set does not move on it). An
    exact population-side predictor of this edge does not exist and this
    measurement does not pretend to be one -- it publishes both numbers and
    lets `check_detection_resolution` report the disagreement."""
    grace = (DEFAULT_RECONCILIATION_GRACE_DAYS
             if reconciliation_grace_days is None else reconciliation_grace_days)
    own = detection_reading_date(records, grace)
    failures = [r for r in records if r.result == "failed"]

    def _score(reading: date, k: int) -> Dict[str, object]:
        return score_triad(records, consumer, reading,
                           reconciliation_grace_days=grace,
                           organ_terms_drift_days=k)

    def _smallest_visible(reading: Optional[date]) -> Tuple[
            Optional[int], Optional[float]]:
        if reading is None:
            return None, None
        base = _score(reading, 0)["detection"].gap
        for k in range(1, max_drift + 1):
            if _score(reading, k)["detection"].gap != base:
                return k, base
        return None, base

    shipped_edge, shipped_gap = _smallest_visible(as_of)
    own_edge, own_gap = _smallest_visible(own)

    # THE LOWER EDGE, measured at the OWN reading date against the closed form.
    predicted_below = predict_detection_saturates_below(grace)
    measured_below: Optional[int] = None
    if own is not None:
        below: Dict[int, float] = {}
        for k in range(0, predicted_below - 3, -1):
            below[k] = _score(own, k)["detection"].gap
        for k in sorted(below, reverse=True):
            if k - 1 in below and all(v == below[k]
                                      for j, v in below.items() if j <= k):
                measured_below = k
                break

    # A CONDITIONAL invariance whose condition fails on this book is not owed
    # here (D27 FRAME s23.2/s24): at the organ's own 90d window the belief
    # figures move between the two dates on every seed measured, because a
    # failure ages out, and rule 5 would read that as the second date lying.
    # Excused dimensions are REPORTED, never dropped silently.
    co_read: Dict[str, bool] = {}
    co_read_condition_unmet: List[str] = []
    ageing_moves: Optional[bool] = None
    if own is not None:
        shipped_all = _score(as_of, 0)
        own_all = _score(own, 0)
        for dim in DETECTION_CO_READ_DIMENSIONS:
            if not as_of_gap_invariance_expected(
                    dim, records, consumer, max(as_of, own)):
                co_read_condition_unmet.append(dim)
                continue
            if dim in shipped_all and dim in own_all:
                co_read[dim] = shipped_all[dim].gap == own_all[dim].gap
        if "ageing" in shipped_all and "ageing" in own_all:
            ageing_moves = shipped_all["ageing"].gap != own_all["ageing"].gap

    # HOW CLOSE THE BOOK ACTUALLY SITS TO THE LINE -- the refutation of the
    # atom's own name, carried as a number so it cannot decay back into prose.
    at_distance_one = sum(1 for r in records
                          if r.days_late is not None
                          and r.days_late - grace == 1)
    return {
        "shipped_as_of": as_of,
        "own_as_of": own,
        "own_reading_buffer_days": (
            None if own is None else (own - max(r.due_date for r in records)).days),
        "shipped_reading_buffer_days": (
            None if not records
            else (as_of - max(r.due_date for r in records)).days),
        "shipped_smallest_visible_over_drift": shipped_edge,
        "own_smallest_visible_over_drift": own_edge,
        "shipped_detection_gap": shipped_gap,
        "own_detection_gap": own_gap,
        "calendar_term_days": (
            None if not failures or own is None
            else min((own - r.due_date).days for r in failures) - grace + 1),
        "shipped_calendar_term_days": (
            None if not failures
            else min((as_of - r.due_date).days for r in failures) - grace + 1),
        "saturates_below_predicted": predicted_below,
        "saturates_below_measured": measured_below,
        "co_read_dimensions_identical": co_read,
        "co_read_condition_unmet": co_read_condition_unmet,
        "ageing_moves_between_readings": ageing_moves,
        "n_true_failures": len(failures),
        "n_at_distance_one": at_distance_one,
        "reconciliation_grace_days": grace,
        "max_drift": max_drift,
    }


def check_detection_resolution(
    measurement: Dict[str, object],
    target_days: int = DETECTION_RESOLUTION_TARGET_DAYS,
    ceiling_days: int = DETECTION_RESOLUTION_CEILING_DAYS,
) -> List[str]:
    """Put the detection reading date on trial and return the VIOLATIONS.

    Six rules, and the last two are what stop the first four passing on a
    comparison of a number with itself:

    1. VACUITY. A book with no true failures, or no reading date, has no
       resolution to certify -- fail-closed, never a silent pass.
    2. THE DELIVERABLE. The own reading date must resolve an over-drift no
       larger than `ceiling_days`, and must never resolve WORSE than the
       shipped date. A reshape that costs resolution somewhere is not a
       reshape.
    3. THE SHIPPED DATE IS REFUSED BY NAME. The atom exists because the shipped
       reading cannot see a `target_days` error. If it ever can, the register's
       declared blindness is stale and must be re-derived -- a control that
       stops firing when its subject changes state is how a debt entry outlives
       its debt.
    4. THE CLOSED FORM. The measured lower saturation edge must be the one
       `predict_detection_saturates_below` computes from the grace window
       alone. Two independent computations of one quantity, and neither is
       allowed to be the one that is believed.
    5. THE as_of CONTRACT, RE-MEASURED. Every dimension `DIMENSION_AS_OF_
       CONTRACT` declares as_of-invariant must publish the SAME figure at both
       dates. This is what licenses a second reading date at all; a dimension
       that moves means the second reading is publishing a different number,
       not the same number better resolved.
    6. THE NULL CONTROL. The ageing figure MUST move between the two dates.
       Without it every identity in rule 5 would be satisfied by the two dates
       being the same date -- the tautology this module keeps finding, in the
       one place it would be invisible.
    """
    out: List[str] = []
    own = measurement.get("own_as_of")
    if not measurement.get("n_true_failures") or own is None:
        return ["detection resolution measured over a book with no true "
                "failures or no reading date -- a resolution claim over an "
                "empty population is vacuous, not satisfied"]
    shipped_edge = measurement.get("shipped_smallest_visible_over_drift")
    own_edge = measurement.get("own_smallest_visible_over_drift")
    if own_edge is None:
        out.append(
            "detection resolution: NO over-drift up to "
            f"{measurement.get('max_drift')}d is visible at the dimension's own "
            "reading date -- an unresolvable reading is not a resolved one")
    else:
        if own_edge > ceiling_days:
            out.append(
                f"detection resolution: the own reading date resolves "
                f"+{own_edge}d, worse than the {ceiling_days}d ceiling this "
                f"scope was measured at (target {target_days}d) -- re-derive "
                "the reading date, never widen the ceiling to fit it")
        if shipped_edge is not None and own_edge > shipped_edge:
            out.append(
                f"detection resolution: the own reading date resolves "
                f"+{own_edge}d and the SHIPPED date +{shipped_edge}d -- the "
                "reshape costs resolution on this book, which is the opposite "
                "of the atom")
    if shipped_edge is not None and shipped_edge <= target_days:
        out.append(
            f"detection resolution: the SHIPPED reading date now resolves "
            f"+{shipped_edge}d, so the blindness "
            "`DIMENSION_DRIFT_RESOLUTION['detection']` declares at +1d is "
            "STALE -- re-derive the entry rather than leaving a debt pointing "
            "at a discharged one")
    got_below = measurement.get("saturates_below_measured")
    want_below = measurement.get("saturates_below_predicted")
    if got_below != want_below:
        out.append(
            f"detection resolution: lower saturation edge measured {got_below!r} "
            f"and the closed form over `reconciliation_grace_days` predicts "
            f"{want_below!r} -- the population-side predictor and the sweep "
            "disagree, so one of them is describing an instrument that is not "
            "there")
    for dim, same in sorted((measurement.get("co_read_dimensions_identical")
                             or {}).items()):
        if not same:
            out.append(
                f"detection resolution: `{dim}` is DECLARED as_of-invariant "
                "and its published figure MOVES between the shipped reading "
                "date and this dimension's own -- either the contract is "
                "wrong or the second reading date is publishing a different "
                "number, and neither may be shipped as a better-resolved one")
    if not measurement.get("ageing_moves_between_readings"):
        out.append(
            "detection resolution: the ageing figure is IDENTICAL at both "
            "reading dates -- the two dates are not distinguishable on the one "
            "dimension whose truth side reads the clock, so every identity "
            "above may be a number compared with itself")
    return out


def measure_belief_window_resolution(
    records: Sequence["PeriodRecord"],
    as_of: date,
    window_days: Optional[int] = None,
) -> Dict[str, object]:
    """What company MEMORY error can this book's belief dimensions resolve?
    (atom D27, H27 Expert Hour #9.)

    The two belief dimensions read exactly one company parameter --
    `PaymentObservationConsumer._dd_failure_window_days`, how far back
    `_arrears_risk_belief` still counts an observed failure. An event at age
    `a` days is counted iff `a <= window`, so a company holding a window
    LONGER than the oldest event in the book counts precisely the same events
    as one holding an infinite memory: the parameter is inert, by construction,
    on every population whose span fits inside it.

    PREDICTED FROM THE POPULATION, never from the organ. It uses the WORLD's
    own event dates (`PeriodRecord.due_date`, the value date each observed
    failure carries through the seam) and the harness's own declared window --
    not `_arrears_risk_belief`'s severity thresholds, whose hand-copy was
    exactly the D20 defect. So this is a statement about the BOOK, and it is
    computable for a live `run_phase2b` population no drift sweep has visited.

    The claim is one-directional and stated as such: shortening the memory by
    `<= headroom_days` is PROVABLY invisible (no event changes side), while
    shortening by more MAY be visible -- whether it is depends on whether the
    dropped events carry an account across a severity tier, which is the
    organ's business and not this predictor's. `check_own_drift_resolution`
    cross-checks the provable half against the drift sweep's re-scoring."""
    window = DD_FAILURE_WINDOW_DAYS if window_days is None else window_days
    ages = sorted((as_of - r.due_date).days
                  for r in records if r.result == "failed")
    if not ages:
        return {
            "n_events": 0, "oldest_event_age_days": None,
            "newest_event_age_days": None, "window_days": window,
            "headroom_days": None, "saturated": None,
            "smallest_visible_shortening_days": None,
            "amnesia_floor_window_days": None,
            "predicted_saturates_below_drift": None,
            "predicted_saturates_above_drift": None,
        }
    oldest = ages[-1]
    saturated = window >= oldest
    return {
        "n_events": len(ages),
        "oldest_event_age_days": oldest,
        "newest_event_age_days": ages[0],
        "event_age_span_days": oldest - ages[0],
        "window_days": window,
        # How much memory the company can lose before ANY event changes side.
        "headroom_days": window - oldest,
        # SATURATED: no event in this book can fall out of this window, so
        # every longer memory -- to infinity -- publishes one number.
        "saturated": saturated,
        "smallest_visible_shortening_days": (
            (window - oldest) + 1 if saturated else 1),
        "smallest_visible_lengthening_days": None if saturated else 1,
        # THE OTHER EDGE, which D27 never predicted because the sparse grid
        # held one point below the book and a collapsed run needs two (atom
        # D29). A window BELOW the newest event counts nothing at all, so every
        # shorter memory -- down to total amnesia -- is one company to this
        # dimension. The floor is a property of how far `as_of` sits past the
        # last event, i.e. of AS_OF_BUFFER_DAYS, not of the company.
        "amnesia_floor_window_days": ages[0] - 1,
        "predicted_saturates_below_drift": (ages[0] - 1) - window,
        "predicted_saturates_above_drift": oldest - window,
    }


def never_forgets_drift_days(
    records: Sequence["PeriodRecord"],
    as_of: date,
    window_days: Optional[int] = None,
) -> Optional[int]:
    """The `organ_failure_window_drift_days` that takes the company's memory to
    the OLDEST observed failure in THIS book -- the NEVER-FORGETS company
    (atom D27).

    DERIVED FROM THE BOOK, NEVER FROM THE NUMBER 400. The isolating
    counterfactual D27 needs is "a supplier that never lets a failed collection
    go", and until this function existed the only route to it was the harness's
    own origin literal -- so the counterfactual and the arbitrary constant were
    the same object, and neither could be stated without the other. An event at
    age `a` is counted iff `a <= window`, and no event is older than `oldest`,
    so EVERY window at or above `oldest` counts the same set: one drift names
    the whole never-forgets family, and it is provable rather than swept.

    ZERO IS THE FINDING, NOT A DEGENERATE. A return of 0 means the SCORED
    company already never forgets -- its memory reaches past the oldest event
    this book has -- so the published figure cannot distinguish it from a
    supplier that keeps a recovered customer in collections for ever. That is
    D27's whole complaint, expressed in the coordinate the reshape will move,
    and it is what `measure_scored_window_provenance` reports and refuses to
    leave in a comment. On the shipped origin it returns 0 on every seed.

    `None` where the book presents no observed failure at all: there is no
    oldest event to reach past, so no never-forgets company is definable here
    -- and returning 0 would report "already saturated" about a book that
    bounds nothing, the fail-open shape (R15) one field over.
    """
    res = measure_belief_window_resolution(records, as_of,
                                           window_days=window_days)
    oldest = res["oldest_event_age_days"]
    if oldest is None:
        return None
    return max(0, int(oldest) - int(res["window_days"]))


def consumer_read_at_window(consumer, days: int):
    """The company's own observations, read with a different failure memory (atom D27, FRAME s31).

    The window is read only at read time (`_arrears_risk_belief`), so the same observations at
    another window ARE the company built with that window -- no second build and no second run.
    An instrument's view, not a company capability: the company never reads itself at a memory it
    does not have. It shares every observation store with `consumer` and is for READING only.
    Held to a second build by
    `test_D27_the_live_company_is_the_organ_and_publishes_what_its_memory_costs`."""
    if isinstance(days, bool) or not isinstance(days, int) or days < 0:
        raise ValueError(f"a failure window is a whole number of days >= 0, got {days!r}")
    import copy

    view = copy.copy(consumer)
    view._dd_failure_window_days = days
    return view


# ---------------------------------------------------------------------------
# WHAT THE RECENCY WINDOW CONTRIBUTES TO THE PUBLISHED FIGURE (atom D27,
# exit criterion 4; FRAME section 9.5 step 3)
# ---------------------------------------------------------------------------
# THE FINDING, AS A LIVE NUMBER RATHER THAN A DATED COMMENT. D27's whole
# complaint is that the two belief figures cannot be told from a company that
# NEVER forgets a failed collection. Until this function existed that claim
# lived in prose, in a register comment and in a `cost` block carrying a
# measurement date -- three places a reader has to go and trust. The quantity
# the claim is about is a subtraction: this figure, minus the figure the
# never-forgets company on the SAME BOOK publishes. On the shipped origin it is
# EXACTLY 0.0 on every seed and every belief dimension, and that zero IS the
# defect, stated in the units the figure is published in.
#
# WHY IT CANNOT BE COMPUTED IN `score_triad`, and why that is not a gap to be
# papered over. `dd_failure_window_days` is a CONSTRUCTOR argument -- the organ
# reads it off itself, so the never-forgets company is a SECOND BUILD, and
# `score_triad` holds one consumer and no builder. A call that cannot build
# therefore publishes `None` and the reason (`RECENCY_NOT_MEASURED_ON_THIS_CALL`)
# rather than a zero: an unavailable measurement rendered as 0.0 is R15's
# fail-open, and on THIS figure it is indistinguishable from the true answer.
# The live triad was such a caller until 2026-12-01; it now re-reads its own consumer at the
# never-forgets window (`consumer_read_at_window`, FRAME s31).
#
# THE PROBE IS THE FALSIFIER (R15). A component frozen at 0.0 would agree with
# the measurement at the scored company on every seed today, so a control that
# asked only about the scored company could not fail on the shipped origin --
# the tautology this module keeps finding one register over. So the instrument
# is asked about TWO companies: the scored one and a BOOK-DERIVED probe.
#
# AND THE PROBE IS THE AMNESIAC COMPANY, WHICH IS THE ONE PLACE IN THIS MODULE
# A DEGENERATE IS THE RIGHT INSTRUMENT. The register's own lesson is that an
# indiscriminate degenerate must never be the EVIDENCE OF RESOLUTION -- it is
# the largest error there is, so it establishes only non-inertness. This
# control is not asking how finely the figure resolves; the `own_drift` band
# one field over answers that, over a graded grid. It is asking whether the
# published component still MOVES WITH THE COMPANY at all, and there the
# provable extreme is the honest choice: shorten the memory below the book's
# NEWEST observed failure (`amnesia_floor_window_days`) and the organ counts no
# failure whatever, so its arrears belief must differ from the never-forgets
# company's for any book that has an observed failure at all. That is provable
# rather than swept, which is what lets this control fail on every book instead
# of on the ones a sweep happened to visit.
#
# MEASURED, and this is why the first probe tried here was WRONG (2026-08-22):
# `smallest_visible_shortening_days` is the smallest shortening that MAY be
# visible -- its own docstring says so -- and at the shipped origin the company
# it names publishes a recency contribution of exactly 0.0 on seed 11, because
# the events it drops carry no account across a severity tier. A probe that is
# silent on one of three seeds cannot discriminate, and the control said so
# before this comment was written.

RECENCY_NOT_MEASURED_ON_THIS_CALL = (
    "recency contribution NOT MEASURED ON THIS CALL: the company's memory is a "
    "constructor argument, so the never-forgets company this figure is "
    "subtracted from is a second build, and this scorer was handed one already-"
    "built company. Reported as unmeasured rather than as 0.0 -- on this "
    "dimension a zero is also the true answer whenever the scored company "
    "already never forgets, so a placeholder zero would be unreadable from the "
    "finding (atom D27)."
)


def measure_recency_contribution(
    *,
    n_customers: int = 300,
    seeds: Sequence[int] = RESOLUTION_SEEDS,
    runner: Optional[Callable[[int, int], tuple]] = None,
) -> Dict[str, object]:
    """WHAT EACH PUBLISHED BELIEF FIGURE OWES TO THE COMPANY'S RECENCY WINDOW
    (atom D27, exit criterion 4).

    For each belief dimension and seed: the scored company's figure minus the
    NEVER-FORGETS company's figure on the same book. The never-forgets company
    is reached by `never_forgets_drift_days` -- derived from the book's oldest
    observed failure, never from the origin literal -- and every window at or
    above it counts the same events, so one drift names the whole family.

    Returns `{"dimensions": {dim: {...}}, "never_forgets_drift_days": {...},
    "probe_drift_days": {...}, "scored_window_days": int, "seeds": (...)}`.
    Per dimension: `scored`, `never_forgets`, `contribution` and
    `probe_contribution` per seed, plus `readable` (is the contribution large
    enough to appear in the figure's own published rendering) and
    `scored_already_never_forgets`.

    THE PROBE IS NOT DECORATION. `probe_contribution` measures the same
    subtraction at the AMNESIAC company -- memory shortened below the book's
    newest observed failure, so the organ counts nothing -- which is the one
    company this book can PROVE reads apart from the never-forgets one. A
    component that had stopped depending on the window (frozen, hand-typed, or
    reading the wrong company) returns one number for both, and
    `check_recency_contribution` says so. On the shipped origin `contribution`
    is 0.0 and `probe_contribution` is not, which is the only reason this
    control can fail here at all."""
    if runner is None:
        def runner(seed: int, k: int) -> tuple:
            # Same cache and the same key shape as
            # `measure_own_drift_resolution`: `main()` runs both over n=300 and
            # the same seeds, and the drifts this asks for are already on that
            # sweep's book-derived grid, so the probe costs nothing there.
            key = (n_customers, seed, "organ_failure_window_drift_days", k,
                   DD_FAILURE_WINDOW_DAYS)
            if key not in _OWN_RESOLUTION_SCORES:
                recs, cons, _ledger, as_of = build_scenario(
                    n_customers, seed=seed,
                    organ_failure_window_drift_days=k)
                _OWN_RESOLUTION_SCORES[key] = (
                    recs, score_triad(recs, cons, as_of), as_of)
            return _OWN_RESOLUTION_SCORES[key]

    dims = tuple(BELIEF_FLOOR_DIMENSIONS)
    out: Dict[str, Dict[str, object]] = {
        d: {"scored": {}, "never_forgets": {}, "contribution": {},
            "probe_contribution": {}, "undefined_readings": []}
        for d in dims}
    never: Dict[int, Optional[int]] = {}
    probe: Dict[int, Optional[int]] = {}
    window_days: Optional[int] = None
    for seed in seeds:
        recs, scored, as_of = runner(seed, 0)
        res = measure_belief_window_resolution(recs, as_of)
        window_days = int(res["window_days"])
        nf = never_forgets_drift_days(recs, as_of)
        never[seed] = nf
        # THE AMNESIAC COMPANY, in this book's own drift coordinate: memory
        # taken below the newest observed failure, where the organ counts no
        # failure at all. Derived from the book's event dates, never from a
        # literal -- the hand-copy `never_forgets_drift_days` exists to refuse,
        # one function over -- and provably a different company from the
        # never-forgets one wherever the book has an observed failure.
        amnesia = res["amnesia_floor_window_days"]
        probe[seed] = None if amnesia is None else int(amnesia) - window_days
        if nf is None or probe[seed] is None:
            # A book with no observed failure defines neither company. Refused
            # rather than defaulted: 0.0 here would report "the window
            # contributes nothing" about a book that bounds nothing at all.
            for d in dims:
                out[d]["scored"][seed] = None
                out[d]["never_forgets"][seed] = None
                out[d]["contribution"][seed] = None
                out[d]["probe_contribution"][seed] = None
                out[d]["undefined_readings"].append(seed)
            continue
        _n, nf_scores, _a = runner(seed, nf)
        _p, probe_scores, _a2 = runner(seed, probe[seed])
        for d in dims:
            base = scored[d].gap
            ref = nf_scores[d].gap
            pro = probe_scores[d].gap
            if any(_is_undefined_reading(v) for v in (base, ref, pro)):
                out[d]["scored"][seed] = None
                out[d]["never_forgets"][seed] = None
                out[d]["contribution"][seed] = None
                out[d]["probe_contribution"][seed] = None
                out[d]["undefined_readings"].append(seed)
                continue
            out[d]["scored"][seed] = base
            out[d]["never_forgets"][seed] = ref
            out[d]["contribution"][seed] = base - ref
            out[d]["probe_contribution"][seed] = pro - ref
    for d in dims:
        eps = published_reading_epsilon(d)
        vals = [v for v in out[d]["contribution"].values() if v is not None]
        pvals = [v for v in out[d]["probe_contribution"].values()
                 if v is not None]
        out[d]["epsilon"] = eps
        # READABLE, not merely non-zero: a difference below half a step of this
        # figure's own published precision reaches no reader (atom D33/D34).
        out[d]["readable"] = bool(vals) and all(abs(v) >= eps for v in vals)
        out[d]["probe_readable"] = bool(pvals) and all(
            abs(v) >= eps for v in pvals)
        out[d]["scored_already_never_forgets"] = bool(vals) and all(
            v == 0.0 for v in vals)
        out[d]["undefined_readings"] = tuple(out[d]["undefined_readings"])
    return {
        "dimensions": out,
        "never_forgets_drift_days": never,
        "probe_drift_days": probe,
        "scored_window_days": window_days,
        "n_customers": n_customers,
        "seeds": tuple(seeds),
    }


def check_recency_contribution(
    measured: Optional[Dict[str, object]] = None,
    published: Optional[Dict[str, object]] = None,
) -> List[str]:
    """THE PUBLISHED COMPONENT IS THE MEASURED SUBTRACTION (atom D27, exit
    criterion 4). Returns violations; empty means every belief figure's
    `recency_contribution` component is what re-measuring it on this book
    returns, and that the instrument still depends on the company.

    Three ways to fail, and the first is the one a frozen component dies of:

      * THE INSTRUMENT RETURNS ONE NUMBER FOR TWO COMPANIES. Scored and probe
        contributions equal on every seed means the reading no longer moves
        with the window -- exactly what a hand-typed or frozen component looks
        like, and on the shipped origin the scored reading alone cannot say so
        because 0.0 is also the truth.
      * A PUBLISHED COMPONENT THAT DISAGREES with the measurement.
      * A PLACEHOLDER WHERE A REFUSAL BELONGS. A `recency_contribution` of 0.0
        published by a caller that could not build the second company is the
        fail-open shape: it is indistinguishable from the true answer on
        precisely the dimension this atom is about.
    """
    if measured is None:
        measured = measure_recency_contribution()
    dims = dict(measured.get("dimensions") or {})
    out: List[str] = []
    if not dims:
        return ["recency contribution measured no belief dimension at all -- "
                "an unmeasured subtraction reads exactly like a zero one"]
    for dim in sorted(dims):
        row = dims[dim]
        contrib = dict(row.get("contribution") or {})
        probe = dict(row.get("probe_contribution") or {})
        defined = [s for s in contrib
                   if contrib[s] is not None and probe.get(s) is not None]
        if not defined:
            out.append(
                f"{dim}: no seed produced a defined recency contribution -- "
                "the never-forgets company is undefined on every book here, "
                "and a control with nothing to compare cannot fail")
            continue
        if all(_same_reading(contrib[s], probe[s]) for s in defined):
            out.append(
                f"{dim}: the scored company and the book's own AMNESIAC probe "
                f"({measured.get('probe_drift_days')}) publish "
                "the SAME recency contribution on every seed -- the component "
                "no longer moves with the company's memory, which is what a "
                "frozen or hand-typed number looks like from here")
        if not row.get("probe_readable"):
            out.append(
                f"{dim}: the amnesiac probe's recency contribution is below "
                f"this figure's own reader step ({row.get('epsilon')!r}) on at "
                "least one seed, so the falsifier above cannot reach a reader "
                "either -- a probe no consumer could render is not a "
                "discriminator. This fired for real on 2026-08-22, when the "
                "probe was the book's smallest MAY-be-visible shortening and "
                "seed 11 published exactly 0.0 at it")
    if published is not None:
        for dim in sorted(dims):
            comps = dict(
                getattr(published.get(dim), "components", None) or {})
            if "recency_contribution" not in comps:
                out.append(
                    f"{dim}: publishes no `recency_contribution` component -- "
                    "the ledger writer, the live wiring and the dashboard read "
                    "`components` and never the note (D22)")
                continue
            got = comps["recency_contribution"]
            if got is None:
                if comps.get("recency_contribution_basis") != \
                        RECENCY_NOT_MEASURED_ON_THIS_CALL:
                    out.append(
                        f"{dim}: publishes an unmeasured `recency_contribution`"
                        " and no basis saying why -- a bare None is a hole, "
                        "and a reader cannot tell it from a lost value")
                continue
            if got == 0.0 and not row.get("scored_already_never_forgets"):
                out.append(
                    f"{dim}: publishes `recency_contribution` 0.0 on a book "
                    "whose scored company does NOT already never forget -- a "
                    "placeholder zero standing where a refusal belongs is "
                    "unreadable from D27's own finding")
            want = dims[dim]["contribution"]
            defined_vals = [v for v in want.values() if v is not None]
            if defined_vals and not any(_same_reading(got, v)
                                        for v in defined_vals):
                out.append(
                    f"{dim}: publishes `recency_contribution` {got!r} and "
                    f"re-measuring this book returns {sorted(set(defined_vals))!r}"
                    " -- the component and the subtraction have parted company")
    return out


def measure_belief_band_population_axis(
    *,
    n_customers: Optional[Sequence[int]] = None,
    seeds: Optional[Sequence[int]] = None,
    builder: Optional[Callable[[int, int], tuple]] = None,
) -> Dict[str, object]:
    """SWEEP THE BELIEF EDGES ACROSS THE POPULATION AXIS (atom D30,
    2026-08-18), the axis neither control over them can reach.

    THE R15 PATTERN, and it is the sibling half of what D28 repaired on the
    detection register that morning. `measure_own_drift_resolution` and
    `measure_dimension_drift_resolution` genuinely measure and would genuinely
    fire if the declared edges were wrong AT n=300 -- but both are called with
    a HARD LITERAL 300 at their sole call site in `main()`, whose own
    `--customers` defaults to 4000. The only population those declarations can
    fail on is the one that produced them.

    Predictor-only: `measure_belief_window_resolution` reads the book's own
    event dates and no organ, so 21 books cost ~2s against the ~100s a single
    `measure_own_drift_resolution` grid spends re-scoring. That is the whole
    reason this axis is askable -- as a re-scoring it would not be affordable.

    Returns per (n, seed) the two edges the register declares, plus the
    INVOICE-side span that is the null control: it must NOT move along this
    axis, or the sweep is moving the law rather than the sample."""
    entry = DIMENSION_DRIFT_RESOLUTION["belief"]
    axis = entry["own_draw_size_axis"]
    ns = tuple(axis["n_customers"]) if n_customers is None else tuple(n_customers)
    ss = tuple(axis["seeds"]) if seeds is None else tuple(seeds)
    build = builder if builder is not None else (
        lambda n, s: build_scenario(n, seed=s))
    by_book: Dict[tuple, Dict[str, object]] = {}
    for n in ns:
        for s in ss:
            records, _consumer, _ledger_book, as_of = build(n, s)
            res = measure_belief_window_resolution(records, as_of)
            invoice_ages = sorted((as_of - r.due_date).days for r in records)
            by_book[(n, s)] = {
                "saturates_below": res["predicted_saturates_below_drift"],
                "saturates_above": res["predicted_saturates_above_drift"],
                "n_events": res["n_events"],
                "oldest_failure_age_days": res["oldest_event_age_days"],
                "newest_failure_age_days": res["newest_event_age_days"],
                # THE NULL CONTROL'S OWN READING, per book. The invoice span is
                # dense by construction -- every account draws every period --
                # so it reaches the constants' band at every draw size while
                # the failure span, which needs a failure to LAND on the extreme
                # invoice, does not. That difference IS the finding.
                "invoice_span": (invoice_ages[0], invoice_ages[-1])
                if invoice_ages else None,
            }
    aboves = [b["saturates_above"] for b in by_book.values() if
              b["saturates_above"] is not None]
    belows = [b["saturates_below"] for b in by_book.values() if
              b["saturates_below"] is not None]
    spans = {b["invoice_span"] for b in by_book.values()}
    return {
        "n_customers": ns,
        "seeds": ss,
        "by_book": by_book,
        "n_books": len(by_book),
        "above_edges": tuple(sorted(set(aboves))),
        "below_edges": tuple(sorted(set(belows))),
        "above_edge_range": ((min(aboves), max(aboves)) if aboves else None),
        "below_edge_range": ((min(belows), max(belows)) if belows else None),
        "invoice_spans": tuple(sorted(s for s in spans if s is not None)),
        # PER-SEED SPREAD ALONG THE DRAW SIZE ALONE -- the same seed, the same
        # book shape, only the population size moving. A spread of 0 on every
        # seed would mean the edges really were properties of the instrument.
        "above_spread_by_seed": {
            s: (max(v) - min(v) if (v := [by_book[(n, s)]["saturates_above"]
                                          for n in ns
                                          if by_book[(n, s)]["saturates_above"]
                                          is not None]) else None)
            for s in ss
        },
        "below_spread_by_seed": {
            s: (max(v) - min(v) if (v := [by_book[(n, s)]["saturates_below"]
                                          for n in ns
                                          if by_book[(n, s)]["saturates_below"]
                                          is not None]) else None)
            for s in ss
        },
    }


def check_belief_band_population_axis(
    measured: Dict[str, object],
    register: Optional[Dict[str, Dict[str, object]]] = None,
) -> List[str]:
    """Put the two belief entries' DRAW-SIZE declarations on trial, both ways
    (atom D30, R15). Returns violations; empty means the declarations hold.

    Six rules, and each one names a way this class comes back:

      * an edge declared with NO SCOPE -- the shipped defect, the thing D28
        repaired one register over on the same morning;
      * a scope naming a draw size this sweep never visits: a scope nobody
        measures at is a label, not a claim;
      * the declared edge ranges must CONTAIN what the sweep read;
      * the declared literal must itself lie inside the measured range -- an
        asymptote no book on the axis produces is a number from nowhere;
      * the edges must actually MOVE. A scoped declaration whose scope turns
        out not to matter should go back to being a bare number;
      * the NULL CONTROL: the invoice-side span must NOT move. If it did, this
        sweep would be perturbing the law rather than the sample and every
        reading above would be draw noise."""
    register = DIMENSION_DRIFT_RESOLUTION if register is None else register
    violations: List[str] = []

    for dim in ("belief", "belief_population_mix"):
        entry = register[dim]
        scope = entry.get("own_saturation_scope") or {}
        axis = entry.get("own_draw_size_axis") or {}
        declares = (entry.get("own_saturates_above") is not None
                    or entry.get("own_saturates_below") is not None)
        if declares and not scope:
            violations.append(
                f"{dim}: declares its saturation edges and no "
                "`own_saturation_scope` -- the draw size they were measured at "
                "IS part of the claim (this is the shipped defect: four "
                "literals rode every book the scorer was run over, while both "
                "edges move on the draw size alone)"
            )
        elif scope and scope.get("n_customers") not in measured["n_customers"]:
            violations.append(
                f"{dim}: scopes its edges to n={scope.get('n_customers')}, "
                "which this axis never visits -- a scope nobody measures at is "
                "a label, not a claim"
            )
        for side, key, seen in (
            ("above", "above_edge_range", measured["above_edge_range"]),
            ("below", "below_edge_range", measured["below_edge_range"]),
        ):
            declared_range = tuple(axis.get(key) or ())
            if declared_range and seen and (seen[0] < declared_range[0]
                                            or seen[1] > declared_range[1]):
                violations.append(
                    f"{dim}: declares its {side} edge inside "
                    f"{list(declared_range)} across this axis and the sweep "
                    f"read {list(seen)}"
                )
            literal = entry.get(f"own_saturates_{side}")
            if literal is not None and seen and not (
                    seen[0] <= literal <= seen[1]):
                violations.append(
                    f"{dim}: declares `own_saturates_{side}` = {literal} and "
                    f"no book on this axis produced an edge in "
                    f"{list(seen)} that reaches it -- a declaration outside "
                    "every measurement is a number from nowhere"
                )

    for side, key in (("above", "above_spread_by_seed"),
                      ("below", "below_spread_by_seed")):
        if not {s: v for s, v in measured[key].items() if v}:
            violations.append(
                f"the {side} edge is declared draw-size dependent and no "
                f"seed's edge moved across {list(measured['n_customers'])} -- "
                "a scoped declaration whose scope turns out not to matter "
                "should go back to a bare number"
            )

    axis = register["belief"].get("own_draw_size_axis") or {}
    invariant = tuple(axis.get("invoice_span_invariant") or ())
    spans = measured["invoice_spans"]
    if invariant and sorted(set(spans)) != [invariant]:
        violations.append(
            "NULL CONTROL: the INVOICE-side span is declared invariant at "
            f"{list(invariant)} along this axis and the sweep read "
            f"{[list(s) for s in spans]} -- if the population the edges are "
            "NOT read from moves too, this sweep is perturbing the law rather "
            "than the sample and the failure-side movement is evidence of "
            "nothing"
        )
    return violations


# ---------------------------------------------------------------------------
# THE DRAW-SIZE AXIS POPULATION, WALKED RATHER THAN ENUMERATED
# (2026-08-19, the repair
#  WORKER_FINDING_THE_SIBLING_AXIS_FLOOR_IS_A_FREE_LITERAL_AND_ITS_CONTROL_
#  CANNOT_FAIL_ON_IT asked for; H27 Expert Hour #41)
# ---------------------------------------------------------------------------
# WHY A WALK AND NOT A TUPLE. `check_belief_axis_floor_is_derived` shipped
# iterating `for dim in ("belief", "belief_population_mix")` -- a hand-written
# pair, and its docstring said so plainly. The register carried a THIRD entry
# with a draw-size axis of the same shape and the same failure mode
# (`ORGAN_QUERY_GRID["flagged_via_reconciliation"]`), it was not in the loop,
# and it kept the free literal the loop's two had just had derived away.
#
# THAT IS THE FOURTH CONSECUTIVE TIME THIS CLASS WAS FOUND ONE REGISTER OVER
# from where it was last fixed: D28 derived the detection EDGES and left the
# belief ones; D30 derived the belief edges and left both FLOORS free; the
# 2026-08-18 repair derived the belief floor and left the detection floor free.
# Each repair was real and each stopped at the boundary of the dimension in
# front of it. R10 forbids closing an absurdity-class defect with an instance
# fix, so the population is now DERIVED: every register entry declaring a
# draw-size axis, under either key, in either register. A fifth axis added
# later is covered because it is declared, not because whoever adds it
# remembers to extend a tuple.
#
# BOTH KEY NAMES ARE ACCEPTED and neither is renamed. `draw_size_axis` and
# `own_draw_size_axis` diverged for no reason either declaration states, and
# collapsing them would touch nine call sites to buy nothing this walk does not
# already buy -- the SIMPLICITY GUARD. The divergence is now harmless rather
# than fixed, and that is recorded here so the next reader does not re-find it
# as a defect.
_DRAW_SIZE_AXIS_KEYS: Tuple[str, ...] = ("draw_size_axis", "own_draw_size_axis")


def draw_size_axis_population(
    registers: Optional[Dict[str, Dict[str, Dict[str, object]]]] = None,
) -> Tuple[Dict[str, object], ...]:
    """EVERY declared draw-size axis, in declaration order.

    Returns one record per axis: `{"id", "register", "dimension", "key",
    "axis"}`, where `id` is the stable `REGISTER[dimension].key` string the
    floor checker reports violations against.

    The emptiness of this walk is itself a violation the checker raises -- an
    enumerated loop that silently covers nothing is the FAIL-OPEN shape, and a
    derived one that silently covers nothing is the same shape with a walk in
    front of it."""
    regs = ({"DIMENSION_DRIFT_RESOLUTION": DIMENSION_DRIFT_RESOLUTION,
             "ORGAN_QUERY_GRID": ORGAN_QUERY_GRID}
            if registers is None else registers)
    out: List[Dict[str, object]] = []
    for reg_name, register in regs.items():
        for dim, entry in (register or {}).items():
            if not isinstance(entry, dict):
                continue
            for key in _DRAW_SIZE_AXIS_KEYS:
                axis = entry.get(key)
                if isinstance(axis, dict) and axis.get("n_customers"):
                    out.append({
                        "id": f"{reg_name}[{dim}].{key}",
                        "register": reg_name,
                        "dimension": dim,
                        "key": key,
                        "axis": axis,
                    })
    return tuple(out)


def measure_axis_null_control_floor(
    axis: Dict[str, object],
    *,
    probe_range: Optional[Sequence[int]] = None,
    seeds: Optional[Sequence[int]] = None,
    builder: Optional[Callable[[int, int], tuple]] = None,
) -> Dict[str, object]:
    """WHERE A DRAW-SIZE AXIS IS ALLOWED TO START, derived rather than declared
    (2026-08-18, the repair
    WORKER_FINDING_THE_BELIEF_AXIS_NULL_CONTROL_CANNOT_FAIL_BECAUSE_ITS_FLOOR_SITS_ABOVE_WHERE_IT_BREAKS
    asked for).

    THE HOLE THIS FILLS. `check_belief_band_population_axis` puts six
    declarations on trial and fires on all six -- but every one of them is
    evaluated over whatever books `own_draw_size_axis["n_customers"]` names, and
    that tuple was itself a free literal. Its smallest entry decides the verdict
    outright: at the shipped floor of 24 the declared upper band held with zero
    violations; at 17 and 18 -- books the sweep's own null control passes -- the
    same register read -333 against a declared (-328, -308) and two entries went
    red. A subject that can be chosen is not a subject the control tests.

    THE DERIVATION, and it is independent of the register by construction. The
    null control is "the INVOICE-side span does not move", and what it must not
    move AWAY FROM is computable without any book at all:
    `predict_event_age_span_from_constants` reads the four scenario constants
    and no draw, no seed and no record. So the floor is the smallest n from
    which every seed's DRAWN invoice span equals that constants-side prediction
    and keeps equalling it for every larger candidate -- the point above which
    the sweep is known to be moving the sample rather than the law. Nothing in
    `DIMENSION_DRIFT_RESOLUTION` is read to obtain it, which is what stops the
    check that follows being a comparison of the register with itself.

    Predictor-only like the axis it floors: ~60 books, no `score_triad`.

    THE AXIS IS PASSED IN, not looked up (2026-08-19). This function used to
    read `DIMENSION_DRIFT_RESOLUTION["belief"]` by name, which is why the
    sibling axis one register over went unfloored for a day: a measurement that
    names its own subject can only ever have the subject it names. It now takes
    whatever `draw_size_axis_population` hands it, and the law-side target is
    still computed from the constants alone, so widening the population did not
    weaken the independence.

    Returns `{"probe_range", "candidates", "seeds", "predicted_span",
    "span_by_n", "green_by_n", "floor", "lowest_candidate_green"}`; `floor` is
    None when no candidate qualifies, which the checker treats as a FAILED
    derivation and never as permission to keep a declared floor."""
    axis = axis or {}
    probe = tuple(probe_range if probe_range is not None
                  else (axis.get("floor_probe_range") or ()))
    if len(probe) != 2 or probe[0] > probe[1]:
        raise ValueError(
            f"floor probe range must be an inclusive (lo, hi), got {probe!r}")
    ss = tuple(seeds) if seeds is not None else tuple(axis.get("seeds") or ())
    build = builder if builder is not None else (
        lambda n, s: build_scenario(n, seed=s))
    predicted = predict_event_age_span_from_constants()
    target = (predicted["youngest_age_days"], predicted["oldest_age_days"])

    candidates = tuple(range(int(probe[0]), int(probe[1]) + 1))
    span_by_n: Dict[int, tuple] = {}
    green_by_n: Dict[int, bool] = {}
    for n in candidates:
        spans = []
        for s in ss:
            records, _consumer, _ledger_book, as_of = build(n, s)
            ages = sorted((as_of - r.due_date).days for r in records)
            spans.append((ages[0], ages[-1]) if ages else None)
        span_by_n[n] = tuple(spans)
        green_by_n[n] = bool(spans) and all(sp == target for sp in spans)

    # THE FLOOR IS THE START OF THE GREEN TAIL, not the first green point. One
    # lucky n below a red one is a coincidence, not a floor -- and a floor read
    # off a coincidence is the same free literal with a measurement stapled to
    # it.
    floor = None
    for n in candidates:
        if all(green_by_n[m] for m in candidates if m >= n):
            floor = n
            break
    return {
        "probe_range": (int(probe[0]), int(probe[1])),
        "candidates": candidates,
        "seeds": ss,
        "predicted_span": target,
        "span_by_n": span_by_n,
        "green_by_n": green_by_n,
        "floor": floor,
        # The probe's own soundness: if the SMALLEST candidate already satisfies
        # the null control, the search never saw the break and returned its own
        # starting point.
        "lowest_candidate_green": bool(green_by_n.get(candidates[0]))
        if candidates else False,
    }


def measure_belief_axis_null_control_floor(
    *,
    probe_range: Optional[Sequence[int]] = None,
    seeds: Optional[Sequence[int]] = None,
    builder: Optional[Callable[[int, int], tuple]] = None,
    register: Optional[Dict[str, Dict[str, object]]] = None,
) -> Dict[str, object]:
    """The belief axis's floor -- `measure_axis_null_control_floor` pointed at
    the one axis this module's belief-side rules are all evaluated over.

    Kept as a named entry point because the belief block's comments, the
    default-path report and the 2026-08-18 discharge all cite it by name, and a
    cited symbol that stops existing is its own defect class here."""
    reg = DIMENSION_DRIFT_RESOLUTION if register is None else register
    return measure_axis_null_control_floor(
        (reg["belief"].get("own_draw_size_axis") or {}),
        probe_range=probe_range, seeds=seeds, builder=builder)


def measure_axis_null_control_floors(
    registers: Optional[Dict[str, Dict[str, Dict[str, object]]]] = None,
    *,
    builder: Optional[Callable[[int, int], tuple]] = None,
) -> Dict[str, Dict[str, object]]:
    """Derive the floor of EVERY axis `draw_size_axis_population` finds.

    Keyed by the population's `id`. An axis declaring no `floor_probe_range`
    gets a record with `floor: None` and `no_probe_range: True` rather than
    being skipped -- an axis nobody can floor must reach the checker as a
    finding, not as an absence."""
    out: Dict[str, Dict[str, object]] = {}
    for rec in draw_size_axis_population(registers):
        axis = rec["axis"]
        if not axis.get("floor_probe_range"):
            out[rec["id"]] = {
                "axis_id": rec["id"], "floor": None, "no_probe_range": True,
                "probe_range": None, "candidates": (),
                "seeds": tuple(axis.get("seeds") or ()),
                "lowest_candidate_green": False,
            }
            continue
        out[rec["id"]] = dict(
            measure_axis_null_control_floor(axis, builder=builder),
            axis_id=rec["id"], no_probe_range=False)
    return out


def check_axis_floors_are_derived(
    measured_by_axis: Dict[str, Dict[str, object]],
    registers: Optional[Dict[str, Dict[str, Dict[str, object]]]] = None,
) -> List[str]:
    """THE CLASS CONTROL (R10), and the one whose population is derived.

    `check_belief_axis_floor_is_derived` grades the axes it is handed. This
    grades WHICH AXES GET GRADED -- the question that let the detection floor
    keep a free literal through three consecutive repairs of exactly that
    defect. Three rules:

      * THE POPULATION MUST BE NON-EMPTY. A walk that finds nothing passes
        every downstream rule vacuously, which is the FAIL-OPEN shape wearing a
        derivation;
      * EVERY DECLARED AXIS MUST HAVE BEEN MEASURED. An entry that declares a
        draw-size axis and is absent from the measurement is the two-of-three
        hole itself, and it is the case no existing mutation in this battery
        asks -- every one of them perturbs an entry the loop already visits;
      * and each measured axis's floor must survive the four per-axis rules,
        which are `check_belief_axis_floor_is_derived`'s, applied per axis
        rather than over a hand-written pair."""
    population = draw_size_axis_population(registers)
    violations: List[str] = []
    if not population:
        violations.append(
            "the draw-size axis population is EMPTY: no register entry "
            f"declares an axis under any of {list(_DRAW_SIZE_AXIS_KEYS)}, so "
            "every floor rule below passes by having no subject -- a derived "
            "population that derives nothing is the enumerated loop's "
            "fail-open shape with a walk in front of it"
        )
    for rec in population:
        measured = (measured_by_axis or {}).get(rec["id"])
        if measured is None:
            violations.append(
                f"{rec['id']}: declares a draw-size axis with floor n = "
                f"{min(rec['axis']['n_customers'])} and NO derivation measured "
                "it -- an axis outside the checker's population keeps whatever "
                "literal it was written with, which is how this class survived "
                "D28, D30 and the 2026-08-18 belief-floor repair"
            )
            continue
        if measured.get("no_probe_range"):
            violations.append(
                f"{rec['id']}: declares a draw-size axis and no "
                "`floor_probe_range`, so its floor cannot be derived at all. "
                "An underivable floor is a FAILED derivation, never a licence "
                "to keep the declared one"
            )
            continue
        per_axis = _axis_probe_violations(measured)
        one = _axis_declared_floor_violation(measured, rec["axis"])
        if one:
            per_axis.append(one)
        violations.extend(f"{rec['id']}: {v}" for v in per_axis)
    return violations


def check_belief_axis_floor_is_derived(
    measured: Dict[str, object],
    register: Optional[Dict[str, Dict[str, object]]] = None,
) -> List[str]:
    """Put the AXIS ITSELF on trial -- the input the six rules above take as
    given (R15). Returns violations; empty means the floor was derived.

    Four rules, and each names a way a chosen floor comes back:

      * NO DERIVATION AT ALL: the null control is green nowhere in the probe
        range. An unavailable derivation is a FAILED one, never a licence to
        keep whatever floor is written down;
      * A TRUNCATED SEARCH: the probe's own bottom is already green, so the
        "derived" floor is the range's first element and the range is the free
        literal now. The search must be able to see the break it is looking for;
      * A CHOSEN FLOOR, either direction. Above the derivation, books where the
        sweep is sound and the declaration is false are excluded -- the shipped
        defect. Below it, books where the invoice span has not converged are
        admitted and the edge movement stops being evidence;
      * and it applies to EVERY belief-side entry declaring the shared axis,
        walked rather than enumerated (2026-08-19). Repairing one and leaving
        the sibling is how this class survived D28 -- and a hand-written pair
        is how it then survived one register further out."""
    reg = DIMENSION_DRIFT_RESOLUTION if register is None else register
    violations = _axis_probe_violations(measured)
    if measured.get("floor") is None:
        return violations
    for rec in draw_size_axis_population({"DIMENSION_DRIFT_RESOLUTION": reg}):
        if rec["key"] != "own_draw_size_axis":
            continue
        one = _axis_declared_floor_violation(measured, rec["axis"])
        if one:
            violations.append(f"{rec['dimension']}: {one}")
    return violations


def _axis_probe_violations(measured: Dict[str, object]) -> List[str]:
    """The two rules about the DERIVATION itself, which are properties of the
    measurement and not of any one axis declaration."""
    violations: List[str] = []
    probe = measured.get("probe_range")
    if measured.get("floor") is None:
        violations.append(
            "the axis floor could not be DERIVED: no n in the probe range "
            f"{list(probe or ())} has every seed's invoice span reaching the "
            f"constants-side prediction {list(measured.get('predicted_span') or ())} "
            "and holding it above -- an unavailable derivation is a FAILED "
            "derivation, not permission to keep the declared floor"
        )
    if measured.get("lowest_candidate_green"):
        violations.append(
            f"the floor probe range {list(probe or ())} is TRUNCATED: its own "
            "smallest candidate already satisfies the null control, so the "
            "derivation can only ever return the range's first element -- the "
            "free literal has moved from the floor to the range, and a search "
            "that starts above the break has not found it"
        )
    return violations


def _axis_declared_floor_violation(
    measured: Dict[str, object],
    axis: Dict[str, object],
) -> Optional[str]:
    """The rule about ONE declaration: its smallest n must BE the derived
    floor, in either direction."""
    derived = measured.get("floor")
    ns = tuple((axis or {}).get("n_customers") or ())
    if derived is None or not ns:
        return None
    declared = min(ns)
    if declared == derived:
        return None
    direction = (
        "ABOVE the derivation -- it excludes "
        f"n = {list(range(derived, declared))}, where the sweep is sound by "
        "its own null control and the declaration is free to be wrong "
        "unwitnessed (this is the shipped defect: the floor, not the "
        "measurement, decided the verdict)"
        if declared > derived else
        "BELOW the derivation -- it admits books whose invoice span has "
        "not converged on the constants-side prediction, where the sweep "
        "perturbs the law and the edge movement is evidence of nothing"
    )
    return (
        f"declares an axis floor of n = {declared} and the null "
        f"control derives n = {derived}. The declared floor is {direction}"
    )


# ---------------------------------------------------------------------------
# THE CENSUS OF CONFOUNDER-REMOVING CONSTANTS
# (atom D30_the_belief_band_is_this_books_length, H27 Expert Hour #12)
# ---------------------------------------------------------------------------
# WHAT THIS EXISTS TO STOP, and it is the same class three Hours running, one
# level further out. D27 found `DD_FAILURE_WINDOW_DAYS = 400` by tripping over
# it; D29 found `AS_OF_BUFFER_DAYS = 30` by tripping over it. Both comments say
# the constant was chosen to REMOVE A CONFOUNDER -- "generous on purpose",
# "comfortably past" -- and both reasons are sound. Both are also silent
# RESOLUTION decisions, and each was discovered only when an Hour happened to
# sweep across it. There was no census: the set of harness constants that bound
# what this instrument can resolve was being enumerated by accident, one Hour
# at a time, and nobody could say how many were left.
#
# THE FINDING THIS CENSUS PUBLISHES. The two belief dimensions resolve a
# company's failure-memory ONLY between the youngest and oldest invoice age
# this book presents at `as_of`. That interval is not a sensitivity of the
# instrument; it is ARITHMETIC OVER FOUR HARNESS CONSTANTS:
#
#     youngest = AS_OF_BUFFER_DAYS
#     oldest   = AS_OF_BUFFER_DAYS + PERIOD_SPACING_DAYS * (N_PERIODS - 1)
#                                  + BILLING_CYCLE_SPREAD_DAYS - 1
#
# = [30, 92] on the shipped scenario, a band 62 DAYS WIDE, measured identical
# on seeds 7/11/23. D29 attributed the LOWER edge to `AS_OF_BUFFER_DAYS` and
# left the upper one owned by "the company's memory outruns the book" -- which
# is a restatement, not an attribution: the book stops at 92 days because
# N_PERIODS is 3 and PERIOD_SPACING_DAYS is 21, two constants no Hour had
# asked. The upper edge was attributed AWAY FROM THE HARNESS ENTIRELY.
#
# AND THE INSTRUMENT COULD NOT RESOLVE THE COMPANY IT SCORED. Until
# 2026-10-03 the scored company held `DD_FAILURE_WINDOW_DAYS = 400` days of
# memory; the resolvable band tops out at 92. So the shipped reading was taken
# 308 days INSIDE the saturated tail (since closed: atom D27 moved the origin to
# the organ's 90d default, inside the book): every `belief` and `belief_population_mix` figure this pair publishes
# is read at a point where the one company parameter those dimensions depend on
# is inert by construction. R12: this is REPORTED, never tuned -- the reshape
# is atom D30 and no published number moves in this commit.
#
# CLOSED AT THE CLASS (R10), not at the two constants:
#   * the census KEYSET is derived from `build_scenario`'s own AST -- the
#     constants that build the book -- so a ninth constant added to the
#     scenario and left uncensused RAISES rather than waiting for an Hour to
#     trip over it;
#   * `bounds_resolution` and the EDGE each constant sets are MEASURED by
#     perturbing the predictor, never read from the declaration, so a constant
#     that silently enters the span arithmetic cannot be declared inert (and
#     one declared to bound resolution gets no free credit either);
#   * the predictor is cross-checked against the BUILT book on every seed, so
#     the arithmetic above cannot drift away from the scenario it describes.


def predict_event_age_span_from_constants(
    *,
    as_of_buffer_days: Optional[int] = None,
    n_periods: Optional[int] = None,
    period_spacing_days: Optional[int] = None,
    cycle_spread_days: Optional[int] = None,
) -> Dict[str, int]:
    """The span of invoice AGES this scenario can present at `as_of`, computed
    from the scenario constants ALONE (atom D30).

    Independent of the book by construction: it reads no `PeriodRecord`, no
    draw and no seed, only the four constants `build_scenario` uses to place
    due dates and to choose `as_of`. That is what makes it a second opinion
    rather than a restatement -- `measure_belief_window_resolution` reads the
    same span OFF the built book, and `check_scenario_constant_census` fails if
    the two disagree.

    The identities, straight off `build_scenario`: every account's newest
    invoice is exactly `AS_OF_BUFFER_DAYS` past due (`as_of` is taken from the
    latest due date the CYCLE can produce, not the latest this draw happened to
    make), and the oldest is that plus the whole billing spine -- the periods
    behind it and the account's place in the cycle.
    """
    buf = AS_OF_BUFFER_DAYS if as_of_buffer_days is None else as_of_buffer_days
    n = N_PERIODS if n_periods is None else n_periods
    spacing = (PERIOD_SPACING_DAYS if period_spacing_days is None
               else period_spacing_days)
    spread = (BILLING_CYCLE_SPREAD_DAYS if cycle_spread_days is None
              else cycle_spread_days)
    youngest = int(buf)
    oldest = int(buf) + int(spacing) * (int(n) - 1) + int(spread) - 1
    return {
        "youngest_age_days": youngest,
        "oldest_age_days": oldest,
        "span_days": oldest - youngest,
    }


# WHICH KEYWORD OF THE PREDICTOR CARRIES WHICH CONSTANT. The census perturbs
# the predictor through these, so "does this constant bound resolution" is
# answered by MOVING IT, not by reading a declaration.
_SPAN_PREDICTOR_KNOBS: Dict[str, str] = {
    "AS_OF_BUFFER_DAYS": "as_of_buffer_days",
    "N_PERIODS": "n_periods",
    "PERIOD_SPACING_DAYS": "period_spacing_days",
    "BILLING_CYCLE_SPREAD_DAYS": "cycle_spread_days",
}

_SPAN_EDGES = ("youngest_age_days", "oldest_age_days")


def scenario_constants() -> Tuple[str, ...]:
    """THE CENSUS'S SUBJECT, DERIVED FROM SOURCE (atom D30): every module-level
    constant `build_scenario` reads to build the book.

    Hand-typing this list would supply the very defect the census exists to
    stop -- a constant nobody thought of is exactly the one that has been
    silently setting an edge -- so it comes off `build_scenario`'s AST. A
    constant added to the scenario and left out of `SCENARIO_CONSTANT_CENSUS`
    makes `check_scenario_constant_census` raise, fail-closed.
    """
    module_src = inspect.getsource(sys.modules[__name__])
    tree = ast.parse(module_src)
    consts = {
        t.id
        for node in tree.body if isinstance(node, ast.Assign)
        for t in node.targets
        if isinstance(t, ast.Name) and t.id.isupper() and not t.id.startswith("_")
    }
    builder = next(n for n in tree.body
                   if isinstance(n, ast.FunctionDef) and n.name == "build_scenario")
    return tuple(sorted({n.id for n in ast.walk(builder)
                         if isinstance(n, ast.Name) and n.id in consts}))


SCENARIO_CONSTANT_CENSUS: Dict[str, Dict[str, object]] = {
    # THE FOUR THAT SET THE BAND. `sets_edges` is CHECKED against a
    # perturbation of the predictor, never trusted.
    "AS_OF_BUFFER_DAYS": {
        "bounds_resolution": True,
        "sets_edges": ("youngest_age_days", "oldest_age_days"),
        "owning_atom": "D29_the_as_of_buffer_floors_the_memory_grid",
        "why": (
            "`as_of` sits this far past every account's newest invoice, so no "
            "observed failure is younger than it and a company memory below "
            "it counts NOTHING. Found by tripping over it in Hour #11. It "
            "moves the upper edge too, because every age is measured from an "
            "`as_of` it places -- which is why one owner field could never "
            "have been right."
        ),
    },
    "N_PERIODS": {
        "bounds_resolution": True,
        "sets_edges": ("oldest_age_days",),
        "owning_atom": "D30_the_belief_band_is_this_books_length",
        "why": (
            "THE UPPER EDGE'S REAL OWNER, and the census's own finding. Three "
            "billing periods is why the book stops at 92 days; D29 recorded "
            "that edge as `the company's memory outruns the book`, which "
            "names no constant and attributes the harness's own calendar to "
            "the company being graded."
        ),
    },
    "PERIOD_SPACING_DAYS": {
        "bounds_resolution": True,
        "sets_edges": ("oldest_age_days",),
        "owning_atom": "D30_the_belief_band_is_this_books_length",
        "why": (
            "The other half of the same arithmetic: the oldest invoice is "
            "`(N_PERIODS - 1)` spacings behind the newest. Never asked before "
            "this census."
        ),
    },
    "BILLING_CYCLE_SPREAD_DAYS": {
        "bounds_resolution": True,
        "sets_edges": ("oldest_age_days",),
        "owning_atom": "D25_ageing_resolution_is_the_harness_calendar",
        "why": (
            "D25 introduced the spread as a RESOLUTION fix for the ageing "
            "dimension and measured it there. It widens the BELIEF band too, "
            "by 20 days, and that was never part of D25's claim -- a "
            "resolution constant whose second effect went unrecorded."
        ),
    },
    # THE FOUR THAT DO NOT. Declared so the census is DIFFERENTIAL: a control
    # on which every entry answers the same way cannot discriminate, and the
    # perturbation check fails these if they ever start setting an edge.
    "DD_FAILURE_WINDOW_DAYS": {
        "bounds_resolution": False,
        "sets_edges": (),
        "owning_atom": "D27_belief_window_saturates_on_this_book",
        "why": (
            "NOT A BAND CONSTANT -- it is the ORIGIN the band is measured "
            "from. The book's ages fix where resolution stops; this fixes "
            "where the scored company sits relative to that -- 308d of "
            "saturated headroom at the old 400, and inside the book at the "
            "organ's default (atom D27). Censused as inert on the "
            "EDGES so the two roles stop being one field."
        ),
        # THE ORGAN DEFAULT THIS CONSTANT SHADOWS, and the fact that it does is
        # DERIVED from `build_scenario`'s own AST rather than declared here --
        # `scenario_organ_default_shadows()` finds every scenario constant this
        # harness hands to a company constructor parameter that has its own
        # default, so the NEXT such constant is covered the day it lands and
        # this pair is checked against the organ rather than believed.
        "shadows_organ_default": ("PaymentObservationConsumer",
                                  "dd_failure_window_days"),
        # AND WHAT THE DIVERGENCE COSTS, MEASURED (atom D27, the finding).
        # A shadowed organ default that has never been costed is the shape this
        # atom is about: the constant's own comment gives a sound REASON for
        # the value and no measurement of what the value buys or spends, and a
        # reader auditing the constant against its comment would never learn
        # that the same choice takes all resolution off the only company
        # parameter the two belief dimensions read.
        #
        # The first four fields are RE-DERIVED on every run by
        # `check_scored_window_provenance` (the organ's signature, this
        # module's constant, and a live book) -- a drift in any of them fires.
        # The `cost` block is a DATED MEASUREMENT with its provenance, not a
        # checked invariant: re-deriving it costs two ~70s sweeps, and the
        # honest way to carry a number too expensive to re-derive per run is to
        # say when it was taken and on what, never to let it read as live.
        "measured_divergence": {
            # NONE SINCE 2026-10-03: the constant IS the organ's default, read
            # off its signature. The shadow stays (the AST still hands this
            # constant to the organ's parameter), so the entry still owes the
            # live fields -- and they now say the gap is closed.
            "organ_default_window_days": 90,
            "harness_window_days": 90,
            "divergence_days": 0,
            # 1 = the scored company is ONE day short of never forgetting on
            # seed 7 (oldest failure 91d); 0 was the old 400, already past it.
            # PREPAYMENT CORRECTION 2026-10-08: UNCHANGED on its subject (seed
            # 7, n=300, oldest failure still 91d).
            "never_forgets_drift_days": 1,
            "scored_saturated": False,
            # WHAT THE OLD 400 COST, kept as the dated measurement that
            # justified the flip. "harness origin" below means the 400.
            "cost": {
                "measured": "2026-08-22",
                "at_head": "34ee29090",
                "how": ("n=300, seeds 7/11/23, shipped build_scenario/"
                        "score_triad/measure_published_resolution_floor with "
                        "the origin substituted in a scratch script; nothing "
                        "monkeypatched inside the scored path"),
                # What the shadowed default would resolve, against what the
                # harness's own origin does. Both figures, through their own
                # shipped scorers, at the 4dp their own consumers render.
                "readable_floor_days_at_harness_origin": {
                    "belief": 310, "belief_population_mix": 314},
                "readable_floor_days_at_organ_default": {
                    "belief": 4, "belief_population_mix": 4},
                "headroom_days_at_harness_origin": (309, 308, 308),
                "headroom_days_at_organ_default": (-1, -2, -2),
                # The recency term the 400 assumes away: scored figure minus
                # the never-forgets figure, at the organ's own default.
                "recency_contribution_at_organ_default": {
                    "belief": (0.0189873, 0.0123457, 0.0058824),
                    "belief_population_mix": (0.0033333, 0.0, 0.0)},
                # AND THE EQUALITY THAT STATES THE FINDING: at the organ's
                # default the never-forgets company reads BIT-IDENTICALLY to
                # what this pair publishes TODAY, on all five dimensions and
                # every seed. Today's figure IS the never-forgets company's.
                "never_forgets_reads_todays_published_figure": True,
                "r13_differential": ("ageing, detection and detection_latency "
                                     "bit-identical across the origin move on "
                                     "every seed -- the knob reaches the two "
                                     "belief dimensions and nothing else"),
            },
        },
    },
    "FIRST_DUE_DATE": {
        "bounds_resolution": False,
        "sets_edges": (),
        "owning_atom": None,
        "why": (
            "Slides the whole book and `as_of` together, so every AGE is "
            "unchanged. The one scenario constant that is genuinely a "
            "relabelling."
        ),
    },
    "PAYMENT_TERMS_DAYS": {
        "bounds_resolution": False,
        "sets_edges": (),
        "owning_atom": "D23_the_latency_grid_resolves_to_the_day",
        "why": (
            "Sets ISSUE dates, not due dates, so it moves no invoice age. It "
            "bounds the DETECTION-LATENCY dimension instead (D23/D24), which "
            "is a resolution claim about a different reading and is registered "
            "there."
        ),
    },
    "BILL_AMOUNT_GBP": {
        "bounds_resolution": False,
        "sets_edges": (),
        "owning_atom": None,
        "why": (
            "A money scale on a book whose every invoice carries it, so it "
            "cancels out of every ratio these dimensions publish and reaches "
            "no date at all."
        ),
    },
    "HARNESS_BOOK_DD_FAILURE_PROB": {
        "bounds_resolution": False,
        "sets_edges": (),
        "owning_atom": None,
        "why": (
            "Sets WHICH invoices fail, never a date: the age band comes from "
            "the calendar constants. Its one route to an edge is DENSITY -- a "
            "sparse book can leave an age unpopulated -- which is why it is "
            "held at the failure-dense pre-2026-10-09 tiers rather than the "
            "world's level (see the constant)."
        ),
    },
    "HARNESS_BOOK_DD_NEVER_LATE": {
        "bounds_resolution": False,
        "sets_edges": (),
        "owning_atom": None,
        "why": (
            "Sets whether a DD that is not returned can pay late, never a "
            "calendar edge: the late-day bands are the world's stress-tier "
            "constants. Held at the pre-2026-10-28 book, on which the "
            "detection dimension was measured (see the constant)."
        ),
    },
}


def measure_scenario_constant_census(
    records: Sequence["PeriodRecord"],
    as_of: date,
    census: Optional[Dict[str, Dict[str, object]]] = None,
    window_days: Optional[int] = None,
) -> Dict[str, object]:
    """MEASURE the census rather than trust it (atom D30).

    Two independent legs, and the census is only worth having because they can
    disagree:

    * PERTURBATION -- move each constant by one day through the predictor and
      record which edges of the age band actually move. This answers
      `bounds_resolution` and `sets_edges` by measurement.
    * CROSS-CHECK -- the predicted band against the band the BUILT book
      presents. The predictor reads only constants; the book is drawn. A
      disagreement means the arithmetic has drifted off the scenario.
    """
    census = SCENARIO_CONSTANT_CENSUS if census is None else census
    base = predict_event_age_span_from_constants()
    moved: Dict[str, Tuple[str, ...]] = {}
    for name in census:
        knob = _SPAN_PREDICTOR_KNOBS.get(name)
        if knob is None:
            moved[name] = ()
            continue
        bumped = predict_event_age_span_from_constants(**{knob: _current(name) + 1})
        moved[name] = tuple(e for e in _SPAN_EDGES if bumped[e] != base[e])
    ages = sorted((as_of - r.due_date).days for r in records)
    # AND THE POPULATION THAT ACTUALLY SETS THE EDGE (atom D30, 2026-08-18).
    # The line above ages EVERY record; the belief edges are read off OBSERVED
    # FAILURES only (`measure_belief_window_resolution`), and those are two
    # different books. The invoice side is dense by construction -- every
    # account draws every period -- so it reaches the constants' band at every
    # draw size from n=24 up, while a failure has to LAND on the extreme
    # invoice, which is a draw. Measuring only the dense one made
    # `describes_this_book` answer True, with zero violations, on books where
    # the failure-side edge was twenty days off the register's declaration:
    # R15's FAIL-OPEN pattern, in the control that exists to stop an edge
    # rotting unnoticed. Both spans are measured now, and the verdict and the
    # caveat both say WHICH of them they are talking about.
    failure_ages = sorted((as_of - r.due_date).days
                          for r in records if r.result == "failed")
    # THE SCORED COMPANY'S WINDOW, OFF THE SCORED COMPANY (2026-08-18).
    # This line read the module constant until that date, so the three
    # `scored_company_*` fields below reported the HARNESS's 400d for every
    # company ever scored: the shipped 90d default, the offline 400d fixture
    # and the live publisher's 6000d company alike, bit-identical while the
    # declared `organ_failure_window_drift_days` moved the real window over a
    # 120x range and moved the belief headline up to three-fold. `window_days`
    # is threaded from `score_triad`, which has held the consumer as its second
    # positional argument all along; None keeps the constant, which is what a
    # caller measuring the SCENARIO rather than a company wants.
    window = DD_FAILURE_WINDOW_DAYS if window_days is None else int(window_days)
    youngest = ages[0] if ages else None
    oldest = ages[-1] if ages else None
    f_youngest = failure_ages[0] if failure_ages else None
    f_oldest = failure_ages[-1] if failure_ages else None
    # THE SCORED COMPANY'S PLACE IN THE BAND IS READ OFF THE BOOK, NOT OFF THE
    # CONSTANTS. `score_triad` also scores live `run_phase2b` populations, whose
    # book these constants do not describe -- and a caveat that quoted the
    # predicted band there would be publishing this scenario's number over
    # somebody else's population, which is the fail-open every Hour since #4 has
    # found in one shape or another. `describes_this_book` is the switch, and
    # the caveat says so out loud when it is False.
    describes = (youngest == base["youngest_age_days"]
                 and oldest == base["oldest_age_days"])
    # THE SAME QUESTION, ASKED OF THE EDGE-SETTING POPULATION. Kept SEPARATE
    # from `describes_this_book` rather than folded into it: the constants
    # genuinely do place the invoices, so the attribution above is sound and
    # must not be made to read red by a question it was never about. What was
    # never honest is a green verdict that reads as though it had covered the
    # edge -- so the second switch exists, and both are published.
    describes_failures = (f_youngest == base["youngest_age_days"]
                          and f_oldest == base["oldest_age_days"])
    return {
        "predicted": base,
        "measured_youngest_age_days": youngest,
        "measured_oldest_age_days": oldest,
        "measured_span_days": None if oldest is None else oldest - youngest,
        "describes_this_book": describes,
        # WHAT THE BELIEF EDGES ARE ACTUALLY READ FROM (atom D30, 2026-08-18).
        "edge_setting_population": "observed failures",
        "n_failure_events": len(failure_ages),
        "measured_failure_youngest_age_days": f_youngest,
        "measured_failure_oldest_age_days": f_oldest,
        "measured_failure_span_days": (
            None if f_oldest is None else f_oldest - f_youngest),
        "describes_this_books_failure_span": describes_failures,
        "moved_edges": moved,
        "subject": scenario_constants(),
        # R12: REPORTED, not tuned. The scored company's own memory against the
        # top of the band THIS book presents.
        "scored_company_window_days": window,
        "scored_company_headroom_days": None if oldest is None else window - oldest,
        "scored_company_is_inert": None if oldest is None else window >= oldest,
        # WHERE THAT NUMBER CAME FROM. A reader cannot otherwise tell a company
        # that genuinely holds 400d from a caller that supplied no company at
        # all -- and those were indistinguishable, on the published artefact,
        # for as long as the defect above lived.
        "scored_company_window_source": (
            "harness_constant" if window_days is None else "scored_consumer"),
    }


def _current(name: str) -> int:
    """The live value of a scenario constant, by name -- read off the module so
    a perturbation cannot quietly test a stale copy."""
    return int(getattr(sys.modules[__name__], name))


def check_scenario_constant_census(
    measured: Dict[str, object],
    census: Optional[Dict[str, Dict[str, object]]] = None,
    register: Optional[Dict[str, Dict[str, object]]] = None,
) -> List[str]:
    """The census's rules, all four able to fail on their own defect (atom
    D30, R15). Returns violations; empty means the census holds."""
    census = SCENARIO_CONSTANT_CENSUS if census is None else census
    register = DIMENSION_DRIFT_RESOLUTION if register is None else register
    out: List[str] = []
    out += _check_census_is_complete(measured, census)
    out += _check_census_edges_are_measured(measured, census)
    out += _check_predictor_matches_the_book(measured)
    out += _check_edge_owners_are_censused(census, register)
    out += _check_census_measured_the_edge_setting_population(measured)
    return out


def _check_census_measured_the_edge_setting_population(
        measured: Dict[str, object]) -> List[str]:
    """FAIL-CLOSED ON THE SUBJECT (atom D30, 2026-08-18).

    The shipped census aged EVERY record and cross-checked that span against
    the constants. The belief edges are read off OBSERVED FAILURES. A census
    that measures only the dense population returns a green verdict about a
    band it did not measure -- so a measurement missing the failure-side keys
    RAISES here rather than passing quietly, which is the R15 FAIL-OPEN rule
    ("passes on missing/zero/empty") applied to the census's own subject."""
    required = ("n_failure_events", "measured_failure_oldest_age_days",
                "describes_this_books_failure_span")
    missing = [k for k in required if k not in measured]
    if missing:
        return [
            f"the census does not measure {sorted(missing)} -- it aged every "
            "record and the belief edges are read off observed FAILURES only, "
            "so a verdict without the edge-setting population is green about a "
            "band it never looked at (the shipped fail-open)"
        ]
    if measured["n_failure_events"] == 0 and measured.get("measured_oldest_age_days") is not None:
        return [
            "this book presents invoices and NO observed failure, so it sets "
            "no belief edge at all -- a census that cross-checked only the "
            "invoice span here would report agreement about a band that does "
            "not exist"
        ]
    return []


def _constants_read(node: ast.AST) -> set:
    """The MODULE-LEVEL scenario constants an expression reads.

    Upper-case `Name` loads that resolve on this module to a VALUE rather than
    to a callable -- deliberately not "to an int", because `FIRST_DUE_DATE` is
    a `date` and a walker keyed on numbers would report this scenario
    shadow-free about any constant that is not one. Names are the whole of it:
    a constant reached through an attribute or a call is not a shadow this
    walker claims to see, and saying so is cheaper than a walker that pretends
    to."""
    module = sys.modules[__name__]
    out = set()
    for sub in ast.walk(node):
        if isinstance(sub, ast.Name) and isinstance(sub.ctx, ast.Load):
            if not sub.id.isupper() or not hasattr(module, sub.id):
                continue
            value = getattr(module, sub.id)
            if not callable(value) and not inspect.ismodule(value):
                out.add(sub.id)
    return out


def scenario_organ_default_shadows(
    fn: Optional[Callable] = None,
) -> Dict[str, Tuple[str, str]]:
    """Every scenario constant this harness hands to a COMPANY constructor
    parameter that has its OWN default -- i.e. every constant that SHADOWS an
    organ default (atom D27).

    DERIVED FROM `build_scenario`'s AST, never listed. That is the R10 half of
    this atom: D27 was found by tripping over one such constant, and a control
    naming `DD_FAILURE_WINDOW_DAYS` could only ever fail on the instance that
    was already known. This finds the NEXT one the day it lands.

    THE DISCRIMINATION IS THE POINT, and this scenario supplies its own null
    control one line apart: `PaymentObservationConsumer(...,
    dd_failure_window_days=window_days)` shadows a default (90) and is
    returned; `LedgerEvent(..., amount_gbp=BILL_AMOUNT_GBP)` passes a module
    constant to a REQUIRED parameter, shadows nothing, and is not. A rule that
    returned both would owe a measured divergence for a constant with no organ
    behind it, and one that returned neither could not fire at all.

    COMPANY-SIDE ONLY, and that is a wall reading rather than a convenience:
    an "organ default" is a value the COMPANY chose for itself, so the class is
    keyed on `__module__` starting `company.`. A harness dataclass of this
    module's own (`PeriodRecord`) has no organ behind its defaults to diverge
    from.

    One level of local indirection is followed (`window_days = CONST + drift`
    then `f(param=window_days)`), because that is the shape the shipped call
    uses and a walker that only read direct `f(param=CONST)` would report this
    scenario as shadow-free -- green, and blind to its own subject.
    """
    fn = build_scenario if fn is None else fn
    tree = ast.parse(textwrap.dedent(inspect.getsource(fn)))
    locals_to_constants: Dict[str, set] = {}
    for sub in ast.walk(tree):
        if isinstance(sub, ast.Assign):
            read = _constants_read(sub.value)
            for tgt in sub.targets:
                if isinstance(tgt, ast.Name) and read:
                    locals_to_constants.setdefault(tgt.id, set()).update(read)
    out: Dict[str, Tuple[str, str]] = {}
    for sub in ast.walk(tree):
        if not isinstance(sub, ast.Call) or not isinstance(sub.func, ast.Name):
            continue
        target = getattr(sys.modules[__name__], sub.func.id, None)
        if not inspect.isclass(target):
            continue
        if not str(getattr(target, "__module__", "")).startswith("company."):
            continue
        try:
            params = inspect.signature(target.__init__).parameters
        except (TypeError, ValueError):
            continue
        for kw in sub.keywords:
            if kw.arg is None or kw.arg not in params:
                continue
            if params[kw.arg].default is inspect.Parameter.empty:
                # A REQUIRED parameter has no default to shadow. This is the
                # null control's own branch.
                continue
            names = set(_constants_read(kw.value))
            if isinstance(kw.value, ast.Name):
                names |= locals_to_constants.get(kw.value.id, set())
            for name in names:
                out[name] = (target.__name__, kw.arg)
    return out


# The `measured_divergence` fields a shadowing constant owes, and that every
# run re-derives. The `cost` block is deliberately NOT here -- it is a dated
# measurement, checked for presence and provenance, never for a live match.
_DIVERGENCE_LIVE_FIELDS = ("organ_default_window_days", "harness_window_days",
                           "divergence_days", "never_forgets_drift_days",
                           "scored_saturated")
_DIVERGENCE_COST_FIELDS = ("measured", "at_head", "how")


def measure_scored_window_provenance(
    records: Optional[Sequence["PeriodRecord"]] = None,
    as_of: Optional[date] = None,
    window_days: Optional[int] = None,
) -> Dict[str, object]:
    """WHERE THE SCORED COMPANY'S MEMORY CAME FROM, and what shadowing the
    organ's own default costs this book (atom D27).

    The organ default is read off the organ's signature; the harness value off
    this module; the never-forgets drift and the saturation off the BOOK the
    caller supplies. Nothing here is copied from a comment, which is the whole
    complaint this atom was minted on -- the constant's stated reason is a
    design note, and a design note standing in for a measurement is what let a
    published figure lose all resolution on the only company parameter it reads
    while every control stayed green.

    Without a book, the two book-derived fields are `None` rather than absent:
    a caller measuring the CONSTANTS is a different question from one measuring
    a company against a population, and reporting 0 for "no book" would say
    "already saturated" about a book that bounds nothing."""
    organ = organ_default_failure_window_days()
    harness = (DD_FAILURE_WINDOW_DAYS if window_days is None
               else int(window_days))
    res = (None if records is None or as_of is None
           else measure_belief_window_resolution(records, as_of,
                                                 window_days=harness))
    return {
        "organ_default_window_days": organ,
        "harness_window_days": harness,
        "divergence_days": harness - organ,
        "origin_is_organ_default": harness == organ,
        "never_forgets_drift_days": (
            None if res is None
            else (None if res["oldest_event_age_days"] is None
                  else max(0, int(res["oldest_event_age_days"]) - harness))),
        "scored_saturated": None if res is None else res["saturated"],
        "scored_headroom_days": None if res is None else res["headroom_days"],
        "shadows": scenario_organ_default_shadows(),
    }


def check_scored_window_provenance(
    measured: Optional[Dict[str, object]] = None,
    census: Optional[Dict[str, Dict[str, object]]] = None,
) -> List[str]:
    """A SHADOWED ORGAN DEFAULT OWES A MEASURED DIVERGENCE (atom D27, R10).

    Returns violations; empty means every scenario constant that shadows a
    company organ's default declares how far it diverges from it and what the
    divergence costs -- with the live half re-derived here and the expensive
    half carrying its date and its subject.

    Both directions fail. A shadow with no declaration is the D27 defect
    itself; a declaration on a constant that shadows nothing is a field
    sprinkled to buy a pass, and it would make the rule undiscriminating --
    which is the failure mode a control like this one actually dies of."""
    census = SCENARIO_CONSTANT_CENSUS if census is None else census
    if measured is None:
        records, _consumer, _book, as_of = build_scenario(
            300, seed=RESOLUTION_SEEDS[0])
        measured = measure_scored_window_provenance(records, as_of)
    shadows = dict(measured.get("shadows") or {})
    out: List[str] = []
    for name in sorted(set(census) - set(shadows)):
        if census[name].get("measured_divergence") is not None:
            out.append(
                f"{name}: declares a `measured_divergence` and `build_scenario`"
                " hands it to no company constructor default -- there is no "
                "organ behind it to diverge FROM, and a rule that accepted "
                "this could be satisfied by every constant in the census"
            )
        if census[name].get("shadows_organ_default") is not None:
            out.append(
                f"{name}: declares `shadows_organ_default` and the AST finds "
                "no such call -- a declaration outliving its call site reads "
                "exactly like a live one"
            )
    for name, pair in sorted(shadows.items()):
        entry = census.get(name)
        if entry is None:
            out.append(
                f"{name}: shadows `{pair[0]}.{pair[1]}` and is not censused at "
                "all -- the D27 shape, before anyone has tripped over it"
            )
            continue
        if tuple(entry.get("shadows_organ_default") or ()) != tuple(pair):
            out.append(
                f"{name}: shadows `{pair[0]}.{pair[1]}` and the census "
                f"declares {entry.get('shadows_organ_default')!r}"
            )
        div = entry.get("measured_divergence")
        if not isinstance(div, dict):
            out.append(
                f"{name}: shadows the organ default `{pair[0]}.{pair[1]}` and "
                "records no `measured_divergence` -- the constant's own "
                "comment is a design note, and a design note standing in for a "
                "measurement is atom D27 itself"
            )
            continue
        for field in _DIVERGENCE_LIVE_FIELDS:
            if field not in div:
                out.append(f"{name}: `measured_divergence` omits `{field}`")
                continue
            got = measured.get(field)
            if got is not None and div[field] != got:
                out.append(
                    f"{name}: declares {field}={div[field]!r} and this run "
                    f"measures {got!r} -- re-derive it (the organ's default, "
                    "this module's origin or the book has moved)"
                )
        cost = div.get("cost")
        if not isinstance(cost, dict):
            out.append(
                f"{name}: declares a divergence and no `cost` -- how far the "
                "harness sits from the organ is not what the divergence BUYS "
                "or SPENDS, and only the second one is the atom"
            )
            continue
        for field in _DIVERGENCE_COST_FIELDS:
            if not cost.get(field):
                out.append(
                    f"{name}: the divergence `cost` omits `{field}` -- a number "
                    "too expensive to re-derive per run carries its date and "
                    "its subject or it reads as live"
                )
    return out


def _check_census_is_complete(measured: Dict[str, object],
                              census: Dict[str, Dict[str, object]]) -> List[str]:
    """FAIL-CLOSED ON THE KEYSET. The subject comes off `build_scenario`'s AST,
    so a constant added to the scenario and never censused raises here instead
    of waiting for an Hour to trip over it -- which is how the first two were
    found."""
    subject = set(measured.get("subject") or ())
    out: List[str] = []
    for name in sorted(subject - set(census)):
        out.append(
            f"{name}: `build_scenario` reads it and the census does not name "
            "it -- an uncensused scenario constant is exactly the shape "
            "D27 and D29 were each found in, one Hour at a time"
        )
    for name in sorted(set(census) - subject):
        out.append(
            f"{name}: censused but `build_scenario` no longer reads it -- a "
            "census entry outliving its constant is a claim about a scenario "
            "that is not there"
        )
    return out


def _check_census_edges_are_measured(
        measured: Dict[str, object],
        census: Dict[str, Dict[str, object]]) -> List[str]:
    """DECLARATION vs PERTURBATION, both directions. A constant that silently
    enters the span arithmetic cannot be declared inert, and one declared to
    bound resolution gets no free credit for saying so."""
    moved: Dict[str, Tuple[str, ...]] = measured.get("moved_edges") or {}
    out: List[str] = []
    for name, entry in sorted(census.items()):
        got = tuple(moved.get(name) or ())
        declared = tuple(entry.get("sets_edges") or ())
        if set(got) != set(declared):
            out.append(
                f"{name}: declared to set {list(declared)} and moving it one "
                f"day moves {list(got)} -- the census is describing an "
                "arithmetic that is not the predictor's"
            )
        if bool(entry.get("bounds_resolution")) != bool(got):
            out.append(
                f"{name}: bounds_resolution={entry.get('bounds_resolution')} "
                f"and the perturbation moved {list(got)} -- a constant's "
                "effect on the band is measured here, never declared"
            )
        if got and not entry.get("owning_atom"):
            out.append(
                f"{name}: it sets {list(got)} and no atom owns it -- an "
                "unowned resolution constant is a silent one, which is the "
                "whole class"
            )
    return out


def _check_predictor_matches_the_book(measured: Dict[str, object]) -> List[str]:
    """THE INDEPENDENCE LEG. The predictor reads constants and no draw; the
    book is built. If the two disagree the arithmetic has drifted off the
    scenario it claims to describe, and every ownership claim above is being
    made about a band nobody presents."""
    pred = measured.get("predicted") or {}
    out: List[str] = []
    for key, got_key, label in (
        ("youngest_age_days", "measured_youngest_age_days", "youngest"),
        ("oldest_age_days", "measured_oldest_age_days", "oldest"),
    ):
        got = measured.get(got_key)
        if got is None:
            out.append(
                f"the book presents no invoice at all, so the {label} edge "
                "cannot be cross-checked -- an unmeasured band reads exactly "
                "like an agreeing one"
            )
        elif got != pred.get(key):
            out.append(
                f"the constants predict a {label} invoice age of "
                f"{pred.get(key)}d and this book presents {got}d -- the span "
                "arithmetic has drifted off `build_scenario`"
            )
    return out


def _check_edge_owners_are_censused(
        census: Dict[str, Dict[str, object]],
        register: Dict[str, Dict[str, object]]) -> List[str]:
    """THE DEFECT THIS HOUR FOUND, closed as a rule. Every saturation edge the
    drift register attributes must be attributed to an atom the census puts on
    that edge -- so an edge can no longer be owned by a sentence about the
    company ("its memory outruns the book") while a harness constant sets it.
    """
    owners = {
        edge: {str(e["owning_atom"]) for e in census.values()
               if edge in tuple(e.get("sets_edges") or ()) and e.get("owning_atom")}
        for edge in _SPAN_EDGES
    }
    pairs = (("own_saturation_atom_below", "youngest_age_days"),
             ("own_saturation_atom_above", "oldest_age_days"))
    out: List[str] = []
    for dim, entry in sorted(register.items()):
        if entry.get("own_drift") != "organ_failure_window_drift_days":
            continue
        for field, edge in pairs:
            atom = entry.get(field)
            if atom is None:
                continue
            if str(atom) not in owners[edge]:
                out.append(
                    f"{dim}.{field}={atom} names an atom the census does not "
                    f"put on the {edge} edge (censused owners: "
                    f"{sorted(owners[edge])}) -- that edge is set by a harness "
                    "constant, and an owner outside the census attributes the "
                    "harness's own calendar to the company being graded"
                )
    return out


def scenario_constant_census_caveat(measured: Dict[str, object]) -> str:
    """The band, its owning constants and the scored company's place in it --
    re-derived from the measurement each call, never quoted (atom D30).

    Attributes the band to the constants ONLY where they demonstrably describe
    the book in hand. On a live `run_phase2b` population they do not, and
    quoting this scenario's [30, 92] over somebody else's book would be the
    fail-open shape, not the caveat."""
    band_owners = sorted(
        n for n, e in SCENARIO_CONSTANT_CENSUS.items() if e.get("bounds_resolution"))
    head = "THE BAND IS THE BOOK'S LENGTH (atom D30, H27 Expert Hour #12). "
    if measured.get("measured_oldest_age_days") is None:
        return head + (
            "This population presents no invoice at all, so it has no age band "
            "and nothing about the belief dimensions' resolution can be read "
            "off it."
        )
    body = (
        "This book's INVOICES span ages between "
        f"{measured['measured_youngest_age_days']}d and "
        f"{measured['measured_oldest_age_days']}d -- a band "
        f"{measured['measured_span_days']}d wide, and a band is a property of "
        "how long the book is, never a sensitivity of the instrument. "
    )
    # AND WHICH POPULATION THE BELIEF EDGES ARE ACTUALLY READ FROM (atom D30,
    # 2026-08-18). Until this sentence existed the invoice span above WAS the
    # sentence, and it was published as the belief dimensions' resolution --
    # while both edges are read off observed failures, a strictly smaller book
    # that need not reach either end of the invoice span.
    if not measured.get("n_failure_events"):
        body += (
            "AND THIS BOOK PRESENTS NO OBSERVED FAILURE AT ALL, so neither "
            "belief dimension resolves any memory error here: the invoice span "
            "above is not their band and nothing about their resolution can be "
            "read off it. "
        )
    else:
        body += (
            "THE BELIEF DIMENSIONS' OWN BAND IS SMALLER, and is the one that "
            "sets their edges: they read OBSERVED FAILURES only, which here "
            f"span {measured['measured_failure_youngest_age_days']}d to "
            f"{measured['measured_failure_oldest_age_days']}d over "
            f"{measured['n_failure_events']} events. "
        )
        if not measured.get("describes_this_books_failure_span"):
            body += (
                "THAT IS NOT THE INVOICE SPAN: a failure has to LAND on the "
                "extreme invoice for the two to coincide, and on this book it "
                "did not -- so the constants below attribute the INVOICE band "
                "and the belief band above is measured here, not attributed. "
            )
    if measured.get("describes_this_book"):
        body += (
            f"On THIS book those edges are arithmetic over {band_owners}: "
            "four harness constants, three of which no Expert Hour had asked "
            "before the census. "
        )
    else:
        body += (
            "This is NOT the offline scenario's book, so the census's "
            f"constants ({band_owners}) do not attribute these edges -- the "
            "band above is measured here and owned by whatever placed this "
            "population's invoices. "
        )
    if measured.get("scored_company_is_inert"):
        body += (
            "AND THE SCORED COMPANY SITS OUTSIDE IT: it holds "
            f"{measured['scored_company_window_days']}d of memory, "
            f"{measured['scored_company_headroom_days']}d past the top of the "
            "band, so every belief figure here is read at a point where the "
            "one company parameter these dimensions depend on is inert by "
            "construction (reported, never tuned -- R12)."
        )
    elif measured.get("scored_company_is_inert") is False:
        # THE OTHER DIRECTION, WHICH HAD NO SENTENCE AT ALL UNTIL 2026-08-18.
        # While the window above was read off the harness constant this branch
        # was unreachable on every book the constant cleared, so the caveat
        # could only ever say "ignore this parameter" -- the single direction a
        # reader must not be told wrongly. A company INSIDE the band is one
        # whose memory is doing work on the figure beside it, and the shipped
        # 90d default is exactly such a company on this book.
        body += (
            "AND THE SCORED COMPANY SITS INSIDE IT: it holds only "
            f"{measured['scored_company_window_days']}d of memory against a "
            f"top of {measured['measured_oldest_age_days']}d, i.e. "
            f"{-int(measured['scored_company_headroom_days'])}d SHORT of it, "
            "so events this book carries fall outside the company's memory and "
            "the belief figures here MOVE with that parameter -- they are not "
            "read at an inert point and must not be compared with figures that "
            "were (reported, never tuned -- R12)."
        )
    return head + body


# ---------------------------------------------------------------------------
# THE READER'S OWN RESOLUTION, and each belief figure's OWN floor
# (atom D33, H27 Expert Hour #15, 2026-08-11)
#
# HOUR #14 LEFT THIS AS LEAD 2. Its contract checks one cell's number against
# the published figure -- `detection_latency`/recon, the only cell whose reading
# is day-linear either way -- and the other six moving cells carry caveats whose
# numbers are BANDS and EDGES that nothing compares with the figure they ride
# on. Asked of the two belief cells, the answer is that the number is not the
# figure's at all:
#
#   * `measure_belief_window_resolution` computes `smallest_visible_shortening_
#     days` = headroom + 1, the smallest window shortening that drops any
#     observed event out of the company's memory. Its own docstring is careful
#     -- shortening by more "MAY be visible ... which is the organ's business
#     and not this predictor's" -- and NOBODY EVER ASKED THE ORGAN.
#   * `belief_resolution_caveat` published that bound as "the smallest memory
#     error IT can resolve at all", on BOTH belief dimensions, byte-identical.
#     Measured (n=300): the bound is 310/309/309 on seeds 7/11/23 while `belief`
#     resolves 310/310/309 and `belief_population_mix` resolves 310/314/312. So
#     the sentence is a day out on one figure and FIVE days out on the other,
#     and two figures whose measured resolution differs by four days on one seed
#     carried one number between them.
#
# A bound on what ANY figure here could resolve is a real and useful thing to
# publish; what it may not do is stand in the sentence where the figure's own
# resolution goes. That is the D32 wrong-subject class one register over, and
# this time the subject is not an adjacent reading but the BOOK.
#
# WHY THE EPSILON IS NOT A MAGIC NUMBER. Both belief gaps reach their reader
# through a `.4f` render (`background.gap_metric.format_belief_summary` and the
# live writer's own mix line), so a difference below half a step of that is not
# a reading at all -- and bit-equality, which every collapse measurement in
# this module uses, counts one. Measured live: `belief_population_mix` at seed
# 11 "moves" at drifts -310..-313 by 1.4e-17, which is what put its declared
# saturation edge at -309 when the reader's own precision puts it at -313. That
# predicate is D33's reshape and is deliberately NOT changed here.
# ---------------------------------------------------------------------------

# ---------------------------------------------------------------------------
# PUBLISHED_GAP_CONSUMERS -- the precision EACH figure reaches ITS OWN reader
# at (atom D34, H27 Expert Hour #16)
#
# Hour #15 installed the epsilon as "the reader's own precision, not a
# tolerance", re-read out of the consumers' source so that "a consumer that
# starts publishing 6dp fails the control instead of leaving the epsilon
# stale". Measured one Hour later, it failed neither way:
#
#   * IT COULD NOT FAIL ON THE CHANGE IT WAS BUILT FOR. The re-read collected
#     EVERY `.Nf` in the anchored function and asked only whether 4 was among
#     them -- and `format_belief_summary` renders three other RATES at `.4f`
#     and the mean steps at `.2f`, so it already returned {2, 4} rather than a
#     precision. Mutated live: move the BELIEF GAP's own render to `.6f`, the
#     set becomes {2, 4, 6}, and the check still passes. A membership test over
#     every number in a function is not a check on the one number the figure is.
#   * IT WAS THE BELIEF READER'S PRECISION, DECLARED AS EVERY READER'S. The
#     keyset was two hand-typed consumer sites, both BELIEF, while five
#     dimensions are published. Read off the shipped renderers: `detection` and
#     both belief figures 4dp -- and `ageing` **3dp** (`format_ageing_summary`
#     renders `balanced_bucket_displacement`, which IS the gap, at `.3f`) and
#     `detection_latency` **2dp** (`format_detection_latency_summary`:
#     `f"{mean:.2f} days mean"`). One global constant, ten times too fine for
#     one published figure and a HUNDRED times too fine for another.
#
# Not merely latent, either: `_own_floor_clause` publishes "at the 4dp every
# consumer renders these gaps at" to the reader of both belief numbers, and
# that sentence is false of two of the five figures this module publishes.
#
# So the precision is PER DIMENSION, the keyset is DERIVED from
# `published_dimensions`, and each number is read off the format spec that
# renders THAT DIMENSION'S GAP -- through the local alias where the renderer
# uses one (`mean = c.get("mean_lag_days")`), and through the COMPONENT where
# the gap reaches the reader as one, with that alias checked NUMERICALLY
# against the gap rather than believed by name.
#
# WHAT IT DOES NOT CHANGE (R12). Measured at each dimension's OWN reader
# precision, every declared band, edge and collapse run in
# `DIMENSION_DRIFT_RESOLUTION` and `ORGAN_QUERY_GRID` still holds exactly --
# under the terms knob and the recon knob, on the dense book-derived grids,
# n=300, seeds 7/11/23. That answers Hour #15's lead 1: the bit-equality
# divergence atom D33 owns is confined to the belief cells, and no published
# number moves here.
# ---------------------------------------------------------------------------

# WHERE EACH PUBLISHED FIGURE MEETS ITS READER. `decimals` is the DECLARATION;
# `measure_published_reading_precision` reads the real one out of the renderer's
# own source and `check_published_reading_precision` fails on the difference --
# a declared precision nobody re-reads is the claim this atom is about.
#
# `carrier` says HOW the gap reaches the render site, because it does not
# always arrive as `.gap`:
#   ("gap", None)          -- the render formats the `GapResult`'s own `.gap`
#   ("component", "<key>") -- the render formats a COMPONENT that carries the
#                             gap (the ageing headline is published as
#                             `balanced_bucket_displacement`, the latency
#                             headline as `mean_lag_days`). The claim that the
#                             component IS the gap is checked numerically
#                             against a real scoring, never taken on the name.
PUBLISHED_GAP_CONSUMERS: Dict[str, Dict[str, object]] = {
    "belief": {
        "module": "background/gap_metric.py",
        "renderer": "format_belief_summary",
        "carrier": ("gap", None),
        "decimals": 4,
        # MEASURED, not read off the format spec (Expert Hour #19). Until that
        # Hour this figure had NO artefact-side site at all: the component sweep
        # found none, and its control was silent about that, so the 4dp came
        # from D34's AST read of this renderer and nothing else.
        # WITHDRAWN, NOT DELETED (the door retirement, 2026-08-21): `door:coupled-gaps#note`
        # at 4dp. Hour #21 measured it on the rendered pixel and it was true
        # then; the ruling in `03dd8c49e` retired the door that rendered it.
        "reader_renders": (
            ("renderer:background/gap_metric.py::format_belief_summary", 4),
        ),
        # AND IN THE PUBLISHED NOTE (atom D36, Hour #20) -- the same string, now
        # measured where the reader actually gets it rather than on the
        # renderer's own return value.
        "component_renders": (("note", 4),),
    },
    "belief_population_mix": {
        # NOT a formatter of its own: the mix figure is rendered inline by the
        # live writer, which is why the pre-Hour re-read had to match it by
        # LINE rather than by function.
        "module": "background/live_payment_triad.py",
        "renderer": "measure_and_write",
        "carrier": ("gap", None),
        "decimals": 4,
        # ITS ONE REAL READER SITE, AND IT TOOK THREE HOURS TO FIND (atom D36,
        # Hour #20). Hour #17 declared `belief_population_mix.note` -- a
        # component of the MIX's own GapResult, which the ledger writer never
        # carries: `to_ledger_entry` publishes the DETECTION headline's
        # components and no others. Where this figure actually meets a reader
        # is the composer's own inline `{...gap:.4f}` in the published note.
        # Same precision, so no epsilon moves -- but its coverage had been
        # supplied by a string nobody is handed, and the per-dimension vacuity
        # guard Hour #19 built to catch exactly "this figure has never met an
        # artefact" was passing on it.
        "component_renders": (("note", 4),),
        # ITS RENDERER IS A METHOD, so no call on a bare result reproduces the
        # string its reader is handed; its coverage comes from the component
        # site above -- and, from Hour #21 until the door was retired, from the
        # SAME string one hand-off further on, printed verbatim at 4dp.
        # WITHDRAWN (the door retirement, 2026-08-21): `door:coupled-gaps#note` at 4dp. This entry is
        # now the one that shows what the withdrawal cost -- its `reader_renders`
        # is EMPTY, so every surface it has left is a component of the published
        # note, and the per-dimension vacuity guard below is carrying it alone.
        "reader_renders": (),
        # THE SIBLING COINCIDENCE (Expert Hour #19). This figure's value can turn
        # up at 4dp inside `format_belief_summary`, which does not render it:
        # what that renderer prints there is belief's PER-CASE DISAGREEMENT
        # rate. At the old 400 origin the two were equal on every book measured
        # (seeds 7/11/23/101/999), and this comment said no real book performs
        # the permutation that separates them (D19). That was a saturation
        # artefact (atom D27, FRAME 28.3): a company that FORGETS performs it,
        # under-calling accounts without moving the mix as far, and at the
        # organ's default the two separate on all five seeds (e.g. seed 7
        # 0.0833 / 0.0900). Kept declared because the reader walk still lists
        # the site as cross-attributed, and a value-only sweep must never move
        # this figure's epsilon on the strength of the other one's precision.
        "value_collisions": (
            "renderer:background/gap_metric.py::format_belief_summary",
        ),
    },
    "detection": {
        "module": "background/gap_metric.py",
        "renderer": "format_detection_summary",
        "carrier": ("gap", None),
        "decimals": 4,
        # THE FIRST SITE ANY SWEEP OF THIS MODULE HAS FOUND OUTSIDE ITS OWN
        # PROCESS (Expert Hour #19, closing Hour #18's lead 1). This is the only
        # figure `measure_and_write` hands downstream as a NUMBER, so it is the
        # only one the Proof door can render at a precision of its own: it does,
        # at 3dp, via `fmtGap`. Coarser than the declared 4dp, so no epsilon
        # moves -- but it is now measured on the rendered pixel every run
        # instead of having been looked at once by hand.
        # AND AT 4dp ON THE SAME DOOR (atom D36, Hour #20): the door prints the
        # composed note, and this figure's own renderer renders it at 4dp
        # inside that note, so the panel shows this reader both precisions.
        # Invisible until the walk started carrying the composed note -- the
        # scorer's note, which the walk used to write itself, does not contain
        # `format_detection_summary`'s output.
        # SPLIT BY DOOR REGION (atom D37, Hour #21). The 3dp and the 4dp are two
        # DIFFERENT surfaces with two different provenances -- `fmtGap` on the
        # carrier this figure alone is handed as a number, and the composed note
        # the panel prints verbatim for all five -- and while the door was one
        # search string that distinction could not be written down.
        # WITHDRAWN (the door retirement, 2026-08-21): `door:coupled-gaps#gap-val` at 3dp
        # and `door:coupled-gaps#note` at 4dp. This is the figure that loses
        # most -- the 3dp `fmtGap` render was the ONLY site any sweep of this
        # module ever found outside its own process, and it is gone with the
        # door. Nothing about the number changed (R12): what changed is that
        # the reader who was shown it no longer exists.
        "reader_renders": (
            ("renderer:background/gap_metric.py::format_detection_summary", 4),
        ),
        "component_renders": (("note", 4),),
    },
    "detection_latency": {
        # A HUNDRED TIMES COARSER THAN THE GLOBAL CONSTANT CLAIMED. The reader
        # of this figure is given two decimals of a number around 2.34 days.
        "module": "tools/couple_w2_11_d5.py",
        "renderer": "format_detection_latency_summary",
        "carrier": ("component", "mean_lag_days"),
        "decimals": 2,
        # The coarsest figure of the five, and until Expert Hour #19 the one
        # with the widest gap between what was declared and what any artefact
        # had been shown to do: the global constant D34 replaced claimed 4dp
        # for a number its reader gets two decimals of, and nothing on the
        # artefact side had ever confirmed the 2 either.
        # WITHDRAWN (the door retirement, 2026-08-21): `door:coupled-gaps#note` at 2dp.
        "reader_renders": (
            ("renderer:tools/couple_w2_11_d5.py::format_detection_latency_summary", 2),
        ),
        "component_renders": (("note", 2),),
    },
    "ageing": {
        # `format_ageing_summary` never renders `.gap` at all -- the headline
        # reaches the reader as the component, at 3dp.
        #
        # THE 6dp READER DOES NOT EXIST (atom D36, H27 Expert Hour #20; this
        # entry said 6 from Hour #17 until Hour #20 measured it). Hour #17 moved
        # this figure's declared precision 3 -> 6 -- a THOUSANDFOLD, epsilon
        # 5e-4 -> 5e-7 -- on `ageing.ordinal_direction_caveat`, which
        # `_ageing_direction_note` really does render at `.6f`. What was never
        # checked is whether anybody is handed that string. It is a component of
        # the AGEING GapResult, and `measure_and_write` publishes
        # `to_ledger_entry(result["detection"])`: the HEADLINE's components and
        # nothing else. Measured on the live `coupled_gap_ledger.json` the Proof
        # door reads -- 19 published component keys, all detection's; this
        # figure rendered once, at 3dp (`ageing displacement 0.887`); every
        # 6dp-or-finer literal in the entry accounted for as a
        # `remittance_attribution` measure or the `measured_at` timestamp, and
        # `balanced_bucket_displacement` not among them. Hour #17 read Hour
        # #15's "consumers read `components`" -- true of the ONE result that
        # becomes the entry -- as true of all five dimensions' components.
        "module": "background/gap_metric.py",
        "renderer": "format_ageing_summary",
        "carrier": ("component", "balanced_bucket_displacement"),
        "decimals": 3,
        # WHERE IT IS ACTUALLY RENDERED: the published note, at the same 3dp its
        # own renderer produces -- the two methods agreeing, which is what the
        # 6dp declaration had been sitting on top of.
        "component_renders": (("note", 3),),
        # The renderer's own output shows the carrier at 3dp -- the artefact-side
        # confirmation of the number D34 read off this function's format spec by
        # AST. Two independent methods, agreeing, and now agreeing with the
        # published note as well.
        # WITHDRAWN (the door retirement, 2026-08-21): `door:coupled-gaps#note` at 3dp.
        "reader_renders": (
            ("renderer:background/gap_metric.py::format_ageing_summary", 3),
        ),
    },
}

# DOES A FETCHABLE JSON ARTEFACT COUNT AS A READER SURFACE? DECIDED: NO -- BUT
# THAT IS NOT THE SAME AS THE FIGURES BEING UNPUBLISHED (the door retirement, 2026-08-21).
# The retired door's finding left this open, because withdrawing the door's
# regions raises it directly: the per-pair figures are STILL published, as JSON.
# `/data/proof.json` answers 200 and carries fifteen pairs with `value`,
# `components`, `baseline_g0`/`raw_gap` and `note`. What was lost is the
# RENDERED surface, not the publication.
#
# The answer follows from this module's own carrier/render boundary rather than
# from a new rule. A RENDER is the figure's digits inside a string SOMEBODY
# CHOSE the precision of; a CARRIER is the figure as a number, whose digits are
# the double's and which nobody chose. Applied to `proof.json`:
#   * `value`, `components`, `baseline_g0`, `raw_gap` are CARRIERS. They were
#     never reader surfaces and are not ones now -- serialising a float does
#     not make its width a precision, which is the whole of lead 2 above.
#   * `note` is a STRING whose digits each figure's own renderer chose. That is
#     why `component_renders` and the `renderer:` sites SURVIVE the door's
#     retirement: they measure a precision that exists and is published, and
#     they are what every epsilon in this register is now set from.
# What does NOT survive is the claim R11 is about -- the rendered value a reader
# is shown. Nobody is shown `proof.json`; it is fetched by pages, and the one
# page that fetches it prints aggregates. So, said out loud rather than left to
# be inferred: **no published figure of this pair currently meets a reader on a
# rendered surface.** Its epsilons rest on chosen precisions in a published
# string, which is honest evidence of a precision and is NOT evidence of a
# reader. That sentence is the accepted limitation, and
# `check_door_retirement_still_holds` is what stops it becoming a comfortable
# one: the day any page renders these rows again, it fires.
#
# THE RENDER SITES PAST THE COMPONENT STRINGS (atom D35, Expert Hour #19).
# `reader_renders` is where each figure meets a reader on a surface the
# component sweep structurally cannot see -- its own declared renderer's output,
# and the Proof door -- as (site key, decimals), MEASURED on two scorings and on
# the door's rendered pixel. `value_collisions` is the other resolution the
# walk's cross-attribution demands: a surface where this figure's digits appear
# but a DIFFERENT quantity is what is being printed.
_READER_WALK_FIELDS = ("reader_renders", "value_collisions")

# THE RENDER SITES OUTSIDE THE DECLARED RENDERER (atom D35, Expert Hour #17).
# `also_rendered_at` is every OTHER precision this figure legitimately reaches a
# reader at; `component_renders` is where, as (component key, decimals), and
# both are MEASURED off a real scoring rather than believed -- a declared site
# the sweep cannot find fails exactly as loudly as an undeclared one it can.
_RENDER_SITE_FIELDS = ("also_rendered_at", "component_renders")


def published_reading_decimals(dimension: str,
                               register: Optional[Dict[str, Dict[str, object]]] = None) -> int:
    """The decimal places THIS figure's own consumer renders it at (atom D34).

    A dimension nobody declared RAISES rather than falling back to a house
    default: the fallback IS the defect this atom closes -- a global default is
    exactly what put the belief reader's precision on the latency figure.
    """
    register = PUBLISHED_GAP_CONSUMERS if register is None else register
    entry = register.get(dimension)
    if entry is None:
        raise AssertionError(
            f"`{dimension}` has no entry in PUBLISHED_GAP_CONSUMERS, so the "
            "precision its reader is given is UNKNOWN -- and assuming the "
            "house default is atom D34's defect (the belief reader's 4dp was "
            "assumed for a figure published at 2dp). Declare its consumer."
        )
    return int(entry["decimals"])


def published_reading_epsilon(dimension: Optional[str] = None,
                              *,
                              decimals: Optional[int] = None) -> float:
    """HALF A STEP of the precision THIS figure's reader is given (atom D33,
    made per-figure by atom D34).

    A difference smaller than this cannot appear in that figure's published
    rendering, so counting it as one company being told apart from another is
    the D28 fail-open in another costume: an instrument that has stopped
    reading, recorded as resolution.

    A caller that names NEITHER a dimension nor an explicit precision gets an
    explicit REFUSAL, on the `_own_floor_clause` precedent: the figures do not
    share a precision (2dp to 4dp across the five), so a default would hand one
    figure's reader-step to another -- which is how this atom was found.
    """
    if decimals is None:
        if dimension is None:
            # THE SPREAD IS INTERPOLATED FROM THE REGISTER, never typed into
            # the sentence (atom D35): the pre-Hour text said "ageing 3dp" and
            # would have gone on saying it after the declaration moved to 6.
            spread = ", ".join(
                f"{d} {PUBLISHED_GAP_CONSUMERS[d]['decimals']}dp"
                for d in sorted(PUBLISHED_GAP_CONSUMERS))
            raise AssertionError(
                "published_reading_epsilon() was called without naming a "
                "figure. The five published dimensions do NOT share a reader "
                f"precision ({spread} -- the FINEST render each figure reaches "
                "a reader at, measured off every site that renders it, atoms "
                "D34/D35), so there is no epsilon to return that is not some "
                "other figure's."
            )
        decimals = published_reading_decimals(dimension)
    return 0.5 * (10.0 ** -int(decimals))


def _format_spec_decimals(node: object) -> Optional[int]:
    """The N of a `.Nf` render, or None where the spec is not a fixed-point one.

    A spec this cannot read is NOT a precision it may assume -- it returns None
    and the caller raises, because an unreadable render is an unmeasured one.
    """
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        text = node.value
    elif isinstance(node, ast.JoinedStr):
        if any(not isinstance(p, ast.Constant) for p in node.values):
            return None
        text = "".join(str(p.value) for p in node.values)
    else:
        return None
    m = re.fullmatch(r"[^.]*\.(\d+)f", text.strip())
    return int(m.group(1)) if m else None


def _is_gap_carrier(node: object, dimension: str) -> bool:
    """Whether this expression IS the named dimension's gap.

    `result.gap` inside that dimension's own renderer is it; `result[<dim>].gap`
    is it only for THAT key, which is what lets one shared function (the live
    writer's `measure_and_write`) render several figures without this control
    picking up a sibling's precision -- the D32 wrong-subject rule applied to
    the render site.
    """
    if not (isinstance(node, ast.Attribute) and node.attr == "gap"):
        return False
    base = node.value
    if isinstance(base, ast.Subscript):
        key = base.slice
        if isinstance(key, ast.Index):        # pragma: no cover - py<3.9 shape
            key = key.value                   # type: ignore[attr-defined]
        return isinstance(key, ast.Constant) and key.value == dimension
    return True


def _is_component_carrier(node: object, component: str) -> bool:
    """Whether this expression reads the named component -- `c.get("k")`,
    `c["k"]`, or `result.components.get("k")`."""
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) \
            and node.func.attr == "get" and node.args:
        first = node.args[0]
        return isinstance(first, ast.Constant) and first.value == component
    if isinstance(node, ast.Subscript):
        key = node.slice
        if isinstance(key, ast.Index):        # pragma: no cover - py<3.9 shape
            key = key.value                   # type: ignore[attr-defined]
        return isinstance(key, ast.Constant) and key.value == component
    return False


def _find_renderer(tree: ast.AST, name: str) -> Optional[ast.AST]:
    """The renderer by name ANYWHERE in the module -- the mix figure's is a
    METHOD, which is why a top-level `def <name>` scan could not find it and the
    pre-Hour control fell back to matching lines."""
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) \
                and node.name == name:
            return node
    return None


def measure_published_reading_precision(
    *,
    register: Optional[Dict[str, Dict[str, object]]] = None,
    repo_root: Optional[Path] = None,
    result: Optional[Dict[str, object]] = None,
) -> Dict[str, Dict[str, object]]:
    """READ EACH FIGURE'S REND PRECISION OFF ITS OWN CONSUMER'S SOURCE (D34).

    Returns, per dimension: `decimals` (the render specs found for THIS gap),
    `declared_decimals`, `epsilon`, and -- for a component carrier -- whether
    that component really is the gap and by how much it differs.

    Everything this cannot read RAISES rather than returning an empty row: an
    absent consumer file, a renderer that is not there, or a gap with no
    fixed-point render at all is an UNAVAILABLE check, which is a FAILED check
    (R15). The pre-Hour version returned `()` for a missing file and its caller
    read that as agreement.
    """
    register = PUBLISHED_GAP_CONSUMERS if register is None else register
    root = Path(__file__).resolve().parents[1] if repo_root is None else Path(repo_root)
    out: Dict[str, Dict[str, object]] = {}
    for dim in sorted(register):
        entry = register[dim]
        rel, fn_name = str(entry["module"]), str(entry["renderer"])
        kind, component = tuple(entry["carrier"])          # type: ignore[misc]
        path = root / rel
        if not path.exists():
            raise AssertionError(
                f"`{dim}` declares its consumer at {rel} and that file is not "
                "there -- an unreadable consumer is an UNMEASURED precision, "
                "never an agreeing one (the pre-Hour re-read returned an empty "
                "tuple here and passed)"
            )
        fn = _find_renderer(ast.parse(path.read_text()), fn_name)
        if fn is None:
            raise AssertionError(
                f"`{dim}` declares its render in {rel}::{fn_name} and no such "
                "function exists -- a renderer nobody can find cannot have "
                "been read"
            )
        # ONE LEVEL OF LOCAL ALIAS. `format_detection_latency_summary` renders
        # `mean`, assigned from the component two lines up; a walker that only
        # matched the carrier expression itself would find no render at all and
        # would have to guess.
        aliases = set()
        for node in ast.walk(fn):
            if not isinstance(node, ast.Assign) or len(node.targets) != 1:
                continue
            target = node.targets[0]
            if not isinstance(target, ast.Name):
                continue
            if kind == "gap" and _is_gap_carrier(node.value, dim):
                aliases.add(target.id)
            elif kind == "component" and _is_component_carrier(
                    node.value, str(component)):
                aliases.add(target.id)

        def _is_carrier(node: object) -> bool:
            if isinstance(node, ast.Name) and node.id in aliases:
                return True
            if kind == "gap":
                return _is_gap_carrier(node, dim)
            return _is_component_carrier(node, str(component))

        found: Dict[int, List[str]] = {}
        for node in ast.walk(fn):
            # (a) f"{x:.Nf}"
            if isinstance(node, ast.FormattedValue) and _is_carrier(node.value):
                d = _format_spec_decimals(node.format_spec)
                if d is not None:
                    found.setdefault(d, []).append("f-string")
            # (b) format(x, ".Nf")
            elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name) \
                    and node.func.id == "format" and len(node.args) == 2 \
                    and _is_carrier(node.args[0]):
                d = _format_spec_decimals(node.args[1])
                if d is not None:
                    found.setdefault(d, []).append("format()")
            # (c) HELPER("<component>", ".Nf") -- the ageing headline reaches
            #     its reader through `_num(key, fmt)`, so the carrier is a
            #     CONSTANT argument rather than an expression.
            elif isinstance(node, ast.Call) and kind == "component" \
                    and len(node.args) >= 2 \
                    and isinstance(node.args[0], ast.Constant) \
                    and node.args[0].value == component:
                for arg in node.args[1:]:
                    d = _format_spec_decimals(arg)
                    if d is not None:
                        found.setdefault(d, []).append("helper")
        if not found:
            raise AssertionError(
                f"`{dim}`: no fixed-point render of its gap found in "
                f"{rel}::{fn_name} (carrier {kind}/{component!r}). A figure "
                "whose render this cannot read has an UNMEASURED reader "
                "precision, and every band certified against it would be "
                "certified against a guess"
            )
        row: Dict[str, object] = {
            "module": rel,
            "renderer": fn_name,
            "carrier": (kind, component),
            "decimals": tuple(sorted(found)),
            "sites": {d: tuple(v) for d, v in sorted(found.items())},
            "declared_decimals": int(entry["decimals"]),
            # EVERY PRECISION THE READER IS DECLARED TO MEET, not just the
            # renderer this register names (atom D35).
            "declared_render_decimals": tuple(sorted(
                {int(entry["decimals"])}
                | {int(d) for d in (entry.get("also_rendered_at") or ())})),
            "declared_component_renders": tuple(
                (str(k), int(d))
                for k, d in (entry.get("component_renders") or ())),
            "epsilon": published_reading_epsilon(decimals=int(entry["decimals"])),
            "carrier_is_the_gap": None,
            "carrier_gap_delta": None,
        }
        # THE ALIAS, MEASURED. "`balanced_bucket_displacement` is the ageing
        # gap" is a claim about arithmetic in another module; a component that
        # has drifted from the gap would put this control's precision on a
        # number the reader is not being given.
        if kind == "component" and result is not None:
            gap = result[dim].gap                          # type: ignore[index]
            got = result[dim].components.get(str(component))   # type: ignore[index]
            if gap is None or got is None:
                row["carrier_is_the_gap"] = False
                row["carrier_gap_delta"] = None
            else:
                delta = abs(float(got) - float(gap))
                row["carrier_is_the_gap"] = delta <= published_reading_epsilon(
                    decimals=int(entry["decimals"]))
                row["carrier_gap_delta"] = delta
        out[dim] = row
    return out


def check_published_reading_precision(
    measured: Dict[str, Dict[str, object]],
    published: Optional[Sequence[str]] = None,
) -> List[str]:
    """Put every declared reader precision on trial against the source (D34).

    The keyset is DERIVED from `published_dimensions` when it is supplied, so
    both ways a register stops describing the code RAISE: a figure published
    with no consumer entry has an unknown reader precision (and would be handed
    a default -- this atom's defect), and an entry for a figure nobody publishes
    reads exactly like a live one.
    """
    if published is not None:
        missing = sorted(set(published) - set(measured))
        if missing:
            raise AssertionError(
                f"published {missing} with no PUBLISHED_GAP_CONSUMERS entry -- "
                "the precision those readers are given is undeclared, and the "
                "house default is what put a 4dp epsilon on a 2dp figure"
            )
        orphan = sorted(set(measured) - set(published))
        if orphan:
            raise AssertionError(
                f"PUBLISHED_GAP_CONSUMERS declares {orphan}, which "
                "`published_dimensions` does not publish -- an entry for a "
                "figure nobody renders is the fail-silent shape this register "
                "refuses"
            )
    out: List[str] = []
    for dim in sorted(measured):
        row = measured[dim]
        decimals = tuple(row["decimals"])                  # type: ignore[arg-type]
        declared = int(row["declared_decimals"])           # type: ignore[arg-type]
        declared_set = set(row["declared_render_decimals"])  # type: ignore[arg-type]
        # EVERY PRECISION FOUND MUST BE DECLARED, AND EVERY DECLARED ONE FOUND
        # (atom D35). D34's rule was "two precisions -> no epsilon, refuse to
        # guess"; the reshape is that there IS no guess -- a reader given 6dp
        # somewhere can tell two companies apart at 1e-6 whatever a second site
        # rounds to -- so the epsilon is half a step of the FINEST, and the
        # guard moves onto the SET rather than being dropped with the rule.
        undeclared = sorted(set(decimals) - declared_set)
        if undeclared:
            out.append(
                f"{dim}: declares {sorted(declared_set)}dp and "
                f"{row['module']}::{row['renderer']} renders its gap at "
                f"{list(decimals)} -- {undeclared} is a reader precision "
                "nobody declared, and every band certified against the "
                "declared epsilon was certified at "
                f"{10.0 ** (max(undeclared) - declared):g}x the reader's step"
            )
        phantom = sorted(declared_set - set(decimals) - {
            d for _k, d in row["declared_component_renders"]})  # type: ignore[union-attr]
        if phantom:
            out.append(
                f"{dim}: declares renders at {phantom}dp that no site in "
                f"{row['module']}::{row['renderer']} and no component render "
                "produces -- a declared precision the sweep cannot find is a "
                "debt entry outliving its debt"
            )
        finest = max(set(decimals) | declared_set)
        if declared != finest:
            out.append(
                f"{dim}: sets its epsilon from {declared}dp while the finest "
                f"render its reader is given is {finest}dp -- half a step of "
                "the coarser number is not the smallest difference this reader "
                f"can see, it is {10.0 ** (finest - declared):g}x it"
            )
        kind = tuple(row["carrier"])[0]                    # type: ignore[arg-type]
        if kind == "component":
            state = row["carrier_is_the_gap"]
            if state is None:
                out.append(
                    f"{dim}: reaches its reader through the component "
                    f"{tuple(row['carrier'])[1]!r} and NOTHING checked that "
                    "component against the gap -- an unavailable check is a "
                    "failed check (R15), because a component that has drifted "
                    "puts this precision on a number nobody is shown"
                )
            elif state is not True:
                out.append(
                    f"{dim}: publishes {tuple(row['carrier'])[1]!r} as its "
                    "headline and that component differs from the gap by "
                    f"{row['carrier_gap_delta']!r} -- more than the reader's "
                    "own step, so it is not the figure this precision is about"
                )
    return out


# ---------------------------------------------------------------------------
# RENDER SITES ARE A SET, NOT A FUNCTION
# (atom D35_the_render_site_sweep_stops_at_this_processs_edge, Hour #17)
# ---------------------------------------------------------------------------
# THE DEFECT, MEASURED. D34 reads each figure's reader precision off the format
# spec in ONE named function per figure. The ageing headline reaches its reader
# through two: `format_ageing_summary` at `.3f`, and `_ageing_direction_note` at
# `.6f`, into the component `ordinal_direction_caveat` -- and a component is
# precisely what Hour #15 established consumers read ("the ledger writer, the
# live wiring and the dashboard read `components` and never the prose"). So the
# register declared 3dp for a figure whose reader is handed 6, and every band,
# floor and collapse certified "at the reader's own precision" for this
# dimension was certified at 1000x its step. D34's own R15 list claims a
# mutation "one gap rendered at two precisions" fires -- it fires only INSIDE
# the anchored function, so the shipped two-precision state was invisible to
# the control built to detect exactly it (the seventh time a control of this
# module has been escaped by its own keying).
#
# THIS SWEEP IS THE INDEPENDENT HALF (R15 independence). It never reads source:
# it scores the population and looks for the figure's OWN VALUE in every string
# the consumer is handed. A literal only counts as a render of THIS figure if it
# CHANGES WITH THE FIGURE -- measured on two seeds, and a precision at which the
# two seeds' renderings coincide is rejected however often the literal appears
# ("0.0" is in half the strings in this module and is a render of nothing).
_RENDER_SITE_SEEDS = (7, 11)
_RENDER_SITE_MAX_DECIMALS = 12
# Past this a double carries no more decimals for a figure of this magnitude,
# so "quantised at 17dp" IS "not quantised before the render".
_FULL_PRECISION_DECIMALS = 17


def _rendered_at(value: float, decimals: int, text: str) -> bool:
    """Whether `text` shows `value` at exactly this many decimals.

    A hit abutting another digit (or a decimal point) is a longer number's
    middle, never this figure's rendering.
    """
    literal = format(value, f".{decimals}f")
    for m in re.finditer(re.escape(literal), text):
        before = text[m.start() - 1] if m.start() else ""
        after = text[m.end()] if m.end() < len(text) else ""
        if before.isdigit() or before == "." or after.isdigit():
            continue
        return True
    return False


# ---------------------------------------------------------------------------
# THE PUBLISHED ARTEFACT, NOT THE SCORER'S RESULT DICT
# (atom D36, H27 Expert Hour #20)
# ---------------------------------------------------------------------------
# THE DEFECT THIS CLOSES, MEASURED ON THE LIVE FILE. The component sweep's
# population was `for owner in sorted(res)` -- every string EVERY dimension's
# `GapResult` carries -- and it called them "published strings" on the strength
# of Hour #15's finding that "the ledger writer, the live wiring and the
# dashboard read `components` and never the prose". That finding is about the
# ONE result that becomes the ledger entry. `measure_and_write` writes
# `to_ledger_entry(result["detection"])`: the HEADLINE's components and nothing
# else. The companion four dimensions ride into the entry as renderer STRINGS
# inside the note, and their components never leave this process.
#
# So the sweep's sites were a SUPERSET of the reader's, and "the epsilon is
# half a step of the FINEST render" was being fed strings nobody is handed.
# Hour #17 moved `ageing`'s declared precision 3dp -> 6dp -- a THOUSANDFOLD --
# on `ageing.ordinal_direction_caveat`, a component of the AGEING result.
# Measured on `docs/observability/coupled_gap_ledger.json`, the file the Proof
# door reads: its 19 published component keys are all `detection`'s, the note
# renders this figure once, at 3dp (`ageing displacement 0.887`), and the only
# 6dp-or-finer literals in the whole entry are three `remittance_attribution`
# measures and the `measured_at` timestamp. `balanced_bucket_displacement` --
# the ageing CARRIER -- is not among them. The 6dp reader did not exist.
#
# THE FIX IS THE POPULATION, NOT THE ENTRY (R10). The sweep now walks the
# PUBLISHED LEDGER ENTRY, produced by driving the shipped composer end to end,
# so a string is in the population because a reader is handed it and for no
# other reason. A register entry declaring a site the reader cannot reach now
# fails as loudly as an undeclared one the reader can.
_PUBLISHED_BOOK_SPECS: Tuple[Dict[str, int], ...] = (
    {"n_customers": 150, "months": 6},
    {"n_customers": 170, "months": 6},
)
_PUBLISHED_BOOKS: Dict[tuple, List[Dict[str, object]]] = {}


def _publish_one_book(spec: Dict[str, int]) -> Dict[str, object]:
    """`_publish_one_book_on_the_shipped_triad` on this harness's book, whose DDs can be late
    (`HARNESS_BOOK_DD_NEVER_LATE`). The shipped triad draws through the world's switch, and on the
    corrected world these two all-HIGH books give one detection figure to 4dp (0.004944 against
    0.004938), so no render site can be told from a constant."""
    import simulation.arrears_engine as ae

    world = ae.A_DD_IS_NEVER_LATE
    ae.A_DD_IS_NEVER_LATE = HARNESS_BOOK_DD_NEVER_LATE
    try:
        return _publish_one_book_on_the_shipped_triad(spec)
    finally:
        ae.A_DD_IS_NEVER_LATE = world


def _publish_one_book_on_the_shipped_triad(spec: Dict[str, int]) -> Dict[str, object]:
    """Drive the SHIPPED composer once and return what it published.

    `LivePaymentTriad.measure_and_write` is the only thing in this repo that
    produces the artefact a reader is handed: it composes the note (four
    renderer calls plus its own inline renders), attaches the attribution
    structure and writes `coupled_gap_ledger.json`. It is a METHOD, which is
    exactly why every sweep until this Hour stopped short of it and measured
    the scorer's result dict instead. Only the BOOK is substituted here; every
    step from the book to the file is the shipped code.
    """
    import background.live_payment_triad as lpt
    from background.live_payment_triad import LivePaymentTriad

    triad = LivePaymentTriad()
    for i in range(int(spec["n_customers"])):
        for m in range(1, int(spec["months"]) + 1):
            triad.record_period(
                customer_id=f"RESI{i:05d}", due_date=date(2020, m, 28),
                amount_gbp=120.0, income_stress_value="high", segment="resi",
            )
    # WHICH FIGURE THE COMPOSER HANDS DOWNSTREAM AS A NUMBER, BY IDENTITY
    # (atom D37, H27 Expert Hour #21). The door renders one figure at a
    # precision of its own -- the one whose `GapResult` reaches the ledger
    # writer -- and until this Hour the walk worked out which by comparing the
    # panel row's float to each dimension's carrier. That is a VALUE test doing
    # PROVENANCE work, which is the exact shape Hour #19 named for
    # `cross_attributed` and then left standing in the gate one level up. The
    # composer is spied at the seam it actually crosses, so the answer is the
    # object it passed and not the digits that object happens to carry.
    captured: List[object] = []
    real_writer = lpt.write_gap_entry

    def _spy(world_atom, twin_atom, headline, **kw):
        captured.append(headline)
        return real_writer(world_atom, twin_atom, headline, **kw)

    with tempfile.TemporaryDirectory() as td:
        path = Path(td) / "coupled_gap_ledger.json"
        lpt.write_gap_entry = _spy                             # type: ignore[assignment]
        try:
            result = triad.measure_and_write(ledger_path=path)
        finally:
            lpt.write_gap_entry = real_writer                  # type: ignore[assignment]
        if result is None:                                  # pragma: no cover
            raise AssertionError(
                f"the composer measured nothing on book {spec} -- a book with "
                "no true payment failure publishes no entry, and a sweep with "
                "no artefact is an unavailable check (R15)"
            )
        entry = json.loads(path.read_text(encoding="utf-8"))[WORLD_ATOM_ID]
    # FAIL CLOSED, both ways. No capture means the composer stopped going
    # through the ledger writer, and an unmeasured provenance is an unmeasured
    # reader step; more than one match would mean the identity test cannot
    # separate the dimensions and has quietly become a value test again.
    owners = [d for d in result if result[d] is (captured[0] if captured else None)]
    if len(captured) != 1 or len(owners) != 1:
        raise AssertionError(
            f"the composer handed {len(captured)} result(s) to the ledger "
            f"writer, matching {owners} of its own dimensions -- the door's "
            "headline surface is attributed by the identity of the object that "
            "crossed this seam, so an unresolved seam is an unmeasured reader "
            "step, and an unavailable check is a failed check (R15)"
        )
    return {"result": result, "entry": entry, "spec": dict(spec),
            "headline_dimension": owners[0],
            "composer_renderers": _composer_renderer_bindings(lpt)}


def _composer_renderer_bindings(module) -> Dict[str, object]:
    """The renderer OBJECT the composer's own module namespace holds, per
    dimension (atom D38, H27 Expert Hour #22).

    WHICH SIDE OF THE SEAM A DIVERGENCE IS ON. `renderer_in_note` compares the
    string the WALK's renderer produces against the note the COMPOSER wrote --
    two different resolutions of the same name. The composer binds its
    renderers with `from background.gap_metric import ...` at import time; the
    walk re-resolves them from the module at walk time. When those two are the
    same object a divergence is the composer's doing, which is the defect the
    seam check exists for. When they are NOT, the walk executed a renderer the
    published artefact never saw, and reading its divergence as a composer
    defect attributes it to the wrong side -- the shape Hour #21 named in
    `has_door_carrier` (a value test doing provenance work) and Hour #20 named
    at the ledger seam, here one level down in the module system.

    Resolved by NAME first and by `__name__` second, because the composer
    aliases one of them (`format_detection_summary as _format_detection_summary`)
    and an alias is the same object under a different label. `None` where the
    composer holds no such renderer at all -- a recorded state, not a skip.
    """
    out: Dict[str, object] = {}
    for dim, entry in PUBLISHED_GAP_CONSUMERS.items():
        name = str(entry.get("renderer") or "")
        fn = getattr(module, name, None)
        if fn is None:
            fn = next((v for v in vars(module).values()
                       if callable(v) and getattr(v, "__name__", None) == name),
                      None)
        out[dim] = fn if callable(fn) else None
    return out


def published_books(
    specs: Sequence[Dict[str, int]] = _PUBLISHED_BOOK_SPECS,
) -> List[Dict[str, object]]:
    """TWO published books -- the artefact, and the scoring behind it.

    Two, for the same reason both sweeps have always needed two: with one book
    a constant that spells the figure's digits is indistinguishable from a
    render of it. Cached per spec because driving the composer runs
    `score_triad` twice per book (the D8 shadow company is scored through the
    same scorer).
    """
    key = tuple(sorted((int(s["n_customers"]), int(s["months"])) for s in specs))
    if key not in _PUBLISHED_BOOKS:
        _PUBLISHED_BOOKS[key] = [_publish_one_book(s) for s in specs]
    return _PUBLISHED_BOOKS[key]


def _published_strings(entry: Dict[str, object]) -> Dict[str, str]:
    """Every string the published entry carries, path-qualified.

    RECURSIVE and with NO length floor: `remittance_attribution` nests its
    measure meanings two levels down and the door renders them, so a top-level
    sweep would have the shape of the defect it exists to catch -- some of the
    places the figure meets its reader, taken for all of them.
    """
    out: Dict[str, str] = {}

    def walk(node: object, path: str) -> None:
        if isinstance(node, str):
            out[path] = node
        elif isinstance(node, dict):
            for k, v in node.items():
                walk(v, f"{path}.{k}" if path else str(k))
        elif isinstance(node, (list, tuple)):
            for i, v in enumerate(node):
                walk(v, f"{path}.{i}" if path else str(i))

    walk(entry, "")
    return out


def measure_component_render_sites(
    *,
    books: Optional[Sequence[Dict[str, object]]] = None,
    register: Optional[Dict[str, Dict[str, object]]] = None,
) -> Dict[str, Dict[str, object]]:
    """Every PUBLISHED string in which each figure is rendered, and at what
    precision -- read off the artefact a reader is handed (atoms D35, D36).

    Returns {dimension: {"sites": ((entry path, decimals), ...),
    "carrier_by_seed": {...}}}. Two books are required: one cannot tell a
    render of the figure from a constant that happens to spell the same digits.
    """
    register = PUBLISHED_GAP_CONSUMERS if register is None else register
    if books is None:
        books = published_books()
    if len(books) < 2:
        raise AssertionError(
            "measure_component_render_sites needs TWO published books: with "
            "one, a literal that never moves with the figure -- a constant, a "
            "sibling's rate, a bare 0.0 -- is indistinguishable from a render "
            "of it, and the sweep would report sites that are not there"
        )
    results = [b["result"] for b in books]
    seeds = [f"{b['spec']['n_customers']}x{b['spec']['months']}"    # type: ignore[index]
             for b in books]

    def carrier_of(res: Dict[str, object], dim: str) -> Optional[float]:
        kind, key = tuple(register[dim]["carrier"])        # type: ignore[misc]
        g = res[dim]                                       # type: ignore[index]
        v = g.gap if kind == "gap" else g.components.get(str(key))
        return None if v is None else float(v)

    texts = [_published_strings(b["entry"]) for b in books]   # type: ignore[arg-type]
    shared_keys = sorted(set.intersection(*[set(t) for t in texts]))
    out: Dict[str, Dict[str, object]] = {}
    for dim in sorted(register):
        values = [carrier_of(r, dim) for r in results]
        sites: List[Tuple[str, int]] = []
        if all(v is not None for v in values):
            for dp in range(1, _RENDER_SITE_MAX_DECIMALS + 1):
                literals = {format(v, f".{dp}f") for v in values}  # type: ignore[arg-type]
                if len(literals) < len(values):
                    # THE DISCRIMINATION RULE. At this precision the two books
                    # print the same digits, so a hit proves nothing about
                    # whether the string is showing THIS figure.
                    continue
                for key in shared_keys:
                    if all(_rendered_at(v, dp, t[key])              # type: ignore[arg-type]
                           for v, t in zip(values, texts)):
                        sites.append((key, dp))
        # THE QUANTISATION BEFORE THE RENDER (Hour #17's lead 2, answered).
        # Two roundings sit between the scorer and the reader and D34 measured
        # only the outer one: `balanced_bucket_displacement` is `round(x, 6)`
        # and `mean_lag_days` is too, so a carrier whose OWN quantum were
        # coarser than its render would make the render precision a decoration
        # and every band certified against it a claim about digits the number
        # does not carry. Measured, never assumed -- the smallest k at which
        # every seed's carrier survives `round(v, k)` unchanged.
        quantum = None
        if all(v is not None for v in values):
            # `_FULL_PRECISION_DECIMALS` means NO inner rounding: the carrier
            # survives no rounding a double can express, so the render is the
            # only quantisation between the scorer and the reader. That is a
            # measured state, not a failure to measure -- the two must not
            # collapse, or an unmeasurable carrier would read as an unquantised
            # one (the fail-open this instrument keeps producing).
            quantum = _FULL_PRECISION_DECIMALS
            for k in range(1, _FULL_PRECISION_DECIMALS):
                if all(v == round(v, k) for v in values):   # type: ignore[arg-type]
                    quantum = k
                    break
        out[dim] = {
            "sites": tuple(sorted(sites)),
            "carrier_by_seed": {s: v for s, v in zip(seeds, values)},
            "carrier_quantum_decimals": quantum,
            "seeds": tuple(seeds),
            "n_strings": len(shared_keys),
        }
    if not any(row["sites"] for row in out.values()):
        raise AssertionError(
            "the component render sweep found NO figure rendered in ANY "
            "published string -- an inert sweep passes every register there "
            "could be, which is the fail-silent shape this instrument has now "
            "produced eight times (R15: an unavailable check is a failed one)"
        )
    return out


def check_component_render_sites(
    measured: Dict[str, Dict[str, object]],
    register: Optional[Dict[str, Dict[str, object]]] = None,
) -> List[str]:
    """Put the declared render sites on trial against the artefact (atom D35).

    Both directions fail: a site the sweep FINDS and the register does not
    declare is the defect this atom is (a precision the reader is given and the
    epsilon does not know about), and a site the register declares and the
    sweep CANNOT find is a debt entry outliving its debt.
    """
    register = PUBLISHED_GAP_CONSUMERS if register is None else register
    out: List[str] = []
    for dim in sorted(measured):
        entry = register.get(dim)
        if entry is None:
            out.append(
                f"{dim}: rendered in {list(measured[dim]['sites'])} with no "
                "PUBLISHED_GAP_CONSUMERS entry at all"
            )
            continue
        found = set(measured[dim]["sites"])                # type: ignore[arg-type]
        declared = {(str(k), int(d))
                    for k, d in (entry.get("component_renders") or ())}
        for key, dp in sorted(found - declared):
            out.append(
                f"{dim}: its headline is rendered at {dp}dp into the published "
                f"component `{key}`, which no entry declares -- this figure's "
                "declared render set is "
                f"{sorted({int(entry['decimals'])} | {int(x) for x in (entry.get('also_rendered_at') or ())})}"
                "dp, so a reader given that component can separate two "
                "companies its epsilon calls identical"
            )
        for key, dp in sorted(declared - found):
            out.append(
                f"{dim}: declares a {dp}dp render into `{key}` that this "
                "scoring does not produce -- a render site nobody can find "
                "cannot be what set this figure's epsilon"
            )
        widest = max([int(entry["decimals"])] + [d for _k, d in found])
        if int(entry["decimals"]) != widest:
            out.append(
                f"{dim}: sets its epsilon from {entry['decimals']}dp while a "
                f"published component renders it at {widest}dp"
            )
        quantum = measured[dim]["carrier_quantum_decimals"]
        if quantum is None:
            out.append(
                f"{dim}: its carrier's own quantisation was NOT measured -- an "
                "unmeasured inner rounding is an unmeasured reader step (R15: "
                "an unavailable check is a failed check)"
            )
        elif int(entry["decimals"]) > int(quantum):
            out.append(
                f"{dim}: rendered at {entry['decimals']}dp but the carrier is "
                f"already quantised at {quantum}dp before any render -- the "
                "digits past that are a decoration, and half a step of them is "
                "not a difference this reader can ever be shown"
            )
    return out


# ---------------------------------------------------------------------------
# A RENDER IS DIGITS. A CARRIER IS A NUMBER.
# (atom D35, H27 Expert Hour #19 -- Hour #18's leads 1 and 2, which turned out
# to be one repair, because neither can be done without the other)
# ---------------------------------------------------------------------------
# THE DEFECT, MEASURED. The component sweep above finds ZERO render sites for
# `belief`, `detection` and `detection_latency` -- THREE OF THE FIVE PUBLISHED
# FIGURES -- and `check_component_render_sites` says nothing about any of them.
# Every finding it can emit is keyed either to a site it FOUND or to a site the
# register DECLARED, and those three dimensions declare no `component_renders`,
# so the whole artefact-side control passes vacuously on 60% of its population.
# Their reader precisions (4dp, 4dp, 2dp) rest on D34's AST read of ONE named
# function each and have never been confronted with an artefact at all.
#
# The only vacuity guard the sweep carries is a GLOBAL `any(row["sites"] ...)`
# -- which is the panel-wide-substring shape Hour #18 named on the door, having
# reappeared one level up INSIDE the instrument that found it: it passes because
# SOME dimension has a site, exactly as the door's per-panel search passed on a
# number legible two rows away. A population control needs its guard per member.
#
# WHY IT COULD NOT BE CLOSED BY EITHER LEAD ALONE. Per-dimension vacuity is
# UNSATISFIABLE in-process: those three figures reach their reader through the
# note `measure_and_write` composes and through the Proof door, both past this
# process's edge (Hour #18 lead 1). And the walk out to them crosses
# `coupled_gap_ledger.json`, where the headline is written UNROUNDED -- so the
# register's rule ("the epsilon is half a step of the FINEST render") applied to
# the serialised bytes finds `detection` at 18dp and collapses every epsilon
# this instrument publishes to 1e-18 (lead 2). Measured, not supposed:
# `json.dumps` of seed 7's headline is `0.014505119453924915`.
#
# THE BOUNDARY, AND IT IS A TYPE RATHER THAN A DECLARATION:
#   * a RENDER is the figure's digits inside a STRING a reader is handed. Some
#     code chose that precision, so it is a precision, and it sets the epsilon.
#   * a CARRIER is the figure as a NUMBER in a machine hand-off. Nobody chose
#     the digits in the serialised bytes -- they are the double's -- so a
#     carrier can NEVER set an epsilon. It must be WALKED THROUGH to the render
#     beyond it, and a carrier that reaches no render is a figure the reader is
#     never shown, which is a thing to report and not a thing to pass.
# No register field says which is which, deliberately: a declaration is the
# hand-typed keyset this module has now been escaped by nine times. The walk
# classifies by the TYPE of the hand-off it is holding, and never searches
# serialised text -- that one restraint is the whole of lead 2, and the R15
# mutation for it restores the search and asserts the 18dp site comes back.
_DOOR_HARNESS = Path(__file__).resolve().parent.parent / "site" / "proof" / "_render_harness.mjs"
_DOOR_INDEX = Path(__file__).resolve().parent.parent / "site" / "proof" / "index.html"
# THE DOOR IS RETIRED, WHICH IS NOT THE SAME AS BROKEN (THE DOOR RETIREMENT, 2026-08-21;
# finding `WORKER_FINDING_TWENTY_ONE_DOOR_TESTS_POINT_AT_A_DIRECTORY_THAT_IS_IN
# _NO_TREE_2026-08-20`). `site/proof/` was deleted deliberately by the director's
# five-tabs ruling in `03dd8c49e` -- *"I don't want hidden pages... no permanent
# limbo, no page kept because deleting it feels risky"* -- along with the
# redirect that would have kept `/proof` answering. For a day after that the
# walk raised `RuntimeError: door harness failed: Cannot find module`, which
# asserts something is BROKEN; nothing was. That wrong sentence is what wedged
# every commit touching this file, because the gate selects tests by filename
# stem and 21 of them errored on it.
#
# WHY THE DOOR IS NOT SIMPLY RE-POINTED AT ITS SUCCESSOR. `/harness/` inherited
# the proof CONTENT, but not this surface: `renderGaps` prints four aggregate
# counts and two paragraphs of fixed prose into `gap-kpis`/`gap-note`, and
# nowhere in `site/` is there HTML rendering a per-pair ROW. The four regions
# `_DOOR_REGIONS` names reach no reader as pixels anywhere.
#
# AND THE LIVE 200 IS NOT A SUBJECT. `https://poesys.net/proof/` still answers
# 200 with the retired door's bytes; so do eight other paths the same ruling
# deleted. `docs/observability/retired_paths_served.json` records why -- *"served
# from a cache the deployment no longer backs"*. A control re-pointed at that
# would go green against an object no tree can rebuild, which vanishes without
# notice, and which is the exact failure ("a green suite achieved by deleting
# the subject") the door tests were written to catch.
_DOOR_RETIRING_RULING = "03dd8c49e"
# The site root the withdrawal's own guard sweeps. A successor door that starts
# rendering coupled-gap rows again makes the retirement FALSE, and this is where
# it would appear.
_SITE_ROOT = Path(__file__).resolve().parent.parent / "site"
# The markers of a rendered coupled-gap ROW, taken from the retired door's own
# render code rather than invented: the row wrapper, the two `fmtGap` regions,
# the severity classifier and the panel entry point. `/harness/`'s aggregate
# panel matches none of them (it reads `d.coupled_gaps` and prints `gap-kpis`
# and `gap-note`), which is what makes this a search for the ROW rather than for
# the word "gap" -- asserted in the tests, not assumed here.
_COUPLED_GAP_ROW_MARKERS: Tuple[str, ...] = (
    "renderCoupledGaps", "gap-row", "gap-val", "gap-basis", "classifyGap",
)


class DoorRetired(RuntimeError):
    """The Proof door is gone ON PURPOSE.

    A subclass of `RuntimeError` so every existing caller still catches it, and
    a distinct type so the difference between "retired by ruling" and "broken"
    is something code can ask about instead of a sentence someone reads.
    """


def _door_retirement() -> Optional[str]:
    """The reason the door cannot be rendered, when that reason is RETIREMENT.

    `None` means the door is there and must be walked. A door that is HALF
    there -- one of the two files present -- is deliberately NOT retirement: a
    partial deletion is a broken door, and calling it retired would be the
    fail-open direction (any future breakage that happens to remove a file
    would launder itself into an accepted limitation).
    """
    present = [p for p in (_DOOR_HARNESS, _DOOR_INDEX) if p.exists()]
    if present:
        return None
    return (
        f"the Proof door was RETIRED by the director's five-tabs ruling "
        f"({_DOOR_RETIRING_RULING}), which deleted `site/proof/` and its "
        "redirect -- it is not missing, moved or broken, and it must not be "
        "restored or re-pointed at the cached 200 the edge still serves"
    )


def door_successors_rendering_coupled_gap_rows(
    site_root: Optional[Path] = None,
) -> Tuple[str, ...]:
    """Every page under `site/` that renders a coupled-gap ROW again.

    THIS IS THE WITHDRAWAL'S OWN FALSIFIER (R15). Withdrawing the door's reader
    surfaces is a claim about the SITE -- "no page renders these figures to a
    reader any more" -- and a claim nothing can refute is not a measurement. If
    a successor door grows the row back, the withdrawal below is false, this
    returns it, and `check_reader_render_sites` fires until the walk is
    re-pointed at it. That is what makes the retirement a fact about the site
    rather than a way of being green.
    """
    root = _SITE_ROOT if site_root is None else Path(site_root)
    if not root.is_dir():
        return ()
    out: List[str] = []
    for path in sorted(root.rglob("*.html")):
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:                                         # pragma: no cover
            continue
        hits = [m for m in _COUPLED_GAP_ROW_MARKERS if m in text]
        if hits:
            out.append(f"{path.relative_to(root)} ({', '.join(hits)})")
    return tuple(out)
# The panel element the door renders this pair into. The pair itself is
# `WORLD_ATOM_ID`/`TWIN_ATOM_ID` above -- re-typing those two strings here would
# make a walk that still passed after a rename, against a door showing nothing.
_DOOR_SITE_KEY = "door:coupled-gaps"
# THE DOOR IS NOT ONE SURFACE (atom D37, H27 Expert Hour #21). Its row is four
# regions with four DIFFERENT provenances, and searching them as one string
# made the whole panel attributable to whichever figure passed the value gate:
#   * `gap-val`  -- `fmtGap(p.value)`, the ledger CARRIER re-rendered at 3dp by
#                   the page. Owned by the dimension the composer handed to the
#                   ledger writer, and by no other.
#   * `note`     -- the composed note, printed VERBATIM (asserted every run),
#                   so it carries every figure's own renderer's digits. Owned
#                   by each figure in turn, exactly as the entry's `note` is.
#   * `components` -- the HEADLINE's components, every finite numeric leaf of
#                   them re-rendered at 4dp by `fmtComponent`/`flattenNumbers`.
#                   A surface neither sweep could express: the component sweep
#                   searches only the entry's STRINGS, and the old door search
#                   was open to one dimension. Owned by the headline.
#   * `basis`    -- `baseline_g0`/`raw_gap`, also `fmtGap` at 3dp, also the
#                   headline's.
# Keyed by the door's OWN class attributes rather than by position, and the row
# is required to contain no class this walk cannot name.
# THAT GUARANTEE WAS ONLY EVER TRUE OF ELEMENTS THAT CARRY A CLASS (atom D40,
# Hour #27). It read "a door that grows a fifth region fails the walk instead of
# rendering a figure nobody searches", and a census keyed on an attribute is
# blind to every element that does not carry it -- this row has five of those,
# and one of them renders the headline. The population is now the RENDERED
# ELEMENTS (`_DOOR_ROW_SURFACES`, `measure_door_row_surfaces`); what follows is
# kept as the region SPLITTER's own guard, no longer as the census.
# The four region names, in the site-key form the register declares.
_DOOR_REGIONS: Tuple[str, ...] = ("gap-val", "note", "components", "basis")
# Every class the H27 row is known to carry. The structural wrappers hold no
# figures; the region-bearing ones are extracted above. A class outside this
# set is a region this walk cannot name (R15 fail-closed).
_DOOR_ROW_KNOWN_CLASSES: Tuple[str, ...] = (
    "gap-row", "gap-head", "gap-pair", "wc", "arr2", "gap-metric", "gap-val",
    # `classifyGap`'s four severities, read off the page: blue/amber/red only,
    # plus the `blocks L3` chip. Hand-listing them is deliberate -- the census
    # fires on any class the door grows, and a class that turns out to be a
    # severity is a one-line correction, while a class that turns out to be a
    # new render region is the defect this Hour exists for.
    "chip blue", "chip amber", "chip red", "chip block", "gap-bar",
    "gap-bar untested", "gap-note", "gap-basis",
)
# Enough of the carried note to prove the door printed it rather than
# re-rendering it -- taken from the note itself at walk time, never a literal
# typed here (a fixture value in a control is the D30 defect).
_NOTE_VERBATIM_PROBE_CHARS = 60


def _declared_renderer(entry: Dict[str, object]) -> Tuple[Optional[Callable], str]:
    """The register's declared renderer, IMPORTED and returned, with a reason
    when it is not callable on a result.

    A register entry naming a renderer nobody can call is not skipped quietly:
    the walk records why, and the dimension then has to earn its coverage from
    another surface or fail the vacuity guard.
    """
    module_path = str(entry["module"])
    name = str(entry["renderer"])
    dotted = module_path[:-3].replace("/", ".") if module_path.endswith(".py") else module_path
    try:
        module = importlib.import_module(dotted)
    except Exception as exc:                                    # pragma: no cover
        return None, f"module {dotted} is not importable ({exc.__class__.__name__})"
    fn = getattr(module, name, None)
    if fn is None:
        return None, (
            f"{dotted} has no module-level `{name}` -- it composes its render "
            "inside a method, so no call on a bare result reproduces the string "
            "its reader is handed"
        )
    if not callable(fn):                                        # pragma: no cover
        return None, f"{dotted}.{name} is not callable"
    return fn, ""


def _door_render(payload: Dict[str, object]) -> str:
    """The Proof door's coupled-gap panel, rendered by the page's OWN inline
    JavaScript against `payload` -- the rendered pixel (R11), never the source.
    """
    retirement = _door_retirement()
    if retirement is not None:
        # NAMED, NOT INFERRED FROM A STACK TRACE. Letting node fail on the
        # missing module produced `Cannot find module .../site/proof/
        # _render_harness.mjs`, which reads as a broken tool and is what sent
        # the last taker looking for a path that had moved.
        raise DoorRetired(retirement)
    node = shutil.which("node")
    if node is None:                                            # pragma: no cover
        raise RuntimeError("node is not available")
    proc = subprocess.run(
        [node, str(_DOOR_HARNESS), str(_DOOR_INDEX)],
        input=json.dumps({"coupled_gaps": payload}),
        capture_output=True, text=True, timeout=120,
    )
    if proc.returncode != 0:                                    # pragma: no cover
        raise RuntimeError(f"door harness failed: {proc.stderr[:400]}")
    return str(json.loads(proc.stdout)["coupled-gaps"]["innerHTML"])


def _door_my_row(html: str) -> str:
    """This pair's row, off the rendered door. Fails closed on a door that is
    not showing this figure exactly once."""
    rows = re.findall(r'<div class="gap-row">.*?(?=<div class="gap-row">|$)',
                      html, re.S)
    mine = [r for r in rows if WORLD_ATOM_ID in r]
    if len(mine) != 1:
        raise RuntimeError(
            f"the door shows {len(mine)} rows for {WORLD_ATOM_ID} in {len(rows)} "
            "-- the walk cannot measure a door that is not showing this figure "
            "exactly once"
        )
    return mine[0]


class _DoorRowWalker(HTMLParser):
    """Every ELEMENT of the row, path-keyed, with the text it owns itself.

    The class census one level up can only see elements that carry a `class`
    attribute; this sees the row as the browser builds it, so an element with
    no class at all is a member of the population rather than a hole in it.
    Text is the element's OWN character data -- a nested element's text belongs
    to the nested element, never to its wrapper, so a wrapper is inert unless
    it prints something itself.
    """

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._stack: List[str] = []
        self._counts: List[Dict[str, int]] = [{}]
        self.elements: Dict[str, Dict[str, object]] = {}

    def handle_starttag(self, tag: str, attrs) -> None:      # type: ignore[override]
        attr = {k: (v or "") for k, v in attrs}
        seg = tag + ("." + "-".join(attr["class"].split())
                     if attr.get("class") else "")
        n = self._counts[-1].get(seg, 0)
        self._counts[-1][seg] = n + 1
        self._stack.append(f"{seg}[{n}]")
        self._counts.append({})
        self.elements["/".join(self._stack)] = {
            "tag": tag, "attrs": attr, "text": "",
        }

    def handle_endtag(self, tag: str) -> None:               # type: ignore[override]
        if self._stack:
            self._stack.pop()
            self._counts.pop()

    def handle_data(self, data: str) -> None:                # type: ignore[override]
        if self._stack:
            self.elements["/".join(self._stack)]["text"] = (
                str(self.elements["/".join(self._stack)]["text"]) + data)


def _door_row_surfaces(html: str) -> Dict[str, Dict[str, object]]:
    """The row's elements, path-keyed -- the population the class census could
    not express (atom D40, H27 Expert Hour #27)."""
    walker = _DoorRowWalker()
    walker.feed(_door_my_row(html))
    walker.close()
    return walker.elements


def _door_row_regions(html: str) -> Dict[str, str]:
    """This pair's row on the rendered door, split into its four regions and
    UNESCAPED (atom D37, H27 Expert Hour #21).

    Split by the door's OWN class attributes, off the html the page produced --
    never by re-rendering, and never by position. Fails closed three ways: on a
    row that is not there, on a class this walk cannot name (a region the door
    grew and nobody searches), and on a named region that came back empty (a
    region the door stopped rendering, which would otherwise read as a figure
    that is simply not shown there).
    """
    row = _door_my_row(html)
    unknown = sorted({c for c in re.findall(r'class="([^"]*)"', row)
                      if c not in _DOOR_ROW_KNOWN_CLASSES})
    if unknown:
        raise RuntimeError(
            f"the door's row carries region class(es) {unknown} this walk "
            "cannot name -- an unclassified region is a reader surface nobody "
            "searches, and this instrument's whole subject is surfaces nobody "
            "searched (R15: an unavailable check is a failed check)"
        )
    # The components block reuses the `gap-note` class inside `<details>`, so it
    # is taken out FIRST and the note is what remains -- reading them the other
    # way round would silently make the note the components.
    detail = re.search(r"<details>.*?</details>", row, re.S)
    rest = row.replace(detail.group(0), "") if detail else row

    def one(pattern: str, text: str) -> str:
        m = re.search(pattern, text, re.S)
        return m.group(1) if m else ""

    regions = {
        "gap-val": one(r'<div class="gap-val"[^>]*>(.*?)</div>', rest),
        "note": one(r'<div class="gap-note">(.*?)</div>', rest),
        "components": detail.group(0) if detail else "",
        "basis": one(r'<div class="gap-basis">(.*?)</div>', rest),
    }
    empty = sorted(k for k, v in regions.items() if not v.strip())
    if empty:
        raise RuntimeError(
            f"the door rendered no {empty} region for this pair -- a region "
            "that vanished reads to a value sweep exactly like a region that "
            "renders nothing, so it fails the walk instead"
        )
    return {f"{_DOOR_SITE_KEY}#{k}": html_lib.unescape(v)
            for k, v in regions.items()}


def measure_door_row_surfaces(
    htmls: Sequence[str],
    carriers: Sequence[Optional[float]] = (),
) -> Dict[str, object]:
    """Every element of the row, and whether it MOVES WITH THE BOOK (atom D40,
    H27 Expert Hour #27).

    The class census this replaces the population of could only ever ask
    "is this class one I have been told about?", which has two holes it cannot
    express. It cannot see an element that carries no class -- the row has five
    of them, one of which renders the headline -- and it cannot tell a new
    STRUCTURAL wrapper from a new RENDER REGION, so its only response to any
    door change is a stop-the-world refusal a maintainer discharges by
    appending a string, with the same one-line discharge available whichever it
    was.

    What is measured instead is the property that actually distinguishes them:
    a wrapper is invariant across two books BY CONSTRUCTION, and an element
    that renders a figure moves. The same two-book discrimination rule both
    sweeps in this module already turn on, applied one level up -- to the
    surfaces rather than to the literals inside them.

    Attributes are measured beside text because a render need not be text: the
    bar's width is `style="width:NN%"` on a classless span, which is the
    headline scaled by 100 and rounded to 0dp, and it is invisible to a census
    of classes and to every literal sweep here (they search UNSCALED digits).
    """
    if len(htmls) < 2:
        raise AssertionError(
            "measure_door_row_surfaces needs TWO books, for the same reason "
            "every other sweep in this module does: with one, a wrapper that "
            "happens to hold a constant is indistinguishable from a surface "
            "that renders the figure"
        )
    per_book = [_door_row_surfaces(h) for h in htmls]
    shapes = [tuple(sorted(b)) for b in per_book]
    if len(set(shapes)) != 1:
        # FAIL CLOSED ON A ROW WHOSE SHAPE IS THE BOOK'S. Aligning what is
        # common and measuring that would report the elements the two books
        # agree about and stay silent about the ones only one of them renders
        # -- which is the population defect this walk exists to close, one
        # level down.
        return {
            "available": False,
            "reason": (
                "the door's row is not the same SHAPE on both books "
                f"({[len(s) for s in shapes]} elements; only-in-one: "
                f"{sorted(set(shapes[0]).symmetric_difference(*[set(s) for s in shapes[1:]]))})"
                " -- an element the door renders for one book and not the "
                "other is a surface no two-book measurement can classify"
            ),
        }
    surfaces: Dict[str, Dict[str, object]] = {}
    for path in shapes[0]:
        texts = tuple(str(b[path]["text"]) for b in per_book)
        attrs = [b[path]["attrs"] for b in per_book]
        names = sorted(set().union(*[set(a) for a in attrs]))    # type: ignore[arg-type]
        surfaces[path] = {
            "tag": per_book[0][path]["tag"],
            "text_moves": len(set(texts)) > 1,
            "attrs_moved": tuple(n for n in names
                                 if len({a.get(n) for a in attrs}) > 1),
            "text_by_book": texts,
            "attrs_by_book": tuple({n: a.get(n) for n in names} for a in attrs),
        }
    return {
        "available": True,
        "surfaces": surfaces,
        "carriers": tuple(carriers),
    }


# WHAT EACH SURFACE IS, DECLARED AGAINST THE MEASUREMENT (atom D40, Hour #27).
# This is still a hand-written register, and it is deliberately no longer the
# POPULATION: the elements come off the rendered row, and every one of them has
# to be here, so an element the door grows is a finding rather than a silence.
# What each entry declares is the thing the class census could not state and
# therefore could not be wrong about -- whether this surface MOVES WITH THE
# BOOK. Every value below was read off the two published books, never guessed,
# and a declaration that stops matching the artefact fires in whichever
# direction it broke.
_SURFACE_STRUCTURAL = "structural"
_SURFACE_REGION = "region"
_SURFACE_SCALED = "scaled_render"
_DOOR_ROW_SURFACES: Dict[str, Dict[str, object]] = {
    # --- the wrappers. Inert BY CONSTRUCTION: they own no character data, so
    # anything they print is a render that arrived without anyone noticing.
    "div.gap-row[0]": {"kind": _SURFACE_STRUCTURAL, "text": "inert"},
    "div.gap-row[0]/div.gap-head[0]": {"kind": _SURFACE_STRUCTURAL, "text": "inert"},
    "div.gap-row[0]/div.gap-head[0]/div[0]": {"kind": _SURFACE_STRUCTURAL, "text": "inert"},
    "div.gap-row[0]/div.gap-head[0]/div[1]": {"kind": _SURFACE_STRUCTURAL, "text": "inert"},
    "div.gap-row[0]/div.gap-head[0]/div[0]/div.gap-pair[0]": {
        "kind": _SURFACE_STRUCTURAL, "text": "inert"},
    "div.gap-row[0]/div.gap-bar[0]": {"kind": _SURFACE_STRUCTURAL, "text": "inert"},
    "div.gap-row[0]/details[0]": {"kind": _SURFACE_STRUCTURAL, "text": "inert"},
    # --- the labels. Text, but the PAIR's and the page's, not the figure's.
    "div.gap-row[0]/div.gap-head[0]/div[0]/div.gap-pair[0]/span.wc[0]": {
        "kind": _SURFACE_STRUCTURAL, "text": "inert"},
    "div.gap-row[0]/div.gap-head[0]/div[0]/div.gap-pair[0]/span.wc[1]": {
        "kind": _SURFACE_STRUCTURAL, "text": "inert"},
    "div.gap-row[0]/div.gap-head[0]/div[0]/div.gap-pair[0]/span.arr2[0]": {
        "kind": _SURFACE_STRUCTURAL, "text": "inert"},
    "div.gap-row[0]/div.gap-head[0]/div[0]/div.gap-metric[0]": {
        "kind": _SURFACE_STRUCTURAL, "text": "inert"},
    "div.gap-row[0]/details[0]/summary[0]": {"kind": _SURFACE_STRUCTURAL, "text": "inert"},
    # `classifyGap`'s severity chip. Its TEXT is a band label, not a figure --
    # it moves only when the figure crosses a threshold, which two books of the
    # same company do not. Declared inert with its reason, because a chip that
    # started moving would be a coarse render of the figure and not a label.
    "div.gap-row[0]/div.gap-head[0]/div[1]/span.chip-blue[0]": {
        "kind": _SURFACE_STRUCTURAL, "text": "inert",
        "why_inert": ("a `classifyGap` band label; it moves only when the "
                      "figure crosses a band edge, which is a coarser reading "
                      "than any epsilon this register sets"),
    },
    # --- the four named regions, which the walk already searches.
    "div.gap-row[0]/div.gap-head[0]/div[1]/div.gap-val[0]": {
        "kind": _SURFACE_REGION, "region": "gap-val", "text": "moves",
        "attrs_may_move": ("style",),
    },
    "div.gap-row[0]/div.gap-note[0]": {
        "kind": _SURFACE_REGION, "region": "note", "text": "moves"},
    "div.gap-row[0]/details[0]/div.gap-note[0]": {
        "kind": _SURFACE_REGION, "region": "components", "text": "moves"},
    # MEASURED INERT, AND REPORTED RATHER THAN QUIETLY DECLARED (R12). This is
    # a region the walk searches for the headline's digits every run, and on
    # both published books it renders `baseline g0 0.500 · raw 0.000 ·
    # measured <date>`: a designed constant, a quantity that is 0.000 at the
    # door's 3dp, and a run stamp. To a two-book discrimination rule an inert
    # region is indistinguishable from a region that does not render the figure
    # at all -- so this surface can never CREDIT the headline with a site, and
    # until this Hour nothing said so. The `empty region` guard one level up
    # cannot see it, because a constant is not empty.
    "div.gap-row[0]/div.gap-basis[0]": {
        "kind": _SURFACE_REGION, "region": "basis", "text": "inert",
        "why_inert": ("everything it prints is either a designed constant "
                      "(the no-skill score 0.500), a quantity that renders "
                      "0.000 at the door's own 3dp (`missed_failure_rate`), the "
                      "D44 basis declaration, or the run stamp -- so the "
                      "two-book rule can never credit the headline with a site "
                      "here, and its declared ownership buys nothing. HOUR #28 "
                      "CHANGED WHAT IT SAYS, not whether it moves: the line no "
                      "longer renders `baseline g0 X / raw Y` under a division "
                      "that is FALSE for this pair -- raw is one of the two "
                      "averaged directions and g0 is a reference score -- and an "
                      "entry that does not declare which relation it publishes "
                      "now says UNDECLARED instead of implying the wrong one"),
    },
    # --- THE SURFACE THE CLASS CENSUS COULD NOT SEE (D39, answered here).
    # A classless span whose `style` carries the headline SCALED by 100 and
    # rounded to 0dp. No class, so the census was blind to it; scaled, so every
    # literal sweep in this module -- all of which search unscaled digits -- is
    # blind to it as well. Its precision in the FIGURE's units is
    # `decimals + log10(scale)` = 2dp, which is coarser than the 3dp the same
    # door renders in `gap-val`, so no epsilon moves today. That is now a
    # MEASUREMENT: the declaration below predicts the literal from the carrier
    # and the check confirms it against the artefact, so a bar that starts
    # rendering finer fires instead of staying invisible.
    "div.gap-row[0]/div.gap-bar[0]/span[0]": {
        "kind": _SURFACE_SCALED, "text": "inert",
        "attrs_may_move": ("style",),
        "attr": "style", "pattern": r"width:([0-9.]+)%",
        "scale": 100.0, "decimals": 0,
        # The door clamps before scaling, so the prediction has to as well --
        # and the clamp is itself a limit worth stating: outside [0, 1] this
        # surface renders nothing that moves at all.
        "clamp": (0.0, 1.0),
    },
}


def check_door_row_surfaces(
    walk: Dict[str, object],
    register: Optional[Dict[str, Dict[str, object]]] = None,
) -> List[str]:
    """Put the row's own population on trial (atom D40, H27 Expert Hour #27).

    Five failures the class census structurally could not express: an element
    with no class at all (it had five, one of them a render of the headline); a
    wrapper that started rendering something; a declared REGION that renders
    the same thing on both books, which no two-book rule can credit; a
    declaration outliving its element; and a SCALED render, which every literal
    sweep here is blind to because they all search unscaled digits.
    """
    register = PUBLISHED_GAP_CONSUMERS if register is None else register
    measured = walk.get("row_surfaces") or {}
    out: List[str] = []
    if not measured:
        # FAIL CLOSED WHERE THE DOOR WAS REACHED. A walk that reached the door
        # and recorded no census is a census that did not run, which reads
        # exactly like a clean row; where the door was never reached the caller
        # already fires its own finding and a second one adds nothing.
        if walk.get("available") is True:
            return [
                "the reader walk reached the door and recorded no row census "
                "at all -- an unrun census reads exactly like a clean row, and "
                "an unavailable check is a failed check (R15)"
            ]
        return out
    if measured.get("available") is not True:                   # type: ignore[union-attr]
        return [
            "the door's row census is unavailable "
            f"({measured.get('reason', 'no reason recorded')}) -- an "        # type: ignore[union-attr]
            "unavailable check is a failed check (R15)"
        ]
    surfaces: Dict[str, Dict[str, object]] = measured["surfaces"]   # type: ignore[assignment]
    for path in sorted(set(surfaces) - set(_DOOR_ROW_SURFACES)):
        s = surfaces[path]
        # A path segment carries its class; a segment without one is an element
        # the class census could not have seen even in principle.
        classless = "." not in path.rsplit("/", 1)[-1]
        out.append(
            f"the door's row renders `{path}` and no surface declaration names "
            "it -- "
            + ("it carries no class at all, which is the hole the class census "
               "cannot express: a census keyed on an attribute is blind to "
               "every element that does not carry it"
               if classless else
               "an unnamed surface is a reader surface nobody searches")
            + f" (text moves: {s['text_moves']}, attributes moving: "
            f"{list(s['attrs_moved'])})"
        )
    for path in sorted(set(_DOOR_ROW_SURFACES) - set(surfaces)):
        out.append(
            f"`{path}` is declared as a door surface and the rendered row does "
            "not contain it -- a declaration that outlived its element, which "
            "reads to every sweep here exactly like a surface that renders "
            "nothing"
        )
    for path in sorted(set(_DOOR_ROW_SURFACES) & set(surfaces)):
        decl = _DOOR_ROW_SURFACES[path]
        s = surfaces[path]
        kind = str(decl["kind"])
        moves = bool(s["text_moves"])
        if decl.get("text") == "inert" and moves:
            out.append(
                f"`{path}` is declared {kind} and INERT, and its text moves "
                f"between books ({s['text_by_book'][0][:40]!r} vs "
                f"{s['text_by_book'][1][:40]!r}) -- an element that moves with "
                "the book renders something the book decides, and nothing "
                "searches this one"
            )
        if decl.get("text") == "moves" and not moves:
            out.append(
                f"`{path}` is declared a searched region (`{decl.get('region')}`) "
                "and renders the SAME text on both books -- to the two-book "
                "discrimination rule an inert region is indistinguishable from "
                "one that does not render the figure at all, so this region "
                "can never credit any figure with a site"
            )
        if decl.get("text") == "inert" and not moves and not decl.get("why_inert") \
                and kind == _SURFACE_REGION:
            out.append(                                          # pragma: no cover
                f"`{path}` is a declared region measured inert with no stated "
                "reason -- a region that cannot credit a site is a limit of "
                "this instrument and has to be said out loud, not declared away"
            )
        allowed = set(decl.get("attrs_may_move") or ())          # type: ignore[arg-type]
        stray = sorted(set(s["attrs_moved"]) - allowed)          # type: ignore[arg-type]
        if stray:
            out.append(
                f"`{path}` moves in attribute(s) {stray} that its declaration "
                "does not allow -- a render need not be text, and an attribute "
                "that moves with the book is a surface every literal sweep "
                f"here is blind to ({[a for a in s['attrs_by_book']]})"
            )
        if kind == _SURFACE_SCALED:
            out.extend(_check_scaled_render(path, decl, s, measured, register, walk))
    return out


def _check_scaled_render(
    path: str,
    decl: Dict[str, object],
    surface: Dict[str, object],
    measured: Dict[str, object],
    register: Dict[str, Dict[str, object]],
    walk: Dict[str, object],
) -> List[str]:
    """A scaled render, PREDICTED from the carrier and confirmed against the
    artefact (atom D39, answered by Hour #27).

    The whole reason a scaled surface was left unexpressed is that a sweep
    searching unscaled literals cannot find it and cannot say at what precision
    it renders. This does not widen the sweep -- it makes the declaration state
    the scaling, and then holds the declaration to the pixel: the predicted
    literal must be the rendered one on every book, and the precision the
    scaling implies must be coarser than the finest precision the same door
    renders this figure at, or the reader can separate two companies the
    epsilon calls identical.
    """
    out: List[str] = []
    carriers = list(measured.get("carriers") or ())
    attr = str(decl["attr"])
    scale = float(decl["scale"])
    dp = int(decl["decimals"])
    lo, hi = decl.get("clamp") or (None, None)                   # type: ignore[misc]
    rendered = [str((a or {}).get(attr) or "")
                for a in surface["attrs_by_book"]]               # type: ignore[union-attr]
    literals = [re.search(str(decl["pattern"]), r) for r in rendered]
    if any(m is None for m in literals):
        return [
            f"`{path}` declares a scaled render its own pattern cannot find in "
            f"the rendered `{attr}` ({rendered}) -- a declaration that stopped "
            "matching the artefact is not a measurement of it"
        ]
    if len(carriers) != len(rendered) or any(v is None for v in carriers):
        return [                                                 # pragma: no cover
            f"`{path}` is a scaled render of the headline and the walk recorded "
            f"no carrier to predict it from ({carriers}) -- unpredicted, this "
            "surface is exactly the unexpressed scaled render it was declared "
            "to stop being"
        ]
    for v, m, r in zip(carriers, literals, rendered):
        x = float(v)                                             # type: ignore[arg-type]
        if lo is not None:
            x = min(max(x, float(lo)), float(hi))                # type: ignore[arg-type]
        predicted = format(x * scale, f".{dp}f")
        if m.group(1) != predicted:                              # type: ignore[union-attr]
            out.append(
                f"`{path}` renders `{m.group(1)}` where its declared scaling "  # type: ignore[union-attr]
                f"({scale:g}x at {dp}dp) predicts `{predicted}` from the "
                f"carrier {v!r} -- the declaration is what makes this surface "
                f"expressible at all, and it no longer describes the pixel ({r})"
            )
    # THE ALARM THIS SURFACE EXISTS FOR. Its precision in the FIGURE's own
    # units, against the finest the same door renders the same figure at.
    figure_dp = dp + int(round(math.log10(scale)))
    headline = str(walk.get("headline_dimension") or "")
    entry = register.get(headline) or {}
    # Against the EPSILON, which is the quantity the alarm is about: this
    # register's own rule is half a step of the finest render, and a scaled
    # render finer than the declared step is a difference the reader can see
    # and the epsilon says does not exist.
    if entry.get("decimals") is not None and figure_dp > int(entry["decimals"]):
        out.append(
            f"`{path}` renders {headline} at an effective {figure_dp}dp "
            f"({scale:g}x scaled, {dp}dp) while its epsilon is set from "
            f"{entry['decimals']}dp -- a scaled render finer than the "
            "declaration is a reader surface no sweep here can see, because "
            "every one of them searches UNSCALED digits"
        )
    return out


def _walk_to_the_door(book: Dict[str, object]) -> Dict[str, object]:
    """Carry ONE published book down the real chain to the door and return what
    the reader is shown, plus what each hand-off carried it as.

    The chain is walked by calling the shipped code at every step -- the
    composer -> `coupled_gap_ledger.json` -> `_coupled_gaps` -> the page's
    inline script -- because a hand-built row is the harness supplying the very
    call list it is meant to be auditing.

    THE ENTRY IS THE COMPOSER'S (atom D36, Hour #20). Until this Hour the walk
    re-wrote the ledger itself from `result["detection"]`, so the note it
    carried to the door was the SCORER's, not the composed one no reader is
    ever handed anything but. `note_verbatim` was therefore asserting a real
    seam about the wrong string.
    """
    import background.coupled_triad as coupled_triad
    from tools.generate_proof_data import _coupled_gaps, _load_atoms

    raw = dict(book["entry"])                               # type: ignore[arg-type]
    with tempfile.TemporaryDirectory() as td:
        ledger_path = Path(td) / "coupled_gap_ledger.json"
        ledger_path.write_text(json.dumps({WORLD_ATOM_ID: raw}), encoding="utf-8")
        previous = coupled_triad.GAP_LEDGER_PATH
        try:
            # The generator reads the ledger off a module global and takes no
            # path. Pointing it at this walk's ledger is the only way to drive
            # the REAL row builder on a scoring the live run has not written.
            coupled_triad.GAP_LEDGER_PATH = ledger_path
            panel = _coupled_gaps(_load_atoms())
        finally:
            coupled_triad.GAP_LEDGER_PATH = previous
    row = next((r for r in panel.get("pairs", [])
                if r.get("world_atom") == WORLD_ATOM_ID), None)
    if row is None:                                             # pragma: no cover
        raise RuntimeError(
            f"{WORLD_ATOM_ID} has no row in the generated panel -- the walk "
            "cannot measure a door that is not showing this figure"
        )
    html = _door_render(panel)
    note = raw.get("note") or ""
    probe = note[:_NOTE_VERBATIM_PROBE_CHARS]
    return {
        "html": html,
        # THE ROW, SPLIT BY PROVENANCE (atom D37, Hour #21).
        "regions": _door_row_regions(html),
        # THE HAND-OFFS, classified by what they are holding rather than by
        # what anyone declared them to be.
        "carriers": {
            "ledger.gap": type(raw.get("gap")).__name__,
            "panel.value": type(row.get("value")).__name__,
        },
        "carrier_value": row.get("value"),
        # Hour #18 established on the live page that the door escapes and
        # prints the carried note VERBATIM, which is what makes the renderer
        # stage below a measurement of a READER surface rather than of an
        # internal string. Nothing asserted it would stay true; this does.
        # UNESCAPED, because the door escapes what it prints (atom D36, Hour
        # #20). The raw probe was compared against the door's HTML, so this
        # assertion passed or failed on whether the note's first
        # `_NOTE_VERBATIM_PROBE_CHARS` characters happened to contain a `<`,
        # `>` or `&` -- the scorer's note did not, the composed note the reader
        # is actually handed does (`W2_11 payment TRUTH -> W4_4 seam`), so the
        # seam read as BROKEN the moment the walk started carrying the real
        # artefact. Unescaping is the door's own transform inverted, never a
        # second escaper of ours to drift from it.
        "note_verbatim": bool(probe) and probe in html_lib.unescape(html),
    }


def measure_reader_render_sites(
    *,
    books: Optional[Sequence[Dict[str, object]]] = None,
    register: Optional[Dict[str, Dict[str, object]]] = None,
    door: bool = True,
) -> Dict[str, Dict[str, object]]:
    """Every site PAST the component strings at which each published figure
    meets a reader, and at what precision (atom D35, Expert Hour #19).

    Two surfaces the component sweep structurally cannot see:
      * `renderer:<module>.<fn>` -- the string the register's own declared
        renderer produces, which `measure_and_write` concatenates verbatim into
        the ledger note. This is the artefact-side confirmation of the precision
        D34 read off the format spec by AST; the two methods are independent
        (one executes the renderer and looks for the figure's value, the other
        parses the source), so agreement is evidence and disagreement is a
        defect in one of them.
      * `door:coupled-gaps` -- the Proof door's own rendering, produced by the
        page's inline JavaScript from the ledger CARRIER. Reached only by the
        detection headline, because that is the only figure `measure_and_write`
        hands downstream as a number.

    The two-seed discrimination rule of the component sweep applies unchanged: a
    literal only counts as a render of THIS figure if it moves with the figure.
    """
    register = PUBLISHED_GAP_CONSUMERS if register is None else register
    if books is None:
        books = published_books()
    if len(books) < 2:
        raise AssertionError(
            "measure_reader_render_sites needs TWO published books, for the "
            "same reason the component sweep does: with one, a constant that "
            "spells the figure's digits is indistinguishable from a render of it"
        )
    results = [b["result"] for b in books]
    seeds = [f"{b['spec']['n_customers']}x{b['spec']['months']}"    # type: ignore[index]
             for b in books]
    # THE COMPOSED NOTE, which is what every `renderer:` site below is credited
    # against. Hour #19 asserted note -> door verbatim; the seam the renderer
    # stage actually rests on is renderer -> note, and nothing asserted it.
    composed_notes = [str((b["entry"] or {}).get("note") or "")   # type: ignore[union-attr]
                      for b in books]

    def carrier_of(res: Dict[str, object], dim: str) -> Optional[float]:
        kind, key = tuple(register[dim]["carrier"])            # type: ignore[misc]
        g = res[dim]                                           # type: ignore[index]
        v = g.gap if kind == "gap" else g.components.get(str(key))
        return None if v is None else float(v)

    # --- the renderer surface -------------------------------------------------
    # Each surface carries its OWNER -- the dimension whose register entry put
    # it there. That provenance is the whole of this Hour's second finding: a
    # value-only match in ANOTHER figure's renderer is not evidence that this
    # figure is rendered there (see `_cross_attributed_reason` below).
    renderer_texts: List[Dict[str, str]] = [{} for _ in results]
    surface_owner: Dict[str, str] = {}
    renderer_status: Dict[str, str] = {}
    renderer_in_note: Dict[str, bool] = {}
    renderer_provenance: Dict[str, str] = {}
    for dim in sorted(register):
        fn, why = _declared_renderer(register[dim])
        if fn is None:
            renderer_status[dim] = why
            continue
        key = f"renderer:{register[dim]['module']}::{register[dim]['renderer']}"
        renderer_status[dim] = "called"
        surface_owner.setdefault(key, dim)
        for texts, res in zip(renderer_texts, results):
            texts[key] = str(fn(res[dim]))                     # type: ignore[index]
        # THE SEAM THIS WHOLE SURFACE RESTS ON, ASSERTED (atom D36, Hour #20).
        # A `renderer:` site counts as a READER site only because the composer
        # concatenates that exact string into the published note. Hour #19
        # asserted the note -> door half every run and left this half -- the
        # one that turns four of the five figures' precisions from a claim
        # about an internal string into a measurement -- resting on a hand
        # check done once. A composer that reformatted, rounded or dropped a
        # companion render would leave every site below reading unchanged.
        renderer_in_note[dim] = all(
            texts[key] in note for texts, note in zip(renderer_texts, composed_notes)
        )
        # WHOSE RENDERER THIS WALK JUST EXECUTED (atom D38, Hour #22). The
        # `renderer_in_note` answer above is a statement about the seam only
        # while both sides resolve to the SAME object; otherwise it is a
        # statement about the swap. Recorded per book and fail-closed: a book
        # that carries no binding at all is an unmeasured provenance, never a
        # quiet pass (R15 -- an unavailable check is a failed check).
        if any("composer_renderers" not in b for b in books):
            renderer_provenance[dim] = "unrecorded"
        else:
            held = [(b["composer_renderers"] or {}).get(dim)   # type: ignore[union-attr]
                    for b in books]
            if all(h is None for h in held):
                renderer_provenance[dim] = "composer_holds_no_such_renderer"
            elif all(h is fn for h in held):
                renderer_provenance[dim] = "the_composers"
            else:
                renderer_provenance[dim] = "not_the_composers"

    # --- the door surface -----------------------------------------------------
    door_state: Dict[str, object] = {"attempted": bool(door)}
    door_texts: List[Dict[str, str]] = [{} for _ in results]
    door_carriers: List[Optional[float]] = [None for _ in results]
    if door:
        try:
            walks = [_walk_to_the_door(b) for b in books]
        except DoorRetired as exc:
            # RETIRED IS ITS OWN STATE (the door retirement, 2026-08-21). An unavailable check is a
            # failed check, but a check whose SUBJECT was deliberately removed
            # is neither failed nor clean: it is WITHDRAWN, and the difference
            # has to be legible to the control below or the only two answers
            # available are a permanent red and a lie. What keeps this from
            # being the fail-silent pattern is that the withdrawal carries its
            # own falsifier -- see `check_door_retirement_still_holds`.
            door_state.update(available=False, retired=True,
                              retired_by=_DOOR_RETIRING_RULING,
                              withdrawn_sites=tuple(
                                  f"{_DOOR_SITE_KEY}#{r}" for r in _DOOR_REGIONS),
                              reason=str(exc)[:300])
        except Exception as exc:
            # R15: an unavailable check is a FAILED check. The walk records the
            # unavailability as state so `check_reader_render_sites` can fire on
            # it -- it never degrades to "no sites found", which reads exactly
            # like a clean door.
            door_state.update(available=False, retired=False,
                              reason=f"{exc.__class__.__name__}: {exc}"[:300])
        else:
            for texts, walk in zip(door_texts, walks):
                texts.update(walk["regions"])                   # type: ignore[arg-type]
            door_carriers = [w["carrier_value"] for w in walks]
            # THE HEADLINE, BY IDENTITY AT THE COMPOSER'S SEAM -- never by
            # comparing the panel row's float to each dimension's carrier
            # (atom D37, Hour #21). The headline-owned regions are the ones
            # rendering the number the composer handed downstream; the note
            # region is every figure's, because the door prints the composed
            # note verbatim and each figure's own renderer's digits are in it.
            headlines = {str(b.get("headline_dimension")) for b in books}
            # A headline that differs between books is an unresolved provenance,
            # which owns nothing: `<ambiguous>` matches no dimension, so every
            # region below cross-attributes and the register cannot resolve it
            # into silence.
            headline_dim = headlines.pop() if len(headlines) == 1 else "<ambiguous>"
            for region in ("gap-val", "components", "basis"):
                surface_owner[f"{_DOOR_SITE_KEY}#{region}"] = headline_dim
            door_state.update(
                available=True,
                carriers=walks[0]["carriers"],
                note_verbatim=all(bool(w["note_verbatim"]) for w in walks),
                headline_dimension=headline_dim,
                regions=tuple(sorted(walks[0]["regions"])),     # type: ignore[arg-type]
                # KEPT AS EVIDENCE, NOT AS THE TEST. The number the door was
                # handed used to BE the admission rule; it is now a recorded
                # observation the identity answer can be read against.
                carrier_by_book=tuple(door_carriers),
                # THE ROW'S OWN POPULATION, ELEMENT BY ELEMENT (atom D40,
                # Hour #27) -- the census the four named regions are drawn out
                # of, measured rather than enumerated.
                row_surfaces=measure_door_row_surfaces(
                    [str(w["html"]) for w in walks], door_carriers),
            )
    else:
        door_state.update(available=False,
                          reason="the door stage was switched off by the caller")

    out: Dict[str, Dict[str, object]] = {}
    for dim in sorted(register):
        values = [carrier_of(r, dim) for r in results]
        sites: List[Tuple[str, int]] = []
        # EVERY FIGURE IS ON THE DOOR, AND OWNERSHIP DECIDES WHOSE RENDER IT IS
        # (atom D37, Hour #21). The old gate admitted a dimension to the whole
        # panel only where its carrier EQUALLED the row's value, which both
        # excluded the four figures the door demonstrably renders inside the
        # printed note and would have handed the entire panel to any companion
        # that happened to equal the headline. Provenance now decides: the
        # headline-owned regions cross-attribute anyone else's digits, and the
        # note region belongs to whichever figure is rendered in it, exactly as
        # the entry's own `note` does one hand-off upstream.
        is_headline = door_state.get("headline_dimension") == dim
        surfaces = [dict(t) for t in renderer_texts]
        for s, t in zip(surfaces, door_texts):
            s.update(t)
        keys = sorted(set.intersection(*[set(s) for s in surfaces])) if surfaces else []
        cross: List[Tuple[str, int]] = []
        if all(v is not None for v in values):
            for dp in range(1, _RENDER_SITE_MAX_DECIMALS + 1):
                literals = {format(v, f".{dp}f") for v in values}   # type: ignore[arg-type]
                if len(literals) < len(values):
                    continue                # the discrimination rule, unchanged
                for key in keys:
                    if all(_rendered_at(v, dp, s[key])                # type: ignore[arg-type]
                           for v, s in zip(values, surfaces)):
                        # PROVENANCE, NOT VALUE. A site in this figure's own
                        # declared renderer -- or in a door region rendering
                        # the number the composer handed the ledger writer --
                        # is a render OF this figure. A match inside ANOTHER
                        # figure's renderer, or in a region belonging to the
                        # headline, is a value coincidence until something
                        # other than the digits says otherwise.
                        owner = surface_owner.get(key, dim)
                        (sites if owner == dim else cross).append((key, dp))
        out[dim] = {
            "sites": tuple(sorted(sites)),
            "cross_attributed": tuple(sorted(cross)),
            "renderer_status": renderer_status.get(dim, "not attempted"),
            "renderer_in_note": renderer_in_note.get(dim),
            "renderer_provenance": renderer_provenance.get(dim),
            # NOW A PROVENANCE FACT: is this the figure the composer handed
            # downstream as a NUMBER, so the door re-renders it at a precision
            # of its own? Every figure reaches the door; one is carried there.
            "reaches_the_door": bool(is_headline),
            "carrier_by_seed": {s: v for s, v in zip(seeds, values)},
            "seeds": tuple(seeds),
        }
    out["_walk"] = door_state                                  # type: ignore[assignment]
    return out


def check_door_retirement_still_holds(
    register: Optional[Dict[str, Dict[str, object]]] = None,
    site_root: Optional[Path] = None,
) -> List[str]:
    """Put the WITHDRAWAL on trial (the door retirement, 2026-08-21).

    The door's reader surfaces are withdrawn rather than deleted, and a
    withdrawal that nothing can refute is the fail-silent pattern R15 names --
    it would read, to every caller, exactly like a door that is fine. So the
    retirement is re-derived from the artefacts on every run and fails in three
    independent directions:

      * the door's own files are back in the tree, so it is no longer retired
        and the walk owes a measurement again;
      * some OTHER page under `site/` renders coupled-gap rows, so the surface
        came back somewhere else and the walk must be re-pointed at IT (never
        at the retired path, and never at the cached 200 the edge still serves);
      * the register still declares a `door:` reader render, so a figure's
        epsilon is resting on a surface this module has just said no reader is
        shown.

    Each of these is a statement about a real artefact -- a file, a page, a
    declaration -- and each has a mutation that makes it fire.
    """
    register = PUBLISHED_GAP_CONSUMERS if register is None else register
    out: List[str] = []
    if _door_retirement() is None:
        out.append(
            "the walk recorded the Proof door as RETIRED and its files are "
            f"present again ({_DOOR_INDEX}, {_DOOR_HARNESS}) -- the retirement "
            "every withdrawal below rests on is FALSE, so those reader "
            "surfaces are owed a measurement rather than an accepted limitation"
        )
    for successor in door_successors_rendering_coupled_gap_rows(site_root):
        out.append(
            f"`site/{successor}` renders coupled-gap rows again -- the door's "
            "reader surfaces were withdrawn on the claim that no page shows "
            "these figures to a reader, and that claim is now false. Re-point "
            f"the walk at THIS page (never at the retired `site/proof/`, and "
            "never at the cached 200 the edge still serves for it) and restore "
            "the withdrawn declarations"
        )
    for dim in sorted(register):
        stale = sorted(str(k) for k, _d in (register[dim].get("reader_renders") or ())
                       if str(k).startswith(_DOOR_SITE_KEY))
        if stale:
            out.append(
                f"{dim}: still declares the withdrawn door site(s) {stale} "
                f"while the door is retired ({_DOOR_RETIRING_RULING}) -- a "
                "figure whose epsilon is set from a surface no reader is shown "
                "is the defect this register exists to prevent"
            )
    return out


def check_reader_render_sites(
    measured: Dict[str, Dict[str, object]],
    component_measured: Optional[Dict[str, Dict[str, object]]] = None,
    register: Optional[Dict[str, Dict[str, object]]] = None,
) -> List[str]:
    """Put the reader walk on trial (atom D35, Expert Hour #19).

    Three failures the component control could not express: a site the walk
    finds and no entry declares (the reader is given a precision the epsilon
    does not know about); a site an entry declares and the walk cannot find
    (a debt entry outliving its debt); and -- the one this Hour exists for --
    a published figure found rendered at NO site by ANY sweep, whose declared
    reader precision has therefore never met an artefact.
    """
    register = PUBLISHED_GAP_CONSUMERS if register is None else register
    walk = measured.get("_walk") or {}
    out: List[str] = []

    if walk.get("retired") is True:
        # THE WITHDRAWAL (the door retirement, 2026-08-21). A retired door is not an unreached one:
        # there is no reader step here to be unmeasured, because the surface
        # the director's ruling deleted shows nothing to anybody. Reporting it
        # as a failure forever would make this control a permanent red that
        # says nothing about the company; reporting nothing would make it the
        # fail-silent pattern. What it does instead is re-derive the
        # retirement from the artefacts and fire the moment it stops holding.
        out.extend(check_door_retirement_still_holds(register))
    elif walk.get("available") is not True:
        out.append(
            "the reader walk never reached the Proof door "
            f"({walk.get('reason', 'no reason recorded')}) -- the door renders "
            "the ledger carrier at a precision of its own choosing, so an "
            "unreached door is an unmeasured reader step, and an unavailable "
            "check is a failed check (R15)"
        )
    elif not walk.get("note_verbatim"):
        out.append(
            "the Proof door no longer prints the carried note verbatim -- every "
            "`renderer:` site below is counted as a reader surface ONLY because "
            "the door concatenates that string unchanged, so this failing turns "
            "four of the five figures' measured precisions back into claims "
            "about an internal string"
        )
    # THE ROW'S OWN POPULATION (atom D40, Hour #27). Reported here rather than
    # from its own entry point for the reason every other stage of this walk is:
    # a reader surface nobody searches is a defect in THIS control's coverage,
    # not a separate subject.
    out.extend(check_door_row_surfaces(walk, register))
    if walk.get("available") is True and walk.get("headline_dimension") not in register:
        # THE PROVENANCE THE DOOR'S OWN REGIONS ARE ATTRIBUTED BY (atom D37,
        # Hour #21). Unresolved, `<ambiguous>` owns those regions and every
        # figure cross-attributes there -- loud, never silent.
        out.append(
            f"the composer's headline resolved to `{walk.get('headline_dimension')}`, "
            "which is no dimension of this register -- the door's `gap-val`, "
            "`components` and `basis` regions render the number IT was handed, "
            "so an unresolved headline leaves those three surfaces attributed "
            "to nobody"
        )

    for dim in sorted(d for d in measured if d != "_walk"):
        entry = register.get(dim)
        if entry is None:                                       # pragma: no cover
            out.append(f"{dim}: walked with no PUBLISHED_GAP_CONSUMERS entry at all")
            continue
        # THE RENDERER -> NOTE SEAM (atom D36, Hour #20). `renderer_in_note` is
        # None where no module-level renderer could be called at all, which is a
        # recorded state the vacuity guard below handles; False means the
        # composer was called and did NOT carry this renderer's string, so every
        # `renderer:` site for this figure is a claim about an internal string.
        # WHICH SIDE OF THE SEAM MOVED (atom D38, Hour #22). A divergence is
        # the COMPOSER's only where the walk executed the composer's own
        # renderer object; where it did not, reading the same divergence as a
        # composer defect attributes it to the wrong side, and reading its
        # ABSENCE as a clean seam is worse -- both sides moved together and the
        # seam was never measured at all. Both are refused here, and the
        # composer sentence below is withheld unless the provenance carries it.
        # Every state but `the_composers` refuses, including "the composer
        # holds no renderer by that name at all": a note composed some other
        # way makes any renderer -> note agreement a coincidence, and a
        # coincidence is not a measurement.
        provenance = measured[dim].get("renderer_provenance")
        if provenance is not None and provenance != "the_composers":
            out.append(
                f"{dim}: this walk executed a renderer object the composer did "
                f"not hold when it wrote the note (`{provenance}`), so the "
                "renderer -> note seam is NOT measured on this book -- a "
                "divergence here is the swap's, not the composer's, and an "
                "unavailable check is a failed check (R15)"
            )
        elif measured[dim].get("renderer_in_note") is False:
            out.append(
                f"{dim}: its declared renderer's output is NOT in the composed "
                "note the reader is handed -- the composer reformatted, rounded "
                "or dropped it, so this figure's `renderer:` sites are no "
                "longer measurements of a reader surface at all"
            )
        found = set(measured[dim]["sites"])                     # type: ignore[arg-type]
        declared = {(str(k), int(d))
                    for k, d in (entry.get("reader_renders") or ())}
        for key, dp in sorted(found - declared):
            out.append(
                f"{dim}: reaches its reader at {dp}dp through `{key}`, which no "
                "entry declares -- a reader given that surface can separate two "
                "companies this figure's epsilon calls identical"
            )
        for key, dp in sorted(declared - found):
            out.append(
                f"{dim}: declares a {dp}dp reader site `{key}` that this walk "
                "cannot find -- a render site nobody can reach cannot be what "
                "set this figure's epsilon"
            )
        for key, dp in sorted(found):
            if key.startswith("carrier:"):                      # pragma: no cover
                out.append(
                    f"{dim}: a CARRIER (`{key}`) was counted as a {dp}dp render. "
                    "Nobody chose those digits -- they are the double's -- so "
                    "this would set the epsilon from the float's own width"
                )
        # THE SIBLING-COINCIDENCE HOLE (Expert Hour #19's second finding). Every
        # cross-attributed match must be resolved by the register in ONE of two
        # directions, and neither may be silent: `reader_renders` says "this
        # figure really is rendered there, move the epsilon", `value_collisions`
        # says "that is a different quantity which happens to equal mine".
        collisions = {str(k) for k in (entry.get("value_collisions") or ())}
        for key, dp in sorted(measured[dim].get("cross_attributed") or ()):
            if key in collisions or (key, dp) in declared:
                continue
            out.append(
                f"{dim}: its value appears at {dp}dp inside `{key}`, which is "
                "ANOTHER figure's declared renderer. The two-seed rule tells a "
                "figure from a constant, never from a sibling quantity that "
                "moves with it, so this is unresolved: declare it in "
                "`reader_renders` if the figure is rendered there (and move the "
                "epsilon), or in `value_collisions` with the reason it is not"
            )
        widest = max([int(entry["decimals"])] + [d for _k, d in found])
        if int(entry["decimals"]) != widest:
            out.append(
                f"{dim}: sets its epsilon from {entry['decimals']}dp while a "
                f"reader surface renders it at {widest}dp"
            )
        # THE GUARD THIS HOUR EXISTS FOR, and it is PER DIMENSION. The union is
        # taken across both sweeps because the two surfaces are complementary --
        # `belief_population_mix` renders itself into its own note and has no
        # callable module-level renderer, and `detection` has no component site
        # at all. What may not happen is a figure found NOWHERE, which is what
        # three of the five were until this Hour.
        union = set(found)
        if component_measured:
            union |= set(component_measured.get(dim, {}).get("sites") or ())
        # AN EPSILON FINER THAN EVERY SURFACE (atom D36, Hour #20). Both checks
        # asked only whether some site is FINER than the declaration; neither
        # asked whether the declaration is finer than every site, so a figure
        # whose epsilon had been moved onto a string nobody is handed passed
        # both of them in silence -- and `ageing` did, at 6dp against a 3dp
        # reader, for three Hours. The guard is on the UNION because the two
        # sweeps' surfaces are complementary, and it is stated as the register's
        # own rule read the other way: half a step of the FINEST render means
        # the finest render must EXIST.
        if union:
            finest = max(d for _k, d in union)
            if int(entry["decimals"]) > finest:
                out.append(
                    f"{dim}: sets its epsilon from {entry['decimals']}dp while "
                    f"the FINEST site either sweep can find renders it at "
                    f"{finest}dp -- so half a step of the declared precision is "
                    "a difference no reader of this figure is ever shown, and "
                    "every band, floor and collapse certified at it was "
                    f"certified {10 ** (int(entry['decimals']) - finest)}x too "
                    "fine"
                )
        if not union:
            out.append(
                f"{dim}: is rendered at NO site either sweep can find, so the "
                f"{entry['decimals']}dp its epsilon is set from has never been "
                "confronted with an artefact -- it is an AST read of "
                f"`{entry['renderer']}` and nothing else, which is the shape of "
                "the defect D34 and D35 were both minted to close"
            )
        # THE VERBATIM SEAM, STATED IN THIS INSTRUMENT'S OWN UNITS (atom D37,
        # Hour #21). The door's note region is a reader surface for the four
        # companions ONLY because the panel prints the entry's note unchanged.
        # `note_verbatim` above tests that on the note's first 60 characters;
        # this tests it where it is load-bearing -- every precision at which the
        # door's note renders this figure must be a precision at which the
        # ENTRY's note renders it, and vice versa. Without it the companions'
        # door coverage is coverage by coincidence one hand-off down, which is
        # the shape Hour #20 named and this Hour found still standing.
        if component_measured and walk.get("available") is True:
            door_note = {d for k, d in (measured[dim].get("sites") or ())
                         if k == f"{_DOOR_SITE_KEY}#note"}
            entry_note = {d for k, d in
                          (component_measured.get(dim, {}).get("sites") or ())
                          if k == "note"}
            if door_note != entry_note:
                out.append(
                    f"{dim}: the door's printed note renders it at "
                    f"{sorted(door_note) or 'no precision'} while the entry's "
                    f"own note renders it at {sorted(entry_note) or 'no precision'}"
                    " -- the panel is supposed to print that string "
                    "unchanged, so a divergence means this figure's door "
                    "coverage is a coincidence and not the seam it is claimed on"
                )
    return out


# The knob both belief dimensions read, and the ONLY one that reaches them
# (PUBLISHED_FIGURE_CAVEAT_CONTRACT measures the other two inert there).
BELIEF_FLOOR_KNOB = "organ_failure_window_drift_days"

# The two figures that carried ONE resolution sentence between them.
BELIEF_FLOOR_DIMENSIONS = ("belief", "belief_population_mix")


def measure_published_resolution_floor(
    *,
    dimensions: Sequence[str] = BELIEF_FLOOR_DIMENSIONS,
    knob: str = BELIEF_FLOOR_KNOB,
    n_customers: int = 300,
    seeds: Sequence[int] = RESOLUTION_SEEDS,
    epsilon: Optional[float] = None,
    runner: Optional[Callable[[str, int, int], tuple]] = None,
) -> Dict[str, Dict[str, object]]:
    """THE SMALLEST COMPANY ERROR EACH PUBLISHED FIGURE ACTUALLY RESOLVES, per
    dimension, measured through its own shipped scorer (atom D33).

    The grid is the BOOK's (the D29/D31 rule): it starts one day INSIDE the
    book's own provable bound -- where nothing may move, and a reading there
    would mean something other than the memory window is driving the figure --
    and walks outward by at most the book's own event-age span, which is what
    sets the band in the first place.

    Returns, per dimension: `floor_days` (the smallest |drift| whose reading
    differs READABLY on EVERY seed), `per_seed_floor_days`, the
    `bit_equality_floor_days` the current collapse predicate would report, and
    `book_bound_days` -- the number the caveat used to publish as the figure's
    own.
    """
    # PER FIGURE, NOT PER MODULE (atom D34). The epsilon was one global
    # constant read out of the two BELIEF consumers; both belief figures are
    # rendered at 4dp so nothing here moves, but the same call on `ageing` or
    # `detection_latency` would have measured their floors at 10x and 100x the
    # step their own readers are given.
    def _eps_for(dim: str) -> float:
        return (published_reading_epsilon(dim) if epsilon is None
                else float(epsilon))

    if runner is None:
        def runner(knob_name: str, seed: int, k: int) -> tuple:
            key = (n_customers, seed, knob_name, k, DD_FAILURE_WINDOW_DAYS)
            if key not in _OWN_RESOLUTION_SCORES:
                recs, cons, _ledger, as_of = build_scenario(
                    n_customers, seed=seed, **{knob_name: k})
                _OWN_RESOLUTION_SCORES[key] = (
                    recs, score_triad(recs, cons, as_of), as_of)
            return _OWN_RESOLUTION_SCORES[key]

    base: Dict[int, tuple] = {s: runner(knob, s, 0) for s in seeds}
    books = {s: measure_belief_window_resolution(base[s][0], base[s][2])
             for s in seeds}
    if any(b.get("smallest_visible_shortening_days") is None for b in books.values()):
        raise AssertionError(
            "no book bound to search outward from -- a population with no "
            "observed failure event cannot bound either belief figure, and "
            "measuring a floor against no bound would be a free pass"
        )
    # THE GRID, DERIVED FROM THE BOOK: one day inside the tightest bound, out to
    # the widest bound plus the book's own event span.
    inside = -(min(int(b["smallest_visible_shortening_days"]) for b in books.values()) - 1)
    outer = -(max(int(b["smallest_visible_shortening_days"]) for b in books.values())
              + max(int(b["event_age_span_days"] or 0) for b in books.values()))
    grid = tuple(range(inside, outer - 1, -1))

    readings: Dict[Tuple[str, int, int], object] = {}
    for s in seeds:
        for k in grid:
            res = runner(knob, s, k)[1]
            for dim in dimensions:
                readings[(dim, s, k)] = res[dim].gap

    out: Dict[str, Dict[str, object]] = {}
    for dim in dimensions:
        eps = _eps_for(dim)
        base_gap = {s: base[s][1][dim].gap for s in seeds}

        def _readable(s: int, k: int, tol: float) -> Optional[bool]:
            got, b = readings[(dim, s, k)], base_gap[s]
            if got is None or b is None:
                # An undefined reading is not a resolution (the D28 fail-open).
                return None
            if tol <= 0.0:
                # BIT-EQUALITY, the predicate every collapse measurement in this
                # module uses -- kept here as the witness, never as the reading.
                return got != b
            return abs(float(got) - float(b)) >= tol

        def _floor(tol: float) -> Optional[int]:
            for k in grid:
                states = [_readable(s, k, tol) for s in seeds]
                if all(st is True for st in states):
                    return abs(k)
            return None

        per_seed: Dict[int, Optional[int]] = {}
        for s in seeds:
            per_seed[s] = next((abs(k) for k in grid
                                if _readable(s, k, eps) is True), None)
        floor = _floor(eps)
        beyond = (None if floor is None else all(
            _readable(s, k, eps) is True
            for s in seeds for k in grid if abs(k) >= floor))
        out[dim] = {
            "knob": knob,
            "seeds": tuple(seeds),
            "grid": grid,
            "epsilon": eps,
            "floor_days": floor,
            "per_seed_floor_days": per_seed,
            # WHAT BIT-EQUALITY WOULD HAVE SAID. Where these two differ, the
            # register's declared collapse runs and saturation edges are
            # resting on a difference no reader can see -- atom D33's reshape.
            "bit_equality_floor_days": _floor(0.0),
            "bit_equality_per_seed_floor_days": {
                s: next((abs(k) for k in grid
                         if _readable(s, k, 0.0) is True), None)
                for s in seeds
            },
            "book_bound_days": {
                s: int(books[s]["smallest_visible_shortening_days"])
                for s in seeds
            },
            "readable_at_every_drift_beyond_floor": beyond,
            "undefined_readings": tuple(
                k for k in grid
                if any(_is_undefined_reading(_readable(s, k, eps))
                       for s in seeds)),
        }
    # THE PROBE ITSELF. A knob that had stopped drifting the company would put
    # every floor at None and certify nothing -- the vacuity shape this module
    # has now produced in seven registers.
    if all(row["floor_days"] is None for row in out.values()):
        raise AssertionError(
            f"`{knob}` moved NO published figure readably anywhere on a "
            f"book-derived grid of {len(grid)} counterfactual companies -- an "
            "inert probe cannot measure a resolution floor, and reporting one "
            "from it would be the free pass this measurement exists to refuse"
        )
    return out


def check_published_resolution_floor(
    measured: Dict[str, Dict[str, object]],
    register: Optional[Dict[str, Dict[str, object]]] = None,
) -> List[str]:
    """Put every declared `own_readable_resolution_floor_days` on trial against
    the measurement, EXACTLY (atom D33).

    Exact, on the D25/D30 rule: a floor declared loosely ("at least 300d") is a
    sentence that survives any reshape, and this atom exists because a loose
    claim about a figure's resolution went unchecked for six Hours.
    """
    register = DIMENSION_DRIFT_RESOLUTION if register is None else register
    declared = {d for d, e in register.items()
                if e.get("own_readable_resolution_floor_days") is not None}
    missing = sorted(set(measured) - declared)
    if missing:
        raise AssertionError(
            f"measured a published resolution floor for {missing} and the "
            "register declares none -- an undeclared floor reads exactly like "
            "an absent limit, and the caveat then has nothing to state but the "
            "book's bound, which is atom D33's finding"
        )
    orphan = sorted(declared - set(measured))
    if orphan:
        raise AssertionError(
            f"register declares a resolution floor for {orphan} that nothing "
            "measured -- a declaration nobody sweeps is the fail-silent shape "
            "this register refuses"
        )
    out: List[str] = []
    for dim in sorted(measured):
        row, entry = measured[dim], register[dim]
        got = row["floor_days"]
        want = entry.get("own_readable_resolution_floor_days")
        if got is None:
            out.append(
                f"{dim}: declares a readable resolution floor of {want}d and "
                "the sweep found NO readable movement anywhere on the "
                "book-derived grid -- a figure that resolves nothing must say "
                "so, not name a number"
            )
        elif int(got) != int(want):
            out.append(
                f"{dim}: declares its published figure resolves no memory "
                f"error smaller than {want}d and the sweep measures {got}d "
                f"(per seed {row['per_seed_floor_days']}, epsilon "
                f"{row['epsilon']:g}) -- a resolution claim that is not this "
                "figure's is atom D33's finding restated"
            )
        # THE BOOK BOUND IS A BOUND, and this is where that is enforced rather
        # than asserted in prose: a figure may be BLINDER than the book proves
        # it must be, never sharper.
        for seed, bound in sorted(row["book_bound_days"].items()):
            per = row["per_seed_floor_days"].get(seed)
            if per is not None and int(per) < int(bound):
                out.append(
                    f"{dim}: reads a difference at {per}d of forgetting on "
                    f"seed {seed} where the book proves no observed event can "
                    f"change side inside {bound}d -- so something other than "
                    "the memory window is moving this figure"
                )
        # THE NOISE WITNESS, kept MEASURED (atom D33). Every collapse run and
        # saturation edge in this module is derived with bit-equality, so where
        # the two predicates disagree the register's declared edges are resting
        # on a difference no consumer can render. Declared exactly, and its
        # owner is required exactly where the divergence is real -- a named
        # owner with no divergence is a debt entry outliving its debt.
        bit, want_bit = (row["bit_equality_floor_days"],
                         entry.get("own_bit_equality_floor_days"))
        if want_bit is None:
            out.append(
                f"{dim}: no `own_bit_equality_floor_days` declared -- the "
                "predicate every collapse measurement here uses is unmeasured "
                "on this dimension, and an unmeasured predicate reads exactly "
                "like an honest one"
            )
        elif bit is None or int(bit) != int(want_bit):
            out.append(
                f"{dim}: declares bit-equality reports {want_bit}d and it "
                f"measures {bit}d -- the witness atom "
                f"{BIT_EQUALITY_FLOOR_ATOM} is being asked for must stay "
                "measured or the reshape loses its evidence"
            )
        diverges = (bit is not None and got is not None and int(bit) != int(got))
        owner = entry.get("own_floor_predicate_atom")
        if diverges and owner != BIT_EQUALITY_FLOOR_ATOM:
            out.append(
                f"{dim}: bit-equality reports {bit}d where the reader's own "
                f"precision reports {got}d, so this dimension's declared "
                "collapse runs and saturation edges rest on a difference no "
                f"consumer renders -- and no atom owns it (want "
                f"{BIT_EQUALITY_FLOOR_ATOM}, got {owner})"
            )
        if not diverges and owner is not None:
            out.append(
                f"{dim}: names {owner} as owning a predicate divergence the "
                f"sweep cannot find (both predicates report {got}d) -- a debt "
                "entry outliving its debt"
            )
    return out


# The atom that owns the predicate itself: every collapse run and saturation
# edge in this module is derived with `repr()` bit-equality, so a 1.4e-17
# difference tells two counterfactual companies apart. Measured, not asserted:
# `belief_population_mix`'s declared ceiling of -309 is one of those readings.
BIT_EQUALITY_FLOOR_ATOM = "D33_the_collapse_predicate_is_bit_equality"


def _own_floor_clause(dimension: Optional[str]) -> str:
    """WHAT THIS FIGURE ITSELF RESOLVES (atom D33) -- interpolated from the
    register per dimension, so the two belief numbers can never again carry one
    resolution between them.

    An unnamed caller gets an explicit REFUSAL rather than a default: handing
    the `belief` floor to a caller stamping `belief_population_mix` is the exact
    defect this clause closes, and a silent default would reinstate it.
    """
    floors = {d: (DIMENSION_DRIFT_RESOLUTION.get(d) or {}).get(
        "own_readable_resolution_floor_days") for d in BELIEF_FLOOR_DIMENSIONS}
    seeds = "/".join(str(s) for s in RESOLUTION_SEEDS)
    listed = ", ".join(f"`{d}` {v}d" for d, v in sorted(floors.items()))
    if dimension is None or dimension not in floors:
        return (
            "NO FIGURE WAS NAMED IN THIS CALL, so no per-figure resolution is "
            f"stated: the belief dimensions do NOT share one ({listed}; "
            "measured atom D33) and stamping either number on an unnamed "
            "figure is the defect this clause refuses. "
        )
    own = floors[dimension]
    other = "; ".join(f"`{d}` {v}d" for d, v in sorted(floors.items())
                      if d != dimension)
    return (
        f"AND WHAT THIS FIGURE ITSELF RESOLVES (atom D33): `{dimension}` "
        f"publishes no readable difference for any memory error smaller than "
        f"{own}d of forgetting, measured through its own shipped scorer on the "
        f"offline scenario (n=300, seeds {seeds}, at the "
        f"{published_reading_decimals(dimension)}dp THIS figure's own consumer "
        f"renders IT at -- atom D34; the five published figures do not share "
        f"one) -- against {other}, so the "
        "belief figures do NOT share a resolution and the number below is a "
        "bound on the book, not this figure's sensitivity. On a live "
        "population no sweep has visited, only that bound is measured here. "
    )


def belief_resolution_caveat(
    resolution: Optional[Dict[str, object]] = None,
    dimension: Optional[str] = None) -> str:
    """The resolution limit that travels WITH both belief numbers (atom D27),
    now naming WHICH figure it is about (atom D33).

    `dimension` is not optional in spirit: the two belief dimensions have
    different measured floors (310d and 314d at the old 400 origin) and carried one
    byte-identical sentence between them for six Hours. A caller that will not
    say which figure it is stamping gets the shared bound and an explicit
    refusal to name a per-figure resolution -- never the sibling's number.

    Re-derived from the book each call rather than quoted from the register --
    `score_triad` also scores live `run_phase2b` populations whose event span
    no sweep has visited, and a caveat nobody re-derives decays into a claim
    (the D19/D20/D22/D23/D25 pattern)."""
    e = DIMENSION_DRIFT_RESOLUTION["belief"]
    head = (
        "RESOLUTION IS THIS BOOK'S EVENT SPAN (atom D27, measured 2026-08-10, "
        "seeds " + "/".join(str(s) for s in RESOLUTION_SEEDS) + "). Both "
        "belief dimensions read ONE company parameter -- the DD/rail failure "
        "lookback window `_arrears_risk_belief` counts inside -- and an event "
        "can only change side if the window falls BELOW its age. "
    )
    head += _own_floor_clause(dimension)
    if resolution is not None and resolution.get("saturated") is not None:
        if resolution["saturated"]:
            return head + (
                f"This book: {resolution['n_events']} observed failure events, "
                f"oldest {resolution['oldest_event_age_days']}d before "
                f"`as_of`, against a company window of "
                f"{resolution['window_days']}d -- SATURATED, with "
                f"{resolution['headroom_days']}d of headroom. No event in this "
                "book can fall out of that window, so this figure cannot "
                "distinguish this company from one that NEVER forgets a "
                "failure -- the direction that keeps a recovered customer in "
                "collections -- and NO memory error smaller than "
                f"{resolution['smallest_visible_shortening_days']}d of "
                "forgetting can move ANY figure here, because no observed "
                "event changes side inside it (a BOUND on this book, never a "
                "figure's own resolution -- atom D33). A zero here is not "
                "proof the company remembers "
                "the right amount; it is mostly proof this book is shorter "
                "than its memory. AND THE OTHER EDGE (atom D29): the youngest "
                f"observed failure is {resolution['newest_event_age_days']}d "
                "old, so a company whose memory runs "
                f"{resolution['amnesia_floor_window_days']}d or less counts "
                "NOTHING -- every such supplier, down to total amnesia, "
                "publishes one figure as well. This number resolves a memory "
                "error only BETWEEN those two edges."
            )
        return head + (
            f"This book: {resolution['n_events']} observed failure events, "
            f"oldest {resolution['oldest_event_age_days']}d before `as_of`, "
            f"against a company window of {resolution['window_days']}d -- NOT "
            "saturated, so a memory error in either direction can move this "
            "figure by a day. BOTH EDGES STILL STAND (atoms D27, D29): every "
            f"company whose memory runs {resolution['oldest_event_age_days']}d "
            "or longer counts every event here and publishes one figure, and "
            "every company whose memory runs "
            f"{resolution['amnesia_floor_window_days']}d or less counts "
            "nothing -- down to total amnesia. This number resolves a memory "
            "error only BETWEEN those two edges."
        )
    blind = tuple(e.get("own_invisible_drifts") or ())
    return head + (
        f"Offline scenario: memory drifts {list(blind)} were measured "
        f"INVISIBLE on seeds {list(RESOLUTION_SEEDS)} "
        f"(debt: {e.get('own_debt_atom')})."
    )


def ageing_resolution_caveat(
    resolution: Optional[Dict[str, object]] = None) -> str:
    """The resolution limit that travels WITH the ageing number.

    Given a `resolution` it describes THE BOOK THE FIGURE WAS COMPUTED ON --
    which matters because `score_triad` also scores LIVE run_phase2b
    populations whose calendar no sweep has ever visited, and until this atom
    those readings carried a caveat written about the offline scenario's three
    due dates. Without one it falls back to the register's declaration for the
    offline book, re-derived each call (the D19/D20/D22/D23 pattern: a caveat
    nobody re-derives decays into a claim)."""
    e = DIMENSION_DRIFT_RESOLUTION["ageing"]
    blind = tuple(e["invisible_drifts"])
    pairs = tuple(e["collapsed_pairs"] or ())
    head = (
        "RESOLUTION IS THIS BOOK'S CALENDAR (atom D25, measured 2026-08-10, "
        "seeds " + "/".join(str(s) for s in RESOLUTION_SEEDS) + "). An ordinal "
        "bucket headline can only see a company dating error that carries an "
        "invoice across a 30/60/90 boundary, so what it can resolve is a "
        "property of where THIS book's invoices sit -- not of the company "
        "being graded. "
    )
    if resolution is not None:
        over, under = (resolution["over_ageing_days"],
                       resolution["under_ageing_days"])
        return head + (
            f"This book: {resolution['n_aged']} aged invoices at "
            f"{resolution['n_distinct_ages']} distinct ages spanning "
            f"{resolution['age_span_days']} days, so the smallest dating error "
            f"it can resolve is {over}d of OVER-ageing (the direction that "
            f"posts an early dunning letter) and {under}d of UNDER-ageing. "
            "Predicted from the population and the truth-side bucket rule "
            "alone and cross-checked against the drift sweep's re-scoring "
            "(`check_ageing_resolution`). A movement smaller than that is not "
            "readable as days, and a zero is not proof of accurate dating."
        )
    if blind or pairs:
        return head + (
            "The offline book's declared band: a supplier dating every debt "
            f"{abs(blind[-1])} to {abs(blind[0])} days OLDER than the world "
            "did publishes a BIT-IDENTICAL headline on every seed"
            + (f", and a supplier {pairs[0][0]} day out and one {pairs[0][1]} "
               "days out are ONE number" if pairs else "")
            + ". Do not read a movement here as days, and do not read a zero "
            "as accurate dating."
        )
    hi = e.get("saturates_above")
    return head + (
        "The offline book is spread across one billing cycle "
        f"({BILLING_CYCLE_SPREAD_DAYS} days), and the drift sweep measures its "
        "ageing headline moving on every declared drift in both directions -- "
        f"including {AGEING_RESOLUTION_TARGET_DAYS}d, the smallest a bucket "
        "headline can express. R12: this is a RESOLUTION change, not a tuning "
        "-- the reshaped book moves every published ageing figure on this pair "
        "and none of them was chosen."
        # THE TAIL THE 21-DAY GRID COULD NOT REACH (the grid-extent finding). Stated here
        # because the rule this register enforces on itself is that a caveat
        # may never publish a NARROWER blind spot than the instrument has, and
        # until the extent came from the book this sentence claimed the
        # headline moved on every drift full stop.
        + ("" if hi is None else (
            f" It does SATURATE above {hi:+d}d: a company under-ageing by more "
            "than that has carried every invoice in the book below the 30-day "
            "bucket floor, so every such supplier -- out to the last date this "
            "book can be asked about -- publishes ONE figure and a movement "
            "there is not readable as days."))
    )


def measure_detection_interior_change_points(
    *,
    n_customers: int = 300,
    seeds: Sequence[int] = RESOLUTION_SEEDS,
    entry: Optional[Dict[str, object]] = None,
    runner: Optional[Callable[[int, int], Dict[str, object]]] = None,
) -> Dict[str, object]:
    """WHY the detection headline is quantised in its readable interior --
    decomposed into the two things it could be, and measured (2026-08-14
    BLOCKING finding, atom D28).

    Until this measurement the register and the caveat both blamed PLACEMENT:
    "the number of invoices sitting BESIDE the grace line at any one distance
    is small". That is checkable and it is FALSE on this book. What is small is
    not the traffic across the line but the part of that traffic this
    headline's own DENOMINATORS count -- 212 of 900 invoices sit past the grace
    line and are the D10/D11 EXCLUSION (paid late but past grace, which the
    company was RIGHT to chase), so they are in neither `S` (the true failures)
    nor `N` (the never-flaggable negatives) and cannot move the figure however
    many of them cross.

    The decomposition rests on two properties, and BOTH are measured here
    rather than assumed, because each is exactly the kind of premise that fails
    silently:

    * `S`, `N` and the universe are INVARIANT in the drift `k` -- the
      counterfactual moves the COMPANY, never the world (R13). If a drift ever
      moved a truth-side set, every count below would be comparing two
      different populations and the whole reading is void.
    * The published figure moves IFF the flagged set's step touches `S u N`.
      That is the corrected caveat's own claim, and it is checked pair by pair
      against the SHIPPED scorer's gap rather than against a re-derivation of
      it.

      NOT AN INDEPENDENCE CLAIM, and saying so is the point (R15's first
      pattern is exactly this overclaim). The gap and the sets come out of ONE
      `score_triad` call, and the gap is computed BY that scorer from these
      same sets -- so the two sides share a source. What keeps the check from
      being a tautology is that the implication is not an identity: the gap is
      `mean(missed_failure_rate, false_flag_rate)`, and a step touching `S u N`
      could leave it unmoved by CANCELLING between the two rates. It is that
      cancellation this pair-by-pair sweep would catch, and nothing stronger.
      An independent re-derivation of the gap would be a different control and
      this module does not have one.

    Returns `{"by_seed", "interior_pairs", "counted_change_points",
    "excluded_change_points", "silent_set_moves", "seeds"}`, where the three
    band keys are `(min, max)` across seeds -- the register's claims are
    structural, so a band is only worth declaring across all of them.
    """
    e = DIMENSION_DRIFT_RESOLUTION["detection"] if entry is None else entry
    lo, hi = e.get("saturates_below"), e.get("saturates_above")
    if runner is None:
        def runner(seed: int, k: int) -> Dict[str, object]:
            # THE SAME CACHE the drift sweep fills, for the same reason: this
            # control and `measure_dimension_drift_resolution` sweep one grid
            # over one population, and scoring it twice per process would make
            # a slow control slower without moving a number.
            key = (n_customers, seed, k)
            if key not in _RESOLUTION_SCORES:
                recs, cons, _ledger, as_of = _resolution_population(
                    n_customers, seed)
                _RESOLUTION_SCORES[key] = score_triad(
                    recs, cons, as_of, organ_terms_drift_days=k)
            return _RESOLUTION_SCORES[key]

    by_seed: Dict[int, Dict[str, object]] = {}
    for s in seeds:
        # THE GRID OFF THE BOOK, never off the runner (the rule
        # `measure_dimension_drift_resolution` states): a test may inject a
        # runner, and the swept extent must not become whatever that runner
        # felt like answering.
        recs, _cons, _ledger, as_of = _resolution_population(n_customers, s)
        interior = [k for k in dense_drift_grid(recs, as_of)
                    if (lo is None or k > lo) and (hi is None or k < hi)]
        flagged: Dict[int, set] = {}
        gaps: Dict[int, object] = {}
        truth = negatives = universe = None
        drifting_sets: List[int] = []
        for k in interior:
            row = runner(s, k)
            sets_k = row["sets"]
            flagged[k] = set(sets_k["flagged"])
            gaps[k] = row["detection"].gap
            triple = (set(sets_k["truth"]), set(sets_k["never_flaggable"]),
                      set(sets_k["universe"]))
            if truth is None:
                truth, negatives, universe = triple
            elif triple != (truth, negatives, universe):
                drifting_sets.append(k)
        counted = (truth | negatives) if truth is not None else set()
        excluded = (universe - counted) if universe is not None else set()
        pairs = [(a, b) for a, b in zip(interior, interior[1:]) if b == a + 1]
        counted_cp: List[int] = []
        excluded_cp: List[int] = []
        silent: List[int] = []
        disagreements: List[tuple] = []
        for a, b in pairs:
            delta = flagged[a] ^ flagged[b]
            touches_counted = bool(delta & counted)
            if touches_counted:
                counted_cp.append(a)
            if delta & excluded:
                excluded_cp.append(a)
            if delta and not touches_counted:
                silent.append(a)
            if touches_counted != (gaps[a] != gaps[b]):
                disagreements.append((a, b))
        by_seed[s] = {
            "interior": tuple(interior),
            "interior_pairs": len(pairs),
            "counted_change_points": tuple(counted_cp),
            "excluded_change_points": tuple(excluded_cp),
            "silent_set_moves": tuple(silent),
            "predicate_disagreements": tuple(disagreements),
            "sets_drifted_at": tuple(drifting_sets),
            "n_counted": len(counted),
            "n_truth": len(truth or ()),
            "n_negatives": len(negatives or ()),
            "n_excluded": len(excluded),
            "n_universe": len(universe or ()),
        }

    def _band(key: str) -> tuple:
        got = [len(by_seed[s][key]) for s in seeds]
        return (min(got), max(got)) if got else ()

    pairs_seen = {by_seed[s]["interior_pairs"] for s in seeds}
    return {
        "by_seed": by_seed,
        "seeds": tuple(seeds),
        # ONE number where every seed's book spans the same interior, and the
        # SET of them otherwise -- a differing extent is not something to
        # average into a single declaration.
        "interior_pairs": (pairs_seen.pop() if len(pairs_seen) == 1
                           else tuple(sorted(pairs_seen))),
        "counted_change_points": _band("counted_change_points"),
        "excluded_change_points": _band("excluded_change_points"),
        "silent_set_moves": _band("silent_set_moves"),
    }


def check_detection_interior_change_points(
    measurement: Dict[str, object],
    entry: Optional[Dict[str, object]] = None,
) -> List[str]:
    """Put the interior-quantisation DECLARATION on trial and return the
    VIOLATIONS (atom D28, the 2026-08-14 BLOCKING finding).

    This exists because the sentence it replaces could not fail. "The number of
    invoices sitting beside the grace line at any one distance is small" was
    asserted once, published on every surface the detection figure feeds, and
    re-read by nothing -- so when it became false nothing said so. The rule
    here is the D19/D20/D22/D23/D25 one: the caveat states numbers, the numbers
    live in the register, and the register is re-derived from the book each
    run.

    NOTE WHAT THIS DOES NOT ASSERT. It does not require the excluded band to
    keep out-crossing the counted populations. That inequality is the CURRENT
    reading, not a contract -- the whole point of the residual is a reshape
    that makes `S u N` dense across the interior, and a control forbidding the
    fix it exists to motivate would be worse than none. What it requires is
    that the DECLARATION match the BOOK: land that reshape and this fires by
    name, demanding the register and the sentence be re-derived rather than
    letting a stale one ride.
    """
    e = DIMENSION_DRIFT_RESOLUTION["detection"] if entry is None else entry
    out: List[str] = []
    by_seed = measurement.get("by_seed") or {}
    if not by_seed:
        return ["detection interior change points: measured over NO seeds -- "
                "an empty sweep is how a resolution claim fail-opens, not a "
                "clean sheet"]
    for s, row in sorted(by_seed.items()):
        if not row["interior_pairs"]:
            out.append(
                f"seed {s}: the readable interior between the declared "
                "saturation edges holds NO adjacent pair of counterfactual "
                "companies -- there is no interior to be quantised, so the "
                "caveat's whole middle clause is vacuous")
            continue
        if row["sets_drifted_at"]:
            out.append(
                f"seed {s}: the truth-side sets MOVED under the company drift "
                f"at {row['sets_drifted_at']!r} -- the counterfactual is "
                "supposed to move the COMPANY and never the world (R13), and "
                "every count here compares two populations that are no longer "
                "the same one")
        if row["predicate_disagreements"]:
            out.append(
                f"seed {s}: the published figure and the counted-set step "
                "DISAGREE at "
                f"{row['predicate_disagreements'][:5]!r} "
                f"({len(row['predicate_disagreements'])} pairs) -- the caveat "
                "tells a reader the number moves exactly where the step "
                "touches `S u N`, and on these pairs it does not")
        for key, label in (("n_truth", "S, the true failures"),
                           ("n_negatives", "N, the never-flaggable negatives")):
            if not row[key]:
                out.append(
                    f"seed {s}: `{label}` is EMPTY, so this headline has no "
                    "population to be right or wrong about and its resolution "
                    "cannot be read at all")
    declared_pairs = e.get("interior_pairs")
    if declared_pairs is not None and declared_pairs != measurement["interior_pairs"]:
        out.append(
            f"the register declares an interior of {declared_pairs!r} adjacent "
            f"pairs and this book measures {measurement['interior_pairs']!r} "
            "-- the extent moved under a declaration nobody re-derived")
    for field, label in (
        ("interior_counted_change_points",
         "pairs where the COUNTED populations (`S u N`) change"),
        ("interior_excluded_change_points",
         "pairs where the EXCLUDED band changes"),
        ("interior_silent_set_moves",
         "pairs where the flagged set moves and the figure does not"),
    ):
        got = tuple(measurement[field[len("interior_"):]])
        declared = e.get(field)
        # R15's second killer pattern, closed on 2026-08-15: this loop used to
        # `continue` on a missing declaration, so an entry that simply OMITTED a
        # band read exactly like one whose band held. The caveat publishes these
        # numbers as measured fact; a band nobody declared is a sentence with
        # nothing behind it, not a clean sheet.
        if declared is None:
            out.append(
                f"the register declares NO band for {label} and this book "
                f"measures {got!r} -- an absent declaration is not a clean "
                "sheet (R15: a control that passes on the missing value cannot "
                "fail), and the caveat publishes this band as measured fact "
                f"(atom {e.get('interior_quantisation_atom')})")
            continue
        # EXACTNESS, not containment. Until 2026-08-15 this was
        # `declared[0] <= got[0] and got[1] <= declared[1]`, which is silent on
        # the one move its own violation string names: declaring all three bands
        # `(0, 86)` returned NO violation while the caveat published the widened
        # band as its own cause, destroying the "61-63 ... and at ONLY 32-38"
        # contrast the sentence exists to draw. The declaration is the book's
        # measurement, so anything but equality is a band nobody re-derived --
        # and a WIDER one is the direction that hides the defect.
        if tuple(declared) != got:
            wider = (tuple(declared)[0] <= got[0] and got[1] <= tuple(declared)[1])
            out.append(
                f"the register declares {label} at {tuple(declared)!r} across "
                f"seeds and this book measures {got!r} -- "
                + ("the declaration is WIDER than the book, which is the "
                   "direction that publishes a weaker claim as if it were "
                   "measured: " if wider else "")
                + "re-derive the band and the sentence that publishes it (atom "
                f"{e.get('interior_quantisation_atom')}), never widen the band "
                "to fit")
    return out


def detection_resolution_caveat() -> str:
    """The resolution limit that travels WITH the detection number (atom D28).

    Interpolated from `DIMENSION_DRIFT_RESOLUTION` on every call rather than
    typed into a sentence once -- the D19/D20/D22/D23/D25 rule: a caveat nobody
    re-derives decays into a claim, and this one exists precisely because a
    declaration that could only be checked where it had already answered had
    decayed into one.

    HALF THAT RESIDUAL IS DISCHARGED (atom D26, 2026-08-19). This docstring
    used to say flatly that "no population-side predictor of those edges has
    been built". The LOWER edge needs no population at all -- it is
    `predict_detection_saturates_below`, `-(grace + 1)`, differentially proven
    over grace in {2, 5, 10} at both reading dates. The UPPER edge still has
    none, and the obvious book-side candidate over-predicts by 6-13 days on
    3/3 seeds, so it carries a SCOPE rather than a reason. What remains D28's
    residual is the upper edge; the lower one is now arithmetic.

    Unlike `ageing_resolution_caveat` this takes no per-book prediction of the
    interior. What it now states, because D26 measured it, is that the +1d
    blindness is a property of WHEN the reading is taken and not of where the
    book sits: `measure_detection_resolution` re-derives both readings per run.
    """
    e = DIMENSION_DRIFT_RESOLUTION["detection"]
    lo, hi = e.get("saturates_below"), e.get("saturates_above")
    runs = tuple(e.get("collapsed_runs") or ())
    head = (
        "RESOLUTION IS WHICH CASES THIS HEADLINE COUNTS (atoms D28 and D31, "
        "measured 2026-08-13, cause corrected 2026-08-14 on a grid whose "
        "density AND EXTENT are derived from the book and not from this "
        "register, seeds "
        + "/".join(str(s) for s in RESOLUTION_SEEDS)
        + "). This headline is SET MEMBERSHIP over TWO COUNTED POPULATIONS -- "
        "`S`, the true failures, and `N`, the never-flaggable negatives. A "
        "company's terms error moves it only where that error carries an "
        "invoice across the grace line AND that invoice is in `S` or `N`: "
        "crossing the line is NECESSARY, NOT SUFFICIENT. DO NOT RUN THAT "
        "BACKWARDS -- an unmoved number does NOT mean nothing crossed. "
    )
    if lo is None and hi is None and not runs:
        return head + (
            "On the offline scenario every counterfactual company across the "
            "whole range the book can be asked about -- from the earliest date "
            "the organ is dated to `as_of` -- publishes a distinct figure, in "
            "both directions."
        )
    interior = list(_interior_collapsed_runs(e))
    tail_lo = next((r for r in runs if lo is not None and max(r) == lo), ())
    body = (
        f"Offline scenario: the reading SATURATES below {lo:+d}d and above "
        f"{hi:+d}d -- every supplier whose terms are more wrong than that "
        "publishes ONE figure, so a supplier a week short on its terms (the "
        "direction that flags a paying customer as in arrears and posts the "
        "dunning letter) is indistinguishable here from one "
        f"{abs(min(tail_lo)) if tail_lo else abs(lo)} days short. "
        "THE TWO EDGES ARE TWO KINDS OF OBJECT and only one may be relied on "
        "(atom D26, 2026-08-19). BELOW is ARITHMETIC over the grace window -- "
        f"{e.get('saturates_below_closed_form')} -- so it holds in any book, "
        "differentially proven over grace in {2,5,10}. ABOVE is a DRAW: it is "
        "this book's luckiest case and NOT the book running out (at the edge "
        "the oldest true failure is still inside its line), so it is scoped to "
        + ("/".join(str(s) for s in (e.get("saturates_above_scope") or {})
                    .get("seeds", ()))
           or "an unscoped measurement")
        + " and must not be quoted over another population. "
        f"In between it is quantised, not continuous: {len(interior)} further "
        "groups of companies publish one number each "
        + ", ".join("{" + ",".join(f"{k:+d}" for k in r) + "}"
                    for r in interior)
        + ". "
        + _detection_interior_cause_sentence(e)
        + _detection_reading_date_sentence(e)
        + " Do not read a movement in this number as days of company error, "
        "and do not read a zero as accurate flagging. Residual owned by "
        f"{e.get('saturation_atom')}."
    )
    return head + body


def _detection_reading_date_sentence(e: Dict[str, object]) -> str:
    """WHAT THE BLINDNESS IS A PROPERTY OF, stamped on the published figure
    (atom D26, 2026-08-19).

    The band this caveat quotes belongs to the SHIPPED reading date, and until
    D26 nothing said so -- a reader was left to take +2..+8 for a property of
    the instrument. It is a property of when the reading is asked for: the same
    book read at `last_due + grace` resolves +1..+2. Interpolated from the
    entry so moving the register moves the sentence, and ABSENT rather than
    guessed where the entry has not declared it (R15's third shape: an
    unmeasured reshape is not published as a small one)."""
    own = e.get("own_smallest_visible_over_drift_band")
    ship = e.get("shipped_smallest_visible_over_drift_band")
    closed = e.get("own_reading_buffer_days_closed_form")
    scope = (e.get("own_reading_scope") or {}).get("seeds") or ()
    if not (own and ship and closed):
        return (
            " WHICH READING DATE this band belongs to is NOT DECLARED on this "
            "entry, so it is not stated -- do not read it as a property of the "
            "instrument (atom D26)."
        )
    return (
        f" AND THE BAND IS THE READING DATE'S, NOT THE INSTRUMENT'S (atom "
        f"{e.get('reshape_atom')}): the smallest company terms error this "
        f"headline resolves is +{ship[0]}..+{ship[1]}d at the SHIPPED `as_of` "
        f"and +{own[0]}..+{own[1]}d on the same books read at "
        f"`last_due + {closed}` -- the earliest date every invoice has reached "
        "its own grace line -- with every as_of-invariant figure "
        f"bit-identical across {len(scope)} seeds. The published number is "
        "read at the SHIPPED date, so the wider band is the one that applies "
        "to it."
    )


def _detection_interior_cause_sentence(e: Dict[str, object]) -> str:
    """WHY the interior is quantised, as a NUMBER re-derived per book rather
    than a cause asserted once (2026-08-14 BLOCKING finding, atom D28).

    The clause this replaces blamed the book's placement -- "few invoices sit
    beside the grace line at any one distance" -- and shipped inside
    `components["drift_resolution_caveat"]`, which the ledger writer, the live
    wiring and the dashboard all read. It was measurably false, and it was
    false in the direction that flatters the instrument: it told a reader the
    limit was the world's thinness rather than the headline's own exclusion.

    Bands come from `DIMENSION_DRIFT_RESOLUTION["detection"]` and are put on
    trial every run by `check_detection_interior_change_points`. An entry that
    has not declared them says so -- an absent measurement is never published
    as a small one (R15's third shape).
    """
    pairs = e.get("interior_pairs")
    counted = e.get("interior_counted_change_points")
    excluded = e.get("interior_excluded_change_points")
    silent = e.get("interior_silent_set_moves")
    if not (pairs and counted and excluded and silent):
        return (
            "WHY it is quantised in here is NOT MEASURED on this entry, so it "
            "is not stated -- the placement explanation this sentence used to "
            "carry was checked in 2026-08-14 and was false, and an unmeasured "
            "cause is not a smaller claim than a wrong one (atom "
            f"{e.get('interior_quantisation_atom')})."
        )

    def _band(b) -> str:
        b = tuple(b)
        return f"{b[0]}" if b[0] == b[1] else f"{b[0]}-{b[1]}"

    return (
        "AND THE CAUSE IS THIS HEADLINE'S DENOMINATORS, NOT THE BOOK'S "
        f"PLACEMENT (measured 2026-08-14): of the {pairs} adjacent pairs of "
        f"companies in here, the flagged set steps at {_band(excluded)} on the "
        "EXCLUDED band -- invoices paid late but past grace, which the company "
        "was RIGHT to chase, counted in neither `S` nor `N` by the D10/D11 "
        f"rule -- and at only {_band(counted)} on the two populations this "
        f"figure counts. At {_band(silent)} pairs the company's flagged set "
        "moves and this number does not. The book is NOT thin beside the grace "
        "line; what is thin is the part of that traffic this headline can see, "
        "so a reshape that merely puts more invoices beside the line would not "
        "move the resolution at all (atom "
        f"{e.get('interior_quantisation_atom')})."
    )


def _belief_permutation_note(bel: GapResult) -> str:
    """The published caveat, with its numbers INTERPOLATED FROM THE MEASUREMENT
    rather than typed into a sentence once and left to rot (the D11/D16
    precedent -- a hand-typed witness is a claim about a run that has already
    ended).
    """
    c = bel.components
    rate, n, wrong = (c.get("per_case_disagreement_rate"),
                      c.get("n_cases"), c.get("n_cases_misassigned"))
    if rate is None:
        return (
            "PERMUTATION-INVARIANT and the per-case witness is UNAVAILABLE on "
            "this call, so how much per-case error this number hides is "
            "UNKNOWN -- never read as none. Read the `belief` dimension "
            "instead, which scores per-case assignment directly (atom D19)."
        )
    return (
        "PERMUTATION-INVARIANT BY DESIGN: this compares POPULATION "
        "DISTRIBUTIONS, so permuting which account holds which severity belief "
        f"moves it by exactly zero. Beside it, the direction it cannot see: "
        f"{wrong} of {n} cases carry the wrong severity label per-case "
        f"(disagreement {rate:.4f}). Where the company's errors run ONE WAY, "
        "as they do here (it under-calls severity), TV happens to EQUAL that "
        "per-case rate -- a coincidence of the error direction, not the "
        "quantity being measured, and the coincidence that let this number be "
        "read as a per-case error rate until 2026-08-10. It is no longer the "
        "belief HEADLINE (atom D19): the `belief` dimension scores per-case "
        "assignment in both directions and this one answers the narrower "
        "question it was always answering -- does the company have the right "
        "MIX."
    )


def permute_belief_labels(labels: List[str], seed: int = 1) -> List[str]:
    """The probe the control rests on: a DERANGEMENT-flavoured shuffle of the
    company's per-case labels.

    It preserves the label MULTISET exactly -- so every population aggregate
    built from it is byte-identical -- while moving which case holds which
    label. That is precisely the difference an aggregate-only dimension cannot
    see, and a per-case one must.

    A plain shuffle is used rather than a strict derangement because a strict
    derangement over a heavily-skewed label multiset (this book is ~74%
    `normal`) is not achievable case-by-case anyway; what the control needs is
    that per-case agreement genuinely FALLS, which the vacuity guard asserts
    rather than assumes.
    """
    out = list(labels)
    random.Random(seed).shuffle(out)
    return out


def measure_permutation_sensitivity(
    result: Dict[str, object],
    contract: Optional[Dict[str, Dict[str, object]]] = None,
    seed: int = 1,
) -> Dict[str, Dict[str, object]]:
    """MEASURE the AGGREGATE_SCORING_CONTRACT rather than trust it: for every
    declared dimension, actually permute the company's per-case labels, re-score
    through THAT DIMENSION'S OWN SCORER, and report whether the gap moved.

    Returns {dimension: {"declared_aggregate_only", "gap_before", "gap_after",
    "gap_moved", "agreement_before", "agreement_after", "probe_bit"}}.

    `probe_bit` is the VACUITY guard: the permutation must actually have changed
    per-case assignment for this dimension (agreement fell). A probe that moved
    nothing proves nothing in EITHER direction -- it would hand a silent pass to
    an aggregate-only claim and a silent failure to a per-case one.
    """
    contract = AGGREGATE_SCORING_CONTRACT if contract is None else contract
    labels = result.get("labels") or {}
    out: Dict[str, Dict[str, object]] = {}

    for dim, decl in contract.items():
        true_l = labels.get(f"{dim}_truth")
        bel_l = labels.get(f"{dim}_belief")
        if true_l is None or bel_l is None:
            raise ValueError(
                f"AGGREGATE_SCORING_CONTRACT declares '{dim}' but score_triad "
                f"published no per-case labels for it -- the control cannot be "
                f"run on a declaration it cannot reach"
            )
        permuted = permute_belief_labels(list(bel_l), seed=seed)
        agree_before = sum(1 for a, b in zip(true_l, bel_l) if a == b)
        agree_after = sum(1 for a, b in zip(true_l, permuted) if a == b)
        n = len(true_l) or 1

        before = _rescore_dimension(dim, list(true_l), list(bel_l), result)
        after = _rescore_dimension(dim, list(true_l), permuted, result)

        out[dim] = {
            "declared_aggregate_only": bool(decl["is_aggregate_only"]),
            "gap_before": before,
            "gap_after": after,
            "gap_moved": (before is not None and after is not None
                          and abs(before - after) > 1e-12),
            "agreement_before": round(agree_before / n, 6),
            "agreement_after": round(agree_after / n, 6),
            "probe_bit": agree_after < agree_before,
        }
    return out


def _rescore_dimension(dim: str, true_l: List[str], bel_l: List[str],
                       result: Dict[str, object]) -> Optional[float]:
    """Re-score ONE dimension from per-case labels through its own scorer.

    Detection is scored on SET MEMBERSHIP, not label sequences, so its labels
    are the per-case flagged/true booleans rendered as labels and rebuilt into
    sets here -- the same scorer the headline uses, never a second copy of the
    formula (R15 independence).
    """
    if dim == "belief":
        return belief_measures(true_l, bel_l, order=_SEVERITY_ORDER).gap
    if dim == "belief_population_mix":
        return belief_gap(_severity_distribution(true_l),
                          _severity_distribution(bel_l)).gap
    if dim == "ageing":
        # THE D16 EXCLUSION MASK IS CARRIED, not dropped. Re-scoring without it
        # would make `gap_before` a number the instrument never published, so
        # "the gap moved" would be measuring the mask's removal as well as the
        # permutation. The mask is derived from TRUTH and stays aligned to the
        # case order under a belief-side permutation.
        ai = result.get("ageing_inputs") or {}
        return ageing_gap(true_l, bel_l, excluded=ai.get("excluded"),
                          exclusion_reason=AGEING_EXCLUSION_REASON.format(
                              grace=DEFAULT_RECONCILIATION_GRACE_DAYS)).gap
    if dim == "detection":
        keys = (result.get("labels") or {}).get("detection_keys") or []
        truth_set = {k for k, lab in zip(keys, true_l) if lab == "positive"}
        flagged_set = {k for k, lab in zip(keys, bel_l) if lab == "positive"}
        universe = set(keys)
        negatives = (result.get("labels") or {}).get("detection_negatives")
        if not truth_set or not negatives:
            return None
        return detection_measures(
            truth_set, flagged_set, universe=universe,
            negative_set=set(negatives),
            exclusion_reason="permutation probe: the headline's own band",
        ).gap
    raise ValueError(f"no rescorer for declared dimension '{dim}'")


def measure(n_customers: int = 4000, seed: Optional[int] = None,
            organ_reconciliation_drift_days: int = 0,
            organ_terms_drift_days: int = 0) -> Dict[str, object]:
    """Build the OFFLINE scenario and score all three gap dimensions. Returns a
    dict of {"detection": GapResult, "belief": GapResult, "ageing": GapResult,
    "stats": {...}, "notes": {...}}.

    This is the offline harness entry point (a frozen synthetic population). The
    scoring body it delegates to (`score_triad`) is the SAME code the LIVE
    per-run wiring (`background.live_payment_triad`) calls over a real
    run_phase2b population -- so the live and offline gap are one measurement,
    not two (the reason the live path reuses this module rather than a bespoke
    metric: R15 independence / no second scorer)."""
    records, consumer, ledger_book, as_of = build_scenario(n_customers, seed=seed)
    result = score_triad(
        records, consumer, as_of,
        organ_reconciliation_drift_days=organ_reconciliation_drift_days,
        organ_terms_drift_days=organ_terms_drift_days,
    )
    # THE ONE ENTRY POINT THAT CAN ANSWER IT (atom D27, exit criterion 4).
    # `score_triad` above stamped the refusal because it holds no builder; this
    # function has one, so it builds the never-forgets company on THIS book and
    # replaces the refusal with the subtraction. A caller of `score_triad` still
    # gets the refusal, which is the point (the live triad stamps its own, FRAME s31).
    nf = never_forgets_drift_days(records, as_of,
                                  window_days=consumer.dd_failure_window_days)
    if nf is not None:
        _nf_records, _nf_consumer, _nf_book, _nf_as_of = build_scenario(
            n_customers, seed=seed, organ_failure_window_drift_days=nf)
        reference = score_triad(
            _nf_records, _nf_consumer, _nf_as_of,
            organ_reconciliation_drift_days=organ_reconciliation_drift_days,
            organ_terms_drift_days=organ_terms_drift_days,
        )
        for dim in BELIEF_FLOOR_DIMENSIONS:
            here, there = result[dim].gap, reference[dim].gap
            if _is_undefined_reading(here) or _is_undefined_reading(there):
                continue
            result[dim].components["recency_contribution"] = here - there
            result[dim].components["recency_contribution_basis"] = (
                f"this figure minus the NEVER-FORGETS company's on the same "
                f"book, reached by organ_failure_window_drift_days={nf} "
                "(derived from the book's oldest observed failure, never from "
                "the origin literal). 0.0 means the scored company already "
                "never forgets and the figure cannot tell it from a supplier "
                "that keeps a recovered customer in collections for ever "
                "(atom D27)."
            )
            result[dim].components["never_forgets_drift_days"] = nf
    return result


def organ_query_dates(
    periods: List[PeriodRecord], as_of: date,
) -> List[date]:
    """The candidate DATES the company's reconciliation organ is asked at, for
    one account (atom D23, the reshape, 2026-08-10).

    A DAILY grid from the account's earliest INVOICE ISSUE DATE to `as_of`
    inclusive. Two properties, and both are the atom:

      * RESOLUTION 1 DAY. The reading is a first-knowledge DATE, so its
        precision is the grid's spacing. The grid this replaced held ONE date
        per period, at the harness's own `due + grace` -- so a company that
        detected a shortfall one day later than the shipped organ missed its
        period's only candidate and was next dated at the NEXT period's,
        publishing a 1-day degradation as +21.0 days.

      * RANGE BOUNDED BY THE COMPANY'S OWN FLOOR, NOT THE HARNESS'S. The grid
        starts at the ISSUE date because a supplier cannot know a bill went
        unpaid before it has issued the bill: `expected_collection_misses`
        reads `age_open_items`, which holds nothing for an unissued invoice, so
        no organ can be dated earlier however fast it reconciles. The old grid
        started at `due + grace` -- the harness's own parameter -- which is why
        every faster company published that parameter back.

    The residual this leaves is declared, measured and owned in
    `ORGAN_QUERY_GRID`: two detectors that both fire on the issue date are one
    reading, because the instrument stops where the company's knowledge does.
    Read a first-knowledge landing on the invoice's own issue date as "at or
    before" -- `n_recon_dated_at_issue_floor` counts them beside the number.

    COST, MEASURED RATHER THAN WAVED AT (2026-08-10). One organ query per day
    per account, against one per period before, so the multiplier is the period
    spacing: 86 dates against 3 on the offline scenario (`measure` at n=4000:
    3.7s), and ~3,470 against 114 on a live 24-account x 114-month run
    (`LivePaymentTriad.measure()`: 1.6s -> 40.6s, ~27x). That is ~40s on a
    5-9 minute sim run, and it buys the actual resolution of the only dimension
    whose whole subject is HOW LATE. It is NOT free, and the number is written
    here so the next person weighing a shorter grid is weighing it against a
    measurement. An early break out of the sweep was tried and reverted -- see
    `score_triad`; it looked exact and moved six tests."""
    if not periods:
        return []
    start = min(r.issue_date for r in periods)
    if start > as_of:
        return []
    return [start + timedelta(days=i) for i in range((as_of - start).days + 1)]


# ---------------------------------------------------------------------------
# THE POPULATION-SIDE PREDICTOR OF THE RECONCILIATION EXIT THRESHOLDS
# (atom D28; derivation and evidence `docs/design/D28_DETECTION_EXIT_THRESHOLD_
# PREDICTOR.md`, built 2026-08-18 to close
# `WORKER_FINDING_THE_SATURATION_EDGE_IS_A_PROPERTY_OF_THE_DRAW_SIZE`).
#
# WHAT IT IS FOR. `ORGAN_QUERY_GRID["flagged_via_reconciliation"]` declares
# where the published detection gap stops resolving the company, and until this
# tick the ONLY way to know those edges was to re-score the book at 109 drifts
# (~100s). The consequence was not the cost: it was that the declaration could
# only ever be checked on the book it was authored on, and
# `measure_organ_query_grid_saturation` defaults to `n_customers=300` -- the
# draw size the declaration was authored at. The register was being asked
# exactly where it had already answered, which is this atom's own founding
# observation recurring on the POPULATION-SIZE axis.
#
# The predictor is arithmetic over ONE book, so the same question can be asked
# of a book nobody swept -- which is how the upper edge was found to be a
# property of the DRAW SIZE (70..87 across 25 books, absent at n=2400) while the
# published component carried it as a book-independent literal.
#
# INDEPENDENCE (R15). Nothing below calls `score_triad`, and nothing below is a
# copy of `expected_collection_misses`: the cover date comes from the LEDGER's
# own allocation and the DD disjunct from the consumer's own snapshot. The
# control that keeps them honest is `test_the_predictor_reproduces_the_
# published_curve_with_no_scorer_call`, which puts the whole predicted curve on
# trial against the shipped scorer point for point.
# ---------------------------------------------------------------------------

_RECON_CREDIT_EVENT_TYPES = (
    LedgerEventType.PAYMENT_CREDIT,
    LedgerEventType.ADJUSTMENT_CREDIT,
    LedgerEventType.WRITE_OFF_CREDIT,
)


def never_flaggable_band(
    records: List[PeriodRecord],
    reconciliation_grace_days: int = DEFAULT_RECONCILIATION_GRACE_DAYS,
) -> set:
    """The FALSE-FLAG denominator: cases a belief can be wrong about at all.

    A payment that eventually succeeded but arrived more than the reconciliation
    grace after its due date really WAS unpaid past grace, so flagging it was
    correct; and a record with no `days_late` truth is UNKNOWN, never assumed
    paid on time. Both are excluded (atom D11 -- getting this wrong inflated the
    measured false-flag rate from 0.0009 to 0.2834).

    ONE CONSTRUCTION, called by both `score_triad` and the population-side
    predictor. It was inline in `score_triad` until 2026-08-18; the predictor
    needs the same band, and a second copy of this rule is precisely the
    sibling-half class that produced the D16 defect (one named quantity
    published as two numbers 3.5x apart)."""
    return {
        (r.customer_id, r.period_index) for r in records
        if r.result == "success" and r.days_late is not None
        and r.days_late <= reconciliation_grace_days
    }


def recon_cover_dates(ledger, as_of: date) -> Dict[str, date]:
    """THE OBSERVABLE COVER DATE per invoice ref: the first date at which the
    account's OWN ledger allocation reports that invoice settled.

    Read off `AccountLedger.allocate(as_of=d)` -- the company's own
    remittance-else-oldest-first rule -- at every date a credit lands, never
    re-implemented here. That matters twice: it is the company's rule rather
    than a harness copy of it (R15 independence), and it is the mechanism the
    failure side of the predictor turns on. On a non-DD account the correlation
    id joins no invoice, so a LATER period's payment allocates oldest-first onto
    the failed invoice (Clayton's Case, atom D8) and closes it before the
    drifted company's detection window ever opens.

    A ref absent from the result was never covered inside the book, which is a
    real state and not a missing measurement -- the caller's `min` then has one
    term rather than defaulting to anything.

    Allocation is recomputed per candidate date rather than accumulated: an
    invoice issued after a payment still enters that payment's oldest-first pool
    once both are inside the `as_of` window, so an incremental replay would not
    be the same function."""
    candidates = sorted({
        e.valid_time for e in ledger.events()
        if e.event_type in _RECON_CREDIT_EVENT_TYPES and e.valid_time <= as_of
    })
    cover: Dict[str, date] = {}
    for d in candidates:
        for oi in ledger.allocate(as_of=d).open_items:
            if oi.is_settled and oi.invoice_ref not in cover:
                cover[oi.invoice_ref] = d
    return cover


def observed_dd_flagged_set(
    records: List[PeriodRecord],
    consumer: PaymentObservationConsumer,
    as_of: date,
    payment_terms_days: int = PAYMENT_TERMS_DAYS,
    reconciliation_grace_days: int = DEFAULT_RECONCILIATION_GRACE_DAYS,
) -> set:
    """The DD/rail channel's flagged cases, read off the consumer's own
    snapshot: an observed failure whose `value_date` joins a period of this
    account and whose bank-feed REPORT date is on or before `as_of` (a report
    landing later is not yet knowledge -- the D11 point-in-time fix).

    MEASURED INVARIANT IN THE RECONCILIATION DRIFT at all 109 drifts on all
    three register seeds, which is why the predictor carries it as a flat
    disjunct and not as a second threshold: a DD-flagged case never exits the
    union, whatever the company's reconciliation detector does.

    This is a SECOND read of the same observable surface `score_triad` reads,
    and two reads of one surface drifting apart is a real failure mode here --
    so it is not left to inspection: `test_the_standalone_dd_read_is_the_
    scorers_own_dd_set` asserts this set equals the `flagged_via_dd_channel`
    the shipped scorer publishes, on the same book."""
    by_customer: Dict[str, List[PeriodRecord]] = {}
    for r in records:
        by_customer.setdefault(r.customer_id, []).append(r)
    flagged: set = set()
    for cid, periods in by_customer.items():
        snapshot = consumer.snapshot(
            periods[0].account_id, as_of=as_of,
            payment_terms_days=payment_terms_days,
            reconciliation_grace_days=reconciliation_grace_days,
        )
        due_to_period = {r.due_date: r.period_index for r in periods}
        for dd_fail in snapshot.recent_dd_failures:
            p = due_to_period.get(dd_fail.value_date)
            if p is None or dd_fail.observed_at.date() > as_of:
                continue
            flagged.add((cid, p))
    return flagged


def predict_recon_exit_thresholds(
    records: List[PeriodRecord],
    consumer: PaymentObservationConsumer,
    as_of: date,
    payment_terms_days: int = PAYMENT_TERMS_DAYS,
    reconciliation_grace_days: int = DEFAULT_RECONCILIATION_GRACE_DAYS,
) -> Dict[Tuple[str, int], int]:
    """`k*` per case: the reconciliation drift at which this case LEAVES the
    company's flagged set. `flagged(c, k)` is `dd(c) or k < k*(c)`.

        k*(c) = min( as_of - due(c),  cover(c) - due(c) - 1 ) - grace + 1

    WHY THAT EXPRESSION. `age_open_items` dates an invoice at
    `issue + payment_terms_days` and `build_scenario` issues every invoice at
    `due - PAYMENT_TERMS_DAYS`, so a company drifted by `k` puts its grace line
    exactly `k` days later than the harness's, and
    `expected_collection_misses` fires at a candidate date `d` iff
    `d >= due + k + grace` AND THE INVOICE IS STILL OPEN AT `d`. The second
    condition is the whole failure side and is what note 1 of this atom missed:
    a case can exit at `k = 16` against a predicted 67 because its cover date is
    the next period's payment, 21 days on (`21 - 1 - 5 + 1 = 16`).

    The negative side is the same formula specialised, not a separate rule: an
    on-time payment that is not cross-allocated has `cover = due + days_late`,
    giving `k* = days_late - grace`.

    Exact on 900/900 reconciliation-channel exits on each of seeds 7/11/23, and
    the predicted curve reproduces the published `gap` and both components at
    every point of the book's grid with no `score_triad` call anywhere
    (`docs/design/D28_DETECTION_EXIT_THRESHOLD_PREDICTOR.md` §2)."""
    by_account: Dict[str, List[PeriodRecord]] = {}
    for r in records:
        by_account.setdefault(r.account_id, []).append(r)
    thresholds: Dict[Tuple[str, int], int] = {}
    for account_id, periods in by_account.items():
        cover = recon_cover_dates(
            consumer.ledger_book.ledger(account_id), as_of)
        for r in periods:
            due = r.issue_date + timedelta(days=payment_terms_days)
            last_open_day = (as_of - due).days
            covered_on = cover.get(r.invoice_ref)
            if covered_on is not None:
                last_open_day = min(last_open_day, (covered_on - due).days - 1)
            thresholds[(r.customer_id, r.period_index)] = (
                last_open_day - reconciliation_grace_days + 1)
    return thresholds


def collapsed_runs_from_thresholds(
    drifts: Sequence[int],
    movable: Iterable[int],
) -> Tuple[Tuple[int, ...], ...]:
    """WHICH COUNTERFACTUAL COMPANIES PUBLISH ONE READING, derived from the exit
    thresholds instead of from re-scoring the book once per drift (atom D28).

    A COLLAPSED RUN is a maximal group of two or more consecutive drifts on the
    grid whose readings are bit-identical. The reading changes between `k` and
    `k+1` iff some scored MOVABLE case exits at `k+1` -- that is the whole
    content of `predict_recon_exit_thresholds` -- so the runs are exactly the
    GAPS in the scored movable `k*` multiset, and the same object that gives the
    two saturation edges gives the interior between them for free.

    `movable` is the `k*` of the scored cases the reconciliation detector can
    still move: a DD-held case is flagged at every drift and so bounds no run,
    an EXCLUDED case is in neither direction's population and moves no
    published figure. Both exclusions are the band predictor's, re-used rather
    than restated (the sibling-half class this module has been bitten by).

    THE ONE DIFFERENCE FROM `_measure_collapse_runs`, stated rather than
    papered over: that function groups by READING VALUE, so two NON-adjacent
    drifts whose gaps collide numerically land in one group. This derivation is
    structural and only ever yields contiguous runs. A numeric collision across
    a real distinction would therefore show up as a run the sweep reads joined
    and this predicts apart -- measured absent on both books checked on
    2026-08-18 (exact match over each book's own full grid), and the honest
    reading of a future disagreement is a coincidence in the sweep, not a miss
    here. The predictor is also SINGLE-BOOK by construction, where the register
    declares the intersection over seeds 7/11/23; a run declared there may
    legitimately read apart on one book, which is the point of publishing the
    scored book's own.
    """
    ks = sorted(int(k) for k in drifts)
    if not ks:
        return ()
    exits = {int(k) for k in movable}
    runs: List[Tuple[int, ...]] = []
    cur: List[int] = [ks[0]]
    for k in ks[1:]:
        if k == cur[-1] + 1 and k not in exits:
            cur.append(k)
        else:
            runs.append(tuple(cur))
            cur = [k]
    runs.append(tuple(cur))
    return tuple(sorted(r for r in runs if len(r) > 1))


def predict_recon_saturation_band(
    records: List[PeriodRecord],
    consumer: PaymentObservationConsumer,
    as_of: date,
    payment_terms_days: int = PAYMENT_TERMS_DAYS,
    reconciliation_grace_days: int = DEFAULT_RECONCILIATION_GRACE_DAYS,
    truth_set: Optional[set] = None,
    never_flaggable: Optional[set] = None,
    dd_flagged_set: Optional[set] = None,
) -> Dict[str, object]:
    """WHERE THE PUBLISHED DETECTION GAP STOPS MOVING **ON THIS BOOK**, derived
    from the book that was actually scored rather than read off a literal.

    The reading changes between drift `k` and `k+1` iff some scored case has
    `k* == k+1`, so the two edges are the ends of the scored `k*` multiset:
    `below = min(k*) - 1` and `above = max(k*)` over cases the reconciliation
    detector can still move (a DD-held case never exits, so it sets no edge).
    Only `truth_set | never_flaggable` counts -- an EXCLUDED case is in neither
    direction's population and moves no published figure.

    THE TWO EDGES ARE DIFFERENT KINDS OF OBJECT, and that is the finding this
    function exists to publish:

      * `below` is a BOUND with a closed form, `-(grace + 1)`. It is attained by
        any invoice paid on its due date (`cover = due` gives `k* = -grace`) and
        every book has hundreds; measured invariant on 25 books.
      * `above` is a DRAW. It is attained by the single luckiest case -- a
        non-DD failure never covered inside the book, sitting at the smallest
        cycle offset -- and whether such a customer exists is a property of HOW
        MANY WERE DRAWN, not of the book's shape. Measured 70..87 across the
        same 25 books with the shape held fixed, and still moving at +88 (i.e.
        no upper saturation at all inside the swept grid) on 3 of 5 seeds at
        n=2400.

    `above` is `None` when no scored case can leave the flagged set -- an edge
    that does not exist, published as absent rather than as a number.

    AND THE INTERIOR BETWEEN THEM (`collapsed_runs`, 2026-08-18). The edges are
    the ENDS of the scored movable `k*` multiset and the collapsed runs are its
    GAPS, so this function already held the interior and published only the two
    ends of it. It is derived over the book's own `book_recon_drift_grid` by
    `collapsed_runs_from_thresholds` and reproduces the shipped sweep's run
    structure EXACTLY on both books measured -- `_publish_one_book`'s all-high
    book and `build_scenario(300, seed=7)` -- at ~1,000x, which is what makes
    the stress-mix axis askable at all.

    Pass the three sets in when the caller already has them (`score_triad`
    does); they are derived from the same public surfaces otherwise. Cost is
    ~2% of one `score_triad` call on the n=4000 book."""
    thresholds = predict_recon_exit_thresholds(
        records, consumer, as_of,
        payment_terms_days=payment_terms_days,
        reconciliation_grace_days=reconciliation_grace_days,
    )
    if truth_set is None:
        truth_set = {(r.customer_id, r.period_index)
                     for r in records if r.result == "failed"}
    if never_flaggable is None:
        never_flaggable = never_flaggable_band(
            records, reconciliation_grace_days)
    if dd_flagged_set is None:
        dd_flagged_set = observed_dd_flagged_set(
            records, consumer, as_of,
            payment_terms_days=payment_terms_days,
            reconciliation_grace_days=reconciliation_grace_days,
        )
    scored = (set(truth_set) | set(never_flaggable)) & set(thresholds)
    movable = [thresholds[c] for c in scored if c not in dd_flagged_set]
    # THE INTERIOR, ON THE BOOK'S OWN GRID (atom D28, 2026-08-18). The two edges
    # are the ends of this multiset and the collapsed runs are its GAPS, so the
    # object that gives one gives the other -- and the sentence stamped beside
    # this band, which sends the reader to "the declared runs", can defer to the
    # scored book's own instead of to a register literal authored on a different
    # population. The grid is `book_recon_drift_grid`'s, the same one
    # `measure_organ_query_grid_saturation` sweeps, so a run here and a run
    # there are the same claim about the same companies.
    grid = book_recon_drift_grid(records, as_of, reconciliation_grace_days)
    runs = collapsed_runs_from_thresholds(grid, movable)
    return {
        "saturates_below": (min(thresholds[c] for c in scored) - 1
                            if scored else None),
        "saturates_above": max(movable) if movable else None,
        "collapsed_runs": runs,
        "n_collapsed_runs": len(runs),
        # The run the BASELINE company sits in -- the one a reader moving the
        # published figure by a day is standing in, and the one the all-high
        # book reads 7 days wide against the register's declared 2.
        "run_at_origin": next((r for r in runs if 0 in r), None),
        "drift_grid": ((grid[0], grid[-1]) if grid else None),
        # The closed form the lower edge is an instance of, stated beside the
        # measurement rather than instead of it: a reader can see that one edge
        # is arithmetic and the other is the draw.
        "below_closed_form": -(reconciliation_grace_days + 1),
        "n_scored": len(scored),
        "n_held_by_dd_channel": len(scored & set(dd_flagged_set)),
        "n_cases": len(thresholds),
        "n_accounts": len({r.account_id for r in records}),
        "source": "predicted_from_this_book",
    }


def score_triad(
    records: List[PeriodRecord],
    consumer: PaymentObservationConsumer,
    as_of: date,
    payment_terms_days: int = PAYMENT_TERMS_DAYS,
    reconciliation_grace_days: int = DEFAULT_RECONCILIATION_GRACE_DAYS,
    organ_reconciliation_drift_days: int = 0,
    organ_terms_drift_days: int = 0,
) -> Dict[str, object]:
    """Score the four gap dimensions (detection / detection_latency / belief /
    ageing) for a coupled-triad population.

    `reconciliation_grace_days` is passed EXPLICITLY to the consumer rather than
    left to its default, because the detection-LATENCY dimension asks the same
    organ for its earliest detection date -- a scorer using one grace window and
    a consumer using another would read a latency that belongs to neither.

    `organ_reconciliation_drift_days` is the DECLARED COUNTERFACTUAL COMPANY the
    `ORGAN_QUERY_GRID_RESOLUTION` control needs (atom D23, Expert Hour #7): it
    shifts the company's OWN reconciliation detector by `k` days -- the organ
    stays silent until an invoice is `grace + k` days overdue -- while leaving
    the harness's candidate-date grid, the world, and every truth-side rule
    untouched. Any movement in a published figure under it is therefore the
    company's detector moving, by construction. It lives here as a declared
    parameter rather than in a test's `monkeypatch` for the D20 reason: a
    counterfactual a reader cannot find in the repo is not part of the design.
    R13: it does not touch the baseline world; it builds a second, explicitly
    labelled COMPANY. Default 0 -- the scored book is never drifted.

    `organ_terms_drift_days` is the SECOND declared counterfactual company (atom
    D25, Expert Hour #8): the supplier holds the wrong PAYMENT TERMS on every
    account, so it dates each invoice's due date `k` days later than the world
    did -- k > 0 means it believes every debt is k days YOUNGER (it under-ages),
    k < 0 that every debt is k days OLDER (it over-ages, the direction that
    sends a dunning letter early). It reaches the organ ONLY: the harness's
    truth side ages from the world's own `PeriodRecord.due_date`, and the
    truth-side bucket rule (`_ageing_bucket`, atom D21) is untouched, so every
    movement under it is the company's dating moving. A real and common
    supplier error -- migrated accounts landing on the default terms -- and the
    drift the `DIMENSION_DRIFT_RESOLUTION` register puts each dimension's
    resolution on trial against. Default 0 -- the scored book is never drifted.

    `records` are the harness-held TRUTH (`PeriodRecord`, one per customer x
    period); `consumer` is the company's BELIEF surface, already fed EXCLUSIVELY
    through `emit_wall_responses` (never a PeriodRecord). This function is the
    ONLY place holding both side by side -- harness code, outside the wall by
    design. Callable over EITHER the frozen offline scenario (`measure`) or a
    live run_phase2b population (`background.live_payment_triad`) -- identical
    scoring, so the live per-run gap and the offline gap are the same metric."""
    by_customer: Dict[str, List[PeriodRecord]] = {}
    for r in records:
        by_customer.setdefault(r.customer_id, []).append(r)

    # ------------------------------------------------------------------
    # (1) DD-failure detection
    # ------------------------------------------------------------------
    truth_set = {(r.customer_id, r.period_index) for r in records if r.result == "failed"}
    # THE NEVER-FLAGGABLE BAND, BUILT ONCE AND USED BY BOTH DIMENSIONS (atom
    # D16). It is constructed here, above the loop, rather than beside the
    # `detection_measures` call, for a reason that is the whole of D16: this set
    # defines which cases a belief can be WRONG about, and until 2026-08-09 only
    # the detection dimension had it. The ageing dimension re-derived nothing and
    # applied no band at all, so the two published one named quantity as two
    # numbers 3.5x apart. A SECOND construction of the same rule would have been
    # the sibling-half class again (two copies drifting apart is how this defect
    # was born); there is one set, and both dimensions read it.
    #
    # An invoice paid 20 days late genuinely WAS unpaid past its grace date, so
    # the company treating it as owing was CORRECT -- scoring it against the
    # company would punish it for being right, and on this population that error
    # inflated the measured false-flag rate from 0.0009 to 0.2834 in D11's first
    # draft. A belief is wrong only about a case that was NEVER legitimately
    # chaseable: the cash arrived on or within grace. Everything else --
    # late-past-grace successes, unresolved disputes, and any record whose
    # `days_late` truth is UNKNOWN (never assumed paid on time) -- is EXCLUDED,
    # counted, and the reason travels in the components (D10's rule: published,
    # not silent).
    #
    # LIFTED TO `never_flaggable_band` 2026-08-18: the population-side predictor
    # needs this same band to say which cases can move a published figure, and
    # writing it out a second time there would have been this comment's own
    # sibling-half class one function over.
    never_flaggable = never_flaggable_band(records, reconciliation_grace_days)
    flagged_set: set = set()
    # Two INDEPENDENT detection paths, kept apart so their witnesses stay clean
    # (director ruling 2026-07-25 §2, R15 both-ways):
    #   * DD-CHANNEL: an observed Bacs/rail FAILURE event (`recent_dd_failures`).
    #     A non-DD case appearing here would be a LEAK across the wall (the
    #     adapter emits nothing for a missed push payment) -- witness must stay 0.
    #   * RECONCILIATION: expected-collection reconciliation (own bills vs own
    #     cash) legitimately detects a missed push payment WITHOUT any rail event
    #     -- a non-DD case appearing here is the CARVE-OUT WORKING, witness > 0.
    flagged_via_dd_channel: set = set()
    flagged_via_reconciliation: set = set()

    # ------------------------------------------------------------------
    # (2) Belief severity + (3) ageing -- both need one snapshot per account
    # ------------------------------------------------------------------
    true_severity_labels: List[str] = []
    belief_severity_labels: List[str] = []
    true_ageing_labels: List[str] = []
    belief_ageing_labels: List[str] = []
    # D16: the ageing dimension's own view of the never-flaggable band, parallel
    # to the two label lists, plus the case keys so the two dimensions'
    # NUMERATORS (not just their denominators) can be compared case by case by
    # the shared-quantity control without either being re-derived.
    ageing_excluded: List[bool] = []
    ageing_case_keys: List[Tuple[str, int]] = []

    n_true_dd_failures = 0
    n_true_non_dd_failures = 0
    n_flagged_non_dd_via_dd_channel = 0   # the LEAK witness: must stay 0
    n_flagged_non_dd_via_reconciliation = 0  # the carve-out witness: expected > 0
    # Days-overdue AT `as_of` of each reconciliation detection (ruling §1's
    # registered residual). NOT a detection latency -- see the stats key's own
    # comment; the real latency is the `detection_latency` dimension below.
    recon_days_overdue_at_as_of: List[int] = []
    # DETECTION-LATENCY inputs (atom D10), per truly-failed (customer, period):
    # days from due date to each CHANNEL's own first knowledge of the shortfall.
    dd_lag_days: Dict[Tuple[str, int], int] = {}
    recon_lag_days: Dict[Tuple[str, int], int] = {}
    n_recon_detected_undated = 0
    n_dd_observed_after_as_of = 0
    # Atom D23: cases dated at the invoice's own ISSUE date -- the grid's floor
    # AND the company's, so "at or before", never exact.
    n_recon_dated_at_issue_floor = 0
    # JOIN WITNESSES (R15 fail-silent, 2026-08-08 HARDEN). Every belief-side
    # observation below is joined back to a truth case by a KEY (`value_date` ->
    # due date, `invoice_ref`/`reference` -> the harness's own invoice_ref). A
    # `.get()` miss silently DROPS the observation -- so a drift in either key
    # convention would push the measured gap toward the no-skill baseline with
    # nothing firing. Count the misses and the ageing-side matches so the
    # vacuous case is distinguishable from the honest one.
    n_unjoined_dd_failures = 0
    n_unjoined_collection_misses = 0
    n_ageing_refs_matched = 0

    for cid, periods in by_customer.items():
        account_id = periods[0].account_id
        organ_terms_days = payment_terms_days + organ_terms_drift_days
        snapshot = consumer.snapshot(
            account_id, as_of=as_of, payment_terms_days=organ_terms_days,
            reconciliation_grace_days=(
                reconciliation_grace_days + organ_reconciliation_drift_days),
        )

        due_to_period = {r.due_date: r.period_index for r in periods}
        ref_to_period = {r.invoice_ref: r.period_index for r in periods}
        due_by_period = {r.period_index: r.due_date for r in periods}
        truly_failed = {r.period_index for r in periods if r.result == "failed"}
        for dd_fail in snapshot.recent_dd_failures:
            p = due_to_period.get(dd_fail.value_date)
            if p is None:
                n_unjoined_dd_failures += 1
                continue
            # FIRST-KNOWLEDGE date for the DD channel: the bank-feed REPORT
            # date (`observed_at`), ARUDD-lagged at the seam -- NOT
            # `value_date`, which is the collection date and would read a
            # flat 0 (the 2026-08-08 residual's misread, see the
            # `detection_latency_gap` docstring). A report landing after
            # `as_of` is not yet knowledge: witnessed, never counted.
            #
            # POINT-IN-TIME FIX (D11, 2026-08-09): the not-yet-knowable case is
            # now excluded from `flagged_via_dd_channel` as well, not only from
            # the latency inputs. Until this tick it was counted as a detection
            # -- crediting the company with knowing something its own bank feed
            # had not reported yet, which is the detection dimension's own small
            # version of a point-in-time blindfold breach.
            observed_on = dd_fail.observed_at.date()
            if observed_on > as_of:
                n_dd_observed_after_as_of += 1
                continue
            flagged_via_dd_channel.add((cid, p))
            if p in truly_failed:
                lag = (observed_on - due_by_period[p]).days
                dd_lag_days[(cid, p)] = min(dd_lag_days.get((cid, p), lag), lag)
        for miss in snapshot.detected_collection_misses:
            p = ref_to_period.get(miss.invoice_ref)
            if p is not None:
                flagged_via_reconciliation.add((cid, p))
                recon_days_overdue_at_as_of.append(miss.days_latency)
            else:
                n_unjoined_collection_misses += 1

        # RECONCILIATION first-knowledge date, asked of the company's OWN organ
        # at each candidate date rather than re-derived here as `due + grace`
        # (R15 independence -- a harness copy of the rule could not fail if the
        # organ's rule changed). Candidates are the earliest dates the detector
        # could possibly fire for each truly-failed period.
        #
        # THE POPULATION IS "EVER KNEW", NOT "STILL BELIEVES AT as_of", and the
        # difference is the whole point of the dimension. `flagged_set` above is
        # a belief held AT `as_of`, so an invoice detected on time and settled
        # late leaves it -- which makes any mean over that set drift with the
        # date the scorer happens to ask on (measured: moving `as_of` 30 days
        # moved the mean 1.96 -> 1.80 while not one detection date changed).
        # That is the same as_of artefact the retired `detection_latency_days`
        # key was, so this dimension asks its question of every TRULY-FAILED
        # case: the company detecting a shortfall on day 5 is a fact about day
        # 5, whatever the cash did afterwards. A case reported at `as_of` but at
        # none of its candidates (an allocation reshuffle can do it) is left
        # UNDATED and witnessed, never dated by guess.
        # THE EVER-FLAGGED SWEEP (atom D11, 2026-08-09). Until this tick this
        # loop ran over the truly-FAILED periods only, and only to date the
        # latency dimension; the detection headline's `flagged_set` came from the
        # `as_of` snapshot alone. That made the headline a belief held AT `as_of`
        # scored against a truth that does not move at all, so moving only the
        # date the scorer asks on walked the published figure +70% over 60 days
        # (H27 Expert Hour). It now sweeps EVERY period -- truly-failed and
        # truly-succeeded alike, because the false-flag direction needs the
        # succeeded ones too -- and a case the company flagged at ANY date up to
        # `as_of` stays flagged. Detecting a shortfall on day 5 is a fact about
        # day 5, whatever a later oldest-first allocation did to the invoice.
        #
        # Cost is one organ query per distinct due+grace date per account. The
        # early-break that used to stop once every failure was dated is gone
        # deliberately: it could only ever be correct for a truly-failed
        # population, and leaving it in would have silently truncated the
        # false-flag sweep.
        # THE GRID IS DAILY, FROM THE ISSUE DATE (atom D23, the reshape,
        # 2026-08-10). It used to be `sorted({r.due_date + grace})` -- one
        # candidate per period, at the harness's OWN re-derivation of the
        # organ's rule, which is what made this reading quantised to 21 days
        # upward and pinned to the `grace` parameter downward. See
        # `organ_query_dates` for why the issue date is the floor and what
        # residual that leaves.
        candidates = organ_query_dates(periods, as_of)
        issue_by_period = {r.period_index: r.issue_date for r in periods}
        # NO EARLY BREAK. One was tried while landing D23 and reverted the same
        # hour: "stop once every period of this account is flagged" looks exact
        # -- the set is a union, the dates keep their first hit -- and it moved
        # six tests, including the `as_of`-contract pair. The D11 early-break
        # this module already deleted had the same shape and the same story. The
        # sweep is dense on purpose; the cost is in `organ_query_dates`.
        for cand in candidates:
            for m in consumer.expected_collection_misses(
                account_id, as_of=cand,
                grace_days=(
                    reconciliation_grace_days + organ_reconciliation_drift_days),
                payment_terms_days=organ_terms_days,
            ):
                # An unjoinable ref is counted once, at `as_of`, in the snapshot
                # loop above -- same key convention, so witnessing it twice would
                # double-count the drift rather than detect it twice.
                p = ref_to_period.get(m.invoice_ref)
                if p is None:
                    continue
                flagged_via_reconciliation.add((cid, p))
                if p in truly_failed and (cid, p) not in recon_lag_days:
                    recon_lag_days[(cid, p)] = (cand - due_by_period[p]).days
                    # THE FLOOR WITNESS (atom D23). A first knowledge landing on
                    # the invoice's OWN issue date is the earliest this
                    # instrument can represent -- and the earliest the company
                    # could hold, since it had not billed before then. Read
                    # those as "at or before", never as an exact date; counted
                    # here so a population that is mostly floored is
                    # distinguishable from one that is not.
                    if cand == issue_by_period.get(p):
                        n_recon_dated_at_issue_floor += 1
        if truly_failed:
            still_flagged = {
                ref_to_period[m.invoice_ref] for m in snapshot.detected_collection_misses
                if m.invoice_ref in ref_to_period
            } & truly_failed
            n_recon_detected_undated += len(
                still_flagged - {p for (c, p) in recon_lag_days if c == cid}
            )

        n_unresolved_true = sum(1 for r in periods if r.result == "failed")
        n_hardship_true = sum(
            1 for r in periods
            if r.result == "failed" and r.dd_failure_reason == INSUFFICIENT_FUNDS
        )
        # Through the ownership register (atom D21), same as the ageing
        # truth side -- the register is the call path for every truth-side
        # labelling rule this module has, not just the one that was wrong.
        true_severity_labels.append(
            truth_side_rule("belief")(n_unresolved_true, n_hardship_true))
        belief_severity_labels.append(snapshot.arrears_risk_belief.value)

        aged_by_ref = {ai.reference: ai for ai in snapshot.aged_items}
        for r in periods:
            # D16: the SAME band the detection dimension uses, read from the SAME
            # set. A case is scored here only if it is one the company's ageing
            # report could be right or wrong about in an unambiguous way: a true
            # failure (truly overdue) or a payment that landed within grace
            # (truly current). A payment that arrived past grace is NEITHER --
            # the company was right that it was owed and the truth bucket at
            # `as_of` says "current", which is precisely the disagreement that
            # made 94 of this dimension's 101 false ageings land on cases the
            # sibling dimension holds the company was RIGHT about.
            # A failed bill the world paid off by `as_of` (`settled_on`) is NOT overdue at
            # `as_of`: it is scored the way a payment past grace is -- excluded -- because the
            # company was right it was owed and right it is now paid.
            owed_now = r.is_unpaid_at(as_of)
            ageing_case_keys.append((r.customer_id, r.period_index))
            ageing_excluded.append(
                not owed_now
                and (r.customer_id, r.period_index) not in never_flaggable
            )
            if r.result == "failed":
                n_true_dd_failures += 1 if r.payment_method == DIRECT_DEBIT else 0
                n_true_non_dd_failures += 1 if r.payment_method != DIRECT_DEBIT else 0
            if owed_now:
                true_days_overdue = (as_of - r.due_date).days
                # Resolved THROUGH the ownership register (atom D21) rather
                # than by a bare name, so what the control inspects is what
                # actually runs. This call used to be the company organ's own
                # `age_bucket`.
                true_ageing_labels.append(
                    truth_side_rule("ageing")(true_days_overdue))
            else:
                true_ageing_labels.append("current")

            # An absent ref is the HONEST default for a settled invoice (it
            # leaves the open-item ageing entirely), so a miss cannot be an
            # error on its own -- but a TOTAL miss (key-convention drift) would
            # read as "the company believes everything is current" and inflate
            # the ageing gap silently. `n_ageing_refs_matched` is the vacuity
            # witness that tells those two apart.
            ai = aged_by_ref.get(r.invoice_ref)
            if ai is not None:
                n_ageing_refs_matched += 1
            belief_ageing_labels.append(ai.bucket if ai is not None else "current")

    flagged_set = flagged_via_dd_channel | flagged_via_reconciliation

    for (cid, p) in flagged_via_dd_channel:
        rec = next(r for r in by_customer[cid] if r.period_index == p)
        if rec.payment_method != DIRECT_DEBIT:
            n_flagged_non_dd_via_dd_channel += 1  # a LEAK -- must never increment
    for (cid, p) in flagged_via_reconciliation:
        rec = next(r for r in by_customer[cid] if r.period_index == p)
        if rec.payment_method != DIRECT_DEBIT:
            n_flagged_non_dd_via_reconciliation += 1  # the carve-out working

    # THE UNIVERSE, passed as a SET rather than a count (D11): a flag landing
    # outside the scored universe -- a join-key drift -- RAISES instead of
    # quietly shrinking a denominator.
    universe = {(r.customer_id, r.period_index) for r in records}
    # THE FALSE-FLAG DENOMINATOR IS NOT `universe - truth_set`, and getting this
    # wrong was the first thing the D11 build got wrong about itself. The band
    # itself is built ONCE, above the loop -- see its comment there for why, and
    # for what "never flaggable" means.
    det = detection_measures(
        truth_set, flagged_set, universe=universe,
        negative_set=never_flaggable,
        exclusion_reason=(
            "cases in NEITHER direction's population: a payment that eventually "
            f"succeeded but arrived more than {reconciliation_grace_days} days "
            "(the reconciliation grace) after its due date really was unpaid "
            "past grace, so flagging it was correct and counting it as a false "
            "flag would score the company down for being right; an unresolved "
            "dispute is not a settled success either; and a record carrying no "
            "`days_late` truth is UNKNOWN, never assumed paid on time."
        ),
    )
    det.note = (
        "W2_11 true payment failure (any channel) vs D5's belief, now via TWO "
        "detection paths: observed Bacs/rail failure events AND expected-collection "
        "reconciliation (own bills vs own cash -- director ruling 2026-07-25 §2). "
        "The reconciliation path narrows the push-channel blind spot but never "
        "closes it: a late-but-eventual payment (cash by as_of) is correctly NOT "
        "flagged (detection LATENCY, ruling §1), guaranteeing gap > 0 (R12). "
        "READ THIS NUMBER AS RECONCILIATION-DETERMINED ALONE (atom D10, measured "
        "not asserted): `flagged_set` is a UNION and the DD-observation channel "
        "contributes ZERO unique detections, so deleting that channel outright "
        "leaves this figure BIT-IDENTICAL. What the channel does buy is EARLIER "
        "detection, which set-membership cannot express -- it is measured, in "
        "days, by the companion `detection_latency` dimension. "
        "AND READ IT AS A BELIEF HELD AT as_of, NOT AS 'NEVER OBSERVED' (D10, "
        "second finding): the residual is NOT the no-remittance blind spot it "
        "was described as. Every truly-failed case in this population was "
        "flagged by reconciliation at due+grace -- `n_undetected` is 0 on seeds "
        "7/11/23 -- and the misses counted here are cases the company detected "
        "ON TIME and then UN-flagged, because a later period's ambiguous non-DD "
        "payment was allocated oldest-first onto the failed invoice (Clayton's "
        "Case; atom D8_ambiguous_remittance_misdating). The blind spot is real "
        "(a failed non-DD payment emits no rail event at all) but it is not what "
        "this residual measures. "
        "RESHAPED 2026-08-09 (atom D11) -- the two limits the H27 Expert Hour "
        "measured are FIXED, not caveated, and the headline is a DIFFERENT "
        "NUMBER from every ledger entry written before that date. What changed, "
        "and what each change was for: "
        "(1) THE POPULATION. `flagged_set` was a belief held AT `as_of` scored "
        "against a truth (`result == 'failed'`) that does not move at all, so "
        "holding the company AND the world literally fixed and moving only the "
        "date the scorer asks on walked the old figure 0.0725 -> 0.1232 (+70% "
        "over 60 days, seed 7). It is now EVER-FLAGGED: a case the company "
        "flagged at any date up to `as_of` stays flagged, whatever a later "
        "oldest-first allocation did to the invoice (Clayton's Case, atom D8). "
        "That is the shape the companion `detection_latency` dimension was "
        "deliberately built on (D10) and the headline had been left behind. "
        "`DIMENSION_AS_OF_CONTRACT` now declares this dimension invariant and "
        "the class control MEASURES the declaration by sweeping `as_of`. "
        "(2) THE DIRECTION. The old figure was a RECALL gap -- a company that "
        "flagged every invoice scored a perfect 0.0 while 44-51% of what this "
        "company actually flags is an invoice that truly SUCCEEDED. The headline "
        "is now the BALANCED error: the mean of missed_failure_rate (over the "
        "truly-failed) and false_flag_rate (over the never-flaggable -- THE "
        "wrongful-dunning exposure, and since atom D16 the only figure that "
        "carries that name: the ageing dimension's `overstated_arrears_rate` "
        "measures the REPORT's overstatement at `as_of` over the same "
        "population but a different belief side, and was measured to be a "
        "strict SUBSET of these cases, not the same number). Both degenerate "
        "strategies now score g0 = 0.5. The "
        "retired figure is NOT restated in components: it was scored over a "
        "different flagged population, so no arithmetic on these sets reproduces "
        "it, and a restatement would be a false continuity between two numbers "
        "that were never the same measurement. "
        "(3) THE FALSE-FLAG DENOMINATOR IS NOT 'everything that did not fail'. "
        "An invoice paid past the reconciliation grace really was unpaid past "
        "grace, so flagging it was CORRECT; those cases, unresolved disputes, "
        "and any record with no `days_late` truth are EXCLUDED and counted "
        "(`n_excluded`), never quietly folded into either direction. Getting "
        "this wrong inflated the first draft of this very measure from 0.0009 "
        "to 0.2834. "
        "R12: the reshape was designed from the defect, never fitted to a value; "
        "the number moved because the measure was wrong, not because it looked "
        "wrong."
    )
    # STAMPED AT SOURCE, on the note AND the components (atom D28). The ledger
    # writer, the live wiring and the dashboard read `components` and never the
    # prose (D22), and a control the reader about to quote this gap never meets
    # protects the test suite rather than the figure (D25).
    det.note += " " + detection_resolution_caveat()
    det.components["drift_resolution_caveat"] = detection_resolution_caveat()
    # AND WHERE THE RECONCILIATION KNOB'S OWN SWEEP STOPS RESOLVING IT (atom
    # D31). The detection gap is the SET reading of `ORGAN_QUERY_GRID`, and it
    # saturates in both tails of that knob too -- a second blindness of the
    # same published number, found only once the register was swept on a grid
    # it did not choose. Interpolated from the register so a reshape that moved
    # the edges could not leave this sentence standing.
    # AND THE BAND IS NOW THIS BOOK'S, NOT THE REGISTER'S LITERAL (atom D28,
    # 2026-08-18, closing WORKER_FINDING_THE_SATURATION_EDGE_IS_A_PROPERTY_OF_
    # THE_DRAW_SIZE). Until this tick these two components were the pair
    # `(ORGAN_QUERY_GRID[...]["saturates_below"], [...]["saturates_above"])` --
    # two literals measured on ONE book at n=300 and stamped onto every book the
    # scorer is ever run over, including `measure()`'s own n=4000 default, where
    # the shipped scorer publishes SEVEN distinct figures across the region the
    # component called one, and including the live triad. The prose sibling
    # named its scope; the machine-readable tuple did not, and the ledger
    # writer, the live wiring and the dashboard read `components` and never the
    # prose (D22). It is derived per run now -- the D19/D20/D22/D23/D25 rule (a
    # published sentence moves when its subject moves) applied to the one field
    # on this result that was still a literal.
    recon_band = predict_recon_saturation_band(
        records, consumer, as_of,
        payment_terms_days=payment_terms_days,
        reconciliation_grace_days=reconciliation_grace_days,
        truth_set=truth_set,
        never_flaggable=never_flaggable,
        dd_flagged_set=flagged_via_dd_channel,
    )
    det.note += " " + organ_query_grid_saturation_caveat(book_band=recon_band)
    det.components["recon_saturation_caveat"] = (
        organ_query_grid_saturation_caveat(book_band=recon_band))
    det.components["recon_saturation_band_days"] = (
        recon_band["saturates_below"], recon_band["saturates_above"])
    # THE SCOPE TRAVELS WITH THE PAIR, in the machine-readable half. A consumer
    # holding this reading can now see WHICH book the band is of, that the
    # lower edge is the closed form `-(grace + 1)` and the upper one a draw, and
    # how many of the scored cases the DD channel holds (those set no edge).
    det.components["recon_saturation_band_measured_on"] = {
        k: recon_band[k] for k in (
            "source", "n_cases", "n_scored", "n_accounts",
            "n_held_by_dd_channel", "below_closed_form")
    }
    # AND SO IS THE INTERIOR (atom D28, 2026-08-18, closing WORKER_FINDING_THE_
    # DECLARED_QUANTISATION_IS_FALSE_ON_THE_MODULES_OWN_LIVE_BOOK). The band
    # above got a scope, an axis, a sweep, a control and a per-run derivation
    # on the morning of 2026-08-18; `collapsed_runs` sat in the same dict
    # literal and got none of the five -- while it, not the edges, is what the
    # stamped sentence sends the reader to ("not readable as days of company
    # error outside the declared runs"). The runs are the GAPS in the same
    # multiset whose ENDS are the band, so publishing one and not the other was
    # never a cost question. Derived here per run, on this book's own grid.
    det.components["recon_collapsed_runs"] = recon_band["collapsed_runs"]
    det.components["recon_collapsed_runs_measured_on"] = {
        k: recon_band[k] for k in (
            "source", "n_collapsed_runs", "run_at_origin", "drift_grid",
            "n_scored", "n_held_by_dd_channel")
    }

    lat = detection_latency_gap(
        dd_lag_days, recon_lag_days,
        n_true_failures=len(truth_set),
        n_recon_detected_undated=n_recon_detected_undated,
        n_dd_observed_after_as_of=n_dd_observed_after_as_of,
        n_recon_dated_at_issue_floor=n_recon_dated_at_issue_floor,
    )

    # THE BELIEF HEADLINE IS PER-CASE SINCE 2026-08-10 (atom D19). It used to be
    # the population TV distance below, which a permutation of the company's
    # per-case labels left bit-identical -- so the degenerate "right mix, every
    # individual wrong" scored exactly what the real company scored. Both
    # numbers are published, each under a name that says which question it
    # answers; neither is a restatement of the other.
    bel = belief_measures(
        true_severity_labels, belief_severity_labels, order=_SEVERITY_ORDER,
    )
    bel.note = (
        "BALANCED PER-CASE arrears-severity error: the company's own "
        "`arrears_risk_belief` (DD/rail-observed unresolved count) vs the TRUE "
        "severity (all-channel unresolved count) -- same threshold shape, "
        "different-coverage inputs -- scored ACCOUNT BY ACCOUNT in both "
        "directions on their own denominators. "
        "THE 'SAME THRESHOLD SHAPE' CLAIM IS MEASURED, NOT ASSERTED, SINCE "
        "2026-08-10 (atom D20). It is the claim that makes this number a "
        "measure of the WALL, and until that date it lived only in a docstring: "
        "the truth-side rule is a HAND-COPY of the company organ's own "
        "thresholds, so an organ-only change would have turned this figure into "
        "a mixture of coverage loss and rule divergence while it went on being "
        "published as coverage. Measured: three plausible organ drifts moved it "
        "by up to 2.9x, and the single test that fired each time named a weak "
        "permutation probe or an epistemic-wall leak -- never the divergence. "
        "`measure_coverage_only_residual` now equalises the coverage (an all-DD "
        "counterfactual population on which the company observes every failure) "
        "AND the company's memory (the never-forgets company on that book, atom "
        "D27), and the surviving residual, which is rule divergence by "
        "construction and needs no copy of either rule to say so, must be "
        "exactly 0. It is, on seeds 7/11/23, with every vacuity witness "
        "non-empty. With coverage alone equalised, what survives is the "
        "company's forgetting, published as `memory_share`: 0 while the "
        "memory covers the book, 0.0191 at seed 7 under the organ's 90d. "
        "RESHAPED 2026-08-10 (atom D19) "
        "and NOT COMPARABLE with any belief figure published before that date: "
        "the retired headline was a population TV distance, which a permutation "
        "of the per-case labels left identical to machine precision (0.0713 -> "
        "0.0713, per-case agreement 0.9287 -> 0.6432). That figure survives as "
        "the `belief_population_mix` dimension, which is what it always "
        "measured. R12: the reshape was designed from the defect, never fitted "
        "to a value; the number moved because the measure was wrong, not "
        "because it looked wrong."
    )

    # What MEMORY error this book can resolve (atom D27), predicted from the
    # population's own event span before the figure is published -- so the
    # caveat travelling with the number describes the book the number came
    # from, including live populations no drift sweep has visited.
    # ...AND OF THE COMPANY BEING SCORED. Both predictors below take the window
    # off the consumer this call already holds, not off the module constant
    # (2026-08-18). They defaulted to `DD_FAILURE_WINDOW_DAYS` here, so every
    # published memory-resolution and band figure described a hypothetical 400d
    # company; the live publisher's is 6000d and the shipped default is 90d.
    scored_window = consumer.dd_failure_window_days
    belief_resolution = measure_belief_window_resolution(
        records, as_of, window_days=scored_window)
    # AND WHAT SETS THAT BAND (atom D30). D27/D29 said where the two edges are;
    # this says WHICH HARNESS CONSTANTS PUT THEM THERE, and that the scored
    # company's own memory sits outside the band entirely. It travels with the
    # figure for the D22 reason -- a limit only an Expert-Hour register carries
    # is one no reader of the number ever sees.
    constant_census = measure_scenario_constant_census(
        records, as_of, window_days=scored_window)
    census_caveat = scenario_constant_census_caveat(constant_census)
    bel.note += " " + belief_resolution_caveat(belief_resolution, "belief")
    bel.note += " " + census_caveat
    # AND AS COMPONENTS, not only in the prose: the ledger writer, the live
    # wiring and the dashboard take `components` and never read `note`, so a
    # limit only the prose carries is one the machine strips off (D22).
    bel.components["belief_resolution_caveat"] = belief_resolution_caveat(
        belief_resolution, "belief")
    # THIS FIGURE'S OWN FLOOR, as structure and not only prose (atom D33): the
    # ledger writer, the live wiring and the dashboard read `components`, so a
    # per-figure resolution the machine strips off is one the reader never gets.
    bel.components["measured_resolution_floor_days"] = (
        DIMENSION_DRIFT_RESOLUTION["belief"]["own_readable_resolution_floor_days"])
    bel.components["book_bound_floor_days"] = belief_resolution.get(
        "smallest_visible_shortening_days")
    bel.components["belief_window_resolution"] = dict(belief_resolution)
    bel.components["scenario_constant_census_caveat"] = census_caveat
    bel.components["band_owning_constants"] = tuple(
        sorted(n for n, e in SCENARIO_CONSTANT_CENSUS.items()
               if e.get("bounds_resolution")))
    bel.components["scored_company_is_inert"] = constant_census[
        "scored_company_is_inert"]
    # WHICH company that verdict is about (2026-08-18) -- it was the harness's
    # 400d for every caller until this date, so the flag alone did not say.
    bel.components["scored_company_window_days"] = constant_census[
        "scored_company_window_days"]
    bel.components["memory_blind_band_days"] = tuple(
        DIMENSION_DRIFT_RESOLUTION["belief"]["own_invisible_drifts"])
    # WHAT THE RECENCY WINDOW CONTRIBUTES TO THIS NUMBER (atom D27, exit
    # criterion 4) -- and on this path, the refusal rather than the number.
    # The never-forgets company is a SECOND BUILD (the window is a constructor
    # argument) and this scorer holds one already-built company, so it reports
    # UNMEASURED with its reason. `measure()` builds and fills it in; the live
    # `run_phase2b` wiring cannot and must not be handed a 0.0, which on this
    # dimension is also the true answer whenever the scored company already
    # never forgets.
    bel.components["recency_contribution"] = None
    bel.components["recency_contribution_basis"] = (
        RECENCY_NOT_MEASURED_ON_THIS_CALL)

    mix = belief_gap(
        _severity_distribution(true_severity_labels),
        _severity_distribution(belief_severity_labels),
        # THE PER-CASE WITNESS (atom D19). These are the SAME two label lists
        # the two distributions above are built from, in the same case order,
        # so the direction the distribution distance is blind to travels with
        # the number instead of needing a reader to go and compute it. It stays
        # here after the reshape: this dimension is STILL blind, by design, and
        # a reader who takes the mix figure alone must see that in the same
        # breath rather than one dimension over.
        truth_labels=true_severity_labels,
        belief_labels=belief_severity_labels,
    )
    mix.metric = "belief_population_mix"
    mix.note = (
        "POPULATION MIX ONLY -- TV distance between the TRUE arrears-severity "
        "distribution (all-channel unresolved-failure count) and D5's own "
        "arrears_risk_belief distribution (DD/rail-observed count only). This "
        "is the pre-2026-08-10 'belief gap' under a name that says what it "
        "measures (atom D19); the per-case headline is the `belief` dimension. "
        + _belief_permutation_note(mix)
        + " " + belief_resolution_caveat(belief_resolution,
                                        "belief_population_mix")
        + " " + census_caveat
    )
    mix.components["belief_resolution_caveat"] = belief_resolution_caveat(
        belief_resolution, "belief_population_mix")
    # FOUR DAYS BLUNTER THAN ITS SIBLING, and the whole of atom D33: this figure
    # published `belief`'s resolution for six Hours because one function rendered
    # one sentence for both.
    mix.components["measured_resolution_floor_days"] = (
        DIMENSION_DRIFT_RESOLUTION["belief_population_mix"][
            "own_readable_resolution_floor_days"])
    mix.components["book_bound_floor_days"] = belief_resolution.get(
        "smallest_visible_shortening_days")
    mix.components["belief_window_resolution"] = dict(belief_resolution)
    mix.components["scenario_constant_census_caveat"] = census_caveat
    mix.components["band_owning_constants"] = tuple(
        sorted(n for n, e in SCENARIO_CONSTANT_CENSUS.items()
               if e.get("bounds_resolution")))
    mix.components["scored_company_is_inert"] = constant_census[
        "scored_company_is_inert"]
    mix.components["scored_company_window_days"] = constant_census[
        "scored_company_window_days"]
    mix.components["memory_blind_band_days"] = tuple(
        DIMENSION_DRIFT_RESOLUTION["belief_population_mix"][
            "own_invisible_drifts"])
    # The same refusal, stamped separately rather than copied from `bel`: this
    # figure has its own reader precision and its own contribution, and D33's
    # whole finding one field over was one function rendering one sentence for
    # both belief dimensions.
    mix.components["recency_contribution"] = None
    mix.components["recency_contribution_basis"] = (
        RECENCY_NOT_MEASURED_ON_THIS_CALL)

    # What THIS book can resolve (atom D25), predicted from the population and
    # the truth-side bucket rule before the figure is published, so the caveat
    # travelling with the number describes the book the number came from.
    ageing_resolution = measure_ageing_resolution(records, as_of)

    age = ageing_gap(
        true_ageing_labels, belief_ageing_labels,
        excluded=ageing_excluded,
        exclusion_reason=AGEING_EXCLUSION_REASON.format(
            grace=reconciliation_grace_days),
    )
    age.note = (
        "per-invoice 30/60/90+ ageing bucket: truth (resolved-by-as_of fact) vs "
        "D5's own open-item ageing belief; picks up both the raw non-payment "
        "signal and any allocation cross-contamination from the ambiguous-"
        "remittance non-DD population (see module 'ON ALLOCATION' note). "
        "D7 RESHAPE (2026-08-08): three measures on their own denominators, NOT "
        "one prevalence-normalised scalar -- headline `gap` is mean bucket "
        "DISPLACEMENT (buckets, no baseline); read understated_arrears_rate and "
        "overstated_arrears_rate in components. "
        "D16 ALIGNMENT (2026-08-09) -- TWO CHANGES, and the second is the one a "
        "reader must not skip. (1) THE DENOMINATOR. This dimension carried no "
        "exclusion band at all while its sibling applied D11's rule (a payment "
        "that arrived past the reconciliation grace really WAS unpaid past "
        "grace, so the company treating it as owed was CORRECT), so 94 of its "
        "101 false ageings landed on cases the DETECTION dimension of this same "
        "instrument holds the company was RIGHT about. The band is now the SAME "
        "SET, built once and read by both, and `n_excluded` publishes it. "
        "(2) THE NAME. `overstated_arrears_rate` was published as 'the "
        "wrongful-dunning exposure' -- the same words the detection dimension's "
        "`false_flag_rate` carries. Aligning the denominators did NOT make them "
        "one number, and that is the finding, not a residual: the two BELIEF "
        "sides ask different questions. Detection asks whether the company EVER "
        "chased this invoice -- which is what wrongful dunning IS, an event that "
        "either happened to a customer or did not. Ageing asks whether the "
        "company's open-item report STILL shows it overdue at `as_of` -- a "
        "misstatement question, which is what a provision or a board pack is "
        "built from. A customer wrongly chased in month one and dropped from the "
        "report by month three was still wrongly chased. So this rate keeps its "
        "denominator alignment and LOSES the name: it is the AGEING-REPORT "
        "OVERSTATEMENT at `as_of`. The wrongful-dunning exposure is published "
        "ONCE, by the detection dimension. R12: neither number was chosen; the "
        "band was, and the rate followed it. "
        + ageing_resolution_caveat(ageing_resolution)
    )
    # AND AS A COMPONENT, not only inside the prose: a reader who takes
    # `components` programmatically -- the ledger writer, the live wiring, the
    # dashboard -- never reads `note`, and a limit only the prose carries is one
    # the machine strips off (the D22 stamping lesson).
    age.components["drift_resolution_caveat"] = ageing_resolution_caveat(
        ageing_resolution)
    age.components["drift_blind_band_days"] = tuple(
        DIMENSION_DRIFT_RESOLUTION["ageing"]["invisible_drifts"])
    # THIS BOOK's own resolution, not the offline scenario's (atom D25). The
    # live wiring scores populations no drift sweep has ever visited, so the
    # only honest resolution to stamp on a figure is the one predicted from the
    # book that figure was computed over.
    age.components["ageing_resolution_days"] = {
        "over_ageing": ageing_resolution["over_ageing_days"],
        "under_ageing": ageing_resolution["under_ageing_days"],
    }
    age.components["ageing_resolution_book"] = {
        "n_aged": ageing_resolution["n_aged"],
        "n_distinct_ages": ageing_resolution["n_distinct_ages"],
        "age_span_days": ageing_resolution["age_span_days"],
    }

    n_customers = len(by_customer)
    _od = sorted(recon_days_overdue_at_as_of)
    days_overdue_summary = {
        "n": len(_od),
        "min_days": _od[0] if _od else None,
        "median_days": _od[len(_od) // 2] if _od else None,
        "max_days": _od[-1] if _od else None,
    }
    stats = {
        "n_customers": n_customers,
        "n_periods_per_customer": (len(records) // n_customers) if n_customers else 0,
        "n_cases": len(records),
        "as_of": as_of.isoformat(),
        "n_true_failures": len(truth_set),
        "n_true_dd_failures": n_true_dd_failures,
        "n_true_non_dd_failures": n_true_non_dd_failures,
        "n_flagged_failures": len(flagged_set),
        # LEAK witness (a non-DD case reaching belief via the DD-failure event
        # channel): must stay 0 -- the adapter emits nothing for a missed push
        # payment, so a non-zero value would be a wall leak.
        "n_flagged_non_dd_failures": n_flagged_non_dd_via_dd_channel,
        # CARVE-OUT witness (ruling §2): non-DD misses now legitimately detected
        # by expected-collection reconciliation (own bills vs own cash). Expected
        # > 0 -- this is the sensing organ working, not a leak.
        "n_flagged_non_dd_via_reconciliation": n_flagged_non_dd_via_reconciliation,
        "n_flagged_via_dd_channel": len(flagged_via_dd_channel),
        "n_flagged_via_reconciliation": len(flagged_via_reconciliation),
        # OVER-FLAGGING witnesses (atom D11, H27 Expert Hour 2026-08-09). The
        # detection headline is a RECALL gap: flagging everything scores a
        # perfect 0, so the score alone cannot tell a precise company from an
        # indiscriminate one. These carry the other error direction, on its own
        # denominator (the D7 rule -- a rate over the whole population would
        # re-import the class-balance dependence D7 exists to remove).
        "n_flagged_not_truly_failed": det.components["n_false_flags"],
        "false_flag_rate_over_truly_current": det.components["false_flag_rate"],
        # CHANNEL-CONTRIBUTION witnesses (R15 fail-silent, 2026-08-08 HARDEN).
        # `flagged_set` is a UNION, so a channel that detects nothing the other
        # channel does not already detect moves the headline detection gap by
        # EXACTLY ZERO. Measured (seeds 7/11/23, 400 customers):
        # `n_flagged_via_dd_channel_only == 0` every time -- the DD-observation
        # channel is currently SUBSUMED by expected-collection reconciliation
        # for this metric, so the published detection gap is reconciliation-
        # determined alone. That is a measured finding reported honestly, not a
        # defect to tune away (R12): a rail failure necessarily means the cash
        # did not arrive, so reconciliation sees the same shortfall. What the
        # DD channel really buys is EARLIER detection, which pure set-membership
        # cannot express -- registered, not papered over.
        "n_flagged_via_dd_channel_only": len(flagged_via_dd_channel - flagged_via_reconciliation),
        "n_flagged_via_reconciliation_only": len(flagged_via_reconciliation - flagged_via_dd_channel),
        # JOIN witnesses -- see the block where they are accumulated. The two
        # unjoined counts must stay 0 (a dropped observation is a silently
        # inflated gap); `n_ageing_refs_matched` must stay > 0 (a zero would
        # mean the ageing belief joined to nothing at all).
        "n_unjoined_dd_failures": n_unjoined_dd_failures,
        "n_unjoined_collection_misses": n_unjoined_collection_misses,
        "n_ageing_refs_matched": n_ageing_refs_matched,
        # RETIRED KEY `detection_latency_days` (atom D10, 2026-08-09). It was
        # never a detection latency: `ExpectedCollectionMiss.days_latency` is
        # days-overdue at the SINGLE `as_of` the scorer happens to ask at, so on
        # this scenario's fixed period grid it read exactly {30, 51, 72} days --
        # a pure artefact of `as_of`, carrying zero information about WHEN the
        # company first knew. Retired, not re-labelled (the D7 precedent): the
        # key now says what it actually measures, and the real per-channel
        # latency is the `detection_latency` DIMENSION.
        "reconciliation_days_overdue_at_as_of": days_overdue_summary,
        # Detection LATENCY, the real one (ruling §1: register the lag, do not
        # compress it to zero) -- headline mean in days, its DD-channel-deleted
        # counterfactual, and the coverage witnesses. Full shape in
        # `result["detection_latency"].components`.
        "detection_latency_days_mean": lat.components["mean_lag_days"],
        "detection_latency_days_mean_without_dd_channel":
            lat.components["mean_lag_days_without_dd_channel"],
        "dd_channel_days_earlier": lat.components["dd_channel_days_earlier"],
        "n_latency_population": lat.components["n_latency_population"],
        "n_recon_detected_undated": n_recon_detected_undated,
        "n_dd_observed_after_as_of": n_dd_observed_after_as_of,
    }
    notes = {
        "reconciliation": (
            "director ruling 2026-07-25 §2 carve-out: expected-collection "
            "reconciliation detects missed push payments (all channels) from own "
            "bills vs own cash, no rail event required. SENSING ONLY -- no dunning/ "
            "vulnerability/provisioning (reserved, ruling §3). Residual (never 0, "
            "R12): late-but-eventual payments (latency), ambiguous-remittance "
            "mis-allocation, and partial payments. n_flagged_non_dd_failures (the "
            "DD-channel leak witness) stays 0; n_flagged_non_dd_via_reconciliation "
            "is the carve-out working."
        ),
        "channel_contribution": (
            "2026-08-08 HARDEN finding (R15 fail-silent, measured not asserted): "
            "the DD-observation channel contributes ZERO unique detections -- "
            "n_flagged_via_dd_channel_only == 0 across seeds 7/11/23 -- so the "
            "published DETECTION gap is determined by expected-collection "
            "reconciliation alone, and killing the DD channel outright leaves the "
            "headline number bit-identical. Structurally reasonable (a rail "
            "failure means the cash did not arrive, which reconciliation also "
            "sees) but it means set-membership detection is blind to the only "
            "thing the DD channel actually buys: EARLIER detection. Reported as a "
            "measured limit of this metric, never tuned away (R12). "
            "CLOSED 2026-08-09 by atom D10, and one claim of the 2026-08-08 "
            "residual CORRECTED: that pass recorded that DD latency could not be "
            "honestly measured here because the adapter emits `value_date == "
            "due_date` with no ARUDD lag. False -- it was the wrong field. "
            "`WallResponse.observed_at` (the bank-feed REPORT date, carried onto "
            "`DDFailureObservation.observed_at`) is already lagged "
            "0..ARUDD_NOTIFICATION_LAG_DAYS per case by the seam. The companion "
            "`detection_latency` dimension now measures it, and the channel's "
            "contribution IS visible there in days while remaining exactly zero "
            "here (R12: the set-membership number was not moved by a single "
            "digit -- a fix that made this channel 'count' without the company "
            "detecting anything earlier would have been goal-seeking)."
        ),
        "detection_residual_is_misallocation_not_blindness": (
            "2026-08-09 D10 finding, OBSERVED case by case, not inferred. The "
            "detection residual was described everywhere as 'failures the "
            "company never observes through the seam -- the no-remittance blind "
            "spot'. It is not. Asking the company's OWN reconciliation organ at "
            "each invoice's due+grace date shows every truly-failed case in this "
            "population was flagged on time (n_undetected == 0, seeds 7/11/23). "
            "The cases the headline counts as missed are ones the company "
            "detected correctly and then UN-detected: a later period's ambiguous "
            "non-DD payment carries no invoice reference, so AccountLedger's "
            "oldest-first fallback allocates it onto the FAILED invoice, which "
            "goes quiet while a later, genuinely-paid invoice takes its place in "
            "the open-item view (inspected directly: e.g. seed 7 C000024 p0 "
            "prepayment failed, flagged at due+5, and at as_of the open item is "
            "p2 instead). That is Clayton's Case -- the mechanism atom "
            "D8_ambiguous_remittance_misdating exists for -- surfacing in the "
            "DETECTION dimension, not only the ageing one. R12: nothing was "
            "tuned; the detection gap is byte-for-byte what it was, and what "
            "changed is the sentence describing what it counts. The no-remittance "
            "blind spot is still REAL (a failed non-DD payment emits no rail "
            "event); it is simply not what this residual is made of."
        ),
        "allocation": (
            "attempted, honestly dropped: misapplication_gap's no-skill "
            "baseline needs a small shared label space, but invoice_ref is "
            "effectively unique per (customer, period) -- a majority class "
            "over that space is meaningless. The scenario still seeds the "
            "real mechanism (ambiguous account-level correlation_id for "
            "non-DD payments, forcing AccountLedger's oldest-first fallback); "
            "its consequence surfaces honestly inside the ageing gap above "
            "rather than being forced into a fourth, ill-fitting metric."
        ),
    }
    # THE SETS THEMSELVES (atom D11). Returned so a caller -- in practice the
    # R15 mutation tests -- can score a MUTATED belief through the SAME scorer
    # rather than re-deriving the ever-flagged sweep in a second implementation.
    # A test that re-implemented this loop would be asserting a copy against a
    # copy: the tautology R15 names first (and the one this repo has already
    # caught twice inside its own R15 tests).
    # THE AGEING DIMENSION'S OWN CASE SETS (atom D16). Returned for the same
    # reason the detection sets are: the shared-quantity control has to compare
    # the two dimensions' NUMERATORS case by case, and a control that rebuilt
    # this loop to do it would be asserting a copy against a copy. These are the
    # cases the ageing scorer actually counted, not a re-derivation of them.
    ageing_false_ageing_cases = {
        k for k, t, b, x in zip(ageing_case_keys, true_ageing_labels,
                                belief_ageing_labels, ageing_excluded)
        if not x and t == "current" and b != "current"
    }
    ageing_scored_current_cases = {
        k for k, t, x in zip(ageing_case_keys, true_ageing_labels, ageing_excluded)
        if not x and t == "current"
    }
    sets = {
        "truth": truth_set,
        "flagged": flagged_set,
        "flagged_via_dd_channel": flagged_via_dd_channel,
        "flagged_via_reconciliation": flagged_via_reconciliation,
        "never_flaggable": never_flaggable,
        "universe": universe,
        # The detection dimension's own false-flag CASES, named so the
        # shared-quantity control can compare numerators case by case exactly as
        # it compares denominators. `detection_measures` computes `D & N`
        # internally on these same two sets; this names the result rather than
        # asking the control to know the formula.
        "detection_false_flags": flagged_set & never_flaggable,
        "ageing_false_ageings": ageing_false_ageing_cases,
        "ageing_truly_current": ageing_scored_current_cases,
        "ageing_excluded": {
            k for k, x in zip(ageing_case_keys, ageing_excluded) if x
        },
    }
    # THE AGEING SCORER'S ACTUAL INPUTS (atom D16), returned for the same reason
    # `sets` is: the R15 mutation that matters here is "fold the excluded band
    # back into the denominator and prove the rate moves", and a test that
    # rebuilt these three lists to do it would be scoring a copy. It re-scores
    # THESE, through `gap_metric.ageing_gap`, with the mask removed.
    ageing_inputs = {
        "truth_labels": true_ageing_labels,
        "belief_labels": belief_ageing_labels,
        "excluded": ageing_excluded,
        "case_keys": ageing_case_keys,
    }
    # THE PER-CASE LABELS, published for the AGGREGATE_SCORING_CONTROL (atom
    # D19). Same reason `sets` and `ageing_inputs` are published: the control
    # permutes these and re-scores through the dimensions' OWN scorers, so it
    # is measuring the shipped instrument rather than a copy of it (R15
    # independence). Detection is scored on SET MEMBERSHIP, so its per-case
    # form is rendered here on ONE shared key order -- the same `universe`
    # ordering for truth and belief alike, or a permutation of one would be
    # scored against a different case list.
    _det_keys = sorted(universe)
    labels = {
        "belief_truth": true_severity_labels,
        "belief_belief": belief_severity_labels,
        # THE SAME TWO LISTS under the mix dimension's own key (atom D19). The
        # control looks up `<dimension>_truth`/`_belief`, and a dimension that
        # cannot be reached drops silently out of the sweep -- an unreachable
        # register entry reads exactly like a clean one. Sharing the lists is
        # the point: the two dimensions score the SAME per-case data and differ
        # only in what they do with it, which is what makes "one moves, one does
        # not" a statement about the measures rather than about their inputs.
        "belief_population_mix_truth": true_severity_labels,
        "belief_population_mix_belief": belief_severity_labels,
        "ageing_truth": true_ageing_labels,
        "ageing_belief": belief_ageing_labels,
        "detection_keys": _det_keys,
        # ONE SHARED VOCABULARY for truth and belief. Rendering these as
        # failed/ok against flagged/clear would make per-case agreement 0 on
        # EVERY case by construction, so the probe's vacuity guard could never
        # be satisfied and the dimension would be silently unprobed -- the
        # `probe_bit` would report "the permutation changed nothing" when what
        # it really meant was "these two label sets never agree in the first
        # place". Caught by the guard on its first run.
        "detection_truth": ["positive" if k in truth_set else "negative"
                            for k in _det_keys],
        "detection_belief": ["positive" if k in flagged_set else "negative"
                             for k in _det_keys],
        "detection_negatives": never_flaggable,
    }
    # THE LATENCY DIMENSION'S OWN INPUTS (atom D22). Published for the same
    # reason `ageing_inputs` and the per-case `labels` are: a dimension a
    # control cannot reach drops silently out of the sweep, and an unreachable
    # entry reads exactly like a clean one. This dimension has no per-case
    # belief labels to permute -- its population is TRUTH-CONDITIONED -- so what
    # `measure_headline_direction_coverage` checks is the condition itself.
    # ADDITIVE: it moves no published figure, it only makes one checkable.
    latency_inputs = {
        "recon_lag_days": dict(recon_lag_days),
        "dd_lag_days": dict(dd_lag_days),
        "truly_failed_keys": sorted(truth_set),
    }
    return {"detection": det, "detection_latency": lat, "belief": bel,
            "belief_population_mix": mix, "ageing": age,
            "stats": stats, "notes": notes, "sets": sets,
            "ageing_inputs": ageing_inputs, "latency_inputs": latency_inputs,
            "labels": labels}


# UK gas-crisis regime window (HISTORICAL FACT, not a curriculum knob -- R13).
# Wholesale gas/power ran at sustained crisis levels from the autumn-2021
# supply squeeze through the 2022 Russia-Ukraine spike; the domestic price cap
# rose from ~£1,277 (Oct-2021) to ~£3,549-capped (Oct-2022, EPG-shielded). This
# window classifies which of a live run's periods sit in the crisis regime (G2)
# vs calm (G1) for the DETECTION per-cell partition. It is a WORLD-side reading
# of REAL history (citeable to Ofgem's cap trajectory), never an agent-tuned
# difficulty setting, and never crosses the wall into company belief. The
# boundaries are deliberately conservative (the core sustained-spike window);
# the residual (periods near the boundary) collapses honestly into whichever
# side it falls, registered by the emit-side simplification.
_GAS_CRISIS_START = date(2021, 9, 1)
_GAS_CRISIS_END = date(2023, 3, 31)


def uk_price_regime(due_date: date) -> str:
    """WORLD-side price-regime label for a billing period's due date: 'G2'
    (crisis / sustained spike) inside the 2021-09..2023-03 UK gas-crisis
    window, else 'G1' (calm / soft market). Reads only the date -- a real
    supplier's own calendar knowledge -- never simulation internals. G3 (acute
    correlated tail) is NOT assigned here: an acute cold-and-still tail is a
    within-regime event, not a calendar window, so asserting it from a date
    would be a fabricated attribution."""
    if _GAS_CRISIS_START <= due_date <= _GAS_CRISIS_END:
        return "G2"
    return "G1"


def _detection_sets_by_partition(
    records: List[PeriodRecord],
    consumer: PaymentObservationConsumer,
    as_of: date,
    partition_of: Callable[[PeriodRecord], str],
    payment_terms_days: int,
    reconciliation_grace_days: int = DEFAULT_RECONCILIATION_GRACE_DAYS,
) -> Tuple[Dict[str, set], Dict[str, set], Dict[str, set], Dict[str, set]]:
    """(truth_by_part, flagged_by_part, universe_by_part, negative_by_part) --
    the shared partitioning both the gap scorer and the emission-prep reuse.
    Each failed (customer, period) case is attributed to `partition_of(record)`;
    each observed DD-failure is mapped back to the partition of the exact case
    its `value_date` matches (so a customer spanning regimes contributes each
    period to the right cell, no double-count). `partition_of` reads ONLY the
    harness-held PeriodRecord.

    THE LAST TWO ARE WHAT MAKE THE CELLS TWO-DIRECTIONAL (atom D12), and they
    are PARTITIONED, never re-derived: `universe_by_part` is every case scored
    in that cell and `negative_by_part` is that cell's slice of the SAME
    `never_flaggable` set `score_triad` builds for the headline -- a payment
    that arrived on or within the reconciliation grace, the only case a flag is
    genuinely WRONG on. Both are per-RECORD properties, so splitting them by
    partition is arithmetic rather than a modelling choice; that is precisely
    why the cell grid could be fixed in this atom while the two self-rationing
    pairs (whose negative population is a thresholded continuum) could not, and
    inventing one for them was explicitly refused (see
    `docs/design/D13_SELF_RATIONING_NEGATIVE_POPULATION_DISCOVER.md`).
    Deriving the negatives as `universe - truth` instead would charge the
    company for correctly flagging a payment that arrived three weeks late --
    the error that inflated D11's first draft tenfold."""
    by_customer: Dict[str, List[PeriodRecord]] = {}
    for r in records:
        by_customer.setdefault(r.customer_id, []).append(r)

    truth_by_part: Dict[str, set] = {}
    flagged_by_part: Dict[str, set] = {}
    universe_by_part: Dict[str, set] = {}
    negative_by_part: Dict[str, set] = {}
    # ACTUALLY THE SAME SET NOW, not a second statement of the same rule
    # (2026-08-18). The docstring above has said "that cell's slice of the SAME
    # `never_flaggable` set" since D12 and the loop below re-derived the rule
    # instead -- and the structural half of
    # `test_the_two_dimensions_read_ONE_exclusion_set_not_two_copies` could not
    # see it, because it counted the ASSIGNMENT `never_flaggable = {` and this
    # copy never bound that name. The band is built once and sliced.
    never_flaggable = never_flaggable_band(records, reconciliation_grace_days)
    for cid, periods in by_customer.items():
        account_id = periods[0].account_id
        snapshot = consumer.snapshot(
            account_id, as_of=as_of, payment_terms_days=payment_terms_days
        )
        due_to_period = {r.due_date: r.period_index for r in periods}
        ref_to_period = {r.invoice_ref: r.period_index for r in periods}
        rec_by_period = {r.period_index: r for r in periods}
        for r in periods:
            key = partition_of(r)
            universe_by_part.setdefault(key, set()).add((cid, r.period_index))
            if r.result == "failed":
                truth_by_part.setdefault(key, set()).add((cid, r.period_index))
            elif (cid, r.period_index) in never_flaggable:
                # The ONLY cases a flag is wrong on, sliced per cell. Everything
                # else -- late-past-grace successes, disputes, and any record
                # whose `days_late` truth is unknown -- falls in NEITHER
                # population and is published as this cell's own `n_excluded`.
                negative_by_part.setdefault(key, set()).add((cid, r.period_index))
        for dd_fail in snapshot.recent_dd_failures:
            p = due_to_period.get(dd_fail.value_date)
            if p is not None:
                key = partition_of(rec_by_period[p])
                flagged_by_part.setdefault(key, set()).add((cid, p))
        # Expected-collection reconciliation flags (ruling 2026-07-25 §2), mapped
        # back to the exact period's partition -- same per-cell attribution as
        # the DD-channel path (a spanning customer contributes each period to the
        # right cell, no double-count).
        for miss in snapshot.detected_collection_misses:
            p = ref_to_period.get(miss.invoice_ref)
            if p is not None:
                key = partition_of(rec_by_period[p])
                flagged_by_part.setdefault(key, set()).add((cid, p))
    return truth_by_part, flagged_by_part, universe_by_part, negative_by_part


# The per-cell exclusion reason. Kept as ONE constant used by both cell paths so
# the grid and the per-cell gap scorer cannot drift into publishing different
# reasons for the same excluded case (D10: the exclusion is published, not
# silent, and `detection_measures` RAISES if it is missing).
_CELL_EXCLUSION_REASON = (
    "cases in NEITHER direction's population within this cell: a payment that "
    "eventually succeeded but arrived after the reconciliation grace really was "
    "unpaid past grace, so flagging it was CORRECT and counting it as a false "
    "flag would score the company down for being right (the tenfold error D11's "
    "first draft made); an unresolved dispute is not a settled success; and a "
    "record carrying no `days_late` truth is UNKNOWN, never assumed paid on time."
)


def detection_cell_measurements(
    records: List[PeriodRecord],
    consumer: PaymentObservationConsumer,
    as_of: date,
    regime_of: Callable[[PeriodRecord], str] = None,
    payment_terms_days: int = PAYMENT_TERMS_DAYS,
    archetype: str = "A1",
) -> Dict[str, "object"]:
    """Per-cell DETECTION measurements ready for
    `background.live_fidelity_evidence.emit_live_fidelity_cells`: maps each
    observed regime to grid cell `f"{archetype}_{regime}"` and returns
    `{cell_id: CellMeasurement(detection_gap, true_failures, believed_failures,
    regime_label)}`. `regime_of` defaults to `uk_price_regime` on the record's
    due date (the payment scenario's cast is the affordability-stressed A1
    archetype throughout -- the honest dimension this pair varies is regime).

    Imports `CellMeasurement` lazily so this harness stays free of an
    import-time dependency on the emit bridge (and the bridge stays free of
    any sim import). Cells with no failures at all are omitted (nothing
    honestly measured -> stays dark via the grid's fail-open floor)."""
    from background.live_fidelity_evidence import CellMeasurement

    if regime_of is None:
        regime_of = lambda rec: uk_price_regime(rec.due_date)  # noqa: E731

    truth_by_part, flagged_by_part, universe_by_part, negative_by_part = (
        _detection_sets_by_partition(
            records, consumer, as_of, regime_of, payment_terms_days
        )
    )
    out: Dict[str, object] = {}
    for regime in set(truth_by_part) | set(flagged_by_part):
        truth = truth_by_part.get(regime, set())
        flagged = flagged_by_part.get(regime, set())
        if not truth:
            continue  # no true failures in this regime -> nothing measured here
        res = detection_measures(
            truth, flagged,
            universe=universe_by_part.get(regime, set()),
            negative_set=negative_by_part.get(regime, set()),
            exclusion_reason=_CELL_EXCLUSION_REASON,
        )
        # VACUITY IS EXPLICIT, NEVER FAIL-OPEN (R15). A cell with no negative
        # cases has no false-flag denominator, so `detection_measures` hands
        # back gap=None. Publishing the recall half alone under the same name
        # would be exactly the silent one-directional reading this atom exists
        # to kill, so the cell stays DARK and the grid's fail-open floor keeps
        # scoring it at least as badly as the worst measured cell.
        if res.gap is None:
            continue
        cell_id = f"{archetype}_{regime}"
        comp = res.components
        out[cell_id] = CellMeasurement(
            detection_gap=float(res.gap),
            true_failures=len(truth),
            believed_failures=len(flagged),
            regime_label=regime,
            missed_failure_rate=comp["missed_failure_rate"],
            false_flag_rate=comp["false_flag_rate"],
            n_false_flags=comp["n_false_flags"],
            n_negatives=comp["n_negatives"],
            n_excluded=comp["n_excluded"],
            exclusion_reason=comp["exclusion_reason"],
        )
    return out


def score_detection_by_partition(
    records: List[PeriodRecord],
    consumer: PaymentObservationConsumer,
    as_of: date,
    partition_of: Callable[[PeriodRecord], str],
    payment_terms_days: int = PAYMENT_TERMS_DAYS,
) -> Dict[str, GapResult]:
    """Score the DETECTION dimension SEPARATELY per partition key -- the
    honestly-partitionable half of the triad (SOURCE 2 of PLANNER_MINTED_
    payment_grid_coverage_2026-07-25, "light the dark payment-gap grid cells").

    `partition_of(record) -> key` is a WORLD-side classifier (e.g. the observed
    price regime of `record.due_date`): it reads ONLY the harness-held
    `PeriodRecord` truth and NEVER crosses the wall into the company belief.
    Returns `{key: GapResult}`, each cell's gap computed by the SAME
    `detection_gap` scorer `score_triad` uses (R15 independence -- no second
    metric), over ONLY that partition's (customer, period) cases.

    WHY ONLY DETECTION (the named residual, `_DETECTION_REGIME_PARTITIONED_
    SIMP_ID` on the emit side). Detection is pure set-membership over the
    passed cases: each (customer, period) failure is attributed to its OWN
    partition, and each observed DD-failure is mapped back to the partition of
    the exact case its `value_date` matches -- so a customer whose life spans
    two regimes contributes each period to the correct cell, no double-count.
    BELIEF and AGEING cannot be split this way: they read the company's
    account-level arrears/ageing snapshot, a single running belief per account
    that would be double-counted if a spanning customer's belief were charged
    to two cells. Those stay regime-MIXED (the honest residual), never silently
    partitioned. R12: emits what was measured per cell, tunes nothing."""
    truth_by_part, flagged_by_part, universe_by_part, negative_by_part = (
        _detection_sets_by_partition(
            records, consumer, as_of, partition_of, payment_terms_days
        )
    )

    out: Dict[str, GapResult] = {}
    for key in set(truth_by_part) | set(flagged_by_part):
        truth = truth_by_part.get(key, set())
        if not truth:
            continue  # nothing to detect in this partition -> nothing measured
        res = detection_measures(
            truth, flagged_by_part.get(key, set()),
            universe=universe_by_part.get(key, set()),
            negative_set=negative_by_part.get(key, set()),
            exclusion_reason=_CELL_EXCLUSION_REASON,
        )
        res.note = (
            f"partition {key!r}: W2_11 true payment failure (any channel) vs "
            "D5's DD-failure-observed belief, over ONLY this partition's cases "
            "(world-side partition, never leaked company-side). BOTH ERROR "
            "DIRECTIONS on their own denominators (atom D12): the headline is "
            "the mean of the missed-failure rate over this cell's true failures "
            "and the wrongful-dunning rate over this cell's never-flaggable "
            "cases, so flagging EVERY case in the partition can no longer score "
            "it a perfect 0. The non-DD no-remittance blind spot recurs here by "
            "construction (R12/R13) -- a near-zero gap would be a leak, not a win."
        )
        out[key] = res
    return out


# ---------------------------------------------------------------------------
# THE DOOR MUST REPRODUCE THE LEDGER OF RECORD (H27 Expert Hour #33, 2026-08-17)
# ---------------------------------------------------------------------------
# WHAT THIS CATCHES, MEASURED ON THE REAL ARTEFACT RATHER THAN IMAGINED. This
# pair's ledger entry is the ONLY one of the fourteen on the Proof door written
# as a SIDE EFFECT of running the simulation (`simulation/run_phase2b.py` ->
# `LivePaymentTriad.measure_and_write`, `ledger_path` defaulted to the real
# file); every other pair's entry is written by its own `tools/couple_*.py
# --write-ledger` invocation. So this pair, alone, is re-published by any
# process that runs the simulation -- including the ten-plus test modules that
# invoke `run_phase2b` with a fixture book.
#
# On 2026-08-17 that happened and reached the artefact. At 15:38:56Z the live
# ledger held a 276-invoice book (caught 4, flagged_size 35, n_negatives 257);
# `site/data/proof.json` was regenerated at 15:54:44Z inside that window, and
# the working tree then carried a Proof door publishing this atom's headline as
# 0.0311 against the production book's 0.0834 -- a 2.68x understatement of the
# company's own payment belief-vs-truth gap. Of the fourteen pairs on that door,
# EXACTLY ONE moved: this one. The deployed door (fetched, generated_at
# 15:13:08Z) still carried 0.0834, so no reader had been served the fixture
# book; the harm was one broad-pathspec commit away.
#
# WHY IT IS THIS MODULE'S CONTROL AND NOT THE PUBLISH LANE'S. The substitution
# is invisible to every check that reads ONE side. The door agrees with itself,
# the ledger agrees with itself, the generator did exactly what it was asked,
# and the scorer is not involved at all -- there is no defect anywhere except in
# the RELATION between the two files, which is the relation this instrument's
# published figure IS. Both sides are read from disk here for the same reason
# Hour #32's finding 1 gave: an in-process re-derivation agrees with itself, so
# it cannot fail on a stranded artefact.
#
# WHAT IT DELIBERATELY DOES NOT DO: it does not stop a test process writing the
# live ledger. That fix belongs at `run_phase2b.py:2448`, which is outside this
# atom's `file_scope` and is carrying another lane's uncommitted hunks in this
# tree -- filed, not taken (SELF-INTERRUPT DISCIPLINE). This control is the
# CLASS closure R10 asks for regardless of which writer poisons the ledger: any
# door figure no ledger on disk carries fails, whatever put it there.
_DOOR_PAYLOAD_PATH = (
    Path(__file__).resolve().parents[1] / "site" / "data" / "proof.json"
)
_LEDGER_OF_RECORD_PATH = (
    Path(__file__).resolve().parents[1]
    / "docs" / "observability" / "coupled_gap_ledger.json"
)

# The numeric components BOTH sides carry. Not hand-chosen for convenience:
# these are exactly the keys the door's own components block reproduces from the
# ledger entry, and every one of them moved in the 2026-08-17 substitution.
# THE REQUIRED FLOOR, not the subject (widened 2026-08-18, Expert Hour #37).
#
# Until #37 this tuple WAS the subject: the comparison walked it and nothing
# else, so a field both artefacts carried but this tuple did not name was never
# compared. Measured at HEAD f72135409, that was not hypothetical -- the
# committed door and the committed ledger DISAGREED on `recon_saturation_band_days`
# ([-6, 483] vs [-6, 82]) and on `recon_saturation_caveat` (2,625 chars vs 821,
# the ledger still carrying the pre-D28 sentence), 2 of 19 shared fields, and
# this control returned ZERO violations because neither name is in here.
#
# Both prior guards pointed the wrong way to catch it: the SITE-lane ratchet
# asserts `declared <= compared` (it wedges when a field LEAVES) and
# `test_the_component_population_is_not_a_hand_picked_subset` measures coverage
# against the fields that moved in the 2026-08-17 incident -- all numeric. Each
# proves the subject has not SHRUNK; neither could ever ask whether the subject
# was the whole published surface in the first place.
#
# The subject is now DERIVED: every component the door and the ledger both
# carry. This tuple survives as the floor -- the fields that must be present on
# BOTH sides, so a door that stops carrying `universe_size` fires instead of
# silently shrinking its own subject to something it agrees with.
_DOOR_LEDGER_COMPONENTS = (
    "caught", "flagged_size", "missed", "truth_size", "universe_size",
    "n_negatives", "n_excluded", "n_false_flags",
    "false_flag_rate", "missed_failure_rate",
)


def _abbrev(value: object, limit: int = 160) -> str:
    """Render a side of a mismatch for a human. The caveat fields run to
    thousands of characters, and a violation nobody can read is a violation
    nobody acts on."""
    text = repr(value)
    if len(text) <= limit:
        return text
    return f"{text[:limit]}... ({len(text)} chars)"


_UNREADABLE = object()


def _read_json_file(path: Path) -> object:
    """Read a JSON file, or return the SENTINEL that makes it a violation.

    Never returns `{}` for an unreadable file: an empty dict compares equal to
    nothing and would make this control pass on the one state it must never pass
    on -- the artefact being gone (R15 fail-silent)."""
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, ValueError, UnicodeDecodeError):
        return _UNREADABLE


def measure_published_door_against_the_ledger(
    *,
    door_path: Optional[Path] = None,
    ledger_path: Optional[Path] = None,
    world_atom_id: Optional[str] = None,
) -> Dict[str, object]:
    """Read the served door and the ledger of record INDEPENDENTLY, from disk.

    Returns the comparison; it does not judge it. `check_*` below judges, so the
    numbers this prints on a publishing run are available to a reader even when
    the verdict is clean.
    """
    door_p = _DOOR_PAYLOAD_PATH if door_path is None else Path(door_path)
    ledger_p = _LEDGER_OF_RECORD_PATH if ledger_path is None else Path(ledger_path)
    atom = WORLD_ATOM_ID if world_atom_id is None else world_atom_id

    out: Dict[str, object] = {
        "door_path": str(door_p),
        "ledger_path": str(ledger_p),
        "world_atom_id": atom,
        "unavailable": [],
        "door_value": None,
        "ledger_gap": None,
        "door_generated_at": None,
        "ledger_measured_at": None,
        "compared": [],
        "mismatched": {},
    }
    unavailable: List[str] = out["unavailable"]           # type: ignore[assignment]

    door = _read_json_file(door_p)
    if door is _UNREADABLE:
        unavailable.append(
            f"the door payload at {door_p} is missing or unreadable -- an "
            "unavailable check is a FAILED check (R15), never a clean one"
        )
        door = None
    ledger = _read_json_file(ledger_p)
    if ledger is _UNREADABLE:
        unavailable.append(
            f"the ledger of record at {ledger_p} is missing or unreadable -- "
            "the door's figure is then attributable to nothing on disk"
        )
        ledger = None

    door_pair = None
    if isinstance(door, dict):
        pairs = door.get("coupled_gaps", {})
        pairs = pairs.get("pairs", []) if isinstance(pairs, dict) else []
        matches = [p for p in pairs
                   if isinstance(p, dict) and p.get("world_atom") == atom]
        if not matches:
            unavailable.append(
                f"the door payload carries no `{atom}` pair -- this atom's "
                "figure is published there and a door that has stopped "
                "carrying it is a failed read, not an agreement"
            )
        else:
            door_pair = matches[0]
            out["door_generated_at"] = door.get("generated_at")

    entry = None
    if isinstance(ledger, dict):
        candidate = ledger.get(atom)
        if not isinstance(candidate, dict):
            unavailable.append(
                f"the ledger of record carries no `{atom}` entry -- the door's "
                "figure is derived from an entry that is not there"
            )
        else:
            entry = candidate
            out["ledger_measured_at"] = entry.get("measured_at")

    if door_pair is None or entry is None:
        return out

    out["door_value"] = door_pair.get("value")
    out["ledger_gap"] = entry.get("gap")

    door_components = door_pair.get("components")
    ledger_components = entry.get("components")
    door_components = door_components if isinstance(door_components, dict) else {}
    ledger_components = (
        ledger_components if isinstance(ledger_components, dict) else {}
    )
    compared: List[str] = out["compared"]                 # type: ignore[assignment]
    mismatched: Dict[str, object] = out["mismatched"]     # type: ignore[assignment]
    # THE SUBJECT IS DERIVED FROM THE TWO ARTEFACTS, never from a hand-kept
    # list: every component both sides carry is compared, so a field cannot be
    # published unchecked merely by being absent from a tuple in this file.
    for name in sorted(set(door_components) & set(ledger_components)):
        compared.append(name)
        if door_components[name] != ledger_components[name]:
            mismatched[name] = {
                "door": door_components[name],
                "ledger": ledger_components[name],
            }
    # The floor, checked separately: a required field missing from either side
    # is not "nothing to compare", it is the subject eroding.
    out["required_missing"] = tuple(
        name for name in _DOOR_LEDGER_COMPONENTS
        if name not in door_components or name not in ledger_components
    )
    # RECORDED, NOT JUDGED (queued as a lead, SELF_INTERRUPT_DISCIPLINE): fields
    # the door publishes that the ledger of record does not carry at all. They
    # are unfalsifiable by construction -- there is no record to reproduce them
    # from -- but firing on them needs a ledger schema change outside this
    # atom's file_scope, so #37 measures them and does not judge them.
    out["door_only"] = tuple(
        sorted(set(door_components) - set(ledger_components)))
    return out


def check_published_door_reproduces_the_ledger(
    measured: Optional[Dict[str, object]] = None,
) -> List[str]:
    """Every figure the door serves for this pair must be the figure the ledger
    of record carries. Divergence is a VIOLATION whatever caused it."""
    m = (measure_published_door_against_the_ledger()
         if measured is None else measured)
    violations: List[str] = list(m.get("unavailable", []))   # type: ignore[arg-type]
    if violations:
        return violations

    atom = m.get("world_atom_id")
    door_value, ledger_gap = m.get("door_value"), m.get("ledger_gap")
    if door_value != ledger_gap:
        violations.append(
            f"`{atom}`: the door serves value {door_value!r} and the ledger of "
            f"record carries gap {ledger_gap!r} -- the published headline is "
            "not the measurement it is nominally derived from (door generated "
            f"{m.get('door_generated_at')!r}, ledger measured "
            f"{m.get('ledger_measured_at')!r}). This pair's entry is written by "
            "every process that runs the simulation, so a fixture book can "
            "stand in for the production one with nothing firing"
        )
    for name, sides in sorted(
            (m.get("mismatched") or {}).items()):          # type: ignore[union-attr]
        violations.append(
            f"`{atom}`.components.{name}: the door serves "
            f"{_abbrev(sides['door'])} and the ledger of record carries "
            f"{_abbrev(sides['ledger'])}"
        )

    # THE FLOOR. A required component absent from one side leaves the derived
    # subject quietly smaller, and a smaller subject agrees more easily -- the
    # erosion this control must never be able to green itself with.
    for name in (m.get("required_missing") or ()):         # type: ignore[union-attr]
        violations.append(
            f"`{atom}`.components.{name} is REQUIRED on both sides and is "
            "missing from the door, the ledger, or both -- it is therefore "
            "outside the comparison rather than agreeing with anything, and a "
            "subject that shrinks is how this control would come to pass by "
            "having less to check"
        )

    # VACUITY. A door pair and a ledger entry that share NO comparable component
    # make every assertion above true by having nothing to assert on -- the
    # shape this instrument's own leak witness shipped in until 2026-08-08.
    if not m.get("compared"):
        violations.append(
            f"`{atom}`: the door pair and the ledger entry share NO components "
            "at all -- this control compared nothing and must not report "
            "agreement on an empty set"
        )
    return violations


# ---------------------------------------------------------------------------
# THE CHECK-CALL CENSUS (R10 closure for the no-caller class, 2026-08-15)
# ---------------------------------------------------------------------------
# WHY THIS IS A CENSUS AND NOT A WIRING FIX. Hour #30 found a control on this
# instrument with no caller, added the missing call, and recorded the class
# CLOSED because "the grader has a caller on every publish". One Hour later
# `check_detection_interior_change_points` shipped with no caller either -- the
# THIRD instance, and 5 of this module's 15 `check_*` functions were unreachable
# from `main()` at the time. R10 forbids closing an absurdity-class defect at
# the instance: what closes it is a control that makes the whole class fail
# automatically, which is this one. It is itself called from `main()`, because a
# reachability census with no caller would be instance four.
#
# The rule it enforces has two tiers. Every `check_*` defined here must be
# CALLED from `main()` -- the run that publishes a figure is the run that must
# put that figure's declarations on trial. A check whose measurement is too
# expensive for every run may sit behind an opt-in flag, but only if it is
# DECLARED below with the flag that guards it and a reason: an undeclared
# conditional call is indistinguishable from a control quietly moved off the
# default path, which is the decay this exists to catch.
CHECKS_BEHIND_A_FLAG: Dict[str, Dict[str, str]] = {
    "check_published_figure_caveat_coverage": {
        "flag": "caveat_coverage",
        "reason": (
            "sweeps THREE knobs across all five published figures on three "
            "seeds -- a second full resolution grid on top of the two this run "
            "already pays for. Opt-in at the CLI, run unconditionally in "
            "tests/tools/test_couple_w2_11_d5.py."
        ),
    },
    "check_published_resolution_floor": {
        "flag": "resolution_floor",
        "reason": (
            "bisects each figure's own drift grid to a per-seed floor, which is "
            "a per-dimension sweep of its own. Opt-in at the CLI, run "
            "unconditionally in tests/tools/test_couple_w2_11_d5.py."
        ),
    },
    "check_detection_resolution": {
        "flag": "detection_reading_date",
        "reason": (
            "re-scores the triad ~25 times per book -- both reading dates swept "
            "for their smallest visible over-drift, plus the lower saturation "
            "edge -- which is a full drift grid of its own on top of the two "
            "this run already pays for (atom D26). Opt-in at the CLI, run "
            "unconditionally in tests/tools/test_couple_w2_11_d5.py."
        ),
    },
}


def measure_check_call_census(source: Optional[str] = None) -> Dict[str, object]:
    """Which `check_*` functions this module DEFINES, and which of them `main()`
    actually calls -- read off the AST, never off a hand-kept list.

    Returns `{"defined", "default_path", "behind_a_flag", "uncalled",
    "main_found"}`. `behind_a_flag` maps a check called ONLY inside an
    `if args.<flag>:` branch to the flags that guard it; a check called at least
    once unconditionally is on the default path however many guarded calls it
    also has.
    """
    src = inspect.getsource(sys.modules[__name__]) if source is None else source
    tree = ast.parse(src)
    defined = tuple(
        n.name for n in tree.body
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
        and n.name.startswith("check_")
    )
    mains = [n for n in tree.body
             if isinstance(n, ast.FunctionDef) and n.name == "main"]
    if not mains:
        return {"defined": defined, "main_found": False, "default_path": (),
                "behind_a_flag": {}, "uncalled": defined}

    # (flags, under_a_condition) per call site. BOTH halves matter: a call
    # reachable only inside `if <anything>:` is not on the default path even
    # when the condition names no flag -- `if False:` would otherwise read as a
    # wired control, which is this census's own fail-open.
    guards_by_call: Dict[str, List[Tuple[frozenset, bool]]] = {}

    def _flags(test: ast.expr) -> frozenset:
        out = set()
        for node in ast.walk(test):
            if (isinstance(node, ast.Attribute)
                    and isinstance(node.value, ast.Name)
                    and node.value.id == "args"):
                out.add(node.attr)
        return frozenset(out)

    def _walk(node: ast.AST, guards: frozenset, under_if: bool) -> None:
        for child in ast.iter_child_nodes(node):
            if isinstance(child, ast.If):
                inner = guards | _flags(child.test)
                for stmt in child.body:
                    _walk(stmt, inner, True)
                # The `else` branch runs when the flag is FALSE, so it is not
                # guarded BY that flag -- it inherits the enclosing guards only.
                for stmt in child.orelse:
                    _walk(stmt, guards, True)
                continue
            if isinstance(child, ast.Call) and isinstance(child.func, ast.Name):
                guards_by_call.setdefault(child.func.id, []).append(
                    (guards, under_if))
            _walk(child, guards, under_if)

    _walk(mains[0], frozenset(), False)
    default_path: List[str] = []
    behind: Dict[str, Tuple[str, ...]] = {}
    conditional: Dict[str, Tuple[str, ...]] = {}
    for name in defined:
        seen = guards_by_call.get(name)
        if not seen:
            continue
        if any(not under_if for _flagset, under_if in seen):
            default_path.append(name)
            continue
        flags = set().union(*(f for f, _u in seen))
        if flags:
            behind[name] = tuple(sorted(flags))
        else:
            conditional[name] = ()
    return {
        "defined": defined,
        "main_found": True,
        "default_path": tuple(default_path),
        "behind_a_flag": behind,
        "conditional_unflagged": tuple(sorted(conditional)),
        "uncalled": tuple(n for n in defined
                          if n not in default_path and n not in behind
                          and n not in conditional),
    }


def check_check_call_census(
    measured: Dict[str, object],
    register: Optional[Dict[str, Dict[str, str]]] = None,
) -> List[str]:
    """Put every `check_*` in this module on trial for being REACHABLE from the
    run that publishes (R10 closure, 2026-08-15). Returns violations."""
    register = CHECKS_BEHIND_A_FLAG if register is None else register
    out: List[str] = []
    defined: Sequence[str] = measured.get("defined") or ()      # type: ignore[assignment]
    # R15, both fail-open shapes on this control's own subject: a census over
    # no functions, or one that never found `main()`, reads exactly like a
    # module where every control is wired.
    if not defined:
        return ["the check-call census found NO `check_*` functions in this "
                "module -- an empty subject reads exactly like a fully wired "
                "one, and an unavailable check is a failed check (R15)"]
    if not measured.get("main_found"):
        return ["the check-call census could not find `main()` -- the caller "
                "every control is measured against is missing, so nothing was "
                "put on trial (R15: an unavailable check is a failed check)"]
    behind: Dict[str, Sequence[str]] = measured.get("behind_a_flag") or {}   # type: ignore[assignment]
    for name in measured.get("uncalled") or ():                 # type: ignore[union-attr]
        out.append(
            f"`{name}` is DEFINED in this module and called from NOWHERE in "
            "`main()` -- the run that publishes the figure does not put its "
            "declaration on trial, so the declaration can rot without anything "
            "saying so. This is the class R10 closed at the instance twice "
            "(Hours #30 and #31) before this census existed: wire it into "
            "`main()` beside its siblings, or declare it in "
            "`CHECKS_BEHIND_A_FLAG` with the flag that guards it")
    for name in measured.get("conditional_unflagged") or ():    # type: ignore[union-attr]
        out.append(
            f"`{name}` is called from `main()` only inside a conditional that "
            "names no `args.<flag>` -- there is no flag a reader could pass to "
            "make it run, so it is unreachable in every shape this census can "
            "see except one it cannot name (`if False:` reads exactly like a "
            "wired control otherwise)")
    for name, flags in sorted(behind.items()):
        entry = register.get(name)
        if entry is None:
            out.append(
                f"`{name}` is called from `main()` only inside "
                f"`if args.{'/'.join(flags)}:` and nothing declares why -- a "
                "control quietly moved off the default path is "
                "indistinguishable from one that was never wired, which is the "
                "decay this census exists to catch")
            continue
        if entry.get("flag") not in flags:
            out.append(
                f"`{name}` is declared to sit behind `--"
                f"{str(entry.get('flag')).replace('_', '-')}` and is actually "
                f"guarded by {sorted(flags)!r} -- the declaration has come "
                "apart from the code it describes")
        if not (entry.get("reason") or "").strip():
            out.append(
                f"`{name}` is declared off the default path with NO reason -- "
                "an undefended exemption is how an allowlist becomes a place to "
                "put controls that stopped running")
    for name in sorted(register):
        if name not in defined:
            out.append(
                f"`CHECKS_BEHIND_A_FLAG` declares `{name}` and this module "
                "defines no such check -- a declaration outliving its subject "
                "is a stale exemption nobody re-read")
        elif name in (measured.get("default_path") or ()):
            out.append(
                f"`CHECKS_BEHIND_A_FLAG` declares `{name}` off the default path "
                "and `main()` calls it unconditionally -- the exemption is "
                "false, and a false exemption is how a real one stops being "
                "read")
    return out


def _git_head() -> Optional[str]:
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    except Exception:
        return None


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--customers", type=int, default=4000)
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--write-ledger", action="store_true",
                    help="persist the measured gaps into coupled_gap_ledger.json")
    ap.add_argument("--coverage-residual", action="store_true",
                    help=("also score the all-DD counterfactual and print the "
                          "coverage-only residual (atom D20) -- builds a "
                          "SECOND population, so it is opt-in"))
    ap.add_argument("--coverage-residual-customers", type=int, default=800,
                    help="population size for --coverage-residual (default 800)")
    # THE TWO OPT-IN CONTROLS. Both are declared in `CHECKS_BEHIND_A_FLAG` with
    # the reason they are not on the default path, and the check-call census at
    # the end of this run fails if a control sits behind a flag nobody declared
    # -- an exemption that is not written down is indistinguishable from a
    # control that was never wired (2026-08-15, R10 closure).
    ap.add_argument("--caveat-coverage", action="store_true",
                    help=("also sweep every knob x every published figure and "
                          "put PUBLISHED_FIGURE_CAVEAT_CONTRACT on trial (atom "
                          "D32) -- a third full resolution grid, so it is "
                          "opt-in"))
    ap.add_argument("--resolution-floor", action="store_true",
                    help=("also bisect each published figure's own drift grid "
                          "for its resolution floor and put the declared "
                          "floors on trial (atom D33) -- a per-dimension sweep, "
                          "so it is opt-in"))
    ap.add_argument("--detection-reading-date", action="store_true",
                    help=("also score the detection dimension at BOTH reading "
                          "dates and put its resolution, its lower saturation "
                          "edge and the as_of contract that licenses the second "
                          "date on trial (atom D26) -- ~25 re-scores, so it is "
                          "opt-in"))
    args = ap.parse_args()

    result = measure(args.customers, seed=args.seed)
    stats = result["stats"]

    print("W2_11 <-> D5 coupled payment-belief-vs-truth scenario")
    print(f"  customers                 : {stats['n_customers']}")
    print(f"  periods/customer          : {stats['n_periods_per_customer']}")
    print(f"  cases (cust x period)     : {stats['n_cases']}")
    print(f"  as_of                     : {stats['as_of']}")
    print(f"  true failures (all chan.) : {stats['n_true_failures']}"
          f"  (DD {stats['n_true_dd_failures']}, non-DD {stats['n_true_non_dd_failures']})")
    print(f"  ever-flagged (belief)     : {stats['n_flagged_failures']}"
          f"  (non-DD leaked: {stats['n_flagged_non_dd_failures']})")

    # DETECTION is not a g0-normalised recall score any more (D11) -- it is a
    # BALANCED error over two directions, and printing it in the raw_gap/g0/GAP
    # shape is how the retired figure got read as "nearly perfect detection"
    # while half the company's flags were on invoices that had been paid. It
    # prints as both directions with their own denominators.
    print(f"  [detection] {format_detection_summary(result['detection'])}")
    print(f"              g0={result['detection'].g0} "
          f"(both degenerate strategies -- flag nobody AND flag everything)")
    # BELIEF is not a g0-normalised TV distance any more (D19) -- it is a
    # BALANCED per-case error, and printing it as a bare scalar is how the
    # retired figure got read as "7% of accounts mis-graded" by a number that
    # could not say WHICH accounts. Both directions print with their own
    # denominators.
    print(f"  [belief] {format_belief_summary(result['belief'])}")
    print(f"           g0={result['belief'].g0} (every severity-blind rule, "
          f"incl. right mix / wrong accounts)")
    r_mix: GapResult = result["belief_population_mix"]
    print(f"  [belief_population_mix] raw_gap={r_mix.raw_gap:.4f}  "
          f"g0={r_mix.g0:.4f}  GAP={r_mix.gap}")
    print(f"           {_belief_permutation_note(r_mix)}")
    # THE PERMUTATION CONTROL, printed every run rather than living only in the
    # test suite: a limit a reader has to go looking for is one they will read
    # past. Each row is the DECLARATION put on trial against a measurement.
    print("  [aggregate-scoring control] permute the company's per-case labels:")
    for dim, v in measure_permutation_sensitivity(result).items():
        verdict = ("BLIND to per-case assignment (declared, atom D19)"
                   if v["declared_aggregate_only"] else "per-case sensitive")
        print(f"           {dim:<10} agreement {v['agreement_before']:.4f} -> "
              f"{v['agreement_after']:.4f}, gap {v['gap_before']:.4f} -> "
              f"{v['gap_after']:.4f} ({'moved' if v['gap_moved'] else 'UNMOVED'})"
              f" -- {verdict}")
    # THE HEADLINE-DIRECTION CONTROL, printed every run for the same reason the
    # permutation control above is: a limit a reader has to go looking for is
    # one they will read past. Each row scores that dimension's own
    # indiscriminate degenerate through its own shipped scorer.
    print("  [headline-direction control] score each dimension's indiscriminate "
          "degenerate:")
    _hdc = measure_headline_direction_coverage(result)
    for dim, v in _hdc.items():
        if v["degenerate_strategy"] is None:
            print(f"           {dim:<22} TRUTH-CONDITIONED population "
                  f"(n={v['n_latency_population']}, truly-current in it: "
                  f"{v['n_truly_current_in_population']}) -- direction counted "
                  f"by `{v['covered_by']}`, which distinguishes: "
                  f"{v['cover_is_two_directional']}")
            continue
        verdict = ("counts BOTH directions"
                   if v["declared_counts_both_directions"]
                   else f"ONE-DIRECTIONAL, named debt: {v['debt_atom']}")
        print(f"           {dim:<22} perfect {v['perfect_gap']:.6f} -> "
              f"degenerate {v['degenerate_gap']:.6f} "
              f"({'distinguishes' if v['distinguishes'] else 'IDENTICAL'}, "
              f"{v['n_cases_changed']} cases changed) -- {verdict}")
    _hdc_violations = check_headline_direction_coverage(_hdc)
    print("           verdict: "
          + ("every declaration held" if not _hdc_violations
             else f"{len(_hdc_violations)} VIOLATION(S)"))
    for v in _hdc_violations:
        print(f"           !! {v}")
    # WHAT PRECISION IS THE READER ACTUALLY GIVEN (atoms D34/D35). Printed for
    # the reason every other control here is: a reader about to quote one of
    # these figures is exactly the reader who needs to know the smallest
    # difference it can show them -- and until Hour #17 the ageing answer was
    # read off one of its TWO render sites.
    _prec = measure_published_reading_precision(result=result)
    _sites = measure_component_render_sites()
    # ...AND PAST THIS PROCESS'S EDGE (atom D35, Expert Hour #19): the string
    # each figure's own declared renderer produces, and the Proof door's render
    # of the ledger carrier. Three of the five figures had no artefact-side site
    # of any kind before this walk existed.
    _reader = measure_reader_render_sites()
    print("           reader precision (D34/D35), per figure:")
    for dim in sorted(_prec):
        extra = [f"{k}@{d}dp" for k, d in _sites[dim]["sites"]]
        extra += [f"{k}@{d}dp" for k, d in _reader[dim]["sites"]]
        print(f"           {dim:<26} epsilon "
              f"{published_reading_epsilon(dim):g} "
              f"({published_reading_decimals(dim)}dp finest; renderer "
              f"{list(_prec[dim]['decimals'])}dp"
              + (f"; also {', '.join(extra)}" if extra else "")
              + f"; carrier quantised at "
              f"{_sites[dim]['carrier_quantum_decimals']}dp)")
    _walk_state = _reader["_walk"]
    print(f"           reader walk: door {_walk_state.get('available')}"
          f" (carriers {_walk_state.get('carriers')}, note verbatim "
          f"{_walk_state.get('note_verbatim')})")
    # THE ROW'S POPULATION (atom D40, Hour #27). Printed because a reader about
    # to quote one of these figures is exactly the reader who needs to know
    # which surfaces of the row were searched for it -- and until this Hour the
    # answer excluded every element the door renders without a class.
    _row = _walk_state.get("row_surfaces") or {}
    if _row.get("available"):
        _surf = _row["surfaces"]
        _moving = sorted(p for p, s in _surf.items()
                         if s["text_moves"] or s["attrs_moved"])
        print(f"           door row census (D40): {len(_surf)} elements, "
              f"{sum(1 for p in _surf if '.' not in p.rsplit('/', 1)[-1])} of "
              f"them carrying no class at all; {len(_moving)} move with the book:")
        for p in _moving:
            kind = (_DOOR_ROW_SURFACES.get(p) or {}).get("kind", "UNDECLARED")
            print(f"             {kind:<14} {p}"
                  + (f"  [{', '.join(_surf[p]['attrs_moved'])}]"
                     if _surf[p]["attrs_moved"] else ""))
    else:
        print(f"           door row census (D40): UNAVAILABLE "
              f"({_row.get('reason', 'the door stage did not run')})")
    # ...and the ROW's own population is put on trial here rather than only in
    # the suite (2026-08-15): `check_door_row_surfaces` was one of the five
    # controls this module defined and never called, so the census it grades
    # printed above with no verdict beside it.
    # AND THE WITHDRAWAL IS RE-DERIVED ON THE RUN THAT PUBLISHES, not only
    # inside the reader walk's retired branch (the door retirement, 2026-08-21).
    # `check_reader_render_sites` already calls it, so this is a second caller
    # rather than the only one -- deliberately: the withdrawal is a claim about
    # the SITE, and it stays true or false whether or not anybody happens to
    # walk the door on this run. A control reachable only through another
    # control's branch is one an option away from never running.
    _prec_violations = (
        check_published_reading_precision(
            _prec, published=published_dimensions(result))
        + check_component_render_sites(_sites)
        + check_reader_render_sites(_reader, _sites)
        + check_door_retirement_still_holds()
        + check_door_row_surfaces(_walk_state))
    # DE-DUPLICATED, order preserved: the retirement check has two callers by
    # design, and a violation counted twice would misreport the verdict line
    # below as two defects where the artefacts hold one.
    _prec_violations = list(dict.fromkeys(_prec_violations))
    print("           verdict: "
          + ("every declared reader precision held" if not _prec_violations
             else f"{len(_prec_violations)} VIOLATION(S)"))
    for v in _prec_violations:
        print(f"           !! {v}")
    # Ageing is NOT a g0-normalised score (D7) -- printing it in the same
    # raw_gap/g0/GAP shape as the other two is exactly how the old scalar got
    # read as one. Its three measures print with their units instead.
    print(f"  [ageing] {format_ageing_summary(result['ageing'])}")
    # Detection latency is not g0-normalised either -- it is an absolute mean in
    # days (D10). It prints with its counterfactual because the counterfactual
    # is the finding: the DD channel moves THIS and not the detection gap.
    print(f"  [detection_latency] {format_detection_latency_summary(result['detection_latency'])}")
    # THE GRID RESOLUTION (atom D23). Printed where the latency number is read,
    # for the reason the direction control is: a control living only in the test
    # suite is one a reader of the instrument's own output never meets -- and
    # this reader is exactly the one about to quote a latency in days.
    _oqg = measure_organ_query_grid_resolution(n_customers=300, seed=7)
    print("           organ-query grid resolution (D23), company detector "
          "drifted, world untouched:")
    for name, row in _oqg.items():
        step = ("" if row["one_day_report"] is None
                else f", a +1d company reads as {row['one_day_report']:+g}d")
        print(f"           {name:<26} blind to {row['unmoved']}, "
              f"sees {row['moved']}{step}")
        # The COLLAPSE is the residual after D23's reshape, and printing only
        # `unmoved` would show an empty list beside a reading that still cannot
        # tell two companies apart -- "blind to []" read as "blind to nothing".
        for (a, b), got in row["collapses"].items():
            print(f"           {'':<26} {a:+d}d and {b:+d}d COLLAPSE to "
                  f"{got['readings'][0]!r} (residual, atom "
                  f"{ORGAN_QUERY_GRID[name]['debt_atom']})")
    _oqg_violations = check_organ_query_grid_resolution(_oqg)
    print("           verdict: "
          + ("every declaration held" if not _oqg_violations
             else f"{len(_oqg_violations)} VIOLATION(S)"))
    for v in _oqg_violations:
        print(f"           !! {v}")

    # ...AND WHERE THAT REGISTER STOPS RESOLVING THE COMPANY AT ALL (atom D31).
    # The block above is read off the register's OWN declarations; this one is
    # read off a grid derived from the book, which is the only place a collapse
    # nobody declared can show up. Printed here for the D25 reason: a reader
    # about to quote either of these two readings needs its RANGE beside its
    # step, not just its step.
    _route_violations = check_counterfactual_knob_route()
    print("           knob route: "
          f"{len(COUNTERFACTUAL_KNOB_ROUTE)} counterfactual knob(s), each on a "
          "book-derived grid through the one saturation rule -- "
          + ("clean" if not _route_violations
             else f"{len(_route_violations)} VIOLATION(S)"))
    for v in _route_violations:
        print(f"           !! {v}")
    _oqs = measure_organ_query_grid_saturation(n_customers=300)
    for name, row in _oqs.items():
        entry = ORGAN_QUERY_GRID[name]
        print(f"           {name:<26} SATURATES below "
              f"{row['saturates_below']}d ({entry['saturation_atom_below']}) / "
              f"above {row['saturates_above']}d "
              f"({entry['saturation_atom_above']}), "
              f"{len(row['collapsed_runs'])} collapsed run(s) on the "
              f"{len(row['drifts'])}-point book-derived grid")
        if row["undefined_readings"]:
            print(f"           {'':<26} NO READING at "
                  f"{list(row['undefined_readings'])} -- population empty, "
                  "witnessed; an absent reading is not a resolved company")
    _oqs_violations = check_organ_query_grid_saturation(_oqs)
    print("           verdict: "
          + ("every declaration held" if not _oqs_violations
             else f"{len(_oqs_violations)} VIOLATION(S)"))
    for v in _oqs_violations:
        print(f"           !! {v}")

    # AND THE AXIS THE SWEEP ABOVE CANNOT REACH (atom D28). It takes ONE
    # `n_customers` and defaults it to 300 -- the draw size the declaration was
    # authored at -- so the only population it can fail on is the one that
    # produced the declaration. This one is predictor-only (no `score_triad`
    # call) and therefore affordable on the default path: 25 books in ~3s
    # against the ~100s the sweep above spends on one.
    _rba = measure_recon_band_population_axis()
    print(f"  [draw-size axis control] the saturation band over "
          f"{_rba['n_books']} books, draw sizes {list(_rba['n_customers'])} x "
          f"seeds {list(_rba['seeds'])}, predicted from each book:")
    print(f"           lower edge {list(_rba['lower_edges'])} "
          "(the closed form -(grace + 1) -- a bound, and the null control) / "
          f"upper edge {list(_rba['upper_edges'])} "
          f"across {_rba['upper_edge_range']} -- a DRAW, moving "
          f"{ {s: v for s, v in _rba['upper_spread_by_seed'].items()} } days "
          "per seed on the draw size alone")
    _rba_violations = check_recon_band_population_axis(_rba)
    print("           verdict: "
          + ("every declaration held" if not _rba_violations
             else f"{len(_rba_violations)} VIOLATION(S)"))
    for v in _rba_violations:
        print(f"           !! {v}")

    # AND THE AXIS NEITHER OF THE TWO ABOVE CAN REACH (atom D28, 2026-08-18).
    # The sweep takes one population and the draw-size axis varies `n_customers`
    # and the seed -- which is exactly the axis `collapsed_runs` is INVARIANT
    # along. It is false along the STRESS MIX instead: pinning the tier puts a
    # hole in `days_late`, and `k*` on a negative is `days_late - grace`, so a
    # hole there is a hole in the resolution. Predictor-only and therefore
    # affordable on the default path: 12 books against the ~100s one sweep
    # costs.
    _crs = measure_recon_collapsed_runs_stress_axis()
    print(f"  [stress-mix axis control] the collapsed runs over "
          f"{len(_crs['tiers'])} stress tiers x {len(_crs['seeds'])} seeds at "
          f"n={_crs['n_customers']}, predicted from each book:")
    for _tier in _crs["tiers"]:
        _row = _crs["by_tier"][_tier]
        print(f"           {_tier:9s} {_row['n_collapsed_runs']:3d} run(s), "
              f"baseline sits in {_row['run_at_origin']}, "
              f"{len(_row['split_boundaries'])} boundary(ies) split / "
              f"{_row['n_joined_boundaries']} joined vs the declaration"
              + ("  <- NULL CONTROL"
                 if _tier == _crs["null_control_tier"] else ""))
    _crs_violations = check_recon_collapsed_runs_stress_axis(_crs)
    print("           verdict: "
          + ("every declaration held" if not _crs_violations
             else f"{len(_crs_violations)} VIOLATION(S)"))
    for v in _crs_violations:
        print(f"           !! {v}")

    # THE DIMENSION RESOLUTION CONTROL (atom D25). Printed for the same reason
    # the two above are, and this one answers the question a reader of ANY of
    # these headlines is entitled to ask: how wrong does the company have to be
    # before this number notices?
    _ddr = measure_dimension_drift_resolution(n_customers=300)
    print("  [drift-resolution control] company holds the wrong payment terms "
          f"(world untouched), seeds {RESOLUTION_SEEDS}:")
    for dim, row in _ddr.items():
        entry = DIMENSION_DRIFT_RESOLUTION[dim]
        if not entry["in_causal_path"]:
            print(f"           {dim:<22} OFF the drift's path (organ reads "
                  f"failure events, not dating) -- moved by "
                  f"{entry['exercised_by']}: {row['exercised']}")
            continue
        print(f"           {dim:<22} blind to {row['unmoved']}, "
              f"sees {row['moved']}")
        # ATOM D28. The line above is read off a grid the register no longer
        # chooses; this one says where the reading stops telling two companies
        # apart at all, which is the question a reader quoting the gap has.
        if row["saturates_below"] is not None or row["saturates_above"] is not None:
            print(f"           {'':<22} SATURATES below "
                  f"{row['saturates_below']}d / above "
                  f"{row['saturates_above']}d on the "
                  f"{len(row['drifts'])}-point book-derived grid; "
                  f"{len(row['collapsed_runs'])} collapsed run(s) (atom "
                  f"{entry['saturation_atom']})")
        for (a, b), got in row["collapses"].items():
            print(f"           {'':<22} {a:+d}d and {b:+d}d COLLAPSE to "
                  f"{got['readings'][0]!r} (residual, atom "
                  f"{entry['debt_atom']})")
    _ddr_violations = check_dimension_drift_resolution(_ddr)
    print("           verdict: "
          + ("every declaration held" if not _ddr_violations
             else f"{len(_ddr_violations)} VIOLATION(S)"))
    for v in _ddr_violations:
        print(f"           !! {v}")

    # WHY THE DETECTION HEADLINE IS QUANTISED IN ITS INTERIOR (atom D28),
    # printed on THE RUN THAT PUBLISHES THE SENTENCE. Until 2026-08-15 this
    # measurement and its check had no caller anywhere outside the test suite,
    # while two shipped comments said the bands were "re-derived every run" by
    # it -- and the run that writes the caveat into the ledger ran every sibling
    # resolution check and not this one. The bands the caveat quotes are the
    # ones printed here, so a register that stopped describing the book now says
    # so where the number is read.
    _icp = measure_detection_interior_change_points(n_customers=300)
    _icp_entry = DIMENSION_DRIFT_RESOLUTION["detection"]
    print("  [interior-quantisation control] why the detection reading steps "
          f"where it does, seeds {RESOLUTION_SEEDS}:")
    print(f"           interior {_icp['interior_pairs']!r} adjacent pair(s); "
          f"the flagged set steps at {_icp['excluded_change_points']!r} on the "
          f"EXCLUDED band and at only "
          f"{_icp['counted_change_points']!r} on the two populations this "
          f"figure counts ({_icp['silent_set_moves']!r} silent set moves) "
          f"[declared {_icp_entry.get('interior_excluded_change_points')!r} / "
          f"{_icp_entry.get('interior_counted_change_points')!r} / "
          f"{_icp_entry.get('interior_silent_set_moves')!r}]")
    _icp_violations = check_detection_interior_change_points(_icp)
    print("           verdict: "
          + ("the declaration matches this book EXACTLY"
             if not _icp_violations
             else f"{len(_icp_violations)} VIOLATION(S)"))
    for v in _icp_violations:
        print(f"           !! {v}")

    # THE OFF-PATH DIMENSIONS' OWN GRADED BAND (atom D27). Until this ran, the
    # two lines printed "OFF the drift's path ... moved by
    # HEADLINE_DIRECTION_COVERAGE: True" and stopped -- a reader could not tell
    # from this output that the belief numbers had no measured resolution at
    # all. A control living only in the tests is one the reader about to quote
    # a belief gap never meets (the D25 rule).
    _own = measure_own_drift_resolution(n_customers=300)
    print("  [memory-resolution control] company holds the wrong DD/rail "
          f"failure lookback window (world untouched), seeds "
          f"{RESOLUTION_SEEDS}:")
    for dim, row in _own.items():
        entry = DIMENSION_DRIFT_RESOLUTION[dim]
        book = row["book"]
        print(f"           {dim:<22} blind to {row['unmoved']}, "
              f"sees {row['moved']} (atom {entry['own_debt_atom']})")
        # ATOM D28: the SAME shared rule the on-path lines above now print,
        # re-deriving D27's saturation edge from the readings alone. ATOM D29:
        # on a grid derived from the BOOK rather than from this register's own
        # claims, and BOTH edges are printed -- the low one existed all along
        # and no sparse grid could reach it.
        print(f"           {'':<22} saturates below "
              f"{row['saturates_below']}d (atom "
              f"{entry['own_saturation_atom_below']}) / above "
              f"{row['saturates_above']}d (atom "
              f"{entry['own_saturation_atom_above']}), "
              f"{len(row['collapsed_runs'])} collapsed run(s) on the "
              f"{len(row['drifts'])}-point book-derived grid [shared rule]")
        print(f"           {'':<22} book: {book['n_events']} failure events, "
              f"oldest {book['oldest_event_age_days']}d / youngest "
              f"{book['newest_event_age_days']}d vs a "
              f"{book['window_days']}d memory -> "
              + ("SATURATED, so every longer memory -- to infinity -- "
                 f"publishes ONE number ({book['headroom_days']}d headroom), "
                 f"and every memory of {book['amnesia_floor_window_days']}d or "
                 "less counts nothing and publishes another"
                 if book["saturated"] else "not saturated"))
    _own_violations = check_own_drift_resolution(_own)
    print("           verdict: "
          + ("every declaration held" if not _own_violations
             else f"{len(_own_violations)} VIOLATION(S)"))
    for v in _own_violations:
        print(f"           !! {v}")

    # THE AGEING RESOLUTION (atom D25), predicted from THIS run's own book and
    # printed beside the sweep it is checked against -- the reader about to
    # quote an ageing displacement is exactly who needs to know how wrong the
    # company would have to be for that number to move. The flat book beside it
    # is what makes the claim differential rather than an assertion.
    # Read back off the published components rather than re-measured here: what
    # the CLI prints is then literally the caveat the figure carries, and a
    # stamping that silently stopped happening cannot be papered over by the
    # printer recomputing it (the D22 stamping lesson).
    _ac = result["ageing"].components
    _res = {**_ac["ageing_resolution_book"],
            "over_ageing_days": _ac["ageing_resolution_days"]["over_ageing"],
            "under_ageing_days": _ac["ageing_resolution_days"]["under_ageing"]}
    _flat_recs, _fc, _fl, _flat_as_of = build_scenario(
        min(args.customers, 300), seed=args.seed, cycle_spread_days=1)
    _flat = measure_ageing_resolution(_flat_recs, _flat_as_of)
    print("  [ageing-resolution control] smallest company dating error this "
          "book can resolve, predicted from the population:")
    for label, r in (("this book (staggered)", _res), ("flat book", _flat)):
        print(f"           {label:<22} over-ageing {r['over_ageing_days']}d / "
              f"under-ageing {r['under_ageing_days']}d "
              f"({r['n_distinct_ages']} distinct ages over "
              f"{r['age_span_days']} days)")
    _res_violations = check_ageing_resolution(_res, _ddr)
    print("           verdict: "
          + ("prediction and drift sweep agree, target met"
             if not _res_violations
             else f"{len(_res_violations)} VIOLATION(S)"))
    for v in _res_violations:
        print(f"           !! {v}")

    # THE CONSTANTS THE SCENARIO IS BUILT FROM (atom D30), on the run that
    # publishes rather than in the suite alone -- the second of the five
    # controls this module defined and never called. Every band printed above is
    # a property of these values, so a census that has drifted off the book is a
    # reader being told the resolution of a scenario nobody is running.
    _cen_recs, _cen_c, _cen_l, _cen_as_of = build_scenario(
        min(args.customers, 300), seed=args.seed)
    # The CONSUMER is passed, not dropped: `_cen_c` is the company this run
    # scored, and printing the harness constant in the sentence that says "the
    # scored company's Nd memory" is the very defect repaired 2026-08-18.
    _cen = measure_scenario_constant_census(
        _cen_recs, _cen_as_of, window_days=_cen_c.dd_failure_window_days)
    print("  [scenario-constant census] the book these resolutions are "
          "properties of:")
    print(f"           {len(_cen['subject'])} constant(s) in the census "
          f"subject; book ages {_cen['measured_youngest_age_days']}-"
          f"{_cen['measured_oldest_age_days']}d vs the predicted band "
          f"(describes this book: {_cen['describes_this_book']}); the scored "
          f"company's {_cen['scored_company_window_days']}d memory has "
          f"{_cen['scored_company_headroom_days']}d headroom over the oldest "
          f"event (inert: {_cen['scored_company_is_inert']}, atom D27)")
    _cen_violations = check_scenario_constant_census(_cen)
    print("           verdict: "
          + ("every constant's declared role held" if not _cen_violations
             else f"{len(_cen_violations)} VIOLATION(S)"))
    for v in _cen_violations:
        print(f"           !! {v}")
    print("           edge-setting population: "
          f"{_cen['n_failure_events']} observed failure(s) spanning "
          f"{_cen['measured_failure_youngest_age_days']}-"
          f"{_cen['measured_failure_oldest_age_days']}d -- the band the belief "
          "edges are read from (describes this book: "
          f"{_cen['describes_this_books_failure_span']}); the invoice span "
          "above is a DIFFERENT and denser population")

    # WHERE THE SCORED COMPANY'S MEMORY CAME FROM (atom D27), on the run that
    # publishes. The census above says this constant sets no EDGE, which is
    # true and is not the whole of it: it is the ORIGIN the edges are measured
    # from, and it shadows a default the company organ chose for itself. Nothing
    # recorded what that shadowing costs until this block, which is the atom --
    # a design note standing in for a measurement.
    _swp = measure_scored_window_provenance(
        _cen_recs, _cen_as_of, window_days=_cen_c.dd_failure_window_days)
    print("  [memory-origin provenance] the scored company's "
          f"{_swp['harness_window_days']}d memory against the organ's own "
          f"shipped default of {_swp['organ_default_window_days']}d (derived "
          "from its signature, never hand-typed): divergence "
          f"{_swp['divergence_days']}d, is the organ's default: "
          f"{_swp['origin_is_organ_default']}")
    print("           never-forgets drift for this book: "
          f"{_swp['never_forgets_drift_days']}d "
          "(0 = the SCORED company already never forgets, so the published "
          "figure cannot tell it from one that keeps a recovered customer in "
          f"collections for ever); headroom {_swp['scored_headroom_days']}d")
    print(f"           shadowed organ defaults, derived from build_scenario's "
          f"AST: {sorted(_swp['shadows'])}")
    _swp_violations = check_scored_window_provenance(_swp)
    print("           verdict: "
          + ("every shadowed organ default declares its measured divergence"
             if not _swp_violations
             else f"{len(_swp_violations)} VIOLATION(S)"))
    for v in _swp_violations:
        print(f"           !! {v}")

    # WHAT THE RECENCY WINDOW ACTUALLY CONTRIBUTES TO THE TWO BELIEF FIGURES
    # (atom D27, exit criterion 4). The block above says where the scored
    # company's memory CAME FROM; this says what that memory is WORTH to the
    # published number -- the figure minus the never-forgets company's figure
    # on the same book. On the shipped origin it is 0.0, and that zero is the
    # atom. The probe column beside it is what lets this control fail here.
    _rc = measure_recency_contribution()
    print("  [recency contribution] the two belief figures minus the "
          "NEVER-FORGETS company's on the same book (n="
          f"{_rc['n_customers']}, seeds {list(_rc['seeds'])}, never-forgets "
          f"drift {_rc['never_forgets_drift_days']}, probe drift "
          f"{_rc['probe_drift_days']}):")
    for _d in sorted(_rc["dimensions"]):
        _row = _rc["dimensions"][_d]
        print(f"           {_d}: contribution "
              f"{[None if v is None else round(v, 7) for v in _row['contribution'].values()]}"
              f", probe {[None if v is None else round(v, 7) for v in _row['probe_contribution'].values()]}"
              f" (reader step {_row['epsilon']}); scored company already never "
              f"forgets: {_row['scored_already_never_forgets']}")
    _rc_violations = check_recency_contribution(_rc)
    print("           verdict: "
          + ("the published recency contribution is the measured subtraction "
             "and still moves with the company"
             if not _rc_violations else f"{len(_rc_violations)} VIOLATION(S)"))
    for v in _rc_violations:
        print(f"           !! {v}")

    # THE BELIEF EDGES' OWN POPULATION AXIS (atom D30, 2026-08-18). The two
    # resolution controls above are called with a hard `n_customers=300` at
    # their sole call site, so the only population the declared edges can fail
    # on is the one that produced them. This is the axis they cannot reach, and
    # it is affordable only because it calls no scorer.
    _bba = measure_belief_band_population_axis()
    print(f"  [belief-band population axis] {_bba['n_books']} books, "
          f"n={list(_bba['n_customers'])} x seeds {list(_bba['seeds'])}, "
          "predictor-only:")
    print(f"           above edge {list(_bba['above_edge_range'])} over "
          f"{len(_bba['above_edges'])} distinct value(s); below edge "
          f"{list(_bba['below_edge_range'])} over "
          f"{len(_bba['below_edges'])} distinct value(s)")
    print("           NULL CONTROL: invoice span "
          f"{[list(s) for s in _bba['invoice_spans']]} -- unmoved, so the "
          "sweep moves the sample and not the law")
    _bba_violations = check_belief_band_population_axis(_bba)
    print("           verdict: "
          + ("every declaration held" if not _bba_violations
             else f"{len(_bba_violations)} VIOLATION(S)"))
    for v in _bba_violations:
        print(f"           !! {v}")

    # AND THE AXIS'S OWN FLOOR, derived rather than read (2026-08-18). The six
    # rules above are all evaluated over the books the floor admits, so the
    # floor decides the verdict -- and until this ran it was a free literal no
    # mutation moved. On the default path, and it belongs there: it costs ~60
    # predictor books and it grades the block immediately above it.
    _bbf = measure_belief_axis_null_control_floor()
    _bbf_violations = check_belief_axis_floor_is_derived(_bbf)
    print(f"  [belief-axis floor] null control (invoice span "
          f"{list(_bbf['predicted_span'])}, from the constants alone) first "
          f"holds on every seed from n={_bbf['floor']} and holds above; probed "
          f"{list(_bbf['probe_range'])}")
    print("           verdict: "
          + ("the declared axis floor IS the derived one"
             if not _bbf_violations
             else f"{len(_bbf_violations)} VIOLATION(S)"))
    for v in _bbf_violations:
        print(f"           !! {v}")

    # AND EVERY OTHER AXIS'S FLOOR (2026-08-19). The block above grades the
    # floors it is handed; this grades WHICH AXES ARE HANDED TO IT, which is
    # the question that let the detection floor keep a free literal through
    # three consecutive repairs of that defect. On the default path for the
    # same reason the belief floor is: it costs ~2s of predictor books and a
    # coverage control nobody runs is a coverage control that is not there.
    _axf = measure_axis_null_control_floors()
    _axf_violations = check_axis_floors_are_derived(_axf)
    print(f"  [axis-floor population] {len(_axf)} declared draw-size "
          "axis(es), walked rather than enumerated: "
          + ", ".join(f"{k.split('[')[1].split(']')[0]} n>={v['floor']}"
                      for k, v in _axf.items()))
    print("           verdict: "
          + ("every declared axis floor IS its derived one"
             if not _axf_violations
             else f"{len(_axf_violations)} VIOLATION(S)"))
    for v in _axf_violations:
        print(f"           !! {v}")

    # OPT-IN: the caveat-coverage contract (atom D32). Declared in
    # CHECKS_BEHIND_A_FLAG with its reason -- a third full resolution grid.
    if args.caveat_coverage:
        _cc_measured = measure_published_figure_caveat_coverage(n_customers=300)
        _cc_violations = check_published_figure_caveat_coverage(_cc_measured)
        print("  [caveat-coverage control] every knob x every published "
              f"figure, seeds {RESOLUTION_SEEDS}: "
              + ("every declared caveat covered its knob"
                 if not _cc_violations
                 else f"{len(_cc_violations)} VIOLATION(S)"))
        for v in _cc_violations:
            print(f"           !! {v}")

    # OPT-IN: the per-figure resolution floors (atom D33). Declared in
    # CHECKS_BEHIND_A_FLAG with its reason -- a per-dimension bisection sweep.
    if args.resolution_floor:
        _rf_measured = measure_published_resolution_floor(n_customers=300)
        _rf_violations = check_published_resolution_floor(_rf_measured)
        print("  [resolution-floor control] smallest company error each "
              "published figure can resolve: "
              + ("every declared floor held" if not _rf_violations
                 else f"{len(_rf_violations)} VIOLATION(S)"))
        for v in _rf_violations:
            print(f"           !! {v}")

    # OPT-IN: the detection dimension's own reading date (atom D26). Declared in
    # CHECKS_BEHIND_A_FLAG with its reason -- ~25 re-scores of one book. Built
    # at the register's declared n=300 like its two siblings above, because the
    # bands it puts on trial were measured there and quoting them over the CLI's
    # `--customers` book would be publishing one population's limit against
    # another's figure.
    if args.detection_reading_date:
        _dr_records, _dr_consumer, _dr_ledger, _dr_as_of = build_scenario(
            300, seed=RESOLUTION_SEEDS[0])
        _dr_measured = measure_detection_resolution(
            _dr_records, _dr_consumer, _dr_as_of)
        _dr_violations = check_detection_resolution(_dr_measured)
        print("  [detection-reading-date control] smallest company terms error "
              f"the detection headline resolves: shipped `as_of` "
              f"+{_dr_measured['shipped_smallest_visible_over_drift']}d, own "
              f"reading date "
              f"+{_dr_measured['own_smallest_visible_over_drift']}d "
              f"({_dr_measured['own_as_of']}): "
              + ("the reshape held and no as_of-invariant figure moved"
                 if not _dr_violations
                 else f"{len(_dr_violations)} VIOLATION(S)"))
        for v in _dr_violations:
            print(f"           !! {v}")

    # THE CENSUS OF THE CONTROLS THEMSELVES (R10 closure, 2026-08-15). Three
    # `check_*` functions in this module shipped with no caller in three
    # consecutive Hours, each closed at the instance. This asks the question the
    # instance fixes could not: is EVERY control here reachable from the run
    # that publishes? It runs last because it grades the run above it, and it is
    # on the default path because a reachability census behind a flag would be
    # the fourth instance of the class it exists to close.
    _cnc = measure_check_call_census()
    _cnc_violations = check_check_call_census(_cnc)
    _cnc_flagged = ", ".join(
        "{} (--{})".format(name, flags[0].replace("_", "-"))
        for name, flags in sorted(_cnc["behind_a_flag"].items())) or "none"
    print(f"  [check-call census] {len(_cnc['defined'])} `check_*` control(s): "
          f"{len(_cnc['default_path'])} on every run, "
          f"{len(_cnc['behind_a_flag'])} behind a declared opt-in flag "
          f"[{_cnc_flagged}], "
          f"{len(_cnc['conditional_unflagged'])} conditional-undeclared, "
          f"{len(_cnc['uncalled'])} UNREACHABLE")
    print("           verdict: "
          + ("every control this module defines runs on a run that publishes"
             if not _cnc_violations
             else f"{len(_cnc_violations)} VIOLATION(S)"))
    for v in _cnc_violations:
        print(f"           !! {v}")

    # THE DOOR AGAINST THE LEDGER OF RECORD (H27 Expert Hour #33). Printed on
    # the run that publishes, because the reader entitled to know the served
    # figure is the measured one is the reader about to quote it. The two sides
    # are read from disk, so this reports on the artefacts as they stand right
    # now -- not on anything this process computed.
    _dvl = measure_published_door_against_the_ledger()
    _dvl_violations = check_published_door_reproduces_the_ledger(_dvl)
    print(f"  [door-vs-ledger control] served value {_dvl['door_value']!r} "
          f"(door generated {_dvl['door_generated_at']!r}) vs ledger of record "
          f"gap {_dvl['ledger_gap']!r} (measured {_dvl['ledger_measured_at']!r}); "
          f"{len(_dvl['compared'])} shared component(s) compared")
    # THE SUBJECT'S OWN EDGE (Hour #37), printed rather than left to the store:
    # fields the door publishes that the ledger has no record of are outside
    # this control by construction, and a reader entitled to the verdict is
    # entitled to what the verdict does not cover.
    if _dvl.get("door_only"):
        print(f"           NOT COVERED: the door also publishes "
              f"{list(_dvl['door_only'])!r}, which the ledger of record does "
              "not carry -- unfalsifiable here, there is no record to "
              "reproduce them from (measured, not judged)")
    print("           verdict: "
          + ("the door serves the measurement the ledger carries"
             if not _dvl_violations
             else f"{len(_dvl_violations)} VIOLATION(S)"))
    for v in _dvl_violations:
        print(f"           !! {v}")

    print(f"  allocation note: {result['notes']['allocation']}")

    # THE COVERAGE-ONLY RESIDUAL (atom D20). Printed beside the headline it
    # qualifies rather than left to the test suite: the claim that the belief
    # dimension's two sides differ ONLY in coverage is what makes that number a
    # measure of the wall, and a reader of this output is exactly who is
    # entitled to it. It builds a second population, so it is off by default at
    # the CLI's 4000-customer setting and sized separately.
    if args.coverage_residual:
        cov = measure_coverage_only_residual(
            n_customers=args.coverage_residual_customers, seed=args.seed)
        w = cov["witnesses"]
        print(f"  [coverage-only residual] counterfactual all-DD population, "
              f"n={cov['n_customers']}, VACUOUS={cov['is_vacuous']}")
        for dim, v in cov["residuals"].items():
            claim = "CLAIMS coverage-only" if v["claims_coverage_only"] else "exempt"
            share = ("" if v["memory_share"] is None
                     else f" memory_share={v['memory_share']:.6f}")
            print(f"      {dim:<24} {claim:<21} residual={v['residual']:.6f}"
                  f"{share} (on the scored book "
                  f"{v['gap_on_the_scored_book']:.6f})")
        print(f"      witnesses: coverage loss removed from the scored book "
              f"{w['coverage_loss_removed']} non-DD true failures; "
              f"counterfactual non-DD failures {w['cf_non_dd_failures']}; "
              f"error populations {w['cf_undercall_population']}/"
              f"{w['cf_overcall_population']}; exempt dimensions reading "
              f"non-zero {w['n_exempt_dimensions_nonzero']}")

    if args.write_ledger:
        measured_at = datetime.now(timezone.utc).isoformat()
        commit = _git_head()
        # ONE bare-keyed entry per pair -- the contract coupled_triad.gap_measured()
        # + the Proof door (_coupled_gaps) read. Do NOT write ::suffixed keys: they
        # are not map-coupled pairs, so the Proof door counts them as unmapped extras
        # and wedges the publish gate (the 2026-07-18 lesson). The headline is the
        # DETECTION gap (the core belief-vs-truth divergence -- the no-remittance
        # blind spot); the belief/ageing gaps ride inline in the note, and the full
        # per-dimension detail lives in the result's components for a reader.
        headline: GapResult = result["detection"]
        # DO NOT CLOBBER `det.note`, APPEND TO IT (H27 Expert Hour, 2026-08-09).
        # This branch used to overwrite the measured note with one sentence --
        # "the fraction of true payment failures the company NEVER OBSERVES
        # through the seam -- the no-remittance blind spot" -- which D10 measured
        # FALSE (n_undetected == 0 on seeds 7/11/23; the residual is detections
        # the company UN-made under oldest-first allocation) and which D11 then
        # made wrong a second way (the headline is a BALANCED error over two
        # directions, not a fraction of failures at all). Both callers write the
        # SAME bare `WORLD_ATOM_ID` key, so whichever ran last decided what the
        # Proof door showed: the live path's note was corrected on 2026-08-09 and
        # this offline sibling was left behind, publishing the refuted sentence
        # over the corrected one. The corrected description is `det.note`, built
        # from the measurement a few hundred lines above -- so the ledger gets
        # THAT, with the headline framing and the companions in front of it.
        headline.note = (
            "HEADLINE = the BALANCED DETECTION error of the W2_11 payment TRUTH "
            "vs D5's belief: the mean of missed_failure_rate (over the "
            "truly-failed) and false_flag_rate (over the never-flaggable), each "
            "on its own denominator, g0 = 0.5 for EVERY prevalence-blind rule "
            "including flagging everything (atom D11). It is NOT a fraction of "
            "failures the company never observes -- that description was "
            "measured false by D10 and is not what any figure here counts. "
            f"{format_detection_summary(headline)}. Companion per-dimension "
            f"gaps: {format_belief_summary(result['belief'])} "
            "[RESHAPED 2026-08-10, atom D19: the population-TV belief figure "
            "that used to sit here was permutation-invariant -- 'right mix, "
            "every individual wrong' scored what the real company scored -- and "
            "is now published as its own dimension, belief_population_mix "
            f"{result['belief_population_mix'].gap:.4f}, under the name it "
            "always measured]; "
            f"{format_detection_latency_summary(result['detection_latency'])}; "
            f"{format_ageing_summary(result['ageing'])}; allocation honestly "
            "dropped (metric-shape mismatch). ONE NAME, ONE NUMBER (atom D16, "
            "2026-08-09): the wrongful-dunning exposure is `false_flag_rate` "
            "above and NOTHING ELSE. Until D16 the ageing dimension published "
            "its `overstated_arrears_rate` under the same name over a "
            "population carrying no exclusion band, so one output block gave a "
            "reader two numbers 3.5x apart for one real-world quantity. Both "
            "dimensions now score the SAME never-flaggable population -- "
            "measured as the identical case set, not merely the same size -- "
            "and the ageing rate is renamed to what it measures: the ageing "
            "REPORT's overstatement AT `as_of`. The residual between them is "
            "belief-side and deliberate (detection is EVER-CHASED, because "
            "wrongful dunning is an event that happened to a customer; ageing "
            "is the `as_of` snapshot, because a misstatement is a fact about "
            "the report today), and ageing's cases were measured to be a "
            "STRICT SUBSET of detection's at seeds 7/11/23 and two grace "
            "windows. The declared relationship is held and measured by "
            "SHARED_QUANTITY_CONTRACT. R12: diagnostic, not "
            "a target. == THE MEASURED NOTE FOLLOWS == " + (headline.note or "")
        )
        ledger = write_gap_entry(
            WORLD_ATOM_ID, TWIN_ATOM_ID, headline,
            measured_at=measured_at, run_git_commit=commit,
        )
        print(f"  ledger written: {WORLD_ATOM_ID} -> gap={ledger[WORLD_ATOM_ID]['gap']}")


if __name__ == "__main__":
    main()

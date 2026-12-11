"""The company's own belief about how hard the market is competing for its book.

WHAT THIS REPLACES, AND WHY IT IS NOT A REFINEMENT OF IT.
`company/crm/market_conditions.market_conditions_multiplier(renewal_year)` is a ten-entry table
keyed on the calendar year. It was, until this module, the ONLY competitive-pressure signal
reaching any company churn estimate (`enriched_churn_estimate` lines 104/139,
`churn_model.estimate_passive_churn_probability`). A year lookup is structurally incapable of
responding to anything a rival does inside a year, and that was measured rather than argued:
`docs/staging/WORKER_FINDING_THE_LADDER_RESOLVES_THE_DEFENDING_MARKET_AND_THE_COMPANY_CANNOT_SEE_IT`
ran a chase-on/chase-off pair over one tree with identical book and seeds, found the world's own
churn probability moved at every rung (+0.7 to +4.5pp) and the company's `believed_p_leave`
bit-identical between the two worlds -- `max |ON - OFF| = 0.0`, not approximately zero.

`docs/design/COMPETITOR_FIELD_FRAME.md` §5 says a large persistent gap between belief and truth
is not itself a defect -- it is the expected signature of a real epistemic limit -- but that
"a defect is a gap that never moves in response to new observations". A constant cannot move in
response to anything. This module is the observation channel that makes the gap movable.

WHAT THE COMPANY IS ALLOWED TO SEE, and it is the whole design constraint. It cannot see the
rival's price, the rival's chase parameter, or the world's churn probability. It CAN see its own
book: how many renewals it priced, what it believed about each of them, and how many of those
customers subsequently left it for somebody else. That is the entire input here. A supplier
inferring competitive intensity from the gap between its own predicted and realised losses is
not a modelling convenience -- it is what a retention analytics function does, and it is the only
competitive signal that exists on the company side of the wall.

THE PRIOR IS KEPT AND UPDATED, NOT DISCARDED. The published DESNZ/Ofgem switching series is real
evidence and the company should not throw it away because it has seen thirty of its own renewals.
So the year table becomes the PRIOR and the company's realised experience is the LIKELIHOOD, and
they combine by precision weighting in log space:

    posterior = prior x ratio ** w,   w = V_prior / (V_prior + V_evidence)

Ratios compose multiplicatively, so the blend is geometric (log space), not arithmetic -- the
same argument `enriched_churn_estimate._apply_market_conditions` makes for working the multiplier
in survival space. With no observations V_evidence is infinite, w is 0, and the posterior IS the
prior: this module's no-evidence behaviour is byte-identical to the table it replaces, which is
what makes it a fail-soft rather than a fail-open.

NEITHER VARIANCE IS A NUMBER SOMEBODY PICKED, which is the point. V_prior is the dispersion the
published series itself shows across the ten years it covers -- if the true multiplier for this
book moved that much year to year in the national record, that is the scale on which this year's
value could differ from the published estimate. V_evidence is the delta-method variance of the
log of a binomial proportion at the realised sample size. Both are computed here from data
already in the repository. THE WEIGHTING IS ALSO THE BOUND: no clamp is applied to `ratio`,
because a wild ratio only arises at small n, and small n drives V_evidence up and w down by the
same mechanism. A ratio of 20 observed on one decision moves the multiplier by 20**0.36.

NO LOOK-AHEAD. Evidence is drawn only from renewal years STRICTLY EARLIER than the one being
priced. A company pricing a 2019 renewal in 2019 has not yet seen how 2019 closed. This costs
real resolution -- the first year of any run gets the prior and nothing else -- and it is not
negotiable: an estimate informed by its own outcome is not an estimate.

TWO BELIEFS OFF ONE LEDGER (2026-09-06, PB7). The same book that says how hard the market is
competing for it says how hard the market is competing for each PAYMENT CHANNEL within it, and
that second belief was a hardcoded coefficient until this. `payment_method_engagement_reading`
runs the identical prior-and-update rule against a different prior (its width from Ofgem's CIM
survey rather than the DESNZ year series) and a different slice of the same counters. It is one
ledger rather than two because arming, run scope and the departure wire are the parts that go wrong, and
a second copy of all three is a second place for them to go wrong silently.
"""
from __future__ import annotations

import math
import statistics
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Optional

from company.crm.market_conditions import (
    MARKET_SWITCHING_MULTIPLIER_BY_YEAR,
    market_conditions_multiplier,
)

#: Dispersion of the published multiplier series in log space, computed from the series itself
#: rather than asserted. This is the scale on which the company allows the truth for its OWN book
#: to differ from the national published figure for the year.
PRIOR_LOG_VARIANCE: float = statistics.pvariance(
    [math.log(m) for m in MARKET_SWITCHING_MULTIPLIER_BY_YEAR.values()]
)

#: THE WIDTH OF THE ENDING-TERM PRIOR, from the published per-window external move of each type
#: (`docs/market_research/switching_gradient_by_tariff_and_payment_what_the_record_can_grade.md`
#: §5a): Ofgem EFTC 2019's 6% in the 6 weeks after a fix ends, against Ofgem CMOC 2019's 1.5% in
#: 30 days off the default -- the LOWER published end of the fix-end:default ratio, so it shrinks
#: harder (F11). Two types a factor R apart each sit ln(R)/2 from a pooled belief. The prior's
#: centre is 1, the belief left as it was; only its width comes from the record.
_EFTC_FIX_END_EXTERNAL_SIX_WEEKS: float = 0.06
_CMOC_DEFAULT_EXTERNAL_THIRTY_DAYS: float = 0.015
ENDING_TERM_PRIOR_LOG_VARIANCE: float = (math.log(
    (1.0 - (1.0 - _EFTC_FIX_END_EXTERNAL_SIX_WEEKS) ** (30.0 / 42.0))
    / _CMOC_DEFAULT_EXTERNAL_THIRTY_DAYS) / 2.0) ** 2

#: Jeffreys/Anscombe continuity correction on the realised loss count. Without it a window in
#: which nobody left gives `log(0)` and a window in which everybody left gives zero variance --
#: both of which are FAIL-OPEN shapes (one refuses a real observation, the other believes an
#: unbelievable one with total confidence). 0.5/1.0 is the standard correction, not a tuning dial.
_CONTINUITY_SUCCESSES: float = 0.5
_CONTINUITY_TRIALS: float = 1.0

#: THE SHARE OF GUARD-PASSING RENEWALS HELD OUT TO LEARN THE SAVE RATE (2026-10-22), derived and
#: not picked: `docs/market_research/a_save_offer_against_the_switching_rules_and_the_seam.md` §9e.
#: BELIEF inputs, the company's own book on §12's run (prereg §13), graded by the holdout itself:
#: 83 offers in the one year the guard made them in volume, 34 of them lost, and an aggregate
#: break-even save rate (offer cost over belief x value protected) of 0.83. The offered loss rate
#: stands in for the holdout's, which is the lower of the two if offers save, so the share errs
#: larger -- towards learning (F11).
_SAVE_HOLDOUT_OFFERS_A_YEAR: int = 83
_SAVE_HOLDOUT_LOSS_RATE: float = 34 / 83
_SAVE_HOLDOUT_BREAK_EVEN_SAVE_RATE: float = 0.83
#: Two-sided 5% and 80% power, the published convention for sizing a two-arm comparison; not a
#: domain figure.
_SAVE_HOLDOUT_Z: float = 1.959964 + 0.841621
#: Two-sided 95%, the published convention for a confidence interval; not a domain figure. The
#: interval it sets on the save rate is Katz's log interval on the risk ratio (§9f).
_SAVE_RATE_INTERVAL_Z: float = 1.959964


def _quarter_start(quarter: str):
    import datetime as dt
    year, q = int(quarter[:4]), int(quarter[-1])
    return dt.date(year, 3 * (q - 1) + 1, 1)


@lru_cache(maxsize=1)
def published_regime_breaks() -> tuple[tuple[object, str], ...]:
    """The dates GB domestic retail changed regime, read from published series only, oldest first.

    The 12-06 K8 page s.3(b) names three, each visible in a series the company already reads: the
    cap's start (the first quarter `cap_ceiling_ex_vat` has a reading), and each quarter Ofgem's
    best-deal gap reaches or leaves zero (`save_offer._published_best_deal_gaps`), which is the
    crisis's start (2021-Q4) and fixes returning (2023-Q3) on today's commons. They are read, not
    listed here, so a commons correction moves them. No decay constant: inside a regime, closed
    years pool; across a break, nothing carries.
    docs/market_research/what_a_household_compares_a_fix_renewal_against_and_where_the_renewal_belief_learns_its_level_2026-12-06.md
    """
    from company.crm.save_offer import _published_best_deal_gaps
    from company.pricing.renewal_rate_chain import cap_ceiling_ex_vat
    gaps = _published_best_deal_gaps()
    breaks: list[tuple[object, str]] = []
    capped_before, positive_before = None, None
    for quarter in sorted(gaps):
        day = _quarter_start(quarter)
        capped = cap_ceiling_ex_vat("electricity", day, multi_register=False) is not None
        positive = gaps[quarter] > 0.0
        if capped_before is False and capped:
            breaks.append((day, f"the default tariff cap starts ({quarter})"))
        if positive_before is not None and positive != positive_before:
            breaks.append((day, f"the published best-deal gap {'leaves' if positive else 'reaches'} "
                                f"zero ({quarter})"))
        capped_before, positive_before = capped, positive
    return tuple(breaks)


def regime_window_start(renewal_year: int) -> tuple[Optional[int], str]:
    """The first renewal year whose closed renewals may inform a belief priced in `renewal_year`.

    The latest published break on or before 1 January of that year, and no later one: a company
    pricing a 2022 renewal can read 2021-Q4's gap, and nothing after. The ledger is keyed by
    renewal YEAR, so a break inside a year opens the window at the year after (that year's renewals
    straddle it, and are read by neither side). `(None, reason)` where no break precedes the year,
    and every closed year pools, as with the switch off.
    """
    import datetime as dt
    jan1 = dt.date(int(renewal_year), 1, 1)
    before = [(day, why) for day, why in published_regime_breaks() if day <= jan1]
    if not before:
        return None, f"no published regime break on or before {jan1}: every closed year pools"
    day, why = before[-1]
    first = day.year if (day.month, day.day) == (1, 1) else day.year + 1
    return first, f"window opens {first}: {why}"


def _regime_first_year(renewal_year: int) -> Optional[int]:
    """`regime_window_start`'s year where the active policy asks for it, else None (pool all)."""
    from company.policy.decision_policy import active_policy
    if not active_policy().renewal_belief_regime_window:
        return None
    return regime_window_start(renewal_year)[0]


def save_holdout_share(offers_a_year: float, loss_rate: float, break_even_save_rate: float) -> float:
    """The smallest holdout share at which one year's offers resolve the break-even difference in
    loss rate (`loss_rate x break_even_save_rate`) between held-out and offered renewals.

    The difference's variance is `h(1-h)/N x (1/s + 1/(1-s))`, least at s = 0.5. Where even 0.5
    cannot resolve it in a year, 0.5 is returned: the comparison then needs more than one year at
    any share, and the even split gets there soonest."""
    target = loss_rate * break_even_save_rate / _SAVE_HOLDOUT_Z
    spread = loss_rate * (1.0 - loss_rate)
    if offers_a_year <= 0 or target <= 0.0 or spread <= 0.0:
        return 0.5
    k = offers_a_year * target * target / spread  # the most 1/s + 1/(1-s) may be
    if k <= 4.0:
        return 0.5
    return (1.0 - math.sqrt(1.0 - 4.0 / k)) / 2.0


SAVE_HOLDOUT_SHARE: float = save_holdout_share(
    _SAVE_HOLDOUT_OFFERS_A_YEAR, _SAVE_HOLDOUT_LOSS_RATE, _SAVE_HOLDOUT_BREAK_EVEN_SAVE_RATE)


#: The salt of the blind holdout's coin (B8, 2026-11-21), drawn BEFORE treatment over every renewal
#: the retention desk considers, apart from the save-rate coin's and B8 L3's `holdout_arm`.
BLIND_RETENTION_HOLDOUT_COIN: str = "blind_retention_holdout"


def save_holdout_draws(account_id: str, event_date: str, share: float = SAVE_HOLDOUT_SHARE, *,
                       coin: str = "save_rate_holdout") -> bool:
    """The company's own coin for a renewal the retention guard would offer on: True holds it out.
    Seeded on the account and the roll date, so a re-run flips the same coin, and salted apart from
    B8's `holdout_arm` so the two coins are independent where both run. `coin` salts a second,
    independent draw at the same share (`BLIND_RETENTION_HOLDOUT_COIN`)."""
    import hashlib

    digest = hashlib.sha256(f"{coin}::{account_id}::{event_date}".encode()).digest()
    return int.from_bytes(digest[:8], "big") / 2 ** 64 < share


def log_space_update_weight(
    n: float, p_expected: float, prior_log_variance: float = PRIOR_LOG_VARIANCE
) -> float:
    """How much of the company's OWN experience to believe, against the published prior.

    `w = V_prior / (V_prior + V_evidence)`, with V_evidence the delta-method variance of the log
    of a binomial proportion at sample size `n`. Returns 0.0 -- believe the prior and nothing
    else -- for any window that cannot support a variance at all.

    THE VARIANCE IS EVALUATED UNDER THE NULL (at the PREDICTED rate), not at the realised one, and
    this was found by printing the table rather than by thinking about it. The Wald form --
    `(1 - p_observed) / (n * p_observed)` -- makes the WEIGHT co-vary with the ANSWER, and the
    result is NOT MONOTONE in the thing being observed: on 200 decisions predicting 0.30, observing
    30 losses gave a multiplier of 0.542 while observing ZERO gave 0.594. A belief that reads more
    competitive pressure from fewer departures is not a conservative belief, it is a broken one.
    Under the null the weight is a property of the sample size and the prediction alone, so the
    posterior is strictly increasing in realised losses -- which is the whole claim this channel
    makes. (This is the score-test convention rather than the Wald one, and the reason is the
    textbook reason: the Wald variance degenerates as the proportion approaches its bounds.)

    `prior_log_variance` IS A PARAMETER BECAUSE THERE IS MORE THAN ONE PRIOR (2026-09-06, PB7).
    The competitive-pressure channel's prior is the published year series and its dispersion is
    `PRIOR_LOG_VARIANCE`; the payment-method engagement channel's prior is Ofgem's CIM survey and
    its dispersion is across the METHODS that survey covers. Same rule, different published
    series -- and the rule lives in one function so a correction to it cannot reach one channel
    and miss the other, which is this project's most expensive recurring shape.
    """
    if n <= 0 or not 0.0 < p_expected < 1.0:
        return 0.0
    return log_space_weight_for_variance(
        (1.0 - p_expected) / (n * p_expected), prior_log_variance)


def log_space_weight_for_variance(
    v_evidence: float, prior_log_variance: float = PRIOR_LOG_VARIANCE
) -> float:
    """`V_prior / (V_prior + V_evidence)` for an evidence variance already composed by the caller.

    Split out for the engagement channel, whose ratio has two estimated ends and so two variance
    terms that add. Folding that sum back into an `n` and a `p` for `log_space_update_weight` is
    only exact when both ends share one predicted rate, and after 2026-09-29 they do not.
    """
    if not math.isfinite(v_evidence) or v_evidence <= 0.0:
        return 0.0
    return prior_log_variance / (prior_log_variance + v_evidence)


def precision_weighted_posterior(prior: float, ratio: float, weight: float) -> float:
    """`prior x ratio ** w` -- the geometric blend of a published prior and realised experience.

    Ratios compose multiplicatively, so the blend is in log space rather than arithmetic. At
    `weight = 0` this returns the prior exactly, which is what makes every no-evidence branch
    byte-identical to the published table.
    """
    return prior * (ratio ** weight)


@dataclass(frozen=True)
class PressureReading:
    """What the company believes about competitive pressure, and everything behind it.

    Carried whole rather than returned as a bare float because a belief whose provenance is not
    inspectable cannot be graded, and grading belief against truth is the coupled triad's
    entire subject. `basis` names WHY the reading is what it is, including every refusal.
    """

    renewal_year: Optional[int]
    prior: float
    multiplier: float
    basis: str
    decisions: int = 0
    observed_losses: int = 0
    expected_losses: float = 0.0
    ratio: Optional[float] = None
    weight: float = 0.0

    @property
    def moved_from_prior(self) -> bool:
        """Whether the company's own experience changed what it believes.

        False is a legitimate and frequent answer -- no closed years yet, or a book whose
        realised losses landed exactly where it predicted -- and it is reported rather than
        inferred, because "the belief did not move" and "the belief cannot move" are the two
        facts this whole module exists to tell apart.
        """
        return self.ratio is not None and self.weight > 0.0


@dataclass(frozen=True)
class EngagementReading:
    """What the company believes about how much ONE payment channel shops, and why.

    Same shape and same reasons as `PressureReading` above: a bare float cannot be graded against
    the truth, and `basis` names every refusal so a wrong refusal can be found.

    `factor` is RELATIVE TO THE COMPANY'S OWN BOOK, not an absolute switching rate -- it multiplies
    a churn estimate that already carries the book-wide competitive multiplier, so a book of
    average composition must come out unchanged and only the MIX may move the answer. That is the
    same normalisation the published prior carries (CIM rates over the CIM population base), which
    is what makes prior and likelihood the same quantity and therefore blendable at all.
    """

    payment_method: Optional[str]
    renewal_year: Optional[int]
    prior: float
    factor: float
    basis: str
    decisions: int = 0
    observed_losses: int = 0
    book_decisions: int = 0
    book_losses: int = 0
    #: Losses the company predicted on this channel, and across the book, BEFORE any engagement
    #: factor was applied. The ratio is taken against these rather than against head counts.
    expected_losses: float = 0.0
    book_expected_losses: float = 0.0
    ratio: Optional[float] = None
    weight: float = 0.0

    @property
    def moved_from_prior(self) -> bool:
        """Whether the company's own leavers changed what it believes about this channel.

        As with `PressureReading.moved_from_prior`, False is a legitimate answer and is reported
        rather than inferred: "our prepayment customers left at exactly the published rate" and
        "we have never been able to see which channel a leaver was on" are the two facts the
        payment-method half of this ledger exists to tell apart.
        """
        return self.ratio is not None and self.weight > 0.0


@dataclass
class CompetitivePressureLedger:
    """The company's closed renewal experience, by year.

    EXPLICIT STATE WITH A RUN SCOPE, never a bare module global -- the same rule
    `simulation.competitor_reference.CompanyPositionLedger` states for the world's side of this:
    a global would leak between runs and between tests and make a belief depend on the order
    tests happened to execute in.

    TWO COUNTERS PER YEAR AND NO PER-DECISION MATCHING. The ratio the company needs is
    realised losses over predicted losses across a population, and that is two aggregates. Asking
    for a per-account join would need an account key on both sides of a seam that does not carry
    one, and would buy nothing: the sum of the believed probabilities IS the predicted loss count.
    """

    decisions_by_year: dict[int, int] = field(default_factory=dict)
    expected_by_year: dict[int, float] = field(default_factory=dict)
    losses_by_year: dict[int, int] = field(default_factory=dict)
    #: Whether anything in this run has undertaken to REPORT departures to this ledger. See
    #: `arm_loss_reporting`. Until it has, the numerator is not zero -- it is absent.
    loss_reporting_armed: bool = False

    #: THE SAME TWO COUNTERS AGAIN, SPLIT BY PAYMENT CHANNEL (2026-09-06, PB7). Separate dicts
    #: rather than a field on a richer per-year record, because the book-wide counters above must
    #: keep counting every renewal INCLUDING the ones whose channel the CRM cannot resolve: the
    #: denominator of the base rate is the whole book, and dropping the unresolvable accounts from
    #: it would bias the base towards whichever channel happens to be easiest to read.
    decisions_by_method: dict[tuple[str, int], int] = field(default_factory=dict)
    losses_by_method: dict[tuple[str, int], int] = field(default_factory=dict)
    #: WHAT THE COMPANY WOULD HAVE PREDICTED WITHOUT THE ENGAGEMENT FACTOR, by year and by channel
    #: (2026-09-29, PB6 EH-1). The engagement channel learns observed over THIS, not over head
    #: counts. Its estimate already moves an account by arrears, bill shock and rate change, and
    #: all of those correlate with how the account pays. A raw per-channel rate would learn every
    #: one of them a second time and call the result "engagement". It is also not
    #: `expected_by_year`, which holds the POST-factor belief: learning against that would feed the
    #: factor back into its own evidence.
    expected_pre_by_year: dict[int, float] = field(default_factory=dict)
    expected_pre_by_method: dict[tuple[str, int], float] = field(default_factory=dict)
    #: A SECOND ARMING FLAG, AND IT IS NOT REDUNDANT WITH THE ONE ABOVE. `loss_reporting_armed`
    #: says departures reach this ledger; it says nothing about whether they arrive CARRYING A
    #: CHANNEL. A run that books every loss without one would leave `losses_by_method` empty while
    #: `decisions_by_method` filled, and the engagement channel would read "no prepayment customer
    #: has ever left us" off a wire that never carried the field -- the absence of an observation
    #: read as an observation of absence, which is the exact shape `arm_loss_reporting` was written
    #: for, one layer in. It is set by `observe_competitive_loss` itself the first time a departure
    #: arrives with a channel, so it cannot be armed by a site that does not actually supply one.
    method_loss_reporting_armed: bool = False
    #: B8 (2026-10-03): the company's own PRICE RESPONSE, learned the same way. Per
    #: (payment method, fuel, year): renewals, sum and sum-of-squares of the offer's gap to the
    #: published default, the believed P(leave) summed and summed against that gap, departures,
    #: and the gap summed over departures -- the sums `discovered_price_sensitivity.slope_reading`
    #: needs. A departure is attributed to its renewal through the company's OWN account id,
    #: which is what `pending_move_by_account` holds; it is not a crossing, the company knows its
    #: customers.
    slope_sums: dict[tuple[str, str, int], dict] = field(default_factory=dict)
    pending_move_by_account: dict[str, tuple[str, str, int, float]] = field(default_factory=dict)
    #: (2026-10-21) THE SAME OBSERVED-OVER-EXPECTED, SPLIT BY THE TERM NOW ENDING: a fix, a
    #: default-tariff stint, or a default stint entered by refusing our fix at an earlier roll
    #: (`churn_desk.ENDING_TERM_TYPES`). Per (type, year): renewals, the belief held on them BEFORE
    #: this conditioning, and how many of those accounts were then lost at a renewal. A loss is
    #: attributed to the account's latest roll through its own id, as B8 attributes a price move.
    ending_term_sums: dict[tuple[str, int], dict] = field(default_factory=dict)
    pending_ending_term_by_account: dict[str, tuple[str, int]] = field(default_factory=dict)
    #: (2026-11-18) THE BELIEF THE RETENTION CUTOFF READS, against what happened, per renewal year:
    #: renewals, the belief summed (AFTER any ending-term conditioning, because that is the number the
    #: cutoff compares), and losses at that renewal. Booked only while
    #: `retention_cutoff_reads_the_calibrated_belief` is on, so every standing run is untouched.
    #: `THE_VALUE_TEST_REDESIGN.md` §12e; knowledge §11g.
    cutoff_belief_sums: dict[int, dict] = field(default_factory=dict)
    pending_cutoff_by_account: dict[str, int] = field(default_factory=dict)
    #: (2026-10-22) THE SAME AGAIN, ASKED ONLY OF THE RENEWALS WE MADE A RETENTION OFFER ON: per
    #: (ending-term type, year), offers, the belief held at the roll, and how many of those accounts
    #: were lost at that renewal. What `retention_save_rate` reads.
    retention_offer_sums: dict[tuple[str, int], dict] = field(default_factory=dict)
    pending_offer_by_account: dict[str, tuple[str, int]] = field(default_factory=dict)
    #: (2026-10-22) The renewals the guard would have offered on and the company's coin held out,
    #: counted the same way. Once `save_holdout_armed`, `retention_save_rate` reads these against
    #: the offered sums and never against the belief.
    retention_holdout_sums: dict[tuple[str, int], dict] = field(default_factory=dict)
    pending_holdout_by_account: dict[str, tuple[str, int]] = field(default_factory=dict)
    save_holdout_armed: bool = False

    def arm_loss_reporting(self) -> None:
        """Declare that departures WILL be reported to this ledger for the rest of the run.

        THE DIFFERENCE BETWEEN "NOBODY LEFT" AND "NOBODY TOLD US", and this ledger got it wrong
        on its first live measurement (2026-08-28). `run_phase4c_on_phase2b.main` calls
        `run_phase2b()` without a `sim_interface`, so every `notify_churn` in the run loop sat
        behind `if sim_interface is not None` and none of them fired. (Those five guards, and
        the parameter itself, were deleted on 2026-08-29 — no caller ever passed one. The
        history stays here because it is why this method exists.) The ledger therefore
        accumulated a full denominator and an empty numerator, read `observed = 0` as evidence
        that the market had gone quiet, and COLLAPSED the company's churn belief across a run in
        which a sixth of the book actually left.

        That is the FAIL-OPEN shape in its purest form: the absence of an observation channel
        read as an observation of absence. It is also the flattering direction, which is how it
        nearly survived -- the belief moved a long way, the published over-prediction gap
        narrowed from 20.7-28.7pp to 1.1-14.9pp, and every one of those numbers was an artefact
        of a dead wire.

        So the numerator must be ARMED by the site that books into it, and an unarmed ledger
        refuses to update at all -- returning the published prior, which is exactly the behaviour
        that shipped before this module existed. Fail-soft, and it names its reason.
        """
        self.loss_reporting_armed = True

    def observe_renewal_decision(
        self,
        renewal_year: Optional[int],
        believed_p_leave: float,
        payment_method: Optional[str] = None,
        pre_factor_p_leave: Optional[float] = None,
    ) -> None:
        """Record that the company priced one renewal and what it believed about it.

        Called once per renewal from `churn_desk.estimate_renewal_churn` -- the company's single
        once-per-renewal belief site. NOT from `enriched_churn_estimate`, which the value arm's
        margin search calls dozens of times for one renewal while scoring candidate prices; a
        counter there would count the search, not the book.

        `payment_method` is booked for EVERY renewal that has one, including the passive rollers
        whose estimate never applies the engagement factor. The denominator the engagement channel
        needs is "renewals of accounts paying this way", not "renewals the factor was applied to" --
        restricting it to the latter would measure the wiring rather than the book.

        `pre_factor_p_leave` is the same belief with no engagement factor applied. When it is
        None, the belief never carried a factor, which is true of every passive roller and every
        account with no channel on record, so the two are the same number.
        """
        if renewal_year is None:
            return
        year = int(renewal_year)
        p = float(believed_p_leave)
        if not math.isfinite(p):
            return
        pre = p if pre_factor_p_leave is None else float(pre_factor_p_leave)
        pre = max(0.0, min(1.0, pre)) if math.isfinite(pre) else max(0.0, min(1.0, p))
        self.decisions_by_year[year] = self.decisions_by_year.get(year, 0) + 1
        self.expected_by_year[year] = self.expected_by_year.get(year, 0.0) + max(0.0, min(1.0, p))
        self.expected_pre_by_year[year] = self.expected_pre_by_year.get(year, 0.0) + pre
        if payment_method is not None:
            key = (str(payment_method), year)
            self.decisions_by_method[key] = self.decisions_by_method.get(key, 0) + 1
            self.expected_pre_by_method[key] = self.expected_pre_by_method.get(key, 0.0) + pre

    def observe_price_response(self, renewal_year: Optional[int], payment_method: Optional[str],
                               fuel: Optional[str], account_id: Optional[str],
                               own_move: Optional[float], believed_p_leave: float) -> None:
        """B8: book one renewal's own price move against what the company believed. Silent when
        any part is unknown: a move the company could not measure teaches it nothing."""
        if None in (renewal_year, payment_method, fuel, account_id, own_move):
            return
        p, x = float(believed_p_leave), float(own_move)
        if not (math.isfinite(p) and math.isfinite(x)):
            return
        p = max(0.0, min(1.0, p))
        key = (str(payment_method), str(fuel), int(renewal_year))
        sums = self.slope_sums.setdefault(
            key, {"n": 0, "sx": 0.0, "sxx": 0.0, "sp": 0.0, "spx": 0.0, "losses": 0, "loss_x": 0.0})
        sums["n"] += 1
        sums["sx"] += x
        sums["sxx"] += x * x
        sums["sp"] += p
        sums["spx"] += p * x
        self.pending_move_by_account[str(account_id)] = key + (x,)

    def observe_ending_term(self, renewal_year: Optional[int], ending_term_type: Optional[str],
                            account_id: Optional[str], believed_p_leave: float) -> None:
        """Book one renewal under the type of the term it ends, with the UNCONDITIONED belief, so
        the multiplier never learns from its own output. Silent when any part is unknown."""
        if None in (renewal_year, ending_term_type, account_id):
            return
        p = float(believed_p_leave)
        if not math.isfinite(p):
            return
        key = (str(ending_term_type), int(renewal_year))
        sums = self.ending_term_sums.setdefault(key, {"n": 0, "sp": 0.0, "losses": 0})
        sums["n"] += 1
        sums["sp"] += max(0.0, min(1.0, p))
        self.pending_ending_term_by_account[str(account_id)] = key
        # A new roll closes the last one's offer: a loss from here on is this renewal's, not that.
        self.pending_offer_by_account.pop(str(account_id), None)
        self.pending_holdout_by_account.pop(str(account_id), None)

    def observe_cutoff_belief(self, renewal_year: Optional[int], account_id: Optional[str],
                              believed_p_leave: float) -> None:
        """Book one renewal's belief as the retention cutoff reads it. Silent when any part is
        unknown. A later loss of the account is attributed here through its own id."""
        if renewal_year is None or account_id is None:
            return
        p = float(believed_p_leave)
        if not math.isfinite(p):
            return
        sums = self.cutoff_belief_sums.setdefault(int(renewal_year), {"n": 0, "sp": 0.0, "losses": 0})
        sums["n"] += 1
        sums["sp"] += max(0.0, min(1.0, p))
        self.pending_cutoff_by_account[str(account_id)] = int(renewal_year)

    def cutoff_belief_multiplier(self, renewal_year: Optional[int]) -> tuple[Optional[float], str]:
        """Observed over expected losses on the cutoff's own belief, whole book, over closed years.

        The same rule as `ending_term_multiplier` (Jeffreys-corrected, shrunk towards 1), with the
        year-series prior `PRIOR_LOG_VARIANCE`: what it corrects is the drift of the book's level
        from the years the belief learned on to the year it is read in. `(None, reason)` wherever
        there is nothing to learn from.
        """
        if renewal_year is None:
            return None, "no renewal year"
        if not self.loss_reporting_armed:
            return None, "departures are not being reported to this ledger"
        n, sp, losses = 0, 0.0, 0
        for year, sums in self.cutoff_belief_sums.items():
            if year < int(renewal_year):
                n += sums["n"]
                sp += sums["sp"]
                losses += sums["losses"]
        if n <= 0:
            return None, "no closed renewals booked against the cutoff's belief"
        if sp <= 0.0:
            return None, f"predicted zero losses on {n} closed renewals"
        ratio = ((losses + _CONTINUITY_SUCCESSES) / (n + _CONTINUITY_TRIALS)) / (sp / n)
        weight = log_space_update_weight(n, sp / n, PRIOR_LOG_VARIANCE)
        return precision_weighted_posterior(1.0, ratio, weight), (
            f"{losses} losses against {sp:.2f} predicted on {n} closed renewals: "
            f"ratio {ratio:.3f} at weight {weight:.2f} against the prior")

    def observe_retention_offer(self, renewal_year: Optional[int], ending_term_type: Optional[str],
                                account_id: Optional[str], believed_p_leave: float) -> None:
        """Book one retention offer under the type of the term it ends, with the belief the guard
        weighed it on. Booked after this roll's `observe_ending_term`, which clears any older offer
        for the account. Silent when any part is unknown."""
        if None in (renewal_year, ending_term_type, account_id):
            return
        p = float(believed_p_leave)
        if not math.isfinite(p):
            return
        key = (str(ending_term_type), int(renewal_year))
        sums = self.retention_offer_sums.setdefault(key, {"n": 0, "sp": 0.0, "losses": 0})
        sums["n"] += 1
        sums["sp"] += max(0.0, min(1.0, p))
        self.pending_offer_by_account[str(account_id)] = key

    def arm_save_holdout(self) -> None:
        """Declare that this run holds out renewals to learn the save rate. From here the save rate
        is read only against the holdout, and refuses until the holdout has closed renewals: an
        empty holdout is not a group nobody left."""
        self.save_holdout_armed = True

    def observe_retention_holdout(self, renewal_year: Optional[int], ending_term_type: Optional[str],
                                  account_id: Optional[str], believed_p_leave: float) -> None:
        """Book one renewal the guard would have offered on and the coin held out. Silent when any
        part is unknown, as `observe_retention_offer`."""
        if None in (renewal_year, ending_term_type, account_id):
            return
        p = float(believed_p_leave)
        if not math.isfinite(p):
            return
        key = (str(ending_term_type), int(renewal_year))
        sums = self.retention_holdout_sums.setdefault(key, {"n": 0, "sp": 0.0, "losses": 0})
        sums["n"] += 1
        sums["sp"] += max(0.0, min(1.0, p))
        self.pending_holdout_by_account[str(account_id)] = key

    def _closed_sums(self, sums_by_key: dict, ending_term_type: str,
                     renewal_year: int) -> tuple[int, float, int]:
        n, sp, losses = 0, 0.0, 0
        for (kind, year), sums in sums_by_key.items():
            if kind == ending_term_type and year < renewal_year:
                n += sums["n"]
                sp += sums["sp"]
                losses += sums["losses"]
        return n, sp, losses

    def _save_rate_against_holdout(self, ending_term_type: str,
                                   renewal_year: int) -> tuple[Optional[float], str]:
        """`(h - o) / h`: the holdout's loss rate minus the offered loss rate, as a share of the
        holdout's, both Jeffreys-corrected, never below 0. A share and not the bare difference,
        because the guard multiplies it by THIS household's belief: belief x (h - o)/h is the saves
        expected of one offer, and the per-customer ranking survives. Knowledge: §9e."""
        n_h, _, l_h = self._closed_sums(self.retention_holdout_sums, ending_term_type, renewal_year)
        n_o, _, l_o = self._closed_sums(self.retention_offer_sums, ending_term_type, renewal_year)
        if n_h <= 0 or n_o <= 0:
            return None, (f"no closed holdout and offered renewals ending a {ending_term_type} "
                          f"term to compare ({n_h} held out, {n_o} offered)")
        h = (l_h + _CONTINUITY_SUCCESSES) / (n_h + _CONTINUITY_TRIALS)
        o = (l_o + _CONTINUITY_SUCCESSES) / (n_o + _CONTINUITY_TRIALS)
        return max(0.0, (h - o) / h), (
            f"holdout lost {l_h} of {n_h} ({h:.3f}), offered lost {l_o} of {n_o} ({o:.3f}) "
            f"ending a {ending_term_type} term: difference {h - o:+.3f}")

    def retention_save_rate_interval(
        self, ending_term_type: Optional[str], renewal_year: Optional[int]
    ) -> tuple[Optional[tuple[float, float, float]], str]:
        """`((point, lower, upper), reason)` for the holdout's save rate `1 - o/h`, or `(None,
        reason)` wherever `retention_save_rate` would refuse. Not floored: a lower bound at or
        below zero is the interval including zero, and the guard reads it as such.

        The method is Katz's log interval on the risk ratio `o/h` (Katz et al., Biometrics 34,
        1978), on the same Jeffreys-corrected proportions as the point: `var(log o/h) =
        (1-o)/((n_o+1) o) + (1-h)/((n_h+1) h)`, at `_SAVE_RATE_INTERVAL_Z`. A save rate is one
        minus that ratio, so its bounds are one minus the ratio's. Knowledge: §9f."""
        if ending_term_type is None or renewal_year is None:
            return None, "no ending-term type or renewal year"
        if not self.loss_reporting_armed:
            return None, "departures are not being reported to this ledger"
        if not self.save_holdout_armed:
            return None, "no holdout: a save rate read against the belief has no interval"
        kind, year = str(ending_term_type), int(renewal_year)
        n_h, _, l_h = self._closed_sums(self.retention_holdout_sums, kind, year)
        n_o, _, l_o = self._closed_sums(self.retention_offer_sums, kind, year)
        if n_h <= 0 or n_o <= 0:
            return None, (f"no closed holdout and offered renewals ending a {kind} "
                          f"term to compare ({n_h} held out, {n_o} offered)")
        h = (l_h + _CONTINUITY_SUCCESSES) / (n_h + _CONTINUITY_TRIALS)
        o = (l_o + _CONTINUITY_SUCCESSES) / (n_o + _CONTINUITY_TRIALS)
        ratio = o / h
        spread = _SAVE_RATE_INTERVAL_Z * math.sqrt(
            (1.0 - o) / ((n_o + _CONTINUITY_TRIALS) * o)
            + (1.0 - h) / ((n_h + _CONTINUITY_TRIALS) * h))
        point = 1.0 - ratio
        lower, upper = 1.0 - ratio * math.exp(spread), 1.0 - ratio * math.exp(-spread)
        return (point, lower, upper), (
            f"holdout lost {l_h} of {n_h}, offered lost {l_o} of {n_o} ending a {kind} term: "
            f"save rate {point:+.3f}, 95% interval [{lower:+.3f}, {upper:+.3f}]")

    def retention_save_rate(
        self, ending_term_type: Optional[str], renewal_year: Optional[int]
    ) -> tuple[Optional[float], str]:
        """Of the offered accounts the belief expected to lose, the share the company kept, over
        closed years: `1 - observed / expected`, Jeffreys-corrected on the losses, never below 0.

        `(None, reason)` where there is nothing to learn from, and the caller keeps its standing
        guard so evidence can accrue. A belief that under-reads the offered tail reads here as a
        low save rate; only a holdout separates the two, and the error offers less (F11). Once
        `arm_save_holdout` has run, the rate is read against the held-out renewals instead
        (`_save_rate_against_holdout`), and the belief no longer enters it.
        Knowledge: `docs/market_research/a_save_offer_against_the_switching_rules_and_the_seam.md` §9.
        """
        if ending_term_type is None or renewal_year is None:
            return None, "no ending-term type or renewal year"
        if not self.loss_reporting_armed:
            return None, "departures are not being reported to this ledger"
        if self.save_holdout_armed:
            return self._save_rate_against_holdout(str(ending_term_type), int(renewal_year))
        n, sp, losses = self._closed_sums(
            self.retention_offer_sums, str(ending_term_type), int(renewal_year))
        if n <= 0:
            return None, f"no closed retention offers ending a {ending_term_type} term"
        if sp <= 0.0:
            return None, f"predicted zero losses on {n} closed {ending_term_type} offers"
        ratio = ((losses + _CONTINUITY_SUCCESSES) / (n + _CONTINUITY_TRIALS)) / (sp / n)
        return max(0.0, 1.0 - ratio), (
            f"{losses} losses against {sp:.2f} predicted on {n} closed {ending_term_type} "
            f"offers: observed over expected {ratio:.3f}")

    def ending_term_multiplier(
        self, ending_term_type: Optional[str], renewal_year: Optional[int]
    ) -> tuple[Optional[float], str]:
        """Observed over expected renewal losses for one ending-term type, over closed years.

        `(None, reason)` wherever there is nothing to learn from; the caller then leaves the
        belief as it was. The Jeffreys-corrected ratio is shrunk towards 1 by the ledger's own
        precision weighting, against `ENDING_TERM_PRIOR_LOG_VARIANCE`. Unshrunk, two closed 2016
        fix-ends set a 3.39 for all of 2017 in the run (prereg §11); the same rule at the same
        counts now reads about 1.1, and a type with a hundred closed renewals barely moves. A type
        the company has never lost anyone from still reads below 1, small but not zero.
        """
        if ending_term_type is None or renewal_year is None:
            return None, "no ending-term type or renewal year"
        if not self.loss_reporting_armed:
            return None, "departures are not being reported to this ledger"
        n, sp, losses = 0, 0.0, 0
        for (kind, year), sums in self.ending_term_sums.items():
            if kind == ending_term_type and year < int(renewal_year):
                n += sums["n"]
                sp += sums["sp"]
                losses += sums["losses"]
        if n <= 0:
            return None, f"no closed renewals ending a {ending_term_type} term"
        if sp <= 0.0:
            return None, f"predicted zero losses on {n} closed {ending_term_type} renewals"
        ratio = ((losses + _CONTINUITY_SUCCESSES) / (n + _CONTINUITY_TRIALS)) / (sp / n)
        weight = log_space_update_weight(n, sp / n, ENDING_TERM_PRIOR_LOG_VARIANCE)
        return precision_weighted_posterior(1.0, ratio, weight), (
            f"{losses} losses against {sp:.2f} predicted on {n} closed {ending_term_type} "
            f"renewals: ratio {ratio:.3f} at weight {weight:.2f} against the prior")

    def closed_slope_sums(self, payment_method: str, fuel: str, renewal_year: int) -> dict:
        """B8's sums for one channel and fuel over years STRICTLY before `renewal_year`, and on or
        after the regime window's first year when `renewal_belief_regime_window` is on."""
        out = {"n": 0, "sx": 0.0, "sxx": 0.0, "sp": 0.0, "spx": 0.0, "losses": 0, "loss_x": 0.0}
        first = _regime_first_year(renewal_year)
        for (method, f, year), sums in self.slope_sums.items():
            if (method == payment_method and f == fuel and year < renewal_year
                    and (first is None or year >= first)):
                for k in out:
                    out[k] += sums[k]
        return out

    def observe_competitive_loss(
        self, renewal_year: Optional[int], payment_method: Optional[str] = None,
        account_id: Optional[str] = None,
    ) -> None:
        """Record that one account left this supplier at a renewal, for a competitor.

        Only non-renewal departures reach here. A death or a house move is a loss of a customer
        and is NOT evidence about a rival, and counting it as one would make bereavement read as
        market pressure -- the caller (`SimInterface.notify_churn`) filters on its own `reason`.

        A departure that arrives WITH a payment channel arms the engagement numerator, and nothing
        else does. See `method_loss_reporting_armed` for why that arming cannot be a call the
        booking site makes separately.
        """
        if renewal_year is None:
            return
        year = int(renewal_year)
        self.losses_by_year[year] = self.losses_by_year.get(year, 0) + 1
        if payment_method is not None:
            key = (str(payment_method), year)
            self.losses_by_method[key] = self.losses_by_method.get(key, 0) + 1
            self.method_loss_reporting_armed = True
        if account_id:
            ending = self.pending_ending_term_by_account.pop(str(account_id), None)
            if ending is not None and ending in self.ending_term_sums:
                self.ending_term_sums[ending]["losses"] += 1
            cut_year = self.pending_cutoff_by_account.pop(str(account_id), None)
            if cut_year is not None and cut_year in self.cutoff_belief_sums:
                self.cutoff_belief_sums[cut_year]["losses"] += 1
            offered = self.pending_offer_by_account.pop(str(account_id), None)
            if offered is not None and offered in self.retention_offer_sums:
                self.retention_offer_sums[offered]["losses"] += 1
            held = self.pending_holdout_by_account.pop(str(account_id), None)
            if held is not None and held in self.retention_holdout_sums:
                self.retention_holdout_sums[held]["losses"] += 1
        # B8: the departure is booked against the price move of the renewal it left through.
        pending = self.pending_move_by_account.pop(str(account_id), None) if account_id else None
        if pending is not None:
            method, fuel, pyear, x = pending
            sums = self.slope_sums.get((method, fuel, pyear))
            if sums is not None:
                sums["losses"] += 1
                sums["loss_x"] += x

    def _closed_window(self, renewal_year: int,
                       first_year: Optional[int] = None) -> tuple[int, float, int]:
        """Decisions, predicted losses and realised losses over years strictly before this one,
        and from `first_year` on where one is given."""
        years = [y for y in self.decisions_by_year
                 if y < renewal_year and (first_year is None or y >= first_year)]
        n = sum(self.decisions_by_year[y] for y in years)
        expected = sum(self.expected_by_year.get(y, 0.0) for y in years)
        observed = sum(self.losses_by_year.get(y, 0) for y in years)
        return n, expected, observed

    def _closed_pre_expected(self, renewal_year: int) -> float:
        """Pre-factor predicted losses across the whole book, over closed years only."""
        return sum(v for y, v in self.expected_pre_by_year.items() if y < renewal_year)

    def _closed_method_window(
        self, payment_method: str, renewal_year: int
    ) -> tuple[int, float, int]:
        """Renewals priced, pre-factor losses predicted and losses realised on ONE channel.

        The same `y < renewal_year` rule as `_closed_window`, and for the same non-negotiable
        reason: a company pricing a 2019 renewal has not yet seen how 2019 closed for prepayment
        customers either.
        """
        n = sum(
            count for (method, y), count in self.decisions_by_method.items()
            if method == payment_method and y < renewal_year
        )
        expected = sum(
            value for (method, y), value in self.expected_pre_by_method.items()
            if method == payment_method and y < renewal_year
        )
        observed = sum(
            count for (method, y), count in self.losses_by_method.items()
            if method == payment_method and y < renewal_year
        )
        return n, expected, observed

    def reading(self, renewal_year: Optional[int]) -> PressureReading:
        """The company's competitive-pressure multiplier for a renewal in `renewal_year`.

        Every branch that declines to update names its reason in `basis`. A refusal that says why
        is how the refusal itself gets found to be wrong.
        """
        prior = market_conditions_multiplier(renewal_year)
        if renewal_year is None:
            return PressureReading(None, prior, prior, "no renewal year: prior only")

        if not self.loss_reporting_armed:
            # An empty numerator that nobody undertook to fill is not a quiet market.
            return PressureReading(
                int(renewal_year), prior, prior,
                "departures are not being reported to this ledger: prior only")

        year = int(renewal_year)
        first = _regime_first_year(year)
        n, expected, observed = self._closed_window(year, first)
        if n <= 0:
            return PressureReading(
                year, prior, prior,
                "no closed renewal years yet: prior only" if first is None else
                f"no closed renewal year since the regime window opened in {first}: prior only")
        p_expected = expected / n
        if p_expected <= 0.0:
            # The company predicted that nobody would leave. There is no ratio to take against
            # zero, and inventing one would make any single departure infinite evidence.
            return PressureReading(
                year, prior, prior,
                f"predicted zero losses on {n} closed decisions: no ratio available",
                decisions=n, observed_losses=observed, expected_losses=expected)

        p_observed = (observed + _CONTINUITY_SUCCESSES) / (n + _CONTINUITY_TRIALS)
        ratio = p_observed / p_expected
        weight = log_space_update_weight(n, p_expected)
        multiplier = precision_weighted_posterior(prior, ratio, weight)
        return PressureReading(
            year, prior, multiplier,
            f"{observed} realised losses against {expected:.2f} predicted "
            f"on {n} closed decisions" + ("" if first is None else f" since {first}"),
            decisions=n, observed_losses=observed, expected_losses=expected,
            ratio=ratio, weight=weight)

    def payment_method_engagement_reading(
        self,
        payment_method: Optional[str],
        renewal_year: Optional[int],
        *,
        prior: float,
        prior_log_variance: float,
    ) -> EngagementReading:
        """How much MORE this channel shops than the company's own book, prior updated by evidence.

        THE PRIOR IS A PUBLISHED SURVEY AND THE COMPANY OWNS A BOOK. Ofgem's CIM wave 6 is exactly
        what a real supplier reads and it is not thrown away, but a supplier with its own leavers
        does not keep quoting the national survey at its own customers: it measures ITS OWN
        switching rate by payment method and updates. Until it can, its belief cannot be WRONG,
        and the belief-vs-truth gap this project scores itself on has nothing to bite on.

        THE LIKELIHOOD IS OBSERVED/EXPECTED ON THE CHANNEL, OVER OBSERVED/EXPECTED ON THE BOOK, and
        until 2026-09-29 it was the channel's raw loss rate over the book's (PB6 Expert Hour, EH-1).
        That raw ratio is a MARGINAL. The estimate the factor multiplies already moves an account
        by arrears, bill shock and rate change, and those correlate with how an account pays: a
        prepayment account in arrears was made less likely to leave once by the churn desk and
        again by a factor that had learned the same correlation. Expected is the company's belief
        BEFORE the factor (`expected_pre_by_method`), so what is learned is only what the rest of
        the belief does not already explain. The book's own O/E is the normaliser because
        `factor` is relative to the book and the market-wide multiplier has already taken the
        book's level.

        THE BLEND IS `prior x (ratio / prior) ** w`, NOT `prior x ratio ** w`, and the second form
        is what shipped until the same date. `reading()` above can use the second form because its
        ratio is a RESIDUAL against a prediction that already contains the prior. This ratio is not
        a residual. It is its own estimate of the factor, so multiplying the prior onto it counted
        the prior twice. Printed before the fix: a book whose prepayment customers left at EXACTLY
        the published relative rate converged to 0.375 against a prior of 0.585
        (`docs/staging/done/WORKER_FINDING_THE_ENGAGEMENT_FACTOR_COUNTS_ITS_OWN_PRIOR_TWICE_*`).

        THE PRIOR IS STILL A MARGINAL, AND THAT IS A NAMED GAP RATHER THAN A FIXED ONE. CIM w6
        reports switching by payment method across the population. Nothing published conditions it
        on arrears, so prior and likelihood are not quite the same quantity. As the book grows, the
        weight moves toward the conditional reading, which is the direction that shrinks the error.

        THE PRIOR IS ALSO PER EXPOSURE AND THE FACTOR IS USED PER DECISION -- a second named gap.
        The factor multiplies the chance this account leaves AT THIS RENEWAL, so the ledger rightly
        counts closed renewal decisions. CIM w6 counts households that switched in six months,
        which is (decisions reached, relative) x (departure per decision, relative), and nothing
        published separates the two. So the caller centres the prior at 1.0 as a declared gap,
        with CIM's spread as its width, rather than at CIM's point applied as if it were the second
        factor alone (2026-09-30). The practitioner question that would move the centre is named
        in `enriched_churn_estimate.payment_method_engagement_reading`. This method takes the
        prior as a parameter and its blend is correct for any centre
        (`docs/staging/WORKER_FINDING_PB6_THE_ENGAGEMENT_FACTOR_IS_USED_PER_DECISION_*`).

        THE EVIDENCE VARIANCE HAS TWO TERMS because the ratio has two estimated ends:
        `(1 - p)/(n p)` at each end's own PREDICTED rate, the null convention
        `log_space_update_weight` documents, and the two are summed. The positive correlation
        between the slice and the book that contains it is IGNORED. That overstates the variance
        and so under-weights the company's own experience, which is the fail-soft direction.

        THE JEFFREYS CORRECTION IS ON THE OBSERVED RATE AT BOTH ENDS, as in `reading()`, so a
        channel nobody has left yet gives a small ratio rather than `log(0)`. It leaves a bias that
        shrinks as `1/n` and does not cancel when the two sample sizes differ. The alternative is
        `log(0)` on the first quiet channel, so the bias is the accepted cost.


        Every branch that declines to update names its reason, and the reasons are not
        interchangeable: "we have never seen a leaver's channel" and "our prepayment customers
        left at exactly the published rate" are the same number and opposite facts.
        """
        if payment_method is None:
            return EngagementReading(None, renewal_year, prior, prior,
                                     "no payment method on the record: prior only")
        method = str(payment_method)
        if renewal_year is None:
            return EngagementReading(method, None, prior, prior,
                                     "no renewal year: prior only")
        if not self.method_loss_reporting_armed:
            # A channel-less numerator that nobody undertook to fill is not a loyal channel.
            return EngagementReading(
                method, renewal_year, prior, prior,
                "departures are not being reported with a payment method: prior only")

        year = int(renewal_year)
        n_book, _post_factor_expected_book, observed_book = self._closed_window(year)
        expected_book = self._closed_pre_expected(year)
        n_method, expected_method, observed_method = self._closed_method_window(method, year)
        counts = dict(decisions=n_method, observed_losses=observed_method,
                      book_decisions=n_book, book_losses=observed_book,
                      expected_losses=expected_method, book_expected_losses=expected_book)
        if n_book <= 0 or n_method <= 0:
            return EngagementReading(
                method, year, prior, prior,
                f"no closed renewals on {method} yet ({n_method} of {n_book} book): prior only",
                **counts)
        if expected_method <= 0.0 or expected_book <= 0.0:
            # No departures were predicted, so there is nothing to divide by. Any ratio taken would
            # make a single leaver infinite evidence.
            return EngagementReading(
                method, year, prior, prior,
                f"predicted zero losses on {method} ({expected_method:.2f}) or across the book "
                f"({expected_book:.2f}): no ratio available",
                **counts)

        p_exp_method = expected_method / n_method
        p_exp_book = expected_book / n_book
        oe_method = ((observed_method + _CONTINUITY_SUCCESSES)
                     / (n_method + _CONTINUITY_TRIALS)) / p_exp_method
        oe_book = ((observed_book + _CONTINUITY_SUCCESSES)
                   / (n_book + _CONTINUITY_TRIALS)) / p_exp_book
        ratio = oe_method / oe_book
        v_evidence = sum(
            (1.0 - p) / (n * p) for n, p in ((n_method, p_exp_method), (n_book, p_exp_book))
            if 0.0 < p < 1.0
        )
        weight = log_space_weight_for_variance(v_evidence, prior_log_variance)
        factor = precision_weighted_posterior(prior, ratio / prior, weight)
        return EngagementReading(
            method, year, prior, factor,
            f"{observed_method} of {n_method} {method} renewals lost against "
            f"{expected_method:.2f} predicted before the channel, and {observed_book} of "
            f"{n_book} against {expected_book:.2f} across the book",
            ratio=ratio, weight=weight, **counts)


_ACTIVE_LEDGER: ContextVar[Optional[CompetitivePressureLedger]] = ContextVar(
    "active_competitive_pressure_ledger", default=None
)


def active_pressure_ledger() -> Optional[CompetitivePressureLedger]:
    """The ledger the CURRENT RUN is accumulating into, or None outside any run.

    None is the honest answer and it is load-bearing: a caller with no run scope has observed
    nothing, so it gets the published prior and exactly today's behaviour. Defaulting to a shared
    module-level ledger instead would let one test's book inform another test's belief.
    """
    return _ACTIVE_LEDGER.get()


@contextmanager
def pressure_ledger_scope(ledger: Optional[CompetitivePressureLedger] = None):
    """Run a block with a fresh (or supplied) competitive-pressure ledger active.

    Resets on exit including on exception, so a failed arm cannot contaminate the arm it is being
    compared against -- which on an A/B whose whole subject is a between-arm difference would not
    be a leak but a fabricated result.
    """
    ledger = ledger if ledger is not None else CompetitivePressureLedger()
    token = _ACTIVE_LEDGER.set(ledger)
    try:
        yield ledger
    finally:
        _ACTIVE_LEDGER.reset(token)


def derived_market_pressure_multiplier(renewal_year: Optional[int]) -> float:
    """The company's competitive-pressure multiplier -- the drop-in for the year table.

    This is what every churn estimate now scales by. Outside a run scope it returns the published
    year value unchanged, so nothing that does not opt in can observe a difference.
    """
    ledger = active_pressure_ledger()
    if ledger is None:
        return market_conditions_multiplier(renewal_year)
    return ledger.reading(renewal_year).multiplier

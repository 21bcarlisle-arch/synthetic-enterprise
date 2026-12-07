"""Meter-read arrival/estimation/failure model (Phase 3, docs/design/
CORE_FIDELITY_PHASES.md item 1 -- the highest-priority gap in the Phase 1
unhappy-path audit: "settlement records are treated as always-available and
always-accurate; nothing models a read arriving late, failing to arrive, or
being estimated").

Real UK domestic/SME billing does not have instant, perfect access to a
customer's true consumption at bill-generation time. Two very different
physical channels feed a supplier's billing engine:

- Smart meters (SMETS1/2) transmit HH data automatically over the DCC's WAN
  -- but a real, DESNZ-published minority are not communicating in any given
  quarter (WAN/loss-of-signal, sometimes reported as meters "operating in
  traditional mode") and fall back to the traditional path below for that
  period.
- Traditional meters have no automatic channel at all: the supplier only
  gets an actual read when the customer self-submits one or a periodic
  meter-read visit happens. Absent that, the bill is ESTIMATED from the
  customer's own trailing consumption history -- a real technique ("based
  on your previous usage"), not a simulation shortcut.

This module produces the read EVENT: delay, and actual-vs-estimated status.
It does not make the estimate. Estimating an unread period is the supplier's
own work (`company/billing/unread_month_estimate.py`, D48 slices 3-4). Phase 4
(UK-compliant bill artefact) will render the resulting flag on the bill
document; this module does not alter settlement-based revenue recognition
(docs/staging/done/Bill_instructions_and_discovery.md already closed that
financial-correctness scope -- Phase 4's own text: "this phase is purely
about the document a customer would see, not the numbers behind it").

Anchors: docs/market_research/ASSUMPTIONS.md "Meter-Read Arrival Delay,
Estimation & Failure" table (discovery-agent, 2026-07-08, full detail in
docs/market_research/meter_read_latency_estimation_2026.md):
- DESNZ Q4 2024 Smart Meters Statistics Report: ~10% of *installed* smart
  meters are not operating in smart mode ("traditional mode", WAN/DCC
  loss-of-signal) -- a single blended figure (elec 4.7% / gas 9.1% of all
  meters; the module does not fuel-differentiate this, a documented
  simplification since the upstream smart-meter-penetration curve this
  module reuses, saas/smart_meter_rollout.py, is itself segment- not
  fuel-keyed).
- Traditional-meter actual-read cadence: mechanism confirmed (self-read
  submission / periodic supplier visits, ~6-monthly industry practice per
  Citizens Advice consumer guidance) but the precise Ofgem SLC 21A cadence
  text could not be independently fetched -- ⚠ unverified precise number,
  flagged honestly rather than presented as confirmed (Anchored-noise law).
- Back-billing 12-month rule (Citizens Advice, confirmed): a supplier
  cannot bill for energy used more than 12 months ago unless a timely bill
  was issued and left unpaid. It is the COMPANY's rule
  (company/billing/back_billing.py), not physics: the world no longer forces
  a read after 12 estimated months (W2_36, below).

READ ABSENCE PERSISTS (W2_36, 2026-10-05). A read-exposed household
(traditional, or smart in traditional mode this month) belongs for life to
one of two classes, drawn once from its id: a small HARD-TO-READ class read
about once in four years, and the rest, read memorylessly at the rate that
reproduces the published 12-month no-read share. Both the class share and the
target are read from docs/market_research/assumption_toggles.yaml (Q2,
director's ruling 2026-10-05), never typed here. The previous process -- an
independent 1/6 a month and a forced read at 12 -- could not leave anyone
unread past 13 months (Elexon RF leaves 3% of NHH energy unread at 14 months),
so the 12-month back-billing limit could never bind; and its 12-month no-read
share (0.048 measured) was an artefact of that cap. The derivations
(the Elexon curve is near-memoryless, pi <= 0.04, and 21BA-barred revenue is
invariant in pi) are in practitioner_questions_as_assumption_toggles.md Q2.

SMART MODE IS A STATE (W2_36, 2026-10-07). A smart meter not in smart mode
stays so for the account's life, at the register's share
(q6_smart_not_in_smart_mode_share) split by fuel as DESNZ splits it
(2026-10-26), and its household is read like a traditional one -- by the two
classes above. Drawn afresh each month, as
before, a smart home could never go a year unread.

Deterministic dispatch: `random.Random(f"meterread_{occasion}_{period_end}")`, where the
occasion is the leg's own id, or for a dual home's gas leg usually its household's
(`read_occasion_id`, 2026-11-13), matching simulation/feedback_survey.py's convention.
"""
from __future__ import annotations

import dataclasses
import datetime as dt
import functools
import math
import os
import random
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import yaml

from simulation.household import household_of

ASSUMPTION_TOGGLES_PATH = (
    Path(__file__).resolve().parent.parent / "docs" / "market_research" / "assumption_toggles.yaml")


@functools.lru_cache(maxsize=4)
def _toggle_rows(text: str) -> list:
    # Keyed on the file's TEXT, not its path: a run asks ~260 times and the parse was 45 s of
    # one, while an edited file or a test's own register still parses afresh. Callers only read.
    return yaml.safe_load(text)["toggles"]


def assumption_toggle(toggle_id: str, setting: str = "default") -> float:
    """One setting (`default`, `low` or `high`) of a registered assumption toggle."""
    rows = _toggle_rows(ASSUMPTION_TOGGLES_PATH.read_text())
    for row in rows:
        if row["id"] == toggle_id:
            return float(row[setting])
    raise KeyError(f"{toggle_id} is not in {ASSUMPTION_TOGGLES_PATH.name}")


def assumption_toggle_or_gap(
        toggle_id: str, setting: str = "default") -> tuple[Optional[float], Optional[str]]:
    """(value, None), or (None, the row's `default_reason`) when the register holds a GAP there.
    `assumption_toggle` raises on a null, which is right for a row nobody expects to be empty."""
    rows = _toggle_rows(ASSUMPTION_TOGGLES_PATH.read_text())
    for row in rows:
        if row["id"] == toggle_id:
            if row[setting] is None:
                return None, " ".join(str(row.get("default_reason") or "GAP").split())
            return float(row[setting]), None
    raise KeyError(f"{toggle_id} is not in {ASSUMPTION_TOGGLES_PATH.name}")


# --- Anchors (docs/market_research/ASSUMPTIONS.md, 2026-07-08) -------------

# Share of installed smart meters not in smart mode (register
# q6_smart_not_in_smart_mode_share; DESNZ Q4 2024 ~10%, Ofgem 2-15% by supplier).
# Blended elec/gas -- see module docstring. A STATE the meter holds
# (`is_not_in_smart_mode`), not a fresh draw each month.
SMART_METER_NOT_COMMUNICATING_RATE = assumption_toggle("q6_smart_not_in_smart_mode_share")

# The register's share is the domestic blend; DESNZ gives each fuel's own (Q4 2024, domestic, of
# smart meters: electricity 1.4m of 20.5m, gas 2.2m of 15.5m, both 3.6m of 36.0m;
# meter_read_latency_estimation_2026.md s.1). A gas meter's reads leave through the electricity
# meter's comms hub, so gas fails more often. Held as each fuel's odds ratio to the blend, so the
# default reproduces DESNZ's 6.8% and 14.2%, a sweep of the register row moves both fuels, and 0
# and 1 stay none and all for each (a plain ratio sent gas past 1 and left electricity at 68%
# where the row said every meter). That the gap is a constant odds ratio across levels is a
# modelling choice, not a published finding: DESNZ publishes the one level.
def _odds(share: float) -> float:
    return share / (1.0 - share)


# DESNZ Q4 2024 smart meter statistics, domestic: (not in smart mode, installed), millions, per fuel.
_DESNZ_TRADITIONAL_MODE_MILLIONS = {"electricity": (1.4, 20.5), "gas": (2.2, 15.5)}
_DESNZ_BLEND = 3.6 / 36.0
SMART_MODE_FUEL_ODDS_RATIO = {fuel: _odds(out / of) / _odds(_DESNZ_BLEND)
                              for fuel, (out, of) in _DESNZ_TRADITIONAL_MODE_MILLIONS.items()}


def not_in_smart_mode_share(commodity: str = "electricity") -> float:
    """The share of this fuel's smart meters in traditional mode, at the register's level."""
    level = SMART_METER_NOT_COMMUNICATING_RATE
    if level >= 1.0:
        return 1.0
    odds = _odds(level) * SMART_MODE_FUEL_ODDS_RATIO[commodity]
    return odds / (1.0 + odds)


# How fast such a meter returns to smart mode is NOT ESTABLISHED: DESNZ and Ofgem
# publish the stock, not transitions, and the 90-day repair duty starts in 2026,
# after the window (read_access_and_theft_duties.md gap 9). So the state is held for
# the life of the account rather than given an invented exit rate.

# Automatic smart-meter transmission delay: near-real-time (WAN + DCC
# processing), a small number of days at most.
SMART_METER_DELAY_MEAN_DAYS = 1.5

# Manual/self-read submissions take materially longer to reach billing than
# an automatic smart transmission.
TRADITIONAL_DELAY_MEAN_DAYS = 9.0

# Bill-generation cutoff: a read arriving within this many days of period-end
# counts as "on time" for this bill; later than that, the bill is estimated
# and corrected once the read does arrive. Matches the delivery-lag window
# Phase 3 item 3 adds around issue_date.
READ_CUTOFF_DAYS_AFTER_PERIOD_END = 5

# Share of read-exposed households in the hard-to-read class (register
# q2_persistent_unread_share; swept 0 / 0.01 / 0.03 by its acceptance criterion).
PERSISTENT_UNREAD_SHARE = assumption_toggle("q2_persistent_unread_share")

# Share of domestic credit customers with no bill on an actual read in the past
# 12 months: the moment the read process is calibrated to (register
# q2_no_read_12m_share; Ofgem statutory consultation 16 Nov 2017 para 1.1).
NO_READ_12M_SHARE = assumption_toggle("q2_no_read_12m_share")

# Monthly probability a hard-to-read household's bill is on an actual read:
# "about once in four years", the register's own meaning for the class
# (q2_persistent_unread_share, practitioner_questions_as_assumption_toggles.md
# Q2 derivation 2). Not separately published.
HARD_TO_READ_MONTHLY_READ_RATE = 0.02


def on_time_share(mean_delay_days: float = TRADITIONAL_DELAY_MEAN_DAYS) -> float:
    """P(an arriving read beats the bill cutoff), for the delay draw `_sample_delay_days` makes."""
    return 1.0 - math.exp(-(READ_CUTOFF_DAYS_AFTER_PERIOD_END + 0.5) / mean_delay_days)


def solve_easy_rate(persistent_share: float, no_read_12m_share: float,
                    hard_rate: float = HARD_TO_READ_MONTHLY_READ_RATE) -> float:
    """Monthly rate at which the easy class's bills are on an actual read, so that the mixture
    leaves `no_read_12m_share` of households with no read-based bill in 12 months.

    Refuses, naming why, when the hard class alone already exceeds the target.
    """
    easy_part = no_read_12m_share - persistent_share * (1.0 - hard_rate) ** 12
    if easy_part <= 0.0 or persistent_share >= 1.0:
        raise ValueError(
            f"a hard-to-read share of {persistent_share} unread at {hard_rate}/month already leaves "
            f"more than {no_read_12m_share} of homes unread for a year: no easy-class rate reaches it")
    return 1.0 - (easy_part / (1.0 - persistent_share)) ** (1.0 / 12.0)


# Probability a read ARRIVES in a month, by class. The bill is on an actual
# read only if it also beats the cutoff, so the calibrated monthly rate is
# divided by the on-time share. Tests pin these two names to force a path.
TRADITIONAL_ACTUAL_READ_PROBABILITY = (
    solve_easy_rate(PERSISTENT_UNREAD_SHARE, NO_READ_12M_SHARE) / on_time_share())
HARD_TO_READ_ACTUAL_READ_PROBABILITY = HARD_TO_READ_MONTHLY_READ_RATE / on_time_share()


def is_hard_to_read(customer_id: str) -> bool:
    """The household's read class, drawn once from its id so it persists for life."""
    return random.Random(f"readclass_{customer_id}").random() < PERSISTENT_UNREAD_SHARE


def is_not_in_smart_mode(customer_id: str, commodity: str = "electricity") -> bool:
    """Whether the account's smart meter is in traditional mode, drawn once from its id.

    Drawn afresh each month (before 2026-10-07) a smart home was read-exposed one month in ten
    and never went a year unread; reality is a meter that stays out of smart mode (lost WAN, not
    enrolled after a switch), whose household is then read like a traditional one. Until
    2026-10-26 both fuels drew the 10% blend, so gas meters were in smart mode 4 points too often
    and electricity 3 too rarely.

    One draw per household, compared with each fuel's own share: the gas meter's reads leave
    through the hub on the electricity meter, so an electricity failure takes the gas with it,
    and gas can still fail alone. Until 2026-10-27 each leg drew from its own id, and 0.9% of
    dual smart homes had both fuels unread where the hub puts it near 6.8%
    (unbilled_energy_and_revenue_assurance.md, K7 "a dual home's two legs share one hub").
    An electricity point is its own household, so only a dual home's gas leg was re-drawn.
    """
    return (random.Random(f"smartmode_{household_of(customer_id)}").random()
            < not_in_smart_mode_share(commodity))


def is_communicating(customer_id: str, meter_type: str, half_hourly: bool = False,
                     commodity: str = "electricity") -> bool:
    """Whether the meter is read remotely this period.

    A half-hourly-settled account is settled on its own interval data, and that data is a read
    the supplier can bill, so its id's smart-mode draw does not apply. Before 2026-10-20 C7
    (metering "HH") drew traditional mode and billed 42 estimates out of 42 while the world
    settled it on every half hour (read_access_and_theft_duties.md s.2.3)."""
    return meter_type == "smart" and (half_hourly or not is_not_in_smart_mode(customer_id, commodity))


# P(a dual home's gas read rides on its electricity read's occasion), register
# q6_dual_fuel_read_together_share. A BELIEF with a range: nothing published gives it
# (unbilled_energy_and_revenue_assurance.md K2, "a traditional dual home's two meters are read on
# one occasion").
DUAL_FUEL_READ_TOGETHER_SHARE = assumption_toggle("q6_dual_fuel_read_together_share")


def read_occasion_id(customer_id: str, period_end: str,
                     together_share: Optional[float] = None) -> str:
    """The id whose read occasion this leg's read is drawn on this period.

    A meter reader's visit reads every meter it can reach, and a customer's submission is asked
    for on both fuels, so a dual home's two reads mostly fall on one day. Until 2026-11-13 each
    leg drew from its own id, and 89% of traditional dual-fuel bill periods with any actual read
    had one fuel estimated (cold read N30), which is what independence gives.

    So a gas leg draws, with `together_share`, on its household's occasion: the electricity leg's
    own seed, so its arrival draw and delay are the electricity leg's, and the reads coincide
    whenever both legs' read classes admit the draw. Otherwise it draws on its own. Each leg's
    read rate is unchanged either way: a uniform draw is uniform whichever seed it comes from.
    An electricity point is its own household, so electricity reads are byte-identical; a leg
    whose read class is hard-to-read is read only when the visit's draw clears its smaller
    threshold, which is a visit that reaches the one meter and not the other.
    """
    home = household_of(customer_id)
    share = DUAL_FUEL_READ_TOGETHER_SHARE if together_share is None else together_share
    if home == customer_id:
        return customer_id
    if random.Random(f"readtogether_{home}_{period_end}").random() < share:
        return home
    return customer_id

# --- Theft at a premise (W2_36, 2026-10-16) ---------------------------------
# The director's ruling of 2026-10-08: theft is "a premise-level study in the minutes tier", not
# a settled book. At 1% prevalence and 5.8% a year detection about 52,000 customer-years buy 30
# detections, so no run reads these. The study generates what a supplier's screen would face.

# Share of domestic MPANs with a theft in progress (Ofgem 2014 IA Table 4, "approximately 1 per cent").
THEFT_PREVALENCE = assumption_toggle("q6_theft_prevalence_domestic_electricity")

# Mean months a theft runs. Published for DETECTED thefts in a world where suppliers were already
# detecting (IA Table 5; TEM "just under 2 years"), so it is the stock's turnover under that era's
# detection, not a theft's natural life. Once the company investigates, its detections should end
# thefts and this end hazard should give way to them (q6_theft_annual_detection_hazard says so).
THEFT_MEAN_MONTHS = assumption_toggle("q6_theft_months_before_detection")

# Share of the premise's use its meter misses while a theft runs. 1.0 is the IA's implied figure,
# not a measurement, and the partial-tamper end is a GAP (the register row says why).
THEFT_UNREGISTERED_SHARE = assumption_toggle("q6_theft_share_of_premise_use_unregistered")


def premise_theft_months(premise_id: str, n_months: int,
                         prevalence: float = THEFT_PREVALENCE,
                         mean_months: float = THEFT_MEAN_MONTHS) -> list[bool]:
    """Whether a theft is running at the premise in each of `n_months` months.

    A two-state chain held stationary at `prevalence`: a theft ends with hazard 1/mean_months
    and starts with the hazard that keeps the stock level, p/(1-p) of the end hazard. Keyed to the
    premise, as the ruling asks; whether it moves out with a tenant is not published.
    """
    if not 0.0 <= prevalence < 1.0 or mean_months <= 0:
        raise ValueError(f"prevalence {prevalence} must be in [0, 1) and mean_months {mean_months} > 0")
    end = 1.0 / mean_months
    start = prevalence * end / (1.0 - prevalence)
    rng = random.Random(f"theft_{premise_id}")
    stealing = rng.random() < prevalence
    months = []
    for _ in range(n_months):
        months.append(stealing)
        stealing = (rng.random() >= end) if stealing else (rng.random() < start)
    return months


def premise_theft_study(premise_id: str, true_monthly_kwh: list[float],
                        unregistered_share: float = THEFT_UNREGISTERED_SHARE,
                        **chain) -> dict:
    """One premise's true use against what its meter registers, month by month.

    What a supplier can see is `registered_kwh`; `true_kwh`, `stealing` and `stolen_kwh` are the
    world's and never cross the seam.
    """
    if not 0.0 < unregistered_share <= 1.0:
        raise ValueError(f"unregistered_share {unregistered_share} must be in (0, 1]: a theft hides some use")
    stealing = premise_theft_months(premise_id, len(true_monthly_kwh), **chain)
    registered = [kwh * (1.0 - unregistered_share) if s else kwh
                  for kwh, s in zip(true_monthly_kwh, stealing)]
    return {
        "premise_id": premise_id,
        "stealing": stealing,
        "true_kwh": list(true_monthly_kwh),
        "registered_kwh": registered,
        "stolen_kwh": sum(true_monthly_kwh) - sum(registered),
    }


# --- A meter's registration error (K5, W2_36 2026-10-23) ----------------------------------------
# docs/market_research/unbilled_energy_and_revenue_assurance.md s.K5, "World build". An in-service meter is held to the
# limit it met when new, with "no additional tolerance". Error = (registered - true) / true, so a
# negative edge is a SLOW meter (energy used and never billed) and a positive edge a FAST one (the
# customer overbilled). Each band is the widest the cited limit allows at any load point, so the
# limit arms are bounds on what a lawful meter can hide, never an estimate of what one does.
METER_LEGAL_ERROR_BAND = {
    # NMRO 2015 s.3.1-3.2: +2.5% to -3.5% across the load range.
    ("electricity", "national_approval"): (-0.035, 0.025),
    # OPSS IST Handbook 3.7 Tables 3-5: Class A +-2.5% at minimum current, +-2.0% at 1/5 and full load.
    ("electricity", "mid_class_a"): (-0.025, 0.025),
    # NMO 2011 s.3.2: SI 1983/684 domestic mechanical +-2% at maximum and 20% of maximum flow. Its
    # limit below 20% of maximum flow is not on the page: GAP, so this band may be narrower than the law.
    ("gas", "si_1983_684_mechanical"): (-0.02, 0.02),
    # NMO 2011 s.3.2: domestic electronic adds +-3% at minimum flow.
    ("gas", "si_1983_684_electronic"): (-0.03, 0.03),
    # OPSS IST Handbook 3.7: MID Class 1.5 +-3.0%.
    ("gas", "mid_class_1_5"): (-0.03, 0.03),
}

# Share of meters on supply recording OUTSIDE their limit, and how far. Not published for 2016-2025;
# the disputed-meter shares (NMRO 2015 s.4.1, NMO 2011) count meters someone already suspected and
# say so. A GAP, so None: no arm draws an out-of-limit meter until it is sourced.
METER_OUT_OF_LIMIT_SHARE = None
METER_OUT_OF_LIMIT_GAP = (
    "No published share of in-service meters outside their legal limit, nor its fast/slow split, "
    "for 2016-2025; the disputed-meter reports bound only the referred population "
    "(unbilled_energy_and_revenue_assurance.md s.K5).")

# Where inside its band a lawful meter sits is not published either. `register` puts it at the
# band's centre, zero, which asserts the meter exact (K2: an omission asserts zero), so the two edges
# are always published beside it as the bounds that zero sits between.
METER_ERROR_ARMS = ("register", "slow_limit", "fast_limit")


def meter_registration_study(true_monthly_kwh: list[float], commodity: str, approval: str,
                             arm: str = "register") -> dict:
    """One lawful meter's true use against what it registers, at one arm.

    `registered_kwh` is what a supplier sees; `error`, `true_kwh` and `unbilled_kwh` are the world's
    and never cross the seam. `unbilled_kwh` is negative on a fast meter: energy billed and not used.
    """
    if arm not in METER_ERROR_ARMS:
        raise ValueError(f"arm {arm!r} is not one of {METER_ERROR_ARMS}")
    try:
        slow, fast = METER_LEGAL_ERROR_BAND[(commodity, approval)]
    except KeyError:
        raise ValueError(f"no legal limit is recorded for a {commodity} meter under {approval!r}; "
                         f"recorded: {sorted(METER_LEGAL_ERROR_BAND)}") from None
    error = {"register": 0.0, "slow_limit": slow, "fast_limit": fast}[arm]
    registered = [kwh * (1.0 + error) for kwh in true_monthly_kwh]
    return {
        "data_regime": "synthetic",
        "commodity": commodity,
        "approval": approval,
        "arm": arm,
        "error": error,
        "true_kwh": list(true_monthly_kwh),
        "registered_kwh": registered,
        "unbilled_kwh": sum(true_monthly_kwh) - sum(registered),
        "out_of_limit_share": METER_OUT_OF_LIMIT_SHARE,
        "out_of_limit_gap": METER_OUT_OF_LIMIT_GAP if METER_OUT_OF_LIMIT_SHARE is None else None,
    }


# --- The gas must-read (UNC TPD M5.10, W2_36 2026-10-17) ----------------------------------------
# read_access_and_theft_duties.md s.2.7. A traditional domestic gas meter is an Annual Read Meter
# (M5.9.1(b); monthly only at an AQ of 293,000 kWh, never a home). At the end of a month with no valid
# read in the preceding 24 months the CDSP notifies the Transporter, which attempts a read at the
# shipper's cost (M5.10.1(b), 5.10.2). The attempt falls on the period after that month: a bill that
# arrives with 24 estimates before it. A smart gas meter is a monthly-read meter (M5.9.1(d)) and
# M5.10.1's trigger for it was not read, so it is not given one.
MUST_READ_UNREAD_MONTHS = 24
# The AQ at which a Class 4 meter becomes Monthly Read (M5.9.1(b)); below it, Annual Read.
MONTHLY_READ_AQ_KWH = 293_000.0

# Whether the visit gets a read. A GAP, so None: the `register` arm attempts and reads nothing, and
# publishes the attempt; the `ceiling` arm reads every attempt and is an upper bound, never an estimate.
READ_VISIT_ACCESS_FAILURE_RATE, READ_VISIT_ACCESS_FAILURE_GAP = assumption_toggle_or_gap(
    "q6_read_visit_access_failure_rate")
MUST_READ_ARMS = ("register", "ceiling")

# A traditional meter already on supply is exchanged for a smart one at the DESNZ stock's conditional
# hazard (`life_events.smart_meter_installed_event`; unbilled_energy_and_revenue_assurance.md s.4e).
# ON since 2026-12-01: the off/on pair at 16a17bbf3 passed both gates (R1 not void, R3 within 0.039)
# and its one refutation, R8's +1 barred account, traced to a two-way reshuffle among exchanged meters
# (SEAT_TRACE_THE_D48_FLIP_PAIRS_R8_PLUS_ONE_IS_ELEVEN_ACCOUNTS_2026-12-01.md). Off is a world in
# which no meter on supply is ever exchanged, which 2016-2025 refutes. Every book before the flip
# commit is the old digest: a comparison straddling it is not one-variable.
SMART_METER_EXCHANGE = True
# The run-level override, so an off/on pair can run at one commit (D48 flip prereg, 2026-11-15, "The
# arms"). An environment variable and not a constructor argument threaded down one path, because a run
# builds read feeds in five places (phase 2b's in-loop reads, the DD review, the collection book's stop
# notice, the off-DD rebill and the published bills) and one world must answer all five the same way.
SMART_METER_EXCHANGE_ENV = "SE_SMART_METER_EXCHANGE"


def smart_meter_exchange_in_force() -> bool:
    """The switch this process runs: `1` on, `0` off, unset or empty the module default.

    Anything else refuses, by name: a run that cannot say which world it ran in has no book to grade.
    """
    raw = os.environ.get(SMART_METER_EXCHANGE_ENV, "")
    if raw == "":
        return SMART_METER_EXCHANGE
    if raw in ("0", "1"):
        return raw == "1"
    raise ValueError(f"{SMART_METER_EXCHANGE_ENV}={raw!r} is neither '0' nor '1', so this run "
                     "cannot say whether a meter on supply is ever exchanged for a smart one")


def must_read_due(commodity: str, meter_type: str, consecutive_estimated_count: int,
                  aq_kwh: Optional[float] = None) -> bool:
    """Whether M5.10 has the Transporter attempt a read on this period. An AQ not given is a home's."""
    annual_read = aq_kwh is None or aq_kwh < MONTHLY_READ_AQ_KWH
    return (commodity == "gas" and meter_type == "traditional" and annual_read
            and consecutive_estimated_count >= MUST_READ_UNREAD_MONTHS)


def must_read_reads(customer_id: str, period_end: str, arm: str = "register",
                    key: str = "mustread") -> bool:
    """Whether a due read visit gets a read. `key` keeps each kind of visit's draw apart."""
    if arm not in MUST_READ_ARMS:
        raise ValueError(f"arm {arm!r} is not one of {MUST_READ_ARMS}")
    if arm == "ceiling":
        return True
    if READ_VISIT_ACCESS_FAILURE_RATE is None:
        return False
    return (random.Random(f"{key}_{customer_id}_{period_end}").random()
            >= READ_VISIT_ACCESS_FAILURE_RATE)


def simulate_instructed_read(customer_id: str, period_end: str, meter_type: str,
                             true_consumption_kwh: float, consecutive_estimated_count: int,
                             arm: str = "register", **meter) -> MeterReadEvent:
    """The visit for a read the company instructed (SLC 21B.4, read_access_and_theft_duties.md s.2.8).

    The company asks only where the period's own read was not actual, so this is that read, drawn
    again from the same key, and then the visit. The visit is the must-read's: its outcome is
    `q6_read_visit_access_failure_rate`, a GAP, so `register` reads nothing (the no-access end) and
    `ceiling` reads every visit (the read end, an upper bound). `meter` is the feed's fuel and AQ,
    passed through so a gas must-read due in the same period is still drawn."""
    event = simulate_read(customer_id, period_end, meter_type, true_consumption_kwh,
                          consecutive_estimated_count, **meter)
    if event.status == "actual" or not must_read_reads(customer_id, period_end, arm, key="instructed"):
        return event
    return dataclasses.replace(event, delay_days=0, status="actual", consecutive_estimated_count=0,
                               forced_catch_up=False)


#: 1 kWh = 3.6 MJ, by definition of the units (docs/market_research/a_gas_read_is_a_volume_and_the_bill_converts_it.md R4).
MJ_PER_KWH = 3.6
#: Cubic metres in a hundred cubic feet: 1 ft = 0.3048 m exactly, so 100 x 0.3048^3 (GOV.UK rounds
#: it to 2.83). A unit identity, not an estimate.
M3_PER_HUNDRED_CUBIC_FEET = 100 * 0.3048 ** 3


@dataclass(frozen=True)
class MeterReadEvent:
    customer_id: str
    period_end: str
    meter_type: str  # "smart" | "traditional"
    delay_days: int
    status: str  # "actual" | "estimated"
    estimated_consumption_kwh: Optional[float] = None
    true_consumption_kwh: Optional[float] = None
    consecutive_estimated_count: int = 0
    forced_catch_up: bool = False
    must_read_attempted: bool = False
    # A gas meter registers volume, not energy (Ofgem CV letter, 5 Aug 2014). On an actual gas read
    # these are the meter's cumulative index and its unit ("m3", or "hcf" on an imperial meter);
    # None on every other read. docs/market_research/a_gas_read_is_a_volume_and_the_bill_converts_it.md C1.
    read_unit: Optional[str] = None
    register_volume: Optional[float] = None
    # Whether the meter was read remotely this period: a smart meter enrolled with the DCC whose
    # scheduled reads return. The supplier knows this from its own read receipts (K7), so it is an
    # observable, not the world's mode draw. None where the builder did not evaluate it.
    read_remotely: Optional[bool] = None


def meter_type_for_customer(customer: dict) -> str:
    """Company-observable meter type for a customer record.

    Mirrors saas.smart_meter_rollout.is_tou_eligible()'s gate (metering ==
    "HH", or the smart_meter flag stamped at acquisition by the Phase 50
    rollout model) so this module stays consistent with the existing
    calibrated smart-meter penetration curve rather than inventing a second
    one.
    """
    if customer.get("metering") == "HH" or customer.get("smart_meter", False) is True:
        return "smart"
    return "traditional"


def _sample_delay_days(rng: random.Random, meter_type: str, communicating: bool) -> int:
    if meter_type == "smart" and communicating:
        days = rng.expovariate(1.0 / SMART_METER_DELAY_MEAN_DAYS)
    else:
        days = rng.expovariate(1.0 / TRADITIONAL_DELAY_MEAN_DAYS)
    return max(0, round(days))


def simulate_read(
    customer_id: str,
    period_end: str,
    meter_type: str,
    true_consumption_kwh: float,
    consecutive_estimated_count: int,
    commodity: str = "electricity",
    must_read_arm: str = "register",
    aq_kwh: Optional[float] = None,
    half_hourly: bool = False,
) -> MeterReadEvent:
    """Simulate one customer-period's meter-read arrival.

    `consecutive_estimated_count` -- running count of consecutive estimated
    bills immediately prior to this one; caller tracks and threads it through
    across a customer's bill sequence.

    THE FEED SAYS WHETHER A READ ARRIVED, NOT WHAT TO BILL WITHOUT ONE (D48
    slice 4, 2026-10-06). An estimate is the supplier's own work, made from
    what it holds: `company/billing/unread_month_estimate.py`. The world used
    to make one here as well -- a flat trailing mean, and for the opening
    period, before any read, this period's TRUE consumption, which put the
    household's real use on the bill under an estimate's name. Two estimators
    for one decision is the shape the VAT rule took, so this one is gone and
    an estimated event carries no figure.
    """
    rng = random.Random(f"meterread_{read_occasion_id(customer_id, period_end)}_{period_end}")

    communicating = is_communicating(customer_id, meter_type, half_hourly, commodity)

    if communicating:
        arrived_actual = True
    else:
        read_probability = (HARD_TO_READ_ACTUAL_READ_PROBABILITY if is_hard_to_read(customer_id)
                            else TRADITIONAL_ACTUAL_READ_PROBABILITY)
        arrived_actual = rng.random() < read_probability

    delay_days = _sample_delay_days(rng, meter_type, communicating)

    if arrived_actual and delay_days <= READ_CUTOFF_DAYS_AFTER_PERIOD_END:
        return MeterReadEvent(
            customer_id=customer_id,
            period_end=period_end,
            meter_type=meter_type,
            delay_days=delay_days,
            status="actual",
            true_consumption_kwh=true_consumption_kwh,
            consecutive_estimated_count=0,
            read_remotely=communicating,
        )

    # Drawn after the ordinary read, from its own key, so the ordinary stream is unchanged.
    attempted = must_read_due(commodity, meter_type, consecutive_estimated_count, aq_kwh)
    if attempted and must_read_reads(customer_id, period_end, must_read_arm):
        return MeterReadEvent(
            customer_id=customer_id, period_end=period_end, meter_type=meter_type,
            delay_days=0, status="actual", true_consumption_kwh=true_consumption_kwh,
            consecutive_estimated_count=0, must_read_attempted=True,
            read_remotely=communicating,
        )

    return MeterReadEvent(
        customer_id=customer_id,
        period_end=period_end,
        meter_type=meter_type,
        delay_days=delay_days,
        status="estimated",
        true_consumption_kwh=true_consumption_kwh,
        consecutive_estimated_count=consecutive_estimated_count + 1,
        forced_catch_up=False,
        must_read_attempted=attempted,
        read_remotely=communicating,
    )


# Share of leavers whose meter is not read remotely that give their own closing read (register
# q6_closing_read_customer_given_share). A GAP, so None, and `simulate_final_read` draws none.
CLOSING_READ_CUSTOMER_GIVEN_SHARE, CLOSING_READ_CUSTOMER_GIVEN_GAP = assumption_toggle_or_gap(
    "q6_closing_read_customer_given_share")


def simulate_final_read(
    customer_id: str,
    period_end: str,
    meter_type: str,
    true_consumption_kwh: float,
    consecutive_estimated_count: int,
    **meter,
) -> MeterReadEvent:
    """The read on the day an account leaves supply, asked for because the period's own read was
    not actual.

    A move-out's or switch's closing read is actual only SOMETIMES (home_moves.md s.3, s.8.4;
    BSCP504 s.4.4.1 falls back to an estimate). Until 2026-10-17 this answered actual
    unconditionally, so 408 closing reads on the run book were actual that the meter's own read
    process had not made actual, and the estimation error at closure never reached a final bill.

    The world has two reasons to make it actual. A smart meter in smart mode is read remotely on
    the day. A customer may give a read, at a share that is a GAP
    (`CLOSING_READ_CUSTOMER_GIVEN_GAP`), so none is drawn until it is sourced. Otherwise the
    answer is the period's ordinary read, which is estimated.
    """
    communicating = is_communicating(customer_id, meter_type, meter.get("half_hourly", False),
                                     meter.get("commodity", "electricity"))
    if communicating:
        given = True
    elif CLOSING_READ_CUSTOMER_GIVEN_SHARE is not None:
        rng = random.Random(f"closingread_{customer_id}_{period_end}")
        given = rng.random() < CLOSING_READ_CUSTOMER_GIVEN_SHARE
    else:
        given = False
    if not given:
        return simulate_read(customer_id, period_end, meter_type, true_consumption_kwh,
                             consecutive_estimated_count, **meter)
    return MeterReadEvent(
        customer_id=customer_id, period_end=period_end,
        meter_type=meter_type, delay_days=0, status="actual",
        true_consumption_kwh=true_consumption_kwh,
        consecutive_estimated_count=0, forced_catch_up=True, read_remotely=communicating,
    )


# --- The gaining supplier's first read, and a disputed switch read (W2_36, 2026-10-17) ----------
# unbilled_energy_and_revenue_assurance.md s.4a. A switch read can be disputed within 12 months of
# the switch (REC Schedule 30 v1.1 7.3(a); BSCP504 v53.0 s.4.4.1(b)) where it is wrong by more than
# the threshold (REC Schedule 30 9.4: 250 kWh electricity, 1,200 kWh gas).
SWITCH_READ_DISPUTE_WINDOW_MONTHS = 12
SWITCH_READ_DISPUTE_THRESHOLD_KWH = {"electricity": 250.0, "gas": 1200.0}

# Share of possible disputes actually raised. A GAP: REC 9.4 makes a dispute a "shall" only on a
# consumer contact, and no count of disputed switch reads is published. None draws no dispute;
# the `ceiling` arm raises every possible one and is an upper bound, never an estimate.
SWITCH_READ_DISPUTE_SHARE, SWITCH_READ_DISPUTE_GAP = assumption_toggle_or_gap(
    "q6_switch_read_dispute_share")
SWITCH_READ_DISPUTE_ARMS = ("register", "ceiling")


def _month_ends_after(day: str, n: int) -> list[str]:
    """The next `n` calendar month ends after `day` (ISO), as bills write them."""
    year, month = int(day[:4]), int(day[5:7])
    ends = []
    while len(ends) < n:
        nxt_year, nxt_month = (year + 1, 1) if month == 12 else (year, month + 1)
        end = (dt.date(nxt_year, nxt_month, 1) - dt.timedelta(days=1)).isoformat()
        if end > day[:10]:
            ends.append(end)
        year, month = nxt_year, nxt_month
    return ends


def gaining_supplier_first_read(customer_id: str, switch_date: str, meter_type: str,
                                months: int = SWITCH_READ_DISPUTE_WINDOW_MONTHS,
                                commodity: str = "electricity") -> Optional[str]:
    """The period end of the gaining supplier's first actual read within `months` of the switch,
    or None.

    No switch-specific read obligation exists (SLC 21B.4; BSCP504 s.4.5.2 deems from reads "in line
    with the reading cycle"), so the read is the meter's ordinary one: `simulate_read` for the same
    household, whose read class and smart-mode state are drawn from its id and outlive the account.
    """
    for period_end in _month_ends_after(switch_date, months):
        if simulate_read(customer_id, period_end, meter_type, 0.0, 0,
                         commodity=commodity).status == "actual":
            return period_end
    return None


def switch_read_dispute(customer_id: str, commodity: str, switch_date: str, meter_type: str,
                        closing_error_kwh: float, arm: str = "register") -> dict:
    """Whether the gaining supplier disputes a switch read the losing supplier deemed by estimate.

    `closing_error_kwh` is true minus billed over the open run of estimates the closing estimate
    ended: positive means the deemed register is low, so the gaining supplier's first actual read
    puts the missed kWh on its own customer's bill and it, or the customer, has the reason to
    dispute. An overcharge is the losing supplier's to dispute, and it holds no read after the loss,
    so it is never raised here. `arm="register"` reads the GAP row and raises nothing while it is
    empty; `arm="ceiling"` raises every possible dispute.
    """
    if arm not in SWITCH_READ_DISPUTE_ARMS:
        raise ValueError(f"arm {arm!r} is not one of {SWITCH_READ_DISPUTE_ARMS}")
    first_read = gaining_supplier_first_read(customer_id, switch_date, meter_type,
                                             commodity=commodity)
    threshold = SWITCH_READ_DISPUTE_THRESHOLD_KWH[commodity]
    possible = first_read is not None and closing_error_kwh > threshold
    if not possible:
        reason = ("no actual read within 12 months of the switch" if first_read is None
                  else f"undercharge of {closing_error_kwh:.0f} kWh is not over {threshold:.0f} kWh")
        disputed = False
    elif arm == "ceiling":
        disputed, reason = True, "ceiling arm: every possible dispute is raised"
    elif SWITCH_READ_DISPUTE_SHARE is None:
        disputed, reason = False, f"dispute share is a GAP: {SWITCH_READ_DISPUTE_GAP}"
    else:
        disputed = (random.Random(f"switchdispute_{customer_id}_{switch_date}").random()
                    < SWITCH_READ_DISPUTE_SHARE)
        reason = f"drawn at the register's share {SWITCH_READ_DISPUTE_SHARE}"
    return {"first_read_period_end": first_read, "possible": possible,
            "disputed": disputed, "reason": reason}


def read_event_to_log_entry(event: MeterReadEvent) -> dict:
    """The one serialisation of a read event into a published log entry.

    Single-sourced (2026-08-15) so the log the pipeline publishes and any
    other reader of the same events cannot drift in shape. `read_remotely` is
    written only when the event evaluated it: an absent key is "not known",
    and a reader must never fill it in from the meter type.
    """
    entry = {
        "customer_id": event.customer_id,
        "period_end": event.period_end,
        "meter_type": event.meter_type,
        "delay_days": event.delay_days,
        "status": event.status,
        "estimated_consumption_kwh": event.estimated_consumption_kwh,
        "true_consumption_kwh": event.true_consumption_kwh,
        "consecutive_estimated_count": event.consecutive_estimated_count,
        "forced_catch_up": event.forced_catch_up,
        "must_read_attempted": event.must_read_attempted,
    }
    if event.read_remotely is not None:
        entry["read_remotely"] = event.read_remotely
    return entry


def meter_read_log_from_events(events: list[MeterReadEvent]) -> list[dict]:
    """Publish the read events a bill run ACTUALLY billed on.

    This is the pipeline's read-log path (2026-08-15, EP8 finding "the meter
    seam is computed twice"): `company.billing.monthly_bill_assembly.
    build_monthly_bills` hands back the very `MeterReadEvent` each bill was
    assembled from -- including the SLC 21B final-read override, which only
    that call site applies -- and this projects them. ONE stream, two readers.

    The previous path (`generate_meter_read_log` below) RE-DERIVED the reads
    from the same seed and so could not see that override: three published
    rows of the 2026-08-14 run said `estimated` for a period whose own bill
    said `actual`. Re-derivation is also incoherent at the first real DUIS/
    n3rgy transport, which answers a request once and has no seed to replay.
    """
    return [read_event_to_log_entry(event) for event in events]


def generate_meter_read_log(
    bills: list[dict], customer_meter_types: dict[str, str]
) -> list[dict]:
    """Re-derive one read event per bill from the seed alone.

    Kept for callers that hold bills but NOT the events those bills were
    assembled from (tests, and any standalone analysis of a bill list). It is
    NOT the pipeline's path any more and must not become one again: it cannot
    see any decision the billing call site made about a read (today, the SLC
    21B final-read override), so its output can contradict the bills it was
    derived from. `meter_read_log_from_events` is the publishing path;
    `company.compliance.population_sanity.check_read_log_matches_billing_basis`
    is the control that fails when the two disagree.

    Bills must already be grouped/sorted chronologically per customer, as
    `company.billing.monthly_bill_assembly.build_monthly_bills` produces them.
    Returns plain JSON-serialisable dicts, in the same order as `bills`. An
    estimated entry carries no figure: the estimate is the company's, and only
    the bill run that made it can publish it.
    """
    consecutive_by_customer: dict[str, int] = {}
    log: list[dict] = []
    for bill in bills:
        cid = bill["customer_id"]
        event = simulate_read(
            cid, bill["period_end"], customer_meter_types.get(cid, "traditional"),
            bill["total_consumption_kwh"], consecutive_by_customer.get(cid, 0),
            commodity=bill.get("commodity", "electricity"),
        )
        consecutive_by_customer[cid] = event.consecutive_estimated_count
        log.append(read_event_to_log_entry(event))
    return log


class SimulatedReadFeed:
    """The world's side of `company.interfaces.bill_assembly.ReadArrivalFeed`.

    Added by KNIFE pass 3 (`A_composition_lift`, step 11, 2026-08-10) when
    monthly bill assembly moved to `company/billing/monthly_bill_assembly.py`.
    Deciding whether a read ARRIVES is world physics; assembling a bill from
    what arrived is the supplier's own work. This class is the whole of the
    world's half of that split.

    It is deliberately a thin pass-through and MUST stay one: it calls the same
    `meter_type_for_customer` / `simulate_read` / `MeterReadEvent` with the same
    arguments in the same order the billing code used inline before the move, so
    the identical objects come back and no run's numbers change. Any physics
    added here would be physics the old inline path did not have.

    The one exception is the gas must-read (UNC M5.10), which needs the meter's fuel and AQ. The
    company's Protocol does not pass them, and a real feed knows which meter it reads, so the feed
    keeps them from the record `meter_type_for` is handed. The register arm changes no read while
    `q6_read_visit_access_failure_rate` is null; `must_read_arm="ceiling"` is the upper bound.

    The second is the gas meter's volume index (`_gas_index`): a gas meter registers volume, so an
    actual gas read carries it, and only the reads it adds to change.
    """

    def __init__(self, must_read_arm: str = "register", instructed_read_arm: str = "register",
                 smart_meter_exchange: Optional[bool] = None, base_seed: Optional[int] = None):
        for arm in (must_read_arm, instructed_read_arm):
            if arm not in MUST_READ_ARMS:
                raise ValueError(f"arm {arm!r} is not one of {MUST_READ_ARMS}")
        self.must_read_arm = must_read_arm
        self.instructed_read_arm = instructed_read_arm
        self.smart_meter_exchange = (smart_meter_exchange_in_force() if smart_meter_exchange is None
                                     else smart_meter_exchange)
        self._base_seed = base_seed
        self._meter: dict[str, dict] = {}
        self._exchanged_on: dict[str, Optional[str]] = {}
        # A gas meter's cumulative volume index (m3), and the last period it advanced over.
        self._gas_register: dict[str, tuple[str, float]] = {}
        self._imperial: dict[str, bool] = {}

    def meter_type_for(self, customer: Optional[dict]) -> str:
        """Carries the inline path's own `if customer_data else` fallback."""
        if customer and customer.get("customer_id"):
            self._meter[customer["customer_id"]] = {
                "commodity": customer.get("commodity", "electricity"), "aq_kwh": customer.get("aq_kwh"),
                "half_hourly": customer.get("metering") == "HH"}
            # GAP G2: the share of GB domestic gas meters that are imperial is not published, so no
            # household is drawn imperial; an account recorded as one reads in hundreds of cubic feet.
            self._imperial[customer["customer_id"]] = customer.get("gas_meter_imperial") is True
        if not customer:
            return "traditional"
        meter_type = meter_type_for_customer(customer)
        if self.smart_meter_exchange and customer.get("customer_id"):
            self._record_exchange(customer, meter_type)
        return meter_type

    def _record_exchange(self, customer: dict, meter_type: str) -> None:
        """The date this supply point's meter is exchanged for a smart one, or None if never.

        Keyed on the premise: a gas leg `<id>g` is its electricity leg's home, and one visit fits
        both. An account with no acquisition date on record is left alone rather than guessed.
        """
        cid = customer["customer_id"]
        acquired = str(customer.get("acquisition_date") or "")[:10]
        if not acquired:
            self._exchanged_on[cid] = None
            return
        from simulation.life_events import smart_meter_installed_event

        if self._base_seed is None:
            from simulation.live_population import run_base_seed

            self._base_seed = run_base_seed()
        premise = cid[:-1] if customer.get("commodity") == "gas" and cid.endswith("g") else cid
        event = smart_meter_installed_event(
            premise, self._base_seed, dt.date.fromisoformat(acquired), meter_type == "smart")
        self._exchanged_on[cid] = event.event_date if event else None

    def meter_in_force(self, customer_id: str, period_end: str, meter_type: str) -> str:
        """The meter on the wall at `period_end`. The world reads with it, not with what it was told.

        Off (`SMART_METER_EXCHANGE`; on by default since 2026-12-01), or for an account `meter_type_for` never saw, it
        is the meter type passed in, so every read is byte-identical to the switch's absence.
        """
        exchanged = self._exchanged_on.get(customer_id)
        if exchanged is not None and str(period_end)[:10] >= exchanged:
            return "smart"
        return meter_type

    def meter_exchanged_on(self, customer_id: str, period_end: str) -> Optional[str]:
        """The date this supply point's meter was exchanged, once `period_end` has reached it; else None.

        The supplier fitted the meter, so the date is on its own metering record (s.4e). Without it a
        bill's type moves Traditional -> Smart with nothing on the record to permit the move, which
        INV_METER_TYPE_ONE_VALUE_PER_SUPPLY_POINT refuses (195 supply points on the 49c49f49f1 book).
        A date after `period_end` is never returned: the record holds no exchange that has not happened.
        """
        exchanged = self._exchanged_on.get(customer_id)
        if exchanged is not None and str(period_end)[:10] >= exchanged:
            return exchanged
        return None

    def _meter_of(self, customer_id: str) -> dict:
        return {**self._meter.get(customer_id, {}), "must_read_arm": self.must_read_arm}

    def _gas_index(self, event: MeterReadEvent, true_consumption_kwh: float) -> MeterReadEvent:
        """The gas meter's own register on an actual read: the period's energy as the volume it took.

        The world knows the energy a home burned; its meter advanced by that energy at the gas's CV
        and the standard correction factor, V = kWh x 3.6 / (CV x CF), once per period however many
        reads the period is asked for. Only the volume reaches the supplier, which converts it back.
        The CV is the world's one stand-in until the daily LDZ series is transcribed (G1).
        """
        cid = event.customer_id
        if (self._meter.get(cid) or {}).get("commodity") != "gas":
            return event
        from simulation.live_population import GAS_CORRECTION_FACTOR, GAS_CV_FACTOR

        last_period, volume_m3 = self._gas_register.get(cid, (None, 0.0))
        if last_period != event.period_end:
            volume_m3 += true_consumption_kwh * MJ_PER_KWH / (GAS_CV_FACTOR * GAS_CORRECTION_FACTOR)
            self._gas_register[cid] = (event.period_end, volume_m3)
        if event.status != "actual":
            return event
        if self._imperial.get(cid):
            return dataclasses.replace(event, read_unit="hcf",
                                       register_volume=volume_m3 / M3_PER_HUNDRED_CUBIC_FEET)
        return dataclasses.replace(event, read_unit="m3", register_volume=volume_m3)

    def read_for(
        self,
        customer_id: str,
        period_end: str,
        meter_type: str,
        true_consumption_kwh: float,
        consecutive_estimated_count: int,
    ) -> MeterReadEvent:
        return self._gas_index(simulate_read(
            customer_id, period_end, self.meter_in_force(customer_id, period_end, meter_type),
            true_consumption_kwh,
            consecutive_estimated_count, **self._meter_of(customer_id),
        ), true_consumption_kwh)

    def final_read_for(
        self,
        customer_id: str,
        period_end: str,
        meter_type: str,
        true_consumption_kwh: float,
        consecutive_estimated_count: int,
    ) -> MeterReadEvent:
        """A closing read for an account leaving supply.

        The company decides WHEN to ask for one (the SLC 27.17 final bill); whether
        it gets one is the world's business: `simulate_final_read`.
        """
        return self._gas_index(simulate_final_read(
            customer_id, period_end, self.meter_in_force(customer_id, period_end, meter_type),
            true_consumption_kwh,
            consecutive_estimated_count, **self._meter_of(customer_id),
        ), true_consumption_kwh)

    def instructed_read_for(
        self,
        customer_id: str,
        period_end: str,
        meter_type: str,
        true_consumption_kwh: float,
        consecutive_estimated_count: int,
    ) -> MeterReadEvent:
        """The visit for a read the company instructed: `simulate_instructed_read`, at this feed's arm."""
        return self._gas_index(simulate_instructed_read(
            customer_id, period_end, self.meter_in_force(customer_id, period_end, meter_type),
            true_consumption_kwh,
            consecutive_estimated_count, arm=self.instructed_read_arm,
            **self._meter_of(customer_id),
        ), true_consumption_kwh)

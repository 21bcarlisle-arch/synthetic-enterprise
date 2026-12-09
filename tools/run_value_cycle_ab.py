#!/usr/bin/env python3
"""The value cycle's realised A/B: the same book, the same world, once per pricing arm.

REUSE: tools/run_value_cycle_ab.py
CLASS: PATTERN-REUSE
INDEX: searched "arm", "baseline", "counterfactual", "replay", "policy", "ab", "control",
       "frozen". `tools/run_frozen_baseline.py` is the pattern taken WHOLE -- two runs of
       `simulation.run_phase4c_on_phase2b.main()` through the same window, each inside
       `policy_scope(...)` AND passing `policy=`, differing in exactly one policy field, with
       the differing-field set written into the artefact as a provenance fact. Its shape is not
       adapted here, it is followed, including the arm-identity block, because the defect that
       block exists for (`WORKER_FINDING_THE_NAIVE_ARM_KEEPS_THE_LIVE_TONE_2026-08-10`: an arm
       that kept one live field and attributed its effect to the policy change) is exactly the
       defect a pricing A/B is most exposed to.
       `tools/couple_value_based_pricing.py` was read and is NOT this: it compares what the two
       arms would DECIDE on a finished book, and says in its own docstring that the earnings
       comparison is realised and needs two runs. This is those two runs.
       It is a separate module rather than a second mode of `run_frozen_baseline` because that
       file's subject is a FIXED HISTORICAL reference point refreshed weekly by the publish
       path, and this one is an experiment run on demand; folding them would couple a periodic
       artefact's staleness gate to an experiment's cadence.

WHY THIS EXISTS
---------------
Director, 2026-08-26, handing over the last thing he had reserved: *"start the value cycle --
the per-customer decision engine the whole thesis rests on."*

`company/pricing/value_based_renewal.py` closes its own docstring with the reason this file had
to be written before any number could be quoted:

    It does not show that pricing on value earns more. It cannot: the objective is built from
    the company's own beliefs, so scoring the arms on EXPECTED value would let the value arm win
    by construction -- it maximises the very number it would be judged on, which is R15's
    tautology pattern with money in it. The only honest comparison is REALISED: the same book,
    the same world, run once per arm, scored on what actually happened.

So this scores nothing the company believed. Every figure below is what the world did.

WHAT THE ARMS ARE
-----------------
`CURRENT_POLICY` -- today's company, flat GBP 2.00/MWh for every account, whoever they are.
`VALUE_ARM_POLICY` -- the same company with `renewal_margin_arm="value_based"` and NOTHING else
changed; it is built by `dataclasses.replace` for that reason, and the artefact records the
differing-field set so a reader can check rather than trust.

THE THREE THINGS THAT MUST BE READ BESIDE THE SCORE, or the score is not readable. Each is
carried in the artefact rather than left to a commit message:

  1. HOW MUCH OF THE ARM'S ANSWER WAS THE BOUND'S. `max_supported_rate_increase_pct()` trims the
     candidate grid at +83.1% -- the largest single-step domestic move Ofgem's own cap has ever
     published -- and on the first probe over the real book 165 of 263 accounts had candidates
     trimmed. A realised win concentrated in bound-decided accounts is a result about the bound.
  2. HOW WEAK THE CONTROL IS. This company's flat GBP 2.00/MWh is 23.4%-53.6% of the EBIT
     allowance Ofgem grants an efficient supplier (`company/pricing/regulated_average_margin.py`,
     cap period 11a). Beating it is a low bar and the ratio must sit beside any headline.
  3. HOW MANY RENEWALS THE ARM ACTUALLY PRICED. An arm that silently declined 200 of 263
     accounts and a run where it priced them all and agreed with the control produce the same
     flat-looking delta. `value_arm_log` carries one entry per renewal it priced, so the count
     is a measurement rather than an assumption.

Run:  python3 -m tools.run_value_cycle_ab [--end-year 2019]
"""
from __future__ import annotations

import argparse
import ast
import bisect
import collections
import hashlib
import importlib
import importlib.util
import json
import math
import os
import random
import re
import statistics
import subprocess
import sys
import time
from collections.abc import Mapping
from dataclasses import replace
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

# THE t QUANTILE, TAKEN FROM THE LIBRARY RATHER THAN TABULATED HERE. `sems_to_state_a_sign` needs
# an inverse Student-t CDF; hand-rolling one is a numerical recipe with its own error bars, and a
# tabulated row per degree of freedom is a written-down number wearing a table's clothes -- the
# exact thing that function exists to stop. scipy is already a dependency of this repo.
from scipy import stats

# THE COMMIT THIS PROCESS BOUND ITS CODE FROM. `background.boot_sha` already answers exactly this
# question for the daemons, so the primitive is imported rather than rewritten; what is new here
# is WHEN it is asked -- see `PRODUCING_COMMIT` below.
from background.boot_sha import current_head

# THE HOUSEHOLD SIDE (atom `A47`), read here in the HARNESS -- the reporting use R12 protects.
# No company organ, world module or draw may import it, and
# `tests/company/test_household_share_is_not_yet_a_target.py` holds that and names what
# releases it.
from company.analytics.household_value_share import build_household_value_share
from company.crm.customer_profitability import (
    UPLIFTABLE_COMMODITIES,
    UPLIFTABLE_TARIFF_TYPES,
)
from company.policy.decision_policy import (
    CURRENT_POLICY,
    VALUE_ARM_POLICY,
    active_policy,
    policy_scope,
)
from company.pricing.value_based_renewal import (
    FLAT_AT_LEVEL,
    FUNNEL_STAGES,
    STAGE_DECLINED,
    STAGE_PRICED,
)
from saas.customer_reaction import _billing_account_id
from saas.tariff_pricing import TARGET_MARGIN_GBP_PER_MWH
from simulation.arrears_engine import ARREARS_LINE_KEYS
from simulation.record_table import RecordTable
from simulation.run_phase4c_on_phase2b import main as run_phase4c
from tools import book_seed_authorisation as _book_auth

# ONE COUNTERFACTUAL, NOT TWO. The choice of reference (Ofgem cap where published, the pre-2019
# SVT series before it) is argued at length where it is defined; a second copy here would be a
# second thing to keep in step, and the household leg and the ladder's must be one reference or
# their figures cannot be read against each other.
from tools.decisions_by_account_class import decisions_by_account_class
from tools.decisions_that_existed import decisions_that_existed
from tools.run_price_ladder import household_side, published_default_tariff
from tools.savings_claim_interaction_ratio import redraw_effect_error

PROJECT_DIR = Path(__file__).resolve().parent.parent

#: THE COMMIT THIS ARTEFACT WAS PRODUCED AT, RESOLVED HERE AND NEVER AGAIN -- at import, which is
#: when Python bound every module this run will execute. That timing is the whole mechanism and
#: not an implementation detail: a run of this file takes an hour and fifty minutes against a tree
#: that lands population changes every forty, so a sha read at ASSEMBLY names a tree that did not
#: make these numbers. It has happened twice. Both times the artefact looked promotable and both
#: times the counts in it had been drawn by code the tree had already replaced -- and each repair
#: guarded the field the previous trap named rather than the property behind both, which is that
#: the producing code and the publishing code are two different trees and only one of them is
#: knowable at assembly time.
#:
#: A run that cannot resolve one publishes None and the reason. It never publishes the assembly
#: tree's sha instead: a wrong commit is worse here than an admitted absence, because the whole
#: use of this field is to let a reader tell those two trees apart.
PRODUCING_COMMIT: str | None = current_head()
PRODUCING_COMMIT_RESOLVED_AT: str = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def world_identity() -> dict:
    """WHICH WORLD this run executed in, beside the commit that built it, on every artefact.

    A COMMIT HASH DOES NOT ANSWER THIS AND THAT IS WHY THIS FIELD EXISTS. `producing_commit` above
    moves for every reason -- a docstring, a test, another lane's page -- so an artefact whose hash
    differs from HEAD is the ordinary case and carries no signal. What a reader six days later
    needs to know is whether the DEPARTURE LEVEL these figures were measured over is still the
    live one, because that is the surface the whole comparison sits on: how much book there is to
    lose is how much book the per-customer arm has to win back.

    THE DEFECT, MEASURED (2026-09-03). The 2026-08-31 three-arm run and its two floor artefacts
    were published as the standing beat over a flat-rule baseline. `simulation/
    departure_level_anchor.py` was re-fitted twice afterwards, and on the arms' OWN capture
    population the swap moves whole-book expected departure +19.06pp summed over 2017-2024 (mean
    absolute 2.70pp/yr, +6.23pp at 2019) against published bands 0.5-3.6pp wide. Every artefact
    read the same, every control stayed green, and no reader could tell.

    RESOLVED AT IMPORT for the same reason `PRODUCING_COMMIT` is: this run takes hours and the tree
    moves under it, so a digest taken at artefact assembly would name a world the figures were not
    measured in -- the precise error the constant above exists to prevent, one field over.

    Fails closed rather than omitting the key: a run that could not read the world's level block
    says so, because a consumer that cannot tell "no world stamp" from "some world stamp" is the
    fail-open shape this field replaces.

    THE DIGEST IS NOT THE WHOLE WORLD, so two more keys ride with it. `behaviour_switches` is every
    `SE_*` variable the run's code reads, with this process's value; 1002b and 1002c share digest
    `cf823b185f8ca51c` and ran different worlds through `SE_SERVED_SEGMENTS`. `code_commit` is the
    sha the run imported from, so a long job's world is tied to a tree rather than to a base someone
    chose by hand. `world_stamps_pair` is the rule that reads them.
    """
    return dict(WORLD_IDENTITY, behaviour_switches=behaviour_switches(),
                code_commit=PRODUCING_COMMIT)


#: Read from the run's own import closure, never from a hand list, so a switch added to any module
#: the run imports is stamped without anyone remembering to add it here.
_SWITCH_NAME = re.compile(r"""["'](SE_[A-Z0-9_]+)["']""")
_BEHAVIOUR_SWITCHES: dict | None = None


def behaviour_switches(closure: set[str] | None = None, environ=None) -> dict:
    """Every `SE_*` name the run's import closure reads, and its value in THIS process.

    Unset is recorded as None rather than omitted: "off" and "not asked" are different stamps, and
    `world_stamps_pair` refuses a name one side lacks. Cached because the closure costs a parse of
    the tree (~5 s) and the environment cannot change under a running process. The name set is read
    when first asked, which can be a later tree than the one imported; a name added since is only
    ever an extra unset entry, which refuses a pair and never admits one.
    """
    global _BEHAVIOUR_SWITCHES
    default = closure is None and environ is None
    if default and _BEHAVIOUR_SWITCHES is not None:
        return dict(_BEHAVIOUR_SWITCHES)
    env = os.environ if environ is None else environ
    try:
        # Code, not comments: a docstring naming a switch is not a read of it.
        from tools.python_code_text import searchable

        if closure is None:
            from background.code_closure import import_closure

            closure = import_closure("tools/run_value_cycle_ab.py", PROJECT_DIR)
        if not closure:
            raise ValueError("the import closure of tools/run_value_cycle_ab.py came back empty")
        names: set[str] = set()
        for rel in closure:
            names |= set(_SWITCH_NAME.findall(searchable(
                (PROJECT_DIR / rel).read_text(errors="ignore"))))
        values = {name: env.get(name) for name in sorted(names)}
        block = {"values": values,
                 "digest": hashlib.sha256(json.dumps(values, sort_keys=True).encode()
                                          ).hexdigest()[:16],
                 "unavailable_because": None}
    except Exception as exc:  # noqa: BLE001 -- any failure is "cannot establish", not "fine"
        block = {"values": None, "digest": None, "unavailable_because": (
            "the switches this run reads could not be listed ({}), so it cannot be shown to "
            "share a world with any other run".format(exc))}
    if default:
        _BEHAVIOUR_SWITCHES = block
    return dict(block)


def world_stamps_pair(a: dict | None, b: dict | None) -> str | None:
    """None when two `world_identity` stamps describe one world, else the reason they do not.

    A stamp with no switch block cannot be shown to match anything, so it refuses unless NEITHER
    side has one: two artefacts that both predate the block are left to their digest, which is all
    either of them ever said. Admitting that legacy pair is a stated limit, not a match.
    """
    a, b = a or {}, b or {}
    if a.get("digest") != b.get("digest") or not a.get("digest"):
        return "the departure digests differ or one is missing ({} against {})".format(
            a.get("digest"), b.get("digest"))
    sa = (a.get("behaviour_switches") or {}).get("values")
    sb = (b.get("behaviour_switches") or {}).get("values")
    if sa is None and sb is None:
        return None
    if sa is None or sb is None:
        return ("one artefact names the switches it ran under and the other does not, so they "
                "cannot be shown to share a world beyond the departure digest {}"
                .format(a.get("digest")))
    differ = sorted(n for n in set(sa) | set(sb) if n not in sa or n not in sb or sa[n] != sb[n])
    if differ:
        return ("the two runs share departure digest {} and ran under different switches: {}"
                .format(a.get("digest"), "; ".join(
                    "{}={!r} against {!r}".format(n, sa.get(n, "<not read>"),
                                                  sb.get(n, "<not read>")) for n in differ)))
    return None


def _resolve_world_identity() -> dict:
    try:
        from simulation.departure_level_anchor import world_level_identity

        return dict(world_level_identity(), unavailable_because=None)
    except Exception as exc:  # noqa: BLE001 -- any failure is "cannot establish", not "fine"
        return {
            "digest": None,
            "unavailable_because": (
                "the world's departure-level block could not be read in this process ({}), so "
                "this run cannot name the world it ran in".format(exc)),
        }


#: The departure LEVEL this process bound, resolved once at import so every artefact the run
#: writes names ONE world. See `world_identity`.
WORLD_IDENTITY: dict = _resolve_world_identity()

OUTPUT_PATH = PROJECT_DIR / "docs" / "observability" / "value_cycle_ab.json"
#: The noise-floor mode's own artefact. A SEPARATE file on purpose: it is the error bar ON
#: `value_cycle_ab.json`, and writing it over the thing it qualifies would leave the published
#: split with no reading beside it.
NOISE_FLOOR_OUTPUT_PATH = (
    PROJECT_DIR / "docs" / "observability" / "value_cycle_ab_noise_floor.json")
#: THE BYTES A READER COUNTS TO KNOW HOW FAR A FLOOR RUN HAS GOT, named here so the control and
#: the human tailing the log divide the same thing. `noise_floor` printed NOTHING per seed until
#: 2026-09-18, so every reader who needed the progress of a 15-hour run counted a marker the
#: simulation emits for its own reasons -- and the one they picked, "Starting treasury", is printed
#: at BOTH run_phase2b.py:1258 and :3436, so it fires twice per arm-leg. The ETA built on it was
#: wrong by 7h33m and two invocations were spent waiting on a file that was not coming. A marker
#: nobody defined per unit of work cannot be divided by anything: `grep -c` on THIS one is the
#: completed-seed count by construction, not by an inferred divisor.
NOISE_FLOOR_PROGRESS_MARKER = "[noise_floor] seed "
#: The floor cut in two. A THIRD file, again on purpose: it is the answer to "what would resolve
#: this", it is composed from three floors rather than measured by one, and the site feed reads it
#: to decide whether the remedy sentence beside its refusal is true.
#: Where `--book-seeds` writes its family unless `--out` names somewhere else. Per-book artefacts
#: go in a sibling `<stem>_members/` directory.
BOOK_FAMILY_OUTPUT_PATH = (
    PROJECT_DIR / "docs" / "observability" / "value_cycle_ab_book_family.json")
DECOMPOSITION_OUTPUT_PATH = (
    PROJECT_DIR / "docs" / "observability" / "value_cycle_ab_floor_decomposition.json")
#: A FOURTH file, and the only one that measures no spread: which households take which re-drawable
#: draw at all. Dated in the filename because it is a fact about ONE book in ONE world and the next
#: book's answer is a different file -- `generate_value_arms_data` matches the one it reads on the
#: world digest and the roster size rather than assuming the newest is the relevant one.
FLOOR_PARTITION_PROBE_OUTPUT_PATH = (
    PROJECT_DIR / "docs" / "observability"
    / "value_cycle_ab_floor_partition_probe_both_keys.json")
#: The coupler's own artefact, and the ONE place the regulated-allowance comparison is
#: computed. Read here, never recomputed -- see `control_credibility`.
ARMS_ARTEFACT = PROJECT_DIR / "docs" / "observability" / "value_based_pricing_arms.json"

#: The share -- of the arm's priced answers, or of the money it moved -- at which a BOUND
#: rather than a customer is the honest subject of this artefact's headline. It is not a
#: target, not a gate, and nothing passes or fails against it (R12): it is the single point at
#: which the sentence `bound_attribution` writes has to change, named here so a reader can
#: disagree with it in one place instead of inferring it from prose.
BOUND_DECIDED_HEADLINE_SHARE = 0.5


#: EVERY CLOCK ANY FIGURE IN THIS ARTEFACT IS STATED ON, each traced to the code that produces
#: it (R14: no financial figure without its clock). Two clocks and no more -- and in particular
#: NOT `banked`, which this world does not have as a distinct reading: `treasury_cash_balance_gbp`
#: is a running total of settled net margin, so `final_treasury - starting_treasury` reproduces
#: the settled net exactly rather than measuring cash arriving on some other date. Publishing a
#: "banked" label here would have been a name for a clock that does not exist.
CLOCK_DEFINITIONS = {
    "settled-realised": (
        "SETTLED, on the world's realised payment behaviour. Summed over "
        "`phase2b.all_records` AS THIS ARTEFACT READS THEM -- i.e. after "
        "`simulation/run_phase4c_on_phase2b.py` has called `apply_emergent_bad_debt` and "
        "`apply_debt_recovery`, which replace the flat-rate provision in each row with the "
        "write-offs and DCA recoveries the arrears model actually produced, and carry the "
        "difference through `treasury_cash_balance_gbp`. This is the SAME sum "
        "`saas/reporting/annual_report.py:921` publishes as `total_net_gbp` in "
        "`docs/reports/run_output_latest.json`, which is the figure the site shows."
    ),
    "settled-provisioned": (
        "SETTLED, on the flat-rate bad-debt PROVISION, and superseded within the same run. "
        "`simulation/run_phase2b.py:2499-2503` sums the same rows at the end of the settlement "
        "loop, before the arrears engine has touched them, so its `bad_debt_gbp` is still "
        "`get_bad_debt_rate()` x billed amount -- a calibrated company assumption, not an "
        "outcome. Published here NAMED rather than dropped, because the run's own summary dict "
        "still carries these scalars and a reader who meets one elsewhere (e.g. "
        "`run_output_latest.json:final_treasury_gbp`) needs to know which figure it is."
    ),
}

#: Which clock each figure a `realised_metrics` block publishes is stated on. Written INTO the
#: block, so it travels with the numbers into the JSON where the reader is, and so `clock_audit`
#: has something in the artefact to read rather than re-deriving from this module -- a check that
#: consulted the code that produced the figure would be R15's tautology pattern.
ARM_FIGURE_CLOCKS = {
    "total_net_gbp": "settled-realised",
    # THE PER-ACCOUNT COLUMN IS THE SAME SUM UNDER THE SAME CLOCK, cut by billing account, and it
    # carries its own label because a consumer differencing two arms' columns is differencing money
    # and must be able to read the basis off the block rather than infer it from a sibling key.
    "net_by_billing_account_gbp": "settled-realised",
    "total_bad_debt_gbp": "settled-realised",
    "final_treasury_gbp": "settled-realised",
    "provisioned_net_gbp": "settled-provisioned",
    "provisioned_bad_debt_gbp": "settled-provisioned",
    "provisioned_final_treasury_gbp": "settled-provisioned",
}


#: WHICH FIELDS OF THIS FILE'S ARTEFACTS ARE THEIR RUN IDENTITY. Read by
#: `tools.promoted_artefact_claim_census` under the key `run_identity_fields`, and by nothing else.
#: One constant rather than a literal at each of the write sites, because two copies of this list
#: computed separately are two facts: a field renamed in one artefact and not the other would
#: silently stop grading claims about that target while the other kept grading, and the census's
#: own output would look exactly the same either way.
#:
#: WHAT IS DELIBERATELY OUT. `book_identity` (which book the run was measured over),
#: `world_identity.anchors` (the per-year departure levels) and `report_end` are all facts ABOUT
#: THE WORLD the run ran in, not about which run it is -- and `report_end` in particular is a
#: simulation-world date that would grade a claim about a real-world run if it were in.
_RUN_IDENTITY_FIELDS = [
    "generated_at",
    "producing_commit.commit",
    "producing_commit.resolved_at",
    "world_identity.digest",
]


def producing_commit() -> dict:
    """The commit that made this artefact, as a block a consumer can fail closed on.

    IT IS A READ OF A CONSTANT, NOT A MEASUREMENT. Everything interesting happened at import
    (`PRODUCING_COMMIT`); this function exists so that every artefact this file writes carries the
    SAME answer, and so that a consumer meets one shape rather than three. Calling `current_head()`
    here instead would reintroduce exactly the defect the constant exists to remove -- it would
    resolve at assembly, an hour and fifty minutes after the code was bound.

    `unavailable_because` IS THE FAIL-CLOSED LEG. A run inside a git-less checkout, or one whose
    `git rev-parse` did not answer, states that it cannot name its code. Consumers key on the
    absence of `commit`; they never see an empty string or a placeholder sha, because a consumer
    that cannot tell "no commit" from "some commit" is the fail-open shape this field replaces.
    """
    return {
        "commit": PRODUCING_COMMIT,
        "resolved_at": PRODUCING_COMMIT_RESOLVED_AT,
        "resolved_when": (
            "at process start, when Python bound the modules this run executed -- NOT at artefact "
            "assembly, which is a later tree"),
        "unavailable_because": (
            None if PRODUCING_COMMIT else
            "`git rev-parse HEAD` did not answer in this process, so this run cannot name the "
            "code that produced it"),
        "why_this_is_here": (
            "This run takes hours and the tree moves under it. A consumer that wants to publish "
            "these counts needs to know which code drew them, and no diff between two artefacts "
            "can supply that."),
    }


def _net_by_billing_account(records: list) -> dict[str, float]:
    """Settled net margin folded to the BILLING ACCOUNT, which is the unit the join needs.

    SAY WHAT THE THING IS BEFORE DIFFERENCING IT, and the unit here is a decision that moves every
    reading downstream. Settled records are keyed by CUSTOMER -- `C1` and `C1g` are the electricity
    and gas legs of one account -- while the arm's own decision log is keyed by BILLING ACCOUNT.
    `_priced_terms_by_account` already folds one way; anything that wants per-account money against
    per-account renewal depth has to fold the same way or the two columns are on different
    populations. A per-fuel-leg column would also split a dual-fuel household's contribution in two
    (72 of 154 accounts on the 2026-09-18 book are dual fuel), which halves what a concentration
    reading says about concentration -- the flattering direction, arrived at by not choosing.

    A ROW WITH NO READABLE `customer_id` RAISES rather than being skipped. The whole point of this
    column is that it sums to `total_net_gbp`; a silently dropped row makes the decomposition
    disagree with the total it decomposes by an amount nobody can see, and a reader checking the
    two against each other would find a gap with no named cause.
    """
    folded: dict[str, float] = collections.defaultdict(float)
    for index, record in enumerate(records):
        customer_id = record.get("customer_id") if isinstance(record, Mapping) else None
        if not isinstance(customer_id, str) or not customer_id:
            raise ValueError(
                "settled record {} carries no readable `customer_id` ({!r}), so its net margin "
                "cannot be attributed to an account. Refusing to drop it: the per-account column "
                "would then no longer sum to `total_net_gbp` and nothing would say by how much."
                .format(index, customer_id))
        folded[_billing_account_id(customer_id)] += float(record.get("net_margin_gbp", 0.0) or 0.0)
    return dict(folded)


#: Tolerance of the arrears reconciliation: to the penny, per billing account.
ARREARS_RECONCILIATION_TOLERANCE_GBP = 0.005


def _arrears_lines_by_billing_account(phase2b: dict) -> dict[str, dict[str, float]] | None:
    """Phase 4c's per-customer arrears lines (`simulation.arrears_engine.book_arrears_lines`)
    folded to the billing account, on the same key as `net_by_billing_account_gbp`. None when
    the run predates the lines -- an absent reading, never an empty one."""
    by_customer = phase2b.get("arrears_lines_by_customer")
    if not isinstance(by_customer, dict):
        return None
    folded: dict[str, dict[str, float]] = {}
    for customer_id, lines in by_customer.items():
        row = folded.setdefault(_billing_account_id(customer_id),
                                dict.fromkeys(ARREARS_LINE_KEYS, 0.0))
        for key in ARREARS_LINE_KEYS:
            row[key] += float(lines[key])
    # Six places, not two: an account's lines are nine figures, and rounding each to the penny
    # before the identity re-adds them can put the sum 4.5p off a net that was never wrong.
    return {account: {k: round(v, 6) for k, v in row.items()} for account, row in folded.items()}


def arrears_line_net(lines: dict[str, float]) -> float:
    """The net an account's arrears lines imply, by the identity `book_arrears_lines` states."""
    return (lines["pre_4c_net_gbp"] + lines["placeholder_bad_debt_released_gbp"]
            - (lines["write_off_at_close_gbp"] + lines["write_off_statute_barred_gbp"]
               + lines["stayer_provision_gbp"] + lines["line_rounding_gbp"]
               - lines["unbooked_bad_debt_gbp"])
            + (lines["dca_recovery_gbp"] - lines["unbooked_recovery_gbp"]))


def arrears_reconciliation(net_by_account: dict[str, float],
                           lines_by_account: dict[str, dict[str, float]] | None) -> dict:
    """Do the arrears lines plus the pre-4c trading net rebuild each account's realised net, to
    the penny? Every account in either column is graded; one missing from a side reads 0 there,
    so an account the lines never saw is a residual, not a skip."""
    if lines_by_account is None:
        return {"reconciles": None,
                "why_not": "this run carries no `arrears_lines_by_customer`, so its arrears "
                           "charge cannot be decomposed per account"}
    zero = dict.fromkeys(ARREARS_LINE_KEYS, 0.0)
    residuals = {}
    for account in sorted(set(net_by_account) | set(lines_by_account)):
        residual = (float(net_by_account.get(account, 0.0))
                    - arrears_line_net(lines_by_account.get(account, zero)))
        if abs(residual) >= ARREARS_RECONCILIATION_TOLERANCE_GBP:
            residuals[account] = round(residual, 6)
    return {"reconciles": not residuals,
            "accounts_graded": len(set(net_by_account) | set(lines_by_account)),
            "accounts_off_by_a_penny_or_more": residuals,
            "tolerance_gbp": ARREARS_RECONCILIATION_TOLERANCE_GBP}


def home_move_successor_of() -> dict[str, str]:
    """Successor billing account -> the predecessor billing account whose churn activated it.

    Read off the REGISTERED home-move successors (`supply_book.successor_supply_points`), which
    a churn's `home_move_won` activated until 2026-10-10. That roll is retired (a switcher vacates
    no property), so no run since activates a successor; this reads captures made before it. A
    successor tenure carries a new billing key, so an account-keyed partition files it apart from
    the decision that caused it: on seed 44444 the value arm's price churned C5 and C5_2 existed
    in that arm only, splitting one decision into C5 in D and C5_2 in roster-only
    (`SEAT_FINDING_THE_ROSTER_ONLY_1345_ON_SEED_44444_IS_C5S_HOME_MOVE_SUCCESSOR_...2026-09-29`).

    NOT the runtime market replacements `saas.customers.make_acquired_customer` also stamps with
    `successor_of`: that key there names the property profile a new household was cloned from,
    and whether a replacement belongs with the churn that freed its slot is not established.
    """
    from company.interfaces.supply_book import successor_supply_points

    return {_billing_account_id(p["customer_id"]): _billing_account_id(p["successor_of"])
            for p in successor_supply_points()}


def fold_by_successor(diff_by_account: dict[str, float], members: list[str],
                      successor_of: dict[str, str], roster_only: list[str]) -> float:
    """`diff_by_account` summed over `members` plus every ROSTER-ONLY successor whose predecessor
    is a member -- one supply point's lineage, one decision. A diagnostic beside the pre-
    registered partition, never a re-grade of it.

    Roster-only and not any successor: a successor tenure present in BOTH arms was not caused by
    the arms deciding differently (the predecessor left in both), and its own renewals are graded
    where they fall. Folding it moves decided-alike money into D -- C3_2 on seeds 33333/44444."""
    chosen = set(members)
    chosen |= {s for s in roster_only if successor_of.get(s) in chosen}
    return sum(diff_by_account[a] for a in chosen if a in diff_by_account)


def retention_offer_fields(event: dict) -> dict:
    """What the retention offer did at one renewal, read off the world's own event (2026-11-17).

    THE_VALUE_TEST_REDESIGN s.12a put the value arm's GBP 1.21 loss on A's belief down to offers the
    twin made and A withdrew, by inference: at held rolls the twin kept households whose roll sat
    above their logged `p_retain`, and the sidecar had no field saying an offer was made. An offered
    event's `effective_retention_probability` is ALREADY the post-offer figure, so it cannot tell a
    save from a plain stay; `p_stay_without_offer` can.

    `offer_held` is True only where the household renewed on a roll it would have left on at the
    full rate (`roll > p_stay_without_offer`, `retention_offer.stays_at_offer`'s own test). The
    event's roll is the 4-dp copy, so a roll within 5e-5 of the boundary can grade either way.
    Every field is None on an event that predates the offer fields: unknown, never "no offer"."""
    offered = event.get("retention_offered")
    p_full = event.get("p_stay_without_offer")
    held = None
    if offered is False:
        held = False
    elif offered and p_full is not None and event.get("random_roll") is not None:
        held = event.get("event_type") == "renewed" and event["random_roll"] > p_full
    return {"retention_offered": offered,
            "retention_discount_pct": event.get("retention_discount_pct"),
            "p_stay_without_offer": p_full,
            "p_stay_at_offered_rate": event.get("p_stay_at_offered_rate"),
            "offer_held": held}


#: The routes by which a household's supply with us ends, as `account_exits` names them.
EXIT_ROUTES = ("priced_renewal", "default_tariff", "erroneous_gain_returned", "move_out",
               "registration_loss_unattributed")


def account_exits(phase2b: dict) -> dict[str, dict]:
    """The date each billing account CEASED supply, whatever ended it, and the route and cause.

    `left_at` below is only the priced-renewal departure. A household that left from the default
    tariff (an `svt_decisions` row, never a `customer_events` one) or moved out had no exit date in
    the sidecar, so a kept household's realised tenure was only a bracket
    (`what_a_kept_household_is_worth_beyond_one_term_2026-11-24.md` s.4-5).

    THE DATE IS THE RUN'S OWN: `leg_departures` is written at every registration loss with the
    date no leg supplies on or after, and `home_move_outs` carries each move date. A move the
    household took us with (`followed_household`) is not an exit. The route is read by matching
    the loss to the decision row that made it; a loss no row explains is kept, dated, as
    `registration_loss_unattributed` rather than dropped. A household leaves once: the earliest
    exit is its exit. An account absent here was on supply at the run's end (censored)."""
    priced = {(_billing_account_id(e["customer_id"]), e["event_date"][:10]): e.get("departure_cause")
              for e in (phase2b.get("customer_events") or [])
              if isinstance(e, dict) and e.get("event_type") == "churned"}
    svt = {(d["customer_id"], d["event_date"][:10]): d.get("departure_cause")
           for d in (phase2b.get("svt_decisions") or [])
           if isinstance(d, dict) and d.get("event_type") == "churned"}
    returned = {(_billing_account_id(g["customer_id"]), g["returned_on"][:10])
                for g in (phase2b.get("erroneous_gains_returned") or [])
                if isinstance(g, dict) and g.get("returned_on")}
    candidates: list[tuple[str, str, str, str | None]] = []
    losses = phase2b.get("leg_departures")
    if losses is None:
        # A run from before `leg_departures` was returned: its two rolled routes still date.
        candidates += [(a, d, "priced_renewal", c) for (a, d), c in priced.items()]
        candidates += [(a, d, "default_tariff", c) for (a, d), c in svt.items()]
    for loss in losses or []:
        key = (loss["household"], loss["event_date"][:10])
        if key in priced:
            candidates.append((*key, "priced_renewal", priced[key]))
        elif key in svt:
            candidates.append((*key, "default_tariff", svt[key]))
        elif key in returned:
            candidates.append((*key, "erroneous_gain_returned", None))
        else:
            candidates.append((*key, "registration_loss_unattributed", None))
    followed = {(m["billing_account"], m["move_out_date"][:10])
                for m in (phase2b.get("move_with_us_log") or [])
                if m.get("moves_with_us") and m.get("not_supplied_reason") is None}
    # Per HOUSEHOLD and date, not per leg: a gas leg that could not follow a household that did is
    # still a household on supply with us.
    followed |= {(m["household"], m["move_date"][:10]) for m in phase2b.get("home_move_outs") or []
                 if m.get("followed_household")}
    for move in phase2b.get("home_move_outs") or []:
        key = (move["household"], move["move_date"][:10])
        if key in followed:
            continue
        candidates.append((*key, "move_out", None))
    out: dict[str, dict] = {}
    for account, day, route, cause in sorted(candidates, key=lambda c: c[1]):
        out.setdefault(account, {"date": day, "route": route, "cause": cause})
    return out


def _decisions_by_billing_account(result: dict) -> dict[str, dict]:
    """The per-account facts `SEAT_RESULT_PROS_2016_0098S_4218_...` had to read out of a log:
    when the account left, its first renewal's `p_retain` against its roll, how many renewals
    the world decided for it, how many bills the supplier issued it, and -- for a home-move
    successor tenure -- the predecessor whose churn activated it (`home_move_successor_of`).
    `ceased` is the date supply ended by ANY route (`account_exits`); `left_at` stays the
    priced-renewal departure alone, as earlier sidecars read it."""
    from company.interfaces.bill_assembly import issued_bills

    out: dict[str, dict] = {}
    successors = home_move_successor_of()

    def row(account: str) -> dict:
        return out.setdefault(account, {"left_at": None, "first_renewal": None,
                                        "renewal_decisions": 0, "bills_issued": 0,
                                        "successor_of": successors.get(account),
                                        "renewals": []})

    events = sorted((e for e in (result["phase2b"].get("customer_events") or [])
                     if isinstance(e, dict) and e.get("random_roll") is not None),
                    key=lambda e: e["event_date"])
    for event in events:
        r = row(_billing_account_id(event["customer_id"]))
        r["renewal_decisions"] += 1
        # EVERY RENEWAL, not only the first (2026-10-03). Most of a seed's selection variance sits
        # on accounts whose survival paths split between the arms, and a split can happen at any
        # renewal. Estimating what a split is worth in EXPECTATION, rather than by the one roll
        # that landed, needs both arms' P(stay) at each renewal, and the shared roll says which
        # renewals could have split.
        r["renewals"].append({"date": event["event_date"],
                              "p_retain": event.get("effective_retention_probability"),
                              "roll": event["random_roll"], "outcome": event["event_type"],
                              "departure_cause": event.get("departure_cause"),
                              **retention_offer_fields(event)})
        if r["first_renewal"] is None:
            r["first_renewal"] = {"date": event["event_date"],
                                  "p_retain": event.get("effective_retention_probability"),
                                  "roll": event["random_roll"], "outcome": event["event_type"]}
        if event["event_type"] == "churned" and r["left_at"] is None:
            r["left_at"] = event["event_date"]
    for bill in issued_bills(result.get("bills") or []):
        row(_billing_account_id(bill["customer_id"]))["bills_issued"] += 1
    # THE YEARS AN ACCOUNT SPENT ON THE DEFAULT TARIFF, counted beside its fixed-term renewals
    # (2026-10-03). 86 of 165 settled accounts reached no priced renewal on the 2025 seeds, and the
    # SVT segment's yearly decisions are logged apart, in `svt_decisions`, never in
    # `customer_events`. Counted here so "those accounts were on the cap, where the arm has no lever"
    # is a number in the artefact rather than an inference.
    for decision in (result["phase2b"].get("svt_decisions") or []):
        if isinstance(decision, dict) and decision.get("customer_id"):
            r = row(_billing_account_id(decision["customer_id"]))
            r["svt_segment_decisions"] = r.get("svt_segment_decisions", 0) + 1
    exits = account_exits(result["phase2b"])
    for account, exit_ in exits.items():
        row(account)["ceased"] = exit_
    for r in out.values():
        r.setdefault("ceased", None)
    return out


#: The fields of one arm's renewal log that say what it DECIDED -- b6a21c885's list, verbatim.
RENEWAL_DECISION_FIELDS = ("customer_id", "commodity", "term_start", "declined",
                           "chosen_margin_gbp_per_mwh", "offered_rate_gbp_per_mwh")


#: What the arm BELIEVED about the money a renewal's household owes, carried beside the decision
#: and never compared as one (2026-10-03): the bad debt the arm charged this renewal per year, and
#: the expected loss on the balance it already owed. A run reports them so a reader can see the
#: payment history reached the price; `decided_differently_by_account` never reads them.
RENEWAL_BELIEF_FIELDS = ("believed_bad_debt_gbp_per_year", "receivable_expected_loss_gbp",
                         # The ex-ante size the split-path control variate weights each renewal by
                         # (SEAT_PREREG_A_SPLIT_PATH_CONTROL_VARIATE_..._2026-10-03.md): fixed before
                         # the roll, so weighting by it cannot bias the variate's zero mean.
                         "believed_expected_value_gbp")


def _renewal_decision_rows(arm_result: dict | None) -> list[dict] | None:
    """Every row of one arm's renewal log, declines included, cut to what the arm decided.
    None when the arm did not run -- absent, never an empty list that reads as "decided nothing"."""
    if arm_result is None:
        return None
    log = (arm_result.get("phase2b") or {}).get("value_arm_log") or []
    return [{f: e.get(f) for f in (*RENEWAL_DECISION_FIELDS, *RENEWAL_BELIEF_FIELDS)}
            for e in log if isinstance(e, dict)]


def decided_differently_by_account(value_rows: list[dict] | None,
                                   level_rows: list[dict] | None) -> dict[str, dict] | None:
    """Join the two arms' renewals on (customer_id, commodity, term_start) and count, per billing
    account, the renewals the arms decided differently.

    A renewal in BOTH logs is decided differently when one arm declined and the other priced, or
    both priced at different offered rates. A renewal in ONE log only is a ROSTER difference --
    the books had already diverged, so the arms never faced the same decision -- and it is
    counted apart, never as "different" (b6a21c885 §1.2). Accounts with no difference of either
    kind are listed with zeros, so an absent account means it renewed in neither log.
    """
    if value_rows is None or level_rows is None:
        return None

    def keyed(rows):
        return {(r["customer_id"], r["commodity"], r["term_start"]): r for r in rows}

    value, level = keyed(value_rows), keyed(level_rows)
    out: dict[str, dict] = {}
    for key in sorted(set(value) | set(level), key=lambda k: tuple(map(str, k))):
        row = out.setdefault(_billing_account_id(key[0]), {
            "renewals_in_both_logs": 0, "declined_in_one_arm_only": 0,
            "offered_a_different_rate": 0, "in_value_log_only": 0, "in_level_log_only": 0})
        v, lv = value.get(key), level.get(key)
        if lv is None:
            row["in_value_log_only"] += 1
            continue
        if v is None:
            row["in_level_log_only"] += 1
            continue
        row["renewals_in_both_logs"] += 1
        if bool(v["declined"]) != bool(lv["declined"]):
            row["declined_in_one_arm_only"] += 1
        elif not v["declined"] and _rates_differ(v["offered_rate_gbp_per_mwh"],
                                                 lv["offered_rate_gbp_per_mwh"]):
            row["offered_a_different_rate"] += 1
    for row in out.values():
        row["decided_differently"] = row["declined_in_one_arm_only"] + row["offered_a_different_rate"]
    return out


def _rates_differ(a, b) -> bool:
    """Two offered rates differ unless both are numbers within a millionth of a pound per MWh.
    A missing rate on a priced row is a difference, not a match: it cannot be shown equal."""
    if not isinstance(a, (int, float)) or not isinstance(b, (int, float)):
        return True
    return abs(float(a) - float(b)) > 1e-6


def realised_metrics(result: dict) -> dict:
    """What the WORLD did to one arm's book. Nothing the company believed appears here.

    Every key is an outcome the supplier could only find out by living through the term:
    settled margin, the accounts that actually left, the money that actually failed to arrive.
    `expected_value_gbp` -- the quantity the arm maximises -- is deliberately absent, because a
    comparison that included it would be scoring the arm on its own objective.

    THE NET MARGIN IS SUMMED FROM THE ROWS, NOT READ OFF THE RUN'S SUMMARY, and that is the
    repair of a defect this artefact published (2026-08-28). `phase2b["total_net"]`,
    `["total_bad_debt"]` and `["final_treasury"]` are scalars frozen at
    `simulation/run_phase2b.py:2499-2503`. `simulation/run_phase4c_on_phase2b.py` then mutates
    `phase2b["all_records"]` IN PLACE -- `apply_emergent_bad_debt` replaces the flat-rate
    provision with the arrears model's realised write-offs, `apply_debt_recovery` credits back
    the DCA proceeds, and both carry the delta through the treasury column -- and nothing
    refreshes those three scalars. So the arm block published GBP 113,282.62 of control-arm net
    while `gross_to_net_bridge`, walking the very same list, published GBP 153,244.79: the
    entire GBP 39,962.17 difference is the bad-debt line moving between the two reads, to the
    penny (46,428.5849 provisioned against 6,466.41 realised).

    IT WAS NEVER A SETTLED-VERSUS-BANKED PAIR. Both figures are SETTLED; one is stale. The
    superseded read is kept as `provisioned_*` under its own declared clock rather than deleted,
    because deleting it leaves the next reader who meets `total_net` in a run dict with no way
    to tell which of the two they are holding -- and one of those readers,
    `saas/reporting/annual_report.py:916`, is still publishing it as the site's final treasury
    beside a realised net margin (`WORKER_FINDING_THE_PUBLISHED_TREASURY_IS_ON_A_SUPERSEDED_
    CLOCK_2026-08-28`).
    """
    phase2b = result["phase2b"]
    ev = result["enterprise_value"]["portfolio"]

    def figure(key: str) -> float:
        """A missing key RAISES rather than defaulting to 0.0.

        THE FIRST RUN OF THIS FILE PROVED WHY (2026-08-26). `total_revenue` is not a key this
        run emits -- the revenue-side figure is `total_gross` -- and a `.get(key, 0.0)` reported
        GBP 0 revenue for BOTH arms, identical, so the delta was a clean zero and nothing looked
        wrong. That is the fail-silent pattern R15 names, in the file whose whole job is to say
        what actually happened. A metric that cannot find its own figure has to say so."""
        if key not in phase2b:
            raise KeyError(
                f"{key!r} is not in this run's output, so the comparison cannot report it. "
                "A zero here would be indistinguishable from a real zero.")
        return phase2b[key]

    # The same refusal as `figure()`, one level down: an arm with no rows cannot be scored on
    # the realised clock, and a zero-filled block would be indistinguishable from an arm whose
    # world happened to settle to nothing. `_bridge_one_arm` refuses on identical grounds.
    records = phase2b.get("all_records")
    if not isinstance(records, (list, RecordTable)) or not records:
        raise ValueError(
            "this arm's run carries no `phase2b.all_records`, so its realised net margin "
            "cannot be summed and only the superseded provisioned scalars would remain. "
            "Refusing to report a figure on a clock this run cannot support.")
    realised_net = sum(float(r.get("net_margin_gbp", 0.0) or 0.0) for r in records)
    realised_bad_debt = sum(float(r.get("bad_debt_gbp", 0.0) or 0.0) for r in records)
    realised_treasury = float(records[-1].get("treasury_cash_balance_gbp", 0.0) or 0.0)
    net_by_account = _net_by_billing_account(records)
    arrears_lines = _arrears_lines_by_billing_account(phase2b)

    return {
        "total_net_gbp": realised_net,
        # THE SAME SUM, CUT BY BILLING ACCOUNT, and the field `selection_residual_decomposition.
        # WHAT_IS_MISSING` named as the one thing no artefact on disk carried. `total_net_gbp`
        # above is `sum(net_by_billing_account_gbp.values())` to floating-point exactly -- the
        # fold is over the same rows with the same accessor -- and `_net_by_billing_account`
        # refuses a row whose `customer_id` it cannot read rather than dropping it silently,
        # because a dropped row would make the column quietly disagree with the total it is a
        # decomposition of.
        "net_by_billing_account_gbp": net_by_account,
        # THE SAME COLUMN DECOMPOSED: each account's pre-4c trading net and the arrears lines
        # that took it to the figure above, under a reconciliation graded here rather than
        # trusted. Without it the C1 bracket could name PROS-2016-0098's -5,659.81 but not
        # split it into write-off, recovery and released placeholder.
        "arrears_lines_by_billing_account_gbp": arrears_lines,
        "arrears_reconciliation": arrears_reconciliation(net_by_account, arrears_lines),
        "decisions_by_billing_account": _decisions_by_billing_account(result),
        # THE D2 DEPTH VECTOR, on the same key as the column above, so depth is a REGRESSOR
        # against per-account money instead of the seed-level constant it has been. Counted as
        # DISTINCT PRICED TERM STARTS per billing account and NOT as log entries: a decline
        # leaves the rate untouched, so it is not a renewal this arm priced, and `renewals_priced_
        # by_the_arm` below (which counts every log row, declines included) is deliberately a
        # different and larger number. Empty on the control arm, which prices nothing -- that is
        # a real zero, not a missing reading, and the arm's own `renewals_priced_by_the_arm` says
        # so on the same block.
        "renewals_priced_by_account": {
            account: len(terms) for account, terms
            in _priced_terms_by_account(phase2b.get("value_arm_log") or []).items()},
        # GROSS, and named for it (R14: no financial figure without its basis). This is revenue
        # minus wholesale, before levies, network, capital and bad debt -- the same basis
        # `simulation/portfolio_pnl.py` uses, and NOT the net line above.
        "total_gross_margin_gbp": figure("total_gross"),
        # The line that closed the 2026-08-26 gross-fell-while-net-rose divergence, and it was
        # in the run's output all along, unreported. Publishing gross and net without the
        # deductions between them left a GBP 30,924 gap that had to be recorded as
        # `observed and unexplained` -- see `gross_to_net_bridge` for the full walk.
        "total_capital_cost_gbp": figure("total_capital"),
        "total_bad_debt_gbp": realised_bad_debt,
        "final_treasury_gbp": realised_treasury,
        # THE SUPERSEDED READ, KEPT AND NAMED rather than dropped. See this function's docstring.
        #
        # READ FROM THE `provisioned_` NAMES, not from the bare ones (2026-08-28, second pass).
        # When this block was first written the bare scalars WERE the provisioned reading,
        # because nothing refreshed them. `simulation/settlement_clocks.refresh_settlement_
        # scalars` now re-derives the bare names from the mutated rows and preserves the
        # settlement loop's fold under `provisioned_*`, which is what stops every other consumer
        # reading a stale figure -- and would have silently turned these three labels into a
        # NEW instance of the very class they document, publishing realised figures under a
        # provisioned name. `figure()` still raises on a missing key, so a run that predates the
        # refresh is refused here rather than mislabelled.
        "provisioned_net_gbp": figure("provisioned_total_net"),
        "provisioned_bad_debt_gbp": figure("provisioned_total_bad_debt"),
        "provisioned_final_treasury_gbp": figure("provisioned_final_treasury"),
        "enterprise_value_gbp": ev["enterprise_value_gbp"],
        "account_count": ev["account_count"],
        "churned_accounts": len(phase2b.get("churned_billing_accounts", [])),
        # NOT a realised figure and labelled so: how many renewals the arm priced at all. It is
        # here because a delta of zero has two causes and only this number separates them.
        "renewals_priced_by_the_arm": len(phase2b.get("value_arm_log", [])),
        # THE CLOCK TRAVELS WITH THE FIGURE, in the block, not in a module constant the reader
        # of the JSON never sees. `clock_audit` reads these labels back out of the artefact, so
        # mislabelling one is a detectable act rather than a silent one.
        "clocks": dict(ARM_FIGURE_CLOCKS),
    }


#: The deduction lines that sit BETWEEN `total_gross` and `total_net`, each named with the
#: record fields it is summed from. Electricity and gas book the same economic line under
#: different keys, so both are summed into one bridge line rather than reported as two
#: half-visible ones. Source of truth for the identity: `sim.risk_engine.compute_net_margin`
#: as called from `simulation/hedged_settlement.py` (elec) and `simulation/gas_settlement.py`
#: (gas), plus the bad-debt deduction applied in `simulation/run_phase2b.py`.
GROSS_TO_NET_LINES = (
    ("policy_and_levies_gbp", ("policy_cost_gbp", "gas_policy_cost_gbp"),
     "RO + CfD + CCL + CM + FiT + SoLR mutualisation (elec), CCL + GGL (gas)"),
    ("network_gbp", ("network_cost_gbp", "gas_network_cost_gbp"),
     "DUoS + TNUoS unit charges (elec), transportation + metering (gas)"),
    ("capital_cost_gbp", ("capital_cost_gbp",),
     "cost of collateral, sized once per term and allocated across the periods that settled"),
    ("bad_debt_gbp", ("bad_debt_gbp",),
     "money billed that never arrived, deducted from net in run_phase2b"),
)


def _bridge_one_arm(result: dict) -> dict:
    """Walk ONE arm's settled ledger and sum every line between gross and net.

    From `phase2b.all_records` -- the world's own rows -- and NOT from the run's summary
    totals, because the summary publishes only three of the five lines and the two it omits
    are the two that turned out to matter.

    THE RESIDUAL IS THE CONTROL (R15). This does not assert that the five lines account for
    the whole difference; it computes `net - (gross - deductions)` and publishes it. A cost
    line that exists in the world and is missing from `GROSS_TO_NET_LINES` shows up here as a
    non-zero number instead of being silently absorbed into one of the lines that IS listed --
    which is the difference between a decomposition and a plausible story. A per-line
    `.get(field, 0.0)` would otherwise be exactly the fail-open pattern `realised_metrics`
    already refuses for the top-level figures: elec and gas records genuinely carry different
    key sets, so a missing key cannot be an error at the record level, and the residual is
    where a missing key at the LEDGER level becomes visible.
    """
    records = (result.get("phase2b") or {}).get("all_records")
    if not isinstance(records, (list, RecordTable)) or not records:
        raise ValueError(
            "this arm's run carries no `phase2b.all_records`, so the gross-to-net bridge "
            "cannot be walked. A zero-filled bridge would be indistinguishable from a run "
            "in which every deduction happened to be zero.")

    lines = {name: 0.0 for name, _fields, _why in GROSS_TO_NET_LINES}
    gross = net = revenue = wholesale = volume_kwh = 0.0
    for record in records:
        if not isinstance(record, Mapping):
            continue
        gross += float(record.get("margin_gbp", 0.0) or 0.0)
        net += float(record.get("net_margin_gbp", 0.0) or 0.0)
        revenue += float(record.get("revenue_gbp", 0.0) or 0.0)
        wholesale += float(record.get("wholesale_cost_gbp", 0.0) or 0.0)
        volume_kwh += float(record.get("consumption_kwh", 0.0) or 0.0)
        for name, fields, _why in GROSS_TO_NET_LINES:
            for field in fields:
                lines[name] += float(record.get(field, 0.0) or 0.0)

    deductions = sum(lines.values())
    return {
        "records": len(records),
        "gross_margin_gbp": gross,
        **lines,
        "total_deductions_gbp": deductions,
        "net_margin_gbp": net,
        # net MINUS what the five lines predict it should be. Not an error bar: a named hole.
        "unexplained_residual_gbp": net - (gross - deductions),
        # Gross itself splits two ways, and a fall in gross means one of these moved.
        "revenue_gbp": revenue,
        "wholesale_cost_gbp": wholesale,
        "volume_kwh": volume_kwh,
    }


def gross_to_net_bridge(control: dict, value: dict) -> dict:
    """Why net can rise while gross falls -- decomposed into named cost lines, per arm.

    THE DEFECT THIS ANSWERS (2026-08-26, this file's own artefact): the A/B reported gross
    margin FALLING by GBP 14,151 while net margin ROSE by GBP 16,773, and could attribute
    only GBP 2,591 of the GBP 30,924 gap to bad debt. The rest was written down as *observed
    and unexplained*, with volume-lost-to-churn recorded as an INFERRED candidate. It was
    unexplained because the instrument published gross, bad debt and net and nothing in
    between -- three of five lines -- so the two largest terms had nowhere to appear.

    Every line here is a sum over the world's own settled rows, so the sign convention is
    fixed and stated once: each `*_gbp` deduction line is a POSITIVE cost, and its
    contribution to the net delta is MINUS its delta. `net_delta_reconstructed_gbp` adds
    those contributions up; `reconstruction_error_gbp` is what it misses. A decomposition
    that does not close is a decomposition that has not been done, and this says which.

    THE RESIDUAL IS DELIBERATELY NOT A CONTRIBUTION, and the first draft of this function
    had it as one. With the residual in the sum, `reconstructed` reduces algebraically to
    `net_delta` for ANY set of lines whatsoever -- including the empty set -- so
    `reconstruction_closes` was a constant `True` reporting itself as a check. That is R15's
    TAUTOLOGY pattern written into the control built to close an unexplained gap, which
    would have been a fitting way to fail. Excluded, the sum closes only when the named
    lines really are all the lines, and `reconstruction_error_gbp` is exactly the residual
    delta it misses.
    """
    control_side = _bridge_one_arm(control)
    value_side = _bridge_one_arm(value)

    contributions = {
        # Gross carries its own sign: more gross is more net.
        "gross_margin_gbp": value_side["gross_margin_gbp"] - control_side["gross_margin_gbp"],
    }
    for name, _fields, _why in GROSS_TO_NET_LINES:
        # A deduction FALLING is a net gain, hence the inversion, applied once, here.
        contributions[name] = -(value_side[name] - control_side[name])

    net_delta = value_side["net_margin_gbp"] - control_side["net_margin_gbp"]
    reconstructed = sum(contributions.values())
    ranked = sorted(contributions.items(), key=lambda kv: -abs(kv[1]))

    return {
        "what_this_is": (
            "The arithmetic between gross and net, per arm, summed from the world's own "
            "settled records. Answers `gross fell and net rose` with named lines and "
            "figures instead of a candidate list."
        ),
        "clock": "settled-realised",
        "basis": (
            "R14 -- SETTLED-REALISED. Every figure is summed from phase2b.all_records AS THEY "
            "STAND AFTER the arrears engine, which is the same read the arm blocks now use and "
            "the same sum the site publishes. Not billed. Not banked -- this world has no "
            "banked clock; see `clock_definitions`. Until 2026-08-28 the arm blocks read "
            "run_phase2b's frozen pre-arrears scalars instead, so this bridge and the arm block "
            "published two different net margins for the same arm, GBP 39,962.17 apart."
        ),
        "line_definitions": {
            name: {"summed_from": list(fields), "is": why}
            for name, fields, why in GROSS_TO_NET_LINES
        },
        "control_arm": control_side,
        "value_arm": value_side,
        "net_delta_contribution_gbp": dict(ranked),
        "largest_contribution": ranked[0][0] if ranked else None,
        "net_delta_gbp": net_delta,
        "net_delta_reconstructed_gbp": reconstructed,
        # THE CONTROL ON THE CONTROL, and it is NOT a tautology: the residual is excluded
        # from the sum above, so a cost line that exists in the world and is missing from
        # GROSS_TO_NET_LINES lands here as a number rather than being absorbed. If this is
        # not ~0 the lines above do not add up to the headline and the attribution is not to
        # be quoted, whatever it says.
        "reconstruction_error_gbp": reconstructed - net_delta,
        "reconstruction_closes": abs(reconstructed - net_delta) < 0.01,
        "unexplained_residual_delta_gbp": (
            value_side["unexplained_residual_gbp"] - control_side["unexplained_residual_gbp"]),
    }


def operating_cost_off_the_clock(control: dict, value: dict) -> dict:
    """The account-6100 read-visit cost per arm, which the settled clock above cannot see.

    Every verdict in this artefact sums `net_margin_gbp` from the world's settled records, and
    the read visits the billing run sends post to the company's ledger, not to those records
    (WORKER_FINDING_THE_READ_INSTRUCTION_IS_ON_AND_CHARGES_469_VISITS_NOT_582_..._2026-10-21).
    While both arms send the same visits that is harmless; an arm whose policy changes how many
    visits go out would win or lose money no verdict here counts. So the cost is published per
    arm with its delta, and `moves_the_verdict` says whether the delta could flip the sign of the
    settled net delta at the upper price. Cost-to-serve, the other 6100 cost, is not carried by
    an in-memory run (the reporting layer builds it) and is named here as absent, not zero.
    """
    from company.billing.read_duty_register import read_duty_summary

    def arm(result: dict) -> dict:
        bills = result.get("bills")
        if not bills:
            return {"visits": None, "reason": "this arm's run carries no bills"}
        return read_duty_summary(bills)["visit_cost"]

    c, v = arm(control), arm(value)
    out = {
        "what_this_is": "read visits sent per arm and what they were charged (account 6100); "
                        "NOT in any settled-clock figure above",
        "control_arm": c, "value_arm": v,
        "cost_to_serve": {"available": False, "reason": (
            "built by saas/reporting from the published run, never in the A/B's in-memory result")},
    }
    if c.get("visits") is None or v.get("visits") is None:
        out.update(delta_visits=None, moves_the_verdict=None,
                   reason="an arm's bills do not say which instructions sent a visit")
        return out
    delta_charged = v["charged_gbp"] - c["charged_gbp"]
    delta_upper = v["upper_bound_gbp"] - c["upper_bound_gbp"]
    settled = (_bridge_one_arm(value)["net_margin_gbp"]
               - _bridge_one_arm(control)["net_margin_gbp"])
    out.update(
        delta_visits=v["visits"] - c["visits"],
        delta_charged_gbp=round(delta_charged, 2), delta_upper_bound_gbp=round(delta_upper, 2),
        settled_net_delta_gbp=round(settled, 2),
        # The sign the settled verdict reports, against the sign once the visits are deducted.
        moves_the_verdict=(settled > 0) != (settled - delta_upper > 0),
    )
    return out


def churn_volume_attribution(control: dict, value: dict) -> dict:
    """Test the INFERRED candidate: was the gross fall the volume of the extra churned accounts?

    The 2026-08-26 reading offered `volume lost to the two extra churned accounts` as an
    explanation and was careful to label it inferred. This measures it: split BOTH ledgers by
    whether a row's billing account churned in one arm and not the other, and report the
    volume and gross those rows carry. If the differentially-churned accounts hold a small
    share of the gross fall, the candidate is RULED OUT and says so -- which is a finding, not
    a failure. The whole point of writing it down is that it can come back negative.
    """
    def rosters(result):
        return set((result.get("phase2b") or {}).get("churned_billing_accounts") or [])

    control_churned, value_churned = rosters(control), rosters(value)
    differential = sorted(control_churned.symmetric_difference(value_churned))
    differential_set = set(differential)

    def split(result):
        records = (result.get("phase2b") or {}).get("all_records") or []
        buckets = {"differentially_churned": {"gross_gbp": 0.0, "volume_kwh": 0.0},
                   "everyone_else": {"gross_gbp": 0.0, "volume_kwh": 0.0}}
        for record in records:
            if not isinstance(record, Mapping):
                continue
            customer_id = record.get("customer_id")
            if not isinstance(customer_id, str):
                continue
            key = ("differentially_churned"
                   if _billing_account_id(customer_id) in differential_set
                   else "everyone_else")
            buckets[key]["gross_gbp"] += float(record.get("margin_gbp", 0.0) or 0.0)
            buckets[key]["volume_kwh"] += float(record.get("consumption_kwh", 0.0) or 0.0)
        return buckets

    control_split, value_split = split(control), split(value)
    gross_delta = sum(v["gross_gbp"] for v in value_split.values()) - sum(
        v["gross_gbp"] for v in control_split.values())
    differential_gross_delta = (value_split["differentially_churned"]["gross_gbp"]
                                - control_split["differentially_churned"]["gross_gbp"])
    share = (differential_gross_delta / gross_delta) if gross_delta else None

    return {
        "what_this_is": (
            "Whether the accounts that churned under ONE arm and not the other carry the "
            "gross-margin fall. Measured, so it can rule the candidate out."
        ),
        "differentially_churned_accounts": differential,
        "control_only": sorted(control_churned - value_churned),
        "value_only": sorted(value_churned - control_churned),
        "control_arm": control_split,
        "value_arm": value_split,
        "gross_delta_gbp": gross_delta,
        "gross_delta_from_differentially_churned_gbp": differential_gross_delta,
        "share_of_gross_delta": share,
        "volume_delta_kwh": (
            sum(v["volume_kwh"] for v in value_split.values())
            - sum(v["volume_kwh"] for v in control_split.values())),
    }


def weather_store_digest() -> str | None:
    """One sha256 over the three files `WeatherWorldSource.load()` reads, or `None` if one is gone.

    `run_phase2b.main` re-reads the store from the WORKING TREE on every arm, so an arm is run
    against whatever bytes are on disk when it starts -- and a tree that is landed into mid-run
    (the executor worktree is) swaps the world between arms. That happened on 2026-09-29: seed
    88888's level arm ran on the store `f0ba399a4` replaced under it, every identity check passed,
    and +2,484 of the +2,464 "moved where nothing was decided" was the swap
    (`SEAT_FINDING_A_MULTI_ARM_RUN_REREADS_THE_WEATHER_STORE_FROM_A_TREE_THAT_MOVES_UNDER_IT_
    2026-09-29`). `producing_commit` cannot see it: it names the code Python bound at start.

    The paths are `sim.weather_world`'s own, never restated here, so a store that moves or grows a
    file is digested where the loader reads it. Name and bytes both enter the hash.
    """
    from sim import weather_world

    h = hashlib.sha256()
    for path in (weather_world.CELLS_PATH, weather_world.SERIES_PATH,
                 weather_world.REGIMES_PATH):
        try:
            data = Path(path).read_bytes()
        except OSError:
            # FAIL CLOSED: an unread store is "not known", and the cross-arm control reads a
            # `None` as cannot-tell rather than as agreement.
            return None
        h.update(Path(path).name.encode() + b"\0" + data)
    return h.hexdigest()


def book_at_run(weather_before: str | None = None) -> dict:
    """The segments being served AT THE MOMENT AN ARM RAN, snapshotted by the caller.

    Reading this once, at the end, when the artefact is assembled is not the same measurement
    and it was the half of
    `WORKER_FINDING_THE_AB_ARTEFACT_CANNOT_NAME_THE_BOOK_IT_RAN_ON_2026-08-26` that stayed
    open. `served_segments()` resolves from the curriculum file (or the env override) on EVERY
    call, and an arm here is a full phase-4c pass -- minutes, not milliseconds. A curriculum
    edit or an override change between the control arm and the value arm therefore puts two
    arms on two books, and an artefact that asks the resolver once afterwards reports the
    SECOND book for both of them. Worse, it makes the cross-arm control below unable to fail:
    comparing one function's value against itself is a tautology whose FAIL branch does not
    exist. Snapshotting per arm is what gives that control a reachable failure.

    The override is recorded SEPARATELY from the resolved list because an env-overridden run
    and a curriculum run are different claims even when they resolve to the same segments --
    one is a measurement someone asked for, the other is what the company actually serves.
    """
    from simulation.live_population import served_segments

    override = os.environ.get("SE_SERVED_SEGMENTS", "").strip()
    return {
        "served_segments": list(served_segments()),
        "resolved_from": "SE_SERVED_SEGMENTS" if override else "curriculum",
        # The raw string, not a re-parse of it: a second parser here would be a second answer
        # to the same question and the two would drift.
        "override_env": override or None,
        # THE WEATHER WORLD, BRACKETING THE ARM. The caller digests the store just before the arm
        # and this call digests it just after, because the arm reads it once, somewhere between.
        # Equal brackets mean the arm read those bytes; unequal ones mean it cannot be said which
        # it read, and `same_book_across_arms` refuses either way. See `weather_store_digest`.
        "weather_store_before_arm": weather_before,
        "weather_store_after_arm": weather_store_digest(),
        # THE BUDGET THAT SIZED THE ACQUIRED HALF OF THE BOOK, as the campaign that built it
        # used it. Raising `SETTLEMENT_CUSTOMER_YEAR_BUDGET` from 1,050 to 1,750 (358d59a42) took
        # the window's PROS-* accounts from 52 to 197 and nothing in the artefact said so. It
        # took a bisect to find (SEAT_FINDING_W2_20_..._2026-10-07, section (ii)).
        **_campaign_budget_at_run(),
    }


def _campaign_budget_at_run() -> dict:
    """The settlement budget and sample rate of the campaign resolved in THIS process, or a
    named `None`. Read from `LAST_CAMPAIGN` (what the campaign used), never from the module
    constant: a caller can pass its own budget, and the constant would then name a book nobody
    built. A memo hit in `live_population._campaign` does not refresh `LAST_CAMPAIGN`, so this is
    the LAST campaign resolved in the process. In an arms run that is the arms' own campaign."""
    from simulation.live_population import LAST_CAMPAIGN

    if "customer_year_budget" not in LAST_CAMPAIGN:
        return {"settlement_customer_year_budget": None, "settlement_sample_rate": None,
                "settlement_budget_unavailable_because": (
                    "no growth campaign was resolved in this process before the arm ended, "
                    "so which budget sized the acquired accounts is not known")}
    return {"settlement_customer_year_budget": LAST_CAMPAIGN["customer_year_budget"],
            "settlement_sample_rate": LAST_CAMPAIGN.get("settlement_sample_rate"),
            "settlement_budget_unavailable_because": None}


def same_book_across_arms(books: dict) -> dict:
    """Did every arm that ran serve the SAME segments? The population axis of `arm_identity`.

    `arm_identity` guards the POLICY fields, so that a delta between two arms carries exactly
    one changed variable. It has never guarded the population, and the population is a free
    variable of exactly the same kind: two arms on two books produce a clean delta that means
    nothing. The finding this closes recorded three readings from this tool on one day whose
    books differed and whose artefacts could not say so.

    Compared on the RESOLVED segments, not on the whole snapshot: an arm run under an env
    override and an arm run from a curriculum that resolves to the same list served the same
    book, and `resolved_from_by_arm` is published beside the verdict so a reader sees the
    difference the verdict deliberately ignores.

    NOT compared on account counts. Different prices cause different churn, so the arms'
    realised books diverge when the arm is working -- a control keyed to that would go red
    precisely when the experiment succeeded, which is the "keyed to today's answer" shape.

    `same_book` is TRI-STATE. `None` is "cannot tell", and it is the verdict whenever fewer
    than two arms recorded a book: one arm agrees with itself, and reporting that as `True`
    would be a pass branch reached by having nothing to compare.
    """
    lists = {arm: (b or {}).get("served_segments") for arm, b in books.items()}
    recorded = {arm: v for arm, v in lists.items() if isinstance(v, list)}
    missing = sorted(arm for arm in lists if arm not in recorded)
    distinct = sorted({tuple(v) for v in recorded.values()})
    if missing or len(recorded) < 2:
        verdict = None
    else:
        verdict = len(distinct) == 1
    # THE WEATHER AXIS, compared over BOTH brackets of every arm so a swap INSIDE one arm is
    # caught as well as one between arms. A proven difference is `False` even when another arm is
    # unrecorded -- two digests that disagree are a disagreement whatever else is missing -- and
    # otherwise the same tri-state as the book: `None` when any bracket or any second arm is
    # absent, because an unread store is not a matching one.
    weather = {arm: {"before": (b or {}).get("weather_store_before_arm"),
                     "after": (b or {}).get("weather_store_after_arm")}
               for arm, b in books.items()}
    digests = [d for w in weather.values() for d in w.values()]
    distinct_weather = sorted({d for d in digests if isinstance(d, str)})
    if len(distinct_weather) > 1:
        same_weather = False
    elif len(weather) < 2 or not all(isinstance(d, str) for d in digests):
        same_weather = None
    else:
        same_weather = True
    return {
        "same_book": verdict,
        "same_weather_store": same_weather,
        "weather_store_by_arm": weather,
        "distinct_weather_stores": distinct_weather,
        "arms_compared": sorted(recorded),
        "arms_with_no_recorded_book": missing,
        "served_segments_by_arm": dict(lists),
        "resolved_from_by_arm": {
            arm: (b or {}).get("resolved_from") for arm, b in books.items()},
        "distinct_books": [list(t) for t in distinct],
        "why_this_is_here": (
            "`arm_identity` guards the policy fields; this guards the population. A delta "
            "between two arms that served different segments carries an uncontrolled "
            "variable of the same class -- "
            "WORKER_FINDING_THE_AB_ARTEFACT_CANNOT_NAME_THE_BOOK_IT_RAN_ON_2026-08-26."
        ),
    }


def book_identity(result: dict, at_run: dict | None = None) -> dict:
    """WHICH BOOK this ran on, in the artefact, so the next reader does not infer it from a date.

    `WORKER_FINDING_THE_AB_ARTEFACT_CANNOT_NAME_THE_BOOK_IT_RAN_ON_2026-08-26` is the finding
    this discharges, and it was raised against this file's own output. Two readings three days
    apart were each correct about a book the company no longer had, and in both cases the only
    way to tell was to compare a commit timestamp against a run timestamp by hand. Dual-fuel
    share is here because that is precisely the change that invalidated the previous reading:
    one household is one billing account, so a gas leg moves cost-to-serve, churn and lifetime
    value together.
    """
    records = (result.get("phase2b") or {}).get("all_records") or []
    accounts: dict[str, set] = collections.defaultdict(set)
    for record in records:
        customer_id = record.get("customer_id") if isinstance(record, Mapping) else None
        if not isinstance(customer_id, str):
            continue
        commodity = record.get("commodity") or "electricity"
        accounts[_billing_account_id(customer_id)].add(commodity)

    # THE POPULATION IS A FREE VARIABLE OF THE RUN, and until this landed the record of the run
    # did not capture it: the book is resolved from the curriculum file, so a run on the wrong
    # segments produced a clean, complete, entirely plausible artefact -- R15 FAIL-OPEN one
    # level up from R14's clock rule.
    #
    # It is the CALLER'S snapshot, taken when this arm ran (`book_at_run`), and never a fresh
    # resolve here. Resolving here would report the book at the moment the artefact was
    # assembled, which is a different measurement and is the same one for every arm -- see
    # `book_at_run` for why that difference is the whole control. FAIL CLOSED when the caller
    # recorded nothing: a `None` a reader can see beats the current answer silently standing in
    # for a book nobody observed.
    elec = sum(1 for c in accounts.values() if "electricity" in c)
    gas = sum(1 for c in accounts.values() if "gas" in c)
    dual = sum(1 for c in accounts.values() if {"electricity", "gas"} <= c)
    snapshot = at_run if isinstance(at_run, dict) else {}
    return {
        "served_segments": snapshot.get("served_segments"),
        "served_segments_resolved_from": snapshot.get("resolved_from"),
        "served_segments_override_env": snapshot.get("override_env"),
        # Which weather world this arm ran in, bracketed -- see `weather_store_digest`.
        "weather_store_before_arm": snapshot.get("weather_store_before_arm"),
        "weather_store_after_arm": snapshot.get("weather_store_after_arm"),
        # The budget that set how many acquired accounts settle -- see `book_at_run`. An input
        # to the book, but kept out of BOOK_DECLARED_FIELDS so artefacts written before it
        # existed still pair.
        "settlement_customer_year_budget": snapshot.get("settlement_customer_year_budget"),
        "settlement_sample_rate": snapshot.get("settlement_sample_rate"),
        "settlement_budget_unavailable_because": (
            snapshot.get("settlement_budget_unavailable_because") if snapshot else
            "the caller recorded no book at this arm's run"),
        "served_segments_unavailable_because": (
            None if snapshot else
            "the caller recorded no book at this arm's run, so which segments it served is "
            "not known -- stated rather than filled in from the current curriculum, which "
            "would report a book this arm may never have been run on"),
        "billing_accounts_settled_in_window": len(accounts),
        "with_an_electricity_leg": elec,
        "with_a_gas_leg": gas,
        "dual_fuel": dual,
        "dual_fuel_share_of_accounts": (dual / len(accounts)) if accounts else None,
        "accounts_at_end_of_window": (
            (result.get("enterprise_value") or {}).get("portfolio", {}).get("account_count")),
        # WHAT EACH OF THE TWO COUNTS ABOVE SELECTS (2026-08-29,
        # `docs/design/ACCOUNT_POPULATION_CENSUS_2026-08-29.md`). Naming the RUN was only half
        # the provenance this block was created for: a reader could tell which book a figure
        # described and still not what the number counted, and six different account populations
        # were live across this repository's artefacts at once.
        #
        # AND ONE OF THESE TWO LABELS WAS WRONG. `accounts_at_end_of_window` reads as "the book
        # at the end", which is what a reader would take it for and what its own key says. It is
        # not: it is `enterprise_value.portfolio.account_count`, the VALUED subset — accounts
        # with a renewal point, still on supply, AND with an observed margin. It is smaller than
        # the book at the end by however many accounts could not be valued. The key is left
        # alone because renaming it would void every artefact that already cites it; what it
        # counts is stated here instead.
        "what_each_count_selects": {
            "billing_accounts_settled_in_window": (
                "every billing account with at least one settlement record anywhere in the "
                "window, dual-fuel legs collapsed, ceased or not"
            ),
            "accounts_at_end_of_window": (
                "MISLEADING KEY: not the book at the end. The VALUED subset — accounts with a "
                "renewal point, still on supply at the window's edge, and with an observed "
                "margin. Smaller than the book by the accounts that could not be valued."
            ),
        },
        "why_this_is_here": (
            "So a reader can tell WHICH book a figure describes without diffing a commit "
            "date against a run timestamp -- the defect logged as WORKER_FINDING_THE_AB_"
            "ARTEFACT_CANNOT_NAME_THE_BOOK_IT_RAN_ON_2026-08-26, raised against this file. "
            "The filename is not the control: `value_cycle_ab_resi.json` in fact served "
            "resi AND SME, so the one piece of provenance a reader had was misleading."
        ),
    }


#: WHICH OF `book_identity`'S FIELDS ARE INPUTS TO A RUN AND WHICH ARE OUTCOMES OF IT. Split
#: named here because a noise floor re-runs the same book once per seed and the two halves then
#: behave in OPPOSITE ways: the declared half must be identical on every seed or the floor is not
#: a spread of one quantity, and the realised half must NOT be, because moving the elasticity
#: assignment moves who churns and therefore who settles. Requiring agreement on the realised
#: counts would refuse every real floor; permitting disagreement on the declared ones would admit
#: a floor drawn over a different book. Neither half can stand in for the other.
BOOK_DECLARED_FIELDS = (
    "served_segments",
    "served_segments_resolved_from",
    "served_segments_override_env",
)
BOOK_REALISED_FIELDS = (
    "billing_accounts_settled_in_window",
    "with_an_electricity_leg",
    "with_a_gas_leg",
    "dual_fuel",
    "accounts_at_end_of_window",
)


def _book_declared(book: dict | None) -> tuple | None:
    """The comparable form of the declared half, or `None` when the seed recorded no book."""
    if not isinstance(book, dict):
        return None
    if book.get("served_segments") is None:
        # `book_identity` already fails closed to a `None` here with its reason beside it, so an
        # absent segment list is "this seed's book was not observed" and never "no segments".
        return None
    return tuple(
        tuple(book[f]) if isinstance(book.get(f), list) else book.get(f)
        for f in BOOK_DECLARED_FIELDS)


def floor_book_identity(books: list[dict | None]) -> dict:
    """WHICH BOOK a noise floor was drawn over, reconciled across its seeds.

    `SEAT_FINDING_THE_NOISE_FLOOR_CARRIES_NO_BOOK_IDENTITY_SO_THE_PAIRING_RULE_IS_A_STAMP_PROXY_
    WRONG_IN_BOTH_DIRECTIONS_2026-09-09` is what this discharges, and the defect it names is not
    that the floor was hard to read: it is that the question *was this spread drawn over the book
    this figure is made of* had no answer in the artefact, so every consumer answered a DIFFERENT
    question -- is the floor newer -- and a stamp is wrong in both directions. It refused a pair
    proven to be the same world, and it admitted, measured, a floor from world `ffffffffffffffff`
    against the live run on one second of stamp order.

    THE WORLD DIGEST IS NOT THIS. The digest is the departure level; the book can change without
    it moving, which is the 2026-08-31 defect the ordering guard was extended for. This is the
    population, and the two are separate questions a consumer has to be able to ask separately.

    REFUSES A MIXED FLOOR, for the same reason `clock` does one block down: seeds drawn over
    different books, or in different weather worlds, are not repeated draws of one quantity, so no error bar can be taken from
    them. FAILS CLOSED to `None` with a named reason when ANY seed recorded no book -- a partial
    record must not pair, and a `None` a consumer can see is what stops it.
    """
    declared = [_book_declared(b) for b in books]
    distinct = {d for d in declared if d is not None}
    if len(distinct) > 1:
        raise AssertionError(
            "the seeds were drawn over {} different books ({}), so their spread is not the "
            "spread of one quantity and no error bar can be taken from it".format(
                len(distinct),
                sorted(str(list(d)) for d in distinct)))
    # THE WEATHER WORLD, ACROSS SEEDS. Each seed's run already refuses arms on two stores
    # (`same_book_across_arms`), but that guards one run; two seeds of one floor are two runs,
    # hours apart, in a tree that can be landed into between them -- the 2026-09-29 swap one level
    # up (`SEAT_FINDING_A_MULTI_ARM_RUN_REREADS_THE_WEATHER_STORE_FROM_A_TREE_THAT_MOVES_UNDER_IT_
    # 2026-09-29`). Every bracket of every seed enters, so a swap inside the arm read is caught
    # too. Kept OUT of `declared`: that is the pairing key consumers already compare, and a seed
    # written before the brackets existed must read as cannot-tell there, not as a new book.
    brackets = [b.get(k) if isinstance(b, dict) else None
                for b in books
                for k in ("weather_store_before_arm", "weather_store_after_arm")]
    weather = {d for d in brackets if isinstance(d, str)}
    if len(weather) > 1:
        raise AssertionError(
            "the seeds ran on {} different weather stores ({}), so their spread is not the "
            "spread of one quantity and no error bar can be taken from it".format(
                len(weather), sorted(weather)))
    unread = sum(1 for d in brackets if not isinstance(d, str))
    agreed_weather = next(iter(weather)) if weather and not unread else None
    silent = sum(1 for d in declared if d is None)
    block: dict = {
        "weather_store": agreed_weather,
        "weather_store_unavailable_because": (
            None if agreed_weather is not None else
            "{} of {} weather-store brackets across {} seeds were not recorded, so which weather "
            "world this floor was drawn in is not established for the floor as a whole".format(
                unread, len(brackets), len(books))),
        "declared": (
            dict(zip(BOOK_DECLARED_FIELDS, distinct.pop()))
            if distinct and not silent else None),
        "seeds_reconciled": len(declared),
        "seeds_that_recorded_no_book": silent,
        "unavailable_because": (
            None if declared and not silent else
            "{} of {} seeds recorded no book, so which population this floor was drawn over is "
            "not established for the floor as a whole -- stated rather than taken from the seeds "
            "that did record one, which would pair this spread on a book some of it never ran "
            "over".format(silent, len(declared))),
        # THE OUTCOME HALF, AS A RANGE AND NEVER AS AN IDENTITY. Published because a reader
        # checking whether the seed did anything at all needs it, and because a floor whose book
        # size does NOT move across seeds is the fail-silent shape this tool already refuses one
        # cut up. It is not a pairing key and the sentence below says so on the artefact.
        "realised_across_seeds": {
            f: {
                "min": min(vals), "max": max(vals), "n": len(vals),
            }
            for f in BOOK_REALISED_FIELDS
            for vals in [[b[f] for b in books
                          if isinstance(b, dict) and isinstance(b.get(f), (int, float))]]
            if vals
        },
        "how_a_consumer_should_pair_this": (
            "Pair on `declared` and never on `realised_across_seeds`. The declared half is the "
            "book the run was given; the realised half is what the seed's own churn did to it, "
            "so two floors of the SAME book differ there by construction. A consumer that "
            "compared the counts would refuse every honest re-run."),
    }
    return block


#: R14 -- the two bases an account's realised margin can be stated on, named where they
#: are used rather than left for a reader to infer from a key.
SETTLED_BASIS = ("net_margin_gbp summed from the world's own settled records "
                 "(phase2b.all_records) -- after wholesale, levies, network, capital and "
                 "bad debt, BEFORE cost-to-serve")
REPORTED_BASIS = ("net_margin_after_cost_to_serve_gbp from the reporting layer's "
                  "per_customer_lifetime -- after cost-to-serve as well")


def _lifetime_by_billing_account(result: dict) -> tuple[dict, str]:
    """Realised whole-life margin per BILLING ACCOUNT, with the basis it is stated on.

    THREE LOOKUPS BEFORE THIS ONE WORKED, and each wrong turn was caught by a control
    declaring a blank rather than a zero (2026-08-26). `per_customer_lifetime` is not in
    the run at all: `saas/reporting/annual_report.py` BUILDS it, so it exists in the
    published artefact and never in the in-memory result an A/B holds. It is also keyed
    by CUSTOMER (`C1`, `C1g`) where `churned_billing_accounts` is keyed by BILLING
    ACCOUNT (`C1`, `C1_2`).

    So the primary source is the one the reporting layer itself aggregates from -- the
    world's settled records -- which is strictly better for a harness: it is what
    actually happened, not a renderer's derivation of it, and it is available without
    invoking the reporting layer inside an experiment. `per_customer_lifetime` is still
    preferred WHEN PRESENT, because an artefact-driven caller has the richer
    after-cost-to-serve basis, and the basis is returned rather than assumed.

    Dual-fuel legs are folded with the same helper `saas.clv_model.build_clv` uses, so
    the two cannot drift into different ideas of one account. A billing account with no
    records behind it (`C1_2`, a secondary account the household register does not carry)
    stays `None` -- genuinely unvalued, and saying so is what surfaced all three lookup
    faults instead of writing four real customers off as worthless.
    """
    merged: dict[str, dict] = {}

    reported = result.get("per_customer_lifetime")
    if not isinstance(reported, dict) or not reported:
        reported = (result.get("phase2b") or {}).get("per_customer_lifetime")
    if isinstance(reported, dict) and reported:
        for customer_id, entry in reported.items():
            if not isinstance(entry, dict):
                continue
            account_id = _billing_account_id(customer_id)
            figure = entry.get("net_margin_after_cost_to_serve_gbp")
            row = merged.setdefault(
                account_id, {"segment": entry.get("segment"), "total": None})
            if isinstance(figure, (int, float)) and not isinstance(figure, bool):
                row["total"] = (row["total"] or 0.0) + float(figure)
            if row["segment"] is None:
                row["segment"] = entry.get("segment")
        return merged, REPORTED_BASIS

    records = (result.get("phase2b") or {}).get("all_records")
    if not isinstance(records, (list, RecordTable)):
        return {}, SETTLED_BASIS
    for record in records:
        if not isinstance(record, Mapping):
            continue
        customer_id = record.get("customer_id")
        if not isinstance(customer_id, str):
            continue
        account_id = _billing_account_id(customer_id)
        figure = record.get("net_margin_gbp")
        row = merged.setdefault(
            account_id, {"segment": record.get("segment"), "total": None})
        if isinstance(figure, (int, float)) and not isinstance(figure, bool):
            row["total"] = (row["total"] or 0.0) + float(figure)
        if row["segment"] is None:
            row["segment"] = record.get("segment")
    return merged, SETTLED_BASIS


def churn_roster_diff(control: dict, value: dict) -> dict:
    """WHICH accounts the two arms lost differently, named, with what each was worth.

    THE AGGREGATE WAS NOT ENOUGH, and the 12:35Z run is why. It reported the arm giving
    up GBP 123,006 of gross margin on THREE extra churns -- GBP 41,000 each, against a
    domestic book whose whole-life margin averages ~GBP 420. Three domestic customers
    cannot cost that, so either the delta is carried by a handful of large accounts or
    the churn count is not the mechanism at all; and with aggregates alone the artefact
    could not tell those apart. A delta driven by three accounts out of 263 must name
    them, because "the value arm loses" is a portfolio claim and three accounts are not
    a portfolio.

    Both sides come from `churned_billing_accounts` -- the WORLD's own roster, written
    when a churn event actually fires -- and the value is
    `per_customer_lifetime[...]['net_margin_after_cost_to_serve_gbp']`, the same
    realised, settled figure `tools/couple_clv.py` grades against. Neither is anything
    the company believed.

    `only_in_value` is the interesting side: accounts the value arm drove away that the
    control kept. `only_in_control` is published beside it because an arm that loses
    three and SAVES two is a different animal from one that loses three, and the net
    count alone hides the difference.
    """
    def roster(result: dict) -> set:
        churned = result["phase2b"].get("churned_billing_accounts")
        if not isinstance(churned, list):
            # R15 FAIL-OPEN: an absent roster is not an empty one. Reporting "no
            # accounts differ" from a missing field would be the most reassuring
            # wrong answer this artefact could carry.
            return None
        return {a for a in churned if isinstance(a, str)}

    control_churned, value_churned = roster(control), roster(value)
    if control_churned is None or value_churned is None:
        return {"available": False,
                "reason": "a run published no churned_billing_accounts roster"}

    lifetimes, basis = _lifetime_by_billing_account(value)
    control_lifetimes, control_basis = _lifetime_by_billing_account(control)

    def describe(account_id: str, source: dict) -> dict:
        entry = source.get(account_id) or {}
        return {
            "account": account_id,
            "segment": entry.get("segment"),
            "realised_lifetime_margin_gbp": entry.get("total"),
        }

    only_value = sorted(value_churned - control_churned)
    only_control = sorted(control_churned - value_churned)
    lost = [describe(a, lifetimes) for a in only_value]
    saved = [describe(a, control_lifetimes) for a in only_control]

    def figures_of(rows):
        return [r["realised_lifetime_margin_gbp"] for r in rows
                if r["realised_lifetime_margin_gbp"] is not None]

    # A ZERO HERE MUST MEAN "NOTHING DIFFERED", AND NOTHING ELSE. The per-account rows
    # above already declare a blank correctly; it is the aggregation that used to
    # collapse those blanks to 0.0, and the 13:58Z run did exactly that -- five named
    # accounts, every figure null, every total 0.0. That run was superseded by 14:25Z
    # before it was ever committed, so the ONLY surviving evidence of the defect is this
    # control: the artefact in origin has never shown it, which is precisely why the
    # fault could outlive the run that revealed it. That is the fourth R15 shape: the
    # verdict was a CONSTANT no run could move. It is also the most reassuring wrong
    # answer available, because `reading` below tells the reader to divide
    # `largest_single_difference_gbp` into the headline delta, and a fabricated 0.0
    # divides to "no concentration" -- i.e. "the loss is a portfolio property", the one
    # conclusion this artefact was built to be able to REFUSE.
    def total(rows):
        if not rows:
            return 0.0          # honest: the sum over an empty set of differences
        figures = figures_of(rows)
        return sum(figures) if figures else None

    def largest_single(rows):
        if not rows:
            return 0.0
        figures = figures_of(rows)
        return max(abs(f) for f in figures) if figures else None

    # Published because a PARTIAL blank makes the totals a FLOOR, not a measurement, and
    # a floor that does not say so is read as a measurement.
    def coverage(rows):
        return {"accounts": len(rows), "valued": len(figures_of(rows))}

    return {
        "available": True,
        "churned_under_both": len(control_churned & value_churned),
        "margin_basis": basis,
        "only_in_value_arm": lost,
        "only_in_control_arm": saved,
        "only_in_value_arm_realised_gbp": total(lost),
        "only_in_control_arm_realised_gbp": total(saved),
        "largest_single_difference_gbp": largest_single(lost + saved),
        "realised_coverage": {
            "only_in_value_arm": coverage(lost),
            "only_in_control_arm": coverage(saved),
        },
        "reading": (
            "If `largest_single_difference_gbp` is a large share of "
            "`realised_delta.gross_margin_gbp`, the headline is a statement about ONE "
            "decision and n=1 is not a thesis -- read it as a case study and say so. "
            "The realised figures are whole-life and come from the arm's own run, so "
            "an account present in both rosters is not compared here at all: only the "
            "accounts the two arms treated DIFFERENTLY appear. A total of null means "
            "accounts differed but NONE could be valued -- that is an unavailable "
            "measurement, and it must never be read as zero concentration; check "
            "`realised_coverage`, and where `valued` is short of `accounts` the totals "
            "are a FLOOR. Only an empty roster side legitimately totals 0.0. R12: "
            "diagnostic, never a target."
        ),
    }


def margin_movers(control: dict, value: dict, top: int = 15) -> dict:
    """WHERE the realised margin delta actually comes from, account by account.

    THE CHURN ROSTER WAS NOT ENOUGH EITHER, and this is the second thing the 12:35Z run
    forced. That run gave up GBP 123,006 of gross margin, and the roster named only four
    extra churns whose whole-life revenue under the control totals ~GBP 69,000 -- less
    than the delta, and an account that churns EARLY loses only the part of that it had
    not yet earned. So the delta is not the churns, and with churn counts alone the
    artefact could neither say that nor say what it is instead.

    `concentration` is the number this exists to publish: the share of the total absolute
    movement carried by the top few accounts. A delta spread thinly across 200 customers
    is a portfolio result and supports a portfolio claim. A delta carried by three is a
    case study wearing a portfolio's clothes, and the two must not read the same.

    Both sides are realised, settled, whole-life margin from each arm's OWN run. An
    account that churned under one arm still appears -- its margin simply stopped
    earlier, which is the point.
    """
    control_book, control_basis = _lifetime_by_billing_account(control)
    value_book, basis = _lifetime_by_billing_account(value)
    if not control_book and not value_book:
        return {"available": False, "reason": "neither arm published per_customer_lifetime"}

    rows = []
    for account_id in sorted(set(control_book) | set(value_book)):
        c = (control_book.get(account_id) or {}).get("total")
        v = (value_book.get(account_id) or {}).get("total")
        if c is None and v is None:
            continue
        rows.append({
            "account": account_id,
            "segment": (value_book.get(account_id) or control_book.get(account_id)
                        or {}).get("segment"),
            "control_gbp": c,
            "value_arm_gbp": v,
            "delta_gbp": (v or 0.0) - (c or 0.0),
        })

    ranked = sorted(rows, key=lambda r: -abs(r["delta_gbp"]))
    total_abs = sum(abs(r["delta_gbp"]) for r in rows)
    top_abs = sum(abs(r["delta_gbp"]) for r in ranked[:top])
    net = sum(r["delta_gbp"] for r in rows)

    return {
        "available": True,
        "accounts_compared": len(rows),
        "margin_basis": basis,
        "accounts_that_moved": sum(1 for r in rows if r["delta_gbp"]),
        "net_delta_gbp": net,
        "total_absolute_movement_gbp": total_abs,
        "top_n": top,
        "concentration_top_n_share_of_absolute_movement": (
            top_abs / total_abs if total_abs else None),
        "biggest_movers": ranked[:top],
        "reading": (
            "`concentration_top_n_share_of_absolute_movement` near 1.0 means a handful "
            "of accounts ARE the headline and it should be read as a case study, not a "
            "portfolio result. Spread thin, the portfolio claim stands. Note that "
            "`net_delta_gbp` is the NET-of-all-costs line and will not equal "
            "`realised_delta.gross_margin_gbp`, which is a different basis (R14) -- "
            "they are here to be compared in SHAPE, not summed. R12: diagnostic, never "
            "a target."
        ),
    }


def belief_vs_outcome(value: dict) -> dict:
    """Was the arm's advantage INFERENCE, or was it wrong in a profitable direction?

    THE QUESTION THE WHOLE THESIS TURNS ON, and the data for it has been sitting in the run
    since the arm was built. `renewal_rate_chain` logs `believed_p_retain` per priced
    renewal and says in its own comment why: *"Carried so the two can be compared
    afterwards, which is the only way to find out whether this company's beliefs are worth
    acting on."* Nothing ever compared them.

    It matters because of what the 15:20Z run showed. After the segment repair the arm wins
    by GBP 3.08M, and on the I&C branch it believes a large margin will PROBABLY LOSE the
    customer -- P(leave) 0.81 at GBP 46/MWh -- charges it anyway because expected value
    still maximises there, and then mostly does not lose them. Four of five I&C accounts
    stay. An arm that profits because the world is kinder than its model said has not
    demonstrated inference advantage; it has demonstrated a lucky miscalibration, and the
    two produce the same P&L and completely different conclusions.

    THREE THINGS, and they answer different halves of the question:

      * CALIBRATION -- believed retention against realised retention, overall and by
        bucket. A gap here says the belief is systematically wrong and names the direction.
      * DISCRIMINATION -- whether a higher `believed_p_retain` actually corresponds to a
        customer more likely to stay, measured as the rank statistic (AUC) over the priced
        population. This is the half that survives a calibration error: a model can be
        uniformly wrong about the LEVEL and still rank correctly, which is real information.
        0.5 is no information at all.
      * WHERE THE MONEY SAT relative to the belief error -- the realised margin of renewals
        the arm was WRONG about, against those it was right about. If the advantage
        concentrates on the wrong ones, it is luck.

    BOTH SIDES ARE INDEPENDENT (R15). The belief is the company's own logged number; the
    outcome is a COUNT of `event_type == "churned"` in the world's event log at the same
    renewal. Not two readings of one probability -- a forecast and a tally.
    """
    phase2b = value.get("phase2b") or {}
    log = phase2b.get("value_arm_log")
    events = phase2b.get("customer_events")
    if not isinstance(log, list) or not log:
        return {"available": False, "reason": "the value arm priced nothing in this run"}
    if not isinstance(events, list) or not events:
        return {"available": False, "reason": "run publishes no customer_events to score against"}

    # (account, term_start) -> did they leave at THAT renewal. Keyed on the pair because an
    # account renews many times and only one of those decisions is the one being scored.
    outcome = {}
    for event in events:
        if not isinstance(event, dict):
            continue
        key = (event.get("customer_id"), event.get("event_date"))
        if event.get("event_type") == "churned":
            outcome[key] = False           # did NOT retain
        else:
            outcome.setdefault(key, True)  # retained

    scored, unmatched, unmatched_rows = [], 0, []
    for entry in log:
        if not isinstance(entry, dict) or entry.get("declined"):
            continue
        believed = entry.get("believed_p_retain")
        if not isinstance(believed, (int, float)) or isinstance(believed, bool):
            continue
        key = (entry.get("customer_id"), entry.get("term_start"))
        if key not in outcome:
            # NAMED AND SAMPLED, not dropped. An unmatched decision changes the
            # denominator, and a calibration figure whose denominator moved silently is
            # not a measurement -- but a bare COUNT is not much better, because the first
            # live run reported 30 of 58 unmatched and nothing in the artefact could say
            # why. `roll_lifecycle_event` returns None when `home_move_win_rates` has no
            # entry for that renewal month, and that roster's renewal schedule is derived
            # independently (`churn_model._renewal_periods`, acquisition_date + 365n,
            # truncated at the last settled period) from the term list the arm prices off.
            # So the artefact carries a sample and a per-year count, and the next reader
            # gets a hypothesis instead of a hole.
            unmatched += 1
            unmatched_rows.append({"account": key[0], "term_start": key[1]})
            continue
        scored.append({
            "account": entry.get("customer_id"),
            "term_start": entry.get("term_start"),
            "believed_p_retain": float(believed),
            "retained": bool(outcome[key]),
            "chosen_margin_gbp_per_mwh": entry.get("chosen_margin_gbp_per_mwh"),
        })

    if not scored:
        return {"available": False, "reason": "no priced renewal could be matched to an outcome",
                "unmatched_decisions": unmatched}

    believed_mean = sum(r["believed_p_retain"] for r in scored) / len(scored)
    realised_rate = sum(1 for r in scored if r["retained"]) / len(scored)

    # Rank statistic. Ties count a half, so a constant belief scores exactly 0.5 rather
    # than an accident of sort order.
    stayed = [r["believed_p_retain"] for r in scored if r["retained"]]
    left = [r["believed_p_retain"] for r in scored if not r["retained"]]
    if stayed and left:
        wins = sum((s > lo) + 0.5 * (s == lo) for s in stayed for lo in left)
        auc = wins / (len(stayed) * len(left))
    else:
        auc = None

    buckets = collections.defaultdict(lambda: {"n": 0, "retained": 0, "believed": 0.0})
    for row in scored:
        edge = min(int(row["believed_p_retain"] * 5), 4) / 5.0
        b = buckets[edge]
        b["n"] += 1
        b["retained"] += int(row["retained"])
        b["believed"] += row["believed_p_retain"]

    return {
        "available": True,
        "priced_and_scored": len(scored),
        "unmatched_decisions": unmatched,
        # COVERAGE, published beside the statistics rather than left to be divided out.
        # The first live run scored 28 of 58 decisions: the calibration and AUC below
        # therefore describe less than half the arm's answers, and a reader who missed
        # that would take them for the whole book. An unmatched decision is one the arm
        # priced and the world logged no lifecycle event for at that (account, term)
        # -- why that happens for half of them is NOT yet diagnosed, and saying so is
        # the point of this field.
        "scored_share_of_priced": (
            len(scored) / (len(scored) + unmatched) if (len(scored) + unmatched) else None),
        "unmatched_sample": unmatched_rows[:10],
        # THE OTHER HALF OF THE SAME QUESTION (2026-08-27). The unmatched sample has been here
        # since this field was written, and on its own it cannot answer WHY a decision missed:
        # a reader sees six accounts that never match and nothing to compare them against. The
        # matched sample makes the comparison possible in the artefact instead of requiring
        # another run -- which is what it cost to get this far, and the run is a decade sim.
        #
        # Measured on the residential book: the unmatched are the SAME SIX ACCOUNTS every year
        # (C2, C6, C8 in April; C3, C9 in July; C4 in October), and those six are exactly the
        # accounts acquired 2016-04-01 / -07-01 / -10-01 while the matched were acquired
        # 2016-01-01. Whether the arm's `term_start` or the world's `event_date` is the one
        # that drifts is what these two samples together are for -- see
        # docs/staging/done/WORKER_FINDING_THE_RENEWAL_SCHEDULE_WALKS_BACKWARDS_THROUGH_THE_CALENDAR_2026-08-27.md,
        # which measures a 365-day renewal step walking backwards through the calendar and
        # deliberately does NOT claim it is the cause.
        "matched_sample": [
            {"account": r["account"], "term_start": r["term_start"],
             "retained": r["retained"]}
            for r in scored[:10]
        ],
        "unmatched_by_year": dict(sorted(collections.Counter(
            (r["term_start"] or "")[:4] for r in unmatched_rows).items())),
        "unmatched_meaning": (
            "the arm priced this renewal and the world logged no lifecycle event at that "
            "(account, term_start). `simulation/customer_events.roll_lifecycle_event` "
            "returns None when `home_move_win_rates` carries no entry for the renewal "
            "month, and that roster's schedule is derived independently of the term list "
            "the arm prices off -- so these are renewals at which the world rolled NO "
            "churn decision, not renewals whose outcome is unknown. They are excluded "
            "rather than counted as retained: scoring a belief about retention against a "
            "renewal where leaving was impossible would flatter the arm."),
        # WHICH RENEWALS THE RANK STATISTIC IS COMPUTED OVER -- ALL of them, not a sample.
        # `matched_sample` above is `scored[:10]`, which is enough to diagnose the matching and
        # NOT enough to name the departures. On 2026-08-30 the AUC below was attributed to its
        # population -- half the departures on the 2026-08-29 run were accounts the arm's own
        # price rise drove out -- and the artefact could not name them, so the page had to state
        # the accounts and not the decisions. An AUC on single-digit departures whose departures
        # are not listed is a number a reader cannot check. Whole rows, because the believed value
        # and the outcome together are what any re-derivation needs; this is 20-58 rows on every
        # run this arm has produced.
        "scored_decisions": [
            {"account": r["account"], "term_start": r["term_start"],
             "believed_p_retain": r["believed_p_retain"], "retained": r["retained"],
             "chosen_margin_gbp_per_mwh": r["chosen_margin_gbp_per_mwh"]}
            for r in scored
        ],
        "mean_believed_p_retain": believed_mean,
        "realised_retention_rate": realised_rate,
        "calibration_error": believed_mean - realised_rate,
        "discrimination_auc": auc,
        "auc_population": {"retained": len(stayed), "left": len(left)},
        "by_believed_bucket": [
            {
                "believed_from": edge,
                "believed_to": round(edge + 0.2, 1),
                "n": b["n"],
                "mean_believed_p_retain": b["believed"] / b["n"],
                "realised_retention_rate": b["retained"] / b["n"],
            }
            for edge, b in sorted(buckets.items())
        ],
        "reading": (
            "`discrimination_auc` at 0.5 means the belief carries NO information about who "
            "stays, and any advantage the arm shows is then a property of its calibration "
            "error rather than of inference -- which is the thesis failing while the P&L "
            "improves. Above 0.5 with a large `calibration_error` means the arm ranks "
            "customers correctly and misjudges the level, which is a different and more "
            "repairable finding. `auc_population` is published because this statistic is "
            "noise when one side is small. READ `scored_share_of_priced` FIRST: these "
            "statistics describe only the decisions that could be matched to an outcome, "
            "and on the first live run that was 28 of 58. R12: diagnostic, never a target."
        ),
    }


def belief_against_control_outcomes(value: dict, control: dict) -> dict:
    """The value arm's belief, graded against an outcome its own price did not cause.

    THE ONE FIELD THE INDEPENDENCE GAP NEEDED, and it costs no extra pass. `belief_vs_outcome`
    scores `believed_p_retain` against whether the household left UNDER THE VALUE ARM -- and on
    the 2026-09-09 run four of the forty departures (C5_2, PROS-2019-0024, PROS-2021-0324,
    SYN-2016-034) left under the value arm and not under the control, so part of the graded
    outcome is manufactured by the arm's own price rise. The page had to publish that as a
    caveat because there was no (account, term, retained) list on the control side to put the
    belief beside. There is one now: the control arm rolls churn for the same households in the
    same world at a flat level the per-household belief did not set, and both arms already run
    in one pass -- so this is a field the run did not write, never a run nobody had done.

    WHAT IS INDEPENDENT HERE AND WHAT IS NOT, on the face of the block rather than in a note:

      * THE OUTCOME IS. It is read from the CONTROL run's own `customer_events`. No value-arm
        price entered the roll that produced it.
      * THE BELIEF IS STILL THE VALUE ARM'S, per (account, term_start), recorded at the moment
        it was formed. Grading the control's own belief would answer a different question --
        the control forms none.
      * THE POPULATION IS NOT FULLY INDEPENDENT, and saying so is the point. Membership is the
        set of renewals the VALUE arm priced, which is fixed before any outcome is read (so it
        is not the post-treatment subset the page already refused) -- but a household the value
        arm drove out early reaches fewer later terms, so the tail of that set is still
        conditioned on value-arm survival. `population_terms_absent_from_the_control_world`
        counts exactly that residue instead of letting it pass as clean.

    A row is scored only where the control world logged a lifecycle event at that
    (account, term_start). Where it did not, the row is COUNTED and SAMPLED, never dropped
    silently and never counted as retained -- the same treatment, for the same reason, as
    `belief_vs_outcome.unmatched_decisions`.
    """
    value_log = (value.get("phase2b") or {}).get("value_arm_log")
    control_events = (control.get("phase2b") or {}).get("customer_events")
    if not isinstance(value_log, list) or not value_log:
        return {"available": False,
                "why_not": "the value arm priced nothing in this run, so there is no belief to "
                           "grade against any outcome"}
    if not isinstance(control_events, list) or not control_events:
        return {"available": False,
                "why_not": "the CONTROL arm published no `customer_events`, so this run cannot "
                           "read an outcome the value arm's price did not cause. The gap this "
                           "block exists to close is still open and this is not a zero"}

    # Keyed exactly as `belief_vs_outcome` keys its outcome and `_churned_renewals` keys a
    # departure -- raw `customer_id` against `event_date`. A second idea of the key here would
    # make the two gradings incomparable with nothing saying so, which is the whole point of
    # publishing them side by side.
    control_outcome: dict = {}
    for event in control_events:
        if not isinstance(event, dict):
            continue
        key = (event.get("customer_id"), event.get("event_date"))
        if event.get("event_type") == "churned":
            control_outcome[key] = False
        else:
            control_outcome[key] = control_outcome.get(key, True)

    scored, absent_rows = [], []
    for entry in value_log:
        if not isinstance(entry, dict) or entry.get("declined"):
            continue
        believed = entry.get("believed_p_retain")
        if not isinstance(believed, (int, float)) or isinstance(believed, bool):
            continue
        key = (entry.get("customer_id"), entry.get("term_start"))
        if key not in control_outcome:
            absent_rows.append({"account": key[0], "term_start": key[1]})
            continue
        scored.append({
            "account": key[0],
            "term_start": key[1],
            "believed_p_retain": float(believed),
            "retained_under_the_control_arm": bool(control_outcome[key]),
        })

    if not scored:
        return {"available": False,
                "why_not": "no renewal the value arm priced could be matched to a control-arm "
                           "outcome",
                "population_terms_absent_from_the_control_world": len(absent_rows),
                "absent_sample": absent_rows[:10]}

    stayed = [r["believed_p_retain"] for r in scored if r["retained_under_the_control_arm"]]
    left = [r["believed_p_retain"] for r in scored if not r["retained_under_the_control_arm"]]
    if stayed and left:
        wins = sum((s > lo) + 0.5 * (s == lo) for s in stayed for lo in left)
        auc = wins / (len(stayed) * len(left))
    else:
        auc = None

    believed_mean = sum(r["believed_p_retain"] for r in scored) / len(scored)
    realised = len(stayed) / len(scored)

    return {
        "available": True,
        "what_this_is": (
            "the value arm's `believed_p_retain` per (account, term_start), scored against "
            "whether that household stayed UNDER THE CONTROL ARM -- an outcome rolled at a flat "
            "level the belief did not set."),
        "population_basis": (
            "the renewals the VALUE arm priced. Fixed before any outcome is read, so it is not "
            "the post-treatment 'the arms agreed' subset; still conditioned on value-arm "
            "survival in its tail, which `population_terms_absent_from_the_control_world` "
            "counts."),
        "scored_decisions": scored,
        "priced_and_scored": len(scored),
        "population_terms_absent_from_the_control_world": len(absent_rows),
        "absent_sample": absent_rows[:10],
        "absent_meaning": (
            "the value arm priced this renewal and the CONTROL world logged no lifecycle event "
            "at that (account, term_start). Excluded rather than counted as retained: a "
            "household whose control-arm timeline never reached this term has no outcome here, "
            "and scoring one would flatter whichever way the belief happened to lean."),
        "scored_share_of_priced": (
            len(scored) / (len(scored) + len(absent_rows))
            if (len(scored) + len(absent_rows)) else None),
        "discrimination_auc": auc,
        "auc_population": {"retained": len(stayed), "left": len(left)},
        "mean_believed_p_retain": believed_mean,
        "realised_retention_rate": realised,
        "calibration_error": believed_mean - realised,
        "reading": (
            "READ THIS BESIDE `belief_vs_outcome.discrimination_auc`, never instead of it. That "
            "one grades the belief against an outcome the belief's own price helped cause; this "
            "one grades the same belief against an outcome it did not. A figure here at 0.5 says "
            "the belief carries no information about who leaves once the arm's own price rise is "
            "taken out of the outcome -- which is the thesis failing however the P&L reads. A "
            "figure here ABOVE the value-arm one says the value-arm grading was being dragged "
            "down by departures the arm itself manufactured. `auc_population` is published "
            "because this statistic is noise when one side is small. R12: diagnostic, never a "
            "target."),
    }


# ---------------------------------------------------------------------------
# A48 -- DOES THE METHOD HAVE SKILL? (the mission's own noun, instrumented)
# ---------------------------------------------------------------------------
#
# Director, 2026-08-28: "the enterprise value is the automated method for finding those
# customers, not the book itself." `saas/enterprise_value.py` computes the discounted net
# margin of the BOOK -- correctly, and that is the superseded definition. Nothing in the
# repository measured the METHOD. Frame: `docs/design/A48_MEASURING_THE_METHOD_FRAME.md`.
#
# WHY THIS IS NOT THE AUC ALREADY ABOVE. `belief_vs_outcome.discrimination_auc` asks whether
# the company's belief about CHURN ranks who leaves; it scored 0.4653, below a coin flip. The
# method question is different and can come out either way:
#
#   * rank churn badly and still create value, if the accounts it over-prices are ones where
#     the household keeps enough that the relationship survives anyway;
#   * rank churn WELL and create nothing, if the ranking is used purely to extract -- which is
#     the maximiser behaviour the director's sentence names, and would show as a HIGH churn AUC
#     beside a FLAT joint-value curve.
#
# The second case is the one worth being able to see and no instrument here could.

#: A priced term is 365 days from its start -- `simulation/churn_model._renewal_periods` steps
#: `acquisition_date + 365n`. Named rather than inlined because a settled row falling OUTSIDE
#: every priced term must be excluded, and the boundary is the whole reason it can be.
_TERM_DAYS = 365


def _priced_terms_by_account(log: list) -> dict[str, list[str]]:
    """Billing account -> the term starts the arm actually PRICED, ascending.

    Declines are excluded: a decline leaves the rate untouched, so there is no per-customer
    signal to rank anything by, and scoring one would put the flat rule's constant into a
    population whose whole subject is the arm's own variation.
    """
    terms: dict[str, set] = collections.defaultdict(set)
    for entry in log:
        if not isinstance(entry, dict) or entry.get("declined"):
            continue
        account, term = entry.get("customer_id"), entry.get("term_start")
        if isinstance(account, str) and isinstance(term, str):
            terms[account].add(term)
    return {account: sorted(t) for account, t in terms.items()}


def _term_period_of(terms_by_account: dict[str, list[str]]):
    """A `period_of` key for `build_household_value_share`, grouping by PRICED TERM.

    THE PROBLEM THIS SOLVES, named in the FRAME rather than discovered later. `A47`'s view
    aggregates by customer-YEAR. Decisions are per TERM -- 365 days from an arbitrary start --
    so a term straddles two calendar years for most accounts and a customer-year mixes the tail
    of one priced decision with the head of the next. Attributing a year's joint value to one
    decision would be wrong in a way that is invisible in the output.

    The arm's log is keyed by BILLING ACCOUNT and settled records by CUSTOMER (`C1`, `C1g` are
    two fuel legs of account `C1`), so the record is folded to its account with the same helper
    `saas.clv_model.build_clv` and `_lifetime_by_billing_account` use -- the two must not drift
    into different ideas of one account.

    A row outside every priced term returns None and is EXCLUDED AND COUNTED by the view. That
    is the point of the boundary: settled pounds from a term the arm never priced carry no
    signal, and folding them into the nearest one would put one decision's money against
    another decision's price.
    """
    def period_of(record):
        account = _billing_account_id(record["customer_id"])
        terms = terms_by_account.get(account)
        if not terms:
            return None
        settled = record["settlement_date"]
        index = bisect.bisect_right(terms, settled) - 1
        if index < 0:
            return None
        term = terms[index]
        if (date.fromisoformat(settled) - date.fromisoformat(term)).days >= _TERM_DAYS:
            return None
        return term
    return period_of


def _concordance(points: list[tuple[float, float]]) -> tuple[float | None, int, int]:
    """Does the SIGNAL rank the OUTCOME better than chance? Returns (c, pairs, outcome_ties).

    The rank statistic over all pairs: a pair is CONCORDANT when the higher signal goes with
    the higher outcome. Signal ties count a half, exactly as `discrimination_auc` above handles
    them, which is what makes a CONSTANT signal score exactly 0.5 rather than 1.0 or 0.0 by an
    accident of sort order -- and that is the null this whole figure is read against.

    Pairs tied on the OUTCOME are excluded and counted, never scored: with a continuous
    pounds outcome they should be rare, and if they are common that is a finding about the
    outcome being degenerate rather than a number to divide past.

    Zero comparable pairs returns None, NEVER 0.5. "No information" and "nothing to measure"
    are different statements, and a statistic that reported the null when it had no population
    would be the FAIL-OPEN killer wearing this control's name (R15).
    """
    concordant = signal_ties = comparable = outcome_ties = 0
    for i in range(len(points)):
        signal_i, outcome_i = points[i]
        for j in range(i + 1, len(points)):
            signal_j, outcome_j = points[j]
            if outcome_i == outcome_j:
                outcome_ties += 1
                continue
            comparable += 1
            if signal_i == signal_j:
                signal_ties += 1
            elif (signal_i > signal_j) == (outcome_i > outcome_j):
                concordant += 1
    if not comparable:
        return None, 0, outcome_ties
    return (concordant + 0.5 * signal_ties) / comparable, comparable, outcome_ties


#: Draws in the permutation null. 20,000 puts the Monte-Carlo error on the reported p-value at
#: well under a percentage point, and the whole null costs a fraction of a second at these sizes.
NULL_DRAWS = 20_000
#: FIXED, and published with the result. A seeded permutation is reproducible; an unseeded one
#: would make a published artefact differ from its own re-run for no reason a reader could tell
#: from a real change.
NULL_SEED = 20260828


def concordance_null_spread(points: list[tuple[float, float]], observed,
                            draws: int = NULL_DRAWS, seed: int = NULL_SEED) -> dict:
    """How wide is the null? The point null 0.5 says nothing about SAMPLING.

    WHY THIS EXISTS. The first live reading of `method_skill` was 0.6136 on 12 decisions, published
    beside a null of exactly 0.5 -- which invites "the method has skill" from a figure a RANDOM
    signal reaches about one run in six.

    A PERMUTATION, NOT A CLOSED FORM, AND THE REAL DATA IS WHY. The first version used Kendall's
    untied null variance, `Var(tau) = 2(2n + 5) / (9 n (n - 1))`, and REFUSED when either side
    carried ties because that formula overstates the spread when they do. Its first live
    application refused: the arm priced 25 renewals at 24 distinct margins, so a tied signal pair
    is the NORMAL case here, not the exception. A bound that refuses on the data it was built for
    is not a bound.

    Permuting the observed signal values against the fixed outcomes reproduces the tie structure
    exactly -- the same multiset of signals, so the same ties, in a random order -- and needs no
    formula for it. The untied closed form is kept as an independent CROSS-CHECK in the tests
    (`test_the_permuted_null_matches_the_closed_form_when_there_are_no_ties`), which is what
    stops the permutation being one unverified reading.

    Deterministic by construction: fixed seed, published with the result.
    """
    if observed is None or len(points) < 3:
        return {"available": False,
                "reason": "fewer than three ranked decisions -- there is no sampling distribution"}
    signals = [signal for signal, _ in points]
    outcomes = [outcome for _, outcome in points]
    if len({round(o, 12) for o in outcomes}) < 2:
        return {"available": False,
                "reason": ("every decision shares one outcome, so no permutation of the signal "
                           "can rank anything -- the null is undefined rather than wide")}

    rng = random.Random(seed)
    shuffled = list(signals)
    null = []
    for _ in range(draws):
        rng.shuffle(shuffled)
        value, _pairs, _ties = _concordance(list(zip(shuffled, outcomes)))
        if value is not None:
            null.append(value)
    if len(null) < draws // 2:
        return {"available": False,
                "reason": "more than half the permutations produced no comparable pair"}

    null.sort()
    mean = sum(null) / len(null)
    sd = math.sqrt(sum((x - mean) ** 2 for x in null) / len(null))
    lo = null[int(0.025 * len(null))]
    hi = null[min(len(null) - 1, int(0.975 * len(null)))]
    # Two-sided: how often does a random signal land AT LEAST as far from the null centre?
    reach = sum(1 for x in null if abs(x - mean) >= abs(observed - mean))
    p_two = reach / len(null)
    inside = lo <= observed <= hi
    return {
        "available": True,
        "null_mean": mean,
        "null_sd": sd,
        "null_95_interval": [lo, hi],
        "p_two_sided": p_two,
        "observed_inside_the_null_interval": inside,
        "draws": len(null),
        "seed": seed,
        "signal_ties_in_the_observed_data": sum(
            1 for i in range(len(signals)) for j in range(i + 1, len(signals))
            if signals[i] == signals[j]),
        "method": ("permutation of the observed signal values against the fixed outcomes, {:,} "
                   "draws at seed {} -- reproduces the tie structure exactly, where the untied "
                   "Kendall closed form would overstate the spread".format(len(null), seed)),
        # THE INSIDE BRANCH NAMED A CAUSE IT COULD NOT KNOW, until 2026-09-09. It read "that is a
        # statement about how few decisions there are, not about the method" -- an attribution the
        # interval cannot support and which this book refutes: the unconditioned cut lands OUTSIDE
        # its null on FEWER decisions and a WIDER interval than the survivor cut that says this.
        # An inside-the-null reading has at least three causes -- too few decisions, no effect,
        # and a sample selected so the effect cannot appear -- and one interval tells them apart
        # from each other not at all. `generate_value_arms_data._skill_sample_size_explanation`
        # decides between them where BOTH cuts are in hand; here, the honest word is "why not".
        "reading": (
            ("The observed value sits INSIDE the interval a random signal produces, so this run "
             "does not distinguish the method from chance in either direction. WHY it does not "
             "is a separate question this interval cannot answer: too few decisions, no effect "
             "to find, or a population selected so the effect cannot appear are all consistent "
             "with it, and telling them apart needs a second cut, not a second reading of this "
             "one.")
            if inside else
            ("The observed value sits OUTSIDE the interval a random signal produces at this "
             "sample size. Read it with the clustering bound above: the permutation assumes "
             "exchangeable decisions and these are clustered on a handful of accounts, so the "
             "true interval is wider than this one.")),
    }


#: WHAT A DROP-OUT REASON IS, as opposed to what it is called. The three classes are the whole
#: point of the funnel: only one of them can be widened by us, at this book, with no world change
#: and no ruling from the director, and a reader who cannot tell them apart cannot tell whether
#: `decisions_scored: 6` is a bound we chose or a bound the world imposed.
JOIN = "join"
COVERAGE = "coverage"
ELIGIBILITY = "eligibility"
SKILL_DROP_CLASSES = {
    JOIN: ("the arm's key and the settled book's key never met. Widenable by us, here, with no "
           "world change and no ruling -- and a non-zero count is a DEFECT, not a bound."),
    COVERAGE: ("the join succeeded and the outcome exists, but an input this repository is "
               "supposed to supply was missing for it. Widenable, but the work is outside this "
               "measurement -- it is a gap in what we have sourced, not in what the world did."),
    ELIGIBILITY: ("the concordance genuinely needs it. There is no settled outcome behind the "
                  "price, so scoring the decision would rank a coverage gap. Widening this is not "
                  "available by fixing our own code. WHETHER A LARGER SETTLED BOOK ADDS DECISIONS "
                  "HERE IS NOT A PROPERTY OF THIS CLASS and is not asserted: it turns on whether "
                  "these are the renewals where the household LEFT, which `method_skill."
                  "survivorship` measures per run and this description cannot know."),
}

#: WHY A PRICED DECISION NEVER REACHED THE CONCORDANCE, one key per `continue` in the scoring loop
#: below, each carrying its class and its meaning. Written as a table rather than as strings at the
#: branch because the whole point of the block is that a reader can check the funnel adds up:
#: `logged` = `scored` + one count per key here, and a key with no branch (or a branch with no key)
#: is a reconciliation failure the test can see.
SKILL_DROP_REASONS = {
    "declined": (ELIGIBILITY, (
        "the arm declined the renewal, so it emitted no per-customer price to rank anything by. "
        "A decline is a decision but not a SIGNAL, and it never entered the priced population.")),
    "signal_not_a_number": (JOIN, (
        "the log entry carried no numeric `chosen_margin_gbp_per_mwh` -- a malformed row. A "
        "non-zero count here is a defect in the writer, not a bound on the measurement.")),
    "account_has_no_settled_row_anywhere": (JOIN, (
        "the arm priced this billing account and the settled book carries no row for it under "
        "that key, in any term. Either the account id does not join or the household never "
        "billed -- both are the arm and the world failing to meet, not a household we declined "
        "to score.")),
    "the_priced_term_carried_no_settled_row": (ELIGIBILITY, (
        "the account DOES settle, but this priced term has no settled record inside its own 365 "
        "days. Nothing was billed under the price that was chosen, so there is no outcome to "
        "rank it against -- the boundary `_term_period_of` exists to impose.")),
    "no_published_counterfactual_rate_for_the_term": (COVERAGE, (
        "settled rows exist inside the term and not one of them found a published default-tariff "
        "rate for its own date and fuel. Without the counterfactual there is no denominator and "
        "no saving -- a gap in the sourced tariff series, not in the world's record.")),
    "a_settled_row_carried_no_net_margin": (ELIGIBILITY, (
        "at least one settled row in the term supplied no NET margin, so the account-term is "
        "blind. Summing the rows that DID resolve would publish a partial account wearing a "
        "whole one's name -- the `saas/cost_to_serve.py` defect of 2026-08-17, arriving here.")),
    "counterfactual_not_positive": (ELIGIBILITY, (
        "the counterfactual summed to zero or below, so the ratio has no denominator. Scoring it "
        "would divide by a coverage gap.")),
}


def _skill_drop_out(logged: int, scored: int, dropped: dict, survivorship=None) -> dict:
    """The funnel from every decision the arm logged down to the ones the concordance ranks.

    `survivorship` is the split `_survivorship` measured for the same run, and it is passed in
    rather than recomputed so the two blocks cannot come to differ about one subject. It reaches
    exactly one thing: the REMEDY clause of the reading (see `_widening_remedy`). Every count this
    funnel publishes is its own, and `None` -- the default, and what a caller that has no split to
    give must pass -- withholds the remedy instead of asserting one.

    WHY THIS EXISTS. This block published `decisions_scored: 6` beside `decision_shape.priced: 20`
    on one page, with a single lumped `decisions_the_outcome_could_not_reach: 14` between them and
    no statement of what the 14 were. Two counts of one subject with nothing between them is the
    shape that has published something misleading on this surface more than once -- and worse, it
    left the only lever currently available on the null interval (score more of the decisions we
    ALREADY have, rather than wait for a bigger book) unreadable. A reader could not tell a failed
    join, which we can widen this afternoon, from an eligibility rule, which no amount of work on
    our side moves.

    IT RECONCILES OR IT REFUSES. `logged` must equal `scored` plus the drop-out, exactly, and when
    it does not this returns the failure instead of a reading. A funnel that does not add up is
    worse than no funnel, because it reads as an account of the gap while being one.
    """
    counts = {reason: int(dropped.get(reason, 0)) for reason in SKILL_DROP_REASONS}
    total_dropped = sum(counts.values())
    reconciles = (scored + total_dropped) == logged
    # A DECLINE IS NOT A DROP-OUT FROM THE PRICED POPULATION -- it never entered it. It is carried
    # in the same table because the funnel has to start somewhere the log itself can be counted
    # from, and `logged` is the only count no branch can silently shrink.
    priced = logged - counts["declined"]
    by_class = {
        name: sum(n for reason, n in counts.items()
                  if reason != "declined" and SKILL_DROP_REASONS[reason][0] == name)
        for name in SKILL_DROP_CLASSES
    }
    return {
        "available": True,
        "decisions_the_arm_logged": logged,
        "priced_decisions": priced,
        "decisions_scored": scored,
        "decisions_dropped": total_dropped,
        "dropped_by_reason": counts,
        "what_each_reason_means": {
            reason: {"class": klass, "means": means}
            for reason, (klass, means) in SKILL_DROP_REASONS.items()
        },
        # THE QUESTION THE FUNNEL WAS BUILT TO ANSWER, answered by the counts rather than by a
        # sentence somebody typed beside them. Declines are excluded from every class: the
        # subject here is why the PRICED population shrank, and a decline was never in it.
        "dropped_by_class": by_class,
        "what_each_class_means": dict(SKILL_DROP_CLASSES),
        "reconciles": reconciles,
        "reconciliation": (
            "{scored} scored + {dropped} dropped = {sum} against {logged} logged".format(
                scored=scored, dropped=total_dropped, sum=scored + total_dropped, logged=logged)),
        "reading": (_skill_drop_out_reading(priced, scored, counts, by_class, survivorship)
                    if reconciles else
                    ("THE FUNNEL DOES NOT ADD UP ({}), so no reading is offered from it. That is "
                     "a defect in this drop-out accounting, not a finding about the book.".format(
                         "{} scored + {} dropped against {} logged".format(
                             scored, total_dropped, logged)))),
    }


def _skill_drop_out_reading(priced, scored, counts, by_class, survivorship=None) -> str:
    """The verdict, built FROM the counts. Never a sentence typed beside them.

    WHY `survivorship` IS AN ARGUMENT (2026-09-08, Lane 0). This reading used to close with "THE
    SAMPLE CANNOT BE WIDENED FROM THIS BOOK: {scored} is what the method has earned, and only a
    larger settled book adds to it." The first clause is measured. The second is a REMEDY, and
    nothing had established it -- `_survivorship` then measured that the class being described is
    the CHURN class, so a larger book adds decisions and drops the same share of them.

    A remedy is a different kind of claim from a count, and this function may only compose it from
    something a run measured. So the close is now the split's, in all three of its states, and
    when the split is unavailable this reading says the remedy is UNESTABLISHED rather than
    asserting either direction. "We cannot tell whether waiting helps" is the honest close; the
    old sentence was a promise wearing a measurement's clothes.
    """
    if scored == priced:
        return ("Every priced decision reached the concordance. There is no funnel to explain and "
                "no join to widen -- the sample IS the book the arm priced.")
    # THE LARGEST REASON THE PRICED POPULATION SHRANK, so declines are not eligible to be it: a
    # decline never entered the population this sentence explains the shrinkage of.
    biggest = max((r for r in counts if r != "declined"), key=lambda reason: counts[reason])
    head = ("{priced} priced decisions, {scored} scored. The largest single reason is "
            "`{biggest}` at {n} -- {means}").format(
                priced=priced, scored=scored, biggest=biggest, n=counts[biggest],
                means=SKILL_DROP_REASONS[biggest][1])
    if by_class[JOIN] == 0 and by_class[COVERAGE] == 0:
        return (head + " NOT ONE of the {dropped} dropped decisions is a failed join or a missing "
                "input of ours. Every one of them was dropped because the world settled no "
                "outcome the concordance could rank the price against, which is the eligibility "
                "the statistic needs rather than a plumbing gap. THE SAMPLE CANNOT BE WIDENED BY "
                "FIXING OUR OWN CODE: {scored} is what the method has earned here. {remedy}"
                .format(dropped=priced - scored, scored=scored,
                        remedy=_widening_remedy(survivorship)))
    return (head + " Of the {dropped} priced decisions that dropped out, {join} are a join that "
            "could be widened here with no world change, {cov} are an input this repository could "
            "supply, and {elig} are the eligibility the concordance genuinely needs.".format(
                dropped=priced - scored, join=by_class[JOIN], cov=by_class[COVERAGE],
                elig=by_class[ELIGIBILITY]))


def _widening_remedy(survivorship) -> str:
    """Does a LARGER SETTLED BOOK add to this sample? Composed from the split, or withheld.

    THE THREE STATES ARE DELIBERATELY DISTINCT, because two of them are absences and they are not
    the same absence. A run that MEASURED the split and found the drops are departures knows the
    remedy fails; a run that measured it and found a residue knows part of it works; a run with no
    event log knows NEITHER, and must say so rather than inheriting whichever sentence was here
    before. The old close asserted the remedy in all three.

    Keyed to the property and not to today's answer: every clause below is a function of counts
    the split publishes, so the day a run carries a recoverable residue this sentence changes
    without anybody editing it.
    """
    split = survivorship if isinstance(survivorship, dict) else {}
    if not split.get("available"):
        return ("WHETHER A LARGER SETTLED BOOK ADDS TO IT IS NOT ESTABLISHED BY THIS RUN: that "
                "turns on whether these are the renewals where the household LEFT, and this run "
                "could not tell -- see `method_skill.survivorship`.")
    dropped = split.get("decisions_dropped_for_no_settled_row") or 0
    unattributed = split.get("of_those_not_attributable_to_a_departure") or 0
    if split.get("the_concordance_is_conditioned_on_survival"):
        return ("A LARGER SETTLED BOOK DOES NOT ADD TO IT: all {dropped} of these are renewals "
                "the world recorded as DEPARTURES, so a bigger book adds decisions and drops the "
                "same share of them. This is a selection in the estimand, not a sample-size "
                "bound -- see `method_skill.survivorship`.").format(dropped=dropped)
    if unattributed:
        return ("A LARGER SETTLED BOOK ADDS AT MOST PART OF IT: {n} of these are NOT attributable "
                "to a departure, so that residue is what a longer run or a re-cut term boundary "
                "could recover; the rest leave with the household -- see "
                "`method_skill.survivorship`.").format(n=unattributed)
    return ("A LARGER SETTLED BOOK MAY ADD TO IT: the split found no departure behind these drops "
            "and no unattributed residue either -- see `method_skill.survivorship`.")


def _churned_renewals(events) -> set | None:
    """(account, term_start) the world recorded as a DEPARTURE, keyed as the arm keys a decision.

    `None`, never an empty set, when the run published no event log. "Nobody left" and "we were
    not told who left" are different answers, and the block below refuses on the second rather
    than reporting a clean survivorship split it did not earn.

    Keyed exactly as `belief_vs_outcome` keys its outcome -- raw `customer_id` against
    `event_date` -- because the whole value of the split is that the two blocks read the SAME
    world event from the same side, and a second idea of the key here would make them
    incomparable without anything saying so.
    """
    if not isinstance(events, list) or not events:
        return None
    return {(event.get("customer_id"), event.get("event_date")) for event in events
            if isinstance(event, dict) and event.get("event_type") == "churned"}


def _survivorship(dropped_rows: list, scored_rows: list, churned: set | None) -> dict:
    """Is the concordance computed over SURVIVORS only? Measured, never assumed.

    WHY THIS EXISTS, and it is not the question it was commissioned as. The Lane 0 item asked
    whether the decisions dropped as `the_priced_term_carried_no_settled_row` are an artefact of
    the 365-day `_term_period_of` boundary -- recoverable by re-cutting -- or unrecoverable in
    principle. Measured against the nine A/B artefacts on disk, the answer is neither of the two
    the question offered, and the third answer is the one that matters:

        THE DROP CLASS IS THE CHURN CLASS. In all nine runs, spanning 20 to 216 priced decisions
        and three states of this file, the count dropped for `the_priced_term_carried_no_settled_row`
        equalled the count of priced renewals the world recorded as CHURNED, exactly: 10, 10, 32,
        32, 40, 40, 40, 43, 40. Of 144 dropped decisions sampled across those runs, 144 were
        departures; of 82 scored decisions sampled, 82 were retentions. Not one counterexample
        either way.

    The mechanism is plain once seen: a household that leaves at the renewal never begins the
    term that was priced, so the term settles no day, so `folded` has no entry for it. Nothing
    was billed under the chosen price and no re-cut of the boundary and no longer run recovers a
    single one -- the rows do not exist to be re-attributed.

    THE TWO SIDES ARE INDEPENDENT, which is what makes this a finding rather than a restatement.
    The drop is a failure to join the SETTLED BOOK; `churned` is a tally of `event_type` in the
    world's own event log. Neither is computed from the other.

    SO THE CONCORDANCE CONDITIONS ON SURVIVAL, and that is a selection in the estimand, not a
    sample-size bound. It answers "GIVEN the household stayed, did the arm's price rank the joint
    value?" -- and it is structurally blind to the decisions where the price is what drove the
    household away. The bias runs in the direction that matters most: over-pricing shows up as a
    departure, and a departure deletes the decision from the sample instead of scoring it low. A
    larger settled book does not fix it, because the same share leaves at any book size.

    PUBLISHED AS A SPLIT THAT CAN FAIL, not as the sentence above. A drop this block cannot
    attribute to a departure is counted and named, and a SCORED decision the world recorded as a
    departure is counted too -- that count is 0 in every run on disk and a non-zero one refutes
    the survivorship reading loudly rather than leaving it to rot in prose (R15: key the control
    to the property, not to today's answer).
    """
    no_settled_row = [row for row in dropped_rows
                      if row["reason"] == "the_priced_term_carried_no_settled_row"]
    if churned is None:
        return {
            "available": False,
            "why_not": ("the run published no `customer_events`, so no departure could be joined "
                        "to a dropped decision. Reported as unknown rather than as a clean split, "
                        "because an empty event log and a book nobody left are different worlds."),
            "decisions_dropped_for_no_settled_row": len(no_settled_row),
        }
    departures = sum(1 for row in no_settled_row
                     if (row["account"], row["term_start"]) in churned)
    unattributed = len(no_settled_row) - departures
    scored_departures = sum(1 for row in scored_rows
                            if (row["account"], row["term_start"]) in churned)
    conditioned = bool(no_settled_row) and unattributed == 0 and scored_departures == 0
    return {
        "available": True,
        "decisions_dropped_for_no_settled_row": len(no_settled_row),
        "of_those_the_world_recorded_as_a_departure": departures,
        "of_those_not_attributable_to_a_departure": unattributed,
        # 0 in every artefact on disk. A non-zero value REFUTES the reading below, which is the
        # only reason it is published beside it.
        "scored_decisions_the_world_recorded_as_a_departure": scored_departures,
        "the_concordance_is_conditioned_on_survival": conditioned,
        "what_this_is": (
            "whether the decisions the concordance could not score are the decisions where the "
            "household LEFT. The drop is a failure to join the settled book; the departure is a "
            "tally of the world's own event log. Neither is computed from the other."),
        "reading": _survivorship_reading(
            len(no_settled_row), departures, unattributed, scored_departures, conditioned),
    }


def _survivorship_reading(dropped, departures, unattributed, scored_departures,
                          conditioned) -> str:
    """The verdict, built FROM the counts."""
    if not dropped:
        return ("No priced decision was dropped for want of a settled row, so the concordance "
                "is not conditioned on survival in this run.")
    if conditioned:
        return (
            "All {dropped} decisions the concordance could not score are renewals the world "
            "recorded as DEPARTURES, and not one scored decision is. So this concordance answers "
            "a narrower question than its name: GIVEN the household stayed, did the arm's price "
            "rank the joint value it produced? It is blind by construction to the decisions where "
            "the price is what drove the household away, and the bias runs the wrong way -- "
            "over-pricing leaves the sample rather than scoring low. A LARGER BOOK DOES NOT FIX "
            "THIS: the same share leaves at any book size. What is owed is an estimand that scores "
            "every priced decision over a fixed horizon from its term start, counting a departure "
            "as the small-or-zero joint value it actually produced, rather than dropping it."
        ).format(dropped=dropped)
    parts = ["{dropped} decisions were dropped for want of a settled row.".format(dropped=dropped)]
    if departures:
        parts.append("{n} of them are renewals the world recorded as departures.".format(
            n=departures))
    if unattributed:
        parts.append(
            "{n} are NOT attributable to a departure, so the term boundary or the run's length "
            "is doing work here that a departure does not explain -- that residue is the part "
            "worth re-cutting for, and it is the part every artefact on disk had none of.".format(
                n=unattributed))
    if scored_departures:
        parts.append(
            "{n} SCORED decisions are departures, which refutes the survivorship reading this "
            "block was built to publish: the concordance is no longer survivor-conditioned and "
            "the estimand question below has changed shape.".format(n=scored_departures))
    return " ".join(parts)


#: THE HORIZON THE SECOND ESTIMAND SCORES OVER, and it is the term boundary ITSELF rather than a
#: second number standing beside it. `_term_period_of` already attributes a settled row to the
#: priced term it fell inside, capped at `_TERM_DAYS`; a fixed-horizon estimand declaring its own
#: 180 or 366 would be summing a window the attribution never used, and the two would drift the
#: first time either was tuned. One constant, so they cannot.
_HORIZON_DAYS = _TERM_DAYS

#: WHY EACH PRICED DECISION LEFT THE FIXED-HORIZON POPULATION. Every one of these is an EXCLUSION
#: -- counted, named, and never scored as a zero it did not earn. The one thing that is NOT here
#: is the decision whose term settled nothing: that is the whole point of the estimand and it is
#: SCORED, at 0.0, because nothing billed under the chosen price is an outcome and a low one.
HORIZON_EXCLUSIONS = {
    "declined": ("the arm left the rate untouched, so there is no per-customer signal to rank "
                 "anything by. Excluded for the same reason the concordance excludes it."),
    "signal_not_a_number": "the log carried no usable `chosen_margin_gbp_per_mwh` for it.",
    "the_decision_carried_no_term_start": (
        "without a term start there is no horizon to open, so this decision cannot be placed on "
        "the clock at all."),
    "horizon_open_at_the_end_of_the_settled_book": (
        "THE RUN-LENGTH ARTEFACT, named as one. The 365 days from this decision's term start had "
        "not finished when the settled book ended, so the pounds it will produce are partly "
        "unobserved. CENSORED EXPLICITLY: scoring it would read a short window as a poor outcome, "
        "and dropping it silently would hide a bound that a longer run removes."),
    "account_has_no_settled_row_anywhere": (
        "the settled book carries no row for this account under ANY term, so we cannot see the "
        "account at all. An account we cannot see is not an account that produced nothing."),
    "no_published_counterfactual_rate_for_the_term": (
        "A NAMED COVERAGE GAP, and it stays one. The term settled rows but no published default "
        "tariff rate resolved for them, so there is no counterfactual to value the saving "
        "against. Scoring it zero would turn a gap in what WE sourced into an outcome the world "
        "produced -- which is the single substitution this estimand exists to refuse."),
    "a_settled_row_carried_no_net_margin": (
        "a leg of this account-term could supply no NET margin, and the view refuses to let the "
        "gross stand in for it. Also a gap of ours, also not an outcome."),
    "counterfactual_not_positive": (
        "the term's counterfactual is zero or negative, so leg 1's ratio is undefined for it. "
        "Excluded from EVERY leg rather than from one, because the three legs are only a bridge "
        "while their populations stay nested."),
}


def _observation_end(records: list) -> str | None:
    """The last day the settled book carries. The censoring boundary, READ and never assumed.

    Taken from the records themselves rather than from `report_end` (which is None on every
    unbounded run) or from today's date (which is not a fact about the world the run simulated).
    A horizon reaching past this day is not a poor outcome; it is a day we have not seen yet.
    """
    days = [record["settlement_date"] for record in records
            if isinstance(record, Mapping) and isinstance(record.get("settlement_date"), str)]
    return max(days) if days else None


def _horizon_is_open(term_start: str, observation_end: str | None) -> bool:
    """Does this decision's horizon run past the end of the settled book?

    Fails CLOSED: with no observation end there is no way to tell an unfinished horizon from a
    finished one, so every decision is censored rather than every decision scored. A run that
    published no settlement dates would otherwise score its whole book against a window it never
    observed.
    """
    if not observation_end:
        return True
    try:
        opened = date.fromisoformat(term_start)
    except ValueError:
        return True
    return (opened + timedelta(days=_HORIZON_DAYS)) > date.fromisoformat(observation_end)


def _fixed_horizon(log: list, folded: dict, accounts_in_the_settled_book: set,
                   observation_end: str | None, churned: set | None = None) -> dict:
    """THE SECOND ESTIMAND: does the arm's price rank the value EVERY priced decision produced?

    WHY THIS EXISTS BESIDE THE CONCORDANCE AND NOT INSTEAD OF IT. `method_skill.concordance`
    drops every priced decision whose term settled no day, and `_survivorship` measured that
    class to be exactly the renewals where the household LEFT -- 144 of 144 sampled drops across
    nine artefacts. So the published figure answers a narrower question than its name: GIVEN the
    household stayed, did the price rank the joint value? It is blind by construction to the
    decisions where the price is what drove the household away, and the bias runs in the
    direction the mission sentence exists to catch, because over-pricing shows up as a departure
    and a departure deletes the decision from the sample instead of scoring it low.

    This scores every priced decision over a FIXED HORIZON from its own term start, counting a
    departure as the small-or-zero joint value it really produced. A price that drove the
    household away then ranks BELOW one that did not, which is the comparison the whole
    instrument exists to make.

    Pre-registered before it was built or run:
    `docs/staging/records/SEAT_PREREGISTRATION_THE_FIXED_HORIZON_ESTIMAND_THAT_DOES_NOT_CONDITION_ON_SURVIVAL_2026-09-08.md`.

    THE DECLARED WEAKNESS, stated here rather than discovered by a reader. The outcome changes
    UNITS -- pounds, not the concordance's counterfactual-normalised ratio -- and pounds carry
    SCALE, so a large account can outrank a small one for being large. The concordance normalises
    precisely to stop that. This estimand cannot: a household that left has no counterfactual
    over the horizon because it has no metered volumes over the horizon, and imputing one from an
    earlier term is an inference the world does not hand us. It is not done.

    SO THREE THINGS CHANGE AT ONCE between the published figure and this one -- CENSORING, the
    UNIT and the POPULATION -- and a result that moves when more than one thing changed cannot be
    attributed. Hence the bridge, over NESTED populations, one variable per step:

        leg 0 `the_published_population_ratio`  every valued term,   ratio   -- the control
        leg 1 `settled_only_ratio_outcome`      less the censored,   ratio   -- CENSORING
        leg 2 `settled_only_pounds_outcome`     the SAME decisions,  pounds  -- THE UNIT
        leg 3 `every_priced_decision_pounds`    plus the zeroes,     pounds  -- THE POPULATION

    LEG 0 EXISTS BECAUSE THE FIRST VERSION OF THIS BLOCK DID NOT HAVE IT, and on its first live
    run the omission was material: 0.5337 published against 0.4209 here, of which the three legs
    then present accounted for less than three-quarters. The missing term was censoring, which
    restricts the population BEFORE the first leg and was invisible between them -- 47 of 214
    priced decisions on a book observed to 2025-06-07. A reader would have attributed the whole
    move to survivorship. That is the exact defect this bridge exists to prevent, arriving inside
    the mechanism built to prevent it.

    Leg 0 is a control and not a finding: it reconstructs the concordance's own population and
    outcome through a different code path, so it must agree with the published figure. A
    disagreement means THIS block's plumbing is wrong, not that anything was learned. It is also
    why the coverage gates below run BEFORE the horizon test -- the concordance applies them and
    has no horizon test, so a decision excluded for the wrong one would put two differences
    between leg 0 and the figure it is checking.

    THE NULL IS INDEPENDENT OF BOTH CHANGES, by construction and not by argument. A constant
    signal ties every pair and `_concordance` scores a signal tie as exactly a half regardless of
    the outcomes, so every leg's null must be exactly 0.5 whatever the population or the unit. It
    is published per leg because a leg whose null is not 0.5 is a broken estimator, and that is
    the only way a reader can tell a broken estimator from a method with skill.
    """
    rows: list[dict] = []
    excluded: dict[str, int] = collections.Counter()
    # EVERY PRICED DECISION'S FATE, ON ONE KEY AND FROM ONE PASS. This is what lets
    # `_leg_conditioning` below MEASURE which legs admit the departures instead of subtracting
    # one funnel's count from another's. `method_skill`'s drop count and this block's zero count
    # are two different funnels with two different gate orders, so their difference is not a
    # quantity -- and "the estimand excludes N departures" is precisely the sentence that must
    # not be arrived at that way.
    fates: list[dict] = []
    # A DECISION WITH NO TERM START CANNOT BE KEYED, so it cannot be joined to a departure either.
    # Counted rather than dropped: the conditioning split's reconciliation has to name the
    # decisions it could not place, or a book full of them would read as a book with no departures.
    unkeyable = 0
    priced = 0
    for entry in log:
        if not isinstance(entry, dict):
            continue
        if entry.get("declined"):
            excluded["declined"] += 1
            continue
        # PRICED IS THE DENOMINATOR, and it is counted HERE -- above every other exclusion and
        # below the decline. That ordering is the estimand's first required property: everything
        # after this point is an exclusion FROM a priced decision, so the reconciliation below
        # can only balance if nothing was quietly dropped before being counted.
        priced += 1
        signal = entry.get("chosen_margin_gbp_per_mwh")
        account, term = entry.get("customer_id"), entry.get("term_start")
        if not isinstance(signal, (int, float)) or isinstance(signal, bool):
            excluded["signal_not_a_number"] += 1
            if isinstance(term, str):
                fates.append({"account": account, "term_start": term,
                              "excluded_for": "signal_not_a_number"})
            else:
                unkeyable += 1
            continue
        if not isinstance(term, str):
            excluded["the_decision_carried_no_term_start"] += 1
            unkeyable += 1
            continue
        # CENSORING IS TESTED BEFORE THE OUTCOME, deliberately. A decision whose horizon is still
        # open has an outcome we can read -- it just is not the outcome the estimand names, and
        # reading it anyway is how a short window becomes a low score.
        #
        # CENSORING IS RESOLVED LAST, AFTER EVERY GATE BELOW, and the order is load-bearing. Leg 0
        # has to reproduce `method_skill.concordance` EXACTLY, and the concordance has no censoring
        # at all -- so a decision that fails a coverage gate must be excluded for the gate, on both
        # sides, or the two populations differ by two things and leg 0 stops being a control.
        censored = _horizon_is_open(term, observation_end)
        acc = folded.get((account, term))
        if acc is None:
            if account not in accounts_in_the_settled_book:
                excluded["account_has_no_settled_row_anywhere"] += 1
                fates.append({"account": account, "term_start": term,
                              "excluded_for": "account_has_no_settled_row_anywhere"})
                continue
            if censored:
                # An unfinished horizon with nothing settled in it yet is NOT a departure. The
                # pounds may still arrive; we have not seen the year out.
                #
                # AND IT IS THE ONE PLACE A DEPARTURE CAN LEAVE THE ESTIMAND. A household that
                # left inside a horizon we have not seen out lands here rather than at the 0.0
                # below, so this branch is where leg 3 stops being unconditioned. Recorded per
                # decision so the size of that residue is measured and published rather than
                # argued about.
                excluded["horizon_open_at_the_end_of_the_settled_book"] += 1
                fates.append({"account": account, "term_start": term,
                              "excluded_for": "horizon_open_at_the_end_of_the_settled_book"})
                continue
            # THE DECISION THE CONCORDANCE DROPS AND THIS ESTIMAND SCORES. The account settled
            # under other terms, so we can see it; this term settled nothing, so the price it was
            # given produced nothing. That is a measured 0.0 and it is the whole point.
            rows.append({"account": account, "term_start": term, "signal": float(signal),
                         "pounds": 0.0, "ratio": None, "settled_within_the_horizon": False,
                         "censored": False})
            fates.append({"account": account, "term_start": term, "excluded_for": None})
            continue
        if acc["no_counterfactual"]:
            excluded["no_published_counterfactual_rate_for_the_term"] += 1
            fates.append({"account": account, "term_start": term,
                          "excluded_for": "no_published_counterfactual_rate_for_the_term"})
            continue
        if acc["no_net"]:
            excluded["a_settled_row_carried_no_net_margin"] += 1
            fates.append({"account": account, "term_start": term,
                          "excluded_for": "a_settled_row_carried_no_net_margin"})
            continue
        if acc["counterfactual"] <= 0:
            excluded["counterfactual_not_positive"] += 1
            fates.append({"account": account, "term_start": term,
                          "excluded_for": "counterfactual_not_positive"})
            continue
        pounds = acc["saving"] + acc["net"]
        row = {"account": account, "term_start": term, "signal": float(signal),
               "pounds": pounds, "ratio": pounds / acc["counterfactual"],
               "settled_within_the_horizon": True, "censored": censored}
        if censored:
            # KEPT, NOT DROPPED, and kept for ONE purpose: leg 0. This decision is in the
            # concordance's population and must not be in the estimand's, and the only way a
            # reader can see what that costs is to have both legs computed from one pass.
            excluded["horizon_open_at_the_end_of_the_settled_book"] += 1
        rows.append(row)
        fates.append({"account": account, "term_start": term,
                      "excluded_for": ("horizon_open_at_the_end_of_the_settled_book"
                                       if censored else None)})

    scorable = [row for row in rows if not row["censored"]]
    settled = [row for row in scorable if row["settled_within_the_horizon"]]
    zeroes = [row for row in scorable if not row["settled_within_the_horizon"]]
    # THE CONCORDANCE'S OWN POPULATION: every decision with a valued term, censored or not. This
    # is what `method_skill.concordance` is computed over, rebuilt here so the bridge starts where
    # the published figure is rather than somewhere near it.
    published = [row for row in rows if row["settled_within_the_horizon"]]

    def _accounts(population: list[dict]) -> int:
        return len({row["account"] for row in population})

    legs = {
        "the_published_population_ratio_outcome": _horizon_leg(
            [(row["signal"], row["ratio"]) for row in published],
            "THE PUBLISHED FIGURE, rebuilt. Every priced decision whose term settled something, "
            "on the counterfactual-normalised ratio, with NO horizon test -- which is exactly the "
            "population and outcome `method_skill.concordance` uses. A control, not a finding: "
            "the two must agree through different code paths, and a disagreement is a defect "
            "here rather than anything about the book.", _accounts(published)),
        "settled_only_ratio_outcome": _horizon_leg(
            [(row["signal"], row["ratio"]) for row in settled],
            "the same decisions LESS the ones whose horizon had not closed. Against leg 0 this "
            "isolates CENSORING and nothing else -- one outcome, two populations, and the "
            "difference is a bound a longer run removes rather than anything about the method.",
            _accounts(settled)),
        "settled_only_pounds_outcome": _horizon_leg(
            [(row["signal"], row["pounds"]) for row in settled],
            "THE SAME decisions, scored in POUNDS. Against leg 1 this isolates the UNIT change "
            "and nothing else -- one population, two outcomes.", _accounts(settled)),
        "every_priced_decision_pounds_outcome": _horizon_leg(
            [(row["signal"], row["pounds"]) for row in scorable],
            "THE ESTIMAND. Leg 2's decisions PLUS the ones whose term settled nothing, at the "
            "0.0 they produced. Against leg 2 this isolates the POPULATION change and nothing "
            "else -- one outcome, two populations.", _accounts(scorable)),
    }
    scored = len(scorable)
    total_excluded = sum(excluded.values())
    return {
        "available": legs["every_priced_decision_pounds_outcome"]["concordance"] is not None,
        "what_this_is": (
            "the joint value in pounds that each PRICED decision actually produced within "
            "{days} days of its own term start, ranked against the margin the arm chose for it. "
            "A household that left contributes what it was billed before leaving -- which is "
            "nothing under a term it never began -- rather than being dropped from the "
            "sample.".format(days=_HORIZON_DAYS)),
        "horizon_days": _HORIZON_DAYS,
        "horizon_is": ("`_TERM_DAYS`, the same constant `_term_period_of` cuts the attribution "
                       "on, so the horizon and the attribution boundary cannot become two "
                       "numbers"),
        "observation_end": observation_end,
        "decisions_priced": priced,
        "decisions_scored": scored,
        "decisions_scored_at_zero_because_the_term_settled_nothing": len(zeroes),
        "decisions_excluded": total_excluded - excluded["declined"],
        "excluded_by_reason": dict(excluded),
        "what_each_exclusion_means": {reason: HORIZON_EXCLUSIONS[reason] for reason in excluded},
        "reconciliation": (
            "{scored} scored + {excluded} excluded = {total} against {priced} priced "
            "({declined} declines are not priced decisions and are outside the denominator)"
            .format(scored=scored, excluded=total_excluded - excluded["declined"],
                    total=scored + total_excluded - excluded["declined"], priced=priced,
                    declined=excluded["declined"])),
        "reconciles": scored + total_excluded - excluded["declined"] == priced,
        "legs": legs,
        # WHICH PAIRS CARRY THE ESTIMAND'S DEPARTURE -- the tie mass, or the arm. An identity over
        # the two legs above and NOT a second ranking, which is why the page producer may apply it
        # to an artefact written before this block existed. See `pair_strata` for why re-cutting
        # with the zero rows dropped is the wrong instrument for that question.
        "pair_strata": pair_strata(
            legs[SETTLED_POUNDS_LEG], legs[ESTIMAND_LEG], len(zeroes),
            # THE ROWS ARE HERE, so the cross stratum gets the interval its own pairs earn rather
            # than being published bare. A downstream caller working from the artefact's totals
            # cannot have this and withholds the figure instead.
            cross_null=cross_stratum_null_spread(
                [(row["signal"], row["pounds"]) for row in zeroes],
                [(row["signal"], row["pounds"]) for row in settled])),
        # THE INDEPENDENT CHECK, and it is not part of the estimand. `_survivorship` established
        # the concordance's drop class IS the churn class on the DROP key; this re-asks the same
        # question on a different key -- the decisions this estimand scores at ZERO -- and a
        # residue here refutes that set identity rather than confirming it. Published because the
        # disagreement is worth more than the agreement.
        "zero_outcomes_the_world_recorded_as_a_departure": (
            None if churned is None else
            sum(1 for row in zeroes if (row["account"], row["term_start"]) in churned)),
        # WHICH LEGS ARE SURVIVOR CUTS AND WHICH IS NOT, measured per leg. The block above tells a
        # reader the estimand's zero rows are departures; this tells them which of the four
        # numbers in the table can see those departures at all -- and the item that commissioned
        # it assumed the answer was "none of them".
        "leg_conditioning": _leg_conditioning(
            {"the_published_population_ratio_outcome": published,
             "settled_only_ratio_outcome": settled,
             "settled_only_pounds_outcome": settled,
             "every_priced_decision_pounds_outcome": scorable},
            fates, unkeyable, churned),
        # THE SAMPLE CARRIES `censored` ON EVERY ROW, so a reader looking at a 0.0 can tell a
        # departure from a year we have not seen out. Drawn from ALL rows, not the scorable ones:
        # the censored decisions are the population leg 0 has and leg 1 does not.
        "sample": rows[:10],
        "bound": (
            "READ THIS BEFORE THE NUMBER, and it is a DIFFERENT bound from the concordance's. "
            "The outcome is POUNDS, so it carries account SIZE as well as decision quality, and "
            "this estimand cannot normalise it away: a household that left has no counterfactual "
            "over the horizon because it has no metered volumes over the horizon. Every decision "
            "scored at zero also TIES with every other one, so the departures are ranked against "
            "the survivors and not against each other -- which is why `pairs_tied_on_outcome` "
            "grows with the zero count and is published per leg. R12: a DIAGNOSTIC, never a "
            "target; nothing optimises this figure."),
        "reading": _fixed_horizon_reading(legs, len(zeroes), scored),
    }


def _leg_conditioning(populations: dict, fates: list, unkeyable: int,
                      churned: set | None) -> dict:
    """WHICH OF THE FOUR LEGS ADMIT THE DEPARTURES. Measured per leg, on one key, in one pass.

    WHY THIS EXISTS. `_survivorship` established that `method_skill.concordance` is computed over
    survivors: every decision it drops for want of a settled row is a renewal the world recorded
    as a departure. The Lane 0 item that commissioned this drew the consequence one step too far
    -- *"every one of those four numbers, INCLUDING the worse-than-chance estimand, is a statement
    about survivors"* -- and that is a claim about four populations nothing had measured. Three of
    the bridge's legs are survivor cuts and one is not, and a page that labels all four the same
    way is wrong whichever label it picks.

    THE SUBTRACTION THIS REPLACES, and it is why the block is a measurement rather than two
    published counts and a minus sign. `method_skill.survivorship.decisions_dropped_for_no_settled_row`
    is a drop count in the CONCORDANCE's funnel; `fixed_horizon.zero_outcomes_the_world_recorded_as_a_departure`
    is a row count in THIS block's. Different gate orders, different populations, so their
    difference is not a quantity -- and "N departures are excluded from the estimand too" is
    exactly the sentence a reader would build out of them. It is answered here instead, on the
    (account, term_start) key both sides already use, so the number means what it says.

    THE TWO SIDES STAY INDEPENDENT, which is the whole value of the split. A leg's population
    comes from joining the arm's log against the settled book; `churned` is a tally of
    `event_type` in the world's own event log. Nothing here is derived from `_survivorship`'s
    output -- if it were, the two agreeing would stop being evidence of anything.

    FAILS CLOSED on the same shape as `_survivorship` and for the same reason: a run that
    published no event log is "we were not told who left", never "nobody left", and a clean split
    reported from an absent log is a fail-open that would read as the estimand being unconditioned.

    KEYED TO THE PROPERTY, NOT TO TODAY'S ANSWER. `the_estimand_admits_the_departures` is a
    function of the estimand leg's own count, so the day a change stops it admitting them this
    block says so without anybody editing prose. The residue is published beside it for the
    mirror-image reason: leg 3 is LESS conditioned than the concordance, not unconditioned, and a
    block that printed the admission without the exclusion would be over-claiming in the
    direction that flatters the estimand.
    """
    if churned is None:
        return {
            "available": False,
            "why_not": ("the run published no `customer_events`, so no leg's population could be "
                        "joined to a departure. Reported as unknown rather than as a clean split: "
                        "an absent event log and a book nobody left are different worlds, and "
                        "only one of them means the estimand admits every departure."),
        }
    keyed = [fate for fate in fates if isinstance(fate.get("term_start"), str)]
    priced_departures = [fate for fate in keyed
                         if (fate["account"], fate["term_start"]) in churned]
    estimand = "every_priced_decision_pounds_outcome"

    def _admitted(population: list) -> int:
        return sum(1 for row in population
                   if (row["account"], row["term_start"]) in churned)

    by_leg = {}
    for name, population in populations.items():
        admitted = _admitted(population)
        by_leg[name] = {
            "decisions": len(population),
            "of_those_the_world_recorded_as_a_departure": admitted,
            # THE SHARE OF THE BOOK'S DEPARTURES THIS LEG CAN SEE. Published rather than left to
            # the reader because "0 of 40" and "37 of 40" are the same cell to anyone reading
            # only the count, and they are the two opposite answers to the item's question.
            "departures_this_leg_cannot_see": len(priced_departures) - admitted,
            "conditioned_on_survival": bool(priced_departures) and admitted == 0,
        }
    # WHERE THE DEPARTURES THE ESTIMAND CANNOT SEE WENT, by the reason that removed them. A
    # coverage or join reason here is a DEFECT -- a departure dropped for something we control --
    # and a censoring reason is a bound a longer run removes. The page must be able to tell those
    # apart, so the reasons are published rather than totalled.
    scored_keys = {(row["account"], row["term_start"])
                   for row in populations.get(estimand, [])}
    residue: dict[str, int] = collections.Counter()
    for fate in priced_departures:
        if (fate["account"], fate["term_start"]) not in scored_keys:
            residue[fate["excluded_for"] or "in_no_leg_and_excluded_for_no_recorded_reason"] += 1
    estimand_admitted = by_leg.get(estimand, {}).get(
        "of_those_the_world_recorded_as_a_departure", 0)
    return {
        "available": True,
        "what_this_is": (
            "which of the bridge's four legs are computed over decisions the household STAYED "
            "for. The leg population is a join against the settled book; the departure is a tally "
            "of the world's own event log. Neither is computed from the other, and neither is "
            "taken from `method_skill.survivorship`."),
        "priced_decisions_the_world_recorded_as_a_departure": len(priced_departures),
        "priced_decisions_that_could_not_be_keyed": unkeyable,
        "by_leg": by_leg,
        "the_estimand_admits_the_departures": bool(priced_departures) and estimand_admitted > 0,
        "departures_the_estimand_cannot_see": len(priced_departures) - estimand_admitted,
        "why_the_estimand_cannot_see_them": dict(residue),
        "what_each_residue_reason_means": {
            reason: HORIZON_EXCLUSIONS.get(
                reason, "no exclusion reason was recorded for this decision, which is a defect "
                        "in this block's bookkeeping rather than a fact about the book.")
            for reason in residue},
        "reading": _leg_conditioning_reading(
            by_leg, len(priced_departures), estimand_admitted, dict(residue), estimand),
    }


def _leg_conditioning_reading(by_leg: dict, priced_departures: int, estimand_admitted: int,
                              residue: dict, estimand: str) -> str:
    """The verdict, composed FROM the per-leg counts. Never a sentence typed beside them."""
    if not priced_departures:
        return ("The world recorded no departure among the priced decisions in this run, so no "
                "leg can be conditioned on survival and the question the bridge was built to "
                "answer does not arise here. That is a statement about this book.")
    survivor_legs = sorted(name for name, leg in by_leg.items()
                           if leg["conditioned_on_survival"] and name != estimand)
    if not estimand_admitted:
        return (
            "THE ESTIMAND ADMITS NONE of the {total} departures this book recorded, so it is a "
            "survivor cut like the legs above it and does not answer the question it was built "
            "for. The figure it publishes must be read as conditional on the household having "
            "stayed, exactly as the concordance is.".format(total=priced_departures))
    parts = [
        "The estimand admits {admitted} of the {total} priced decisions the world recorded as "
        "DEPARTURES, so it is not a survivor cut and the worse-than-chance reading it carries is "
        "a statement about the book rather than about the households that stayed.".format(
            admitted=estimand_admitted, total=priced_departures)]
    if survivor_legs:
        parts.append(
            "The other {n} legs admit none of them: those are survivor cuts, and the "
            "concordance's own bound applies to every one of them.".format(n=len(survivor_legs)))
    missing = priced_departures - estimand_admitted
    if missing:
        parts.append(
            "IT IS NOT UNCONDITIONED, and the residue is {missing} of {total}: {reasons}. So the "
            "reading survives the conditioning with a stated limit rather than cleanly.".format(
                missing=missing, total=priced_departures,
                reasons="; ".join("{n} for `{reason}`".format(n=count, reason=reason)
                                  for reason, count in sorted(residue.items()))))
    else:
        parts.append(
            "And every departure this book recorded reaches it, so the reading survives the "
            "conditioning without a residue.")
    return " ".join(parts)


def _horizon_leg(points: list[tuple[float, float]], what_it_is: str,
                 accounts: int | None = None) -> dict:
    """One leg of the bridge. Same estimator as the concordance, over a stated population.

    EVERY LEG CARRIES THE INTERVAL ITS OWN SAMPLE EARNS, and that is a change of 2026-09-09. Until
    it landed, the only permuted null in this file ran on `method_skill`'s points -- so the
    estimand's 0.4209 on 161 decisions was published bare while the SURVIVOR cut's [0.4494,
    0.5503] sat a few lines above it on the same page, computed over a different population. The
    reader is then one subtraction away from borrowing an interval that does not belong to the
    figure, which is this project's most expensive recurring shape: two correct numbers whose
    relationship is not a quantity.

    THE INTERVAL IS A FUNCTION OF THE POPULATION AND THE POINT NULL IS NOT, which is why both are
    here and why they are different kinds of thing. `null_constant_signal_concordance` above must
    be exactly 0.5 on every leg whatever the population -- a constant signal ties every pair -- so
    it proves the ESTIMATOR is not broken and says nothing about whether THIS leg's number can be
    told from a random signal at THIS leg's n. Two legs with different n carrying the same interval
    would mean the interval was copied rather than computed.

    COST, measured rather than assumed: 20,000 permutations of a 161-point leg is about eleven
    seconds, against the two and a half hours the three simulation passes above it take. Four legs
    is a rounding error on the run and the alternative -- recomputing the spread downstream from a
    published n -- was rejected for `method_skill` and is rejected here for the same reason: it is
    a SECOND source for one figure and the two would drift the first time either was touched.
    """
    concordance, pairs, outcome_ties = _concordance(points)
    return {
        "what_it_is": what_it_is,
        "decisions": len(points),
        # THIS LEG'S OWN ACCOUNT COUNT, and it is here because the decisions-per-account ratio is
        # what turns an interval into a book size a reader can weigh. It is NOT the concordance's
        # account count borrowed: the legs have different populations, and a count from one
        # population over an n from another is a ratio that is not a quantity.
        "accounts": accounts,
        "concordance": concordance,
        # THE BOUND THIS LEG'S OWN SAMPLE EARNS. Computed on THIS leg's points -- never the
        # concordance's, never another leg's. A leg whose population cannot support a permutation
        # (fewer than three decisions, or every outcome identical) reports the ABSENCE with its
        # reason, and the publisher withholds that leg's number rather than showing it bare.
        "null_spread": concordance_null_spread(points, concordance),
        # MUST BE EXACTLY 0.5 ON EVERY LEG. A constant signal ties every pair and a signal tie
        # scores a half, so this is a function of the signal alone -- it cannot see the
        # population or the unit. That independence is what makes it a check on THIS leg's
        # estimator rather than a restatement of THIS leg's answer.
        "null_constant_signal_concordance": _concordance(
            [(TARGET_MARGIN_GBP_PER_MWH, outcome) for _, outcome in points])[0],
        "comparable_pairs": pairs,
        "pairs_tied_on_outcome": outcome_ties,
    }


#: The two legs the stratum split is an IDENTITY over. Named once rather than spelled at both
#: call sites: the whole value of this split is that it is arithmetic on these two legs and
#: nothing else, so a mistyped key would turn a refusal into a silent absence.
SETTLED_POUNDS_LEG = "settled_only_pounds_outcome"
ESTIMAND_LEG = "every_priced_decision_pounds_outcome"


def _stratum_figure(value: float, spread: dict | None, withheld_reason: str) -> dict:
    """A stratum's number WITH the interval its own pairs earn, or no number at all.

    The rule `_horizon_leg_published` holds the bridge's legs to, applied one level down and in
    the producer rather than downstream of it. A stratum with a concordance and no interval is
    exactly the shape the page's whole-feed walker refuses, and it refuses it wherever it comes
    from -- so this is where it stops being emitted.
    """
    spread = spread or {}
    low, high = (spread.get("null_95_interval") or [None, None])
    if not spread.get("available") or low is None or high is None:
        return {"concordance": None, "concordance_withheld": value,
                "reason": ("{} ({})".format(withheld_reason, spread["reason"])
                           if spread.get("reason") else withheld_reason)}
    return {
        "concordance": value,
        "null_95_low": low,
        "null_95_high": high,
        "p_two_sided": spread.get("p_two_sided"),
        "inside_the_null": spread.get("observed_inside_the_null_interval"),
        "permutation_draws": spread.get("draws"),
        "permutation_seed": spread.get("seed"),
    }


def _cross_concordance(zero_points: list[tuple[float, float]],
                       settled_points: list[tuple[float, float]]) -> tuple[float | None, int]:
    """The cross stratum by COUNTING its pairs. `_concordance`'s conventions, one stratum.

    Deliberately not `_concordance` over the union: that would score the within-settled pairs
    too, which is the whole thing this stratum is being separated from. The tie rules are the
    same rules -- outcome ties excluded, signal ties a half -- because a stratum scored under
    different conventions from the statistic it decomposes is not a decomposition of it.
    """
    concordant = signal_ties = comparable = 0
    for zero_signal, zero_outcome in zero_points:
        for signal, outcome in settled_points:
            if zero_outcome == outcome:
                continue
            comparable += 1
            if zero_signal == signal:
                signal_ties += 1
            elif (zero_signal > signal) == (zero_outcome > outcome):
                concordant += 1
    if not comparable:
        return None, 0
    return (concordant + 0.5 * signal_ties) / comparable, comparable


def cross_stratum_null_spread(zero_points: list[tuple[float, float]],
                              settled_points: list[tuple[float, float]],
                              draws: int = NULL_DRAWS, seed: int = NULL_SEED) -> dict:
    """The bound the CROSS stratum's own pairs earn. Permuted, never a closed form.

    WHY IT HAS TO EXIST AT ALL, and the page is what settled it. `pair_strata` publishes a
    concordance for this stratum, and `site/test_the_baseline_comparison_reaches_the_reader.py`
    walks the feed for every block carrying one and refuses to let it reach a reader without an
    interval computed on its OWN sample. That control is right and it caught this: an
    attribution's headline is a figure like any other, and a figure whose departure from 0.5
    cannot be told from sampling is not an attribution.

    THE SAME PERMUTATION AS EVERY OTHER NULL HERE, and it must be: the signals of ALL scored
    decisions are shuffled against the FIXED outcomes and the stratum is recomputed, so the
    outcome ties, the signal ties and the group sizes are reproduced exactly. The untied
    two-sample closed form is not used for the reason `concordance_null_spread` gives -- a tied
    signal is the normal case on this arm, not the exception.

    ITS DECLARED WEAKNESS, and it is the same one the estimand carries. The permutation assumes
    exchangeable decisions and these are clustered on accounts, so the true interval is wider
    than this one. This narrows nothing that the estimand's own bound did not already narrow.

    AVAILABLE ONLY WHERE THE ROWS ARE. A caller holding published aggregates and no rows cannot
    have this, and `pair_strata` withholds the stratum's number rather than showing it bare.
    """
    observed, comparable = _cross_concordance(zero_points, settled_points)
    if observed is None or not zero_points or len(settled_points) < 2:
        return {"available": False,
                "reason": ("the cross stratum has no comparable pair, or too few decisions on "
                           "one side of it to permute -- there is no sampling distribution")}
    signals = [signal for signal, _ in zero_points] + [signal for signal, _ in settled_points]
    zero_outcomes = [outcome for _, outcome in zero_points]
    settled_outcomes = [outcome for _, outcome in settled_points]
    split = len(zero_points)

    rng = random.Random(seed)
    shuffled = list(signals)
    null = []
    for _ in range(draws):
        rng.shuffle(shuffled)
        value, _pairs = _cross_concordance(
            list(zip(shuffled[:split], zero_outcomes)),
            list(zip(shuffled[split:], settled_outcomes)))
        if value is not None:
            null.append(value)
    if len(null) < draws // 2:
        return {"available": False,
                "reason": "more than half the permutations produced no comparable cross pair"}

    null.sort()
    mean = sum(null) / len(null)
    sd = math.sqrt(sum((x - mean) ** 2 for x in null) / len(null))
    lo = null[int(0.025 * len(null))]
    hi = null[min(len(null) - 1, int(0.975 * len(null)))]
    reach = sum(1 for x in null if abs(x - mean) >= abs(observed - mean))
    return {
        "available": True,
        "observed": observed,
        "comparable_pairs": comparable,
        "null_mean": mean,
        "null_sd": sd,
        "null_95_interval": [lo, hi],
        "p_two_sided": reach / len(null),
        "observed_inside_the_null_interval": lo <= observed <= hi,
        "draws": len(null),
        "seed": seed,
        "method": ("permutation of every scored decision's signal against the fixed outcomes, "
                   "{:,} draws at seed {} -- the cross stratum recomputed each draw, so the "
                   "group sizes and both tie structures are reproduced exactly".format(
                       len(null), seed)),
    }


def pair_strata(settled_leg: dict | None, estimand_leg: dict | None,
                zero_decisions: int | None, cross_null: dict | None = None) -> dict:
    """WHICH PAIRS CARRY THE ESTIMAND'S DEPARTURE FROM 0.5 -- the tie mass, or the arm?

    THE QUESTION THIS ANSWERS, in the words of the Lane 0 item that commissioned it: *"a rank
    concordance with a quarter of its mass tied at the floor can read below chance from the tie
    handling alone, with no inversion in the arm at all."* Pre-registered against, before the
    discriminating counts were read, in
    `docs/staging/records/SEAT_PREREGISTRATION_WHETHER_THE_ESTIMANDS_INVERSION_IS_THE_TIE_MASS_OR_THE_ARM_2026-09-09.md`.

    WHY DROPPING THE ZERO ROWS IS NOT THE CUT THAT ANSWERS IT, which is the trap. Re-cutting the
    estimand with the zero-settled rows excluded lands exactly on `settled_only_pounds_outcome`
    -- leg 2, which the bridge already publishes -- and that step removes the TIES and the whole
    departure population in ONE move. A change under it cannot be attributed to either, and
    "the inversion goes away when the ties go" is precisely the two-things-changed sentence this
    project keeps paying for.

    THE CUT THAT DOES SEPARATE THEM is a partition of the PAIRS rather than of the decisions.
    Every pair the estimand could have scored sits in exactly one stratum:

        within-settled   C(s, 2)   leg 2's own population, on leg 2's own outcome
        within-zero      C(z, 2)   THE TIE MASS -- both rows score 0.0
        cross            z * s     each departure against each survivor

    `_concordance` EXCLUDES every pair tied on the outcome, so all C(z, 2) within-zero pairs are
    excluded and the tie mass contributes NO comparable pair at all. A stratum contributing zero
    pairs cannot move a weighted mean of the other two -- so the item's hypothesis is answered by
    the estimator's construction and not by a number.

    AND IT IS MEASURED, NEVER ASSERTED. The two identities below are the measurement: the
    estimand's comparable pairs must exceed leg 2's by EXACTLY `z * s`, and its outcome ties by
    EXACTLY `C(z, 2)`. Either one failing means a within-zero pair was scored, or a cross pair was
    not -- so this refuses rather than publishing an attribution whose precondition is false. A
    mutation that made `_concordance` score outcome ties at a half instead of excluding them
    breaks the first identity, which is what stops this block being a restatement of itself.

    WHY THIS IS AN IDENTITY AND NOT A SECOND ESTIMATOR. Nothing here re-ranks anything. The four
    inputs are counts the legs already publish, and `c_cross` is the unique solution of

        c3 * N3 = c_within * N_within + c_cross * N_cross

    so it cannot drift from the figure it decomposes. That is also why it is safe for the page
    producer to call this on an artefact from a run that predates the block: the identity holds
    over any artefact carrying both legs, and it names its own provenance where it does.

    WHAT IT DOES NOT SETTLE, stated here rather than left to a reader. The cross stratum is
    `z * s` pairs determined by only `z` rows' signals, drawn from a wider account set than
    leg 2's. That is LEVERAGE and clustering, not bias, and it makes the estimand's published
    interval optimistic in the way the block's own `bound` already says. The direction is what
    this attributes; the interval stays the one the leg earned.
    """
    settled_leg, estimand_leg = settled_leg or {}, estimand_leg or {}

    def _refuse(reason: str) -> dict:
        return {"available": False, "reason": reason}

    if not isinstance(zero_decisions, int) or isinstance(zero_decisions, bool):
        return _refuse("the run did not report how many decisions it scored at zero, so the "
                       "strata cannot be sized and no attribution is available")
    c_within, c_whole = settled_leg.get("concordance"), estimand_leg.get("concordance")
    if c_within is None or c_whole is None:
        return _refuse("one of the two legs this split is arithmetic over could rank nothing, so "
                       "there is no departure to attribute")
    s, whole_n = settled_leg.get("decisions"), estimand_leg.get("decisions")
    n_within = settled_leg.get("comparable_pairs")
    n_whole = estimand_leg.get("comparable_pairs")
    ties_within = settled_leg.get("pairs_tied_on_outcome")
    ties_whole = estimand_leg.get("pairs_tied_on_outcome")
    if None in (s, whole_n, n_within, n_whole, ties_within, ties_whole):
        return _refuse("this run predates the per-leg pair counts, so the strata cannot be sized "
                       "from what it published -- the split needs `comparable_pairs` and "
                       "`pairs_tied_on_outcome` on both legs")
    if not zero_decisions:
        return _refuse("the estimand scored no decision at zero, so it has no tie mass and no "
                       "cross stratum: its population IS leg 2's and there is nothing to "
                       "attribute between them")
    # THE NESTING, WHICH IS THE SPLIT'S FIRST PRECONDITION. Leg 2's decisions plus the zeroes must
    # BE the estimand's, or these are not two cuts of one sample and the identity is over
    # populations that never nested.
    if whole_n != s + zero_decisions:
        return _refuse(
            "the estimand's {whole} decisions are not leg 2's {s} plus the {z} scored at zero, so "
            "the two legs do not nest and no partition of the pairs between them exists"
            .format(whole=whole_n, s=s, z=zero_decisions))
    expected_cross = zero_decisions * s
    expected_tie_mass = zero_decisions * (zero_decisions - 1) // 2
    cross_pairs = n_whole - n_within
    tie_mass = ties_whole - ties_within
    if cross_pairs != expected_cross:
        return _refuse(
            "the estimand has {got} comparable pairs more than leg 2 and the cross stratum is "
            "{want} pairs ({z} x {s}), so either a zero-vs-zero pair was scored or a "
            "zero-vs-settled pair was not. The attribution's precondition is false and the split "
            "is refused rather than published."
            .format(got=cross_pairs, want=expected_cross, z=zero_decisions, s=s))
    if tie_mass != expected_tie_mass:
        return _refuse(
            "the estimand carries {got} outcome-tied pairs more than leg 2 and the {z} rows "
            "scored at zero make exactly {want} of them, so they do not all share one outcome "
            "value. The tie mass is not what this split assumes it is, and it is refused."
            .format(got=tie_mass, want=expected_tie_mass, z=zero_decisions))
    c_cross = (c_whole * n_whole - c_within * n_within) / cross_pairs
    # THE SECOND ROUTE, AND IT IS A REFUSAL RATHER THAN A RECONCILIATION. When the caller holds
    # the rows it also holds a cross statistic found by COUNTING the pairs; the identity above
    # solves for the same quantity from four totals. They must agree, and a disagreement means
    # this block's plumbing is wrong rather than that the arm did anything -- so it refuses.
    bounded = bool((cross_null or {}).get("available"))
    if bounded and abs(cross_null["observed"] - c_cross) > 1e-9:
        return _refuse(
            "the cross stratum solved from the legs' totals is {solved!r} and the one found by "
            "counting its own pairs is {counted!r}. Two routes to one quantity disagree, so the "
            "split is refused rather than published under whichever number looks right."
            .format(solved=c_cross, counted=cross_null["observed"]))
    # WHAT THE ESTIMAND WOULD READ IF THE ITEM WERE RIGHT. If the cross stratum carried no
    # information -- every departure as likely to have been priced above a survivor as below --
    # the whole statistic would sit here. The distance between this and the published figure IS
    # the part of the departure the arm's own ranking of departures accounts for.
    at_chance = (c_within * n_within + 0.5 * cross_pairs) / n_whole
    within_share = (c_within - 0.5) * n_within / n_whole
    cross_share = (c_cross - 0.5) * cross_pairs / n_whole
    return {
        "available": True,
        "what_this_is": (
            "a partition of the estimand's own comparable pairs into the three strata that can "
            "carry its departure from 0.5, so a reader can tell the TIE MASS from the ARM. An "
            "identity over the two legs' published counts, not a second ranking."),
        # EVERY STRATUM CARRYING A NUMBER CARRIES THE INTERVAL ITS OWN PAIRS EARN, OR CARRIES NO
        # NUMBER. The same rule the bridge's legs are held to, and it arrived here the same way:
        # the page's own walker found this block publishing a concordance with no bound and
        # refused it. `within_settled` IS leg 2's population on leg 2's outcome, so leg 2's own
        # permutation is that stratum's own interval and not one borrowed from a neighbour. The
        # cross stratum's needs the rows, so a caller holding only published totals gets
        # `concordance_withheld` and the reason -- never the figure bare.
        "strata": {
            "within_settled": dict(
                {
                    "decisions": s,
                    "decision_pairs": s * (s - 1) // 2,
                    "comparable_pairs": n_within,
                    "what_it_is": ("leg 2's own population -- the decisions whose term settled "
                                   "something, ranked against each other"),
                },
                **_stratum_figure(
                    c_within, settled_leg.get("null_spread"),
                    "leg 2 carries a concordance and no permutation of its own decisions, so "
                    "this stratum's figure is withheld exactly as the leg's own is")),
            "within_zero": {
                "decisions": zero_decisions,
                "decision_pairs": expected_tie_mass,
                "comparable_pairs": 0,
                "concordance": None,
                "why_no_concordance": (
                    "not a withheld figure but an undefined one: with no comparable pair there "
                    "is nothing to rank, and `_concordance` returns None rather than the 0.5 a "
                    "fail-open would report here"),
                "what_it_is": (
                    "THE TIE MASS. Both rows scored 0.0, so every one of these pairs is tied on "
                    "the outcome and `_concordance` excludes it. This stratum supplies no "
                    "comparable pair and therefore cannot move the statistic in either "
                    "direction -- which is the item's hypothesis, answered."),
            },
            "cross": dict(
                {
                    # ITS SAMPLE IS EVERY SCORED DECISION, because the statistic uses all of
                    # them -- each departure against each survivor. Naming it `z` or `s` alone
                    # would be a count from one side of a two-sample statistic.
                    "decisions": whole_n,
                    "decision_pairs": expected_cross,
                    "comparable_pairs": cross_pairs,
                    "what_it_is": (
                        "each decision that settled nothing against each that settled something. "
                        "Below 0.5 means the arm gave the DEPARTURE the higher margin -- it "
                        "priced up the decisions that went on to produce nothing."),
                },
                **_stratum_figure(
                    c_cross, cross_null,
                    "this stratum's own interval needs the run's per-decision signals and this "
                    "caller has only the legs' published totals, so the figure is withheld "
                    "rather than shown bare. What IS bounded is the estimand itself, and the "
                    "counterfactual below carries the attribution on that scale: a run "
                    "carrying `pair_strata` supplies this directly.")),
        },
        "zero_decisions": zero_decisions,
        "settled_decisions": s,
        "estimand_concordance": c_whole,
        "comparable_pairs": n_whole,
        "tie_mass_share_of_decisions": zero_decisions / whole_n,
        "tie_mass_share_of_comparable_pairs": 0.0,
        "cross_share_of_comparable_pairs": cross_pairs / n_whole,
        # KEYED TO THE PROPERTY. Both booleans are functions of the counts, so the day a change
        # makes the tie mass scorable or moves the departure into leg 2's own pairs, they say so
        # with nobody editing prose.
        "the_tie_mass_can_move_the_estimand": False,
        "the_stratum_that_carries_the_departure": (
            "cross" if abs(cross_share) >= abs(within_share) else "within_settled"),
        "departure_from_no_information": {
            "estimand": c_whole - 0.5,
            "from_the_within_settled_stratum": within_share,
            "from_the_cross_stratum": cross_share,
            "from_the_tie_mass": 0.0,
            "these_sum_to_the_departure": True,
            "what_this_is": (
                "the estimand's distance from 0.5, split additively across the strata by their "
                "share of the comparable pairs. The three terms sum to it exactly, because the "
                "concordance is a mean over pairs and this is that mean's own decomposition."),
        },
        "the_estimand_if_the_cross_stratum_carried_no_information": at_chance,
        # THE TWO CUTS SIDE BY SIDE, EACH WITH ITS OWN INTERVAL AND NEVER THE OTHER'S. Both are
        # legs of the bridge above rather than new estimates -- pointed at by name so a reader
        # can check that -- and both carry the bound their own sample earned, on the same shape
        # `_stratum_figure` holds the strata to. Reading one against the other's null is the
        # single error the item that commissioned this block warned about.
        "the_two_cuts_the_item_asked_for": {
            "the_zero_rows_excluded": dict(
                {
                    "is_leg": SETTLED_POUNDS_LEG,
                    "decisions": s,
                    "read_against": ("its OWN permutation null at its own n -- never the "
                                     "estimand's, which belongs to a different sample"),
                },
                **_stratum_figure(c_within, settled_leg.get("null_spread"),
                                  "leg 2 was never permuted on its own decisions")),
            "the_zero_rows_included": dict(
                {
                    "is_leg": ESTIMAND_LEG,
                    "decisions": whole_n,
                    "read_against": ("its OWN permutation null at its own n, which reproduces "
                                     "this sample's outcome ties exactly by permuting the "
                                     "signals against the FIXED outcomes"),
                },
                **_stratum_figure(c_whole, estimand_leg.get("null_spread"),
                                  "the estimand was never permuted on its own decisions")),
            "what_separates_them": (
                "POPULATION, not tie handling. The excluded cut drops the {z} departures as well "
                "as their ties, so the difference between these two numbers is not the tie "
                "correction and must not be read as it. The tie correction is the permutation "
                "null itself, and it is unbiased under outcome ties by symmetry: each comparable "
                "pair is equally likely to fall either way under a shuffled signal, whatever the "
                "outcome ties do, so both nulls centre on 0.5 and the ties only WIDEN them."
                .format(z=zero_decisions)),
        },
        "reading": _pair_strata_reading(
            c_whole, c_cross, at_chance, zero_decisions, whole_n, cross_pairs, n_whole,
            bounded, estimand_leg.get("null_spread"), cross_null),
    }


def _pair_strata_reading(c_whole: float, c_cross: float, at_chance: float, zero_decisions: int,
                         whole_n: int, cross_pairs: int, comparable: int, bounded: bool,
                         estimand_spread: dict | None, cross_spread: dict | None = None) -> str:
    """The verdict, composed FROM the split. Never a sentence typed beside it.

    Every clause is a function of the numbers above, so the day the arm stops pricing its
    departures above its survivors this reading changes without anybody editing it -- and the
    tie-mass clause stays true either way, because it is a statement about the estimator and not
    about the book.

    IT DOES NOT QUOTE THE CROSS FIGURE WHEN THE CROSS FIGURE IS WITHHELD, which is the whole
    point of withholding it. The attribution is carried instead on the scale that IS bounded:
    what the estimand itself would read if that stratum carried no information, against the
    estimand's own published interval. That comparison is stronger than the bare number anyway --
    it says the departure survives or does not survive in the units the reader is already
    weighing.

    ...AND WHEN IT DOES QUOTE IT, IT QUOTES THE INTERVAL WITH IT (2026-09-09). The bounded branch
    printed "which read 0.2686" and stopped, while the very spread that made the branch reachable
    sat unused in `cross_null`. The withheld branch was fail-closed and the bounded branch was
    not, which is the harder half to notice: one is a refusal anybody reads twice and the other
    is a number that looks finished. **No run on disk could reach it** -- `pair_strata` landed the
    same day and every artefact predated it, so `_skill_pair_strata`'s identity fallback served
    the withheld branch to every reader and the defect shipped invisible. The first run to carry
    the block found it, and the page's own door control refused it in one line.

    Same rule as `_stratum_figure` and `_horizon_leg_published`, in the sentence rather than in
    the payload: a number this page states carries the bound its own pairs earn, wherever on the
    surface it is stated.
    """
    low, high = ((estimand_spread or {}).get("null_95_interval") or [None, None])
    inside = (None if low is None or high is None else low <= at_chance <= high)
    cross_low, cross_high = ((cross_spread or {}).get("null_95_interval") or [None, None])
    opening = (
        "{z} of {n} scored decisions ({share:.0%}) sit tied at 0.0, and every one of the "
        "{tied:,} pairs among them is excluded by the estimator as an outcome tie -- so the tie "
        "mass supplies NONE of the {comparable:,} comparable pairs and cannot move the figure. "
        "The departure is carried by the {cross:,} cross pairs".format(
            z=zero_decisions, n=whole_n, share=zero_decisions / whole_n,
            tied=zero_decisions * (zero_decisions - 1) // 2, comparable=comparable,
            cross=cross_pairs))
    if bounded and cross_low is not None and cross_high is not None:
        middle = (
            ", which read {c:.4f} against the {lo:.4f}–{hi:.4f} a no-information signal reaches "
            "on this stratum's own {pairs:,} pairs: in {against:.0%} of departure-against-"
            "survivor pairs the arm had given the DEPARTURE the higher margin. ".format(
                c=c_cross, lo=cross_low, hi=cross_high, pairs=cross_pairs, against=1 - c_cross))
    elif bounded:
        # A SPREAD THAT SAYS IT IS AVAILABLE AND CARRIES NO INTERVAL. `_stratum_figure` withholds
        # the number in the payload for exactly this; the sentence must not go on stating it.
        middle = (
            ", whose own concordance is withheld here: this run reported a spread for the cross "
            "stratum with no interval on it, so the figure has no bound to be read against. ")
    else:
        middle = (
            ", whose own concordance is withheld here for want of an interval computed on this "
            "run's own signals -- so the attribution is carried on the scale that IS bounded. ")
    counterfactual = (
        "Had the cross stratum carried no information the estimand would read {at:.4f} rather "
        "than {whole:.4f}{clause}. ".format(
            at=at_chance, whole=c_whole,
            clause=("" if inside is None else
                    " -- {where} the {lo:.4f}–{hi:.4f} a no-information signal reaches on "
                    "its {n} decisions".format(
                        where="INSIDE" if inside else "still outside", lo=low, hi=high,
                        n=whole_n))))
    return opening + middle + counterfactual + (
        "THE INVERSION IS NOT A TIE-HANDLING ARTEFACT: it is the arm ranking its own departures "
        "above the customers it kept."
        if c_cross < 0.5 else
        "The cross stratum ranks at or above chance, so the estimand's position is not the arm "
        "pricing its departures up.")


def _fixed_horizon_reading(legs: dict, zeroes: int, scored: int) -> str:
    """The verdict, built FROM the legs. Never a sentence typed beside them.

    Keyed to the PROPERTY and not to today's answer: every clause is a function of the three
    legs' own numbers, so the day the arm starts ranking departures correctly this sentence
    changes without anybody editing it.
    """
    published_leg = legs["the_published_population_ratio_outcome"]["concordance"]
    ratio_leg = legs["settled_only_ratio_outcome"]["concordance"]
    pounds_leg = legs["settled_only_pounds_outcome"]["concordance"]
    whole = legs["every_priced_decision_pounds_outcome"]["concordance"]
    if whole is None:
        return ("No two priced decisions differed in the pounds they produced, so nothing could "
                "be ranked. That is a statement about this book, not about the method.")
    if not zeroes:
        # NO DEPARTURE WAS ADDED BACK -- but censoring may still have taken decisions away, and
        # "whatever censoring took" would be this reading declining to say. The clause is
        # composed whenever the leg exists, on this branch as on the one below, because a bound a
        # longer run removes is exactly the thing a reader must not have to infer.
        dropped = (None if published_leg is None or ratio_leg is None else
                   legs["the_published_population_ratio_outcome"]["decisions"]
                   - legs["settled_only_ratio_outcome"]["decisions"])
        return ("Every priced decision this estimand could score settled something within the "
                "horizon, so no departure was added back and nothing here is survivorship -- "
                "{scored} decisions. {censoring}".format(
                    scored=scored,
                    censoring=(
                        "The move against `method_skill.concordance` is the UNIT alone."
                        if dropped == 0 else
                        "It is not the concordance's population either: {n} decisions whose "
                        "horizon had not closed were dropped first, moving the figure "
                        "{delta:+.4f} before the unit changed anything.".format(
                            n=dropped, delta=ratio_leg - published_leg)
                        if dropped else
                        "The censoring leg could not be computed, so the move against "
                        "`method_skill.concordance` is not attributed.")))
    if published_leg is None or ratio_leg is None or pounds_leg is None:
        return ("{whole:.4f} over {scored} priced decisions, {zeroes} of which produced nothing "
                "within the horizon. The bridge legs could not all be computed, so the move "
                "against `method_skill.concordance` CANNOT BE ATTRIBUTED to censoring, to the "
                "unit or to the population, and no attribution is offered.".format(
                    whole=whole, scored=scored, zeroes=zeroes))
    censoring = ratio_leg - published_leg
    unit = pounds_leg - ratio_leg
    population = whole - pounds_leg
    terms = {"CENSORING": censoring, "UNIT": unit, "POPULATION": population}
    return (
        "{whole:.4f} over all {scored} priced decisions, against {published:.4f} over the "
        "{published_n} the published concordance is computed on -- and the difference is "
        "ATTRIBUTABLE because the bridge moves one thing at a time. Dropping the {censored} "
        "decisions whose horizon had not closed moves it {censoring:+.4f}; changing the outcome "
        "from the ratio to pounds then moves it {unit:+.4f}; admitting the {zeroes} decisions "
        "whose term settled nothing then moves it {population:+.4f}. The {larger} term is the "
        "largest. {direction}".format(
            whole=whole, scored=scored, published=published_leg,
            published_n=legs["the_published_population_ratio_outcome"]["decisions"],
            censored=(legs["the_published_population_ratio_outcome"]["decisions"]
                      - legs["settled_only_ratio_outcome"]["decisions"]),
            censoring=censoring, unit=unit, zeroes=zeroes, population=population,
            larger=max(terms, key=lambda k: abs(terms[k])),
            direction=(
                "Admitting the departures LOWERS the figure, which is what survivor-conditioning "
                "was hiding: the arm's price ranks the households it kept better than it ranks "
                "the ones it lost." if population < 0 else
                "Admitting the departures RAISES the figure. That is the worse reading, not the "
                "better one: it means the arm's highest margins went to the households that "
                "STAYED and produced least, so the survivor-only cut was flattering the method "
                "for the wrong reason." if population > 0 else
                "Admitting the departures moves the figure by nothing at all, so at this book "
                "the survivor-only cut and the whole-population cut agree.")))


def method_skill(value: dict) -> dict:
    """A48 L2: does the arm's own per-customer signal rank JOINT value created?

    SIGNAL -- `chosen_margin_gbp_per_mwh`, the margin the arm chose for this customer at this
    renewal. Genuinely per-customer: 24 distinct margins across 25 priced renewals on the
    2026-08-28 run, against the flat rule's single GBP 2.00.

    OUTCOME -- two-sided, and computable only since `A47`:

        joint_value = household_saving_gbp + our_net_margin_gbp
        joint_value_ratio = joint_value / counterfactual_gbp

    Normalised by the counterfactual so a large account does not outrank a small one for being
    large. NET margin, never gross: a contribution margin wearing a net margin's name is the
    defect recorded against `saas/cost_to_serve.py` on 2026-08-17, and it valued the whole book.
    Where the net is unavailable this returns unavailable rather than substituting the gross.

    WHAT IT IS NOT. Not a claim about the COST of finding a customer, and not a claim about
    improvement run over run -- both are named in the FRAME's section 1 and neither is in scope
    at L2. And joint value is a SPLIT of a surplus whose size is not observable to us, not
    value created: `company/analytics/household_value_share.py` says why at length.

    BOTH SIDES ARE INDEPENDENT (R15). The signal is the company's own logged decision; the
    outcome is built from the world's settled records against the published default tariff.
    A price and a consequence, not two readings of one number.
    """
    phase2b = value.get("phase2b") or {}
    log = phase2b.get("value_arm_log")
    records = phase2b.get("all_records")
    if not isinstance(log, list) or not log:
        return {"available": False, "reason": "the value arm priced nothing in this run"}
    if not isinstance(records, (list, RecordTable)) or not records:
        return {"available": False,
                "reason": "the run carried no settlement records, so no outcome exists"}

    terms_by_account = _priced_terms_by_account(log)
    if not terms_by_account:
        return {"available": False,
                "reason": "the arm declined every renewal, so it emitted no per-customer signal"}

    view = build_household_value_share(
        records,
        svt_rate_for=published_default_tariff,
        period_of=_term_period_of(terms_by_account),
    )

    # FOLD THE FUEL LEGS ONTO THE ACCOUNT THE DECISION WAS MADE FOR. The view keys by the
    # record's own customer (`C1`, `C1g`); the decision is one price for account `C1`. Net
    # margin keeps the view's own rule -- None if ANY leg could not supply one, never a partial
    # sum wearing the whole account-term's name.
    folded: dict[tuple[str, str], dict] = {}
    for (customer_id, term), row in view.by_customer_period.items():
        key = (_billing_account_id(customer_id), term)
        acc = folded.setdefault(key, {"saving": 0.0, "net": 0.0, "counterfactual": 0.0,
                                      "no_counterfactual": False, "no_net": False})
        # BLIND, AND WHICH KIND. Both of these were one `blind` flag and the drop-out could
        # therefore only say "the outcome could not reach it". They are different findings: a leg
        # with no counterfactual is a gap in OUR sourced tariff series, a leg with no net margin
        # is the view refusing to let the gross stand in for the net. `household_saving_gbp` is
        # None exactly when no comparable row survived the rate lookup, which is what makes these
        # two conditions separable here rather than only inside the view.
        if row.household_saving_gbp is None:
            acc["no_counterfactual"] = True
            continue
        if row.our_net_margin_gbp is None:
            acc["no_net"] = True
            continue
        acc["saving"] += row.household_saving_gbp
        acc["net"] += row.our_net_margin_gbp
        acc["counterfactual"] += row.counterfactual_gbp

    # WHICH ACCOUNTS THE SETTLED BOOK CARRIES AT ALL, which is a different question from which
    # account-TERMS the view valued, and the difference is what separates a failed join from the
    # term boundary. IT IS TAKEN FROM THE RECORDS, NOT FROM `folded`: an account whose only
    # priced term happens to carry no settled row would read as a failed join off `folded`, and
    # every single-term account in the book would then be miscounted as a defect of ours.
    accounts_in_the_settled_book = {
        _billing_account_id(record["customer_id"]) for record in records
        if isinstance(record, Mapping) and isinstance(record.get("customer_id"), str)}

    points, scored_rows = [], []
    dropped: dict[str, int] = collections.Counter()
    dropped_rows: list[dict] = []

    def drop(entry, reason):
        dropped[reason] += 1
        dropped_rows.append({"account": entry.get("customer_id"),
                             "term_start": entry.get("term_start"),
                             "reason": reason})

    for entry in log:
        if not isinstance(entry, dict):
            continue
        if entry.get("declined"):
            drop(entry, "declined")
            continue
        signal = entry.get("chosen_margin_gbp_per_mwh")
        if not isinstance(signal, (int, float)) or isinstance(signal, bool):
            drop(entry, "signal_not_a_number")
            continue
        account, term = entry.get("customer_id"), entry.get("term_start")
        acc = folded.get((account, term))
        # A decision with no settled pounds behind it, or whose net margin or counterfactual
        # never resolved, is EXCLUDED AND COUNTED BY REASON. Scoring it at zero would put a
        # coverage gap into the outcome and the statistic would read it as a real ranking;
        # counting the exclusions as one lump leaves a reader unable to tell which of them a
        # better join would recover for free. See `_skill_drop_out`.
        if acc is None:
            drop(entry, "the_priced_term_carried_no_settled_row"
                 if account in accounts_in_the_settled_book else
                 "account_has_no_settled_row_anywhere")
            continue
        # ORDER IS THE FINDING'S OWN PRIORITY, not an accident: a term with no counterfactual at
        # all is a different (and ours to fix) problem from one whose net margin is short, and an
        # account-term carrying both is reported as the former because that is the one that
        # blocks the other from being knowable.
        if acc["no_counterfactual"]:
            drop(entry, "no_published_counterfactual_rate_for_the_term")
            continue
        if acc["no_net"]:
            drop(entry, "a_settled_row_carried_no_net_margin")
            continue
        if acc["counterfactual"] <= 0:
            drop(entry, "counterfactual_not_positive")
            continue
        ratio = (acc["saving"] + acc["net"]) / acc["counterfactual"]
        points.append((float(signal), ratio))
        scored_rows.append({"account": account,
                            "term_start": term,
                            "chosen_margin_gbp_per_mwh": float(signal),
                            "joint_value_ratio": ratio})
    unscorable = sum(dropped.values()) - dropped["declined"]

    concordance, pairs, outcome_ties = _concordance(points)
    # THE NULL THAT MAKES THE FIGURE READABLE. The flat-rules arm's signal is a CONSTANT -- and
    # its `value_arm_log` is empty by construction, so the null cannot be read off a control
    # run and has to be constructed here: the same code path, the same outcomes, the signal
    # replaced by the flat rule's single margin. Every pair ties on the signal, so it MUST
    # return exactly 0.5. Anything else means the estimator is broken, not that the arm has
    # skill -- which is the only way a reader can tell those two apart.
    null_concordance, _, _ = _concordance(
        [(TARGET_MARGIN_GBP_PER_MWH, outcome) for _, outcome in points])

    accounts = sorted({row["account"] for row in scored_rows})
    # MEASURED BEFORE THE FUNNEL, because the funnel's remedy clause is a reading of it. Order is
    # load-bearing here and not stylistic: `_skill_drop_out` may not assert whether a larger book
    # widens the sample without this, and passing it `None` is what makes it withhold.
    churned = _churned_renewals(phase2b.get("customer_events"))
    survivorship = _survivorship(dropped_rows, scored_rows, churned)
    return {
        "available": concordance is not None,
        "reason": (None if concordance is not None else
                   "no two scored decisions differed in joint value, so nothing could be ranked"),
        "concordance": concordance,
        # NOT decoration. A constant signal must score exactly 0.5 through this same code, and
        # publishing it beside the estimate is what makes the estimate falsifiable in the file
        # rather than only in the test suite.
        "null_constant_signal_concordance": null_concordance,
        # AND HOW WIDE THAT NULL IS. The point null above proves the estimator is not broken; it
        # says nothing about whether THIS number is distinguishable from a random signal at THIS
        # sample size. Published together because the first live reading (0.6136 on 12 decisions)
        # is a value a random signal reaches 16% of the time.
        "null_spread": concordance_null_spread(points, concordance),
        "signal": "chosen_margin_gbp_per_mwh (the arm's own per-customer decision)",
        "outcome": "(household_saving_gbp + our_net_margin_gbp) / counterfactual_gbp, per priced term",
        "basis": ("settled clock both sides; counterfactual = the published Ofgem default tariff "
                  "cap unit rate for each settlement date, falling back to the pre-2019 SVT "
                  "series for electricity, at this account's own metered volumes (R14)"),
        "decisions_scored": len(points),
        "accounts": len(accounts),
        "decisions_the_outcome_could_not_reach": unscorable,
        # THE FUNNEL FROM WHAT THE ARM PRICED DOWN TO WHAT THIS FIGURE RESTS ON. `decisions_scored`
        # and `decision_shape.priced` are two counts of one subject and were published on one page
        # with nothing between them; this is what is between them, broken out so a reader can tell
        # a failed join from an eligibility rule without reading this file.
        "drop_out": _skill_drop_out(
            len([e for e in log if isinstance(e, dict)]), len(points), dropped, survivorship),
        # WHO THE FUNNEL DROPPED, against the world's own record of who left. Computed ABOVE this
        # dict (the funnel reads it) and published here beside the funnel it qualifies.
        #
        # THE TWO BLOCKS NO LONGER DISAGREE, and that is a change of 2026-09-08. `drop_out` used
        # to close by asserting that only a larger settled book adds to the sample while this
        # block measured that the class IS the departures -- one subject, two answers, on one
        # page. The disagreement was left standing deliberately for one commit so that something
        # could show the two had come apart; it is now resolved in the only direction that is
        # honest, by making the funnel's remedy clause a reading OF this split.
        "survivorship": survivorship,
        # THE SECOND ESTIMAND, BESIDE THE FIRST AND NOT INSTEAD OF IT. `concordance` above answers
        # "given the household stayed, did the price rank the joint value?"; this answers the same
        # question over every decision the arm PRICED, counting a departure as the small-or-zero
        # value it produced rather than dropping it. Two cuts of one subject, both on the page: a
        # rung reported alone is a rung chosen, and the survivor-only rung has a selection in its
        # estimand that no book size removes.
        "fixed_horizon": _fixed_horizon(
            log, folded, accounts_in_the_settled_book, _observation_end(records), churned),
        "dropped_sample": dropped_rows[:20],
        "comparable_pairs": pairs,
        "pairs_tied_on_outcome": outcome_ties,
        "settled_rows_outside_every_priced_term": view.records_this_view_could_not_value,
        "scored_sample": scored_rows[:10],
        "bound": (
            "READ THIS BEFORE THE NUMBER. A rank statistic over this few decisions, clustered on "
            "this few accounts, has a wide confidence interval and every account is potentially "
            "influential. This is the same resolution wall that made the 2026-08-28 "
            "chase-on/chase-off comparison unreadable, arriving on a different question. Two "
            "things make it less bad here: the outcome is continuous, so pounds have no 1/17 "
            "quantum and a small effect is small rather than invisible; and every priced "
            "decision with settled pounds behind it contributes, not only the ones the world "
            "rolled an event for. It is still a handful of accounts, and `A46` (book depth) is "
            "upstream of this being worth much -- which remains the director's decision."
        ),
        "reading": (
            "0.5 means the arm's own price carries NO information about whether value was "
            "jointly created -- the method has no skill, whatever the book did. Above 0.5 means "
            "the decisions it priced highest are the ones where household and company came out "
            "ahead together. BELOW 0.5 is the director's own case and the one worth being able "
            "to see: the arm ranks confidently and uses the ranking to EXTRACT, so its most "
            "expensive decisions destroy the relationship. Read it beside "
            "`belief_vs_outcome.discrimination_auc` -- a high churn AUC with a flat curve here "
            "is a maximiser working correctly on a one-sided objective. R12: a DIAGNOSTIC, "
            "never a target; nothing optimises this figure."
        ),
    }


def household_sides(**arms) -> dict:
    """THE HOUSEHOLD'S SIDE OF EACH ARM (atom `A47`; director, 2026-08-28).

    Every other figure in this artefact is OURS -- what each arm earned, what it churned, what it
    priced. This is what the households on that arm's book KEPT: what they would have paid on the
    published default tariff at their own metered volumes, less what they actually paid us. Until
    it landed here the comparison had one column, and the mission's sentence -- value is created
    and THEN shared, so every decision has two sides -- could not be checked in either direction.

    IT IS THE LADDER'S FUNCTION, NOT A SECOND ONE. `tools/run_price_ladder.household_side` already
    computes exactly this from a run result, argues its counterfactual at length and is tested; a
    second implementation here would be a second thing to keep in step, and the two figures would
    drift the first time either was touched. Same reason `published_default_tariff` is imported
    from there rather than restated.

    AN ARM THAT DID NOT RUN IS ABSENT, NEVER A ZERO, and the direction is why this is a function
    rather than a dict comprehension inline. A household saving of GBP 0 is exactly what "we
    charged them the default tariff and shared nothing" produces -- the worst answer this figure
    can return -- so a zero-filled arm would publish that answer as though a pass had measured it.
    The key is simply absent, and every reader of this artefact has to decide what to say about
    that rather than being handed a number.
    """
    return {name: household_side(result)
            for name, result in arms.items() if result is not None}


def arm_decision_shape(result: dict) -> dict:
    """How the arm's own answers were distributed, and how much of that was the BOUND's.

    Read off `value_arm_log`, which the chain writes one entry per priced renewal. Empty for the
    control arm by construction -- that emptiness is the check that the control really was the
    control, and it is asserted rather than assumed.
    """
    log = result["phase2b"].get("value_arm_log", [])
    if not log:
        return {"priced": 0, "note": "this arm priced no renewal -- expected for the control"}
    # DECLINES ARE DECISIONS AND ARE COUNTED APART FROM PRICES. `decide_margin` refuses a renewal
    # where no candidate margin survives BOTH the price cap and the churn model's support bound
    # -- at a high enough base rate there is no offer this company can lawfully make and honestly
    # predict. The first ten-year A/B died on exactly that (`C_IC3`, 2021, base GBP 251.45), and
    # the three-year window never reached a rate high enough to produce one. A run where the arm
    # declined a fifth of the book is not the same experiment as one where it priced it all, and
    # only this split says which happened.
    declined = [e for e in log if e.get("declined")]
    priced_entries = [e for e in log if not e.get("declined")]
    if not priced_entries:
        return {"priced": 0, "declined": len(declined),
                "note": "the arm ran and declined every renewal it saw -- no lawful, predictable "
                        "offer existed anywhere on this book"}
    log = priced_entries
    margins = [e["chosen_margin_gbp_per_mwh"] for e in log]
    counts = collections.Counter(round(m, 2) for m in margins)
    modal_share = counts.most_common(1)[0][1] / len(margins)
    return {
        "priced": len(log),
        "declined": len(declined),
        "declined_share_of_renewals_seen": round(len(declined) / (len(log) + len(declined)), 4),
        "distinct_margins": len(counts),
        # THE CONCENTRATION IS THE HONESTY CHECK on "per customer". A grid that returns one of
        # its own rungs for most of the book is a rule wearing a decision's clothes; this number
        # was 72% before the coarse-bracket-plus-refinement rebuild and 1.9% after.
        "modal_margin_share_of_book": round(modal_share, 4),
        "median_margin_gbp_per_mwh": round(sorted(margins)[len(margins) // 2], 2),
        "control_margin_gbp_per_mwh": TARGET_MARGIN_GBP_PER_MWH,
        # CAVEAT 1: how many answers an endpoint decided rather than the customer.
        "endpoint_bound": sum(1 for e in log if e.get("endpoint_bound")),
        "endpoint_at_ceiling": sum(1 for e in log if e.get("endpoint_side") == "ceiling"),
        "endpoint_at_floor": sum(1 for e in log if e.get("endpoint_side") == "floor"),
        "withheld": sum(1 for e in log if e.get("withheld_reason")),
        # WHICH bound ended the interval the answer sat at, read from the decision rather than
        # reconstructed from the rate. Until 2026-08-26 neither could be counted here: the chain
        # passed the arm no ceiling, so `ceiling_bound` was structurally False on the only path a
        # run uses, and the cap arrived afterwards as a clamp instead. See `decided_by`.
        "ceiling_bound": sum(1 for e in log if e.get("ceiling_bound")),
        "extrapolation_bound": sum(1 for e in log if e.get("extrapolation_bound")),
        # THIS SHOULD NOW BE ZERO FOR EVERY RENEWAL THE ARM PRICED, and it is a control rather
        # than a statistic. The arm searches under the same cap writer 4 applies, so a priced
        # renewal that the cap still clamped means the two have come apart -- either the ceiling
        # stopped being threaded through or the two reads of it disagree. A nonzero count here is
        # the finding, not a caveat: it says the published `believed_p_retain` is a belief about a
        # price the customer was not charged.
        "clamped_by_the_price_cap": sum(
            1 for e in log if e.get("unit_rate_contracted") is not None
            and e["unit_rate_contracted"] < e["unit_rate_after"] - 1e-9),
    }


#: What each funnel stage means to a reader who has not read the guards, in the order they fire.
#: Prose lives HERE and the counting lives in `renewal_funnel`, so a stage cannot be described in
#: the artefact without being counted or counted without being described.
FUNNEL_STAGE_MEANINGS: dict[str, str] = {
    "control_arm_no_writer": (
        "the control arm: `renewal_margin_uplift` returns before computing anything under "
        "`flat_rules`, so every renewal the world offered lands here. On the control this is the "
        "WHOLE funnel and that is correct -- it is what makes the world's own renewal count "
        "readable from a run in which the arm priced nothing."),
    "no_locked_rate": (
        "a term with no locked unit rate to move -- a deemed or flex period, priced at "
        "settlement rather than struck. There is no margin here for any arm to choose."),
    "acquisition_term": (
        "term 0. The account had no prior term when this one was struck, so there is nothing "
        "observed to price against (`MIN_TERM_INDEX_FOR_UPLIFT`)."),
    "not_the_arms_commodity": (
        "a commodity outside `UPLIFTABLE_COMMODITIES`. Gas was here until 2026-09-07, on the "
        "ground that the arm's churn and cost-to-serve inputs had never been fitted to it; every "
        "one of those inputs now takes the renewal's OWN commodity (churn `fuel`, cost-to-serve "
        "cadence, standing-charge table, cap ceiling), so the stage counts only fuels this "
        "supplier does not sell. The MEANING stops at the guard and the cause is read off the "
        "breakdown, for the reason given below."),
    # NO CAUSE IS ASSERTED HERE ANY MORE, and that is the repair (2026-09-04). This entry used to
    # close with "the world has no standard-variable product to set it to -- `build_renewal_
    # schedule` settles exactly fixed, flex, deemed and pass_through". Every clause of it was
    # false from 2026-08-30, when `simulation/svt_product.py` shipped and the builder began
    # delegating to it, and the artefacts this module wrote carried the dead sentence to a public
    # page for five days -- while `product_not_upliftable_by_tariff_type`, four lines further
    # down the same file, read `{"'svt'": 1223}`. A string about the world cannot go stale
    # loudly; the count beside it cannot go stale at all. So the meaning stops at the GUARD, which
    # is a fact about this company's code and true whatever the world is doing, and the CAUSE is
    # derived from the breakdown at the point of publication (`tools/product_gate_refusal.py`).
    "product_not_upliftable": (
        "the term's `tariff_type` is not one this writer prices "
        "(`UPLIFTABLE_TARIFF_TYPES` = fixed, pass_through). WHY these particular renewals were "
        "refused is NOT stated here: read `product_not_upliftable_by_tariff_type` beside this "
        "count, because a term the world settled on a product with no renewal to price and a term "
        "whose product was never decided are the same integer and opposite conclusions."),
    "no_observed_history": (
        "nothing settled for this account inside the one-year observation window before the "
        "term start, so the arm has no EAC, tenure or current rate to price from."),
    "declined": (
        "the arm RAN and found no margin that survives both the price cap and the churn model's "
        "support bound. A decision, not an omission."),
    "priced": "the arm chose a margin for this renewal. This is `decision_shape.priced`.",
}

#: HOW AN ACCOUNT CAME TO BE ON THE BOOK, in the WORLD'S OWN vocabulary. `acquisition_type` is
#: written by the roster that minted the account -- `net_new_won` by the acquisition funnel
#: (`PROS-*`), `synthetic_draw` by the curriculum's population draw (`SYN-*`) -- and an account
#: the company was FOUNDED with carries no such field at all, because nothing acquired it.
#: Keyed to that field rather than to the shape of the id: a prefix test is a control pinned to
#: today's naming, and it would read a renamed id as a founder account without saying so.
ACCOUNT_CLASS_BY_ACQUISITION_TYPE: dict[str, str] = {
    "net_new_won": "won_by_the_funnel",
    "synthetic_draw": "drawn_by_the_curriculum",
}
#: The class of an account no roster acquired -- the hand-authored seed the company started with.
FOUNDER_ACCOUNT_CLASS = "founder_hand_authored"
#: An account in the funnel log that no roster claims. Its own bucket, never folded into the
#: founder one: "the roster does not know this account" and "the company was founded with it"
#: are the same absence and opposite facts, which is the fail-silent shape this whole block
#: exists to close.
UNCLASSIFIED_ACCOUNT_CLASS = "unclassified_no_roster_row"
#: The classes that mean the company FOUND this account rather than started with it -- the
#: populations the enterprise-value claim is about. Named once because two blocks below turn on
#: it and a second literal tuple is a second thing to keep in step.
_FOUND_ACCOUNT_CLASSES: tuple[str, ...] = (
    ACCOUNT_CLASS_BY_ACQUISITION_TYPE["net_new_won"],
    ACCOUNT_CLASS_BY_ACQUISITION_TYPE["synthetic_draw"],
)


def account_class_map() -> dict[str, str]:
    """Billing account -> the world's own label for how it joined the book.

    Read off the roster THIS RUN used (`run_phase2b.CUSTOMERS`, bound once at that module's
    import), not re-drawn here: a second draw would give a second population and the map would
    silently describe a book the funnel never saw.

    Keyed on the BILLING account, because that is what the funnel log's `customer_id` is --
    `renewal_rate_chain` writes `billing_account`, so `C1` and `C1g` are one row's subject and a
    map keyed on the supply point would miss every gas leg.
    """
    from simulation.run_phase2b import CUSTOMERS, SUCCESSOR_CUSTOMERS

    legs: dict[str, set[str]] = collections.defaultdict(set)
    for record in list(CUSTOMERS) + list(SUCCESSOR_CUSTOMERS):
        acquisition_type = record.get("acquisition_type")
        legs[_billing_account_id(record["customer_id"])].add(
            FOUNDER_ACCOUNT_CLASS if acquisition_type is None
            else ACCOUNT_CLASS_BY_ACQUISITION_TYPE.get(
                acquisition_type, "acquisition_type_{}".format(acquisition_type)))
    # A billing account whose two legs disagree about how it joined is NAMED, not resolved by
    # picking one. There is no such account today and if one appears it is a finding.
    return {account: (classes.pop() if len(classes) == 1 else "legs_disagree_{}".format(
        "_and_".join(sorted(classes)))) for account, classes in legs.items()}


def product_label_by_account_class() -> dict:
    """What the arm's product gate READS off each class's RECORDS, measured on the roster.

    THE UNIT IS THE RECORD AND THE GUARD'S IS THE TERM, and that is stated first because it was
    discovered by publishing the other way round. `resolved_tariff_type` returns the product a
    record's own schedule builder stamps on its OPENING term; every boundary after it is settled
    by the household's engagement roll, and a passive roll settles `svt`, which the guard refuses.
    So this block cannot see the gate that stopped 2,490 of the 09-18 run's 2,824 offered
    renewals, and until 2026-09-18 its derived verdict was named as though it could
    (`docs/staging/SEAT_FINDING_THE_PRODUCT_GATE_CENSUS_ANSWERS_ON_THE_OPENING_TERM_...md`).
    `decisions_by_account_class` answers the gate's own unit; the two do not share a verdict field.

    WHAT THIS BLOCK IS STILL FOR, and it earns its place: the DEFEATED DEFAULT. A drawn or won
    record carries `tariff_type` present-and-`None`, so a census keyed on "is the key missing"
    reports it as labelled. Only a census over records can see that, and only this block can see
    two legs of one billing account answering it differently.

    `funnel_by_account_class` says whose renewals stopped where. It cannot say whether that is a
    fact about THIS RUN or about the world's record shapes, and the difference is the whole
    question: "no won household has been priced yet" and "no won household can ever be priced"
    license opposite decisions -- grow the book, versus fix the world.

    So this counts the guard's own INPUT, off the roster the run bound, rather than its output.
    `resolved` is `run_phase2b.resolved_tariff_type` CALLED, not respelled, because the defect
    being measured is precisely that the default is DEFEATED:
    `population_draw.to_customer_dict` renders the key unconditionally, so a drawn or won record
    carries it PRESENT and `None` and the `"fixed"` fallback never fires
    (`docs/design/DRAWN_BOOK_TARIFF_TYPE_FIDELITY_DETERMINATION.md`, settled 2026-08-28). A census
    keyed on "is the key missing" and one keyed on "what does the read return" are different
    censuses and only the second is what the guard sees.

    IT USED TO RESTATE THAT READ AS `record.get("tariff_type", "fixed")`, and the restatement went
    stale on 2026-08-30 when the electricity call site was repaired to `or "fixed"` and this line
    was not. For eight days this block published `resolved_tariff_type: null` and
    `the_guard_admits_it: false` for 137 electricity legs the builder labels `fixed` and the guard
    admits -- while `product_not_upliftable_by_tariff_type`, a few keys away in the same artefact,
    measured 158 unlabelled refusals and every one of them was gas. A restated spelling is a copy
    of a sentence about the world, and this file's own `product_gate_refusal` sibling exists
    because the last copy of a sentence about the world went stale the same way.

    KEYED TO THE PROPERTY, NOT TO TODAY'S ANSWER. Nothing here asserts that the found book is
    unlabelled. `a_found_accounts_opening_product_is_upliftable` is DERIVED, and it turns True the
    moment one won or drawn electricity record resolves to an upliftable type -- which is the
    only shape in which this block can report that the world got better rather than going red
    for it. What it does NOT license is the converse: True says the opening product is admitted,
    never that the account's later terms reach the arm.

    R12: diagnostic. The counts are not a target and this is not a cue to relax
    `UPLIFTABLE_TARIFF_TYPES` so the found book gets counted.
    """
    from simulation.run_phase2b import CUSTOMERS, SUCCESSOR_CUSTOMERS, resolved_tariff_type

    classes = account_class_map()
    _successor_ids = {r["customer_id"] for r in SUCCESSOR_CUSTOMERS}
    census: dict[tuple[str, str, bool, str], int] = collections.Counter()
    # Whether each billing account's legs agree that a product was DECIDED for them. Two legs of
    # one account minted by two paths can disagree. That disagreement used to be invisible to the
    # arm, because the gas leg was refused one gate earlier at the commodity and only the
    # electricity leg ever reached the product gate. Since 2026-09-07 both legs reach it, so a
    # populated `billing_accounts_whose_legs_disagree_about_labelling` is now a live difference in
    # what the arm prices rather than a latent one.
    key_present_by_account: dict[str, set[bool]] = collections.defaultdict(set)
    reachable: set[str] = set()
    for record in list(CUSTOMERS) + list(SUCCESSOR_CUSTOMERS):
        account = _billing_account_id(record["customer_id"])
        name = classes.get(account, UNCLASSIFIED_ACCOUNT_CLASS)
        present = "tariff_type" in record
        resolved = resolved_tariff_type(
            record, successor=record["customer_id"] in _successor_ids)
        census[(name, record["commodity"], present, resolved)] += 1
        key_present_by_account[account].add(present)
        if (record["commodity"] in UPLIFTABLE_COMMODITIES
                and resolved in UPLIFTABLE_TARIFF_TYPES
                and name in _FOUND_ACCOUNT_CLASSES):
            reachable.add(account)
    disagreeing = sorted(a for a, seen in key_present_by_account.items() if len(seen) > 1)
    return {
        "available": True,
        "what_this_is": (
            "What `run_phase2b.resolved_tariff_type` returns for every leg on the roster this run "
            "bound -- the value that record's OWN schedule builder stamps on every term it emits "
            "-- split by how the account joined the book. This is the INPUT to the arm's product "
            "guard, read off the world's records rather than inferred from which renewals the "
            "run happened to price. The read differs by commodity because the electricity call "
            "site was repaired on 2026-08-30 and the gas one was not; that function is the only "
            "place either spelling exists."),
        "the_guard_this_feeds": (
            "company/crm/customer_profitability.py: UPLIFTABLE_TARIFF_TYPES = {}, applied at "
            "company/pricing/value_based_renewal.renewal_margin_uplift on commodities {!r}."
        ).format(sorted(UPLIFTABLE_TARIFF_TYPES), sorted(UPLIFTABLE_COMMODITIES)),
        "legs": [
            {"account_class": name, "commodity": commodity, "tariff_type_key_present": present,
             "resolved_tariff_type": resolved, "legs": count,
             "the_guard_admits_it": (commodity in UPLIFTABLE_COMMODITIES
                                     and resolved in UPLIFTABLE_TARIFF_TYPES)}
            for (name, commodity, present, resolved), count in sorted(
                census.items(), key=lambda item: str(item[0]))
        ],
        # THE DERIVED VERDICT, and the reason this block is not a control that asserts the model
        # stays bad: it is a reading of the roster that can come back either way.
        #
        # ITS NAME CARRIES ITS UNIT SINCE 2026-09-18, and the rename is the repair. It was
        # `a_found_account_can_reach_the_product_gate` -- a name about the GATE, on a census
        # counted over the RECORD -- and the page's only reader of it concluded from `true` that
        # the gate was not what stood between the found book and being priced, while the same
        # artefact recorded the gate refusing 2,490 of 2,824 TERMS. Renamed rather than deleted so
        # that a reader still on the old spelling fails closed instead of reading the wrong unit
        # in silence; the gate's own unit is answered by `decisions_by_account_class` beside this.
        "a_found_accounts_opening_product_is_upliftable": bool(reachable),
        "found_accounts_whose_opening_product_the_guard_admits": sorted(reachable),
        "billing_accounts_whose_legs_disagree_about_labelling": disagreeing,
        "the_unit_of_this_block": (
            "the RECORD, and specifically the product its own schedule builder stamps on its "
            "OPENING term. NOT the term: every boundary after the opening one is settled by the "
            "household's engagement roll, and a passive roll settles `svt`, which the guard "
            "refuses. Nothing here may be read as what the gate does to the book -- "
            "`decisions_by_account_class` counts that, on the term."),
        "reading": (
            "If `a_found_accounts_opening_product_is_upliftable` is false, no book size prices a "
            "found household: every renewal it offers is refused on the record's shape, which no "
            "number of further households changes. IF IT IS TRUE THAT IS NOT THE CONVERSE -- a "
            "record whose opening product the guard admits can still have every later term "
            "settled onto a product it refuses, which is what this run shows, so read "
            "`decisions_by_account_class` before concluding anything about the gate. The accounts "
            "whose legs DISAGREE are a "
            "separate fact and it stopped being a latent one on 2026-09-07, when gas began "
            "reaching the product gate: a gas leg that CARRIES the key unset now resolves to "
            "`None` where its own electricity leg resolves to `fixed`, so one account is priced "
            "on one fuel and refused on the other for a reason that is a record shape rather "
            "than a product. A gas leg that OMITS the key still takes the `\"fixed\"` default "
            "and is priced as a product the world never decided for it."),
    }


def funnel_by_account_class(log: list[dict]) -> dict:
    """The same funnel, split by whether the company was FOUNDED with the account or WON it.

    WHY THIS EXISTS (2026-08-30). The funnel could say where 1,349 unpriced renewals went and
    could not say WHOSE they were. The arm priced 20 renewals across 10 accounts and every one of
    them is a hand-authored founder account -- `C1 ... C9` plus the `C1_2` successor -- while the
    90 accounts the acquisition funnel has won and the 69 the curriculum drew have never had a
    single renewal reach the arm. A stage total cannot show that: `product_not_upliftable = 662`
    and `priced = 20` are true of the book as a whole and say nothing about which population sits
    behind each, so the enterprise-value claim -- that the advantage comes from inference over
    the customers the method FINDS -- was unfalsifiable from this artefact.

    R12: a diagnostic. No class's count is a target, and specifically this is not a cue to relax
    the product guard so the won book gets counted.
    """
    classes = account_class_map()
    buckets: dict[str, dict] = {}
    for row in log:
        account = row.get("customer_id")
        bucket = buckets.setdefault(
            classes.get(account, UNCLASSIFIED_ACCOUNT_CLASS),
            {"renewals": 0, "accounts": set(), "priced_accounts": set(),
             "stages": collections.Counter()})
        bucket["renewals"] += 1
        bucket["accounts"].add(account)
        bucket["stages"][row.get("stage")] += 1
        if row.get("stage") == STAGE_PRICED:
            bucket["priced_accounts"].add(account)
    priced_by_class = {
        name: sorted(bucket["priced_accounts"]) for name, bucket in buckets.items()}
    return {
        "available": True,
        "what_this_is": (
            "The renewal funnel split by how each billing account joined the book, from the "
            "world's own `acquisition_type` rather than from the shape of its id. The stage "
            "totals beside this block are true of the book as a whole and cannot say WHOSE "
            "renewals they are."),
        "classes": {
            name: {
                "renewals_the_world_offered": bucket["renewals"],
                "accounts": len(bucket["accounts"]),
                "priced": bucket["stages"].get(STAGE_PRICED, 0),
                "priced_share_of_its_own_renewals": (
                    round(bucket["stages"].get(STAGE_PRICED, 0) / bucket["renewals"], 4)
                    if bucket["renewals"] else None),
                "stages": {stage: bucket["stages"].get(stage, 0) for stage in FUNNEL_STAGES},
            }
            for name, bucket in sorted(buckets.items())
        },
        "priced_accounts_by_class": {
            name: accounts for name, accounts in sorted(priced_by_class.items())},
        # THE ONE NUMBER THE ENTERPRISE-VALUE CLAIM TURNS ON, published as a count so a reader
        # does not have to sum a dict to find out that it is zero.
        "accounts_the_company_won_or_drew_that_the_arm_priced": sum(
            len(accounts) for name, accounts in priced_by_class.items()
            if name in _FOUND_ACCOUNT_CLASSES),
        "reading": (
            "The mission says the value comes from inference over the individual customers the "
            "method FINDS. A run in which every priced renewal belongs to a founder account has "
            "not tested that claim at all, whatever its headline says."),
    }


def renewal_funnel(result: dict, arm_label: str) -> dict:
    """Every renewal the world offered this arm, and the stage each one stopped at.

    THE DENOMINATOR OF THE HEADLINE, and until 2026-08-28 no artefact carried one. The A/B
    published `decision_shape.priced` = 25 against a book of 210 billing accounts settled in the
    window, and nothing in the file could distinguish "the world offered 25 renewals" from "the
    world offered 1,251 and 1,226 of them were refused by a guard" -- the arm's eligibility guards
    return a 0.0 uplift and the chain logged nothing at all for a renewal it did not price, so a
    missing log line meant three different things at once. R15's fail-silent pattern applied to a
    POPULATION: the reader cannot tell a small experiment from a large one.

    Read off `phase2b.value_arm_funnel_log`, which the rate chain writes ONE row into per call of
    `decide_renewal_rate` -- unconditionally, before the priced/declined branch, so no renewal can
    reach the funnel by one path and miss it by another. The stage keys come from the arm adapter
    (`FUNNEL_STAGES`), never re-derived here: a counter carrying its own copy of the eligibility
    rule is how a funnel comes to report a population its subject does not have.

    `available: False` for a run predating the log rather than a reconstructed count. A funnel
    rebuilt from `basis_risk_terms` plus a guess at each term's product would pass silently on a
    run whose guards had moved, which is precisely the failure this block exists to make loud.

    R12: a diagnostic. Nothing here is a target and no stage count is a thing to improve.
    """
    log = (result.get("phase2b") or {}).get("value_arm_funnel_log")
    if not isinstance(log, list) or not log:
        return {
            "available": False,
            "reason": (
                "this run carries no `value_arm_funnel_log`. The chain has written one since "
                "2026-08-28; a run without it predates the instrumentation and its denominator "
                "is NOT reconstructed here -- see this function's docstring."),
        }
    counts = collections.Counter(row.get("stage") for row in log)
    # Bound once: the per-class stage counts are read twice below -- published as themselves, and
    # again as the input to the per-TERM decision population. A second call would be a second
    # `account_class_map()` and therefore a second roster read.
    by_class = funnel_by_account_class(log)
    unknown = sorted(str(s) for s in counts if s not in FUNNEL_STAGES)
    # The one stage whose count is a finding rather than a fact, so it is broken out by the value
    # that caused it. "Six accounts on a variable tariff" and "213 accounts whose product was
    # never labelled" are the same integer and opposite conclusions.
    product_values = collections.Counter(
        repr(row.get("tariff_type")) for row in log
        if row.get("stage") == "product_not_upliftable")
    reached = len(log)
    priced = counts.get(STAGE_PRICED, 0)
    return {
        "available": True,
        "arm": arm_label,
        "what_this_is": (
            "One row per renewal the rate chain saw on this arm, grouped by the stage it stopped "
            "at. `renewals_the_world_offered` is every call of `decide_renewal_rate` "
            "(simulation/run_phase2b.py, inside the chronological term loop) and is therefore "
            "already NET of two world-side exclusions the chain never sees: a term belonging to "
            "an account that had already churned, and a successor term not yet activated by a "
            "home-move win. Both are `continue`s above the call."),
        "renewals_the_world_offered": reached,
        "reached_the_arm_with_an_arm_set": reached - counts.get("control_arm_no_writer", 0),
        "priced": priced,
        "declined": counts.get(STAGE_DECLINED, 0),
        # THE OLD RATIO, KEPT AND NO LONGER THE REACH CLAIM. Its denominator is every TERM
        # BOUNDARY, including the two thirds of a domestic book whose "boundary" is a price-cap
        # revision at which no rate is struck and no offer made. A renewal count over a
        # term-boundary count is two correct figures whose ratio is not a quantity, and it was
        # published as the method's coverage until 2026-09-07. `decisions_that_existed` beside it is
        # the denominator of any claim about the METHOD; this one is the book's product mix.
        "priced_share_of_renewals_offered": round(priced / reached, 4) if reached else None,
        # THE DROP AT EACH STAGE, in the order the guards fire, each with the count that stopped
        # there and what stopping there means.
        "stages": [
            {
                "stage": stage,
                "count": counts.get(stage, 0),
                "share_of_renewals_offered": (
                    round(counts.get(stage, 0) / reached, 4) if reached else None),
                "means": FUNNEL_STAGE_MEANINGS[stage],
            }
            for stage in FUNNEL_STAGES
        ],
        # Broken out because this stage's count is the artefact's biggest single drop and its
        # MEANING depends entirely on which products are behind it.
        "product_not_upliftable_by_tariff_type": dict(sorted(product_values.items())),
        # THE POPULATION A REACH CLAIM MAY DIVIDE BY, derived from the stage counts above rather
        # than asserted. Written into the artefact so a run carries its own answer, and DERIVED
        # AGAIN at publication time by the same function, because the page renders artefacts
        # weeks old and a denominator that only exists in new runs reaches no reader.
        "decisions_that_existed": decisions_that_existed({
            "stages": [{"stage": stage, "count": counts.get(stage, 0)}
                       for stage in FUNNEL_STAGES],
            "renewals_the_world_offered": reached,
            "priced_share_of_renewals_offered": (
                round(priced / reached, 4) if reached else None),
            "product_not_upliftable_by_tariff_type": dict(sorted(product_values.items())),
        }),
        "accounts_the_arm_priced": sorted({
            row.get("customer_id") for row in log if row.get("stage") == STAGE_PRICED}),
        "accounts_the_world_offered_a_renewal": len({row.get("customer_id") for row in log}),
        # WHOSE renewals these are. A stage total is true of the book as a whole and cannot
        # distinguish "the method reaches a small share of every customer" from "the method
        # reaches the founding customers and none of the ones the company won".
        "by_account_class": by_class,
        # WHAT THAT MEANS, ON THE GUARD'S OWN UNIT -- the TERM. Derived from the per-class stage
        # counts above rather than asserted, and DERIVED AGAIN at publication time by the same
        # function, for the reason `decisions_that_existed` above records. Until 2026-09-18 the
        # only per-class reading of the product gate on this block was the RECORD-unit census
        # below, and a reader who took its verdict for the gate's was told the gate is not what
        # stands between the found book and being priced -- while this same artefact recorded the
        # gate stopping 88% of the terms the world offered.
        "decisions_by_account_class": decisions_by_account_class({
            "by_account_class": by_class,
            "product_not_upliftable_by_tariff_type": dict(sorted(product_values.items())),
        }),
        # WHY, and it is the roster rather than the run -- ON THE RECORD'S UNIT, which is NOT the
        # guard's. `by_account_class` above can only say that no found account was priced in THIS
        # run; this says what product the world stamped on each record's OPENING term. Its verdict
        # field is named for that unit and must not be read as the gate's: see the block above.
        "product_label_by_account_class": product_label_by_account_class(),
        # A stage this module does not know about means the adapter grew a guard and this block
        # did not follow it. Named rather than folded into an "other" bucket.
        "unrecognised_stages": unknown,
        "reading": (
            "Read `priced_share_of_renewals_offered` before any per-decision claim in this file. "
            "The stages are the arm's OWN eligibility rule, so a large drop is not automatically "
            "a defect. WHAT THE DROP AT `product_not_upliftable` MEANS IS READ OFF "
            "`product_not_upliftable_by_tariff_type` AND IS NOT ASSERTED HERE -- this paragraph "
            "used to explain it as terms carrying `None` for want of a standard-variable product, "
            "and went on saying so after that product shipped on 2026-08-30 while the breakdown "
            "in this same block said otherwise. "
            "SO THE SMALL PRICED SURFACE IS MARKET STRUCTURE, NOT PLUMBING, and that claim does "
            "NOT depend on which products the gate refused today: only a household on a fixed "
            "deal has a struck renewal rate that any arm can move, roughly a third of a domestic "
            "book is on one at any moment, and the rest of it has no renewal decision to price at "
            "all. This instrument's power ceiling is a fact about how much of a domestic book "
            "per-customer renewal pricing can legitimately reach, and it gets SMALLER as a share "
            "of the book as the world's product mix gets more honest, not bigger. R12: "
            "diagnostic, never a target, and specifically NOT a cue to relax a guard so the "
            "experiment gets a bigger n."
        ),
    }


def decision_population(funnels: dict[str, dict]) -> dict:
    """The arms' denominators, side by side, with the mechanism that makes them differ.

    WHY THIS SITS BESIDE THE ADVANTAGE. `arm_identity` guards the POLICY fields -- it fails if the
    two arms differ in anything but `renewal_margin_arm` -- and nothing guarded the decision
    POPULATION. On the 2026-08-27 three-arm run the value arm priced 25 renewals and the level arm
    priced 34, a 36% larger denominator for an arm whose whole design is to price EXACTLY the
    renewals the value arm prices (`renewal_margin_uplift` deliberately does not return early for
    `FLAT_AT_LEVEL`, so it passes every guard the value arm passes). A reader taking a per-decision
    figure from one arm and comparing it with the other is then dividing two different books.

    THERE ARE TWO MECHANISMS AND THIS DOCSTRING NAMED ONLY THE FLATTERING ONE UNTIL 2026-09-18.

    The one it named is SEQUENTIAL-A/B ROSTER DIVERGENCE, and it is legitimate: different prices
    cause different churn, a churned account's remaining terms are skipped by the world before the
    chain is ever called, and so an account that leaves in year two removes every renewal it would
    have presented in years three onward. The eligible pool is small enough that one early
    departure moves the denominator by several decisions. That is not a defect to fix -- suppressing
    it would mean pricing renewals for customers who left.

    The one it did not name owned 65 of the 66-renewal gap on the last published run: THE VALUE
    ARM'S OWN REFUSALS. `decide_margin` filtered its candidates through the churn model's support
    bound and could return nothing, while `FLAT_AT_LEVEL` applied no support bound at all and could
    never decline -- so the level arm priced every renewal the value arm walked away from, and the
    level-arm margin on those renewals landed inside `level_vs_selection.selection_gbp` with a
    negative sign. That was a defect in the ARM and it was fixed there, not described here: since
    2026-09-18 both arms refuse at one frontier (`value_based_renewal._no_lawful_predictable_offer`,
    raised from both branches), so a gap this block still reports is the roster half alone and
    `reconciliation` is the arithmetic that says so rather than the sentence asserting it.

    A RUN PREDATING THAT FIX STILL READS CORRECTLY HERE, which is why the split is derived per run
    and not written down: `the_mechanism` below reads `reconciliation` and names whichever half
    actually owns the gap on the run in hand.

    R12: a diagnostic. The denominators are not to be equalised.
    """
    available = {k: f for k, f in funnels.items() if f.get("available")}
    if len(available) < 2:
        return {
            "available": False,
            "reason": (
                "fewer than two arms carry a funnel, so there are no denominators to compare. "
                "A single arm's count is published in its own `renewal_funnel` block."),
        }
    per_arm = {
        arm: {
            "renewals_the_world_offered": f["renewals_the_world_offered"],
            "priced": f["priced"],
            "declined": f["declined"],
            "accounts_priced": len(f["accounts_the_arm_priced"]),
        }
        for arm, f in available.items()
    }
    priced = {arm: v["priced"] for arm, v in per_arm.items()}
    deciding = {arm: v for arm, v in priced.items() if v}
    spread = (max(deciding.values()) - min(deciding.values())) if len(deciding) > 1 else 0
    smallest = min(deciding.values()) if deciding else 0
    reconciliation = _denominator_reconciliation(per_arm, deciding, spread)
    declines_own_it = reconciliation.get("declines_are_the_larger_half") is True
    return {
        "available": True,
        "per_arm": per_arm,
        "priced_by_arm": priced,
        "largest_denominator_difference": spread,
        "difference_as_share_of_the_smaller": (
            round(spread / smallest, 4) if smallest else None),
        # WHAT THE GAP IS MADE OF, split before it is explained. Until 2026-09-18 the two prose
        # fields below asserted roster divergence as THE mechanism and this block published no
        # arithmetic against that claim -- while on every three-arm run ever recorded the value
        # arm DECLINED 63-65 renewals and the level arm declined zero, which is 96%+ of the gap
        # and is the arm's own refusal rather than the world's churn. The sentences are now
        # DERIVED from this split instead of asserting one of its two terms.
        "reconciliation": reconciliation,
        # THE PROPERTY THE RESIDUAL NEEDS, AS A BOOLEAN, so a reader does not have to infer it
        # from three integers and a paragraph. Keyed to the property and NOT to today's counts:
        # it does not ask whether the denominators are EQUAL -- across a sequential A/B they
        # cannot be, because a different price makes a different roster and that difference is
        # the effect being measured -- it asks whether either arm REFUSED a renewal the other
        # priced, which is the only half of the gap that puts one arm's margin in the residual
        # with no counterpart. Fail-closed: `None` when the split could not be formed at all.
        "same_priced_population": _same_priced_population(reconciliation, deciding),
        "the_mechanism": (
            (
                "THE SMALLER ARM'S OWN REFUSALS, not roster divergence. {declines} of the "
                "{gap}-renewal gap are renewals `{small}` SAW and DECLINED while `{large}` "
                "priced them -- those customers had not left, the arm met them and refused. "
                "That is the pre-2026-09-18 arm: `decide_margin` filtered candidate margins "
                "through the lawful ceiling AND the churn model's support bound and raised "
                "`MarginDecisionUnavailable` when none survived, while `FLAT_AT_LEVEL` clamped to "
                "the lawful ceiling and applied no support bound at all, so it could never "
                "decline. A clamp always yields a price and a filter can yield nothing. Both arms "
                "now refuse at one frontier, so a run showing this split is either a run made "
                "before that landed or evidence the fix did not take -- check "
                "`declined_renewals.level_arm_priced_the_same_renewal`, which is the roster of "
                "exactly these renewals and must be 0 on a current tree."
            ).format(declines=reconciliation.get("explained_by_declines"),
                     gap=spread,
                     small=reconciliation.get("smaller_denominator_arm"),
                     large=reconciliation.get("larger_denominator_arm"))
            if declines_own_it else
            "Sequential A/B roster divergence. The arms are identical in eligibility -- "
            "`renewal_margin_uplift` passes `flat_at_level` through every guard the value arm "
            "passes, so neither arm can see a renewal the other cannot. They differ in WHICH "
            "renewals still exist: a different price changes who churns, `run_phase2b` skips "
            "every remaining term of a churned billing account before the rate chain is called, "
            "and an account that leaves early therefore removes all of its later renewals from "
            "that arm's denominator. `churn_roster_diff` names the accounts. "
            "`reconciliation` above is the evidence for this sentence: the declines do NOT own "
            "the gap on this run."),
        "what_a_reader_must_not_do": (
            "Do not take a per-decision figure from one arm and compare it with a per-decision "
            "figure from another: the denominators above are different books, not the same book "
            "measured twice. "
            + (
                "AND DO NOT READ `level_vs_selection.selection_gbp` AS THE WORTH OF THE "
                "CHOOSING ON THIS RUN. It differences an advantage earned over the smaller "
                "priced population against one earned over the larger, so the larger arm's whole "
                "margin on the declined renewals lands in the residual with a negative sign. "
                "That residual is the worth of the choosing on the shared population MINUS a "
                "structural population gap, and the two are not separated anywhere yet. Arm-level "
                "totals still carry the ROSTER difference legitimately -- that is the effect "
                "being measured -- but they also carry the DECLINES, which are the arm's own "
                "decision and not the world's."
                if declines_own_it else
                "Arm-level totals (net margin, treasury, enterprise value) ARE comparable -- "
                "they are sums over the whole run and carry the roster difference inside them, "
                "which is the effect being measured. THAT LICENCE RESTS ON "
                "`same_priced_population` ABOVE AND ON NOTHING ELSE. It did not hold before "
                "2026-09-18, when only the value arm was bounded by the churn model's support "
                "frontier and the level arm priced every renewal the value arm refused; read "
                "that field before taking this sentence.")),
        "why_this_is_not_a_defect": (
            (
                "IT MAY WELL BE ONE, and this block no longer says otherwise. It used to read "
                "'equalising the denominators would mean pricing renewals for customers who had "
                "already left' -- true of the roster half, false of the {declines} declines, "
                "which are renewals both arms reached. Equalising THERE does not mean pricing "
                "departed customers; it means `{large}` should decline them too, or the residual "
                "must exclude them. Which of those is right is a director-visible change to a "
                "published headline and is not decided here. R12: diagnostic, never a target."
            ).format(declines=reconciliation.get("explained_by_declines"),
                     large=reconciliation.get("larger_denominator_arm"))
            if declines_own_it else
            "Equalising the denominators would mean pricing renewals for customers who had "
            "already left, which is not a world any supplier operates in. The difference is the "
            "measurement, not noise in it. AND THAT DEFENCE IS ONLY AVAILABLE BECAUSE THE OTHER "
            "HALF WAS FIXED RATHER THAN ARGUED AWAY: until 2026-09-18 it was also made of "
            "renewals one arm refused and the other priced, which are not departed customers at "
            "all. Both arms refuse at one frontier now, so what is left is the roster and this "
            "sentence is true of it. R12: diagnostic, never a target."),
    }


def _same_priced_population(reconciliation: dict, deciding: dict) -> dict:
    """Did either arm REFUSE a renewal the other priced? The residual's one precondition.

    WHY NOT `value.priced == level.priced`, which is the obvious form and the wrong one. Two arms
    of a sequential A/B run two different worlds: a different price causes a different churn, and
    an account that leaves early takes every later renewal it would have presented with it. The
    denominators are therefore expected to differ and MUST be allowed to -- that difference is the
    effect under measurement. A control pinned to integer equality would go red on a correct run
    and could only be satisfied by suppressing the thing being measured.

    What breaks `level_vs_selection.selection_gbp` is narrower and is entirely inside the arms'
    own behaviour: a renewal BOTH arms reached, one priced and the other refused. That margin has
    no counterpart on the other side, so it lands in the residual with a sign nobody intended.
    `explained_by_declines` counts exactly those, net, and this reads it.

    FAIL-CLOSED. No split (one arm, or no gap to split) is reported as `None` with the reason,
    never as a quiet `True` -- an absent denominator gap is not evidence the frontier is shared.
    """
    if not reconciliation.get("available"):
        # THE TWO UNAVAILABLE CASES ARE OPPOSITE ANSWERS and `_denominator_reconciliation` returns
        # one string for both, so they are re-derived here rather than read off that sentence. A
        # substring match on it would have answered "yes, same population" for a run with only one
        # arm -- R15 fail-open, in the guard's own reading of its input.
        if len(deciding) < 2:
            return {"answer": None,
                    "why": ("fewer than two arms priced anything, so there are no two populations "
                            "to compare. Unanswered, not answered yes.")}
        return {
            "answer": True,
            "net_refusals_of_renewals_the_other_arm_priced": 0,
            "why": ("the arms' priced denominators agree exactly, so no net renewal was refused "
                    "by one and priced by the other."),
        }
    declines = reconciliation.get("explained_by_declines")
    if not isinstance(declines, int):
        return {"answer": None,
                "why": "`explained_by_declines` is not a count on this run, so the split is unread."}
    return {
        "answer": declines == 0,
        "net_refusals_of_renewals_the_other_arm_priced": declines,
        # A NET COUNT, AND IT SAYS SO. Five refusals each way net to zero, so this is the cheap
        # reading and not the last word; the roster-level answer is
        # `declined_renewals.level_arm_priced_the_same_renewal`, which joins renewal by renewal.
        "why": (
            "no net renewal was refused by one arm and priced by the other; the whole of the "
            "{gap}-renewal gap is roster divergence, which is the effect being measured and not "
            "a population the residual is taken over twice. This is a NET count -- the "
            "renewal-by-renewal answer is `declined_renewals.level_arm_priced_the_same_renewal`."
            if declines == 0 else
            "`{small}` refused {declines} renewals `{large}` priced. The residual "
            "`level_vs_selection.selection_gbp` is taken over two different books and carries "
            "`{large}`'s whole margin on those renewals with a sign nobody chose."
        ).format(gap=reconciliation.get("gap"), declines=declines,
                 small=reconciliation.get("smaller_denominator_arm"),
                 large=reconciliation.get("larger_denominator_arm")),
    }


def _denominator_reconciliation(per_arm: dict, deciding: dict, spread: int) -> dict:
    """Split the priced-denominator gap into the arm's own refusals and the world's churn.

    TWO ARMS CAN DIFFER IN n FOR TWO COMPLETELY DIFFERENT REASONS and only one of them is
    legitimate. A renewal that does not exist on an arm because the account churned earlier is
    the world answering; a renewal the arm SAW and DECLINED is the arm answering. Both shrink a
    denominator and they are opposite facts about the experiment.

    THE ARITHMETIC IS THE POINT and it is published rather than described: the gap, the net extra
    declines taken by the arm with the smaller denominator, and the residual. A reader who
    distrusts the sentence `decision_population` composes can check it against these three
    integers, which is exactly what nobody could do before 2026-09-18 -- the block asserted
    roster divergence and carried no number that could contradict it.

    `declines_are_the_larger_half` is deliberately a strict majority test on the COUNT and not on
    money: this block has no volume and therefore no pounds, and a share-of-money claim here
    would be a rate multiplied by a volume it does not hold. See `declined_renewals`.
    """
    if len(deciding) < 2 or not spread:
        return {
            "available": False,
            "reason": (
                "fewer than two arms priced anything, or their denominators agree, so there is "
                "no gap to split."),
        }
    larger = max(deciding, key=lambda a: deciding[a])
    smaller = min(deciding, key=lambda a: deciding[a])
    declines = per_arm[smaller]["declined"] - per_arm[larger]["declined"]
    residual = spread - declines
    return {
        "available": True,
        "larger_denominator_arm": larger,
        "smaller_denominator_arm": smaller,
        "gap": spread,
        # THE ARM'S OWN ANSWER. Net, so an arm that also declines does not get charged twice.
        "explained_by_declines": declines,
        "explained_by_roster_or_stage_divergence": residual,
        "declines_share_of_the_gap": round(declines / spread, 4) if spread else None,
        "declines_are_the_larger_half": declines * 2 > spread,
        "declined_by_arm": {arm: v["declined"] for arm, v in per_arm.items()},
        "what_each_term_counts": (
            "`explained_by_declines` counts RENEWALS BOTH ARMS REACHED and one arm refused -- "
            "the arm's own decision. `explained_by_roster_or_stage_divergence` is everything "
            "else: renewals that existed on one arm's book and not the other's, because a "
            "different price caused a different churn, plus any stage the two arms stopped at "
            "differently. Neither is a pounds figure and neither may be multiplied by a "
            "per-renewal average from the other population."),
    }


def declined_renewals(value: dict, level: dict | None) -> dict:
    """NAME the renewals the value arm refused, and say what the level arm did with each.

    THE QUESTION THIS EXISTS TO ANSWER is the director's: "which customers does the selection leg
    lose on". Until 2026-09-18 it was unanswerable from any file on this machine. The chain writes
    one entry per decline (`company/pricing/renewal_rate_chain.py`, `declined: True`), the runner
    COUNTED them in `arm_decision_shape` and threw the rows away, and no artefact -- not the
    three-arm runs, not the floors, not the 28MB run logs -- carried a single declined account id.
    The answer had to be given as a population ("the 64 it never priced") because the roster did
    not exist anywhere to be read.

    WHY IT IS JOINED TO THE LEVEL ARM AND NOT PUBLISHED ALONE. `selection_gbp` differences an
    advantage earned over the renewals the value arm priced against one earned over the renewals
    the LEVEL arm priced, and until 2026-09-18 those populations were not the same:
    `decide_margin` FILTERED through the lawful ceiling and the churn model's support bound and
    could return nothing, while `FLAT_AT_LEVEL` CLAMPED to the ceiling and priced everything it
    reached. The level arm's margin on a renewal the value arm declined therefore sat inside
    `level_advantage_gbp`, was absent from `value_advantage_gbp`, and landed in the published
    residual with a negative sign. This block is the roster of exactly those renewals, with what
    the level arm charged on each.

    IT IS NOW A CONTROL AND NOT ONLY A ROSTER. Both arms refuse at one frontier
    (`value_based_renewal._no_lawful_predictable_offer`, raised from both branches), so on a
    current tree `level_arm_priced_the_same_renewal` must be **0**: a renewal the value arm
    declined is one the level arm declined too, and the join finds no match. Non-zero is either a
    run made before that landed or evidence the shared frontier does not hold, and
    `decision_population.same_priced_population` is the same finding as a boolean.

    THERE IS NO POUNDS FIGURE HERE AND THAT IS NOT AN OMISSION. The entry carries
    `chosen_margin_gbp_per_mwh` -- a RATE -- and no term volume. Money needs both. A pounds total
    formed here would be a rate multiplied by a volume this block does not hold, or worse, by a
    per-renewal average taken over the OTHER population, which is this project's own
    divide-two-different-things defect wearing a decomposition's clothes. What it would take to
    close that is named in `money_unavailable_because` rather than estimated.

    R12: a diagnostic. The decline count is not a thing to drive to zero -- an arm that cannot
    form a defensible view SHOULD refuse, and the first ten-year A/B died proving such renewals
    exist.
    """
    log = ((value or {}).get("phase2b") or {}).get("value_arm_log")
    if not isinstance(log, list):
        return {
            "available": False,
            "reason": (
                "this run carries no `value_arm_log`, so its declines were never recorded. A run "
                "predating the log is NOT reconstructed here -- a roster rebuilt by re-deriving "
                "which renewals `decide_margin` would refuse today would be this tree's answer "
                "to a question about that tree's."),
        }
    declined = [e for e in log if isinstance(e, dict) and e.get("declined")]
    if not declined:
        return {
            "available": True,
            "declined": 0,
            "note": (
                "the value arm declined no renewal on this run. The denominator gap in "
                "`decision_population`, if any, is roster divergence and nothing else."),
        }
    level_log = ((level or {}).get("phase2b") or {}).get("value_arm_log")
    # THE JOIN KEY IS THE RENEWAL, not the account. One account presents several terms and the
    # arms can agree on one and differ on the next, so keying on `customer_id` alone would
    # silently match a decline in 2021 to a price struck in 2023.
    level_priced = {
        (e.get("customer_id"), e.get("commodity"), e.get("term_start")): e
        for e in (level_log or [])
        if isinstance(e, dict) and not e.get("declined")
    } if isinstance(level_log, list) else None
    # AND THE LEVEL ARM'S OWN REFUSALS, which did not exist as a category before 2026-09-18.
    # Without this set a renewal the level arm REFUSED and one it never SAW are the same `False`,
    # and the two are opposite readings of whether the shared frontier holds.
    level_declined = {
        (e.get("customer_id"), e.get("commodity"), e.get("term_start"))
        for e in (level_log or [])
        if isinstance(e, dict) and e.get("declined")
    } if isinstance(level_log, list) else None
    rows = []
    for entry in declined:
        key = (entry.get("customer_id"), entry.get("commodity"), entry.get("term_start"))
        row = {
            "account": entry.get("customer_id"),
            "commodity": entry.get("commodity"),
            "term_start": entry.get("term_start"),
            "reason": entry.get("reason"),
            "unit_rate_unchanged_gbp_per_mwh": entry.get("unit_rate_unchanged"),
        }
        match = level_priced.get(key) if level_priced is not None else None
        if match is not None:
            row["level_arm_priced_this_renewal"] = True
            row["level_arm_margin_gbp_per_mwh"] = match.get("chosen_margin_gbp_per_mwh")
            row["level_arm_uplift_gbp_per_mwh"] = match.get("uplift_gbp_per_mwh")
            row["level_arm_current_rate_gbp_per_mwh"] = match.get(
                "company_current_rate_gbp_per_mwh")
            row["level_arm_offered_rate_gbp_per_mwh"] = match.get("offered_rate_gbp_per_mwh")
            row["level_arm_rate_increase_pct"] = match.get("rate_increase_pct")
        elif level_priced is None:
            row["level_arm_priced_this_renewal"] = None
            row["level_arm_declined_this_renewal"] = None
        else:
            # TWO DIFFERENT FACTS WEAR THIS `False` and the difference is the whole point of
            # the block. Before 2026-09-18 the level arm could not decline at all, so a miss could
            # only mean the renewal did not exist on its book -- the roster half of the gap
            # showing up inside the decline roster. It can now also mean the level arm refused the
            # same renewal at the same frontier, which is the fix working. `level_arm_declined`
            # below separates them rather than leaving the reader to guess.
            row["level_arm_priced_this_renewal"] = False
            row["level_arm_declined_this_renewal"] = key in level_declined
        rows.append(row)
    matched = [r for r in rows if r.get("level_arm_priced_this_renewal") is True]
    reasons = collections.Counter(
        str(e.get("reason")) for e in declined)
    return {
        "available": True,
        "declined": len(declined),
        "distinct_accounts_declined": len({r["account"] for r in rows}),
        "by_reason": dict(sorted(reasons.items())),
        "level_arm_priced_the_same_renewal": (
            len(matched) if level_priced is not None else None),
        # THE FIX, COUNTED. Renewals the value arm declined that the level arm ALSO declined --
        # the two arms meeting the same renewal and giving the same answer. The complement of
        # this and `level_arm_priced_the_same_renewal` inside `declined` is the roster half:
        # renewals that never existed on the level arm's book.
        "level_arm_declined_the_same_renewal": (
            sum(1 for r in rows if r.get("level_arm_declined_this_renewal") is True)
            if level_declined is not None else None),
        "level_arm_join_unavailable_because": (
            None if level_priced is not None else
            "this run has no level arm, so there is nothing to join against. Run with "
            "`--level-arm`."),
        "renewals": rows,
        # THE HONEST None. See this function's docstring: a rate is not money.
        "money_unavailable_because": (
            "no pounds figure is formed here. `level_arm_margin_gbp_per_mwh` is a RATE and the "
            "entry carries no term volume, so what the level arm actually EARNED on these "
            "renewals cannot be computed from this log. Closing it needs the term's settled "
            "volume on the entry -- a change to the chain's writer, not to this block -- after "
            "which the sum over `renewals` is the exact structural offset currently sitting "
            "inside `level_vs_selection.selection_gbp` with a negative sign."),
        "what_this_is_not": (
            "NOT a list of customers the arm priced badly. These are renewals it refused to "
            "price at all, because no candidate margin survived both the lawful ceiling and the "
            "churn model's support bound. Whether refusing was RIGHT is not answered here and "
            "cannot be: the counterfactual margin does not exist on this arm. What it answers "
            "is whether the two arms still fail to share these renewals -- since 2026-09-18 both "
            "refuse at one frontier, so `level_arm_priced_the_same_renewal` is 0 on a current "
            "tree and this roster names renewals BOTH arms walked away from."),
    }


def bound_attribution(control: dict, value: dict) -> dict:
    """WHO CHOSE the arm's prices -- the customer, or a bound -- and where the money sits.

    THE HEADLINE SECTION, and the thing `decision_shape` could report but not say. That block
    counts `ceiling_bound` and `extrapolation_bound` honestly and leaves them among fourteen
    other integers, so an artefact in which the lawful price cap set the margin on half the
    arm's answers reads exactly like one in which it set none of them.

    "The advantage must come from INFERENCE, never ACCESS" fails just as completely when the
    advantage comes from a BOUND. A margin set by the ceiling is a margin the arm did not
    choose: lift the ceiling and it would have gone higher, which is precisely what
    `decide_margin` records `ceiling_bound` to answer -- *"DID THE BOUND ACTUALLY DECIDE?
    Answered by asking what the arm would have chosen with the bound lifted, because there is
    no other way to answer it."* This section carries that per-decision answer up to the
    headline and puts the realised money beside it.

    TWO BOUNDS, NAMED APART, because they are opposite findings. The CEILING is the Ofgem
    domestic cap -- an external, lawful constraint a real supplier really has, and a price
    pinned to it says the company's beliefs did not bite before the law did. The SUPPORT bound
    is `max_supported_rate_increase_pct()` -- the frontier of what the churn model has evidence
    for, which is this company's own ignorance and not a fact about the world.

    THE MONEY, not only the count. A bound that decided many cheap answers and no expensive
    ones is a footnote; one that decided the three accounts carrying the delta is the headline.
    Attribution is by BILLING ACCOUNT because that is the unit the realised margin is summed on,
    and an account is counted as bound-decided if ANY of its renewals was -- deliberately the
    inclusive reading, since a single capped renewal fixes the rate that account then pays for
    a whole term.
    """
    log = [e for e in ((value.get("phase2b") or {}).get("value_arm_log") or [])
           if not e.get("declined")]
    if not log:
        return {
            "available": False,
            "why_not": (
                "this arm priced no renewal, so there is no answer to attribute. Expected for "
                "the control arm; on the value arm it means the writer never fired, and "
                "`decision_shape` says the same thing."
            ),
        }

    ceiling = [e for e in log if e.get("ceiling_bound")]
    #: SUPPORT-ONLY, so the two counts do not double-count a decision both bounds reached. The
    #: ceiling is named first because it is the binding one when both apply: the company may
    #: not offer above it whatever its model believes.
    support = [e for e in log if e.get("extrapolation_bound") and not e.get("ceiling_bound")]
    bound_decided = ceiling + support
    freely_chosen = [e for e in log
                     if not e.get("ceiling_bound") and not e.get("extrapolation_bound")]

    def _median(entries: list[dict]) -> float | None:
        margins = sorted(e["chosen_margin_gbp_per_mwh"] for e in entries)
        return round(margins[len(margins) // 2], 2) if margins else None

    control_book, _ = _lifetime_by_billing_account(control)
    value_book, basis = _lifetime_by_billing_account(value)
    bound_accounts = {_billing_account_id(e["customer_id"]) for e in bound_decided
                      if isinstance(e.get("customer_id"), str)}
    net_on_bound = net_elsewhere = abs_on_bound = abs_elsewhere = 0.0
    for account_id in set(control_book) | set(value_book):
        c = (control_book.get(account_id) or {}).get("total")
        v = (value_book.get(account_id) or {}).get("total")
        if c is None and v is None:
            continue
        delta = (v or 0.0) - (c or 0.0)
        if account_id in bound_accounts:
            net_on_bound += delta
            abs_on_bound += abs(delta)
        else:
            net_elsewhere += delta
            abs_elsewhere += abs(delta)
    total_abs = abs_on_bound + abs_elsewhere
    share_of_movement = (abs_on_bound / total_abs) if total_abs else None
    share_of_priced = len(bound_decided) / len(log)

    if not bound_decided:
        decided_by = "the customer"
    elif (share_of_priced >= BOUND_DECIDED_HEADLINE_SHARE
          or (share_of_movement or 0.0) >= BOUND_DECIDED_HEADLINE_SHARE):
        decided_by = "a bound"
    else:
        decided_by = "mixed"

    headline = (
        "{bound} of {priced} priced renewals ({pct:.0%}) had their margin set by a bound rather "
        "than by anything about the customer -- {ceiling} by the lawful price cap and {support} "
        "by the frontier of what the churn model has evidence for. Those decisions sit on "
        "{accounts} billing account(s) carrying {money}of the realised margin movement between "
        "the arms. On this run the arm's answers were decided by {verdict}."
    ).format(
        bound=len(bound_decided), priced=len(log), pct=share_of_priced,
        ceiling=len(ceiling), support=len(support), accounts=len(bound_accounts),
        money=("{:.0%} ".format(share_of_movement) if share_of_movement is not None
               else "an unmeasurable share "),
        verdict=decided_by,
    )

    return {
        "available": True,
        #: THE ONE LINE. Computed from the counts above every time, never stored, so it cannot
        #: describe a previous run.
        "headline": headline,
        "decided_by": decided_by,
        "headline_share_threshold": BOUND_DECIDED_HEADLINE_SHARE,
        "priced": len(log),
        "decided_by_the_lawful_ceiling": len(ceiling),
        "decided_by_the_model_support_bound": len(support),
        "chosen_freely": len(freely_chosen),
        "share_of_priced_decided_by_a_bound": round(share_of_priced, 4),
        #: A CROSS-CHECK BETWEEN TWO FIELDS THAT MUST AGREE and are computed independently:
        #: `ceiling_bound` is the shadow-score answer (what would it have chosen with the cap
        #: lifted), `endpoint_side` is where the winner sat in the allowed set. A ceiling-bound
        #: decision that did NOT sit at the ceiling means the search and the shadow score have
        #: come apart, and that is a defect in `decide_margin` rather than a caveat here.
        "ceiling_bound_and_sat_at_that_end": sum(
            1 for e in ceiling if e.get("endpoint_side") == "ceiling"),
        "median_margin_gbp_per_mwh": {
            "decided_by_the_lawful_ceiling": _median(ceiling),
            "decided_by_the_model_support_bound": _median(support),
            "chosen_freely": _median(freely_chosen),
            "control": TARGET_MARGIN_GBP_PER_MWH,
            "what_the_gap_says": (
                "if the ceiling-decided median sits well above the freely-chosen one, the arm "
                "wanted more than the law allows on exactly the customers it was stopped on, "
                "and the cap -- not the churn belief -- is what held the price down."
            ),
        },
        "realised_margin_movement": {
            "margin_basis": basis,
            "billing_accounts_with_a_bound_decided_renewal": len(bound_accounts),
            "net_delta_gbp_on_those_accounts": net_on_bound,
            "net_delta_gbp_elsewhere": net_elsewhere,
            "absolute_movement_gbp_on_those_accounts": abs_on_bound,
            "absolute_movement_gbp_elsewhere": abs_elsewhere,
            "share_of_absolute_movement_on_those_accounts": (
                round(share_of_movement, 4) if share_of_movement is not None else None),
        },
        "what_would_change_this": (
            "NOT moving the ceiling. A price pinned to the Ofgem cap becomes an inference the "
            "moment the company's own belief turns the expected value over BELOW that cap -- "
            "i.e. when the churn model punishes a supplier-specific rise hard enough that the "
            "optimum is interior for a reason about the customer. Any change to that "
            "sensitivity is a fidelity change: it must cite a published source and be decided "
            "blind to what it does to this delta (R13, R12). If no defensible curve makes the "
            "optimum interior, that is the answer and it belongs here rather than in a moved "
            "bound."
        ),
        "reading": (
            "`decided_by` is a description of THIS run and never a target (R12). \"the "
            "customer\" means no priced answer was bound-decided; \"a bound\" means a bound "
            "decided at least half of the answers or at least half of the money; \"mixed\" is "
            "everything between, and it means the headline must not be attributed to either "
            "without naming which half. A positive delta under \"a bound\" is not a refutation "
            "of value-based pricing -- it is a statement that this run did not test it."
        ),
    }


def _arms_path_label() -> str:
    """The artefact's path as a reader would cite it, without assuming where it lives.

    `Path.relative_to` RAISES on a path outside the repo, and the whole point of a section that
    reports its own source is that the source can be redirected -- by a test, or by a caller
    pointing at a prior snapshot. A message-formatting call that can raise turns an unavailable
    check into a crash, which is a worse answer than either.
    """
    try:
        return str(ARMS_ARTEFACT.relative_to(PROJECT_DIR))
    except ValueError:
        return str(ARMS_ARTEFACT)


def cross_section_reconciliation(shape: dict) -> dict:
    """Why this run's endpoint counts and the coupler's disagree, with both populations named.

    THE READING THAT PROMPTED THIS, on 2026-08-26: the cross-section artefact reported interior
    optima on 255 of 263 accounts while this one reported 20 of 42 priced renewals at the
    ceiling, and the two were taken as contradicting each other. They do not. They are two
    questions put to one module (`company.pricing.value_based_renewal.decide_margin`) over
    different populations under different bounds, and BOTH answers are correct.

    READ, never recomputed -- the same rule `control_credibility` follows and for the same
    reason: two independent computations of one quantity that drift apart is the
    `CLASS_MEASUREMENTS_THAT_MIRROR` shape this project has filed against itself. The coupler
    owns its own population block; this reads it. If that block is absent the artefact is stale,
    and this section says so rather than reconciling against numbers whose meaning it is
    guessing at.
    """
    if not ARMS_ARTEFACT.is_file():
        return {
            "available": False,
            "why_not": (
                "{} has not been generated; run `python3 -m tools.couple_value_based_pricing`. "
                "Until then this run's endpoint counts have nothing to be reconciled against."
            ).format(_arms_path_label()),
        }
    try:
        arms = json.loads(ARMS_ARTEFACT.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return {"available": False, "why_not": f"{ARMS_ARTEFACT.name} unreadable: {exc}"}
    population = arms.get("population")
    if not isinstance(population, dict):
        return {
            "available": False,
            "why_not": (
                "{} predates the `population` block, so it does not say which ceiling its "
                "`endpoint_at_ceiling` counts or how many decisions it took per account. "
                "Re-run `python3 -m tools.couple_value_based_pricing`. Reconciling against it "
                "without that block would mean assuming the very thing the two artefacts were "
                "read as disagreeing about."
            ).format(_arms_path_label()),
        }

    return {
        "available": True,
        "read_from": str(_arms_path_label()),
        "why_this_is_here": (
            "Both artefacts publish `endpoint_at_ceiling` and `ceiling_bound` from the same "
            "module, and on 2026-08-26 the two counts were read as contradicting each other. "
            "They are measured over different populations under different ceilings. Neither is "
            "wrong; the names are."
        ),
        "cross_section": {
            "unit": population.get("unit"),
            "as_of_year": population.get("as_of_year"),
            "decisions": population.get("decisions"),
            "distinct_accounts": population.get("distinct_accounts"),
            "lawful_ceiling_passed": population.get("lawful_ceiling_passed"),
            "priced_under_a_lawful_ceiling": population.get("priced_under_a_lawful_ceiling"),
            "endpoint_bound": arms.get("endpoint_bound"),
            "endpoint_at_ceiling": arms.get("endpoint_at_ceiling"),
            "endpoint_at_floor": arms.get("endpoint_at_floor"),
            "extrapolation_bound": arms.get("extrapolation_bound"),
            "what_endpoint_at_ceiling_means": population.get("what_endpoint_at_ceiling_means"),
        },
        "this_run": {
            "unit": "one renewal decision per RENEWAL EVENT the run actually reached",
            "decisions": shape.get("priced"),
            "declined": shape.get("declined"),
            "lawful_ceiling_passed": True,
            "endpoint_bound": shape.get("endpoint_bound"),
            "endpoint_at_ceiling": shape.get("endpoint_at_ceiling"),
            "endpoint_at_floor": shape.get("endpoint_at_floor"),
            "extrapolation_bound": shape.get("extrapolation_bound"),
            "what_endpoint_at_ceiling_means": (
                "the highest margin the Ofgem domestic cap allowed at that term's own cap "
                "window, threaded into the search by `renewal_rate_chain` (8b450a839) rather "
                "than clamped on afterwards."
            ),
        },
        "the_three_differences": [
            {
                "difference": "population",
                "measured": (
                    "{} decision(s) over {} account(s) priced once at {}, against {} renewal "
                    "event(s) this run actually reached across its whole window -- repeat "
                    "visits to a smaller roster, at each term's own rate."
                ).format(population.get("decisions"), population.get("distinct_accounts"),
                         population.get("as_of_year"), shape.get("priced")),
            },
            {
                "difference": "ceiling",
                "measured": (
                    "the cross-section priced {} of {} decision(s) under a lawful ceiling; this "
                    "run priced every one under the domestic cap for its own term. Where no "
                    "ceiling is passed `ceiling_bound` cannot fire at all, so a low ceiling "
                    "count there is not evidence that the cap does not bind."
                ).format(population.get("priced_under_a_lawful_ceiling"),
                         population.get("decisions")),
            },
            {
                "difference": "conditions",
                "measured": (
                    "the cross-section prices every account at one year's rates and one cap "
                    "window; this run prices each renewal at the rate and cap in force when it "
                    "fell, including the 2021-23 crisis window where the base rate is nearest "
                    "the cap and the ceiling therefore binds hardest."
                ),
            },
        ],
        "what_this_does_NOT_reconcile": (
            "Interior on the cross-section and ceiling-bound here are consistent AND both "
            "unflattering: they say the belief's optimum is interior to the model's own support "
            "but lies ABOVE what the company may lawfully charge. The customer-level question "
            "-- does the churn model punish a supplier-specific rise before the law does -- is "
            "open either way. See `bound_attribution.what_would_change_this`."
        ),
    }


def control_credibility() -> dict:
    """CAVEAT 2, READ rather than recomputed: what an efficient supplier is allowed to earn.

    `average_player_margin` is a PER-CUSTOMER allowance -- it needs that customer's bill and its
    annual consumption -- so turning it into one number for the book means running it over every
    account and taking a median. `tools/couple_value_based_pricing.py` already does exactly that
    and publishes the result, so this reads its artefact instead of computing a second median
    from a second population. Two independent computations of one quantity that drift apart is
    the `CLASS_MEASUREMENTS_THAT_MIRROR` shape this project has filed against itself before; the
    fix is one owner, not two careful copies.

    Returns `available: False` WITH ITS REASON rather than omitting the caveat, because a
    headline that quietly drops its own caveat is worse than one that says the caveat is missing.
    """
    if not ARMS_ARTEFACT.is_file():
        return {
            "available": False,
            "why_not": (
                "{} has not been generated; run `python3 -m tools.couple_value_based_pricing` "
                "to produce the regulated-allowance comparison this caveat quotes."
            ).format(_arms_path_label()),
        }
    try:
        block = json.loads(ARMS_ARTEFACT.read_text(encoding="utf-8"))["average_player"]
    except (OSError, ValueError, KeyError) as exc:
        return {"available": False, "why_not": f"{ARMS_ARTEFACT.name} unreadable: {exc}"}
    if not block.get("available"):
        return {"available": False, "why_not": "the coupler could not score the average player"}
    return {
        "available": True,
        "read_from": str(_arms_path_label()),
        "source": block.get("source"),
        "accounts_scored": block.get("accounts_scored"),
        "regulated_allowance_median_gbp_per_mwh": [
            block.get("median_gbp_per_mwh_low"), block.get("median_gbp_per_mwh_high")],
        "control_gbp_per_mwh": TARGET_MARGIN_GBP_PER_MWH,
        "control_as_share_of_allowance": [
            block.get("flat_rule_as_share_of_average_high"),
            block.get("flat_rule_as_share_of_average_low")],
        "what_it_means": (
            "The control this experiment scores the value arm against is this company's own "
            "flat rule. It sits well below what the regulator allows an efficient supplier to "
            "earn, so beating it demonstrates the control's weakness at least as much as the "
            "arm's strength. Read the delta with this ratio beside it."
        ),
    }


#: How many per-account rows the concentration block names individually. A file-size bound and
#: nothing else -- every count and share below is taken over the WHOLE column, never over this
#: slice, so raising or lowering it cannot move a published number.
_SELECTION_MOVERS_SHOWN = 12

#: Below this many accounts the depth-against-money rank correlation is not reported at all. A
#: Spearman rho over a handful of points is a statistic whose null is wider than any statement it
#: could support, and publishing one with an interval nobody reads is how a figure without its
#: sample size gets quoted. `None` plus a named reason instead.
_MIN_ACCOUNTS_FOR_A_RANK_READING = 8


def selection_by_account(value_m: dict, level_m: dict) -> dict:
    """The residual, cut by BILLING ACCOUNT -- the column `selection_gbp` has never had.

    WHY THIS IS THE ONE FIELD THAT UNBLOCKS THE ATTRIBUTION.
    `tools/selection_residual_decomposition.py` established (2026-09-27, commit `d678f063a`) that
    renewal count explains NONE of the seed-to-seed variance in `selection_gbp` -- best of eleven
    pre-registered regressors R2 0.0284 against a permutation null whose median best-of-eleven is
    0.0971, p 0.8245 -- and that 99.84% of the variance is the LEVEL arm's own net moving as a
    two-state SWITCH, GBP 5,387.65 apart, firing in 4 of 18 elasticity draws. None of the 14 fields
    the shard records has disjoint ranges between the two states. So the residual could not be
    attributed any further from any artefact on disk: `selection_gbp` is one scalar per seed and no
    per-account money existed anywhere. Both sides of this subtraction were computed in every run
    and thrown away when `realised_metrics` folded them to `total_net_gbp`.

    THE SUM IS CHECKED AGAINST THE SCALAR IT DECOMPOSES, and that check is the only thing standing
    between this block and a column that looks like an attribution while being about a different
    population. `selection_gbp` is `(value_net - control_net) - (level_net - control_net)`, in which
    the control arm cancels exactly, so the identity is `sum(column) == value_net - level_net` and
    it must hold to floating-point tolerance. It RAISES, because a column off by a few hundred
    pounds is exactly what a reader would take at face value.

    THE UNION, NOT THE INTERSECTION, AND THE ROSTER-ONLY ACCOUNTS ARE COUNTED SEPARATELY. An
    account that settles in one arm and not the other is not missing data -- it is an account whose
    departure the arms timed differently, and that difference IS part of the selection figure. So
    an absent side contributes GBP 0 of settled net and the account appears in the column. But the
    two causes have OPPOSITE remedies and must not be summed into one number without being
    separable: a per-renewal repricing difference on a shared account shrinks as the book deepens,
    while a whole-account roster difference is one coin flip whose size does not fall with book
    depth at all. `roster_difference` below is that split.

    CONCENTRATION IS TAKEN OVER ABSOLUTE CONTRIBUTIONS AND SAYS SO. The signed contributions sum to
    the residual, which is small and frequently near zero, so a share OF it is a divide by a
    rounding error dressed as a percentage -- R15's fail-open, a number that appears whatever the
    inputs were. `sum(|c|)` is the gross movement between the two arms' books and is the honest
    denominator; `gross_to_net_ratio` is then the amount of cancellation, and it is the reading that
    decides the director's question. The 1/k book-depth ladder in
    `selection_residual_decomposition.seeds_needed_under_a_deeper_book` assumes per-account
    contributions are independent, so that sd scales as sqrt(k) while the mean scales as k. If
    `effective_accounts` is a handful out of a settled book of ~150, that premise is false and a
    k-fold deeper book of similar households buys far less than the ladder claims.
    """
    value_net = value_m.get("net_by_billing_account_gbp")
    level_net = level_m.get("net_by_billing_account_gbp")
    if not isinstance(value_net, dict) or not isinstance(level_net, dict):
        return {
            "available": False,
            "why_not": (
                "one of the arms carries no `net_by_billing_account_gbp`. This run predates the "
                "per-account column (added 2026-09-27) and the residual cannot be attributed to "
                "accounts from it. Re-run; do not substitute the seed-level scalar."),
        }
    accounts = sorted(set(value_net) | set(level_net))
    column = {a: float(value_net.get(a, 0.0)) - float(level_net.get(a, 0.0)) for a in accounts}
    residual = sum(column.values())
    identity = float(value_m["total_net_gbp"]) - float(level_m["total_net_gbp"])
    # A TOLERANCE ON THE MONEY, NOT ON THE RATIO. These are sums of ~10^5 GBP of float addition in
    # two different orders, so exact equality is not owed; a penny is far below anything this
    # artefact reports and far above the accumulated rounding of a few hundred thousand additions.
    if abs(residual - identity) > 0.01:
        raise AssertionError(
            "the per-account column sums to GBP {:,.6f} but `value_net - level_net` is "
            "GBP {:,.6f} -- a gap of GBP {:,.6f}. The column is therefore not a decomposition of "
            "the residual it is published beside, and publishing it would invite exactly the "
            "attribution it cannot support.".format(residual, identity, residual - identity))

    gross = sum(abs(c) for c in column.values())
    only_value = sorted(set(value_net) - set(level_net))
    only_level = sorted(set(level_net) - set(value_net))
    roster_only = set(only_value) | set(only_level)
    roster_gbp = sum(column[a] for a in roster_only)
    shared_gbp = residual - roster_gbp

    ranked = sorted(column.items(), key=lambda kv: -abs(kv[1]))
    # THE SMALLEST SET OF ACCOUNTS HOLDING 90% OF THE GROSS MOVEMENT. Counted by walking the ranked
    # column, so it is a fact about this run's distribution and not a threshold applied to a
    # summary statistic that assumed a shape.
    cumulative, accounts_for_90pc = 0.0, 0
    for _, contribution in ranked:
        if gross <= 0 or cumulative >= 0.9 * gross:
            break
        cumulative += abs(contribution)
        accounts_for_90pc += 1

    # `abs()` INSIDE THE SQUARE IS COSMETIC AND THAT IS RECORDED RATHER THAN LEFT TO THE READER:
    # `(-x)**2 == x**2`, so the R15 mutation that drops it is an EQUIVALENCE and cannot fire. The
    # load-bearing choice is the DENOMINATOR -- `gross`, not the signed residual, which on a book of
    # offsetting flows reports fewer than one effective account. That one is mutation-proven
    # (`test_the_concentration_statistic_stays_inside_the_range_a_count_of_accounts_can_have`).
    herfindahl = (sum((abs(c) / gross) ** 2 for c in column.values()) if gross > 0 else None)
    depth = {}
    for arm_name, arm in (("value_arm", value_m), ("level_arm", level_m)):
        priced = arm.get("renewals_priced_by_account")
        depth[arm_name] = priced if isinstance(priced, dict) else None

    return {
        "available": True,
        "unit": "billing account (dual-fuel legs collapsed by `saas.customer_reaction."
                "_billing_account_id`, the same fold `_priced_terms_by_account` uses)",
        "clock": "settled-realised",
        "definition": ("`value_arm_net - level_arm_net` per billing account. The control arm "
                       "cancels out of `selection_gbp` exactly, so it does not appear here."),
        "accounts_in_the_union": len(accounts),
        # THE COLUMN ITSELF. Published rather than summarised, because the reading that names the
        # two-state switch is a DIFF between two seeds' columns and a summary cannot be differenced.
        "column": column,
        "residual_gbp": residual,
        "gross_absolute_movement_gbp": gross,
        # HOW MUCH CANCELLATION THERE IS, which is the reading the independence premise turns on.
        # A ratio near 1 means the residual IS the movement; a large ratio means it is the small
        # difference of large offsetting per-account flows, and then the seed-to-seed sd is about
        # those flows and not about the residual's own size.
        "gross_to_net_ratio": (gross / abs(residual)) if abs(residual) > 1.0 else None,
        "gross_to_net_undefined_reason": (
            None if abs(residual) > 1.0 else
            "the residual is under GBP 1 -- a ratio to it would be a divide by a rounding error"),
        "herfindahl_of_absolute_contribution": herfindahl,
        "effective_accounts": (1.0 / herfindahl) if herfindahl else None,
        "accounts_holding_90pc_of_gross_movement": accounts_for_90pc,
        "largest_single_contribution_gbp": (ranked[0][1] if ranked else None),
        "largest_single_account": (ranked[0][0] if ranked else None),
        "largest_share_of_gross": (abs(ranked[0][1]) / gross if ranked and gross > 0 else None),
        "top_contributors": [
            {"account": a, "selection_gbp": c,
             "share_of_gross": (abs(c) / gross if gross > 0 else None),
             "value_arm_net_gbp": value_net.get(a),
             "level_arm_net_gbp": level_net.get(a),
             "in_both_arms": a in value_net and a in level_net,
             "renewals_priced_value_arm": (depth["value_arm"] or {}).get(a),
             "renewals_priced_level_arm": (depth["level_arm"] or {}).get(a)}
            for a, c in ranked[:_SELECTION_MOVERS_SHOWN]],
        "top_contributors_shown": min(len(ranked), _SELECTION_MOVERS_SHOWN),
        # THE TWO CAUSES, SPLIT, because they imply opposite remedies. See the docstring.
        "roster_difference": {
            "accounts_only_in_the_value_arm": only_value,
            "accounts_only_in_the_level_arm": only_level,
            "accounts_in_one_arm_only": len(roster_only),
            "gbp_from_accounts_in_one_arm_only": roster_gbp,
            "gbp_from_accounts_in_both_arms": shared_gbp,
            "share_of_residual_from_roster_difference": (
                roster_gbp / residual if abs(residual) > 1.0 else None),
            "what_it_means": (
                "An account here settled in one arm's book and not the other's, so the arms timed "
                "its departure differently. That is a real part of the residual and not missing "
                "data -- but it is ONE coin flip whose size does not fall as the book deepens, "
                "whereas the shared-account half is a repricing difference that does."),
        },
        "depth_by_account": depth,
        "depth_against_money": _depth_against_money(column, depth["value_arm"]),
        "how_to_read_this": (
            "`residual_gbp` is `level_vs_selection.selection_gbp` re-derived from the column, and "
            "it is asserted equal to it. Read `gross_to_net_ratio` and `effective_accounts` "
            "TOGETHER: they say whether the residual is a broad aggregate of many accounts' small "
            "repricings -- in which case a deeper book buys the 1/k the seeds-needed ladder claims "
            "-- or a handful of large offsetting flows, in which case it does not."),
    }


def _depth_against_money(column: dict, priced_by_account: dict | None) -> dict:
    """Does an account's PRICED RENEWAL DEPTH predict how much of the residual it carries?

    THE QUESTION THE SEED-LEVEL DECOMPOSITION COULD NOT ASK. At the seed level `accounts_with_5_or_
    more_decisions` is literally constant across all 18 seeds -- a regressor with no variance
    explains nothing at any sample size, which is a fact about the instrument and not about depth.
    Per account there IS variance, so this is the first version of the director's book-depth
    hypothesis that the data can actually refute.

    RANK, NOT LINEAR, AND OVER THE ABSOLUTE CONTRIBUTION. The hypothesis is that a deeper account
    gives a pricing choice more room to compound, which is a claim about MAGNITUDE and not about
    sign -- an account whose depth let the value arm lose more is just as much evidence for
    compounding as one where it won more. A linear fit would also be dominated by whichever single
    account carries the largest flow, which is the thing being measured rather than a control on it.

    FAILS CLOSED UNDER `_MIN_ACCOUNTS_FOR_A_RANK_READING`, and names which of the two reasons.
    """
    if not isinstance(priced_by_account, dict):
        return {"available": False,
                "why_not": "the value arm carries no `renewals_priced_by_account` on this run"}
    pairs = [(priced_by_account[a], abs(c)) for a, c in column.items() if a in priced_by_account]
    if len(pairs) < _MIN_ACCOUNTS_FOR_A_RANK_READING:
        return {"available": False,
                "why_not": ("only {} account(s) appear in both the column and the priced roster; "
                            "a rank correlation over fewer than {} points has a null wider than "
                            "any statement it could support".format(
                                len(pairs), _MIN_ACCOUNTS_FOR_A_RANK_READING))}
    depths = [float(d) for d, _ in pairs]
    monies = [m for _, m in pairs]
    if len(set(depths)) < 2:
        return {"available": False,
                "why_not": ("every one of the {} priced accounts faces the same number of priced "
                            "renewals ({:.0f}) on this run, so depth has no variance here and "
                            "cannot explain any -- the same degeneracy the seed-level regressors "
                            "hit, one cut down".format(len(pairs), depths[0]))}
    rho, p_value = stats.spearmanr(depths, monies)
    return {
        "available": True,
        "accounts": len(pairs),
        "spearman_rho": float(rho),
        "p_value": float(p_value),
        "depth_range": [min(depths), max(depths)],
        "what_it_tests": (
            "whether an account facing more priced renewals carries more of the residual in "
            "absolute terms. Positive and large is the director's book-depth hypothesis holding "
            "per account; near zero refutes it on this book at this depth range -- and the range "
            "is published because a rho over depths 1 to 3 says nothing about depth 20."),
    }


def level_vs_selection(control_m: dict, value_m: dict, level_m: dict | None,
                       level_gbp_per_mwh: float | None) -> dict:
    """Split the value arm's advantage into the LEVEL it priced at and the SELECTION it made.

    THE QUESTION THIS ANSWERS. The value arm beat flat rules while `discrimination_auc` sat at
    0.4653 -- below a coin flip. An advantage that cannot be attributed to inference has to be
    attributed to something, and what the arm demonstrably did was price HIGH. `flat_at_level`
    applies ONE uplift to the renewals the value arm priced, through the same guards and under the
    same lawful ceiling, so the two arms differ by the CHOOSING and by nothing else.

    "EXACTLY the renewals the value arm priced" IS WHAT THIS SAID, AND IT WAS FALSE FOR THREE
    WEEKS. The value arm also filters its candidates through the churn model's support bound and
    refuses when none survives; the level arm had no such bound and priced every one of those
    renewals -- 65 of them on the last published run, against a residual of GBP 333. Both arms
    have refused at one frontier since 2026-09-18 and the claim is now enforced rather than
    asserted: `decision_population.same_priced_population` and
    `declined_renewals.level_arm_priced_the_same_renewal` are the run's own evidence for it, and
    `tests/company/pricing/test_the_flat_at_level_arm.py` section 6 is the unit-level control.
    READ THOSE FIELDS BEFORE READING THE RESIDUAL: on a run predating the fix the residual is the
    worth of the choosing MINUS the level arm's margin on a book the value arm never priced.

    THE LEVEL IS THE VALUE ARM'S OWN REALISED MEDIAN, READ OFF THE SAME RUN -- never a constant.
    A hardcoded 44.50 would silently answer a question about the book that produced it: the whole
    point of re-running this after the world widens is that the arm's median is free to move, and
    a level pinned to the old book would measure the pin. `level_source` records which run the
    number came from so a reader can check that rather than trust it.

    ONLY REALISED NET IS SCORED HERE, and the enterprise-value reading is deliberately ABSENT
    rather than published beside it as "a second clock" (R14 does not apply -- this is not two
    honest bases disagreeing). `build_enterprise_value` projects CLV from `churn_risk`, the
    company's own belief, and the value arm chooses its margin by maximising expected value under
    `enriched_churn_estimate`. The arm optimises under a model and EV then re-scores the resulting
    book under the same model: R15's TAUTOLOGY pattern, the checked value derived from the source
    it checks. With the scoring belief anti-informative at AUC 0.4653 the value arm is guaranteed
    to look better on EV whether or not its choices were good. Realised net is the only measure in
    this artefact not derived from the company's own beliefs, so it is the verdict.
    """
    if level_m is None:
        return {"available": False,
                "why_not": ("the level arm was not run -- pass --level-arm. Without it the "
                            "artefact cannot say whether the advantage was the level or the "
                            "selection, and must not be read as if it could.")}

    control_net = control_m["total_net_gbp"]
    value_advantage = value_m["total_net_gbp"] - control_net
    level_advantage = level_m["total_net_gbp"] - control_net
    selection_gbp = value_advantage - level_advantage

    # UNDEFINED RATHER THAN INFINITE, and it says which. A share is a fraction OF the value arm's
    # advantage, so an advantage at or near zero has no share -- reporting one would be a divide
    # by a rounding error dressed as a percentage (R15 fail-open: a number that appears whatever
    # the inputs were). The selection figure below stays readable in that case and is reported.
    share = None
    if abs(value_advantage) > 1.0:
        share = level_advantage / value_advantage

    return {
        "available": True,
        "level_gbp_per_mwh": level_gbp_per_mwh,
        "level_source": (
            "the value arm's own realised median margin in THIS run "
            "(`decision_shape.median_margin_gbp_per_mwh`), not a constant"),
        "control_net_gbp": control_net,
        "value_arm_net_gbp": value_m["total_net_gbp"],
        "level_arm_net_gbp": level_m["total_net_gbp"],
        "value_advantage_gbp": value_advantage,
        "level_advantage_gbp": level_advantage,
        # The residual. NEGATIVE means the choosing was worth less than nothing -- an arm that
        # ranks worse than chance cannot select profitably, and that is a RESULT, not a defect
        # to tune away (R12).
        "selection_gbp": selection_gbp,
        # THE SAME RESIDUAL, CUT BY BILLING ACCOUNT, and its sum is asserted against the scalar
        # above rather than assumed. See `selection_by_account`.
        "by_account": selection_by_account(value_m, level_m),
        "level_share_of_advantage": share,
        "share_undefined_reason": (
            None if share is not None else
            "the value arm's advantage is under GBP 1 -- a share of it would be noise"),
        "clock": "settled-realised",
        "basis": (
            "settled net margin (R14) on the SETTLED-REALISED clock -- `net_margin_gbp` summed "
            "from the world's own settled records after the arrears engine has replaced the "
            "flat-rate provision with realised write-offs and DCA recoveries."
        ),
        # WHY THIS CLOCK AND NOT THE PROVISIONED ONE, stated because the choice moves the answer
        # and must not be made by which one flatters the arm (R12). Three reasons, none of them
        # the size of the result:
        #   1. THE PROVISIONED FIGURE IS A COMPANY BELIEF. Its bad-debt line is
        #      `get_bad_debt_rate()` x billed amount -- a calibrated assumption. This artefact's
        #      own contract is that no figure in it is anything the company believed, so a
        #      provision cannot be the basis a verdict is read off.
        #   2. IT IS THE FIGURE THE COMPANY PUBLISHES. `run_output_latest.json:total_net_gbp`,
        #      the site's headline and every auto-process commit message, is this sum. Scoring
        #      the arms on a basis the business does not report would make the experiment
        #      unreconcilable with the accounts it is supposed to be about.
        #   3. IT IS THE LESS FLATTERING ONE, AND THAT IS RECORDED RATHER THAN QUIETLY BANKED.
        #      On the 2026-08-27 three-arm run the value arm's advantage is GBP 7,366.22 on the
        #      provisioned basis and GBP 4,668.41 on this one -- 37% smaller. Bad debt's own
        #      contribution changes SIGN with the basis: provisioned, the value arm avoids
        #      GBP 2,481.39 of it; realised, it incurs GBP 216.42 MORE. The realised sign is the
        #      one that stands, because the provisioned "saving" is only the flat rate tracking
        #      a smaller billed volume, not a single customer paying who otherwise would not.
        "why_this_clock": (
            "The provisioned clock's bad-debt line is a calibrated company assumption, and this "
            "artefact scores nothing the company believed; the realised clock is also the one "
            "the site publishes. It is the LESS flattering choice -- the value arm's advantage "
            "falls from GBP 7,366.22 to GBP 4,668.41 and bad debt turns from a GBP 2,481.39 "
            "saving into a GBP 216.42 cost -- and it is taken for the two reasons above and not "
            "for its size (R12)."
        ),
        "how_to_read_this": (
            "A share at or above 1.0 means the LEVEL explains all of the advantage and the "
            "SELECTION is worth nothing or less. This is the natural measure of whether widening "
            "the world gave the company something to infer: with a world whose households differ "
            "only by circumstance there is almost nothing for per-customer selection to select "
            "ON, and the level should carry it. A selection still worth less than nothing is a "
            "complete answer and NOT a cue to tune the arm until it wins (R12). The "
            "enterprise-value reading is withheld on purpose -- see this function's docstring."
        ),
    }


#: The figures `clock_audit` treats as a net-margin reading of an arm, and where it finds them.
#: Each entry is (block key, {figure key: arm name}, key holding that block's clock). The arm
#: blocks are not listed here because they carry a per-figure `clocks` map of their own; these
#: are the blocks that publish ONE clock for several figures.
SHARED_CLOCK_NET_FIGURES = (
    ("gross_to_net_bridge",
     {("control_arm", "net_margin_gbp"): "control_arm",
      ("value_arm", "net_margin_gbp"): "value_arm"},
     "clock"),
)
#: The same, for blocks whose net figures sit flat rather than one level down per arm.
FLAT_CLOCK_NET_FIGURES = (
    ("level_vs_selection",
     {"control_net_gbp": "control_arm",
      "value_arm_net_gbp": "value_arm",
      "level_arm_net_gbp": "level_arm"},
     "clock"),
)


def clock_audit(artefact: dict) -> dict:
    """R15 CONTROL: refuse an artefact that publishes two net margins for one arm unlabelled.

    THE DEFECT IT EXISTS FOR, and it is this file's own (2026-08-28). The artefact published
    `control_arm.total_net_gbp` = GBP 113,282.62 and
    `gross_to_net_bridge.control_arm.net_margin_gbp` = GBP 153,244.79 for the SAME arm on the
    SAME run, GBP 39,962.17 apart, with `level_vs_selection.basis` asserting that the arms were
    scored on `net_margin_gbp` from the settled records -- which described the second figure
    while the verdict summed the first. Nothing anywhere fired. A reader who saw GBP 153,245 on
    the site and GBP 113,283 in the experiment had no way to know both described one run.

    WHAT IT ACTUALLY CHECKS, and it is deliberately not "are the numbers equal": two figures MAY
    disagree, if and only if they are declared to be on different clocks. So the control is
    (a) every net figure carries a clock, (b) every clock used is one the artefact defines, and
    (c) any two figures for one arm sharing a clock agree to the penny. Mislabelling
    `provisioned_net_gbp` as `settled-realised` -- the cheapest way to make this go quiet --
    puts two disagreeing figures on one clock and fails (c). Deleting the label fails (a).
    Inventing a clock name fails (b).

    IT READS THE ARTEFACT AND NOTHING ELSE. It does not import `ARM_FIGURE_CLOCKS` or
    `CLOCK_DEFINITIONS` to decide what a figure's clock is, because a check that consults the
    same constant the publisher wrote from is R15's TAUTOLOGY pattern and would pass a run whose
    labels were wrong in exactly the way the module was wrong.

    IT FAILS CLOSED. No `clock_definitions`, no arms, or an arm carrying fewer than two net
    figures all mean the audit had nothing to compare, and an audit with nothing to compare
    reports FAIL, not PASS -- R15's FAIL-OPEN pattern is the one a control like this dies of.
    """
    failures: list[str] = []
    definitions = artefact.get("clock_definitions")
    if not isinstance(definitions, dict) or not definitions:
        failures.append(
            "the artefact declares no `clock_definitions`, so no figure's clock can be "
            "resolved and every label below would be an unchecked string")
        definitions = {}

    # (arm, clock) -> list of (where, value)
    seen: dict[tuple[str, str], list[tuple[str, float]]] = {}
    checked = 0

    def record(arm: str, clock, where: str, value) -> None:
        nonlocal checked
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            failures.append(f"{where} is not a number ({value!r}), so it cannot be reconciled")
            return
        checked += 1
        if not clock:
            failures.append(
                f"{where} publishes a net margin for {arm} with NO declared clock -- the exact "
                "shape this control exists to refuse")
            return
        if clock not in definitions:
            failures.append(
                f"{where} declares clock {clock!r}, which the artefact does not define")
            return
        seen.setdefault((arm, clock), []).append((where, float(value)))

    for arm_key in ("control_arm", "value_arm", "level_arm"):
        block = artefact.get(arm_key)
        if not isinstance(block, dict):
            continue
        clocks = block.get("clocks")
        clocks = clocks if isinstance(clocks, dict) else {}
        for figure_key, value in block.items():
            if not figure_key.endswith("net_gbp"):
                continue
            record(arm_key, clocks.get(figure_key), f"{arm_key}.{figure_key}", value)

    for block_key, figure_map, clock_key in SHARED_CLOCK_NET_FIGURES:
        block = artefact.get(block_key)
        if not isinstance(block, dict):
            continue
        clock = block.get(clock_key)
        for (sub_key, figure_key), arm in figure_map.items():
            sub = block.get(sub_key)
            if isinstance(sub, dict) and figure_key in sub:
                record(arm, clock, f"{block_key}.{sub_key}.{figure_key}", sub[figure_key])

    for block_key, figure_map, clock_key in FLAT_CLOCK_NET_FIGURES:
        block = artefact.get(block_key)
        if not isinstance(block, dict):
            continue
        clock = block.get(clock_key)
        for figure_key, arm in figure_map.items():
            if figure_key in block:
                record(arm, clock, f"{block_key}.{figure_key}", block[figure_key])

    for (arm, clock), entries in sorted(seen.items()):
        values = {round(v, 2) for _where, v in entries}
        if len(values) > 1:
            failures.append(
                "{} publishes {} different net margins on ONE clock ({}): {} -- figures on the "
                "same clock must agree, or one of the labels is false".format(
                    arm, len(values), clock,
                    "; ".join(f"{w} = {v:,.2f}" for w, v in entries)))

    arms_seen = sorted({arm for arm, _clock in seen})
    # ANTI-FAIL-OPEN. An audit that found one figure for an arm compared nothing, and an audit
    # that found no arms at all is not a passing audit -- it is an audit that did not run.
    if not arms_seen:
        failures.append(
            "the audit found no net-margin figure it could place on a defined clock, so it "
            "compared nothing. An audit with nothing to compare is a FAILED audit, not a "
            "passing one")
    for arm in arms_seen:
        count = sum(len(e) for (a, _c), e in seen.items() if a == arm)
        if count < 2:
            failures.append(
                f"{arm} publishes only {count} clocked net-margin figure, so the reconciliation "
                "this control performs did not happen for it")

    return {
        "what_this_refuses": (
            "two net margins published for one arm without a declared clock on each, and two "
            "figures sharing a clock that do not agree. See `clock_audit`'s docstring for the "
            "defect it was built from."
        ),
        "figures_checked": checked,
        "arms_checked": arms_seen,
        "clocks_in_use": sorted({clock for _arm, clock in seen}),
        "passes": not failures,
        "failures": failures,
    }


def run_value_cycle_ab(report_end: str | None = None, level_arm: bool = False) -> dict:
    """Run the same window under both pricing arms and return the realised comparison.

    Both arms enter `policy_scope(...)` AND pass `policy=`, which is not belt-and-braces: the
    argument covers every field a consumer is handed, the scope covers the fields resolved
    without one -- and this arm's field is resolved without one, from inside the renewal rate
    chain. `run_phase2b.main` refuses a run whose argument and scope disagree, so a chimera
    cannot be produced silently.

    THE CONTROL ARM RUNS FIRST AND ITS EMPTINESS IS CHECKED. If `value_arm_log` is non-empty
    under `CURRENT_POLICY` then the writer is not a no-op, the two arms differ by two things
    rather than one, and every number below is uninterpretable -- so it raises rather than
    reporting a delta it cannot attribute.
    """
    # ONE SNAPSHOT PER ARM, taken beside the run rather than once at the end -- `book_at_run`
    # carries the reason. These feed both the per-arm `book_identity` blocks and the cross-arm
    # same-book control, and taking them here is what lets that control fail.
    books: dict[str, dict] = {}
    weather_before = weather_store_digest()
    with policy_scope(CURRENT_POLICY):
        control = run_phase4c(report_end=report_end, policy=CURRENT_POLICY)
    books["control_arm"] = book_at_run(weather_before)
    if control["phase2b"].get("value_arm_log"):
        raise AssertionError(
            "the CONTROL arm priced {} renewal(s) with the value arm -- the writer is not a "
            "no-op under flat_rules, so this comparison would attribute two variables to one "
            "policy field. Refusing to report it.".format(
                len(control["phase2b"]["value_arm_log"])))

    weather_before = weather_store_digest()
    with policy_scope(VALUE_ARM_POLICY):
        value = run_phase4c(report_end=report_end, policy=VALUE_ARM_POLICY)
    books["value_arm"] = book_at_run(weather_before)

    control_m = realised_metrics(control)
    value_m = realised_metrics(value)
    delta_net = value_m["total_net_gbp"] - control_m["total_net_gbp"]
    shape = arm_decision_shape(value)

    # THE THIRD ARM, at the value arm's OWN realised median, read off the run just completed.
    # Third and not first because the level is not knowable until the value arm has chosen: this
    # is a comparison against what the arm actually did on THIS book, not against a remembered
    # number from a previous one.
    level = None
    level_m = None
    level_result = None
    level_shape = None
    if level_arm:
        level = shape.get("median_margin_gbp_per_mwh")
        if level is None:
            raise AssertionError(
                "the value arm published no median margin, so there is no level to hold. Running "
                "the third arm at an assumed level would compare the value arm against a number "
                "this run did not produce. Refusing.")
        level_policy = replace(
            CURRENT_POLICY, name="level_arm", renewal_margin_arm=FLAT_AT_LEVEL,
            renewal_margin_flat_level_gbp_per_mwh=float(level))
        weather_before = weather_store_digest()
        with policy_scope(level_policy):
            level_result = run_phase4c(report_end=report_end, policy=level_policy)
        books["level_arm"] = book_at_run(weather_before)
        level_m = realised_metrics(level_result)
        # THE POPULATIONS MUST BE THE SAME ONES, and this checks rather than assumes it. The arm
        # exists to price EXACTLY the renewals the value arm priced -- if it priced a different
        # number of them, the residual carries the book as well as the choosing and the split is
        # not readable. It is reported, not raised on: different prices cause different churn, so
        # a small divergence is inherent to any arm comparison in a world where price affects
        # retention (see the finding's own caveat) and suppressing the result would hide it.
        level_shape = arm_decision_shape(level_result)

    # THE ARMS MUST HAVE SERVED THE SAME BOOK, and this raises rather than reporting a delta it
    # cannot attribute -- the same treatment, and for the same reason, as the control-arm
    # emptiness check above. `arm_identity` refuses a third differing POLICY field; this refuses
    # a second book. A tri-state `None` ("fewer than two arms recorded one") is refused too: an
    # unmeasured population is not a passed check.
    agreement = same_book_across_arms(books)
    if agreement["same_book"] is not True:
        raise AssertionError(
            "the arms did not serve one book: {} (compared {}, unrecorded {}). A delta across "
            "two populations carries an uncontrolled variable of the same class `arm_identity` "
            "exists to catch. Refusing to report it.".format(
                agreement["distinct_books"], agreement["arms_compared"],
                agreement["arms_with_no_recorded_book"]))
    if agreement["same_weather_store"] is not True:
        raise AssertionError(
            "the arms did not run in one weather world: {} distinct store digest(s) across the "
            "arms' before/after brackets ({}). `run_phase2b.main` re-reads sim/weather_world/ "
            "per arm, so a tree landed into mid-run puts arms in different worlds -- run in a "
            "worktree pinned to the commit under test. Refusing to report it.".format(
                len(agreement["distinct_weather_stores"]), agreement["weather_store_by_arm"]))

    # ONE FUNNEL PER ARM THAT ACTUALLY RAN, computed once and used twice below -- as the per-arm
    # block and as the input to the cross-arm denominator comparison. An arm that did not run is
    # ABSENT rather than zero-filled, for the reason `level_arm` above is: a denominator of 0
    # published by a run that never executed the arm is R15's fail-open shape.
    funnels = {
        arm: renewal_funnel(res, arm)
        for arm, res in (
            ("control_arm", control), ("value_arm", value), ("level_arm", level_result))
        if res is not None
    }

    household = household_sides(
        control_arm=control, value_arm=value, level_arm=level_result)

    renewal_decisions = {"value_arm": _renewal_decision_rows(value),
                         "level_arm": _renewal_decision_rows(level_result)}
    artefact = {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        # WHAT EACH ARM DECIDED, per renewal, and where the two decided differently. Before this
        # the floor row carried each arm's money per account but not one decision, so "the arms
        # decided differently on this account" could not be counted (b6a21c885).
        "renewal_decisions_by_arm": renewal_decisions,
        "decided_differently_by_account": decided_differently_by_account(
            renewal_decisions["value_arm"], renewal_decisions["level_arm"]),
        # THE DESK'S CHURN BELIEF PER RENEWAL, per arm, beside who then left: the bar candidate A
        # is graded on (THE_VALUE_TEST_REDESIGN.md s.9). An arm that did not run is absent.
        "desk_belief_by_arm": {
            arm: (res.get("phase2b") or {}).get("desk_belief_log")
            for arm, res in (("control_arm", control), ("value_arm", value),
                             ("level_arm", level_result)) if res is not None},
        # WHICH CODE MADE THIS, above every figure it made, because `generated_at` is the one
        # timestamp on this artefact that is guaranteed NOT to be when the numbers were decided.
        "producing_commit": producing_commit(),
        # WHICH WORLD, beside which code. The commit says what was built; this says what departure
        # level it was built over -- and that is the quantity a later reader has to compare, not
        # the hash. See `world_identity`.
        "world_identity": world_identity(),
        # WHICH OF THESE FIELDS IS THE RUN IDENTITY, SAID HERE BECAUSE ONLY THE PRODUCER KNOWS.
        # `tools/promoted_artefact_claim_census` reads this list and nothing else when it grades a
        # sentence claiming which run sits at this promoted path. `book_identity` and
        # `world_identity`'s anchors are NOT identity: they are what the run was measured over,
        # and a reader citing them is not citing a run. See `RUN_IDENTITY_DECLARATION`.
        "run_identity_fields": _RUN_IDENTITY_FIELDS,
        "report_end": report_end,
        # The named world a run past the record lived through; None inside the record.
        "forward_world": __import__("simulation.run_scenario", fromlist=["x"]).active_forward_world(),
        # EVERY CLOCK USED IN THIS FILE, defined once and above every figure. `clock_audit`
        # resolves each figure's label against this and refuses a label that is not in it.
        "clock_definitions": dict(CLOCK_DEFINITIONS),
        "what_this_is": (
            "The same book and the same world, run once per pricing arm, scored on what "
            "ACTUALLY happened. No figure here is anything the company believed."
        ),
        # WHICH BOOK. First, because two prior readings of this artefact were correct about a
        # book the company no longer had and neither could say so in its own words.
        "book_identity": {
            "control_arm": book_identity(control, books.get("control_arm")),
            "value_arm": book_identity(value, books.get("value_arm")),
            # Present only when the third arm ran, for the same reason `level_arm` below is
            # absent rather than zero-filled.
            **({"level_arm": book_identity(level_result, books.get("level_arm"))}
               if level_result is not None else {}),
            # THE CROSS-ARM CONTROL, in the same block as the per-arm books so the two cannot
            # be deployed apart. The run already refused above if this is not `true`; it is
            # published so a reader of the file sees the check rather than trusting it ran.
            "same_book_across_arms": agreement,
        },
        "arm_identity": {
            "differing_fields": sorted(
                f for f in CURRENT_POLICY.__dataclass_fields__
                if getattr(CURRENT_POLICY, f) != getattr(VALUE_ARM_POLICY, f)
            ),
            "why_it_matters": (
                "`name` and `renewal_margin_arm` are the only two, and `name` does not reach a "
                "decision. Any third field here means the delta below carries an uncontrolled "
                "variable, which is the defect WORKER_FINDING_THE_NAIVE_ARM_KEEPS_THE_LIVE_TONE"
                "_2026-08-10 recorded on the sibling comparison."
            ),
        },
        "control_arm": control_m,
        "value_arm": value_m,
        # Present only when --level-arm ran. Absent rather than zero-filled: a level arm reported
        # as GBP 0 by a run that never executed it is R15's fail-open shape, and this block is
        # the subject of the level-vs-selection verdict below.
        "level_arm": level_m,
        "level_arm_decision_shape": level_shape,
        # WAS THE ADVANTAGE THE LEVEL OR THE SELECTION? The standing measure of whether widening
        # the world gave the company anything to infer -- see `level_vs_selection`.
        "level_vs_selection": level_vs_selection(control_m, value_m, level_m, level),
        "realised_delta": {
            "net_margin_gbp": delta_net,
            "enterprise_value_gbp": (
                value_m["enterprise_value_gbp"] - control_m["enterprise_value_gbp"]),
            "accounts_at_end": value_m["account_count"] - control_m["account_count"],
            "churned_accounts": value_m["churned_accounts"] - control_m["churned_accounts"],
            "gross_margin_gbp": (
                value_m["total_gross_margin_gbp"] - control_m["total_gross_margin_gbp"]),
            "bad_debt_gbp": value_m["total_bad_debt_gbp"] - control_m["total_bad_debt_gbp"],
        },
        # WHY the net delta is what it is, line by line. Without this the headline is a result
        # with no mechanism, which is the shape that let a GBP 3.08M figure stand for two days.
        "gross_to_net_bridge": gross_to_net_bridge(control, value),
        "operating_cost_off_the_clock": operating_cost_off_the_clock(control, value),
        "churn_volume_attribution": churn_volume_attribution(control, value),
        "decision_shape": shape,
        # THE DENOMINATOR OF `decision_shape`, and it belongs immediately beside it. Every stage
        # between "the world offered a renewal" and "the arm priced it", per arm, with the drop
        # named -- see `renewal_funnel`. Published for the CONTROL too: the control's funnel is
        # the world's own renewal count, which is the only way to read how much of the book this
        # writer can touch at all.
        "renewal_funnel": funnels,
        # The arms' differing denominators, side by side with the mechanism -- `arm_identity`
        # guards the policy fields and this guards the decision population.
        "decision_population": decision_population(funnels),
        # WHICH RENEWALS the two arms do not share, named. `decision_population` says how many of
        # the denominator gap are the value arm's own refusals; this says WHO they are and what
        # the level arm charged on each. Published directly beside it because the count without
        # the roster is what made "which customers does the selection leg lose on" unanswerable
        # from disk for as long as the question has been asked. See `declined_renewals`.
        "declined_renewals": declined_renewals(value, level_result),
        # WHO CHOSE the prices -- the customer or a bound -- as one sentence, above the
        # calibration work, because how well a belief was calibrated is a secondary question
        # on a decision the belief did not make. See `bound_attribution`.
        "bound_attribution": bound_attribution(control, value),
        # Why this run's endpoint counts and the cross-section coupler's disagree, with both
        # populations named. Read from the coupler's artefact, never recomputed.
        "cross_section_reconciliation": cross_section_reconciliation(shape),
        # Was the advantage INFERENCE, or a profitable miscalibration? The two produce the
        # same P&L and completely different conclusions -- see `belief_vs_outcome`.
        "belief_vs_outcome": belief_vs_outcome(value),
        # THE SAME BELIEF, graded against an outcome it did not cause. Published directly beside
        # `belief_vs_outcome` because the pair is the reading: that block's population contains
        # departures the arm's own price rise manufactured, and this one's does not. See
        # `belief_against_control_outcomes` for what is independent here and what still is not.
        "belief_against_control_outcomes": belief_against_control_outcomes(value, control),
        # Does the METHOD have skill -- does the arm's own price rank JOINT value created?
        # The mission's noun, instrumented (atom `A48`). Published directly after
        # `belief_vs_outcome` because the pair is the reading: a high churn AUC beside a flat
        # curve here is a maximiser working correctly on a one-sided objective.
        "method_skill": method_skill(value),
        # WHAT THE HOUSEHOLDS ON EACH ARM'S BOOK KEPT, in pounds, against the published default
        # tariff -- the other side of every net margin above. See `household` where it is built.
        # It is a DIAGNOSTIC (R12) and nothing in the company reads it: the guard is
        # `tests/company/test_household_share_is_not_yet_a_target.py`, which names what releases
        # it (a director decision on the two-sided objective).
        "household_side": household,
        # Names the accounts behind `realised_delta.churned_accounts`. Published
        # beside the delta, never instead of it -- see `churn_roster_diff`.
        "churn_roster_diff": churn_roster_diff(control, value),
        # WHERE the delta comes from, account by account, with its concentration.
        # The roster names who left; this names who MOVED, which is not the same set.
        "margin_movers": margin_movers(control, value),
        "control_credibility": control_credibility(),
        "how_to_read_this": (
            "A positive net-margin delta does NOT establish the thesis on its own. READ "
            "`bound_attribution.headline` FIRST -- it says in one sentence whether the "
            "customer or a bound chose these prices, and an advantage that came from a bound "
            "is no more the company's inference than one that came from access. Then check "
            "three things, all carried above: how many of the arm's answers an endpoint or the "
            "support bound decided rather than the customer (`decision_shape`), how weak the "
            "control is against the regulated allowance (`control_credibility`), and how many "
            "renewals the arm actually priced (`renewals_priced_by_the_arm`) -- a small delta "
            "from an arm that priced almost nothing says nothing about pricing on value. "
            "`renewal_funnel` says WHY that number is what it is, stage by stage, and "
            "`decision_population` says why the arms' denominators differ -- read both before "
            "taking any per-decision figure from this file, and never take one from two arms at "
            "once. A "
            "NEGATIVE delta is a result and not a defect: the arm maximises the company's own "
            "beliefs, so it loses exactly to the degree those beliefs are wrong, and finding "
            "that out is what this experiment is for."
        ),
    }
    # LAST, because it audits the assembled artefact rather than the parts. Published INTO the
    # file so a reader holds the verdict beside the figures it is about; `main` exits non-zero
    # on a failure, so a mislabelled run is loud at the terminal as well as in the JSON.
    artefact["clock_audit"] = clock_audit(artefact)
    return artefact


# ---------------------------------------------------------------------------
# THE NOISE FLOOR -- what does the level/selection split do when ONLY the draw moves?
# ---------------------------------------------------------------------------
#
# WHY THIS IS A COMMITTED MODE AND NOT A SCRATCHPAD. The split above reports `selection_gbp` as a
# difference between two arms over ~30 renewals, and every reading of it so far has assumed the
# difference means something. It cannot be read at all until somebody has measured what the SAME
# comparison does when nothing changes except WHICH households are drawn elastic. That measurement
# existed only as a /tmp script, so no commit reproduced it and nothing tested it -- and the first
# version of it patched a symbol the decision had stopped calling, which made every seed run the
# identical world and returned the most flattering answer available (a noise floor of zero).

#: The module that DRAWS a household's elasticity, and the module whose churn decision READS it.
#: Named as strings, not imported, because the whole point of `resolve_elasticity_symbol` is to
#: resolve the name through the decision's own import rather than pin a second copy of it here.
ELASTICITY_DRAW_MODULE = "simulation.population_draw"
ELASTICITY_DECISION_MODULE = "simulation.customer_events"


def resolve_elasticity_symbol(decision_module: str = ELASTICITY_DECISION_MODULE,
                              draw_module: str = ELASTICITY_DRAW_MODULE) -> str:
    """The elasticity symbol THE CHURN DECISION IMPORTS -- read off the decision's own source.

    A NOISE FLOOR IS A HARNESS KEYED TO A STRUCTURE THAT CAN MOVE, so it must not carry its own
    copy of the name. On 2026-08-27 the decision moved from `price_sensitivity_for_customer` (a
    segment level) to a continuous per-household elasticity; the harness went on patching the old
    name, reached nothing, and reported a spread of zero across seeds -- a plausible number from a
    measurement of nothing, which is R15's FAIL-SILENT shape and worse than a crash.

    So the name is READ, never written down: this parses `decision_module` and returns the single
    name it imports from `draw_module`. A rename that moves both sides is followed automatically;
    a rename that leaves the decision importing something else, or importing nothing from the draw
    module at all, RAISES here rather than silently measuring a disconnected symbol. More than one
    such import is equally refused -- with two candidates this tool cannot know which one the
    decision's price response consumes, and guessing is how the original defect happened.
    """
    spec = importlib.util.find_spec(decision_module)
    if spec is None or not spec.origin:
        raise AssertionError(
            f"cannot locate `{decision_module}` on disk, so the symbol the churn decision imports "
            "cannot be read. Refusing to guess it -- a noise floor patched onto a guessed name is "
            "a measurement of nothing that reports a spread of zero.")
    tree = ast.parse(Path(spec.origin).read_text(encoding="utf-8"))
    names = sorted({
        alias.name
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom) and node.module == draw_module
        for alias in node.names
    })
    if len(names) != 1:
        raise AssertionError(
            "`{}` imports {} name(s) from `{}` ({}) -- this tool needs EXACTLY one to know which "
            "symbol the price response actually calls. Re-point it deliberately rather than "
            "letting it patch a symbol nothing reads.".format(
                decision_module, len(names), draw_module, names or "none"))
    return names[0]


def _spread(values: list) -> dict:
    """Mean/sd/range over the seeds, with `n` carried so a reader can weigh it."""
    vals = [v for v in values if v is not None]
    if not vals:
        return {"n": 0, "mean": None, "stdev": None, "min": None, "max": None, "range": None,
                "why_empty": "no seed produced this figure"}
    return {
        "n": len(vals),
        "mean": statistics.mean(vals),
        # Population of ONE has no spread -- reported as None, never as 0.0, because a zero here
        # is exactly the reading the disconnected-patch defect produced (R15 fail-open).
        "stdev": statistics.stdev(vals) if len(vals) > 1 else None,
        "min": min(vals),
        "max": max(vals),
        "range": max(vals) - min(vals),
    }


#: The two halves the floor can be cut into, and the one word each cut is named by in the artefact.
#: `only` re-draws the households the arm actually PRICED and holds every other household at the
#: run's own base seed; `except` is its exact mirror. `all` is the undecomposed floor -- the mode
#: every floor before 2026-08-29 ran in, kept as the default so an unqualified call is unchanged.
REDRAW_MODES = ("all", "only", "except")

# ---------------------------------------------------------------------------
# WHICH QUANTITY THE FLOOR RE-DRAWS -- the axis the modes above cut, added 2026-09-10
# ---------------------------------------------------------------------------
#
# THE MODE SAYS WHICH HALF OF THE BOOK, AND UNTIL NOW NOTHING SAID WHICH QUANTITY, because there
# was only one: the per-household elasticity. That turned out to be a quantity the rest of the book
# DOES NOT HAVE. The elasticity draw sits inside `if differential:` in
# `simulation.customer_events.roll_lifecycle_event`, which needs an offered rate, so only the
# households the value arm priced ever reach it -- 298 calls from 67 accounts, ZERO outside the
# arm's 100-account roster (`value_cycle_ab_s1_floor_partition_probe_20260910.json`, confirmed by
# the nine-seed production leg refusing on its first seed). `--redraw-mode except` re-draws the
# complement of the priced roster, and on this book that complement is EMPTY.
#
# AND IT GETS WORSE AS THE ARM GETS BETTER. The roster swallows more of the complement every time
# the arm prices more of the book, so no amount of waiting or re-running fixes it: the two are the
# same set by construction, and the instrument degrades in exactly the direction the company is
# trying to move. That is the defect this axis exists to route around.
#
# THE CHURN ROLL IS REACHED BY MORE OF THE BOOK. `churn_roll_for_renewal` is taken by every billing
# account reaching a renewal point with churn-model data, priced or not, ABOVE and OUTSIDE the
# elasticity guard. It is the churn cascade itself rather than an input to it, which is what the
# `except` half was always trying to vary.
#
# AND "MORE" IS NOT "ENOUGH" -- THE FIRST DRAFT OF THIS BLOCK SAID "the quantity the rest of the
# book HAS", AND THE PROBE REFUTED IT THE SAME DAY. `value_cycle_ab_floor_partition_probe_both_
# keys.json` (world 39a192ce04c1eda8, commit a9ae86351): 315 rolls from **70** accounts against 298
# elasticity draws from 67, with only **2** of the 70 outside the arm's 100-account roster. So the
# re-key turns `except_leg_would_refuse` from true to false and buys a two-household `V_rest`,
# which is the same category the five-account one on disk was already ruled inadequate.
#
# THE REAL CONSTRAINT IS THE FUNNEL, NOT THE KEY, and that is the more useful finding. The book
# settled in this window is 164 accounts and only 70 reach a renewal point at all; the arm's roster
# is 100. A roster of 100 inside a rolling population of 70 has almost no complement along ANY
# draw. No re-keying reaches the rest of the book, because the rest of the book does not renew
# here. What would is a longer window or a funnel that offers renewals more widely -- neither of
# which is a change to this tool.
#
# THE TWO KEYS DO NOT PARTITION EACH OTHER, and that is stated here rather than discovered
# downstream. An `only` leg keyed to elasticity and an `except` leg keyed to the churn roll re-draw
# two DIFFERENT quantities over two different halves; their variances have no reason to sum, and
# `v_only / (v_only + v_except)` is then a ratio of two things that count differently -- two correct
# figures whose ratio is not a quantity. `decompose_floor` refuses the share and the reconciliation
# on a mixed-key split and publishes the one figure that needs only the `except` leg. See
# `KEYS_DERIVED_FROM_A_ONE_CALL_STREAM_PARTITION`.

#: The module holding the churn cascade's own per-renewal draw, and the symbol inside it. Unlike
#: the elasticity symbol this one is NOT read out of an import statement, because there is none to
#: read: the decision calls it unqualified from its own module globals. That is exactly why
#: `setattr` on the module intercepts it, and why a rename makes `getattr` return None and
#: `noise_floor` RAISE rather than quietly re-drawing nothing.
CHURN_ROLL_MODULE = "simulation.customer_events"
CHURN_ROLL_SYMBOL = "churn_roll_for_renewal"

#: The keys a floor leg can be keyed to. `elasticity` is every leg run before 2026-09-10 and stays
#: the default, so an unqualified call is unchanged.
REDRAW_KEYS = ("elasticity", "churn_roll")


def _elasticity_redraw_patch(real, seed: int, in_scope, calls: dict):
    """Re-seed ONE household's elasticity, holding every other household at the caller's own seed.

    THE HELD-FIXED HALF IS HELD AT `_base_seed`, THE ARGUMENT THE CALLER PASSED. The call site
    passes `run_base_seed()`, so handing it straight back is exactly "this household was not
    re-drawn"; substituting a constant would silently re-draw the held half onto a third world.
    """
    def patched(customer_id, _base_seed, curriculum=None):
        calls["n"] += 1
        if not in_scope(customer_id):
            calls["held"] += 1
            return real(customer_id, _base_seed, curriculum)
        calls["redrawn"] += 1
        calls["ids"].add(customer_id)
        return real(customer_id, seed, curriculum)
    return patched


def _churn_roll_redraw_patch(real, seed: int, in_scope, calls: dict):
    """Re-roll ONE household's renewal dice, passing every other household through untouched.

    THE HELD HALF CALLS THE REAL FUNCTION, so it is byte-identical to an unpatched run -- the same
    guarantee the elasticity leg gets by handing back the caller's seed, obtained here the only way
    available, because `churn_roll_for_renewal` takes no seed to hand back.

    AND THE RE-DRAWN HALF CARRIES THE SEED IN THE STRING RATHER THAN IN THE WORLD. The production
    signature deliberately has no `base_seed` parameter: threading the run seed into that string
    would move every roll in the 2016-2025 record, which is a baseline decision and not a harness
    convenience. So the substitute composes its own stream. `Random(<any string>).random()` is
    uniform on [0, 1) for every seed string, so this is the SAME distribution re-drawn, not a
    different one -- which is what makes the spread across seeds an error bar rather than a
    comparison of two worlds.

    THE PREFIX IS NAMESPACED (`floor{seed}_`) so a re-drawn roll can never collide with the real
    stream of some other account+term. Without it, seed 11111 re-drawing account `A` at term `T`
    would hand it the untouched roll of an account literally named `11111_A` -- a collision that
    would show up as a suspiciously well-behaved leg and nothing else.
    """
    def patched(billing_account, term_start_str):
        calls["n"] += 1
        if not in_scope(billing_account):
            calls["held"] += 1
            return real(billing_account, term_start_str)
        calls["redrawn"] += 1
        calls["ids"].add(billing_account)
        return random.Random(
            "floor{}_{}_{}".format(seed, billing_account, term_start_str)).random()
    return patched


def resolve_redraw_target(redraw_key: str, symbol: str | None = None) -> tuple[str, str, object]:
    """(module, symbol, patch factory) for a redraw key -- the one place the two legs differ.

    `symbol` overrides the resolved name and exists for the R15 mutation that points a leg at a
    dead symbol: the harness must go RED there rather than run a byte-identical world and report a
    spread of zero, which is the most flattering answer available and a measurement of nothing.
    """
    if redraw_key not in REDRAW_KEYS:
        raise AssertionError(
            "`redraw_key` must be one of {}; got {!r}. A floor that does not name the quantity it "
            "re-drew cannot be reconciled against one that does.".format(REDRAW_KEYS, redraw_key))
    if redraw_key == "elasticity":
        return (ELASTICITY_DRAW_MODULE, symbol or resolve_elasticity_symbol(),
                _elasticity_redraw_patch)
    return (CHURN_ROLL_MODULE, symbol or CHURN_ROLL_SYMBOL, _churn_roll_redraw_patch)


def partition_probe(roster: list[str], report_end: str | None = None, runner=None) -> dict:
    """ONE pass, nothing re-drawn: which households take which draw, and how the roster cuts them.

    THE QUESTION A FLOOR LEG CANNOT ASK CHEAPLY. `noise_floor` refuses an `except` leg whose
    complement is empty -- correctly -- but it refuses after a full three-arm pass per seed, so
    "is this key reachable by the rest of the book at all" costs the whole leg to find out. It cost
    exactly that on 2026-09-10: the nine-seed production run died on seed 11111 after 39 minutes.
    This runs the same single pass and answers the question for BOTH keys at once.

    THE RECORDERS ARE PASS-THROUGH AND THAT IS THE WHOLE DESIGN. Each wrapper counts and then
    calls the real function with the arguments it was given -- no seed substituted, no value
    changed. So the world this probe observes is byte-for-byte the world an unpatched run
    produces, and `selection_gbp_this_pass` is directly comparable to the base run rather than
    being a fourth number that has to be explained. A probe that perturbed what it measures could
    not answer "is the complement empty" without also changing who is in it.

    WHY IT COUNTS BOTH KEYS IN ONE PASS RATHER THAN ONE EACH. Two passes would answer the same two
    questions at twice the cost and would leave the cross-tabulation -- how many accounts roll but
    never draw, which is the exact size of the reachable complement -- as a comparison between two
    runs rather than a fact about one.

    NO VERDICT AND NO THRESHOLD. It publishes `*_would_refuse` per key, which is `noise_floor`'s
    own guard re-evaluated on these counts and not a judgement about whether a leg is worth
    running; and it publishes the outside-roster account ids so a reader can check the cut rather
    than take it.
    """
    scope = frozenset(roster)
    draw_module = importlib.import_module(ELASTICITY_DRAW_MODULE)
    elasticity_name = resolve_elasticity_symbol()
    roll_module = importlib.import_module(CHURN_ROLL_MODULE)
    real_elasticity = getattr(draw_module, elasticity_name, None)
    real_roll = getattr(roll_module, CHURN_ROLL_SYMBOL, None)
    if real_elasticity is None or real_roll is None:
        raise AssertionError(
            "cannot probe: `{}.{}` is {} and `{}.{}` is {}. A probe that silently skipped a key "
            "would report an empty complement for it, which is the exact reading this exists to "
            "distinguish from a real one.".format(
                ELASTICITY_DRAW_MODULE, elasticity_name,
                "missing" if real_elasticity is None else "present",
                CHURN_ROLL_MODULE, CHURN_ROLL_SYMBOL,
                "missing" if real_roll is None else "present"))

    tally = {"elasticity": {"calls": 0, "ids": set()}, "churn_roll": {"calls": 0, "ids": set()}}
    # BY ARM, because "the flat control arm reads the elasticity draw" (the W2_20 placebo,
    # 2026-10-08) is a claim about ONE arm and the pooled tally cannot answer it. The arms run
    # serially in this process, each inside `policy_scope`, so the active policy's name is the arm.
    by_arm: dict = {"elasticity": {}, "churn_roll": {}}

    def _count(key, account):
        tally[key]["calls"] += 1
        tally[key]["ids"].add(account)
        arm = by_arm[key].setdefault(active_policy().name, {"calls": 0, "ids": set()})
        arm["calls"] += 1
        arm["ids"].add(account)

    def elasticity_recorder(customer_id, base_seed, curriculum=None):
        _count("elasticity", customer_id)
        return real_elasticity(customer_id, base_seed, curriculum)

    def roll_recorder(billing_account, term_start_str):
        _count("churn_roll", billing_account)
        return real_roll(billing_account, term_start_str)

    setattr(draw_module, elasticity_name, elasticity_recorder)
    setattr(roll_module, CHURN_ROLL_SYMBOL, roll_recorder)
    try:
        result = (runner or (lambda: run_value_cycle_ab(
            report_end=report_end, level_arm=True)))()
    finally:
        setattr(draw_module, elasticity_name, real_elasticity)
        setattr(roll_module, CHURN_ROLL_SYMBOL, real_roll)

    keys = {}
    for key, counted in tally.items():
        ids = counted["ids"]
        outside = sorted(ids - scope)
        keys[key] = {
            "calls": counted["calls"],
            "accounts_that_drew": len(ids),
            "roster_accounts_that_drew": len(ids & scope),
            "roster_accounts_that_never_drew": len(scope - ids),
            "accounts_that_drew_outside_the_roster": len(outside),
            #: THE IDS, CAPPED, so a peopled complement can be spot-checked and an empty one is
            #: an empty list rather than a claim. The cap is a file-size bound and nothing else,
            #: and `accounts_that_drew_outside_the_roster` above is the untruncated count.
            "outside_accounts": outside[:200],
            "outside_accounts_truncated": len(outside) > 200,
            #: `noise_floor`'s OWN guards re-evaluated on these counts -- not a recommendation.
            #: `only` refuses when no roster account drew; `except` when no outside account did.
            "only_leg_would_refuse": not (ids & scope),
            "except_leg_would_refuse": not outside,
            "by_arm": {
                arm: {"calls": c["calls"], "accounts_that_drew": len(c["ids"]),
                      "roster_accounts_that_drew": len(c["ids"] & scope),
                      "accounts": sorted(c["ids"])[:200]}
                for arm, c in sorted(by_arm[key].items())},
        }
    lvs = (result.get("level_vs_selection") or {})
    return {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "produced_at_commit": producing_commit(),
        "world_identity": world_identity(),
        "book_identity": (result.get("book_identity") or {}).get("control_arm"),
        "report_end": report_end,
        "roster_size": len(scope),
        "symbols": {
            "elasticity": f"{ELASTICITY_DRAW_MODULE}.{elasticity_name}",
            "churn_roll": f"{CHURN_ROLL_MODULE}.{CHURN_ROLL_SYMBOL}",
        },
        "keys": keys,
        #: THE CROSS-TABULATION, which is the reachable complement's size and the reason both keys
        #: are counted in one pass. An account here rolls the churn dice and never draws an
        #: elasticity: it is in the rest of the book, it HAS a quantity, and the elasticity-keyed
        #: `except` leg could never see it.
        "accounts_that_roll_but_never_draw": len(
            tally["churn_roll"]["ids"] - tally["elasticity"]["ids"]),
        "accounts_outside_the_roster_that_roll": len(tally["churn_roll"]["ids"] - scope),
        "selection_gbp_this_pass": lvs.get("selection_gbp"),
        "clock": lvs.get("clock"),
        "what_this_is": (
            "Which households actually take each re-drawable draw on the full window, and how the "
            "value arm's priced roster cuts them. ONE pass with PASS-THROUGH recorders on both "
            "symbols -- nothing is re-seeded, so this is the base world and `selection_gbp_this_"
            "pass` is the base run's own figure."),
        "how_to_read_this": (
            "`keys.<key>.except_leg_would_refuse` is the whole result for that key: true means a "
            "floor leg keyed to it CANNOT measure the rest of the book on this book, because the "
            "complement of the priced roster never takes that draw. It is a fact about the "
            "instrument and not about the world, and it gets WORSE as the arm prices more of the "
            "book, because the roster swallows the complement it would re-draw."),
    }


def priced_accounts_from(artefact: Path) -> list[str]:
    """The households the value arm priced, read off a three-arm artefact's own funnel.

    READ, NEVER WRITTEN DOWN, for the reason `resolve_elasticity_symbol` is: a hand-copied roster
    would go on naming `C1..C9` after the book stopped containing them, and the leg would then
    hold the whole population fixed while reporting a spread of zero for the priced side -- the
    flattering answer, from a measurement of nothing.

    ONE SET FOR BOTH LEGS, TAKEN FROM ONE REFERENCE RUN. The priced roster moves a little with the
    seed (an account that churns earlier stops being offered a renewal), so resolving it per seed
    would make the two legs cut the population along a line that moves between them -- and then
    their variances would not be a decomposition of anything, because the pieces would neither
    partition nor cover. The reference run's roster is used for every seed and every leg, and it
    is written into the artefact so a reader can see WHICH line was cut along.
    """
    data = json.loads(Path(artefact).read_text(encoding="utf-8"))
    funnel = ((data.get("renewal_funnel") or {}).get("value_arm") or {})
    accounts = [a for a in (funnel.get("accounts_the_arm_priced") or []) if isinstance(a, str)]
    if not accounts:
        raise AssertionError(
            "`{}` carries no `renewal_funnel.value_arm.accounts_the_arm_priced`, so there is no "
            "priced roster to cut the floor along. Refusing to fall back to 'everybody' -- that "
            "would silently make the `only` leg the undecomposed floor and the `except` leg a "
            "spread of zero.".format(artefact))
    return sorted(set(accounts))


# `SEMS_TO_STATE_A_SIGN = 2.0` LIVED HERE AND IS DELETED (2026-09-18). It was the LAST written-down
# spelling of this bar, and naming it in one place fixed the wrong half of the problem: a constant
# applied to every family size is one implementation of a rule that is not constant. The sem it
# grades is `stdev / sqrt(n)` where the stdev is estimated from the same `n` draws as the mean, so
# the honest bar is the two-sided t point on `n - 1` degrees of freedom -- 2.306 at nine seeds,
# 2.201 at twelve, 2.110 at eighteen. A fixed 2.0 is short at every family this instrument has ever
# drawn and short by MORE as the family shrinks, which is exactly backwards.
#
# WHY THE DELETION AND NOT A NEW VALUE. While the name existed it was reachable as a default
# parameter, and a retired constant alive through a defaulted parameter is a home nobody greps for.
# The bar now has ONE home, `sems_to_state_a_sign` below, and every caller reaches it through `n`.
#
# NOTHING ON DISK FLIPPED. Every floor artefact in `docs/observability/` was re-graded at both bars
# before this landed: twelve families, and the verdict is identical under 2.0 and under t(n-1) on
# all twelve -- so this change is a repair to the RULE and not a restatement of any published
# figure. Said here because a bar move that silently re-graded a live claim would be the more
# expensive thing, and the only way a reader can know it did not is to be told it was checked.


def distance_to_a_sign(mean, stdev, n, sems_needed: float | None = None) -> dict:
    """HOW FAR THIS FAMILY IS FROM STATING A SIGN, and how many seeds would close the gap.

    THE DEFECT THIS SERVES (2026-09-10). The floor published `selection_distinguishable_from_zero:
    false` and stopped. A reader learned that the sign is unstateable and could not learn whether
    it is unstateable by a hair or by a mile, nor what it would take -- and those license opposite
    decisions. At the nine-seed family the answer is 1.79 sems against 2.0 and twelve seeds, i.e.
    three more draws; a reader given only `false` would reasonably have concluded the instrument
    was hopeless and stopped drawing. The Lane 0 direction that commissioned the extension quoted
    `sems_from_zero`, `sems_needed_to_state_a_sign` and `seeds_needed_to_state_a_sign` as things
    this artefact and the page already said. `grep -rn sems_from_zero` over the whole tree
    returned nothing: the numbers had been worked out by hand, in a sentence, and never landed.

    THE PROJECTION IS ARITHMETIC AT TODAY'S MEAN AND SD AND IT IS NOT A FORECAST. `seeds_needed`
    inverts the same inequality the verdict applies -- `|mean| > k * sd / sqrt(n)` -- for `n`,
    holding the mean and the sd where they are. New draws move BOTH: that is the entire reason
    they are worth taking, and it is why this must never be read as "draw three more and the sign
    appears". It answers the narrow question "how many draws would this family need if it turned
    out to be exactly what it currently looks like", which is the question a reader deciding
    whether to spend six machine-hours actually has.

    STRICTNESS IS CARRIED, NOT ROUNDED PAST. The verdict is a STRICT `>`, so the seed count is the
    smallest integer strictly greater than `(k * sd / |mean|)^2`, never `ceil` of it -- at an exact
    integer those two differ by one, and the one they differ by is the one that flips the verdict.

    THE TIE TO THE VERDICT IS THE CONTROL. `n >= seeds_needed` is algebraically identical to
    `|mean| > k * sd / sqrt(n)`, so a family's `distinguishable` flag and its `seeds_needed` can be
    checked against each other by anyone holding the artefact, and
    `test_the_seed_count_and_the_verdict_are_the_same_inequality` does. They are computed by
    different expressions here on purpose: an agreement between two spellings of one inequality is
    evidence, an agreement between one spelling and itself is not.

    `sems_needed` DEFAULTS TO THE FAMILY'S OWN BAR AND NO LONGER TO A CONSTANT (2026-09-18). It was
    `SEMS_TO_STATE_A_SIGN = 2.0`, which made this function a second home for a rule that is not a
    constant at all -- and a home reachable only through a defaulted parameter, which is the
    hardest kind to find. `None` now means "the bar this family's own size earns", which is the
    only answer any caller here has ever wanted. An explicit float is still honoured, for the one
    legitimate use: asking what a DIFFERENT bar would have said, which is what a control comparing
    two rules does.

    AND THE COUNT IS SOLVED SELF-CONSISTENTLY WHEN THE BAR IS DERIVED. Inverting in closed form
    holds the multiplier at today's `n` while solving for a larger family -- charging the bigger
    family the smaller one's tail, which overstates the answer (15 where 14 is honest on this
    book's selection leg). `seeds_to_state_a_sign` scans instead, because `t(m-1)` has no algebraic
    inverse in `m`. The closed form is kept for an explicitly-passed fixed bar, where it is exact.

    AND THE COUNT IS BOUNDED AT THE SOURCE (2026-09-22). The count scales as `(t·s/|m|)^2`, so the
    ESTIMATE SITS IN THE DENOMINATOR -- and it is worth asking only when that estimate has failed
    its own sign bar, which IS the statement that the denominator's interval at that bar contains
    zero. A denominator that may be zero gives a quotient with no upper bound, so in the one state
    where a reader wants the number there is no finite number to give. `seeds_needed_to_state_a_sign`
    therefore carries an integer ONLY when the family clears its bar -- where the count is at most
    `n` and the seeds are already in hand -- and is `None` with a named reason otherwise, beside
    `seeds_needed_interval` carrying the arithmetic and the two endpoint prices.

    THIS IS THE THIRD INSTANCE OF ONE RULE AND THE FIRST AT ITS SOURCE. 06e316ae4 removed the bare
    count from one page key and 5742edb1c from another; both left this function writing it into
    every artefact it draws, so every consumer that read an artefact rebuilt the defect. That is
    the VAT shape CLAUDE.md names -- one requirement, several implementations, fixed in one of them
    and live in the others -- and the fix belongs here, upstream of all of them.

    THE ARITHMETIC IS NOT DELETED, IT IS RENAMED OUT OF THE GRAMMAR OF A PLAN.
    `seeds_at_the_point_estimate` carries it in BOTH states. Withholding the measurement would hide
    the only arithmetic in hand; publishing it as `needed` promises a reader that drawing that many
    settles the question, which is the claim that is false. It is also what keeps
    `test_the_seed_count_and_the_published_verdict_are_the_same_inequality` able to cross-check two
    spellings of one inequality over the WHOLE sweep rather than over its clearing half.

    FAILS CLOSED. A mean of exactly zero needs infinitely many seeds and yields `None` with a
    named reason, never a large integer that reads like a plan.
    """
    mean_f, stdev_f = _num(mean), _num(stdev)
    # THE BAR IS RESOLVED BEFORE THE GUARD, so an unreadable `n` refuses through the same door as
    # an unreadable mean rather than through a `None` bar that reads like a different fault.
    derived = sems_needed is None
    sems = _num(sems_to_state_a_sign(n) if derived else sems_needed)
    if mean_f is None or stdev_f is None or not isinstance(n, int) or n < 2 or sems is None:
        return {
            "available": False,
            "why_not": ("a distance to a sign needs a mean, a standard deviation and at least two "
                        "seeds; this family reports mean={!r}, stdev={!r}, n={!r}".format(
                            mean, stdev, n)),
        }
    sem = stdev_f / math.sqrt(n)
    sems_from_zero = abs(mean_f) / sem if sem > 0 else None

    def price_at(denominator):
        """The seed count this family would need if its mean were `denominator`.

        The SAME method the point estimate uses, so the endpoints and the point can never be
        computed two different ways: a scan when the bar is derived (t(m-1) has no algebraic
        inverse in `m`), the exact closed form when the caller pinned the bar.
        """
        if denominator == 0.0:
            return None
        if derived:
            return seeds_to_state_a_sign(denominator, stdev_f)
        return int(math.floor((sems * stdev_f / abs(denominator)) ** 2)) + 1

    point = price_at(mean_f)
    if mean_f == 0.0:
        why = ("this family's mean is exactly zero, so no number of seeds separates it from zero "
               "and the count is undefined rather than large")
    elif point is None:
        why = ("no family below {} seeds states a sign at its own bar, which is the instrument "
               "saying it cannot settle this rather than a count a reader could act on".format(
                   _SEEDS_SEARCH_CEILING))
    else:
        why = None

    # THE GATE, KEYED TO THE DENOMINATOR'S INTERVAL AND NOT TO TODAY'S COUNT. This is the same
    # inequality the artefact's verdict publishes: clearing the bar IS the statement that the
    # denominator's interval at that bar excludes zero, and it is the only state in which the
    # quotient below has an upper bound. Written as the verdict rather than via `sems_from_zero`
    # so a zero spread -- where `sems_from_zero` is `None` and the sign is certain -- reaches the
    # branch it belongs in instead of the refusing one.
    clears_bar = abs(mean_f) > sems * sem
    low, high = mean_f - sem, mean_f + sem
    if clears_bar:
        seeds_needed, interval = point, None
    else:
        seeds_needed = None
        interval = {
            "at_the_point_estimate": point,
            "denominator_gbp": mean_f,
            "denominator_error_gbp": sem,
            "denominator_one_error_low_gbp": low,
            "denominator_one_error_high_gbp": high,
            "price_at_the_low_end_of_the_denominator": price_at(low),
            "price_at_the_high_end_of_the_denominator": price_at(high),
            # NAMED FOR THE DENOMINATOR'S POSITION, NEVER THE PRICE'S. A denominator further from
            # zero is CHEAPER, so the prices come back in the opposite order to the bounds that
            # produced them, and naming them by the price would invite exactly the min/max reading
            # this block exists to refuse.
            "these_two_are_not_a_range": (
                "The two prices above are the ends of the DENOMINATOR's interval, not the ends of "
                "the PRICE's. The price is not monotone between them: it rises without limit as "
                "the denominator approaches zero, and this denominator's own interval {}contains "
                "zero.".format("" if low <= 0.0 <= high else "at its own sign bar ")),
            "has_no_upper_bound": True,
            "search_ceiling_seeds": _SEEDS_SEARCH_CEILING,
        }
        why = why or (
            "NO SEED COUNT IS PUBLISHED FOR THIS FAMILY AND NO LARGER ONE WOULD CHANGE THAT. The "
            "count scales as (t x sd / |mean|)^2, so the estimate sits in the DENOMINATOR, and it "
            "is asked only when that estimate has failed its own sign bar -- which is the "
            "statement that the denominator's interval at that bar contains zero. A denominator "
            "that may be zero prices the question at no finite number of draws. The arithmetic at "
            "this family's point estimate is `seeds_at_the_point_estimate` and the two endpoints "
            "one standard error either side are published beside it; they are not a range, "
            "because the quantity diverges between them.")
    return {
        "available": True,
        "sems_from_zero": sems_from_zero,
        "sems_needed_to_state_a_sign": sems,
        # WHERE THE BAR CAME FROM, on the artefact rather than in this file. A bar that moves with
        # the sample is only honest if a reader holding the JSON can tell it moved and why; a
        # caller that pinned it says so here, so a fixed bar can never be mistaken for the rule.
        "sems_needed_is_derived_from_the_family_size": derived,
        "seeds_needed_to_state_a_sign": seeds_needed,
        # THE ARITHMETIC, UNDER A NAME THAT IS NOT A PLAN. Published in BOTH states -- it is the
        # only figure in hand and withholding it would hide the measurement rather than bound it --
        # and it is what a reader reconciles `seeds_in_hand` against. `needed` above promises that
        # drawing that many settles the question; `at_the_point_estimate` promises only that this
        # is what the inequality returns at today's mean and spread, which is all that is true.
        "seeds_at_the_point_estimate": point,
        # THE PRICE'S OWN INTERVAL, non-null exactly when the count is withheld. See the docstring.
        "seeds_needed_interval": interval,
        "seeds_in_hand": n,
        "sign_if_it_were_stateable": (
            None if mean_f == 0.0 else ("negative" if mean_f < 0 else "positive")),
        "seeds_needed_unavailable_because": why,
        "what_this_count_is": (
            "the seeds this family would need IF its mean and standard deviation stayed exactly "
            "where they are. New draws move both -- that is why they are worth taking -- so this "
            "is the price of the question at today's estimate and never a forecast that the sign "
            "will appear."),
        "how_to_read_the_distance": (
            "`sems_from_zero` below `sems_needed_to_state_a_sign` means the sign is NOT stateable "
            "and says by how much. It is not a cue to re-run until a seed agrees (R12): the seed "
            "set is fixed before the draw and the answer is whatever it returns."),
    }


def bound_on_its_shape(rows: list, key: str, spread: dict, sem, distinguishable) -> dict:
    """The sem, sign verdict and `distance_to_a_sign` a family may publish, given its SHAPE.

    ONE HOME FOR THE REFUSAL, three producers. Both floor writers here and the fold's `_leg` computed
    `sd/sqrt(n)` and never asked whether the draws were one quantity wobbling or a switch between
    two states -- and on a switch the sem prices the wrong unknown (the 18-seed HEAD family: a
    separation of 9.4, published as 0.31 errors from zero with a seed price near 717). The check is
    `selection_residual_decomposition.gaussian_or_mixture_bound`; imported here, not at the top,
    because that module imports this one.

    A spread passes through unchanged. A switch returns `sem_gbp: None`, a sign verdict taken from
    the mixture interval, and a `distance_to_a_sign` that refuses with the interval as its reason.
    """
    from tools.selection_residual_decomposition import gaussian_or_mixture_bound
    shape = gaussian_or_mixture_bound(rows, key)
    if shape["gaussian_licensed"]:
        return {"sem_gbp": sem, "distinguishable_from_zero": distinguishable,
                "distance_to_a_sign": distance_to_a_sign(
                    spread.get("mean"), spread.get("stdev"), spread.get("n")),
                "residual_shape": shape}
    return {"sem_gbp": None,
            "distinguishable_from_zero": shape["sign_if_stateable"] is not None,
            "distance_to_a_sign": {"available": False, "why_not": shape["why_no_sem"],
                                   "mean_interval_gbp": shape["mean_interval_gbp"]},
            "residual_shape": shape}


#: What every member of a fold must agree on before their seeds are one family. Each is a property
#: that makes two runs measurements of DIFFERENT quantities when it differs, so pooling across it
#: would produce a spread of the difference rather than a spread of the figure.
FOLD_MUST_AGREE = (
    ("world_identity.digest", "the departure surface the world was running at -- a spread measured "
                              "where customers leave at one rate is not an error bar on a figure "
                              "measured where they leave at another"),
    ("redraw_scope.mode", "which half of the book was re-drawn -- the `only` and `except` legs "
                          "partition the undecomposed variance and neither bounds the whole"),
    ("clock", "which clock the figures are on -- the gap between this run's two clocks is larger "
              "than every contrast the spread bounds, so a mixed family would publish that gap as "
              "seed noise"),
    ("symbol_patched", "which symbol was re-drawn -- a rename makes two runs vary different things "
                       "under one label"),
)


def _dotted(artefact: dict, path: str):
    """`a.b` out of nested dicts, or None. Missing and null are the same answer here: unknown."""
    node = artefact
    for part in path.split("."):
        if not isinstance(node, dict):
            return None
        node = node.get(part)
    return node


def fold_floors(members: list[dict], sources: list[str] | None = None,
                tolerance_gbp: float = 0.005) -> dict:
    """Pool several noise-floor runs into ONE family, or refuse and name which one broke it.

    WHY THIS EXISTS. `selection_gbp`'s sign is unstateable at nine seeds for want of draws alone,
    and a draw costs three full decade passes at a measured 6.4-11 GB peak -- so the seeds arrive a
    few at a time, from different lanes, hours apart, at different commits. Until 2026-09-10 the
    only way to grow the family was to re-run the whole thing, which throws away every seed already
    paid for. Folding is what makes an nine-seed family and a nine-seed run into an eighteen-seed
    family without re-drawing anything.

    THE REPRODUCTION CHECK IS THE WHOLE CONTROL, AND IT IS WHY THIS IS NOT A CONCATENATION.
    Members drawn at different commits are only one family if the code motion between them did not
    move this quantity. That is not assumable and it is not arguable -- but it IS measurable,
    whenever two members share a seed: the same seed in the same world under two trees must return
    the same `selection_gbp`. So a shared seed is not a duplicate to be quietly de-duplicated, it
    is EVIDENCE, and this refuses the fold when it disagrees rather than keeping the newer value.

    The page already states this exact gap and states that it cannot close it --
    `_floor_tree_pairing.caveat`: *"sizing it needs the same seed drawn under both trees"*. A fold
    whose members overlap has that measurement in hand.

    A FOLD WITH NO OVERLAP IS ALLOWED AND SAYS SO. Refusing it would be the wrong trade: the
    members may genuinely share a producing commit, in which case there is nothing to check. What
    is never allowed is silence -- `reproduction.checked` is False with a reason, the artefact's
    `producing_commit` fails closed to None, and the page's own unstamped branch then tells the
    reader the width and the figure are not two readings of one tree.

    WHY `producing_commit` FAILS CLOSED. A folded family drawn at three commits has no single
    producing commit, and picking the newest would let `_floor_tree_pairing` report `same_tree`
    against a member that contributed a third of the seeds. `None` routes to that function's
    "UNSTAMPED IS ITS OWN ANSWER AND NEVER THE FLATTERING ONE" branch, which is the honest one.
    When every member DOES share a commit the fold carries it, so this goes quiet on its own.

    `tolerance_gbp` is half a penny because that is the unit the reproduction has historically been
    checked in -- seed 11111 has returned +1,260.9261999999871 at three consecutive commits and the
    differences that matter have been £38.96 to £61.38, four orders of magnitude larger. It is not
    a knob for making a disagreement go away.
    """
    if len(members) < 2:
        raise AssertionError(
            "a fold needs at least two floor runs; got {}. Folding one run is a copy, and calling "
            "it a fold would put a `folded_from` block on an artefact nothing was pooled "
            "into.".format(len(members)))
    names = list(sources or []) or ["member {}".format(i) for i in range(len(members))]
    if len(names) != len(members):
        raise AssertionError(
            "{} member(s) and {} source name(s) -- a refusal that cannot name which artefact broke "
            "the fold is not worth having".format(len(members), len(names)))

    refusals = []
    for path, why in FOLD_MUST_AGREE:
        seen = {}
        for name, member in zip(names, members):
            seen.setdefault(repr(_dotted(member, path)), []).append(name)
        if len(seen) > 1:
            refusals.append(
                "`{}` differs across the members ({}), and it must not: {}.".format(
                    path, "; ".join("{} in {}".format(v, ", ".join(w)) for v, w in seen.items()),
                    why))

    # THE REPRODUCTION CHECK. Every seed present in more than one member, compared value for value.
    by_seed: dict[int, list[tuple[str, dict]]] = {}
    for name, member in zip(names, members):
        for row in member.get("seeds") or []:
            if isinstance(row, dict) and isinstance(row.get("seed"), int):
                by_seed.setdefault(row["seed"], []).append((name, row))
    shared = {seed: rows for seed, rows in by_seed.items() if len(rows) > 1}
    disagreed, agreed, worst = [], [], 0.0
    for seed in sorted(shared):
        rows = shared[seed]
        values = [(name, _num(row.get("selection_gbp"))) for name, row in rows]
        finite = [(name, v) for name, v in values if v is not None]
        if len(finite) < 2:
            disagreed.append(
                "seed {} appears in {} members but carries no comparable `selection_gbp` in at "
                "least one of them, so the trees cannot be reconciled on it".format(
                    seed, len(rows)))
            continue
        gap = max(v for _, v in finite) - min(v for _, v in finite)
        worst = max(worst, gap)
        if gap > tolerance_gbp:
            disagreed.append(
                "seed {} returns {} -- a spread of £{:,.2f} for ONE seed in ONE world, so the "
                "members were not drawn by code that agrees on this quantity".format(
                    seed, ", ".join("£{:,.4f} in {}".format(v, n) for n, v in finite), gap))
        else:
            agreed.append(seed)
    if disagreed:
        refusals.append(
            "the reproduction check failed on {} shared seed(s): {}".format(
                len(disagreed), " | ".join(disagreed)))

    member_commits = [_dotted(m, "producing_commit.commit") or None for m in members]
    distinct_commits = set(member_commits)
    # A single stamp only when every member names the SAME non-null one. All-unstamped is not
    # agreement, it is a shared absence, and it must not read as one tree.
    one_commit = (member_commits[0]
                  if len(distinct_commits) == 1 and member_commits[0] else None)

    if refusals:
        return {
            "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "folded": False,
            "why_not": refusals,
            "sources": names,
            "what_this_is": (
                "A REFUSED fold. These runs are not one family and pooling their seeds would "
                "produce a spread of the difference between them rather than an error bar on the "
                "figure. Every reason is named above; none of them is a tolerance to widen."),
        }

    # The pooled rows: one per distinct seed, taken from the FIRST member that carries it. Which
    # member is arbitrary only because the reproduction check above has already proven the shared
    # ones agree to within half a penny -- without that check this choice would be a silent
    # preference for one tree's answer.
    rows, taken_from = [], {}
    for name, member in zip(names, members):
        for row in member.get("seeds") or []:
            if isinstance(row, dict) and isinstance(row.get("seed"), int):
                if row["seed"] not in taken_from:
                    taken_from[row["seed"]] = name
                    rows.append(row)
    rows.sort(key=lambda r: r["seed"])

    selection = _spread([r.get("selection_gbp") for r in rows])
    share = _spread([r.get("level_share_of_advantage") for r in rows])
    sem = None
    distinguishable = None
    # THE FAMILY'S OWN BAR, not a constant, and resolved OUTSIDE the guard so it is published even
    # when the family is too small to grade. See `sems_to_state_a_sign`: the sem below is estimated
    # from the same `n` draws as the mean, so the bar is t(n-1) and moves with n.
    bar = sems_to_state_a_sign(selection["n"])
    if selection["stdev"] is not None and selection["n"] > 1 and bar is not None:
        sem = selection["stdev"] / math.sqrt(selection["n"])
        distinguishable = abs(selection["mean"]) > bar * sem
    shaped = bound_on_its_shape(rows, "selection_gbp", selection, sem, distinguishable)

    first = members[0]
    return {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "folded": True,
        "producing_commit": (
            {"commit": one_commit,
             "resolved_when": "carried from the members, which all name this commit",
             "unavailable_because": None}
            if one_commit else
            {"commit": None,
             "resolved_when": None,
             "unavailable_because": (
                 "this family was folded from {} runs at {} distinct producing tree(s) ({}), so it "
                 "has no single one. {} -- but a single commit stamp would name a tree that drew "
                 "only some of these seeds, so none is claimed.".format(
                     len(members), len(distinct_commits),
                     ", ".join(sorted((c or "unstamped")[:9] for c in member_commits)),
                     ("the seeds they share reproduce to within £{:,.4f}, which is the evidence "
                      "that the code motion did not move this quantity".format(worst) if shared
                      else "they share no seed, so whether the code motion moved this quantity is "
                           "UNMEASURED")))}),
        # The fold lands on the noise-floor promote target, so it must say which run it is. Its
        # `producing_commit` is carried from the members and has no `resolved_at` of its own; a
        # declared path that does not resolve is refused by the census's own control, so that one
        # field is dropped here rather than the shared list forked.
        "run_identity_fields": [f for f in _RUN_IDENTITY_FIELDS
                                if f != "producing_commit.resolved_at"],
        # Carried from the members, which the refusals above have proven agree on every one.
        "world_identity": first.get("world_identity"),
        "clock": first.get("clock"),
        "redraw_scope": first.get("redraw_scope"),
        "symbol_patched": first.get("symbol_patched"),
        "report_end": first.get("report_end"),
        "what_this_is": (
            "The three-arm A/B re-run once per seed with ONLY the per-household elasticity "
            "assignment re-drawn -- POOLED across {} runs into one family of {} seeds. The spread "
            "below is the error bar on `selection_gbp`.".format(len(members), selection["n"])),
        "folded_from": {
            "sources": names,
            "members": [
                {"source": name,
                 "generated_at": member.get("generated_at"),
                 "producing_commit": _dotted(member, "producing_commit.commit"),
                 "seeds": sorted(r["seed"] for r in (member.get("seeds") or [])
                                 if isinstance(r, dict) and isinstance(r.get("seed"), int))}
                for name, member in zip(names, members)],
            "seeds_contributed": {str(seed): name for seed, name in sorted(taken_from.items())},
            "reproduction": {
                "checked": bool(agreed) or bool(shared),
                "shared_seeds": sorted(shared),
                "shared_seeds_agreeing": sorted(agreed),
                "worst_disagreement_gbp": worst if shared else None,
                "tolerance_gbp": tolerance_gbp,
                "why_not_checked": (
                    None if shared else
                    "these runs share NO seed, so the claim that the code between them did not "
                    "move this quantity is untested. It is not thereby false -- it is unmeasured, "
                    "and the fold's `producing_commit` fails closed to None so the page says so."),
                "what_it_proves": (
                    "the same seed in the same world returned the same `selection_gbp` under every "
                    "tree that drew it, to within £{:,.4f} -- so pooling these members measures "
                    "one quantity and not the difference between two implementations of "
                    "it".format(tolerance_gbp) if agreed else None),
            },
        },
        "seeds": rows,
        "selection_gbp_spread": selection,
        #: EACH ACCOUNT'S OWN SELECTION SPREAD BESIDE THE TOTAL'S (steer 1.4, 30 Nov). A calm
        #: `selection_gbp` can sit on accounts swinging hundreds each way; `total_to_independent`
        #: well below 1 says they cancel. None plus a reason where any seed carries no column.
        "selection_effect_error": selection_effect_error(rows),
        "level_share_spread": share,
        "selection_sem_gbp": shaped["sem_gbp"],
        "selection_distinguishable_from_zero": shaped["distinguishable_from_zero"],
        #: WHETHER THE TWO KEYS ABOVE ARE A GAUSSIAN READING AT ALL. See `bound_on_its_shape`.
        "selection_residual_shape": shaped["residual_shape"],
        # THE BAR THAT VERDICT WAS TAKEN AT (2026-09-18), beside it rather than in this file. It
        # moves with `n` now, so a consumer holding the artefact can re-run the comparison; a bare
        # boolean whose threshold lives in the producer is a verdict the reader must take on trust.
        "selection_sems_needed_to_state_a_sign": bar,
        "distance_to_a_sign": shaped["distance_to_a_sign"],
        "how_to_read_this": (
            "If the spread is WIDER than the published `selection_gbp`, the level-vs-selection "
            "instrument cannot yet resolve the question being asked of it, and every reading "
            "built on it carries that caveat. That is a finding about the INSTRUMENT and not "
            "about the pricing arm -- it is not a cue to re-run until a seed agrees (R12)."),
    }


def arm_population_pair(result: dict) -> dict:
    """What each arm MET, as the pair that decides which quantity `selection_gbp` is.

    WHY THIS IS ON EVERY SEED ROW. `level_vs_selection`'s own docstring says `flat_at_level`
    "applies ONE uplift to EXACTLY the renewals the value arm priced, so the two arms differ by
    the CHOOSING and by nothing else". That sentence is the whole warrant for reading the residual
    as the worth of choosing -- and on 2026-09-18 it was measured false: the value arm declines
    renewals the level arm prices, so the residual has been carrying a population difference as
    well as the choosing. The check at `level_arm_decision_shape` was described as "reported, not
    raised on" and then reported to nothing: no artefact on disk carried it, so no consumer and no
    fold could see it.

    IT IS THE PAIR, NOT A RECONSTRUCTED PRICED COUNT. `arm_decision_shape` returns `priced` as
    `len(log)` -- every renewal the arm SAW -- with the refusals counted separately in `declined`,
    and its two early-return branches do not hold `priced - declined` as an identity. Subtracting
    them here would publish a negative population on the branch where an arm declined everything.
    Two arms met the same population when both counts match, and that is decidable on every branch
    without arithmetic on either.

    FAILS CLOSED TO None, NEVER TO True. A run with no level arm, or one predating this block, has
    not been measured equal -- it has not been measured. `None` is the answer that keeps a fold
    from pooling it with a run that WAS measured, which is the point of carrying it at all.
    """
    value = result.get("decision_shape") or {}
    level = result.get("level_arm_decision_shape") or {}
    if not value or not level:
        return {
            "same_population": None,
            "value_arm": None,
            "level_arm": None,
            "unavailable_because": (
                "this run produced no {} decision shape, so the two arms' populations were never "
                "compared".format("value arm" if not value else "level arm")),
        }
    pair = {
        "value_arm": {"priced": value.get("priced"), "declined": value.get("declined", 0)},
        "level_arm": {"priced": level.get("priced"), "declined": level.get("declined", 0)},
    }
    return {
        "same_population": pair["value_arm"] == pair["level_arm"],
        "value_arm": pair["value_arm"],
        "level_arm": pair["level_arm"],
        "unavailable_because": None,
    }


def arm_population_instrument(rows: list[dict]) -> dict:
    """The family's own answer to "which instrument were these seeds drawn on", off the seed rows.

    FOUR ANSWERS AND NOT THREE, and the fourth is why this is a function rather than an `all()`.
    A family whose seeds DISAGREE is not a family on either instrument -- but if it reported the
    same `None` an un-instrumented artefact reports, the fold would pool a mixed family with a
    legacy one and call the two "agreed". `mixed-across-seeds` is a distinct value so that the
    pairing key in `FOLD_MUST_AGREE` separates them; the absent key on an artefact written before
    2026-09-18 stays `None`, which is the only thing silence can honestly mean.

    THIS IS KEYED TO THE PROPERTY, NOT TO TODAY'S ANSWER. It does not know which side of the
    `FLAT_AT_LEVEL` repair it is on and must not: when the two arms are made to meet one
    population this reads `one-population` without being edited, and a later change that parts
    them again reads `two-populations` without being edited. A constant naming the repair would
    go stale the first time anything else moved the arms apart.
    """
    if not rows:
        return {"instrument": None, "seeds_measured": 0,
                "unavailable_because": "this family has no seed rows"}
    answers = [((row.get("arm_populations") or {}).get("same_population")) for row in rows]
    unmeasured = sum(1 for a in answers if a is None)
    if unmeasured:
        return {
            "instrument": None,
            "seeds_measured": len(answers) - unmeasured,
            "unavailable_because": (
                "{} of {} seed(s) never compared the two arms' populations, so this family cannot "
                "say which instrument it was drawn on".format(unmeasured, len(answers))),
        }
    distinct = set(answers)
    instrument = ("one-population" if distinct == {True}
                  else "two-populations" if distinct == {False}
                  else "mixed-across-seeds")
    return {
        "instrument": instrument,
        "seeds_measured": len(answers),
        "means": {
            "one-population": (
                "every seed's level arm met exactly the renewals the value arm met, so "
                "`selection_gbp` is the worth of the CHOOSING and nothing else"),
            "two-populations": (
                "on every seed the arms met different renewal populations, so `selection_gbp` "
                "carries that difference as well as the choosing. A real reading of a real "
                "instrument -- but not the same instrument as the line above"),
            "mixed-across-seeds": (
                "the seeds disagree about whether the arms met one population, so this family is "
                "not one instrument and its spread is not an error bar on one quantity"),
        }[instrument],
        "unavailable_because": None,
    }


def priced_decision_fingerprint(roster: list[dict] | None) -> str | None:
    """The identity of the decision set a seed's residual was taken over.

    WHY A FLOOR FAMILY NEEDS THIS, and it is the whole reason `selection_gbp` pins. The residual
    is `value_arm_net - level_arm_net`: the control arm cancels algebraically, and the two
    surviving arms differ by the renewal-margin rule and by NOTHING else. So every pound the
    elasticity re-draw moves OUTSIDE the renewals the value arm priced lands in both nets
    identically and cancels -- while both ADVANTAGES, which each subtract the same
    `control_net_gbp`, move by exactly the same amount. A seed pair whose priced decisions did
    not change therefore reports its two advantages moving in lockstep to the last digit and its
    residual not moving at all. That is not a small dispersion; it is a structural zero.

    MEASURED, NOT ARGUED, on the five-seed HEAD family (`..._five_seed_head_20260924.json`).
    Across its ten seed pairs the lockstep is exactly coextensive with an unchanged roster: the
    three pairs with identical `scored_decisions` are the three with `d(value_advantage) ==
    d(level_advantage)` and `d(selection_gbp) == 0.0`; the seven with a changed roster are the
    seven with neither. No exceptions in either direction. Pair 12-vs-14 is the decisive one --
    a genuinely different world (both advantages moved 162.0809719999961) with an unchanged
    decision set and a residual pinned to fifteen digits.

    SO A FAMILY'S sd IS PART DISPERSION AND PART PINNING, and until this field existed no
    artefact on disk could say which part. The sem is REWARDED by the pinning: a family whose
    five draws were one decision set would report a spread of zero and declare itself infinitely
    confident. `n` distinct fingerprints, not `n` seeds, is the count a spread over this
    instrument is entitled to.

    UNKNOWN IS NOT AGREEMENT. A seed whose run measured no belief has no roster, and a consumer
    counting distinct fingerprints must not read those as one repeated draw -- which is why this
    returns None rather than a digest of the empty list, and why the empty list gets a digest of
    its own. An un-measured seed and a seed that priced nothing are different states.
    """
    if roster is None:
        return None
    #: The four keys the row already publishes, in the row's own order, keyed by
    #: (account, term_start) as the roster itself is -- never re-sorted here, because two
    #: orderings of one decision set are one decision set only if the writer is not free to
    #: choose between them, and it is not: the roster is the run block's own list.
    payload = json.dumps(
        [[d.get("account"), d.get("term_start"), d.get("believed_p_retain"), d.get("retained")]
         for d in roster],
        sort_keys=False, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def selection_effect_error(rows: list[dict]) -> dict:
    """Per-account effect error of `selection_gbp` across the floor's seeds, beside the total."""
    columns = [r.get("selection_by_account_gbp") for r in rows]
    missing = [r.get("seed") for r, c in zip(rows, columns) if c is None]
    if missing:
        return {"available": False,
                "why_not": f"seed(s) {missing} carry no `selection_by_account_gbp` column, and a "
                           "spread over the seeds that do would be a different family"}
    return redraw_effect_error(columns)


def noise_floor(seeds: list[int], report_end: str | None = None,
                runner=None, symbol: str | None = None,
                redraw_accounts: list[str] | None = None,
                redraw_mode: str = "all",
                redraw_key: str = "elasticity") -> dict:
    """Re-run the whole three-arm A/B once per seed, moving ONLY one per-household draw.

    WHAT IS VARIED, AND ONLY THIS. The resolved elasticity symbol is rebound on the draw module so
    every household's elasticity is drawn at `seed` instead of the run's own base seed. The book,
    the weather, the settlement data and the population draw are untouched, so the spread this
    produces is attributable to the assignment and to nothing else.

    AND, SINCE 2026-08-29, TO WHICH HALF OF THE BOOK. `redraw_mode="only"` re-draws just the
    households in `redraw_accounts` -- the ones the arm actually priced -- and passes every other
    household through at the run's own base seed; `"except"` is the mirror. This exists because the
    undecomposed spread has two sources with OPPOSITE remedies, and the page had already published
    one of them as fact. Either the 20 priced households' own elasticity moves the selection figure
    (that shrinks as ~1/sqrt(n) priced, so a larger settled book resolves it) or the other ~2,000
    households' churn cascade lands in the same net (that does not shrink with the priced count at
    all, so a larger book buys nothing). The two legs are a partition of the same call stream, so
    their variances must roughly SUM to the undecomposed one -- and that reconciliation, not the
    two numbers on their own, is what says the split is real rather than two unrelated runs.

    THE HELD-FIXED HALF IS HELD AT `_base_seed`, THE ARGUMENT THE CALLER PASSED -- not at a seed
    written down here. The call site is `customer_events.roll_lifecycle_event`, which passes
    `run_base_seed()`, so passing it straight back through is exactly "this household was not
    re-drawn". Substituting a constant would silently re-draw the held half onto a third world.

    THE LEVEL ARM IS THE RUNNER'S OWN, at the value arm's realised median FOR THAT SEED. This is
    not a detail: the scratchpad version pinned the level at a remembered 44.5 GBP/MWh, which is a
    constant from a book that no longer exists, so it measured the noise floor of a DIFFERENT
    instrument from the one that publishes. Each seed re-reads the median off its own run.

    THE PATCH MUST BE OBSERVED TO FIRE, per seed. A rebind that reaches no call site produces a
    byte-identical world, a spread of exactly zero, and a headline saying the selection leg is
    perfectly stable -- the most flattering possible answer, arrived at by measuring nothing. The
    counter makes that state RAISE. It is the floor on this tool's own subject and the reason the
    R15 mutation (point `symbol` at the retired `price_sensitivity_for_customer`) goes red.

    AND SINCE 2026-09-10, TO WHICH QUANTITY. `redraw_key="elasticity"` is everything above and the
    default. `redraw_key="churn_roll"` re-draws `customer_events.churn_roll_for_renewal` instead --
    the renewal dice every billing account takes, priced or not. This exists because the `except`
    half of the elasticity cut is EMPTY on this book: the elasticity draw sits behind an offered
    rate, so only priced households reach it, and the leg meant to measure the rest of the book
    re-drew nobody and refused. The churn roll is the quantity the rest of the book HAS. See
    `REDRAW_KEYS` for why two legs on two keys do not partition each other.

    `runner` is injectable so the control can exercise this loop without three full decade passes.
    """
    if len(seeds) < 2:
        raise AssertionError(
            f"a noise floor needs at least two seeds; got {len(seeds)}. One seed is a run, not a "
            "spread, and reporting it as a floor would understate the error bars to zero.")
    draw_module_name, name, patch_factory = resolve_redraw_target(redraw_key, symbol)
    draw = importlib.import_module(draw_module_name)
    real = getattr(draw, name, None)
    if real is None:
        raise AssertionError(
            f"`{draw_module_name}` has no attribute `{name}` to re-draw. Refusing to run.")

    if redraw_mode not in REDRAW_MODES:
        raise AssertionError(
            "`redraw_mode` must be one of {}; got {!r}.".format(REDRAW_MODES, redraw_mode))
    if redraw_mode != "all" and not redraw_accounts:
        raise AssertionError(
            "`redraw_mode={}` needs the roster it cuts along. Without one, `only` would re-draw "
            "nobody and `except` would re-draw everybody, and BOTH would be published under a "
            "label saying they had been decomposed.".format(redraw_mode))
    scope = frozenset(redraw_accounts or ())

    def _in_redraw_scope(customer_id: str) -> bool:
        """Is THIS household on the side of the cut that gets a new draw?"""
        if redraw_mode == "all":
            return True
        return (customer_id in scope) if redraw_mode == "only" else (customer_id not in scope)

    run = runner or (lambda: run_value_cycle_ab(report_end=report_end, level_arm=True))
    rows = []
    seed_books: list[dict | None] = []
    #: MONOTONIC, not wall-clock: this is a DURATION and the only consumer is a reader dividing
    #: elapsed by completed seeds to get a rate. A clock that can step backwards would hand them a
    #: negative one.
    floor_started = time.monotonic()
    for seed in seeds:
        seed_started = time.monotonic()
        calls = {"n": 0, "redrawn": 0, "held": 0, "ids": set()}
        patched = patch_factory(real, int(seed), _in_redraw_scope, calls)

        setattr(draw, name, patched)
        try:
            result = run()
        finally:
            setattr(draw, name, real)
        if calls["n"] == 0:
            raise AssertionError(
                "seed {}: the `{}` patch on `{}.{}` was never called, so this run varied "
                "NOTHING and its 'noise floor' would be an artefact reading zero. The churn "
                "decision no longer reaches that symbol -- re-resolve it before trusting any "
                "number here.".format(seed, redraw_key, draw_module_name, name))
        # THE SAME FAIL-SILENT GUARD, ONE CUT DOWN. A leg whose scope matches no call site is the
        # identical defect at the level of the roster rather than the symbol: it runs the base
        # world, returns a spread of zero for its half, and the reconciliation then hands the
        # WHOLE variance to the other half -- which is a conclusion, not a measurement. The most
        # likely cause is an id convention mismatch (the funnel names supply points, the draw is
        # called with `household_of(...)`), and that must be loud.
        if calls["redrawn"] == 0:
            raise AssertionError(
                "seed {}: the `{}` leg re-drew NO household -- its {} roster entries matched none "
                "of the {} elasticity calls this run made, so its 'spread' would be zero by "
                "construction. Check the id convention before trusting any decomposition: the "
                "draw is called with `household_of(customer_id)`.".format(
                    seed, redraw_mode, len(scope), calls["n"]))
        if redraw_mode != "all" and calls["held"] == 0:
            raise AssertionError(
                "seed {}: the `{}` leg held NO household fixed, so it is the undecomposed floor "
                "wearing a decomposed label.".format(seed, redraw_mode))
        lvs = result["level_vs_selection"]
        #: THE PER-ACCOUNT CUT OF THIS SEED'S RESIDUAL. `.get` and not a subscript: a floor folded
        #: from members run before 2026-09-27 will not have it, and the row publishes None plus the
        #: block's own stated reason rather than refusing a family whose other columns are fine.
        by_account = lvs.get("by_account") or {
            "available": False,
            "why_not": ("this run's `level_vs_selection` carries no `by_account` block -- it "
                        "predates the per-account column added 2026-09-27")}
        #: NOT REQUIRED TO BE AVAILABLE, unlike the split above. A run whose belief could not be
        #: scored still produced a real advantage, and refusing the whole floor for a missing AUC
        #: would throw away the leg the family exists to measure. The row says so instead.
        bvo = result.get("belief_vs_outcome") or {}
        if not lvs.get("available"):
            raise AssertionError(
                "seed {}: the runner produced no level arm ({}), so there is no selection figure "
                "to take a spread of.".format(seed, lvs.get("why_not")))
        # THE BOOK THIS SEED RAN OVER, off the seed's own artefact and never resolved here.
        # `control_arm` because that is the arm every consumer of a book identity already reads
        # (`generate_value_arms_data` at `_survivorship`), and because the run refuses above
        # unless all three arms agree, so which arm is read is not a free choice being made here.
        seed_books.append(((result.get("book_identity") or {}).get("control_arm")))
        # THE ROSTER IS BUILT ONCE AND USED TWICE -- published on the row and fingerprinted for
        # it. A second construction for the fingerprint would let the digest and the roster it
        # claims to identify drift apart with nothing able to notice, which is the same defect
        # the roster's own comment below refuses for the AUC.
        seed_roster = (
            [{"account": d.get("account"), "term_start": d.get("term_start"),
              "believed_p_retain": d.get("believed_p_retain"),
              "retained": d.get("retained")}
             for d in (bvo.get("scored_decisions") or [])
             if isinstance(d, dict)]
            if bvo.get("available") else None)
        rows.append({
            "seed": int(seed),
            #: THE KEY-NEUTRAL TRIO, added 2026-09-10 and always present. The three
            #: `elasticity_*` keys below are the same three counts under a name that is only true
            #: on an elasticity leg, and they are kept because consumers read them -- but on a
            #: churn-roll leg they are published as `None`, never as the churn-roll count wearing
            #: the elasticity name. A count published under the wrong noun is how a reader ends up
            #: differencing two quantities, which is this project's most expensive recurring shape.
            "redraw_key": redraw_key,
            "draw_calls": calls["n"],
            "draws_redrawn": calls["redrawn"],
            "draws_held_fixed": calls["held"],
            "elasticity_draws": calls["n"] if redraw_key == "elasticity" else None,
            # WHAT THE SEED DID TO THE POPULATION, per row, because the floor's own book block
            # publishes only the range and a reader checking the range needs the rows under it.
            # Not a pairing key -- see `floor_book_identity.how_a_consumer_should_pair_this`.
            "billing_accounts_settled_in_window": (
                (seed_books[-1] or {}).get("billing_accounts_settled_in_window")),
            # EACH ARM'S OWN HOUSEHOLD-YEARS, PER SEED (2026-11-13). A re-draw moves who stays, so
            # the count moves with the seed; without it the family's pounds could only be divided
            # by another run's count (generate_value_arms_data `_per_household_year_redraw_band`).
            # None, never 0, where the run published no household side.
            "household_years_by_arm": {
                arm: side.get("customer_years")
                for arm, side in (result.get("household_side") or {}).items()
                if isinstance(side, dict)} or None,
            # THE CUT, MEASURED PER SEED RATHER THAN ASSERTED ONCE. `redrawn + held == draws` is
            # what makes the two legs a partition of one call stream; a reader can check it on
            # every row, and `accounts_redrawn` says how much of the roster the run actually met.
            "elasticity_redrawn": calls["redrawn"] if redraw_key == "elasticity" else None,
            "elasticity_held_fixed": calls["held"] if redraw_key == "elasticity" else None,
            "accounts_redrawn": len(calls["ids"]),
            # THE CLOCK EVERY FIGURE ON THIS ROW IS ON, carried per seed and reconciled below.
            # Added 2026-08-29: this artefact published four contrasts and no clock, so the page
            # that bounds its headline with them could only say "this floor declares no clock of
            # its own" -- a caveat that could never empty, on a spread that has been on the
            # realised clock since the split was repaired. Taken from the split's own label rather
            # than written down here, for the reason the whole tool exists: the same block was on
            # `settled-provisioned` before that repair, with no change of key or shape.
            "clock": lvs.get("clock"),
            "level_gbp_per_mwh": lvs.get("level_gbp_per_mwh"),
            "value_advantage_gbp": lvs["value_advantage_gbp"],
            "level_advantage_gbp": lvs["level_advantage_gbp"],
            "selection_gbp": lvs["selection_gbp"],
            "level_share_of_advantage": lvs["level_share_of_advantage"],
            # THE THREE NETS THE TWO ADVANTAGES ARE DIFFERENCES OF. Added 2026-09-24, and their
            # absence is why no floor artefact on disk could attribute its own pinning. The row
            # published `value_advantage_gbp` and `level_advantage_gbp` -- both of which subtract
            # `control_net_gbp` -- and dropped all three levels, so a pair whose advantages moved
            # by an identical amount was indistinguishable between "the control arm moved and
            # neither other arm did" and "both other arms moved together". They are SUBSCRIPTED,
            # not `.get`: `level_vs_selection` writes all three unconditionally once `available`
            # is True, so a run reaching here without them is a changed contract and must refuse
            # rather than write three silent Nones a consumer would difference.
            "control_net_gbp": lvs["control_net_gbp"],
            "value_arm_net_gbp": lvs["value_arm_net_gbp"],
            "level_arm_net_gbp": lvs["level_arm_net_gbp"],
            # THE RESIDUAL CUT BY BILLING ACCOUNT, PER SEED. Added 2026-09-27, and the reason no
            # artefact on disk can say WHICH accounts the two-state switch in
            # `SEAT_RESULT_RENEWAL_COUNT_EXPLAINS_NONE_OF_THE_SELECTION_RESIDUAL...2026-09-27`
            # lives in: the row carried three seed-level nets and no per-account money, so a
            # GBP 5,387.65 state distance firing in 4 of 18 draws had nothing to be attributed to.
            #
            # THE WHOLE COLUMN, NOT A TOP-N SLICE, for the reason `scored_decisions` below keeps
            # every ranking: the diff that names the event is between TWO SEEDS' columns, and a
            # top-12 slice per seed cannot be differenced (an account large in one state and
            # absent from the other's slice reads as a large move when it may be a small one).
            # ~150 floats per seed against a floor leg that costs ~26 minutes to re-draw.
            #
            # WRITTEN AS None PLUS A REASON, never as an empty dict, when the arms carry no
            # per-account column -- an empty column and an unrecorded one would otherwise be the
            # same bytes, and a consumer differencing two empty columns gets a clean zero.
            "selection_by_account_gbp": (by_account.get("column")
                                         if by_account.get("available") else None),
            "selection_by_account_unavailable_because": (
                None if by_account.get("available") else by_account.get("why_not")),
            # THE TWO COLUMNS THE ONE ABOVE IS THE DIFFERENCE OF, for exactly the reason the three
            # seed-level NETS were added to this row on 2026-09-24: a difference whose two terms are
            # both absent cannot say which term moved. `d678f063a` established that 99.84% of the
            # residual's variance is the LEVEL arm's net, so the question the two-seed diff has to
            # answer per account is "did THIS account's level-arm net move, or its value-arm one" --
            # and the difference column alone cannot tell those apart. Read from the arms' own
            # blocks, not re-folded here, so the row and the artefact cannot drift.
            "value_arm_net_by_account_gbp": (
                (result.get("value_arm") or {}).get("net_by_billing_account_gbp")),
            "level_arm_net_by_account_gbp": (
                (result.get("level_arm") or {}).get("net_by_billing_account_gbp")),
            # WHAT EACH ARM'S NET ABOVE IS MADE OF, per account, and whether it reconciles.
            # Added 2026-09-28: the C1 bracket found the whole selection sign on one account's
            # arrears charge and could not split it, because no row carried the lines.
            **{f"{arm}_{field}": (result.get(arm) or {}).get(key)
               for arm in ("value_arm", "level_arm")
               for field, key in (("arrears_lines_by_account_gbp",
                                   "arrears_lines_by_billing_account_gbp"),
                                  ("arrears_reconciliation", "arrears_reconciliation"),
                                  ("decisions_by_account", "decisions_by_billing_account"))},
            "renewal_decisions_by_arm": result.get("renewal_decisions_by_arm"),
            "decided_differently_by_account": result.get("decided_differently_by_account"),
            # THE D2 DEPTH VECTOR ON THE SAME KEY, so depth is a per-account REGRESSOR on this row
            # instead of the seed-level constant that explained nothing. Value arm only: the level
            # arm prices the same population by construction since 2026-09-18
            # (`decision_population.same_priced_population`), and the block above publishes both.
            "renewals_priced_by_account": (
                (by_account.get("depth_by_account") or {}).get("value_arm")
                if by_account.get("available") else None),
            # THE CONCENTRATION SUMMARY, so a reader can see the shape without re-folding the
            # column. Every figure here is taken over the WHOLE column by
            # `selection_by_account`, not over the slice it prints.
            "selection_concentration": (
                {k: by_account.get(k) for k in (
                    "accounts_in_the_union", "gross_absolute_movement_gbp", "gross_to_net_ratio",
                    "herfindahl_of_absolute_contribution", "effective_accounts",
                    "accounts_holding_90pc_of_gross_movement", "largest_single_account",
                    "largest_single_contribution_gbp", "largest_share_of_gross")}
                if by_account.get("available") else None),
            "selection_roster_difference": (
                {k: (by_account.get("roster_difference") or {}).get(k) for k in (
                    "accounts_in_one_arm_only", "accounts_only_in_the_value_arm",
                    "accounts_only_in_the_level_arm", "gbp_from_accounts_in_one_arm_only",
                    "gbp_from_accounts_in_both_arms")}
                if by_account.get("available") else None),
            "selection_depth_against_money": (
                by_account.get("depth_against_money") if by_account.get("available") else None),
            # WHICH DECISION SET THIS SEED'S RESIDUAL WAS TAKEN OVER -- see
            # `priced_decision_fingerprint` for why a family's sd is not entitled to its seed
            # count. None where the seed measured no belief, which is UNKNOWN and not agreement.
            "priced_decision_fingerprint": priced_decision_fingerprint(seed_roster),
            # WHETHER THE ARM KNEW ANYTHING, ON THE SAME ROW AS WHAT IT WON. Added 2026-09-17.
            # A floor family is the only instrument in this repo that draws the advantage more
            # than once, so it is the only one that can put an error bar on the AUC -- and it
            # threw the AUC away, which is why no artefact on disk can answer "what was the
            # discrimination beside THIS advantage" for any seed. The site's own retraction of
            # the 0.4653 corroboration argument says the estimator has scored 0.646, 0.672,
            # 0.465, 0.465 and 0.130 across five runs in four days; an unbounded statistic used
            # to attribute an advantage is the defect that retraction is about, and a bound is
            # the only thing that retires it.
            #
            # `auc_population` TRAVELS WITH IT AND IS NOT OPTIONAL. This statistic is noise when
            # one side is small, and the run block that produces it says so in its own `reading`.
            # A bare AUC on a row is the same figure-without-its-sample-size the project has
            # published before.
            #
            # FAILS CLOSED PER ROW. An unavailable `belief_vs_outcome` writes None plus the run's
            # own stated reason -- never 0.5, which is a real reading meaning "knew nothing" and
            # would be indistinguishable from "was not measured".
            "discrimination_auc": (bvo.get("discrimination_auc")
                                   if bvo.get("available") else None),
            "auc_population": bvo.get("auc_population") if bvo.get("available") else None,
            "auc_scored_share_of_priced": (bvo.get("scored_share_of_priced")
                                           if bvo.get("available") else None),
            # THE ROSTER THE AUC ON THIS ROW WAS SCORED OVER. Added 2026-09-19, and it is the
            # field whose absence made the null on the page a BORROWED one. The three keys above
            # are the statistic and its two counts; they are enough to compute the UNTIED closed
            # form and not enough to compute anything else. A tie-corrected null needs the tie
            # structure of `believed_p_retain`, and a permutation null needs the scores
            # themselves -- so every reading stronger than `sqrt((n1+n2+1)/(12*n1*n2))` was
            # unavailable at every commit, for every seed, on every floor artefact ever written.
            # `_auc_against_its_own_null` had to validate its closed form against a roster from a
            # THREE-ARM file at a different instrument, because that was the only roster on disk.
            #
            # IT IS THE RUN BLOCK'S OWN LIST AND NOT A RE-DERIVATION. `belief_vs_outcome` already
            # builds it; this row dropped it. A second construction here would be the permissive
            # second implementation -- the row's roster and the row's AUC would be free to drift
            # apart with nothing able to notice, which is exactly what a consumer checking one
            # against the other needs to be impossible.
            #
            # FOUR KEYS, AND `term_start` IS NOT DECORATION. The roster is keyed by
            # (account, term_start): one account renews many times, so an account-only row makes
            # two distinct decisions indistinguishable and a reader counting rows per account
            # reads duplicates where there are none. `chosen_margin_gbp_per_mwh` is dropped --
            # it is the arm's price, not the belief or the outcome, and no null needs it.
            #
            # THE COST IS ~100 ROWS PER SEED. On the twelve-seed next12 family that is ~1,270
            # decisions, which is the size of the evidence the rank leg turns on. A family that
            # measures a rank statistic twelve times and keeps none of the rankings cannot be
            # re-read, and re-running it is six days of the only box.
            "scored_decisions": seed_roster,
            "auc_unavailable_because": (
                None if bvo.get("available")
                else (bvo.get("why_not")
                      or "this seed's run produced no `belief_vs_outcome` block")),
        })
        # ON COMPLETION, NEVER ON ENTRY, AND EXACTLY ONCE. Three decisions, each load-bearing:
        #
        # AFTER `rows.append` AND AFTER EVERY PER-SEED REFUSAL ABOVE, so `grep -c` on the marker
        # equals `len(rows)` -- and a seed that RAISED leaves no line claiming it finished. An
        # entry-side line would count seeds STARTED, which is the count a reader wants least: it
        # reads one seed ahead for the whole run and exactly one ahead at the end.
        #
        # EXACTLY ONE PER SEED. Also announcing each seed as it begins would rebuild the very
        # defect this exists to abolish -- two lines per seed restores the "which marker do I
        # divide by, and by what" question that cost 7h33m of ETA.
        #
        # `flush=True`, which none of this file's other prints are. A floor run's stdout is a
        # redirected FILE, and Python block-buffers those at 8KB: the marker for a seed that
        # finished an hour ago would still be in userspace when the reader greps. The live run's
        # `python3 -u` is the CALLER's accident and not something this line may lean on.
        print(
            "{}{}/{} done seed={} draws={} redrawn={} held={} seed_elapsed_s={:.1f} "
            "total_elapsed_s={:.1f}".format(
                NOISE_FLOOR_PROGRESS_MARKER, len(rows), len(seeds), int(seed),
                calls["n"], calls["redrawn"], calls["held"],
                time.monotonic() - seed_started, time.monotonic() - floor_started),
            flush=True)

    selection = _spread([r["selection_gbp"] for r in rows])
    share = _spread([r["level_share_of_advantage"] for r in rows])
    # DISTINGUISHABLE FROM ZERO? The standard error of the mean over `n` seeds, against the bar
    # `n` draws earn -- `sems_to_state_a_sign`, the two-sided t point on `n - 1` degrees of
    # freedom. It was a fixed 2.0 until 2026-09-18 and the fixity was the defect: the sem it
    # grades is estimated from the same draws as the mean, so a constant is wrong at every family
    # size and wrong by more as the family shrinks. Stated as a question the reader can re-answer,
    # not as a pass/fail: nothing here gates anything (R12), and a selection leg that is NOT
    # distinguishable is a complete result rather than a defect.
    sem = None
    distinguishable = None
    # Resolved OUTSIDE the guard so the artefact carries the bar even when the family is too small
    # to be graded at it -- a missing threshold beside a `null` verdict reads like a missing rule.
    bar = sems_to_state_a_sign(selection["n"])
    if selection["stdev"] is not None and selection["n"] > 1 and bar is not None:
        sem = selection["stdev"] / math.sqrt(selection["n"])
        distinguishable = abs(selection["mean"]) > bar * sem
    shaped = bound_on_its_shape(rows, "selection_gbp", selection, sem, distinguishable)
    # ONE CLOCK, OR NO CLOCK -- never the first seed's. A spread taken across rows on different
    # clocks is not a spread of one quantity, and the GBP 39,962.17 bad-debt gap between this
    # run's two clocks is larger than every contrast the spread bounds, so a mixed floor would
    # publish that gap as seed noise. Seeds that declare nothing yield None and the consumer's
    # own "this floor carries no clock" caveat stands; seeds that DISAGREE are refused outright.
    declared = {row.get("clock") for row in rows}
    if len(declared) > 1:
        raise AssertionError(
            "the seeds report {} different clocks ({}), so their spread is not the spread of one "
            "quantity and no error bar can be taken from it".format(
                len(declared), sorted(str(clock) for clock in declared)))
    clock = declared.pop() if declared else None

    return {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "producing_commit": producing_commit(),
        # WHICH WORLD THIS BOUND WAS EARNED IN, and on a floor it is load-bearing rather than
        # informational: a spread measured over one departure level is not an error bar on a point
        # estimate measured over another. See `world_identity`.
        "world_identity": world_identity(),
        "run_identity_fields": _RUN_IDENTITY_FIELDS,
        # WHICH BOOK THIS BOUND WAS DRAWN OVER, beside which world. The world digest is the
        # departure level and the book can move without it, so a consumer pairing a floor with a
        # figure has two questions to ask and until 2026-09-09 this artefact could answer only
        # one -- leaving the other to be argued from `generated_at`, which was wrong in both
        # directions. See `floor_book_identity`.
        "book_identity": floor_book_identity(seed_books),
        "report_end": report_end,
        # The named world a run past the record lived through; None inside the record.
        "forward_world": __import__("simulation.run_scenario", fromlist=["x"]).active_forward_world(),
        "what_this_is": (
            "The three-arm A/B re-run once per seed with ONLY the per-household {} re-drawn. The "
            "spread below is the error bar on `selection_gbp` -- the figure the "
            "level-vs-selection split publishes.".format(
                "elasticity assignment" if redraw_key == "elasticity"
                else "renewal churn roll")),
        #: DERIVED FROM THE SPLIT'S OWN LABEL, agreed across every seed. A consumer that bounds a
        #: published figure with this spread has to know which clock it is on, and until
        #: 2026-08-29 there was nothing here to read -- so `site/data/value_arms.json` carried a
        #: standing caveat saying so. Never inferred from which block the rows came out of.
        "clock": clock,
        #: WHICH HALF OF THE BOOK THIS FLOOR MOVED. Carried on every floor, `all` included, so a
        #: consumer never has to infer the mode from the presence of a key -- an absent block would
        #: read as "undecomposed" on an old artefact and as "priced-only" on a new one that failed
        #: to write it, and those are opposite readings of the same silence.
        #: WHICH QUANTITY THIS FLOOR RE-DREW, at the top level and beside the mode, because the two
        #: together are what makes two legs comparable and either alone does not. Carried on every
        #: floor for the same reason the mode is: an absent key would read as "elasticity" on an
        #: artefact written before 2026-09-10 and as "unknown" on one written after, and a consumer
        #: cannot tell those apart from the silence. `decompose_floor` reads THIS, never a filename.
        "redraw_key": redraw_key,
        "redraw_key_means": {
            "elasticity": ("the per-household elasticity assignment. Reached ONLY by households "
                           "the value arm priced -- it sits behind an offered rate -- so the "
                           "`except` half of this key is empty on this book and gets emptier as "
                           "the arm prices more of it"),
            "churn_roll": ("the per-renewal churn dice, taken by every billing account that "
                           "reaches a renewal point with churn-model data, priced or not. The "
                           "quantity the REST of the book has, and the cascade itself rather than "
                           "an input to it"),
        }[redraw_key],
        "redraw_scope": {
            "mode": redraw_mode,
            "accounts": sorted(scope),
            "accounts_in_roster": len(scope),
            "means": {
                "all": ("every household re-drawn -- the undecomposed floor, and the only mode "
                        "whose spread bounds the published figure directly"),
                "only": ("ONLY the households the value arm priced were re-drawn; every other "
                         "household passed through with the draw it already had. This half "
                         "SHRINKS as ~1/sqrt(n) with the number of priced decisions, so it is the "
                         "half a larger settled book buys down"),
                #: SAYS WHAT THE CUT DID, AND NO LONGER WHAT IT WAS HOPED TO REACH. Until
                #: 2026-09-10 this read "the rest of the book's churn cascade landing in the same
                #: net" on EVERY `except` leg -- including the ones keyed to the elasticity draw,
                #: which the rest of the book never takes, so the sentence described a measurement
                #: that had not happened. Whether the complement is peopled is now a per-key fact
                #: and the reader is pointed at the counts rather than told the answer.
                "except": ("every household EXCEPT the ones the arm priced was re-drawn, in "
                           "whatever quantity `redraw_key` names. This half does NOT shrink with "
                           "the priced count, so it is the floor a larger settled book cannot get "
                           "under -- PROVIDED the complement actually takes that draw. Read "
                           "`accounts_redrawn` per seed before reading the spread: a key the "
                           "complement never reaches makes this leg refuse, and a key it barely "
                           "reaches makes the spread imprecise rather than wrong"),
            }[redraw_mode],
        },
        "symbol_patched": f"{draw_module_name}.{name}",
        "symbol_resolution": (
            "read from `{}`'s own import statement, not written down here, so a rename "
            "disconnects this tool LOUDLY instead of silently returning a spread of zero"
            .format(ELASTICITY_DECISION_MODULE) if redraw_key == "elasticity" else
            "named in `CHURN_ROLL_SYMBOL`, because the decision calls it unqualified from its own "
            "module globals and there is no import statement to read. That is also why `setattr` "
            "on the module intercepts it, and why a rename makes the lookup return None and this "
            "tool RAISE rather than quietly re-drawing nothing"),
        "seeds": rows,
        "selection_gbp_spread": selection,
        "level_share_spread": share,
        "selection_sem_gbp": shaped["sem_gbp"],
        "selection_distinguishable_from_zero": shaped["distinguishable_from_zero"],
        #: WHETHER THE TWO KEYS ABOVE ARE A GAUSSIAN READING AT ALL. See `bound_on_its_shape`.
        "selection_residual_shape": shaped["residual_shape"],
        #: THE BAR THAT VERDICT WAS TAKEN AT (2026-09-18), beside it rather than in this file. It
        #: moves with `n` now, so a consumer holding the artefact can re-run the comparison; a bare
        #: boolean whose threshold lives in the producer is a verdict the reader must take on trust.
        "selection_sems_needed_to_state_a_sign": bar,
        #: HOW FAR FROM A SIGN, AND WHAT IT WOULD TAKE. Published beside the verdict because
        #: `false` on its own cannot tell "by a hair" from "hopeless", and those buy opposite
        #: decisions about whether to spend the machine-hours. See `distance_to_a_sign`.
        "distance_to_a_sign": shaped["distance_to_a_sign"],
        "how_to_read_this": (
            "If the spread is WIDER than the published `selection_gbp`, the level-vs-selection "
            "instrument cannot yet resolve the question being asked of it, and every reading "
            "built on it carries that caveat. That is a finding about the INSTRUMENT and not "
            "about the pricing arm -- it is not a cue to re-run until a seed agrees (R12)."),
    }


# ---------------------------------------------------------------------------
# WHAT WOULD ACTUALLY RESOLVE IT -- the floor cut in two, and the price of each remedy
# ---------------------------------------------------------------------------
#
# `site/data/value_arms.json` publishes a REMEDY beside its refusal: *"What would resolve it is a
# larger SETTLED BOOK -- more renewals actually priced by the arm -- and not more seeds."* The
# second half is arithmetic and safe: re-drawing the dice estimates this spread again, it does not
# shrink it. The FIRST half is a claim about where the spread comes from, and it was published
# before anybody had looked. The undecomposed floor re-draws elasticity for ~2,050 households and
# the arm priced 20 renewals, so the spread has two possible sources with OPPOSITE remedies, and
# the evidence separating them was inside the artefact the same commit tracked.
#
# THE THRESHOLD IS NOT A JUDGEMENT CALL, WHICH IS WHY THIS IS ARITHMETIC AND NOT AN OPINION. Only
# the priced side shrinks with the priced count; the rest of the book's churn cascade is there at
# any book size. So the irreducible floor is the `except` leg's own spread, and a larger book can
# only resolve the contrast if that leg ALONE is smaller than the contrast. Below that share, no
# book this or any world could produce resolves it, and the remedy sentence is false.

#: The rule the page itself applies -- a contrast is resolved when it EXCEEDS the spread of the
#: same contrast (`generate_value_arms_data._resolvable`). Re-stated here rather than imported,
#: because this module may not import the site feed (the dependency runs the other way), and
#: `test_the_decomposition_uses_the_pages_own_resolution_rule` pins the two together.
def _resolves(contrast: float, stdev: float) -> bool:
    return abs(contrast) > stdev


def _num(value):
    """A finite float, or None. `None` is never coerced to zero -- a missing leg is not a leg
    with no spread, and the two readings would license opposite remedies."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value) if math.isfinite(value) else None


#: THE TAIL PROBABILITY IN EACH DIRECTION, and the only written-down number in the sign rule.
#: 0.025 a side, so a two-sided 95% statement. It is a statistical convention and not a domain
#: quantity -- nothing about GB energy sets it -- and it is the one thing here that is a CHOICE
#: about how much evidence a published sign needs rather than a consequence of the sample.
SIGN_TAIL_PROBABILITY_EACH_SIDE = 0.025


def sems_to_state_a_sign(n) -> float | None:
    """How many of ITS OWN standard errors a family's mean must clear before a sign is stateable.

    DERIVED FROM THE SAMPLE, NEVER WRITTEN DOWN, and that is the whole point of this function.
    Three spellings of this bar have been live in this tree at once -- `2 * sem` in the floor
    producer above, `_DISTINGUISHABLE_SEMS = 2` in `fold_noise_floor_family`, and 1.96 in
    `generate_value_arms_data` -- and a fourth, 2.0, on origin. Every one of them is an
    INFINITE-SAMPLE number applied to a family of nine draws.

    WHY THE NORMAL QUANTILE IS THE WRONG ONE HERE. 1.96 is the two-sided 95% point of the normal,
    and it is correct when the standard error is KNOWN. This one is not: the sem is
    `stdev / sqrt(n)` where the stdev is estimated from the very same n draws as the mean. That
    extra estimation widens the tail, and the amount it widens by is a function of n alone --
    which is exactly why this must be computed from `n` and cannot be a constant. At n=9 the
    honest bar is t(8) = 2.306, not 1.96: the 1.96 rule was understating what the reader is owed
    by a fifth of a standard error, and a marginal family lands precisely in that gap.

    2.0 IS NOT A FIX FOR IT EITHER. A coarse 2.0 is nearer than 1.96 and still wrong, and worse,
    it is wrong by an amount that changes with n while the literal does not. At n=9 it is short;
    by n=60 it is generous. A number that is wrong in a direction that flips as the sample grows
    cannot be reasoned about at all.

    FAILS CLOSED. Fewer than two draws has no degrees of freedom to spend and yields `None`, never
    a bar that some mean could clear.
    """
    if isinstance(n, bool) or not isinstance(n, int) or n < 2:
        return None
    return float(stats.t.ppf(1.0 - SIGN_TAIL_PROBABILITY_EACH_SIDE, n - 1))


#: Where the seed search gives up. Not a tuning dial: it is the point past which the ANSWER stops
#: being useful rather than the point past which the loop gets slow. A family needing four figures
#: of re-draws is telling the reader the instrument cannot settle this, and that is the finding.
_SEEDS_SEARCH_CEILING = 10_000


def seeds_to_state_a_sign(mean, stdev) -> int | None:
    """The smallest family size that would state a sign, IF the mean and deviation stayed put.

    SOLVED SELF-CONSISTENTLY, WHICH IS NOT THE SAME AS INVERTING AT TODAY'S BAR. The inequality
    is `|mean| > t(m-1) * sd / sqrt(m)`, and `m` is on BOTH sides: a family of m draws is judged
    at the m-draw bar, not at the one its nine-draw ancestor was judged at. Holding t at t(8) and
    solving for m is the obvious move and it overstates the answer, because it charges the larger
    family the smaller family's tail. On this book's selection leg the two differ: fixing t(8)
    gives 15, solving properly gives 14, and 14 is the honest one. The direction that commissioned
    this predicted 15 for exactly that reason, and the prediction is kept here beside the result.

    THE SEARCH, NOT A CLOSED FORM. `t(m-1)` has no algebraic inverse in m, but the inequality is
    monotone -- t falls as m rises and sqrt(m) rises -- so the first m that satisfies it is the
    answer and a scan upward finds it. The bound is `_SEEDS_SEARCH_CEILING`: past it the count is
    not a plan a reader could act on, so it returns `None` with the caller naming the reason
    rather than a five-figure integer that reads like one.

    STRICTNESS IS CARRIED. The verdict is a strict `>`, and so is this: a family exactly ON its
    bar does not state a sign, and the m that merely ties is not returned.

    FAILS CLOSED on a mean of exactly zero, which no number of seeds separates from zero.
    """
    mean_f, stdev_f = _num(mean), _num(stdev)
    if mean_f is None or stdev_f is None or mean_f == 0.0 or stdev_f < 0:
        return None
    if stdev_f == 0.0:
        # A family whose members agree exactly pins its mean with no error. Two draws state the
        # sign, and this is not the degenerate case that needs refusing -- zero error is a real
        # reading, unlike a zero mean.
        return 2
    for m in range(2, _SEEDS_SEARCH_CEILING + 1):
        bar = sems_to_state_a_sign(m)
        if bar is not None and abs(mean_f) > bar * stdev_f / math.sqrt(m):
            return m
    return None


#: What a DRAWN household's id starts with (`population_draw` mints `SYN-{year}-{i:03d}`). Used
#: only to tell a drawn account from the hand-authored static roster, which is the difference
#: between "grow the book" being a lever and being a way of making the floor worse.
DRAWN_ACCOUNT_PREFIX = "SYN-"

#: HOW FAR THE MEASURED SHARE MUST SIT FROM ITS OWN THRESHOLD before the split is allowed to call
#: the verdict. At three seeds each variance carries two degrees of freedom, so a share that lands
#: near the threshold is not evidence about which side of it the truth is on. Named here rather
#: than written into the comparison because the CONSUMER has to publish the margin beside the
#: price -- a boolean alone reads as a resolution, and on 2026-08-29 this bar was cleared by 0.005.
SHARE_DECISIVE_BAR = 0.15

#: EVERY KEY OF THE DECOMPOSITION THAT IS AN ALGEBRAIC FUNCTION OF THE `except` LEG'S VARIANCE, and
#: therefore an identity rather than a measurement the moment that variance is exactly zero. Named
#: as a list rather than written into eleven `if` branches because the failure this exists for is
#: one key surviving the sweep: `share_margin_over_threshold` of 5.55 on a quantity bounded in
#: [0, 1] sat beside `share_is_decisive: true` in the published artefact for a week, and it is the
#: one that reads most like a measurement. A consumer that wants to know whether the key it is
#: about to read was withdrawn checks this list against `rest_of_book_half_is_degenerate`, and
#: `keys_withdrawn` in the artefact is this tuple when it fired.
#:
#: `rest_of_book_sd_gbp` IS DELIBERATELY NOT HERE. It is the leg's own measured spread and it is
#: honestly zero; `irreducible_sd_gbp` is the same number wearing a claim -- that this is a floor
#: no book gets under -- and it is that claim, not the number, that the empty half cannot support.
KEYS_DERIVED_FROM_THE_REST_OF_BOOK_HALF = (
    "priced_share_of_variance",
    "share_at_which_a_bigger_book_could_resolve_it",
    "share_is_decisive",
    "share_margin_over_threshold",
    "irreducible_sd_gbp",
    "larger_settled_book_would_resolve_it",
    "times_this_book",
    "priced_decisions_needed",
    "independent_draws_needed",
    "times_this_book_on_the_published_floor",
    "priced_decisions_needed_on_the_published_floor",
)

#: The keys that are only quantities when the two legs re-drew the SAME quantity -- i.e. every key
#: whose arithmetic runs through `v_only + v_except`.
#:
#: WHY THIS IS A SECOND LIST AND NOT AN EXTENSION OF THE ONE ABOVE. The degenerate-half withdrawal
#: fires when the `except` leg carried no variance, and it takes `irreducible_sd_gbp` and
#: `larger_settled_book_would_resolve_it` with it, because a zero cannot support the CLAIM those
#: two make. A mixed-key split is the opposite case: the `except` leg is a perfectly good
#: measurement of the rest of the book's churn cascade and `sqrt(v_except)` is exactly the figure
#: the page asked for -- it is the SUM that stops meaning anything. Withdrawing the same list in
#: both cases would suppress the one number this whole exercise exists to produce.
#:
#: WHAT GOES WRONG IF THEY ARE PUBLISHED ANYWAY. `v_only` is the spread from re-drawing priced
#: households' ELASTICITY and `v_except` the spread from re-rolling the rest of the book's CHURN
#: DICE. Both are correct. Their sum counts nothing -- the two are not disjoint parts of one
#: variance, they are two different perturbations that may overlap, cancel or compound, and no
#: measurement here says which. `v_only/(v_only + v_except)` is then a ratio of two figures whose
#: ratio is not a quantity, and `reconciliation_ratio` compares that non-sum against a third leg
#: keyed to a fourth thing. Every price derived from them inherits it.
#:
#: THE RECONCILIATION PROSE IS IN THE LIST, not only the ratio. It states in words that the legs
#: "partition the same call stream", which is the sentence that is false -- a withheld number
#: beside a paragraph asserting the thing that was withheld is worse than either alone.
KEYS_DERIVED_FROM_A_ONE_CALL_STREAM_PARTITION = (
    "priced_share_of_variance",
    "reconciliation_ratio",
    "reconciliation_reading",
    "share_at_which_a_bigger_book_could_resolve_it",
    "share_is_decisive",
    "share_margin_over_threshold",
    "times_this_book",
    "priced_decisions_needed",
    "independent_draws_needed",
    "times_this_book_on_the_published_floor",
    "priced_decisions_needed_on_the_published_floor",
    "remedy_price_table",
)


def leg_redraw_key(floor: dict | None) -> str:
    """Which quantity a floor leg re-drew, read off the leg and never off its filename.

    ABSENCE IS `elasticity`, AND THAT IS PROVABLE RATHER THAN CHARITABLE. `redraw_key` was added on
    2026-09-10; before it there was exactly one key and every leg on disk ran it. This is the same
    argument `decompose_floor` already makes for a missing `redraw_scope.mode` on the undecomposed
    slot, and it is available for the same reason: the alternative did not exist yet. It stops
    being available the moment a third key is added without a default, which is why `REDRAW_KEYS`
    is a closed tuple and `noise_floor` writes the field on every leg it produces from now on.
    """
    return ((floor or {}).get("redraw_key")) or "elasticity"

#: The candidate priced-side shares the price table is printed at. A LADDER RATHER THAN A POINT,
#: because at three seeds the measured share is imprecise enough that a reader needs to see how
#: sharply the answer turns on it -- and because the table was printed at these inputs BEFORE the
#: legs that measure the share had finished, which is the only order in which a prediction is one.
_PRICE_TABLE_SHARES = (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.99)


def remedy_price_table(total_variance: float, contrast: float, priced: int,
                       priced_share_of_renewals: float | None,
                       priced_accounts: int | None = None,
                       shares=_PRICE_TABLE_SHARES) -> list[dict]:
    """What a larger settled book would COST, at each candidate split of the floor.

    sd(n)^2 = (1-share)*V + share*V*(n0/n). The first term is the rest of the book's cascade and is
    constant in n; the second is the priced households' own draw and falls as 1/n. Solving
    sd(n) = |contrast| gives the growth this book needs, and the row is UNREACHABLE where the
    constant term alone already exceeds the contrast -- which is not an edge case but the answer
    over most of this table's range.

    WHICH n0, AND IT IS NOT THE ONE THIS FUNCTION USED TO TAKE. One leg produces THREE counts and
    they differ by an order of magnitude: 10 accounts re-drawn, 20 renewal decisions priced, and
    90-103 elasticity CALLS. Only one of them is a sample size.

      * `elasticity_redrawn` (~97/seed) counts CALL SITES, never draws.
        `population_draw.price_elasticity_for_customer` is a pure function of
        (customer_id, seed) -- five calls return one value -- so those ~97 calls are ~9.7 re-reads
        of the same 10 numbers. Indexing 1/n on it claims a sample nearly ten times the real one.
      * `priced` (20) counts renewal DECISIONS. The two decisions on one account share ONE
        elasticity draw, so they are not independent and 20 is not the count of anything that was
        rolled.
      * `accounts_redrawn` (10) counts the INDEPENDENT random variables the leg actually re-rolled.
        That is the sample size, and the 1/n law indexes on it.

    THE MULTIPLIER IS INVARIANT TO THAT CHOICE AND THE ABSOLUTE COLUMNS ARE NOT -- which is why
    `times_this_book` is computed first and both counts are derived from it. `needed/n0` cancels
    n0 exactly, so all three indices agree this book must grow 4.30x; they disagree wildly on
    whether that is "43", "86" or "413", and a reader comparing the wrong one against the funnel's
    1,369 offered renewals draws the wrong conclusion about the same measurement.

    `renewals_the_world_must_offer` is therefore derived from the DECISIONS figure and only from
    it, because `priced_share_of_renewals` is a decisions-over-decisions ratio (20/1369) and
    dividing an ACCOUNT count by it would be a ratio of two different things. Reaching decisions
    from accounts uses this book's own decisions-per-account, which assumes the funnel's
    composition holds as the book grows -- the loosest assumption here, and
    `where_the_priced_decisions_come_from` is why it needs reading before the column is used.
    """
    #: The independence unit, falling back to the decision count only when a caller cannot supply
    #: it. The fallback is the OLD behaviour and it is not silent: `independence_unit` says which
    #: one every row was computed on, so an artefact can never be read as accounts-indexed when it
    #: was decisions-indexed.
    n0 = priced_accounts if isinstance(priced_accounts, int) and priced_accounts > 0 else priced
    rows = []
    for share in shares:
        irreducible = (1.0 - share) * total_variance
        headroom = contrast * contrast - irreducible
        row = {
            "priced_share_of_variance": share,
            "irreducible_sd_gbp": math.sqrt(irreducible),
            "independence_unit": ("priced_accounts" if n0 != priced else "priced_decisions"),
            "priced_accounts_needed": None,
            "priced_decisions_needed": None,
            "times_this_book": None,
            "renewals_the_world_must_offer": None,
        }
        if headroom > 0:
            # THE SCALE-FREE QUANTITY FIRST. Everything below is this number wearing a unit.
            growth = share * total_variance / headroom
            row["times_this_book"] = growth
            row["priced_accounts_needed"] = math.ceil(n0 * growth)
            decisions = math.ceil(priced * growth)
            row["priced_decisions_needed"] = decisions
            if priced_share_of_renewals:
                row["renewals_the_world_must_offer"] = math.ceil(
                    decisions / priced_share_of_renewals)
        rows.append(row)
    return rows


def where_the_priced_decisions_come_from(three_arm: dict) -> dict:
    """WHICH accounts the arm priced, and therefore what "a larger settled book" would have to mean.

    THE COLUMN THIS EXISTS TO STOP BEING MISREAD. "More renewals actually priced by the arm" reads
    as a book-SIZE lever, and the funnel says it may not be one. If every priced decision belongs
    to the hand-authored static roster and none to a drawn household, then growing the drawn book
    adds renewals to `product_not_upliftable` and households to the churn cascade -- it enlarges
    the half of the floor that does not shrink while adding nothing to the half that does, which
    makes the comparison WORSE and not better. Derived from the roster's own ids, never asserted.
    """
    funnel = ((three_arm.get("renewal_funnel") or {}).get("value_arm") or {})
    priced_accounts = [a for a in (funnel.get("accounts_the_arm_priced") or [])
                       if isinstance(a, str)]
    drawn = [a for a in priced_accounts if a.startswith(DRAWN_ACCOUNT_PREFIX)]
    return {
        "accounts_the_arm_priced": priced_accounts,
        "of_those_drawn": len(drawn),
        "of_those_static_roster": len(priced_accounts) - len(drawn),
        "reading": (
            "Every priced decision on this run belongs to the hand-authored static roster; not one "
            "belongs to a drawn household. So 'a larger settled book' cannot mean a larger DRAWN "
            "book: the drawn households' renewals all stop at `product_not_upliftable` because "
            "the world has no standard-variable product for them to be on, and adding more of "
            "them enlarges the churn cascade -- the half of the floor no book size shrinks -- "
            "while adding no priced decisions at all. The lever is a PRODUCT, not a size."
            if priced_accounts and not drawn else
            "{} of the {} accounts the arm priced are drawn households, so a larger drawn book "
            "does reach this arm.".format(len(drawn), len(priced_accounts))),
    }


#: WHAT ONE FLOOR LEG ACTUALLY TOOK -- FROM A LEG THAT FINISHED, since 2026-09-29.
#:
#: UNTIL THEN THIS WAS 6,400, rounded DOWN from `se-noise-floor-20260903`'s "6.4G memory peak" --
#: the MemoryPeak of a run the OOM killer took at 1h 09m, so a FLOOR on the requirement used as
#: its price. It was the same defect `PAIRED_FLOOR_LEG_PEAK_MB` below was corrected for on
#: 2026-09-23, and this sibling was missed. What it cost: at 08:51Z on 2026-09-29 two `--level-arm
#: --noise-floor-seeds` legs (`longjob-ab5-runa`, `-runb`) were launched 25 s apart on a guest the
#: seat had read at 20 GB free. 2 x 6,400 = 12,800 against ~20 GB, so the pair was ADMITTED.
#:
#: TWO RUNS, AND ONLY ONE OF THEM IS A PEAK.
#:   run A (seeds 11111,88888,22222) -- KILLED. "Consumed 1h 3min 31.977s CPU time over 1h 10min
#:     28.885s wall clock time, 8.7G memory peak, 1G memory swap peak"; cgroup MemoryPeak
#:     9,368,956,928 B = 8,935 MB. A second floor, and a LOWER one than the peak run B went on to
#:     reach, which is the point: a kill says only "at least this".
#:   run B (seeds 33333,44444) -- COMPLETED, all six passes, `runB.json` written. "Consumed 2h 53min
#:     55.303s CPU time over 3h 7min 9.958s wall clock time, 10.8G memory peak, 1G memory swap
#:     peak". The unit was transient and was collected on exit, so its exact `MemoryPeak` is gone;
#:     "10.8G" is systemd's one-decimal GiB, i.e. 11,008-11,110 MB. The last exact read, 42 min
#:     before exit, was 11,537,833,984 B = 11,003 MB, which rounds to 10.7G -- so the peak rose in
#:     the last pass, and that read is itself a floor.
#:
#: CGROUP VERSUS VmHWM. The process's own VmHWM, sampled every 20 s until it exited, ended at
#: 11,276,436 kB = 11,012 MB; the cgroup held ~46 MB of page cache beside it. The cgroup is what the
#: OOM killer charges, so the price is keyed to the cgroup figure, and to the TOP of its rounding
#: interval rather than the process's own figure.
#:
#: ROUNDED UP, to 11,200: the first round hundred above 11,110. Up where the old figure rounded
#: down, and for the reason `PAIRED_FLOOR_LEG_PEAK_MB` gives -- this is a completed run, so the
#: residual uncertainty is n=1 rather than a kill, and under-pricing is the direction that killed
#: run A. It is RSS, not RSS+swap, because `available_mb` is MemAvailable and counts no swap.
#:
#: WHAT IT DOES NOT COVER. Run B was a TWO-seed leg; a three-seed leg was never completed, and
#: whether the peak climbs with the seeds in one process is unmeasured. And every `--noise-floor-
#: seeds` leg now pays the `--level-arm` price, which over-prices a two-arm leg -- the safe
#: direction, and the census has no second shape to tell them apart by.
FLOOR_RUN_PEAK_MB = 11200.0

#: THE SAME QUANTITY FOR THE PAIRED LEG, AND IT IS NOT THE SAME NUMBER. systemd's accounting for
#: `longjob-size-term-paired-floor-20260923` (2026-09-23, `--seeds 5101..5106`): MemoryPeak
#: 8,261,423,104 B = 7,878 MB, MemorySwapPeak 2,472,112,128 B = 2,358 MB, "Consumed 1h 25min
#: 41.672s CPU time over 1h 26min 944ms wall clock time", killed by the OOM killer -- so like its
#: sibling above this is a FLOOR on the requirement, not a peak. Rounded DOWN to 7,800 MB on the
#: same convention, and stated in RSS rather than RSS+swap because the quantity it is compared
#: against is `available_mb`, which is MemAvailable and counts no swap; the swap peak is recorded
#: here so the next reader does not re-derive it from a log that has been rotated.
#:
#: WHY A PAIRED LEG IS BIGGER THAN A NOISE-FLOOR LEG, which is the whole reason this is a second
#: constant and not a second caller of the first: a noise-floor leg runs ONE configuration per
#: process, and a paired leg runs BOTH -- blind and seeing -- in one process so the two share a
#: seed, which is the entire point of the instrument. It therefore carries two worlds' retained
#: state where the sibling carries one, and 6,400 under-prices it by ~1,478 MB of RSS in the
#: flattering direction.
PAIRED_FLOOR_RUN_PEAK_MB = 7800.0

#: WHAT ONE LEG OF THAT PAIR COSTS -- NOW MEASURED, AND IT WENT UP. Until 2026-09-23 19:50Z this
#: was `PAIRED_FLOOR_RUN_PEAK_MB` (7,800) used as an UPPER BOUND, on the reasoning that a leg is
#: contained in the pair that ran it. **THE CONTAINMENT ARGUMENT WAS SOUND AND ITS INPUT WAS NOT.**
#: The 7,878 MB it bounded from was the MemoryPeak of a pair that the OOM killer took at 1h 26m --
#: so that pair never reached its own peak, 7,878 was a FLOOR on the pair's requirement (the comment
#: on `PAIRED_FLOOR_RUN_PEAK_MB` says so in as many words), and a floor cannot bound anything from
#: above. The tree carried a refusal threshold BELOW the cost it existed to refuse, in the one
#: direction that kills, for the whole life of the split.
#:
#: WHAT IS MEASURED NOW. `longjob-size-term-paired-floor-legs-20260923`, one leg per process, four
#: legs run to completion and each recording its own `VmHWM` into its shard:
#:
#:     base blind 7,989.7 | base seeing 8,094.1 | 5101 blind 8,291.8 | 5101 seeing 8,280.6 MB
#:
#: Max 8,291.8 MB -- 491.8 MB ABOVE the bound that was admitting these very legs. The first three
#: rose monotonically and the fourth did not, so this is spread around ~8,100-8,300 and not a leak
#: climbing with leg index; n=4 of 14, and the figure is re-read when the family closes.
#:
#: WHY 8,400 AND NOT 8,292, which is the part a leg's own VmHWM cannot say. What OOM-kills is the
#: CGROUP, not the process, and the same unit's `MemoryPeak` is 8,767,266,816 B = 8,361.1 MB --
#: 69.3 MB more than the biggest leg in it, because the orchestrator sits in that cgroup alongside
#: its child. The census deliberately does NOT count the orchestrator as a leg (it holds ~125 MB of
#: argv and shards, and counting it would charge the guest a full leg twice), so folding its
#: footprint into the leg's price is the ONLY place in this arithmetic it can be counted at all.
#: 8,400 is the first round hundred above the cgroup figure that actually does the killing.
#:
#: AND THE ROUNDING GOES UP HERE WHERE ITS SIBLINGS ROUND DOWN, which is a difference in the
#: evidence and not a change of convention. 6,400 and 7,800 were both rounded DOWN from OOM-killed
#: runs -- already-underestimates, where rounding further down only widened a known-permissive gap
#: and the stated worry was refusing runs that would have finished. This is the first figure taken
#: from processes that RAN TO COMPLETION, so it is a true peak rather than a floor, and the residual
#: uncertainty is the other way: it is the max over 4 legs of a 14-leg family. Under-pricing is what
#: killed the 2026-09-23 run; over-pricing by 39 MB on a 24 GB guest costs nothing.
PAIRED_FLOOR_LEG_PEAK_MB = 8400.0

#: HOW A FLOOR LEG IS RECOGNISED, and what one of that shape was measured to cost.
#:
#: THE DEFECT THIS EXISTS FOR. Until 2026-09-23 this was not a table: the census matched exactly
#: one shape -- an argv carrying BOTH `--noise-floor-seeds` and `run_value_cycle_ab` -- and the
#: arithmetic priced every leg at `FLOOR_RUN_PEAK_MB`. `tools.size_term_paired_floor` is a floor
#: leg by every property that matters to this guard (hours long, multi-gigabyte, OOM-killable,
#: writes the artefact a seat is waiting on) and carries NEITHER token, so it was invisible in
#: both directions at once: it did not count itself against the legs already running, and no
#: leg launched beside it could see it. It was admitted on 2026-09-23 against a 6,400 MB price,
#: peaked at 7,878 MB, and was OOM-killed at 1h 26m having written nothing -- the exact failure,
#: to the shape of the log line, that `floor_run_headroom_refusal` was landed to prevent, walked
#: around by a leg the population filter could not see.
#:
#: EACH ENTRY IS (module substring, flag token, measured peak MB). The flag must be its OWN argv
#: token and the module is matched as a substring, which is the discriminator the 2026-09-03
#: census already learned the hard way: a sibling shell carries the whole pipeline as one argv
#: element, so an exact-token test on the flag rejects it while a substring test counts a leg
#: that does not exist.
#: THE PAIRED ROW MOVED FROM `--seeds` TO `--leg-only` ON 2026-09-23 AND THAT IS A CORRECTION, NOT
#: A WIDENING. `--seeds` is now the ORCHESTRATOR: it spawns a child per leg, waits, and holds no
#: simulation state -- tens of megabytes, not thousands. Leaving it in this table would price a
#: family at its orchestrator's peak PLUS its child leg's, charging the guest twice for the one leg
#: actually running and refusing families this machine can hold. The token that marks a process
#: which will really grow to gigabytes is `--leg-only`, so that is the token counted. A `--seeds`
#: process is now invisible here and SHOULD be, because it is no longer a floor leg; the control
#: that keeps that true is the one asserting the orchestrator runs no leg in its own process.
FLOOR_LEG_SHAPES = (
    ("run_value_cycle_ab", "--noise-floor-seeds", FLOOR_RUN_PEAK_MB),
    ("size_term_paired_floor", "--leg-only", PAIRED_FLOOR_LEG_PEAK_MB),
)


def running_floor_legs(proc_root: Path | None = None) -> list[tuple[int, float, float]]:
    """Every OTHER floor leg on this machine, as `(pid, current_rss_mb, its_shape_peak_mb)`.

    THE PEAK IS PART OF THE CENSUS ENTRY, not applied by the caller, because the two leg shapes
    do NOT cost the same and a census that reports only a count forces the caller to multiply one
    peak by it. That multiplication is what admitted the 2026-09-23 paired run: three legs of two
    different shapes priced as three of the smaller one.

    NOT `pgrep -f`. The pattern that identifies a floor leg is the exact string an agent's own
    prompt or shell command quotes when it talks about one, so a cmdline grep matches the process
    ASKING the question and reports a leg that does not exist. This reads `/proc` directly and
    drops this process and its ancestors, which is the same exclusion `tools/wait_for.py` makes
    and for the same reason.
    """
    proc_root = proc_root or Path("/proc")
    mine = {os.getpid()} | _ancestors(proc_root, os.getpid())

    legs = []
    for entry in proc_root.iterdir():
        if not entry.name.isdigit() or int(entry.name) in mine:
            continue
        try:
            argv = [tok for tok in (entry / "cmdline").read_bytes()
                    .decode("utf-8", "replace").split("\x00") if tok]
            # A LAUNCHER HANDS ITS CHILD OVER AFTER A BARE `--` (`launch_long_job ... -- python3 -m
            # tools.run_value_cycle_ab --noise-floor-seeds ...`), so the leg's tokens sit in the
            # launcher's own argv. The leg runs in its own unit, not as the launcher's child, so no
            # ancestor exclusion reaches it: the launcher was counted as an 11.2 GB leg at 18 MB, and
            # every floor launched that way refused itself (2026-10-14, termcost-arms-floor-a).
            if "--" in argv:
                argv = argv[:argv.index("--")]
            # TOKENS, NEVER A SUBSTRING OF THE WHOLE LINE. Excluding self and ancestors is not
            # enough: a SIBLING shell carries the full pipeline as ONE argv element, so a
            # substring test matches `bash -c "python3 -m tools.run_value_cycle_ab
            # --noise-floor-seeds ..."` and counts a leg that does not exist. Found by running
            # the refusal rather than by reading it -- it reported three legs on a machine with
            # two, the third being this very command's own shell. Over-counting is the dangerous
            # direction: it refuses runs that would have fitted, which makes the bound
            # unmeasurable, which is the failure this refusal exists to prevent.
            # A real leg has `--noise-floor-seeds` as its OWN token; a shell has it inside one.
            peak_mb = next((peak for module, flag, peak in FLOOR_LEG_SHAPES
                            if flag in argv and any(module in tok for tok in argv)), None)
            if peak_mb is None:
                continue
            rss_kb = next(int(ln.split()[1]) for ln in
                          (entry / "status").read_text(encoding="utf-8").splitlines()
                          if ln.startswith("VmRSS:"))
        except Exception:  # noqa: BLE001 -- a process that exited mid-read is not a leg
            continue
        legs.append((int(entry.name), rss_kb / 1024.0, peak_mb))
    # ONE LEG, ONE PRICE, HOWEVER MANY PROCESSES CARRY ITS ARGV. `/usr/bin/time -v python3 -m
    # tools.run_value_cycle_ab --noise-floor-seeds ...` is a 1.7 MB wrapper whose own argv holds
    # both tokens, so on 2026-10-02 17:16Z the wrapper and its python child were priced as two
    # legs and a floor beside them was asked for 33,600 MB where 22,400 MB was owed. A matched
    # process that is an ANCESTOR of another matched process is that leg's wrapper, not a second
    # leg; the descendant is kept because it is the one that grows.
    wrappers = set()
    pids = {pid for pid, _rss, _peak in legs}
    for pid, _rss, _peak in legs:
        wrappers |= _ancestors(proc_root, pid) & pids
    return [leg for leg in legs if leg[0] not in wrappers]


def _ancestors(proc_root: Path, pid: int) -> set[int]:
    """The ppid chain above `pid` under `proc_root`, excluding `pid` itself."""
    seen: set[int] = set()
    for _ in range(32):  # bounded: a cycle in ppid would otherwise hang the refusal
        try:
            stat = (proc_root / str(pid) / "status").read_text(encoding="utf-8")
            pid = int(next(ln for ln in stat.splitlines()
                           if ln.startswith("PPid:")).split()[1])
        except Exception:  # noqa: BLE001 -- an unreadable ancestor just stops the walk
            break
        if pid <= 0 or pid in seen:
            break
        seen.add(pid)
    return seen


def _peak_provenance(own_peak_mb: float) -> str:
    """Which kill established the peak this refusal is quoting.

    A refusal that names its reason is how the refusal itself gets corrected, and this one was
    quoting the 2026-09-03 noise-floor kill whatever peak it had just priced -- so a paired leg
    refused at 7,800 MB cited a run that never reached 7,800 and was 20 days older than the
    evidence. The number and the run that measured it must move together.
    """
    if own_peak_mb == PAIRED_FLOOR_LEG_PEAK_MB:
        return ("The 2026-09-23 leg family that established this peak ran its legs to COMPLETION "
                "-- max leg VmHWM 8,291.8 MB over 4 legs, cgroup MemoryPeak 8,361.1 MB -- so "
                "unlike its siblings this price is a measured peak and not a floor from a kill")
    if own_peak_mb == PAIRED_FLOOR_RUN_PEAK_MB:
        return ("The 2026-09-23 paired run that established this peak reached 7,878 MB RSS and "
                "2,358 MB of swap before the OOM killer took it at 1h 26m, having written NOTHING")
    return ("The 2026-09-29 --level-arm leg that established this peak, longjob-ab5-runb, ran to "
            "COMPLETION at a 10.8G cgroup peak; its twin run A, admitted beside it at the old "
            "6,400 MB price, was OOM-killed at 1h 10m having written NOTHING")


def floor_run_headroom_refusal(sample_fn=None, legs_fn=None,
                               own_peak_mb: float | None = None) -> str | None:
    """Refuse a floor run this machine cannot hold, BEFORE it spends an hour proving it.

    THE DEFECT THIS SERVES. On 2026-09-03 three floor legs were launched concurrently as transient
    units. Each grows to ~6.4 GB against a guest of ~24 GB that was already carrying two other
    seats; the undecomposed leg -- the one that produces the PUBLISHED bound -- was OOM-killed
    after 1h 09m and wrote no artefact at all. The failure was SILENT in the only place anyone
    looks: the output file simply never appeared, and `--out` had named it an hour earlier. A run
    that dies at 90 minutes with no file is indistinguishable from one still running, which is why
    the next session repeats it.

    WHY FREE MEMORY AT LAUNCH IS THE WRONG QUESTION, and the first draft of this asked it. A floor
    leg starts small and GROWS over its hour. When the third leg launched, the first two held about
    a gigabyte each and MemAvailable looked ample -- so a check against free memory now would have
    waved all three through and changed nothing. What has to be compared is the PEAK the legs are
    collectively heading for against what the guest can ever offer them. So: every running leg is
    counted at its measured peak, its current RSS is added back because the sample already counts
    it as used, and the caller's own peak is added on top.

    Arithmetic on the numbers that actually occurred: at the third launch, two legs at ~1 GB RSS
    with ~15 GB available needs 3 x 6.4 = 19.2 GB against 15 + 2 = 17 GB -- REFUSED, correctly.
    One leg alone on an idle guest needs 6.4 GB against ~18 GB -- allowed, so the PASS branch is
    reachable and this is not a constant verdict. At the price re-measured on 2026-09-29 (11.2 GB
    per leg) the 08:51Z pair needs 22.4 GB against ~20.3 GB -- REFUSED -- and either leg alone
    still fits in 20 GB.

    FAILS CLOSED AND NAMES ITS REASON. An unreadable `/proc/meminfo` refuses rather than assuming
    room; "we cannot tell" is a result. The guest's own size is READ and never quoted, because it
    moves.
    """
    sample_fn = sample_fn or _headroom_sample
    legs_fn = legs_fn or running_floor_legs
    own_peak = float(own_peak_mb if own_peak_mb is not None else FLOOR_RUN_PEAK_MB)
    try:
        obs = sample_fn()
    except Exception as exc:  # noqa: BLE001 -- any failure is "cannot establish", not "fine"
        return ("this machine's memory could not be read ({}), so it cannot be shown to hold a "
                "floor run's measured {:,.0f} MB peak; refusing rather than being OOM-killed an "
                "hour in".format(exc, own_peak))
    available = obs.get("available_mb")
    if available is None:
        return ("this machine reported no MemAvailable, so it cannot be shown to hold a floor "
                "run's measured {:,.0f} MB peak".format(own_peak))

    legs = legs_fn()
    held_now = sum(rss for _, rss, _peak in legs)
    # Every leg that is running AT ITS OWN SHAPE'S measured peak, plus this one at its own. A
    # single peak multiplied by a count prices a paired leg as a noise-floor leg, which is what
    # admitted the run that was OOM-killed on 2026-09-23.
    required = sum(peak for _pid, _rss, peak in legs) + own_peak
    headroom = float(available) + held_now
    if headroom >= required:
        return None
    return (
        "a floor leg peaked at {need:,.0f} MB when it was measured, {n} other leg(s) are already "
        "running (pids {pids}, holding {held:,.0f} MB and still growing), so this guest needs "
        "{req:,.0f} MB to see them all through and can offer {have:,.0f} MB "
        "({avail:,.0f} available + {held:,.0f} already held, of {total:,.0f} total; swap free "
        "{swap:,.0f} MB). {provenance} -- an absent artefact reads exactly like a run still in "
        "progress. Run the legs one at a time, or pass --ignore-headroom if this guest grew."
    ).format(need=own_peak, n=len(legs), provenance=_peak_provenance(own_peak),
             pids=", ".join(str(p) for p, _rss, _peak in legs) or "none",
             held=held_now, req=required, have=headroom, avail=float(available),
             total=float(obs.get("total_mb") or 0.0),
             swap=float(obs.get("swap_free_mb") or 0.0))


def _headroom_sample() -> dict:
    """Imported at call time, so this module stays importable where `background/` is not."""
    from background.resource_headroom import sample

    return sample()


#: Set on an artefact written INSTEAD of a floor run, never on one written by a floor run.
FLOOR_REFUSAL_MARKER = "floor_run_refused"


def floor_refusal_artefact(reason: str) -> dict:
    """The artefact a REFUSED floor run leaves behind, so the refusal is visible where the floor
    would have been.

    THE DEFECT THIS SERVES, and it is the one the headroom refusal above half-fixed. That refusal
    was landed because the undecomposed leg was OOM-killed at 1h 09m and wrote nothing, and the
    filed reason was not the lost hour -- it was that "an absent artefact reads exactly like a run
    still in progress", so the next session waits, or relaunches and loses another hour. The
    refusal removed the OOM as a CAUSE of that absence and left the absence itself untouched:
    `print(...); return 2` puts the reason on a stdout nobody reads an hour later, and `--out` is
    still not there. Same silence, same misreading, one cause earlier. So the refusal writes.

    IT CARRIES NO `generated_at`, AND THAT IS THE POINT rather than an omission. Every consumer
    keys freshness off that field; `generate_value_arms_data._staleness_caveat` reads it to decide
    whether the bound and the point estimate describe one world. A refusal that stamped itself
    `generated_at` would be read as a floor measured NOW -- the newest artefact on disk, and the
    most misleading, because nothing was measured. Withholding it makes the caveat fail closed on
    its own existing branch ("one of these two runs carries no timestamp"). `refused_at` records
    when the refusal happened without claiming anything was measured then.

    It carries `world_identity` because that is honest and useful -- the world the run WOULD have
    measured -- and it is safe: `decompose_floor` refuses it twice over anyway, once on seeds and
    once on the absent spread, both with named reasons.
    """
    return {
        "available": False,
        FLOOR_REFUSAL_MARKER: True,
        "what_this_is": (
            "NOT A MEASUREMENT. A floor run was asked for at this path and refused before it "
            "started, so this file stands where the floor would have been. It exists so that "
            "'refused' and 'still running' are different things on disk."),
        "why_not": reason,
        "refused_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "producing_commit": producing_commit(),
        "world_identity": world_identity(),
        # A REFUSAL SITTING AT A PROMOTED PATH IS STILL A RUN, and it must still be able to say
        # which one -- otherwise a refusal landing on the noise-floor target takes that target's
        # grading away entirely, and "we cannot tell which run is here" would be caused by the
        # thing that exists to make refused and still-running distinguishable. `refused_at`
        # stands where `generated_at` would; the omission of `generated_at` is deliberate and
        # explained above, so the declaration names the field that IS here rather than the one a
        # convention would expect.
        "run_identity_fields": ["refused_at", "producing_commit.commit",
                                "producing_commit.resolved_at", "world_identity.digest"],
        "how_to_read_this": (
            "No spread was measured, so no bound can be quoted from this file and every consumer "
            "reads it as unavailable. Re-run the leg when the machine can hold it; this file is "
            "overwritten by the run that succeeds."),
    }


def floor_refusal_would_clobber(out: Path) -> bool:
    """True when `out` already holds a real floor and a refusal must not be written over it.

    WHY THIS GUARD EXISTS. The obvious implementation writes the refusal unconditionally, and it
    would destroy a measurement: these legs are re-run at the SAME `--out` path across worlds, so
    a refused re-run would replace a good floor with its own excuse and fail the page closed for a
    reason that has nothing to do with the figures. That is the class already filed on this repo's
    capture tooling on 2026-09-03 -- a default that overwrites the artefact another instrument
    reads. A refusal may replace a refusal; it may never replace a run.

    Unreadable or unparseable is treated as CLOBBERABLE-NOT: if we cannot show the file is a
    refusal, we do not overwrite it.
    """
    if not out.exists():
        return False
    try:
        return json.loads(out.read_text(encoding="utf-8")).get(FLOOR_REFUSAL_MARKER) is not True
    except Exception:  # noqa: BLE001 -- cannot establish it is a refusal, so do not overwrite it
        return True


#: The three quantities a leg's own seed rows carry (see `level_vs_selection` and the noise-floor
#: seed schema). `decompose_floor` can split any one of them; which one it is told to is what
#: `SEAT_FINDING_THE_REMEDY_IS_RECONCILED_ON_BOOK_AND_WORLD_AND_NEVER_ON_THE_QUANTITY_2026-09-03`
#: found missing -- the function always split `selection_gbp` while the page it feeds has bounded
#: on `value_advantage_gbp` since `a70cc11e1`, silently.
DECOMPOSABLE_CONTRASTS = ("value_advantage_gbp", "level_advantage_gbp", "selection_gbp")


def trees_the_legs_ran_on(undecomposed: dict, priced_only: dict, priced_except: dict,
                          three_arm: dict) -> dict:
    """Which code drew each of the four legs a decomposition reads. RECORDED, never a refusal.

    THE GAP THIS FILLS. `decompose_floor` refuses legs from two WORLDS and says why: a variance
    measured over one departure level is not a component of a variance measured over another. The
    same argument applies to the CODE, more forcefully -- the three floor legs are supposed to
    partition one call stream, and if different trees drew them they are not two halves of one
    thing and the reconciliation ratio is measuring something else. `world_identity.digest` cannot
    see it: it is the per-year departure anchors and nothing else. `producing_commit.commit` is
    stamped on every leg already and was read by nothing.
    (`SEAT_FINDING_THE_FLOOR_DECOMPOSITION_CHECKS_THE_WORLD_AND_NOT_THE_TREE_2026-09-10`.)

    WHY IT RECORDS AND DOES NOT REFUSE, WHICH IS THE WHOLE DESIGN. A refusal would have to be keyed
    to hash equality, and hash equality is not the property. The decomposition on disk today is
    built from legs at `1d821e12b` (`all`) and `416e829c7` (`only`, `except`) -- two commits whose
    diff over `simulation/`, `company/` and `saas/` is EMPTY. A control keyed to today's answer
    would refuse that correct artefact, and would go on passing the day two trees with the same
    hash-distance did differ. So this names the commits and lets the consumer weigh them.

    UNSTAMPED IS `None` AND NEVER `True`. A missing stamp is not evidence the trees agree, and
    defaulting it the flattering way would make the oldest artefacts -- the ones that predate the
    stamp entirely -- render as the cleanest provenance in the file. Same rule as
    `generate_value_arms_data._floor_tree_pairing`, which asks this of the floor-and-figure pair
    page-side; this asks it of the four legs, where the numbers are.
    """
    def _commit(leg: dict):
        commit = ((leg or {}).get("producing_commit") or {}).get("commit")
        return commit if isinstance(commit, str) and commit.strip() else None

    commits = {"undecomposed": _commit(undecomposed), "only": _commit(priced_only),
               "except": _commit(priced_except), "three_arm": _commit(three_arm)}
    floor_slots = ("undecomposed", "only", "except")
    unstamped = sorted(name for name, c in commits.items() if not c)

    floor_one_tree = (None if any(not commits[s] for s in floor_slots)
                      else len({commits[s] for s in floor_slots}) == 1)
    # THE CONTRAST IS COMPARED AGAINST THE FLOOR LEGS ONLY WHEN THEY AGREE AMONG THEMSELVES.
    # Against three trees there is no single tree for it to match, and picking one to compare it
    # with would answer a different question from the one the key names.
    contrast_same = (None if (floor_one_tree is not True or not commits["three_arm"])
                     else commits["three_arm"] == commits["undecomposed"])

    return {
        "commits": commits,
        "floor_legs_ran_on_one_tree": floor_one_tree,
        "contrast_drawn_by_the_same_tree": contrast_same,
        "unavailable_because": (
            None if not unstamped else
            "these legs carry no `producing_commit.commit` ({}), so the trees that drew them "
            "cannot be shown to agree -- read as unknown, never as a match".format(
                ", ".join(unstamped))),
        "why_this_is_here": (
            "The three floor legs must partition ONE call stream for `reconciliation_ratio` to "
            "mean anything, and only the code they ran under decides that stream. This project "
            "has measured what a tree difference costs on exactly this quantity: the same seed in "
            "the same world returned a `selection_gbp` differing by +38.96 to +61.38 under two "
            "trees. `contrast_drawn_by_the_same_tree` is the weaker, caveat-grade question -- a "
            "floor and the figure it bounds from two trees is a bound short by one question, not "
            "a broken partition."),
    }


def decompose_floor(undecomposed: dict, priced_only: dict, priced_except: dict,
                    three_arm: dict, contrast_field: str = "selection_gbp") -> dict:
    """Split `contrast_field`'s floor into the priced households' half and the rest of the book's.

    THE RECONCILIATION IS THE CONTROL, not the two numbers. Two legs run separately could differ
    for any reason -- a different roster, a different window, a runner that drifted between them.
    What says they are a decomposition of ONE quantity is that their variances roughly SUM to the
    undecomposed one, because they partition the same call stream. That ratio is published whether
    it is flattering or not, and a reader who does not like it can stop reading here.

    AND ITS PRECISION IS PUBLISHED WITH IT. Every leg here is three seeds, so each variance carries
    two degrees of freedom and a 90% interval spanning roughly a sixth to nine times the truth.
    That is wide enough that this decomposition can say which half DOMINATES only when the split is
    lopsided, and `share_is_decisive` says whether it was. A borderline split is reported as
    borderline; it is not rounded into a verdict.

    `contrast_field` NAMES ITSELF IN THE OUTPUT (`"contrast"`), MACHINE-READABLE, so a consumer
    can check it against the figure it is about to caveat rather than trust the prose above. The
    default stays `selection_gbp` for every caller that predates this parameter -- the leg files
    have always carried it, so this is not a behaviour change, only a declaration of one that was
    already true and previously unstated.
    """
    def _variance(floor: dict):
        vals = [_num(row.get(contrast_field)) for row in (floor.get("seeds") or [])]
        vals = [v for v in vals if v is not None]
        return (statistics.variance(vals) if len(vals) > 1 else None), len(vals)

    def _mode(floor: dict):
        return ((floor or {}).get("redraw_scope") or {}).get("mode")

    # THE TWO HALVES MUST NAME THEMSELVES. `only` and `except` are never inferred from a filename
    # or from an absent key: a leg run in the wrong mode and read as the other one hands the whole
    # variance to the wrong side, which is a conclusion rather than a measurement.
    for expected, floor in (("only", priced_only), ("except", priced_except)):
        if _mode(floor) != expected:
            return {"available": False,
                    "why_not": ("expected a floor with `redraw_scope.mode == {!r}` and got {!r}; "
                                "refusing to decompose legs that do not name their own half"
                                .format(expected, _mode(floor)))}

    # ONE WORLD ACROSS ALL FOUR LEGS, OR NO DECOMPOSITION. This is the same refusal as the mode
    # check above and for a stronger reason: a variance measured over one departure level is not a
    # component of a variance measured over another, so legs from two worlds do not partition
    # anything and their ratio is not a reconciliation. `c30b98048` (2026-08-31) is the filed
    # instance of exactly this -- "the bound that decided 'cannot resolve' was measured in another
    # world, and the new one is wider". Absence refuses too: a leg that cannot name its world
    # cannot be shown to share one, and unknown provenance on a bound reads as fine unless
    # something says otherwise.
    worlds = {
        name: ((leg or {}).get("world_identity") or {}).get("digest")
        for name, leg in (("undecomposed", undecomposed), ("only", priced_only),
                          ("except", priced_except), ("three_arm", three_arm))
    }
    unstamped = sorted(name for name, digest in worlds.items() if not digest)
    if unstamped:
        return {"available": False,
                "why_not": ("these legs do not say which world they ran in ({}), so they cannot be "
                            "shown to share one departure level; a variance measured over one "
                            "level is not a component of a variance measured over another"
                            .format(", ".join(unstamped)))}
    if len(set(worlds.values())) > 1:
        return {"available": False,
                "why_not": ("these legs ran in {} different worlds ({}), so their variances do not "
                            "partition one call stream and their ratio is not a reconciliation"
                            .format(len(set(worlds.values())),
                                    ", ".join(f"{n}={d}" for n, d in sorted(worlds.items()))))}
    # One digest is not one world: the switches are asked too.
    for name, leg in (("only", priced_only), ("except", priced_except), ("three_arm", three_arm)):
        refusal = world_stamps_pair((undecomposed or {}).get("world_identity"),
                                    (leg or {}).get("world_identity"))
        if refusal:
            return {"available": False,
                    "why_not": "the undecomposed leg and `{}` are not one world: {}".format(
                        name, refusal)}

    # THE UNDECOMPOSED LEG MAY PREDATE THE KEY, AND ONLY THAT LEG. Every floor run before
    # 2026-08-29 re-drew the whole book because no other mode existed, so a missing `redraw_scope`
    # on this slot is provably `all` rather than ambiguous -- and this slot is used for ONE thing,
    # the reconciliation check, never for the split itself. A leg that names a different mode is
    # still refused.
    if _mode(undecomposed) not in (None, "all"):
        return {"available": False,
                "why_not": ("the undecomposed slot carries a floor in `{}` mode, which is one of "
                            "the halves and not the whole".format(_mode(undecomposed)))}
    seed_sets = [tuple(sorted(int(r["seed"]) for r in (f.get("seeds") or [])))
                 for f in (undecomposed, priced_only, priced_except)]
    if len(set(seed_sets)) != 1:
        return {"available": False,
                "why_not": ("the three legs ran on different seeds ({}), so their variances are "
                            "not three readings of one quantity and their difference is not a "
                            "decomposition".format(seed_sets))}

    v_all, n_seeds = _variance(undecomposed)
    v_only, _ = _variance(priced_only)
    v_except, _ = _variance(priced_except)
    if None in (v_all, v_only, v_except) or v_only + v_except <= 0:
        return {"available": False,
                "why_not": "a leg produced no `{}` spread, so there is nothing to split"
                           .format(contrast_field)}

    split = (three_arm.get("level_vs_selection") or {})
    contrast = _num(split.get(contrast_field))
    funnel = ((three_arm.get("renewal_funnel") or {}).get("value_arm") or {})
    priced = funnel.get("priced")
    offered = funnel.get("renewals_the_world_offered")
    if contrast is None or not isinstance(priced, int) or priced <= 0:
        return {"available": False,
                "why_not": ("the three-arm run carries no `{}` contrast or no priced count, so "
                            "there is no figure to price a remedy against").format(contrast_field)}

    # THE IRREDUCIBLE FLOOR IS MEASURED, NOT SCALED. It is the `except` leg's own spread and
    # nothing else: the rest of the book's churn cascade landing in the same net, present at any
    # priced count because none of it is priced. Rescaling it onto `v_all`'s total was the first
    # draft here and it is worse -- it borrows a third leg's sampling error into the one figure the
    # verdict turns on, to buy nothing. `v_all` is used for the reconciliation check and for that
    # alone, which is what makes the check a check.
    total = v_only + v_except
    priced_share = v_only / total
    reconciliation = total / v_all
    irreducible_sd = math.sqrt(v_except)
    resolvable_at_any_book = _resolves(contrast, irreducible_sd)

    # AND WHEN THAT LEG CARRIES NO VARIANCE AT ALL, EVERY FIGURE DERIVED FROM IT IS ALGEBRA. A
    # `v_except` of exactly zero is not a small measurement: it is what x/(x+0), sqrt(0) and
    # "any contrast exceeds zero" return, for every seed, in every world, at any book size. The
    # counts beside it (`rest_of_book_measured_over`) say whether that zero is a finding about the
    # world or the shape of the instrument, and NOTHING downstream can tell those apart -- so the
    # downstream keys are withdrawn rather than published, per `KEYS_DERIVED_FROM_THE_REST_OF_
    # BOOK_HALF`. KEYED TO THE ZERO, NOT TO A SIZE: no bar for "too few accounts" is set here,
    # because any such bar would be a number picked because a number was needed, and a leg that
    # re-drew five households and returned a real spread is a real, if imprecise, measurement.
    # (`SEAT_FINDING_THE_FLOOR_DECOMPOSITIONS_REST_OF_BOOK_HALF_IS_EMPTY_ON_THIS_BOOK_SO_ITS_
    # SHARE_IS_AN_IDENTITY_2026-09-10`, which found `priced_share_of_variance: 1.0`,
    # `irreducible_sd_gbp: 0.0` and `larger_settled_book_would_resolve_it: true` published as
    # findings off three `except` seeds that returned one identical number.)
    rest_of_book_half_is_degenerate = (v_except == 0.0)

    # THE SAMPLE SIZE IS READ OFF THE LEG THAT MEASURED IT, not off the funnel. `accounts_redrawn`
    # is how many independent elasticity draws the `only` leg actually re-rolled; the funnel's
    # `priced` counts DECISIONS, and two decisions on one account share one draw. Seeds that
    # disagree about it are not three readings of one sample size, so the unit is withheld rather
    # than averaged -- and the table then falls back to the decision index, saying so in its rows.
    redrawn_counts = {r.get("accounts_redrawn") for r in (priced_only.get("seeds") or [])}
    priced_accounts = (redrawn_counts.pop() if len(redrawn_counts) == 1 else None)
    if not isinstance(priced_accounts, int) or priced_accounts <= 0:
        priced_accounts = None

    growth = None
    decisions_needed = None
    accounts_needed = None
    if resolvable_at_any_book:
        # sd(n)^2 = V_except + V_only * (n0 / n)  ->  solve sd(n) = |contrast|.
        # The priced half shrinks as 1/n because it is a mean over n INDEPENDENT draws -- the
        # accounts, not the decisions and not the calls (see `remedy_price_table`); the other half
        # is a constant in n. n0 cancels, so the multiplier below is the measurement and the two
        # counts are it wearing a unit. Both halves are held at the values THIS book measured, so
        # this is a first-order price and not a forecast -- the contrast itself would move too.
        growth = v_only / (contrast * contrast - v_except)
        decisions_needed = math.ceil(priced * growth)
        if priced_accounts:
            accounts_needed = math.ceil(priced_accounts * growth)

    # THE SAME ARITHMETIC AGAINST THE FLOOR THE PAGE ACTUALLY PUBLISHES AS ITS BOUND, because
    # `growth` above is priced on `total` -- the two legs' OWN sum -- and the reconciliation ratio
    # says how far that sits from `v_all`. On 2026-08-30 it was 0.66x: inside the 0.3-3.0 tolerance
    # and still a factor of 1.5 in the price, because a book that brings the LEGS' total under the
    # contrast can leave the published +-figure above it. Neither number is the authority and the
    # gap between them is this instrument's precision at three seeds, so BOTH are published and
    # the consumer states the larger. Silently pricing on whichever is smaller is fail-open under
    # the very tolerance this artefact prints two fields above.
    growth_on_published = None
    decisions_needed_on_published = None
    # THE SAME SIGN BAR AS `resolvable_at_any_book`, IN THE PUBLISHED-FLOOR BASIS, and it is named
    # rather than left as a bare `> 0` because it is a grade and not a degenerate-input guard:
    # `headroom_all` IS this price's denominator, so clearing it is the statement that the
    # denominator's interval excludes zero, and failing it is the statement that the published
    # +-figure's irreducible part already covers the contrast. The two bars can disagree -- they
    # are priced on `total` and on `v_all` respectively, and the reconciliation ratio is how far
    # apart those sit -- so this one carries its own name and its own reason.
    resolvable_on_the_published_floor = False
    if v_all > 0:
        headroom_all = contrast * contrast - (1.0 - priced_share) * v_all
        resolvable_on_the_published_floor = headroom_all > 0
        if resolvable_on_the_published_floor:
            growth_on_published = priced_share * v_all / headroom_all
            decisions_needed_on_published = math.ceil(priced * growth_on_published)

    #: WHAT THE COUNTS BEHIND THE ZERO WERE, composed once so the withdrawal reason and the block
    #: beside `rest_of_book_sd_gbp` cannot drift into two different accounts of one leg.
    #: KEY-NEUTRAL SINCE 2026-09-10: `draws_redrawn`/`draw_calls` are the same two counts on any
    #: key, and the `elasticity_*` fallback is what an artefact written before that date carries.
    #: Read in that order rather than the other way round -- a churn-roll leg publishes the
    #: elasticity names as `None` on purpose, so a fallback-first read would find nothing and
    #: report "an unrecorded number" over a leg that recorded it perfectly well.
    def _per_seed(floor: dict, *fields: str) -> list[int]:
        for field in fields:
            found = sorted(c for c in {r.get(field) for r in (floor.get("seeds") or [])}
                           if isinstance(c, int))
            if found:
                return found
        return []

    except_accounts = _per_seed(priced_except, "accounts_redrawn")
    except_calls = _per_seed(priced_except, "draws_redrawn", "elasticity_redrawn")
    run_calls = _per_seed(priced_except, "draw_calls", "elasticity_draws")

    # WHICH QUANTITY EACH LEG RE-DREW, AND WHETHER THAT IS ONE QUANTITY. Read off the legs, never
    # off their filenames, for the same reason the mode is. See
    # `KEYS_DERIVED_FROM_A_ONE_CALL_STREAM_PARTITION` for what a mixed answer invalidates and --
    # just as importantly -- what it does not.
    leg_keys = {name: leg_redraw_key(leg)
                for name, leg in (("undecomposed", undecomposed), ("only", priced_only),
                                  ("except", priced_except))}
    legs_share_one_call_stream = len(set(leg_keys.values())) == 1

    out = {
        "available": True,
        "what_this_is": (
            "The `{}` noise floor cut into the half that a larger settled book buys down and the "
            "half it cannot touch, from two extra floor legs that partition one call stream, plus "
            "what each remedy would cost.").format(contrast_field),
        # THE MACHINE-READABLE HALF OF THE SENTENCE ABOVE. A consumer that needs to know which
        # figure this artefact is a floor UNDER reads this key, never the prose -- see
        # `_decomposition_contrast` in `tools/generate_value_arms_data.py`, which refuses to parse
        # `what_this_is` for exactly that reason.
        "contrast": contrast_field,
        # THE WORLD ALL FOUR LEGS AGREED ON. Composed, not resolved at write time: this artefact
        # runs nothing, so stamping the world of the process that assembled it would name a world
        # none of its figures were measured in. The refusal above is what makes one value correct
        # here rather than a choice among four.
        "world_identity": dict((three_arm.get("world_identity") or {}),
                               agreed_across_legs=sorted(worlds)),
        #: THE AXIS THE FOUR REFUSALS ABOVE DO NOT EXAMINE. Recorded, never gating -- see
        #: `trees_the_legs_ran_on` for why hash equality is the wrong key for a refusal.
        "trees_the_legs_ran_on": trees_the_legs_ran_on(
            undecomposed, priced_only, priced_except, three_arm),
        "seeds": n_seeds,
        "contrast_gbp": contrast,
        "priced_decisions": priced,
        "renewals_offered": offered,
        "undecomposed_sd_gbp": math.sqrt(v_all),
        "priced_side_sd_gbp": math.sqrt(v_only),
        "rest_of_book_sd_gbp": math.sqrt(v_except),
        #: WHAT THAT ZERO WAS MEASURED OVER, beside the zero. `rest_of_book_sd_gbp` of 0.0 and a
        #: `priced_share_of_variance` of 1.0 read as a finding about where the noise comes from,
        #: and on a book whose priced roster covers every household that draws an elasticity they
        #: could not have come out any other way -- the complement is empty and the share is an
        #: identity. `noise_floor` refuses a leg that re-drew nobody, so a leg reaching here has a
        #: non-empty complement; how non-empty is the whole question, and it was published nowhere.
        #: On the 2026-09-03 book this reads 5 accounts over 15 calls, against 350 in the run.
        #: NO THRESHOLD AND NO VERDICT -- the counts are stated and the reader weighs them, because
        #: any bar for "too small" here would be a number picked because a number was needed.
        #: (`SEAT_FINDING_THE_FLOOR_DECOMPOSITIONS_REST_OF_BOOK_HALF_IS_EMPTY_ON_THIS_BOOK_SO_ITS_
        #: SHARE_IS_AN_IDENTITY_2026-09-10`.)
        "rest_of_book_measured_over": {
            "accounts_redrawn_per_seed": except_accounts,
            "elasticity_calls_redrawn_per_seed": except_calls,
            "elasticity_calls_in_the_run_per_seed": run_calls,
            "why_this_is_here": (
                "`rest_of_book_sd_gbp` is the `except` leg's own spread, and a spread of zero means "
                "two entirely different things depending on these counts: that the rest of the "
                "book's churn cascade genuinely does not move the contrast, or that there was "
                "almost no rest of the book to re-draw. The first is a result; the second is the "
                "shape of the instrument. Neither `priced_share_of_variance` nor "
                "`share_is_decisive` can tell them apart, so the sample size is published here "
                "and the reader does."),
        },
        #: WHETHER THE HALF THIS SPLIT IS OF CARRIED ANY VARIANCE AT ALL, at the top level and as a
        #: bare boolean, because the keys it invalidates are top-level too and a producer reading
        #: this file scans keys rather than prose. False is the ordinary case and says nothing more
        #: than that the leg moved.
        "rest_of_book_half_is_degenerate": rest_of_book_half_is_degenerate,
        #: WHETHER THE TWO HALVES RE-DREW ONE QUANTITY, beside the mode agreement they already had.
        #: `false` does NOT mean the legs are bad -- it means their SUM is not a variance, and the
        #: keys that run through the sum are withheld while the ones that do not survive. The three
        #: keys are published individually so a reader never has to infer which leg differed.
        "legs_share_one_call_stream": legs_share_one_call_stream,
        "redraw_key_per_leg": dict(sorted(leg_keys.items())),
        #: DECLARATION ORDER, DEDUPED -- not sorted. The two lists overlap, and a consumer diffing
        #: this field against either tuple has to see the same sequence it declares; sorting would
        #: make an unchanged list read as changed the first time both causes fire together.
        "keys_withdrawn": list(dict.fromkeys(
            list(KEYS_DERIVED_FROM_THE_REST_OF_BOOK_HALF
                 if rest_of_book_half_is_degenerate else [])
            + list([] if legs_share_one_call_stream
                   else KEYS_DERIVED_FROM_A_ONE_CALL_STREAM_PARTITION))),
        #: WHY THE SUM STOPPED BEING A VARIANCE, separate from the degenerate-half reason because
        #: the two withdraw overlapping-but-different lists and a reader has to know which applies.
        "why_the_partition_keys_are_withdrawn": (None if legs_share_one_call_stream else (
            "The legs re-drew DIFFERENT quantities ({legs}), so `v_only + v_except` adds a spread "
            "in one thing to a spread in another. Both legs are measurements; their sum is not. "
            "`priced_share_of_variance` would be a ratio of two figures whose ratio is not a "
            "quantity, and `reconciliation_ratio` would compare that non-sum against a third leg "
            "keyed to a fourth thing -- so every key running through the sum is withheld, and "
            "`remedy_price_table` with them, because it prices each candidate split of that sum. "
            "WHAT SURVIVES IS THE POINT: `rest_of_book_sd_gbp` and `irreducible_sd_gbp` are "
            "`sqrt(v_except)` and need only the `except` leg, and "
            "`larger_settled_book_would_resolve_it` is that spread against the contrast. Those "
            "three are the question 'does the rest of the book's churn cascade land in this net at "
            "all', and a mixed-key split answers it -- which is exactly why the `except` leg was "
            "re-keyed. What is NOT answered is how the two halves divide the whole."
        ).format(legs=", ".join(f"{n}={k}" for n, k in sorted(leg_keys.items())))),
        "why_those_keys_are_withdrawn": ((
            "The `except` leg -- the rest of the book's half -- returned the IDENTICAL `{contrast}` "
            "on all {seeds} seeds, so its variance is exactly zero and every key listed in "
            "`keys_withdrawn` is an algebraic identity rather than a measurement: "
            "`priced_share_of_variance` would be 1.0 because that is what x/(x+0) is, "
            "`irreducible_sd_gbp` 0.0 because that is the leg's own spread, and "
            "`larger_settled_book_would_resolve_it` true because any contrast exceeds zero. None of "
            "them could have come out any other way, for any seed, at any book size. Whether the "
            "zero is a finding about the world -- the rest of the book genuinely does not move this "
            "contrast -- or the shape of the instrument turns on how much rest of the book there "
            "was to re-draw, which is `rest_of_book_measured_over`: {accounts} account(s) over "
            "{calls} of the run's {run} elasticity calls. Nothing downstream can tell those apart, "
            "so these keys are withheld rather than published. A `None` naming its reason cannot be "
            "read as established and a 1.0 will be. `remedy_price_table` SURVIVES and is the honest "
            "remainder -- it prices every candidate share -- but which of its rows this book sits "
            "on is exactly what is withheld here, so no row of it is this book's answer."
        ).format(contrast=contrast_field, seeds=n_seeds,
                 accounts=", ".join(str(c) for c in except_accounts) or "an unrecorded number of",
                 calls=", ".join(str(c) for c in except_calls) or "an unrecorded number",
                 run=", ".join(str(c) for c in run_calls) or "unrecorded")
            if rest_of_book_half_is_degenerate else None),
        #: AND WHAT WOULD ACTUALLY FIX IT, because "more seeds" and "a bigger book" are both wrong
        #: here and both are what a reader reaches for. Stated as the MECHANISM rather than as a
        #: next step, so it stays true of any book this instrument is pointed at.
        "what_would_make_the_rest_of_book_half_measurable": ((
            "Not more seeds, and not a larger book on its own. This half is keyed to the ELASTICITY "
            "draw and re-draws only households the arm did NOT price, so it is measurable exactly "
            "when some household outside the priced roster draws an elasticity AND that draw moves "
            "`{}`. Growing the priced roster makes it LESS measurable, not more, because the roster "
            "swallows the complement it re-draws -- the instrument gets worse as the arm gets "
            "better. A floor over the rest of the book therefore has to be keyed to something the "
            "rest of the book HAS, its churn cascade, rather than to a draw it never reaches."
        ).format(contrast_field) if rest_of_book_half_is_degenerate else None),
        "priced_share_of_variance": priced_share,
        "reconciliation_ratio": reconciliation,
        "reconciliation_reading": (
            "The two legs' variances sum to {:.2f}x the undecomposed one. They partition the same "
            "call stream, so the honest expectation is 1.0; at {} seeds each variance carries "
            "{} degrees of freedom, and a ratio anywhere between roughly 0.3 and 3 is what that "
            "sample size alone produces. A ratio outside that is evidence the legs are not two "
            "halves of one thing.".format(reconciliation, n_seeds, n_seeds - 1)
            # AND IT IS NOT A CONTROL WHEN ONE HALF IS ZERO, which is the reading that would
            # otherwise be taken from a ratio of 1.00. `total` is then `v_only` exactly, so this
            # compares the priced leg against the undecomposed one and a 1.0 says only that the
            # priced leg reproduces the whole floor -- which is the same thing the empty half says,
            # not an independent check of it.
            + ("" if not rest_of_book_half_is_degenerate else
               " ON THIS SPLIT IT IS NOT A CONTROL. The `except` half carried no variance, so the "
               "sum being reconciled is the `only` leg alone and this ratio compares it with the "
               "undecomposed leg. A 1.00 here is not two halves adding up; it is one quantity "
               "against itself, and it would read the same however empty the other half was.")),
        #: THE SHARE ABOVE WHICH THE PAGE'S REMEDY IS TRUE, derived from the page's own rule and
        #: nothing else: the rest-of-book half alone must come in under the contrast.
        "share_at_which_a_bigger_book_could_resolve_it": (
            1.0 - (contrast * contrast) / total if total > 0 else None),
        #: AT THREE SEEDS THIS CAN ONLY CALL A LOPSIDED SPLIT. A share whose own interval straddles
        #: the threshold above is reported as undecided, and the consumer states no remedy at all.
        "share_is_decisive": (
            abs(priced_share - (1.0 - (contrast * contrast) / total)) > SHARE_DECISIVE_BAR
            if total > 0 else False),
        #: THE MARGIN AND THE BAR, NOT JUST THE BOOLEAN. `share_is_decisive` is a threshold crossing
        #: and a reader cannot tell a rout from a photo finish by looking at `true`. These two are
        #: published so the consumer can put the distance beside the price it states -- this split
        #: cleared by 0.005, which is a direction and not a resolution.
        "share_margin_over_threshold": (
            abs(priced_share - (1.0 - (contrast * contrast) / total)) if total > 0 else None),
        "share_decisive_bar": SHARE_DECISIVE_BAR,
        "irreducible_sd_gbp": irreducible_sd,
        "larger_settled_book_would_resolve_it": resolvable_at_any_book,
        #: THE THREE COUNTS ONE LEG PRODUCES, published together so no reader has to guess which
        #: one a 1/n argument ran through. They differ by an order of magnitude and only the first
        #: is a sample size.
        "independent_draws_this_book": priced_accounts,
        "priced_decisions_this_book": priced,
        "elasticity_calls_per_seed": sorted(
            c for c in {r.get("elasticity_redrawn") for r in (priced_only.get("seeds") or [])}
            if isinstance(c, int)),
        "what_each_count_counts": (
            "`independent_draws_this_book` is the number of households whose elasticity the priced "
            "leg re-rolled, and it is the ONLY sample size here: the draw is a pure function of "
            "(customer_id, seed), so it is what 1/n indexes. `priced_decisions_this_book` counts "
            "renewal decisions, and the decisions on one account share one draw. "
            "`elasticity_calls_per_seed` counts CALL SITES -- re-reads of the same draws -- and is "
            "a sample size for nothing at all. `times_this_book` is invariant across all three; "
            "the absolute counts are not."),
        #: THE SCALE-FREE ANSWER. The two counts below are this multiplier in decisions and in
        #: independent draws respectively, and they are published together because quoting either
        #: one alone against the funnel invites the comparison the units do not license.
        "times_this_book": growth,
        #: THE GATE RESTATED AT THE SITE, and it is not ceremony. `growth` divides by
        #: `contrast^2 - v_except`, a MEASURED denominator with no lower bound: the bar
        #: `resolvable_at_any_book` is exactly the statement that it is positive, and as the
        #: contrast closes on the irreducible floor the count has no upper bound. That bar is
        #: decided 230 lines above this dict, where a reader meeting the plan-grammar key cannot
        #: see it, and where an edit that computed the counts unconditionally would publish an
        #: infinity under a name promising a reader that buying that many settles the question.
        #: Written here the withholding travels with the key it withholds.
        #:
        #: NO `_at_the_point_estimate` SIBLING, and the absence is deliberate rather than an
        #: omission of the canonical form: below the bar the denominator is non-positive, so there
        #: is no point estimate to keep -- the arithmetic does not exist, as against existing and
        #: being unsafe to call a plan.
        "priced_decisions_needed": decisions_needed if resolvable_at_any_book else None,
        "independent_draws_needed": accounts_needed if resolvable_at_any_book else None,
        "priced_decisions_needed_unavailable_because": (
            None if resolvable_at_any_book else
            "this book's {} contrast ({:.4g}) does not clear the irreducible floor the rest-of-book "
            "half measures ({:.4g}), so the remedy's denominator is non-positive and no book size "
            "resolves it. A count here would be a plan that no number can keep."
            .format(contrast_field, contrast, irreducible_sd)),
        #: THE ASSUMPTION THAT LETS THE MULTIPLIER WEAR THE DECISION UNIT, named because this file
        #: publishes `priced_decisions_needed` beside a prose paragraph saying decisions are NOT
        #: the sample size, and has done so with `independent_draws_this_book` sitting at `null`.
        #: Read together those are a contradiction; they are not one, because `times_this_book` is
        #: scale-free and the decision count is that multiplier in a unit -- but the step from one
        #: to the other is an assumption and it was unstated, which is how a reader arrives at the
        #: contradiction. Stated in BOTH branches: an assumption printed only when it fails reads
        #: as an exception rather than as the thing the figure always rested on.
        "what_the_decision_unit_assumes": (
            "`priced_decisions_needed` is `times_this_book` wearing the DECISION unit. It is a "
            "sample-size statement only if decisions grow in proportion to independent draws -- "
            "the decisions on one account share one draw, and `what_each_count_counts` above says "
            "the draw is the only sample size here. On this book that proportionality {}."
            .format(
                "cannot be checked: the `only` leg's seeds disagreed about how many households "
                "they re-drew, so `independent_draws_this_book` is withheld and there is no ratio "
                "to hold fixed. The decision count is the multiplier in a unit and is not this "
                "book's sample size"
                if priced_accounts is None else
                "is this book's own ratio of {:,} decisions to {:,} independent draws, held fixed"
                .format(priced, priced_accounts))),
        #: THE PRICE AGAINST THE PUBLISHED BOUND rather than against the legs' own total. Equal to
        #: the pair above exactly when the reconciliation is 1.0, and further from it the further
        #: that ratio is from 1.0 -- which is the only honest way to carry a 0.66x into a price.
        "times_this_book_on_the_published_floor": growth_on_published,
        #: GATED AT THE SITE on its own bar, for the reason the pair above carries. This price is
        #: the one the consumer is told to quote, so it is the one where an unbounded count would
        #: reach a reader first.
        "priced_decisions_needed_on_the_published_floor": (
            decisions_needed_on_published if resolvable_on_the_published_floor else None),
        "priced_decisions_needed_on_the_published_floor_unavailable_because": (
            None if resolvable_on_the_published_floor else
            "the published +-figure's own irreducible part already covers this book's {} contrast, "
            "so the remedy's denominator on that basis is non-positive and no book size brings the "
            "PUBLISHED bound under the contrast -- whatever the legs' own total says."
            .format(contrast_field)),
        "which_floor_the_price_is_against": (
            "`times_this_book` prices the remedy against the two legs' summed variance; "
            "`times_this_book_on_the_published_floor` prices it against `undecomposed_sd_gbp`, "
            "which is the +- figure the page states. They differ by exactly the reconciliation "
            "ratio's distance from 1.0, so the second is the larger whenever the legs undershoot "
            "the whole -- and it is the one to quote, because the bound a reader is shown is the "
            "one the remedy has to bring under the contrast."),
        #: THE SAME ARITHMETIC ACROSS EVERY CANDIDATE SPLIT, so a reader can see how sharply the
        #: verdict turns on a share measured at three seeds -- and check the one row the legs
        #: landed on against the nine they did not.
        "remedy_price_table": remedy_price_table(
            total, contrast, priced, funnel.get("priced_share_of_renewals_offered"),
            priced_accounts=priced_accounts),
        "where_the_priced_decisions_come_from": where_the_priced_decisions_come_from(three_arm),
        "how_to_read_this": (
            "`larger_settled_book_would_resolve_it` is the page's remedy sentence, as arithmetic. "
            "False means the rest of the book's churn cascade alone is wider than the contrast, so "
            "NO book resolves this comparison and the remedy is not a smaller version of the same "
            "thing -- it is a different instrument. That is a finding about the instrument and it "
            "belongs on the surface (R12), not in a footnote."),
    }

    # THE WITHDRAWAL ITSELF, AFTER THE DICT AND NOT INSIDE IT. Every key above is computed the one
    # way and then removed, so the withdrawal cannot disagree with the arithmetic it withdraws and
    # `keys_withdrawn` cannot fall out of step with what was actually withheld -- the KeyError
    # below is the check, and it fires at write time on any key that is renamed above and not here.
    for list_name, keys in (
            ("KEYS_DERIVED_FROM_THE_REST_OF_BOOK_HALF", KEYS_DERIVED_FROM_THE_REST_OF_BOOK_HALF),
            ("KEYS_DERIVED_FROM_A_ONE_CALL_STREAM_PARTITION",
             KEYS_DERIVED_FROM_A_ONE_CALL_STREAM_PARTITION)):
        missing = [k for k in keys if k not in out]
        if missing:
            raise KeyError(
                "`{}` names {}, which this decomposition does not publish -- a renamed key would "
                "be withdrawn from nothing and go on being published under its new name"
                .format(list_name, ", ".join(repr(k) for k in missing)))
    if rest_of_book_half_is_degenerate:
        for key in KEYS_DERIVED_FROM_THE_REST_OF_BOOK_HALF:
            out[key] = None
    if not legs_share_one_call_stream:
        for key in KEYS_DERIVED_FROM_A_ONE_CALL_STREAM_PARTITION:
            out[key] = None
    return out


# ---------------------------------------------------------------------------
# THE BOOK AS THE VARIED QUANTITY -- `--book-seeds`, added 2026-09-30
# ---------------------------------------------------------------------------
#
# A NOISE FLOOR MOVES ONE DRAW ON ONE BOOK; A BOOK FAMILY MOVES THE BOOK. Each member is the whole
# three-arm pass over `live_population(base_seed=S)`, with the churn roll re-drawn at floor seed S
# too. Both are needed: `churn_roll_for_renewal` hashes (id, date) with no seed, founder ids are
# positional, and founders cluster on 2016-01-01/02. A different household under a shared id would
# therefore take the SAME renewal roll in every book, and the between-book spread would come out
# narrow in the flattering direction. The prereg is
# `docs/staging/records/SEAT_PREREG_THE_AB_THAT_VARIES_THE_BOOK_NOT_THE_SEED_2026-09-30.md`.
#
# ONE SUBPROCESS PER BOOK, because the book cannot be re-drawn inside a process that has imported
# this module. `simulation.run_phase4c_on_phase2b`, imported at the top of this file, calls
# `live_population()` at import, so by the time any function here runs, the book is fixed. The
# member process rebinds the seed BEFORE it imports anything that assembles a book.
#
# AND IT IS THE DIRECTOR'S TO RUN, NOT THE SEAT'S. A book seed other than the default puts the
# company through a different cast of households. That is `EP17_varied_population_draw`, which
# is R13 curriculum. The flag is built so that his yes costs one file and no code. It refuses
# until that file exists, and this module never writes the file.

# The check itself lives in `tools.book_seed_authorisation`, which assembles no book, so a caller
# that must decide BEFORE rebinding the seed (`tools.decision_probe --book-seed`) can ask it.
BOOK_SEED_ATOM = _book_auth.BOOK_SEED_ATOM
BOOK_SEED_AUTHORISATION = _book_auth.BOOK_SEED_AUTHORISATION

#: The member entrypoint, run with `python3 -c` so that the rebind in its first two lines happens
#: before `tools.run_value_cycle_ab` (and so `run_phase4c_on_phase2b`) is imported. argv:
#: seed, report_end ("" = full window), member artefact path.
BOOK_MEMBER_PREAMBLE = (
    "import sys\n"
    "import simulation.live_population as _lp\n"
    "_lp._DEFAULT_BASE_SEED = int(sys.argv[1])\n")
BOOK_MEMBER_BOOTSTRAP = BOOK_MEMBER_PREAMBLE + (
    "from tools.run_value_cycle_ab import book_member_main\n"
    "raise SystemExit(book_member_main(int(sys.argv[1]), sys.argv[2] or None, sys.argv[3]))\n")


def book_seed_authorisation_refusal(seeds: list[int], record: Path | None = None) -> str | None:
    """`tools.book_seed_authorisation`'s check, defaulting to THIS module's record path."""
    return _book_auth.book_seed_authorisation_refusal(
        seeds, BOOK_SEED_AUTHORISATION if record is None else record)


def book_seeds_refusal(seeds: list[int]) -> str | None:
    """A family that cannot be a family: fewer than two books, or one book counted twice."""
    if len(seeds) < 2:
        return ("a book family needs at least two seeds; got {}. One book is a run, and its "
                "between-book spread is undefined, not zero.".format(len(seeds)))
    dupes = sorted({s for s in seeds if seeds.count(s) > 1})
    if dupes:
        return ("book seed(s) {} appear more than once. A repeated book is the same draw counted "
                "twice, which narrows the between-book spread by construction.".format(dupes))
    return None


def book_member_refusal(requested: int, member: dict) -> str | None:
    """Why this member's pass does not measure the book it was asked for, or None."""
    recorded = member.get("run_base_seed")
    if recorded != requested:
        return ("book {}: the pass recorded run_base_seed() = {!r}, not the seed it was asked "
                "for. The rebind did not reach the book, so this member ran some other book "
                "(most likely the default) under this seed's label.".format(requested, recorded))
    if not member.get("draws_redrawn"):
        return ("book {}: the churn-roll patch re-drew 0 of {} roll(s). The rolls stayed keyed "
                "to (id, date) alone, so a shared founder id takes the same dice in every book."
                .format(requested, member.get("draw_calls")))
    return None


def book_member(seed: int, report_end: str | None = None, runner=None) -> dict:
    """ONE book: the three-arm pass with the churn roll re-drawn at floor seed == book seed.

    Must run in a process whose `_DEFAULT_BASE_SEED` was rebound before import
    (`BOOK_MEMBER_BOOTSTRAP`). The seed is read back from `_RUN_BASE_SEED`, NOT from
    `run_base_seed()`. After the rebind, `run_base_seed()` would fall back to the rebound default
    and read "correct" even if no book had been drawn at all.
    """
    import simulation.live_population as lp
    module_name, name, patch_factory = resolve_redraw_target("churn_roll")
    module = importlib.import_module(module_name)
    real = getattr(module, name)
    calls = {"n": 0, "redrawn": 0, "held": 0, "ids": set()}
    setattr(module, name, patch_factory(real, int(seed), lambda _account: True, calls))
    try:
        result = (runner or (lambda: run_value_cycle_ab(report_end=report_end,
                                                         level_arm=True)))()
    finally:
        setattr(module, name, real)
    lvs = result.get("level_vs_selection") or {}
    book = (result.get("book_identity") or {}).get("control_arm") or {}
    return {
        "book_seed": int(seed),
        "run_base_seed": lp._RUN_BASE_SEED,
        "churn_roll_floor_seed": int(seed),
        "draw_calls": calls["n"],
        "draws_redrawn": calls["redrawn"],
        "accounts_redrawn": len(calls["ids"]),
        "billing_accounts_settled_in_window": book.get("billing_accounts_settled_in_window"),
        "value_advantage_gbp": lvs.get("value_advantage_gbp"),
        "selection_gbp": lvs.get("selection_gbp"),
        "producing_commit": producing_commit(),
        # The member's own stamp is its commit. `book_seed` identifies the BOOK, which is a fact
        # about the world and not about the run, so `_RUN_IDENTITY_FIELDS` leaves it out for the
        # same reason it leaves out `book_identity`. The embedded `result` makes its own
        # declaration.
        "run_identity_fields": ["producing_commit.commit", "producing_commit.resolved_at"],
        "result": result,
    }


def book_member_main(seed: int, report_end: str | None, out: str) -> int:
    """The member subprocess's entrypoint: run one book and write it, even if it refuses."""
    member = book_member(seed, report_end=report_end)
    Path(out).write_text(json.dumps(member, indent=2), encoding="utf-8")
    return 0 if book_member_refusal(seed, member) is None else 2


def book_seeds(seeds: list[int], report_end: str | None, member_dir: Path,
               spawn=None, record: Path | None = None) -> dict:
    """Run one subprocess per book, strictly serially, and refuse a family that is not one.

    Every refusal that needs no pass is taken BEFORE the first book spends its 1.5 box-hours.
    `spawn(seed, report_end, member_path)` is injectable so the control can drive this loop
    without the simulation.
    """
    seeds = [int(s) for s in seeds]
    for refusal in (book_seeds_refusal(seeds), book_seed_authorisation_refusal(seeds, record)):
        if refusal:
            return {"available": False, "why_not": refusal, "members": []}

    def _spawn(seed, end, path):
        return subprocess.run(
            [sys.executable, "-c", BOOK_MEMBER_BOOTSTRAP, str(seed), end or "", str(path)],
            cwd=PROJECT_DIR, check=False).returncode

    member_dir.mkdir(parents=True, exist_ok=True)
    members = []
    for seed in seeds:
        path = member_dir / "book_{}.json".format(seed)
        code = (spawn or _spawn)(seed, report_end, path)
        if not path.exists():
            return {"available": False, "members": members,
                    "why_not": "book {}: the member exited {} and wrote no artefact at {}".format(
                        seed, code, path)}
        member = json.loads(path.read_text(encoding="utf-8"))
        refusal = book_member_refusal(seed, member)
        if refusal:
            return {"available": False, "why_not": refusal, "members": members}
        members.append({k: v for k, v in member.items() if k != "result"}
                       | {"artefact": str(path)})
    return {"available": True, "why_not": None, "atom": BOOK_SEED_ATOM,
            "report_end": report_end, "members": members}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--end-year", help="truncate the window, e.g. 2019 (faster iteration)")
    ap.add_argument(
        "--world", default=None,
        help=("the SPINE_1 world (sim/scenario/curriculum) a run past the record lives through, "
              "e.g. neso_central. Required for an --end-year past 2025; refused without one."))
    ap.add_argument("--out", type=Path, default=OUTPUT_PATH)
    ap.add_argument(
        "--level-arm", action="store_true",
        help=("also run `flat_at_level` at the value arm's own realised median, splitting the "
              "advantage into the LEVEL and the SELECTION. Costs a third full pass."))
    ap.add_argument(
        "--noise-floor-seeds",
        help=("NOISE FLOOR mode: comma-separated seeds, e.g. 11111,22222,33333. Re-runs the whole "
              "three-arm A/B once per seed with ONLY the per-household elasticity assignment "
              "re-drawn, and reports the spread in `selection_gbp` and `level_share_of_advantage` "
              "-- the error bar on the level-vs-selection split. Costs 3 full passes PER SEED."))
    ap.add_argument(
        "--redraw-mode", choices=REDRAW_MODES, default="all",
        help=("which half of the book the noise floor re-draws. `only` = just the households the "
              "arm priced; `except` = everybody else; `all` (default) = the undecomposed floor. "
              "The two halves partition one call stream, so their variances should sum to the "
              "`all` variance -- run all three and check, or the split is two unrelated runs."))
    ap.add_argument(
        "--redraw-key", choices=REDRAW_KEYS, default="elasticity",
        help=("WHICH per-household quantity the floor re-draws. `elasticity` (default) is every "
              "leg run before 2026-09-10; it is reached ONLY by households the arm priced, so "
              "`--redraw-mode except --redraw-key elasticity` re-draws nobody on this book and "
              "REFUSES. `churn_roll` re-draws the renewal dice every billing account takes, priced "
              "or not -- the quantity the rest of the book has. Two legs on two keys do not "
              "partition each other and `--decompose` withholds the share and the price for it."))
    ap.add_argument(
        "--book-seeds",
        help=("BOOK FAMILY mode: comma-separated book seeds. Each is a full three-arm pass over "
              "`live_population(base_seed=S)` in its own subprocess, with the churn roll re-drawn "
              "at floor seed S. Any seed other than the default REFUSES unless the director's "
              "ruling is recorded for EP17_varied_population_draw (see BOOK_SEED_AUTHORISATION). "
              "Costs ~1.5 box-hours PER BOOK, strictly serial."))
    ap.add_argument(
        "--partition-probe", action="store_true",
        help=("PROBE mode: ONE pass with pass-through recorders on both re-drawable draws, "
              "writing to `--out` which households take which and how the priced roster cuts "
              "them. Re-draws NOTHING. This is the cheap way to find out whether an `except` leg "
              "on a given key has anybody to re-draw -- `noise_floor` answers the same question "
              "only by refusing after a full pass, which cost 39 wasted minutes on 2026-09-10."))
    ap.add_argument(
        "--ignore-headroom", action="store_true",
        help=("start a run even when this machine cannot be shown to hold its measured "
              "peak. The refusal exists because an OOM-killed leg writes no artefact and reads "
              "like one still running; override only when the guest has actually grown."))
    ap.add_argument(
        "--fold", nargs="+", metavar="FLOOR", type=Path,
        help=("FOLD mode: pool two or more noise-floor runs into ONE family and write it to "
              "`--out`. Runs nothing. Refuses, naming the member, unless every run agrees on the "
              "world, the redraw mode, the clock and the patched symbol, and unless every seed "
              "the runs SHARE returns the same `selection_gbp` under both trees -- that shared "
              "seed is the only available measurement of whether the code between them moved this "
              "quantity, and it is evidence rather than a duplicate to drop."))
    ap.add_argument(
        "--decompose", nargs=4, metavar=("ALL_FLOOR", "ONLY_FLOOR", "EXCEPT_FLOOR", "THREE_ARM"),
        type=Path,
        help=("DECOMPOSE mode: read three floors already run (`all`, `only`, `except`) and the "
              "three-arm run they bound, and write the split of `--contrast`'s floor into the "
              "half a larger settled book buys down and the half it cannot. Runs nothing."))
    ap.add_argument(
        "--contrast", choices=DECOMPOSABLE_CONTRASTS, default="selection_gbp",
        help=("which of the three-arm run's own contrasts `--decompose` splits. Defaults to "
              "`selection_gbp` for continuity with every artefact on disk before this flag "
              "existed; the page's headline figure and bound are `value_advantage_gbp` "
              "(`generate_value_arms_data.PAGE_FIGURE_CONTRAST`), and a decomposition of a "
              "different contrast is caveated, never silently substituted, on the page it feeds."))
    ap.add_argument(
        "--redraw-accounts-from", type=Path, default=ARMS_ARTEFACT.parent / "value_cycle_ab.json",
        help=("the three-arm artefact whose `renewal_funnel.value_arm.accounts_the_arm_priced` "
              "names the priced roster the cut is made along. Read, never hand-written."))
    args = ap.parse_args(argv)
    report_end = f"{args.end_year}-12-31" if args.end_year else None

    # PAST THE RECORD, EVERY ARM LIVES THROUGH ONE NAMED WORLD (2026-10-03). The whole A/B runs
    # inside `forward_world`, so control, value and level arms -- and every seed -- read the same
    # forward prices and the same analogue-year weather. Re-entered once with the world active.
    from simulation.run_scenario import active_forward_world, forward_world
    if args.world and active_forward_world() is None:
        if not report_end:
            print("REFUSED: --world names a forward world, and a full-window run never leaves the "
                  "record. Give --end-year past 2025.")
            return 2
        with forward_world(args.world, report_end):
            return main(argv)

    if args.book_seeds:
        seeds = [int(s) for s in args.book_seeds.split(",") if s.strip()]
        out = args.out if args.out != OUTPUT_PATH else BOOK_FAMILY_OUTPUT_PATH
        # THE CHEAP REFUSALS FIRST: a family the director has not ruled on is refused whatever
        # the headroom, and saying "not enough memory" would hide the real reason.
        refusal = book_seeds_refusal(seeds) or book_seed_authorisation_refusal(seeds)
        if refusal is None and not args.ignore_headroom:
            refusal = floor_run_headroom_refusal()
        if refusal:
            print("book family REFUSED: {}".format(refusal))
            return 2
        family = book_seeds(seeds, report_end, out.parent / (out.stem + "_members"))
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(family, indent=2), encoding="utf-8")
        if not family["available"]:
            print("book family REFUSED: {}".format(family["why_not"]))
            return 2
        for m in family["members"]:
            print("  book {:<9} {} settled   selection {}   {} roll(s) re-drawn".format(
                m["book_seed"], m["billing_accounts_settled_in_window"],
                "{:+,.2f}".format(m["selection_gbp"]) if m["selection_gbp"] is not None
                else "n/a", m["draws_redrawn"]))
        print("  wrote {}".format(out))
        return 0

    if args.partition_probe:
        # THE SAME REFUSAL AS A FLOOR LEG, because this IS a floor leg's cost. A probe re-draws
        # nothing, which makes it cheap in SEEDS and not in memory: it is one full three-arm pass
        # and it peaks where the legs peak. Exempting it because it "only probes" is how three
        # passes end up sharing a guest sized for two, and an OOM-killed probe writes no artefact
        # and reads exactly like one still running -- the defect the guard was built for.
        refusal = floor_run_headroom_refusal()
        if refusal and not args.ignore_headroom:
            print("partition probe REFUSED -- {}".format(refusal))
            return 2
        probe = partition_probe(priced_accounts_from(args.redraw_accounts_from),
                                report_end=report_end)
        out = args.out if args.out != OUTPUT_PATH else FLOOR_PARTITION_PROBE_OUTPUT_PATH
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(probe, indent=2), encoding="utf-8")
        print("value cycle A/B -- PARTITION PROBE, {} window, {} account roster".format(
            report_end or "full", probe["roster_size"]))
        for key, counted in sorted(probe["keys"].items()):
            print("  {:<12} {:>6} call(s) from {:>4} account(s); {:>4} outside the roster"
                  "   except leg: {}".format(
                      key, counted["calls"], counted["accounts_that_drew"],
                      counted["accounts_that_drew_outside_the_roster"],
                      "WOULD REFUSE" if counted["except_leg_would_refuse"] else "has a complement"))
        print("  roll-but-never-draw   {} account(s)".format(
            probe["accounts_that_roll_but_never_draw"]))
        print("  selection_gbp   {}".format(
            "{:+,.2f}".format(probe["selection_gbp_this_pass"])
            if probe["selection_gbp_this_pass"] is not None else "n/a"))
        print("  wrote {}".format(out))
        return 0

    if args.fold:
        members = [json.loads(p.read_text(encoding="utf-8")) for p in args.fold]
        folded = fold_floors(members, sources=[str(p) for p in args.fold])
        out = args.out if args.out != OUTPUT_PATH else NOISE_FLOOR_OUTPUT_PATH
        if not folded["folded"]:
            # THE REFUSAL IS NOT WRITTEN OVER THE FAMILY. A fold that refuses must leave whatever
            # is on `--out` alone: unlike a floor RUN, whose absent artefact reads as still in
            # progress, a refused fold has a perfectly good family already at that path and
            # replacing it with a refusal would destroy seeds nothing can cheaply redraw.
            print("fold REFUSED -- these {} runs are not one family:".format(len(members)))
            for reason in folded["why_not"]:
                print("  - {}".format(reason))
            print("  {} was NOT written.".format(out))
            return 2
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(folded, indent=2), encoding="utf-8")
        sel = folded["selection_gbp_spread"]
        rep = folded["folded_from"]["reproduction"]
        dist = folded["distance_to_a_sign"]
        print("value cycle A/B -- FOLDED FLOOR: {} run(s) -> {} seeds".format(
            len(members), sel["n"]))
        for member in folded["folded_from"]["members"]:
            print("    {:<58} {} seed(s) at {}".format(
                member["source"][-58:], len(member["seeds"]),
                (member["producing_commit"] or "unstamped")[:9]))
        print("  reproduction    {}".format(
            "{} shared seed(s) {}, worst £{:,.4f} against a £{:,.4f} tolerance".format(
                len(rep["shared_seeds"]), sorted(rep["shared_seeds"]),
                rep["worst_disagreement_gbp"], rep["tolerance_gbp"])
            if rep["shared_seeds"] else "NOT CHECKED -- {}".format(rep["why_not_checked"])))
        print("  selection_gbp   mean {:+,.2f}  sd {}  sem {}".format(
            sel["mean"],
            "{:,.2f}".format(sel["stdev"]) if sel["stdev"] is not None else "n/a",
            "{:,.2f}".format(folded["selection_sem_gbp"])
            if folded["selection_sem_gbp"] is not None else "n/a"))
        if dist.get("available"):
            # THE SUMMARY CANNOT SAY "IT TAKES N" WHEN THE BLOCK WITHHELD N. It said exactly that
            # until 2026-09-22, reading the withheld count as "infinitely many" and so spelling
            # three different states -- a zero mean, a search that gave up, and a price with no
            # upper bound -- as one sentence a reader would act on.
            print("  distance        {:.3f} sems from zero; {}".format(
                dist["sems_from_zero"],
                "{} seed(s) needed at this mean and sd".format(
                    dist["seeds_needed_to_state_a_sign"])
                if dist["seeds_needed_to_state_a_sign"] is not None else
                "NO COUNT -- the mean is inside its own bar, so the price has no upper bound"
                " (the arithmetic at the point estimate is {})".format(
                    dist["seeds_at_the_point_estimate"]
                    if dist["seeds_at_the_point_estimate"] is not None else
                    "beyond the search ceiling")))
        print("  SIGN STATEABLE?  {}".format(
            {True: "YES -- {}".format(dist.get("sign_if_it_were_stateable")),
             False: "NO -- the mean is inside its own standard error",
             None: "unknown"}[folded["selection_distinguishable_from_zero"]]))
        print("  wrote {}".format(out))
        return 0

    if args.decompose:
        legs = [json.loads(p.read_text(encoding="utf-8")) for p in args.decompose]
        split = decompose_floor(*legs, contrast_field=args.contrast)
        out = args.out if args.out != OUTPUT_PATH else DECOMPOSITION_OUTPUT_PATH
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(split, indent=2), encoding="utf-8")
        if not split["available"]:
            print("floor decomposition UNAVAILABLE: {}".format(split["why_not"]))
            print("  wrote {}".format(out))
            return 1
        print("value cycle A/B -- `{}` FLOOR DECOMPOSITION over {} seeds".format(
            split["contrast"], split["seeds"]))
        print("  contrast                    {:+,.2f} GBP over {} priced decisions".format(
            split["contrast_gbp"], split["priced_decisions"]))
        print("  undecomposed floor (sd)     {:,.2f} GBP".format(split["undecomposed_sd_gbp"]))
        print("  priced households' half     {:,.2f} GBP".format(split["priced_side_sd_gbp"]))
        print("  rest of the book's half     {:,.2f} GBP".format(split["rest_of_book_sd_gbp"]))
        print("  RECONCILIATION              {:.2f}x (the two halves against the whole; 1.0 is "
              "the honest expectation)".format(split["reconciliation_ratio"]))
        # THE OPERATOR SEES THE WITHDRAWAL, NOT A CRASH AND NOT A ZERO. Every line below reads a
        # key `KEYS_DERIVED_FROM_THE_REST_OF_BOOK_HALF` withholds, and printing them from an empty
        # half is the same defect this run was changed to stop -- one screen closer to the reader.
        if split["rest_of_book_half_is_degenerate"]:
            print("  THE REST OF THE BOOK'S HALF CARRIED NO VARIANCE, so the split, its verdict "
                  "and its price are WITHHELD:")
            print("    withheld: {}".format(", ".join(split["keys_withdrawn"])))
            print("    {}".format(split["why_those_keys_are_withdrawn"]))
            print("    {}".format(split["what_would_make_the_rest_of_book_half_measurable"]))
            print("  wrote {}".format(out))
            return 0
        print("  priced share of variance    {:.1%}  (decisive at this n? {})".format(
            split["priced_share_of_variance"], "yes" if split["share_is_decisive"] else "NO"))
        print("  a bigger book resolves it above a priced share of {:.1%}".format(
            split["share_at_which_a_bigger_book_could_resolve_it"]))
        print("  irreducible floor           {:,.2f} GBP -- what no book gets under".format(
            split["irreducible_sd_gbp"]))
        print("  WOULD A LARGER SETTLED BOOK RESOLVE IT?  {}".format(
            "yes -- at {:,} priced decisions ({:.1f}x this book's {})".format(
                split["priced_decisions_needed"],
                split["priced_decisions_needed"] / split["priced_decisions"],
                split["priced_decisions"])
            if split["larger_settled_book_would_resolve_it"] else
            "NO -- the rest of the book's cascade alone is wider than the contrast"))
        print("  wrote {}".format(out))
        return 0

    if args.noise_floor_seeds:
        seeds = [int(s) for s in args.noise_floor_seeds.split(",") if s.strip()]
        # RESOLVED BEFORE THE REFUSAL, because the refusal writes to the same path the run would
        # have, and filling that absence is the whole point of writing it.
        out = args.out if args.out != OUTPUT_PATH else NOISE_FLOOR_OUTPUT_PATH
        refusal = floor_run_headroom_refusal()
        if refusal and not args.ignore_headroom:
            print("noise floor REFUSED: {}".format(refusal))
            if floor_refusal_would_clobber(out):
                print("  {} already holds a floor run and was NOT overwritten -- the refusal is "
                      "on this stream only, and that artefact is from an earlier run".format(out))
            else:
                out.parent.mkdir(parents=True, exist_ok=True)
                out.write_text(json.dumps(floor_refusal_artefact(refusal), indent=2),
                               encoding="utf-8")
                print("  wrote the REFUSAL to {} -- an absent artefact reads as a run still in "
                      "progress, so the refusal stands where the floor would have been".format(
                          out))
            return 2
        accounts = (None if args.redraw_mode == "all"
                    else priced_accounts_from(args.redraw_accounts_from))
        floor = noise_floor(seeds, report_end=report_end,
                            redraw_accounts=accounts, redraw_mode=args.redraw_mode,
                            redraw_key=args.redraw_key)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(floor, indent=2), encoding="utf-8")
        sel = floor["selection_gbp_spread"]
        shr = floor["level_share_spread"]
        print("value cycle A/B -- NOISE FLOOR over {} seed(s), {} window".format(
            sel["n"], report_end or "full"))
        print("  patched         {}".format(floor["symbol_patched"]))
        print("  redraw mode     {}  ({} account(s) in the roster)".format(
            floor["redraw_scope"]["mode"], floor["redraw_scope"]["accounts_in_roster"]))
        print("  redraw key      {}".format(floor["redraw_key"]))
        for row in floor["seeds"]:
            # THE KEY-NEUTRAL COUNTS, because `elasticity_draws` is `None` on a churn-roll leg and
            # a format string is the last place a `None` should be discovered.
            print("    seed {:<8} selection {:+,.2f} GBP   level share {}   "
                  "({} draws: {} re-drawn / {} held over {} account(s))".format(
                      row["seed"], row["selection_gbp"],
                      "{:.1%}".format(row["level_share_of_advantage"])
                      if row["level_share_of_advantage"] is not None else "undefined",
                      row["draw_calls"], row["draws_redrawn"],
                      row["draws_held_fixed"], row["accounts_redrawn"]))
        print("  selection_gbp   mean {:+,.2f}  sd {}  range {:,.2f} ({:+,.2f} .. {:+,.2f})".format(
            sel["mean"], "{:,.2f}".format(sel["stdev"]) if sel["stdev"] is not None else "n/a",
            sel["range"], sel["min"], sel["max"]))
        if shr["mean"] is not None:
            print("  level share     mean {:.1%}  range {:.1%} .. {:.1%}".format(
                shr["mean"], shr["min"], shr["max"]))
        print("  DISTINGUISHABLE FROM ZERO?  {}".format(
            {True: "yes", False: "NO -- the selection leg is inside its own noise",
             None: "unknown"}[floor["selection_distinguishable_from_zero"]]))
        print("  wrote {}".format(out))
        return 0

    # THE ORDINARY A/B WAS THE ONE BRANCH WITH NO REFUSAL, and it is the shape started by hand
    # with `setsid` around `launch_long_job`'s door (2026-10-07 11:52Z, 1.6 GB of 24 GB free). Its
    # arms run in this one process, so a single run's settlement-budget peak under-prices it;
    # `FLOOR_RUN_PEAK_MB` is a completed six-pass `--level-arm` leg, which contains these passes.
    if not args.ignore_headroom:
        refusal = floor_run_headroom_refusal(own_peak_mb=FLOOR_RUN_PEAK_MB)
        if refusal:
            print("value cycle A/B REFUSED: {}".format(refusal))
            return 2
    result = run_value_cycle_ab(report_end=report_end, level_arm=args.level_arm)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2), encoding="utf-8")
    # The households' side of the same run, through their hidden need weights (canon M3): written
    # beside the artefact as a diagnostic, never into it, so no figure this file publishes moves.
    from tools.need_weights_value_verdict import verdict_for
    weights_out = args.out.with_name(args.out.stem + "__need_weights_value_arm.json")
    weights_out.write_text(json.dumps(verdict_for(result, "value_arm"), indent=1, default=str),
                           encoding="utf-8")

    d = result["realised_delta"]
    shape = result["decision_shape"]
    book = result["book_identity"]["control_arm"]
    bridge = result["gross_to_net_bridge"]
    print("value cycle A/B -- REALISED, {} window".format(report_end or "full"))
    print("  book            {} accounts, {} dual fuel ({:.1%})".format(
        book["billing_accounts_settled_in_window"], book["dual_fuel"],
        book["dual_fuel_share_of_accounts"] or 0.0))
    print("  net margin      {:+,.0f} GBP".format(d["net_margin_gbp"]))
    print("  enterprise val  {:+,.0f} GBP".format(d["enterprise_value_gbp"]))
    print("  accounts at end {:+d}   churned {:+d}".format(
        d["accounts_at_end"], d["churned_accounts"]))
    print("  gross-to-net    {} (largest term {:+,.0f} GBP), closes={}".format(
        bridge["largest_contribution"],
        bridge["net_delta_contribution_gbp"].get(bridge["largest_contribution"], 0.0),
        bridge["reconstruction_closes"]))
    print("  arm priced {} renewal(s), {} distinct margins, {} endpoint-bound".format(
        shape.get("priced", 0), shape.get("distinct_margins", 0),
        shape.get("endpoint_bound", 0)))
    # THE HEADLINE ON THE TERMINAL TOO, not only in the file. A caller who reads the printed
    # net-margin delta and stops is exactly the reader this section was written for.
    bound = result["bound_attribution"]
    print("  WHO CHOSE   {}".format(
        bound["headline"] if bound.get("available") else bound.get("why_not")))
    lvs = result["level_vs_selection"]
    if lvs.get("available"):
        share = lvs["level_share_of_advantage"]
        print("  LEVEL vs SELECTION  level @{:,.2f} GBP/MWh -> {:+,.2f}; "
              "value -> {:+,.2f}; selection {:+,.2f} GBP; level share {}".format(
                  lvs["level_gbp_per_mwh"], lvs["level_advantage_gbp"],
                  lvs["value_advantage_gbp"], lvs["selection_gbp"],
                  "{:.1%}".format(share) if share is not None else "undefined"))
    print("  wrote {}".format(args.out))
    # THE CONTROL IS LOUD AND IT DECIDES THE EXIT CODE. The file is written first on purpose: a
    # three-arm run costs three full passes, and throwing the evidence away over a label would
    # make the honest response to this control "stop running it".
    audit = result["clock_audit"]
    if not audit["passes"]:
        print("  CLOCK AUDIT  FAILED -- this artefact publishes net margins it cannot reconcile:")
        for failure in audit["failures"]:
            print("    - {}".format(failure))
        return 1
    print("  clock audit     PASS ({} figures, {} arms, clocks {})".format(
        audit["figures_checked"], len(audit["arms_checked"]),
        ", ".join(audit["clocks_in_use"])))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

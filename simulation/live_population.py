"""LIVE POPULATION SEAM — the single accessor a run uses to obtain its book.

Knowledge: docs/market_research/POPULATION_COVERAGE_SOURCE_LANDSCAPE.md

This is the reversible half of the generator draw-wiring (PLANNER-MINTED
`generator_draw_wiring`, PRODUCT-FIRST item 2, section D). It exists so that
the eventual director-authorised activation is a one-flag flip against a
tested seam, not a fresh build.

Default behaviour is BYTE-IDENTICAL to today: return the static hand-authored
`CUSTOMERS` literal from `saas/customers.py`. When the default-OFF activation
flag `SE_DRAW_POPULATION=1` is set, the seam ADDITIVELY appends the synthetic
segment-coupled acquisition cohort drawn by `simulation.population_draw`
(rendered saas-shaped via `SyntheticCustomer.to_customer_dict()`), filling the
FRAME-found "book stops acquiring after 2020" gap with SYN-* 2021-2025
acquisitions. Additive-not-replacive: every existing `customer_id` survives.

WALL / R13 ACTIVATION — AUTHORISED 2026-08-13 (director console):
  Flipping this flag on changes WHICH WORLD the company faces every run — a
  CURRICULUM act reserved to the director (W2_2's own ruling; the 2026-07-24
  waiver preserved "curriculum values remain director-reserved"). It was held
  from 2026-07-24 until the director's console word on 2026-08-13: *"activate
  the population draw (SE_DRAW_POPULATION) and wire the entrypoints. The book
  stays earned, never granted."* The mechanism still ships DEFAULT-OFF and the
  flag is still the only switch; what changed is that the switch is now
  authorised to be thrown, and the published run throws it (see
  `docs/design/curriculum/POPULATION_DRAW_ACTIVATION.md`).

EARNED, NEVER GRANTED (the director's own term, and the binding constraint):
  Activation appends the λ=1.0 "Profile B trickle" the director signed in W2_2 —
  a Poisson(1.0)/yr draw over 2021-2025, which at the fixed base seed realises
  as TWO customers (SYN-2021-001, SYN-2025-001). It does NOT append the N=200
  COVERAGE POOL; that is a separate concept for coverage reporting and it is not
  a book. A run that hands the company 200 customers it never won would be a
  grant, and this seam must never become one.

EPISTEMIC WALL (never crosses `company/interfaces/sim_interface.py`):
  The drawn `SyntheticCustomer`'s HIDDEN GROUND-TRUTH `cohort` is NEVER exposed
  here — `to_customer_dict()` omits it by construction, so the book this seam
  returns carries only saas-shaped OBSERVABLES, exactly like the static literal.
  The company discovers segment structure through the wall
  (`company/analytics/cohort_discovery.py`), never reads the drawn cohort.
  `draw_population` is imported LOCALLY (inside the activated branch) so a
  caller that never activates never pulls the SIM-truth generator onto its
  import graph.

KNOWN ACTIVATION-TIME FOLLOW-ON (honest, not silent): SYN-* dicts and the
static `CUSTOMERS` dicts do not share an identical key set (SYN carries
`payment_method`/`consumption_band`/`data_regime`/`acquisition_type`; the
static literal carries `home_type`/`bedrooms`/`epc_rating`/`contract_type`).
Downstream entrypoints must be hardened to tolerate the SYN shape BEFORE the
flag is flipped on — that hardening is part of the held activation, not this
seam. The seam's contract is only "produce the additive book"; it does not
claim the whole pipeline is SYN-ready.
"""

import json
import os
from pathlib import Path
from typing import List, Optional

from company.interfaces.supply_book import (
    get_customer,
    register_drawn_points,
    registered_supply_points,
)
from simulation.segment_vocabulary import (
    CANONICAL_SEGMENTS,
    UnknownSegmentError,
    normalise_segment,
)

# The supply book, bound once at import: the seam hands back the LIVE roster
# objects (see company/interfaces/supply_book.py, IDENTITY), so a runtime append
# to the acquired book is visible here exactly as it was before KNIFE pass 2.
CUSTOMERS = registered_supply_points()

#: The hand-authored roster as it stood at import, frozen. `CUSTOMERS` above is a LIVE view of
#: the supply book by design (KNIFE pass 2 IDENTITY: a runtime append to the acquired book
#: must be visible through it), which makes it the wrong thing to compute an OPENING position
#: from -- it grows as the run registers wins. This is the same records, snapshotted once.
_STATIC_ROSTER = tuple(CUSTOMERS)

# Director-authorised activation (R13 curriculum). The env var is the OVERRIDE;
# the committed curriculum file is the durable state of record.
_ACTIVATION_ENV = "SE_DRAW_POPULATION"
_ACTIVATION_CURRICULUM = (
    Path(__file__).resolve().parent.parent
    / "docs" / "design" / "curriculum" / "population_draw_activation.json"
)

# Fixed base seed so the drawn cohort is deterministic + replayable (C-S2).
# This is a MECHANISM default (determinism), NOT a curriculum knob — the
# curriculum decision is on/off (director-reserved); the seed only fixes which
# deterministic draw the "on" state yields.
_DEFAULT_BASE_SEED = 20260724

# EP17's switch: the run's EXPLICIT population seed. An environment value rather than a CLI flag
# because `run_phase2b` draws its book at IMPORT, before any `main()` argument exists to read.
_POPULATION_SEED_ENV = "SE_POPULATION_SEED"


def population_seed_argument() -> Optional[int]:
    """The book seed the caller asked for, or None for the default book.

    Unset or empty -> None, so `live_population()` draws exactly the book it drew before the
    switch existed. A value that is not an integer RAISES rather than falling back: a typo that
    silently ran the default book would publish under a seed nobody chose. A non-default seed is
    asked of `tools.book_seed_authorisation` -- EP17 is the director's curriculum, and his record
    must list the seed -- and a refusal raises with its reason.
    """
    raw = os.environ.get(_POPULATION_SEED_ENV, "").strip()
    if not raw:
        return None
    try:
        seed = int(raw)
    except ValueError:
        raise ValueError(f"{_POPULATION_SEED_ENV}={raw!r} is not an integer book seed") from None
    from tools.book_seed_authorisation import book_seed_authorisation_refusal
    refusal = book_seed_authorisation_refusal([seed])
    if refusal:
        raise RuntimeError(f"{_POPULATION_SEED_ENV}={seed} refused: {refusal}")
    return seed


def _curriculum_activated() -> bool:
    """Read the committed activation curriculum. FAIL-CLOSED to OFF.

    The activation state is a versioned artefact in the repo, not an export on one
    machine: behaviour-determining state must be reconstructible from the repo
    alone (OPERATIONAL_LAYER_DESIGN, IaC core). Read LIVE on every call, the same
    idiom `population_draw` uses for the segmentation curriculum, so a director
    change is one versioned edit and never a code change.

    Missing, unreadable, or malformed file -> False. Fail-closed is the correct
    direction HERE and only here: OFF is the byte-identical default, so a broken
    curriculum file degrades to today's world rather than silently activating a
    different one. (Note this is the opposite of the model-tier classifier, which
    fails closed toward the EXPENSIVE option -- in both cases "closed" means
    toward the outcome whose failure mode is cheapest, not toward a fixed value.)
    """
    try:
        with open(_ACTIVATION_CURRICULUM, encoding="utf-8") as fh:
            doc = json.load(fh)
        return doc["activated"]["value"] is True
    except (OSError, ValueError, KeyError, TypeError):
        return False


def draw_population_enabled() -> bool:
    """True iff the population draw is activated.

    Precedence: an EXPLICIT `SE_DRAW_POPULATION` env value wins ("1" on, "0" off)
    so a test can pin either state without editing a committed curriculum file;
    otherwise the committed curriculum decides. Unset env + curriculum activated
    == ON, which is what makes the published run see the drawn book without any
    out-of-tree state.
    """
    env = os.environ.get(_ACTIVATION_ENV, "")
    if env == "1":
        return True
    if env == "0":
        return False
    return _curriculum_activated()


def live_population(base_seed: Optional[int] = None) -> List[dict]:
    """Return the run's customer book as a list of saas-shaped dicts.

    DEFAULT (flag off): the static ``CUSTOMERS`` literal, unchanged — a fresh
    list byte-identical in content to importing ``CUSTOMERS`` directly.

    ACTIVATED (``SE_DRAW_POPULATION=1``, director-reserved): ``CUSTOMERS``
    followed by the additive synthetic acquisition cohort (saas-shaped,
    ground-truth ``cohort`` excluded). Additive-not-replacive.

    THE TWO FLAGS ARE INDEPENDENT, and until 2026-08-25 they were not (PB3 exit
    (b2)). The drawn trickle is an ARRIVAL: a home the curriculum hands this
    supplier, which it could not have failed to get. The campaign is a CONTEST:
    prospects quoted at the company's own expense, most of which it loses. They
    are different objects and they answer to different flags —
    ``SE_DRAW_POPULATION`` and ``SE_GROW_BOOK`` — but the campaign used to sit
    INSIDE the trickle's branch, so emptying the arrival stream emptied growth
    with it. Measured at HEAD before this change: draw off, mandate on, ten years
    of campaign, book 18 -> 18, nought won, and the mandate reported itself
    ACTIVE the whole time. That is exit (b2) red — "with the arrival stream
    EMPTIED, the book must still be able to grow" — and it was red for a
    structural reason rather than a commercial one, which is the worst kind:
    every published growth figure was contingent on a flag that has nothing to do
    with whether this company can win a customer.
    """
    # SEGMENT SUSPENSION (2026-08-24, director: "stop the company serving business accounts
    # for now"). Applied HERE, at the one place a run's book is assembled, rather than as a
    # branch inside each consumer -- there are dozens of consumers and a filter per consumer
    # is a filter that is missing from one of them. Applied FIRST, before the drawn trickle
    # and before the campaign, so nothing downstream ever sees a suspended account and the
    # opening capital those two are sized from is the served book's, not the whole roster's.
    served = served_segments()
    seed = _DEFAULT_BASE_SEED if base_seed is None else base_seed
    global _RUN_BASE_SEED
    _RUN_BASE_SEED = seed
    # THE OPENING BOOK IS `founder_book`, NOT `CUSTOMERS`, and getting this wrong published a
    # book the campaign had already been charged for (2026-08-28). `_pre_growth_book` -- what
    # the campaign plans against -- has read `founder_book(seed)` since the director's curriculum
    # act, so the campaign committed 800 of its 1,200 customer-years to 80 founders and refused
    # 335 of its own funnel wins to pay for them. This line rebuilt the book from the 13-account
    # `CUSTOMERS` literal instead, so 67 of those founders reached no served book at all: the run
    # published 100 accounts, paid the settlement cost of 82, and the curriculum act that was
    # bought to make the book DEEPER made it four times SHALLOWER (398 -> 100) while adding six
    # accounts at 5+ renewals. The founders were charged for and never delivered.
    #
    # Founders are NOT gated on `draw_population_enabled()`, matching `_pre_growth_book`: the
    # opening book is its own curriculum artefact (`docs/design/FOUNDER_BOOK.yaml`) and answers
    # to its own number. At `founder_accounts: 13` this returns the served roster and nothing
    # else, so the pre-decision run stays byte-identical and reachable by the file.
    static = founder_book(seed)
    # The DRAWN founders only, for the same reason the trickle is registered below: they are
    # synthetic points and `run_phase2b` resolves an account by id through `registered_point()`.
    # The hand-authored roster is not a drawn point and is not registered here.
    #
    # REGISTERED UNFILTERED (2026-08-30). These are the WORLD's points. A suspended segment is
    # an account this company does not serve, not an account that does not exist, so it stays
    # resolvable by id -- the director's ruling in one line. The company's book is filtered
    # once, at the end of this function.
    _roster_ids = {c["customer_id"] for c in _STATIC_ROSTER}
    register_drawn_points([c for c in static if c["customer_id"] not in _roster_ids])
    book = static

    if draw_population_enabled():
        drawn = [rec for sc in _drawn_trickle(seed) for rec in _trickle_records(sc)]
        # ACTIVATION (2026-08-13): register the drawn points on the supply book before
        # handing them back. Iterating a book you cannot then RESOLVE BY ID is what
        # broke the home-move path -- `run_phase2b` looks a winning account back up
        # with `registered_point()`, got `None` for a drawn customer, and passed that
        # `None` into `register_acquired_point()`. Registering closes that gap at the
        # single point where the drawn cohort enters the system, so every entrypoint
        # gets it, not just the ones that remembered to.
        #
        # Idempotent by `customer_id`: entrypoints bind the book at import time in
        # whatever order Python resolves them, so this runs more than once per process
        # and must not double the book.
        register_drawn_points(drawn)
        book = static + drawn

    # OUTSIDE the branch above, which is the whole of the (b2) change. `_campaign`
    # short-circuits to an empty outcome when `growth_mandate_active()` is false and
    # touches neither memo nor record on that path, so with both flags off this call
    # is a dict literal and the returned book is byte-identical to the pre-change
    # `return static`. `_pre_growth_book` was already flag-aware in both directions --
    # it has returned the static roster alone under a disabled draw since it was
    # written -- so the campaign already knew how to plan against a book with no
    # arrivals in it. Nothing was missing but the reachability.
    # THE SUSPENSION HAS TO REACH THE CAMPAIGN TOO, and it did not (2026-08-26). The comment
    # at the top of this function says the filter is applied "FIRST, before the drawn trickle
    # and before the campaign", and that was true of two of the three: `static` is filtered and
    # `drawn` is filtered, and the campaign's winners went into the book unfiltered.
    #
    # Nothing in the published record was wrong because of it -- the funnel has only ever won
    # residential prospects, so the filter would have removed nothing -- which is exactly why
    # it survived: a guard whose subject never arrives looks identical to a guard that works.
    # The director's 2026-08-26 wording is the reason it is closed rather than noted: the
    # company "starts with none of them AND DOESN'T TRY TO WIN ANY", and a book that can grow
    # into a suspended segment does not satisfy the second half however quiet it has been.
    #
    # Filtered at the WIN and not at the quote, deliberately: `campaign_quotes_paid_for` is the
    # record of what the company SPENT pursuing, and a supplier that quoted a prospect it will
    # not serve has still spent the money. Hiding that would make the acquisition cost per win
    # flatter itself. So the spend stays visible and the account never joins the book.
    won = _won_customer_dicts(_campaign(_pre_growth_book(seed), seed))
    if won:
        register_drawn_points(won)
        book = book + won

    # THE COMPANY'S BOOK, AND THE ONE PLACE THE SEGMENT CHOICE APPLIES (2026-08-30).
    #
    # Everything above is the WORLD: founders, the drawn trickle and the campaign's winners, all
    # a function of `seed` alone and all registered as resolvable points. This line is the
    # company's acquisition decision — which of those accounts it actually serves.
    #
    # Director's ruling, 2026-08-30, on his own 2026-08-24 suspension: *"the SIM keeps creating
    # those accounts and only the company's book changes. A dial that alters which households
    # exist is the opposite of that, and it invalidates every comparison across it. The segment
    # choice belongs at the company's acquisition decision, not in the world's draw."*
    #
    # Filtered at the WIN and not at the quote, deliberately and unchanged by this repair:
    # `campaign_quotes_paid_for` is the record of what the company SPENT pursuing, and a
    # supplier that quoted a prospect it will not serve has still spent the money. Hiding that
    # would make the acquisition cost per win flatter itself.
    return [c for c in book if _serves(c, served)]


# ---------------------------------------------------------------------------
# PB2 — THE WORLD'S STOCK, AND THE BOOK AS A SUBSET OF IT
# ---------------------------------------------------------------------------
# THE INVERSION (`PB2_UNWON_REMAINDER_FRAME.md` §1). Before this, both halves of the
# drawn book MINTED a dwelling per account: `_draw_dwelling` is keyed on the customer
# id, so a "premise" was the account's own name in another grammar. There was no set
# the book came out of, so there was no remainder, so "won, never assigned" had
# nothing that could falsify it — the world contained exactly the homes the company
# had already acquired and not one more.
#
# Now the SIM draws the STOCK — the homes addressable in each year — and both halves
# claim out of it. The campaign quotes into it and loses most of what it quotes; the
# Profile-B trickle takes its slot from a reserved tail. What neither ever claimed is
# the UNWON REMAINDER, and it is the object every one of PB2's remaining exits needs.
#
# WHERE THE REMAINDER MUST NOT GO. It is world truth with no company-side name: a
# supplier holds no register of the households it never approached (FRAME §2, bottom
# row). Nothing below crosses `company/interfaces/sim_interface.py`, and the runtime
# wall guard in `tests/simulation/test_live_population_seam.py` is what proves it.

#: Reserved tail of each year's stock. The campaign claims slots `[0, PROSPECTS_PER_YEAR)`
#: and the Profile-B trickle claims from `[PROSPECTS_PER_YEAR, +RESERVE)`, so the two
#: streams can never claim the same home however either is re-sized. 40 against a
#: Poisson(1.0) year is not a guess dressed as a margin — exhaustion RAISES rather than
#: truncating, so the cost of it being too small is a loud stop, and the cost of it being
#: generous is 40 premise draws a year at the 0.04 ms each measured below.
TRICKLE_STOCK_RESERVE = 40

#: The base seed the CURRENT process's book was actually drawn at, recorded by
#: `live_population()` as it resolves. Read it through `run_base_seed()`, never directly.
_RUN_BASE_SEED: Optional[int] = None


def run_base_seed() -> int:
    """The base seed THIS run's book was drawn at — the public answer to "which world is this?".

    WHY THIS EXISTS RATHER THAN A SECOND IMPORT OF `_DEFAULT_BASE_SEED` (2026-08-27, S1).
    A per-household trait (`price_sensitivity`, region, cohort) is only that household's trait
    if every consumer resolves it from the SAME seed the book was drawn at. A consumer that
    reaches for the module DEFAULT instead is correct only for as long as nothing passes
    `base_seed=`, and it fails silently the day something does: the customer would carry one
    sensitivity in its cohort and a different one in its behaviour, which is precisely the
    disagreement `population_draw.draw_region_for_customer` was created to prevent. This is
    the threaded value, not a re-derivation of the default, so that failure mode is closed by
    construction rather than by a grep of the current call sites.

    FALLS BACK TO THE DEFAULT, and that is the FAIL-OPEN-shaped branch here, so it is named:
    when no book has been drawn in this process there is no run to disagree with, and the
    default is the only seed any consumer could have meant. `live_population()` is called at
    module import by every live entrypoint (`run_phase2a`, `run_phase2b`,
    `run_phase4c_on_phase2b`, `tools/run_phase*`), so a live decision point always reads a
    recorded seed; the fallback is reached only by a unit test that never assembled a book.
    Proven both ways in `tests/simulation/test_price_sensitivity_reaches_the_price_response.py`.
    """
    return _DEFAULT_BASE_SEED if _RUN_BASE_SEED is None else _RUN_BASE_SEED


def is_on_the_live_book(supply_point_id: str) -> bool:
    """Has this run's book registered `supply_point_id`? The roster a ground-truth draw needs.

    WHY THIS IS HERE AND NOT IN `population_draw`, which is the module that needs it.
    `tests/simulation/test_population_draw.py::test_module_does_not_import_company_or_saas` is a
    WALL control: `population_draw` may not name `company` or `saas` at all. The registration book
    lives behind the seam, so the lookup has to happen in a module that is already allowed to reach
    it -- this one, which binds `registered_supply_points()` at import for the same reason. The
    dependency then runs draw -> sim -> seam, which is the layering `customer_events` already uses
    when it takes `run_base_seed` from here rather than reaching for the book itself.

    IT IS THE LIVE BOOK, NOT `live_population()`, and the difference is not cosmetic -- it is the
    whole correctness of the thing. `live_population()` returns the drawn book, which holds neither
    the I&C sites nor the successors: `C_IC1` and `C3_2` are both absent from it and both are real
    households. `get_customer` resolves against all four registration books (hand-authored roster,
    successors, this run's fresh-market wins, the curriculum's drawn points), and the last two are
    RUNTIME ACCUMULATORS, so a household this run created is present the moment it is registered.
    That is what makes this the run's LIVE population rather than the initial draw, and it is why
    `tools/r1_inference_ceiling.true_traits` records deleting a plain book-membership test: a
    successor registration after a home move is a household the initial draw never heard of, and
    membership against it would refuse a real household.

    TRUE FOR A GAS LEG, deliberately: `C1g` IS a registered supply point. This answers "is this id
    on the book", not "is this id a household" -- the household question is `household_of`'s, and a
    caller that needs both asks both. Collapsing them here would make one of the two guards in
    `price_elasticity_for_customer` unreachable.
    """
    return get_customer(supply_point_id) is not None


#: The years the campaign runs over. Named once because the stock, the campaign and the
#: verdict must all mean the same decade; a second literal is how they stop meaning it.
CAMPAIGN_YEARS = range(2016, 2026)

#: Where the subset verdict lands for readers in later processes — the same reason
#: `book_growth_campaign.json` exists. WORLD TRUTH, and deliberately COUNTS ONLY: the
#: remainder's membership is the thing the wall forbids leaking, and a file naming 3,934
#: specific unwon homes is a register of exactly what a supplier does not have.
_SUBSET_VERDICT_RECORD = (
    Path(__file__).resolve().parent.parent
    / "docs" / "observability" / "book_subset_verdict.json"
)


#: Memo, keyed on `(year, seed)`. The same justification the campaign memo below states,
#: and the same narrow scope: a year's stock is 440 premise draws, it is resolved by the
#: campaign, by the trickle and by `world_premise_stock` within one process, and it is a
#: pure function of its key — so the memo can return the same stock faster, never a
#: different one. Measured: it takes a repeated `live_population()` from 80 ms to 10 ms.
_YEAR_STOCK_MEMO: dict = {}


def _year_stock(year: int, seed: int):
    """The addressable housing stock in `year`, campaign slots then trickle reserve."""
    from simulation.net_new_acquisition import PROSPECTS_PER_YEAR, year_premise_stock

    key = (year, seed)
    if key not in _YEAR_STOCK_MEMO:
        _YEAR_STOCK_MEMO[key] = year_premise_stock(
            year, base_seed=seed, n=PROSPECTS_PER_YEAR + TRICKLE_STOCK_RESERVE
        )
    return _YEAR_STOCK_MEMO[key]


def _trickle_stock(year: int, seed: int):
    """The trickle's reserved tail of `year`'s stock.

    A SLICE of the same object the campaign draws from, never a second stock. Two
    stocks would be two worlds, and the subset control would then be judging the book
    against whichever one the caller happened to hand it — the wrong-subject shape at
    one remove, and the exact reason `subset_verdict` matches by value.
    """
    from simulation.net_new_acquisition import PROSPECTS_PER_YEAR

    return _year_stock(year, seed)[PROSPECTS_PER_YEAR:]


def world_premise_stock(seed: int) -> tuple:
    """Every home addressable across the campaign's decade. SIM TRUTH — never a seam
    output, and no `company/**` or `saas/**` module may call it.

    Re-drawn rather than cached, the convention this module already keeps for the
    trickle and the premise register: measured 2026-08-24 at **0.16 s / 1.8 MB RSS for
    4,400 premises** (~417 bytes each), which is the first measurement of the premise
    draw's per-unit cost anywhere in the repo — `PB1_POPULATION_TARGET_AND_ITS_PRICE.md`
    §(b) and this atom's own FRAME §5 both record that no such number existed, and both
    correctly refused to infer one from the 860 bytes AO12 measured for a *customer*.
    """
    stock: list = []
    for year in CAMPAIGN_YEARS:
        stock.extend(_year_stock(year, seed))
    return tuple(stock)


def _drawn_trickle(seed: int):
    """The Profile-B trickle as `SyntheticCustomer`s, each at a claimed stock premise.

    ONE accessor for what were three identical `draw_population(...)` call sites
    (`live_population`, `_pre_growth_book`, `live_premises`). They had to agree on
    every argument or the run would hold dwellings for accounts that were not in its
    own book — the same class of drift the campaign memo's own comment records paying
    for once. Now they cannot disagree, because there is nothing left to disagree about.

    draw_region=True (ACTIVATION §1): the activated book carries REAL regions from the
    ratified curriculum marginal, not the UNKNOWN_SYNTHETIC placeholder — region is a
    PUBLIC observable the company sees at enrolment, so it belongs in the saas-shaped
    dict. The hidden `cohort` stays excluded by `to_customer_dict()` (wall).

    assign_cohorts=True (CA1, DIRECTOR_RULING_COHORT_ASSIGNMENT_ACTIVATED §1, curriculum
    act committed e685eb76d; go/no-go in `docs/design/CA4_COHORT_ACTIVATION_SEQUENCING_
    VERDICT.md`): each drawn household carries its SIM-truth cohort at RATIFIED values
    (no tuning, R13). It rides on the HIDDEN `SyntheticCustomer.cohort`, which
    `to_customer_dict()` omits, so the OBSERVABLE stream is byte-identical to the
    no-cohort case (§2 elicitation wall — the company discovers, never reads, cohort
    structure). `assign_cohort()` draws from its OWN named substream so it cannot
    perturb the acquisition draw (C-S2), and the wall is re-proven to fire
    post-activation in `test_wall_drawn_book_never_exposes_ground_truth_cohort`.

    premise_stock_fn (PB2 step 3): the trickle's home is now a slot in the world's
    stock rather than a dwelling minted under the account's own name. Isolated the same
    way — the claim reads a pre-drawn sequence and never touches the acquisition `rng`,
    so segment, commodity, band, EAC, payment method and date are byte-identical to the
    mint (`test_the_stock_claim_does_not_perturb_the_trickle`).
    """
    from simulation.population_draw import draw_population

    drawn = draw_population(
        seed,
        draw_region=True,
        assign_cohorts=True,
        premise_stock_fn=lambda year: _trickle_stock(year, seed),
        seasonal_dates=True,
    )
    # A GAS ARRIVAL TAKES THE FOUNDERS' TWO RULES (2026-10-10). The trickle was the third way a
    # gas account enters the book, and the only one without them: no gas meter, no gas account,
    # and an AQ from `_gas_aq_kwh` or no account. It reached `run_phase2b.TOTAL_GAS_AQ` as a
    # KeyError on 8 of the 12 authorised EP17 seeds (61101: SYN-2021-001, a gas account on an
    # electric home, and SYN-2022-001). The default seed's trickle draws no gas arrival, so its
    # book is unchanged. Filtered HERE so every caller of the trickle agrees on who arrived.
    return [sc for sc in drawn if sc.commodity != "gas" or (
        getattr(getattr(sc, "premise", None), "commodity", "gas") == "gas"
        and _gas_aq_kwh(sc.customer_id, sc.consumption_band) is not None)]


def _trickle_records(sc) -> List[dict]:
    """A trickle arrival's records: its account, plus the gas leg when the home came to us dual.

    A dual-fuel arrival is one household with two supply points, `X` and `Xg`, the convention a
    won home and a drawn founder already follow (director steer 2026-10-17).
    """
    record = _trickle_dict(sc)
    if getattr(sc, "fuel_arrangement", None) == "dual":
        leg = _gas_leg_for(sc, record)
        if leg is not None:
            return [record, leg]
    return [record]


def _trickle_dict(sc) -> dict:
    """A trickle arrival as the saas-shaped dict, a gas one carrying its AQ as a founder does."""
    record = sc.to_customer_dict()
    if record.get("commodity") == "gas":
        record = {**record, "aq_kwh": _gas_aq_kwh(sc.customer_id, sc.consumption_band),
                  "cv_factor": GAS_CV_FACTOR, "cf": GAS_CORRECTION_FACTOR}
    return record


def book_subset_verdict(seed: Optional[int] = None) -> dict:
    """PB2 exit (d), judged on the SHIPPED path: is this run's book a genuine subset?

    The subject is the WHOLE drawn domestic book — the trickle AND the campaign's
    winners — because an exclusion is what would make this verdict green for free. The
    13 hand-authored founders are excluded STRUCTURALLY rather than by a filter: they
    predate the stock, carry no premise, and are not `SyntheticCustomer`s at all, so
    they are not candidates for membership in the first place. `n_founders` is reported
    anyway, because an exclusion nobody can count is an exclusion nobody can check.

    Returns `subset_verdict`'s own dict (the SAME predicate the tests judge — never a
    re-derivation of it) plus the run's context. Returns a verdict with
    `ok=False, failures=['draw_inactive']` when the population draw is off: there is no
    drawn book to be a subset of anything, and reporting that as green is the fail-open
    shape this control exists to refuse.
    """
    from simulation.population_draw import subset_verdict

    if not draw_population_enabled():
        return {"ok": False, "failures": ["draw_inactive"], "n_stock": 0,
                "n_book_domestic": 0, "n_remainder": 0}
    seed = _DEFAULT_BASE_SEED if seed is None else seed
    served = served_segments()
    book = list(_drawn_trickle(seed))
    book += [p for p, _won_on in _campaign(_pre_growth_book(seed), seed)["winners"]]
    verdict = dict(subset_verdict(world_premise_stock(seed), book))
    # THE WHOLE FOUNDER BOOK, not just the hand-authored part of it. This counted
    # `_STATIC_ROSTER` alone until 2026-08-28, which was the same number while the roster WAS the
    # opening book. The director's founder-book act made them differ (13 hand-authored, 80 held),
    # and an exclusion that reports 13 while excluding 80 is exactly the thing this line's own
    # docstring refuses: "an exclusion nobody can count is an exclusion nobody can check."
    verdict["n_founders"] = len(founder_book(seed))
    verdict["n_founders_hand_authored"] = len(
        [c for c in _STATIC_ROSTER if _serves(c, served)])
    return verdict


def _record_subset_verdict(seed: int) -> None:
    """Persist the verdict for readers in a later process. Never raises.

    NOT a gate, and deliberately not one. A run that assembles a book must not be
    stopped by its own measurement of that book: the verdict is evidence, and the
    control that FAILS on a bad verdict is a test
    (`tests/simulation/test_opening_book_subset.py`), which is where a control belongs
    — one that can be run against a deliberately broken world and observed to red.
    """
    try:
        # A TEST'S VERDICT IS NOT THE VERDICT OF RECORD (2026-08-31), the same rule as the campaign
        # record above and revealed only once that one stopped failing first -- a masked writer,
        # which is why the blast radius had to be measured twice.
        from background.live_ledger_guard import in_test_process, is_live_record_path

        # BOTH HALVES. "A test process" alone is the wrong predicate: a test that redirects this
        # constant to `tmp_path` and asserts the write happened is exercising the writer correctly,
        # and a blanket no-op breaks it -- which is exactly what the first draft did to
        # `test_the_recorded_verdict_is_the_predicate_the_tests_judge`. What must not happen is a
        # test process writing the LIVE record, and `live_ledger_guard` already says both.
        if in_test_process() and is_live_record_path(_SUBSET_VERDICT_RECORD):
            return
        _SUBSET_VERDICT_RECORD.parent.mkdir(parents=True, exist_ok=True)
        _SUBSET_VERDICT_RECORD.write_text(
            json.dumps(
                {
                    "generated_by": "simulation.live_population._record_subset_verdict",
                    "base_seed": seed,
                    **book_subset_verdict(seed),
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
    except OSError:
        pass


# ---------------------------------------------------------------------------
# PB3 — NET-NEW ACQUISITION, the earned half of the book
# ---------------------------------------------------------------------------
# WHY IT ENTERS HERE. This seam is already the single place a run's book is
# assembled, and the drawn trickle already arrives through it, registered on the
# supply book so `registered_point()` can resolve an id later. A won account has
# exactly the same requirement. Putting the campaign anywhere else in
# `run_phase2b` would mean an account appearing after renewal schedules had been
# built, which is the same defect the successor path was designed around.
#
# WHAT IT IS NOT. The trickle above APPENDS its draw: every drawn event becomes a
# customer with certainty, which is a growth curve that cannot be lost. These
# accounts each survived `run_acquisition_funnel` — five stages, per-stage
# leakage, a real credit check and the statutory cooling-off window — and the
# quotes that did NOT survive were paid for anyway. The two lists are kept apart
# for that reason and never merged.

_SERVED_SEGMENTS_CURRICULUM = (
    Path(__file__).resolve().parent.parent
    / "docs" / "design" / "curriculum" / "served_segments.json"
)

#: What the company serves when the curriculum file cannot be read: EVERY segment, i.e. the
#: pre-2026-08-24 book unchanged. Fail-OPEN here and not closed, which is the opposite
#: direction to most guards in this repo and is deliberate: an unreadable curriculum file must
#: not silently DELETE accounts from a published book. Losing customers because a JSON file
#: failed to parse is a far worse published figure than serving a segment the director meant
#: to suspend, and the suspension is visible on the site the moment anyone looks.
#:
#: IMPORTED, NOT RE-DECLARED. The first version wrote the tuple out here and
#: `tools/segment_case_guard.py` refused the commit, by name: "every copy drifts, and a bare
#: `in` against a copy is case-SENSITIVE, so a lower-case spelling silently is not a member".
#: It was right twice over — the copy was redundant, and `_serves` below was doing exactly the
#: bare `in` it warns about, so an account carrying `"RESI"` or `"i&c"` would have been
#: silently suspended. `normalise_segment` fixes that as well as the duplication.


def served_segments() -> tuple[str, ...]:
    """The segments this supplier currently serves. Curriculum, the director's (R13).

    `SE_SERVED_SEGMENTS` overrides as a comma-separated list, for a measurement run without
    editing a committed file — same convention as the two sibling activations.
    """
    env = os.environ.get("SE_SERVED_SEGMENTS", "").strip()
    if env:
        return tuple(s.strip() for s in env.split(",") if s.strip())
    try:
        with open(_SERVED_SEGMENTS_CURRICULUM) as fh:
            value = json.load(fh)["served"]["value"]
        if isinstance(value, list) and value and all(isinstance(v, str) for v in value):
            return tuple(value)
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return CANONICAL_SEGMENTS


def _serves(customer: dict, served: tuple[str, ...]) -> bool:
    """Is this account one the company currently takes?

    Both sides are normalised through `simulation.segment_vocabulary`, so a roster spelling of
    `"I&C"`, `"IC"` or `"i and c"` all resolve to the same member and a curriculum file written
    in any of them means what its author meant. (The first version of this line also claimed
    `"industrial"`; it is not one of the vocabulary's aliases, and naming a spelling that in
    fact falls through to the fail-open branch is how a suspension quietly stops suspending.)

    A missing or unrecognisable `segment` is SERVED, not suspended -- the same fail-open
    direction as the default above, and for the same reason: an account with a field this
    filter cannot read must not vanish from a published book.

    THAT LAST PARAGRAPH DESCRIBED BEHAVIOUR THIS FUNCTION DID NOT HAVE (found 2026-08-24 while
    writing its control, fixed before landing). `normalise_segment` RAISES `UnknownSegmentError`
    on a present-but-unrecognised spelling -- it defaults only for a genuinely ABSENT one -- so
    the uncaught call did the exact opposite of the documented direction: a single typo in the
    director's curriculum file, or one roster row carrying a segment the vocabulary has not
    learned yet, took down every run that assembles a book rather than serving everything. A
    fail-open guard that fails HARD is the worst of both, and it is invisible until the day the
    typo happens. The raise is now caught on both sides, which is what the docstring always
    claimed and what `served_segments()`'s own default deliberately chose.
    """
    account = _canonical(customer.get("segment"))
    if account is None:
        return True
    allowed = {c for c in (_canonical(s) for s in served) if c is not None}
    if not allowed:
        # Every entry in the curriculum list was unreadable. Serving NOBODY is the one
        # outcome worse than serving everybody: it empties the published book on a typo.
        return True
    return account in allowed


def _canonical(segment) -> Optional[str]:
    """The canonical spelling of `segment`, or None if this filter cannot read it.

    Absent and unrecognised are collapsed deliberately: `_serves` treats both the same way
    (serve it), and the distinction `normalise_segment` draws between them -- defaulting for
    one, raising for the other -- is the right call for a BILLING path and the wrong one for a
    filter whose failure mode is deleting accounts from a published book.
    """
    if segment is None:
        return None
    try:
        return normalise_segment(segment, default=None)
    except UnknownSegmentError:
        return None


_GROWTH_MANDATE_CURRICULUM = (
    Path(__file__).resolve().parent.parent
    / "docs" / "design" / "curriculum" / "book_growth_activation.json"
)


def growth_mandate_active() -> bool:
    """True iff the net-new acquisition campaign runs. Same shape as the draw flag.

    DEFAULT OFF and fail-closed on every error path: an unreadable or malformed
    curriculum file means the book does not grow, because the alternative — a
    published book that changed size because a JSON file failed to parse — is the
    worst outcome available here.
    """
    env = os.environ.get("SE_GROW_BOOK", "")
    if env == "1":
        return True
    if env == "0":
        return False
    try:
        with open(_GROWTH_MANDATE_CURRICULUM) as fh:
            return json.load(fh)["activated"]["value"] is True
    except (OSError, ValueError, KeyError, TypeError):
        return False


def _opening_net_assets_gbp(book: List[dict]) -> float:
    """The company's opening capital, computed from the PRE-GROWTH book.

    `run_phase2b.STARTING_TREASURY_GBP` scales treasury with the book's own
    consumption (£3,250 per 15,000 kWh of EAC), so reading it after the campaign
    has run would let the accounts the campaign won pay for themselves — a
    supplier bootstrapping capital out of customers it has not yet acquired.
    Recomputed here from the roster as it stands BEFORE any win, which is what an
    opening balance sheet means.

    THE HALF-HOURLY ACCOUNTS ARE THE WHOLE NUMBER, and getting this wrong the first
    time is worth recording. A smart-metered or I&C account carries `eac_kwh: None`
    because its consumption is read from real half-hourly data rather than an
    estimate, so summing `eac_kwh` and skipping the Nones silently drops the four
    GWh-scale I&C accounts and values the opening balance sheet at about £20k
    instead of £2.4m — two orders of magnitude, all of it in the accounts that
    matter most. The campaign then read as CAPITAL-bound from its second year and
    stopped issuing quotes entirely by 2022, which looked like a plausible
    commercial story and was an arithmetic error. `run_phase2b.EFFECTIVE_EAC_KWH`
    derives those accounts through `estimate_annual_kwh(load_hh_consumption(cid))`
    and this uses the same call, so the two cannot drift.

    Duplicating the £3,250/15,000 kWh constant rather than importing it is
    deliberate and narrow: `run_phase2b` imports THIS module at module scope, so
    importing back would be a cycle. The two are pinned together by
    `test_opening_capital_matches_the_runs_own_treasury_scaling`.
    """
    from simulation.hh_consumption import estimate_annual_kwh, load_hh_consumption

    total_eac = 0.0
    for c in book:
        if c.get("commodity") != "electricity":
            continue
        eac = c.get("eac_kwh")
        if eac is None:
            eac = estimate_annual_kwh(load_hh_consumption(c["customer_id"]))
        total_eac += eac
    return 3250.0 * (total_eac / 15_000.0)


#: Memo, keyed on seed. Every other draw in this module RE-DRAWS rather than caching, and
#: says so, because a population draw is cheap and a cache is a place for staleness to live.
#: The campaign is different in kind: it is 265 resolutions of a five-stage funnel plus a
#: credit check, and `live_population()`, `live_premises()` and `live_drawn_households()`
#: each need the same answer within one process. It is deterministic in `(seed, book size)`,
#: so the memo cannot return a different campaign from a re-run — only a faster one.
_CAMPAIGN_MEMO: dict = {}


def _campaign(book: List[dict], seed: int) -> dict:
    """The resolved campaign for this seed: winners, spend, per-year rows, notes."""
    if not growth_mandate_active():
        return {"winners": [], "spend": [], "by_year": [], "notes": [],
                "customer_years_committed": 0.0, "customer_year_budget": 0.0}
    # KEYED ON THE SEED ALONE, and the first draft's `(seed, len(book))` is why this comment
    # exists. `CUSTOMERS` is a LIVE view of the supply book (`registered_supply_points()`), so
    # its length changes the moment the trickle registers -- two callers reaching this from
    # either side of that registration got two different keys, resolved two different
    # campaigns, and `live_premises()` ended up holding dwellings for winners that were not
    # in the book. Every caller now resolves against the same `_pre_growth_book(seed)`, so
    # the book is not a key at all.
    #
    # AND ON WHAT SHAPES THE BOOK, alongside the seed (2026-10-03). The pre-growth book is not
    # a function of the seed alone: which segments are served, whether the population is drawn
    # and how many founders there are each change it, and all three are read from the
    # environment or a curriculum file at call time. A campaign resolved under one setting was
    # handed back under another -- `test_live_population_seam` resolves it with I&C served, and
    # a later whole run in the same process then held a winner (PROS-2016-0042) its own book
    # never drew a dwelling for, red on 19 tests whenever both were selected together.
    key = _campaign_key(seed)
    if key not in _CAMPAIGN_MEMO:
        _CAMPAIGN_MEMO[key] = _resolve_campaign(book, seed)
        # AFTER the memo is populated, never inside `_resolve_campaign`: the verdict
        # re-enters `_campaign` to read the winners, and computing it before the memo
        # is set would recurse forever. Recorded here rather than at the seam because
        # this is the one place a campaign is resolved exactly once per key.
        _record_subset_verdict(seed)
    return _CAMPAIGN_MEMO[key]


def _campaign_key(seed: int) -> tuple:
    """Everything the resolved campaign depends on that a caller does not pass: the seed, and
    the three settings `_pre_growth_book` reads at call time."""
    from simulation.population_draw import (
        acquisition_selects_on_own_responsiveness,
        sensitivity_level_draw,
    )

    # The two responsiveness switches (director, 2026-10-08) change WHICH prospects win, so a
    # campaign resolved under one arm must not be handed back under another in the same process.
    return (seed, tuple(sorted(served_segments())), draw_population_enabled(), founder_accounts(),
            founder_unit(), acquisition_selects_on_own_responsiveness(), sensitivity_level_draw())


#: The founder-book curriculum file. R13: the number lives in a director-authored artefact, not
#: in this module, so a curriculum act is a versioned commit to a readable file rather than a
#: constant somebody changed.
FOUNDER_BOOK_PATH = Path(__file__).resolve().parent.parent / "docs" / "design" / "FOUNDER_BOOK.yaml"

#: The year the supplier launches. The drawn trickle starts in 2021 (`DEFAULT_START_YEAR`);
#: founders are the book it opened WITH, so they are dated at the settlement window's own start
#: and carry the full run of renewals. That is the whole point of the parameter -- an account
#: acquired in 2024 cannot compound however many of them there are.
FOUNDER_ACQUISITION_YEAR = 2016


#: The two units `founder_accounts` can be counted in. `supply_points` is the meaning the number
#: has always had (a dual-fuel home is two); `households` counts a dual-fuel home once, which is
#: the director's 2026-10-19 16:37 ruling ("founders are households, if memory allows"). The
#: YAML's `founder_unit` picks one; absent or unrecognised reads as `supply_points`, so a typo
#: leaves the book the size it was rather than nearly doubling it.
FOUNDER_UNITS = ("supply_points", "households")


def _founder_book_yaml() -> Optional[dict]:
    try:
        import yaml

        loaded = yaml.safe_load(FOUNDER_BOOK_PATH.read_text(encoding="utf-8"))
    except Exception:
        return None
    return loaded if isinstance(loaded, dict) else None


def founder_unit() -> str:
    """What `founder_accounts()` counts: `supply_points` (default) or `households`."""
    loaded = _founder_book_yaml() or {}
    unit = loaded.get("founder_unit", FOUNDER_UNITS[0])
    return unit if unit in FOUNDER_UNITS else FOUNDER_UNITS[0]


def founder_accounts() -> int:
    """How many accounts the supplier launches holding. Director's number, or the roster's size.

    IN `founder_unit()`'S UNIT, and so are both bounds and the roster it is floored at: the
    roster is 18 supply points in 13 homes, so a households book of 400 holds 387 drawn homes.

    FAILS TOWARD THE ROSTER, NEVER TOWARD ZERO. An unreadable, malformed or out-of-range file
    leaves the opening book exactly as it was before the curriculum act -- the hand-authored
    roster alone. A YAML typo must not silently empty the book a supplier launched with, which is
    the same fail-silent shape `simulation/competitor_reference.aggression()` is written against.
    """
    # The WORLD's roster (2026-08-30): this value sizes the world's opening book, and a
    # fallback that shrank with the segment dial would move the draw with it.
    roster = _founder_roster_size()
    loaded = _founder_book_yaml()
    if loaded is None:
        return roster
    wanted = loaded.get("founder_accounts")
    lo = loaded.get("min_founder_accounts", roster)
    hi = loaded.get("max_founder_accounts", 120)
    if not isinstance(wanted, int) or isinstance(wanted, bool):
        return roster
    if not (isinstance(lo, int) and isinstance(hi, int)) or not (lo <= wanted <= hi):
        return roster
    # The roster cannot be SHRUNK by this file: it is hand-authored history, and a number below
    # it is a request this parameter has no authority to honour.
    return max(roster, wanted)


def _drawn_founder_pairs(seed: int) -> "List[tuple]":
    """`(record, premise)` for each DRAWN founder -- the top-up above the hand-authored roster.

    RETURNS THE PREMISE ALONGSIDE THE RECORD, from ONE draw, because the book and the premise
    register must not be able to disagree about which founders exist. `live_premises` needs the
    dwelling (B12: `dwelling_records.build_properties` raises `DwellingNotDrawn` for any
    supplied customer the world drew no dwelling for) and `founder_book` needs the record. Two
    functions re-running the same draw is precisely the drift `_drawn_trickle`'s own docstring
    records paying for once -- and the gas fail-closed skip below means a second walk could
    legitimately produce a DIFFERENT set, so it would not even be a stable bug.

    THEY TAKE THE EXISTING FOUNDERS' ROLE, which is what makes this safe. The 13 hand-authored
    founders "predate the stock, carry no premise, and are not `SyntheticCustomer`s at all, so
    they are not candidates for membership in the first place" (`book_subset_verdict`). Drawn
    founders are the same kind of thing: a portfolio the supplier acquired before the modelled
    stock-based acquisition begins. So they never claim a premise slot, never collide with the
    campaign's `[0, PROSPECTS_PER_YEAR)` or the trickle's reserved tail, and never enter PB2's
    subset verdict -- whose stated reason for excluding founders continues to hold word for word.

    ISOLATED FROM THE TRICKLE, by SEPARATE CALLS and DISJOINT YEARS rather than by the seed
    offset. `iter_acquisition_events` builds a fresh generator per call, so neither draw consumes
    the other's stream; and founders sit at 2016 while the trickle runs 2021-2025, so their
    account ids cannot collide. Both properties are tested
    (`test_the_founder_draw_does_not_perturb_the_trickle`,
    `test_founder_ids_never_collide_with_the_rest_of_the_book`) because the second is the one
    that would corrupt a book rather than merely change it.

    TRUNCATED, NOT RE-DRAWN. A Poisson count would give 67 plus or minus eight and the director
    set a number. The draw asks for more than it needs and takes the first `wanted` in date
    order, which is deterministic; if the stream is short the shortfall is RETURNED short rather
    than topped up from a second draw, and the caller reports it.
    """
    wanted = founder_accounts() - _founder_roster_size()
    if wanted <= 0:
        return []
    from simulation.population_draw import FUEL_DUAL, iter_acquisition_events

    # NO SEGMENT SKIP IN THIS LOOP (2026-08-30). Skipping a non-served account WHILE DRAWING
    # made the dial consume the stream at a different rate: suspend a segment and the loop walks
    # further down the same sequence to reach `wanted`, so a different set of households becomes
    # founders. Measured before the repair, one seed: 26 residential accounts existed only when
    # I&C was suspended. The world draws its founders; `live_population` decides which of them
    # this company serves.
    homes: List[List[tuple]] = []
    for customer in iter_acquisition_events(
        seed + _FOUNDER_SEED_OFFSET,
        start_year=FOUNDER_ACQUISITION_YEAR,
        end_year=FOUNDER_ACQUISITION_YEAR,
        acquisitions_per_year_lambda=float(wanted) * _FOUNDER_DRAW_HEADROOM,
        draw_region=True,
        assign_cohorts=True,
        seasonal_dates=True,
    ):
        record = customer.to_customer_dict()
        premise = getattr(customer, "premise", None)
        if record.get("commodity") == "gas":
            # A GAS-ONLY FOUNDER IS A SPLIT HOME whose electricity is with a rival: the draw gives
            # the gas leg only to a home with a gas meter, so this record needs only the AQ that
            # `to_customer_dict()` does not carry. Without it `run_phase2b.TOTAL_GAS_AQ` raises
            # `KeyError`. The meter predicate stays as the guard `_gas_leg_for` also applies.
            if premise is not None and getattr(premise, "commodity", None) != "gas":
                continue
            aq = _gas_aq_kwh(record["customer_id"], record.get("consumption_band"))
            if aq is None:
                # FAIL-CLOSED, and it costs nothing: the draw asks for more founders than it
                # needs, so a band the published table cannot price is SKIPPED and the next
                # candidate takes the slot. The director's number is still met and no AQ is
                # invented to meet it.
                continue
            record = {**record, "aq_kwh": aq,
                      "cv_factor": GAS_CV_FACTOR, "cf": GAS_CORRECTION_FACTOR}
        home = [(record, premise)]
        if getattr(customer, "fuel_arrangement", None) == FUEL_DUAL:
            # ONE HOUSEHOLD, TWO SUPPLY POINTS, the campaign's convention: `X` and `Xg` share the
            # premise and one billing account. Built by the same accessor a won home uses.
            leg = _gas_leg_for(customer, record)
            if leg is None:
                continue
            home.append((leg, premise))
        homes.append(home)
    return _founders_spread_through_the_year(homes, wanted, by_home=founder_unit() == "households")


def _founders_spread_through_the_year(homes: List[List[tuple]], wanted: int,
                                      by_home: bool = False) -> List[tuple]:
    """Exactly `wanted` records, taken a WHOLE HOME at a time, spread through the year.

    SPREAD THROUGH THE YEAR, NOT TRUNCATED TO ITS START (2026-10-03). The stream is in DATE order,
    so keeping the first `wanted` eligible candidates kept the first ~1/headroom of 2016: every
    drawn founder began between 1 January and 14 August, and their renewals bunched the same way
    for a decade. The real record has switching in every month, peaking in October (DESNZ QEP
    Table 2.7.1, `docs/market_research/gb_domestic_switching_by_calendar_month.md`).

    BY HOME SINCE 2026-10-17, because a dual-fuel home is two records and thinning by record would
    split it. Homes are visited at evenly spaced positions first, then the rest in date order; a
    home joins when its records still fit. A dual home that would overshoot by one is passed over
    for a later single-fuel one, so the director's number is met exactly. Deterministic, no
    random stream consumed.

    `by_home` makes `wanted` a number of HOMES (founder_unit `households`): each home weighs one
    whatever its fuels, so the same walk takes exactly `wanted` homes and no dual home is passed
    over for fitting.
    """
    size = (lambda h: 1) if by_home else len
    total = sum(size(h) for h in homes)
    if total <= wanted:
        return [pair for h in homes for pair in h]
    n = len(homes)
    m = max(1, min(n, (n * wanted) // total))
    first = sorted({(k * n) // m for k in range(m)})
    spread = set(first)
    order = first + [i for i in range(n) if i not in spread]
    taken: set = set()
    count = 0
    for i in order:
        if count + size(homes[i]) <= wanted:
            taken.add(i)
            count += size(homes[i])
        if count == wanted:
            break
    return [pair for i in sorted(taken) for pair in homes[i]]


#: A named offset for the founder draw's seed. DEFENSIVE, NOT LOAD-BEARING, and the difference was
#: established by mutation rather than assumed: removing it changes WHICH founders are drawn and
#: nothing else. `iter_acquisition_events` is a fresh generator per call, so one draw cannot
#: consume another's stream, and founders (2016) and the trickle (2021-2025) occupy disjoint year
#: ranges so their ids cannot collide either. The offset is kept because a future widening of
#: either range would make the overlap real, and a named constant is where that gets noticed.
_FOUNDER_SEED_OFFSET = 811_000

#: Ask for more than we need so the Poisson count is very unlikely to fall short of the
#: director's number; the surplus is thinned evenly through the year above, never cut off its end.
_FOUNDER_DRAW_HEADROOM = 1.6


def founder_book(seed: int) -> List[dict]:
    """The opening book: the hand-authored roster, topped up to the director's number.

    R13 curriculum (`docs/design/FOUNDER_BOOK.yaml`, director 2026-08-28: "take the 80
    founders"). At the roster's own size this returns the roster and nothing else, so the
    pre-decision run is reachable by setting the number back rather than by reverting code.

    DIAL-INDEPENDENT SINCE 2026-08-30, and this is the whole of the repair here. This function
    used to filter `_STATIC_ROSTER` by the served segments and then size its top-up against the
    FILTERED length, so suspending a segment changed how many drawn founders were taken and
    therefore WHICH households the world contained. Director's ruling, 2026-08-30: *"the SIM
    keeps creating those accounts and only the company's book changes. A dial that alters which
    households exist is the opposite of that."* The world is now a function of the seed alone;
    the segment choice is applied once, at the company's book, in `live_population`.
    """
    static = list(_STATIC_ROSTER)
    if founder_accounts() <= _founder_roster_size():
        return static
    # GATED ON THE DRAW, and here rather than at each call site so the two sides of the book
    # cannot disagree again. Drawn founders come out of `population_draw.iter_acquisition_events`
    # -- they ARE the draw -- so a run with `SE_DRAW_POPULATION=0` cannot hold them, and the
    # flag-off book stays byte-identical to the static roster it has always been
    # (`test_live_population_seam.test_flag_off_is_static_book_byte_identical`). The number in
    # the curriculum file still governs; the flag governs whether there is a draw to take it
    # from. Both are the director's and neither is inferred from the other.
    if not draw_population_enabled():
        return static
    return static + [rec for rec, _premise in _drawn_founder_pairs(seed)]


def _founder_roster_size() -> int:
    """How many of the director's number the hand-authored roster already supplies.

    The top-up `_drawn_founder_pairs` has to draw is the director's number MINUS this, and it
    is a function rather than a value passed in so that the draw and the book cannot be asked
    for different sizes -- which is the shape of the defect this whole change repairs.

    UNFILTERED SINCE 2026-08-30. Counting the SERVED roster here made the top-up size a function
    of the segment dial: suspend a segment, the roster shrinks, `wanted` grows, and the world
    draws a different set of founders. That is the dial reaching into the draw.

    IN `founder_unit()`'S UNIT: 18 supply points, or the 13 homes they belong to.
    """
    return count_in_founder_unit(_STATIC_ROSTER)


def count_in_founder_unit(records) -> int:
    """How many of `records` there are in `founder_unit()`'s unit: rows, or the homes they belong to."""
    if founder_unit() == "households":
        from simulation.household import household_of

        return len({household_of(r["customer_id"]) for r in records})
    return len(records)


def _pre_growth_book(seed: int) -> List[dict]:
    """The roster the campaign runs AGAINST: static plus the trickle, and nothing it won.

    One function so that every caller resolves the identical campaign. It also states the
    obvious thing that would otherwise be implicit: the opening balance sheet and the opening
    account count a growth plan is built on are the ones BEFORE it grows.

    UNFILTERED SINCE 2026-08-30. The campaign is stochastic and plans against this book, so a
    segment-filtered input made the dial reorder the funnel and win a DIFFERENT SET of
    residential prospects — measured: 7 households existed only when I&C was served and 10 only
    when it was suspended, on one seed. The company's segment choice reaches the campaign at the
    WIN (`live_population`), which is an acquisition decision; it must not reach the draw, which
    is the world.
    """
    static = founder_book(seed)
    if not draw_population_enabled():
        return static
    return static + [rec for sc in _drawn_trickle(seed) for rec in _trickle_records(sc)]


# The run's last reported day, as the campaign's quote cutoff.
#
# STATED HERE RATHER THAN IMPORTED, and that is the whole of the compromise. The canonical
# value is `simulation.run_phase2b.REPORT_END`, but run_phase2b imports THIS module, so any
# import of it from here -- module-scope or lazy -- closes a cycle that is live during
# run_phase2b's own initialisation. A copied constant would then be free to drift, so it is
# not left to care: `test_the_campaign_quote_cutoff_is_the_reported_period_end` asserts the
# two are equal, and reds if either moves without the other.
CAMPAIGN_QUOTE_CUTOFF = "2025-06-07"


def market_cheapest_ex_vat(commodity: str, date_str: str) -> Optional[float]:
    """What the market's cheapest deal cost per MWh on this date, ex-VAT: the default the household
    was charged (net of the EPG) less Ofgem's published best-deal gap for the quarter.

    THE WIN SIDE'S PARITY POINT, and not the cap (finding 2026-10-02): a household shopping for a
    fix compares the fixes on offer, which in 2016 sat about 30% below the default. Against the cap
    a typical 2016-20 first term saturates the funnel. The gap is a share of the whole typical
    dual-fuel bill; applying it to each fuel's unit rate is a stated belief, not a published split.
    None when the default or the quarter's gap is unknown: an unknown market is not parity.
    """
    from simulation.competitor_reference import best_deal_gap_share
    from simulation.price_cap_enforcement import DOMESTIC_VAT_RATE
    from simulation.svt_rates import (
        get_svt_elec_rate_charged_to_household_gbp_per_mwh,
        get_svt_gas_rate_charged_to_household_gbp_per_mwh,
    )

    default = (get_svt_gas_rate_charged_to_household_gbp_per_mwh(date_str) if commodity == "gas"
               else get_svt_elec_rate_charged_to_household_gbp_per_mwh(date_str))
    gap = best_deal_gap_share(date_str)
    if not default or gap is None:
        return None
    return default * (1.0 - gap) / (1.0 + DOMESTIC_VAT_RATE)


#: THE WIN LEG IN THE PROSPECT'S OWN POUNDS (PB5, 2026-12-02), TAKEN (S8, 7 Dec 2026). Every
#: prospect's response to our quote was scaled by the one market-average `CALIBRATION_ANNUAL_BILL_GBP`,
#: so a large home was not cheaper to win, while the renewal leg already feels the differential
#: against the household's own billed pounds. Ofgem/BMG 2024: households value savings "in absolute
#: terms rather than in proportion to their bill". The offer carries `prospect_annual_bill_gbp` and the
#: funnel feels the differential against it. A baseline fidelity change, decided blind to company
#: results. Licensed by the campaign grade at four seeds (prereg §Grade, 7 Dec): C0-C1 and P1 on 4 of 4
#: (439 flips, none wrong-way), P2 on 3 of 4; no book or CLV figure took part. Books before the flip
#: were won percent-keyed: in 2016-21 the quotes sat 18-45% above the cheapest deal on ~£600 bills, so
#: every acquisition-side reading re-bases. Evidence: `docs/market_research/pounds_or_percent_the_scale_
#: a_gb_switching_decision_keys_on_2026-12-02.md` §3.1. Prereg and grade:
#: `docs/staging/records/SEAT_PREREG_THE_WIN_LEG_IN_THE_PROSPECTS_OWN_POUNDS_2026-12-02.md`.
WIN_A_PROSPECT_IN_ITS_OWN_POUNDS: bool = True


def prospect_annual_bill_gbp(prospect, in_market, base_seed: Optional[int] = None) -> Optional[float]:
    """This prospect's own annual bill, ex-VAT, at the market's cheapest deal on its in-market day.

    The pounds the household would set our quote against: its own consumption on each fuel the home
    takes from us (`_won_fuel_arrangement`, the same coin the won book reads) at
    `market_cheapest_ex_vat`, plus a year of the cap's standing charge. EX-VAT, the basis of the
    renewal leg's billed `revenue_gbp`, so the two legs feel one scale.

    None, never a guess, where the market rate is unknown or the home takes no fuel the published
    tables can price. A dual home whose gas band has no published AQ is scaled on its electricity
    alone, which understates its pounds (the conservative direction for "large homes are cheaper to
    win", F11).
    """
    from simulation.policy_costs import (
        get_electricity_standing_charge_per_day,
        get_gas_standing_charge_per_day,
    )

    day = in_market.isoformat()
    seed = _DEFAULT_BASE_SEED if base_seed is None else base_seed
    arrangement = _won_fuel_arrangement(prospect, seed)
    legs = []
    if arrangement != "gas" and prospect.eac_kwh:
        legs.append(("electricity", float(prospect.eac_kwh),
                     get_electricity_standing_charge_per_day(day, prospect.segment)))
    if arrangement != "electricity":
        aq = _gas_aq_kwh(prospect.customer_id, prospect.consumption_band)
        if aq is not None:
            legs.append(("gas", aq, get_gas_standing_charge_per_day(day, prospect.segment)))
    total = 0.0
    for fuel, kwh, standing_per_day in legs:
        rate = market_cheapest_ex_vat(fuel, day)
        if not rate:
            return None
        total += kwh * rate / 1000.0 + 365.0 * standing_per_day
    return total if total > 0 else None


def first_term_offer_fn(*, elec_daily, gas_daily, base_seed: Optional[int] = None):
    """The campaign's quote, asked before the win (`plan_growth_campaign(first_term_offer_fn=)`).

    The company strikes and gates the first term through `growth_desk.quote_first_term`, from the
    published daily spot histories it is handed and the published 12-month forward weeks knowable
    on the quote day (`sim.forward_curve.published_forward_knowable_by`). The world then reads
    this prospect's position as the strike against the market's cheapest deal, both ex-VAT, and
    that is what the funnel's quote-to-application stage responds to.

    Returns None, which leaves the funnel at the run-level position as before, where no position can
    be read: a default-tariff quote (no strike), no company forward, no history for the fuel, or an
    unknown market.
    """
    import datetime as _dt

    from company.interfaces.growth_desk import quote_first_term
    from sim.forward_curve import published_forward_knowable_by
    from simulation.policy_costs import (
        get_electricity_network_cost_per_mwh,
        get_gas_ccl_per_mwh,
        get_gas_network_cost_per_mwh,
        get_ggl_per_mwh,
        published_electricity_policy_cost_over_term,
    )

    def strike(commodity: str, segment: str, tariff_type, eac_kwh: float, in_market: _dt.date):
        """The desk's quote for one fuel on one day, or None where the fuel has no history."""
        day = in_market.isoformat()
        gas = commodity == "gas"
        if not (gas_daily if gas else elec_daily):
            return None
        if gas:
            policy = (get_gas_ccl_per_mwh(day, segment) + get_ggl_per_mwh(day, eac_kwh))
            network = get_gas_network_cost_per_mwh(day)
        else:
            try:
                year_on = in_market.replace(year=in_market.year + 1)
            except ValueError:  # 29 February
                year_on = in_market + _dt.timedelta(days=365)
            policy = published_electricity_policy_cost_over_term(
                in_market, (year_on - in_market).days, in_market)
            network = get_electricity_network_cost_per_mwh(day, segment)
        return quote_first_term(
            segment=segment, commodity=commodity,
            tariff_type=tariff_type or "fixed", eac_kwh=int(eac_kwh),
            term_start=day, observable_daily_prices=gas_daily if gas else elec_daily,
            published_policy_cost_per_mwh=policy, published_network_cost_per_mwh=network,
            observable_published_forward=published_forward_knowable_by(day, commodity),
        )

    def offer(prospect, in_market: _dt.date):
        day = in_market.isoformat()
        gas = prospect.commodity == "gas"
        quote = strike("gas" if gas else "electricity", prospect.segment, prospect.tariff_type,
                       prospect.eac_kwh, in_market)
        if quote is None:
            return None
        if not quote.quoted:
            return {"quoted": False, "reason": quote.reason}
        market = market_cheapest_ex_vat("gas" if gas else "electricity", day)
        if quote.unit_rate_per_mwh is None or not market:
            return None
        result = {"quoted": True,
                  "price_differential_pct": quote.unit_rate_per_mwh / market - 1.0,
                  # The ex-VAT strike the household was shown, kept so the won account's first
                  # term can be contracted on it (`CONTRACT_THE_FIRST_TERM_AT_THE_QUOTED_STRIKE`).
                  # The funnel reads only the two keys above.
                  "unit_rate_per_mwh": quote.unit_rate_per_mwh}
        if WIN_A_PROSPECT_IN_ITS_OWN_POUNDS:
            result["annual_bill_gbp"] = prospect_annual_bill_gbp(prospect, in_market, base_seed)
        if not gas:
            # THE GAS HALF OF A DUAL-FUEL QUOTE (2026-11-27). Each fuel is its own contract with
            # its own unit rate on its own label (§14 of the first-term page), so a household
            # quoted for its home is shown a gas rate on the same day. Struck on the AQ its gas
            # leg will carry (`_gas_aq_kwh`, the same accessor `_gas_leg_for` reads), whether or
            # not the home turns out to take gas. A declined or unstruck gas quote records
            # nothing: that leg is struck at the notice date as before, and the funnel still
            # decides on the electricity position alone (GAP, §14).
            aq = _gas_aq_kwh(prospect.customer_id, prospect.consumption_band)
            gas_quote = (strike("gas", prospect.segment, prospect.tariff_type, aq, in_market)
                         if aq is not None else None)
            if gas_quote is not None and gas_quote.quoted and gas_quote.unit_rate_per_mwh is not None:
                result["gas_unit_rate_per_mwh"] = gas_quote.unit_rate_per_mwh
            else:
                # Why no gas rate was shown, named so the record can count it (never read by the
                # funnel or the book).
                result["gas_unquoted_because"] = (
                    "no_published_aq_for_band" if aq is None
                    else "no_gas_history" if gas_quote is None
                    else gas_quote.reason or "no_strike")
        return result

    return offer


#: ONE STRIKE FOR THE QUOTE AND THE CONTRACT (2026-11-24), OFF. A won account's first term was
#: contracted through `renewals.price_fixed_term` -> `quote_renewal` at the notice date, a strike
#: the household was never shown: up to x1.54 the cap in 2021, and 18-31% under the market's
#: cheapest fix in 2023-24 where the quote sat 5% under
#: (`docs/staging/SEAT_FINDING_A_WON_FIRST_TERM_IS_CONTRACTED_ON_A_STRIKE_IT_WAS_NOT_QUOTED_2026-11-24.md`).
#: A domestic fixed contract is formed on the Principal Terms given before it is entered, and its
#: price cannot rise during the fix (cheapest_fix_against_the_default_tariff_gb_2016_2025.md §13).
#: Taken, the won electricity leg carries the quoted strike and its first term is contracted on it
#: (`renewals.contracted_first_term`). Taken 26 Nov, once B8's five grades were written on the
#: post-s.12g book f2c6979d01 (S1 of the order in
#: `docs/staging/records/SEAT_RECORD_THE_DEFAULT_OFF_SWITCHES_AND_THE_ORDER_THEY_FLIP_IN_2026-11-24.md`).
#: Predictions R1-R5, graded on the first book descending from this flip:
#: `docs/staging/records/SEAT_PREREG_THE_FIRST_TERM_CONTRACTED_AT_ITS_QUOTE_2026-11-24.md`.
CONTRACT_THE_FIRST_TERM_AT_THE_QUOTED_STRIKE: bool = True

#: The key a won leg carries its quoted ex-VAT strike under, when the switch is taken. A dual-fuel
#: quote's gas strike is recorded under the gas leg's own `<id>g` (`_quote_recorder`).
QUOTED_FIRST_TERM_RATE_KEY = "quoted_first_term_unit_rate_gbp_per_mwh"


#: Whether the campaign was quoted before the win, and if not why: read by the record of the run.
FIRST_TERM_QUOTE_STATE: dict = {"state": None}


def _campaign_offer_fn(base_seed: Optional[int] = None):
    from sim.cache_store import daily_ssp_rows, get_cached_daily_ssp
    from sim.gas_prices_history import load_nbp_history

    elec = get_cached_daily_ssp()
    if not elec:
        FIRST_TERM_QUOTE_STATE["state"] = "absent: no SSP cache, so the win was decided price-blind"
        return None
    FIRST_TERM_QUOTE_STATE["state"] = "quoted before the win"
    try:
        gas = daily_ssp_rows(load_nbp_history())
    except OSError:
        gas = None
    return first_term_offer_fn(elec_daily=elec, gas_daily=gas, base_seed=base_seed)


def _quote_recorder(offer_fn, quoted_strikes: dict):
    """`offer_fn`, unchanged in what it returns, writing each priced strike into `quoted_strikes`.

    Keyed by prospect id: a prospect is quoted once, on the day it is in the market. None passes
    through as None, which is the price-blind campaign with no quote to record.
    """
    if offer_fn is None:
        return None

    def offer(prospect, in_market):
        result = offer_fn(prospect, in_market)
        if result and result.get("quoted") and result.get("unit_rate_per_mwh") is not None:
            quoted_strikes[prospect.customer_id] = result["unit_rate_per_mwh"]
            if result.get("gas_unit_rate_per_mwh") is not None:
                quoted_strikes[f"{prospect.customer_id}g"] = result["gas_unit_rate_per_mwh"]
        return result

    return offer


def _resolve_campaign(book: List[dict], seed: int, *, persist: bool = True,
                      customer_year_budget: Optional[float] = None) -> dict:
    """Run the campaign. Callers want `_campaign`; this is the uncached body.

    `persist=False` skips writing the campaign of record: a caller resolving a campaign at another
    seed to measure it (the B8 decision set) is not the run, and its wins must not be published as
    the run's. `customer_year_budget` replaces this machine's settlement ceiling for such a caller;
    None is the run's own. The ceiling only chooses which wins are settled, after the company has
    decided everything, so no quote or win moves with it."""
    import datetime as _dt

    # THROUGH THE SEAM, never straight at `saas.growth_mandate`. The first draft imported
    # the budget rule directly and `test_no_new_sim_reads_company` refused it as a new
    # SIM->company crossing -- correctly, because `company/interfaces/growth_desk.py` is
    # exactly the sanctioned route and already carries `decide_acquisition` for the
    # replacement path. Two scalars go out, a decision comes back; the MCR, the capital
    # share, the growth-rate cap and the per-segment cost table all stay on the company side.
    import functools

    from company.interfaces.growth_desk import plan_growth_campaign_year, quote_cost_gbp
    from simulation.acquisition_funnel import run_acquisition_funnel
    from simulation.customer_events import PRICE_DIFFERENTIAL_PCT
    from simulation.net_new_acquisition import plan_growth_campaign
    from simulation.population_draw import acquisition_selects_on_own_responsiveness
    from tools.credit_adapters import get_credit_bureau_adapter

    horizon = _dt.date(2026, 1, 1)
    quoted_strikes: dict = {}
    from simulation.net_new_acquisition import PROSPECTS_PER_YEAR
    existing_cy = sum(
        max(0.0, (horizon - _dt.date.fromisoformat(c["acquisition_date"])).days / 365.25)
        for c in book
    )
    outcome = plan_growth_campaign(
        years=CAMPAIGN_YEARS,
        base_seed=seed,
        # PB2 step 3, the inversion: the campaign quotes INTO the world's stock instead
        # of minting a dwelling for each prospect it invents. The slice is the campaign's
        # half of each year's stock; `_trickle_stock` takes the tail, so the two streams
        # cannot claim the same home. This is what gives the run a remainder — the homes
        # nobody won — and therefore what makes "won, never assigned" falsifiable rather
        # than definitionally true.
        premise_stock_fn=lambda year: _year_stock(year, seed)[:PROSPECTS_PER_YEAR],
        # THE SAME OPENING CAPITAL THE RUN ITSELF USES, and getting this wrong once is why
        # the comment is here. The campaign planned from `_opening_net_assets_gbp(book)` --
        # the EAC-scaled formula -- while `run_phase2b` had already moved to the founding
        # capital figure, so the plan was sized from £12,134 and the company it was planning
        # for held £250,000. It read as a supplier that ran out of money in 2019; it was two
        # halves of one balance sheet disagreeing.
        opening_net_assets_gbp=founding_capital_gbp(
            fallback=_opening_net_assets_gbp(book)
        ),
        accounts_held_at_start=len(book),
        horizon_end=horizon,
        # The run's last reported day, so the campaign cannot quote a prospect who has not
        # come to market yet in the world the accounts describe. Distinct from `horizon_end`
        # above on purpose: that is how long a won account settles for (2026-01-01), this is
        # how far the reported world has got (REPORT_END). They were always different; it
        # only became material when the sourced acquisition costs made quotes cheap enough
        # for the campaign to reach deep into the unreported tail of 2025.
        quote_cutoff=CAMPAIGN_QUOTE_CUTOFF,
        credit_bureau=get_credit_bureau_adapter(),
        cost_per_quote_gbp={
            seg: quote_cost_gbp(segment=seg) for seg in ("resi", "SME")
        },
        # THE SAME MARKET POSITION THE LOSS LEG IS ALREADY PRICED AT (PB3 (b1), 2026-08-25).
        # `PRICE_DIFFERENTIAL_PCT` is the run's own parameter for where this supplier's price
        # sits against the market average, and `simulation.customer_events` has been handing
        # it to the retention side since Phase NS. Binding it here rather than adding a
        # parameter to `plan_growth_campaign` keeps the campaign a pure resolver -- the
        # caller decides what the company's offer is, and the campaign only resolves it --
        # and it makes the shared input visible at the one place both legs are configured.
        # At the shipped 0.0 the multiplier is exactly 1.0. Since 2026-11-22 this run-level position
        # is only what a prospect the quote cannot price falls back to (`first_term_offer_fn`).
        run_funnel=functools.partial(
            run_acquisition_funnel, price_differential_pct=PRICE_DIFFERENTIAL_PCT
        ),
        quote_budget_fn=lambda net_assets_gbp, accounts_held, quotes_issued_to_date=0,
        wins_to_date=0, as_of=None: vars(
            plan_growth_campaign_year(
                net_assets_gbp=net_assets_gbp, accounts_held=accounts_held,
                quotes_issued_to_date=quotes_issued_to_date, wins_to_date=wins_to_date,
                as_of=as_of,
            )
        ),
        customer_years_already_committed=existing_cy,
        # Director, 2026-10-08: the campaign selects on each prospect's own engagement and
        # elasticity. Curriculum (`acquisition_selects_on_own_responsiveness.json`); false is the
        # pre-ruling campaign byte for byte.
        select_on_own_responsiveness=acquisition_selects_on_own_responsiveness(),
        customer_year_budget=customer_year_budget,
        # THE QUOTE BEFORE THE WIN (finding 2026-10-02, increment 2). The company strikes and gates
        # each prospect's first term from the published daily spot histories, and the funnel reads
        # that prospect's position against the market's cheapest deal. Daily rows, never the
        # half-hourly file: 2 MB rather than 376 MB at import. No SSP cache means no quote, said
        # in the record below rather than priced off a stand-in.
        first_term_offer_fn=_quote_recorder(_campaign_offer_fn(seed), quoted_strikes),
    )
    # The seed the won homes' fuel coin is drawn on (`_won_customer_dicts`).
    outcome["base_seed"] = seed
    # What each prospect was quoted, by id: read only by `_won_customer_dicts`, and only when
    # `CONTRACT_THE_FIRST_TERM_AT_THE_QUOTED_STRIKE` is taken.
    outcome["quoted_strikes"] = quoted_strikes
    LAST_CAMPAIGN.clear()
    LAST_CAMPAIGN.update({k: v for k, v in outcome.items()
                          if k not in ("winners", "quoted_strikes")})

    # PERSISTED, because the site has to be able to say WHICH constraint stopped the book.
    # `LAST_CAMPAIGN` lives in the run's process and dies with it, so a generator running in a
    # later process — which is every site generator — could only see the final book size and
    # not the reason it is that size. A curve flattened by our wall clock and a supplier that
    # ran out of money look identical on a chart, and the director asked for the difference
    # surfaced rather than left to be inferred (2026-08-24: "a growth curve that's an artefact
    # of our engine is an inconsistency, not a result").
    #
    # Write failures are swallowed on purpose: this is a REPORT of the run, not an input to it,
    # and a full disk must not stop a book being assembled.
    try:
        record = {
            "generated_by": "simulation.live_population._resolve_campaign",
            "by_year": outcome["by_year"],
            "notes": outcome["notes"],
            "customer_years_committed": outcome["customer_years_committed"],
            "customer_year_budget": outcome["customer_year_budget"],
            # THE SHARE OF ITS OWN WINS THIS RUN COULD SETTLE, and it is persisted for the same
            # reason `by_year` is: the site generator runs in a later process, and without this
            # it can see the book is small but not that the book is a SAMPLE. Omitting it makes
            # `generate_book_growth_data` fail closed and publish "cannot be read from it",
            # which is right but is not the answer.
            "settlement_sample_rate": outcome["settlement_sample_rate"],
            # HOW THE SAMPLE WAS TAKEN, persisted for exactly the reason the rate is: the site
            # generator runs in a later process and would otherwise have to INFER the selection
            # from the rate. It cannot -- both selections produce a rate below one -- so a page
            # left to infer it would go on asserting the book is uniform after it stopped being.
            "settlement_selection": outcome.get("settlement_selection", "uniform_count"),
            "customer_years_all_wins_would_cost": outcome[
                "customer_years_all_wins_would_cost"],
            "wins": len(outcome["winners"]),
            "quotes": len(outcome["spend"]),
            "quotes_withheld": len(outcome.get("quotes_withheld", [])),
            "first_term_quote": FIRST_TERM_QUOTE_STATE["state"],
            "spend_gbp": round(sum(r["amount_gbp"] for r in outcome["spend"]), 2),
        }
        # A TEST'S CAMPAIGN IS NOT THE CAMPAIGN OF RECORD (2026-08-31). This is written on every
        # population draw, and 67-plus test modules draw a population -- so
        # `docs/observability/book_growth_campaign.json` was being overwritten with a fixture's
        # wins, quotes and spend on nearly every run. Measured when `docs/observability` became a
        # protected surface: **40 of the 84 refusals across the whole suite were this one write**,
        # the largest single source, in tests that were not about acquisition at all.
        #
        # `tools/generate_book_growth_data` reads this file to publish the book-growth page, so a
        # fixture reaching it is a published figure measured on a test population -- the same shape
        # as the 2026-08-17 coupled-gap-ledger incident that earned `live_ledger_guard`.
        #
        # NO-OP, NOT RAISE: this sits inside a `try/except OSError: pass` whose whole point is that
        # recording the campaign must never break a draw, and every one of those 67 modules would
        # have to grow a fixture to satisfy a refusal it does not care about.
        from background.live_ledger_guard import in_test_process, is_live_record_path

        if persist and not (in_test_process() and is_live_record_path(_CAMPAIGN_RECORD)):
            _CAMPAIGN_RECORD.parent.mkdir(parents=True, exist_ok=True)
            _CAMPAIGN_RECORD.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    except OSError:
        pass
    return outcome


#: The gas leg's metering conversion constants, taken from what the seed book already
#: carries: every domestic gas customer in `saas/customers.py` (C1g..C4g) has
#: `cv_factor = 39.5` and `cf = 1.02264` -- the GB standard calorific value and volume
#: correction. Read off the roster rather than invented, and constant there, so a drawn leg
#: that used anything else would be a different kind of meter for no stated reason.
#: EVIDENCE RANGE. The calorific value is not one GB number: each LDZ's daily CV is the
#: flow-weighted average of its input points, and a supplier bills at it subject to capping at the
#: lowest LDZ average + 1 MJ/m3 (Gas (Calculation of Thermal Energy) Regulations 1996, SI 1996/439
#: as amended; UNC OAD Section F). 39.5 MJ/m3 is one representative point inside that daily band.
#: GAP: the 2016-2025 LDZ daily CV range is published by National Gas and not transcribed here.
#: It moves every gas kWh one for one (one-at-a-time sensitivity, 19 Oct 2026).
GAS_CV_FACTOR = 39.5
#: The statutory standard volume correction factor for a meter under 732,000 kWh a year,
#: Gas (Calculation of Thermal Energy) Regulations 1996 (SI 1996/439 as amended,
#: https://www.legislation.gov.uk/uksi/1996/439), assuming standard temperature, pressure and altitude.
GAS_CORRECTION_FACTOR = 1.02264


def _gas_leg_for(prospect, elec: dict) -> dict | None:
    """The gas half of a dual-fuel win, or None for a home with no gas meter.

    WHY THIS EXISTS (2026-08-26, director: *"The funnel only ever wins electricity, never
    dual fuel. Real suppliers win both together far more often than not, and dual fuel
    changes cost-to-serve, churn and lifetime value -- so a single-fuel-only book quietly
    distorts every per-customer number we've been arguing about."*)

    `net_new_acquisition.ELECTRICITY_ONLY` names the blocker precisely and declines to
    guess past it: *"a gas account's record carries `aq_kwh` and the drawn saas-shaped dict
    does not, so `run_phase2b.TOTAL_GAS_AQ` raises `KeyError` on the first won gas
    prospect ... Deriving an `aq_kwh` for a won gas account means inventing an annual
    quantity for a home whose gas consumption nothing has yet modelled, and an invented
    quantity feeding straight into the run's total gas position is worse than a book that
    grows on one fuel."*

    THAT REASONING WAS RIGHT AND ITS PREMISE HAS SINCE EXPIRED. The quantity is no longer
    invented: `population_draw.TDCV_BANDS_KWH["gas"]` carries Ofgem's Typical Domestic
    Consumption Values per band, already duplicated SIM-side under the regulation-commons
    duplication convention, and the prospect already drew a `consumption_band`. So the gas
    AQ comes from the same published table, for the same band, by the same uniform draw the
    electricity EAC uses -- not from a number anybody chose.

    WHETHER a home CAN take gas is `DrawnPremise.commodity`, which reads the dwelling's own drawn
    `heating_system`. Whether it takes both fuels FROM US is the caller's fuel coin
    (`population_draw.fuel_arrangement`, P(dual | gas meter) 0.90). Until 2026-10-19 the campaign
    skipped that coin and every won gas home was dual -- "far more often than not" built as
    "always" (fuel-split page §5a).

    ITS OWN RNG SUBSTREAM (C-S2). The AQ is drawn from a substream salted with this
    customer's id, so adding the gas leg leaves every other drawn attribute of every other
    prospect byte-identical -- the property `population_draw._substream` exists to give and
    the reason a new draw can be added to a shipped population at all.

    The id convention is the seed book's: `C1` bills with `C1g`, and
    `saas.customer_reaction._billing_account_id` unifies them by stripping the trailing `g`.
    A dual-fuel household is ONE billing account with two supply points, which is what makes
    this change reach cost-to-serve, churn and lifetime value rather than just adding rows.
    """
    premise = getattr(prospect, "premise", None)
    if premise is None or getattr(premise, "commodity", None) != "gas":
        # NO PREMISE OR NO GAS METER, NO GAS LEG. `DrawnPremise.commodity` is "the fuel
        # whose register the supplier reads for heat", derived from the dwelling's own
        # drawn `heating_system` -- so a heat-pump home gets no gas account for the honest
        # reason that it has no gas meter, and a prospect drawn without a premise (the
        # pre-PB2 path, `premise_joint=None`) gets none because nothing has said what kind
        # of home it is. Neither is a share anybody tuned.
        return None
    aq = _gas_aq_kwh(elec["customer_id"], elec.get("consumption_band"))
    if aq is None:
        return None
    return {
        **{k: v for k, v in elec.items() if k not in ("eac_kwh", "tariff_type")},
        "customer_id": f"{elec['customer_id']}g",
        "commodity": "gas",
        "aq_kwh": aq,
        "cv_factor": GAS_CV_FACTOR,
        "cf": GAS_CORRECTION_FACTOR,
    }


def _gas_aq_kwh(customer_id: str, band) -> float | None:
    """Annual quantity for a gas supply point, from Ofgem's published TDCV for its band.

    EXTRACTED so the two places a gas account can enter the book cannot disagree about where
    its AQ comes from: the dual-fuel leg of a won home (`_gas_leg_for`) and a drawn founder
    that IS a gas account (`_drawn_founders`). The second arrived with the director's founder
    book and went straight into `run_phase2b.TOTAL_GAS_AQ` as a `KeyError` -- the identical
    failure `net_new_acquisition.ELECTRICITY_ONLY` had already named and declined to guess
    past. One accessor rather than two call sites is what stops the next one guessing.

    NAMED FAIL-CLOSED, and it is the whole point: a band the published table has no row for
    gets None, never a defaulted quantity. An invented AQ feeding the run's total gas position
    is exactly what `ELECTRICITY_ONLY` refused, and it would be worse arriving silently from a
    fallback than it was arriving not at all.
    """
    from simulation.population_draw import TDCV_BANDS_KWH, _substream

    bands = TDCV_BANDS_KWH.get("gas") or {}
    if band not in bands:
        return None
    low, high = bands[band]
    rng = _substream(_DEFAULT_BASE_SEED, f"gas_leg_aq:{customer_id}")
    return round(rng.uniform(low, high), 1)


def _won_customer_dicts(outcome: dict) -> List[dict]:
    """Winners as saas-shaped OBSERVABLES, stamped with the date they were actually won.

    `acquisition_date` moves from "the day this home was in the market" to "the day the
    contract started", because that is what the field means to every downstream consumer and
    a prospect that was quoted in March and won in April did not acquire in March.

    THE FUEL IS THE HOME'S (2026-10-19), from the coin the founders and the trickle draw through
    (`_won_fuel_arrangement`). A dual home gets its gas leg immediately after its electricity one
    (`_gas_leg_for`); a split home is one account, electricity or gas, under the home's own id. Until
    then every won gas home was dual, which no published book is (fuel-split page §5a).
    """
    seed = outcome.get("base_seed", _DEFAULT_BASE_SEED)
    quoted = (outcome.get("quoted_strikes") or {}) if CONTRACT_THE_FIRST_TERM_AT_THE_QUOTED_STRIKE else {}
    won: List[dict] = []
    for prospect, won_on in outcome["winners"]:
        elec = {**prospect.to_customer_dict(),
                "acquisition_date": won_on.isoformat(),
                "acquisition_type": "net_new_won"}
        arrangement = _won_fuel_arrangement(prospect, seed)
        gas = _gas_leg_for(prospect, elec) if arrangement != "electricity" else None
        gas_quote = quoted.get(f"{prospect.customer_id}g")
        if gas is not None and gas_quote is not None:
            # The gas strike the household was shown on the same quote (§14), set on the gas leg
            # `_gas_leg_for` built, which copied `elec` before any strike went on it.
            gas = {**gas, QUOTED_FIRST_TERM_RATE_KEY: gas_quote}
        if arrangement == "gas" and gas is not None:
            # The gas account IS the home's account, as a gas-only founder's is: no `g` suffix,
            # because there is no electricity account here for it to be the second leg of.
            won.append({**gas, "customer_id": elec["customer_id"]})
            continue
        # A gas coin whose band the published table cannot price keeps the electricity leg the
        # campaign quoted, the same fail-closed answer `_gas_leg_for` gives a dual home.
        # THE STRIKE THE HOUSEHOLD WAS SHOWN goes on that leg, set after `_gas_leg_for` has copied
        # it, so the gas leg carries its own gas strike and never the electricity one.
        if prospect.customer_id in quoted:
            elec = {**elec, QUOTED_FIRST_TERM_RATE_KEY: quoted[prospect.customer_id]}
        won.append(elec)
        if gas is not None:
            won.append(gas)
    return won


def _won_fuel_arrangement(prospect, seed: int) -> str:
    """"dual", "electricity" or "gas": what a won home takes from us, by the founders' own coin.

    The prospect was drawn as electricity (`net_new_acquisition.ELECTRICITY_ONLY`) because the draw
    needs a fuel to draw an EAC, so its `fuel_arrangement` is None. The win reads no fuel -- the
    funnel decides on credit, price differential and elasticity -- so the arrangement is drawn here,
    on the won home's own premise, with `population_draw.fuel_arrangement`'s P(dual | gas meter) and
    its even split of the remainder. One accessor, read by the book (`_won_customer_dicts`) and the
    premise register (`_live_homes`), so the two cannot disagree about which won homes have a `g`.
    """
    from simulation.population_draw import fuel_arrangement

    return fuel_arrangement(getattr(prospect, "premise", None), prospect.customer_id, seed)


def campaign_quotes_paid_for(base_seed: Optional[int] = None) -> List[dict]:
    """Every quote the growth campaign PAID FOR this run — won and lost alike.

    PB3 exit (c), the "costs a penny" clause, 2026-08-25. Until now this list existed and
    nothing spent it. `_resolve_campaign` summed it into `book_growth_campaign.json` as a
    reported total and `LAST_CAMPAIGN` held it in the run's own process, and neither is an
    account: `run_phase2b`'s `acquisition_spend_events` — the list that actually reaches
    `company.finance.accounting_close.close_the_books` and therefore the P&L — was appended
    to at exactly two sites, both inside the CHURN branch of the replacement path. Measured
    at HEAD on the shipped configuration: the campaign issued **1,295 quotes and spent
    £157,155**, the published ledger reported **£5,587.50** of acquisition spend, and the
    annual report carried **43** acquisition_spend_events. 96.4% of what this supplier spent
    winning customers was absent from its own accounts.

    That is not a reporting gap, it is the atom's own mechanism missing. The ruling names
    three — "churn, acquisition cost, and the competitor field" — and a growth curve whose
    cost is booked to a JSON file cannot be lost on price, because losing costs nothing.
    The activation record for this very campaign told the director *"Growth costs money. 245
    quotes were paid for and 231 lost"*; in the accounts they were not.

    ROWS, NOT EVENTS. This returns the campaign's own rows and stops there. `run_phase2b`
    books them through `company.interfaces.growth_desk.book_acquisition_spend`, the same door
    the replacement path uses, because what an attempt COST is company accounting and the
    world has no view of it — the wall `run_acquisition_funnel` states in its own docstring.
    A `make_acquisition_spend_event` call in this module would be the world writing the
    supplier's ledger.

    Deterministic in the seed and memoised with the campaign, so this costs nothing beyond
    the resolution `live_population()` has already paid for.
    """
    seed = run_base_seed() if base_seed is None else base_seed
    return list(_campaign(_pre_growth_book(seed), seed)["spend"])


def settlement_weights_by_household(base_seed: Optional[int] = None) -> dict:
    """The commercial wins each settled campaign household stands for, by household id.

    A FACT ABOUT OUR SAMPLE, NOT ABOUT THE WORLD, and it never reaches `company/`: it is read
    only by the harness's run stamp (`tools/run_annual_report.represented_book`). Without it a
    run's account counts and net are the SETTLED sample's, which this machine's customer-year
    ceiling holds at roughly one size whatever the campaign wins -- so a pair that moves the
    quote could not show customers falling (losses record, 2026-12-02, sections 2-3).

    MEMO ONLY: this never resolves a campaign. A process that has not resolved this seed's
    campaign gets `weights: None` with the reason, never a guess and never a 12-second resolve
    inside a report stamp. With the growth mandate off there are no campaign accounts and the
    empty map is the true answer.
    """
    seed = run_base_seed() if base_seed is None else base_seed
    if not growth_mandate_active():
        return {"weights": {}, "selection": None, "sample_rate": None,
                "reason": "growth mandate off: no campaign accounts to weight"}
    outcome = _CAMPAIGN_MEMO.get(_campaign_key(seed))
    if outcome is None:
        return {"weights": None, "selection": None, "sample_rate": None,
                "reason": f"no campaign resolved for seed {seed} in this process"}
    ids = [prospect.customer_id for prospect, _ in outcome["winners"]]
    weights = outcome.get("settlement_weights") or []
    if len(weights) != len(ids):
        return {"weights": None, "selection": outcome.get("settlement_selection"),
                "sample_rate": outcome.get("settlement_sample_rate"),
                "reason": f"{len(weights)} weights for {len(ids)} settled households"}
    return {"weights": {i: float(w) for i, w in zip(ids, weights)},
            "selection": outcome.get("settlement_selection"),
            "sample_rate": outcome.get("settlement_sample_rate"), "reason": None}


#: The campaign's own record of the run just assembled — per-year quotes, wins, spend and
#: the BINDING reason. Published rather than discarded because the growth curve is
#: meaningless without it: a flat year is a supplier that lost, a supplier that could not
#: afford to try, or this machine refusing to settle the wins, and those are three different
#: facts that look identical on a chart.
LAST_CAMPAIGN: dict = {}


# ---------------------------------------------------------------------------
# THE WORLD'S DWELLING FOR A DRAWN HOME (B12) — SIM TRUTH, NOT A SEAM OUTPUT
# ---------------------------------------------------------------------------
# `live_population()` above returns OBSERVABLES: it is what the company is handed.
# The three accessors below return the world's GROUND TRUTH about the drawn homes —
# property type, build era, EPC band, bedrooms, heating — and they are therefore NOT
# part of that seam. They exist for WORLD consumers only (`simulation.run_phase2b`'s
# property records and household register), and no `company/**` or `saas/**` module
# may call them; `test_the_worlds_dwelling_never_crosses_the_wall` enumerates the
# importers and fails if one appears.
#
# Why the world needs them at all: before B12 the world had no dwelling of its own
# for a drawn home, so `saas.property_model` filled the record from the SUPPLIER's
# modal-band approximation and the company's confidence-0.10 guess scored 100% on
# the drawn cohort — the half of the book that grows.
def live_premises(base_seed: Optional[int] = None) -> dict:
    """{customer_id: DrawnPremise} for the drawn DOMESTIC cohort; {} when off.

    Deterministic in the seed, so this is the SAME cohort `live_population()` returns
    — it re-draws rather than caching, exactly as `live_population()` does.
    """
    return {cid: premise for cid, (premise, _area) in _live_homes(base_seed).items()}


def _live_homes(base_seed: Optional[int] = None) -> dict:
    """{customer_id: (DrawnPremise, output area)} -- `live_premises`, with each home's area.

    THE PREMISE AND THE ADDRESS ARE DRAWN ON DIFFERENT OBJECTS, so they are joined HERE, at the one
    seam that holds both (W2_19). The premise comes from the stock and the output area from the
    siting draw on the account (`SyntheticCustomer.output_area`). `live_dwellings` and
    `live_drawn_households` both read this walk, so the property record and the household the
    fabric path traces cannot be given different areas, and so cannot be given different
    headcounts.
    """
    if not draw_population_enabled():
        return {}
    # The RUN's seed, never the module default: under `SE_POPULATION_SEED` the book is drawn at
    # another seed, and a default-seed register misses its founders -- every seeded C30 arm died
    # on `DwellingNotDrawn` (2026-10-24) because `run_phase2b` calls this with no argument.
    seed = run_base_seed() if base_seed is None else base_seed
    premises = {
        sc.customer_id: (sc.premise, sc.output_area)
        for sc in _drawn_trickle(seed)
        if sc.premise is not None
    }
    # A DUAL ARRIVAL'S GAS LEG IS THE SAME HOME (2026-10-17), as a won home's is below.
    for sc in _drawn_trickle(seed):
        if sc.premise is not None and getattr(sc, "fuel_arrangement", None) == "dual":
            premises[f"{sc.customer_id}g"] = (sc.premise, sc.output_area)
    # A FOUNDER IS STILL A HOME, for the identical reason the won homes below are: the
    # director's founder book puts drawn accounts on the supplied book, and a supplied
    # customer the world drew no dwelling for makes `build_properties` raise
    # `DwellingNotDrawn` -- correctly, since the alternative is `saas.property_model`
    # approximating the world's ground truth from the supplier's own modal band. Found by
    # running the sim, which stopped on `SYN-2016-001`. Same draw as the book itself, so the
    # register cannot hold a founder the book does not have or miss one it does.
    for record, premise in _drawn_founder_pairs(seed):
        if premise is not None:
            premises[record["customer_id"]] = (premise, record["location"].get("output_area"))
    # A WON HOME IS STILL A HOME (B12). `dwelling_records.build_properties` raises
    # `DwellingNotDrawn` for any supplied customer the world drew no dwelling for, and it is
    # right to: the alternative is `saas.property_model` approximating the world's ground
    # truth from the supplier's own modal band, which is the exact defect B12 exists to stop.
    # A net-new win carries the dwelling drawn with it as a prospect, so it belongs in this
    # register on the same terms as the trickle -- found by running the full sim, which
    # stopped on `PROS-2016-0003`.
    for prospect, _won_on in _campaign(_pre_growth_book(seed), seed)["winners"]:
        if prospect.premise is None:
            continue
        premises[prospect.customer_id] = (prospect.premise, prospect.output_area)
        # THE GAS LEG IS THE SAME HOME (2026-08-26, dual fuel). A dual-fuel household is one
        # dwelling with two supply points, so `PROS-x` and `PROS-xg` share a premise -- and
        # they must SHARE it rather than the gas leg having none, for the reason the comment
        # above gives: `build_properties` raises `DwellingNotDrawn` for a supplied customer
        # the world drew no dwelling for, and the alternative to raising is the supplier's
        # modal band filling one in, which is the defect B12 exists to stop. Registering the
        # same premise object under both ids is the honest answer: it IS the same house.
        if _won_fuel_arrangement(prospect, seed) == "dual":
            premises[f"{prospect.customer_id}g"] = (prospect.premise, prospect.output_area)
    return premises


def live_dwellings(base_seed: Optional[int] = None) -> dict:
    """{customer_id: dwelling record} for the drawn cohort, in the property record's
    plain-dict vocabulary — what `saas.property_model.build_properties()` takes."""
    from simulation.premise_population import dwelling_record

    return {
        cid: {**dwelling_record(premise), "output_area": area}
        for cid, (premise, area) in _live_homes(base_seed).items()
    }


def live_drawn_households(base_seed: Optional[int] = None) -> dict:
    """{customer_id: Household} for the drawn cohort — what
    `simulation.household.build_household_register()` takes.

    RELABELLED to the customer id, and this line is PB2 step 3 paying a debt it
    created rather than a convenience. `premise_population.draw_premise` builds its
    household with `customer_id=premise_id`, which was harmless while the two were
    the same string — that sameness WAS the false join key. Now that an account sits
    at `PSTK-2021-0401`, handing that household on unlabelled makes
    `make_household`'s "one home, one id" guard raise on every drawn account in the
    book: a control that was correct, and whose correctness rested entirely on the
    defect next door.

    The guard is kept, not weakened. What changes is that the label now says what
    the field is named after — the customer this household belongs to — and the
    binding is made HERE, at the one seam that holds both the account and the
    premise it was won at. The cross-path property the guard cannot see from inside
    `make_household` (that `live_premises` and `live_population` agree on which
    accounts exist at all, the drift the campaign memo already paid for once) is
    asserted directly in `test_live_population_seam.py` instead of inferred from an
    id collision.
    """
    import dataclasses

    return {
        cid: dataclasses.replace(premise.household, customer_id=cid, output_area=area)
        for cid, (premise, area) in _live_homes(base_seed).items()
    }


#: Where the campaign's own record of a run lands, for generators in later processes.
_CAMPAIGN_RECORD = (
    Path(__file__).resolve().parent.parent
    / "docs" / "observability" / "book_growth_campaign.json"
)

_FOUNDING_CAPITAL_CURRICULUM = (
    Path(__file__).resolve().parent.parent
    / "docs" / "design" / "curriculum" / "founding_capital.json"
)


def founding_capital_gbp(*, fallback: float) -> float:
    """The company's opening capital. Curriculum, the director's (R13).

    LIVES HERE rather than in `run_phase2b` because this module is already the place a run's
    opening position is decided -- it assembles the book the old formula was computed FROM --
    and because `run_phase2b` imports this at module scope, so the reverse would be a cycle.

    `fallback` is the caller's own pre-existing expression, evaluated by the caller and passed
    in. That shape is deliberate: an unreadable or `null` curriculum file returns the number
    the run would have had anyway, so this can never zero a balance sheet by failing. A
    company with no capital is not a conservative default; it is a company that cannot trade.
    """
    env = os.environ.get("SE_FOUNDING_CAPITAL_GBP", "").strip()
    if env:
        try:
            return float(env)
        except ValueError:
            return fallback
    try:
        with open(_FOUNDING_CAPITAL_CURRICULUM) as fh:
            value = json.load(fh)["founding_capital_gbp"]["value"]
        if isinstance(value, (int, float)) and value > 0:
            return float(value)
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return fallback

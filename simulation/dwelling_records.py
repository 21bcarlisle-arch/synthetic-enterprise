"""The WORLD's dwelling and household record for each supplied property (B12).

This module is the world side of the `B12_the_dwelling_is_the_worlds_and_the_
company_only_discovers_it` split, executed 2026-08-18 (KNIFE3 step 35). It exists
because `simulation/run_phase2b.py` used to reach across the epistemic wall into
`saas/property_model.py` for `build_properties` — the one live `owed` crossing under
B12. What a house physically IS (its type, its EPC band, its bedrooms, who lives in
it, what it is heated by, whether it has an EV or solar panels) is a fact about the
WORLD. The supplier discovers those facts; it does not author them.

WHAT MOVED HERE AND WHY IT IS NOT A `git mv`. `saas/property_model.py` has four
company-side importers, so the FILE cannot move (that would create `company -> sim`
edges in the other direction). But the crossing is not the file — it is one edge
whose payload is four names, and not one of those four importers imports any of
them (measured by AST closure, §3ac of the disposition register). The two sides
share exactly one name once the supplier's approximation subtree is excluded, so
the cut is a SPLIT along the ownership line, not a move.

WHAT DELIBERATELY DID NOT MOVE. `_derive_syn_property_fields` and its `_SYN_*` band
tables stay in `saas/property_model.py`. They are the SUPPLIER'S APPROXIMATION of a
dwelling it has not observed, derived from the observable `consumption_band`. B12
clause (ii) requires the world to draw its dwelling "with no call into any `saas.*`
approximation", so the world-side builder below has no such fallback at all: a drawn
customer with no world dwelling is an internal inconsistency in the world, and it
RAISES rather than guessing.

**THIS REVERSES A DELIBERATE CHOICE OF A PREVIOUS STEP, IN THOSE WORDS.** Step 31
(§3z) chose the `saas_approximation` fallback to be "deliberately silent-but-labelled
rather than" raising, pinned at `tests/simulation/
test_the_worlds_dwelling_is_drawn_not_believed.py`:299. That choice was correct while
ONE function served both sides — a shared builder cannot raise on the supplier's
behalf. The split is what makes the two behaviours separable: the world raises
because it must know its own draw, and the supplier keeps guessing because guessing
is its job. The labelled-fallback branch is not deleted; it stays saas-side where the
label means something.

THE ASSET TABLE'S OWNERSHIP, which §3ac left as the one open residual. It is ruled
WORLD-side and lives here. Whether a house has an EV, solar panels or a smart meter
is physical. The supplier's own knowledge of it is a different quantity that is
allowed to be wrong, and it is separately authored at
`saas.property_model.KNOWN_SMART_METER_BY_CUSTOMER` — the supplier's METER-FLEET
record, which a real supplier genuinely does hold because it installed the meters.
That record covers `smart_meter` ONLY, and smart-meter status is the one asset field
`company/crm/property_discovery.py` does NOT list in `_NEVER_KNOWN_AT_SIGNUP_FIELDS`
(`epc_rating`, `floor_area_m2`, `has_solar_pv`, `electric_vehicle` are the scored
discoveries). So the duplicated literal is confined to the single field that is not
a scored belief, which is why this is not B3's refused duplicate-the-constant move:
no belief the harness scores is made right by construction. Independence is proven by
mutation in both directions in
`tests/simulation/test_the_dwelling_record_is_the_worlds.py`, never by a test pinning
the two tables equal.

This module imports nothing from `saas/` or `company/` and must not.
"""
import random as _random

PROPERTY_TYPE_BY_HOME_TYPE = {
    "urban_flat": "flat",
    "suburban_semi": "semi",
    "tenement_flat": "flat",
    "rural_detached": "detached",
}

DEFAULT_PROPERTY_TYPE = "other"

# Seed estimates — one of single/family/elderly per authored resi customer,
# chosen for occupancy-pattern diversity pending real archetype data.
OCCUPANCY_PATTERN_BY_CUSTOMER = {
    "C1": "single",
    "C2": "family",
    "C3": "elderly",
    "C4": "family",
    "C7": "single",
    "C8": "family",
    "C9": "elderly",
}
DEFAULT_OCCUPANCY_PATTERN = "single"

# --- W2_13: people-count and composition -----------------------------------
# `occupancy_pattern` above is a 3-way CATEGORY. `simulation.demand_model`
# (W2_13) keys both its occupancy responses — volume and daytime shape — on a
# PEOPLE COUNT, with the category kept only as the fallback for a household
# whose headcount is unknown. So the dwelling record carries one.
#
# For the seven authored static customers the headcount is set explicitly and
# consistently with the authored `occupancy_pattern` (a "single" household of
# four people would be incoherent). These are SEED ESTIMATES of exactly the
# same status as the occupancy patterns beside them — no real data.
PEOPLE_COUNT_BY_CUSTOMER = {
    "C1": 1,  # single
    "C2": 4,  # family
    "C3": 2,  # elderly couple
    "C4": 3,  # family
    "C7": 1,  # single
    "C8": 4,  # family
    "C9": 1,  # elderly, living alone
}

# Every other customer (the acquired/SYN cohort) draws a headcount from the
# real population distribution: ONS Census 2021 table TS017 "Household size",
# England — 1p 30.1%, 2p 34.0%, 3p 16.0%, 4p 12.9%, 5+p 7.0% (mean 2.37
# persons/household), the same anchor `simulation.household_segments.
# OCCUPANCY_POPULATION_SHARE` and `simulation.demand_model.
# HOUSEHOLD_SIZE_POPULATION_SHARE` use. Held as a literal here rather than
# imported for the reason `demand_model` states over its own copy — so this
# builder cannot be silently re-levelled by an unrelated edit to the segment
# bands — and `tests/simulation/test_the_dwelling_record_is_the_worlds.py`
# asserts the copies agree.
#: ONS Census 2021 TS017, England and Wales, with the 5+ band SPLIT rather than collapsed.
#:
#: IT USED TO END `(5, 0.070)` — the whole 5-or-more band landing on exactly five people. That is
#: right about the BAND (7.0% of households) and wrong about the households in it: it makes a
#: six-person home impossible and caps the tail at five. Measured over 20,000 draws it costs
#: **0.042 people on the mean** (2.3167 against 2.3584 for the split version, ONS 2.37), and every
#: pence of that sits in the largest homes — the ones with the most demand to get wrong.
#:
#: The split shares are PUBLISHED and were already written down in this repository, in
#: `household_physical_layer._WITHIN_BAND_SHARES`: 5/6/7/8+ at 4.5/1.5/0.5/0.4%. Nothing is
#: invented here; the table moved to the leaf so there is ONE copy, because the two copies
#: disagreeing is how the world came to hold two headcounts for one house (2026-09-17).
#: 8 stands for "8 or more", which is how TS017 publishes its final band.
#:
#: THE TAIL IS RENORMALISED INTO THE BAND, and skipping that was a real error caught by
#: `test_the_household_size_anchor_agrees_across_its_copies`. The published within-band figures
#: sum to 6.9% while the published BAND is 7.0% -- a rounding gap in the source. Writing them in
#: raw left the whole table summing to 0.999, so one roll in a thousand fell off the end into the
#: float-rounding fallback, and the 5+ band was 0.1pp light against the same statistic held in
#: `demand_model.HOUSEHOLD_SIZE_POPULATION_SHARE`. Renormalising is the operation
#: `household_physical_layer` already described as "only the renormalisation within band is done
#: here, so no headcount number is invented" -- the band totals stay exactly published.
_FIVE_PLUS_BAND_SHARE = 0.070
_FIVE_PLUS_RAW = ((5, 0.045), (6, 0.015), (7, 0.005), (8, 0.004))
_FIVE_PLUS_RAW_TOTAL = sum(share for _, share in _FIVE_PLUS_RAW)

HOUSEHOLD_SIZE_SHARE_ONS_TS017 = [
    (1, 0.301), (2, 0.340), (3, 0.160), (4, 0.129),
] + [(size, share * _FIVE_PLUS_BAND_SHARE / _FIVE_PLUS_RAW_TOTAL)
     for size, share in _FIVE_PLUS_RAW]
assert abs(sum(share for _, share in HOUSEHOLD_SIZE_SHARE_ONS_TS017) - 1.0) < 1e-9

# R10 GAP (a) — the adults/children split. NEED's consumption gradient is
# keyed on ADULTS ONLY and no located table cross-tabulates adults against
# children, so there is no anchor for how many children a household of a given
# size contains, nor for a child's marginal consumption. This module therefore
# does NOT fabricate a children distribution: `children_count` defaults to 0
# (an all-adult reading of the headcount, which is exactly the basis NEED
# publishes on) and the aggregate stays where NEED puts it. The MECHANISM for
# children exists and is exercised in `simulation.demand_model`
# (`child_adult_equivalence`, sampled per household from a range, never a
# point estimate) for callers that do know a composition — the gap is the
# population-level split, not the response.
#
# THE REFERENCE POPULATION THIS FIELD OWED NOW EXISTS (2026-09-23).
# `demand_model.CHILDREN_WITHIN_SIZE_REFERENCE` is sourced from ONS Census
# 2021, so the aggregate functions no longer refuse a book that declares
# children: they centre it on that population. The 1.5% cut measured on the
# live 144 homes was 1.3 points centre and 0.2 points children — against the
# sourced centre that book read 1.01601 carrying the OLD uniform children and
# 1.01799 read as all adults. (It now reads 1.01321, drawing this field: see
# below. Both of those figures are measurements of a book this field no longer
# describes, and they are kept because the repair was designed against them.)
#
# AND THE DRAW THAT BLOCKED IT NEXT IS CLOSED TOO (2026-09-23, same day).
# `children_count_for` below draws from that reference's conditional and both
# paths read it, so this constant is no longer the field's ANSWER — it is the
# FALLBACK that function returns when the reference is withdrawn, and 0 stays
# the honest all-adult reading NEED itself publishes on rather than a
# placeholder. Withdrawing the source therefore restores exactly the world
# this constant used to describe, instead of inventing a third one.
DEFAULT_CHILDREN_COUNT = 0


#: W2_19, 2026-12-12. Off: a home's headcount is its area's TS017 prior times NATIONAL RM136
#: P(bedrooms | size), which assumes bedrooms are independent of area given size. RM136 by output
#: area shows that costs 5.7 of 26.5 points of explained variance. On: the headcount is read from
#: the area's own RM136 column for this many bedrooms. A world change, so it waits its turn in
#: SEAT_RECORD_THE_DEFAULT_OFF_SWITCHES_AND_THE_ORDER_THEY_FLIP_IN_2026-11-24 before a book moves.
HEADCOUNT_FROM_THE_AREAS_OWN_HOUSE_TABLE = False


def people_count_for_area(customer_id: str, output_area: str | None, *, bedrooms: int | None) -> int:
    """Household size drawn from THIS ADDRESS's own published distribution where one exists.

    `W2_19`'s physical layer, and the people ruling's frame: *"layer one is the household you would
    EXPECT given the postcode and the house (published at small-area level, therefore guessable by
    the company from an address); layer two is how this household DEVIATES from that."* The
    national draw below is layer one collapsed to a single number for the whole country -- every
    address expecting the same household.

    AND THE HONEST SIZE OF WHAT THIS BUYS IS SMALL, which is the finding rather than a caveat.
    Measured across all 24,783,116 households of England and Wales, an output area explains **9%**
    of the variance in household size; 91% is within-area and no address can predict it. So this
    makes the world's occupancy correctly conditioned and it does NOT make occupancy inferable --
    a supplier still has to meter it. Wiring it is right; expecting it to move demand much is not.

    Falls back to the national distribution when the caller has no address or the area is not in
    the census, and the fallback is VISIBLE to the caller through `people_count_source` rather than
    silent, because a national draw wearing a local draw's name is exactly the independent-draw
    defect this replaces.

    GIVEN THE DWELLING TOO, since 2026-10-09. `bedrooms` is REQUIRED, and keyword-only, so a caller
    cannot leave the home's size out by accident. A forgotten argument is a second headcount for
    one home, and that is the defect this function exists to close. The area's TS017 distribution
    is the prior; Census 2021 RM136's P(bedrooms | household size) moves it
    (`tools.dwelling_size_joint.condition_sizes_on_bedrooms`). Before this a six-bed home was
    single as often as a one-bed, where RM136 gives 11% against 74%. `None` is an honest "the
    caller has no dwelling", and it draws exactly the unconditioned distribution it drew before.
    That makes it the control arm, not a fallback that looks like an answer.
    """
    # AN AUTHORED HEADCOUNT OUTRANKS EVERY DRAW, and it is checked HERE rather than at the one
    # call site that used to know about it (2026-09-17). `build_properties` read
    # `PEOPLE_COUNT_BY_CUSTOMER.get(cid) or _derive_people_count(cid)` inline, so the seven
    # authored homes were right in the property record and drawn in every other reader -- the
    # last seven of the 102 homes whose two paths disagreed about who lives there. A precedence
    # written at one call site is a precedence the next caller does not inherit.
    authored = PEOPLE_COUNT_BY_CUSTOMER.get(customer_id)
    if authored:
        return int(authored)
    if people_count_source(output_area) == "national":
        return _derive_people_count(customer_id, bedrooms=bedrooms)
    from tools.people_physical_layer import committed_size_distribution_by_area, draw_size
    rng = _random.Random(f"people_count_{customer_id}")
    if bedrooms is None:
        return draw_size(output_area, rng, committed_size_distribution_by_area())
    from tools.dwelling_size_joint import condition_sizes_on_bedrooms
    counts = committed_size_distribution_by_area()[output_area]
    if HEADCOUNT_FROM_THE_AREAS_OWN_HOUSE_TABLE:
        from tools.dwelling_size_joint import committed_rm136_by_area, sizes_given_bedrooms_in_area
        own = sizes_given_bedrooms_in_area(committed_rm136_by_area()[output_area], counts, bedrooms)
        # None: the area has no household with this many bedrooms (12.4% of areas have no
        # one-bed home, because the world's bedrooms are not yet drawn from the area). The
        # census has nothing to read there, so the national Bayes step below answers.
        if own is not None:
            return draw_size(output_area, rng, {output_area: own})
    return draw_size(output_area, rng,
                     {output_area: condition_sizes_on_bedrooms(counts, bedrooms)})


def composition_cuts_for(customer_id: str) -> tuple[bool, bool]:
    """`(pensioner_present, someone_employed)` for this home. ONE draw, wherever it is asked.

    THE DEFECT THIS CLOSES (measured 2026-09-23). `demand_model._daytime_occupancy_rate` is keyed
    on three EFUS cuts — household size, pensioner presence, employment — and averages the ones it
    is given. The property record supplied the size cut only, so on the live book of 144 homes
    these two were absent from **all 144**, and every household of a given size took the same
    daytime rate. Meanwhile `premise_trace.behaviour_profile_for` drew both for ITSELF, on its own
    substreams, at 0.22 and 0.25-given-a-pensioner. One home, two answers — the exact shape
    `people_count_for_area` above was written to close, committed again in the next two fields
    along.

    AND UNLIKE `children_count`, THIS ABSENCE HAD NO STATED REASON. `DEFAULT_CHILDREN_COUNT`
    carries an explicit R10 GAP refusing to fabricate a distribution nobody publishes, and that
    refusal is right. These two are not that case: EFUS publishes the marginal share, in the same
    table as the rates the model already reads — it just publishes it as a headline that has to be
    inverted (`demand_model.PENSIONER_PRESENT_POPULATION_SHARE`). A silent absence read like a
    refusal and was not one.

    Deterministic per customer, on substreams named for what they draw, so neither can shift any
    other draw's sequence (C-S2) — the same convention as `_derive_people_count`. The two are
    drawn INDEPENDENTLY because EFUS's tables are one-way; the joint is a named gap, not an
    anchor, and `demand_model` states it at the shares.

    A BASELINE FIDELITY CHANGE, DECIDED BLIND TO P&L (R13), and the direction was not looked at
    before making it. The argument for it is fidelity alone: the world's record was silent on two
    cuts the published evidence measures and the demand model already reads. It is also
    AGGREGATE-NEUTRAL by construction — `demand_model._reference_daytime_rate` recentres on the
    cut-set supplied, so the book's mean daytime multiplier stays at 0.998 and what moves is WHICH
    households draw daytime load, not how much the book draws. Without that recentring the same
    change would have cut daytime demand 4.1%, which is the measurement in
    `docs/staging/PREREG_the_property_record_composition_fields.md`.

    NO AUTHORED OVERRIDE EXISTS YET, deliberately. `people_count_for_area` checks
    `PEOPLE_COUNT_BY_CUSTOMER` first because seven homes carry an authored headcount; no roster
    anywhere authors a pensioner or an employment status, so a lookup table invented here would be
    a precedence with nothing on either side of it. When one is authored, it is checked HERE, for
    the reason that function gives: a precedence written at one call site is a precedence the next
    caller does not inherit.
    """
    from simulation.demand_model import (
        PENSIONER_PRESENT_POPULATION_SHARE,
        SOMEONE_EMPLOYED_POPULATION_SHARE,
    )

    pensioner = _random.Random(f"pensioner_present_{customer_id}").random()
    employed = _random.Random(f"someone_employed_{customer_id}").random()
    return (pensioner < PENSIONER_PRESENT_POPULATION_SHARE,
            employed < SOMEONE_EMPLOYED_POPULATION_SHARE)


def children_count_for(customer_id: str, people_count: int) -> int:
    """Dependent children in THIS home. ONE draw, wherever it is asked.

    THE DEFECT THIS CLOSES (measured 2026-09-23, 20,000 synthetic ids).
    `premise_trace.behaviour_profile_for` drew this for itself as
    `randint(0, people_count - 1)` for households of 3+ and 0 below that, uncited, while this
    module's record answered `DEFAULT_CHILDREN_COUNT` on all 144 homes. One home, two answers —
    the third and last field of the segmentation set to carry that shape, after
    `people_count_for_area` and `composition_cuts_for`.

    AND THE UNIFORM DRAW DISAGREED WITH THE CENSUS IN BOTH DIRECTIONS, which is worth stating
    because the finding that unblocked this said it disagreed in one. It was SHORT at sizes 2, 4
    and 5 (a 2-person home could never have a child under the `>= 3` guard, against the Census's
    8.7%) and LONG at 3, 6, 7 and 8 (mean 2.98 children in a 7-person home against 2.32). It was
    also the wrong SHAPE: the Census conditional is strongly bimodal at size 4 — 61.4% of
    4-person households have exactly two children — where a uniform is flat by construction. So
    the remedy is the conditional itself and not a corrected point estimate.

    THE DRAW. Inverse-CDF over `demand_model.CHILDREN_WITHIN_SIZE_REFERENCE`'s conditional
    `P(children | size)` — the sourced ONS Census 2021 joint, whose derivation and the single
    assumption behind it are in `docs/market_research/children_within_household_size_census_2021.md`.
    Deterministic per customer on its own named substream (`children_count_<id>`) so it cannot
    shift any other draw's sequence (C-S2), exactly as `_derive_people_count` and
    `composition_cuts_for` are.

    THE TOP BAND IS THE SOURCE'S, NOT A CLAMP. The Census publishes "three or more" and this
    reference carries it AS three, so this function cannot return 4+ children where the uniform
    could. A 6-person household of 3 children and 3 adults is reachable; one of 5 children is
    not, and that is a stated property of the instrument rather than a bound chosen here.

    SIZES ABOVE THE REFERENCE'S TOP ROW read that top row's conditional, because 8 IS "8 or more"
    in the source — a 9-person household is inside the published band, not outside the table.

    FAILS TO THE STATED ALL-ADULT READING, LOUDLY IN THE DOCSTRING RATHER THAN SILENTLY IN THE
    RETURN. With no reference (the constant withdrawn, R10 GAP (a) re-opened) this returns
    `DEFAULT_CHILDREN_COUNT` — 0, the all-adult reading NEED itself publishes on. That is the
    honest answer to "we have no population", and it is the SAME answer the field gave before
    this function existed, so withdrawing the source restores the previous world rather than
    inventing a third one. It is a fallback with a reason, not a default that looks like one.

    A BASELINE FIDELITY CHANGE, DECIDED BLIND TO P&L (R13). The argument for it is fidelity
    alone: the world's record drew a household composition from an uncited uniform where the
    Census publishes the conditional.
    """
    from simulation.demand_model import CHILDREN_WITHIN_SIZE_REFERENCE

    people_count = max(1, int(people_count))
    if not CHILDREN_WITHIN_SIZE_REFERENCE:
        return DEFAULT_CHILDREN_COUNT

    size = min(people_count, max(n for n, _, _ in CHILDREN_WITHIN_SIZE_REFERENCE))
    conditional = sorted(
        (k, share) for n, k, share in CHILDREN_WITHIN_SIZE_REFERENCE if n == size and share > 0.0
    )
    total = sum(share for _, share in conditional)
    if not conditional or total <= 0.0:
        return DEFAULT_CHILDREN_COUNT

    roll = _random.Random(f"children_count_{customer_id}").random()
    cumulative = 0.0
    for k, share in conditional:
        cumulative += share / total
        if roll < cumulative:
            return min(k, people_count - 1)
    return min(conditional[-1][0], people_count - 1)  # float-rounding fallback


def people_count_source(output_area: str | None) -> str:
    """`"output_area"` or `"national"` -- which distribution a headcount actually came from.

    Reported so a reader can tell a conditioned population from a national one; the two are
    indistinguishable in the headcount itself and differ entirely in what they claim.
    """
    # NO `except` HERE ANY MORE (W2_19, 2026-09-27). The prior used to be read from `~/.cache`
    # behind a bare `except`, so a tree without the pull quietly drew every home nationally and the
    # same seed gave different headcounts on different machines. It was harmless only while no home
    # carried an area. The prior is now a committed frame and an absent one RAISES. The one honest
    # national answer is an area TS017 does not publish, which is every Scottish (S00) area:
    # TS017 is England and Wales only.
    if not output_area:
        return "national"
    from tools.people_physical_layer import committed_size_distribution_by_area
    return "output_area" if output_area in committed_size_distribution_by_area() else "national"


def _derive_people_count(customer_id: str, *, bedrooms: int | None) -> int:
    """Deterministic per-customer household size for a customer with no
    authored headcount, drawn from the ONS TS017 distribution above.

    Same per-customer-deterministic convention as
    `simulation.household_segments`' archetype draws, under its OWN named key
    (`people_count_<id>`) so it cannot shift any other draw's sequence (C-S2).
    """
    shares = dict(HOUSEHOLD_SIZE_SHARE_ONS_TS017)
    if bedrooms is not None:
        from tools.dwelling_size_joint import condition_sizes_on_bedrooms
        shares = condition_sizes_on_bedrooms(shares, bedrooms)
    # Unconditioned, the roll is NOT rescaled, so `bedrooms=None` is the pre-2026-10-09 draw bit for bit.
    total = 1.0 if bedrooms is None else sum(shares.values())
    roll = _random.Random(f"people_count_{customer_id}").random() * total
    cumulative = 0.0
    for size, share in shares.items():
        cumulative += share
        if roll < cumulative:
            return size
    return HOUSEHOLD_SIZE_SHARE_ONS_TS017[-1][0]  # float-rounding fallback


# --- THE PHYSICAL ASSET MIX, ruled world-side 2026-08-18 (KNIFE3 step 35) ---
# Seed estimates — EV/solar/smart meter mix, chosen for asset-mix diversity
# pending real archetype data (e.g. rural detached properties are more likely
# to have driveway EV charging and roof space for solar).
#
# THIS IS THE TRUTH, not the supplier's record of it. `run_phase2b` reads it for
# world physics only (`simulation.demand_response.compute_shift_fraction`). The
# supplier's own meter-fleet knowledge is the separately-authored
# `saas.property_model.KNOWN_SMART_METER_BY_CUSTOMER`; the supplier has no
# authored knowledge of EV or solar at all and must discover those
# (`company/crm/property_discovery.py::_NEVER_KNOWN_AT_SIGNUP_FIELDS`).
ASSET_PROFILE_BY_CUSTOMER = {
    "C1": {"ev": False, "solar": False, "smart_meter": True},
    "C2": {"ev": True, "solar": False, "smart_meter": True},
    "C3": {"ev": False, "solar": False, "smart_meter": False},
    "C4": {"ev": True, "solar": True, "smart_meter": True},
    "C7": {"ev": True, "solar": False, "smart_meter": True},
    "C8": {"ev": False, "solar": False, "smart_meter": True},
    "C9": {"ev": False, "solar": False, "smart_meter": True},
}
DEFAULT_ASSETS = {"ev": False, "solar": False, "smart_meter": False}

GAS_HEATING_SYSTEM = "gas_boiler"
DEFAULT_HEATING_SYSTEM = "electric_storage"


# --- WHOSE DWELLING THE RECORD IS (B12) ------------------------------------
# Every dwelling record states which of these produced its physical fields, so a
# record can never be read as the world's ground truth without saying where it
# came from. The finding that forced this
# (WORKER_FINDING_THE_WORLDS_DWELLING_FOR_A_DRAWN_HOME_IS_THE_COMPANYS_OWN_ESTIMATE_
# 2026-08-17) was invisible precisely because the record did not carry its basis.
#
# The third basis that used to sit here, `saas_approximation`, is NOT part of the
# world's vocabulary and is deliberately absent — see the module docstring. It
# still exists on the supplier's side of the split, where it labels the
# supplier's own guess as the supplier's own guess.
BASIS_AUTHORED_ROSTER = "authored_roster"  # the hand-authored C1-C9 dwelling
BASIS_WORLD_DRAW = "world_draw"            # the world's published stock draw


class DwellingNotDrawn(KeyError):
    """A supplied customer has no dwelling on either basis the world recognises.

    Raised rather than approximated. The world knows every home it drew; a drawn
    customer missing from `dwellings` means the draw and the roster have come
    apart upstream, and silently substituting the SUPPLIER'S guess for the
    world's ground truth is the exact defect B12 exists to repair. Guessing here
    would be indistinguishable, downstream, from having known.
    """


#: The drawn household's heating, in the legacy demand shape's vocabulary
#: (`demand_model.ELEC_HEATING_KWH_PER_DEGREE_DAY`). Storage and direct electric are both resistive
#: heat on the meter, and the legacy shape has one coefficient and one set of heating periods for it.
#: Gas boilers heat on a gas meter, which may be another supplier's. A heat pump's electricity is
#: added once, by the ASHP overlay (`Household.ashp_annual_kwh`), so it takes no term here. Oil,
#: LPG, solid fuel and communal heat reach no register (W2_20). Any value not listed is passed
#: through and takes no electric heating term.
_LEGACY_HEATING_BY_DRAWN = {
    "electric_storage": "electric_storage",
    "electric_direct": "electric_storage",
    "gas_boiler_combi": GAS_HEATING_SYSTEM,
    "gas_boiler_system": GAS_HEATING_SYSTEM,
}


def _heating_system(has_gas_leg: bool, drawn: str | None) -> str:
    """The heating the legacy demand shape adds to this home's electricity.

    THE DEFECT (2026-11-04): every home without a gas account with us was given
    `electric_storage`, so 88 of 124 drawn electricity-only homes whose world household heats by
    gas bought elsewhere, oil, communal heat or a heat pump carried 3 kWh per degree day of storage
    heating on top of a LOW-band EAC. It was silent while those premises had no sky (no
    temperature, no heating term) and surfaced when 7ec8b1030d gave them one: their meters read
    about ten times their EAC. A home the world drew no household for (the authored roster) keeps
    the old rule.
    """
    if has_gas_leg:
        return GAS_HEATING_SYSTEM
    if drawn is None:
        return DEFAULT_HEATING_SYSTEM
    return _LEGACY_HEATING_BY_DRAWN.get(drawn, drawn)


def build_properties(customers: list[dict], dwellings: dict | None = None) -> dict:
    """Build one physical dwelling record per resi electricity customer.

    `dwellings` (B12) is `{customer_id: {property_type, epc_rating, bedrooms}}` —
    the WORLD's own dwelling for each drawn home, handed in by the world-side
    caller (`simulation.live_population.live_dwellings()`).

    Two bases, and no third. A customer carrying the authored roster's
    `home_type`/`epc_rating`/`bedrooms` gets those at basis `authored_roster`; a
    drawn (SYN-*) customer gets the world's drawn dwelling at basis `world_draw`.
    A drawn customer present in `customers` but absent from `dwellings` raises
    `DwellingNotDrawn` — the world does not fall back to the supplier's
    approximation, which is what this module was split out of `saas/` to stop.

    `customers` is the `saas.customers.CUSTOMERS` roster as published world-ward
    by `simulation.live_population.live_population()` (or a subset). Only records
    with `segment == "resi"` and `commodity == "electricity"` get a dwelling (the
    dual-fuel gas records, e.g. "C1g", represent the same physical property's gas
    supply and are consulted only to determine `heating_system`; SME records are
    out of scope for this sub-phase).

    Returns a dict keyed by `customer_id`, each value:
      {customer_id, property_type, epc_rating, bedrooms, dwelling_basis,
       occupancy_pattern, people_count, children_count, heating_system,
       assets: {ev, solar, smart_meter}}

    `people_count`/`children_count` (W2_13) are the primary key for
    `simulation.demand_model`'s occupancy volume and daytime-shape responses;
    `occupancy_pattern` is retained as the coarse shape fallback.
    """
    gas_customer_ids = {
        c["customer_id"][:-1]
        for c in customers
        if c.get("commodity") == "gas" and c["customer_id"].endswith("g")
    }

    properties = {}
    for c in customers:
        if c["segment"] != "resi" or c.get("commodity") != "electricity":
            continue
        cid = c["customer_id"]
        # The static roster carries `home_type`/`epc_rating`/`bedrooms`; the SYN
        # cohort (flag-on `live_population()`) does not. Branch on the presence of
        # `home_type` so the static path stays byte-identical to the pre-split
        # builder and a SYN dict is served by the world's own draw.
        if "home_type" in c:
            phys = {
                "property_type": PROPERTY_TYPE_BY_HOME_TYPE.get(c["home_type"], DEFAULT_PROPERTY_TYPE),
                "epc_rating": c["epc_rating"],
                "bedrooms": c["bedrooms"],
            }
            basis = BASIS_AUTHORED_ROSTER
        elif (dwellings or {}).get(cid):
            phys = dwellings[cid]
            basis = BASIS_WORLD_DRAW
        else:
            raise DwellingNotDrawn(
                f"{cid!r} is supplied but the world drew no dwelling for it, and it "
                f"carries no authored roster dwelling either. The world does not "
                f"approximate its own ground truth (B12); fix the draw upstream in "
                f"simulation.live_population.live_dwellings()."
            )
        pensioner_present, someone_employed = composition_cuts_for(cid)
        # Bound ONCE and read twice below: the children draw is conditional on the headcount, so
        # a second call here would be a second chance for the two fields to describe different
        # households if `people_count_for_area` ever stopped being deterministic.
        people_count = people_count_for_area(cid, phys.get("output_area"),
                                             bedrooms=phys.get("bedrooms"))
        properties[cid] = {
            "customer_id": cid,
            "property_type": phys["property_type"],
            "epc_rating": phys["epc_rating"],
            "bedrooms": phys["bedrooms"],
            "dwelling_basis": basis,
            "occupancy_pattern": OCCUPANCY_PATTERN_BY_CUSTOMER.get(cid, DEFAULT_OCCUPANCY_PATTERN),
            # ONE FUNCTION ANSWERS THIS, for every reader. It applies authored-then-area-then-
            # national itself, so this record cannot hold a different headcount from the one the
            # fabric path traces the same house on.
            "people_count": people_count,
            # AND THE THIRD, on the same rule: the Census conditional rather than the uncited
            # uniform `premise_trace` used to draw for itself. Read through the headcount this
            # record just set, so the two fields cannot describe different households.
            "children_count": children_count_for(cid, people_count),
            # THE OTHER TWO CUTS THE DAYTIME RATE IS KEYED ON, absent from every record in the
            # book until 2026-09-23 and absent for no stated reason. Same one-function rule as
            # the headcount above: `composition_cuts_for` is what the fabric path is to be read
            # through too, so this record cannot hold a different answer from the one the world
            # traces the same house on.
            "pensioner_present": pensioner_present,
            "someone_employed": someone_employed,
            "heating_system": _heating_system(cid in gas_customer_ids, phys.get("drawn_heating_system")),
            "assets": dict(ASSET_PROFILE_BY_CUSTOMER.get(cid, DEFAULT_ASSETS)),
        }
    return properties

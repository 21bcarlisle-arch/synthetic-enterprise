"""R15 on the NOISE-FLOOR mode: it must be unable to measure a symbol nothing calls.

THE DEFECT THIS SECTION EXISTS FOR, in full. The level-vs-selection split publishes
`selection_gbp` -- a difference between two arms over roughly thirty renewals -- and until
2026-08-27 nobody had measured what that difference does when nothing moves except which
households are drawn elastic. The measurement that was attempted lived in /tmp and patched
`price_sensitivity_for_customer`, which the churn decision had STOPPED CALLING when elasticity
went continuous. So the patch reached nothing, every seed ran a byte-identical world, and the
harness reported a noise floor of exactly zero: the most flattering answer available, produced by
measuring nothing. That is R15's FAIL-SILENT shape -- an unavailable check reading as a passed
check -- and a harness keyed to a structure that moved is where it comes from.

Two controls, and the second is the mutation:
  1. The symbol is RESOLVED from the decision module's own import, so a rename cannot leave this
     tool pointing at a dead name, and a decision that stops importing from the draw module at all
     RAISES here instead of quietly measuring nothing.
  2. Pointing the mode at the retired `price_sensitivity_for_customer` -- the exact defect -- must
     go RED. `test_the_retired_symbol_would_report_a_floor_of_zero` first shows WHY that matters:
     under the old name the runner returns the identical selection figure for every seed, so
     without the fire-counter this tool would publish "spread = 0.00" and call the selection leg
     perfectly stable.

The runner is injected. These controls exercise the noise-floor LOOP -- symbol resolution, the
per-seed rebind, the fire counter, the spread arithmetic -- not the decade-long simulation, which
costs three full passes per seed and would put this suite out of reach of every commit.
"""
from __future__ import annotations

import math

import pytest

from tools import run_value_cycle_ab as rvca
from tools.run_value_cycle_ab import (
    ELASTICITY_DECISION_MODULE,
    ELASTICITY_DRAW_MODULE,
    noise_floor,
    priced_decision_fingerprint,
    resolve_elasticity_symbol,
)

#: Enough accounts that two seeds cannot coincide on the mean by luck, few enough to stay fast.
_ACCOUNTS = [f"ACC-{i:04d}" for i in range(40)]
#: The run's own base seed, standing in for `run_base_seed()`. The patch REPLACES it -- a rebind
#: that reaches the call site makes this value irrelevant, which is the whole mechanism.
_RUN_SEED = 4242


@pytest.fixture(autouse=True)
def _accounts_are_on_the_book():
    """REGISTER the stand-in accounts, because from 2026-09-06 the draw refuses an id on no book.

    `price_elasticity_for_customer` used to answer for any string, which is what let this suite
    invent forty account ids and draw against them. That fail-open is now closed: a ground-truth
    lookup that fabricates a plausible trait for a stranger is how R1 graded 87 of 264 rows against
    elasticities belonging to no household, so the draw consults the run's live registration book.

    THE FIX IS TO MAKE THEM REAL, NOT TO EXEMPT THEM. `_ACCOUNTS` always stood in for a book; the
    only change is that they are now registered on one, through the same runtime accumulator a
    fresh-market win uses (`ACQUIRED_CUSTOMERS`, cleared in teardown by the function the seam's
    IDENTITY note names for exactly this). The measured property is untouched -- the draw is a hash
    of `(id, seed)` and these ids are unchanged, so every spread and floor below is the same number
    it was. What would NOT be acceptable is passing the draw a flag to skip its own roster check:
    that reopens the fail-open for every caller in order to keep one suite green.

    PER TEST, NOT PER MODULE. `tests/conftest.py::_phase2b_book_is_put_back` (H50, `5941e47a9`) puts
    the drawn book back after EVERY test once `simulation.run_phase2b` is imported, which empties
    `ACQUIRED_CUSTOMERS`. A module-scoped registration survived only the first test, so 35 of this
    file's tests were refused `ACC-0000` from the second test on and passed when run alone.
    """
    from company.interfaces.supply_book import acquired_supply_points
    from saas.customers import (
        _clear_acquired_customers,
        get_customer,
        make_acquired_customer,
    )

    predecessor = get_customer("C1")
    assert predecessor is not None, "the hand-authored roster must still carry C1 to clone from"
    book = acquired_supply_points()
    book.extend(make_acquired_customer(a, predecessor, "2021-06-01") for a in _ACCOUNTS)
    try:
        yield
    finally:
        _clear_acquired_customers()


def _fake_runner() -> dict:
    """A three-arm result whose SELECTION leg depends on the drawn elasticity.

    IT RESOLVES THE SYMBOL THE WAY THE DECISION DOES -- a deferred `from ... import ...` executed
    at call time, exactly as `simulation.customer_events.roll_lifecycle_event` does at its line
    313. A module-level import here would bind the original function once and be immune to the
    rebind, so this fake would report a floor of zero for a *correctly* pointed patch and the
    control would be measuring its own import style.
    """
    from simulation.population_draw import price_elasticity_for_customer

    weights = [price_elasticity_for_customer(a, _RUN_SEED) for a in _ACCOUNTS]
    mean_weight = sum(weights) / len(weights)
    # The level arm is flat by construction; only the value arm's advantage moves with who is
    # elastic, so `selection_gbp` inherits the draw -- the dependency being measured.
    level_advantage = 8_000.0
    value_advantage = 8_000.0 + 30_000.0 * (mean_weight - 1.0)
    # THE THREE NETS THE ADVANTAGES ARE DIFFERENCES OF, carried because the real block carries
    # them unconditionally and the writer subscripts them. A fixture that published only the two
    # differences would be a `level_vs_selection` that does not exist, and the reconciliation leg
    # below -- the one that catches the writer copying the wrong level onto the wrong key --
    # would have nothing to reconcile.
    control_net = 100_000.0
    return {
        "level_vs_selection": {
            "available": True,
            "level_gbp_per_mwh": 44.5,
            "control_net_gbp": control_net,
            "value_arm_net_gbp": control_net + value_advantage,
            "level_arm_net_gbp": control_net + level_advantage,
            "value_advantage_gbp": value_advantage,
            "level_advantage_gbp": level_advantage,
            "selection_gbp": value_advantage - level_advantage,
            "level_share_of_advantage": level_advantage / value_advantage,
        }
    }


# ---------------------------------------------------------------------------
# 1. THE SYMBOL IS READ OFF THE DECISION, NOT WRITTEN DOWN HERE
# ---------------------------------------------------------------------------

def test_the_resolved_symbol_is_the_one_the_churn_decision_imports():
    """And it is resolved from source, so a rename moves this tool with it."""
    name = resolve_elasticity_symbol()
    assert name == "price_elasticity_for_customer"

    # INDEPENDENT of the resolver: the decision module's source really does import this name from
    # the draw module. Asserting the resolver against its own output would be R15's TAUTOLOGY.
    import inspect

    import simulation.customer_events as decision

    src = inspect.getsource(decision)
    assert f"from {ELASTICITY_DRAW_MODULE} import {name}" in src


def test_a_decision_that_imports_nothing_from_the_draw_module_raises_rather_than_guessing():
    """The LOUD disconnect. `tools.run_value_cycle_ab` imports no name from the draw module."""
    with pytest.raises(AssertionError, match="EXACTLY one"):
        resolve_elasticity_symbol(decision_module="tools.run_value_cycle_ab")


# ---------------------------------------------------------------------------
# 2. THE POSITIVE CONTROL -- a correctly resolved patch MOVES the answer
# ---------------------------------------------------------------------------

def test_re_drawing_the_elasticity_moves_the_selection_figure():
    result = noise_floor([11111, 22222, 33333], runner=_fake_runner)

    assert result["symbol_patched"] == (
        f"{ELASTICITY_DRAW_MODULE}.price_elasticity_for_customer")
    assert [r["seed"] for r in result["seeds"]] == [11111, 22222, 33333]
    # THE PATCH FIRED, once per account per seed. A zero here is the defect and raises upstream.
    assert all(r["elasticity_draws"] == len(_ACCOUNTS) for r in result["seeds"])

    spread = result["selection_gbp_spread"]
    assert spread["n"] == 3
    # The seeds must genuinely disagree -- this is the assertion the disconnected patch failed.
    assert spread["range"] > 0.0
    assert spread["stdev"] > 0.0
    assert len({r["selection_gbp"] for r in result["seeds"]}) == 3
    assert result["level_share_spread"]["n"] == 3


def test_each_seed_row_carries_each_arms_own_household_years_and_none_when_unpublished():
    """The error bar is stated per household per year only if each seed carries its OWN count.

    A re-draw moves who stays, so a shared denominator would put one seed's pounds over another
    seed's households. Keyed to the property: the row carries what that seed's run published.
    """
    counts = iter([1_830, 1_844])

    def runner():
        r = _fake_runner()
        n = next(counts)
        r["household_side"] = {"control_arm": {"customer_years": n},
                               "value_arm": {"customer_years": n - 7}}
        return r

    rows = noise_floor([11111, 22222], runner=runner)["seeds"]
    assert [r["household_years_by_arm"] for r in rows] == [
        {"control_arm": 1_830, "value_arm": 1_823}, {"control_arm": 1_844, "value_arm": 1_837}]
    unpublished = noise_floor([11111, 22222], runner=_fake_runner)["seeds"]
    assert all(r["household_years_by_arm"] is None for r in unpublished)


def test_the_module_attribute_is_restored_after_the_sweep():
    """A tool that leaves the world patched would poison every later run in the process."""
    import simulation.population_draw as draw

    before = draw.price_elasticity_for_customer
    noise_floor([11111, 22222], runner=_fake_runner)
    assert draw.price_elasticity_for_customer is before


# ---------------------------------------------------------------------------
# 3. THE R15 MUTATION -- point it at the retired symbol and it must go RED
# ---------------------------------------------------------------------------

def test_the_retired_symbol_would_report_a_floor_of_zero():
    """WHY the mutation below matters, shown before it is caught.

    Patching `price_sensitivity_for_customer` by hand and running the same fake produces the
    IDENTICAL selection figure for every seed. Without the fire counter, `noise_floor` would take
    a spread over those and publish 0.00 -- "the selection leg is perfectly stable" -- from a
    sweep that varied nothing at all.
    """
    import simulation.population_draw as draw

    real = draw.price_sensitivity_for_customer
    seen = []
    try:
        for seed in (11111, 22222):
            draw.price_sensitivity_for_customer = (
                lambda cid, _bs, curriculum=None, _s=seed: real(cid, _s, curriculum))
            seen.append(_fake_runner()["level_vs_selection"]["selection_gbp"])
    finally:
        draw.price_sensitivity_for_customer = real

    assert seen[0] == seen[1], (
        "the retired symbol is expected to be disconnected from the price response; if this now "
        "differs, the decision has been re-wired through it and the mutation below needs re-basing")
    assert max(seen) - min(seen) == 0.0


def test_pointing_the_noise_floor_at_the_retired_symbol_raises():
    """THE MUTATION. It must not return a spread of zero -- it must refuse to report at all."""
    with pytest.raises(AssertionError, match="never called"):
        noise_floor([11111, 22222], runner=_fake_runner,
                    symbol="price_sensitivity_for_customer")


def test_a_symbol_that_does_not_exist_raises():
    with pytest.raises(AssertionError, match="no attribute"):
        noise_floor([11111, 22222], runner=_fake_runner, symbol="price_elasticity_for_nobody")


# ---------------------------------------------------------------------------
# 4. ONE SEED IS A RUN, NOT A SPREAD
# ---------------------------------------------------------------------------

def test_a_single_seed_is_refused():
    """A one-seed 'floor' has stdev None and range 0 -- the fail-open reading, refused up front."""
    with pytest.raises(AssertionError, match="at least two seeds"):
        noise_floor([11111], runner=_fake_runner)


def test_the_decision_module_constant_points_at_the_real_decision():
    assert ELASTICITY_DECISION_MODULE == "simulation.customer_events"


# ---------------------------------------------------------------------------
# 6. THE FLOOR SAYS WHICH CLOCK ITS SPREAD IS ON
# ---------------------------------------------------------------------------
#
# THE DEFECT. This artefact published four contrasts and no clock. `site/data/value_arms.json`
# bounds its headline's directional claims with them, and could only say "this floor declares no
# clock of its own" -- a caveat with no way to empty, on a spread that has been on the realised
# clock since the split was repaired. The consumer was right to fail closed; the producer was the
# one withholding the fact.
#
# READ, NEVER WRITTEN DOWN. The same block was on `settled-provisioned` before that repair, with
# no change of key or shape, so a floor that named its own clock would have gone on naming the
# wrong one. It is taken from `level_vs_selection`'s own label, per seed.


def _runner_declaring(clock):
    """A three-arm result whose split declares `clock`, and which still moves with the draw."""
    def _run() -> dict:
        result = _fake_runner()
        result["level_vs_selection"] = dict(result["level_vs_selection"], clock=clock)
        return result
    return _run


def test_the_floor_carries_the_clock_ITS_OWN_SPLIT_declares():
    """Fires on: hard-coding the label, or dropping it back to unlabelled."""
    for clock in ("settled-realised", "settled-provisioned"):
        result = noise_floor([11111, 22222], runner=_runner_declaring(clock))
        assert result["clock"] == clock, (
            "the floor published {!r} where its own split declared {!r}".format(
                result.get("clock"), clock))
        assert all(row["clock"] == clock for row in result["seeds"])


def test_a_split_that_declares_no_clock_leaves_the_floor_unlabelled_not_guessed():
    """An unlabelled split must not be promoted to the flattering label. The consumer's own "this
    floor carries no clock" caveat is the correct outcome, and it can only fire on a None."""
    assert noise_floor([11111, 22222], runner=_fake_runner)["clock"] is None


def test_seeds_on_DIFFERENT_clocks_are_refused_rather_than_averaged():
    """A spread across rows on two clocks is not the spread of one quantity. This run's two clocks
    are £39,962.17 apart -- larger than every contrast the spread bounds -- so a mixed floor would
    publish that gap as seed noise, which is the most decisive-looking error bar available."""
    seen = {"n": 0}

    def _alternating():
        seen["n"] += 1
        clock = "settled-realised" if seen["n"] == 1 else "settled-provisioned"
        return _runner_declaring(clock)()

    with pytest.raises(AssertionError, match="different clocks"):
        noise_floor([11111, 22222], runner=_alternating)


# ---------------------------------------------------------------------------
# 5. THE FLOOR CUT IN TWO -- and the same fail-silent shape one level down
# ---------------------------------------------------------------------------
#
# The undecomposed floor re-draws ~2,050 households while the arm prices 20 renewals, so its
# spread has two sources with OPPOSITE remedies. `site/data/value_arms.json` published one of them
# as the remedy before anybody separated them. The `only`/`except` legs are the separation, and
# every way they can lie is the way the original defect lied: a leg that reaches nothing returns a
# spread of zero, and the decomposition then hands the WHOLE variance to the other half -- which
# is a conclusion, not a measurement.

_PRICED = _ACCOUNTS[:4]


def test_the_two_legs_partition_the_call_stream():
    """`redrawn + held == draws` on every row, and the two legs' rosters are complementary.
    Without this the halves could overlap or leave a gap and still look like a decomposition."""
    only = noise_floor([11111, 22222], runner=_fake_runner,
                       redraw_accounts=_PRICED, redraw_mode="only")
    rest = noise_floor([11111, 22222], runner=_fake_runner,
                       redraw_accounts=_PRICED, redraw_mode="except")
    for leg in (only, rest):
        for row in leg["seeds"]:
            assert row["elasticity_redrawn"] + row["elasticity_held_fixed"] == \
                row["elasticity_draws"], row
    for a, b in zip(only["seeds"], rest["seeds"]):
        assert a["elasticity_redrawn"] == b["elasticity_held_fixed"], (
            "the two legs do not cut the same population along the same line")
        assert a["accounts_redrawn"] == len(_PRICED)


def test_a_leg_whose_roster_matches_NOBODY_raises_rather_than_reporting_a_floor_of_zero():
    """THE MUTATION, one level down from the retired-symbol one. An `only` leg naming accounts the
    world never prices re-draws nothing, runs the base world every seed, and reports a spread of
    zero -- from which the decomposition concludes the priced households contribute NOTHING and a
    larger book is useless. The most consequential answer available, from measuring nothing."""
    with pytest.raises(AssertionError, match="re-drew NO household"):
        noise_floor([11111, 22222], runner=_fake_runner,
                    redraw_accounts=["NOT-AN-ACCOUNT"], redraw_mode="only")


def test_a_leg_that_holds_NOBODY_fixed_is_the_undecomposed_floor_wearing_a_label():
    """The mirror: an `except` leg whose roster misses everybody re-draws the whole book and would
    be published as the rest-of-book half, handing it the entire variance."""
    with pytest.raises(AssertionError, match="held NO household fixed"):
        noise_floor([11111, 22222], runner=_fake_runner,
                    redraw_accounts=["NOT-AN-ACCOUNT"], redraw_mode="except")


def test_a_decomposed_mode_without_a_roster_is_refused():
    with pytest.raises(AssertionError, match="needs the roster"):
        noise_floor([11111, 22222], runner=_fake_runner, redraw_mode="only")


def test_the_held_half_keeps_the_runs_own_seed_and_not_a_third_world():
    """The `only` leg must leave every unpriced household on exactly the elasticity the base run
    gave it. A leg that substituted a constant would move the held half onto a third world and
    call the difference the priced half's."""
    from simulation.population_draw import price_elasticity_for_customer as real

    seen = {}

    def _recording_runner():
        from simulation.population_draw import price_elasticity_for_customer
        for account in _ACCOUNTS:
            seen[account] = price_elasticity_for_customer(account, _RUN_SEED)
        return _fake_runner()

    noise_floor([11111, 22222], runner=_recording_runner,
                redraw_accounts=_PRICED, redraw_mode="only")
    for account in _ACCOUNTS:
        if account in _PRICED:
            continue
        assert seen[account] == real(account, _RUN_SEED), (
            "an unpriced household was moved off the run's own seed, so the `only` leg is not "
            "measuring the priced households' contribution: {}".format(account))


# ---------------------------------------------------------------------------
# 6. THE VERDICT THE PAGE'S REMEDY SENTENCE TURNS ON
# ---------------------------------------------------------------------------

#: ONE WORLD, SO THAT THESE FIXTURES REACH THEIR OWN SUBJECT. `decompose_floor` grew a
#: world-identity refusal (`dda5a27b2`) that runs BEFORE the mode, seed and reconciliation
#: verdicts. These fixtures predate the stamp, so every one of them was answered "these legs do
#: not say which world they ran in" and six controls below silently stopped measuring what they
#: name -- a scope guard ahead of the verdict turning a substantive red into a procedural one.
#: The production path was never affected: real legs have carried the stamp since the same commit.
#: Fixtures that mean to exercise the world refusal set their digests EXPLICITLY and do not use
#: this default.
_ONE_WORLD = "39a192ce04c1eda8"


def _leg(mode, values, seeds=(11111, 22222, 33333), world=_ONE_WORLD, field="selection_gbp"):
    """A floor artefact carrying exactly `values` as its per-seed `field` figures."""
    return {"redraw_scope": {"mode": mode},
            "world_identity": {"digest": world, "unavailable_because": None},
            "seeds": [{"seed": s, field: v} for s, v in zip(seeds, values)]}


def _three_arm(contrast, priced=20, accounts=("C1", "C2"), world=_ONE_WORLD,
              field="selection_gbp"):
    return {"level_vs_selection": {field: contrast},
            "world_identity": {"digest": world, "unavailable_because": None},
            "renewal_funnel": {"value_arm": {
                "priced": priced, "renewals_the_world_offered": 1369,
                "priced_share_of_renewals_offered": 0.0146,
                "accounts_the_arm_priced": list(accounts)}}}


def test_the_verdict_is_the_REST_OF_BOOK_leg_against_the_contrast():
    """The remedy is true only when the half no book size shrinks is ALREADY under the contrast.

    Both cases here hold the priced half identical and move only the rest-of-book half, so a
    verdict that read the wrong leg -- or read the undecomposed total -- flips.
    """
    from tools.run_value_cycle_ab import decompose_floor

    # PRINTED BEFORE IT WAS ASSERTED. sd(n)^2 = V_except + V_only*(20/n): at V_only = 1,300^2 and
    # V_except = 500^2 the bar reaches GBP 1,000 at n = 46, and the first draft of this fixture
    # (900/400) landed on exactly n = 20 -- a "remedy" already paid for by today's book, which
    # would have passed a `> 0` assertion and asserted nothing.
    tight = decompose_floor(_leg("all", (-1400.0, 0.0, 1400.0)),
                            _leg("only", (-1300.0, 0.0, 1300.0)),
                            _leg("except", (-500.0, 0.0, 500.0)), _three_arm(1000.0))
    assert tight["larger_settled_book_would_resolve_it"] is True
    assert tight["priced_decisions_needed"] == 46, (
        "a remedy priced at or below today's book is not a remedy")

    wide = decompose_floor(_leg("all", (-1400.0, 0.0, 1400.0)),
                           _leg("only", (-1300.0, 0.0, 1300.0)),
                           _leg("except", (-1400.0, 0.0, 1400.0)), _three_arm(1000.0))
    assert wide["larger_settled_book_would_resolve_it"] is False
    assert wide["priced_decisions_needed"] is None, (
        "an unreachable remedy was still given a price, which reads as reachable")


def test_the_remedy_carries_a_price_against_the_PUBLISHED_floor_too():
    """THE DEFECT: `times_this_book` is priced on `v_only + v_except` -- the two legs' own sum --
    while the page prints `undecomposed_sd_gbp` as its +- figure. The reconciliation tolerance is
    0.3-3.0, so those two can differ by a factor of three in the variance and nobody would see it
    in the price. A remedy has to bring the bound a reader is SHOWN under the contrast.

    PRINTED AT REAL INPUTS FIRST. On the 2026-08-30 legs: v_only = 2092.29^2, v_except = 0.21^2,
    v_all = 2577.80^2, contrast 1815.79 -> 1.328x against the legs and 2.015x against the
    published floor. The fixture below is the same shape with round numbers.

    R15 -- the mutations, each run and reverted:
      * price the published-floor figure on `total` instead of `v_all` -> the two assertions
        collapse to one number and `undershot` reds.
      * emit it only when the legs OVERSHOOT -> `undershot` reds.
    The null rung is `reconciled`, where the legs sum to the whole and the two prices must AGREE:
    without it this test is satisfied by any formula that returns a bigger number.
    """
    from tools.run_value_cycle_ab import decompose_floor

    # The legs undershoot the whole: 900^2 + 300^2 = 0.72 * (1000^2 + 61^2)... printed, not argued.
    undershot = decompose_floor(_leg("all", (-1400.0, 0.0, 1400.0)),
                                _leg("only", (-1000.0, 0.0, 1000.0)),
                                _leg("except", (-100.0, 0.0, 100.0)), _three_arm(1000.0))
    assert undershot["reconciliation_ratio"] < 1.0, undershot["reconciliation_ratio"]
    assert undershot["times_this_book_on_the_published_floor"] > undershot["times_this_book"], (
        "the legs summed to less than the published floor, so the remedy priced against that "
        "floor must be DEARER -- pricing it on the legs alone is fail-open in the flattering "
        "direction: {} vs {}".format(undershot["times_this_book_on_the_published_floor"],
                                     undershot["times_this_book"]))
    assert (undershot["priced_decisions_needed_on_the_published_floor"]
            > undershot["priced_decisions_needed"]), "the multiplier moved and the count did not"

    # THE NULL RUNG. Legs that sum to the whole must give ONE price, or the field above is just a
    # bigger number rather than the same arithmetic against a different bound.
    reconciled = decompose_floor(_leg("all", (-1000.0, 0.0, 1000.0)),
                                 _leg("only", (-1000.0, 0.0, 1000.0)),
                                 _leg("except", (0.0, 0.0, 0.0)), _three_arm(1000.0))
    assert reconciled["reconciliation_ratio"] == pytest.approx(1.0)
    assert reconciled["times_this_book_on_the_published_floor"] == pytest.approx(
        reconciled["times_this_book"]), (
        "at a reconciliation of 1.0 the two prices are the same quantity against the same "
        "variance, and a difference means the second is not the same arithmetic")


def test_legs_that_do_not_name_their_own_half_are_refused():
    """A leg read as the other one hands the whole variance to the wrong side. Never inferred."""
    from tools.run_value_cycle_ab import decompose_floor

    swapped = decompose_floor(_leg("all", (-1000.0, 0.0, 1000.0)),
                              _leg("except", (-900.0, 0.0, 900.0)),
                              _leg("except", (-400.0, 0.0, 400.0)), _three_arm(1000.0))
    assert swapped["available"] is False and "only" in swapped["why_not"]


def test_decompose_floor_declares_and_splits_the_contrast_it_was_told_to():
    """THE GAP `SEAT_FINDING_THE_REMEDY_IS_RECONCILED_ON_BOOK_AND_WORLD_AND_NEVER_ON_THE_QUANTITY`
    found: `decompose_floor` always split `selection_gbp` while the page it feeds has bounded on
    `value_advantage_gbp` since `a70cc11e1`, and the artefact never said which one it had done --
    `tools/generate_value_arms_data._decomposition_contrast` reads a `contrast` key that nothing
    wrote. `contrast_field` is the repair: it selects which of a leg's own per-seed figures is
    decomposed, and the output NAMES it, machine-readably, rather than in prose nobody parses.

    ONE FIXTURE, TWO CONTRASTS. Each leg below carries a different value under `selection_gbp`
    and `value_advantage_gbp`, so a caller reading the wrong field would not merely mislabel this
    result -- it would compute a DIFFERENT NUMBER, which is what makes this a fair test of which
    field decomposition actually reads.

    R15 -- the mutations, each run and reverted:
      * ignore `contrast_field` in `_variance` and always read `selection_gbp` -> the second
        assertion block (the `value_advantage_gbp` split) reds, reproducing the defect as it
        shipped.
      * omit `"contrast": contrast_field` from the return dict -> both `["contrast"]` assertions
        red, which is the fail-silent half: a caller could not tell what it received.
    The default-argument call (no `contrast_field` at all) is the null rung: every caller written
    before this parameter existed must keep splitting `selection_gbp` with no code change.
    """
    from tools.run_value_cycle_ab import decompose_floor

    def _two_field_leg(mode, selection_values, advantage_values):
        seeds = (11111, 22222, 33333)
        return {"redraw_scope": {"mode": mode},
                "world_identity": {"digest": _ONE_WORLD, "unavailable_because": None},
                "seeds": [{"seed": s, "selection_gbp": sv, "value_advantage_gbp": av}
                          for s, sv, av in zip(seeds, selection_values, advantage_values)]}

    def _two_field_three_arm(selection_contrast, advantage_contrast):
        return {"level_vs_selection": {"selection_gbp": selection_contrast,
                                       "value_advantage_gbp": advantage_contrast},
                "world_identity": {"digest": _ONE_WORLD, "unavailable_because": None},
                "renewal_funnel": {"value_arm": {
                    "priced": 20, "renewals_the_world_offered": 1369,
                    "priced_share_of_renewals_offered": 0.0146,
                    "accounts_the_arm_priced": ["C1", "C2"]}}}

    undecomposed = _two_field_leg("all", (-1400.0, 0.0, 1400.0), (-200.0, 0.0, 200.0))
    only = _two_field_leg("only", (-1300.0, 0.0, 1300.0), (-190.0, 0.0, 190.0))
    except_ = _two_field_leg("except", (-500.0, 0.0, 500.0), (-40.0, 0.0, 40.0))
    three_arm = _two_field_three_arm(selection_contrast=1000.0, advantage_contrast=150.0)

    # DEFAULT: no `contrast_field` supplied -- every pre-existing caller's behaviour is unchanged.
    default = decompose_floor(undecomposed, only, except_, three_arm)
    assert default["contrast"] == "selection_gbp", (
        "the undeclared default drifted away from `selection_gbp`, which breaks every caller "
        "written before this parameter existed")
    assert default["contrast_gbp"] == 1000.0
    assert default["undecomposed_sd_gbp"] == pytest.approx(1400.0, rel=1e-6)

    # EXPLICIT: `value_advantage_gbp` reads the OTHER column and a DIFFERENT contrast figure.
    advantage = decompose_floor(undecomposed, only, except_, three_arm,
                                contrast_field="value_advantage_gbp")
    assert advantage["contrast"] == "value_advantage_gbp", (
        "the artefact did not declare which quantity it split -- a consumer cannot tell this "
        "result apart from the selection-figure one without re-deriving it")
    assert advantage["contrast_gbp"] == 150.0
    assert advantage["undecomposed_sd_gbp"] == pytest.approx(200.0, rel=1e-6), (
        "`value_advantage_gbp` was requested and `selection_gbp`'s spread came back -- the field "
        "selection did not reach `_variance`")


def test_legs_run_on_DIFFERENT_seeds_are_not_a_decomposition():
    from tools.run_value_cycle_ab import decompose_floor

    out = decompose_floor(_leg("all", (-1000.0, 0.0, 1000.0)),
                          _leg("only", (-900.0, 0.0, 900.0)),
                          _leg("except", (-400.0, 0.0, 400.0), seeds=(7, 8, 9)),
                          _three_arm(1000.0))
    assert out["available"] is False and "different seeds" in out["why_not"]


def test_the_reconciliation_is_published_even_when_it_disagrees():
    """The two halves against the whole is the ONLY thing saying the split is real rather than
    two unrelated runs. A tool that reported it only when it was flattering would be no control."""
    from tools.run_value_cycle_ab import decompose_floor

    out = decompose_floor(_leg("all", (-1000.0, 0.0, 1000.0)),
                          _leg("only", (-3000.0, 0.0, 3000.0)),
                          _leg("except", (-3000.0, 0.0, 3000.0)), _three_arm(1000.0))
    assert out["available"] is True, "a bad reconciliation must be PUBLISHED, not withheld"
    assert out["reconciliation_ratio"] > 3, out["reconciliation_ratio"]


def test_a_priced_roster_with_no_drawn_household_says_the_lever_is_a_product():
    """`more renewals actually priced` reads as a book-SIZE lever. When every priced decision is a
    static-roster account it is not one, and growing the drawn book makes the floor worse."""
    from tools.run_value_cycle_ab import where_the_priced_decisions_come_from

    static = where_the_priced_decisions_come_from(_three_arm(1.0, accounts=("C1", "C2")))
    assert static["of_those_drawn"] == 0
    assert "PRODUCT, not a size" in static["reading"]

    mixed = where_the_priced_decisions_come_from(
        _three_arm(1.0, accounts=("C1", "SYN-2021-001")))
    assert mixed["of_those_drawn"] == 1
    assert "PRODUCT, not a size" not in mixed["reading"], (
        "the reading is a constant, so it would say the lever is a product on a book where "
        "drawn households ARE priced")


def test_the_price_table_says_UNREACHABLE_rather_than_quoting_a_huge_book():
    """Below the threshold there is no book that resolves it. A table that answered with a very
    large number instead would read as expensive-but-possible, which is the opposite finding."""
    from tools.run_value_cycle_ab import remedy_price_table

    rows = remedy_price_table(2577.80 ** 2, 1815.79, 20, 0.0146)
    below = [r for r in rows if r["priced_share_of_variance"] <= 0.5]
    assert below and all(r["priced_decisions_needed"] is None for r in below), (
        "a share under the 50.4% threshold was given a finite price")
    above = [r for r in rows if r["priced_share_of_variance"] >= 0.6]
    assert all(r["priced_decisions_needed"] for r in above)
    assert [r["priced_decisions_needed"] for r in above] == \
        sorted((r["priced_decisions_needed"] for r in above), reverse=True), (
            "the price must FALL as the priced half grows -- a table that did not is not this "
            "arithmetic")


# ---------------------------------------------------------------------------
# 7. WHICH COUNT THE 1/n ARGUMENT INDEXES ON
#
# One leg produces three counts an order of magnitude apart -- 10 accounts re-drawn, 20 decisions
# priced, ~97 elasticity calls -- and the price table ran a 1/sqrt(n) argument through them and
# then divided again into "renewals the world must offer". Only the account count is a sample
# size: `price_elasticity_for_customer` is a pure function of (customer_id, seed), so the ~97
# calls are re-reads of the same 10 numbers and the two decisions on one account share one draw.
# ---------------------------------------------------------------------------

def test_the_elasticity_draw_is_a_pure_function_so_CALLS_are_not_draws():
    """The premise the whole denominator argument rests on, asserted rather than assumed.

    If the draw ever became per-call random, `elasticity_redrawn` WOULD be a sample size and the
    table should index on it. This test is what would notice.
    """
    from simulation.population_draw import price_elasticity_for_customer

    for account in ("C1", "C2", "C9"):
        repeats = {price_elasticity_for_customer(account, 11111) for _ in range(5)}
        assert len(repeats) == 1, (
            "{} returned {} distinct elasticities across five calls at one seed, so a call count "
            "IS a draw count and `remedy_price_table` is indexing on the wrong number".format(
                account, len(repeats)))


def test_the_growth_MULTIPLIER_is_invariant_to_the_unit_and_the_COUNTS_are_not():
    """`needed/n0` cancels n0, so all three candidate denominators agree this book must grow by the
    same factor and disagree wildly on the absolute count. A table that published a count without
    naming its unit let a reader compare 413 against a funnel measured in decisions."""
    from tools.run_value_cycle_ab import remedy_price_table

    common = (2577.80 ** 2, 1815.79, 20, 0.0146)
    on_accounts = remedy_price_table(*common, priced_accounts=10)
    on_decisions = remedy_price_table(*common, priced_accounts=None)

    priced_rows = [(a, d) for a, d in zip(on_accounts, on_decisions)
                   if a["times_this_book"] is not None]
    assert priced_rows, "no row was priced, so this test asserts nothing"
    for account_row, decision_row in priced_rows:
        assert account_row["times_this_book"] == pytest.approx(
            decision_row["times_this_book"]), (
                "the growth multiplier moved when only the UNIT changed, so it is not the "
                "scale-free quantity it is published as")
        # The counts must NOT agree: 10 independent draws is half of 20 decisions.
        assert account_row["priced_accounts_needed"] < account_row["priced_decisions_needed"], (
            "`priced_accounts_needed` equals the decision count, so it was indexed on `priced` "
            "and the accounts column is the decisions column wearing another name")
        assert account_row["priced_decisions_needed"] == decision_row["priced_decisions_needed"], (
            "the decisions column moved when the independence unit changed; it is the same "
            "measurement in the same unit and must not")


def test_renewals_the_world_must_offer_is_reached_from_the_DECISION_count():
    """`priced_share_of_renewals_offered` is 20/1369 -- decisions over decisions. Dividing an
    ACCOUNT count by it is a ratio of two different things, and it would halve the answer."""
    from tools.run_value_cycle_ab import remedy_price_table

    rows = [r for r in remedy_price_table(2577.80 ** 2, 1815.79, 20, 0.0146, priced_accounts=10)
            if r["renewals_the_world_must_offer"] is not None]
    assert rows, "no row carried the column this test exists to check"
    for row in rows:
        assert row["renewals_the_world_must_offer"] == math.ceil(
            row["priced_decisions_needed"] / 0.0146), (
                "the offered-renewals column was not reached from the decision count; at share "
                "{} it reads {} against {} decisions".format(
                    row["priced_share_of_variance"], row["renewals_the_world_must_offer"],
                    row["priced_decisions_needed"]))


def test_every_row_NAMES_the_unit_it_was_computed_on():
    """A count whose unit is inferred from whether a caller passed an argument is a count a reader
    can misread in exactly the way that produced this test."""
    from tools.run_value_cycle_ab import remedy_price_table

    assert {r["independence_unit"] for r in
            remedy_price_table(2577.80 ** 2, 1815.79, 20, 0.0146, priced_accounts=10)} == \
        {"priced_accounts"}
    assert {r["independence_unit"] for r in
            remedy_price_table(2577.80 ** 2, 1815.79, 20, 0.0146)} == {"priced_decisions"}


def test_the_decomposition_reads_its_sample_size_off_the_LEG_not_the_funnel():
    """The funnel counts decisions; the leg counts what it re-rolled. Seeds that disagree about
    their own sample size are withheld rather than averaged into one."""
    from tools.run_value_cycle_ab import decompose_floor

    def _legs(accounts_redrawn):
        only = _leg("only", [1947.6, -2167.5, -767.4])
        for row, count in zip(only["seeds"], accounts_redrawn):
            row["accounts_redrawn"] = count
            row["elasticity_redrawn"] = 97
        return only

    agreed = decompose_floor(_leg("all", [1500.0, -2000.0, 900.0]), _legs((10, 10, 10)),
                             _leg("except", [400.0, -300.0, 250.0]), _three_arm(1815.79))
    assert agreed["independent_draws_this_book"] == 10, (
        "the sample size was not read off the leg that re-rolled it")
    assert agreed["priced_decisions_this_book"] == 20
    assert agreed["elasticity_calls_per_seed"] == [97]

    disagreed = decompose_floor(_leg("all", [1500.0, -2000.0, 900.0]), _legs((10, 9, 10)),
                                _leg("except", [400.0, -300.0, 250.0]), _three_arm(1815.79))
    assert disagreed["independent_draws_this_book"] is None, (
        "seeds that re-rolled DIFFERENT numbers of households were averaged into one sample size")


def test_the_split_publishes_the_MARGIN_and_the_BAR_not_only_the_boolean():
    """`share_is_decisive` cannot distinguish a rout from a photo finish, and the consumer has to
    print the distance beside any price it states. A producer that published only the boolean
    forced the consumer to hardcode the bar, which is the same constant in two places drifting."""
    from tools.run_value_cycle_ab import SHARE_DECISIVE_BAR, decompose_floor

    split = decompose_floor(_leg("all", [1500.0, -2000.0, 900.0]),
                            _leg("only", [1400.0, -1800.0, 800.0]),
                            _leg("except", [400.0, -300.0, 250.0]), _three_arm(1815.79))
    margin = split["share_margin_over_threshold"]
    assert margin is not None and margin >= 0.0
    assert split["share_decisive_bar"] == SHARE_DECISIVE_BAR
    # THE TWO MUST AGREE. A boolean that is not the margin against the bar is a second opinion.
    assert split["share_is_decisive"] == (margin > split["share_decisive_bar"]), (
        "`share_is_decisive` disagrees with its own published margin and bar, so a reader "
        "recomputing the verdict from the numbers beside it gets a different answer")
    assert margin == pytest.approx(abs(
        split["priced_share_of_variance"]
        - split["share_at_which_a_bigger_book_could_resolve_it"]))


def _obs(available_mb, total_mb=24032.1, swap_free_mb=149.4):
    return {"total_mb": total_mb, "available_mb": available_mb, "swap_free_mb": swap_free_mb}


def test_a_floor_run_is_refused_when_the_legs_already_running_cannot_all_peak():
    """The 2026-09-03 OOM, as arithmetic, on the numbers that actually occurred.

    SOLE WITNESS FOR THE REFUSE BRANCH. Two legs already running and holding ~1 GB each, with
    ~15 GB available -- the state at the third launch. Three legs at the measured 6.4 GB peak need
    19.2 GB and this guest can offer 17 GB, so the third must not start. It did, and the
    undecomposed leg -- the one that produces the PUBLISHED bound -- was OOM-killed after 1h 09m
    having written no artefact at all.

    THE FREE-MEMORY QUESTION IS THE WRONG ONE and this is what pins that. `available_mb` here is
    15,000 -- more than twice a single leg's peak -- so a refusal keyed to free memory at launch
    would wave this through, which is exactly what happened.

    Fires on: counting only the caller's own peak instead of every running leg's; dropping the
    running-leg term; keying the comparison to free memory alone.
    """
    from tools.run_value_cycle_ab import floor_run_headroom_refusal

    # PRICED AT 6,400 BY NAME, because this is the 2026-09-03 state and 6,400 was that day's
    # price. `FLOOR_RUN_PEAK_MB` has since been re-measured from a completed leg; defaulting to it
    # here would turn a reconstruction of one day's arithmetic into a test of today's constant.
    refusal = floor_run_headroom_refusal(
        sample_fn=lambda: _obs(15000.0),
        legs_fn=lambda: [(101, 1000.0, 6400.0), (102, 1000.0, 6400.0)],
        own_peak_mb=6400.0)
    assert refusal is not None, (
        "a third floor leg was allowed to start beside two that were already growing -- the "
        "launch that cost 1h 09m of compute and produced no artefact")
    assert "19,200" in refusal, refusal


def test_a_second_level_arm_floor_leg_is_refused_at_the_headroom_that_admitted_run_b():
    """The 2026-09-29 08:51Z launch, as arithmetic -- the pair this constant used to admit.

    `longjob-ab5-runa` and `longjob-ab5-runb` were launched 25 s apart as two `--level-arm
    --noise-floor-seeds` legs, on a guest the seat had read at 20 GB free with no run on it. At the
    old 6,400 MB price the pair needed 12,800 MB against ~20,300 MB and was ADMITTED; run A was
    OOM-killed at 1h 10m having written nothing, while run B's cgroup went on past 11 GB. So the
    state is: one leg already running and still small, ~20 GB available, this leg asking to start.

    THE PASS BRANCH IS ASSERTED ON THE SAME GUEST, because the refusal alone is satisfied by a
    price so high that no leg can ever run, and then the floor can never be re-measured -- which
    reads exactly like the defect this exists to prevent. One leg alone on the same 20 GB must
    still start.

    Fires on: restoring `FLOOR_RUN_PEAK_MB = 6400.0` (the pair is admitted again); pricing the
    running leg at its current RSS instead of its shape's peak; a price above ~20 GB (the lone
    leg is refused).
    """
    from tools.run_value_cycle_ab import FLOOR_RUN_PEAK_MB, floor_run_headroom_refusal

    run_a_just_launched = [(3527043, 300.0, FLOOR_RUN_PEAK_MB)]
    refused = floor_run_headroom_refusal(sample_fn=lambda: _obs(20000.0),
                                         legs_fn=lambda: run_a_just_launched)
    assert refused is not None, (
        "a second --level-arm floor leg was admitted beside a first on ~20 GB free -- the pair "
        "that OOM-killed run A at 1h 10m on 2026-09-29")
    assert "longjob-ab5-runb" in refused, (
        "the refusal quotes a peak without naming the completed run that measured it: " + refused)

    assert floor_run_headroom_refusal(sample_fn=lambda: _obs(20000.0),
                                      legs_fn=lambda: []) is None, (
        "one --level-arm floor leg alone on ~20 GB free is refused, so the floor can never be "
        "re-measured on this guest")


def test_a_lone_floor_run_on_an_idle_guest_is_allowed():
    """THE PASS BRANCH MUST BE REACHABLE, or the refusal is a constant that stops all floor work.

    SOLE WITNESS FOR THE PASS BRANCH: no other leg running, ample memory. A guard that refused
    here would make the noise floor unrunnable and would be discovered only as "the bound can
    never be re-measured", which is indistinguishable from the defect it exists to prevent.

    Fires on: returning a refusal unconditionally; requiring headroom for a leg that is not there.
    """
    from tools.run_value_cycle_ab import floor_run_headroom_refusal

    assert floor_run_headroom_refusal(sample_fn=lambda: _obs(18000.0),
                                      legs_fn=lambda: []) is None


def test_a_machine_that_cannot_report_its_memory_refuses_rather_than_assuming_room():
    """ABSENCE REFUSES. "We cannot tell" is a result, and a guard that treats an unreadable
    /proc/meminfo as a clean bill of health fails open on exactly the loaded machine where the
    reading is most likely to fail.

    Fires on: swallowing the exception and returning None; treating a missing `available_mb` as
    unlimited.
    """
    from tools.run_value_cycle_ab import floor_run_headroom_refusal

    def _boom():
        raise OSError("/proc/meminfo is not readable")

    assert floor_run_headroom_refusal(sample_fn=_boom, legs_fn=lambda: []) is not None
    assert floor_run_headroom_refusal(sample_fn=lambda: _obs(None),
                                      legs_fn=lambda: []) is not None


def test_the_leg_census_does_not_count_the_process_asking_the_question(tmp_path):
    """A cmdline grep matches the agent whose own prompt quotes the subject.

    The string that identifies a floor leg is the string a session writes when it talks about one,
    so `pgrep -f` reports a leg that does not exist and the refusal then fires forever on an idle
    guest -- making the bound unmeasurable, which is indistinguishable from the defect the refusal
    exists to prevent.

    DRIVEN ON A FAKE /proc, because the real one cannot witness this. The first version of this
    test asserted `os.getpid()` was absent from the census on the live /proc and claimed in its
    docstring that this process's command line contains the pattern. It does not -- pytest's
    cmdline carries neither `run_value_cycle_ab` nor `--noise-floor-seeds` -- so the assertion was
    vacuous and the mutation that drops the exclusion survived it. Here this process's own entry
    is written to MATCH, which is the only way the exclusion is the thing being measured.

    Fires on: dropping the self/ancestor exclusion from `running_floor_legs`.
    """
    import os

    from tools.run_value_cycle_ab import running_floor_legs

    matching = "python3\x00-m\x00tools.run_value_cycle_ab\x00--noise-floor-seeds\x0011111\x00"
    for pid, rss in ((os.getpid(), 4096), (999001, 8192)):
        d = tmp_path / str(pid)
        d.mkdir()
        (d / "cmdline").write_bytes(matching.encode())
        (d / "status").write_text("PPid:\t1\nVmRSS:\t{} kB\n".format(rss), encoding="utf-8")

    census = running_floor_legs(proc_root=tmp_path)
    assert [pid for pid, _rss, _peak in census] == [999001], (
        "the census counted the process asking the question, so an idle guest reports a floor leg "
        "that does not exist: " + repr(census))
    assert census[0][1] == pytest.approx(8.0)


def test_the_leg_census_sees_a_paired_floor_leg_and_prices_it_at_its_own_peak(tmp_path):
    """THE 2026-09-23 OOM: a floor leg the census could not see, at a price it was not.

    `tools.size_term_paired_floor` is a floor leg by every property this guard cares about --
    hours long, multi-gigabyte, OOM-killable, and the producer of an artefact a seat is waiting
    on -- but its argv carries neither `--noise-floor-seeds` nor `run_value_cycle_ab`. The census
    matched on exactly those two tokens, so the leg was invisible in BOTH directions: it did not
    count itself against what was already running, and nothing launched beside it could count it.
    It was admitted against a 6,400 MB price on 2026-09-23, peaked at 7,878 MB, and was
    OOM-killed at 1h 26m having written nothing -- the same failure, to the shape of the log
    line, that this guard was landed to prevent.

    TWO LEGS OF DIFFERENT SHAPES, which is the part a count cannot express. The census must
    return the paired leg's own price and the noise-floor leg's own, because the caller
    sums them; pricing both at one peak is what the arithmetic did before.

    THE FIXTURE WAS STALE AND THIS TEST WAS RED ON THE TRUNK, found 2026-09-23 while raising the
    paired leg's price. a35c798a2 moved the paired row of `FLOOR_LEG_SHAPES` from `--seeds` to
    `--leg-only` -- correctly, because `--seeds` became an orchestrator that holds no simulation
    state -- and made the orchestrator deliberately INVISIBLE to the census. This fixture kept
    spawning a `--seeds` argv and asserting it was seen, so it asserted the exact behaviour its
    sibling `test_the_leg_census_prices_a_leg_and_not_its_orchestrator` asserts must NOT happen.
    Two controls over one census disagreeing with each other is how long a red can sit unread.

    AND THE PRICE IS NO LONGER PINNED AS A LITERAL. It read `pytest.approx(7800.0)`, so raising
    the constant to the measured figure reddened a control that was supposed to be about the two
    shapes having DIFFERENT prices. A control keyed to today's answer goes red when the number
    becomes more honest; the claim here is the relation, and the relation is what is asserted.

    Fires on: dropping the paired entry from FLOOR_LEG_SHAPES (the leg vanishes); giving both
    entries the same peak (the paired leg is under-priced); matching the paired leg's module
    without requiring its flag as a token.
    """
    from tools.run_value_cycle_ab import (
        FLOOR_RUN_PEAK_MB,
        PAIRED_FLOOR_LEG_PEAK_MB,
        running_floor_legs,
    )

    entries = {
        999010: ["python3", "-m", "tools.size_term_paired_floor",
                 "--leg-only", "5101", "--configuration", "blind"],
        999011: ["python3", "-m", "tools.run_value_cycle_ab",
                 "--noise-floor-seeds", "11111,22222"],
    }
    for pid, argv in entries.items():
        d = tmp_path / str(pid)
        d.mkdir()
        (d / "cmdline").write_bytes(("\x00".join(argv) + "\x00").encode())
        (d / "status").write_text("PPid:\t1\nVmRSS:\t4096 kB\n", encoding="utf-8")

    census = {pid: peak for pid, _rss, peak in running_floor_legs(proc_root=tmp_path)}
    assert 999010 in census, (
        "the paired floor leg was invisible to the census that exists to stop it being "
        "OOM-killed: " + repr(census))
    assert census[999010] == pytest.approx(PAIRED_FLOOR_LEG_PEAK_MB), (
        "the paired leg was priced at something other than the leg constant")
    assert census[999011] == pytest.approx(FLOOR_RUN_PEAK_MB), (
        "the noise-floor leg's own price moved when the paired shape was added")
    # DIFFERENT, NOT LARGER. This read `>` -- "a paired leg carries two worlds, so it costs more"
    # -- and the ordering was itself today's answer: it held only while the noise-floor price was a
    # kill's floor. Re-measured from a completed `--level-arm` leg on 2026-09-29, the noise-floor
    # shape now costs MORE than a paired leg. What the census owes the caller is a price per shape.
    assert census[999010] != census[999011], (
        "the two leg shapes collapsed to one price, which is the conflation that admitted the "
        "2026-09-23 run")


def test_a_paired_leg_beside_a_noise_floor_leg_is_refused_on_the_sum_not_a_multiple(tmp_path):
    """THE ARITHMETIC, on the two shapes rather than on a count.

    SOLE WITNESS FOR THE MIXED-SHAPE SUM. A guest offering 14,000 MB with one noise-floor leg
    running at 6,400 MB: a paired leg needs 6,400 + 7,800 = 14,200 MB and must be refused, while
    the old `peak x (n+1)` arithmetic asks for 12,800 MB and waves it through. The 200 MB margin
    is deliberate -- it is inside the 1,400 MB the old arithmetic under-counted by, so ONLY the
    per-shape sum can produce this verdict.

    THE PASS BRANCH IS ASSERTED BESIDE IT over the same shapes, because a guard that refused
    every paired run would satisfy the refusal leg above and make the instrument unrunnable --
    which is indistinguishable from the defect this exists to prevent.

    Fires on: restoring `FLOOR_RUN_PEAK_MB * (len(legs) + 1)`; ignoring `own_peak_mb` and
    defaulting the caller to the noise-floor peak; summing the legs but pricing the caller at the
    sibling's constant.
    """
    from tools.run_value_cycle_ab import (
        PAIRED_FLOOR_RUN_PEAK_MB,
        floor_run_headroom_refusal,
    )

    one_noise_leg = [(101, 500.0, 6400.0)]

    refused = floor_run_headroom_refusal(
        sample_fn=lambda: _obs(13500.0), legs_fn=lambda: one_noise_leg,
        own_peak_mb=PAIRED_FLOOR_RUN_PEAK_MB)
    assert refused is not None, (
        "a paired leg was admitted beside a noise-floor leg on a guest that can hold neither "
        "pair of peaks -- the 2026-09-23 launch, which died at 1h 26m writing nothing")
    assert "14,200" in refused, refused

    assert floor_run_headroom_refusal(
        sample_fn=lambda: _obs(20000.0), legs_fn=lambda: one_noise_leg,
        own_peak_mb=PAIRED_FLOOR_RUN_PEAK_MB) is None, (
        "the paired leg is refused even where both peaks fit, so the instrument can never run "
        "and its bound can never be measured")


def test_the_leg_census_does_not_count_a_sibling_shell_quoting_the_command(tmp_path):
    """A shell carries the whole pipeline as ONE argv element, and it is nobody's ancestor.

    SOLE WITNESS FOR THE TOKEN TEST, distinct from the self/ancestor exclusion above: this entry
    is neither this process nor an ancestor of it, so only the argv-token discriminator can reject
    it.

    FOUND BY RUNNING THE REFUSAL, NOT BY READING IT. On its first live invocation the census
    reported THREE legs on a machine running two -- the third being the shell of the very command
    asking. Over-counting is the dangerous direction: it refuses floor runs that would have
    fitted, so the bound can never be re-measured, which is the failure the refusal exists to
    prevent. Same class as `pgrep -f` matching the agent whose prompt quotes the subject.

    Fires on: matching `--noise-floor-seeds` as a substring of the joined cmdline rather than as
    its own argv token.
    """
    from tools.run_value_cycle_ab import running_floor_legs

    entries = {
        999002: ["bash", "-c",
                 "timeout 300 python3 -m tools.run_value_cycle_ab --level-arm "
                 "--noise-floor-seeds 11111,22222 --out /tmp/x.json | grep -v WARNING"],
        999003: ["python3", "-m", "tools.run_value_cycle_ab", "--level-arm",
                 "--noise-floor-seeds", "11111,22222"],
    }
    for pid, argv in entries.items():
        d = tmp_path / str(pid)
        d.mkdir()
        (d / "cmdline").write_bytes(("\x00".join(argv) + "\x00").encode())
        (d / "status").write_text("PPid:\t1\nVmRSS:\t4096 kB\n", encoding="utf-8")

    census = running_floor_legs(proc_root=tmp_path)
    assert [pid for pid, _rss, _peak in census] == [999003], (
        "a sibling shell quoting the command was counted as a running floor leg, so the refusal "
        "fires on a guest that has room: " + repr(census))


def _fake_proc(root, entries):
    """`entries` is {pid: (ppid, rss_kb, argv)}; writes the two files the census reads."""
    for pid, (ppid, rss_kb, argv) in entries.items():
        d = root / str(pid)
        d.mkdir()
        (d / "cmdline").write_bytes(("\x00".join(argv) + "\x00").encode())
        (d / "status").write_text(f"PPid:\t{ppid}\nVmRSS:\t{rss_kb} kB\n", encoding="utf-8")


def test_a_timed_floor_leg_is_one_leg_not_its_wrapper_plus_its_child(tmp_path):
    """`/usr/bin/time -v` around a floor leg is ONE leg, and two unrelated legs are still two.

    THE 2026-10-02 17:16Z PAIR, as it stood: the wrapper (pid 347062, 1.7 MB) carries both the
    module and `--noise-floor-seeds` as its own argv tokens, so the token test counted it AND its
    python child (347063) -- two legs at 11,200 MB each -- and a floor beside them was asked for
    33,600 MB where one leg plus itself needed 22,400 MB. Every timed leg of the depth-vs-width
    family was priced double.

    THE SECOND ARM IS WHAT STOPS A FIX THAT COUNTS EVERYTHING ONCE: two legs with no ancestry
    between them must still be two, and the refusal over them must still be reachable.

    Fires on: dropping the wrapper collapse (arm 1 counts 2); collapsing every match to one leg,
    or keying the collapse to anything but ancestry (arm 2 counts 1); keeping the wrapper instead
    of the child (arm 1 names 347062).
    """
    from tools.run_value_cycle_ab import (
        FLOOR_RUN_PEAK_MB,
        floor_run_headroom_refusal,
        running_floor_legs,
    )

    leg = ["python3", "-m", "tools.run_value_cycle_ab", "--level-arm",
           "--noise-floor-seeds", "11111,22222", "--out", "/tmp/x.json"]
    timed = tmp_path / "timed"
    timed.mkdir()
    _fake_proc(timed, {347062: (1, 1741, ["/usr/bin/time", "-v", *leg]),
                       347063: (347062, 3_000_000, leg)})
    apart = tmp_path / "apart"
    apart.mkdir()
    _fake_proc(apart, {347070: (1, 3_000_000, leg), 347071: (1, 3_000_000, leg)})

    timed_legs = running_floor_legs(proc_root=timed)
    assert [pid for pid, _rss, _peak in timed_legs] == [347063], (
        "a timed floor leg was counted as its wrapper plus its child, or as the 1.7 MB wrapper "
        "instead of the process that grows: " + repr(timed_legs))
    apart_legs = running_floor_legs(proc_root=apart)
    assert sorted(pid for pid, _rss, _peak in apart_legs) == [347070, 347071], (
        "two unrelated floor legs collapsed to one, so the census under-prices the guest in the "
        "fatal direction: " + repr(apart_legs))

    # The price the refusal then asks for, on a guest whose headroom (available + the RSS the
    # legs already hold) is 2.5 peaks: one leg plus the caller fits, two legs plus it do not.
    def verdict(legs):
        held = sum(rss for _p, rss, _pk in legs)
        return floor_run_headroom_refusal(
            sample_fn=lambda: _obs(2.5 * FLOOR_RUN_PEAK_MB - held), legs_fn=lambda: legs)

    assert verdict(timed_legs) is None, (
        "a floor beside ONE timed leg was refused on a guest that holds both peaks")
    refused = verdict(apart_legs)
    assert refused is not None and f"{3 * FLOOR_RUN_PEAK_MB:,.0f}" in refused, refused


# ---------------------------------------------------------------------------
# 8. WHICH BOOK THE FLOOR WAS DRAWN OVER -- and why the two halves of a book
#    identity behave in opposite ways
# ---------------------------------------------------------------------------
#
# THE DEFECT, from SEAT_FINDING_THE_NOISE_FLOOR_CARRIES_NO_BOOK_IDENTITY_SO_THE_PAIRING_RULE_IS_A_
# STAMP_PROXY_WRONG_IN_BOTH_DIRECTIONS_2026-09-09. `contrast_bounds` gates every directional claim
# on the value-arms page on this floor's spread, and whether a given floor may bound a given run
# was decided from `generated_at` -- because there was nothing else in the artefact to decide it
# from. A stamp is wrong in both directions and both were MEASURED: it refused a pair proven to be
# the same world, and it admitted a floor from world `ffffffffffffffff` as the bound on the live
# run on one second of stamp order. The property all of it proxies for is *was this spread drawn
# over the book this figure is made of*, and only a book identity can answer that.
#
# THE TRAP THIS SECTION IS REALLY GUARDING. A noise floor re-runs the same book once per seed, and
# moving the elasticity assignment moves who churns and therefore who settles. So the DECLARED half
# of a book identity (the segments the run was given) is identical on every seed and the REALISED
# half (the counts the seed's own churn produced) is not, by construction. A rule that compared the
# whole block would refuse every honest floor; a rule that compared none of it is the stamp proxy
# again. `test_seeds_whose_REALISED_counts_differ_are_the_normal_case` is the leg that separates
# them, and it is the one a plausible "tighten the refusal" edit fails.


def _runner_with_book(book, clock="settled-realised"):
    """A three-arm result carrying `book` as its control arm's identity, still moving with the draw."""
    def _run() -> dict:
        result = _runner_declaring(clock)()
        result["book_identity"] = {"control_arm": book, "same_book_across_arms": True}
        return result
    return _run


def _book(segments=("resi", "SME"), settled=164, resolved_from="curriculum"):
    return {
        "served_segments": list(segments),
        "served_segments_resolved_from": resolved_from,
        "served_segments_override_env": None,
        "billing_accounts_settled_in_window": settled,
        "with_an_electricity_leg": settled - 18,
        "with_a_gas_leg": settled - 59,
        "dual_fuel": settled - 77,
        "accounts_at_end_of_window": 73,
    }


def test_the_book_block_can_be_populated_AND_withheld_over_the_whole_partition():
    """REACHABILITY FIRST, both ways, before any leg asserts what the block says.

    A guard that populates nothing passes every "it withheld correctly" leg below, and a producer
    that populates unconditionally passes every "it named the book" leg. Neither is separable from
    the working mechanism without a control over the whole partition -- learned three times in one
    afternoon through three different doors.
    """
    named = noise_floor([11111, 22222], runner=_runner_with_book(_book()))["book_identity"]
    silent = noise_floor([11111, 22222], runner=_fake_runner)["book_identity"]

    assert named["declared"] and silent["declared"] is None, (
        "the block is not able to take both branches, so nothing below measures anything: "
        "named={!r} silent={!r}".format(named["declared"], silent["declared"]))


def test_the_floor_names_the_book_ITS_OWN_SEEDS_ran_over():
    """Fires on: writing the segments down here, or dropping the block back to absent."""
    for segments in (("resi", "SME"), ("resi",)):
        floor = noise_floor([11111, 22222], runner=_runner_with_book(_book(segments=segments)))
        block = floor["book_identity"]
        assert block["declared"] == {
            "served_segments": tuple(segments),
            "served_segments_resolved_from": "curriculum",
            "served_segments_override_env": None,
        }, "the floor published {!r} where its seeds ran over {!r}".format(
            block["declared"], segments)
        assert block["unavailable_because"] is None
        assert block["seeds_that_recorded_no_book"] == 0


def test_a_run_that_records_no_book_leaves_the_floor_UNPAIRABLE_not_guessed():
    """The consumer must be able to see that it cannot pair. A `None` is what stops it; a block
    filled in from the current curriculum would report a book this floor may never have run over --
    the same fail-open `book_identity` itself fails closed on, one artefact up."""
    block = noise_floor([11111, 22222], runner=_fake_runner)["book_identity"]

    assert block["declared"] is None
    assert block["seeds_that_recorded_no_book"] == 2
    assert "2 of 2 seeds recorded no book" in block["unavailable_because"]


def test_a_PARTIAL_record_does_not_pair_on_the_seeds_that_did_declare():
    """One seed silent is not "the floor's book is what the other one said". Taking the declared
    half from the seeds that have it pairs the whole spread on a book part of it never ran over,
    and the part that did not is exactly the part a reader cannot check."""
    seen = {"n": 0}

    def _one_silent():
        # The silent seed declares the same CLOCK, so the clock refusal one section up cannot be
        # what makes this pass -- the only thing that differs between the two seeds is the book.
        seen["n"] += 1
        return (_runner_with_book(_book())() if seen["n"] == 1
                else _runner_declaring("settled-realised")())

    block = noise_floor([11111, 22222], runner=_one_silent)["book_identity"]
    assert block["declared"] is None, (
        "a floor with one silent seed published a book identity anyway: " + repr(block))
    assert "1 of 2 seeds recorded no book" in block["unavailable_because"]


def test_seeds_drawn_over_DIFFERENT_books_are_refused_rather_than_reconciled():
    """Same argument as the clock refusal one section up: repeated draws over two populations are
    not repeated draws of one quantity, so no error bar can be taken from them."""
    seen = {"n": 0}

    def _alternating_books():
        seen["n"] += 1
        segments = ("resi", "SME") if seen["n"] == 1 else ("SME",)
        return _runner_with_book(_book(segments=segments))()

    with pytest.raises(AssertionError, match="different books"):
        noise_floor([11111, 22222], runner=_alternating_books)


def test_seeds_whose_REALISED_counts_differ_are_the_normal_case_and_not_a_mixed_floor():
    """THE LEG THAT SEPARATES THE TWO HALVES, and the reason the refusal above is scoped.

    Re-drawing the elasticity moves who churns, so two seeds of the SAME book settle different
    numbers of accounts. A refusal keyed to the whole `book_identity` block would fire here -- on
    every real floor ever produced -- and the obvious repair, loosening it until this passes, is
    what would put the declared half back out of scope. Both directions are asserted in one place
    so neither edit can be made without meeting the other.
    """
    seen = {"n": 0}

    def _same_book_different_outcomes():
        seen["n"] += 1
        return _runner_with_book(_book(settled=164 if seen["n"] == 1 else 151))()

    block = noise_floor([11111, 22222], runner=_same_book_different_outcomes)["book_identity"]

    assert block["declared"] == {
        "served_segments": ("resi", "SME"),
        "served_segments_resolved_from": "curriculum",
        "served_segments_override_env": None,
    }, "a floor of one book was refused or blanked because its seeds churned differently"
    # The range is published rather than reconciled, and it is NOT a pairing key.
    assert block["realised_across_seeds"]["billing_accounts_settled_in_window"] == {
        "min": 151, "max": 164, "n": 2}
    assert "never on `realised_across_seeds`" in block["how_a_consumer_should_pair_this"]


def _seeds_in_weather(*worlds):
    """A runner whose Nth seed ran in `worlds[N]` -- a (before, after) bracket, same book."""
    seen = {"n": 0}

    def _run():
        before, after = worlds[seen["n"]]
        seen["n"] += 1
        return _runner_with_book(dict(_book(), weather_store_before_arm=before,
                                      weather_store_after_arm=after))()
    return _run


def test_the_weather_reconciliation_reaches_every_state_across_seeds():
    """PARTITION CONTROL over the floor's weather axis, in one test: agreement names the store,
    a store swapped BETWEEN seeds or INSIDE one seed's arm refuses, and an unrecorded bracket
    (a seed from before 2026-09-29) blanks it with a reason rather than pairing on the others.

    Fires on: the refusal removed (the swap pairs as one floor -- the 2026-09-29 shape one level
    up), the refusal made unconditional, or a partial record reported as agreement.
    """
    same = noise_floor([11111, 22222], runner=_seeds_in_weather(("w1", "w1"), ("w1", "w1")))
    partial = noise_floor([11111, 22222], runner=_seeds_in_weather(("w1", "w1"), (None, "w1")))
    assert same["book_identity"]["weather_store"] == "w1"
    assert same["book_identity"]["weather_store_unavailable_because"] is None
    assert partial["book_identity"]["weather_store"] is None
    assert "1 of 4 weather-store brackets" in (
        partial["book_identity"]["weather_store_unavailable_because"])
    # The book is unchanged by the weather axis: it still pairs on `declared`.
    assert partial["book_identity"]["declared"] is not None

    for between_or_inside in ((("w1", "w1"), ("w2", "w2")), (("w1", "w1"), ("w1", "w2"))):
        with pytest.raises(AssertionError, match="2 different weather stores"):
            noise_floor([11111, 22222], runner=_seeds_in_weather(*between_or_inside))


def test_each_seed_row_carries_the_book_size_the_range_is_taken_over():
    """A published range whose rows a reader cannot check is a figure to be trusted rather than
    re-answered, which is the shape every other spread in this artefact already avoids."""
    seen = {"n": 0}

    def _same_book_different_outcomes():
        seen["n"] += 1
        return _runner_with_book(_book(settled=164 if seen["n"] == 1 else 151))()

    floor = noise_floor([11111, 22222], runner=_same_book_different_outcomes)
    assert [r["billing_accounts_settled_in_window"] for r in floor["seeds"]] == [164, 151]


# --- WHICH TREE DREW EACH LEG -----------------------------------------------------------------
# The defect: `decompose_floor` refuses legs from two WORLDS on the ground that a variance measured
# over one departure level is not a component of a variance measured over another -- and never asks
# the same question of the CODE, which is what actually decides the call stream the three floor
# legs are supposed to partition. Filed as
# `SEAT_FINDING_THE_FLOOR_DECOMPOSITION_CHECKS_THE_WORLD_AND_NOT_THE_TREE_2026-09-10`.

def _stamped(leg, commit):
    """The same fixture leg, carrying the `producing_commit` every real leg has always carried."""
    return dict(leg, producing_commit={"commit": commit, "unavailable_because": None})


def test_the_four_legs_TREES_are_recorded_and_every_verdict_is_reachable():
    """One control over the whole partition, not a leg per branch.

    `floor_legs_ran_on_one_tree` is a guard on a rare condition, and a guard that answers the same
    way to everything passes every per-branch test written for it. So all three of its states are
    asserted reachable HERE, in one place, from fixtures that differ only in the stamps.
    """
    from tools.run_value_cycle_ab import trees_the_legs_ran_on
    one, other = "c066c114b", "04361d6c7"
    agreeing = trees_the_legs_ran_on(
        _stamped(_leg("all", (-1400.0, 0.0, 1400.0)), one),
        _stamped(_leg("only", (-1300.0, 0.0, 1300.0)), one),
        _stamped(_leg("except", (-500.0, 0.0, 500.0)), one),
        _stamped(_three_arm(1000.0), other))
    split = trees_the_legs_ran_on(
        _stamped(_leg("all", (-1400.0, 0.0, 1400.0)), one),
        _stamped(_leg("only", (-1300.0, 0.0, 1300.0)), other),
        _stamped(_leg("except", (-500.0, 0.0, 500.0)), one),
        _stamped(_three_arm(1000.0), one))
    unstamped = trees_the_legs_ran_on(
        _leg("all", (-1400.0, 0.0, 1400.0)),
        _stamped(_leg("only", (-1300.0, 0.0, 1300.0)), one),
        _stamped(_leg("except", (-500.0, 0.0, 500.0)), one),
        _stamped(_three_arm(1000.0), one))

    # THE PARTITION IS REACHABLE: true, false and unknown all occur, so neither the agreeing nor
    # the disagreeing verdict is this function's constant answer.
    assert (agreeing["floor_legs_ran_on_one_tree"] is True
            and split["floor_legs_ran_on_one_tree"] is False
            and unstamped["floor_legs_ran_on_one_tree"] is None)

    # The commits are NAMED, not just counted -- a reader who disagrees with the verdict has to be
    # able to go and diff the two trees, which is exactly what settled today's benign instance.
    assert agreeing["commits"] == {"undecomposed": one, "only": one, "except": one,
                                   "three_arm": other}
    assert unstamped["commits"]["undecomposed"] is None
    assert "undecomposed" in unstamped["unavailable_because"]
    assert agreeing["unavailable_because"] is None


def test_an_unstamped_leg_reads_UNKNOWN_and_never_as_a_match():
    """The flattering default is the defect. Every artefact predating the `producing_commit` stamp
    would otherwise render as the cleanest provenance in the file -- an absence reading as a pass,
    which is the fail-silent shape this whole suite exists for."""
    from tools.run_value_cycle_ab import trees_the_legs_ran_on
    nothing_stamped = trees_the_legs_ran_on(
        _leg("all", (-1400.0, 0.0, 1400.0)), _leg("only", (-1300.0, 0.0, 1300.0)),
        _leg("except", (-500.0, 0.0, 500.0)), _three_arm(1000.0))
    assert nothing_stamped["floor_legs_ran_on_one_tree"] is None
    assert nothing_stamped["contrast_drawn_by_the_same_tree"] is None
    assert nothing_stamped["unavailable_because"]


def test_the_contrasts_tree_is_the_WEAKER_question_and_is_asked_separately():
    """A floor and the figure it bounds from two trees is a bound short by one question. Two halves
    of a partition from two trees is a broken partition. Collapsing them into one boolean would
    make the second invisible behind the first, which is already amber on the page."""
    from tools.run_value_cycle_ab import trees_the_legs_ran_on
    one, other = "c066c114b", "04361d6c7"
    # The shape this turn's own decomposition will have: floor legs agree, contrast does not.
    live = trees_the_legs_ran_on(
        _stamped(_leg("all", (-1400.0, 0.0, 1400.0)), one),
        _stamped(_leg("only", (-1300.0, 0.0, 1300.0)), one),
        _stamped(_leg("except", (-500.0, 0.0, 500.0)), one),
        _stamped(_three_arm(1000.0), other))
    assert live["floor_legs_ran_on_one_tree"] is True
    assert live["contrast_drawn_by_the_same_tree"] is False

    # And when the floor legs DISAGREE the contrast question is withheld rather than answered
    # against an arbitrarily chosen one of three trees -- that would be a different question
    # wearing this key's name.
    broken = trees_the_legs_ran_on(
        _stamped(_leg("all", (-1400.0, 0.0, 1400.0)), one),
        _stamped(_leg("only", (-1300.0, 0.0, 1300.0)), other),
        _stamped(_leg("except", (-500.0, 0.0, 500.0)), one),
        _stamped(_three_arm(1000.0), one))
    assert broken["contrast_drawn_by_the_same_tree"] is None


def test_legs_from_two_trees_are_RECORDED_and_never_refused():
    """Keyed to the property, not to today's answer.

    The decomposition on disk is built from legs at `1d821e12b` and `416e829c7` -- two commits
    whose diff over `simulation/`, `company/` and `saas/` is empty. A refusal keyed to hash
    equality would refuse that correct artefact. So the split still computes, and the trees are
    published beside it for the consumer to weigh.
    """
    from tools.run_value_cycle_ab import decompose_floor, trees_the_legs_ran_on  # noqa: F401
    split = decompose_floor(
        _stamped(_leg("all", (-1400.0, 0.0, 1400.0)), "1d821e12b"),
        _stamped(_leg("only", (-1300.0, 0.0, 1300.0)), "416e829c7"),
        _stamped(_leg("except", (-500.0, 0.0, 500.0)), "416e829c7"),
        _stamped(_three_arm(1000.0), "416e829c7"))
    assert split["available"] is True, "a tree difference was turned into a refusal"
    assert split["trees_the_legs_ran_on"]["floor_legs_ran_on_one_tree"] is False
    assert split["priced_share_of_variance"] > 0.0, "the split stopped being computed"


def test_a_rest_of_book_ZERO_publishes_what_it_was_measured_over():
    """A spread of zero is a result or the shape of the instrument, and the share cannot tell them
    apart.

    `priced_share_of_variance == 1.0` says the priced households carry all the noise. It says that
    identically whether the `except` leg re-drew half the book or five households -- and on the
    2026-09-08 book it would say it over a complement of NOTHING, because the arm's priced roster
    covers all 67 accounts that draw an elasticity. So the counts the zero rests on are published
    beside it, and this control moves when they do.
    """
    from tools.run_value_cycle_ab import decompose_floor

    def _except_leg(accounts, redrawn, draws):
        leg = _leg("except", (0.0, 0.0, 0.0))
        for row in leg["seeds"]:
            row.update(accounts_redrawn=accounts, elasticity_redrawn=redrawn,
                       elasticity_draws=draws)
        return leg

    thin = decompose_floor(_leg("all", (-1400.0, 0.0, 1400.0)),
                           _leg("only", (-1400.0, 0.0, 1400.0)),
                           _except_leg(5, 15, 350), _three_arm(1000.0))
    fat = decompose_floor(_leg("all", (-1400.0, 0.0, 1400.0)),
                          _leg("only", (-1400.0, 0.0, 1400.0)),
                          _except_leg(180, 900, 1250), _three_arm(1000.0))

    # The two artefacts agree on every verdict the page reads -- which is exactly the problem, and
    # exactly why the counts have to be somewhere a reader can reach.
    #
    # THE SHARE USED TO BE `1.0` ON BOTH SIDES HERE, AND THAT LINE IS CORRECTED IN PLACE (2026-09-10)
    # rather than deleted. It was true and it was the defect: a 1.0 published identically over five
    # households and over a hundred and eighty is not a measurement, and `decompose_floor` now
    # withdraws it and every key downstream of it. Both readings are still IDENTICAL, which is the
    # property this control is about; what changed is that the identical reading is now a `None`
    # naming its reason instead of a figure a producer would read as established. The counts below
    # are what still separates the two, and they are why they have to be published.
    assert thin["rest_of_book_sd_gbp"] == fat["rest_of_book_sd_gbp"] == 0.0
    assert thin["priced_share_of_variance"] is fat["priced_share_of_variance"] is None

    assert thin["rest_of_book_measured_over"]["accounts_redrawn_per_seed"] == [5]
    assert thin["rest_of_book_measured_over"]["elasticity_calls_redrawn_per_seed"] == [15]
    assert thin["rest_of_book_measured_over"]["elasticity_calls_in_the_run_per_seed"] == [350]
    assert fat["rest_of_book_measured_over"]["accounts_redrawn_per_seed"] == [180]
    # NOT the same field for both -- a control that reported the same counts either side would be
    # publishing a constant where it means to publish a sample size.
    assert (thin["rest_of_book_measured_over"]["accounts_redrawn_per_seed"]
            != fat["rest_of_book_measured_over"]["accounts_redrawn_per_seed"])


def test_a_leg_whose_seeds_disagree_about_the_complement_publishes_ALL_the_counts():
    """`accounts_redrawn` moves between seeds -- the nine-seed `all` leg's own rows run 66 and 67 --
    because the elasticity feeds the churn decision and a re-draw moves who is offered a renewal.
    Averaging that would invent a sample size no seed had; withholding it would lose the one number
    that says how thin the half is. Both are published, sorted, as the set the seeds produced."""
    from tools.run_value_cycle_ab import decompose_floor

    leg = _leg("except", (0.0, 0.0, 0.0))
    for row, n in zip(leg["seeds"], (5, 6, 5)):
        row.update(accounts_redrawn=n, elasticity_redrawn=n * 3, elasticity_draws=350)
    split = decompose_floor(_leg("all", (-1400.0, 0.0, 1400.0)),
                            _leg("only", (-1400.0, 0.0, 1400.0)), leg, _three_arm(1000.0))
    assert split["rest_of_book_measured_over"]["accounts_redrawn_per_seed"] == [5, 6]
    assert split["rest_of_book_measured_over"]["elasticity_calls_redrawn_per_seed"] == [15, 18]


# ---------------------------------------------------------------------------
# 12. WHEN THE HALF BEING SPLIT OFF CARRIED NO VARIANCE AT ALL
# ---------------------------------------------------------------------------

def test_a_rest_of_book_half_with_NO_variance_withdraws_every_key_derived_from_it():
    """A `v_except` of exactly zero makes eleven published keys algebra, and they were published.

    THE DEFECT (filed 2026-09-10, `SEAT_FINDING_THE_FLOOR_DECOMPOSITIONS_REST_OF_BOOK_HALF_IS_
    EMPTY_ON_THIS_BOOK_SO_ITS_SHARE_IS_AN_IDENTITY`). Three `except` seeds returned one identical
    `value_advantage_gbp`, and the artefact went out with `priced_share_of_variance: 1.0`,
    `irreducible_sd_gbp: 0.0`, `larger_settled_book_would_resolve_it: true`,
    `share_is_decisive: true` and `priced_decisions_needed: 19`. Not one of them could have come
    out any other way: they are what x/(x+0), sqrt(0) and "any contrast exceeds zero" return. A
    human reader was protected by the page's book guard; the next PRODUCER reading the file was not,
    and "a larger settled book resolves this" is exactly the claim that goes load-bearing.

    BOTH SIDES OF THE PARTITION, in one control, because a withdrawal that fires on everything
    passes every check that only asks whether it refused. The moving half below is the identical
    fixture with ONE number changed.
    """
    from tools.run_value_cycle_ab import (
        KEYS_DERIVED_FROM_THE_REST_OF_BOOK_HALF,
        decompose_floor,
    )

    def _split(except_values):
        # `accounts_redrawn` on the `only` leg, because `independent_draws_needed` is among the
        # withdrawn keys and a fixture that left it `None` for a second reason would report the
        # withdrawal as working on the half where it is meant NOT to fire.
        only = _leg("only", (-1300.0, 0.0, 1300.0))
        for row in only["seeds"]:
            row.update(accounts_redrawn=66)
        return decompose_floor(_leg("all", (-1400.0, 0.0, 1400.0)), only,
                               _leg("except", except_values), _three_arm(4000.0))

    empty = _split((2176.657272, 2176.657272, 2176.657272))
    moved = _split((2176.657272, 2176.657272, 2076.657272))

    # THE RARE BRANCH IS REACHABLE AND THE ORDINARY ONE STILL RUNS -- asserted before either is
    # asked what it says, because a producer that withdrew unconditionally would satisfy every
    # assertion below about `empty` and none of the ones about `moved`.
    assert empty["rest_of_book_half_is_degenerate"] and not moved["rest_of_book_half_is_degenerate"]
    assert empty["available"] and moved["available"], (
        "the decomposition was refused whole -- the priced half is a real measurement and stays")

    for key in KEYS_DERIVED_FROM_THE_REST_OF_BOOK_HALF:
        assert empty[key] is None, (
            "{!r} survived an `except` half with no variance; it is an algebraic identity there "
            "and a `None` is the only reading a consumer cannot mistake for a measurement"
            .format(key))
        assert moved[key] is not None, (
            "{!r} was withdrawn from a leg that DID move -- the withdrawal fires on more than the "
            "defect and takes real measurements with it".format(key))
    assert empty["keys_withdrawn"] == list(KEYS_DERIVED_FROM_THE_REST_OF_BOOK_HALF)
    assert moved["keys_withdrawn"] == []

    # THE RAW LEG SPREAD IS NOT WITHDRAWN. It is honestly zero; `irreducible_sd_gbp` is the same
    # number wearing the claim that no book gets under it, and it is the claim that has no support.
    assert empty["rest_of_book_sd_gbp"] == 0.0
    assert empty["priced_side_sd_gbp"] == pytest.approx(1300.0, rel=1e-6)

    why = empty["why_those_keys_are_withdrawn"]
    assert why and "value_advantage_gbp" not in why and "selection_gbp" in why, (
        "the reason does not name the contrast whose seeds were identical, so a reader cannot "
        "check the claim against the leg")
    assert moved["why_those_keys_are_withdrawn"] is None
    assert moved["what_would_make_the_rest_of_book_half_measurable"] is None
    assert "roster swallows the complement" in (
        empty["what_would_make_the_rest_of_book_half_measurable"] or ""), (
        "the artefact names no mechanism, so 'more seeds' and 'a bigger book' -- both wrong here "
        "-- are what the next reader reaches for")


def test_the_withdrawal_list_cannot_name_a_key_the_decomposition_stopped_publishing():
    """The withdrawal is a list of key names against a dict built somewhere else, and a rename in
    one and not the other withdraws nothing while the key goes on being published under its new
    name -- silently, in the flattering direction. The producer raises instead."""
    from tools import run_value_cycle_ab as mod

    original = mod.KEYS_DERIVED_FROM_THE_REST_OF_BOOK_HALF
    try:
        mod.KEYS_DERIVED_FROM_THE_REST_OF_BOOK_HALF = original + ("priced_share_of_varience",)
        with pytest.raises(KeyError, match="priced_share_of_varience"):
            mod.decompose_floor(_leg("all", (-1400.0, 0.0, 1400.0)),
                                _leg("only", (-1300.0, 0.0, 1300.0)),
                                _leg("except", (-500.0, 0.0, 500.0)), _three_arm(4000.0))
    finally:
        mod.KEYS_DERIVED_FROM_THE_REST_OF_BOOK_HALF = original


def test_the_decision_unit_names_its_assumption_whether_or_not_the_draw_count_is_known():
    """`what_each_count_counts` says the independent DRAW is the only sample size here, and the
    artefact publishes `priced_decisions_needed` beside it with `independent_draws_this_book` at
    `null`. Read together that is a contradiction. It is not one -- `times_this_book` is scale-free
    and the decision count is that multiplier in a unit -- but the step between them is an
    assumption, and it was unstated, which is how the reader arrives at the contradiction.

    STATED IN BOTH BRANCHES: an assumption printed only when it fails reads as an exception rather
    than as what the figure always rested on."""
    from tools.run_value_cycle_ab import decompose_floor

    def _split(redrawn_per_seed):
        only = _leg("only", (-1300.0, 0.0, 1300.0))
        for row, n in zip(only["seeds"], redrawn_per_seed):
            row.update(accounts_redrawn=n)
        return decompose_floor(_leg("all", (-1400.0, 0.0, 1400.0)), only,
                               _leg("except", (-500.0, 0.0, 500.0)), _three_arm(4000.0, priced=104))

    known = _split((66, 66, 66))
    withheld = _split((66, 67, 66))

    assert known["independent_draws_this_book"] == 66
    assert withheld["independent_draws_this_book"] is None, (
        "seeds that disagree about the sample size were averaged into one -- a figure no seed had")
    assert "104 decisions to 66 independent draws" in known["what_the_decision_unit_assumes"], (
        "the assumption is stated without the ratio it rests on, so a reader cannot weigh it")
    assert "cannot be checked" in withheld["what_the_decision_unit_assumes"], (
        "the decision count is published as a sample-size statement while the sample size itself "
        "is withheld, and nothing on the artefact says the step between them is unchecked")
    # AND THE MULTIPLIER SURVIVES BOTH WAYS. Withdrawing a real, scale-free measurement because its
    # unit needs an assumption would be the mirror defect.
    assert known["priced_decisions_needed"] and withheld["priced_decisions_needed"]


# ---------------------------------------------------------------------------
# HOW FAR FROM A SIGN, AND FOLDING SEVERAL RUNS INTO ONE FAMILY
# ---------------------------------------------------------------------------
#
# THE DEFECT (2026-09-10). The floor published `selection_distinguishable_from_zero: false` and
# stopped, so a reader could not tell "unstateable by a hair" from "unstateable by a mile" -- and
# those license opposite decisions about whether to spend six machine-hours on more draws. At the
# nine-seed family the true answer was three more seeds. The Lane 0 direction that commissioned
# the extension quoted `sems_from_zero`, `sems_needed_to_state_a_sign` and
# `seeds_needed_to_state_a_sign` as figures the artefact and the page already carried;
# `grep -rn sems_from_zero` over the whole tree returned nothing.
#
# AND THE SECOND HALF: a draw costs three full decade passes at a 6.4 GB peak, so seeds arrive a
# few at a time, from different lanes, at different commits. Without a fold the only way to grow
# the family was to re-run it, discarding every seed already paid for.

def _floor(seeds_and_values, *, commit="aaaaaaaa1", world="W", mode="all",
           clock="settled-realised", symbol="simulation.population_draw.price_elasticity"):
    """A floor artefact carrying just the fields a fold reads. Shaped like `noise_floor`'s."""
    return {
        "generated_at": "2026-09-10T00:00:00Z",
        "producing_commit": {"commit": commit},
        "world_identity": {"digest": world},
        "clock": clock,
        "redraw_scope": {"mode": mode},
        "symbol_patched": symbol,
        "seeds": [{"seed": s, "selection_gbp": v, "level_share_of_advantage": 1.0}
                  for s, v in seeds_and_values],
    }


def test_the_seed_count_and_the_published_verdict_are_the_same_inequality():
    """`n >= seeds_needed` and `|mean| > k*sd/sqrt(n)` must never disagree.

    THE DEFECT THIS NAMES. Publishing a distance beside a verdict makes one question with two
    implementations -- this project's most expensive recurring shape (the VAT rule: one legal
    requirement, five implementations, fixed in one of them in July and still live in another in
    August). A page saying "1.79 sems, and it takes 1.96" beside a verdict computed at 2.0 is
    wrong in the gap between them, and the gap is exactly where a marginal family lands.

    The two sides are DIFFERENT EXPRESSIONS on purpose -- one inverts the inequality for `n`, the
    other evaluates it -- so their agreement is evidence rather than a tautology. Swept across a
    range that straddles the threshold, so this cannot pass by never meeting a disagreement.

    THE ARITHMETIC SIDE IS NOW `seeds_at_the_point_estimate` AND THAT IS WHAT KEEPS THIS CONTROL
    ABLE TO FAIL (2026-09-22). `seeds_needed_to_state_a_sign` became a count the producer publishes
    only when the family CLEARS its bar -- the price is unbounded otherwise, because the estimate
    sits in the denominator. Reading the inversion off that key would have left this sweep
    comparing the two spellings over the clearing half alone and taking the failing half on the
    `None` branch, i.e. exactly half the partition, with a green that looked identical. The point
    estimate is the same inverting expression and is published in BOTH states, so the cross-check
    survives the bound at full width. `seeds_needed_to_state_a_sign` is checked SEPARATELY below,
    against the gate it is keyed to.
    """
    stateable, unstateable = 0, 0
    for n in range(2, 40):
        for mean in (-3000.0, -1078.1657011111156, -50.0, 50.0, 1078.0, 3000.0):
            for sd in (1810.5007782810442, 250.0, 9000.0):
                block = rvca.distance_to_a_sign(mean, sd, n)
                # THE BAR IS THE FAMILY'S OWN AND IS READ BACK OFF THE BLOCK, not retyped. It was
                # `rvca.SEMS_TO_STATE_A_SIGN` -- a constant, deleted 2026-09-18 -- and retyping
                # whatever replaced it here would make this a comparison of one spelling with
                # itself. The two sides stay different EXPRESSIONS: one inverts the inequality for
                # `n`, the other evaluates it at the bar the block says it used.
                verdict = abs(mean) > block["sems_needed_to_state_a_sign"] * (sd / math.sqrt(n))
                count = block["seeds_at_the_point_estimate"]
                # THE PUBLISHED COUNT IS KEYED TO THE GATE, and the gate IS the verdict: an
                # integer may appear only where the denominator's interval excludes zero. Asserted
                # here rather than in its own test so it is swept over the same straddling range.
                published = block["seeds_needed_to_state_a_sign"]
                assert (published is not None) is (verdict and count is not None), (
                    f"n={n} mean={mean} sd={sd}: the producer published "
                    f"{published!r} for a family whose verdict is {verdict} -- a bare count on a "
                    "family inside its own bar is the unbounded quotient, and a withheld count on "
                    "a family that clears its bar hides a figure that is in hand")
                if published is not None:
                    assert published == count, (
                        "the published count and the point estimate are two spellings of one "
                        "number and they disagree")
                    assert block["seeds_needed_interval"] is None, (
                        "a family that clears its bar carries a price interval, so the block says "
                        "both that the count is publishable and that it is unbounded")
                else:
                    assert block["seeds_needed_unavailable_because"], (
                        "the count is withheld and names no reason, so a reader cannot tell "
                        "'no finite number of draws prices this' from 'nobody computed it'")
                if count is None:
                    # THE SEARCH GAVE UP, which it may only do on a family that does not state a
                    # sign. An unavailable count beside a stateable verdict would be the two
                    # implementations disagreeing in the one direction that reads as caution.
                    assert not verdict, (
                        f"n={n} mean={mean} sd={sd}: the verdict says the sign IS stateable while "
                        "the seed count is unavailable, so the family that states it is one no "
                        "search can find")
                    assert block["seeds_needed_unavailable_because"], (
                        "the count is missing and names no reason, so a reader cannot tell "
                        "'no family settles this' from 'nobody computed it'")
                else:
                    assert (n >= count) is verdict, (
                        f"n={n} mean={mean} sd={sd}: the seed count says {n >= count} and the "
                        f"verdict the artefact publishes says {verdict} -- two implementations of "
                        "one question")
                stateable += verdict
                unstateable += not verdict
    # BOTH BRANCHES REACHED. A sweep that only ever met one verdict would pass while agreeing
    # with a constant.
    assert stateable and unstateable, (
        f"the sweep never straddled the threshold ({stateable} stateable, {unstateable} not), so "
        "the agreement above is between one answer and itself")


def test_the_seed_count_carries_the_verdicts_STRICTNESS_at_an_exact_integer():
    """At an exactly-integral threshold the strict `>` and a `ceil` differ by the one seed that
    flips the verdict.

    Constructed so `(k*sd/|mean|)^2` is exactly 9.0: k=2, sd=3, mean=2 gives (2*3/2)^2 = 9. A
    family of 9 must NOT be stateable (9 > 9 is false), so the count must be 10 and not 9.

    READ OFF `seeds_at_the_point_estimate` SINCE 2026-09-22, and that is forced by the construction
    rather than a convenience: a family sitting exactly ON its threshold does NOT clear it, so the
    published `needed` is withheld here by the bound. The strictness this names is a property of
    the inversion and the inversion is what the point estimate is, so the control follows it there.
    """
    block = rvca.distance_to_a_sign(2.0, 3.0, 9, sems_needed=2.0)
    assert block["seeds_needed_to_state_a_sign"] is None, (
        "a family exactly on its own threshold does not clear it, so no count may be published")
    assert block["seeds_at_the_point_estimate"] == 10, (
        "the count was rounded with ceil, so a family sitting exactly ON the threshold is "
        "reported as able to state a sign the verdict refuses it")
    assert abs(2.0) > 2.0 * (3.0 / math.sqrt(10)), "the count it names does not itself clear"


def test_a_mean_of_exactly_zero_yields_no_count_rather_than_a_large_one():
    """FAIL CLOSED. No number of seeds separates zero from zero; an integer here would read as a
    plan a reader could act on."""
    block = rvca.distance_to_a_sign(0.0, 100.0, 9)
    assert block["seeds_needed_to_state_a_sign"] is None
    # THE POINT ESTIMATE TOO, which is the leg that can still fail. Since 2026-09-22 the published
    # count is `None` for EVERY family inside its bar, so the key above no longer distinguishes a
    # zero mean from an ordinary unstateable one -- this assertion is what keeps the test about
    # the zero rather than about the gate, and the reason below is what names which one it is.
    assert block["seeds_at_the_point_estimate"] is None, (
        "a zero mean was given an arithmetic price; no number of seeds separates zero from zero")
    assert "exactly zero" in block["seeds_needed_unavailable_because"]
    assert block["sign_if_it_were_stateable"] is None, "a zero mean was given a direction"


@pytest.mark.parametrize("mean,stdev,n", [(1.0, None, 9), (None, 1.0, 9), (1.0, 1.0, 1)])
def test_a_family_too_small_or_too_blank_to_measure_says_so(mean, stdev, n):
    block = rvca.distance_to_a_sign(mean, stdev, n)
    assert block["available"] is False and block["why_not"]


def test_a_fold_refuses_when_a_SHARED_seed_disagrees_across_two_trees():
    """The reproduction check, and it is the whole reason a fold is not a concatenation.

    THE DEFECT. Members drawn at different commits are one family only if the code motion between
    them did not move this quantity. Concatenating them assumes that; keeping the newer value for
    a shared seed hides the evidence that would have refuted it. The differences are SMALL -- the
    real pair on disk differs by £38.96 to £61.38 on a ~£1,200 figure -- which is exactly why a
    reader would never notice them in a pooled spread.
    """
    old = _floor([(11111, 1199.5501), (22222, -3075.2156)], commit="04361d6c7")
    new = _floor([(11111, 1260.9262), (22222, -3036.2544), (33333, 494.4478)], commit="c066c114b")
    refused = rvca.fold_floors([old, new], sources=["old.json", "new.json"])
    assert refused["folded"] is False
    assert any("11111" in reason and "reproduction" in reason for reason in refused["why_not"]), (
        f"the refusal does not name the seed that broke it: {refused['why_not']}")
    assert any("61.3" in reason for reason in refused["why_not"]), (
        "the refusal states that the trees disagree without saying by how much, so a reader "
        "cannot tell a rounding difference from a different instrument")


def test_a_fold_of_AGREEING_runs_pools_their_distinct_seeds_and_keeps_the_shared_one_once():
    """The pass branch, and the arithmetic it produces.

    Reachability first: without this, every assertion above is satisfied by a fold that refuses
    everything, which is the guard-that-refuses-everything shape this project has entered three
    times in one afternoon.
    """
    a = _floor([(11111, 1000.0), (22222, -3000.0)])
    b = _floor([(11111, 1000.0), (33333, 500.0), (44444, -1500.0)])
    folded = rvca.fold_floors([a, b], sources=["a.json", "b.json"])
    assert folded["folded"] is True, f"an agreeing pair was refused: {folded.get('why_not')}"
    assert [row["seed"] for row in folded["seeds"]] == [11111, 22222, 33333, 44444], (
        "the shared seed was counted twice, which weights one draw double in the mean")
    assert folded["selection_gbp_spread"]["n"] == 4
    rep = folded["folded_from"]["reproduction"]
    assert rep["shared_seeds"] == [11111] and rep["shared_seeds_agreeing"] == [11111]
    assert rep["worst_disagreement_gbp"] == 0.0


def test_a_fold_at_ONE_commit_carries_it_and_a_fold_at_SEVERAL_claims_no_tree():
    """FAILS CLOSED, and reachable both ways.

    A folded family drawn at three commits has no single producing tree, and naming the newest
    would let `_floor_tree_pairing` report `same_tree: true` against a member that drew a third of
    the seeds. `None` routes to that function's "UNSTAMPED IS ITS OWN ANSWER AND NEVER THE
    FLATTERING ONE" branch. Keyed to the property: when the members DO share a commit this goes
    quiet with nobody editing a string.
    """
    same = rvca.fold_floors([_floor([(1, 1.0), (2, 2.0)], commit="deadbeef1"),
                             _floor([(1, 1.0), (3, 3.0)], commit="deadbeef1")])
    assert same["producing_commit"]["commit"] == "deadbeef1", (
        "a family every member of which names ONE tree was published as having none")

    mixed = rvca.fold_floors([_floor([(1, 1.0), (2, 2.0)], commit="deadbeef1"),
                              _floor([(1, 1.0), (3, 3.0)], commit="cafebabe2")])
    assert mixed["producing_commit"]["commit"] is None
    assert "no single one" in mixed["producing_commit"]["unavailable_because"]

    # ALL-UNSTAMPED IS A SHARED ABSENCE, NOT AGREEMENT.
    blank = rvca.fold_floors([_floor([(1, 1.0)], commit=None), _floor([(2, 2.0)], commit=None)])
    assert blank["producing_commit"]["commit"] is None, (
        "two artefacts that both carry no stamp were read as two readings of one tree")


@pytest.mark.parametrize("field,kwargs", [
    ("world_identity.digest", {"world": "OTHER"}),
    ("redraw_scope.mode", {"mode": "only"}),
    ("clock", {"clock": "settled-provisioned"}),
    ("symbol_patched", {"symbol": "simulation.population_draw.price_sensitivity"}),
])
def test_a_fold_refuses_each_property_that_makes_two_runs_different_quantities(field, kwargs):
    """One leg per member of `FOLD_MUST_AGREE`, and the refusal must NAME the field.

    A fold that refused without saying which property broke it would send a reader to diff two
    artefacts by hand -- and the whole class of defect here is that the difference is invisible in
    the pooled number.
    """
    refused = rvca.fold_floors([_floor([(1, 1.0)]), _floor([(2, 2.0)], **kwargs)])
    assert refused["folded"] is False
    assert any(field in reason for reason in refused["why_not"]), (
        f"{field} differed and the refusal never named it: {refused['why_not']}")


def test_a_fold_with_NO_shared_seed_is_allowed_and_says_the_check_did_not_run():
    """Refusing it would be the wrong trade -- the members may share a commit, leaving nothing to
    check. What is never allowed is SILENCE: an unmeasured reproduction must not read as a passed
    one."""
    folded = rvca.fold_floors([_floor([(1, 1.0)], commit="aaa"), _floor([(2, 2.0)], commit="bbb")])
    assert folded["folded"] is True
    rep = folded["folded_from"]["reproduction"]
    assert rep["shared_seeds"] == []
    assert rep["what_it_proves"] is None, "an untested claim was published as proven"
    assert "UNMEASURED" in rep["why_not_checked"] or "untested" in rep["why_not_checked"]


def test_folding_a_single_run_is_refused_because_it_would_be_a_copy_wearing_a_fold_label():
    with pytest.raises(AssertionError, match="at least two"):
        rvca.fold_floors([_floor([(1, 1.0), (2, 2.0)])])


def test_the_folded_family_reports_the_same_distance_arithmetic_as_a_run():
    """The fold is not a second implementation of the verdict. Both spellings must land on one
    answer, or the page's figure depends on which door the family came through."""
    a = _floor([(1, -3000.0), (2, 1200.0), (3, -2400.0)])
    # A SPREAD, not a switch: `-900` where this read `300` until 2026-09-28, when the six draws cut
    # into two states at separation 2.0 and the fold rightly refused them a Gaussian distance.
    b = _floor([(4, -1900.0), (5, -900.0), (6, -2700.0)])
    folded = rvca.fold_floors([a, b])
    assert folded["selection_residual_shape"]["gaussian_licensed"] is True
    spread = folded["selection_gbp_spread"]
    assert folded["distance_to_a_sign"] == rvca.distance_to_a_sign(
        spread["mean"], spread["stdev"], spread["n"])
    # The bar comes off the artefact the verdict was published on -- see
    # `test_the_seed_count_and_the_published_verdict_are_the_same_inequality` for why it is never
    # retyped here. It must also BE the family's own, which the leg below asserts separately.
    bar = folded["selection_sems_needed_to_state_a_sign"]
    assert bar == rvca.sems_to_state_a_sign(spread["n"]), (
        "the fold published a bar that is not the one its own family size earns, so the verdict "
        "beside it was graded by a rule the reader cannot re-derive")
    assert folded["selection_distinguishable_from_zero"] is (
        abs(spread["mean"]) > bar * folded["selection_sem_gbp"])


# ---------------------------------------------------------------------------
# 9. THE KEY THE REST OF THE BOOK ACTUALLY HAS -- the elasticity cut's empty complement
# ---------------------------------------------------------------------------
#
# THE DEFECT, MEASURED AND THEN CONFIRMED BY THE PRODUCTION PATH. The elasticity draw sits behind
# `if differential:` in `roll_lifecycle_event`, which needs an offered rate, so ONLY households the
# value arm priced ever reach it. On the 2026-09-10 book: 298 calls, 67 accounts, ZERO outside the
# arm's 100-account roster. `--redraw-mode except` re-draws the complement of that roster, and the
# complement is EMPTY -- so the nine-seed production leg refused on its first seed after 39 minutes,
# and every figure separating the priced households' noise from the book's was withheld.
#
# AND IT DEGRADES IN THE DIRECTION THE COMPANY IS TRYING TO MOVE. The roster swallows more of the
# complement every time the arm prices more of the book, so waiting makes it worse, not better.
#
# THE FIX IS A DIFFERENT KEY, NOT A BIGGER BOOK. `churn_roll_for_renewal` is taken by every billing
# account reaching a renewal point, priced or not. These controls are about the one property that
# matters: **the churn-roll key reaches households the elasticity key provably cannot**, and the
# two keys therefore do NOT partition each other -- which is what makes their sum meaningless and
# their `except` leg meaningful.

#: A book where only the first four accounts are priced. `_PRICED` is `_ACCOUNTS[:4]`, so the
#: other 36 are the "rest of the book" -- they take a churn roll and never draw an elasticity,
#: which is the real book's shape reproduced at a size a test suite can afford.
_REST_OF_BOOK = [a for a in _ACCOUNTS if a not in _PRICED]
_TERM = "2021-06-01"


def _two_key_runner() -> dict:
    """A three-arm result shaped like the real one: elasticity behind the price gate, roll for all.

    THE GATE IS THE POINT AND IT IS NOT AN APPROXIMATION. `roll_lifecycle_event` takes the churn
    roll at the top of the decision and draws the elasticity inside `if differential:`, which is
    only truthy for a household the arm actually offered a rate. So the elasticity loop here runs
    over `_PRICED` and the roll loop over every account -- exactly the asymmetry that made the
    elasticity-keyed `except` leg refuse in production.

    BOTH DEFERRED IMPORTS ARE READ AT CALL TIME, the way the decision reads them, so a module-level
    rebind reaches them. Binding either at import time would make these controls measure this
    file's import style instead of the harness.
    """
    from simulation.customer_events import churn_roll_for_renewal
    from simulation.population_draw import price_elasticity_for_customer

    weights = [price_elasticity_for_customer(a, _RUN_SEED) for a in _PRICED]
    rolls = [churn_roll_for_renewal(a, _TERM) for a in _ACCOUNTS]
    level_advantage = 8_000.0
    value_advantage = (8_000.0
                       + 30_000.0 * (sum(weights) / len(weights) - 1.0)
                       + 20_000.0 * (sum(rolls) / len(rolls) - 0.5))
    return {
        "level_vs_selection": {
            "available": True,
            "level_gbp_per_mwh": 44.5,
            # The three levels, for the reason `_fake_runner` carries them: the real block
            # publishes them unconditionally and the writer subscripts them.
            "control_net_gbp": 100_000.0,
            "value_arm_net_gbp": 100_000.0 + value_advantage,
            "level_arm_net_gbp": 100_000.0 + level_advantage,
            "value_advantage_gbp": value_advantage,
            "level_advantage_gbp": level_advantage,
            "selection_gbp": value_advantage - level_advantage,
            "level_share_of_advantage": level_advantage / value_advantage,
        }
    }


def test_extracting_the_churn_roll_did_not_move_one_byte_of_the_world():
    """R13: the world may not move for a refactor, and only this says so.

    `churn_roll_for_renewal` was lifted out of `roll_lifecycle_event` on 2026-09-10 so a floor leg
    could replace it. Had the extraction changed the seed string -- adding a run seed, reordering
    the parts, using `hash` -- every roll in the 2016-2025 record would have moved and the decade's
    settled book with it, which is a baseline change and not a harness convenience.

    KEYED TO THE PROPERTY, NOT TO TODAY'S NUMBERS: it recomputes the pre-extraction expression
    rather than pinning the floats this build happens to produce, so it stays true of any Python
    whose `Random` is seeded the same way and goes red the moment the string composition changes.
    """
    import random as _r

    from simulation.customer_events import churn_roll_for_renewal

    for account in _ACCOUNTS[:8]:
        for term in ("2016-04-01", "2021-06-01", "2025-12-31"):
            assert churn_roll_for_renewal(account, term) == \
                _r.Random(f"{account}_{term}").random(), (
                    "the extracted churn roll no longer reproduces the line it replaced, so every "
                    "renewal in the record has moved: {} at {}".format(account, term))


def test_the_churn_roll_key_REACHES_the_rest_of_the_book_and_the_elasticity_key_CANNOT():
    """THE WHOLE FINDING, as one control over both halves of the partition.

    This is the shape CLAUDE.md asks for rather than a leg per branch: a guard that refuses
    everything passes every one-sided test, so the assertion that the elasticity `except` leg
    refuses is worth nothing unless the SAME fixture shows a leg that does not. Both directions are
    asserted here against one runner, so the control cannot go green by refusing universally.
    """
    with pytest.raises(AssertionError, match="re-drew NO household"):
        noise_floor([11111, 22222], runner=_two_key_runner,
                    redraw_accounts=_PRICED, redraw_mode="except", redraw_key="elasticity")

    rest = noise_floor([11111, 22222], runner=_two_key_runner,
                       redraw_accounts=_PRICED, redraw_mode="except", redraw_key="churn_roll")
    for row in rest["seeds"]:
        assert row["accounts_redrawn"] == len(_REST_OF_BOOK), (
            "the churn-roll `except` leg re-drew {} account(s), not the {} outside the roster"
            .format(row["accounts_redrawn"], len(_REST_OF_BOOK)))
        assert row["draws_held_fixed"] == len(_PRICED)
        assert row["draws_redrawn"] + row["draws_held_fixed"] == row["draw_calls"]

    # AND IT MOVED THE FIGURE. A leg that re-drew 36 households and returned the identical number
    # every seed would be the third failure mode the pre-registration named -- the re-draw not
    # reaching the arm -- and it must not read as "the cascade does not matter".
    assert rest["selection_gbp_spread"]["stdev"] > 0.0, (
        "the churn-roll `except` leg re-drew the whole rest of the book and `selection_gbp` did "
        "not move at all, which is a finding about the funnel and not about the world")


def test_the_HELD_half_of_a_churn_roll_leg_gets_the_untouched_roll():
    """The mirror of the elasticity leg's held-at-`_base_seed` control, and it needs its own.

    `churn_roll_for_renewal` takes no seed to hand back, so "held fixed" is implemented by calling
    the real function rather than by passing an argument through. A substitute that re-rolled the
    held half onto some third stream would move the priced households too, and the leg's spread
    would then be the whole book's -- the undecomposed floor wearing the rest-of-book label.
    """
    import random as _r

    seen = {}

    def _recording_runner():
        from simulation.customer_events import churn_roll_for_renewal
        for account in _ACCOUNTS:
            seen[account] = churn_roll_for_renewal(account, _TERM)
        return _two_key_runner()

    noise_floor([11111, 22222], runner=_recording_runner,
                redraw_accounts=_PRICED, redraw_mode="except", redraw_key="churn_roll")
    for account in _PRICED:
        assert seen[account] == _r.Random(f"{account}_{_TERM}").random(), (
            "a priced household's roll was moved by the rest-of-book leg: {}".format(account))
    for account in _REST_OF_BOOK:
        assert seen[account] != _r.Random(f"{account}_{_TERM}").random(), (
            "an unpriced household kept its base roll, so this leg re-drew nothing for it despite "
            "counting it as re-drawn: {}".format(account))


def test_a_churn_roll_leg_publishes_NO_count_under_an_elasticity_name():
    """A count published under the wrong noun is how a reader differences two quantities.

    The three `elasticity_*` row keys are kept because consumers read them, and on a churn-roll leg
    they are `None` -- never the churn-roll count wearing the elasticity name, and never absent,
    because an absent key reads as "old artefact" and a wrong one reads as established.
    """
    rest = noise_floor([11111, 22222], runner=_two_key_runner,
                       redraw_accounts=_PRICED, redraw_mode="except", redraw_key="churn_roll")
    assert rest["redraw_key"] == "churn_roll"
    assert "churn dice" in rest["redraw_key_means"] or "roll" in rest["redraw_key_means"]
    for row in rest["seeds"]:
        assert row["redraw_key"] == "churn_roll"
        for name in ("elasticity_draws", "elasticity_redrawn", "elasticity_held_fixed"):
            assert name in row, "{} vanished; an absent key reads as an old artefact".format(name)
            assert row[name] is None, (
                "{} published {!r} on a churn-roll leg -- that is the roll count wearing the "
                "elasticity name".format(name, row[name]))
        assert row["draw_calls"] > 0 and row["draws_redrawn"] > 0

    # AND THE ELASTICITY LEG STILL FILLS THEM, or this control passes by having broken both.
    # HALF the priced roster, because on this fixture only `_PRICED` draws an elasticity at all --
    # an `only` leg naming all four would hold nobody fixed and be refused, correctly, as the
    # undecomposed floor wearing a decomposed label.
    only = noise_floor([11111, 22222], runner=_two_key_runner,
                       redraw_accounts=_PRICED[:2], redraw_mode="only", redraw_key="elasticity")
    assert only["redraw_key"] == "elasticity"
    for row in only["seeds"]:
        assert row["elasticity_draws"] == row["draw_calls"] > 0
        assert row["elasticity_redrawn"] == row["draws_redrawn"]
        assert row["elasticity_held_fixed"] == row["draws_held_fixed"]


def test_a_dead_churn_roll_symbol_RAISES_rather_than_reporting_a_floor_of_zero():
    """R15's fail-silent shape, re-entered through the new key.

    The original defect patched a symbol the decision had stopped calling: every seed ran a
    byte-identical world and the floor read zero -- the most flattering answer available, from
    measuring nothing. The churn roll is resolved by NAME rather than through an import statement
    (the decision calls it unqualified), so it is if anything more exposed to a rename, and the
    refusal must arrive at lookup time rather than as a suspiciously stable spread.
    """
    with pytest.raises(AssertionError, match="no attribute"):
        noise_floor([11111, 22222], runner=_two_key_runner, symbol="churn_roll_that_was_retired",
                    redraw_accounts=_PRICED, redraw_mode="except", redraw_key="churn_roll")


def test_an_unknown_redraw_key_is_refused_rather_than_defaulted():
    with pytest.raises(AssertionError, match="must be one of"):
        noise_floor([11111, 22222], runner=_two_key_runner, redraw_key="whatever_sounds_right")


# ---------------------------------------------------------------------------
# 10. TWO KEYS DO NOT PARTITION EACH OTHER -- what the mixed split may and may not publish
# ---------------------------------------------------------------------------

def _keyed_leg(mode, values, key, accounts_redrawn=8, **kwargs):
    """A floor artefact that names the quantity it re-drew, for the mixed-split controls.

    IT ALSO CARRIES `accounts_redrawn`, which the bare `_leg` does not. Without it
    `independent_draws_this_book` is withheld for its own unrelated reason and
    `independent_draws_needed` comes back `None` on the SINGLE-key split too -- so the control
    below would assert a key was withheld by the mixed split while it was already absent, which is
    the tautology that makes a withholding proof worth nothing.
    """
    leg = _leg(mode, values, **kwargs)
    leg["redraw_key"] = key
    for row in leg["seeds"]:
        row["accounts_redrawn"] = accounts_redrawn
    return leg


def test_a_MIXED_KEY_split_withholds_the_share_and_KEEPS_the_irreducible_floor():
    """The control over the whole partition of `decompose_floor`'s two outcomes.

    A withholding rule is trivially satisfiable by withholding everything, and withholding
    `irreducible_sd_gbp` here would suppress the one figure the re-keying exists to produce. So
    both sides are asserted on ONE pair of fixtures that differ in nothing but the `except` leg's
    key: what runs through `v_only + v_except` goes, what needs only `v_except` stays.
    """
    from tools.run_value_cycle_ab import (
        KEYS_DERIVED_FROM_A_ONE_CALL_STREAM_PARTITION,
        decompose_floor,
    )

    values_all = (-1400.0, 0.0, 1400.0)
    values_only = (-1300.0, 0.0, 1300.0)
    values_except = (-500.0, 0.0, 500.0)
    three_arm = _three_arm(1_000.0)

    def _split(except_key):
        return decompose_floor(
            _keyed_leg("all", values_all, "elasticity"),
            _keyed_leg("only", values_only, "elasticity"),
            _keyed_leg("except", values_except, except_key),
            three_arm)

    same = _split("elasticity")
    mixed = _split("churn_roll")

    assert same["available"] and mixed["available"], (
        "a mixed-key split must still be PUBLISHED -- refusing it outright would withhold the "
        "rest-of-book spread, which is the only figure a mixed split is run to get")
    assert same["legs_share_one_call_stream"] is True
    assert mixed["legs_share_one_call_stream"] is False
    assert mixed["redraw_key_per_leg"] == {
        "undecomposed": "elasticity", "only": "elasticity", "except": "churn_roll"}

    # WHAT GOES. Every key whose arithmetic runs through the sum of two different quantities.
    for key in KEYS_DERIVED_FROM_A_ONE_CALL_STREAM_PARTITION:
        assert same[key] is not None, (
            "{} was withheld from a SINGLE-key split, so the withholding above proves nothing"
            .format(key))
        assert mixed[key] is None, (
            "{} survived a mixed-key split -- it is arithmetic over `v_only + v_except`, and "
            "those two count different things".format(key))
        assert key in mixed["keys_withdrawn"]

    # WHAT STAYS, and it is the point of the exercise. `sqrt(v_except)` needs only the `except`
    # leg, and the verdict is that spread against the contrast.
    assert mixed["rest_of_book_sd_gbp"] == same["rest_of_book_sd_gbp"] > 0.0
    assert mixed["irreducible_sd_gbp"] == same["irreducible_sd_gbp"]
    assert mixed["larger_settled_book_would_resolve_it"] is not None
    assert mixed["larger_settled_book_would_resolve_it"] == \
        same["larger_settled_book_would_resolve_it"]

    # AND THE REASON NAMES BOTH KEYS, so a reader is never sent to diff two artefacts by hand.
    assert same["why_the_partition_keys_are_withdrawn"] is None
    why = mixed["why_the_partition_keys_are_withdrawn"]
    assert "churn_roll" in why and "elasticity" in why


def test_an_absent_redraw_key_reads_as_elasticity_because_nothing_else_existed():
    """Every leg on disk before 2026-09-10 ran the one key there was, so absence is provable here
    rather than charitable -- the same argument `decompose_floor` already makes for a missing
    `redraw_scope.mode` on the undecomposed slot. It stops being available the moment a third key
    ships without writing the field, which is why `noise_floor` writes it on every leg."""
    from tools.run_value_cycle_ab import decompose_floor, leg_redraw_key

    assert leg_redraw_key(None) == "elasticity"
    assert leg_redraw_key({}) == "elasticity"
    assert leg_redraw_key({"redraw_key": "churn_roll"}) == "churn_roll"

    # END TO END: three legs written before the field existed still reconcile as one call stream.
    legacy = decompose_floor(_leg("all", (-1400.0, 0.0, 1400.0)),
                             _leg("only", (-1300.0, 0.0, 1300.0)),
                             _leg("except", (-500.0, 0.0, 500.0)),
                             _three_arm(1_000.0))
    assert legacy["legs_share_one_call_stream"] is True
    assert legacy["priced_share_of_variance"] is not None


def test_the_probe_answers_for_BOTH_keys_in_one_pass_and_re_draws_nothing():
    """The cheap answer to the question a floor leg charges 39 minutes and a refusal for.

    Three properties, and the third is the one that makes the other two trustworthy:
      1. the elasticity key's `except` half is empty on this shape and the probe says so;
      2. the churn-roll key's is not, and the cross-tab sizes it;
      3. the probe is PASS-THROUGH -- `selection_gbp_this_pass` is the base run's own figure, so
         a probe that perturbed what it measures could not answer (1) without changing who is in
         the complement it is counting.
    """
    from tools.run_value_cycle_ab import partition_probe

    base = _two_key_runner()["level_vs_selection"]["selection_gbp"]
    probe = partition_probe(_PRICED, runner=_two_key_runner)

    assert probe["keys"]["elasticity"]["accounts_that_drew_outside_the_roster"] == 0
    assert probe["keys"]["elasticity"]["except_leg_would_refuse"] is True
    assert probe["keys"]["elasticity"]["only_leg_would_refuse"] is False

    assert probe["keys"]["churn_roll"]["accounts_that_drew_outside_the_roster"] == \
        len(_REST_OF_BOOK)
    assert probe["keys"]["churn_roll"]["except_leg_would_refuse"] is False
    assert sorted(probe["keys"]["churn_roll"]["outside_accounts"]) == sorted(_REST_OF_BOOK)

    assert probe["accounts_that_roll_but_never_draw"] == len(_REST_OF_BOOK), (
        "the cross-tabulation is the reachable complement's size and it disagreed with the cut")

    assert probe["selection_gbp_this_pass"] == base, (
        "the probe changed the world it was measuring, so its complement is not the complement "
        "an unpatched run has")


def test_the_probe_splits_each_draw_by_the_arm_that_took_it():
    """The W2_20 placebo said the flat CONTROL arm reads the elasticity draw. The pooled tally
    cannot say that: it counts the three arms together. This control has the control arm draw for
    one account and the value arm for two others, and checks the split. It also checks that a
    control-arm draw is countable at all, so a split that sent every draw to one arm goes red."""
    from dataclasses import replace

    from company.policy.decision_policy import CURRENT_POLICY, VALUE_ARM_POLICY, policy_scope
    from tools.run_value_cycle_ab import partition_probe

    def runner():
        from simulation.population_draw import price_elasticity_for_customer
        with policy_scope(CURRENT_POLICY):
            price_elasticity_for_customer(_PRICED[0], _RUN_SEED)
        with policy_scope(VALUE_ARM_POLICY):
            for a in _PRICED[1:3]:
                price_elasticity_for_customer(a, _RUN_SEED)
        with policy_scope(replace(CURRENT_POLICY, name="level_arm")):
            return _two_key_runner()

    split = partition_probe(_PRICED, runner=runner)["keys"]["elasticity"]["by_arm"]
    assert split[CURRENT_POLICY.name]["accounts"] == [_PRICED[0]]
    assert split[VALUE_ARM_POLICY.name]["calls"] == 2
    assert split[VALUE_ARM_POLICY.name]["accounts"] == sorted(_PRICED[1:3])
    assert split["level_arm"]["calls"] == len(_PRICED)


def test_the_probe_refuses_rather_than_silently_skipping_a_key_it_cannot_find():
    """A probe that skipped a missing symbol would report an empty complement for it -- which is
    the exact reading it exists to distinguish from a real one, and it would be published as a
    fact about the book."""
    import simulation.customer_events as ce
    from tools.run_value_cycle_ab import CHURN_ROLL_SYMBOL, partition_probe

    real = getattr(ce, CHURN_ROLL_SYMBOL)
    delattr(ce, CHURN_ROLL_SYMBOL)
    try:
        with pytest.raises(AssertionError, match="cannot probe"):
            partition_probe(_PRICED, runner=_two_key_runner)
    finally:
        setattr(ce, CHURN_ROLL_SYMBOL, real)


# ---------------------------------------------------------------------------
# S13. THE RUN COUNTS ITS OWN SEEDS, so no reader has to pick a marker and a divisor
# ---------------------------------------------------------------------------
#
# THE DEFECT. `noise_floor` printed nothing per seed, so every reader who needed to know how far a
# 15-hour run had got counted a marker the simulation emits for its own reasons. The one they
# picked -- "Starting treasury" -- is printed at BOTH run_phase2b.py:1258 and :3436, so it fires
# twice per arm-leg; the ETA built on it was wrong by 7h33m and two invocations were spent waiting
# on a file that was not coming. A marker nobody defined per unit of work cannot be divided by
# anything.
#
# THE CONTROL IS KEYED TO THE PROPERTY, NOT TO THE FORMAT STRING: the marker count IS the
# completed-seed count. A leg pinned to today's wording would go red when the line got clearer and
# stay green when the count started lying, which is exactly backwards.

def _counted_markers(captured: str) -> int:
    return sum(1 for line in captured.splitlines()
               if line.startswith(rvca.NOISE_FLOOR_PROGRESS_MARKER))


def test_the_progress_marker_count_IS_the_completed_seed_count(capsys):
    """Fires on: no line at all, a line per arm-leg, or any second line per seed.

    `== len(rows)`, not `== len(seeds)`: the property a reader divides by is how many seeds are
    DONE, and those two numbers part company the moment a seed refuses -- which is the sibling leg
    below. Asserting against the requested count here would make this leg green in exactly the
    state the marker is supposed to expose.
    """
    capsys.readouterr()
    result = noise_floor([11111, 22222, 33333], runner=_fake_runner)
    out = capsys.readouterr().out

    assert _counted_markers(out) == len(result["seeds"]) == 3, (
        "the log carries {} marker line(s) for {} completed seed(s) -- a reader dividing by this "
        "marker would be off by a factor of {}".format(
            _counted_markers(out), len(result["seeds"]),
            _counted_markers(out) / max(len(result["seeds"]), 1)))

    # AND THE LINE CARRIES WHAT A READER NEEDS TO PROJECT AN ETA. A bare "a seed finished" would
    # satisfy the count above and still leave the rate to be inferred from file mtimes.
    for index, line in enumerate(
            [ln for ln in out.splitlines()
             if ln.startswith(rvca.NOISE_FLOOR_PROGRESS_MARKER)], start=1):
        assert "{}/3 done".format(index) in line, (
            "line {} does not name its own position in the family: {!r}".format(index, line))
        assert "seed_elapsed_s=" in line and "total_elapsed_s=" in line, line


def test_a_seed_that_REFUSED_leaves_no_line_claiming_it_finished(capsys):
    """THE ENTRY-SIDE DEFECT, which the counting leg alone cannot see.

    Moving the line to the top of the loop preserves the 1:1 ratio on a run where every seed
    succeeds -- so the leg above stays green -- and starts over-reporting by exactly one the moment
    a seed raises. A count that reads one ahead at the end of a 15-hour run is the shape that sent
    two invocations to wait on a file that was not coming.

    IT ASSERTS THE RUNNER REALLY DID RAISE before asserting what the log looks like. Without that
    first assertion a runner that quietly never raised would print two lines for two seeds and pass
    this leg silently, which is R15's fail-silent shape rebuilt inside its own control.
    """
    seen = {"n": 0}

    def _runner_that_stops_drawing():
        seen["n"] += 1
        if seen["n"] == 3:
            # THE THIRD SEED NEVER TOUCHES THE DRAW, so `calls["n"] == 0` and the loop refuses it
            # -- the real fail-silent shape this module's section 1 exists for, borrowed here
            # because it is the cheapest way to make a seed raise AFTER two have succeeded.
            return {
                "level_vs_selection": {
                    "available": True, "level_gbp_per_mwh": 44.5,
                    "control_net_gbp": 100_000.0,
                    "value_arm_net_gbp": 108_000.0, "level_arm_net_gbp": 108_000.0,
                    "value_advantage_gbp": 8_000.0, "level_advantage_gbp": 8_000.0,
                    "selection_gbp": 0.0, "level_share_of_advantage": 1.0,
                }
            }
        return _fake_runner()

    capsys.readouterr()
    with pytest.raises(AssertionError, match="never called"):
        noise_floor([11111, 22222, 33333], runner=_runner_that_stops_drawing)
    out = capsys.readouterr().out

    assert seen["n"] == 3, "the fixture never reached the refusing seed; this leg proved nothing"
    assert _counted_markers(out) == 2, (
        "{} marker line(s) survived a family where seed 3 of 3 REFUSED -- the log claims a seed "
        "finished that raised".format(_counted_markers(out)))


# ---------------------------------------------------------------------------
# 13. THE FLOOR ROW CARRIES THE ROSTER ITS AUC WAS SCORED OVER
# ---------------------------------------------------------------------------
#
# THE DEFECT THIS SECTION EXISTS FOR. Until 2026-09-19 this writer recorded
# `discrimination_auc`, `auc_population` and `auc_scored_share_of_priced` off each seed's
# `belief_vs_outcome` and DROPPED `scored_decisions`. Those three keys are enough to compute the
# UNTIED closed-form null and nothing else -- so no floor artefact on disk carried a roster, for
# any seed, at any commit, and every reading stronger than `sqrt((n1+n2+1)/(12*n1*n2))` was
# unavailable to the page. `generate_value_arms_data._auc_against_its_own_null` had to validate
# its closed form against a roster from a THREE-ARM file at a different instrument, which is the
# borrowed ruler this field retires. The floor family is six days of the only box; a run that
# measures a rank statistic twelve times and keeps none of the rankings cannot be re-read.


def _runner_believing(scored: list[dict]):
    """A three-arm result whose `belief_vs_outcome` carries a roster, shaped as the real one is."""
    stayed = [d["believed_p_retain"] for d in scored if d["retained"]]
    left = [d["believed_p_retain"] for d in scored if not d["retained"]]
    wins = sum((s > lo) + 0.5 * (s == lo) for s in stayed for lo in left)

    def runner() -> dict:
        result = _fake_runner()
        result["belief_vs_outcome"] = {
            "available": True,
            "scored_decisions": [dict(d) for d in scored],
            "discrimination_auc": wins / (len(stayed) * len(left)),
            "auc_population": {"retained": len(stayed), "left": len(left)},
            "scored_share_of_priced": 0.75,
        }
        return result

    return runner


_ROSTER = [
    {"account": "ACC-0001", "term_start": "2021-06-01", "believed_p_retain": 0.91,
     "retained": True, "chosen_margin_gbp_per_mwh": 12.0},
    {"account": "ACC-0001", "term_start": "2022-06-01", "believed_p_retain": 0.62,
     "retained": True, "chosen_margin_gbp_per_mwh": 11.0},
    {"account": "ACC-0002", "term_start": "2021-06-01", "believed_p_retain": 0.62,
     "retained": False, "chosen_margin_gbp_per_mwh": 18.0},
    {"account": "ACC-0003", "term_start": "2021-06-01", "believed_p_retain": 0.40,
     "retained": False, "chosen_margin_gbp_per_mwh": 21.0},
]


def test_a_floor_row_carries_the_roster_its_auc_was_scored_over():
    """The field, per seed, and it is the run block's own list rather than a re-derivation.

    THE ASSERTION IS AGAINST THE RUNNER'S OWN DECISIONS, not against a second construction here.
    A row whose roster is rebuilt by the writer could drift from the AUC beside it with nothing
    able to see it -- which is exactly the state the consumer's `disagrees` branch fails closed
    on, and the reason that branch has to be unreachable on a correctly written row.
    """
    result = noise_floor([11111, 22222], runner=_runner_believing(_ROSTER))

    for row in result["seeds"]:
        roster = row.get("scored_decisions")
        assert roster is not None, (
            f"seed {row['seed']} carries no roster beside its AUC, so the only null available to it "
            f"is the untied closed form: {sorted(row)}")
        assert len(roster) == len(_ROSTER)
        assert [d["account"] for d in roster] == [d["account"] for d in _ROSTER]
        assert [d["term_start"] for d in roster] == [d["term_start"] for d in _ROSTER]
        assert [d["believed_p_retain"] for d in roster] == [
            d["believed_p_retain"] for d in _ROSTER]
        assert [d["retained"] for d in roster] == [d["retained"] for d in _ROSTER]
        # THE ROSTER AND THE COUNTS BESIDE IT ARE THE SAME POPULATION. Two retained and two
        # departed in the fixture; a writer that filtered one side would leave the AUC on the row
        # describing a population the roster no longer is.
        assert row["auc_population"] == {"retained": 2, "left": 2}
        # THE ARM'S PRICE IS NOT CARRIED. It is neither the belief nor the outcome and no null
        # needs it; naming the drop keeps a later widening deliberate rather than incidental.
        assert "chosen_margin_gbp_per_mwh" not in roster[0]


def test_the_term_half_of_the_key_survives_so_two_renewals_of_one_account_stay_distinct():
    """WHY `term_start` IS ON THE ROW AND NOT DROPPED AS DECORATION.

    The roster is keyed by (account, term_start): `ACC-0001` renews twice in the fixture at
    different beliefs and both are scored. An account-only row makes those two decisions
    indistinguishable, and a reader counting rows per account reads a duplicate where there is a
    second renewal. This is the leg that reds if the four keys are narrowed to the three the
    drawn direction literally named.
    """
    row = noise_floor([11111, 22222], runner=_runner_believing(_ROSTER))["seeds"][0]

    same_account = [d for d in row["scored_decisions"] if d["account"] == "ACC-0001"]
    assert len(same_account) == 2
    assert len({d["term_start"] for d in same_account}) == 2, (
        "both renewals of one account collapsed onto one key, so the roster cannot say which "
        "decision each belief belongs to")


def test_a_seed_whose_run_measured_no_belief_writes_no_roster_and_says_why():
    """FAILS CLOSED, on the same footing as the AUC beside it.

    An empty list would be a roster of no decisions -- which is a real reading, meaning the arm
    priced nothing that could be scored -- and it must not be how "this run has no
    `belief_vs_outcome` at all" renders. `_fake_runner` carries no belief block, which is the
    state every floor run before 2026-08-30 was in.
    """
    row = noise_floor([11111, 22222], runner=_fake_runner)["seeds"][0]

    assert row.get("scored_decisions", "missing") is None, (
        "the row wrote a roster of no decisions where it measured no belief at all; an empty "
        "list is a real reading and must not be how 'not measured' renders")
    assert row["discrimination_auc"] is None
    assert row["auc_unavailable_because"], "the row went silent about why it carries no AUC"


# ---------------------------------------------------------------------------
# 14. THE ROW CAN SAY WHICH ARM MOVED, AND WHICH DECISION SET ITS RESIDUAL WAS TAKEN OVER
# ---------------------------------------------------------------------------
#
# THE DEFECT THIS SECTION EXISTS FOR (2026-09-24). `selection_gbp` is
# `value_advantage_gbp - level_advantage_gbp`, and BOTH advantages subtract the same
# `control_net_gbp` -- so the control arm cancels and the residual is
# `value_arm_net_gbp - level_arm_net_gbp`. The two surviving arms differ by the renewal-margin
# rule and by nothing else, which means every pound the elasticity re-draw moves outside the
# renewals the value arm priced lands in both nets identically, cancels in the residual, and
# surfaces as the two advantages moving by an IDENTICAL amount. The row published only those two
# differences and dropped all three levels, so that state was indistinguishable from "the control
# arm moved alone" -- and a seed pair that changed no priced decision reported a residual pinned
# to fifteen digits while looking, on the published row, like two genuinely different draws.
#
# WHY THAT IS NOT A SMALL NUMBER BUT A STRUCTURAL ZERO, and why the sem is rewarded by it: a
# family whose five draws share three decision sets reports the sd of three draws under the name
# of five, and a family that pinned all five would report a spread of zero and declare itself
# infinitely confident. The published floor states a NEGATIVE selection sign at 2.50 sems over
# eighteen draws, five of which repeat.


def test_the_row_carries_the_three_nets_its_two_advantages_are_differences_OF():
    """And they RECONCILE with the advantages on the same row, which is the leg that can fail.

    KEYED TO THE IDENTITY, NOT TO THE FIXTURE'S NUMBERS. Asserting `control_net_gbp == 100_000`
    would go green on a writer that copied the level arm's net onto the value arm's key; the two
    subtractions cannot. This is also what makes the pinning mechanism checkable by a reader:
    the third assertion is the whole finding, that the control arm cancels out of the residual.
    """
    for row in noise_floor([11111, 22222], runner=_fake_runner)["seeds"]:
        for key in ("control_net_gbp", "value_arm_net_gbp", "level_arm_net_gbp"):
            assert row.get(key) is not None, (
                f"seed {row['seed']} publishes its advantages and not the levels they are "
                f"differences of, so a lockstep move cannot be attributed to an arm: {sorted(row)}")

        assert row["value_arm_net_gbp"] - row["control_net_gbp"] == pytest.approx(
            row["value_advantage_gbp"]), "the value arm's net and its advantage disagree"
        assert row["level_arm_net_gbp"] - row["control_net_gbp"] == pytest.approx(
            row["level_advantage_gbp"]), "the level arm's net and its advantage disagree"
        # THE CONTROL ARM CANCELS. This is why two advantages can move in lockstep to the last
        # digit while the residual does not move at all.
        assert row["value_arm_net_gbp"] - row["level_arm_net_gbp"] == pytest.approx(
            row["selection_gbp"]), (
            "the residual is not the two surviving arms' difference, so the control arm is not "
            "cancelling and the whole reading of this instrument is different")


def test_the_fingerprint_SEPARATES_a_changed_decision_set_and_JOINS_an_unchanged_one():
    """ONE CONTROL OVER THE WHOLE PARTITION, because each leg alone is passed by a broken writer.

    A fingerprint pinned to a constant joins everything and passes the "same roster, same digest"
    leg. A fingerprint that mixed in the seed separates everything and passes the "changed
    roster, changed digest" leg. Only both together can fail, and the field's entire purpose is
    counting DISTINCT decision sets -- a field that is always-equal or always-distinct reports
    the family's repeat count as 1 or as n, and both are answers arrived at by measuring nothing.
    """
    moved = [dict(d) for d in _ROSTER]
    moved[0]["retained"] = not moved[0]["retained"]

    same_a = noise_floor([11111, 22222], runner=_runner_believing(_ROSTER))["seeds"]
    changed = noise_floor([33333, 44444], runner=_runner_believing(moved))["seeds"]

    assert same_a[0]["priced_decision_fingerprint"] == same_a[1]["priced_decision_fingerprint"], (
        "two seeds that met the SAME decision set were given different fingerprints, so a family "
        "cannot count its repeats and every pinned draw reads as an independent one")
    assert same_a[0]["priced_decision_fingerprint"] != changed[0][
        "priced_decision_fingerprint"], (
        "a roster whose outcome flipped kept its fingerprint, so a decision set that really did "
        "move reads as a repeat and the family under-counts its own dispersion")


def test_a_seed_that_MEASURED_no_belief_is_UNKNOWN_and_not_an_agreeing_draw():
    """FAILS CLOSED TOWARD UNKNOWN, and the distinction is the one that changes a published sem.

    Two un-measured seeds must not fingerprint alike: a consumer counting distinct fingerprints
    would read them as one repeated draw and shrink the spread it is entitled to -- the exact
    direction this instrument already errs in. A digest of the empty list would do that, which is
    why `priced_decision_fingerprint(None)` is None while `([])` is a real digest: a seed that
    priced NOTHING is a reading, and a seed nobody scored is not.
    """
    row = noise_floor([11111, 22222], runner=_fake_runner)["seeds"][0]

    assert row.get("priced_decision_fingerprint", "missing") is None, (
        "the row fingerprinted a roster it never had, so 'not measured' is about to be counted "
        "as a repeated draw")
    assert priced_decision_fingerprint([]) is not None, (
        "an arm that priced nothing scorable was given the same answer as a seed nobody "
        "measured; those are different states and a repeat count differences them")


def test_the_landed_five_seed_family_pins_its_residual_EXACTLY_when_no_priced_decision_moved():
    """THE EVIDENCE, on the artefact this finding was found in, not on a fixture.

    Ten seed pairs. The lockstep is exactly coextensive with an unchanged roster in BOTH
    directions -- which is the claim, and a one-directional check would be passed by an
    instrument whose advantages happened to move together for an unrelated reason. Pair 12-vs-14
    is the decisive row: a genuinely different world (both advantages moved 162.0809719999961)
    with an unchanged decision set and a residual identical to fifteen digits.

    KEYED TO THE PROPERTY AND NOT TO TODAY'S COUNT. It asserts the correspondence, never "3 of
    10 pairs are pinned" -- a re-run of this family at a wider book should move that count and
    must not red this, while an instrument that started pinning residuals across CHANGED
    decisions is a different mechanism and must.
    """
    import itertools
    import json as _json
    from pathlib import Path

    artefact = Path(__file__).resolve().parents[2] / "docs" / "observability" / (
        "value_cycle_ab_s1_noise_floor_five_seed_head_20260924.json")
    rows = _json.loads(artefact.read_text(encoding="utf-8"))["seeds"]
    assert len(rows) >= 2, "the landed family carries no pairs to reconcile"

    pinned_pairs = 0
    for a, b in itertools.combinations(rows, 2):
        same_decisions = a["scored_decisions"] == b["scored_decisions"]
        lockstep = (a["value_advantage_gbp"] - b["value_advantage_gbp"]) == (
            a["level_advantage_gbp"] - b["level_advantage_gbp"])
        assert lockstep == same_decisions, (
            f"seeds {a['seed']} and {b['seed']}: the two advantages moved in lockstep="
            f"{lockstep} while their priced decision sets were identical={same_decisions}. The "
            "mechanism behind the pinned residual is not what this control records.")
        if same_decisions:
            pinned_pairs += 1
            assert a["selection_gbp"] == b["selection_gbp"], (
                f"seeds {a['seed']} and {b['seed']} met one decision set and still differ on the "
                "residual, so the residual carries something outside the priced renewals")

    # THE RARE BRANCH IS REACHABLE. A family that pinned no pair at all would pass every
    # assertion above vacuously, and this control's whole subject would be unobserved.
    assert pinned_pairs > 0, (
        "no pair in the landed family shares a decision set, so the pinning this control exists "
        "to characterise was never exercised by it")


# ---------------------------------------------------------------------------
# THE PER-ACCOUNT COLUMN ON THE ROW (2026-09-27)
#
# The row carried three seed-level nets and no per-account money, which is why
# `SEAT_RESULT_RENEWAL_COUNT_EXPLAINS_NONE_OF_THE_SELECTION_RESIDUAL_AND_THE_VARIANCE_IS_ONE_
# DISCRETE_EVENT_IN_THE_LEVEL_ARM_2026-09-27` could measure a two-state switch GBP 5,387.65 wide
# and could not name a single account inside it. These controls are on the WRITER: the block itself
# is proven in `tests/tools/test_run_value_cycle_ab.py`, and what can go wrong here is the row
# publishing an empty column that a consumer differences into a clean zero.
# ---------------------------------------------------------------------------


def _runner_with_a_per_account_column(column, *, value_net=None, level_net=None, available=True):
    """A runner whose `level_vs_selection` carries a `by_account` block, plus the arm blocks.

    The arm blocks are separate from `by_account` on purpose -- that is where the real writer reads
    the two per-arm columns from, so a fixture that put them inside `by_account` would let the
    writer read the wrong place and still pass.
    """
    def runner():
        result = _fake_runner()
        result["level_vs_selection"]["by_account"] = (
            {"available": True, "column": dict(column),
             "accounts_in_the_union": len(column),
             "gross_absolute_movement_gbp": sum(abs(v) for v in column.values()),
             "gross_to_net_ratio": 2.0,
             "herfindahl_of_absolute_contribution": 0.5,
             "effective_accounts": 2.0,
             "accounts_holding_90pc_of_gross_movement": 1,
             "largest_single_account": "A", "largest_single_contribution_gbp": 9.0,
             "largest_share_of_gross": 0.9,
             "depth_by_account": {"value_arm": {"A": 3}, "level_arm": {"A": 3}},
             "depth_against_money": {"available": True, "spearman_rho": 0.1},
             "roster_difference": {"accounts_in_one_arm_only": 1,
                                   "accounts_only_in_the_value_arm": ["A"],
                                   "accounts_only_in_the_level_arm": [],
                                   "gbp_from_accounts_in_one_arm_only": 9.0,
                                   "gbp_from_accounts_in_both_arms": 1.0}}
            if available else
            {"available": False, "why_not": "this run predates the per-account column"})
        result["value_arm"] = {"net_by_billing_account_gbp": dict(value_net or {})}
        result["level_arm"] = {"net_by_billing_account_gbp": dict(level_net or {})}
        return result
    return runner


def test_the_row_carries_the_whole_per_account_column_and_both_arms_own_columns():
    """THE WHOLE COLUMN, because the reading that names the switch is a DIFF BETWEEN TWO SEEDS'
    COLUMNS and a top-N slice per seed cannot be differenced -- an account large in one seed and
    outside the other's slice reads as a large move when it may be a small one. And BOTH ARMS'
    columns, because 99.84% of the variance is the level arm's own net, so "which term moved" is
    the question, and a difference whose two terms are absent cannot answer it."""
    floor = noise_floor(
        [1, 2], runner=_runner_with_a_per_account_column(
            {"A": 9.0, "B": 1.0}, value_net={"A": 9.0, "B": 2.0},
            level_net={"A": 0.0, "B": 1.0}))
    for row in floor["seeds"]:
        assert row["selection_by_account_gbp"] == {"A": 9.0, "B": 1.0}, row
        assert row["selection_by_account_unavailable_because"] is None
        assert row["value_arm_net_by_account_gbp"] == {"A": 9.0, "B": 2.0}, row
        assert row["level_arm_net_by_account_gbp"] == {"A": 0.0, "B": 1.0}, row
        assert row["renewals_priced_by_account"] == {"A": 3}, row
        assert row["selection_concentration"]["effective_accounts"] == 2.0, row
        assert row["selection_roster_difference"]["accounts_only_in_the_value_arm"] == ["A"], row



def test_the_row_carries_what_each_arm_decided_and_its_arrears_lines():
    """b6a21c885: no artefact recorded what either arm decided, so "the arms decided differently on
    this account" could not be counted. The join is worthless if the floor row drops it, because
    the row is what a later grade reads. The same holds for the arrears columns."""
    from tools.run_value_cycle_ab import decided_differently_by_account

    def decision(term, rate):
        return {"customer_id": "A", "commodity": "electricity", "term_start": term,
                "declined": False, "chosen_margin_gbp_per_mwh": 20.0,
                "offered_rate_gbp_per_mwh": rate}

    value, level = [decision("2017-03-23", 100.0)], [decision("2017-03-23", 90.0)]
    base = _runner_with_a_per_account_column({"A": 9.0}, value_net={"A": 9.0},
                                             level_net={"A": 0.0})

    def runner():
        result = base()
        result["renewal_decisions_by_arm"] = {"value_arm": value, "level_arm": level}
        result["decided_differently_by_account"] = decided_differently_by_account(value, level)
        result["level_arm"]["arrears_reconciliation"] = {"reconciles": True}
        result["value_arm"]["arrears_lines_by_billing_account_gbp"] = {"A": {"pre_4c_net_gbp": 9.0}}
        return result

    for row in noise_floor([1, 2], runner=runner)["seeds"]:
        assert row["renewal_decisions_by_arm"] == {"value_arm": value, "level_arm": level}, row
        assert row["decided_differently_by_account"]["A"]["offered_a_different_rate"] == 1, row
        assert row["level_arm_arrears_reconciliation"] == {"reconciles": True}, row
        assert row["value_arm_arrears_lines_by_account_gbp"] == {"A": {"pre_4c_net_gbp": 9.0}}, row

def test_a_run_predating_the_column_writes_None_AND_A_REASON_not_an_empty_column():
    """R15 FAIL-OPEN, and it is the defect that matters most here: an empty dict and an unrecorded
    column are the same bytes, and a consumer differencing two empty columns gets "no account
    moved" -- the most reassuring wrong answer this artefact could carry. The reason is the row's
    own, taken from the block, so it names the run's age rather than being written down here."""
    floor = noise_floor([1, 2], runner=_runner_with_a_per_account_column({}, available=False))
    for row in floor["seeds"]:
        assert row["selection_by_account_gbp"] is None, row
        assert "predates" in row["selection_by_account_unavailable_because"], row
        assert row["renewals_priced_by_account"] is None, row
        assert row["selection_concentration"] is None, row
        assert row["selection_roster_difference"] is None, row


def test_a_runner_with_no_by_account_block_at_all_is_also_a_named_absence():
    """A folded family whose members ran before 2026-09-27 reaches the writer with no `by_account`
    key at all, which must not raise -- the family's other columns are fine and refusing it would
    throw away 18 seeds of work -- and must not publish an empty column either."""
    floor = noise_floor([1, 2], runner=_fake_runner)
    for row in floor["seeds"]:
        assert row["selection_by_account_gbp"] is None, row
        assert "predates" in row["selection_by_account_unavailable_because"], row
        assert row["value_arm_net_by_account_gbp"] is None, row


def test_a_launcher_handing_a_floor_leg_over_after_a_bare_dash_dash_is_not_itself_a_leg(tmp_path):
    """`launch_long_job ... -- python3 -m tools.run_value_cycle_ab --noise-floor-seeds ...` carries
    the leg's tokens in its own argv, and the leg runs in another unit, so it is neither this
    process's ancestor nor the launcher's child. The launcher (18 MB) was priced as an 11.2 GB leg,
    and every floor launched through it refused itself on 2026-10-14.

    Fires on: reading argv past the first bare `--`. The real leg must still be counted, so a
    census that drops every leg does not pass."""
    from tools.run_value_cycle_ab import running_floor_legs

    leg = ["python3", "-m", "tools.run_value_cycle_ab", "--noise-floor-seeds", "11111,22222"]
    _fake_proc(tmp_path, {
        999101: (1, 18 * 1024, ["python3", "-m", "background.launch_long_job", "--job", "floor-a",
                                "--peak-mb", "11200", "--"] + leg),
        999102: (1, 4096 * 1024, leg),
    })
    census = running_floor_legs(proc_root=tmp_path)
    assert [pid for pid, _rss, _peak in census] == [999102], repr(census)


def test_the_floor_publishes_each_accounts_selection_spread_and_refuses_a_partial_family():
    # Defect named (steer 1.4): a floor whose `selection_gbp` spread is calm while accounts cancel
    # inside it. Both legs: the full family yields the per-account spread, and one seed without a
    # column makes the whole block unavailable rather than a spread over a smaller family.
    from tools.run_value_cycle_ab import selection_effect_error
    rows = [{"seed": 1, "selection_by_account_gbp": {"A": 50.0, "B": -50.0}},
            {"seed": 2, "selection_by_account_gbp": {"A": -50.0, "B": 50.0}}]
    e = selection_effect_error(rows)
    assert e["available"] and e["total_stdev"] == 0.0 and e["worst_household_effect_stdev"] > 70
    gap = selection_effect_error(rows + [{"seed": 3, "selection_by_account_gbp": None}])
    assert gap["available"] is False and "[3]" in gap["why_not"]

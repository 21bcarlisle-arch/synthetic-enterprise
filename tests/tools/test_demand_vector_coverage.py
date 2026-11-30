"""Sizing a sample against a DISTRIBUTION, each test named by the defect it catches.

The canon's correction is that a coverage claim measured on a scalar is measuring something else.
The two defects below are the same mistake committed inside the fix for it: a criterion whose bar
loosens as the sample shrinks, and a test that compares margins while the thing it exists to catch
lives in the joint.
"""
from __future__ import annotations

import numpy as np
import pytest

from tools import demand_vector_coverage as dvc


def _grid(n=4000, seed=0):
    """A synthetic population with ONE COLUMN PER DECLARED AXIS.

    Built from `dvc.AXES` rather than a hand-written list of five: when weather sensitivity was
    added as a sixth axis every fixture here silently disagreed with the module and six controls
    failed at once. A fixture whose width is hardcoded is a fixture that goes stale the moment the
    subject grows.

    EVERY COLUMN DRAWS FROM ITS OWN STREAM, and that is load-bearing rather than tidy. Until
    2026-09-09 all of them consumed one shared `rng` in dict order, so ADDING OR REMOVING ANY COLUMN
    RESHUFFLED EVERY COLUMN BELOW IT. Deleting `seasonal_swing` on the day the axis went reds
    `test_THE_WEIGHTING_MUST_DO_WORK` at seed 7 -- and it reds because the four columns after it got
    different random numbers, not because the vector lost an axis. Held draws, six axes, seeds
    7/11/13/21/42: designed beats random every time. A shared stream turns "I changed one axis" into
    "I changed the whole population", which is exactly the confound that makes a red unattributable
    and invites re-tuning the fixture until it agrees.
    """
    def stream(name):
        return np.random.default_rng([seed, sum(name.encode())])

    gas = stream("annual_gas_kwh").lognormal(9.2, 0.6, size=n)
    columns = {
        "annual_gas_kwh": gas,
        "annual_electricity_kwh": stream("elec").lognormal(7.9, 0.5, size=n),
        "weather_sensitivity_kwh_per_degree_day": gas * stream("wsens").uniform(0.0002, 0.0006, size=n),
        "peak_window_share": stream("peak").uniform(0.19, 0.26, size=n),
        "insulation_ceiling_kwh": gas * stream("insul").uniform(0.05, 0.45, size=n),
        "turndown_ceiling_kwh": gas * stream("turndown").uniform(0.04, 0.09, size=n),
    }
    missing = [a for a in dvc.AXES if a not in columns]
    assert not missing, f"the fixture has no column for {missing}; add one rather than let it drift"
    return np.stack([columns[a] for a in dvc.AXES], axis=1)


def test_THE_BAR_DOES_NOT_LOOSEN_AS_THE_SAMPLE_SHRINKS():
    """THE DEFECT THE FIRST VERSION SHIPPED. Acceptance was "the KS distance is under the two-sample
    CRITICAL VALUE", and that value grows as n shrinks -- a thirteen-case sample passed trivially
    because a test that size has almost no power to fail. It returned N = 13 and N = 21, the two
    smallest sizes on the ladder, which is the answer that criterion will always give.

    A sample-size rule whose bar moves with the sample is not a sample-size rule."""
    values = _grid()
    reference = dvc._Reference(values, dvc.AXES)
    rng = np.random.default_rng(1)

    tiny = values[rng.choice(len(values), size=13, replace=False)]
    verdict = dvc.accepts_against(tiny, reference, tolerance=dvc.DISTRIBUTION_TOLERANCE)
    assert not all(v["accepts"] for v in verdict.values()), (
        "a 13-case sample reproduced a 4,000-point distribution to within 5 points of mass "
        "everywhere -- the bar is moving with n again")
    assert verdict["JOINT"]["detectable_at_alpha"] > dvc.DISTRIBUTION_TOLERANCE, (
        "at 13 cases a test could still detect a discrepancy smaller than the tolerance, so the "
        "power statement this reports is wrong")


def test_THE_JOINT_CATCHES_WHAT_THE_MARGINS_CANNOT():
    """THE SECOND VERSION'S DEFECT, and it is the canon's own point one level up. Testing each axis
    separately returned the SAME N with and without the response axes, because two households with
    identical consumption and opposite insulation ceilings differ in the JOINT and in neither
    margin -- the exact pair the canon says are different customers.

    Built so the two populations have IDENTICAL marginals by construction: the same values, paired
    differently. A per-axis test cannot tell them apart and must not be able to; the sliced joint
    test must."""
    n = 4000
    base = _grid(n=n, seed=2)
    ceiling_at = dvc.AXES.index("insulation_ceiling_kwh")
    gas_at = dvc.AXES.index("annual_gas_kwh")
    aligned = base.copy()
    aligned[:, gas_at] = np.sort(base[:, gas_at])
    aligned[:, ceiling_at] = np.sort(base[:, ceiling_at])
    opposed = aligned.copy()
    opposed[:, ceiling_at] = np.sort(base[:, ceiling_at])[::-1]

    for j in range(len(dvc.AXES)):
        assert dvc.ks_distance(aligned[:, j], opposed[:, j]) == pytest.approx(0.0, abs=1e-12), (
            f"axis {j} differs between the two populations, so this fixture no longer isolates "
            "the joint")

    reference = dvc._Reference(aligned, dvc.AXES)
    verdict = dvc.accepts_against(opposed, reference, tolerance=0.05)
    assert all(verdict[a]["d"] == pytest.approx(0.0, abs=1e-12) for a in dvc.AXES), (
        "a marginal test saw a difference; the fixture is not marginal-identical")
    assert verdict["JOINT"]["d"] > 0.05, (
        "the joint test cannot tell a population where the biggest ceilings sit on the biggest "
        "users from one where they sit on the smallest -- which is the only difference the canon "
        "cares about")


def test_ADDING_THE_RESPONSE_AXES_IS_NEVER_EASIER():
    """A PROPERTY, not today's answer. The response criterion tests a superset of directions, so it
    can never accept a sample the distribution criterion rejects. If it ever did, the two are not
    measuring the same population and the second number is not the harder one the canon calls the
    real one."""
    values = _grid(seed=3)
    pop = {"values": values}
    for tol in (0.10, 0.05):
        nd, _ = dvc.smallest_n(pop, dvc.DISTRIBUTION_AXES, ns=(55, 144, 377, 987), tolerance=tol,
                               replicates=2, seed=4)
        nr, _ = dvc.smallest_n(pop, dvc.AXES, ns=(55, 144, 377, 987), tolerance=tol,
                               replicates=2, seed=4)
        if nd is not None and nr is not None:
            assert nr >= nd, (
                f"at tolerance {tol} spanning response needed {nr} against {nd} for the "
                "distribution alone -- the superset criterion came out easier")


def test_THE_PRE_PROJECTED_REFERENCE_IS_THE_SAME_TEST(tmp_path):
    """AN EQUIVALENCE, ESTABLISHED RATHER THAN ASSUMED. The reference is projected once instead of
    per call because the measurement did not finish otherwise. An optimisation that changes the
    answer is not an optimisation, so the fast path and the plain path are asserted equal."""
    values = _grid(seed=5)
    rng = np.random.default_rng(6)
    sample = values[rng.choice(len(values), size=300, replace=False)]

    fast = dvc.accepts_against(sample, dvc._Reference(values, dvc.AXES), tolerance=0.05)
    slow = dvc.accepts(sample, values, axes=dvc.AXES, tolerance=0.05)
    for axis in dvc.AXES:
        assert fast[axis]["d"] == pytest.approx(slow[axis]["d"], abs=1e-9)
    assert fast["JOINT"]["d"] == pytest.approx(slow["JOINT"]["d"], abs=1e-9), (
        "the pre-projected joint disagrees with the plain one, so the speed-up changed the test")


def test_THE_CEILING_IS_WHAT_IS_LEFT_TO_DO_not_what_a_bare_fabric_would_gain():
    """THE CANON'S OWN EXAMPLE, held as a control. Two households with identical consumption and
    opposite insulation ceilings are different customers; that is only true if the ceiling reads
    what is ALREADY INSTALLED. NEED carries LI_FLAG and CWI_FLAG per dwelling, and a dwelling with
    both must have a smaller remaining ceiling than the same dwelling with neither."""
    from tools import need_stock_joint as need

    if not need.NEED_CSV.is_file():
        pytest.skip("the NEED sample is not on this machine")

    base = {"PROP_TYPE": "Semi detached", "PROP_AGE_BAND": "1", "FLOOR_AREA_BAND": "3"}
    bare = dvc._fabric_for({**base, "LI_FLAG": "0", "CWI_FLAG": "0"}, retrofitted=False)
    done = dvc._fabric_for({**base, "LI_FLAG": "1", "CWI_FLAG": "1"}, retrofitted=False)
    target = dvc._fabric_for({**base, "LI_FLAG": "0", "CWI_FLAG": "0"}, retrofitted=True)

    assert bare[0] > done[0], "an uninsulated dwelling does not lose more heat than an insulated one"
    assert (bare[0] - target[0]) > (done[0] - target[0]), (
        "the remaining ceiling is the same whether or not the measures are already installed, so "
        "the sample cannot tell the canon's two households apart")


def test_THE_SHAPE_COMPONENTS_ARE_DECLARED_BLIND_AND_ANNUAL_ELECTRICITY_IS_NOT():
    """THE CORRECTION THE DIRECTOR FORCED. This used to assert that annual electricity was absent,
    and that was a real deferral dressed as a dependency: the HALF-HOURLY SHAPE needs a presence
    pattern and waits for `W2_19`; ANNUAL ELECTRICITY is carried per dwelling by NEED and waits for
    nothing. Bundling them deferred the axis that turns a floor into a number.

    So electricity must now be IN, and the SHAPE components must be declared blind.

    RENAMED AND RE-KEYED 2026-09-09, AND THE OLD VERSION IS THE CASE STUDY. It asserted
    `blind_to == ("half_hourly_electricity_shape",)` -- an exact tuple, which is a control keyed to
    today's answer rather than to the property. When `seasonal_gas_shape` was added to the blind
    list, this went RED because the module had become MORE HONEST: the axis that had been standing
    in for seasonal shape was an invented affine copy of the weather-sensitivity axis, and deleting
    it turned an undeclared blindness into a declared one. A control that reds on a correction and
    would have stayed green on the invented axis is pointed exactly backwards, which is the failure
    CLAUDE.md names and this project has hit repeatedly.

    WHAT THE PROPERTY ACTUALLY IS: neither SHAPE component may be claimed as covered, because
    nothing in this instrument distinguishes either -- the half-hourly shape because
    `peak_window_share` carries a level rather than a shape, and the seasonal gas shape because
    `demand_case_coverage.DOYS` stops on 31 March, so the cold-half share of the year's demand is
    not computable here at all. Both of those are structural, and a later build that genuinely
    measures one takes it OFF the blind list and tightens this control -- which is a change to make
    deliberately, not one to trip over."""
    assert dvc.UNCOUNTED_AXES, "the uncounted axes must be enumerated, not left to prose"
    for component in ("half_hourly_electricity_shape", "seasonal_gas_shape"):
        assert component in dvc.REDUCES_OVER.blind_to, (
            f"{component} is a component of the canon's demand vector that this instrument cannot "
            "distinguish, so it must be DECLARED blind. An undeclared blindness is how an invented "
            "axis gets read as coverage -- see DISTRIBUTION_AXES on `seasonal_swing`.")
    assert "seasonal_swing" not in dvc.AXES, (
        "`seasonal_swing` was an affine function of the heat-loss coefficient and so a duplicate of "
        "`weather_sensitivity_kwh_per_degree_day`, with its 0.15 and 0.5 unsourced. Re-adding a "
        "seasonal axis means measuring the share of demand in the coldest half, which needs a model "
        "that runs past 31 March.")
    assert "half_hourly_shape_by_composition" in dvc.UNCOUNTED_AXES
    assert dvc.PEAK_WINDOW_IS_LEVEL_DRIVEN is True, (
        "if the multipliers gain a real shape distinction this flag comes off, and this control "
        "should tighten with it rather than being deleted")
    assert "annual_electricity_kwh" in dvc.AXES, (
        "annual electricity is observed in NEED and has no W2_19 dependency; deferring it is what "
        "kept the answer a floor")
    # THE DECLARATION IS ASSERTED BY THE LANE THAT OWNS IT, not duplicated here. The AST census
    # (`tools/reduction_dimension.py`) spans twelve modules and lands as one change; its own suite
    # checks every declaration including this module's. A `hasattr` guard here did not work and
    # should not have: the symbol-landing check reads references STATICALLY, so a guarded reference
    # to a symbol no blob supplies is still a consumer without a supplier -- and reaching for
    # `getattr` to slip past it would be evading a control rather than satisfying it.
    import re

    flat = re.sub(r"\s*#:?\s+", " ",
                  (dvc.PROJECT / "tools" / "demand_vector_coverage.py").read_text(encoding="utf-8"))
    assert "half_hourly_electricity_shape" in flat, (
        "the one axis still waiting on W2_19 must be named in the module, or the floor caveat "
        "survives only in a report that gets summarised away")


def test_THE_WEIGHTING_MUST_DO_WORK_or_the_design_has_reverted_to_representativeness():
    """THE DIRECTOR'S OWN TELL, WRITTEN INTO THE CANON AND NOW INTO A CONTROL.

    *"If N comes out at the scale a random sample would need, the weighting is doing no work and the
    design has reverted to representativeness."* It did: the acceptance test drew
    `rng.choice(len(values), size=n)` while the module's docstring quoted "each drawn case carries
    the population mass it stands for". No weight entered the test at all, and the answer -- 8,500 --
    was the size a random sample needs.

    A deliberately-chosen weighted sample must beat a random one by a wide margin on the same
    acceptance, or one of the two is not what its name says."""
    values = _grid(n=6000, seed=7)
    reference = dvc._Reference(values, dvc.AXES)

    chosen = dvc.choose_for_difference(values, 120, seed=0)
    weights = dvc.fit_weights(values, chosen, reference)
    designed = max(v["d"] for v in
                   dvc.accepts_weighted(values[chosen], weights, reference).values())

    rng = np.random.default_rng(3)
    same_size = values[rng.choice(len(values), size=len(chosen), replace=False)]
    random_draw = max(v["d"] for v in dvc.accepts_against(same_size, reference).values())

    assert designed < random_draw, (
        f"the designed sample scored {designed:.4f} against a random draw's {random_draw:.4f} at "
        "the same size -- the weighting is doing no work, which is the exact state the canon's tell "
        "was written to catch")


def test_THE_WEIGHTS_ARE_FITTED_ON_DIRECTIONS_THE_TEST_DOES_NOT_SCORE():
    """FITTING TO THE ANSWER, and it is the obvious way to make this design look better than it is.
    The weights are solved against `FIT_SLICES` directions; the acceptance scores `JOINT_SLICES`
    others. If the two sets were the same, a passing sample would have learned the test rather than
    the population."""
    reference = dvc._Reference(_grid(n=500), dvc.AXES)
    rng = np.random.default_rng(999)
    fit_dirs = rng.normal(size=(dvc.FIT_SLICES, len(dvc.AXES)))
    fit_dirs /= np.linalg.norm(fit_dirs, axis=1, keepdims=True)

    for u in fit_dirs:
        for v in reference.directions:
            assert abs(float(np.dot(u, v))) < 0.9999, (
                "a fit direction coincides with a test direction, so the weights were fitted to the "
                "criterion that scores them")


def test_A_NEGATIVE_WEIGHT_IS_A_HOUSEHOLD_COUNT_BELOW_ZERO():
    """Non-negativity is not a solver convenience. A case that has to be SUBTRACTED to make the
    distribution work is a case that should not have been chosen, and a sample carrying one cannot
    be handed to anything that reads weights as households."""
    values = _grid(n=3000, seed=8)
    reference = dvc._Reference(values, dvc.AXES)
    chosen = dvc.choose_for_difference(values, 60, seed=0)
    weights = dvc.fit_weights(values, chosen, reference)

    assert (weights >= 0).all(), "a chosen case carries negative mass"
    assert weights.sum() > 0, "every weight is zero, so the sample stands for nothing"


def test_CHOOSING_REJECTS_NEAR_DUPLICATES_and_keeps_the_tails():
    """The canon's two requirements on the choosing, together: *"distinct cases spanning the output
    variation, near-duplicates rejected, tails deliberately in"*. A cluster medoid is one household
    per distinct region of behaviour, so two near-identical households cannot both be chosen; the
    per-axis extremes are added explicitly because clustering alone would drop them."""
    values = _grid(n=4000, seed=9)
    chosen = dvc.choose_for_difference(values, 40, seed=0)

    for j in range(values.shape[1]):
        assert int(np.argmax(values[:, j])) in set(chosen.tolist()), (
            f"the maximum of axis {j} was not deliberately included")
        assert int(np.argmin(values[:, j])) in set(chosen.tolist()), (
            f"the minimum of axis {j} was not deliberately included")

    mean, sd = values.mean(axis=0), values.std(axis=0)
    z = (values - np.where(sd == 0, 1.0, sd) * 0 - mean) / np.where(sd == 0, 1.0, sd)
    picked = z[chosen]
    gaps = [np.min(np.sum((picked - p) ** 2, axis=1)[np.arange(len(picked)) != i])
            for i, p in enumerate(picked)]
    assert min(gaps) > 0.0, "two chosen cases occupy the same point in the output space"


def test_THE_PUBLISHED_N_COUNTS_CANDIDATES_and_the_carrying_count_cannot_pass_the_fit_rows(monkeypatch):
    """THE YARDSTICK DEFECT (why_the_demand_vector_n_never_converges_2026-11-30, cause 1). A rung's
    k is the candidates OFFERED to an NNLS fit, and NNLS gives positive weight to at most as many
    cases as it has rows: FIT_GRID * (axes + FIT_SLICES) + 1 per stratum. The 480k Ns of 15,030 to
    25,028 were therefore mostly zero-weight candidates, and the saved curves could not show it
    because they kept only the worst KS.

    KEYED TO THE PROPERTY, not to 2,281: the fit is shrunk so the cap is small, and the rung offers
    more candidates than the cap in EVERY stratum -- asserted first, or a bound that never binds
    would pass vacuously. Then every stratum's carrying count must sit at or under the cap the
    module itself reports, and the effective size can never exceed the carrying count."""
    monkeypatch.setattr(dvc, "FIT_GRID", 2)
    monkeypatch.setattr(dvc, "FIT_SLICES", 1)
    values = _grid(n=1200, seed=5)
    fuel = np.where(np.arange(len(values)) % 3 == 0, "elec", "gas")
    pop = {"values": values, "fuel": fuel}
    cap = dvc.carrying_cap(len(dvc.AXES))

    _n, curve = dvc.smallest_n_chosen(pop, dvc.AXES, ns=(120,), tolerance=0.0)
    (row,) = curve.values()

    assert row["carrying_cap_per_stratum"] == cap
    offered = {f: int(((fuel[dvc.choose_for_difference(values, 120, fuel=fuel)]) == f).sum())
               for f in ("elec", "gas")}
    assert all(k > cap for k in offered.values()), (
        f"the rung offered {offered} against a cap of {cap}: the bound cannot bind, so this "
        "control would pass whatever the carrying count was")
    assert set(row["carrying_weight_by_stratum"]) == {"elec", "gas"}
    for f, carried in row["carrying_weight_by_stratum"].items():
        assert 0 < carried <= cap, (
            f"stratum {f} reports {carried} cases carrying weight against an NNLS cap of {cap}: the "
            "count is reading candidates offered, not cases the fit weighted")
        assert row["effective_size_by_stratum"][f] <= carried + 1e-9
    assert row["carrying_weight"] == sum(row["carrying_weight_by_stratum"].values())
    assert row["effective_size"] <= row["carrying_weight"] + 1e-9
    assert row["candidates_offered"] > row["carrying_weight"]


def test_THE_EFFECTIVE_SIZE_IS_KISH_and_equals_the_count_only_when_weights_are_equal():
    assert dvc.effective_size([0.25] * 4) == pytest.approx(4.0)
    assert dvc.effective_size([0.7, 0.1, 0.1, 0.1, 0.0]) == pytest.approx(1.0 / 0.52)
    assert dvc.effective_size([0.0, 0.0]) == 0.0

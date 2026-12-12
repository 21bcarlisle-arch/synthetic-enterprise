"""Tests for the world-side stochastic population draw (W2_2_population_draw).

Covers the atom's falsifiable success criterion (acquisitions continue through
2025, not stopping dead at 2020) plus the three HARD architectural constraints:
drift-guard on duplicated anchored constants (epistemic wall), RNG substream
isolation (C-S2), and deterministic replay (C-S2).
"""
from __future__ import annotations

import datetime as dt
import json
import random
from pathlib import Path

import pytest

from simulation import population_draw as pd
from tools.epistemic_wall import forbidden_wall_imports

REPO_ROOT = Path(__file__).resolve().parents[2]


# ---------------------------------------------------------------------------
# Falsifiable success criterion (the FRAME note's own bar)
# ---------------------------------------------------------------------------
def test_acquisitions_continue_through_2025_not_stopping_at_2020():
    """The whole point of the atom: the synthetic book must show acquisitions
    in the 2021-2025 window that the hand-authored cast leaves completely
    empty. Over a spread of seeds, every year 2021..2025 must be reachable and
    the cohort must be non-empty."""
    years_seen = set()
    for seed in range(200):
        for cust in pd.iter_acquisition_events(base_seed=seed):
            year = int(cust.acquisition_date[:4])
            assert 2021 <= year <= 2025
            years_seen.add(year)
    assert years_seen == {2021, 2022, 2023, 2024, 2025}


def test_default_window_never_produces_pre_2021_acquisitions():
    for seed in range(50):
        for cust in pd.draw_population(base_seed=seed):
            assert cust.acquisition_date >= "2021-01-01"
            assert cust.acquisition_date <= "2025-12-31"


def test_customer_ids_are_synthetic_prefixed_and_unique():
    pop = pd.draw_population(base_seed=7, start_year=2021, end_year=2025)
    ids = [c.customer_id for c in pop]
    assert all(cid.startswith("SYN-") for cid in ids)
    assert len(ids) == len(set(ids))


# ---------------------------------------------------------------------------
# CONSTRAINT 1: drift-guard on duplicated anchored constants (epistemic wall)
# tests/ may import company.* / read docs -- the module itself may not.
# ---------------------------------------------------------------------------
def test_tdcv_bands_do_not_drift_from_domain_invariants():
    from company.compliance import domain_invariants as di

    expected = {
        "electricity": {
            "LOW": (di.TDCV_ELEC_LOW.low, di.TDCV_ELEC_LOW.high),
            "MEDIUM": (di.TDCV_ELEC_MEDIUM.low, di.TDCV_ELEC_MEDIUM.high),
            "HIGH": (di.TDCV_ELEC_HIGH.low, di.TDCV_ELEC_HIGH.high),
        },
        "gas": {
            "LOW": (di.TDCV_GAS_LOW.low, di.TDCV_GAS_LOW.high),
            "MEDIUM": (di.TDCV_GAS_MEDIUM.low, di.TDCV_GAS_MEDIUM.high),
            "HIGH": (di.TDCV_GAS_HIGH.low, di.TDCV_GAS_HIGH.high),
        },
    }
    assert pd.TDCV_BANDS_KWH == expected, (
        "population_draw's duplicated TDCV bands have drifted from "
        "company/compliance/domain_invariants.py -- re-sync them (WALL DISCIPLINE)."
    )


def test_dd_share_does_not_drift_from_assumptions_md():
    text = (REPO_ROOT / "docs" / "market_research" / "ASSUMPTIONS.md").read_text()
    # The exact anchored sentence in ASSUMPTIONS.md (DESNZ QEP June 2026).
    assert "72% of standard electricity customers and 75% of gas customers" in text, (
        "ASSUMPTIONS.md's DD-share anchor sentence changed -- re-verify "
        "DD_SHARE_ELEC / DD_SHARE_GAS against the new figure (WALL DISCIPLINE)."
    )
    assert pd.DD_SHARE_ELEC == 0.72
    assert pd.DD_SHARE_GAS == 0.75


def test_module_does_not_import_company_or_saas():
    """The wall, asked of the IMPORT GRAPH rather than of the file's punctuation.

    This was four verbatim copies of `for banned in ("import company", ...): assert banned not
    in src` -- a substring over raw source, which cannot tell an import from a comment ABOUT the
    wall and cannot see `from ..company.billing import engine` at all. `forbidden_wall_imports`
    is the one home; `tools/epistemic_wall.py` states what it does and does not reach.
    """
    crossed = forbidden_wall_imports(str(REPO_ROOT / "simulation" / "population_draw.py"))
    assert not crossed, f"epistemic-wall violation: population_draw.py imports {sorted(crossed)}"


# ---------------------------------------------------------------------------
# DIRECTOR CURRICULUM "PROFILE B: TRICKLE CONTINUATION" (~1 new customer/year)
# BUILD_THE_BACKLOG.md, director P0. The headline L2 bar: the draw's realised
# arrival RATE is the signed profile-B trickle -- ~1/yr on average over many
# seeds, per year and window-wide -- neither a growth explosion nor static.
# This is a DIAGNOSTIC check of the mechanism's cadence (R12/Law A), a loose
# statistical band around the director's lambda, never a tuned point.
# ---------------------------------------------------------------------------
def test_profile_b_window_mean_arrivals_approx_one_per_year():
    """Averaged over many seeds, total acquisitions per run divided by the
    number of years in the window must sit close to 1.0 -- the profile-B
    trickle rate (Poisson lambda=1.0)."""
    n_seeds = 3000
    n_years = pd.DEFAULT_END_YEAR - pd.DEFAULT_START_YEAR + 1
    total = sum(len(pd.draw_population(base_seed=s)) for s in range(n_seeds))
    mean_per_year = total / n_seeds / n_years
    # Poisson(1) over 5 years, 3000 seeds: SE of the per-year mean ~= 0.008;
    # a 0.1 band is a generous DIAGNOSTIC sanity flag, not a tuned target.
    assert abs(mean_per_year - pd.DEFAULT_ACQUISITIONS_PER_YEAR_LAMBDA) < 0.1, (
        f"realised trickle rate {mean_per_year:.3f}/yr is not profile-B ~1/yr"
    )


def test_profile_b_each_year_is_a_trickle_not_a_growth_explosion():
    """Every individual year in the window averages ~1 acquisition -- the
    trickle is flat across years (continuation), and NO year runs away into a
    growth explosion. Guards the profile-B shape, not just the aggregate."""
    n_seeds = 2000
    per_year = {y: 0 for y in range(pd.DEFAULT_START_YEAR, pd.DEFAULT_END_YEAR + 1)}
    for s in range(n_seeds):
        for c in pd.draw_population(base_seed=s):
            per_year[int(c.acquisition_date[:4])] += 1
    for year, count in per_year.items():
        mean = count / n_seeds
        assert 0.85 < mean < 1.15, f"{year} mean {mean:.3f}/run is not a ~1/yr trickle"


def test_profile_b_rate_tracks_the_curriculum_lambda_not_hardcoded():
    """The realised rate is DRIVEN BY the director's curriculum lambda, not a
    baked-in constant -- doubling lambda ~doubles arrivals, halving ~halves
    them. Proves the trickle is the curriculum instrument (R13), tunable only
    by a director-authored change to the rate, and that ~1/yr is not a fluke of
    some other fixed cap."""
    n_seeds = 2000
    n_years = pd.DEFAULT_END_YEAR - pd.DEFAULT_START_YEAR + 1

    def rate(lam):
        total = sum(
            len(pd.draw_population(base_seed=s, acquisitions_per_year_lambda=lam))
            for s in range(n_seeds)
        )
        return total / n_seeds / n_years

    assert abs(rate(1.0) - 1.0) < 0.1
    assert abs(rate(2.0) - 2.0) < 0.15
    assert abs(rate(0.5) - 0.5) < 0.1


# ---------------------------------------------------------------------------
# CONSTRAINT 2: RNG substream isolation (C-S2)
# ---------------------------------------------------------------------------
def test_substream_isolation_global_random_untouched():
    """Drawing a population must NOT consume from or perturb the global
    `random` module -- a draw here can never shift another subsystem that uses
    global random."""
    random.seed(12345)
    before = [random.random() for _ in range(20)]

    random.seed(12345)
    _ = pd.draw_population(base_seed=999)  # draws happen here
    after = [random.random() for _ in range(20)]

    assert before == after


def test_substream_isolation_other_named_stream_untouched():
    """A separately-named subsystem substream, seeded from the SAME base seed,
    is unaffected by any number of population draws -- the exact property the
    01:09Z incident violated."""
    base = 55

    def other_subsystem_sequence():
        # An independent subsystem deriving its own named substream.
        key = f"some_other_subsystem::{base}".encode("utf-8")
        import hashlib
        seed_int = int.from_bytes(hashlib.sha256(key).digest()[:8], "big")
        r = random.Random(seed_int)
        return [r.random() for _ in range(30)]

    seq_before = other_subsystem_sequence()
    _ = pd.draw_population(base_seed=base)
    _ = pd.draw_population(base_seed=base)  # draw twice, more churn
    seq_after = other_subsystem_sequence()

    assert seq_before == seq_after


def test_population_substream_advance_never_shifts_sibling():
    """The exact 01:09Z-incident guard, in its sharpest form: ADVANCING the
    population substream by DIFFERENT amounts (more/fewer draws via a bigger
    window and a higher lambda) must leave an independently-named sibling
    subsystem's sequence byte-identical every time. Adding or growing this
    draw can never perturb another subsystem's RNG output."""
    base = 808

    def sibling_sequence():
        import hashlib
        key = f"unrelated_sibling_subsystem::{base}".encode("utf-8")
        seed_int = int.from_bytes(hashlib.sha256(key).digest()[:8], "big")
        r = random.Random(seed_int)
        return [r.random() for _ in range(40)]

    baseline = sibling_sequence()
    # Each of these advances the population substream by a different number of
    # internal draws; the sibling must be unmoved after all of them.
    pd.draw_population(base_seed=base)
    assert sibling_sequence() == baseline
    pd.draw_population(base_seed=base, start_year=2016, end_year=2025)
    assert sibling_sequence() == baseline
    pd.draw_population(base_seed=base, acquisitions_per_year_lambda=5.0)
    assert sibling_sequence() == baseline
    # ...and a full materialisation of a long, dense cohort.
    pd.draw_population(base_seed=base, start_year=2010, end_year=2030,
                       acquisitions_per_year_lambda=8.0)
    assert sibling_sequence() == baseline


def test_substream_seed_derivation_is_named_not_shared():
    """Two different base seeds yield different isolated substream states, and
    the derivation is a pure function of (STREAM_NAME, base_seed)."""
    a = pd._substream(1)
    b = pd._substream(2)
    assert [a.random() for _ in range(5)] != [b.random() for _ in range(5)]


# ---------------------------------------------------------------------------
# CONSTRAINT 3: deterministic replay / idempotency (C-S2)
# ---------------------------------------------------------------------------
def test_deterministic_replay_identical_population_same_seed():
    pop1 = pd.draw_population(base_seed=2024)
    pop2 = pd.draw_population(base_seed=2024)
    assert pop1 == pop2  # frozen dataclasses compare by value


def test_deterministic_replay_survives_intervening_global_rng_use():
    """Replay determinism must not depend on global RNG state -- an unrelated
    global draw between two runs must not change the result."""
    pop1 = pd.draw_population(base_seed=77)
    random.seed()  # reseed global from entropy
    _ = [random.random() for _ in range(1000)]
    pop2 = pd.draw_population(base_seed=77)
    assert pop1 == pop2


def test_different_seeds_generally_differ():
    pops = {tuple(c.customer_id + c.acquisition_date for c in pd.draw_population(base_seed=s))
            for s in range(30)}
    # Not all 30 seeds should collapse to one identical population.
    assert len(pops) > 1


# ---------------------------------------------------------------------------
# Attribute plausibility (anchored distributions honoured)
# ---------------------------------------------------------------------------
def test_eac_within_anchored_tdcv_band_for_its_commodity_and_band():
    for seed in range(100):
        for c in pd.draw_population(base_seed=seed):
            low, high = pd.TDCV_BANDS_KWH[c.commodity][c.consumption_band]
            assert low <= c.eac_kwh <= high


def test_payment_method_share_tracks_dd_anchor():
    """Aggregate DD share across a large synthetic sample should land near the
    commodity-weighted anchor (72% elec / 75% gas), a DIAGNOSTIC not a target
    -- a loose band, not a tuned point."""
    elec_dd = elec_n = gas_dd = gas_n = 0
    for seed in range(1000):
        for c in pd.draw_population(base_seed=seed):
            if c.commodity == "electricity":
                elec_n += 1
                elec_dd += c.payment_method == "direct_debit"
            else:
                gas_n += 1
                gas_dd += c.payment_method == "direct_debit"
    assert elec_n > 100 and gas_n > 100
    assert abs(elec_dd / elec_n - pd.DD_SHARE_ELEC) < 0.06
    assert abs(gas_dd / gas_n - pd.DD_SHARE_GAS) < 0.06


def test_region_is_explicit_placeholder_not_fabricated():
    # DEFAULT (draw_region omitted): region stays the explicit placeholder.
    for c in pd.draw_population(base_seed=3):
        assert c.region == pd._PLACEHOLDER_REGION


# ── ACTIVATION §1: opt-in real region draw (R10 placeholder closure) ─────────
# A high per-year lambda gives a well-populated cohort for these distributional
# checks (a TEST param only — the curriculum's own default lambda is untouched).
_REGION_TEST_LAMBDA = 40.0


def test_draw_region_on_yields_real_curriculum_regions_never_placeholder():
    """With draw_region=True every customer carries a real curriculum region,
    NOT the UNKNOWN_SYNTHETIC placeholder. R15 mutation guard: this control
    fails if the draw_region wiring is dropped (region would revert to the
    placeholder and the `!= _PLACEHOLDER_REGION` assertion would fire)."""
    curriculum = pd._load_cohort_curriculum()
    expected_regions = set(
        curriculum["region_marginal_synthetic_acquisitions"]["value"].keys()
    )
    pop = pd.draw_population(
        base_seed=7, acquisitions_per_year_lambda=_REGION_TEST_LAMBDA, draw_region=True
    )
    assert pop, "expected a non-empty cohort at this lambda"
    assert all(c.region != pd._PLACEHOLDER_REGION for c in pop)
    assert all(c.region in expected_regions for c in pop)


def test_draw_region_observable_matches_cohort_region_same_customer():
    """Coherence: the OBSERVABLE region drawn by iter_acquisition_events equals
    the region assign_cohort() draws for the same customer_id+seed — one
    mechanism, never two independent draws that could disagree."""
    pop = pd.draw_population(
        base_seed=11, acquisitions_per_year_lambda=_REGION_TEST_LAMBDA, draw_region=True
    )
    assert pop
    for c in pop:
        cohort = pd.assign_cohort(c.customer_id, base_seed=11)
        assert cohort.region == c.region


def test_draw_region_deterministic_replay():
    a = pd.draw_population(
        base_seed=5, acquisitions_per_year_lambda=_REGION_TEST_LAMBDA, draw_region=True
    )
    b = pd.draw_population(
        base_seed=5, acquisitions_per_year_lambda=_REGION_TEST_LAMBDA, draw_region=True
    )
    assert [c.region for c in a] == [c.region for c in b]


def test_data_regime_is_synthetic():
    for c in pd.draw_population(base_seed=4):
        assert c.data_regime == "synthetic"
        assert c.to_customer_dict()["data_regime"] == "synthetic"


def test_segment_weights_override_is_honoured():
    pop = pd.draw_population(
        base_seed=9, segment_weights={"resi": 1.0, "SME": 0.0, "I&C": 0.0}
    )
    assert pop  # non-empty for this seed
    assert all(c.segment == "resi" for c in pop)


def test_events_arrive_in_date_order():
    events = pd.draw_population(base_seed=2024)
    dates = [e.acquisition_date for e in events]
    assert dates == sorted(dates)
    # The default rate draws about one event a year, so the order WITHIN a year never arises.
    events = pd.draw_population(base_seed=2024, acquisitions_per_year_lambda=20.0)
    dates = [e.acquisition_date for e in events]
    assert len(dates) > len({d[:4] if isinstance(d, str) else d.year for d in dates})
    assert dates == sorted(dates)


def test_iter_is_lazy_stream_not_prebuilt_list():
    it = pd.iter_acquisition_events(base_seed=1)
    first = next(it, None)
    # Either a SyntheticCustomer or exhausted; must be an iterator, not a list.
    assert not isinstance(pd.iter_acquisition_events(base_seed=1), list)
    if first is not None:
        assert isinstance(first, pd.SyntheticCustomer)


# ═══════════════════════════════════════════════════════════════════════════
# SEGMENTATION_GENERATOR_BUILD_PLAN.md step 1: SIM cohort draw (`assign_cohort`)
# ═══════════════════════════════════════════════════════════════════════════

def _first_nonempty_seed(**kwargs):
    for seed in range(50):
        pop = pd.draw_population(base_seed=seed, **kwargs)
        if pop:
            return seed, pop
    raise AssertionError("no seed in range(50) produced a non-empty population")


def test_cohort_draw_default_off_is_byte_identical():
    """DEFAULT OFF: SyntheticCustomer output must be byte-identical whether or
    not cohorts are requested, for every field OTHER than `cohort` itself."""
    seed, _ = _first_nonempty_seed()
    without = pd.draw_population(base_seed=seed)
    with_cohort = pd.draw_population(base_seed=seed, assign_cohorts=True)
    assert len(without) == len(with_cohort)
    assert all(c.cohort is None for c in without)
    assert all(c.cohort is not None for c in with_cohort)
    # Every OTHER field is untouched by the cohort flag.
    for a, b in zip(without, with_cohort):
        assert a.to_customer_dict() == b.to_customer_dict()


def test_cohort_draw_deterministic_replay():
    a = pd.assign_cohort("C_TEST_1", base_seed=99)
    b = pd.assign_cohort("C_TEST_1", base_seed=99)
    assert a == b


def test_cohort_draw_varies_by_customer_id():
    cohorts = {pd.assign_cohort(f"CID{i}", base_seed=1) for i in range(200)}
    # Real variety across axes -- not every customer landing on the same cell.
    assert len({c.tenure for c in cohorts}) > 1
    assert len({c.accommodation for c in cohorts}) > 1
    assert len({c.green_stance for c in cohorts}) > 1


def test_cohort_draw_all_axis_values_are_schema_levels():
    for i in range(300):
        c = pd.assign_cohort(f"AX{i}", base_seed=5)
        assert c.tenure in pd.TENURE_LEVELS
        assert c.accommodation in pd.ACCOMMODATION_LEVELS
        assert c.cars in pd.CARS_LEVELS
        assert c.nssec in pd.NSSEC_LEVELS
        assert c.heating_fuel in pd.HEATING_FUEL_LEVELS


def test_cohort_curriculum_values_are_read_not_hardcoded(tmp_path):
    """A curriculum edit must change the draw -- proves the values are read
    live from the JSON, never hardcoded in this module (R13)."""
    import json
    curriculum_path = pd._CURRICULUM_PATH
    real = json.loads(curriculum_path.read_text())
    mutated = json.loads(curriculum_path.read_text())
    # Force green_stance to be deterministically "engaged" for every draw.
    mutated["green_stance_marginals"]["value"] = {"engaged": 1.0, "neutral": 0.0, "disengaged": 0.0}
    tmp_curriculum = tmp_path / "mutated_curriculum.json"
    tmp_curriculum.write_text(json.dumps(mutated))

    real_result = pd.assign_cohort("CURR1", base_seed=1, curriculum=real)
    mutated_result = pd.assign_cohort("CURR1", base_seed=1,
                                      curriculum=json.loads(tmp_curriculum.read_text()))
    assert mutated_result.green_stance == "engaged"
    # And the real (unmutated) curriculum does not universally force "engaged".
    variety = {pd.assign_cohort(f"CURR{i}", base_seed=1, curriculum=real).green_stance
              for i in range(50)}
    assert variety != {"engaged"}


def test_cohort_curriculum_default_load_matches_explicit_path_read():
    import json
    c = pd._load_cohort_curriculum()
    c_explicit = json.loads(pd._CURRICULUM_PATH.read_text())
    assert c == c_explicit


# ---------------------------------------------------------------------------
# RNG substream isolation (C-S2): assign_cohort() must never perturb
# iter_acquisition_events()'s own sequential substream, in either direction.
# ---------------------------------------------------------------------------

def test_cohort_substream_isolation_does_not_perturb_acquisition_draw():
    seed, baseline = _first_nonempty_seed()
    # Draw a bunch of cohorts (unrelated customer_ids) BEFORE and AFTER
    # calling iter_acquisition_events -- the acquisition stream must be
    # unaffected either way (independent random.Random instances, C-S2).
    for i in range(50):
        pd.assign_cohort(f"UNRELATED{i}", base_seed=seed)
    after = pd.draw_population(base_seed=seed)
    assert [c.to_customer_dict() for c in baseline] == [c.to_customer_dict() for c in after]


def test_cohort_axes_draw_from_independent_substreams():
    """Changing one axis's own substream salt must not be reachable by
    perturbing another axis -- proven indirectly: two customers who share
    every OTHER trait can still differ on any single axis independently
    (no single shared RNG position ties all axes together)."""
    seen_pairs = set()
    for i in range(300):
        c = pd.assign_cohort(f"INDEP{i}", base_seed=7)
        seen_pairs.add((c.tenure, c.green_stance))
    # If tenure and green_stance were coupled through a shared draw position,
    # we would see far fewer than the cartesian product's worth of variety.
    assert len(seen_pairs) > 4


# ---------------------------------------------------------------------------
# TENURE RECONCILIATION (BUILD_PLAN step 2's own "⚠ reconcile the two tenure
# representations FIRST"): cohort_tenure_for_customer must be a strict
# refinement of tenure_for_customer -- the round trip must ALWAYS hold.
# ---------------------------------------------------------------------------

def test_cohort_tenure_collapses_back_to_tenure_for_customer():
    from simulation.household_segments import tenure_for_customer
    for i in range(500):
        cid = f"RECONCILE{i}"
        cohort_tenure = pd.cohort_tenure_for_customer(cid, base_seed=42)
        assert pd.collapse_cohort_tenure(cohort_tenure) == tenure_for_customer(cid)


def test_cohort_tenure_reconciliation_holds_for_hand_authored_customers():
    from simulation.household_segments import tenure_for_customer
    from simulation.run_phase2b import CUSTOMERS
    for c in CUSTOMERS:
        cid = c["customer_id"]
        cohort_tenure = pd.cohort_tenure_for_customer(cid, base_seed=1)
        assert pd.collapse_cohort_tenure(cohort_tenure) == tenure_for_customer(cid)


def test_owner_occupier_splits_into_both_outright_and_mortgage():
    from simulation.household_segments import TenureType, tenure_for_customer
    seen = set()
    for i in range(1000):
        cid = f"OWNER{i}"
        if tenure_for_customer(cid) == TenureType.OWNER_OCCUPIER:
            seen.add(pd.cohort_tenure_for_customer(cid, base_seed=1))
    assert seen == {"own_outright", "own_mortgage"}


# ---------------------------------------------------------------------------
# heating_fuel pinned to region (not scattered uniformly) -- the off-gas tail
# must be concentrated in the regions the fusion register names.
# ---------------------------------------------------------------------------

def test_heating_fuel_off_gas_tail_concentrated_in_wales_not_london():
    wales_weights = pd.heating_fuel_weights_for_region("Wales")
    london_weights = pd.heating_fuel_weights_for_region("London")
    assert wales_weights["oil"] > london_weights["oil"]
    assert london_weights["heat_network"] > wales_weights["heat_network"]


def test_heating_fuel_weights_sum_to_one_for_every_region():
    curriculum = pd._load_cohort_curriculum()
    for region in curriculum["region_marginal_synthetic_acquisitions"]["value"]:
        weights = pd.heating_fuel_weights_for_region(region)
        assert abs(sum(weights.values()) - 1.0) < 1e-9


def test_scotland_is_not_drawn_on_the_national_heating_shape():
    """DEFECT: admitting a region to the marginal and leaving its fuel mix at the national default.

    `heating_fuel_weights_for_region` fails OPEN -- `_HEATING_FUEL_TILT_BY_REGION.get(region, {})`
    returns the national shape for any region with no row, silently, and the sum-to-one control
    above passes for it either way. So a region can be admitted, drawn, sited and heated on a shape
    nobody chose, and every existing control stays green. That is what this one refuses.

    Keyed to the measured DIRECTION (Scotland's Census 2022 UV407), not to today's multipliers: the
    tilts may be re-measured and this stays green, and it goes red the moment the row is dropped,
    because then every share below is exactly the national one and no strict inequality holds.
    """
    national = pd.heating_fuel_national_weights()
    scotland = pd.heating_fuel_weights_for_region("Scotland")
    # UV407: oil 5.2% and bottled gas 1.35% of Scottish central heating, against E&W TS046's
    # 3.5% / 1.1% -- the off-gas tail the frame calls the cold, windy end.
    assert scotland["oil"] > national["oil"]
    assert scotland["lpg_bottled"] > national["lpg_bottled"]
    # And in the other direction, which a table written to make Scotland uniformly off-gas would
    # fail: communal heat is 0.55% in Scotland against a London-weighted 0.9% in E&W.
    assert scotland["heat_network"] < national["heat_network"]


def test_the_cohort_block_reproduces_the_census_marginals_it_is_derived_from():
    """DEFECT: the cohort's tenure-conditioned traits and region-conditioned fuel drifting from
    the observed Census 2021 tables the commons holds -- as the hand-set national-times-tilt
    shapes did (Wales drawn 61% mains gas against 72%, London 11% heat network against 3.4%).

    Keyed to the property, not to today's numbers: mixing P(trait | tenure) over the Census tenure
    marginal must give back the Census trait marginal, and P(fuel | region) over the Census region
    marginal must give back the TS046 fuel marginal, both read here from the committed commons.
    Any re-introduced tilt, or a Bayes inversion done the wrong way round, breaks the identity.
    """
    d = Path(__file__).resolve().parents[2] / "docs" / "market_research" / "population_coverage"
    marg = json.loads((d / "marginals.json").read_text())

    def banded(axis, band):
        out = {}
        for raw, v in marg[axis]["levels"].items():
            out[band[raw]] = out.get(band[raw], 0.0) + v["share"]
        total = sum(out.values())
        return {k: v / total for k, v in out.items()}

    tenure = banded("tenure", pd._TENURE_BAND)
    for trait, axis, band in (
        ("accommodation", "accommodation_type", pd._ACCOMMODATION_BAND),
        ("cars", "cars_or_vans", pd._CARS_BAND),
        ("nssec", "nssec_hrp", pd._NSSEC_BAND),
    ):
        mixed = {}
        for t, w in tenure.items():
            for k, p in pd.block_weights_for_tenure(trait, t).items():
                mixed[k] = mixed.get(k, 0.0) + w * p
        for k, share in banded(axis, band).items():
            assert abs(mixed[k] - share) < 0.006, (trait, k, mixed[k], share)

    region = {k: v["share"] for k, v in marg["region"]["levels"].items()}
    total = sum(region.values())
    fuel = {}
    for r, w in region.items():
        for k, p in pd.heating_fuel_weights_for_region(r).items():
            fuel[k] = fuel.get(k, 0.0) + w / total * p
    for k, share in pd.heating_fuel_national_weights().items():
        assert abs(fuel[k] - share) < 0.003, (k, fuel[k], share)
    # The control can fail: a region drawn on the national shape is not the observed row.
    assert pd.heating_fuel_weights_for_region("Wales")["oil"] > 2 * fuel["oil"]


def test_the_region_marginal_draws_exactly_the_regions_the_committed_frame_can_site():
    """DEFECT: a curriculum region with no household distribution to site it from, or a frame
    region no household is ever drawn into.

    The first is silent at the draw -- `household_siting` hands back `lat: None` for that slice
    alone and nothing on any surface distinguishes it from the honest placeholder. The second is
    the defect this atom fixed: the frame covered Scotland from d331c255c and the marginal drew no
    Scot, so 9.19% of GB households were in the coverage denominator and in no book.

    Keyed to the property (the two region sets are the same set), so it fires on EITHER side moving
    alone and stays green when both are rebuilt together. Both sides are COMMITTED artefacts -- no
    census cache, so this cannot pass vacuously in a clean extract.
    """
    manifest = json.loads(
        (Path(__file__).resolve().parents[2]
         / "sim" / "household_siting" / "region_household_frame.json").read_text()
    )
    drawn = set(pd._load_cohort_curriculum()["region_marginal_synthetic_acquisitions"]["value"])
    sited = set(manifest["diagnostics"]["regions"])
    assert drawn == sited, f"drawn-not-sited {drawn - sited}; sited-not-drawn {sited - drawn}"
    assert len(drawn) == 11, "GB is nine English regions, Wales and Scotland"
    assert manifest["diagnostics"]["regions_the_curriculum_does_not_draw"] == []


# ---------------------------------------------------------------------------
# BUILD_PLAN step 2: tenure -> low-carbon-adoption eligibility gating STRENGTH
# ---------------------------------------------------------------------------

def test_low_carbon_adoption_multiplier_gates_rented_tenures():
    curriculum = pd._load_cohort_curriculum()
    gating = curriculum["tenure_adoption_gating_strength"]["value"]
    for tenure in gating["gated_tenures"]:
        assert pd.low_carbon_adoption_eligibility_multiplier(tenure) == gating["renter_adoption_propensity_multiplier"]
    for tenure in pd.TENURE_LEVELS:
        if tenure not in gating["gated_tenures"]:
            assert pd.low_carbon_adoption_eligibility_multiplier(tenure) == gating["owner_multiplier"]


def test_low_carbon_adoption_multiplier_reads_curriculum_not_hardcoded():
    mutated = pd._load_cohort_curriculum()
    import copy
    mutated = copy.deepcopy(mutated)
    mutated["tenure_adoption_gating_strength"]["value"]["renter_adoption_propensity_multiplier"] = 0.5
    assert pd.low_carbon_adoption_eligibility_multiplier("private_rent", curriculum=mutated) == 0.5


# ---------------------------------------------------------------------------
# FROM_AGENT_SEGMENTATION_INTEGRATION_FOLLOWON item 2: PER-ASSET x tenure
# (director CONFIRMED 2026-07-22, ASSERTED R13 curriculum). Solar/EV/heat-pump
# gate rented tenures differently; asset=None stays the asset-agnostic scalar.
# ---------------------------------------------------------------------------

def test_per_asset_multiplier_reads_the_curriculum_table():
    c = pd._load_cohort_curriculum()
    per_asset = c["tenure_adoption_gating_strength"]["value"]["per_asset"]
    for asset in pd.ADOPTION_ASSETS:
        for tenure in pd.TENURE_LEVELS:
            assert pd.low_carbon_adoption_eligibility_multiplier(tenure, asset) == \
                per_asset[asset][tenure]
    # owner tenures are ungated (1.0) for every asset; renters differ per asset
    assert pd.low_carbon_adoption_eligibility_multiplier("own_outright", "solar_pv") == 1.0
    assert pd.low_carbon_adoption_eligibility_multiplier("private_rent", "solar_pv") == 0.10
    assert pd.low_carbon_adoption_eligibility_multiplier("private_rent", "ev") == 0.55
    assert pd.low_carbon_adoption_eligibility_multiplier("private_rent", "heat_pump") == 0.14
    assert pd.low_carbon_adoption_eligibility_multiplier("social_rent", "heat_pump") == 0.35


def test_asset_none_is_the_original_asset_agnostic_scalar():
    # The pre-refinement signature (no asset) must be byte-identical to before:
    # rented -> scalar, owner -> owner_multiplier.
    gating = pd._load_cohort_curriculum()["tenure_adoption_gating_strength"]["value"]
    assert pd.low_carbon_adoption_eligibility_multiplier("private_rent") == \
        gating["renter_adoption_propensity_multiplier"]
    assert pd.low_carbon_adoption_eligibility_multiplier("own_mortgage") == gating["owner_multiplier"]


def test_multipliers_by_asset_returns_a_factor_for_every_asset():
    m = pd.low_carbon_adoption_eligibility_multipliers_by_asset("private_rent")
    assert set(m) == set(pd.ADOPTION_ASSETS)
    assert m == {"solar_pv": 0.10, "ev": 0.55, "heat_pump": 0.14}
    owner = pd.low_carbon_adoption_eligibility_multipliers_by_asset("own_outright")
    assert owner == {a: 1.0 for a in pd.ADOPTION_ASSETS}


def test_per_asset_falls_back_to_scalar_when_table_absent():
    # An older curriculum that predates the per_asset refinement must not raise;
    # it degrades to the asset-agnostic scalar (fail-safe).
    import copy
    old = copy.deepcopy(pd._load_cohort_curriculum())
    del old["tenure_adoption_gating_strength"]["value"]["per_asset"]
    assert pd.low_carbon_adoption_eligibility_multiplier("private_rent", "solar_pv", curriculum=old) == \
        old["tenure_adoption_gating_strength"]["value"]["renter_adoption_propensity_multiplier"]
    assert pd.low_carbon_adoption_eligibility_multiplier("own_outright", "solar_pv", curriculum=old) == 1.0


# ---------------------------------------------------------------------------
# The ground-truth elasticity draw must refuse a question it has no answer to
# ---------------------------------------------------------------------------
def test_the_elasticity_draw_refuses_a_supply_point_leg_and_still_answers_for_its_household():
    """THE DEFECT: this draw is a hash of the id, so it answers for ANY string.

    `tools/r1_inference_ceiling` keyed its target column on a run output's `customer_id`, which is
    a SUPPLY POINT -- and a household's gas leg is that id plus `GAS_LEG_ID_SUFFIX`. So `C1g` was
    graded against an elasticity belonging to no household (0.5255) while the world had given `C1`
    a 1.6043, and 87 of 264 rows on `run_output_f53c90b85` were that shape. Nothing downstream
    could tell: a fabricated trait has the right range and the right distribution.

    BOTH LEGS OF THE PARTITION IN ONE CONTROL, deliberately. A guard that refused EVERYTHING would
    pass a test that only asserted the refusal, and this project has entered that trap repeatedly.
    The household must still be answered, and answered with a usable weight.
    """
    from simulation.household import GAS_LEG_ID_SUFFIX

    household = "C1"
    leg = household + GAS_LEG_ID_SUFFIX

    with pytest.raises(ValueError):
        pd.price_elasticity_for_customer(leg, 20260724)

    weight = pd.price_elasticity_for_customer(household, 20260724)
    assert weight > 0.0, "the household itself must still be answered -- a guard that refuses " \
                         "everything passes the refusal leg alone"
    assert pd.price_elasticity_for_customer(household, 20260724) == weight


def test_the_elasticity_refusal_names_the_household_it_should_have_been_asked_for():
    """A refusal that only says no is how a caller 'fixes' it by catching and defaulting.

    Naming the household turns the refusal into the repair instruction, which is the whole reason
    the R1 defect took two days to see: the wrong answer and the right one are the same shape.
    """
    from simulation.household import GAS_LEG_ID_SUFFIX

    with pytest.raises(ValueError) as refusal:
        pd.price_elasticity_for_customer("PROS-2016-0067" + GAS_LEG_ID_SUFFIX, 20260724)
    said = str(refusal.value)
    assert "PROS-2016-0067" in said
    assert "household_of" in said, "the refusal must name the call that repairs it"


def test_normalising_an_id_is_not_enough_the_household_must_also_be_on_the_live_book():
    """THE PROPERTY CHANGED ON 2026-09-06, and the old one is written out rather than deleted.

    This test used to assert that ANY normalised id is answered -- `household_of` is idempotent, so
    a normalised id is always its own household -- and it passed for `PROS-2016-0067` and
    `NOT_A_REAL_ID` alike. That was the fail-open stated as a guarantee: the leg guard is a STRING
    TRANSFORM, so normalising was sufficient, and a ground-truth draw that answers for any string it
    can normalise is exactly how R1 graded 87 of 264 rows against elasticities belonging to no
    household. Being normalised is necessary and was never sufficient.

    THE NEW PROPERTY, and it is a property rather than today's answer: a normalised id is answered
    IF AND ONLY IF this run's live book has registered it. Both directions are asserted from the
    roster itself rather than from a hand-copied list of ids, so the day the book gains or loses a
    household this follows it instead of going red.
    """
    from simulation.household import household_of
    from simulation.live_population import is_on_the_live_book

    # ON the book -- and drawn from the four registration books, not written down here. `C_IC1` and
    # `C3_2` matter: an I&C site and a successor registration are both absent from `live_population()`
    # and both are real households, which is why the roster is the BOOK and not the drawn population.
    for raw in ("C1", "C_IC1", "C1_2", "C3_2"):
        normalised = household_of(raw)
        assert household_of(normalised) == normalised
        assert is_on_the_live_book(normalised), "fixture drifted: this id must be on the book"
        assert pd.price_elasticity_for_customer(normalised, 20260724) > 0.0

    # NOT on the book -- normalised, idempotent, and still refused. This is the leg above's
    # complement: `household_of` cannot tell these from a household, and only the roster can.
    #
    # THE PROSPECT ID IS DATED 1999 ON PURPOSE. A real `PROS-2016-*` id is a poor choice here: a
    # won prospect keeps its prospect-shaped id and IS registered onto the acquired book (a full
    # run makes 110 elasticity asks and most of them are `PROS-*`), so any id inside
    # `live_population.CAMPAIGN_YEARS` can be on the book depending on what else ran in this
    # process. 1999 is outside the campaign window, so no run mints it and the case stays about
    # the roster rather than about test ordering.
    for raw in ("NOT_A_REAL_ID", "PROS-1999-9999"):
        normalised = household_of(raw)
        assert household_of(normalised) == normalised, "must be normalised, or this proves nothing"
        assert not is_on_the_live_book(normalised)
        with pytest.raises(ValueError, match="no supply point"):
            pd.price_elasticity_for_customer(normalised, 20260724)


def test_the_elasticity_roster_guard_and_the_leg_guard_are_each_independently_reachable():
    """TWO SEQUENTIAL GUARDS, and the first one answering is how the second stops being provable.

    R15's shape: mutate the second of two guards and the mutation survives because the first one
    already refused. Here they cannot collapse into each other, and this asserts the reason --
    `C1g` IS on the live book, so the roster test alone would ANSWER it, and `NOT_A_REAL_ID` is its
    own household, so the leg test alone would answer that. Each guard has an input the other lets
    through, and the two refusals are told apart by their text rather than by their type.
    """
    from simulation.household import GAS_LEG_ID_SUFFIX
    from simulation.live_population import is_on_the_live_book

    leg = "C1" + GAS_LEG_ID_SUFFIX
    assert is_on_the_live_book(leg), \
        "the leg is a REGISTERED supply point -- if it were not, the roster guard would subsume " \
        "the leg guard and one of the two would be unreachable"
    with pytest.raises(ValueError, match="supply-point leg"):
        pd.price_elasticity_for_customer(leg, 20260724)

    from simulation.household import household_of
    assert household_of("NOT_A_REAL_ID") == "NOT_A_REAL_ID", \
        "the stranger must pass the leg test, or the roster guard is never reached"
    with pytest.raises(ValueError, match="no supply point"):
        pd.price_elasticity_for_customer("NOT_A_REAL_ID", 20260724)


def test_a_household_this_run_registers_mid_run_is_answered_not_refused():
    """THE TRAP THE OTHER LANE HIT AND DOCUMENTED, asserted as a live property rather than trusted.

    `tools/r1_inference_ceiling.true_traits` records writing a book-membership test and DELETING it:
    a household this run creates is not in the book as drawn, so membership against the initial draw
    refuses a real household and shrinks the very coverage the measurement is short of. The roster
    therefore has to be the LIVE book -- two of its four registers are runtime accumulators.

    This proves the live half directly: an id absent from the book is refused, and the SAME id is
    answered once the run registers it. A guard keyed to the initial draw fails this; a guard keyed
    to the live book passes it. Registration is undone in teardown so the book is left as found.
    """
    from company.interfaces.supply_book import acquired_supply_points
    from saas.customers import _clear_acquired_customers, make_acquired_customer
    from simulation.live_population import is_on_the_live_book

    newcomer = "C1_MIDRUN_PROBE"
    assert not is_on_the_live_book(newcomer)
    with pytest.raises(ValueError, match="no supply point"):
        pd.price_elasticity_for_customer(newcomer, 20260724)

    try:
        from saas.customers import get_customer as _gc
        acquired_supply_points().append(
            make_acquired_customer(newcomer, _gc("C1"), "2021-06-01"))
        assert is_on_the_live_book(newcomer), "the accumulator must be the LIVE object"
        assert pd.price_elasticity_for_customer(newcomer, 20260724) > 0.0
    finally:
        _clear_acquired_customers()

    assert not is_on_the_live_book(newcomer), "teardown must leave the book as it was found"


# ---------------------------------------------------------------------------
# `_poisson` at a large mean (2026-10-06). Knuth's `exp(-lam)` target underflows above ~745, so a
# request for 2,000 or 4,000 founders silently returned ~769. Above the ceiling the draw is now a
# sum of chunked Knuth draws; at or below it the stream must be untouched.
# ---------------------------------------------------------------------------


def _knuth_as_it_was(rng: random.Random, lam: float) -> int:
    """The pre-repair `_poisson`, verbatim -- the reference the small-lambda stream must match."""
    import math

    if lam <= 0:
        return 0
    target = math.exp(-lam)
    k = 0
    p = 1.0
    while True:
        p *= rng.random()
        if p <= target:
            return k
        k += 1


def test_a_large_lambda_draw_averages_lambda_rather_than_saturating():
    """λ=2000 is a book the measurement asked for and got ~769 of. Mean and variance both pin
    Poisson(2000): a draw that merely scaled a smaller one would get the mean and miss the
    variance. Seeded, so the tolerances are against sampling error, not flakiness."""
    rng = random.Random(20261006)
    n = 300
    draws = [pd._poisson(rng, 2000.0) for _ in range(n)]
    mean = sum(draws) / n
    var = sum((d - mean) ** 2 for d in draws) / (n - 1)
    # sd of the mean is sqrt(2000/300) ~ 2.6; of the variance ~ 2000*sqrt(2/299) ~ 164.
    assert abs(mean - 2000.0) < 4 * (2000.0 / n) ** 0.5, mean
    assert abs(var - 2000.0) < 4 * 2000.0 * (2.0 / (n - 1)) ** 0.5, var
    assert min(draws) > 1000, "a saturated draw sits near 769"


def test_the_chunked_branch_is_reachable_and_the_knuth_branch_is_not_it():
    """Both branches must be TAKEN, or the two tests either side of this one prove one branch
    twice. Above the ceiling the chunked draw consumes the stream differently from Knuth; at the
    ceiling it consumes it identically."""
    above = pd._KNUTH_EXACT_LAMBDA_CEILING * 1.5
    assert pd._poisson(random.Random(3), above) != _knuth_as_it_was(random.Random(3), above)
    at = pd._KNUTH_EXACT_LAMBDA_CEILING
    assert pd._poisson(random.Random(3), at) == _knuth_as_it_was(random.Random(3), at)


@pytest.mark.parametrize("lam", [0.0, 0.5, 1.0, 20.0, 99.2, 250.0, 699.0, 700.0])
def test_a_small_lambda_draw_consumes_the_stream_exactly_as_before(lam):
    """Every existing book is drawn below the ceiling (production's largest is 99.2), so the
    repair must leave both the draws AND the generator's state after them byte-identical --
    the state is what every later attribute of the book is drawn from."""
    new_rng, old_rng = random.Random(11), random.Random(11)
    assert [pd._poisson(new_rng, lam) for _ in range(50)] == [
        _knuth_as_it_was(old_rng, lam) for _ in range(50)]
    assert new_rng.getstate() == old_rng.getstate()


def test_a_households_roster_payment_method_is_the_one_the_world_pays_by():
    """Was 60% agreement (two independent 72% draws). Keyed to the property: every household, both
    DD and non-DD present so a constant label cannot pass."""
    from simulation.household_segments import PaymentChannel, payment_channel_for_customer

    pop = pd.draw_population(42, acquisitions_per_year_lambda=500)
    labels = set()
    for c in pop:
        world_dd = payment_channel_for_customer(c.customer_id, c.commodity) is PaymentChannel.DIRECT_DEBIT
        assert (c.payment_method == "direct_debit") == world_dd, c.customer_id
        labels.add(c.payment_method)
    assert labels == {"direct_debit", "other"}


# ---------------------------------------------------------------------------
# W2_19: the independence register. The people ruling (section 4) says no trait pair may be drawn
# independently without a register entry saying so. The register is read against the world's own
# draws: a parent must be a real dependence, and a pair with no edge must be independent given its
# parents. A row that rots in either direction turns this red.
# ---------------------------------------------------------------------------
_INDEPENDENCE_REGISTER = (
    REPO_ROOT / "docs" / "market_research" / "population_coverage" / "trait_independence_register.yaml"
)
# 32 independence pairs at alpha 0.003 overall (Bonferroni). At 40,000 draws an edge as weak as
# the census's own tenure x region (V 0.066) reads G in the hundreds, far past this line.
_INDEPENDENCE_P_FLOOR = 1e-4


def _register() -> dict:
    import yaml

    return yaml.safe_load(_INDEPENDENCE_REGISTER.read_text(encoding="utf-8"))


def _parents(register: dict) -> dict[str, list[str]]:
    linked = pd.sensitivity_level_draw() == "linked"
    return {
        axis: list(row.get("conditioned_on_when_linked", row["conditioned_on"]) if linked
                   else row["conditioned_on"])
        for axis, row in register["axes"].items()
    }


def _g_test_p(rows: list[dict], a: str, b: str, given: list[str]) -> float:
    """p-value of the G-test that a and b are independent within every stratum of `given`."""
    import math
    from collections import Counter, defaultdict

    from scipy.stats import chi2

    strata: dict[tuple, list[dict]] = defaultdict(list)
    for r in rows:
        strata[tuple(r[g] for g in given)].append(r)
    g_stat, dof = 0.0, 0
    for stratum in strata.values():
        n = len(stratum)
        ra, rb = Counter(r[a] for r in stratum), Counter(r[b] for r in stratum)
        for (x, y), o in Counter((r[a], r[b]) for r in stratum).items():
            g_stat += 2.0 * o * math.log(o * n / (ra[x] * rb[y]))
        dof += (len(ra) - 1) * (len(rb) - 1)
    return float(chi2.sf(g_stat, dof)) if dof else 1.0


def _register_violations(rows: list[dict], register: dict) -> list[str]:
    """Every way the register disagrees with `rows`: an edge the draws do not show, or a declared
    independence they break."""
    import itertools

    parents = _parents(register)
    covered = set(register.get("independent_of_every_other_axis", {}))
    declared = {frozenset(e["pair"]) for e in register["independent"]}
    out = []
    for a, b in itertools.combinations(parents, 2):
        if b in parents[a] or a in parents[b]:
            given = sorted({*parents[a], *parents[b]} - {a, b})
            p = _g_test_p(rows, a, b, given)
            if p > 1e-6:
                out.append(f"{a} x {b}: registered as an edge, but the draws show none (p {p:.3g})")
            continue
        if frozenset((a, b)) not in declared and not ({a, b} & covered):
            out.append(f"{a} x {b}: drawn apart with no register entry")
        given = sorted({*parents[a], *parents[b]})
        p = _g_test_p(rows, a, b, given)
        if p < _INDEPENDENCE_P_FLOOR:
            out.append(f"{a} x {b}: registered independent given {given}, but the draws couple them (p {p:.3g})")
    return out


def _cohort_rows(n: int = 40_000) -> list[dict]:
    import dataclasses

    rows = [dataclasses.asdict(pd.assign_cohort(f"SYN-{i:06d}", 42)) for i in range(n)]
    for r in rows:
        r.pop("customer_id")
    return rows


def test_the_independence_register_names_every_cohort_axis_and_both_kinds_of_pair():
    """The partition first: the register must hold edges AND independences, so a register that
    declared everything one way could not pass. Then every Cohort field has a row, and no pair is
    both an edge and declared independent."""
    import dataclasses

    register = _register()
    parents = _parents(register)
    fields = {f.name for f in dataclasses.fields(pd.Cohort)} - {"customer_id"}
    assert set(parents) == fields
    edges = {frozenset((a, p)) for a, ps in parents.items() for p in ps}
    declared = {frozenset(e["pair"]) for e in register["independent"]}
    assert edges and declared
    assert not edges & declared, edges & declared
    for e in register["independent"]:
        assert e["published_joint"].strip() and e["reason"].strip(), e["pair"]


def test_the_independence_register_matches_what_the_world_draws():
    assert _register_violations(_cohort_rows(), _register()) == []


def test_the_independence_register_check_fails_when_the_draws_or_the_register_rot():
    """Two mutations, one each way. Coupling nssec to accommodation (a pair the register says is
    independent given tenure) must be caught; so must a register that drops a real edge."""
    rows = _cohort_rows(20_000)
    coupled = [dict(r, nssec="higher") if r["accommodation"] == "detached" and i % 2 else r
               for i, r in enumerate(rows)]
    assert any("accommodation x nssec" in v for v in _register_violations(coupled, _register()))

    dropped = _register()
    dropped["axes"]["nssec"]["conditioned_on"] = []
    dropped["independent"].append({"pair": ["tenure", "nssec"], "published_joint": "x", "reason": "x"})
    assert any("tenure x nssec" in v for v in _register_violations(rows, dropped))

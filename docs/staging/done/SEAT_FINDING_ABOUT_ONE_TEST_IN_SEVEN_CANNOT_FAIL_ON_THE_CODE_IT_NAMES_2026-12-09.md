**Severity:** LATENT · **Lane:** H_harness · **Epoch:** unassigned · **Atom:** `unminted`

# About one test in seven does not fail when the code it names is broken: a 2% mutation audit

From the director's steer of 8 Dec (free reset; "an audit of the tests"). Read-only, no deletions:
deleting is a separate decision, taken on this list.

## Method

- **What a test is here:** a `def test_*` function in a tracked file under `tests/` or `site/`.
  There are 30,895 of them (the 35,885 collected count includes parametrised cases).
- **Sample:** 619 functions (2%), stratified by top directory, seed 20261208.
- **Mutation:** four sonnet forks, each in its own git worktree, put ONE semantic mutation into the
  code each test claims to guard, ran only that test, then reverted.
- **Verdicts:**
  - **killed:** the test went red.
  - **survived:** it stayed green.
  - **guards nothing:** it asserts only on its own fixture, committed data or a helper in its own file.
  - **error:** it could not be run.
- **Evidence:** `docs/observability/test_audit_2pct_2026-12-09.json`, one row per test, with the
  mutation and the reason.

## Result

| | n | share (Wilson 95%) |
|---|---|---|
| killed | 517 | |
| survived | 63 | 10.4% (8.2 to 13.0) |
| guards nothing | 28 | 4.6% (3.2 to 6.6) |
| error (not assessable) | 9 | |
| **assessed** | **608** | |

- **Whole suite, stratified by directory:** a survived or guards-nothing share of **15.1% ± 2.8%**.
  That is about **4,700 of 30,895 test functions (3,800 to 5,500)**.
- **One mutation each, so this is an upper bound on weakness.** A test that survived one
  mutation may die to another.
- **How the 63 survivors split:**
  - 15 are equivalent mutations. These are redundant guards, often one rule implemented twice, and
    are not defects in the test.
  - 30 are missing assertions, by the forks' reading.
  - 18 are unclear.
- **The best reading of tests that cannot catch what they claim is about 8 to 12%.** That is
  guards-nothing plus the missing-assertion share of the survivors.

By directory (killed / survived / guards nothing):

| Directory | Killed | Survived | Guards nothing | Note |
|---|---|---|---|---|
| tools | 138 | 11 | 9 | |
| company | 124 | 20 | 4 | |
| background | 110 | 11 | 1 | |
| simulation | 68 | 7 | 4 | |
| saas | 29 | 6 | 3 | weakest, mostly string-presence checks on report text |
| sim | 16 | 5 | 4 | |
| architecture | 10 | 0 | 2 | |

## Ranked: the shapes, worst first, with one instance each

1. **A fixture that cannot tell the mutation from the original.** This is the commonest survivor.
   - `test_a_measured_footprint_is_consumption_times_the_intensity_of_ITS_OWN_half_hour`: its
     shape {0.5, 1.5} over equal kWh sums to 2.0, so the timed total equals the flat total.
   - `test_record_and_latest`: one snapshot, so max equals min.
   - `test_a_stream_with_no_recognisable_verdict...`: a 2.6k fixture against a 4,200 bound.
2. **An assertion satisfied by text that is always present.**
   - `test_net_margin_amber` (saas): the legend always prints "AMBER".
   - `test_consecutive_years_count`: "3" is in "2023".
   - `test_generated_units_stamp_boot_sha_before_execstart`: the word sits in a comment.
3. **A fixture that drifted from its code, so the branch is unreachable.**
   - `test_a_censored_run_cannot_page_a_false_cadence_recovery`: `MEASURED_RUN_ARRIVAL_SECONDS` is
     now 5400.
   - `test_gate_never_skips_admin_event`: the fingerprint lacks `source_git_hash`.
   - `test_flex_margin_equals_net_plus_passthrough`: zero records, so the loop asserts nothing.
4. **Only one leg of a guard is tested, and the rarely-taken branch is never asserted reachable**
   (CLAUDE.md's partition rule).
   - `test_a_removal_is_admitted_ONLY_WHEN_retired_SAYS_WHY`.
   - `test_the_bound_actually_in_force...`: a flag hard-coded True stays green.
   - `test_a_save_is_the_worlds_own_stay...`: leavers only.
5. **A tautology:** the expected value is recomputed from the constant under test
   (`test_the_remainder_budget_is_what_the_path_has_left`).
6. **Too-weak bounds:**
   - `r2 > 0.9` (`test_fit_recovers_a_linear_truth`);
   - `roi_ratio > 0`;
   - `len == 3`;
   - `pytest.raises(Exception)`;
   - `([], []) or main() in (0, 1)` (`test_live_gate_clean_today`).
7. **Guards nothing:** the test checks a scanner or helper defined in the test file itself, or pins
   committed data (28 of 608).

## Also found

- **Red before any mutation.** `tests/company/test_cohort_discovery.py`, 2 of 20, fail in a clean
  worktree (`'social_rent' == 'own_outright'`). Not yet checked against origin's CI reading.
- **Tests that depend on the environment.** These need an untracked cache and go red on a fresh
  checkout:
  - `test_load_factor_residual_is_positive_and_stable_across_years` (`sim/cache/elexon_demand_full.json`);
  - `tools/size_term_paired_floor.py:199` ZeroDivisionError;
  - several fabric tests.
- **Reads the wrong copy.** `site/harness/test_the_deployment_reading_is_visible_to_a_browser.py`
  reads the git index copy of the site, not the working tree.
- **Can only xfail.** `test_the_drawn_spread_is_wider_than_the_billed_spread` can never go red.
- **Near-duplicates are few and mostly deliberate pairs.** One real duplicate of code:
  `last_sunday_of_month` is implemented in both `sim/profile_class_1.py` and `sim/profile_class_3.py`.
- **Slowest on every commit's path** (`tests/design/` plus the static ratchet: 173 tests, 42 s):
  - `test_no_record_claims_an_artefact_landed_while_it_is_in_no_commit`, 15.4 s, a third of it;
  - the next is 4.6 s.

  Off the commit path:
  - `test_stuck_escalation_survives_daemon_restart`, about 56 s;
  - one fixture runs a full simulation, past 180 s.

## What this does not settle

- Deletions. A test that guards nothing is a deletion candidate. A survivor is a repair candidate
  (add the missing leg), not a deletion.
- Whether 15% is high. No published base rate for one-mutation survival in a suite like this was
  read. **GAP.**

## Proposed next step (reversible, no deletions)

- Repair the 30 missing-assertion survivors in the sample, one commit per shape.
- Then re-sample at 2% with a new seed to measure whether the shapes above recur at the same rate.
  If they do, a write-time check for shape 2 (string present in a constant label) and shape 4 (no
  reachability leg) is cheaper than repairs one at a time.

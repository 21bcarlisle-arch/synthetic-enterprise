**Severity:** LATENT · **Lane:** H_harness · **Epoch:** unassigned · **Atom:** `unminted`

# 20% test audit, batch b2: 625 tests, all 28 missing assertions repaired; 12 more tests are never run because a later test reuses their name

From the director's 9 Dec reading, item 2: widen the 2% audit tenfold. This is batch b2 of 9.

## Method

- **Method:** the 2% pass's, unchanged
  (`docs/staging/done/SEAT_FINDING_ABOUT_ONE_TEST_IN_SEVEN_CANNOT_FAIL_ON_THE_CODE_IT_NAMES_2026-12-09.md`).
  One semantic mutation per test, of the code it names. Four sonnet forks ran it in isolated
  worktrees, on disjoint slices of 154 to 157 tests each.
- **Sample:** batch b2 of `/var/tmp/se-test-audit-20/batches.json`: 625 test functions, seed
  20261209, excluding the 2% already audited.
- **Pre-registration:** written before any mutation ran, at
  `/var/tmp/se-test-audit-20/b2/PREREGISTRATION.md`, and copied into the evidence JSON.
- **Evidence:** `docs/observability/test_audit_20pct_b2_2026-12-09.json`. It has one row per test,
  with the mutation and the reason. Each repair carries the re-run that went red.
- **Seat regrades:** the seat read every survivor's call path before repairing it. Rows it changed
  carry `seat_regraded`. The forks' own changes are noted on their rows.

## Result

| | n | share of 621 graded (Wilson 95%) | pre-registered band | |
|---|---|---|---|---|
| killed | 556 | 89.5% (86.9 to 91.7) | 80 to 90% | held |
| survived | 39 | 6.3% (4.6 to 8.5) | 6 to 13% | held |
| guards nothing | 26 | 4.2% (2.9 to 6.1) | 2 to 7% | held |
| error | 4 | 0.6% of 625 | at most 4% | held |

- **The survivors split as:**
  - 28 missing assertions. That is 72% of survivors, against a band of "about half": **refuted**.
  - 7 equivalent.
  - 4 unclear.
- **Against b1 and the 2% pass:** weak tests are 10.5% here (survived plus guards nothing), 11.1% in
  b1 and 15.1% in the 2% pass. Two batches now sit below the 2% pass. One plausible reading is that
  the 2% pass was the high draw. I cannot yet say that, because the 2% pass is a single sample of 617.

## A mutation in the wrong place reads as a survivor, and this batch caught four

A mutation replaces the first occurrence of a string. When the same guard is written twice in a
module, the edit can land in a function the test never calls. The test then "survives" without
having been tried.

- In two cases a fork's row said survived and the seat found the edit had landed elsewhere:
  - **574:** the edit hit the `live_blocks` handler, not `exit_criterion`'s. Re-run on the right
    handler, it was killed (`regrade_log.jsonl`).
  - **90:** the edit hit `_check_stale_running_code`, not `stale_daemon_sessions`. Re-run on the
    right function against HEAD's test, it still survived, so it stays a real survivor (and is
    repaired).
- The forks caught four more of their own: 204, 301, 534 and 513.

The 2% method's rule takes "the first killed or survived row". That rule stays. What changes is
that a survivor is now read against its call path before anyone repairs it. For b3 to b9: **check
that the old string occurs exactly once, or that its first occurrence is in the function the test
calls.**

## Repairs: 28 of 28 missing assertions, each proven

Each repaired test now goes red under the same mutation it survived. The mutation was re-run through
the same runner (`/var/tmp/se-test-audit-20/b2/repair_log.jsonl`). The shapes:

- **A fixture that cannot reach the branch** (the largest group):
  - 2020 had no months, so its loop asserted nothing.
  - The life-events seed drew events already in date order. Seeds 13, 50 and 88 do not.
  - A flat demand profile equals itself reversed.
  - A 1-of-2 split reads 50% whichever status is counted (complaints), and the same with 1 of 2
    tenancy changes.
  - The smart-meter test used only C1, which is in the fleet record, so the rollout branch never
    ran.
  - One customer never rounds to a churn, so the headcount floor never bit. It also needs a zero win
    rate, or acquisition refills the segment.
  - The process-run fingerprint lacked the git hash `main()` folds in, so the force flag never
    decided anything.
  - The stalled atom had no unstalled rival, so the anti-livelock kept it either way.
  - The `.gitkeep` test had a fresh clock, so staged work would not have alerted either.
  - The health-check tmp dir had no scripts, so a second guard returned `[]`.
  - A book-silent floor, and an ungraded family, existed nowhere on disk. One is now built in a tmp
    directory; the other is forced by monkeypatch.
- **An assertion met by text that is always there:**
  - `"Total"` (in the table header);
  - `"**"` (on every bold line);
  - `"Retention Strategy"` (on both branches);
  - `or "Total portfolio CLV"` (the label without its figure).
- **Type-only or presence-only:**
  - `CensusUnavailable` raised by a later path;
  - a refusal also refused downstream;
  - key presence on the pricing differential;
  - `isinstance(bool)` on one branch only.
- **No control arm in a mutation proof:**
  - The renewal first-term guard: the real desk was never run.
  - The cost-context regex: the real extractor was never checked.
  - The HEAD-read: always true, through an `or`. A scratch repo whose working copy differs now pins
    it.
- **Chance agreement:** one deterministic roll compared with itself agrees about half the time when
  unseeded. Forty terms now do.
- **A side effect found on the way:** `test_the_writer_never_reds_a_green_gate` ran `record()` on the
  real repository and wrote a mark into its git dir. It now records into its tmp dir.

## Twelve tests are never run, because a later test in the same file reuses the name

Survivor 342 survived a mutation that zeroed the total its assertion names. The cause: the file
defines `test_total_clv_shown` twice. Python keeps the second definition, so pytest never collects
the first. This change renames the second one and tightens it.

An AST census of every tracked test module outside `archive/` finds **12 more**, in 10 files: nine in
`tests/saas/reporting/` and three in `tests/sim*`:

- `test_phase_ax_customer_experience.py::test_header_present`
- `test_phase_ay_strategic_matrix.py::test_gas_accounts_excluded`
- `test_phase_bc_committee_section.py::test_empty_returns_empty`
- `test_phase_bc_committee_section.py::test_total_sessions_shown`
- `test_phase_bh_dynamic_pricing.py::test_header_present`
- `test_phase_bi_tariff_accuracy.py::test_poor_accuracy_flag`
- `test_phase_bp_cohort_revenue.py::test_header_present`
- `test_phase_bs_committee_pattern.py::test_peak_intervention_year`
- `test_phase_bu_gas_exit.py::test_empty_returns_empty`
- `tests/sim/test_generation_demand_history.py::test_aggregate_renewable_empty`
- `tests/simulation/test_phase27d_triad.py::test_triad_year_november`
- `tests/simulation/test_phase27d_triad.py::test_triad_year_january`

This is a class, so it is fixed as one: rename the 12, and add one control that refuses a repeated
test name in one scope (ruff's F811, or a 20-line AST check in `tests/architecture/`). That is
handed on, not done here.

## The 26 that guard nothing: not repaired, the same choice as b1's 22

- **15 prove a helper defined in their own test file** (mutation proofs of a sibling's scanner):
  4, 10, 12, 14, 17, 18, 36, 136, 161, 200, 295, 296, 298, 348, 514.
- **7 pin committed data and never run its generator:** 5, 6, 106, 293, 299, 505, 598.
- **3 test their own copy or a tautology:**
  - 232: the builder and the threshold are both in the test class;
  - 309: a dataclass round-trip;
  - 442: records built by a test helper.
- **1 runs real pytest over a throwaway project:** 122. It tests pytest's marker filtering, not ours.

The repair choices are b1's, and so is my recommendation:

- Delete the self-proofs whose sibling already kills a real mutation in this audit.
- Delete the two tautologies (309, 442).
- Rename the data-at-rest checks so their names say that.
- Move 232's threshold to the production constant.

They are carried with b1's into the guards-nothing continuation.

## Survivors left alone

- **Equivalent (7):**
  - 114, 131, 23 (a smaller mutation than its docstring names), 343, 469 and 586;
  - 263: the churn floor bites only through a learned price correction, which the stub cannot set.
    The fork's "missing assertion" was regraded on reading the call path.
- **Unclear (4):**
  - 116 (a mutation-site error by the fork);
  - 494 and 613;
  - 169: the seat's repair, restricting the comparison to the accounts both sides hold, still
    survived. So the late records move shared accounts too. Reading the fixture is the next step,
    not one more assertion. The repair was reverted.

## Errors (4)

- Three exceed the 180 s per-test timeout, because a fixture runs a whole phase or run loop.
- One skips in a worktree because the Elexon caches are absent there.

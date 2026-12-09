**Severity:** LATENT · **Lane:** H_harness · **Epoch:** unassigned · **Atom:** `unminted`

# 20% test audit, batch b1: 627 tests, 24 of 26 missing assertions repaired; the 22 that guard nothing wait for a choice

From the director's 9 Dec reading, item 2: widen the 2% audit tenfold. This is batch b1 of 9.

## Method

- **Method:** the 2% pass's, unchanged
  (`docs/staging/done/SEAT_FINDING_ABOUT_ONE_TEST_IN_SEVEN_CANNOT_FAIL_ON_THE_CODE_IT_NAMES_2026-12-09.md`).
  One semantic mutation per test, of the code it names, run by four sonnet forks in isolated worktrees.
- **Sample:** batch b1 of `/var/tmp/se-test-audit-20/batches.json`: 627 test functions, seed
  20261209, excluding the 2% already audited.
- **Which row counts:** a test's verdict is its FIRST killed or survived row.
- **A restart:** an earlier set of forks died after 260 rows. Their log rows were reused, not re-run.
- **Pre-registration:** written before any mutation ran, at `/var/tmp/se-test-audit-20/b1/PREREGISTRATION.md`,
  and copied into the evidence JSON.
- **Evidence:** `docs/observability/test_audit_20pct_b1_2026-12-09.json`. It has one row per test,
  with the mutation, the reason, and for each repair the re-run that went red.

## Result

| | n | share of 621 graded (Wilson 95%) | pre-registered band | |
|---|---|---|---|---|
| killed | 552 | 88.9% (86.2 to 91.1) | 80 to 88% | **refuted, just above** |
| survived | 47 | 7.6% (5.7 to 9.9) | 7 to 13% | held |
| guards nothing | 22 | 3.5% (2.4 to 5.3) | 2 to 7% | held |
| error | 6 | 1.0% of 627 | at most 4% | held |

- **The survivors split as:**
  - 26 missing assertions (55%; band "about half", held);
  - 13 equivalent;
  - 8 unclear.
- **Against the 2% pass:** this batch reads a little stronger. Weak tests are 11.1% here (survived
  plus guards nothing) against 15.1% there. One batch cannot say whether that is the sample or a
  difference.

## Repairs: 24 of 26 missing assertions, each proven

Each repaired test now goes red under the same mutation it survived. The mutation was re-run through
the same runner (`/var/tmp/se-test-audit-20/b1/repair_log.jsonl`). The shapes are the 2% pass's:

- **A fixture that cannot reach the branch.**
  - The flex passthrough fixture had a fixed end date of 2022-01-02, so every later start ran an
    EMPTY term and its loop asserted nothing. That made 3 more tests in the file vacuous as well
    (starts 2022-08-15, 2022-08-01 and 2022-07-01). The fixture now refuses an empty term, and all
    15 tests in the file pass on real records.
  - The north-facing solar test: its south-facing twin also drew no install in 30 seeds.
  - The HDD floor test used only January days.
  - The diurnal wrap was checked only at 48.
  - The census reader's only "absent" path existed nowhere at all.
- **An assertion met by text that is always there:**
  - "filed" (in the intro);
  - "5%" (in the year table);
  - "paths" (in other options' help);
  - the R14 basis tokens.
- **The expected value is read from the constant under test:** the credit-cap floor fraction.
- **Too weak:**
  - `>=` where the claim is strictly greater;
  - `after >= before`, which a constant 0 meets;
  - `rc == 0` with the JSON report never read;
  - a bare `pytest.raises` that a LATER check satisfies.
- **The rarely taken leg is never asserted reachable:**
  - Safety Net categories on the record path;
  - an ask that also recommends;
  - a staging room under its floor;
  - a median against one cloned pair.

**Not repaired (2):**

- **303:** every fixture in the file gives negative forgone kWh, so carbon is 0.0 at both rates. It
  needs a fixture with positive forgone kWh.
- **498:** giving the estimated month 300 kWh of use still did not kill the mutation. It needs a
  read of `screen_billing_run` first.

**The seat re-graded three rows:**

- **38, missing → equivalent.** `load_register` refuses a dict first. My added assertion went red
  on the UNMUTATED code, which is how this showed up.
- **128, missing → equivalent.** The corpus is selected by the classifier's own first layer.
- **288:** kept equivalent.

## The 22 that guard nothing: not repaired, because each needs a choice

- **13 prove a helper defined in their own test file.** These are mutation-proofs of a sibling
  test's scanner: 9, 18, 19, 7, 37, 153, 144, 298, 295, 329, 502, 600, 515. The repair is to move
  the helper into a production tool the gate already runs, or to delete the self-proof. CLAUDE.md
  says "a control that only guards your own controls is usually not worth having".
- **7 pin committed data and never run its generator:** 0, 4, 3, 363, 519, 595, 296. The repair is
  to run the generator against a fixture, or to accept the test as a data-at-rest check and say so
  in its name.
- **392 tests its own copy of production logic.** `_ng_update` mirrors `run_phase2b`'s inline
  bill-shock threshold. The repair is to extract the threshold step in `simulation/run_phase2b.py`
  into a function both can call. That is production work on the world side.
- **286 round-trips a plain dataclass field.** Delete it.

Handed on as `test-audit-20pct-b1-guards-nothing`. My recommendation: delete the 13 self-proofs
whose sibling test already kills a real mutation in this audit, and repair the other 9.

## Errors (6)

- Five exceed the per-test timeout (70 to 180 s), each because a fixture runs a full or fast simulation.
- One skips here because the Elexon caches are absent in a worktree.

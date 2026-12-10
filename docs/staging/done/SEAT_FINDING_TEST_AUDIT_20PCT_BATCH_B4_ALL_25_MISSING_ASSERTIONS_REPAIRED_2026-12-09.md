**Severity:** LATENT · **Lane:** H_harness · **Epoch:** unassigned · **Atom:** `unminted`

# 20% test audit, batch b4: 620 tests, all 25 missing assertions repaired

This is batch b4 of 9, from the director's 9 Dec reading, item 2: widen the 2% audit tenfold.

## Method

- **Method:** the 2% pass's, unchanged
  (`docs/staging/done/SEAT_FINDING_ABOUT_ONE_TEST_IN_SEVEN_CANNOT_FAIL_ON_THE_CODE_IT_NAMES_2026-12-09.md`).
  One semantic mutation per test, of the code it names. Four sonnet forks ran it in isolated
  worktrees at `89a8e2d207`, on slices of 155 tests each (idx mod 4).
- **Sample:** batch b4 of `/var/tmp/se-test-audit-20/batches.json`: 620 test functions, seed
  20261209, excluding the 2% already audited.
- **Pre-registration:** written before any mutation ran, at
  `/var/tmp/se-test-audit-20/b4/PREREGISTRATION.md`, and copied into the evidence JSON.
- **Evidence:** `docs/observability/test_audit_20pct_b4_2026-12-09.json`. It has one row per test.
  Each repair carries the re-run that went red (`/var/tmp/se-test-audit-20/b4/repair_log.jsonl`).
  Each guards-nothing row carries its disposition.

## Result

| | n | share of 608 graded (Wilson 95%) | pre-registered band | |
|---|---|---|---|---|
| killed | 549 | 90.3% (87.7 to 92.4) | 80 to 90% | **refuted, just above** |
| survived | 37 | 6.1% (4.4 to 8.3) | 5 to 12% | held |
| guards nothing | 22 | 3.6% (2.4 to 5.4) | 2 to 7% | held |
| error | 12 | 1.9% of 620 | at most 4% | held |

- **The survivors split as:**
  - 25 missing assertions. That is 68% of survivors, against "about half": **refuted again**, as in
    b2 (72%). Two batches now put missing assertions at about two thirds of survivors. "About half"
    came from the 2% pass and should not be carried into b5 to b9.
  - 11 equivalent.
  - 1 unclear.
- **Weak tests** (survived plus guards nothing) are 9.7% here, against 10.5% in b2, 11.1% in b1 and
  15.1% in the 2% pass. Three batches of the 20% audit now sit below the 2% pass. The killed band
  was set from that pass, and it is the band this batch broke. I cannot yet say the 2% pass was a
  high draw. That needs the pooled 20% sample, not one more batch.

## Repairs: 25 of 25 missing assertions, each proven

Each repaired test now goes red under the same mutation it survived. Two shapes cover almost all of
them.

**An assertion met by text that prints for any input (10).** The rows:

- **313:** the BSC `<<` flag was asserted on the legend line, which always prints.
- **325:** the regime-change note: the "lowest hedge fraction" line says the same words.
- **333:** "CRITICAL" and "55%" print in the band legend for any account.
- **306:** for one row, the 6.7x ROI also prints in the portfolio and best-ROI lines.
- **338:** "CfD turned CREDIT" is in the summary line.
- **279:** the CCL rates print in the rate table.
- **307:** `"3" in result` is met by "2023".
- **336:** "| 2016 |" passes with the Year and Date columns swapped.
- **50:** the suppression mutant's id appears in LAW A's violation too.
- **523:** the dropped decision is still counted when it drops under another reason.

Each now reads the row, cell or reason it names.

**A fixture that cannot reach the branch (13).** The rows:

- **245:** both VAT years had net 200.
- **349:** the one seed drew 0.62 against a ~3.5% retirement probability. 200 seeds now, and some
  must fire.
- **386:** seed 99 drew no heat pump for C3, so the uplift was never checked. Seed 83 draws one in
  June 2022, and the test asserts it does.
- **444:** the default draw gives about one event a year, so order within a year never arose.
- **617:** 30 bills reach one must-read, so the spacing between reads never ran. A 60-bill run now
  checks it.
- **276:** every agency paid after one gap, so `max(gaps)` and `min(gaps)` coincide. An early payer
  is added.
- **592:** `use_led` also fails the share ceiling. A bill where use rose 30% while price carried 86%
  of the change now holds the use-change rule on its own.
- **62:** the marker had no `done/` twin, so `in_two_rooms` alone kept the landing quiet.
- **47:** a bare `mkdir .git` is spared as unreadable, so the TTL was never what spared it.
  `git init` now, as its sibling does.
- **563:** `dict()` raises on the fixture's list by itself. `[]` would read as an empty register.
- **450:** the rise window passes with the review round-up or without it. The rise must now be the
  round-up.
- **377:** "back on DD" now requires a collection after the re-mandate, not only an attempt.
- **13:** the live-tree census leg is green when the census is blind. It must first name a planted
  silent claim.

**Two more (2):**

- **63:** asserted that the race constant differs from the success constants, never `main()`'s
  exit code.
- **366:** derived its expected ETS prices from the same tables the function reads. It now reads
  both inputs back against the cited document's tables.

## Seat regrades

- **448** was graded missing assertion by its fork and is regraded equivalent. The mutation forces
  only the opening tariff read to `fixed`. The gas roll, which is what the test claims, still
  produces SVT terms. The per-leg opening-term sibling owns that mutation.
  - The fork also found, with a second mutation the method does not grade, that **disabling the
    roll stays green here**: move-in legs are labelled SVT already. That is a real gap in this
    test. It is noted on the row and not repaired, because a second mutation is outside the
    method.
- **509 and 589 are not tests.** They are `test_bound` source fixtures inside triple-quoted
  constants in `tests/tools/test_whole_tree_subject_census.py`. The sampler counted them, and they
  are graded as errors. **The sampler for b5 to b9 counts string contents as tests**, so expect a
  few more.

## Deviations by the forks

- Slice 2 **deleted** log rows for six mis-targeted first mutations (6, 166, 318, 462, 530, 546)
  rather than appending after them. The brief makes the log append-only. Slices 0 and 1 kept the
  mis-targeted rows and graded the re-run (68, 176, 416, 69, 417), as b2 did. Either way the
  graded mutation is the one that reached the code the test calls. Slice 2's log just no longer
  shows the miss.
- In every slice, tests wrote to tracked files as a side effect: `docs/context-handshake-latest.md`,
  and once `site/data/maturity_map.json` (idx 553). The forks restored them.

## The 22 that guard nothing: dispositions recorded, the same choice as b1 and b2

These follow the disposition the b1 continuation set (`test-audit-20pct-b1-guards-nothing-rest`).
Each row's disposition is in the JSON.

- **guards_a_control (8):** 8, 76, 292, 322, 453, 454, 558, 578. Each proves that a control on the
  test side can fail, or holds a tests-tree property. CLAUDE.md asks for exactly that, so keep them.
- **data_at_rest (12):** 3, 4, 14, 128, 293, 315, 485, 557, 559, 567, 587, 613. Each reads a
  committed artefact and never runs its generator. Run the generator on a fixture, or rename the
  test so its name says what it checks.
- **tautology (1):** 12, `test_mutation_p_...`. It edits a deep copy and asserts the copy differs,
  which tests only dict equality. `test_mutation_k` and `test_mutation_n` in the same file share
  the shape. Delete them, or feed the edited copy to the drift comparator they are named for.
- **xfail_pin (1):** 296, a strict xfail on a known world defect.

These are handed on as `test-audit-20pct-b4-guards-nothing`.

## Survivors left alone

- **Equivalent (11):** 53, 190, 244, 268, 367, 384, 409, 413, 442, 448 and 594.
  - 384 and 442 are the same fact: on today's book, `cell_matched_site` resolves every located
    premise to the site the exact-location step would. That step is unobservable until a premise
    exists where the two disagree.
- **Unclear (1):** 504. The mutation did not reach the field the test reads on this build.

## Errors (12)

- Six exceed the 180 s per-test timeout, because a module fixture runs a whole simulation: 164,
  175, 211, 433, 443 and 449.
- Two skip in a linked worktree: 60 and 460.
- Two are red at baseline in the worktree: 133 and 544.
- Two are not tests: 509 and 589.

## Addendum, 2026-12-10: the dispositions are acted on

Each row now carries `disposition_applied`, and the guards_a_control rows also carry `proves_sibling`.

- **12, the tautology (repaired, not deleted).** The two drift comparators were lifted into
  `_attribution_disagreements` and `_shortfall_disagreements`, and the drift legs call them.
  `test_mutation_n` and `test_mutation_p` now feed their edited copies to those comparators.
  - Proof: emptying the compared keys in either comparator reds n and p. The old
    dict-inequality form stayed green under that mutation.
  - **The disposition was partly wrong about `test_mutation_k`.** It already called
    `_rung1_disagreements`, so it was always the sound shape, and it is unchanged.
- **448, the gas roll (repaired).** The leg now also requires a schedule that opens fixed and
  later reaches SVT.
  - Proof: with the C1b roll disabled, the leg goes red on that assertion alone. `svt in labels`
    stays green under the same mutation, because the move-in legs open on SVT.
- **guards_a_control (8, kept).** Each row names the sibling it proves. Two of those siblings are
  themselves in this batch: 292 proves 293, the live scan graded data at rest. 454 is a property
  of the tests tree and has no scanner sibling, so its row names its partner instead.
- **data_at_rest (12).**
  - **Renamed (2):** 3 and 613, whose names did not say they read a committed artefact. Their
    rows keep the audited name and add `renamed_to`.
  - **Docstring only (2):** 4 and 587 now say "data at rest" in the docstring. They are not
    renamed, because records cite them by name (587 is cited about ten times).
  - **No change (8):** the other eight already name a committed subject: "published", "declared",
    "frozen census", "LIVE page", "every record", "headline they ship". For these the rename half
    of the disposition is already met.
  - **No generator was run on a fixture for any of the twelve.** That half is not done. Whether
    any of them deserves a generator-on-fixture twin is a separate question, and nothing here
    shows it is worth the cost.
- **296, the xfail pin:** no action, by design.

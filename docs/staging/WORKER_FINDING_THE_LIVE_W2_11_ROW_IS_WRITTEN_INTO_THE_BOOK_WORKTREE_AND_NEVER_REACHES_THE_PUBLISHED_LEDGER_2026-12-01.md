**Severity:** LATENT · **Lane:** H_harness · **Epoch:** unassigned · **Atom:** `unminted` · **Row:** `W2_11_payment_behaviour_source` (twin `D5_account_hierarchy_payments`)

# The live W2_11 row is written into the book's worktree and never reaches the published ledger, so neither route RUNG 4b knows can refresh it

**What the published row is.** `coupled_gap_ledger.json`'s `W2_11_payment_behaviour_source` is the
LIVE in-run triad ("measured in-run by run_phase2b"). It is written by
`background/live_payment_triad.py::measure_and_write` at the end of a run, over that run's own
population. The row of record (26 Nov, run 204b68cca) covers 468 accounts: truth 316, universe
10,750, gap 0.0584.

**Route 1, the in-run writer, no longer reaches the main tree.** Since b1c7d76b16 (22 Nov),
`background/sim_runner.py` builds every book in `/var/tmp/se-sim-runner-book` (`book_checkout`), and
`run_simulation` runs `tools.run_annual_report` with `cwd` set to that worktree. The in-run write
lands in the worktree's tracked copy of the ledger. That copy is reset by the next cycle's
`checkout --force` / `clean -fd`, and `process_run_complete` only stages the main tree's ledger
(`DOOR_RENDERED_FROM`). The evidence: the 1 Dec publish (c8a455f9d1, book 372beda92f) staged
`site/data/proof.json`, so the ledger was in its pathspec, but it committed no ledger diff. The book
worktree's ledger reads HEAD's 26 Nov row, too. **I cannot yet say** how the 26 Nov row reached the
main tree after the cut-over. A run in the main tree, or a promote by hand, is the likely route, but
I have not checked it.

**Route 2, the drain's command, measures a different population.** RUNG 4b offers
`python3 -m tools.couple_w2_11_d5 --write-ledger`. That is the OFFLINE scenario: 4,000 drawn
customers × 3 periods. Measured this tick with `build_scenario(4000)` + `score_triad`, it gives
**truth 1,035, universe 12,000, as_of 2024-04-16 at BOTH 204b68cca and 0690162cf6**. The figures
are identical at both commits. So the record's open question
(`SEAT_RESULT_W2_11_RETAKE_ON_0690162CF6_..._2026-12-01.md`: "we cannot yet say why the population
moved") has its answer. **No code change moved it.** The re-take swapped the producer, from a live
book to the offline scenario. This is the same defect as
WORKER_FINDING_THE_REFRESH_COMMAND_CAN_CHANGE_THE_POPULATION_2026-08-10. That finding relied on "a live
in-run writer reclaimed the row within six minutes", and the reclaim is the leg the book worktree
removed. The bisect that record proposed is not needed.

**Consequence.** The row cannot be refreshed. The reconciler correctly grades every offline re-take
`support_changed` and refuses to land it, so RUNG 4b re-rings on every tick and each one spends
about 4 minutes reproducing the refusal (today: 626524e3b2's tick, then this one). The Proof door
shows a 26 Nov figure beside a 1 Dec book. Other in-run ledger writers, if there are any, are
affected in the same way. I have not enumerated them.

**Recommendation (reversible, harness-only).** Leg 1: when `process_run_complete` publishes a book
that `sim_runner` built, it copies the rows the run wrote from the book worktree's ledger whose
`run_git_commit` equals the book commit, before the worktree is reset, then lets the existing
pathspec carry them. Leg 2: `gap_ledger_reconciler.refresh_work` names "the next published run" for
a row whose producer of record is an in-run writer, instead of the offline runner's base
invocation, so the drain stops prescribing a command it already knows it will refuse. Control:
after a publish, the W2_11 row's `run_git_commit` equals the published book's commit.

**Severity:** LATENT · **Lane:** H_harness

# The shared tree's gap_ledger_reconciler.py predates 17e1640b32 and holds unlanded belief-family keys (2026-12-02)

**Observed.** The doorbell drew RUNG 4b for `tools/couple_value_based_pricing.py` (`never_landed`) again,
after 17e1640b32 taught the reconciler to grade it `gated_on_undeclared_pair`. The shared tree's
`background/gap_ledger_reconciler.py` is not HEAD's: it lacks 17e1640b32's gate rule and the earlier
`ledger[...] = {...}` write rule (so W1_14 reads `no_producer` there and not at HEAD), and it carries
`"belief": (..., "n_scored_market_decided", "n_years_in_record")` with an 11-line 2026-08-30 comment
that `git log -S n_scored_market_decided` finds in no commit.

**Measured.** `--write-ledger` re-run: gap 1.020 (company 0.2772 vs no-skill 0.2718), unchanged; "ledger
NOT written" (B10 -> B4 undeclared). HEAD's reconciler bytes over this tree: 6 of 25 diverge, the tool
reads `gated_on_undeclared_pair`, W1_14 no longer `no_producer`. The rung is spent at HEAD.

**Not done, and why.** `refresh_to_head` refuses (`refused_supplies_prose_the_base_lacks`): the belief
keys are someone's unlanded work, and overwriting would destroy it. The door is to take HEAD's bytes,
re-add the belief keys and their comment by hand, run `tests/` for the reconciler, and land with
`surgical_land` -- first establishing that PB3's support keys are still wanted (they are three months
old). Until then, every draw computed in the shared tree keeps handing out this spent rung.

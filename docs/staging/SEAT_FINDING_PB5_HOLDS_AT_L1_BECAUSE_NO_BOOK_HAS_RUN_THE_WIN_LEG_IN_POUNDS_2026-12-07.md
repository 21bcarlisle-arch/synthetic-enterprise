**Severity:** LATENT · **Lane:** W2_customer_generator · **Epoch:** 3 · **Atom:** `PB5_pounds_or_percent_resolved`

# PB5 holds at L1 because no book has run the win leg in pounds, and that run had no work item and no place in the switch order

*Worker, claim `pb5-level-move-read-on-its-two-legs`, 7 Dec 2026.*

## What was read

The map note says L2 needs two legs: the world's win leg, and B8's correction moved off percent. Both are on
origin, and both are controlled. `tests/simulation/test_the_decision_scale_is_pounds_on_both_sides.py` gives
15 passed at `72df4b4903`. In a detached worktree at that commit, four one-line mutations each red it:

| Mutation | Reds |
|---|---|
| Funnel scales on the market average, not the prospect's bill (`acquisition_funnel.py:197`, `bill_scale_for(segment, None)`) | 2 |
| The switched offer drops `annual_bill_gbp` (`live_population.py`, switch branch made a no-op) | 1 |
| B8's exposure stays in percent whatever the policy says (`discovered_price_sensitivity.py:106`, `if True:`) | 2 |
| CURRENT_POLICY books percent (`decision_policy.py:497`, `learn_price_response_in_pounds=False`) | 2 |

## End-to-end: does a default-off world leg count as mechanically real for L2?

No. L2 means "mechanically real: genuine artefacts, happy path" (`MATURITY_MAP.md` §3). The B8 leg meets that.
`learn_price_response_in_pounds=True` is on CURRENT_POLICY, and it was flipped by a graded pair (`3e6b1e414`).
The win leg does not meet it. `WIN_A_PROSPECT_IN_ITS_OWN_POUNDS` is False. Its pre-registration
(`docs/staging/records/SEAT_PREREG_THE_WIN_LEG_IN_THE_PROSPECTS_OWN_POUNDS_2026-12-02.md`) is still headed
NOT RUN. So every book any arm has lived through still wins prospects at the one £1,700 market scale.
The controls show the code can do it in pounds. No world has done it yet.

C29 is what this level unblocks. It makes the company's decisions per account. A per-account acquisition decision
learned against a percent-keyed win response would learn the very scale PB5 refuted. Erring against our own
thesis (F11), the level stays at L1. This is a read, so nothing about the property itself is refuted.

## The gap this finds

That prereg says it goes into the default-off switch order "as one more S-row"
(`SEAT_RECORD_THE_DEFAULT_OFF_SWITCHES_AND_THE_ORDER_THEY_FLIP_IN_2026-11-24.md` §3). It never did. It runs
S0–S6 and has no PB5 row. No work item names the run either. So the one step between PB5 and L2 had no way to
be drawn, and the level-move direction was drawn three times as a read that could only end here.

## The next step, and what done means

Run the prereg's two arms, switch off against switch on, on 4 roll seeds. Grade mechanism (1)–(2) blind to
company results (R13). If they hold on 3 of 4 seeds, flip the default and add the S-row. **Done when:** the switch
is True on origin, or the refutation is on the page. After that, PB5 moves to L2 on this finding's End-to-end clause.
A refutation means the row says why it stays put.

**Severity:** RECORDED · **Lane:** A_strategy_governance · **Epoch:** 4 · **Atom:** `unminted` · **Claim:** `publish-settlement-weights-per-account`

# run_output now publishes each settled household's settlement weight and the book it represents (2026-12-02)

*Delivery seat, isolated worktree. Continues
`SEAT_RESULT_THE_LOSSES_SWITCH_FLIPS_ON_THE_REPRESENTED_BOOK_2026-12-02.md` §5.*

## What landed

- `simulation.live_population.settlement_weights_by_household()` reads the campaign MEMO only.
  It never resolves a campaign. It returns `{household id: commercial wins it stands for}`, or
  `None` with a named reason when this process resolved no campaign for the seed. With the growth
  mandate off it returns the empty map, which is the true answer.
- `tools/run_annual_report.reconcile_and_stamp` stamps two things, on both writers:
  - `settlement_weight_by_household`;
  - `represented_book`, which holds settled and represented net, and settled and represented
    electricity accounts active in the last year.

  Each settled campaign account counts its household's weight. A gas leg (`g`) and a later
  occupant (`_n`) inherit the household's weight. Every other account counts once. Any campaign
  account left unmatched is named.
- The annual report's net line prints both books side by side. When the weights are absent it says
  the represented book "cannot be read" and gives the reason.
- This sits on the harness side. `saas/` only prints a dict key it is handed, and nothing in
  `company/` can see a weight.

## The control at real inputs

`represented_book` was run on the losses pair's own books (`/var/tmp/se-losspricing/{off,on}`),
using the weights those arms re-resolved. It reproduces §3 of the losses record to the penny:

| | off | on |
|---|---|---|
| settled net / represented net | £428,558 / £502,817 | £443,164 / £510,300 |
| electricity accounts at end, settled / represented | 248 / 350.5 | 253 / 326.0 |
| campaign wins represented | 431.0 | 373.0 |
| unmatched campaign accounts | 0 | 0 |

Tests: `tests/tools/test_a_run_output_publishes_the_book_its_settled_sample_represents.py`. Each of
its legs names the mutation that kills it.

## Not done in this landing (handed on)

- P1 at book level, on the first default book with losses on and weights published.
- The deletion of `COMPANY_PRICES_SETTLEMENT_LOSSES` once that grade stands.

Both need a full book, which does not finish within this turn.

## Also fixed: the red retention-holdout leg the item named

`test_the_run_draws_the_coin_before_the_cut_the_guard_and_the_other_coins` was red at HEAD. The
losses flip did not cause it: it was red with the switch forced off. Its cause is a name collision.
The leg matched every call named `decide`. C30's SVT-contact desk (`_svt_contact_uplift.decide`,
0599ce9d9a) sits above the blind coin, but on a different event and with its own coin. The leg now
names the retention desk's own `_retention_holdout.decide`. It can still fail: it asserts the list
is non-empty before it checks the order.

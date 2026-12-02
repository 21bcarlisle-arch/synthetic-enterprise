**Severity:** RECORDED · **Lane:** A_strategy_governance · **Epoch:** 4 · **Atom:** `unminted` · **Claim:** `the-losses-switch-flip-or-not`

# The losses switch flips on: read on the book the company would have had, net rises £7.5k and electricity accounts fall 7%, and the settled sample hid the second because this machine's ceiling fixes its size (2026-12-02)

*Delivery seat, 2026-12-02, isolated worktree. This continues
`SEAT_GRADE_THE_COMPANY_PRICES_ELECTRICITY_LOSSES_PAIR_2026-12-02.md` and re-reads the off-rule of
`SEAT_PREREG_THE_COMPANY_PRICES_ELECTRICITY_LOSSES_2026-12-01.md`. Books:
`/var/tmp/se-losspricing/{off,on}/run_output.json`.*

## 1. P1, made gradable

- **The book.** `term_margin_log` now carries `company_forward_price_gbp_per_mwh` per ended term:
  the forward the strike was built from, or None where the company quoted none. It is not the
  run's fallback to the world forward. Its control is
  `test_a_fixed_electricity_row_carries_the_forward_its_strike_was_built_from`. A book on this
  commit can form P1's ratio against the forward the company actually used.
- **The mechanism, on its own instrument now.** `strike_fixed_unit_rate` was printed at real inputs,
  switch off and switch on:

  | term start | F £/MWh | m | move | F(m−1) | move / F(m−1) |
  |---|---|---|---|---|---|
  | 2016-06 | 40 | 1.0949 | 3.841 | 3.795 | 1.0123 |
  | 2018-10 | 60 | 1.0901 | 5.473 | 5.406 | 1.0123 |
  | 2021-10 | 150 | 1.0948 | 14.398 | 14.223 | 1.0123 |
  | 2022-04 | 250 | 1.1001 | 25.331 | 25.023 | 1.0123 |
  | 2023-01 | 350 | 1.0999 | 36.250 | 34.956 | 1.0370 |
  | 2025-06 | 80 | 1.1212 | 10.053 | 9.694 | 1.0370 |

  `1 + k` here is `1 + Z·σ_stressed·WACC·naked_fraction` (`saas/tariff_pricing.py`). σ is
  regime-dependent, which is why the factor steps up in 2023. So the move is exactly
  `F(m−1)(1+k)`, a ratio of 1.000 at every input.
- **What is still unread** is the book-level ratio: whether the forward that reaches each strike in
  a run is the one the term records. The grade's substitutes bear on that:
  - writer 1's strike moves equal its floor moves (median 1.000);
  - the implied energy-plus-capital share is 43%, against a 41% wholesale share.

  The switch is wired as described. **The first condition of the off-rule does not hold.**

## 2. Why electricity accounts at end rose (248 → 253) while wins fell (443 → 384)

**The settlement ceiling.** The drawn campaign's wins are settled only up to this machine's
customer-year budget (`SETTLEMENT_CUSTOMER_YEAR_BUDGET`, 5,000). That budget is a compute limit,
not a commercial one.

| | off | on |
|---|---|---|
| campaign wins (all wins − replacement-path wins) | 431 (443 − 12) | 373 (384 − 11) |
| prospect households settled | 256 | 254 |
| prospect accounts settled (both fuels) | 441 | 439 |
| prospect ids in both arms | 330 | 330 |
| founders (`SYN-`) churned | 129 | 129 |
| prospects (`PROS-`) churned | 81 | 74 |

- The ceiling binds in both arms. The book settles about 255 households whatever the campaign wins.
  The world's answer to the higher quote, 58 fewer campaign wins (−13%), changes only the sample
  rate: 0.59 off, 0.68 on. It does not change how many accounts the book supplies.
- The +5 at end is fewer exits on a near-identical count. Prospect churn was 81 against 74, on
  cohorts that share 330 of about 440 ids. That difference is under one binomial standard
  deviation (about 8), and is noise.
- **So the off-rule's third condition, "electricity accounts at end fall by more than 10%", could
  not fire on this book.** The ceiling holds the count fixed. This is a control that cannot fail
  (R15), and its "passed" reading carries no information.

## 3. What that does to P3: the net gain is measured on a book the ceiling held fixed

- `total_net_gbp` sums unweighted settled accounts. Each settled prospect account stands for
  `1 / rate` commercial wins: 1.68 in the off arm, 1.47 in the on arm.
- **Uniform estimate, done first and without weights.** Scale each arm's prospect net by its own
  rate and add the rest of the book, which the ceiling does not touch:

  | | off | on | difference |
  |---|---|---|---|
  | prospect net, as settled | £145,065 | £157,103 | +£12,038 |
  | prospect net × wins / settled | about £244k | about £231k | about **−£13k** |
  | the rest of the book | £283,493 | £286,061 | +£2,568 |
  | represented total | about £528k | about £517k | about **−£11k** |

- On a book that took every win, the point estimate is that **net falls**. That is the off-rule's
  second condition. The estimate is rough:
  - the chooser (`chosen_weighted`) weights accounts unevenly, by up to two orders of magnitude,
    so uniform scaling is an approximation;
  - about a quarter of the settled prospect ids differ between the arms.

**Pre-registered before the weighted read (filed in this file before either resolution
finished).** The campaign is resolved in-process per arm (`_resolve_campaign`, `persist=False`,
switch set), which gives each settled account its own settlement weight. Weighted net is then the
sum of `weight × net` over prospect accounts, plus the rest of the book. Prediction: the weighted
on − off difference is negative, between −£25k and +£5k. If it comes out above +£5k, the uniform
estimate was the chooser's artefact, and the flip question reopens on net.

**The weighted read, run after the paragraph above was filed.** Script:
`/var/tmp/se-losspricing/weights/{resolve,read}.py`.
- Each arm's campaign resolved in about 12 s.
- It reproduces the book's campaign wins: 431 off, 373 on.
- 254 households were settled in each arm. Selection was `chosen_weighted`, with sample rate 0.636
  off and 0.707 on.
- The weights sum to the funnel wins.
- Every settled prospect account matched a weight; none was left unmatched.

| | off | on | on − off |
|---|---|---|---|
| prospect net, settled | £145,065 | £157,103 | +£12,038 |
| prospect net, weighted | £219,324 | £224,239 | **+£4,915** |
| rest of book | £283,493 | £286,061 | +£2,568 |
| **represented net** | £502,817 | £510,300 | **+£7,484** |
| electricity accounts at end, raw | 248 | 253 | +2.0% |
| electricity accounts at end, represented | 350.5 | 326.0 | **−7.0%** |

- **My prediction missed**: +£7.5k is above its −£25k to +£5k band. The uniform estimate's −£11k
  was the chooser's artefact. The chooser gave the off arm's dearer-per-account wins less weight
  than `1/rate` assumes.
- The settled-sample +£14.6k overstated the effect about twofold. It was earned partly by holding
  the book's size fixed against a 13% fall in wins.
- Noise bound: about a quarter of the settled prospect ids differ between the arms, so +£4.9k on the
  prospect side is not distinguishable from zero. What the read does establish is that net does not
  fall at the point estimate.

## 4. The decision: the switch flips on

The off-rule, read with every condition on the represented book:

| condition | read | holds? |
|---|---|---|
| P1 outside 0.98–1.02 | mechanism ratio 1.000 at every input (§1); book substitutes consistent | no |
| net falls | represented +£7,484 | no |
| electricity accounts at end fall > 10% | represented −7.0% | no |

None holds, so the pre-registered rule says flip. I flip it.
- **F11 was weighed.** The evidence is no longer ambiguous on any of the rule's three conditions.
- **K2 points the same way.** Off, the company prices its electricity as if settlement grossed up
  nothing. That asserts losses are zero, when the world charges about 10.6%.

Graded against the pre-registration, on the represented book:
- P3: +£7.5k against +£15k to £55k. **Missed.**
- P4: −7.0% against 0 to −8%. **Hit.**

The original grade's P3 and P4 readings, on the settled sample, stand as the sample's figures.

M2, said beside the decision:
- The +£15.5k the 507 matched households paid on the on arm is cost recovery, a transfer to the
  company and not value created.
- On the represented book, the company also wins about 13% fewer households, so the transfer is
  bought partly with customers.
- Pricing at cost is fidelity, not value creation. The value side is still unmeasured, because no
  `value_ledger` exists.

**How it lands.** In two commits:
1. the forward log and this record;
2. the default itself, with the tests whose hand-built arithmetic assumed no losses.

With the switch on, 14 of the 1,492 pricing and interfaces tests go red. Some pin a floor as
`fwd + policy + network`. Others call the floor without naming the fuel, which the module refuses
by design. Each is re-keyed to its property, not to the new number.

**What reverses it.** One line: `COMPANY_PRICES_SETTLEMENT_LOSSES = False` in
`company/pricing/settlement_losses.py`.

**What it changes.** Every book started from a commit after this landing prices losses on
electricity fixed terms and floors. Books pinned to an earlier commit, in their own worktrees, do not
move. The one pair in flight at the flip, `gaslevel-book-pair`, runs both arms in
`/var/tmp/se-gaslevel/wt` at c68e5d6f01, so the flip cannot confound it.

## 5. The rows this moves

- In the grade's P3, "+£14,606" stays as the settled-sample figure. On the represented book the
  effect is about +£7.5k.
- In the grade's P4, "+2.0%" was absorbed by the ceiling. On the represented book the figure is
  −7.0%, and wins fall 13%.
- The grade's "I cannot yet say why the end count rose" is now answered by §2.
- **The class this shows, beyond losses.** Any one-variable pair that moves the company's quote is
  read on a sample the ceiling holds at a fixed size, so its account count cannot answer a "customers
  fall" condition. Such pairs need the weighted read. `run_output` publishes no settlement weights,
  which is why this read had to re-resolve the campaign. It is filed as the next piece.

**Severity:** LATENT · **Lane:** B_commercial · **Epoch:** 3 · **Atom:** `B8_discovered_price_sensitivity_holdout`

# The renewal belief measures a fix against the cap, and applies B8's centred slope through zero: three builds, each with its prediction already filed

*Delivery seat, 6 Dec 2026. The successor of seat continuation `b8-belief-level-k8-page`, which landed
its K8 page as 251095cd7 and was released. The design, its evidence and its GAPs are in
`docs/market_research/what_a_household_compares_a_fix_renewal_against_and_where_the_renewal_belief_learns_its_level_2026-12-06.md`.
This file is the build that page licenses (K8: the page first, then the build).*

## What is wrong

- From 2019, `churn_model.estimate_churn_probability` measures the offer against the cap. The cheapest
  fix sat 17–33% below the cap, so the belief is 0 for every offer more than about 12% below the
  default, and it has no gradient across the competitive range (page §2, table).
- `enriched_churn_estimate` applies B8's centred slope as `result += delta * move`, through zero. That
  shifts the level by `delta × x̄`, which is the cause record's C1 gap of +0.07 to +0.35 (page §3).
- `competitive_pressure`'s observed-over-expected level pools every closed year, so the 2019 regime opens
  on a multiplier learned from 2016–18 (page §3b).

## The builds, in order, one probe each, each behind a default-off switch

1. The reference becomes `default × (1 − published_best_deal_gap_share)`. Graded against **P1**.
2. The slope is applied centred at its window's mean exposure. Graded against **P2**.
3. The level window restarts at the published regime breaks. Graded against **P3**.

The predictions and the R13 direction are in the page's §4. They were filed before any build. Grade each
one beside its prediction, and keep any refutation.

## The end-to-end check

- *Is the world wrong?* Possibly, and the design does not depend on it. Its level is not calibrated to
  the world (page §1, F11).
- *Is it not that simple?* A two-stage belief, P(look) × P(leave | look), would follow the record more
  closely, but it waits on a GAP (page §5).

## P1: built (7 Dec 2026, delivery seat, claim `renewal-belief-p1-cheapest-fix-reference`)

**The switch.** `DecisionPolicy.renewal_belief_against_cheapest_fix`, default False and on no named
policy. The rate chain resolves it beside the arm and hands `save_offer.published_best_deal_gap_share`
(term start's quarter, domestic electricity and gas only) through `renewal_margin_uplift` →
`decide_margin` → `enriched_churn_estimate` → `estimate_churn_probability(best_deal_gap_share=)`, which
scales the reference to `default × (1 − gap)`. B8's exposure still reads the default, so P1 changes the
rate term's reference and nothing else. The churn desk's own belief is not switched: P1 is graded on the
belief the arms price on.

**Printed at real inputs before the tests** (one-year tenure, size 1, P(leave) cap-ref / cheapest-ref;
offers at the cheapest fix, +5%, default − 10%, the default): 2019-Q2 0.00/0.09, 0.00/0.13, 0.01/0.32,
0.09/0.43; 2020-Q2 0.00/0.09, 0.00/0.13, 0.01/0.36, 0.09/0.48; 2022-Q2 identical in every cell (gap 0);
2025-Q2 0.00/0.09, 0.01/0.13, 0.01/0.13, 0.09/0.22. The page's table, quarterly rather than year-mean.

**Controls.** `tests/company/crm/test_the_renewal_belief_reads_a_fix_against_the_cheapest_fix_behind_p1s_switch.py`
asserts a non-zero gradient between the cheapest fix and +5% in every cap-era quarter with a gap over
5%. Mutated to the cap reference it goes red naming 13 quarters (2019-Q1 to 2021-Q3, 2025-Q2, 2025-Q4);
restored, green. `test_policy_field_consumption.py` witnesses the switch end to end through the rate
chain on a domestic 2021 renewal: believed P(stay) at the arm's own offer moves (and red under the same
mutation). Printed beside it, value arm off/on, domestic struck 140: 2020 0.578 at 192.50 / 0.267 at
160.75; 2021 0.538 / 0.407; **2022 0.749 / 0.749 at the same offer**; 2024 0.820 / 0.715.

## P1: the probe pair, protocol (written before either run)

`python3 -m tools.decision_probe --out /var/tmp/p1probe/probe_{off,on}.json`, the `on` run adding
`--renewal-belief-against-cheapest-fix` and nothing else; default world, book and roll seed, pounds keying,
both from the landed sha. The flag sets the field on every probed arm and not on the reference run, so
the book, the path and every flat offer must be identical across the pair; that is checked first, and
if they differ the pair is void.

Read, from the page's s.4 in its own words: (i) the 2019-20 fix-end renewals' believed P(leave) at the
value arm's offers (`1 − believed_p_retain`, electricity, non-riding rows), off against on, with n
(**P1: rises from 0.08–0.11 to 0.15–0.30; wrong if it stays below 0.12**); (ii) the belief's derivative
over the competitive range per year, from `believed_at_level` across the level grid between the
cheapest fix and the default (**non-zero in every year with a gap reading**); (iii) the 2022 shift in
believed P(leave), mean |on − off| (**wrong if more than 0.02**). The R13 note stands: the headline
advantage in 2019–21 should fall, not rise. No book run is launched.

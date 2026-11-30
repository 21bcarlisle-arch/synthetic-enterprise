# Weekly balance review for the week from Mon 30 Nov 2026 (opened: two sections placed by his rulings)

*Delivery seat, Mon 30 Nov 2026. The director's two rulings of 29 Nov (19:02 and 19:08) each put
one entry "in the 30 Nov weekly review", and no 30 Nov review existed to hold them. This file opens
the review with those two entries. **The rest of the review is still owed:** triage counts, the
shares, and the order by share. Until that part lands, `weekly_split` in
`docs/direction/priority_order.yaml` stays as it is, and nothing here changes a share.*

## 1. Knowledge: why the demand-vector N never converges

The answer is on one page: `docs/market_research/why_the_demand_vector_n_never_converges_2026-11-30.md`.
**The most likely cause is the yardstick.** The N counts candidates offered to an NNLS weight fit
that can weight at most 2,281 cases per stratum (about 9,100 in total). The 480k Ns are 15,030 to
25,028. On top of that, the design is drawn from the same reference it is scored against, and that
in-sample help fades in the smallest stratum (5.35%) long after it has faded in the total. The
saved curves show it: the decay slope moves from −0.90 at 20k to −0.47 at 480k, toward a random
sample's −0.5. The page names four one-variable corrections, and the first costs no machine time:
publish the carrying count and the effective sample size as the N. W2_29 stays parked. No run was
made.

## 2. Harness, ranked high: a capacity limit was treated as a fact rather than a question

*His words, 29 Nov 19:02: "I don't like the fact we can't scale higher. The question is why not
... We should be more curious and less accepting of failure."*

- **What happened.** The book's memory crossed the 6,008 MB allowance, and the 20 Oct stop rule
  reverted it to 400 supply points. The row raised on 27 Nov proposed fitting back under the line
  (attribute the 300-500 MB, then R6 or R8). Nobody asked what is resident per customer-year, or
  why. The limit was treated as a wall to fit under, not a measurement to explain.
- **Why it ranks high.** It sits on the thesis's critical path. The 15 Nov sizing needs about
  3,000 households to separate a £3 per household-year effect, and the book holds about 400 supply
  points. A sample-size ceiling nobody has explained caps every value test.
- **The same shape, in this week's other answer.** "N never settles" had been a reason to park
  the work since 14 Oct. Read as a question, it turned out to be an instrument limit (§1).
- **What is owed, and where.** Work item
  `seat-finding-why-the-book-cannot-scale-past-400-supply-points-is-unmeasured` is due 7 Dec. It
  owes a heap profile at origin naming the three largest holders per customer-year, the scaling
  law and ceiling, a K8 page on how comparable systems scale, and a flat-memory design with its
  cost and a 3,000 or 10,000 household target. Its instrument has landed: `c395e98f16`, the ceiling
  probe's `--heap`.
- **The habit, for the next session.** When a run hits a limit, the first step is to measure what
  the limit is made of. Only then decide whether to fit under it. A stop rule that fires is the
  start of a question.

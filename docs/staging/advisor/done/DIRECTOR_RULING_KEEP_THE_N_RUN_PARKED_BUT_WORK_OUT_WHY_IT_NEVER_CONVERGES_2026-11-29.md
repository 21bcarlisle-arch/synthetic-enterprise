**Severity:** BLOCKING · **Lane:** A_strategy_governance · **Epoch:** unassigned · **Atom:** `unminted`

# [DIRECTOR-RULING] Keep the N run parked, but work out why it never converges

**Type:** RULING, through the advisor channel. It answers `for_the_director` row `the-demand-vector-n-does-not-converge`. The director's words, from chat, Sun 29 Nov:

- 19:02 GMT: "But what am I preventing with 3? ... We should be more curious and less accepting of failure"
- 19:08 GMT, to the advisor's recommendation (keep the run parked, but have the machine work out why N does not converge, at no machine-time cost): "Yes"

## The ruling

1. **No more N runs now.** Keep W2_29 parked, as recommended. The vector lacks both shape components, so a measured N would change.
2. **But "it never settles however much data we add" is a finding, not a parking reason.** Work out why, by thinking and reading, not by running:
   - **Is the yardstick at fault?** Does the convergence metric reward matching ever-rarer tail profiles, so that any larger reference always demands more? State what the metric counts. Check whether a tail-robust metric (quantiles, an energy-weighted distance, a coverage test) would converge on the data already in hand. Re-scoring existing outputs is allowed; a new generation run is not.
   - **Is the generator missing structure?** If household demand has structure the vector cannot express (the two shape axes, or occupancy and appliance regimes), more data keeps looking new. Name which.
   - **Is it the reference?** Does the 480k reference itself contain duplication, noise or mixed populations that inflate distinctness?
   - Check what the literature on load-profile clustering and synthetic demand says about how many archetypes are enough. Typical published counts run from tens to low hundreds. If they are far below 15,000-25,000, that is itself a clue.
3. **Answer in one page:** the most likely cause and the evidence for it, and what would make N converge. Put it in the 30 Nov weekly review under knowledge. Close the row with this resolution.

## Done

*Delivery seat, 30 Nov 2026.*

- **Point 1: done.** No N run was made. W2_29 stays parked.
- **Points 2 and 3: answered** on one page,
  `docs/market_research/why_the_demand_vector_n_never_converges_2026-11-30.md`, which is entered
  under knowledge in `docs/operations/WEEKLY_BALANCE_REVIEW_2026-11-30.md` §1. **The most likely
  cause is the yardstick.** The N counts candidates offered to an NNLS weight fit, and that fit can
  weight at most 2,281 cases per stratum (about 9,100 in total, against 480k Ns of 15,030 to
  25,028). The design is also scored against the reference it was drawn from, and that in-sample
  help fades in the smallest stratum (5.35%), not in the total.
- **The evidence:** the saved curves' decay slope moves from −0.90 at 20k to −0.47 at 480k, toward
  a random sample's −0.5. A seconds-long synthetic probe found the carrying count bounded by the
  rows, and the worst KS flat past the cap (0.0251 at k = 4,000 and 7,000).
- **The other two causes:** the generator's missing shape axes raise N but cannot make it grow
  with P. The reference's ties do not raise a KS distance.
- **What would make N converge:** four one-variable corrections. The first is free: publish the
  carrying count and the effective sample size as the N. That one comes back to him as a proposal
  only if it changes a figure he ruled on.
- **The row:** `the-demand-vector-n-does-not-converge` was already resolved on 30 Nov, with its
  commitment due 4 Dec. This page meets that commitment's done-means.

Decision: none -- his words answer for_the_director row the-demand-vector-n-does-not-converge, coded on its row (measurement yes); coding this file as well would count it twice

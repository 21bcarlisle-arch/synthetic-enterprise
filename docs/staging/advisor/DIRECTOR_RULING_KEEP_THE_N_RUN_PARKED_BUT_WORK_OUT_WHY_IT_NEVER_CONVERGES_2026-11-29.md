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

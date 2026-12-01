**Severity:** LATENT · **Lane:** W2_customer_generator · **Epoch:** unassigned · **Atom:** `unminted` · **Claim:** `anchor-the-446-bare-world-constants-in-impact-order`
**Knowledge:** world-constant anchors -- `docs/design/world_constant_impact_ranking.md`

# The cohort's heating fuel and the premise's heat system are two independent draws of one fact

**What is established.** `simulation/population_draw.assign_cohort` draws `heating_fuel` from
P(fuel | region), which is now the observed Census 2021 TS046 conditional (residual of
`seat-finding-the-cohorts-four-census-traits-contradict-...`, landed with this file). The premise's
heat system, the one demand and the bill read, is drawn separately in
`simulation/premise_population.py`. Nothing ties the two together. A household can be a Welsh
oil-heated cohort cell living in a gas-heated premise.

**Who reads the cohort's copy.** Only coverage tooling reads it: `simulation/population_coverage.py`,
`tools/couple_cohort.py` and the epistemic verifier's axis list. No bill, demand or published figure
reads it, which is why this is LATENT.

**The remedy.** Pick one. (a) Derive the cohort's `heating_fuel` from the premise's heat system
once the premise is drawn, so the cohort reports the home's fuel. (b) Delete the cohort trait and
have coverage read the premise. (a) keeps the coverage design's fuel axis. Check first whether
`premise_population`'s fuel mix by region matches TS046 at the same banding. If it does not, that
gap matters more than this one, because the premise's fuel reaches the bill.

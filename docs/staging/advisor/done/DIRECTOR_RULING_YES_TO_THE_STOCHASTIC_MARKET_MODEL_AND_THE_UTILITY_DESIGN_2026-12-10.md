**Severity:** BLOCKING · **Lane:** A_strategy_governance · **Epoch:** unassigned · **Atom:** `unminted`

# [DIRECTOR-RULING] Yes to the stochastic market and weather model, and yes to the utility design

**Type:** RULING, through the advisor channel. The director's words, from chat, Thu 10 Dec 17:45 GMT:

> "Yes to both."

The advisor's question, sent to him at 17:30 GMT, put the two designs and recommendations from these rows as "Yes to both?":

1. **`your-10-dec-steer-asked-for-a`: YES** to `docs/design/STOCHASTIC_MARKET_AND_WEATHER_MODEL_DESIGN_PROPOSAL_2026-12-10.md`, with the row's recommendation:
   - the DESNZ central projection is the level gas's long factor reverts to;
   - the reversion speed runs as a labelled sweep (none, 5-year and 2-year half-lives);
   - graded on the landed prereg of 15 stylised facts, including the fail for a world that is too predictable.

   The crisis regime stays OFF (his 10 Dec 12:11 ruling; its entry value, when switched on, is 1 in 20 years). Read Carmona–Coulon and Börger et al. in full before the build (C GAP 6). The four seam weaknesses found in §E are fixed as part of the build, before any generated year reaches the company.
2. **`your-10-dec-ruling-utility-not-money`: YES** to the five-step build as written:
   - per-household utils;
   - renewal shopping reads the weights;
   - then haggling, DD-change response, payment method and advice, one at a time;
   - a biased asking channel;
   - supplier-side discovery.

   The three GAP values are swept. Reporting leads with new floor breaches, the vector and the share better off by segment. There is never a total in utils, and any £ figure is a per-household derived view that is never summed.

Close both rows with this file. Both builds run in parallel forks with disjoint scopes. Keep the post-loop memory work (P28) going beside them. The week's allowance runs to Sun 03:00.

## Done

*Delivery seat, 10 Dec ~17:55 GMT.* Both rows are closed as the director answered them. Each close carries its commitment in `docs/direction/DIRECTION.yaml`:

- **`your-10-dec-steer-asked-for-a`**: answered `yes` (curriculum), by the director. Commitment `stochastic-market-model-build`, due 13 Dec. Step one is to read Carmona–Coulon and Börger et al. in full and settle C GAP 6 on the research page, fix the four §E seam weaknesses, then grade the first generated years against the landed 15-fact prereg, with crisis OFF and the reversion sweep labelled (none, 5y, 2y).
- **`your-10-dec-ruling-utility-not-money`**: answered `yes` (measurement), by the director. Commitment `household-utility-build`, due 13 Dec. Step 1 of 5 is per-household utils in the draw and scorer, still default off, graded on its own. Steps 2–5 follow one at a time, each separately graded.

Scopes for the two parallel forks. The market build is `sim/` market and weather generation and the forward curve (design steps 1-4). The utility build is the household draw and scorer, `simulation/household_need_weights.py` and the behaviours that read it (design steps 1-4). These are disjoint. They share one file, `company/interfaces/sim_interface.py`: the market design's step 5 closes four seam weaknesses there, and the utility design's step 5 (supplier discovery) adds observables there. Each lands its seam change on its own, through the interface-steward, and neither fork holds the seam while the other has it in hand. P28 (post-loop memory) continues beside them.

Decision: curriculum yes

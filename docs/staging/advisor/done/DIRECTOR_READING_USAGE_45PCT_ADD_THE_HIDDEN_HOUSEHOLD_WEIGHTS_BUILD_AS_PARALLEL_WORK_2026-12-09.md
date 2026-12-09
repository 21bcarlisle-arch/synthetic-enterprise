**Severity:** BLOCKING · **Lane:** W2_customer_generator · **Epoch:** unassigned · **Atom:** `unminted`

# [DIRECTOR-READING] Usage at 45% on Wed 08:23: still far below pace, so add the hidden household weights build as parallel opus work

**Type:** READING and STEER, through the advisor channel. The director's words, from chat, Wed 9 Dec 08:23 GMT:

> "45%"

The work itself is decided by the advisor under his 00:30 delegation ("I meant if it asks for a decision, you give it. Most of the time I go with your recommendation anyway").

## The reading

- 42% at 06:56, then 45% at 08:23, is about **2 points an hour** [derived]. The 9 audit batches started around 07:15, so the true current rate may be higher.
- To reach about 95% by 17:00 needs about **5.8 points an hour** from now. The search-heavy sonnet forks alone will not get there.

## What to add: the hidden household weights (M3, the director's 13 Nov ruling)

The standards check (`e6328989`) found **no per-household need-weight field in `simulation/`**. The utility he ruled on 13 Nov does not exist yet:
- each household weighs cost, cash flow, certainty, control, time and carbon by its own hidden weights;
- the supplier must discover those weights from what a real supplier could observe;
- comfort and health stay a floor.

That leaves the 4 Dec steer's per-segment value verdicts with nothing to read. It is the most valuable large piece of work that can start today.

**Run it as two or three opus forks in isolated worktrees, disjoint from the scaling and audit paths:**
1. **K8 first:** a page on the evidence for how GB households weigh price against hassle, certainty and control, and carbon:
   - Ofgem consumer surveys;
   - the CMA 2016 engagement work;
   - DESNZ public attitudes tracker;
   - Citizens Advice;
   - BSA/ESS attitude items.

   Name what is published, what is a GAP, and the distributions the world will draw from.
2. **The world side:** each household draws its weights once, from that page's distributions. They are correlated with the attributes the generator already holds (income, precarity, engagement, age band), as stated beliefs with ranges where the evidence is thin. They are **ground truth: they never cross the seam** (W7, epistemic wall).
3. **The scorer:** utility change per household, published **beside** the M3 vector, never instead of it. The floor breach is checked first. Each need stays in its own unit and is never converted to pounds at a rate the company or the scorer chooses.
4. **Default OFF**, with a control showing the weights are drawn and reach the scorer, and that nothing in `company/` or `saas/` can read them.

## Pace

- The target stays about 95% by 17:00, stopping at 97%.
- If the 12:00 reading is below about 60%, the advisor will recommend that the director trigger the reset later (his deadline is 22:00). Keep spending at full width either way.

## Done

Actioned 2026-12-09 by the autonomous worker. All four steps are in this commit or on origin:
1. **K8 page:** landed earlier as `7a3b865404`
   (`docs/market_research/how_gb_households_weigh_price_against_hassle_certainty_control_and_carbon_2026-12-09.md`).
   Its §4.5 addendum (three gaps in the page that the build exposed) lands in this commit.
2. **World side, 3. scorer, 4. default OFF and the wall:** `simulation/household_need_weights.py` and
   `tests/simulation/test_household_need_weights.py`.
   - These were built by an opus fork in worktree `agent-a59d37243cdabc49e`. Its process (pid 2468679)
     died after it staged the files at about 09:00 and before it committed them. They were salvaged into
     the main tree unchanged, except that each of 21 constants that had no anchor now cites its section
     of the K8 page or is labelled EVIDENCE RANGE (`test_a_world_constant_cites_its_anchor...`).
   - Each household draws its weights once, from a Gaussian copula over income, precarity, pensioner
     status and payment method.
   - The scorer checks the floor first. It then gives a compensating variation in household-valued £,
     always published beside the vector.
   - `NEED_WEIGHTS_SCORED_IN_RUNS = False`, so no run's output changes.
   - An AST and name scan of `company/` and `saas/` holds the wall. A planted-import mutation test shows
     the scan can fail.
   - All 12 tests pass, and the epistemic verifier passes.


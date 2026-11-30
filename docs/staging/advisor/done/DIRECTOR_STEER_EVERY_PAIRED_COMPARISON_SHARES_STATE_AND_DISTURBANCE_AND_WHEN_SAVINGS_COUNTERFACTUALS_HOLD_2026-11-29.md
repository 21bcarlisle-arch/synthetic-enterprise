**Severity:** LATENT · **Lane:** H_harness · **Epoch:** unassigned · **Atom:** `unminted`

# [DIRECTOR-STEER] Every paired comparison shares state and disturbance; and when savings counterfactuals hold (2026-11-29)

**Type:** STEER, through the advisor channel. The director's words, from chat on Sun 29 Nov:

- 18:56 GMT, sharing an explainx.ai summary of two November JEPA papers, with no comment.
- 19:00 GMT: "Read the papers and studies"
- 19:09 GMT, on the advisor's recommendation below: "Stage it. I've answer the questions in another chat"
- 20:05 GMT, sharing https://www.alphaxiv.org/abs/2611.24778; 20:06 GMT, on the advisor's recommendation to add item 2.4 below: "Yes"

The four open `for_the_director` rows (arrears concentration, DD4b complaints, demand-vector N, the memory stop rule) are answered by his rulings staged at 19:02 and 19:09, not by this note.

## What the advisor found (check it)

**Read from the papers' own pages, not the blog.** The arXiv full-text pages were rate-limited; these come from the project page and the Hugging Face abstract page.

- **"Two Actions from One State: Fork Futures Teach JEPA World Models to Compare"** (arXiv 2611.28350; authors anonymous on the project page, so the blog's "Meta AI" attribution is unconfirmed).
  - Logs show one action per state, so an action's effect is unidentifiable along any direction the behaviour policy never varied. Two actions from the same restored state, differenced, cancel the shared state term. This is local, roughly linear, and only along the sampled directions.
  - Body results: adding 60% more behaviour data raised cross-zone success 35% → 38%; adding 1,024 fork pairs (about 0.5% more interaction) raised it to 48%. The abstract's "1.2M steps" comparison is not reported in the body.
  - PushT's gain is within seed noise.
  - **Imprecise restoration leaves planning roughly intact (within seven points) while worst-zone action-effect error rises from 0.22 to 6.66.** A mismatch between branches hides in good-looking totals.
- **"Counterfactual World Models: JEPAs That Reason About 'What If'"** (Balestriero, LeCun, Varaku; arXiv 2611.24778; 18 Nov).
  - Under the same hidden disturbance, the counterfactual ≈ the observed outcome + (prediction under the alternative action − prediction under the factual action), when action and disturbance act as separate additive forces.
  - Factual-only models cannot answer counterfactuals alone (a minimax lower bound for unpaired data).
  - Counterfactual R² 38–46% → 86–96% on four simulators.
  - **Stated failures:** discontinuities, coordinate folds, and disturbances that scale the command.
- **Our instance.** The rankq −2.45 fault (`company/policy/decision_policy.py`; `docs/staging/records/SEAT_PREREG_RANKQ_BELOW_SPLIT_INTO_RANKING_AND_VOLUME_FROM_ITS_OWN_RECORDS_2026-11-24.md`) was an offer answered on a die the noise floor did not re-draw. Offers looked about twelve times as effective as the world says. That is a broken fork: the two branches did not share the disturbance correctly. It was fixed as an instance.

## The outcome wanted

### 1. Paired comparisons: same state, same disturbance, as a class

1. **Inventory every place the harness or grader compares paired runs:** offer against no offer, arm against arm, policy against baseline, holdout against treated. Include the decision policy's paired draws.
2. **State the requirement once:** both branches start from the same restored world state and consume the same random disturbances, with common random numbers per household and per draw site. Only the action differs.
3. **One control over the whole partition** (CLAUDE.md: assert the rare branch can be taken). A test that deliberately mismatches one draw site between branches must be caught at every inventoried site. A site the mismatch test cannot reach is a finding.
4. **Report per-household effect error, not only totals,** for any paired grade, since Fork-JEPA shows totals can stay plausible while effects are far off.

### 2. When the company's "what you would have paid" counterfactuals hold

A real supplier cannot re-run the world; it can only add a model's predicted difference to the observed outcome. Write a short note on the relevant knowledge page (K8; it governs any savings claim the company makes to a customer). Cover:
- **Valid (additive):** re-pricing the same metered usage on another tariff, same weather, same behaviour.
- **Unreliable, per the paper's failure list:**
  - a response that scales with the disturbance, such as time-of-use shifting that depends on cold or heat;
  - limits and folds, such as a battery at full or empty charge, or a DD reaching a cap;
  - discontinuities, such as a heat pump or EV arriving mid-period.
- **What the company does in the unreliable cases:** report a range, or say it cannot tell (fail closed), rather than a point saving.

Say whether any existing company savings figure crosses into the unreliable cases.

**2.4 Measure it, don't judge it (added 20:06).** The paper's body (via alphaxiv) gives a failure diagnostic: the interaction ratio ρ, defined as the squared error of reusing the observed outcome divided by that of the predictor without the outcome. Above 1, the correction is worse than not using it. In their gain-fault screen ρ was 0.497 and 2.006, against predicted 0.5 and 2. They also state that "Factual logs alone cannot certify that the interaction is small."

So the company can never check its own savings counterfactuals; the harness can, because its paired runs give the true counterfactual. For each type of savings claim the company makes, the harness computes ρ against the world's exact fork (same state, same disturbance, the other action). A claim type with ρ above 1, or with a bound that crosses 1, is graded as overclaiming. **Truth stays an instrument (W7):** the grade is the harness's, published as a diagnostic. The company is never told the true counterfactual or ρ, and it must not tune to it (outputs are diagnostics, never targets). This turns the "does any existing figure cross into the unreliable cases" question above from a judgement into a measurement.

## Reading-log entries to append

| Date | Source | Shared by | What we took | Verdict |
|---|---|---|---|---|
| 2026-11-29 | "Two Actions from One State: Fork Futures Teach JEPA World Models to Compare" (arXiv 2611.28350) | Director | Paired branches from one restored state identify action effects; a branch mismatch hides in good totals. Our rankq fault was a broken fork, so check it as a class. | ADOPT (item 1) |
| 2026-11-29 | Balestriero, LeCun & Varaku, "Counterfactual World Models" (arXiv 2611.24778) | Director | Counterfactual ≈ observed + predicted difference, valid when additive; fails at discontinuities, folds and disturbance-scaled actions. That bounds the company's savings claims. | ADOPT (item 2) |
| 2026-11-29 | explainx.ai summary of both | Director | Useful pointer; it attributes Fork-JEPA to Meta, which the paper's page does not, and overstates the 1.2M-step claim. | POINTER ONLY |
| 2026-11-27 | Mollick et al., "Primer" (Wharton Generative AI Labs) | Director | Its intake agent elicits an expert's unwritten knowledge one question at a time, after checking the published record. Offered to the director as an optional single practitioner session; not staged. | NOTED |
| 2026-11-26 | Stephen Mc Gowan, "You can't install an AI-SDLC, but you can grow one" | Director | Confirms how Poesys grew. His gap (pruning) is our strength; his engineered disagreement is an idea for the next contested design. | CONFIRMS DIRECTION |

## Risk

Touches: the harness's paired evaluations and grader (read, then fix); one knowledge-page note on the company's savings claims.
Blast radius: paired grades may move when a mismatch is found. That is truth arriving; re-grade and state it.
Probable failure mode: **a mismatch test that only reaches the sites already fixed.** Mitigated by the inventory, and by treating any unreachable site as a finding.

Proportionality: harness correctness plus one knowledge note. Implement directly.

— Director steer, 29 Nov 2026, his words above; the reading and drafting are the advisor's.

## Done

- **Reading log.** The five rows were appended to `docs/institutional/reading_log.md`. Each one
  resolves to a build concept.
- **Items 1, 2 and 2.4 are filed as one work item,**
  `seat-finding-paired-comparisons-are-not-checked-as-a-class-for-shared-state-and-disturbance`
  (LATENT, H_harness). It covers the inventory of paired sites, the requirement stated once, one
  mismatch control over the whole partition (an unreachable site is a finding), per-household
  effect error, the K8 note on when the company's savings counterfactuals hold, and the harness's ρ
  per claim type as a diagnostic only (W7).
- **Not yet done:** the inventory, the control, the note and ρ. **The advisor's paper findings were
  not re-checked against the arXiv full text in this tick.** The work item's first step reads them.

Decision: harness yes

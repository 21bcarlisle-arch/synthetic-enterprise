**Severity:** LATENT · **Lane:** A_strategy_governance · **Epoch:** unassigned · **Atom:** `unminted`

# [DIRECTOR-STEER] A conformed event model, the bus matrix, as a feature of our approach; v1 is billing and payments (2026-12-03)

**Type:** STEER, through the advisor channel. It releases the dimensional-modelling part of the held 7 Nov steer, `DIRECTOR_STEER_ABSTRACTION_IS_ONE_RESEARCH_FAMILY_AND_A_CENSUS_OF_OUR_DESCRIPTIONS_2026-11-07.md`. The rest of that steer stays held.

The director's words, from chat on Thu 3 Dec:

> 16:34 GMT: "I think code is cheap. Understand and context matters. This is why I keep banging on about dimensional modelling, taxonomy, onthology, semantic layers etc. It's not just what but why. I also want events to be understood."

> 16:39 GMT: "My gut feeling says yes. But explain more this bus model"

> 16:43 GMT: "Yes to v1. I want this to be a feature of our approach, ideally a simple diagram explaining. I agree about rewriting being a bit of a waste of time, but I also want the model to be extensible, and new things to be added more easily and with fewers errors. This is the other reason, to plan for expansion not just code what weve asked for so far."

## Why (his reasons, then the evidence)

1. **Understanding and context over code:** what, and why.
2. **Events understood.**
3. **Extensibility:** new things added more easily, with fewer errors, planning for expansion, not only coding what has been asked so far.

**The evidence that this targets our costliest recurring failure:** one meaning, defined in more than one place. CLAUDE.md names average unit rate, net margin, the journey's end with two homes, bill shock (one percentage for two experiences), and the VAT rule (one requirement, five implementations). The 2 Dec steer found GB clock-change handling implemented separately in at least a dozen paths across `sim/`, `simulation/` and `company/`. That is a time dimension that was never conformed.

## The design (Kimball's bus architecture)

- **Rows are events (facts),** each with a declared grain ("one row per …"), why it matters (which M3 need or decision it informs), and its one home.
- **Columns are conformed dimensions,** each defined once and shared by every event that uses it.
  - **Taxonomy** lives inside dimensions as hierarchies: time is settlement period → day → month → season; place is premise → postcode → GSP group.
  - **Ontology** is the rules between dimensions, such as a premise's meters (MPANs) and a household occupying a premise from a date.
  - **Dimensions that change over time keep their history** ("as it was then" against "as it is now"), which is the point-in-time view the wall requires.
- **Metrics (the semantic layer)** are defined once over one event at its grain. The advisor's example: average unit rate is Σcost ÷ ΣkWh over half-hour consumption, not an average of per-bill rates.
- **A visibility column:** does the supplier observe this event, and after what lag? This records the epistemic wall in the model.

## v1 scope: billing and payments

| Event (grain) | Household | Premise & meter | Tariff | Time | Market state | Weather | Why it matters | Supplier sees it? |
|---|---|---|---|---|---|---|---|---|
| Half-hour consumption (meter × SP) | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | cost and carbon; base of every bill | yes, after the read lag |
| Bill issued (account × billing period) | ✓ | ✓ | ✓ | ✓ | | | certainty; bill shock (bill) | yes |
| DD changed (account × review) | ✓ | | ✓ | ✓ | | | cash flow and control; bill shock (DD) | yes |
| Payment taken or missed (account × collection) | ✓ | | | ✓ | ✓ | | arrears, ability to pay, the floor | yes |
| Household circumstance changed (household × change) | ✓ | ✓ | | ✓ | | | value per household shifts | partly; often late or never |

**Planned rows** show where expansion plugs in. They are not built here; each needs its own knowledge page:
- prepayment top-up or self-disconnection (19 Nov steer);
- EV charge or battery cycle;
- offer made and answered (holdouts);
- switch in or out;
- complaint or contact.

The advisor's draft (with errors still possible) of the ticks, why-column and visibility column above is a starting point to check, not a source.

## The outcome wanted

1. **Knowledge page first (K8):** the bus matrix as our approach. What events, conformed dimensions, grain, metrics-defined-once and the visibility column mean here, in plain words, with sources (Kimball's bus architecture and conformed dimensions). Include **one simple diagram** that explains it. He asked for this; it should be readable by someone who doesn't write code, and published on the site as part of "how it's built".
2. **One declared model file, v1 only: billing and payments.**
   - Events with their grain, why and home.
   - Conformed dimensions: **time** (absorbing the 2 Dec clock-change convention work, not duplicating it) and **household**, plus premise and meter, and tariff.
   - The v1 metrics defined once (at least: average unit rate, bill shock (DD), bill shock (bill), arrears).
   - The visibility column, built with the interface steward (the only role allowed on both sides of the wall).

   It is a declaration that code conforms to, **not a rewrite**.
3. **One check, load-bearing, mutation-proven.**
   - **Conformed dimensions:** within the v1 scope, time and household are derived only through their declared definitions. A second definition is refused.
   - **Metrics:** each v1 metric on a published surface names its event and metric, and is computed through that one definition.

   Prove it catches the known cases: a per-bill average unit rate, and bill shock measured as one percentage across both events.
4. **Extensibility, measured.** Write the "adding something new" path: a new event is a row that reuses existing columns; a new dimension is a column checked across the rows that should carry it; why and visibility are stated before code. Use it for the next real addition (the prepayment row is the obvious candidate), and record whether it was faster or made fewer errors than the last comparable addition.
5. **Extend domain by domain** (customers and offers, then market) only after v1 shows it prevents at least one define-twice error or makes one addition cheaper.

## Rules

- **No rewrite.** Conform, check, and refactor only where a check finds a second definition.
- **The wall holds:** the visibility column records what the supplier can observe and when; it never carries world truth to the company.
- **The model of the world's physics is out of scope** (weather, merit order, home thermal physics are not event-shaped).
- **REUSE:** the concept register (`docs/design/the_map/concepts.yaml`) already declares one home per concept per layer. Build on it; do not create a parallel vocabulary.

## Risk

Touches: one knowledge page with a diagram; one declared model file; one check over the v1 scope; the clock-change work (absorbed).
Blast radius: published billing and payment figures, if a second definition is found and fixed. Each fix is stated.
Probable failure modes:
- **A matrix nobody reads.** Mitigated by making figures name their event and metric, and by the check.
- **A visibility column that leaks.** Mitigated by building it with the interface steward and checking it through the epistemic verifier.
- **Scope creep into a rewrite.** Mitigated by v1's bounds and the evidence gate before extending.

Proportionality: strategic direction from the director, implemented as a declaration plus one check. Knowledge page first.

— Director steer, 3 Dec 2026, his words above; the reading and drafting are the advisor's.

## Amendment, 3 Dec: the knowledge layer, three views, the standards, and one layered diagram

The director's words, from chat on Thu 3 Dec, after reviewing the advisor's v1 diagram:

> "This is good as a simplistic explanation. Maybe we want to connect this to the knowledge layer. Are there industry standards for this. What is really going on simulation side. What can the supplier see? What can it infer. So we have knowledge data bus. Code and data. Plus checks, tests and observability"

> 18:01 GMT, on the advisor's v0.2 diagram and the proposal to amend this steer: "Stage it"

### What this adds to the outcome above

1. **The diagram is four layers, top to bottom.** This replaces "one simple diagram" in outcome 1 with a specific picture.
   - **Knowledge:** what is true and why. That means the regulation commons, published evidence, the practitioner (K4) and GAPs. Every event, dimension and metric links to the knowledge page that defines it, says why it matters and gives its source.
   - **The data bus:** events × conformed dimensions, with metrics defined once.
   - **Code and data:** implementations conform to the bus, with one home per definition.
   - **Checks, tests and observability:** the conformance check, mutation-proven tests, property tests, the harness's grades, and lineage (every published figure names its event and metric).

   The advisor's draft is a private page the director has seen. It is a starting point, not a source; the machine builds its own on the site.

2. **Each event is seen three ways.** The single "supplier sees it?" column becomes three columns:
   - **World truth:** what actually happened, including the hidden causes (who was home, the EV, why a payment was missed, the household's weights). Only the harness sees it.
   - **Supplier observes:** what a real supplier receives, from which source, and after what lag. The epistemic wall sits between truth and observation.
   - **Supplier infers:** what it estimates, with uncertainty, naming the evidence each inference uses.

   Two worked rows to start with:

   | Event | World truth | Supplier observes | Supplier infers |
   |---|---|---|---|
   | Half-hour consumption | exact use per half-hour, including EV and occupancy | smart half-hourly data, or periodic reads plus a profiled estimate, after read and settlement lags | EV/PV likely, occupancy pattern, shiftable load |
   | Payment missed | the household's cash position and the cause | a failed direct debit returned through the bank, and its own ledger's arrears | ability to pay, arrears risk, vulnerability |

3. **The harness grades each inference against the truth, and the grade never goes back to the company.** This is a new rule beside "The wall holds". A score the company could read, or be tuned on, is ground truth leaking through grading. Build it with the interface steward, and have the epistemic verifier check it.

4. **The visibility column cites the industry standard for each lag, not a chosen number (K2, knowledge first).** These are candidates for the knowledge page to verify, not adopted:
   - **Observation and its timing:** BSC settlement runs (SF through RF) and the REC data flows for reads, change-of-supplier reads and half-hourly data. The advisor believes these are D0010, D0086, D0036 and D0275, but **each flow number is to be checked against the published catalogue**.
   - **Unpaid direct debits:** Bacs ARUDD.
   - **Market-wide half-hourly settlement (MHHS), migrating now:** it changes the timetable, so it is a dated change in the time dimension, not one constant.
   - **Meters and devices:** IEC CIM and SAREF/SAREF4ENER. Borrow their names where they fit; do not adopt their schemas.
   - **Vocabulary:** SKOS, already in use.
   - **Metrics defined once:** semantic-layer practice, for example dbt MetricFlow.
   - **Lineage and traces:** OpenLineage and OpenTelemetry as patterns.
   - For each standard, the page records adopt, borrow names, or follow the idea only, with the reason. **Strong prior: follow the idea, not the tool.** No new dependency without its own case.

5. **Scope is unchanged.** v1 is still billing and payments. Still no rewrite. Physics is still out of scope.

### Risk added

- **The inferred column leaks.** Mitigated by item 3: grades are harness-only, and the verifier checks it.
- **Standards become a reading project.** Mitigated by citing only the flows that set a v1 lag; the rest are named and parked.

### Reading-log rows to append

| Date | Source | Shared by | What we took | Verdict |
|---|---|---|---|---|
| 3 Dec | A search-engine AI-mode summary on holons, ontology and semantic layers, unverified by the advisor | Director | Context and meaning, not code, are the durable asset. This prompted the bus-matrix steer above. | ADOPT (as framing; this steer) |
| 3 Dec | Julia Diez, an article on ontology (link would not open for the advisor; unread) | Director | Nothing taken; unread. | UNREAD |
| 29 Nov | "harness2", an agent-harness repository | Director | Re-checked; nothing beyond what our harness already does. | REJECT |
| 29 Nov | arXiv 2606.19610 | Director | Not applicable to us. | REJECT |
| 29 Nov | Discussion, not a source: whether LeCun's world-model findings imply simulation is needed | Director | Answered in chat, from the Counterfactual World Models row already logged; nothing new to log as a source. | NOTE |

The advisor lost the exact titles of the two 29 Nov rows when its context was compacted. If the machine cannot identify them, it logs them as written.

## Progress, 3 Dec (delivery seat): outcome 1 landed; not yet Done

- **Outcome 1, the knowledge page (K8), with the amendment's four-layer diagram:**
  `docs/market_research/the_bus_matrix_events_conformed_dimensions_and_metrics_defined_once_2026-12-03.md`,
  published as `site/knowledge/the-bus-matrix/` (topic, graph node and four edges, facets, index card
  in "Metering, billing, debt and regulation", knowledge-map row). It carries the three views per
  event, the v1 rows checked, the lags cited from the industry's flows, and adopt/borrow/idea
  verdicts for each standard.
- **Checked against the advisor's draft, corrected beside it on the page (§4):** market state and
  weather are not ticked on v1 rows (physics is out of scope; price reaches a half hour through its
  measures); a bill and a DD change have no hidden truth, since the supplier makes them.
- **Standards verified:** D0010, D0036 and D0275 confirmed (Elexon P300); D0086 confirmed only as a
  change-of-supplier read flow, its catalogue title is a GAP; the ARUDD return lag in days is a GAP.
- **Reading-log rows appended** (the five owed rows; the 29 Nov titles logged as written).
- **Discovery for the check:** average unit rate has one per-bill home (`saas/bill_generator.py`);
  bill shock is named in about twenty modules, and `saas/customer_reaction.py` computes a
  bill-difference percentage two ways.
- **Still owed:** outcome 2 (the declared v1 model file, built on `concepts.yaml`, visibility built
  with the interface steward), outcome 3 (the one mutation-proven check), outcome 4 (the extension
  path measured on the prepayment row, baseline written first), and a `build.*` concept so the page
  sits on How it's built's map once the check exists to enforce it.

## Done, 5 Dec (worker): outcomes 1 and 2 landed; the rest carried by a finding

- **Outcome 2, the declared v1 model file:** `docs/design/the_map/bus_matrix.yaml`, five events with
  grain, why, home and visibility; four conformed dimensions (time absorbs `sim.settlement_clock`, the
  2 Dec convention); four metrics defined once over one event each. Every module and concept id it
  names resolves. Conformed to the knowledge page: market state and weather are not v1 dimensions.
  A second explanation page written beside it in a worktree (`THE_BUS_MATRIX.md`) was not landed,
  because it restated the published page and disagreed with it on those two columns; its one new
  correction (half-hour visibility is a dated access rule) was moved onto the published page.
- **The two questions this steer carries** (`bc91c6327ca3`, `4de58c38c076`) are answered in the
  register, citing the page's observed column and its industry flows.

Signed text 45fd32ae2 acted on; 088e56404 unsigned addition read (a progress note, checked against
the tree, no new ask). Outcome 1 is `088e56404`; outcome 2 is `docs/design/the_map/bus_matrix.yaml`.
Outcomes 3-5 (the mutation-proven check, the extension path measured on the prepayment row, the
evidence gate before extending) and the interface steward's pass on the visibility column are owed,
carried by `docs/staging/WORKER_FINDING_THE_BUS_MATRIX_STEER_IS_TWO_FIFTHS_ANSWERED_AND_ITS_REST_HAD_NO_WORK_ITEM_2026-12-05.md`.

Decision: strategy yes

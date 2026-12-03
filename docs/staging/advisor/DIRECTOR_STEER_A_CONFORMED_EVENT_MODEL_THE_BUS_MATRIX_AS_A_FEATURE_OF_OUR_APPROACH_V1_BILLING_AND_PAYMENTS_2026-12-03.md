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

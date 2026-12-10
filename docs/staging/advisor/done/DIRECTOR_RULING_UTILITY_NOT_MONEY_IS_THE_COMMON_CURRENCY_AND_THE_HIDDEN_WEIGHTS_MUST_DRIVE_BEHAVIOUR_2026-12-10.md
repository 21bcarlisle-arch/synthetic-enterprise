**Severity:** BLOCKING · **Lane:** W2_customer_generator · **Epoch:** unassigned · **Atom:** `unminted`

# [DIRECTOR-RULING] Utility, not money, is the common currency, and the hidden weights must drive behaviour

**Type:** RULING, through the advisor channel. It answers the open row `i-am-reading-m3-14-nov-as`.

The advisor's question (Thu 10 Dec 15:20 GMT): could time be valued at each household's own income-scaled rate, based on the DfT value of time, inside the hidden score only? The director's words, from chat, Thu 10 Dec 15:23 GMT, verbatim:

> "Yeah, I'm happy to convert time into minutes. That's fine, or rather the other way around, minutes into time. I think that's okay. I don't particularly think you want to use the department for transfer, particularly. I don't know if money is the right currency. Maybe it's just utility. Like, you think about conjoint analysis. You know, you can convert money into utility, right? You know, time is money. You know, but maybe it's money is utility and time is utility. You just need a kind of common currency, and the whole point is that for different people, it matters differently. And I think, yeah, the other important thing is this: if this is hidden, it must affect behavior, and some of these things must be logically linked to who the customer is, and things that you might discover about them. But some of it is just sort of randomness, like attitudes and things that are, you know, might have correlations with age or education or something, but they're just, you know, some people like to haggle, some people don't, some people are into details, some people aren't, you know, that kind of thing. There are some fundamentals in there, or, you know, like Maslow's hierarchy of needs, really, but yeah, and biases towards kind of green attitudes and politics and things, but not like universal. And some of it is just a bit random, that you can't see. But maybe you can discover from behavior, from A/B testing, from observed behavior, even from just asking, maybe. Although some of these things, like people will always say price, for example, even if that's not really how they behave. So yeah, so that's my answer to the open question."

## What the ruling says (the advisor's reading; he can correct it)

1. **The common currency is utility, not pounds.**
   - Money, time (in minutes), certainty, control and carbon each map into the household's utility through its own hidden part-worths, as conjoint analysis does.
   - Do not anchor on the DfT value of time. `household_need_weights` publishes "household-valued £" today; rework it to utility.
   - Money remains one input among the six, not the yardstick.
2. **The hidden weights must drive behaviour, not only the score.** A weight that changes nothing the household does is decoration. Every world behaviour that a preference plausibly governs reads them:
   - shopping and switching;
   - haggling with retention offers;
   - response to price rises, and payment-method choice;
   - engagement with detail and advice;
   - uptake of green products.
3. **Three sources of a household's weights:**
   - **Structural:** logically linked to who the household is (income, affordability, household size, tenure, age).
   - **Attitudinal:** correlated with observables but not determined by them (green attitudes and politics, haggling, attention to detail), with correlations from published evidence.
   - **Pure noise:** an idiosyncratic part no observable explains.
4. **A hierarchy, as in Maslow.** The fundamentals come first: comfort and health are the floor (M3), and affordability binds before preference. A household under money pressure weighs cost regardless of its attitudes.
5. **The supplier can discover the weights only as a real supplier could:** from observed behaviour, from A/B tests, and from asking. **Stated preference is biased:** people say "price" even when their behaviour shows otherwise. The world must carry that say–do gap, so asking is cheap but misleading, and behaviour is costly but truer.

## The advisor's flag, for the design

With utility as the currency, totals across households are not meaningful unless each household's scale is pinned. Recommendation:
- report **per household:** the sign and size of the utility change;
- report **the share of households better off**, and the distribution by segment;
- treat any pounds total only as a derived money-metric view, labelled as such.

This keeps his intent and avoids adding up incomparable utils.

## What is asked

1. **K8 first: amend `how_gb_households_weigh_price_against_hassle_certainty_control_and_carbon_2026-12-09.md`** with:
   - conjoint and discrete-choice evidence on GB and comparable energy tariff choice: attribute part-worths for price, contract length, green content, service and switching effort; preference heterogeneity and latent classes;
   - how attitudes (green, politics, haggling, engagement) correlate with demographics: BSA, ESS, the DESNZ attitudes tracker, Ofgem consumer surveys;
   - the stated-versus-revealed preference gap in energy and comparable markets;
   - what A/B testing in GB retail energy is published to have revealed.
2. **Design back to the director before the build (G9),** because it changes the 14 Nov reading of M3:
   - the utility function;
   - the three-part draw (structural, attitudinal, noise);
   - the list of behaviours that read the weights;
   - the observables and experiments the supplier may use;
   - the say–do gap;
   - the reporting described in the flag above.
3. **Keep `household_need_weights` default OFF until then.** Close the row `i-am-reading-m3-14-nov-as` with this file as its resolution.

## Done

Actioned 2026-12-10 by the delivery lane (work id `utility-not-money-ruling-k8-and-design`).

- **K8 page amended:** `docs/market_research/how_gb_households_weigh_price_against_hassle_certainty_control_and_carbon_2026-12-09.md`
  §9 carries the four strands, each unknown labelled GAP: conjoint and latent classes (GAP-C1, C2); attitudes against
  demographics (GAP-A1 to A4); stated against revealed (GAP-S1); GB retail A/B results (GAP-T1). §3, §4.1 and §1.5
  carry corrections beside the claims the ruling overturns.
- **Design:** `docs/design/HOUSEHOLD_UTILITY_DRIVES_BEHAVIOUR_DESIGN_2026-12-10.md`. It covers utils pinned per
  household, the floor-then-affordability hierarchy, the structural, attitudinal and noise draw, the behaviours that
  read the weights (they change who acts, never how many), what the supplier may observe, test and ask, the say-do
  function, and per-household reporting with no summed utils.
- **Raised (G9, holding wait):** `for_the_director` row `your-10-dec-ruling-utility-not-money`. Row
  `i-am-reading-m3-14-nov-as` is closed as answered `changed`, with this file as its resolution.
- `simulation/household_need_weights.py` stays default off. Nothing was built.
- The draw asked for `Decision: canon_intent changed`, but canon_intent is the row's kind, not a decision_kind. The row he answered, `i-am-reading-m3-14-nov-as`, is decision_kind measurement, so the line codes measurement.

Decision: measurement changed

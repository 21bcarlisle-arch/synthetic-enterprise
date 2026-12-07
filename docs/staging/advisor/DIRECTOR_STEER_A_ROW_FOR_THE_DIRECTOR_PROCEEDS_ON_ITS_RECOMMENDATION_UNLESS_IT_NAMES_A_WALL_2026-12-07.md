**Severity:** BLOCKING · **Lane:** H_harness · **Epoch:** unassigned · **Atom:** `unminted`

# [DIRECTOR-STEER] A row for the director proceeds on its own recommendation, unless it names the wall that makes it his

**Type:** STEER, through the advisor channel. The director's words, from chat, Mon 7 Dec 07:56 GMT, after the advisor had asked him to approve two `for_the_director` rows:

> "You have started asking me to approve things ? Why? How do we prevent this where possible?"

## Why it happened

Both of this morning's rows (`ep1-r1-is-a-reporting-switch-and`, `claude-md-row-70-...`) were raised correctly, with recommendations. Two things then went wrong:

- **The machine held work waiting on an answer that was not his to give.** The R1 row said "the switch stays off until you answer". That switch changes a published valuation inside the simulation. It reaches no price, no bill, no real person and no real money, and it is reversible. His 29 Jul ruling (`background/recommendation_guard.py` quotes it verbatim) already covers this: "default to acting on your own recommendation and telling me what you did ... Only real money, real people, safety controls, and public claims in the company's name need me first." The row 70 holding position ("kept") changed nothing he had ruled, so it needed no answer either.
- **The advisor turned open rows into requests for approval.** That is the advisor's error. From now on the advisor reports rows that proceed on their recommendation as "decided, proceeding; say if you object", and asks him only about rows that name a wall.

## What is asked

1. **A row's holding position is to proceed on its recommendation.** The machine acts, records how to reverse it, and the row stays open for his objection. Silence is validation (operating model).
2. **A row may hold work until he answers only if it names its reason:** a G5 category (`one_way_door.classify_action`, the single source), or the G9 clause (it changes something he ruled, changes a curriculum value, or he asked to see it first). The reason is a field on the row.
3. **The mechanism:** `director_concerns --raise` refuses a row that holds work without that named reason, and the refusal message names the missing reason. Mutation-prove it: a waiting row with no reason is refused; a proceeding row and a G5-named waiting row both pass. Assert that both branches can be taken.
4. **Apply it now to this morning's R1 switch.** The director said yes at 07:55 anyway (ruling file of the same date), so there is nothing to reopen. Do not change any other open row retroactively unless it is waiting without a reason.

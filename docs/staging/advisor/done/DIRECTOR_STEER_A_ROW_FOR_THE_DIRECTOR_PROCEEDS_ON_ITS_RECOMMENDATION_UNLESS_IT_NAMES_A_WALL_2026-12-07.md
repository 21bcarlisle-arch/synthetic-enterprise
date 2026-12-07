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

## Done

Landed 2026-12-07 by the worker tick. Every open `for_the_director` row now carries a `holding`
position, and a row that holds work must name its reason.

1. **A row proceeds by default.** `director_concerns.raise_concern` writes `holding: proceed` unless
   told otherwise. The Monday note now lists those rows under a new section, **Decided, proceeding
   -- say if you object**, separate from **Waiting on you**.
2. **Waiting needs a named reason.** `holding: wait` requires a `wait_reason` from
   `direction.wait_reasons()`: a G5 class (`g5_classes()`, which reads `RESERVED_CATEGORIES`, the
   same list as `one_way_door`) or one of the three G9 clauses (`g9_changes_his_ruling`,
   `g9_changes_a_curriculum_value`, `g9_he_asked_to_see_it_first`). A `reserved` row waits on its
   own G5 class by default.
3. **How it is enforced.** `raise_concern` refuses, and names what is missing, when:
   - a row is `wait` with no valid reason;
   - a row's text says the work waits on him ("until you answer", "until he rules", "waiting on
     you") but the row does not declare a wait;
   - a row proceeds but names a wait reason.

   `direction.validate` also refuses a reasonless wait on the record itself. Tests are in
   `tests/background/test_director_concerns.py`: one parametrised partition with both proceed
   branches, a G5 wait, a G9 wait and four refusals, plus a test that both holdings are reached and
   routed to the right section of the Monday note. Mutation-proven: disabling the field check reds
   3 tests, and disabling the text check reds 2. The fixture recommendation used to say "holding
   the fixed one until he rules", which is the very wording this steer retires, so it now reads
   "proceeding on it, say if you object".
4. **This morning's R1 row.** It had already closed (067eaaed6f, his 07:55 yes), and no row is open
   today, so no row needed changing retroactively. A scan of the open rows for waiting text found
   none.

How to reverse it: remove `holding_refusal` from `raise_concern` and `holding_problem` from
`_concern_problems`. Rows without the field read as `proceed`, so nothing else depends on it.

Decision: none -- his question asks how to prevent the asks, and answers no recommendation

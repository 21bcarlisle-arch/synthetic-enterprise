**Severity:** BLOCKING · **Lane:** A_strategy_governance · **Epoch:** unassigned · **Atom:** `unminted`

# [DIRECTOR-RULING] The advisor answers his open rows on its own recommendation, except one-way doors

**Type:** RULING, through the advisor channel. The director's words, from chat, Wed 9 Dec:

- 00:23 GMT: "You give it approval. There are only 2 way doors"
- 00:30 GMT: "I meant if it asks for a decision, you give it. Most of the time I go with your recommendation anyway"

## The ruling

1. **A `for_the_director` row may be answered by the advisor**, in a signed advisor file that quotes this ruling, and the answer carries his authority. The advisor reads the row fresh, weighs the machine's recommendation, and decides. That can be the machine's recommendation or a different one, with the reason.
2. **These are not delegated and stay his alone:**
   - a G5 category (`one_way_door.classify_action`: real money, real people or the market, real-world commitments, public claims under Poesys's name, live credentials and safety controls, destroying evidence);
   - a change to the mission or to a director document's intent (`DIRECTOR_*`, `THE_MODEL_ON_A_PAGE.md`);
   - the advisor's own access or the sandbox profile.

   For these, the advisor sets the row out for him with a recommendation and does not answer it.
3. **Every delegated answer is reported to him** in the advisor's next message, as "decided for you: X, because Y; say if you object". An objection reverses it as an ordinary reversible decision.
4. **The machine still proceeds by default** on rows that name no wait (the 7 Dec steer). This ruling covers rows that do wait, and any question it raises for him.

## Done

Delivery seat, Wed 9 Dec. The ruling is built into the record that holds his rows.

- `python3 -m background.director_concerns --answer ID --answered-by advisor` records an answer the advisor
  gave under this ruling. The row is marked `answered_by: advisor`.
- That answer is **refused** on a row this ruling keeps his alone: kind `reserved` (every G5 row; raising
  already restricts decision kind `g5` to reserved rows), `canon_intent` or `vision`. The refusal names the
  ruling and says to set the row out for him.
- A delegated answer is **not counted as his acceptance** in `acceptance_by_kind`. If it were counted, the
  advisor agreeing with the machine would make it look as though a kind could move to the machine.
- Control: `tests/background/test_director_concerns.py::test_the_advisor_answers_a_delegated_row_but_not_a_one_way_door_nor_as_his_acceptance`.
  All three mutations it names make it fail (checked).
- **Not built:** the advisor's own access and the sandbox profile have no row kind. They stay outside this
  record, and they stay director-console-only. Clause 3 (report every delegated answer to him) is the
  advisor's message, not the machine's.

Decision: none -- his own words set a standing delegation; no machine recommendation that he answered is quoted

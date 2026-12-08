# Why we missed worktrees for six weeks: six method laws, and where each one lives now

**Source:** `docs/staging/done/RETRO_WHY_WE_MISSED_IT.md`, staged on 13 Jul 2026 by the advisor at
the director's request ("let's remember this learning"). That document holds the full evidence. This
page is its entry in the casebook. Atom `G3_method_ip_worktree_retro`, closed 8 Dec 2026.

The July DoD asked for two mechanisms: a harness trigger for F1 and a required review section for
F2. The 28 Aug CLAUDE.md rewrite had already absorbed most of these laws as standing behaviour. Its
rule on mechanisms ("build the smallest mechanism that can fail, and prefer doing the work to
building the thing that watches the work") decides what is still owed.

| # | Law | Where it lives now |
|---|---|---|
| F1 | Search the field when you hit a wall, before theorising | CLAUDE.md "Knowledge first is a RULE", plus K4: "search Ofgem's licence conditions and decisions before asking me". For numbers this is enforced in code by `tests/architecture/test_a_domain_constant_carries_its_origin.py`. **Harness trigger declined (see below).** |
| F2 | A review only answers the question you asked | Step 6 of `.claude/skills/cold-eyes-walk/SKILL.md`: every walk ends with "what this review did NOT ask, and why". **No gate (see below).** |
| F3 | First-principles reasoning about a fast field is a hypothesis, not evidence | CLAUDE.md "Prefer measuring to arguing" and "When something surprises you, consider every explanation the evidence allows". Judgement, with no check. |
| F4 | Bottlenecks are onions: the first diagnosis of a slow system is almost never the real one | Kept here only. Judgement, with no check. |
| F5 | Architecture work and velocity work are the same work when the deferred fix caps throughput | Kept here only. Judgement, with no check. |
| META | The outside, naive question is the highest-value input. Protect the director's ability to ask it | CLAUDE.md "Knowledge has three sides... the third is a practitioner", and "Bring him the concerns and proposals; that is the part he is for." |

## What was declined, and why

**The F1 wall trigger.** The FRAME (`docs/design/frame/G3_method_ip_worktree_retro_FRAME.md` §4)
suggested an automatic flag: when the draw comes back empty or a two-strike fires, the supervisor
would queue a "SEARCH THE FIELD" obligation. That was declined for two reasons.

1. The autonomous ticks that would see the flag cannot reach the web. The obligation would sit in
   a queue that no reader can act on, which makes it a ceremony and not a mechanism.
2. The one wall the harness can actually observe is an empty draw, and that case already triggers
   a bounded planning turn: the rung-7 planner, with its rest-with-proof marker.

The part of F1 that holds up is the version about numbers: "a number you need is a question to
research". It is in code already.

**A gate that checks for the F2 section.** A grep for a heading only proves the heading exists, not
that anyone answered the question. It would pass an empty ritual and add a gate to every review.
The step lives in the procedure that writes reviews, and the reviews written under it are the
evidence.

**F3, F4, F5 and META** are judgement laws. A checker that claimed to enforce them would be theatre:
the FRAME's own anti-theatre binding, and R15.

## What this record did NOT ask

It does not ask whether the June-style harness review should be run again now that the field has
moved on. That is a separate question, about the harness and not about this retro, and nobody has
posed it.

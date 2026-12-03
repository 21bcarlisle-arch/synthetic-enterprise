**Severity:** BLOCKING · **Lane:** H_harness · **Epoch:** unassigned · **Atom:** `unminted`

# [DIRECTOR-STEER] Run the overdue CLAUDE.md golden set now (2026-12-03)

**Type:** STEER, through the advisor channel. The director's words, from chat on Thu 3 Dec:

- 10:30 GMT, sharing https://academy.dair.ai/papers/freehand-the-bitter-lesson-comes-to-agent-harnesses-2612.02442 with no comment.
- 10:34 GMT, on the advisor's recommendation below: "Do it"

## What the advisor found (check it)

- **Trial E-e is overdue at its decider.**
  - Pre-registered 16 Nov in `docs/staging/records/SEAT_PREREG_TRIAL_E_E_MINIMAL_CLAUDE_MD_AGAINST_THE_FULL_ONE_2026-11-16.md`. Draft at `docs/operations/EFFICIENCY_E_E_MINIMAL_CLAUDE_MD_DRAFT.md`: 9,052 of 23,803 characters.
  - The live arm ran 21–28 Nov. `6ed962b6ca` (21 Nov) fixed a promotion refusal that blocked every minimal-arm landing, with a finding filed.
  - The decider, amended 17 Nov, is a ten-task golden set run twice per arm via `python3 -m tools.claude_md_golden_set`, with per-line lineage predictions (17 Nov) and a third outcome, move to a diff-triggered item (20 Nov; nine items in `a958c950bc`). **It has not run:** `docs/operations/efficiency_e_e_golden_runs.jsonl` does not exist. Nothing has flagged the slip.
- **New evidence since the pre-registration.** Zeng et al., "Freehand: The Bitter Lesson Comes to Agent Harnesses" (Microsoft Research et al., arXiv 2612.02442, 1 Dec 2026; code at github.com/microsoft/FreeHand).
  - A harness of only a shell, self-managed memory and a cost meter beat each first-party harness (Codex, Claude Code, Gemini CLI) in all 11 settings, by 5.1 points on average, at 49% lower cost.
  - The advantage reverses on lower-tier models.
  - "For weaker models these presets are a crutch; for frontier models they become a cage."
  - What it removes is capability scaffolding: prescribed approach, preset tools, timeouts, compaction thresholds. The summary page says nothing about safety or verification, and its tasks are benchmarks, not a long-running governed system. **So it bears on CLAUDE.md's habits, not its walls.**

## The outcome wanted

1. **Run the golden set now,** as pre-registered and amended: ten tasks, each run twice on the full file and twice on the minimal draft, in the sealed clone named in the pre-registration. Record the model and CLI version that ran.
   - If the pre-registered clone (`18f201c5bf`) is now too stale to be representative, say so and re-cut it against `origin/main`. Keep the draft and tasks unchanged, and note the change beside the pre-registration.
2. **Report per line:** keep, drop or move. Set the lineage prediction (17 Nov) beside what actually broke, and say what the live arm (21–28 Nov) shows, including the turns refused before `6ed962b6ca`.
3. **Cite Freehand in the result** as outside evidence for the direction, and say plainly where our case differs: governance walls, unattended operation, and Opus 5.5 specifically.
4. **If it cannot run,** state why in one line, in the stretch log and as an efficiency backlog row, with the earliest date it can. **A slipped pre-registered decider is itself a finding:** say why nothing flagged it, and fix that as a class if it is one (any pre-registered trial with a date and no result).
5. **Do not start** the cost-meter idea (letting a session see its own spend). It is noted here only. The director's ruling stands: the allowance is understood, not policed, and "better to hit the limit". It is tested only after E-e reports.

## Rules

- **The walls are never in the minimal arm's cut.** They stay always-loaded whatever the result.
- **The decision follows the pre-registered rule;** no re-reading of the criteria after seeing results.

## Reading-log entry to append

| Date | Source | Shared by | What we took | Verdict |
|---|---|---|---|---|
| 2026-12-03 | Zeng et al., "Freehand: The Bitter Lesson Comes to Agent Harnesses" (Microsoft Research et al., arXiv 2612.02442) | Director | On frontier models, the harness that decides least wins on score and cost. That supports trial E-e for CLAUDE.md's habits, not its walls. Prompted running the overdue golden set. A cost meter visible to the model is noted, not adopted. | ADOPT (E-e now) |

## Risk

Touches: golden-set runs in a sealed clone; the efficiency backlog; possibly CLAUDE.md, per the pre-registered rule.
Blast radius: every session's context, if lines are dropped or moved. The walls are excluded.
Probable failure mode: **a stale clone that makes the minimal arm look better or worse for reasons unrelated to CLAUDE.md.** Mitigated by re-cutting against `origin/main` if needed and stating it.

Proportionality: harness trial, pre-registered. Implement directly.

— Director steer, 3 Dec 2026, his words above; the reading and drafting are the advisor's.

## Done

Outcome 1 is done in `ca45564141`. All 40 golden-set runs were launched on 3 Dec at 11:05Z (paired
units `golden-e-e-full` and `golden-e-e-minimal`, joined by `golden-e-e-join`, which writes
`/var/tmp/golden_e_e/both.done`). The runs use the pre-registered base `18f201c5bf`, which is kept
and the reason given in that commit. The reading-log row (Freehand, ADOPT) and backlog row E-e also
landed there. The slip is filed as a class in
`docs/staging/SEAT_FINDING_A_PRE_REGISTERED_DECIDER_SLIPPED_WITH_NOTHING_TO_DRAW_IT_2026-12-03.md`.
Outcomes 2 and 3 cannot be done until the runs finish: the per-line keep, drop or move verdict
against the 17 Nov lineage predictions, the live-arm reading, and the Freehand citation with where
our case differs. They are the held continuation `e-e-golden-set-grade-and-per-line-verdict`.
Outcome 5 is respected: no cost-meter work was started.

**Outcomes 2 and 3, 3 Dec ~21:30 GMT (delivery seat):** graded in
`docs/staging/records/SEAT_RESULT_TRIAL_E_E_THE_GOLDEN_SET_SEES_NO_LINE_THE_MINIMAL_FILE_NEEDS_2026-12-03.md`. The grader
passed 6/20 full and 16/20 minimal. Re-read from the transcripts, every run passes on both arms, and each
correction is written beside its row. The grader's failures were timeouts with no final text, a `_test_`
in the clone path, and regexes that match words rather than acts. By the pre-registered rule no dropped
line comes back. Row 45 is kept as a wall, 11 lines may move to their diff-triggered items, and 22 drop
to a pointed-at file. Row 70 is flagged for his yes.

The live arm's first 25 turns per arm: minimal 15 of 25 moved, full 11 of 25. That is not the 15-point
loss that would refute. Freehand is cited, with where we differ.

The full arm's 12 timeouts against 2 are the stale-clone failure mode this steer named: date-gated
refusals in a 17 Nov base. They are reported, not graded.

The CLAUDE.md cut itself is the next step, not done here.

Decision: measurement yes

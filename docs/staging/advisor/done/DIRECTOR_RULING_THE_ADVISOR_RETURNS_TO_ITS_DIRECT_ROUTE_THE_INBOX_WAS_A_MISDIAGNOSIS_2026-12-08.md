**Severity:** BLOCKING · **Lane:** H_harness · **Epoch:** unassigned · **Atom:** `unminted`

# [DIRECTOR-RULING] The advisor returns to its direct route; the inbox branch came from a misdiagnosis

**Type:** RULING, through the advisor channel. The director's words, from chat, Tue 8 Dec:

- 23:43 GMT: "It wasn't that. My settings had stopped from auto to approach each.."
- 23:44 GMT, on the advisor's recommendation to go back to the direct route: "Yes. Go back. Correct this mistake and get it running again at thebaoce we want on the things we want"

## What happened

- On 7 Dec the advisor attributed the director's approval prompts to its own commits (signed, hooks off, pushed to `main`). It proposed `advisor/inbox`, and the director said "Yes fix it." In fact his app had dropped from Auto to approve-each, and that alone caused the prompts. The diagnosis was the advisor's error.
- The inbox has never landed a file:
  - `_launch` omits `--expect-minutes`, so `launch_long_job` refuses every launch, and that refusal only reaches the journal;
  - a hand merge of an inbox tip is refused by `promote_worktree_landing`, because the advisor's commit carries no receipt.
  - Today's steer waited nine hours and then landed unsigned.

## The ruling

1. **The advisor's direct route is restored:** signed commits touching only `docs/staging/advisor/`, pushed to `main`, as before 7 Dec. This reverses point 1 of `DIRECTOR_STEER_THE_ADVISOR_PUSHES_TO_AN_INBOX_BRANCH_..._2026-12-07.md` ("never pushes to main again").
2. **Keep `background/advisor_inbox.py`, but as a fallback, not the route.** Fix its two bugs at LATENT. No more cut-over.
3. **`advisor_channel.provenance` is unchanged.** Authority is still the advisor's signature on the bytes.

## Done

*Delivery seat, Tue 8 Dec ~23:59 GMT.*

1. **Direct route.** Nothing in this repository refuses it: `advisor_channel.provenance` reads the
   signature on the bytes and is unchanged (point 3). The 7 Dec steer's "never pushes to main again"
   lives in the advisor session's own check and in `advisor_inbox.py`'s docstring, not in a gate here.
2. **The inbox stays as a fallback, with its two bugs filed at LATENT:**
   `docs/staging/done/SEAT_FINDING_THE_ADVISOR_INBOX_FALLBACK_CANNOT_LAND_A_FILE_2026-12-08.md` (item
   `seat-finding-the-advisor-inbox-fallback-cannot-land-a-file`, a member of the orphaned-work class)
   (`_launch` passes no `--expect-minutes`; `promote_worktree_landing` refuses a receipt-less signed
   commit; the docstring's "never to main" is now stale). No cut-over work is planned.
3. Provenance is unchanged, as ruled.

Decision: harness yes

**Severity:** BLOCKING · **Lane:** H_harness · **Epoch:** unassigned · **Atom:** `unminted`

# [DIRECTOR-STEER] The advisor pushes to an inbox branch, and the machine lands it on main through its own gates

**Type:** STEER, through the advisor channel. The director's words, from chat, Mon 7 Dec 07:58 GMT:

> "Yes fix it."

He was answering the advisor's proposal, made after he showed an approval prompt on his phone at 07:57 ("Here is an example of the reviews you keep now asking for").

## Why

- Every advisor relay is committed with the pre-commit hooks off (`core.hooksPath=/dev/null`) and pushed straight to `main`. The advisor's cloud clone cannot run the twenty gates, which need Skynet. Nothing in the repository sanctions this, and CLAUDE.md names hook-bypass as a wall.
- The director's app now holds these commands for manual approval, which puts a gate on his path. That is a defect under the operating model.

## What is asked

1. **An inbox branch, `advisor/inbox`.** The advisor pushes signed commits there, with the hooks on, touching only `docs/staging/advisor/`. It never pushes to `main` again once this lands.
2. **The machine lands the inbox on `main` through its full gates.** Use `tools.surgical_land`, or the normal path, on its next tick. A refusal names its reason and stays visible to the advisor, so the advisor can correct the file.
   - Land only paths under `docs/staging/advisor/`. Any other path is refused.
   - Keep the signature and provenance checks `advisor_channel` already does.
3. **Latency.** A relay must reach `main` within one supervisor tick of its push. Use a cheap `git ls-remote` check, not a long poll.
4. **Prove it can fail.** An inbox commit touching a path outside `docs/staging/advisor/` is refused. An unsigned commit is refused. A good file lands. Assert that both branches can be taken.
5. **Cut-over.** Until the lander is on `main` and has landed one advisor file, the advisor keeps the current path. Its last use is the commit that carries this file. Record the first inbox landing in the stretch log, so the advisor can see the switch has happened.

## Done

Landed 2026-12-07 by the worker tick. The lander is `background/advisor_inbox.py`, tested in
`tests/background/test_advisor_inbox.py`.

1. **The inbox is `advisor/inbox`.** Each supervisor cycle runs one `git ls-remote origin
   refs/heads/advisor/inbox` (`advisor_inbox.tick()`, wired into `supervisor.run_cycle` ahead of
   the session-busy skip). A tip it has already judged costs nothing further. A new tip is fetched
   and judged on every commit that `origin/main` lacks. Each commit must:
   - verify against the pinned key (`tools/advisor_allowed_signers`, the same file the channel
     uses);
   - not be a merge;
   - touch only `docs/staging/advisor/`.
2. **Landing.** An accepted tip is landed by a detached unit (`launch_long_job`, job
   `advisor-inbox-land`) running `tools.surgical_land --merge <sha>`, which applies the full
   commit-msg and pre-commit chains to the tree the merge would create. It is a merge on purpose:
   the advisor's signed commit stays in `main`'s history as the last commit to touch each file, so
   `advisor_channel.provenance` grants it his voice without any change. A content landing would
   make every relay read as unsigned. A refusal goes, with its reasons, into
   `docs/observability/advisor_inbox.json`, and that record is itself landed so the advisor can read
   it on origin. This covers both a judge refusal and a gate refusal of the merge.
3. **Latency.** A relay reaches `main` within one supervisor cycle plus the gate time.
4. **Tests.** A signed commit inside the folder lands. An unsigned commit, a commit touching
   `company/`, and a commit touching a look-alike folder are each refused, and the refusal names
   its reason. `tick` reaches both verdicts in one test and launches only the landable one. A real
   `merge --no-ff` of the inbox tip, after main has moved on, still passes
   `advisor_channel.provenance`. The landing records its outcome on both rc branches.
   Mutation-proven: removing the signature check reds 1 test, removing the path check reds 3, and
   dropping the "land the outcome record" condition reds 2.
5. **Cut-over.** No `advisor/inbox` branch exists on origin yet; the live tick says so. The advisor
   keeps the current path until the first inbox landing. That landing appends a stretch-log entry
   ("advisor inbox: the first relay landed from advisor/inbox through the gates") and is recorded
   as `first_landed` in the JSON record.

How to reverse it: delete the supervisor block and the module. The inbox branch is then ignored.

Decision: harness yes

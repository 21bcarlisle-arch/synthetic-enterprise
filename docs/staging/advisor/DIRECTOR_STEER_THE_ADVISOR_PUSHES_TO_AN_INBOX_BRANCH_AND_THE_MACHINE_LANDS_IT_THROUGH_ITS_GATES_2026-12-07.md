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

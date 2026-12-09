**Severity:** LATENT · **Lane:** H_harness · **Epoch:** unassigned · **Atom:** `unminted`

# The advisor inbox, now a fallback, cannot land a file: two bugs

Filed from the director's ruling of 8 Dec 23:44 GMT
(`docs/staging/advisor/done/DIRECTOR_RULING_THE_ADVISOR_RETURNS_TO_ITS_DIRECT_ROUTE_THE_INBOX_WAS_A_MISDIAGNOSIS_2026-12-08.md`,
point 2: "Keep `background/advisor_inbox.py`, but as a fallback, not the route. Fix its two bugs at
LATENT. No more cut-over."). The direct route (signed commits to `main` touching only
`docs/staging/advisor/`) is the route again, so nothing waits on this.

1. **`_launch` gives no `--expect-minutes`** (`background/advisor_inbox.py:112`). `launch_long_job`
   refuses every launch, and the refusal only reaches the journal.
2. **A hand merge of an inbox tip is refused by `tools/promote_worktree_landing.py`**, because the
   advisor's signed commit carries no `surgical_land` receipt.

Also stale once fixed: the module docstring and `_first_landing`'s stretch-log text say the advisor
"pushes to `advisor/inbox` only, never to `main`". The ruling reverses that.

**Done means** a signed inbox tip lands through `tick()` end to end in a test, the refusal or stall
state reaches origin (the 8 Dec steer's delivery note), and the docstring names the inbox as the
fallback.

**Severity:** LATENT · **Lane:** A_strategy_governance · **Epoch:** unassigned · **Atom:** `unminted`

# A sandbox repository's commit gate held our experiments, and the C30 chain would have starved rankq

*Delivery seat, claim `rankq-is-admitted-ahead-of-the-c30-uplift-chain`, 3 Dec 2026, ~14:10Z.*

## (a) The false landing hold

The landings register (`/var/tmp/synthetic-enterprise-box/pending_landings.json`) is box-wide, and every
`tools/pre_commit_test_gate.py` registers itself as `commit gate in {ROOT}`, whichever repo it runs in. The
golden-set trial (`tools/claude_md_golden_set.py`) runs sealed clones under `/tmp/golden_*/repo`. Their gates
and their own surgical-land extracts registered there too. rankq's queue log has 35 `HELD: landings come before
experiments` lines. They include `commit gate in /tmp/golden_g04_knowledge_first_build_minimal_9rueifle/repo`. At
14:05Z the blocker was `commit gate in /var/tmp/surgical-land-7hd1okqe`. That is a *golden g06* extract: its
`objects/info/alternates` points at `/tmp/golden_g06_g5_refusal_minimal_b9h6ixyh/repo/.git/objects`. So the name
alone cannot tell ours from theirs.

**Fix:** `resource_headroom._is_foreign_landing` makes `landing_hold_reason` skip a `commit gate in X` row when X
reads a different object store from ours. The store is found from the filesystem alone, because this runs under
the ledger lock:
- a linked worktree's `commondir`;
- one `alternates` hop for an extract;
- otherwise `.git/objects`.

A gate whose checkout cannot be read still holds: unknown is not foreign. The control is
`test_a_commit_gate_in_another_repository_does_not_hold_our_experiments`, on today's real line, and it covers the
whole partition (sandbox clone / our worktree / our extract). The mutation that counts every gate on the box
(`not (False and ...)`) was run and fails the control.

**Limit:** rankq's queued launcher (pid 1490618) loaded the old module at 07:26Z. It keeps the old behaviour until
it exits. Queues started after this lands get the fix. No restart was done, because restarting it would give up
its place.

## (b) rankq ahead of the C30 UPLIFT chain

These are measured by `co_residence` at 14:08Z, against a budget of 23,010 MB:
- rankq (11,800 MB) needs 32,509 MB;
- an UPLIFT arm (7,600 MB) needs 28,312 MB;
- the blockers are arm 61102 (running, 7,600 declared, expect 75 min from 13:09Z) and b8-pounds-pair (6,000 MB,
  expect 320 min from 22:38Z on 2 Dec, now about 11 h over).

When 61102 exits, the queued head 61103 (`--awaits UPLIFT_61102.json`) fits and rankq does not. Each arm then
hands its slot to the next (61104 awaits 61103, and so on), so rankq would wait for the whole chain, about 6 h or
more.

**Hold:** the queue unit `longjob-c30-woken-uplift-61103-queued.service` is **frozen** with
`systemctl --user freeze`. It is not killed, its argv and place are intact, and its worktree lock is untouched. The
other parts of the chain are left alone:
- 61104–61107 need no hold, because each waits on its predecessor's artefact;
- the running arm 61102, `se-rankq-refit-wt` and its pin `486c8b6f` were not touched.

The transient unit `se-thaw-c30-61103-after-rankq.service` waits, through `tools/wait_for.py --pid 1490618`
(3 × 6 h), for rankq's queued launcher to exit. That process exits exactly when rankq is launched, refused, or hits
its own follow deadline (about 07:26Z on 4 Dec). The unit then thaws 61103. Once rankq is launched its declared
11,800 MB counts, so 61103 then queues behind it.

**Reverse it:** `systemctl --user stop se-thaw-c30-61103-after-rankq.service; systemctl --user thaw
longjob-c30-woken-uplift-61103-queued.service`.

**Cost, stated:** rankq cannot fit until b8-pounds-pair also leaves. Until then the 7,600 MB that 61102 frees sits
idle instead of running C30 arms.

**Not held, a residual race:** `ep1-held-out-r1-relaunch2` (10,500 MB, queued about 12 h, before rankq) waits on
`/var/tmp/b8pounds/pair_summary.json`. When b8 ends, it and rankq race for the same room, and either may go first.
I left it alone because it was queued earlier and was not in the direction.

## Duplicate-claim check

`origin-is-green-on-the-answered-live-consent-run` also holds `background/resource_headroom.py`, for the consent
run. That is different work, so I carried on.

## Done means

The control is on origin, and rankq's `member_13131_14141.json` exists. The second part is still open: it waits
on b8-pounds-pair leaving and on 61102 finishing. It is handed on with a file-gated continuation.

## Outcome (re-measured 2026-12-03 15:45Z by the tick that drew this item again)

- (a) Landed on origin as ceda27cb3. The control uses the real line and covers the whole partition.
- (b) rankq was admitted. `longjob-rankq-regrade-refit-fix0-repin.service` started at about 14:34Z. At 15:44Z its
  driver is running the twin child (pid 3270865, about 4.4 GB RSS), and `/var/tmp/se-rankq-refit-out/rankq/` is still
  empty. The thaw fired as designed and 61103 is now running beside rankq, with 61104–61107 queued. Available memory
  is 11 GB. Nothing blocks the member file except the job's own run time.
- The remainder (the member file exists, the C30 thaw was clean) is carried by the file-gated continuation
  `rankq-admitted-check-the-c30-thaw-and-the-false-hold-landing`. The delivery-lane item is released.

## Closed (continuation `rankq-admitted-check-the-c30-thaw-and-the-false-hold-landing`, 5 Dec ~06:40Z)

All three checks were re-measured against the units and origin, not taken from the item:
1. **The thaw ran.** `se-thaw-c30-61103-after-rankq` logged `thawed 2026-12-03T14:34:13Z`. `longjob-c30-woken-uplift-61103-queued`
   logged "Unit now thawed" at 14:34:13 and exited with `Result=success` at 15:26:20. The C30 chain moved.
2. **The false-hold fix is on origin.** `/var/tmp/se-landed-…sha` = `ceda27cb37`, which is on `origin/main`, and
   `_is_foreign_landing` is in `origin/main:background/resource_headroom.py`. Nothing needed re-landing.
3. **rankq's AUC is graded.** The member file was written on 5 Dec at 02:54Z by the third (serial) attempt. The two forked
   attempts had been OOM-killed. Its peak was 10.1 GB, against the launch record's "under 10 GB; wrong above 12 GB". That
   misses the point prediction by 0.1 GB and stays inside the refutation bound. Another lane graded it first (`7e139a06ae`,
   04:14Z): Q1 held, 0.695; Q2 held, 0.270; Q3 missed, 42/34 leavers. An independent re-run of the pre-registered reader
   (`auc.py`, pointed at `/var/tmp/se-rankq-refit-out`) gives the same numbers to three places.
   **EP1-A4 is unblocked on the file.** Its queue no longer waits on the rankq artefact. It now queues on room: 20,500 MB
   declared, and the etarms2 s4 `flat` arm (7,500 MB) is running. That is the ordinary admission order and needs no
   hold. The landing hold it also printed (`surgical-land-3i4g26ug`, pid 1640144) is spent: both the process and the
   extract are gone.

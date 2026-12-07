**Severity:** RECORDED · **Lane:** H_harness · **Epoch:** unassigned · **Atom:** `unminted`

# The shared checkout was held 110 behind origin by one staged blob origin already held (2026-12-07)

**Behind-count before:** 110 at 03:57Z and 112 at 04:07Z, by `git rev-list --count HEAD..origin/main`
on `/home/rich/synthetic-enterprise`. The shared HEAD is `bd144a3723`, from 2 Dec 15:46Z.
**After:** 0 at 04:47Z. The first reconcile-watch pass running the fix (04:46Z) fast-forwarded 114.

## Why reconcile-watch passes and never advances

`/var/tmp/reconcile-full*.log` and `/var/tmp/origin_reconcile_2.log` date from September, so they
are dead. The live record is `docs/observability/reconcile-watch-log.md`. Every five-minute pass
there ends `NOT_ADVANCED [STILL OPEN]`, from origin's own reconciler (bootstrap `@53e8811db`).
`advance_shared_tree` is all-or-nothing. At 03:57Z it found 61 blockers. It could clear 52 of them
losslessly and held on 9 (measured by running it with every writer stubbed to raise). The 9 were:

| Path | What it is | Bytes held on a ref? | Decision it needs |
|---|---|---|---|
| `docs/direction/DIRECTION.yaml` | **Live lane:** the delivery seat's 03:22Z orientation, which was mid-landing. | The seat landed it as `11fa3d3b5`/`5f24bc5e3`. Byte-identical to origin from 04:07Z. | None. Twin class clears it. |
| `docs/status/SEAT_STRETCH_LOG.md` | **Live lane:** the same orientation. | Same as above; twin from 04:07Z. | None. |
| `simulation/hedged_settlement.py` | **Orphaned.** The losing copy of the 2 Dec GB-time-convention steer, written by a worker tick killed at 14:03Z. The landed version is `c99ccf892` (`sim/settlement_clock.py`). | Tag `salvage/detached-6be3a34c1a34`. | Clear to origin. Superseded. |
| `simulation/settlement.py` | Orphaned, from the same losing build. | Same tag. | Clear to origin. |
| `tools/settlement_per_axis_gain.py` | Orphaned, from the same losing build. | Same tag. | Clear to origin. |
| `docs/staging/advisor/done/DIRECTOR_STEER_ONE_DECLARED_GB_TIME_CONVENTION_…_2026-12-02.md` | Orphaned, from the same losing build. Its INDEX holds blob `26b8b7da`, which is `c99ccf892`'s own landed copy. **This is the path that blocked every class.** | Disk bytes: same tag. Index blob: origin's history. | Clear to origin. |
| `docs/market_research/debt_and_collections.md` | **Orphaned:** a 20 Nov "debt-recovery record" paragraph nobody landed, untouched 150h. | `refs/preserved/origin-reconcile-carried-live/origin-reconcile-4ce2e16f4c` (`f4184dd556`). | Preserve and clear. Separately, decide whether the paragraph's claim about `company_provision.debt_recovery` belongs on the knowledge page. |
| `functions/_middleware.js` | **Orphaned:** an earlier draft of the 3 Dec sign-in page, written 08:17Z. It landed as `c2f230698` at 09:01Z. | **No ref.** The abandoned class preserves it before clearing. | Preserve and clear. |
| `tests/tools/test_the_password_gate_refuses_a_stranger.py` | Orphaned, from the same sign-in-page draft. | **No ref.** The abandoned class preserves it. | Preserve and clear. |

The item names P1's seven paths. None of them is a blocker. Six are clean in the shared tree. The
seventh, `tools/decision_probe.py`, is modified, but its change carries onto origin's copy. P1
itself is on origin as `53e8811db`. The untracked `sim/settlement_time.py` is the losing build's
module and sits on the same salvage tag. Its untracked companions are
`tests/sim/test_gb_settlement_time_is_one_convention.py` and
`docs/market_research/gb_settlement_time_convention_2026-12-02.md`. The untracked-orphan class
already takes them. `docs/staging/done/WORKER_FINDING_TWO_IMPLEMENTATIONS_OF_THE_GB_TIME_CONVENTION_STEER_…`
asked for exactly this clearing on 2 Dec. It was moved to done/, but the clearing was never done.

## The exact blocker

Neither live edits nor conflicts were the root cause. Live edits come and go: DIRECTION.yaml became
a twin as soon as the seat landed. The abandoned class (ABANDONED_AFTER_HOURS = 48h) exists to clear
old orphans like these seven. It refused the steer's done file on every pass with *"the index holds
a THIRD version, equal to neither HEAD nor the disk, and preserving the disk would lose it"*. That
was false. The staged blob is `c99ccf892`'s, so origin's history holds it. `restore_tracked_twin`,
the act that would clear the path, already decides droppability by a looser rule
(`_staged_blob_refusal`: HEAD's tree or origin's history holds the blob). The verdict used a
stricter copy of that rule. One unclearable path under the all-or-nothing rule held the other 60,
from 4 Dec 14:03Z (48h after the tick was killed) until now.

**Fix:** `abandoned_copy_verdicts` now asks `_staged_blob_refusal`, so there is one rule. The
control is `test_a_staged_blob_origins_history_holds_does_not_keep_an_abandoned_copy_forever`. Its
mutations are recorded in its docstring.

## Pre-registration (written before the measurement below)

With the fix loaded, I expect the stubbed `advance_shared_tree` run against the live shared tree to
report every blocker resolvable. The abandoned set should be the seven orphans above. The writers
are stubbed, so the result is `advanced: False`, but its reason comes from a stub firing inside the
lock, not from a `Held by:` list. Once the fix is on origin, the next reconcile-watch pass (it runs
origin's code) should preserve the seven on an `ABANDONED_PRESERVED_PREFIX` ref, file one staging
item, and fast-forward. The behind-count should then read 0 within one or two passes. Two things
would refute this: a seat writing DIRECTION.yaml in that window (it would wait for the next quiet
pass), or a process holding one of the seven open.

## Result (04:10Z, same shared tree, minutes apart, one variable)

- **Origin's reconciler (`53e8811db`):** *"7 of 62 blocking path(s) could NOT be proven lossless or
  carried … Held by: docs/market_research/debt_and_collections.md …"*. DIRECTION.yaml and the
  stretch log have dropped out because they are now twins. The seven orphans remain.
- **With the fix:** no path held. The run went through every verdict and reached the first writer,
  the tree lock, which it only reaches once nothing is held. The prediction held for the verdict
  stage. The fast-forward itself is predicted for the first pass after this lands on origin, and
  the behind-count after that is for the next orientation to read back.

## Read-back on origin (04:46Z, first pass after `fed7b2e85f` reached origin at 04:43Z)

The prediction held on the first pass. The line reads `FAST_FORWARDED [settled]`, from origin's reconciler
`@fed7b2e85`: 114 commits fast-forwarded, 61 blockers cleared, and the behind-count was **0** at 04:47Z.
Passes from 04:16Z to 04:41Z were `GATE_RUNNING`. The publish gate held its run lock, so they tested nothing.

**One count was wrong, and I am correcting it here.** I predicted seven orphans on the abandoned ref. There
were **six** (`refs/preserved/origin-reconcile-abandoned/origin-reconcile-bd144a3723` = `aba38326c`):
debt_and_collections.md, `functions/_middleware.js`, `simulation/hedged_settlement.py`,
`simulation/settlement.py`, the password-gate test and `tools/settlement_per_axis_gain.py`. The seventh
was the steer's done file. A different class cleared it, and it now equals origin byte for byte. That is
consistent with the fix: its index blob was origin's own, so the abandoned class never needed it. Its disk
bytes are still on `salvage/detached-6be3a34c1a34`. One staging item was filed, as predicted:
`WORKER_FINDING_REPEATING_ALARM_ORIGIN_RECONCILE_ABANDONED_2026-12-07.md`. Six live edits were carried
onto origin's copy, and their bytes are at `refs/preserved/origin-reconcile-carried-live/origin-reconcile-bd144a3723`.

**The 20 Nov debt-recovery paragraph** (`refs/preserved/origin-reconcile-carried-live/origin-reconcile-4ce2e16f4c`)
**belongs on the page, but not as written.** The capability it describes did land, as `1624411d26`,
but under other names. The draft named a key, a function and a test that do not exist on origin. I rewrote it
against the landed names in `debt_and_collections.md` §7.7. It says I1 to I5 are gradable, not graded.

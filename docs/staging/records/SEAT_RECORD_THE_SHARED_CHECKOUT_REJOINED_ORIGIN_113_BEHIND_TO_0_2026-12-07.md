# The shared checkout rejoined origin: 113 behind to 0 (2026-12-07)

Delivery-lane item `the-shared-checkout-is-108-behind-origin`. Done means the behind-count falls and
the daemons load origin's code.

**Behind-count:** 113 before (04:30 UTC, `git rev-list --count HEAD..origin/main`), 0 after. The
reconcile-watch pass at 04:46 UTC fast-forwarded 114 commits. The 04:51 pass fast-forwarded 1 more.
No hand advanced it; the reconciler's own classes cleared every path.

## Why it never advanced

`/var/tmp/reconcile-full*.log` and `/var/tmp/origin_reconcile_2.log` date from September and are not
this. The live record is `docs/observability/reconcile-watch-log.md`. Every pass since 5 Dec ended
`NOT_ADVANCED` with 7 or 8 of 60–65 blocking paths held. The log line is cut at about 2,500
characters, so the seventh held path was never visible there. A read-only re-run of
`advance_shared_tree` (every write hook stubbed to raise) named all seven.

Six of the seven had been untouched for more than 48h, so they already qualified for the seventh
class (ABANDONED: preserved on a ref, then cleared). That class acts only when it takes **every**
held path. The one it could not take was
`docs/staging/advisor/done/DIRECTOR_STEER_ONE_DECLARED_GB_TIME_CONVENTION_AND_CLOCK_CHANGE_DAYS_CHECKED_AS_A_CLASS_2026-12-02.md`.
Its index held a staged rename from `advisor/` to `done/`. The index blob there was `26b8b7d`, which
is **HEAD's own blob** at the old path, so it differed from both HEAD at that path (absent) and the
disk. `abandoned_copy_verdicts` correctly refuses when "the index holds a THIRD version". In
fact that third version was HEAD's bytes, so unstaging it lost nothing. One stale staged rename held
the whole advance for five days.

**The one act:** `git restore --staged` on that rename pair. This changed the index only. No disk
byte changed, and the index blob is in HEAD. After that the read-only probe got past the refusal and
reached the tree lock, and the next reconciler pass advanced the tree.

**Correction (same day, after landing): I cannot attribute the advance to this act.** The 04:46 pass
ran reconciler code at `fed7b2e85`, which another lane landed in the same window. That commit makes
the abandoned-copy verdict apply the staged-blob rule its clearing act already uses, which fixes
exactly this shape. Two things changed before that pass, so either one may have released the
advance. The last section's "control-shaped fix" is therefore already built (`fed7b2e85`), and is not
a candidate.

## Per-path list (the seven held, plus the untracked file)

Every disk copy was first written to the object store and pinned under
`refs/preserved/seat-behind-origin-2026-12-07/<path with / as _>`, then read back by hash. The
reconciler also preserved the six abandoned ones on its own refs.

| Path | Which | Evidence |
|---|---|---|
| `tools/settlement_per_axis_gain.py` | already on origin | its added 2026-12-02 record (`home_digest 6bbaf9bc65f762aa`) is in origin's copy |
| `functions/_middleware.js` | already on origin, by another route | pre-landing draft of the 3 Dec sign-in steer; `c2f230698b` landed it |
| `tests/tools/test_the_password_gate_refuses_a_stranger.py` | already on origin, by another route | same commit `c2f230698b` |
| `docs/market_research/debt_and_collections.md` | orphaned, superseded | the paragraph names `test_the_run_end_debt_record_is_the_companys_own.py`, which is not on origin. The record landed as `LivePaymentTriad.debt_recovery_record`, and origin's page documents it (§ rewritten 2026-12-07, around line 1194) |
| `simulation/hedged_settlement.py` | orphaned, superseded | a worker tick's rival fix for the GB time-convention steer. Origin fixed the same class in `c99ccf8927` and `9a2df00f95` |
| `simulation/settlement.py` | orphaned, superseded | same rival fix |
| `docs/staging/advisor/done/DIRECTOR_STEER_ONE_DECLARED_GB_TIME_CONVENTION_…_2026-12-02.md` | orphaned, superseded | the rival's own "Done" section. Origin holds the seat's landed version (`c99ccf8927`) |
| `sim/settlement_time.py` (untracked) | orphaned, superseded | the rival helper. Origin's helper is `sim/settlement_clock.py`. It does not block (origin does not add this path), and it is left on disk, preserved at blob `b412344a78` |

No claim store named any of these paths, and no live lane holds them. Nothing was discarded: each
copy is on a ref.

## Daemons

At 04:51 the boot-sha drift read 28–32 modules behind for seven daemons. `deploy-restart.timer`
runs `background.deploy_restart --apply` every 10 minutes, and that is the sanctioned route. Its
04:54 UTC run read head `72df4b490` and found 7 of 8 daemons stale and 0 session-hosting. It
restarted background-worker, deadmans-switch, naive-organ, sanity-daemon, sim-runner,
staging-watcher and supervisor. worker-seat-manager was already current. The dead-edge reporter
(`c35bc2c72`) now runs inside the loaded code.

## What the next session should know

The `NOT_ADVANCED` log line truncates the held list, so the blocker that matters can be the one that
gets cut off. Here it was visible (second in the list), but its reason ("index holds a THIRD
version") read as a lossy case when the third version was HEAD's own blob. The control-shaped fix
would teach `abandoned_copy_verdicts` that an index blob equal to a HEAD blob (at any path) costs
nothing to unstage. I have not built it in this turn and file it as a candidate. It is not
urgent: the shape arose from one interrupted `git mv` by a worker tick.

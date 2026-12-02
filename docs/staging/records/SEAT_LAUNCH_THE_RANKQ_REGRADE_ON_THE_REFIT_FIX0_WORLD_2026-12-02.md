**Severity:** RECORDED · **Lane:** A_strategy_governance · **Epoch:** unassigned · **Atom:** `unminted`

# Launch: the rankq re-grade on the refit fix-0 world (2 Dec 2026)

*Delivery seat, claim `the-rankq-regrade-launches-on-the-refit-fix-0-world`. Filed after the launch was
queued (23:4x Z, 2 Dec) and before any output from it exists. Its predictions are filed earlier and are not
edited here: `SEAT_PREREG_THE_RANKQ_REGRADE_ON_THE_REFIT_FIX0_WORLD_2026-11-27.md` (Q1 to Q3, N1, at
`408d0a7f4`), the K8 end-of-fix page §7 R1a to R1c (`3e032230b`), and R1 to R3 of
`SEAT_FINDING_AN_OFFERED_LEAVER_IS_ANSWERED_ON_A_DIE_THE_FLOOR_DID_NOT_REDRAW_2026-11-25.md` §4.
All three precede this launch on origin, so the "launch came first" void clause does not apply.*

## What runs

| | |
|---|---|
| Unit | `longjob-rankq-regrade-refit-fix0`. It was queued for headroom behind `s6-tilt-pair` and `c30-uplift-twin`, through `longjob-rankq-regrade-refit-fix0-queued` |
| Base | `030f1838c1`, the sha in `/var/tmp/se-fix0-anchor-refit-landed.sha`. Detached worktree `/var/tmp/se-rankq-refit-wt` |
| Patch | `/var/tmp/se-rankq-refit-driver/refit_rankq.patch`, sha256 `486c8b6f9cd6718e…`. It ports only s.12g's rank gate (`retention_rank_at_share`, `retention_gate_at_rank_share`, `rank_gate_log`, the gate passed to `retention_tier_share`) onto origin's code at that base. The cut012 and dunning ports that s.12g's `rankq.patch` also carried are already on origin there. The driver refuses to run if the tree's diff from the base is not this pin. |
| Driver | `/var/tmp/se-rankq-refit-driver/driver.py`, sha256 `108b35f877270270…`. It is `/var/tmp/vtn-driver/driver_rankq.py` (`16f15aa39689ea52…`) with four changes only: the base, the pin, the output directory, and the configuration set. The set is `twin` (belief off, cut off), then `rankq` (belief on, cut off, rank at q = 215/777) |
| Book / dice | `SE_POPULATION_SEED=61118`, churn-roll pair 13131/14141. These are s.12g's |
| Output | `/var/tmp/se-rankq-refit-out/{twin,rankq}/{member,control}_13131_14141.json` |
| Grader | `/var/tmp/vtn-driver/grade_rankq.py` (`86f84b177e1ca351…`) with `VTN_OUT=/var/tmp/se-rankq-refit-out`. The prereg's AUC reader is `/var/tmp/vtn-driver/s12g-refit-prereg/auc.py` |

Both sides run on one base, as the prereg's §3 requires. No `/var/tmp/vtn-out` file is used as a comparator.
No `cut` or `A` configuration was added. The box was over its budget at launch (36.1 GB declared against 23.0 GB).
So **N1, P1 to P3 and rankq R3/R4 stay void and unread.**

## Two things that differ from s.12g, stated before the output exists

1. **The book is smaller.** At this base, seed 61118 draws **850 accounts with 400 founders**. At `870201d1e7` it
   drew 1,027 with 698 (the 400-supply-point production landed in between). This was read with `driver.py --dry`,
   which imports the book and runs nothing. The prereg's Q3 is a **count** of leavers among asked rows (55 to 75).
   With about 17% fewer accounts, the count has less room to reach that band. Q3 is graded as filed. If it misses
   low, the reader must say whether the size of the book explains the miss, and must quote the miss either way.
   Q1, Q2 and R1 to R3 are ratios or per-household-year figures, so the book's size does not shift their scale.
2. **q is kept at 215/777**, as the prereg's §2 states. It is not re-read from the refit twin's offered share.
   The refit twin's own share will be published beside the result, so a volume gap between the arms is visible
   and is not mistaken for a ranking effect.

## Held on this

- The etarms2 driver (`/var/tmp/se-etarms2-out/after_regrades.py`) waits while any rankq unit launched after the
  gate is active. It will hold until this run exits. If the queue has not started the run by 2026-12-03T16:24Z,
  the driver goes ahead without it.
- Grading is handed on, with a hold until `/var/tmp/se-rankq-refit-out/rankq/member_13131_14141.json` exists.

**Reverse:** `systemctl --user stop longjob-rankq-regrade-refit-fix0 longjob-rankq-regrade-refit-fix0-queued`, then
`git worktree remove /var/tmp/se-rankq-refit-wt`. Nothing on origin depends on this run.

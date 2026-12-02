**Severity:** LATENT · **Lane:** H_harness · **Epoch:** unassigned · **Atom:** `unminted`

# Two lanes built the GB time-convention steer, and the copy that did not land is still live in the shared tree (2026-12-02)

**What happened.** On 2 Dec, two lanes each built the director's time-convention steer in full:

- **A worker tick, in the shared tree.** It wrote `sim/settlement_time.py`,
  `tests/sim/test_gb_settlement_time_is_one_convention.py`,
  `docs/market_research/gb_settlement_time_convention_2026-12-02.md` and
  `docs/staging/SEAT_FINDING_GB_CLOCK_CHANGE_PATHS_THE_CONTROL_DOES_NOT_YET_REACH_2026-12-02.md`, and
  edited `simulation/hedged_settlement.py`, `simulation/settlement.py` and the steer's done file.
  The tick was killed at 14:03Z. Its work is preserved in salvage commit `6be3a34c1a`.
- **The seat-executor, in `/var/tmp/se-seat-executor`.** It built `sim/settlement_clock.py`. This is
  the version that landed, as `c99ccf892`.

**The hazard.** None of the first version is committed, and it still sits in the shared tree. Against
`origin/main`, the shared copies of `simulation/hedged_settlement.py` (32 lines) and
`simulation/settlement.py` (15 lines) carry the losing implementation. So do the steer's done file,
`sim/customer_state_layer.py` and `docs/institutional/reading_log.md`. Once the shared HEAD moves to
origin, a pathspec commit of any of these files reverts the landed fix. `surgical_land`'s stale-copy
refusal should catch it; a plain `git commit` will not.

**Wanted.**
1. Reconcile. The losing version's own finding lists paths its control did not reach: generated
   futures, Open-Meteo's repeated autumn hour, the company's own clock arithmetic, peak windows keyed
   to the period number, and AGWS revision duplicates. Compare that list with the landed
   continuation `gb-time-convention-remainder` and fold in what is missing.
2. Then set the eight shared-tree paths to origin's bytes, or delete them.

The class behind this is a tick killed before landing, whose work stays in the shared tree while
another lane redoes it. Its salvage went to a fork branch, but the working-tree copies were left in
place.

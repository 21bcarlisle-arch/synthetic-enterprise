**Severity:** RECORDED · **Lane:** W2_customer_generator · **Claim:** `delete-the-retired-dial-draw-after-the-cut-over-day-reading` (spent on rung-zero advisor work)

# The settlement selection, re-filed on the home stock of 26 Nov: the chooser beats the cull on its worst axis again (1.72)

**Why this was run.** On 2 Dec, the landing of the time-convention steer was refused by
`tests/tools/test_settlement_evidence_is_graded_only_against_the_world_it_was_measured_in.py`. The
test was **already red on origin/main 7627bbdb28**; I checked this in a clean worktree. The home
stock had moved to digest `6bbaf9bc65f762aa`, first seen on the 601887d76a book of 26-27 Nov, and
no evidence was filed for it. A landing selects this test only when it touches the settlement path,
so the red stayed latent until one did. The test's own instruction was to re-run the tool in this
world, file the result, and leave every tolerance and every existing entry alone. I did that.

**Measured.** I ran `python3 -m tools.settlement_per_axis_gain --seed 42` in the seat-executor
worktree at 7627bbdb28. Level digest `cdba75ebb9197b33`, homes `6bbaf9bc65f762aa`, 16 s wall clock.
The worktree carried the uncommitted clock-change fix to the settlement writers. The tool captures
candidates at the selection step, upstream of those writers, so the fix cannot move these numbers.

| | cull | chosen |
|---|---|---|
| candidates | 375 | 375 |
| settled | 269 | 248 |
| committed customer-years | 4995.24 | 4996.14 |
| worst-axis KS | 0.03649 (raw_infiltration_ach) | 0.02117 (customer_years) |
| JOINT KS | 0.04603 | 0.02248 |

Worst-axis ratio cull/chosen: **1.7237**. P1b **HOLDS**. Gain by axis: floor area 13.97, infiltration
3.79, fabric W/K 3.27, customer-years 0.16.

**Against the earlier worlds.** The ratio was 0.9465 on world D (3 Oct) and 0.9373 on cdba75 with
the old stock (4 Oct). Both were below parity. It is now back above parity, as on the September
worlds (1.553 and 1.66). The candidate list is about six times larger (375 against about 62). The
stock and the book size changed together, so **I cannot say which moved the ratio**. That would
need the old stock at the new size, which this tree cannot build.

**Filed** as the 2026-12-02 entry in `tools/settlement_per_axis_gain.py`. With it, `--check`
reproduces with no disagreements.

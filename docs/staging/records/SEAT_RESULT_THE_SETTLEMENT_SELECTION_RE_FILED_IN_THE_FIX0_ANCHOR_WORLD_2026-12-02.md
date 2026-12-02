**Severity:** RECORDED · **Lane:** W2_customer_generator · **Claim:** `fix0-2021-anchor-land-on-anchor10`

# The settlement selection, re-filed in the Fix-0 anchor's world: the numbers are the same, and only the world's name moved

**Why this was run.** The Fix-0 landing moves the 2021 level anchor from 7.733780 to 12.570731, and with
it `world_level_digest` from `cdba75ebb9197b33` to `3f5d1f61f355e9a3`.
`tests/tools/test_settlement_evidence_is_graded_only_against_the_world_it_was_measured_in.py` then
red on the landing's tree, because no evidence was filed in that world. The test was green at
`749c76d497`, after this morning's re-file. As the test instructs, I re-ran the tool and left every
existing entry and every tolerance alone.

**Measured.** I ran `python3 -m tools.settlement_per_axis_gain --seed 42` at `749c76d497` plus the anchor
(level `3f5d1f61f355e9a3`, homes `6bbaf9bc65f762aa`). Candidates were 375. Settled were 269 (cull)
and 248 (chosen). Committed customer-years were 4995.24 and 4996.14. Worst-axis KS was 0.03649
(infiltration) for the cull and 0.02117 (customer-years) for the chosen. The ratio is 1.7237, and
P1b HOLDS.

**Reading.** Every leg equals the `cdba75` entry filed this morning. That is what the structure
predicts: the home selection is drawn before departures, so the level anchor cannot reach it. The
entry is new because the evidence is keyed to its world, not because anything was re-measured into
a different answer.

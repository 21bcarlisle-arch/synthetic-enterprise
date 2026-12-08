# Pre-registration: will one day's draws after the map cut-over follow the shares?

**Severity:** RECORDED · **Lane:** A_strategy_governance · **Epoch:** unassigned · **Atom:** `unminted`

Written 1 Dec, before any draw under `maturity_map: on` has reached origin. This is the director's
done test for item 1 of
`docs/staging/advisor/DIRECTOR_RULING_THE_CUTOVER_IS_THE_FIRST_JOB_BY_FRIDAY_AND_EXPLAIN_THE_PROFIT_DROP_2026-12-01.md`:
"one day's draws show all five rows picked in proportion to their shares."

## Say what is counted first

- **A draw** is one record in `.work_items_shadow.jsonl`. The supervisor writes one per self-refill
  cycle, about every 30 minutes, so a day holds about 48.
- **The row picked** is `share_row()` of that record's `pick`.
- **The shares** are in `weekly_split` of `docs/direction/priority_order.yaml`: correctness 42,
  supplier 18, world 15, harness 15, knowledge 10.

## The prediction, from reading `next_item()` and not from running it

`next_item()` (D6) is deterministic. It chooses the row furthest below its share on items LANDED
this week, so the measure moves only when an item is closed `done`. It does not move when an item
is drawn. Nothing in the draw marks a picked item `chosen`, because the D5 claim is not built. So
between two landings, every cycle names the same item.

1. Over the first 24 hours with the map on, at least 60% of the draws name a single item.
2. At most 3 of the 5 rows are picked at all.
3. The row mix does not fit the shares: chi-square against the share table, p < 0.05.

If all three hold, the ruling's test is measuring the wrong thing. The shares are a target for
LANDED work, so they should be graded over landings across a week, not over draws across a day.
I would bring that to him as a proposal with a recommendation, and I would not change the test
myself. If (1) fails, the draw is already spreading picks through some mechanism I have not found,
and that mechanism has to be named before any landed-share result can be trusted.

## How it will be read

`python3 -m background.work_items --compare`, plus a count of `pick` by `share_row` over the records
dated after the cut-over commit reached origin. The result goes below this line, beside the
prediction, whichever way it comes out.

## Amendment by ruling, 2 Dec (written before the day's reading)

The director answered the for_the_director row `your-cut-over-done-test-one-day` on 2 Dec, 08:37 GMT:
"Agree on rolling week" (`docs/staging/advisor/done/DIRECTOR_RULING_THE_CUT_OVER_DONE_TEST_IS_DISTINCT_PICKS_AND_LANDINGS_PER_ROW_OVER_A_ROLLING_WEEK_2026-12-02.md`).
The done test is now this, and predictions 1-3 above stay as written, to be graded on the one day:

- **What is counted:** distinct items picked, and items landed (closed `done`), per share row. Never raw
  draws; those stay a footnote.
- **The window:** a rolling seven days. The first full window after the cut-over runs 1 Dec 11:59Z to
  8 Dec 11:59Z, so the test cannot pass by Friday 4 Dec. The one-day reading due today reports what it
  sees and says "cannot tell yet".
- **The bound:** each row's observed share of landings carries a Wilson 95% interval for the window's n.
  Pass means every row's target share lies inside its interval AND every row's observed share is above
  `weekly_split.floor` (5%). A window with too few landings for the intervals to exclude anything reads
  "cannot tell yet", never a pass.
- **Two windows out:** a row outside its bound in two consecutive windows is a finding about the picker or
  the shares, filed with a cause. The bound is never widened to fit.

## Result

### The one-day reading, 1 Dec 11:59Z to 2 Dec 11:59Z (graded 2 Dec, 13:30Z)

The cut-over commit `30f4aed5d2` reached origin at 11:58:08Z on 1 Dec. The window opens a minute
later. It is read from the shared tree's shadow log and item store, with one command that 8 Dec and
every week after will re-run:
`python3 -m background.work_items --window 2026-12-02T11:59:00Z --from 2026-12-01T11:59:00Z`
(omit `--from` for the rolling seven days).

| row | share | distinct picked | picked 95% | landed | landed 95% | target in? |
|---|---:|---:|---:|---:|---:|---|
| correctness | 42% | 1 | 2%-43% | 2 | 21%-94% | yes |
| supplier_feature | 18% | 8 | 57%-98% | 0 | 0%-56% | yes |
| harness | 15% | 0 | 0%-30% | 1 | 6%-79% | yes |
| world_feature | 15% | 0 | 0%-30% | 0 | 0%-56% | yes |
| knowledge | 10% | 0 | 0%-30% | 0 | 0%-56% | yes |

n: 9 distinct items picked, 3 landed. Floor 5%. **Verdict: cannot tell yet.** The window is one day,
not seven, and with 3 landings every interval holds its target, so none can exclude one. Rows with
zero distinct picks: harness, world_feature, knowledge (what blocks them is below and in the
stretch log). One more supplier atom step (b12) closed by leaving the map. It carries no close time,
so it is in no window; it is counted apart, not guessed in.

**The predictions, graded on the raw draws (the footnote measure they were written against):**

1. *At least 60% of draws name a single item:* **REFUTED.** The top item took 155 of 601 draws (26%),
   and 9 items shared the day. The mechanism that spreads picks is the one this prediction said had
   to be named: turns **park** the item they are handed (`work_items --park` with a revisit date).
   That removes it from eligibility, and the next draw takes the row's next item. 6 of the 8
   supplier atoms picked now read `parked`. So the spread is real but comes from parking, not from
   landing: it moves the pick within a row and never between rows.
2. *At most 3 of 5 rows picked:* **HELD.** 2 rows: supplier_feature 594 draws, correctness 7.
3. *The row mix does not fit the shares:* **HELD.** Chi-square 2,661 on 4 df against the share table
   of draws, p far below 0.05.

**What blocks the three zero-pick rows.** Step 3 always takes the single row furthest below its
share on items landed this week. Over the week to 2 Dec, 25 had landed: correctness 16 and harness
9, both above share. Supplier (18% short) leads world (15%) and knowledge (10%), so every draw goes
to supplier until a supplier item lands. Supplier items are atom steps, and an atom step that
closes by leaving the map is never counted as landed: `_refresh_derived` writes no `closed_at`. So
supplier cannot catch up and the other two rows are never reached. This is filed as
`docs/staging/SEAT_FINDING_AN_ATOM_STEP_THAT_CLOSES_BY_LEAVING_THE_MAP_NEVER_COUNTS_AS_LANDED_2026-12-02.md`.

**What this says about (c).** It does not argue for reverting the cut-over. The old dial draw had
no share measure at all. The defect is in how the new one counts a landing, and it can be fixed
there. The self-refill deletion (item (c)) goes ahead under its own continuation. The 8 Dec
window is the done test proper, and it cannot pass while map moves go uncounted. Fixing the finding
comes before that reading.

*Footnote, raw draws, never the measure:* 601 draws in the day, about one every 2.4 minutes, not the
48 the "say what is counted" section expected. Top picks: c32 155, b12 131, d27 124, ep1-clv 114, c4 37,
c34 19, c30 8, the retention-guard finding 7, c-supply-start 6.

### The first full window, 1 Dec 11:59Z to 8 Dec 11:59Z (graded 8 Dec, 12:10Z)

The done test proper (director's ruling of 2 Dec: distinct picks and landings per row, rolling
week, Wilson 95%). Run on the shared tree, as the one-day reading was, because its item store holds
closes not yet on origin:
`python3 -m background.work_items --window 2026-12-08T11:59:00Z --from 2026-12-01T11:59:00Z`

| row | share | distinct picked | picked 95% | landed | landed 95% | target in? |
|---|---:|---:|---:|---:|---:|---|
| correctness | 42% | 2 | 3%-33% | 9 | 42%-87% | NO |
| supplier_feature | 18% | 15 | 61%-94% | 0 | 0%-23% | yes |
| harness | 15% | 0 | 0%-18% | 4 | 13%-58% | yes |
| world_feature | 15% | 1 | 1%-26% | 0 | 0%-23% | yes |
| knowledge | 10% | 0 | 0%-18% | 0 | 0%-23% | yes |

n: 18 distinct items picked, 13 landed. Floor 5%. **Verdict: fail.** Correctness is OUTSIDE: 9 of
13 landings (69%) against a 42% share, and only 2 of 18 distinct picks (11%). Supplier_feature landed
0 for the second reading running. Zero distinct picks: harness, knowledge. One supplier atom step
(b12) is again done with no close time, so it is in no window. The same command on this worktree's
HEAD store reads 11 landed (correctness 8, harness 3) and the same verdict; the two extra closes
are in the shared tree's uncommitted item store.

**Why, read from the evidence, not assumed:**

1. *Supplier lands nothing because nothing can count as a supplier landing.* The 2 Dec finding was
   never fixed: no commit to `background/work_items.py` since `f1b536462f`, and a derived close
   still writes no `closed_at`. Its document was moved to `docs/staging/done/` in the shared tree
   at 13:19Z on 2 Dec, the same minute it was filed, as part of an uncommitted bulk staging sweep,
   and no work item was ever written for it. So the finding was closed by moving, not by work.
   Worse, its proposed fix would not have counted this week's one supplier step either: EP5 moved
   to level 2 on origin (`81dca03e97`) and its atom step still reads `parked`, because the step is
   the gap to level 3 and a derived close fires only when the atom leaves the map. A level move is
   not a landing under any version of the counter.
2. *Correctness is outside because what lands is not what is picked.* 2,844 of 3,983 draws (71%)
   went to supplier and 367 to correctness, all in the first hours of the week when the week's
   correctness landings read "0 of 0". Correctness then landed 9 items that the draw never handed
   out: findings closed by the lanes that file and fix them. The pick and the landings are two
   different processes and the shares govern only the first.

Both causes are one defect seen from two ends: the share row furthest below target is chosen on a
landing count that cannot move for the atom-step rows, so the draw parks within supplier forever
(15 distinct supplier picks, rotated by parks), while correctness lands outside the draw. Filed as
`docs/staging/SEAT_FINDING_THE_FIRST_FULL_CUT_OVER_WEEK_FAILS_BECAUSE_A_LEVEL_MOVE_IS_NOT_A_LANDING_2026-12-08.md`.
The bound is not widened.

*Footnote, raw draws, never the measure:* 3,983 draws in the week. By row: supplier_feature 2,844,
correctness 367, world_feature 135, none 637. Top picks: ep1-clv 1,792, c30 969, the
weather-to-price finding 367, c32 155, b3 135, b12 131, g15 127, d27 124, c4 37, ep5 29, ep4 28.

#### The re-read with level moves counted (prediction written 8 Dec, before the fix ran)

The fix: a rise in a live atom's `level_current` that was below its target, read from the map's
git history, is a landed step with `closed_at` at that commit's time; an atom that leaves the live
map while it still had a gap is a landed step dated the same way; a stored step closed by either
takes that date instead of none. Predicted for the same 1-8 Dec window, before running it:

1. Supplier_feature lands at least 1 (EP5 1 -> 2 at `81dca03e97`), probably 2 (b12 leaving the map
   on 2 Dec, if that commit is inside the window).
2. Correctness is no longer outside: 9 of about 15 landings has a Wilson interval holding 42%.
3. The verdict moves from fail to **cannot tell yet**, never to pass, because world_feature and
   knowledge still land 0 and a zero row's lower bound cannot sit above the 5% floor.

**The re-read (8 Dec, after the fix, same command, this branch's `work_items.py` over the shared
tree's store, shadow log and map history):**

| row | share | distinct picked | picked 95% | landed | landed 95% | target in? |
|---|---:|---:|---:|---:|---:|---|
| correctness | 42% | 2 | 3%-33% | 9 | 26%-66% | yes |
| supplier_feature | 18% | 15 | 61%-94% | 5 | 11%-47% | yes |
| harness | 15% | 0 | 0%-18% | 4 | 8%-42% | yes |
| world_feature | 15% | 1 | 1%-26% | 2 | 3%-30% | yes |
| knowledge | 10% | 0 | 0%-18% | 0 | 0%-16% | yes |

n: 18 distinct picked, 20 landed. **Verdict: cannot tell yet.** No undated close remains. The seven
landed steps, each a commit to the map: C30 0->1 (`d7bfbf6d1a`), D27 0->1 (`d5cf606525`), B12
closed at L2 (`7cb816c69e`, the 2 Dec finding's step, now dated), PB5 0->1 (`bb67501026`) and closed at
L2 (`8e0ec65f30`), G15 0->1 (`b8e7760f1b`), EP5 to 2 (`81dca03e97`).

Graded: (1) **held, and my count was low**: 5 supplier steps landed, not 1-2. I had looked only
at EP5 and B12; C30, D27 and G15 also moved and nothing counted them. (2) **held**: correctness
9 of 20, interval 26%-66% holds 42%. (3) **held**: cannot tell yet, not pass; knowledge lands 0,
and world_feature's lower bound (3%) is under the floor.

What it does NOT settle: the week's picks still went 15 of 18 to supplier, because the draw ran
all week on the old count. Whether the pick now spreads across rows is next week's reading
(8-15 Dec), the first window the draw itself sees level moves. Correctness still lands off the draw
(9 landed, 2 picked); that is the definition question the finding names, not this fix.

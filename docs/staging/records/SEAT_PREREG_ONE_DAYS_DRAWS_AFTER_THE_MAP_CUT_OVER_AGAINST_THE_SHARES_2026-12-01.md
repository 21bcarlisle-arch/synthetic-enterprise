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

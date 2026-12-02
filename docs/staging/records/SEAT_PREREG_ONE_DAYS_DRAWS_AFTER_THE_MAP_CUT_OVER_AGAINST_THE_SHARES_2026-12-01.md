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

(not yet measured)

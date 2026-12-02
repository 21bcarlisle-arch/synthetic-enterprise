**Severity:** LATENT · **Lane:** A_strategy_governance · **Epoch:** unassigned · **Atom:** `unminted`

# [DIRECTOR-RULING] The cut-over done test is distinct picks and landings per row, over a rolling week (2026-12-02)

**Type:** RULING, through the advisor channel. It answers `for_the_director` row `your-cut-over-done-test-one-day`. The director's words, from chat on Wed 2 Dec, 08:37 GMT, on the advisor's recommendation below:

> "Agree on rolling week"

## The question and the two recommendations

- **The machine's row.** The done test "one day's draws show all five rows picked in proportion to their shares" cannot pass as written. `next_item()` is deterministic between landings: in its first 1h45 after the cut-over (11:59–13:42Z, 1 Dec), 43 draws were all in the supplier row, and 36 of them were the same item. It recommended measuring "the day on distinct picks and landings per row", since draws measure the tick rate, not the division of work.
- **The advisor's challenge,** which he agreed. One day holds too few landings to test five shares. At about 20 landings, a 40/20/20/10/10 split is indistinguishable from chance. Measure over a **rolling week**, with the bound the count earns.

## The ruling

1. **The done test counts distinct picks and landings per row,** never draws.
2. **It runs over a rolling seven-day window,** reported daily or weekly as the Friday review prefers.
3. **Each row's observed share carries its bound** for the count in the window, for example a binomial or Wilson interval per row, or a chi-square test across the five. Pass means every row's share is consistent with its target within that bound, **and** every row is above its floor (`weekly_split.floor`).
4. **If a row sits outside its bound for two consecutive windows,** that is a finding about the picker or the shares, raised with a cause. It is not a reason to widen the bound.
5. **Close the `for_the_director` row** as answered, citing this ruling.

## Rules

- **Key the test to the property** (the work divides by the shares), not to today's counts.
- **Fail closed and say so:** a window with too few landings to test reports "cannot tell yet", not a pass.

— Director ruling, 2 Dec 2026, his words above; the drafting is the advisor's.

## Done

*Delivery seat, executor lane, 2 Dec.*

- Item 5: the `for_the_director` row `your-cut-over-done-test-one-day` is closed as answered, code
  `changed`, citing this ruling. Its commitment names the continuation
  `the-cut-over-one-day-reading-then-the-self-refill-deletion`, due 8 Dec.
- Items 1-4 and the rules are written into the done test in
  `docs/staging/records/SEAT_PREREG_ONE_DAYS_DRAWS_AFTER_THE_MAP_CUT_OVER_AGAINST_THE_SHARES_2026-12-01.md`
  (section "Amendment by ruling"), before the day's reading. The amendment counts distinct picks and
  landings per row over a rolling seven days. Each row carries a Wilson 95% bound and the floor check,
  a window too thin to test reads "cannot tell yet", and two consecutive windows out of bound make a
  finding. The first full window ends 8 Dec 11:59Z, so the cut-over's done test cannot pass by
  Friday 4 Dec. That follows from his choice, and it does not mean the cut-over has slipped.
- The continuation that does the reading is re-handed with the rolling-week test, so today's one-day
  reading is reported as "cannot tell yet" and the full grade follows on 8 Dec.

Decision: measurement changed

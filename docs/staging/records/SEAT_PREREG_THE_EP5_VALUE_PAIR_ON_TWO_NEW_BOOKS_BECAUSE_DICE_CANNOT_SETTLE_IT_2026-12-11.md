**Severity:** RECORDED · **Lane:** E_finance_treasury · **Epoch:** 2 · **Atom:** `EP5_settlement_true_ups` — Lane 0 delivery (claim `ep5-driver-lands-past-the-orphan-gate`)

**Knowledge:** settlement-timetable (`docs/market_research/elexon_settlement_run_timetable_verified.md`, "What was built")

# Pre-registration: the EP5 value pair on two new books (61101, 61102), dice 15151/16161, at 44b280ca01 (2026-12-11)

*Written and landed before either book starts. Neither book has produced any output while this is written.*

## 1. Why new books and not more dice on 61118 (a correction to the direction that queued this)

The direction asked for more seeds on the same code: "more seeds on the same code is the cheapest way to settle
whether the per-customer arm beats flat rules". **I measured that premise before queuing, and it does not hold.**
Probe: `/var/tmp/se-ep5-seeds-probe/probe.py`, on the after leg's own files.

| Seeds on book 61118 | Member − control | 95% interval | Width |
|---|---|---|---|
| 13131 alone | +4.673 | −1.223 to +10.440 | 11.66 |
| 14141 alone | +4.709 | −1.385 to +10.614 | 12.00 |
| both | +4.691 | −0.987 to +10.360 | 11.35 |

Each household's member − control correlates at **0.86** between the two dice (591 households). The second die
narrowed the interval by only about 4%. The interval comes from which households are in the book, not from the
churn dice. With a correlation of 0.86, even unlimited dice on 61118 only narrow the width to about √0.86 of one
die's, roughly 10.9. A four-die run lasting 19 hours would still return "cannot tell". So the run that can answer
the question draws new households. EP17 authorises books 61101–61118
(`tools/book_seed_authorisation.py`). `noise_floor` needs at least two dice per book, so each book runs with two.

## 2. The run

- Code: `44b280ca01`, the commit that lands `tools/ep5_value_pair.py`. Each book runs in a clean worktree detached
  there. The pin is the empty diff, written by `--write-pin`. `PRIOR_TERM_MARGIN_AT_PUBLISHED_RUNS` is at its
  default, True, so no `--phase2b` flag is passed.
- Two `launch_long_job` jobs, queued serially behind the current queue:
  - `ep5-pair-book-61101`: `--book 61101 --seeds 15151 16161`, output in `/var/tmp/se-ep5-books/b61101/`,
    done-file `/var/tmp/se-ep5-books/b61101/pair_done.txt`.
  - `ep5-pair-book-61102`: the same, with 61102.
- About 560 minutes each, from the after leg's 33,431 s. Peak about 10.5 GB, from its launch record.
- **Not pooled with 61118.** That reading was produced at `f429381e26`. This code differs from it by EP4 B2 (a plan
  holds only the debt it covers), the feed defaulting on, and every landing between the two. A pooled figure
  would mix two variables, so 61118 is reported beside these books only for description.

## 3. The measure, defined before it is read

This is the before leg's §2 measure
(`SEAT_PREREG_THE_EP5_VALUE_PAIR_AT_F429381E26_2026-12-08.md`), applied per book: Σ over households of (value-arm net −
control-arm net) over both dice, divided by the control arm's household-years over both dice. **Pooled over the
two books**, the numerator and denominator are each summed over both books. The interval comes from 2,000
resamples of households, drawn within each book (stratified), with seed 20261117. The grader is
`/var/tmp/se-ep5-books/grade.py`. Run on the after leg's files, it reproduces +4.697 and a width of 11.35.

## 4. Predictions

**P1. Each book's member − control is positive, with a point estimate between £0 and +£12 per household-year.**
Earlier readings were +4.69 (61118, `f429381e26`), +5.93 (61118, an older world) and +6.50 (the default book). The
spread between books is unmeasured, so the range is wide on purpose. *Refuted by:* either book at ≤ 0 or > +12.

**P2. The pooled point estimate is between +£2 and +£9.** *Refuted by:* a value outside that range.

**P3. The pooled 95% width is between £6 and £10.** This follows from §1: if household draw dominates, two
independent books narrow the interval by about √2 from roughly 11.5, giving about 8. *Refuted by:* a width above
£10, which would mean something other than the book's households carries the spread, or below £6.

**Whether the pooled interval excludes zero: I cannot predict it.** With a centre near +4.5 and a half-width
near 4, it sits on the edge. I put it at even odds and do not grade it.

**P4. Within each book, the per-household member − control correlates at ≥ 0.7 between the two dice.** This
replicates §1's 0.86 on new households. *Refuted by:* < 0.7 on either book. That would make dice worth more than
§1 says, and §1's correction would be wrong for those books.

## 5. What each result changes

- **Pooled interval excludes zero, above.** The per-customer arm beats flat rules at that bound on these books,
  at this code. The thesis reading moves from "cannot tell" to a signed figure, published with its bound.
- **It straddles zero, and P3 holds.** Add books, not dice: 61103–61106 next. Four books give a width of about
  5.7.
- **P3 or P4 is refuted.** The variance model in §1 is wrong. Re-measure it before queuing anything more.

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

## 6. Added 2026-12-11 21:50 UTC: is the arm's gain a dropped premium? The split on 61118, and a prediction for these books

*Claim `ep5-is-the-arm-gain-a-dropped-premium`. Written while `/var/tmp/se-ep5-books/b61101/default/` holds only
`spec.json` (book 61101 started at 16:41 UTC). Neither book has read out. §1–§5 above are unchanged.*

**The question.** `2262061cd` proved that on a renewal the arm prices, writer 1's portfolio premium and writer 2's
margin surcharge reach no price. If the control charged them and the arm did not, part of member − control could be
a cost the arm skipped rather than something it inferred. The thesis allows only the second.

**What the after leg carries, and what it does not.** `margin_feedback_log` is copied per arm (`tools/ep5_value_pair.py`
`arm_keep`). On each writer-2 row, the span `unit_rate_original → before` is writer 1's move, `before → after` is
writer 2's, and `after → contracted` on the control is writer 3's £5.00. So writers 1 and 2 are both readable on
every surcharged renewal. **Writer 1 on the renewals writer 2 did not touch is NOT in the artefact.** The field
`tools/ep5_value_pair.py` must copy is phase2b's `rate_decomposition_log`, taken from the control (`current`) arm. It
holds every writer's component per renewal in one span, so one field answers this question book-wide. The artefact
also carries no per-term volume. Volume below is a proxy: the next term's revenue over its contracted rate, or
otherwise the prior term's revenue over the rate the term entered with. It is labelled as a proxy.

**The split on 61118 (after leg, `f429381e26` + feed).** Script `/var/tmp/se-ep5-premium-split/split2.py`, output
`split2.out` beside it. The measure is §3's, with 2,000 household resamples and seed 20261117.

| Part | Households | Member − control, £/hh-yr | 95% |
|---|---|---|---|
| One: households with a control renewal that carried writer 2 (27 renewals over the two dice, writer 1 on the same row) | 13 | **+1.055** | +0.156 to +2.341 |
| Two: everything else | 578 | **+3.636** | −1.978 to +9.123 |
| Total | 591 | +4.691 | −0.987 to +10.360 |

**Part one is not a dropped premium.** On those 27 renewals the arm's contracted rate was **above** the control's on
18. Mostly these were 2023 crisis-era gas renewals, where the arm charged £105–£180/MWh against the control's
£64–£74: the control's strike sat under the term's cost, and the arm priced from that cost. The arm was lower on 6
(the 2017–18 electricity renewals: SYN-2016-147, -418, -243). Those households' member − control is mostly
**negative** (−£18 to −£113 per die). On 3, the arm had no price in its logs. PROS-2017-0318 alone gives +£2,136
and +£2,143, which is +£0.51/hh-yr of part one, and its 2024 renewal has no arm price. Its gain arises earlier in its
life, not at the surcharged renewal.

**Size of what the control charged, and its sign.** The control's writer 1 + writer 2 take on the 27 renewals, at
the proxy volume, is £7,446, or **+£0.89/hh-yr** (£1.16 with writer 3). Treat it as an upper estimate, because it
assumes a full term's volume and some of these accounts left early. That money sits **inside the control's net**.
At first order, an arm that does not charge it *lowers* member − control. A dropped premium can flatter the arm
only through retention, by keeping customers the premium would have pushed away. Where the arm really did price
under the control here, the households lost money for the arm. **On 61118 the dropped-premium part is not material
in the flattering direction.** No K8 finding is filed. The design question (what a renewal price must recover)
stays open, without evidence that it biases this measure.

**GAP: writer 1 in part two is not measured.** The spans above show writer 1 moving the control by −£1.83 to
+£8.70/MWh. That is −1.4% to +15% of the entering rate, with 2023 gas at the +15% clamp. It applies portfolio-wide, so most of part two's control
renewals carry a version of it. At first order its sign is again against the arm whenever the premium is positive.
Its retention route is unmeasured until `rate_decomposition_log` is copied. Handed on (§6 hand-off below), not
built here: the books are pinned at `44b280ca01`, and a copy added now would reach neither of them.
*Added 2026-12-11, after this section, before either book read out:* `arm_keep` now copies
`rate_decomposition_log` per arm (every component, with customer, account, commodity, term start, original and
contracted rate). It reaches pair runs launched from a base that carries it, not 61101/61102 (both running at
`44b280ca01`). Predictions D1-D5 are unchanged.

**Predictions for books 61101 and 61102.** The same script runs on each book's own files, with no change except
the paths. Each prediction is per book, over its two dice.

- **D1.** The control has at most 60 renewals with writer 2 across the two dice, and the households carrying them
  are at most 5% of the book (61118: 27 renewals, 13 of 591 households). *Refuted by:* either bound exceeded on
  either book.
- **D2.** Part one is between −£2 and +£3/hh-yr. *Refuted by:* outside that range on either book.
- **D3.** Where the arm priced a control-surcharged renewal, it priced it **above** the control on at least 40% of
  them (61118: 18 of 24). *Refuted by:* below 40% on either book. That would mean the arm mostly undercut the
  surcharged control there, and the dropped-premium reading gains ground.
- **D4.** The control's writer 1 + 2 take on those renewals, estimated the same way, is between £0 and £2/hh-yr.
  *Refuted by:* above £2.
- **D5.** Part one is less than half of member − control on any book where member − control is above +£2.
  *Refuted by:* half or more.

**What a refutation changes.** If D3 or D5 is refuted, the dropped-premium route is live on that book. Then file it
with a K8 page on what a renewal price must recover, before a positive pooled result in §5 is published as a
"beat". If both hold, a beat on these books does not rest on the 27-renewal class.

**Relaunched after the 09:31Z restart (2026-12-12, delivery lane).** Book 61102 (`ep5-pair-book-61102`, 44b280ca01): its first launch died in the 09:31:46Z guest restart on 2026-12-12 before writing its artefact, so nothing was read from it. It was relaunched between 12:51Z and 12:58Z through `background.launch_long_job` (delivery lane, `relaunch-the-supplier-readings-the-0931-restart-killed`) at the same sha, command and artefact. **The relaunch is the first reading, not a second look at an answer**; the predictions above stand unedited. It had reached 2021-09 on its first die; `b61102/default` held only `spec.json`, so the pair restarts whole. The worktree's pin still reads the empty diff. Book 61101 finished before the restart and is untouched. Old log kept at `/var/tmp/longjob-ep5-pair-book-61102.killed-0931.log`.

**Severity:** RECORDED · **Lane:** E_finance_treasury · **Epoch:** 2 · **Atom:** `EP5_settlement_true_ups` — Lane 0 delivery (claim `EP5_step3_grade_the_booked_run_predictions`)

**Knowledge:** settlement-timetable (`docs/market_research/elexon_settlement_run_timetable_verified.md`)

# Graded: the EP5 value pair at f429381e26. The identities hold, the value arm reads +£4.70, and the size of the booked gap comes in below the predicted range on 4 of 6 books (2026-12-11)

These predictions were registered before any book carried EP5:
`docs/staging/records/SEAT_PREREG_THE_EP5_VALUE_PAIR_AT_F429381E26_2026-12-08.md` (717d9b6f49), and
steps 2/3 in `docs/staging/done/SEAT_FINDING_EP5_THE_CLOSE_BOOKS_THE_PUBLISHED_SETTLEMENT_RUN_AND_THE_PER_CUSTOMER_ARM_STILL_READS_RF_2026-12-08.md`.

**The run.** `/var/tmp/se-valuepair-EP5/default/{member,control}_13131_14141.json`. Done-file written 10 Dec 23:42.
`producing_commit` is f429381e26 on both seeds, and `git merge-base --is-ancestor bbd08da3f5 f429381e26`
is true, so this book carries EP5 step 3. Book seed 61118 and dice 13131/14141 on both seeds. Control
household-years: 4,164 and 4,175. The scorer is `/var/tmp/se-ep5-grade/grade.py`, and its output
is in `grade.out` beside it.

## The value pair (prereg s.2 measure: pooled over the two seeds, divided by the control's pooled household-years; 2,000 household resamples, seed 20261117)

| Measure | Point, GBP / household-year | 95% interval | Per seed (13131, 14141) | Prediction | Grade |
|---|---|---|---|---|---|
| Member − control (value arm − flat rules) | **+4.70** | −1.02 to +10.50 (90%: −0.20 to +9.43) | +4.67, +4.72 | P-V1: positive, +2 to +10, interval may reach zero | **Holds** |
| Member − level | **+0.67** | −2.28 to +3.53 | +0.17, +1.16 | P-V2: −3 to +6, interval straddles zero | **Holds** |

The two seeds agree closely on P-V1, but the interval still reaches zero. That makes three readings under
this policy: +5.93 (book 61118 at 870201d1e7), +6.50 (default book at 566af83888) and +4.70 here. None of
the three can state a sign at 95% on its own. **P-V3** (EP5 step 3 adds £0 to either measure) cannot be
graded from this run, as the prereg said. This is the **before leg**: the in-loop prior-term margin
still reads RF (`run_phase2b.py:6555`). The after leg belongs to `ep5-in-loop-feed-build`. Its filed
prediction is |after − before| < £1 per household-year on member − control, read against +4.70 above.

## EP5 step 2 / step 3, for each arm's book (close 2025-06-08, 114 months, 15 of them unsettled)

"Gap" is `settlement_position.booked_cost_gbp` minus the records' electricity cost. The percentage is that
gap over the records' cost in the 15 unsettled months (`provisional_cost_gbp`).

| Arm, seed | Gap GBP | Gap / unsettled | S2-c residual | S3-a residual | S3-c residual | S3-d EP1 total move | EV move |
|---|---|---|---|---|---|---|---|
| flat, 13131 | +126.04 | +0.163% | +0.01 | +0.01 | −0.01 | −0.168% | −0.196% |
| flat, 14141 | +476.55 | +0.595% | −0.03 | −0.03 | +0.03 | −0.935% | −0.724% |
| value, 13131 | +99.94 | +0.131% | −0.03 | −0.02 | +0.02 | −0.114% | −0.138% |
| value, 14141 | +432.09 | +0.562% | −0.04 | −0.04 | +0.04 | −0.675% | −0.599% |
| level, 13131 | +104.97 | +0.140% | −0.01 | −0.02 | +0.02 | −0.130% | −0.157% |
| level, 14141 | +89.82 | +0.119% | +0.01 | +0.01 | −0.01 | −0.132% | −0.142% |

- **S2-a: sign holds; size refuted.** All 6 gaps are positive. Only 2 of 6 fall inside +0.2% to +1.5%. The
  other 4 fall between +0.12% and +0.16%, below the range. The mean over the six is +0.29%, against the
  "about +0.7%" filed. The prediction was scaled from the 856758c1e9 default-book reads. This is
  book 61118 at a later commit.
  **I cannot yet say why** the same seed (14141) gives +0.60% on the flat book and +0.12% on the level
  book. The gap is not concentrated: about 265 accounts carry a non-zero true-up on every book, and none
  carries more than £18. The sidecar keeps the records' cost by month but not the booked cost by month,
  so this run cannot say which unsettled months differ. The one-variable check is to keep booked-by-month
  in the driver's `ep5` block on the next pair and difference the two 14141 books month by month.
- **S2-b (every RF month books exactly its records' cost): not graded.** No booked cost by month is kept.
  The whole-run identity below cannot tell an RF month that moved from a provisional month that moved
  the opposite way.
- **S2-c: holds.** Ledger wholesale cost − (records' electricity + gas) − gap is within £0.04 on every book.
  The ledger moves by the gap and by nothing else.
- **S3-a: holds.** This is an identity: the sum of `settlement_true_up_by_customer` equals the gap to within
  £0.04, against a tolerance of £1.
- **S3-b: sign holds; size follows S2-a**, so the same 4 of 6 fall below the range.
- **S3-c: holds.** The cost-to-serve portfolio margin falls by the gap to within £0.04, against
  `without_settlement_runs`.
- **S3-d: holds on all 6.** EP1's portfolio total moves by less than 1%, downward, which is the direction
  the cost rise implies. The largest move is −0.935% (flat, 14141): a £477 gap moves EP1 by £884, so the
  valuation roughly doubles the gap. That is close to the bound. A book whose gap reaches the filed +0.7%
  would probably break it. **This is a prediction for the next book:** if any book's gap/unsettled
  reaches ≥ +0.7%, its EP1 move will be ≥ 1%.

## The one-account 2022 table the finding still owes: the kept figures do not allow it

The sidecar keeps per-account true-up totals and the book's electricity cost by month. It does not keep
any account's cost by month, or the meter-read log. At this close (2025-06-08), every 2022 month is on
RF, so its booked cost equals its RF cost by construction. A 2022 table of RF against booked-run cost
needs reads made *as at* dates inside 2022–2023, and those exist only inside a run. The table therefore
stays owed. It goes with the driver change above: keep one account's monthly records and the
revision log in the `ep5` block. It is not reconstructed here from figures this run did not keep.

## Disposition

- The step-3 grade is done. The identities (S2-c, S3-a, S3-c) hold to £0.04. The direction claims hold. The
  magnitude claim (S2-a/S3-b range) is refuted on 4 of 6 books, and its cause is not yet attributable.
- **EP5 stays at level 2.** The finding wrote that level 3 waits on this grade. I hold it there for two
  reasons. First, renewal decisions still read RF (item 3), so EP5 does not yet do what its title says
  in the loop. Second, S2-b could not be graded. Level 3 waits on two things: the after leg, and a pair
  whose driver keeps booked cost by month. The after leg (`longjob-ep5-value-pair-after-feed`) has been
  running since 10 Dec 23:58 and writes to `/var/tmp/se-valuepair-EP5-after/`. It uses the same driver
  shape, so it will grade the |after − before| < £1 prediction against +4.70. It will not keep booked
  cost by month either, so S2-b, the S2-a attribution and the 2022 table need the driver change named
  above on a later pair. It is not changed under a running job.

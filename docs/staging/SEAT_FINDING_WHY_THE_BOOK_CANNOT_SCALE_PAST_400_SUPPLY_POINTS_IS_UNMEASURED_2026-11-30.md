**Severity:** LATENT · **Lane:** H_harness · **Epoch:** unassigned · **Atom:** `unminted`

# Why the book cannot scale past 400 supply points has never been measured

Filed by the worker tick on 30 Nov 2026 as the commitment of `for_the_director` row
`your-20-oct-stop-rule-fired-production`. The director answered on 29 Nov 19:02 GMT
(`docs/staging/advisor/done/DIRECTOR_RULING_DEBT_CONCENTRATES_DD_COMPLAINTS_AT_002_AND_FIND_OUT_WHY_WE_CANNOT_SCALE_2026-11-29.md` §4): the revert to 400 supply points stands for now, but he does not accept "we can't scale"
as an outcome. His words: "I don't like the fact we can't scale higher. The question is why not. Even
if we agree to scale down again for now. We should be more curious and less accepting of failure."

**Ranked high.** It gates the thesis test's sample size. The 15 Nov sizing said separating a £3 per
household-year effect needs about 3,000 households, and the book holds about 400 supply points.

## The learning-loop entry he asked for

**A capacity limit was treated as a fact rather than a question.** The 6,008 MB allowance was handled
as a wall to fit under (revert, re-budget), and nobody asked why a run needs about 1 MB per
customer-year. This goes in the weekly balance review for the week of 30 Nov as a harness item ranked
high. The earlier lead is
`docs/staging/done/SEAT_FINDING_THE_TERM_LOOPS_MEMORY_THAT_SCALES_WITH_ACCOUNTS_IN_THE_BOOK_2026-10-07.md`.
It found whole-window fabric traces built per premise, and named a 1.35 MB per settled
customer-year slope as "a lead and has not been measured". That slope is still unmeasured.

## Done means (his five asks, in order)

1. **Measure memory per unit of work at origin, with a heap profile:** per customer-year, per supply
   point and per settlement half-hour. Name the three largest holders, and say whether each is
   necessary or accidental.
2. **State the scaling law** in households and in years (linear, worse or flat), and the ceiling it
   implies on Skynet's memory, beside what the thesis needs (about 3,000 households).
3. **Design for memory that is roughly flat in book size.** Stream settlement and billing outputs
   to disk, process the book in cohorts, keep aggregates where the readers allow, and shard across
   processes if needed. State the cost and a target (3,000 or 10,000 households).
4. **K8 and research first.** A short, grounded page on how comparable simulation and settlement
   systems handle scale (streaming, columnar stores on disk, chunked processing).
5. The row's own proposal (attribute the 300-500 MB gained since the 25 Oct curve, bisect, then R8
   streaming or R6 index-once) is folded into step 1. It is not a separate track.

## The 1,000 cy traced point was stopped at 13:18Z on 30 Nov, unreturned (worker tick)

`longjob-heap-holders-1000.service` had run 484 min against 120 declared (4.0x). It had returned
nothing: `/var/tmp/se-heap-out/s1000/` held only its stderr. It was at 100% CPU, so it was slow
under tracemalloc, not hung. The sim-runner had deferred every cycle since 12:33Z by yielding to it
and the 2,000 point. That held the publish wedge open after its cause (the gas no-repeat row) was
fixed in 2dcf6b7097. Publishing is priority zero by ruling, so the smaller and more overrun point was
stopped with `launch_long_job.stop`. The 2,000 point still runs. No reading from the 1,000 point
exists, so the pre-registration stands unanswered for that point.

Relaunch once a book has published, with a duration declared from this run (more than 484 min):
`python3 -m tools.settlement_ceiling_probe --budgets 1000 --force --heap --scratch
/var/tmp/se-heap-out/s1000 --json /var/tmp/se-heap-out/point_1000.json`, through
`background.launch_long_job`.

## Ask 1, answered for the in-loop holders (9 Dec, delivery seat)

The no-tracer census returned at 40, 80 and 400 founders. Read
`docs/staging/records/SEAT_PREREG_THE_HEAP_HOLDERS_OF_THE_BOOK_AND_ITS_SCALING_LAW_2026-11-30.md`,
its census section. The three largest holders in the loop at 400 founders:

1. **The whole-window fabric traces** (`fabric_series_by_customer`): 1,430 MB, linear at about
   3.5 MB per founder. This is **accidental**. A premise needs its trace built whole, because the
   thermal state and the prior-year bill chain run across years. It does not need the trace on the
   heap for the whole run, since settlement reads one day at a time.
2. **The settled records** (`all_records`, a RecordTable): 254 MB in the loop, 664 MB at return.
   These are **necessary** while phase 4c reads them.
3. **The treasury drawdown path**: 151 MB in the loop, 274 MB at return, as 5.7 M small objects.
   This is **probably accidental** in its form (a candidate for columns). Not yet read.

Flat in book size: the tariff indexes (215 MB), the weather world (208 MB) and the siting cache
(141 MB). The 5.49 GB peak is a transient spike about 1.9 GB above the steady loop, reached between
the first two in-loop censuses. It is **not yet named**, and it is the next question after holder 1.

Holder 1's fix is built, with the spill default OFF (`simulation/fabric_demand_path.py`,
`spill_series`), and is held at the gate. Its landing is refused by
`test_every_settling_domestic_premise_reads_a_complete_stored_cell`, which is red on clean origin/main:
19 premises sit off the weather store. That break existed before the spill and is not caused by it.
The 40-founder off/on pair (`/var/tmp/se-spill-pair/f40_{off,on}.json`, prereg P14-P17) runs from
the built tree. The spill turns on only if the pair returns identical digests.

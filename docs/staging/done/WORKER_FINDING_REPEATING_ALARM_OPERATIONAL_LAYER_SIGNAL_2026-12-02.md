**Severity:** LATENT · **Lane:** H_harness · **Epoch:** unassigned · **Atom:** `unminted`

# [OPERATIONAL LAYER RED] The independent-cadence operational-layer signal (`pytest -m operational`, deselected from the content publish gate so it can never wedge the live site) has

<!-- counts:begin -->
**Filed automatically by `background/alarm_repetition.py`, not by a person.** This condition
has been **observed to hold on 1 separate day(s)**, on **2026-12-02**, and **1 member(s)** of
the family `operational_layer_signal` have fired. Both counts are DERIVED from this document's
own dated lines every time the alarm fires again, so they age with the document rather than
with its first firing.

Separately, the observer that last filed reported **3 consecutive firing(s) without a state
change**, over **2.1h**. That is `notify()`'s streak counter, which resets; it is not a total
and does not combine with the two counts above.
<!-- counts:end -->

## The alarm, verbatim

```
[OPERATIONAL LAYER RED] The independent-cadence operational-layer signal (`pytest -m operational`, deselected from the content publish gate so it can never wedge the live site) has been RED for 4 consecutive check(s) (rc=1). This does NOT affect the published site/report -- it is a daemon-lifecycle test regression. Failing tests:
FAILED tests/system/test_join_customer_lifecycle.py::test_the_customer_lifecycle_join_conducts
FAILED tests/system/test_join_cut_mutation.py::test_every_chain_passes_uncut
FAILED tests/system/test_join_cut_mutation.py::test_lifecycle_fires_when_departure_debt_is_deleted
```

## What is known without diagnosing anything

- Signature: `operational_layer_signal` — the alarm text with elapsed times, counters, hashes and timestamps
  normalised away, so this is the same CONDITION recurring, not the same string.
- First seen in this episode: 2026-12-02T13:58:52+00:00
- Repeats before escalation: 3 (threshold `ESCALATE_AFTER_REPEATS` = 3, applied by `notify()`)
- Paging for this signature is now SUPPRESSED. It resumes automatically the moment the
  underlying state changes — including when it clears.

## What this document is asking for

The repetition is the finding. Something is failing the same way on a loop and nothing is
converging on it, which is the shape the director named as "a symptom, not an event". Draw
this, diagnose the condition named above, and either fix it or record why the alarm is wrong.

Archive to `docs/staging/done/` when the condition is resolved. While this document is live
-- here or in `in_progress/` -- a continuing condition APPENDS a dated line below rather than
filing a second document (2026-08-24). A condition that returns AFTER this has been archived
files a fresh document, because that is a new episode and an R3 two-strike signal.

A REPEATING FAILURE IS ONE OF THE THREE TRIGGERS FOR THE END-TO-END CHECK (director,
2026-10-04): before fixing the instance, write the section below -- the loop may be the world,
the maths, the canon or the frame, not the code that is alarming.

## End-to-end check

The alarm names it a daemon-lifecycle regression. It was not: all three failures are JOIN tests
(`join_report_only`), and every `operational`-marked test passed (1,206). They failed with one message:
`served 19.958333 days to departure, expected 20`. That is twenty days less one hour.

Explanations, ranked by evidence:

1. **The test encoded the old convention (holds).** `tests/system/chains.py` turned period records
   into days by dividing by a fixed 48. The lifecycle window (2023-03-01 + 40 days) spans 26 Mar 2023,
   which has 46 periods. The red first appears at 13:58 on 2 Dec, the hour the director's
   time-convention steer made `simulation/settlement.py` walk the day's own periods: in the shared
   tree first, then in the seat-executor's landing. The world became right and the test stayed wrong.
2. Settlement losing a real hour: refuted. 958 = 19 x 48 + 46, which is exactly the spring day.
3. A daemon or capability defect: refuted. No `operational` test failed.

No concern for the director. This is a factual fix, keyed to the property: records to departure
equal the sum of each day's own GB period count, taken from the tz database alone so the test shares
no code with the path it checks.

## Still live

## Instances seen
- `the independent-cadence operational-layer signal (`pytest -m operational`, deselected from the content publish gate so i` (first seen 2026-12-02)

## Re-asked
- **2026-12-02** — re-asked: **still_holds**. observed 2026-12-02, within the 3-day bar.

## Done

2 Dec 2026, worker tick. `tests/system/chains.py::assert_lifecycle_join` now expects
`sum(_gb_periods_on(d))` records over the days before departure, and a separate day count. The three
tests pass on the corrected settlement. **Mutation:** with the fixed test copied onto HEAD bd144a3723's
48-every-day settlement, it fails `served 960 periods to departure, expected 958 over 20 days`. It
therefore lands after the seat-executor's settlement fix, never before it. Whole signal selection:
the only reds were these three.

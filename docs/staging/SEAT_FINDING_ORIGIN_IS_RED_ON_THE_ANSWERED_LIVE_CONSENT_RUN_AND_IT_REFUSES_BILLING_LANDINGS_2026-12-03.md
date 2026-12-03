**Severity:** BLOCKING · **Lane:** C_customer_ops · **Epoch:** 2 · **Atom:** `EP4_collections_journey`

# Origin is red on the answered live Consent run, and it refuses every landing that selects tests/company/billing (3 Dec 2026)

## What was seen

On `origin/main` at `ca45564141`, with no `company/` change but a comment, these two fail
(run 3 Dec, 7 min, in a fresh worktree off origin):

- `tests/company/billing/test_collections_journey.py::test_the_world_counts_every_consent_offer_the_company_made`
  -- `assert made`: "no live Consent offer -- the count's agreement is untested" (0 offers).
- `tests/company/billing/test_collections_journey.py::test_an_answered_live_run_decides_the_consent_offer_both_ways`
  -- in the landing log its traceback ends in `LiveLedgerWriteUnderTest` from
  `gap_metric.write_gap_entry`: the `answered_live_run` fixture's `run_phase2b.main` writes the
  live `docs/observability/coupled_gap_ledger.json` from inside a test process.

## What it cost

The D48 Q1 landing (`d48-split-smart-meters-by-mode-q1`) died on this gate at 10:49-11:06Z
(`/var/tmp/longjob-land-se-seat-executor-1796294448.log`) and its tree was reset, losing the work;
it was recovered from the session transcript and re-landed without its `company/billing` comment
hunk so the selection would not pick these tests.

## Not yet established

Which commit turned them red. The 23 Nov window (`017382851e`) made them non-vacuous; something since
has either stopped the answered window producing a live Consent offer, or made the run reach the
gap-ledger writer, or both (they may be one cause: a run that raises before its journeys advance
makes no offer). I cannot yet say which.

## Done means

Both tests green on origin, with the cause named, and the fixture writing no live ledger.

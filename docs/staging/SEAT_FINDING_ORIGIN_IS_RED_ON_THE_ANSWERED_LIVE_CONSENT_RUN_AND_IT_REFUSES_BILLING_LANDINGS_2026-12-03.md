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

## Established (bisect, 3 Dec, fresh worktree)

Both tests share one cause: the `answered_live_run` fixture. `git bisect run` over
`95cec7822b` (both XPASSed 25 Nov) .. `origin/main` (466 commits, 9 steps, probe =
`test_the_world_counts_every_consent_offer_the_company_made`) names **`311939bb7e`** (27 Nov),
the commit that applied the director's 20 Oct stop rule: production went back to 400 supply points
and `SETTLEMENT_CUSTOMER_YEAR_BUDGET` to 5,000. Trace: 04d5e99929 bad, bbc9c1a8ef good,
4e3d2960c6 good, eb745f1f45 bad, 8aef9b8e01 bad, 637c051d24 bad, 70f8e47c54 bad,
dc26beb20d good, 311939bb7e bad. Its parent `dc26beb20d` passes.

So no one removed the offer on purpose. The book changed: a different drawn population, and
in its 2017 answered window no household reaches the Consent rung while still supplied. The
assertion was right to go red rather than pass vacuously.

The `LiveLedgerWriteUnderTest` traceback is NOT a failure cause. `run_phase2b` catches it in its
fail-safe triad block and prints it, so it shows up in captured stderr next to the real assertion.
Both module fixtures now pass a scratch `gap_ledger_path`, so the noise is gone and no test run
aims at the live ledger.

## Formerly not established

Which commit turned them red. The 23 Nov window (`017382851e`) made them non-vacuous; something since
has either stopped the answered window producing a live Consent offer, or made the run reach the
gap-ledger writer, or both (they may be one cause: a run that raises before its journeys advance
makes no offer). I cannot yet say which.

## Done means

Both tests green on origin, with the cause named, and the fixture writing no live ledger.

## Resolved (3 Dec, 16:40Z): no window holds an offer, so the two controls are held strict-xfail

**The cause is `311939bb7e`.** The window probe (`/tmp/consent-bisect/window_probe.py`, run off
origin at the `high` plan-answer row with a scratch ledger) read the answered run to four ends:

| `report_end` | Consent-rung decisions | live offers | wall clock |
|---|---|---|---|
| 2017-12-31 | 6 | 0 | ~7 min |
| 2018-12-31 | 11 | 0 | |
| 2019-12-31 | 21 | 0 | 19.7 min |
| 2020-12-31 | 26 | 0 | 27.2 min |

The 26 withholds by 2020: 14 had no arrangement answered on that debt, 8 households had left,
and 4 left the S&RP questions unanswered. Every one is a lawful withhold. The world's S&RP answers
are fixed per household by its vulnerability state, and they are not ours to tune to make a test
bite. Going back to the household book is ruled out by the stop rule itself: that book ran
production over its memory allowance. So no window we can afford holds an offer on this book.

**What changed in the test file:**
- Both answered fixtures pass a scratch `gap_ledger_path`, so no test run aims at the live ledger.
- The two controls that need an offer are back to the file's own 23 Nov precedent: strict
  `xfail(raises=AssertionError)`, with both assertions whole. An offer in the window makes them
  XPASS, which is red. A crash is not swallowed. The comment beside `ANSWERED_WINDOW_END` says why the
  window emptied.
- The leaver guard (`test_every_live_consent_offer_goes_to_an_account_still_supplied`) still
  bites in 2017 (ACC-SYN-2016-276) and passes.

On origin `fdbee10c68` plus this file, the three answered tests read 1 passed and 2 xfailed in 7.5 min.

**What is now untested live:** whether the world's concealing count agrees with the desk's offers
on a real run. The gate deciding both ways still has stub-world tests
(`test_the_consent_offer_is_made_only_on_a_positive_suitability_finding`,
`..._waits_on_an_arrangement_offer_the_household_answered`). If the household book returns, the
marks turn red and come off.

**Seen alongside, not touched:**
- The shared tree deletes `tests/company/billing/test_a_leavers_closing_write_off_is_the_companys.py`.
  That deletion is not in this landing, and nothing on disk says whose it is.
- The run still writes `docs/observability/fidelity_evidence_ledger.json` from a test process.
- At the `low` row the 2017 run raises on an arrangement offered on a £0.00 debt. That is filed
  separately: `SEAT_FINDING_THE_DESK_OFFERS_AN_ARRANGEMENT_ON_A_ZERO_DEBT_AND_THE_RUN_RAISES_2026-12-03.md`.

## Correction (4 Dec): the book was the trigger, the desk was the cause

"No window we can afford holds an offer on this book" was true of the desk, not of the book. In
2017, 5 of the 6 rung decisions were journeys first observed past day 28. 27.8 withheld each one on
no answered plan, which was right. The desk then re-offered at the rung and the household answered,
but the rung was never decided again (ACC-PROS-2016-0374 declined three times and was never asked).
With the rung decided again after a declined re-offer (debt_and_collections.md s7.8), the 2017
window holds 2 live offers and both controls run off xfail and pass. My earlier ranking took the
bisect's commit as the cause without asking what the desk did with the households that book drew.

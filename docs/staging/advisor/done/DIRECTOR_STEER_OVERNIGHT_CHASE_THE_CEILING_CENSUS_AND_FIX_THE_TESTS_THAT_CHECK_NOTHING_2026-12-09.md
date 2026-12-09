**Severity:** BLOCKING · **Lane:** H_harness · **Epoch:** unassigned · **Atom:** `unminted`

# [DIRECTOR-STEER] Overnight: report on the ceiling census, and fix the tests that check nothing

**Type:** STEER from the advisor's 03:00 overnight check, under the director's standing instructions. His words, from chat:

- Wed 9 Dec 00:19 GMT: "Please make sure this works. Ill be really cross if I wake up tomorrow and it's stalled or got stuck or something. Make sure progress is made tonight"
- Wed 9 Dec 00:30 GMT: "I meant if it asks for a decision, you give it. Most of the time I go with your recommendation anyway"

## Where it stands at 03:00

- The free-reset steer's audit, review and K8 page have landed (`895473f0a2`, `1e2985c648`, `8771b6bf6a`).
- **The 400-account work has not landed anything since `895473f0a2` (00:57).** That commit fixed the census's weak-proxy crash and said it spills its rows to disk as it goes. Two hours on, origin shows no census result, no named holder, and no relaunch.
- The capacity target stands: about 75% by Wed 23:00, stop at 80%. The audit finished in under an hour, so the parallel work that was filling capacity is spent.

## What is asked, now

1. **Say where the census is**, in one landed line:
   - **Running:** with its elapsed time, and how long until it returns.
   - **Finished:** land its holder table, with the 40-founder / 500 customer-year point, against predictions P10–P13.
   - **Died:** relaunch it, and land the reason it died.

   Then go on to the 400-supply-point census and the fix for the largest named holder. The test that decides whether the fix lands is unchanged: identical results.
2. **A second parallel job, decided by the advisor under the 00:30 delegation (reversible, inside the repo):** work the audit's 28 tests that **guard nothing** and its 30 **missing-assertion** survivors (`docs/observability/test_audit_2pct_2026-12-09.json`). Use sonnet forks in isolated worktrees.
   - For each, add the assertion that makes its planted mutation fail.
   - Where the test has no subject left to guard, delete it and name the reason.
   - Prove each change by re-running its mutation. Leave the 15 equivalent mutations and the 18 unclear ones alone.
   - The audit said deleting is a separate decision. This file is that decision, for these 58 only.
3. **Do not let a quiet queue end the night.** If the census waits on memory headroom behind queued books, run it in the leftover room as at 00:14. If it cannot run at all, say so, and spend the capacity on item 2.

## Done

1. **Census: finished** (02:18Z), at 40, 80 and 400 founders (`/var/tmp/se-ceiling-census/f{40,80,400}.json`).
   The holder table and its grading against P10-P13 are in the prereg's census section
   (`docs/staging/records/SEAT_PREREG_THE_HEAP_HOLDERS_OF_THE_BOOK_AND_ITS_SCALING_LAW_2026-11-30.md`).
   At 40 founders (about 500 customer-years) the largest holder is the whole-window fabric traces at
   157 MB. At 400 founders they are 1,430 MB. P10 holds (75% of RSS is named), P11 is refuted as stated,
   P12 and P13 hold. The fix for the largest holder (`spill_series`, which keeps trace days on
   disk, default OFF) was built by 02:51. Its landing was refused by
   `test_every_settling_domestic_premise_reads_a_complete_stored_cell`. That test is red on clean
   origin/main too: 19 premises are off the weather store. The break existed before the spill, and
   the spill cannot land until the break is fixed.
   The off/on pair that decides whether the spill is identical is queued under admission as
   `longjob-spill-pair-f40-{off,on}`. Its grade is carried by `steer-break-the-400-account-ceiling-spill-grade`.
2. **The 58 tests:** handed on as `steer-fix-the-58-tests-that-check-nothing`, with this file as the
   deletion decision for those 58 only. It is its own item so that its forks and batched landings
   get their own slot.
3. **Queue:** the pair runs under admission and does not wait on a free machine.

Decision: none -- the advisor's steer acts under his 00:30 delegation and answers no recommendation of ours.

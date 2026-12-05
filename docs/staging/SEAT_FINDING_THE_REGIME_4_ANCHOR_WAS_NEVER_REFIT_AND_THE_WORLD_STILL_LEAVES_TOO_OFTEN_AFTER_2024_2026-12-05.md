**Severity:** LATENT · **Lane:** W2_customer_generator · **Epoch:** unassigned · **Atom:** `unminted`

# The regime-4 anchor was never refit, and the world still leaves too often after 2024

*Delivery seat, 5 Dec 2026, found while grading the rankq re-grade
(`docs/staging/records/SEAT_RESULT_THE_RANKQ_REGRADE_ON_THE_REFIT_FIX0_WORLD_2026-12-05.md` s.4).*

**What was promised.** The K8 end-of-fix page s.7
(`docs/market_research/what_happens_at_the_end_of_a_fix_and_whether_the_world_does_it_2026-11-25.md`) said: "The regime-4
anchor refit rides the same capture, because both are the same three-step change". The re-grade was to run "after fix 0
and the regime-4 anchor refit".

**What happened.** Fix 0 landed alone (`030f1838c1`: "Fix-0's 2021 anchor lands at 12.570731"). In world
`3f5d1f61f355e9a3` the anchors for 2024 and 2025 are still **20.817509**, which is the value declared for 2016. 2024 is
listed as fitted, and 2025 borrows 2024's value.

**What it costs.** On the refit world (book 61118, 850 accounts, seeds 13131/14141), the un-offered fix ends left at **0.66–0.67** after
2024, against 0.49–0.50 in the cap era. So the world's rate is **1.34–1.35×** the cap era's, where the record says **0.47×** (DESNZ
QEP 2.7.1, 9.0% and 10.4% against about 20.5%). That is off by a factor of about 2.9. On these readings the error is larger than s.7's 1.14–1.24, though on a different
book. Every retention offer after 2024 looks worth more than it is.

**Candidate causes, ranked by evidence.**
1. *The 2024 fit has too few decisions to move off the 2016 value* (s.6 of the K8 page: "fitted on 4 decisions"). The
   value equals 2016's declared figure to six decimals, which fits that cause and is hard to explain otherwise.
2. *The fit is right on its own capture, and the book reaching 2024 is a different population* (survivors of an 8-year
   book). This is untested. A capture of the 2024–25 fix ends on this world would separate 1 from 2.

**Done means.** The 2024 (and borrowed 2025) anchor is refit against QEP 2.7.1 on a capture with enough after-2024 fix ends
to move it, or the code carries the gap by name. The by-regime check (`/var/tmp/vtn-driver/regime/by_regime.py`) then reads
regime 4's world ÷ cap-era ratio within the record's band. This is a world-fidelity change, decided on the record and blind
to company results. It runs against the company (fewer leavers to win back).

**Reverse:** a record; it changes nothing.

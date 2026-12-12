# Disposition: B14's level remedy is carried by the pair grade and the survey read

**Severity:** info · **Item:** `b14-level-remedy-year-prior-and-saturated-cap-term` · **Successors:** `b14-one-reference-pair-grade`, `b14-year-prior-engagement-survey-read` · 2026-12-12 seat-executor tick

The successors hold the rest of this item. This tick recorded the disposition and did no work on it.

- **Decide whether the cap stays the slope reference:** decided in 0abcd07f35 (on origin). It does not. `renewal_belief_slope_against_cheapest_fix` is off on every policy, and its control is mutation-proven.
- **s.2's saturated cap term:** this is P1 (`--renewal-belief-against-cheapest-fix`). It was already built and held off, and it is the `wp` arm of the pair.
- **Pre-register the paired run before it is queued:** done in `SEAT_PREREG_B14_THE_RENEWAL_BELIEF_HAS_ONE_REFERENCE_2026-12-12.md`. The pair (w / wp / wps x 4 seeds) is queued under `launch_long_job` (job `b14-one-reference-pair`, pid 1064763 at this tick). It waits on `/var/tmp/b8q4/pair_done.txt` and writes `/var/tmp/b14ref/pair_done.txt`. **Do not relaunch it.** A second copy would run over the same seeds.
- **s.4b's year prior:** not built, and this tick does not build it. The s.4c gate (no fixed-account series) still holds. `b14-year-prior-engagement-survey-read` carries the K8 read that would open it.

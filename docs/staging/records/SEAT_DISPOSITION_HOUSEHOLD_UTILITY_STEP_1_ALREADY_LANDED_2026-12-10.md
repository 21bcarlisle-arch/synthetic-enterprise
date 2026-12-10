**Severity:** LATENT · **Lane:** W2_customer_generator · **Work:** `household-utility-build` (step 1 of 5)

# Disposition: household-utility step 1 was already on origin when it was drawn again

*Written 2026-12-10, at draw time, before any build.*

I checked this at draw time, not from the item's own text:

- `933e834d6` ("Household utility step 1: the need-weight scorer reports per household in utils, never summed,
  still default off") is an ancestor of `origin/main`. It reworks `simulation/household_need_weights.py` and
  `tools/need_weights_value_verdict.py` as the item asks. It keeps the three-part draw and the
  affordability-first hierarchy, reports per household, keeps `NEED_WEIGHTS_SCORED_IN_RUNS` False, and carries
  its pre-registration (`SEAT_PREREG_HOUSEHOLD_UTILITY_STEP_1_WHAT_THE_REWORKED_SCORER_READS_2026-12-10.md`).
- `/var/tmp/se-landed-wire-the-need-weights-into-the-value-run.sha` exists and holds `933e834d6d50…`. The
  edge that `value-run-emits-the-per-household-need-records` waits on has been written, and the scorer it names,
  `tools/need_weights_value_verdict.py`, exists. The item's `tools/need_weighted_value_verdict.py` is a typo
  for that file. No re-key is needed.
- §9 of the design adds the `engagement_propensity` world-fidelity fix to step 1 (row 2). The live continuation
  `household-utility-step-1b-engagement-fidelity` carries it on the same edge. That is now its home.

**Disposition:** premise spent by `933e834d6`, and the claim is released. The remaining step-1 work is the 1b
engagement fix, and it lives under its own id. Re-drawing `household-utility-build` would repeat a landed build.

**Severity:** LATENT · **Lane:** W2_customer_generator · **Epoch:** 3 · **Atom:** `W2_19_who_lives_where_money_and_composition`
**Knowledge:** who-lives-where (`docs/market_research/the_postcode_explains_nine_percent_of_who_lives_there.md`, the 2026-12-12 second-headcount section)

# The complaint draw reads a second household size (2026-12-12)

**The quantity.** How many people live in a home. The world has one answer:
`dwelling_records.people_count_for_area` (the area's TS017 prior times RM136's bedrooms likelihood).
`household_physical_layer`, the fabric path, the premise trace and `build_properties` all read it.

**The second one.** `household_segments.occupancy_for_customer` draws a TS017 band from its own
stream, `occupancy_{customer_id}`, and ignores area, bedrooms and the headcount. Two readers
still used it:

1. `tools/generate_customer_sample.py`, the published `occupancy` field. **Fixed in this commit.**
   The run now emits `people_count_by_household` and the sample reads its band.
2. `simulation/run_phase2b.py`, the renewal-term complaint draw:
   `dispatch_complaint_and_resolution(..., occupancy_for_customer(billing_account).value)` scales
   the complaint probability by `feedback_survey.OCCUPANCY_COMPLAINT_MULTIPLIER`
   (0.85 / 1.0 / 1.15 / 1.30). **Not changed.**

**Measured.** On the 10 Dec sample book (`c43e7d34dc`), for the 388 resi households whose dwelling
the live population still draws, the coin's band matched the world's headcount band for 107:
**27.6%**. Two independent draws on these marginals agree about 29% of the time. *Prediction filed
before the read: 27-33%.* It held. So in the run, the household that "has more eyes on the bill"
is unrelated to the household the meter is simulated for.

**What it would take.** Pass `band_for_headcount(properties[billing_account]["people_count"])` to
the complaint draw. That is a world change. It moves complaint outcomes for about 72% of
households, so it needs a default-off switch and its own one-variable book, decided blind to
company results (R13). After that, `occupancy_for_customer` has no reader outside its own tests and
can be deleted.

**A second gap under the first.** The multipliers are labelled a "calibration CHOICE (NOT
independently sourced)". Wiring the true headcount into them makes the quantity they read right.
It does not make the multipliers sourced. If no published complaint rate by household size exists,
an honest 1.0 everywhere is the alternative (K2 applies: 1.0 asserts no effect, which is also a
claim).

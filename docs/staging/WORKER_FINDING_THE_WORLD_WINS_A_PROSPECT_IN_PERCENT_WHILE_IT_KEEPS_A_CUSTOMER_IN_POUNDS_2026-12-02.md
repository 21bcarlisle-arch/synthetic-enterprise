**Severity:** LATENT · **Lane:** W2_customer_generator · **Epoch:** 3 · **Atom:** `PB5_pounds_or_percent_resolved`

# The world wins a prospect in percent while it keeps a customer in pounds (2026-12-02)

`simulation/acquisition_funnel.py` calls `offer_position_multiplier(felt)` with no bill, so every
prospect's response to our quote is scaled by the one market-average `CALIBRATION_ANNUAL_BILL_GBP =
1700`. The renewal leg uses the household's own billed pounds. Ofgem/BMG 2024 says households decide
in absolute pounds, and the household is shown its own Estimated Annual Cost in pounds.

The docstring's justification, "a prospect whose consumption is not yet known", is about the
COMPANY'S knowledge. It does not bind the WORLD, which knows its own prospect. Effect: a large home
is not cheaper to win in the world, which is half of the director's P5 point.

Repair: a baseline fidelity change, decided blind to company results. The funnel must carry a
per-prospect annual bill (the prospect's own consumption at the market reference price) and pass
it to `offer_position_multiplier`. Extend
`tests/simulation/test_the_decision_scale_is_pounds_on_both_sides.py` with the win leg when it
lands.

Evidence: `docs/market_research/pounds_or_percent_the_scale_a_gb_switching_decision_keys_on_2026-12-02.md` §2–3.

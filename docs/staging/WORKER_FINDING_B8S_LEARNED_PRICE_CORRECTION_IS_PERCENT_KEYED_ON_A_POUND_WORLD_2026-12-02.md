**Severity:** LATENT · **Lane:** B_commercial · **Epoch:** 3 · **Atom:** `B8_discovered_price_sensitivity_holdout`

# B8's learned price correction is percent-keyed on a pound world (2026-12-02)

`company/crm/enriched_churn_estimate.py` adds `learned_correction(...) * own_move(...)`: a slope per
unit of percentage move, learned pooled over the book's mix of sizes and applied with no size term.
The world's renewal decision and the company's own rate term (`churn_model.size_scale`) both key on
pounds (% × own consumption). So the learned correction over-corrects small homes and
under-corrects large ones, in proportion to their distance from the book's mean size.

Repair: an exposure change, not a new constant. Learn and apply the slope per unit of `size_scale ×
own_move`, the quantity the rate term already uses. Both the slope sums
(`discovered_price_sensitivity`) and the application site must move together. If only one moves,
the result is a units mismatch. Then extend the PB5 control to the corrected belief.

Evidence: `docs/market_research/pounds_or_percent_the_scale_a_gb_switching_decision_keys_on_2026-12-02.md` §2–3.

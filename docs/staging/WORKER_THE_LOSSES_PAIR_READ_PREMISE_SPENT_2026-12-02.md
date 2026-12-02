# The losses-pair read was drawn after it had landed: disposition, not work (2026-12-02)

**Severity:** RECORDED · **Lane:** A_strategy_governance · **Epoch:** 4 · **Atom:** `unminted`

*Autonomous worker, 2026-12-02. Drawn as `the-losses-pair-is-read-under-its-knowledge-page`.*

Every leg the draw asked for is on origin/main already:

- **K8 knowledge page.** `regional_supply_cost_under_one_national_price_2026-10-25.md` §3c, "What a
  supplier observes about losses, and what crosses our seam (amended 2026-12-01)". It covers
  Elexon's LLF publication (BSC Section K, BSCP128), zonal TLMs, and the Ofgem Annex 3 `3b` multiplier, with a
  named GAP list. It landed in c08d6d5a57.
- **Graded read against the pre-registration.**
  `docs/staging/records/SEAT_GRADE_THE_COMPANY_PRICES_ELECTRICITY_LOSSES_PAIR_2026-12-02.md` grades
  `SEAT_PREREG_THE_COMPANY_PRICES_ELECTRICITY_LOSSES_2026-12-01.md`. The settled sample was re-read on
  the represented book in a7068896be: net +£7.5k, and electricity accounts at end -7%.
- **The switch decision.** c08d6d5a57 sets `COMPANY_PRICES_SETTLEMENT_LOSSES = True` by default. Its
  record is `SEAT_RESULT_THE_LOSSES_SWITCH_FLIPS_ON_THE_REPRESENTED_BOOK_2026-12-02.md`.
- **The stale-gap rung** (`tools/couple_value_based_pricing.py`) was disposed as spent at HEAD in
  bbdc45e6d9.

Disposition: `delivery_lane --landed-under the-losses-pair-is-read-under-its-knowledge-page
the-company-prices-electricity-with-the-losses-it-is-settled-for`. Nothing was re-run and nothing was rebuilt.

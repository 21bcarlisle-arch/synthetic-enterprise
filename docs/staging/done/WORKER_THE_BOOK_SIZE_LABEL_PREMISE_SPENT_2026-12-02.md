# The book-size label was drawn after it had landed: disposition, not work (2026-12-02)

**Severity:** RECORDED · **Lane:** A_strategy_governance · **Epoch:** 4 · **Atom:** `unminted`

*Autonomous worker, 2026-12-02. Drawn as `book-size-change-label-beside-the-headline-figure`.*

- **The label is on origin/main in 10b629879.** The published headline net is the `Net margin` line in
  `docs/status/LATEST.md` (served on Pages at `status/LATEST.md`). It reads "book size changed from
  743 to 441 supply points; totals are not comparable". `tools/generate_dashboard_data.py`
  writes `portfolio.book_size_change` into `dashboard.json`. The tracked feed does not carry the
  field yet because no publish has run since; it appears at the next publish.
- **The brief's "front door JS" leg has nothing to change.** `git grep net_margin_gbp` over `site/` finds
  no page that renders a cross-run headline net, and no site page fetches `dashboard.json`. The
  only per-run net figure on a page (capabilities, the arm table) compares arms within one run,
  where the book is shared.
- **The stale-gap rung** (`tools/couple_value_based_pricing.py --write-ledger`) was not re-run. The
  tool refuses its write by design: B10 -> B4 is undeclared and B4 is closed. That is filed as
  `SEAT_FINDING_THE_RECONCILER_OFFERS_A_REFRESH_THE_VALUE_PRICING_TOOL_REFUSES_BY_DESIGN_2026-12-02.md`
  and disposed in bbdc45e6d9. Re-running it reproduces the refusal and lands nothing.

Disposition: `delivery_lane --premise-spent book-size-change-label-beside-the-headline-figure
10b629879`, then `--release`. Nothing was rebuilt.

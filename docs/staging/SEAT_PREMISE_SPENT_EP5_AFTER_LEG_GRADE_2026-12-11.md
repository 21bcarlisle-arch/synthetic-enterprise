# The EP5 after-leg grade was drawn after it had landed: disposition, not work (2026-12-11)

**Severity:** RECORDED · **Lane:** E_finance_treasury · **Epoch:** 2 · **Atom:** `EP5_settlement_true_ups`

*Seat executor, 2026-12-11. Drawn as `ep5-after-leg-grade`.*

Every leg of the draw is already on origin/main, in fff1856050 (an ancestor of origin/main, checked at draw):

- **A1-A5 graded against the before leg.** `docs/staging/records/SEAT_GRADE_THE_EP5_AFTER_LEG_2026-12-11.md`.
  All five hold: no renewal of 41,135 reads RF; member-control moved -0.006 GBP/hh-yr (paired 95% -0.019 to +0.001),
  member-level 0.000.
- **The default decided.** `simulation/run_phase2b.py:749` `PRIOR_TERM_MARGIN_AT_PUBLISHED_RUNS = True`.

What is left is carried by the successor this item's tick wrote: `ep5-surcharge-inert-on-value-arms`
(prove or refute the surcharge is inert on the value/level arms). Nothing was re-run.

# stochastic-market-model-build: nothing left under this id; its successors carry the rest

*Worker tick, 2026-12-11.*

What has landed for the director's approved build (`docs/design/STOCHASTIC_MARKET_AND_WEATHER_MODEL_DESIGN_PROPOSAL_2026-12-10.md`):

- `bf7dc8ca3`: Carmona-Coulon and Börger et al. read in full, which settles C GAP 6. Seam points 2 and 3 are closed.
- `c7ceba1346`: weather step 2 (`sim/stochastic_weather_years.py`), default OFF, landed from salvage d5b21a6528.

Everything still owed is now under two continuation ids, so it isn't redone under this one:

- `stochastic-world-step-3-gas-two-factor`: Schwartz-Smith gas, the reversion sweep (none, 5y, 2y), and the gas facts.
- `stochastic-market-model-build-remainder`: the A.8 power residual, carbon, the forward curve, seam points E.3 4 and 7, the leak and can-it-be-taken controls, and the full 15-fact grade.

**Why those two were stuck.** Both wait on `/var/tmp/se-landed-stochastic-market-model-build.sha`. Step 2 landed by hand from salvage, so that signal was never written, and both rows were held behind work that was already on origin. This tick wrote the signal with `c7ceba1346`. First it checked that no running landing unit holds the signal (`bounded_landing.signal_holder` returned None). It then recorded `--premise-spent stochastic-market-model-build c7ceba1346` and released the claim.

The two continuation texts disagree on which seam points `bf7dc8ca3` closed: "1-2" in the remainder row, "2 and 3" in the parent's done_means. Read `bf7dc8ca3` before building seam fixes.

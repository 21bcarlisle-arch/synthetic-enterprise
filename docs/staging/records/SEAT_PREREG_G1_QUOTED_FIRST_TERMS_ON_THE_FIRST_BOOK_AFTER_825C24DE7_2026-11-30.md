**Severity:** RECORDED · **Lane:** W2_customer_generator · **Epoch:** 2 · **Atom:** `PB3_book_growth_as_earned_outcome` · **Claim:** `g1-quoted-first-terms-graded-on-the-first-book-after-825c24de7`

# Pre-registration: S2's G1 on the first published book that carries 825c24de7

*Delivery seat, 30 Nov 2026, 05:35Z. Written before any post-fix book is read.*

**Correction beside the item's own words:** the item asked for this to be written "before that
book exists". It cannot be: published full-window books at `825c24de74` have existed since
27 Nov 16:34Z (`docs/reports/run_output_825c24de74_20261127T163404Z.json`), and four at
`4456eac706` since 29 Nov. None of them has been read for this question. What this file can still
guarantee is that the prediction is filed before its answer is known to the writer.

## The book

The first published full-window book whose producing commit descends from `825c24de7`:
`docs/reports/run_output_825c24de74_20261127T163404Z.json` (`_cache_meta.git_commit` =
`825c24de74`, the fix commit itself). The latest, `run_output_4456eac706_20261130T034743Z.json`,
is read beside it as a second reading, not a second test.

## The method (S2's, from the grade file)

For each won first term (`account_state_log`, `term_index == 0`) whose leg carries a contracted
quote (`QUOTED_FIRST_TERM_RATE_KEY`, re-derived at the book's commit by the same classifier as
`/var/tmp/se-s2-gasq-grade/classify.py`, extended to electricity legs), compare
`unit_rate_gbp_per_mwh` with the quote. "Above quote" means billed − quote > 1e-6 £/MWh; 825c24de7
claims an exact pass-through, so the exact test is the fair one, and the ≥1p/MWh count is printed
beside it.

## The populations

- **Gas:** 103 quoted first terms (the count at `5e075efa94`; 825c24de7 leaves the funnel row
  unchanged, so the same 103 are expected). A different count is reported, not absorbed.
- **Electricity:** counted by the same classifier on reading; the pre-fix reading was arm/quote
  ≈ 1.004 on S2's electricity legs, so the electricity count is a population, not a prediction.

## The prediction

**G1′: 0 quoted first terms above their quote, in either fuel** (range 0–0). Before the fix,
103 of 103 gas legs sat 1.0019–1.0283× above it.

- **Held:** zero above quote in both fuels. Next: B8_discovered_price_sensitivity_holdout's flip
  is filed as the continuation.
- **Missed:** any leg above quote. Since the chain refuses with a ValueError if a writer moves a
  contracted quote, a miss means a writer outside `decide_renewal_rate`, or a leg the run loop did
  not mark `contracted_at_quote`. B8 stays held with that named reason.
- **Below-quote legs** are counted and reported separately; they are not G1's question, but a
  first term billed *under* the quote would be a different defect in the same chain.

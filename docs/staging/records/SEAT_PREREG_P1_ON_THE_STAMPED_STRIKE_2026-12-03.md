# Pre-registration: P1 re-registered on the stamped strike (2026-12-03)

**Filed before any book carries the field.** Replaces P1 of
`SEAT_PREREG_THE_COMPANY_PRICES_ELECTRICITY_LOSSES_2026-12-01.md` as re-registered on 2 Dec, which
failed on the instrument and not the switch:
`docs/staging/SEAT_FINDING_P1_AT_BOOK_LEVEL_FAILS_AS_REGISTERED_BECAUSE_THE_BOOK_LOGS_THE_CONTRACTED_RATE_NOT_THE_STRIKE_2026-12-02.md`.
The band is the same. Only what is read has changed.

## What the book now logs

Each `term_margin_log` row carries `unit_rate_struck_gbp_per_mwh`. This is the rate
`renewal_desk.strike_fixed_unit_rate` returned. It is taken before `_apply_competitive_ceiling` and
before `renewal_rate_chain.decide_renewal`, beside the `company_forward_price_gbp_per_mwh` that
produced it. A first term contracted at the campaign's quote stamps the quote and carries
`struck_by: "first_term_quote"`.

## The prediction

Population: ended electricity `fixed` rows of the next default book, with a forward and a stamped
strike, and `struck_by` not `"first_term_quote"`. A quote's strike is built from a ladder forward,
not the logged one, so it is not P1's mechanism. Its count is printed, not graded.

Recomputed strike: `strike_fixed_unit_rate(tariff_type="fixed", F=row forward, term_start,
published_electricity_policy_cost_over_term(start, CONTRACT_LENGTH_DAYS, start − NOTICE_DAYS),
get_electricity_network_cost_per_mwh(start, segment), commodity="electricity")`, with losses on.
The EAC cancels.

- **P1.** The median of stamped over recomputed is **1.000 ± 0.002**, and **at least 95%** of rows
  fall in **0.98–1.02**.
- **Control leg (it must be able to fail).** The same ratio, recomputed with losses **off**, has its
  median **outside** 0.98–1.02. If it is inside, the book cannot tell the arms apart, and P1 is
  ungraded, not passed.

## What it decides

If P1 holds and the control leg separates the arms, delete
`company.pricing.settlement_losses.COMPANY_PRICES_SETTLEMENT_LOSSES` and its off arm in
`energy_cost_per_metered_mwh`, citing this file and the grade. If P1 fails, the switch stays and the
outliers are named by cause before anything else moves.

## Known before filing (not evidence for P1)

- C1's inputs (2016-01-01, F 51.366, policy 20.30, network resi 34.788) give 114.0209 through
  `quote_renewal`. The control in
  `tests/simulation/test_the_run_logs_writer_ones_inputs_per_ended_term.py` reads that value on a
  2016–17 run. That is a test of the instrument, not a grade.
- No default book carrying the field exists at filing. The grading is queued as a continuation, and
  this commit launches no book.

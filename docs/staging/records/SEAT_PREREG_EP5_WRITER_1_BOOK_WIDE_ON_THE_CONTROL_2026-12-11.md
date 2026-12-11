**Severity:** RECORDED · **Lane:** E_finance_treasury · **Epoch:** 2 · **Atom:** `EP5_settlement_true_ups` — Lane 0 delivery (claim `ep5-writer-1-book-wide-on-the-control`)

**Knowledge:** settlement-timetable (`docs/market_research/elexon_settlement_run_timetable_verified.md`, "What was built")

# Pre-registration: writer 1 (portfolio premium) book-wide on the EP5 control, and its retention route (2026-12-11)

*Written 2026-12-11 ~22:45 UTC. No pair run that carries `rate_decomposition_log` exists yet, so nobody has seen
the answer. The copy landed at `796b2942cc`. Book 61101 is still running at `44b280ca01`, which lacks the copy;
it started 16:41 UTC and is expected to take about 560 min. Book 61102 is queued behind it. Neither book can
carry this reading.*

## The question

Section 6 of `SEAT_PREREG_THE_EP5_VALUE_PAIR_ON_TWO_NEW_BOOKS_BECAUSE_DICE_CANNOT_SETTLE_IT_2026-12-11.md` showed
that, at first order, writer 1's premium on the control counts **against** the arm: it is money inside the
control's net that the arm does not collect. The only way a dropped premium could **flatter** the arm is
retention. The control's premium pushes households away, and the arm keeps them. On renewals writer 2 did not
touch, that route is not measured.

## The carrier

This reading comes from the first EP5 pair run launched from a base at or after `796b2942cc`. If 61101/61102
widen to books 61103-61106, those books are the carrier, and no separate run is queued for this question. If
61101/61102 settle the question without widening, one pair run on one new book at the current base is the
smallest run that can answer it (R5).

## Definitions (fixed before reading)

- **Writer 1 on a renewal.** In the control (`current`) arm's `rate_decomposition_log`, take the `components`
  entry with `cause == "portfolio_premium"`. Its `magnitude` is in £/MWh. A renewal with no such entry carries 0.
- **Renewals the arm priced.** These are control renewals where the value arm, for the same household, commodity
  and `term_start`, has a contracted rate in its own `rate_decomposition_log`, or a non-declined
  `offered_rate_gbp_per_mwh` in `value_arm_log`. Households are matched by the key used in section 6, `hhkey`.
- **The take.** The take is magnitude × volume. Volume uses section 6's proxy: the next term's revenue over its
  contracted rate, or, failing that, the prior term's revenue over the entering rate. It is **labelled a proxy**.
  The take is summed over both dice and divided by the control's household-years.
- **Retained.** A renewal is retained if the same account has a later term in that arm's
  `prior_term_margin_log` or `rate_decomposition_log`. Renewals whose `term_start` falls in the final 12 months
  of the book (term_start ≥ 2025-01-01) are excluded, because their outcome is censored.
- **Retention gap.** The gap is computed over renewals with a positive writer 1 that the arm priced. It is the
  control's retained share minus the arm's retained share at the paired renewal, in percentage points (pp). The
  95% interval comes from household resampling, with 2,000 draws and seed 20261117.

## Predictions

- **W1 (sign and size).** The control's writer-1 take on renewals the arm priced is **positive**, between
  **+£1 and +£20/hh-yr**, with a point guess of +£6. Basis: section 6 spans run from −£1.83 to +£8.70/MWh, mostly
  positive, with 2023 gas at the +15% clamp. A dual-fuel household uses roughly 10–14 MWh/yr. *Refuted by:* a
  negative take, or one outside the range.
- **W2 (retention).** The retention gap is **≥ −3 pp** (the control retains worse by at most 3 pp), and its 95%
  interval **includes zero**. *Refuted by:* a gap below −3 pp with an interval that excludes zero.
- **W3 (who priced lower).** On renewals with a positive writer 1 that the arm priced, the arm's rate is below
  the control's on **fewer than 60%** of them. *Refuted by:* 60% or more.

## What a refutation changes

If **W2** is refuted, the retention route is live. Before any positive pooled result is published as a "beat",
the next step is a split. It takes the member − control of the households in the gap and asks how much of it is
margin from households the control lost and the arm kept. Then a K8 page on what a renewal price must recover
(section 6's open design question) is written ahead of any change to the arm.

If **W1** comes out negative, writer 1 is on balance a discount on the control. The first-order argument in
section 6 then reverses sign and must be re-stated.

If **W3** is refuted but W2 holds, the arm undercuts the premium without buying retention. That favours the
control and is recorded, not acted on.

If all three hold, the dropped-premium route does not flatter the arm on that book, and section 6's GAP is closed
for it.

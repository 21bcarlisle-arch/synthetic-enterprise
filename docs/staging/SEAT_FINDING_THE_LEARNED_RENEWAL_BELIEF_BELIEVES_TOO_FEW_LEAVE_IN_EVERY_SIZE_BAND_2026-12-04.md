**Severity:** LATENT · **Lane:** B_commercial · **Epoch:** 3 · **Atom:** `B8_discovered_price_sensitivity_holdout` · **Claim:** `flip-b8-learned-arm-to-pounds` (Lane 0 delivery)

# The learned renewal belief believes too few households leave, by +0.1 to +0.4, in every size band on every seed. This level error is larger than the slope error B8's pound keying fixed

**Found by** the delivery seat on 3 Dec 2026, grading the B8 pound-keying pair
(`docs/staging/records/SEAT_RESULT_B8_CORRECTION_IN_POUNDS_GRADED_2026-12-03.md`). Filed on 4 Dec
2026 in the same commit that flips the learned arms to pounds. **Not fixed here.**

## What it is

The residual is the world's P(leave) at the learned arm's offer minus the company's believed
P(leave), averaged over each size band's closed renewals (`tools/decision_probe.py::learned_residual_by_size_band`).
It is an expectation, not a realised coin. Percent-keyed arm, by roll seed (n per band ≈ 37 / 65 / 50 / 13):

| seed | low band | high band |
|---|---|---|
| default | +0.343 | +0.032 |
| 61001 | +0.403 | +0.139 |
| 61002 | +0.325 | −0.006 |
| 61003 | +0.393 | +0.154 |

Every band except one high-band reading sits above zero. The pound keying narrows the spread
between bands (P2 held on 3 of 4 seeds), but it does not remove the common offset. The band-mean
residual *rises* under pounds on 3 of 4 seeds.

## Why it matters

- It is the larger of the belief's two errors. The slope error the flip fixes is a high−low gap of
  about 0.29. The level error is up to 0.4 in the band where most of the book sits.
- It is the leading explanation (a) the graded record gives for the learned arm's margin falling
  under pounds on all four seeds (−£1,160 in total). A slope corrected over a wrong level moves
  offers in a second-best direction. The record's prediction for the flip's first book is that the
  learned-vs-value margin stays lower than under percent. If (a) is right, fixing this level
  closes that gap.

## Cross-reference

`the-live-renewal-belief-ranks-leavers-backwards` (`docs/direction/wrong_triage.yaml`) is the
same belief failing on a different axis. That entry is about *ranking* across ending types: it
scores default states above fix endings, so its AUC is 0.349 against 0.797 conditioned. This
entry is about *level*: it believes too few leave in every size band. They may share one cause.
The learned arm's rows are fix-ending renewals, and the live belief gives those the same
default-weighted base rate. That is a hypothesis, not established. The test is whether the
offset survives with `renewal_belief_by_ending_term` on, in one probe run that changes only that
switch.

## What is not known

- Whether the offset comes from the base rate (`company/crm/churn_model.py`), from the B8 prior
  (`PRIOR_DELTA_SD`), or from the ending-term conditioning above.
- Whether the probe's own residual, priced at the world's P(leave) at the learned offer, is an
  unbiased reading of what the belief gets wrong on the realised path. It is not a Brier score on
  coins.

## The end-to-end check

- *Is the world wrong?* The reference arms are identical across the pair (value − flat matches to
  the penny on all four seeds), so the world answered the same question in both keyings. This
  does not rule out the world's P(leave) being too high in level. That is a fidelity question
  against the published switching rates, and it should be asked before the belief is moved
  towards it (F11: err against the thesis).
- *Is the maths wrong?* The sign convention is true − believed. A positive value means the belief
  under-predicts leaving. That matches the probe's own unit test (`_row` with true stay 0.85 and
  believed 0.90 gives +0.05).
- *Is it not that simple?* Four roll seeds on one book and one world. The offset could belong to
  this book's composition. The next ordinary probe run on another book seed would show that,
  subject to EP17's book-seed record.

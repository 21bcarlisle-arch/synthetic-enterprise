**Severity:** RECORDED · **Lane:** B_commercial · **Epoch:** 3 · **Atom:** `B8_discovered_price_sensitivity_holdout`

# Result: the B8 pound-keying pair graded. P1 refuted as worded, P2 holds on 3 of 4, P3 holds on 4 of 4, so the registered rule says flip. Company margin fell on all four seeds, which nothing registered (2026-12-03)

Grades `SEAT_PREREG_B8_CORRECTION_IN_POUNDS_2026-12-02.md`, in its own words. Run: `longjob-b8-pounds-pair`,
worktree at 749c76d49, default world and book, roll seeds default/61001/61002/61003, each run
percent-keyed and then pounds-keyed (`/var/tmp/b8pounds/run_pair.sh`). All 8 probes were written
and there is no `failures.log`. Summary: `/var/tmp/b8pounds/pair_summary.json`, from each file's
`learned_residual_by_size_band` and `score_learned`.

**What the residual is.** The world's P(leave) at the learned offer minus the belief, averaged over
the band's closed renewals. It is an expectation, not a realised coin. So the registered Wilson
interval (a binomial bound) does not apply. The noise floor used here is the spread across roll
seeds, as the item states it.

**Pairing check.** The reference arms are identical across keyings: value−flat is −2136.80,
−2535.23, −2398.84 and −1925.49 in both arms on the four seeds. So every keying difference below is
a paired difference with one variable.

## The numbers (residual = true − believed; n per band ≈ 37 / 65 / 50 / 13)

| seed | % low | % high | % high−low | £ high−low | ratio | Brier % | Brier £ | ΔBrier | Δ margin £ (learned−value, £−%) |
|---|---|---|---|---|---|---|---|---|---|
| default | +0.343 | +0.032 | −0.311 | −0.112 | 0.359 | 0.3770 | 0.3638 | −0.013 | −106 |
| 61001 | +0.403 | +0.139 | −0.263 | −0.061 | 0.231 | 0.4600 | 0.4473 | −0.013 | −448 |
| 61002 | +0.325 | −0.006 | −0.331 | −0.122 | 0.368 | 0.3797 | 0.3579 | −0.022 | −210 |
| 61003 | +0.393 | +0.154 | −0.239 | −0.126 | 0.526 | 0.4739 | 0.4341 | −0.040 | −394 |

Percent arm, across seeds: high−low has mean −0.286 and SD 0.042. Brier has SD 0.0515 and
range 0.097.

## Grades

1. **"The left arm's residual runs monotonically with size: one sign in the low band and the
   opposite sign in the high band." REFUTED as worded.** The bands are monotone (low > medium >
   high > above-cap) on all four seeds. The sign split happens on only one seed, 61002, and there
   the high band sits at −0.006, which is zero within any reading. The direction is confirmed: the
   belief under-predicts leaving most in the low band, which is what percent keying on a pound
   world predicts. But the predicted size was wrong. The prediction said about 0.013 too much
   correction low and 0.022 too little high. The measured high−low gap is about 0.29, more than ten
   times that. And it sits on a common positive offset: the belief believes too few leave in almost
   every band, by +0.1 to +0.4. The registered refutation clause (the left spread already inside
   the noise floor) is **not** met. The spread is 0.286 ± 0.042, so it is material.
2. **"Under the right arm, the high-minus-low spread falls by at least half." HOLDS on 3 of 4.**
   The ratios are 0.36, 0.23 and 0.37. 61003 misses at 0.53.
3. **"The whole-book Brier score moves by less than the churn-roll noise floor." HOLDS on 4 of
   4.** |ΔBrier| is at most 0.040, against a seed SD of 0.052. It is not a null, though: Brier
   improves under pounds on every seed, a paired 4-of-4 in the right arm's favour.

**The registered rule** ("(2) holds on at least 3 of 4 roll seeds and (3) holds on all 4") **is
met. The switch flips** in `VALUE_ARM_LEARNED_POLICY` and its capped sibling. The flip is handed
on as its own build item. It is not done in this record, for the reason in the next section.

## What nothing registered: margin fell on every seed

The learned arm's expected term margin against the value arm (`score_learned.learned_vs_value`,
priced at the world's true P(retain)) is lower under pounds on all four seeds: −106, −448, −210
and −394, about −£1,160 in total. Each seed's bootstrap SD is £270–£550, so no single seed
separates. The four-of-four sign does. `learned_vs_flat` falls on all four seeds too.

**What this counts, and what it does not.** It is the *company's* expected margin only. The probe
does not score the household side. Under M2, a lower company margin from bigger or better-aimed
cuts may be value transferred to households, not value destroyed. So this is not a harm finding,
and it does not override a rule written before the answer was known.

**I cannot yet say why a better-calibrated belief earns less.** These are the explanations the
evidence allows, ranked by evidence:

- (a) The common level offset is the dominant miscalibration. Correcting the slope while the level
  stays wrong moves offers in a second-best direction. Under pounds the band-mean residual
  *rises* on 3 of 4 seeds, so the pounds belief believes even fewer leave on average.
- (b) The value rule was partly exploiting the percent arm's size error.
- (c) The margin difference is noise that happened to line up four times. The chance of that is
  1/8 for a two-sided 4-of-4.

**Prediction for the flip's first book, written now:** the learned-vs-value margin is lower than
under percent on that book's seed too. If (a) is right, fixing the level offset (a separate defect)
would close the gap.

## Hand-on

- The flip itself: `VALUE_ARM_LEARNED_POLICY` and `VALUE_ARM_CAPPED_LEARNED_POLICY` go to pounds.
  This has ripples the prereg did not price:
  - `CURRENT_POLICY` must book in pounds too, or the learned arm applies a pound slope to a
    percent-booked ledger. `tools/decision_probe.py::learned_arm_policies` says why.
  - The probe's "percent" arm then needs its own named policy to stay runnable.
  - `tests/simulation/test_the_decision_scale_is_pounds_on_both_sides.py` contrasts the two named
    policies and must keep a percent control.
- The level offset: the belief believes too few leave by 0.1–0.4 in every band, on every seed. It
  is the larger error and is owed its own finding, before more slope work.

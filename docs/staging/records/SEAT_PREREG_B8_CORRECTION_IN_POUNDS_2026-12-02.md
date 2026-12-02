**Severity:** RECORDED · **Lane:** B_commercial · **Epoch:** 3 · **Atom:** `B8_discovered_price_sensitivity_holdout`

# Pre-registration: does keying B8's learned correction in pounds make the learned belief better calibrated across household size? (2026-12-02, NOT RUN)

*Worker, from `WORKER_FINDING_B8S_LEARNED_PRICE_CORRECTION_IS_PERCENT_KEYED_ON_A_POUND_WORLD_2026-12-02.md`.
Written before any book has been run with the switch on. Nothing below has been measured on a run.*

## The switch

`DecisionPolicy.learn_price_response_in_pounds`, off on every standing policy. With it on, the
churn desk books, and `enriched_churn_estimate` applies, `own_move × rate_response_size_scale(kWh)`
in place of `own_move`. That is the quantity the rate term already uses
(`company/crm/churn_model.py`). Consumption is the company's own meter read. The prior is
unchanged: `PRIOR_DELTA_SD = RATE_SENSITIVITY` is already per unit of that product.

## The pair

| Arm | Policy |
|---|---|
| left (standing) | `VALUE_ARM_LEARNED_POLICY`: correction per percent |
| right | `VALUE_ARM_LEARNED_IN_POUNDS_POLICY`: the same, per pound |

The world, book seed, roll seeds and end year are the same for both. The only difference is the
switch. `tools/decision_probe.py` prices `VALUE_ARM_LEARNED_POLICY` today, and the right arm has
to be added beside it before the pair can run. That is the one piece of build this registration
needs.

## The question and the grade

**Q.** At each closed renewal (2020 to the run's end), bin by electricity TDCV band, using the
company's own metered kWh: low (≤1,800), medium, high (≥3,600), and above the 4× cap
(≥10,000). Within each band, is the learned belief's residual (realised competitive departures
minus believed) flatter across the bands under the right arm?

- **Primary:** |residual rate in the high band − residual rate in the low band|, right arm against
  left. Each figure is published with its band's n and a 95% Wilson interval.
- **Guard:** whole-book Brier score of the belief, right arm against left.

## Prediction (written before the run)

1. The left arm's residual runs monotonically with size: one sign in the low band and the
   opposite sign in the high band. The synthetic book in this item's commit gives the size of that
   error at a +10% move: about 0.013 too much correction in the low band, about 0.022 too little
   in the high band, and about 0.12 too little at the cap.
2. Under the right arm, the high-minus-low spread falls by at least half.
3. The whole-book Brier score moves by less than the churn-roll noise floor. Most of the book sits
   near the medium band, where the two keyings agree to within about 0.002.

**What would refute it:** a high-minus-low spread under the left arm that is already inside the
noise floor. That would mean the real book's size mix is too narrow for keying to matter, so the
finding is real but not material. Also refuting: a right-arm spread that does not shrink. That
would point to a size-dependent error elsewhere in the belief (the 4× cap, or the bill-stress knee
on the `unknown` arrears branch), not in B8.

## What flips the switch

Turn it on in `VALUE_ARM_LEARNED_POLICY` (and its capped sibling) only if **(2) holds on at least
3 of 4 roll seeds and (3) holds on all 4**. If it is indistinguishable, the switch stays off and
that result goes on the page (F11: erring against the thesis is the safe direction). Flipping it
changes no world, curriculum or ruling, so it is not a G9 wait.

## What this does not touch

World acquisition stays percent-keyed (§3.1 of the knowledge page), and that is a world fidelity
defect owed separately. C29's size-blind acquisition budget is also out of scope.

## One change after registration: the queue edge (22:38Z, 2 Dec)

Only the condition for starting the run changed. The command, sha (749c76d49), seeds, script and
predictions are as registered above. The first queue (pid 3387285) waited on
`/var/tmp/se-ep1held/readout.json`, but the EP1 relaunch that would write it died at 20:19:33Z
("worktree is not at def2b9fdfc"), and a second wave at 22:27Z left only warnings. The pair could
never start. That queue unit was stopped with `systemctl --user stop`, and the same command was
relaunched with `--awaits /var/tmp/se-weights-book/run_output.json`. The edge only exists to keep
the run off the same machine as weights-book. That artefact had been written at 21:34Z and
weights-book had ended, so the launcher admitted the pair at once (19.7 of 23.0 GB declared) as
`longjob-b8-pounds-pair`.

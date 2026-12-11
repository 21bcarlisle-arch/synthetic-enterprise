**Severity:** RECORDED · **Lane:** B_commercial · **Epoch:** 3 · **Atom:** `B8_discovered_price_sensitivity_holdout`

# Pre-registration: does learning the renewal belief inside its regime close B8's level offset? (2026-12-11, NOT RUN)

*Delivery seat, claim `b8-renewal-correction-level-remedy`. This builds remedy 1 of
`docs/staging/WORKER_FINDING_B8_THIRD_EXPERT_HOUR_THE_OFFER_HOLDOUT_PASSES_AND_THE_RENEWAL_SLOPE_IT_SHARES_A_MODULE_WITH_DOES_NOT_2026-12-11.md`,
behind a default-off switch, and fixes the grade before any configuration has run. Nothing below has
been measured with the switch on.*

## The switch, and where its window comes from

`DecisionPolicy.renewal_belief_regime_window`, off on every policy. With it on, both learners of the
renewal belief read only the closed years inside the current regime:

- the level, `CompetitivePressureLedger.reading` (observed over expected, in survival space);
- B8's slope, `closed_slope_sums`, which `discovered_price_sensitivity.learned_reading` reads.

**The window is the K8 page's own choice. It is not a picked number.** See
`what_a_household_compares_a_fix_renewal_against_and_where_the_renewal_belief_learns_its_level_2026-12-06.md`
§3(b): "restart the level window at a regime break read from the published gap series ... Inside a
regime, years are pooled. This uses no free decay constant." `published_regime_breaks()` reads the
breaks from series the company already holds. On today's commons they are:

- 2019-Q1, the cap's start: the first quarter in which `cap_ceiling_ex_vat` has a reading;
- 2021-Q4, the best-deal gap reaches zero;
- 2023-Q3, the gap leaves zero.

The ledger is keyed by renewal year, so a break inside a year opens the window in the following year.
That gives these windows:

| Renewal year | Closed years the belief reads |
|---|---|
| 2016–18 | every closed year (no break) |
| 2019 | none (prior only) |
| 2020–21 | from 2019 |
| 2022 | none (prior only) |
| 2023 | 2022 |
| 2024 | none (prior only) |
| 2025 | 2024 |

**The weight is the K8 page's own choice too.** The page keeps exponential decay with a stated
half-life only as the fallback, "if a regime window proves too short to resolve". That fallback is
**not built**. Its half-life is a **GAP**: no published figure sets how fast a supplier should forget
its own renewals. A year that opens a regime reads the prior alone, and that is reported in the
basis string rather than filled in.

**What the switch does not touch.** It leaves alone the engagement reading, `ending_term_multiplier`,
the retention save rate and the cutoff belief. Each of those still pools. They are named here so that
nobody reads the switch as covering them.

**Control.** The test is
`tests/company/crm/test_the_renewal_belief_learns_inside_its_regime_behind_p3s_switch.py`. With the
switch on, it fails when a 2020 belief reads any pre-cap year, or when a 2023 belief reads any year
before the crisis. This is asserted on both learners, and with a partition leg showing that every
branch can be taken. It was mutation-proven on 11 Dec: each of the four mutants below turned all 3
tests red.

- the slope pools;
- the level pools;
- no gap break is read from the series;
- a mid-year break opens the window in its own year.

The end-to-end witness is `test_policy_field_consumption.py::renewal_belief_regime_window`.

## The decision on the reference: the cap stays, for this pair

§2 of the K8 page finds that a household leaving at a fix end compares against **the cheapest fix**,
not the cap. That build is P1, `renewal_belief_against_cheapest_fix`. **It stays off in both halves of
this pair, so the cap remains the reference here.** There are two reasons:

1. **P1 at book scale did not earn adoption** (§4a, graded 9 Dec). G1 was refuted: the household side
   came out at about £0. G4 2021 was also refuted. G3 cannot tell. A reference change that did not
   earn adoption is not made a standing input by riding along with a different change.
2. **One variable.** The question asked here is the window. Turning P1 on as well would leave two
   causes for any change in the band residual.

**What this costs, said before the run.** §2 shows that against the cap, the rate term saturates at
zero over the competitive range. A multiplicative level learner cannot lift a zero. So where the cap
term is saturated, the window can move the belief only through the slope. That is the main reason
for prediction 2 below.

## The pair

- **Arms.** `tools.decision_probe` at the landed sha of this build, in the standing pounds keying.
  - Off half: as it stands.
  - On half: `--renewal-belief-regime-window`, which sets the switch on every probed arm (value,
    blind, learned, capped, the level grid) and on nothing else.
  - The reference run's own policy is untouched, so the book, the path and every flat offer are the
    same in both halves.
- **Seeds.** The pounds pair's four roll seeds: default, 61001, 61002 and 61003. The book and the
  world are the defaults, as in `SEAT_RESULT_B8_CORRECTION_IN_POUNDS_GRADED_2026-12-03.md`.
- **Script.** `/var/tmp/b8regime/run_pair.sh` runs the eight probes serially and then writes
  `/var/tmp/b8regime/pair_summary.json`. It always writes **`/var/tmp/b8regime/pair_done.txt`** last,
  naming the sha, the probe count and the failure count, so the grade is never stranded. A grade
  that finds fewer than 8 probes or any failure reads the failure first.
- **The baseline, read before registering.** On 749c76d49, pounds arm, mean learned residual
  (world P(leave) minus belief) by year group:
  - 2016–18: −0.13 to −0.04;
  - 2019–21: +0.41 to +0.56;
  - 2024–25: +0.71 to +0.84.

  Across the same rows, the learned belief minus the value belief is −0.07 to +0.02 in 2019–21.
  **The slope is not where most of the 2019–21 under-belief sits. The value belief, which carries no
  slope, is about as low.**

## Predictions, written before any configuration ran

| # | Measure | Predicted | Wrong if |
|---|---|---|---|
| **R0** (void check) | Rows with a term start before 2019, every arm's believed P(retain), on − off | **bit-identical** (no break precedes 2019) | Any row differs. The run is then void |
| R0b | The set of probed (customer, term start, commodity) rows and every `flat` offer, on − off | identical | Any difference. Void |
| **R1** (band residual, the primary measure) | `learned_residual_by_size_band`, low / medium / high (n ≥ 30), on − off | Falls (towards zero) in each band on **≥ 3 of 4 seeds**, by **0.01–0.10** on average. It **stays outside ±0.05** in a majority of the 12 band-seeds | It rises on a majority of band-seeds. Or it lands inside ±0.05 in a majority, in which case the window closes Q2 and the value-belief reading above was wrong about where the offset sits |
| R1b | Mean learned residual 2019–21, on − off | Falls by **0.02–0.15** and stays **≥ 0.25** on all four seeds | It rises, or it ends below 0.25 on any seed |
| R1c | Mean learned residual 2024–25, on − off | Moves within **±0.10** and stays **≥ 0.5** | It moves by more than 0.10 either way |
| R2 | `score_learned.learned_vs_value`, on − off, per seed | Within each seed's bootstrap SD (£270–£550). The sign is not predicted | Beyond 2 SD on any seed. That is a defect to find before anything is credited (R13: a raised belief makes the arm more cautious, so a margin rise is never read as a win on its own) |

**AUC on the 268 desk states: registered, and not reachable on this pair.** The 0.333 is the live
desk belief on 2019's 268 states (`the-live-renewal-belief-ranks-leavers-backwards`). On this pair
both halves share one reference run, and the desk logs the reference run's belief, so the desk's
belief cannot differ between the halves. **Prediction: ΔAUC = 0 exactly.** The probe does not emit
desk states, so this is stated and not measured.

The stronger claim does not depend on the pair. Suppose the switch were set on `CURRENT_POLICY`
itself. In 2019 the window is "prior only", one constant for every 2019 state. `learn_price_response`
is off there, so no slope applies. A per-year constant multiplier is monotone within the year, so it
cannot reorder 2019 states. **Prediction: the 2019 AUC on the 268 states moves by < 0.005** (ties at
a clamp are the only route). *Wrong if* a book with the switch on `CURRENT_POLICY`, graded by
`tools.grade_ending_term_belief_on_a_book`, reads a 2019 AUC that differs by more.

**The consequence, recorded against the item's own WHY (F11).** This remedy **cannot correct the
backwards-ranking row**. That row's cause is between ending types (`SEAT_RESULT_THE_RENEWAL_BELIEFS_ACROSS_BOTH_ENDING_TYPES_ON_372BEDA92F_2026-11-30.md`),
and a year-level window does not distinguish types. The item said this remedy could move B8's level
and correct a wrong row together. It can do the first at most.

## What the result decides

- **R0 or R0b fails.** The run is void and the wiring is re-read.
- **R1 holds as predicted.** The window does not close Q2. B8 stays at L2. The switch stays off.
  The Expert Hour's option 3 (split the row: the holdout takes B8 at L3 and the renewal correction
  moves to its own atom) becomes the recommended move, because remedy 1 is then more than a week out.
  The level offset's leading cause stays §4b's year prior plus §2's saturated cap term.
- **R1 refuted in the window's favour** (inside ±0.05 in a majority, with R0 holding and R2 inside
  its band). The switch is proposed for `VALUE_ARM_LEARNED_POLICY` and its capped sibling, as its own
  record.
- Whichever way R1 goes, no reading of 2024–25 is credited as fidelity. The world after 2024 is still
  unrefit (§4b).

## Reverse

Revert the build commit. The switch is off on every policy, so no standing run moves.

**Severity:** RECORDED · **Lane:** B_commercial · **Epoch:** 3 · **Atom:** `B14_the_renewal_belief_learns_its_price_slope_and_level`

# Pre-registration: inside the regime window, does measuring the whole renewal belief against the market's cheapest fix close B14's band residual? (2026-12-12, NOT RUN)

*Delivery seat, claim `b14-level-remedy-year-prior-and-saturated-cap-term`. This builds the next remedy
that B14's store names, the regime-window result's named cause: §4b's year prior plus §2's saturated cap
term. Knowledge: §4d of
`docs/market_research/what_a_household_compares_a_fix_renewal_against_and_where_the_renewal_belief_learns_its_level_2026-12-06.md`.
Nothing below has been measured.*

## What is built, and what is not

- **§2's saturated cap term.** The remedy is P1 (`renewal_belief_against_cheapest_fix`), which was built
  on 7 Dec. The regime-window pair held it off. Nothing new is built for the rate term.
- **The slope reference, decided: the cap does not stay.** New switch
  `DecisionPolicy.renewal_belief_slope_against_cheapest_fix`, off on every policy. B8's own move is booked
  at the desk and applied at the price against default × (1 − published best-deal gap), the reference P1
  gives the rate term. The reason, at real inputs, is §4d's table: against the cap, a market-parity offer
  reads −0.30 in 2019, 0 in 2022 and −0.09 in 2024.
- **§4b's year prior is not built.** §4c's gate is unchanged: no published fixed-account series exists. The
  next knowledge read is §4c GAP 3. Its share of the residual is predicted below to remain.

## The control, and its mutations

`tests/company/pricing/test_b14s_slope_reads_the_markets_cheapest_fix_behind_its_switch.py` (7 tests).

- **Partition leg.** A positive-gap quarter moves, a zero-gap quarter and a no-reading quarter keep the
  default, and pre-cap reads None. Each leg is asserted reachable.
- **The property.** An offer at the published cheapest fix reads an own move of 0 in every gap year.
- **Learning leg** through the real `_book_price_response`, **apply leg** by a spy at the chain, a Q4
  composition leg, an off-everywhere leg, and a **probe leg** (booked and applied together).
- **Mutation-proven on 12 Dec**, each mutant below made the file red:
  - `slope_reference_rate` ignores the switch: 5 red;
  - the chain's condition reads Q4's switch only: 1 red;
  - the probe sets the switch on the arms but not on the reference run's booking: 1 red.
- **End-to-end witness:** `test_policy_field_consumption.py::renewal_belief_slope_against_cheapest_fix`.

## The pair: three configurations, one variable per step

All three run `tools.decision_probe` at this build's landed sha, in the standing pounds keying, with P2 and
Q4 off.

| Config | Switches | What it is |
|---|---|---|
| `w` | `--renewal-belief-regime-window` | Remedy 1's on half, re-run at this sha, so nothing else differs |
| `wp` | `w` + `--renewal-belief-against-cheapest-fix` | P1 added. It reaches the probed arms only |
| `wps` | `wp` + `--renewal-belief-slope-against-cheapest-fix` | The slope's reference added. It is set on the reference run too, where it changes only what is booked (`probed_policies` refuses it if the reference would apply it) |

- **Seeds.** The pounds pair's four: default, 61001, 61002, 61003. The book and the world are the
  defaults.
- **Script.** `/var/tmp/b14ref/run_pair.sh` runs 12 probes serially. It writes
  `/var/tmp/b14ref/pair_summary.json` and then, always last, **`/var/tmp/b14ref/pair_done.txt`**, carrying
  the sha, the probe count and the failure count.
- **Queued** behind Q4's pair (`--awaits /var/tmp/b8q4/pair_done.txt`), so the two never share the box.
  Peak memory is about 4 GB a probe (remedy 1's `on_61003.time`). Expected wall time is about 24 h at about
  2 h a probe.
- **Baseline.** Remedy 1's on half at 8fdf9018f, which `w` should reproduce to within the drift since:

| seed | band residual (low / med / high) | 2019–21 | 2024–25 |
|---|---|---|---|
| default | 0.214 / 0.135 / 0.169 | 0.402 | 0.688 |
| 61001 | 0.270 / 0.172 / 0.265 | 0.450 | 0.652 |
| 61002 | 0.160 / 0.119 / 0.179 | 0.401 | 0.642 |
| 61003 | 0.226 / 0.188 / 0.244 | 0.366 | 0.795 |

## Predictions, written before any configuration ran

The residual is world − believed P(leave), as in `learned_residual_by_size_band`, with the same row
filter as the remedy-1 grade.

| # | Measure | Predicted | Wrong if |
|---|---|---|---|
| **V0** (void) | Row set (customer, term start, commodity) and every `flat` offer, across all three configs, every seed | **identical** | Any difference. The run is void |
| **V0b** (void) | Term starts before 2019: every believed field and every arm's offer, across all three | **identical** (no cap, so no gap and no reference to move) | Any row differs. Void |
| **V0c** (void) | `wp` → `wps`: `believed_p_retain_value`, `_capped`, `level_grid` and their offers | **identical**. The slope reference reaches only the arms that apply a learned slope | Any difference. Void, and the wiring is re-read |
| **B1** (P1 step, `w` → `wp`) | Mean learned residual 2019–21 | Falls by **0.10–0.30** on every seed. The belief rises where the cap saturated, and the lower offer lowers the world's own P(leave) | It falls by under 0.05 on any seed, or ends below −0.05 (overshoot) |
| B1b | Mean learned residual 2024–25 | Falls by **0.00–0.12** and stays **≥ 0.40** on every seed. P1 does not reach the year prior | It ends below 0.25 on any seed. That would refute §4b's prediction 3, and the year prior would not be the remainder |
| **B2** (P1 step) | Band residual, low / med / high | Falls on **≥ 8 of 12** band-seeds, by **0.02–0.10** on average | It rises on a majority of band-seeds |
| **B3** (slope-reference step, `wp` → `wps`) | Band residual | Moves by **under 0.03** on average per band. Inside the window, 2020–21 read the slope from 2019 alone, so the learned slope sits near its prior | Average move of 0.05 or more in any band. The slope would then carry more of the level than the window left it |
| B3b | `score_learned.learned_vs_value`, per seed | Moves within each seed's SD (£290–£400 on remedy 1's off half) | Beyond 2 SD on any seed. That is a defect to find before anything is credited |
| **B4** (the composite, `wps`) | Band residual | **Does not close.** A majority of the 12 band-seeds stay outside ±0.05, because the year prior is not built | A majority lands inside ±0.05. B14's L3 bar (all four seeds inside) is then re-read on this build, and the year prior was not the remainder on the band measure |

**Against the thesis (R13).** A higher belief makes the learned arm more cautious. A margin rise from that
is not a win on its own. Money (`learned_vs_value`, `capped_vs_value`) is reported for every step and
credited for none.

## What would change what we do

- **B4 refuted, and all four seeds inside ±0.05:** B14 is a candidate for L3 on this build, as its own
  Expert Hour. Adopting P1 and the slope reference on `VALUE_ARM_LEARNED_POLICY` is its own decision.
- **B4 holds, and B1b holds:** the remainder is the year prior. §4c GAP 3 (the 2017–19 engagement surveys)
  is the next read. No constant is calibrated to close the gap (§1, F11).
- **B1 refuted** (P1 barely moves 2019–21 inside the window): the saturated-cap explanation is wrong for
  the learned arm. Re-read the cause before anything else.
- **B3 refuted:** the slope reference matters more than the window allows. Pair it with P2 (centring)
  next, one step at a time.

## Reverse

Delete the switch, its probe flag, its test, its field-consumption entry and this record. No policy turns
it on.

**Relaunched after the 09:31Z restart (2026-12-12, delivery lane).** `b14-one-reference-pair` (sha in `/var/tmp/b14ref/landed.sha`, 0abcd07f35): it never started (it was waiting on `/var/tmp/b8q4/pair_done.txt`); its first launch died in the 09:31:46Z guest restart on 2026-12-12 before writing its artefact, so nothing was read from it. It was relaunched between 12:51Z and 12:58Z through `background.launch_long_job` (delivery lane, `relaunch-the-supplier-readings-the-0931-restart-killed`) at the same sha, command and artefact. **The relaunch is the first reading, not a second look at an answer**; the predictions above stand unedited. The `--awaits` on Q4's pair is dropped: it only ordered the two for box room, and memory admission now orders them. The two pairs write to separate directories and worktrees.

**Severity:** LATENT · **Lane:** W2_customer_generator · **Epoch:** 3 · **Atom:** `W2_30_per_household_half_hourly_electricity_and_seasonal_gas_shape`

# The floor-ordering control's matched pair is matched in its house, not its household, so its pass was one seed's draw (2026-12-08)

**What the control claims.** `test_premise_two_level.py`: the L1.1 floor is not looser for an electrically heated
home. The heat-pump home HP1 must be flattened no further than the gas home G1 before the floor fires
(`hp_critical <= gas_critical`), at seed 7 and three people.

**What was measured** (`/tmp/kettle_step/pair_probe.py`, seeds 1-12, C1 window, three people, full stock). This is the
same pair on each seed, at base (origin/main cf1c866c38) and after the one-person kettle step.

| | hp ≤ gas | mean margin (gas − hp) | seed 7 |
|---|---|---|---|
| Base | 4 of 12 | −0.006 | 0.339 vs 0.351 (+0.012) |
| Kettle step | 6 of 12 | −0.005 | 0.359 vs 0.351 (−0.008) |

Per-seed margins run −0.035 to +0.029 on both trees. So the ordering is a coin flip. The kettle change did not
move its distribution, but it did flip seed 7, the one seed the control reads.

**Why.** `behaviour_profile_for("HP1", ...)` and `("G1", ...)` draw wake time, routine offset, away days and the
appliance substream from the premise id. Only the house and the headcount are held. The pair differs in its
household as much as in its heating, and that household noise (sd about 0.02) is larger than any heating effect
the control could see.

**What changed in the test.** The ordering is now its own strict xfail,
`test_the_floor_ORDERING_holds_on_the_matched_pair`, which carries this table. The pins stay live.

**The repair, not built here.** Either (a) give the pair one behaviour profile, by drawing both from the same id
and switching only the heating, or (b) read the ordering as a 12-seed mean with its bound. (a) is the smaller
mechanism and the one the docstring already claims ("identical in every other respect"). Its test: the margin's
spread across seeds should collapse well below 0.02. If it does not, something other than behaviour separates them.

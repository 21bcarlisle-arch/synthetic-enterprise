**Severity:** LATENT · **Lane:** W2_customer_generator · **Epoch:** unassigned · **Atom:** `unminted`
**Knowledge:** none -- a wiring fact about which world path reads a household flag; the multipliers it carries are themselves unsourced (below)

# The one payment truth drops the fuel-poverty payment effect (2026-12-09)

Found while closing the collections-tone finding. This is the same defect on a different input.
`arrears_engine.payment_outcome` takes `fuel_poor`, which raises a household's DD failure
probability by `FUEL_POVERTY_DD_FAIL_MULTIPLIER` (1.3) and lowers its on-time probability by
`FUEL_POVERTY_ON_TIME_MULTIPLIER` (0.9). The engine's own draw passes it
(`_fuel_poor_for_bill`). The triad's draw does not: `simulation/payment_behaviour_source.
generate_payment_event` calls `_core_payment_outcome` with no `fuel_poor`. Since
`world_payment_truth.UNIFIED` (12 Oct), the triad has decided every bill it records, so the flag
reaches only the engine's fallback bills. Fuel poverty is its own per-household hash draw
(`household_segments.fuel_poverty_for_customer`), not part of income stress, so nothing else
carries it.

**Why it matters, and why it is not simply re-wired.** K2: omitting it asserts that fuel-poor
households pay like everyone else, which is probably wrong. But the two multipliers are labelled
in their own docstring as "a calibration CHOICE (NOT independently sourced)". Re-wiring them
would put an unsourced number into the canonical payment truth. Knowledge comes first: establish
from published evidence (DESNZ fuel poverty statistics, Ofgem's debt and arrears indicators by
payment method) whether fuel poverty predicts missed payments beyond the income stress the world
already draws. Then wire it, as a belief with a range, or record that income stress carries it.

**I cannot yet say** how much bad debt this moves. The first step is one pair of runs with the
flag passed and not passed.

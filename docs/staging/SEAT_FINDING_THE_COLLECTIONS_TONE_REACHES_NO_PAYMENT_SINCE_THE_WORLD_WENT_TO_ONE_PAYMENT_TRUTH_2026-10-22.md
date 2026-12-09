**Severity:** LATENT · **Lane:** W2_customer_generator · **Epoch:** unassigned · **Atom:** `unminted` · **Claim:** `why-the-four-non-offer-switches-decide-without-acting` (Lane 0 delivery)
**Knowledge:** none -- a wiring fact about which world path reads a company decision; no domain claim

# The collections tone reaches no payment since the world went to one payment truth (2026-10-22)

## What was found

The company decides a dunning-letter tone per bill (`decision_policy.tone_for`; CURRENT_POLICY
`tone_mode="ab_test"`). The world reads it through
`company/interfaces/collections_communication.collections_tone_for`, from one place:
`simulation/arrears_engine._resolve_bills` → `payment_outcome(..., tone, ...)`, where
`nudge_physics.tone_effectiveness_multiplier` lifts on-time payment for a household whose hidden
susceptibility matches.

Since `ded298ecd2` (12 Oct, `simulation/world_payment_truth.UNIFIED = True`), `_resolve_bills` takes
the triad's outcome (`told = wpt.truth_outcome(...)`) for every bill the triad decided, and calls
`payment_outcome` only for the rest (`wpt.LAST_COUNTS["fallback_bills"]`). The triad's own draws do
not read the tone (no module outside `arrears_engine` and `conversation_response` imports
`tone_effectiveness_multiplier` or `collections_tone_for`).

**Evidence.** Prereg §16's `all_on_save_odds_lower_bound` (tone split) and `flat` (firm only), both
at `4eb192b604`, are byte-identical on `total_bad_debt_gbp`, `provisioned_bad_debt_gbp`,
`payment_health_series` and `dd_balance_book`. Recorded in
`docs/staging/records/SEAT_PREREG_THE_PER_CUSTOMER_SWITCHES_ON_TOGETHER_AGAINST_FLAT_2026-10-21.md`
§17.

## Why it matters

The flat arm is described as removing "the per-segment framing and the per-segment tone". On the
shipped world the tone half of that difference is inert, so no arm can credit or charge the tone
A/B. `company/analytics/nudge_discovery.py` would be learning a lift from a lever the world no
longer answers. The 12 Oct correction was right about bad debt. It dropped this channel as a side
effect, and nothing said so.

## Which way to fix, unchosen

The triad's monthly payment draw could take the tone, so the lever survives the single payment
truth. Or the record could say that tone is not a lever in this world until it does. The first is a
world change, decided blind to company results (the baseline/curriculum split). Its
anchor is the nudge-physics tone range (+3–10pp), already sourced. **I cannot yet say** how many
resi bills are fallback bills. One instrumented run reading `wpt.LAST_COUNTS` answers that, and it
should be the first step.

## Settled 2026-10-24: the tone leaves the flat/per-customer switch set

**Which of the two.** The tone leaves the set. It does not ride on the new step.

The new step after the last rung (`collections_journey.PLAN_REOFFER_STEP`, K8:
`docs/market_research/company_debt_management.md`, "After the last rung") makes its offer through
`answer_plan_offer`. That door the triad does read, but the shipped world answers every offer None,
because no published take-up rate exists. Putting the tone on that offer would move a switch into
another act the world does not price. The difference would still do nothing.

**What changed.**
- `FLAT_SUPPLIER_POLICY` keeps CURRENT_POLICY's `tone_mode`, so flat and current now differ in
  retention and framing only.
- The control is keyed to the property, not to today's answer:
  `test_the_tone_differs_iff_the_payment_truth_reads_it` scans the files that decide a payment. Tone
  may differ between the arms only while one of them reads `collections_tone_for` or
  `tone_effectiveness_multiplier`, or while `UNIFIED` is off. Wire the tone into the triad and the
  test goes red until the flat arm is one tone again.

**What it does not do.** It does not make the tone a lever. That is the world change named above,
decided blind to company results, and it stays open. Prereg §16's `flat` arm was run with the firm
tone. By §17's byte-identical evidence that difference did nothing, so the §16 reading stands as it is.

## Closed 2026-12-09: the tone reaches the later settlement, where the evidence puts it

**The world change, made before any supplier result was seen.** The reminder-letter trials behind
the +3–10pp anchor were sent to people who had already missed a payment, and they measure whether
the debt was then paid. So the tone does not go back onto a bill's first on-time probability (the
engine's old placement, which came before any letter existed). It goes onto the triad's
later-settlement draw: a household whose hidden susceptibility matches the tone repays a larger
share of its failed bills (`nudge_physics.tone_settlement_uplift`, added to `repaid` in
`later_settlement_date`). The automatic DD re-presentation comes before any letter and is not
moved. Switch: `world_payment_truth.DUNNING_TONE_MOVES_THE_LATER_SETTLEMENT`, on. K8:
`NUDGE_PHYSICS_BENCHMARKS.md`, "Where a dunning letter's tone acts", which also files the GAP that
no published trial measures a tone *matched to the household*.

**Numbers at real inputs** (3,000 synthetic households × 24 months at HIGH stress, failed bills
only): repaid share 0.4886 → 0.5197 (empathetic) / 0.5125 (firm) on pay-on-receipt, and 0.9608 →
0.9749 / 0.9712 on DD. Matched households gain 3–10pp, and the book gains about 1.4–3.1pp.

**The flat arm is one tone again** (`FLAT_SUPPLIER_POLICY.tone_mode = "firm_toned"`), as
`test_the_tone_differs_iff_the_payment_truth_reads_it` required once the triad read it.

**The triad's pinned figures.** On the shipped world the first block does not move. The old-world
block (35% tiers, flat 0.5) moves its ageing gap 0.1629 → 0.1513, so the switch is off for every
later block, following that file's convention.

**Not done here.** Tone changes whether a failed bill is
later repaid, so it can now reach `total_bad_debt_gbp` through the repayments the one truth
carries. That is a prediction, not a measurement, until a book pair is run. Found beside it:
`SEAT_FINDING_THE_ONE_PAYMENT_TRUTH_DROPS_THE_FUEL_POVERTY_PAYMENT_EFFECT_2026-12-09.md`.

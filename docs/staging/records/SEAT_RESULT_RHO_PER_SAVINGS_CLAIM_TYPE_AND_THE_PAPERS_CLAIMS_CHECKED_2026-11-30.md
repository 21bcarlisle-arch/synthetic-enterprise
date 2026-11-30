**Severity:** LATENT · **Lane:** H_harness · **Item:** `seat-finding-paired-comparisons-are-not-checked-as-a-class-for-shared-state-and-disturbance`

# ρ per savings-claim type, and the paper's claims checked against its full text (2026-11-30)

Increment 3 of the director's 29 Nov steer (items 2.4 and part of 1.4). This follows
`SEAT_RECORD_PAIRED_COMPARISON_SITES_AND_THE_SHARED_DISTURBANCE_REQUIREMENT_2026-11-30.md`.

## The paper, read in full

The source is arXiv 2611.24778 v1, read at `arxiv.org/html/2611.24778`. The text was verbatim through
Thm 3.4 and in the appendix tables. Section 4 and the conclusion were read through a summary. The
advisor's seven readings:

| Claim | Verdict | Where |
|---|---|---|
| Counterfactual ≈ observed + (μ(a′) − μ(a)) under the same disturbance, when the forces are additive | VERIFIED. "To first order", and exact for an additive response | Eq. 1, 6; Prop. 3.2, Eq. 11 |
| Factual-only data cannot answer it: a minimax lower bound | VERIFIED | Abstract; §3.3; App. E.5 |
| Counterfactual R² 38–46% → 86–96% on four simulators | VERIFIED, after the readout. Feature-space correction is lower | Table 5 |
| The failures are discontinuities, coordinate folds, and disturbances that scale the command | VERIFIED | Abstract; Table 1; Table 4; App. E.4 |
| ρ = residual-reuse squared error / squared error of the predictor without the outcome | VERIFIED as ρ = trVar(Δ)/trVar(Y(a′)). The denominator is the **exact** conditional mean, an oracle, not a fitted model | Thm 3.3, Eq. 14 |
| Gain-fault ρ 0.497 and 2.006 against predicted 0.5 and 2 | VERIFIED (HandReach). Bootstrap 95% intervals [0.45, 0.54] and [1.86, 2.15] | Table 4 |
| "Factual logs alone cannot certify that the interaction is small" | CLOSE WORDING ONLY: "Factual data bound it only from below … Certifying a small interaction therefore needs another source of information" | §3.2 |

The K8 note (§11 of `docs/market_research/proving_and_showing_household_savings_2026-10-25.md`) no
longer marks these claims [unverified]. The last one is quoted in the paper's own words.

## What was built

`tools/savings_claim_interaction_ratio.py` (harness only; W7). It takes forks: for each household
and disturbance draw, the observed Y(a), the world's Y(a′), and the claim's estimate. It returns:

- ρ for **the claim as computed**, and ρ for the paper's **residual reuse** (the mean difference added
  to the observation). The two are reported apart because they are different estimators. Re-pricing
  the observed volume evaluates the difference *at* the observed disturbance.
- a household-bootstrap 95% interval. An upper end at 1 or above grades OVERCLAIMING.
- **per-household effect RMSE and the worst household beside the book totals** (steer 1.4, as
  Fork-JEPA's worst-zone error).
- `world_cannot_defeat` when the fork equals the claim on every draw. That grade is **never `holds`**.

The control is `tests/tools/test_savings_claim_interaction_ratio.py`. All four grades are reachable.
The gain fault reads its analytic ρ on both sides of 1: 0.84 against 0.80, and 2.09 against 2.00.
Each was proven able to fail by mutation, run 30 Nov. Disabling the identical-fork branch failed two
tests, and disabling the overclaiming branch failed two.

## household_value_share: the only claim type today

**Graded `world_cannot_defeat`, ρ = 0.** The fork's volume is the observed volume by construction.
The demand path takes no tariff, price response follows the cap rate, and ToU shifting conserves the
day's kWh. The residual-reuse ρ is 0.0083 = (1 − 1/1.1)², matching its analytic value. Filed as
`docs/staging/SEAT_FINDING_THE_WORLDS_DEMAND_NEVER_READS_A_HOUSEHOLDS_OWN_TARIFF_SO_NO_FORK_CAN_DEFEAT_THE_SAVINGS_CLAIM_2026-11-30.md`.

**What it would read if the world coupled demand to the tariff charged.** This is a synthetic book of
300 households × 12 draws, priced at £0.27/kWh. The fork's volume is moved by SERL's elasticity
quartiles. The volume spread across draws (CV) is not measured (GAP), so it appears as two values.

| default/paid | e | CV | ρ claim [95%] | ρ reuse | worst hh £ | claimed total | true total | grade |
|---|---|---|---|---|---|---|---|---|
| 1.1 | −0.099 | 0.03 | 0.124 [0.118, 0.130] | 0.007 | 11.29 | 262,606 | 234,008 | holds |
| 1.1 | −0.223 | 0.03 | 0.643 [0.612, 0.676] | 0.005 | 25.44 | 262,606 | 198,189 | holds |
| 1.3 | −0.099 | 0.03 | **1.158 [1.102, 1.217]** | 0.043 | 33.88 | 666,614 | 580,821 | **overclaiming** |
| 1.3 | −0.223 | 0.03 | **6.354 [6.048, 6.678]** | 0.031 | 76.32 | 666,614 | 473,363 | **overclaiming** |
| 1.3 | −0.223 | 0.10 | 0.578 [0.550, 0.606] | 0.031 | 79.13 | 666,771 | 473,474 | holds |
| 0.9 | −0.223 | 0.03 | 0.588 [0.560, 0.618] | 0.008 | 25.44 | −320,962 | −256,545 | holds |

Two readings. First, the re-pricing claim's error is a **bias**: a household that pays less uses more,
so it would have used less on the default tariff. ρ therefore grows as the volume spread shrinks.
Second, ρ alone can show `holds` while the book total is overstated by a quarter (1.1, −0.223:
262,606 against 198,189). Hence the totals and the worst household are printed beside ρ, not instead
of it.

## Still to do under the item

- Wire per-household effect error into the other paired grades in the inventory: `noise_floor`,
  `size_term_paired_floor`, `run_price_ladder`, `grade_per_customer_switch_seeds`. The function exists
  here, and those tools are not yet changed.

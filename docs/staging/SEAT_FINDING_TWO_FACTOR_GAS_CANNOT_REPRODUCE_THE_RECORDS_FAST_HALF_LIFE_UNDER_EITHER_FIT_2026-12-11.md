**Severity:** LATENT · **Lane:** W1_market_weather · **Epoch:** unassigned · **Atom:** `unminted`
**Knowledge:** `generating-weather-and-price-years` -- K8 page `docs/market_research/a_stochastic_model_of_gb_gas_power_carbon_and_weather_and_their_forward_curves_2026-12-10.md` §A.9

# Two-factor gas cannot reproduce the record's fast half-life under either fit

**Found 11 Dec by the worker building step 3** (delivery-lane direction `stochastic-world-step-3-gas-two-factor`, landed `2d6e38e1e`). `sim/stochastic_gas.py` (default OFF) fits the approved
Schwartz-Smith gas process jointly to daily SAP and Ofgem's weekly 12-month forward, crisis excluded. It was graded
on the prereg's gas facts at M = 1,000 under all three reversion labels.

Fact 7, the month-deviation half-life, is 2.68 d on the record. The generated band95 is [3.59, 5.94] for the joint
fit and [2.95, 4.50] for the SAP-only control. That is outside the 99 band under both, so the prereg's rule fails on
gas alone. The joint fit also misses fact 1 (VR 30 d, rank 1.6%). The control instead misses 5 and 9. Fact 14 passes
under both, so the forward is not too predictable.

**Why it matters downstream.** Power (step 4), carbon and the forward curve all read gas. The remainder item's
15-fact grade would hit this miss with nothing attributing it.

**Done means.** Add ONE medium factor to the Kalman and the generator: mu_t = psi mu_{t-1} + sigma_mu z_t, observed in
SAP and loaded into the forward by its own delivery-mean term. Change nothing else. Refit jointly and regrade facts
1-2, 5, 7, 9 and 14 at M = 1,000 under all three labels. Record the result in A.9 beside the prediction already filed
there: fact 7 comes inside the 95 band without pushing fact 1 out. If it fails, the second one-variable run is SAP
observation noise floored away from its zero bound. Default OFF. The curriculum is unchanged.

## Graded, 11 Dec: the one-variable medium-factor run REFUTES A.9's prediction

`fit(medium=True)` (`python3 -m sim.stochastic_gas 1000 --medium`, default OFF). It adds ONE factor, μ, observed
in SAP and loaded into the forward by its own delivery-mean term. Nothing else changes. Joint refit; M = 1,000; the
"none" label shown. The 5-year and 2-year labels move no row by more than 4 points of rank.

| Fact | Record | Band95, rank | Two-factor joint (A.9) |
|---|---|---|---|
| 1 VR 30 d | 0.401 | [0.364, 0.596], 13%: IN | MISS |
| 2 VR 365 d | 0.322 | [0.080, 0.548], 79%: IN | IN |
| 5 tail quantile ratio | 6.77 | [4.29, 5.57], 100%: **MISS, outside 99** | IN |
| 7 fast half-life | 2.68 d | [3.02, 4.61], 0%: **MISS, outside 99** | MISS, outside 99 |
| 9 ACF of abs return, lag 5 | 0.155 | [0.015, 0.131], 99.8%: **MISS, outside 99** | IN |
| 14 forward error sd | 0.240 | [0.105, 0.383], 68%: IN | IN |

**What the fit did.** The fit did not produce a medium factor. It produced ψ = 0.9974 (a 266-day half-life) with
σ_μ = 0.025 per day. χ went fast: φ = 0.763, a 2.6-day half-life. σ_ξ fell to 0.40, and SAP observation noise and
forward noise both stayed at their zero bound. So the forward's slow information moved into μ, and χ fell back to
roughly the SAP-only control's speed (3.0 d). The generated paths then behave like the control's: fact 7's band
fell by about 0.6 d at its lower edge and 1.3 d at its upper edge, but stayed above the record. Facts 5 and 9 fail
as the control's did, with tails too thin and volatility clustering too weak (turbulent sd 0.097, spells 5.0 d).

**Against the predictions filed in the prereg before the run:**
- A.9's (fact 7 inside 95, fact 1 not pushed out): **refuted** on fact 7. Fact 1 did come inside.
- The worker's (fact 7 stays outside 95, its median falls by less than 0.5 d, fact 1 stays inside): **held** on
  fact 7 and fact 1. The median clause was probably **wrong**: the median is 3.71 d now, and the two-factor joint
  median was not printed in A.9. Both edges of the band fell by 0.6 d or more, so the median almost certainly fell
  by more than 0.5 d. The mechanism I gave, χ turning fast again as in the control, is what the fit did.
- **The prereg's rule fails on gas, now with three facts outside 99 rather than one.** The medium factor is not the
  fix. Default stays OFF and the curriculum is unchanged.

**Next one-variable run (unchanged from "Done means"):** SAP observation noise held away from its zero bound, on
the two-factor joint fit. Every fit so far puts σ_sap at ≈0. An i.i.d. day-level noise is the one component that
lowers the month-deviation AR(1) directly instead of trading one persistent factor for another. Prediction, filed
here before that run: fact 7 comes inside the 99 band, and fact 9 falls by at least 0.02 in median, because noise
dilutes volatility clustering.

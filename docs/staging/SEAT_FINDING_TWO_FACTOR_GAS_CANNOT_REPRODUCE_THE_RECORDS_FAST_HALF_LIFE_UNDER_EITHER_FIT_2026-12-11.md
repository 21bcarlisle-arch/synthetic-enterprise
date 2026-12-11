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

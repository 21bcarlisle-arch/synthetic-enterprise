**Severity:** LATENT · **Lane:** W2_customer_generator · **Epoch:** 3 · **Atom:** `W2_30_per_household_half_hourly_electricity_and_seasonal_gas_shape`
**Knowledge:** what-a-house-does-to-its-energy

# The prebound gas reference is unsourced and 11% above the cap model's pre-crisis gas rate (2026-12-01)

Found while building the electricity counterpart for
`worker-finding-an-electric-heated-fabric-home-prices-its-prior-bill-at-the-gas-rate-and-runs-two-to-four-times-serl`.
The K8 page is
`docs/market_research/what_an_electric_heated_home_paid_last_year_is_priced_at_electricity_rates_2026-12-01.md`
(G1).

## The defect

`simulation/premise_trace.REFERENCE_UNIT_PRICE_P_PER_KWH = 4.0` ("pre-crisis domestic gas unit rate")
names no source. The electricity rate beside it is now read from Ofgem's cap model
(`ofgem_cap_unit_rate_composition.json`): the median of the six capped DD periods before 2021-10-01,
including VAT. On that same basis gas is **3.59p** (ex-VAT 2.856-3.927, median 3.416). So 4.0 sits
11% high, and every gas home's prior-year bill reads 11% over what the cap would have charged it. Its
bill pressure, and its prebound rationing, are higher than the published rate supports.

It sits inside the pre-cap SVT band in `svt_rates_active_passive_2016_2025.md` (3.8-4.2p, ±15%), so
4.0 is not absurd. It is unattributed and on a different basis from its sibling.

## The arm, when drawn

Read gas through the same function on the same periods, giving 3.59p. One variable. Prediction,
written before any run: gas-heated fabric homes' annual level rises by under 2%, because few gas
homes sit near the £1,200 reference. Electric homes do not move.
Kept out of the electric build on purpose: changing both at once would leave neither result
attributable.

**Severity:** LATENT · **Lane:** B_commercial · **Epoch:** 3 · **Atom:** `B5_shaped_cost_benchmark_value_add`

# The hedge bid-ask cost charges the full spread as the cost of crossing from mid

*Worker tick, 9 Dec 2026, found while sourcing B5's friction (K8 note:
`docs/market_research/what_the_cap_assumes_an_efficient_supplier_pays_to_buy_its_shape_2026-12-09.md`).*

## What the code does

`company/trading/hedge_decision.py:26-28,87-94` says the company "buys at ask (not mid)" and charges
`min(1.5%, 0.5% + 0.2% × tenor_years)` of the forward price. At a 12-month tenor that is 0.7%. The charge is booked
per term (`company/trading/forward_book.py`, `total_bid_ask_cost_gbp`).

## What the evidence supports

The in-tree anchor `docs/market_research/findings/bid_ask_spread_2026_06_23.md` (Ofgem Wholesale Market Indicators,
and CMA 2016 Appendix 7.1) measures the **full** bid-offer spread: Q+1 0.25–0.60% in normal markets, and Season+1
and Season+2 at or below 0.5% under the market-making obligation. Buying at ask instead of mid costs **half** of that,
about 0.13–0.30%. Ofgem's cap allows 0.39% on electricity and 0.32% on gas for transaction costs in total (Annex 2
workbook, tab `3a Allowances`, unchanged from 2019 to 2027).

So the per-trade cost in the code is about 2–5 times the half-spread the anchor supports, and about 1.8 times the
cap's whole transaction allowance at 12 months. The anchor's own comparison table (line 87) compared the model's
figure against the full spread, which is how the factor of two got through.

## Why it matters, and in which direction

Overstated friction makes hedging look worse than it is, which is the direction that cuts against our own thesis
(F11). No published claim is flattered by it. It has to be fixed before B5 nets friction against a benchmark, because
otherwise B5 would subtract it twice over. Changing it moves every book's hedge cost, so it should land as a one-variable
change with a stated prediction, not mixed into another build.

## Done means

The ask-versus-mid charge is half of a sourced full spread by tenor, with the constant's origin declared. A pair
run, with only this change, shows the change in `total_bid_ask_cost_gbp`, predicted before the run.

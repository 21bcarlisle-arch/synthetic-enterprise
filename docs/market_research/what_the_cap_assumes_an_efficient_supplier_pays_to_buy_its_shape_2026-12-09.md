# What the cap assumes an efficient supplier pays to buy its demand shape

**Knowledge:** hedging-forward-market

*Worker tick, 2026-12-09, for `B5_shaped_cost_benchmark_value_add` (L0, DISCOVER/FRAME only; BUILD is epoch-gated).
K8's knowledge step before any build. The July frame (`docs/design/B5_SHAPED_COST_BENCHMARK_FRAME.md`, finding 4)
said a shaping premium "has zero hits in the tree and must be ... sourced externally". This note sources it.*

## What is meant, said before any number

B5 asks whether trading added value. To answer, you need a **benchmark**: what the book's demand would have cost if
it had been bought by a stated, mechanical rule. **Value added** is then the trading result minus that benchmark, net of
friction. The benchmark has to be one a real supplier could compute from public data. Otherwise it is the world's
ground truth, and it cannot cross the seam.

GB already publishes such a rule. Ofgem's default tariff cap sets its wholesale allowance as the cost an efficient
supplier would bear if it bought the cap's demand shape by a fixed hedging strategy, plus fixed uplifts for what that
strategy leaves open. This page sets out that rule. It does not choose it as B5's benchmark. That choice is a design
decision, stated at the end.

## Source

Ofgem, *Annex 2 – Wholesale cost allowance methodology* (workbook), November 2026 edition:
https://www.ofgem.gov.uk/sites/default/files/2026-11/annex-2-wholesale-cost-allowance-methodology.xlsx. It is linked
from Ofgem's "Energy price cap (default tariff) levels" page. Fetched 2026-12-09. The allowances tab and the demand
tab were parsed directly from the workbook's XML, and every figure in the table below is the workbook's own cell
value. A delegated reader read the other tabs (index construction, backwardation and the version notes), and those
statements are marked as such.

## 1. The index: what is bought, and when (ESTABLISHED unless marked)

- **Electricity: a 70/30 baseload/peak mix.** Tab `3b Demand` reads: "Electricity - peak / baseload split … Share
  of contracts: Peak 0.3, Baseload 0.7" (cells C18 and D18, read directly).
- **Quarterly products, weighted by profile-class demand** (PC1 and PC2 for electricity, Xoserve annual load profiles
  for gas), re-estimated each period. *Read by the delegated reader.*
- **The observation window changed twice.** The workbook carries the earlier indices beside the current one:
  - "6-2-12" (6-month observation) from the cap's start.
  - "7-1-12", "not to be extended beyond … 31/08/2022" (Ofgem letter, 15 March 2022: "to reduce the volume risk faced
    by suppliers").
  - "3-1.5-12" from the move to quarterly caps.
  The numbers read as observation months, lag months and hedge horizon in months. The workbook does not spell that
  out, so this reading is INFERRED. *Read by the delegated reader.*
- **Backwardation** is a separate allowance: the 3-1.5-12 index minus the 3-1.5-3 index. A £9 deadband applied from
  Q4 2022 to Q2 2026 and was removed from Q3 2026 (Ofgem consultation "energy-price-cap-methodology-backwardation-deadband").
  *Read by the delegated reader.*

## 2. The uplifts: what the strategy leaves open (ESTABLISHED, tab `3a Allowances`, read directly)

These are fractions on the index. **They are the same in every period from January–March 2019 to January–March 2027**
(columns F to AE). Only the risk allowance (2022–23) and unidentified gas move.

| Uplift | Electricity (single-rate and multi-register) | Gas (non-PPM and PPM) |
|---|---|---|
| Seasonal (gas: quarterly) to monthly shaping | 0.2322% | 0.7944% |
| Monthly peak/baseload to hourly shaping | 4.1608% | no line |
| Re-hedging at day-ahead | 0.2869% | 3.3946% |
| Imbalance | 1.3104% | 0.1175% |
| Transaction costs | 0.3936% | 0.3155% |
| *Sum of the five (simple sum; the workbook's combining rule was not read)* | *6.38%* | *4.62%* |
| Additional risk allowance, direct fuel | 1% (higher in Apr 2022–Mar 2023 per the delegated reader) | 1% |
| Additional risk allowance, backwardation | 1% | 1% |
| Unidentified gas | n/a | 2% in 2019; 3.62% from Oct 2026 |

What these say in words:
- **Shaping is 4.4% on electricity.** That is what Ofgem allows for turning a 70/30 quarterly block into the hourly
  shape of domestic demand. It is on top of an index that already holds 30% peak. So it is **not** the same quantity
  as this project's measured shape premium over **baseload** (2–11% per delivery year since 2021, PC1 on spot;
  `what_a_baseload_hedge_at_the_published_forward_leaves_open_for_domestic_demand_2026-11-14.md`). The cap's shape
  over baseload is its 30% peak weighting plus 4.4%. Comparing the two needs the peak–baseload forward spread, which
  that page did not carry. **GAP**: not computed here.
- **Imbalance is 1.3% on electricity and 0.1% on gas.** These are the published allowances for forecast error that
  reaches cash-out.
- **Transaction costs are 0.39% on electricity and 0.32% on gas.** This is the whole allowance for executing the
  strategy, applied once to the index. The basis behind it (spread crossed, number of trades) is **NOT FOUND**. It
  would be in the 2018 decision document, which was not read.

## 3. What this establishes against the code (read, not run, 2026-12-09)

- **No benchmark exists yet.** `company/trading/shaped_cost_benchmark.py` is absent, and no company or saas module
  mentions a shaped cost or a shaping premium.
- **The R12 hazard the frame named is still live.** `company/risk/hedge_policy.py::company_evolve_hedge_fraction`
  still reads actual against naked (spot) results into the next hedge fraction. `saas/reporting/segment_report.py:162,200`
  still publishes `hedging_value_add_gbp = actual_net - naked_net` gross of every friction.
- **The model charges about twice the published friction per trade (finding filed).** `company/trading/hedge_decision.py:26-28,87-94`
  charges `0.5% + 0.2% per year of tenor` (0.7% at 12 months) as the cost of "buying at ask (not mid)". The in-tree
  anchor (`findings/bid_ask_spread_2026_06_23.md`, Ofgem WMI and CMA 2016) measures the **full** bid-offer spread:
  Q+1 0.25–0.60% in normal markets, and Season+1 and Season+2 at or below 0.5% under the market-making obligation.
  Crossing from mid to ask costs **half** the full spread, about 0.13–0.30%. So the code's ask-versus-mid cost is
  about 2–5 times what the anchor supports, and about 1.8 times the cap's entire transaction allowance (0.39%) at a
  12-month tenor. The error makes hedging look worse than it is. That is the direction that works against our own
  thesis (F11), so no published claim is flattered by it. It still has to be fixed before B5 nets friction, because B5
  would subtract it.

## 4. What the record does not say (GAPs)

1. **How a real desk is judged.** No published source was found saying that a GB supplier scores its trading against
   the cap's wholesale index or against a shaped cost. That practice is industry lore. It is a practitioner question
   (K4), asked only after Cornwall Insight's and suppliers' published accounts have been searched, which was not done
   here.
2. **2016–2018.** The default tariff cap starts in January 2019, so there is no published benchmark for the world's
   first three years. The prepayment cap (from April 2017) had its own wholesale method, which was not read.
3. **The derivation of the five fixed uplifts** (Ofgem 2018 decision, Annex 2) was not read.
4. **The peak–baseload forward spread over 2019–2025.** It is needed to put the cap's shape on the same base as the
   project's measured shape premium.

## 5. What this means for B5's design (choices, with reasons; no build)

- **Benchmark: the cap's own rule, applied to the book.** It is published, it is mechanical, and it was computable by
  any supplier at the time. That makes it wall-safe, unlike a benchmark built on realised spot. The 14 Nov page also
  shows a baseload hedge's gain against floating is `P_base - F`, independent of shape. So a benchmark that buys the
  cap's 70/30 strategy and is scored before the uplifts isolates timing skill from shape.
- **Friction: the cap's five uplifts are the sourced day-one charge** against the benchmark, replacing the frame's
  "must be sourced" placeholder. The company's own bid-ask model is corrected to half-spread first (the finding).
- **Pre-2019 is a stated gap.** B5 reports "no published benchmark" for 2016–2018. It does not extend the 2019 rule
  backwards.
- **R12 stays the load-bearing control.** The ledger ships with an import guard of the `test_carbon_not_a_target`
  shape, proven against `hedge_policy.py`, in the same change as the ledger.

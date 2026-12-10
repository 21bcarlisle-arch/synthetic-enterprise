# Collateral and margin calls in 2021-22: who was called, which way, and what killed GB's suppliers

**Knowledge:** collateral-and-margin-calls

**date**: 2026-12-09
**domain**: treasury / wholesale hedging
**atom**: `B6_collateral_cash_death_loop` (DISCOVER; `loop_stage: idle`, no build code)

The B6 frame (2026-07-29) lists the real-world figures a build must fetch, not assume. This note
reads two primary sources and corrects a claim the atom has carried since it was minted.

## Sources read

- BIS Bulletin No 77, Avalos, Huang and Tracol, *Margins and liquidity in European energy markets
  in 2022*, 13 Sep 2023 (9 pp).
  https://www.bis.org/publications/bulletin-77-margins-and-liquidity-european-energy-markets-2022.pdf
- Oxera for Ofgem, *Review of Ofgem's regulation of the energy supply market*, May 2022.
  https://www.ofgem.gov.uk/sites/default/files/2022-05/Review%20of%20Ofgems%20regulation%20of%20the%20energy%20supply%20market_May%202022.pdf

## Mechanics (BIS p 2-3)

- VM "is paid in cash and settles marked-to-market profits and losses: when prices rise, VM is paid
  by those holding short positions to those with long positions, and vice versa."
- IM "must be posted by market participants upon initiating positions, regardless of their
  direction", is "typically sensitive to price and volatility", and holders "may be asked to post
  additional IM to maintain their positions". IM calls are a systemic liquidity drain; VM calls are
  "mainly a distributional impact of liquidity between counterparties".
- "VM needed to be paid immediately – typically within 24 hours. This maturity mismatch between
  traders' assets and liabilities led to significant liquidity strains."

## Sizes (BIS p 2-4, front-month futures)

| Quantity | Before 2021 | 2022 | Peak |
|---|---|---|---|
| TTF average daily VM calls | EUR 24m | ~EUR 392m (H1) | EUR 3.4bn (one day) |
| German power average daily VM calls | ~EUR 5m | >EUR 1bn (after invasion) | EUR 9bn |
| TTF IM per MWh | ~EUR 5 (early 2021) | | EUR 145 (EEX), EUR 79 (ICE) |
| TTF daily IM calls | ~EUR 0.6m | >EUR 40m | EUR 1.3bn |
| German baseload daily IM calls | ~EUR 50m avg | | ~EUR 6bn |
| IM ratio (IM / contract value) | "rarely exceeded 20%" before Sep 2021 | ~60% gas, ~50% power (Mar 2022) | |

Who paid: "These extraordinary VM payments fell on traders with short positions in futures, which
were often Gazprom customers or electricity generators, with long positions in the physical
market." State backstops: Uniper EUR 19bn; Denmark DKK 100bn, Sweden SEK 250bn, Finland EUR 10bn
guarantees; the UK's GBP 40bn scheme, "no firm took part" (p 5).

## Why GB's 2021 suppliers failed (Oxera)

- Sample: GBP 1.5bn of SoLR levy claims, 82% of all claims Sep-Dec 2021, ~60% of affected customers
  (p 7, fn 14).
- Shared characteristics (p 7): "(i) negative equity balances in the years leading up to their
  failure; (ii) poor liquidity (current ratios and low levels of working capital); (iii) over-reliance
  on their customer credit balances to finance their operations; and (iv) either unhedged, or not
  substantively (i.e. more than 50% over nine months or more) hedged, positions."
- Appendix A6: of those reporting, seven of the 15 failed suppliers were unhedged or hedged under six
  months; Ampower, Avro and GOTO hedged beyond nine months but under 50% at that horizon; Together,
  PFP, Simplicity and Orbit held over 50% for nine months or more. Green Supplier had 0% of demand
  hedged for Q4 2021 to Q2 2022 (July 2021 RFI). Together failed despite a well-hedged book because
  SVT demand under the cap was uncertain.
- p 28: "some of the suppliers that have recently failed with (partially) hedged positions in
  commodity markets held valuable in-the-money derivatives at the point of failure."
- The review was searched for collateral, margin call, credit support and route-to-market: none
  of those appear as a cause of failure. "Liquidity" appears as balance-sheet liquidity (current
  ratio, working capital, credit balances), not as collateral calls.

## What this corrects

1. **B6's real-world twin** said the collateral death "actually killed several real GB suppliers
   (the mark-to-market P&L survived; the cash did not)". The record does not support that for GB
   domestic suppliers in 2021: they were long, the price rose, and their hedges gained value. The
   documented case of paper gains with cash running out is the 2022 European **short** side
   (Uniper and the Nordic generators). The twin is corrected in the map.
2. **`company_treasury_risk.md` section 3** gave a 2022 IM peak of "60-80% of notional". BIS gives
   ~60% for gas and ~50% for power in March 2022. That note is corrected beside the claim.

## Gaps

- GB domestic suppliers' split between cleared and bilateral or intermediary hedging, and the
  intermediaries' credit terms. Not published, and it decides whether IM applies at all.
- ICE NBP and UK power margin history in 2021-22. ICE's public tables are current only.
- Whether any GB domestic supplier met VM stress on the late-2022 to 2023 fall. No published
  account found.
- GB supplier committed facility sizes. The commons' GBP 5-50m RCF range has no primary source.

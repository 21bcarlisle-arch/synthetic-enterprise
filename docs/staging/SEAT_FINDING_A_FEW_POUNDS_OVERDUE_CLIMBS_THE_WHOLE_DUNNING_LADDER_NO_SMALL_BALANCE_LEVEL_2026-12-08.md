**Severity:** LATENT · **Lane:** C_customer_ops · **Epoch:** 2 · **Atom:** `EP4_collections_journey`
**Knowledge:** debt-and-collections (`docs/market_research/debt_and_collections.md`; no small-balance level is sourced there, checked 2026-12-08)

# A few pounds overdue climbs the whole dunning ladder: there is no small-balance level (2026-12-08)

Found by the EP4 Expert Hour of 2026-12-08 (`docs/design/simplifications/EP4_collections_journey.yaml`, EH-M1).

`select_dunning_step` (`company/billing/arrears_engine.py`) chooses a step from days overdue alone; no
amount enters it, and `collections_journey.py` opens a journey on any missed bill. On the published book,
OCC-86ff01fa0246 gets a final notice on 2019-01-16 and the top rung (prepayment by Consent or a debt
agency) on 2019-02-19 at 1.20 GBP overdue; the reviewer counted 14 final-notice or top-rung steps under
4 GBP, the smallest at 0.56 GBP. A collections head flags this on sight: no real desk sends a final notice
over pennies, and doing so is a complaints risk under SLC 0.

**What is not known.** No published source in the repo gives the level a GB domestic supplier holds
small balances under, or what it does with them instead (carry to the next bill, suppress the step,
write off). That is the first step: a knowledge question (K8), not a number to pick. If nothing
publishes it, the code should carry the gap by name rather than a threshold that looks established.

**Disposition:** open; the research and the mechanism have landed (2026-12-08). The research is
`company_debt_management.md`, "Small balances and households on the PSR". Nothing publishes a level:
Ofgem asks only that recovery be "fair and proportionate". The desk's level is
`collections_journey.SMALL_BALANCE_LEVEL_GBP = None`, and with it the escalation rungs are
withheld below a set level (control: `test_a_small_balance_or_a_psr_household_is_not_escalated.py`).
It is off, so OCC-86ff01fa0246 still climbs live. The remaining step is a practitioner's figure
(K4), which becomes the starting point, or a published one if found.

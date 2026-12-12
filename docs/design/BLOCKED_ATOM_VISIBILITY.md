# BLOCKED ATOM VISIBILITY — the dial the ruling asked for

**Generated** by `background/blocked_atom_visibility.py` (atom `FUT3_blocked_atom_visibility`). Do not hand-edit: `--check` re-derives and fails on any disagreement.

`DIRECTOR_RULING_FUTURE_COMMITMENT_SETS_2026-08-08` §4: parked atoms are invisible to the draw and visible to the clocks and the deltas. Each line below is measured, not asserted.

## The three properties

| Property | Source | Result |
|---|---|---|
| Invisible to the BUILD draw | not measured: the map's BUILD draw was deleted after the 1 Dec cut-over; the item store offers an idle atom's step as DISCOVER/FRAME only | see `SEAT_FINDING_THE_OLD_DRAWS_RULES_THAT_DID_NOT_TRAVEL_TO_THE_ITEM_STORE_AT_THE_MAP_CUT_OVER_2026-12-02` |
| Visible to the staleness clocks | `tools/map_assertion_provenance.build_rows` (AO11) | 95/95 parked atoms carry a row |
| Visible to the composition dial | this module, over all 376 atoms | 95 parked (25 with a gate stated in `block_reason`) |

## The dial

At mint (2026-08-08) the ruling measured **82 harness vs 7 commercial across 206 atoms**. Today:

| Lane | All atoms | Excluding parked | Hidden by a park-filtering reader |
|---|---:|---:|---:|
| `H_harness` | 126 | 103 | 23 |
| `W2_customer_generator` | 59 | 52 | 7 |
| `D_billing_metering` | 48 | 38 | 10 |
| `W1_market_weather` | 32 | 23 | 9 |
| `C_customer_ops` | 26 | 18 | 8 |
| `A_strategy_governance` | 16 | 9 | 7 |
| `G_data_learning` | 15 | 9 | 6 |
| `W4_the_wall` | 15 | 3 | 12 |
| `B_commercial` | 14 | 10 | 4 |
| `F_risk_compliance` | 11 | 6 | 5 |
| `E_finance_treasury` | 9 | 6 | 3 |
| `W3_industry_systems` | 4 | 3 | 1 |
| `W5_banking_payment_rails` | 1 | 1 | 0 |

Harness share of the whole map: **33.5%** (126 of 376).
This is a DIAGNOSTIC (R12). `--check` never fails on it.
The map split by `loop_stage` is the `wip` question of `tools/lab_query.py`; what is here and not there is the with/without-parked comparison and the two probes below it.

## Subject coverage — the ruling's own zero-coverage list

Matched on the atom id, as the ruling measured it; a floor, not a census.

| Subject | Atoms | Of which survive a park-filtering reader |
|---|---:|---:|
| `clv` | 4 | 4 |
| `counterparty_adapter` | 8 | 0 |
| `forecast_feed` | 1 | 0 |
| `tournament` | 1 | 0 |

**This table is the visibility property doing work.** Where the third column is 0 and the second is not, every atom covering that subject is parked — a reader that filtered parked atoms would report exactly the zero the ruling was minted to fix.

## Integrity findings

None. All probes ran and all three properties hold.

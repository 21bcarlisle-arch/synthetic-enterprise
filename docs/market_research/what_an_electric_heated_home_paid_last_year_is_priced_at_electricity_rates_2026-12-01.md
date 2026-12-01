**Knowledge:** what-a-house-does-to-its-energy

# What an electric-heated home paid for last year's heat is priced at an electricity rate

K8 page for `worker-finding-an-electric-heated-fabric-home-prices-its-prior-bill-at-the-gas-rate-and-runs-two-to-four-times-serl`
(atom `W2_30`), written 2026-12-01 before the build. The question: **at what unit rate does the world
price an electric-heated household's own prior-year heating bill, the input to its prebound
response?**

## What the world does today

`simulation/fabric_demand_path.build_fabric_series` builds each year's comfort constraint from the
previous year's heating-fuel kWh times `premise_trace.REFERENCE_UNIT_PRICE_P_PER_KWH` (4.0 p/kWh,
"pre-crisis domestic gas unit rate"). For a gas home the kWh is its gas. For an electric-heated home
the kWh is its whole electricity, still priced at 4.0p. So a 26 MWh storage home "paid" £1,040,
under the £1,200 affordability reference, and heated to full SAP comfort.

## What is published

- **P1. Pre-crisis single-rate electricity, direct debit, ex-VAT, per cap period.** Ofgem's Default
  Tariff Cap level model v1.31, as read into
  `docs/domain_artefact_library/regulatory/ofgem_cap_unit_rate_composition.json`
  (`by_payment_method.direct_debit`, GB median of 15 regions, reproduces the published cap levels).
  The six capped periods before the October 2021 rise: 15.723, 17.666, 16.986, 16.766, 16.152,
  18.004. Median 16.876p ex-VAT, **17.72p including 5% VAT**.
- **P2. Gas on the same basis.** Same artefact, `gas_by_payment_method.direct_debit`, same six
  periods: median 3.416p ex-VAT, **3.59p including VAT**. The ratio of electricity to gas across
  2016-2021 is 4.4 to 5.7.
- **P3. Multi-register (Economy 7) aggregate.** `ofgem_cap_multi_register_unit_rates.json`, same
  periods: median 15.69p ex-VAT, 16.47p including VAT, 7% under single-rate. That artefact says its
  column is not checked against a published Economy 7 series.
- **P4. The VAT rate.** Domestic fuel is 5% throughout 2019-2021 (`price_cap_enforcement.DOMESTIC_VAT_RATE`).

## What is not established (GAP)

- **G1. The 4.0p gas reference has no source of its own.** On P2's basis it is 3.59p, so 4.0 is about
  11% high. It sits within the pre-cap SVT band in `svt_rates_active_passive_2016_2025.md` (3.8-4.2p,
  ±15%). Correcting it moves the gas homes, so it is not part of this one-variable build. It is filed as
  its own finding.
- **G2. Which bill an electric-heated household anchors on**: the whole electricity bill or only the
  heating share. Gas homes are priced on their whole gas (heat, hot water and cooking), so the world
  prices electric homes on their whole electricity. That is the bill the household sees. Not
  established either way.
- **G3. The 0.35 response and the £1,200 affordability reference** were set for this mechanism, not
  read for electric homes. They are unchanged here.

## The choices the build makes, and why

1. **Electricity is priced at P1's 17.72p, read from the artefact at import, never typed.** Median of
   the capped DD periods that start before 2021-10-01, including VAT, which mirrors "pre-crisis" in
   the gas constant's own definition.
2. **Single-rate, not multi-register, for storage homes.** The world bills its storage homes
   single-rate today (`a_storage_heated_homes_default_tariff_is_two_rate.md`, measured: all 537 term
   rows). The household's reference is the bill it was sent. When E2 (a) gives those homes an E7
   tariff, the reference should follow it (P3, 7% lower).
3. **Gas is untouched** (G1), so the arm moves one variable.
4. **The rate follows the heating commodity of the day the kWh was used**, so a home whose boiler is
   swapped mid-window carries each year at the right rate.

## What would refute it

This is the finding's pre-registration (P1-P4 in the finding), unchanged. P1: the fabric storage and
direct-electric 2022 medians fall from 19.6 and 29 kWh/day to between 12 and 22. P3: gas-heated
fabric homes do not move.

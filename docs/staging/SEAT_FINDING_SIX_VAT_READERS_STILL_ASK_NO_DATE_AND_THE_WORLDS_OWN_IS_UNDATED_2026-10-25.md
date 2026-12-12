**Severity:** LATENT · **Lane:** D_billing_metering · **Epoch:** unassigned · **Atom:** `unminted`

*Triage, 20 Nov 2026 (supplier batch 3, docs/staging/SEAT_RECORD_TRIAGE_OF_THE_SUPPLIER_FINDINGS_BATCH_3_2026-11-20.md): **parked**. Premise true: invoice.py:51, dd_review.py:56,101, dd_review_outcome.py:349,373, tariff_comparison.py:34,40, renewal_rate_chain.py:311, dual_fuel_bill.py:275 and price_cap_enforcement.py:176 still ask no date; so does the gate itself (domain_invariants.py:1325). Unreachable until a run passes Oct 2026, which waits on EP16 forward years. Code-fixable early. Knowledge gap: yes (a bill spanning 1 Oct 2026). Revisit 2026-12-18.*

# Six VAT readers still ask no date, and the world's own reader is undated

*Delivery seat, 2026-10-25. Left over from landing the dated domestic-electricity zero rate
(SI 2026/987, 2026-10-01 to 2027-03-31) in `uk_vat_rates.json` `dated_exceptions`.*

`company.compliance.domain_invariants.vat_rate_for_segment` now takes `fuel=` and `on=`, and
honours the exception when it gets both. `renewal_rate_chain.cap_ceiling_ex_vat` passes both. The
other readers still call it with the segment alone, so they get 5% for a forward electricity day
in the window:

- `company/billing/invoice.py:51`: the bill's own VAT;
- `company/billing/dd_review.py:56,101`;
- `company/interfaces/dd_review_outcome.py:349,373`;
- `company/pricing/tariff_comparison.py:34,40`;
- `company/pricing/renewal_rate_chain.py:289` (`_stayer_default_ex_vat`);
- `company/billing/dual_fuel_bill.vat_rate_for_supply`, which reads `VAT_RATE_BY_MARKET` and has no
  date.

The world's reader is undated as well: `simulation/price_cap_enforcement.DOMESTIC_VAT_RATE` is
the reduced rate on every day. That makes it the world's half of the same rule, which is the VAT
shape CLAUDE.md names.

No current run is wrong, because 2016-2025 lies outside the window. Every forward year that
reaches 2026-10 is wrong. HMRC lets a bill that spans 1 Oct 2026 be split by the date the energy
was consumed, so a dated biller has to apportion the period, not just read one day.

A second edge to know about: `get_cap_unit_rate_for_date` carries the last published window
forward, and that window is Oct-Dec 2026, inclusive of 0%. So from 2027-04-01 the ex-VAT ceiling
drops by 1/1.05. The carried-forward figure has the wrong VAT basis for that date. The fix belongs
with the forward-years cap path, not with the reader.

## Re-measured 2026-12-12 (delivery seat)

The list above is partly paid and the window is now 2026-10-01..2027-06-30, not to 03-31 (the
commons was amended). The bill path is now dated: `invoice.py`, `dual_fuel_bill.vat_rate_for_supply(on=)`
and `monthly_bill_assembly`. In this landing, the two readers that price a single day now pass
`fuel=`/`on=`: `dd_review_outcome.opening_monthly_amount` (as_of) and
`renewal_rate_chain._stayer_default_ex_vat` (term_start). The control is
`tests/company/pricing/test_point_priced_vat_readers_are_dated.py`, and each revert is caught.

**Still owed:**
- `dd_review.priced_annual_inc_vat_at_rates` and `_blended` price a YEAR. One date is the wrong
  answer there, so the fix is to apportion the year's days across the window. They take no dates
  today.
- `tariff_comparison` lines 34/40 are an undated segment default. Its callers need the date.
- The world's `DOMESTIC_VAT_RATE` has six readers in `simulation/`, which is sim-lane work.

## Every company reader is dated, 2026-12-12 (delivery seat)

- `dd_review.priced_annual_inc_vat_at_rates` and `_blended` take `fuel=` and `period_start=`. They
  read VAT one day at a time through the new `domain_invariants.vat_rates_by_day`, and
  `priced_annual_for_review` passes the bill's `commodity` and the review date. At real inputs
  (2,700 kWh, £240/MWh, 50p/day): a £872.03 electricity year starting 2026-10-01 becomes £840.97,
  with 273 of its 365 days zero-rated. A year straddling either edge becomes £851.32 or £851.43.
  Gas, a 2024 year and a year starting 2027-07-01 come out unchanged to the bit, so no
  2016-2025 run moves. Spreading kWh evenly understates the zero-rated share, because the window
  holds the winter. Weighting by season is a GAP.
- `tariff_comparison._vat_rate` averages the 365 days from `as_of_date`. `unit_rate_from_forward`
  no longer has the undated default argument it computed at import time.
- The class control is `tests/architecture/test_every_company_vat_reader_can_be_asked_the_date.py`.
  Every company/saas call to `vat_rate_for_segment` must pass `on=`, or sit in a function that also
  reads a dated rate. Reverting any of the four readers turns it red, and so did reverting
  tariff_comparison on disk.

**Only the world reader remains:** `simulation/price_cap_enforcement.DOMESTIC_VAT_RATE` and its
readers. That is sim-lane work and is not done here. It stays open as this finding's last leg.

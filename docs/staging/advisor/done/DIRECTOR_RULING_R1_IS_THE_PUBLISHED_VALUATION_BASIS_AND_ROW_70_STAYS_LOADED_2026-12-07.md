**Severity:** BLOCKING · **Lane:** A_strategy_governance · **Epoch:** unassigned · **Atom:** `unminted`

# [DIRECTOR-RULING] R1 becomes the published valuation basis, and row 70 stays always loaded in CLAUDE.md

**Type:** RULING, through the advisor channel. The director's words, from chat, Mon 7 Dec 07:55 GMT:

> "Yes, keep"

These are his answers to the two open `for_the_director` rows, read fresh at 07:55. The advisor put them to him as "Reply 'yes, keep' and I'll relay both":

1. **`ep1-r1-is-a-reporting-switch-and`: YES.** Switch `EP1_SHOCK_MONTHS_SET_ASIDE_IN_THE_VALUATION` on as the published EP1 valuation basis, per the row's recommendation.
   - Date the basis change on the page where the series changes basis.
   - The row's own condition still binds: if any decision is found to read `three_horizon_clv`, it becomes a pricing input and returns to the paired R1-on/R1-off run before it stays on.
   - The advisor's check at 07:54 found readers only in `company/analytics/customer_value_view.py` and `saas/reporting/annual_report.py`, which are reporting.
2. **`claude-md-row-70-the-interconnection-review-stays-always-loaded`: KEEP.** Row 70 stays in the always-loaded CLAUDE.md. The E-e cut proceeds with it in.

Close both rows with this file as the resolution.

## Done

*Delivery seat, Mon 7 Dec.*

1. **R1 is on.** `EP1_SHOCK_MONTHS_SET_ASIDE_IN_THE_VALUATION = True` in
   `company/analytics/customer_value_view.py`. To reverse it, set it to `False`.
   - The annual report's EP1 section now prints which margin basis the run was valued on, read
     from the run's own newest snapshot (`margin_rate_in_use`). It also prints that the published
     series changed basis from R0 to R1 on 2026-12-07 (`EP1_R1_BASIS_CHANGED_ON`).
   - The control is `tests/saas/reporting/test_three_horizon_clv_section.py::test_the_section_dates_the_r1_basis_change_and_names_each_basis`.
     It covers three cases: R0, R1, and a run that does not say which.
   - `tests/company/analytics/test_the_shock_window_rate_is_built_and_on.py` (renamed from `_off`)
     asserts the switch is on and that both positions can still be reached.
   - The row's condition still binds. If a decision comes to read `three_horizon_clv`, it returns
     to the paired run.
2. **Row 70 stays** in the always-loaded CLAUDE.md. Nothing changed, because it is already there.
3. Both `for_the_director` rows are closed with answer code `yes`, and this file is the resolution.

Decision: measurement yes

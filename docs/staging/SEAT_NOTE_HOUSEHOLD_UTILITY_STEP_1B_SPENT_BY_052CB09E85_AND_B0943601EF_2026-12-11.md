# Household-utility step 1b was drawn after all three of its parts had landed (11 Dec)

**Severity:** RECORDED · **Lane:** W2_customer_generator · **Epoch:** unassigned · **Atom:** `unminted`

- `household-utility-step-1b-engagement-fidelity` was drawn at about 02:00Z. Both of the commits that do its work are ancestors of origin/main:
  - **(a)** The engagement propensity now follows age and social grade: 052cb09e85 (10 Dec, 22:15Z).
  - **(b)** The three engagement types are banded on that propensity, and `engagement_type` is in `SEGMENTS`: b0943601ef (11 Dec, 01:38Z).
  - **(c)** The monthly time-pressure state is drawn. Its share stays None (GAP-T1). This is also b0943601ef.
- This tick ran `--premise-spent ... b0943601ef` and released the item. No work was redone.
- The landing went through salvage, so it never wrote the signal that the successor
  `household-utility-step-2-couple-renewal-shopping` waits on. This tick wrote
  `/var/tmp/se-landed-household-utility-step-1b-engagement-fidelity.sha` = b0943601ef, so step 2 can now be drawn.

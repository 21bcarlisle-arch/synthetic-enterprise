**Severity:** LATENT · **Lane:** B_commercial · **Epoch:** 3 · **Atom:** `B8_discovered_price_sensitivity_holdout`

# The flat-supplier run test is red on origin: five flat-arm renewals carry a no-offer reason outside STOPPED_BEFORE_THE_CUT

*Delivery seat, 7 Dec 2026, found while running the company suite for P1 (claim
`renewal-belief-p1-cheapest-fix-reference`). Not caused by P1: reproduced on a clean worktree at
origin `a2e997fff2` with the same numbers. Not fixed here.*

## What

`tests/company/policy/test_the_flat_supplier_policy_makes_no_retention_offer.py::test_a_run_under_the_flat_supplier_makes_no_retention_offer`
fails on origin:
`{'current': {'no_room': 0, 'offers': (16, 16), 'past_the_cut': 20}, 'flat_supplier': {'no_room': 16, 'offers': (0, 0), 'past_the_cut': 5}}`.
The flat arm makes **no offer** (offers (0, 0)), so its zero still holds. The leg goes red only on
`past_the_cut == 0`: five no-offer reasons fall outside `STOPPED_BEFORE_THE_CUT`.

## Leading hypothesis (by reading only, not run)

`B8_BLIND_HOLDOUT_ON_IN_THE_STANDING_POLICY` went True on 2026-11-30, and `FLAT_SUPPLIER_POLICY` is built
from CURRENT_POLICY with `replace`, so it inherits the blind coin. A held renewal logs
`held_out_blind_before_treatment` (`simulation/run_phase2b.py` ~4992). That coin is drawn *before* the
cut by design, but the reason is not in the test's set. If so, the remedy is one of:
(a) add the reason to `STOPPED_BEFORE_THE_CUT`. This is honest only if the coin is in fact pre-cut on the flat arm.
(b) Keep the flat arm from drawing a holdout coin over renewals it would never treat. A coin with no treatment
arm has no meaning, and it changes which renewals the flat twin logs.
(b) touches PER_CUSTOMER_FIELDS and the B11 comparison, so read it against the B11 and B8 records first.

## Done means

Count the five reasons in one 2016-2017 flat run and record them here. Then choose (a) or (b) from that
count and land it with the test green. The run takes about 17 minutes.

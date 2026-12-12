**Severity:** LATENT · **Lane:** D_billing_metering · **Epoch:** 4 · **Atom:** `D48_billing_accuracy_the_company_measures_what_it_billed_against_what_was_used` (with B7)
**Knowledge:** home-moves -- `docs/market_research/home_moves.md` §8.9 (the void and the incoming occupier's first bill)

# Pre-registration: the move-in over-bill with `bill_void_days_to_the_owner` on (2026-12-12)

Filed before any book has the switch on. No arm has run. The switch, its control and the code trace
are in `docs/staging/SEAT_FINDING_VOID_DAYS_ARE_ESTIMATED_ON_THE_INCOMING_OCCUPIERS_ACCOUNT_2026-12-12.md`.

## What is measured, said first

**An occupier first bill** is the first bill on an `OCC-` leg that has at least one occupied day. With
the switch on, that is the first bill without `void_billed_to_owner`. With it off, it is the leg's first
bill, as in bd3e294d7. The population graded is the estimated ones with a world read, built by the
coupling tool's `move_bills`, as in bd3e294d7. Its signed error is billed kWh minus metered kWh over
the bill.

**Base:** 1f50f65dec. On it, the 119 estimated move-in first bills sum to +19,446 kWh (mean +163). By
signature, 45 metered 0 (+11,081), 24 metered under half the registry rate (+6,646) and 50 metered at
least half (+1,719, mean +34).

**Arm:** a flag-off twin and a flag-on arm at the commit that lands the switch, with the same seed and
world. Only `DecisionPolicy.bill_void_days_to_the_owner` differs. Grading the arm against 1f50f65dec
instead voids the comparison.

## Predictions

1. **Off is byte-identical.** The twin's bills equal those of a run at the parent commit. The
   control's off leg and the four-book probe (HEAD's module against this one) say so.
2. **The 45 zero-metered bills leave the occupier population.** Each becomes a `void_billed_to_owner`
   bill at 0 kWh billed, error 0. The occupier's first bill moves to their first occupied month.
3. **The straddling bills shrink to the occupied days.** The 24 partial bills' sum falls from +6,646
   to between -500 and +2,000 kWh. The occupied-day estimate errs as the 50 occupied bills do, about
   +34 each, which gives about +800.
4. **The headline falls from +19,446 to between +1,500 and +4,500 kWh.** Mean per occupier first bill
   is +20 to +60 kWh, against +163. n is 100 to 140, because the population is redefined by item 2.
5. **The occupiers' first catch-ups move toward zero by at least 15,000 kWh in total.** The void
   estimate leaves their run, so the credit at their first actual read shrinks by about what the void
   billed.
6. **No occupier first bill's estimate period starts before the occupier's start date.** This holds
   on every bill, by construction (the control's on leg).

## Refuted if

- Item 1 fails: any off bill differs from the parent's.
- The headline stays above +6,000 kWh, or the mean stays above +80.
- Any bill marked `void_billed_to_owner` bills energy.
- A straddling bill's estimate covers a day before `supply_start`.

## Not predicted, read and reported

- `account_held_from` moves to the occupier's start, so which account held EBSS on a void-start 1st
  can move. Read the EBSS credit total on `OCC-` legs on both arms and report the difference.
- The DD level set from a first bill can move. Report the count of `OCC-` legs whose first level
  differs.

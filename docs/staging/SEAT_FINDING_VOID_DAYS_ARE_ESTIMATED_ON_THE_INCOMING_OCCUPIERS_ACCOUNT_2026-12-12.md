**Severity:** LATENT · **Lane:** D_billing_metering · **Epoch:** 4 · **Atom:** `D48_billing_accuracy_the_company_measures_what_it_billed_against_what_was_used` (with B7)
**Knowledge:** home-moves -- `docs/market_research/home_moves.md` §8.9 (the void and the incoming occupier's first bill)

# The owner's void days are estimated on the incoming occupier's account (2026-12-12)

**Answer: yes, a defect.** The incoming occupier's first bill covers the void days. The world settles
those days as the owner's, but the company bills them on the occupier's account: it estimates them at
the registry EAC and nets them in the occupier's catch-up. In law, void energy is the owner's (or the
unnotified outgoing tenant's), never the incoming occupier's (`back_billing_and_liability.md` §9.1:
Electricity Act 1989 Sch 6 para 3(1), SLC 24.1-24.2; Citizens Advice: "You don't have to pay for
energy that was used before you moved in"). This answers item 2 of "What this leaves" in
`docs/staging/records/SEAT_PREREG_WHY_MOVE_IN_FIRST_BILLS_OVER_BILL_2026-12-12.md` (bd3e294d7).

## The trace, from the code (line numbers are HEAD 121116d139)

1. **The world opens the occupier's account on the move date.** `incoming_occupant_record` sets
   `acquisition_date=move.move_date` (`sim/customer_state_layer.py:602`).
   `_admit_incoming_occupant` (`simulation/run_phase2b.py:3387`) puts the leg on supply from then,
   records `"account_opened"` (`:3454`) and the occupier's start, `void_end(...)`, in
   `_void_until[leg]` (`:3409`).
2. **The void rows sit on the occupier's leg.** Every settled row of the `OCC-` leg before the
   occupier's start goes through `as_void_row` (`simulation/run_phase2b.py:6349`). That sets 0 kWh,
   the standing charge, and `void_owner_charge_gbp` (`sim/customer_state_layer.py:542-569`). The
   rows keep the `OCC-` customer id.
3. **The seam hands the company the rows, keyed by that id.** `company/interfaces/sim_interface.py`
   carries no move-in or void field. The void marker reaches the company only on the settled row,
   which `build_monthly_bills` already reads for `void_owner_share` (HEAD
   `company/billing/monthly_bill_assembly.py:1339`).
4. **The company bills every row of the leg from the move date.**
   - The rows are partitioned per customer per month (`:849`). So the occupier's first bill starts on
     `account_opened`, the account is "held" from the move date (`:903`), and the opening read is the
     day before it (`:918`).
   - A void month with no read is estimated at the registry EAC over the void days: the period
     starts at the bill's start (`:1150`), and with 0 kWh true it is priced at the rows' tariff
     (`:1255`).
   - It joins the occupier's estimated run (`:1289`).
5. **Who is asked for it.**
   - A wholly void month names no payer (`void_owner_share` 1.0), so nobody is asked for its
     estimate.
   - In a month that straddles the void's end, `void_owner_share` is the void's standing charge over
     the month's settled revenue (`:1339`). `payer_ask_gbp` asks the occupier for the rest of the
     billed total (`simulation/arrears_engine.py:1072`, `:1104`), which includes the estimated energy
     for the void days.
   - At the occupier's first actual read, `_resolve_catchup` nets the whole run, void months
     included, against their account (`:452`). The over-estimate for months nobody was asked to pay
     comes back as a credit on the occupier's bill.

So the over-bill bd3e294d7 measured is the void. Its 45 zero-metered first bills are wholly void
months, and its 24 partial ones are straddling months. Those 24 are the ones the occupier is asked
to pay.

## The fix, default off

`DecisionPolicy.bill_void_days_to_the_owner` (`company/policy/decision_policy.py`), passed to
`build_monthly_bills(void_days_to_owner=...)` through `simulation/run_phase4c_on_phase2b.py`
(`void_days_to_owner_request`, both billing calls and the in-loop rebuilds). With it on:
- A wholly void month is the owner's bill, on its settled standing charge and 0 kWh
  (`void_billed_to_owner`). It names no payer, and the occupier's reads, estimated run and catch-up
  never see it.
- A straddling month is estimated from the occupier's start date.
- The occupier's opening read, their first read window and `account_held_from` all start on their
  start date.

No seam change. The company reads the void marker it already read. The supplier is taken to know the
occupier's start date by the time it bills the period, which errs toward the supplier knowing more
(§8.9, choice 37; when a supplier learns of a void is GAP 5 in `back_billing_and_liability.md` §9.4).

**Control:** `tests/company/billing/test_void_days_are_billed_to_the_owner_not_the_incoming_occupier.py`,
four tests.
- One partition assertion covers the wholly void, straddling and occupied branches.
- With the switch on, no estimate or catch-up covers a void day, and a straddling actual read opens
  the occupier's window and opening read on their start.
- With the switch off, the void is estimated as before.
- Off is byte-identical to the default, and on is inert on a book with no void.

**Five hand mutations all fire:** the void-month branch, the estimate period, the read window, the
opening read, and `account_held_from`. A sixth was an equivalence and was removed, not kept: spreading
the straddle estimate over occupied rows only changes no bill total, because the rate is the same on
every row.

**Byte-identity against the parent's module:** HEAD's `monthly_bill_assembly.py`, loaded beside this
one, gives identical JSON on four books (the void book, its no-void twin, the straddle-read book, and
`test_a_void_stubs_estimate_is_priced_at_its_own_tariff`'s book).

## What is not done here

- **The grade.** It needs one flag-off/flag-on pair at the landing commit. No saved book holds the
  records to re-bill, and a run does not fit this turn. The predictions are filed first:
  `docs/staging/records/SEAT_PREREG_VOID_DAYS_OFF_THE_OCCUPIERS_FIRST_BILL_2026-12-12.md`. The pair is
  handed on as the next item.
- **The owner's bill is not addressed to anyone.** The company holds no landlord record
  (`back_billing_and_liability.md` §9.5), so the void's cost stays with the supplier, as before.
- **G8.20 and G8.21** (§8.9): how often an opening read arrives at a change of tenancy, and whether
  an unread void is estimated or deemed at its standing charge. The switch takes the void as read at
  0 kWh, which is the world's settled value. A practitioner question for the director if the grade
  makes it matter.

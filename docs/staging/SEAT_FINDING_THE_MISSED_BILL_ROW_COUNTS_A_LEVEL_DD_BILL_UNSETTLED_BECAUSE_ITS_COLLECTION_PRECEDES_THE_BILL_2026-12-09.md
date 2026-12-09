**Severity:** LATENT · **Lane:** D_billing_metering · **Epoch:** 4 · **Atom:** `unminted`

# The missed-bill row counts a level-DD bill as unsettled, because the collection comes before the bill

*Delivery seat, 9 Dec 2026, draw `grade-the-f371a8c924-head-book-through-the-publisher`. Read on the f371a8c924
book, re-graded with every publisher page step (`/var/tmp/se-headbook-f371-regrade/inv_printed_payledger.json`).*

**What the row does.** `INV_HOUSEHOLD_PAGE_MISSED_BILL_WAS_NOT_SETTLED` (`tools/domain_invariant_runner.py`,
`_unsettled_by`) counts a bill as met only by cash dated **from its issue date to its due date**. A level direct
debit is a set monthly amount collected on its own day. On PROS-2019-0318 that day is the 24th, and the bill it pays
is issued on about the 2nd of the next month. So every collection lands **before** its bill is issued, and the row
reads all of them as unsettled. On that household it counts 75 of 76 bills unsettled at 2022-12-31. The page,
correctly, prints "73 of 76 bills paid, 2 returned, 3 missed". It reads its level-DD rule from
`payments_and_direct_debit_2026-10-25.md`, "A returned level direct debit".

**What it costs.** The row only breaches when the page prints MORE missed than unsettled. An inflated
"unsettled" therefore only makes the row more permissive. On this book that is 6 flags ("fewer missed than unsettled")
and 0 breaches. A page that over-counts a level-DD household's misses passes as long as its count stays below about
every bill. That is how the 9 Dec driver's "0 of 76 bills paid, 76 missed" breached by only 1 and nearly passed. The
control is blind on the population where the page is most likely to be wrong.

**The fix the row needs.** Read a level-DD bill as met by the page's own rule: a successful level collection taken on
its scheduled day, and no return on the bill. Then add a control that goes red with the pre-issue window restored, on
a fixture whose collection precedes its bill. The row's owner is D_billing_metering. It does not hold the publish:
it flags and does not breach.

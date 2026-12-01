# W2_11's stale gap re-taken at 0690162cf6: the population moved, so the ledger keeps 204b68cca's row (2026-12-01)

The doorbell's RUNG 4b asked for a re-take of the stale row `W2_11_payment_behaviour_source` with
`python3 -m tools.couple_w2_11_d5 --write-ledger`. It ran (rc 0, 4m13s, default 4,000 customers),
and it wrote this:

| | 204b68cca (26 Nov, published) | 0690162cf6 (1 Dec) |
|---|---|---|
| gap (balanced detection error) | 0.0584 | 0.0061 |
| raw miss rate | 0.0190 (6 of 316) | 0.0 (0 of 1,035) |
| false-flag rate | 0.0979 (1,007 of 10,290) | 0.0122 (103 of 8,425) |
| truth size | 316 | 1,035 |
| universe (customer × period) | 10,750 | 12,000 |
| excluded | 144 | 2,540 |

`background.gap_ledger_reconciler` then graded the row `support_changed`, not CURRENT. The truth set
more than tripled and the universe grew by 1,250. **This is a different measurement under the same
name, not a refresh**, so the ledger change was put back to HEAD's bytes and nothing was published.

**We cannot yet say why the population moved.** The two files the reconciler watches changed in
four commits since 204b68cca: 6403750a49, 018f332e35, b4ba8cb4f3 and 7f90f9563a. Between them they
change the final-bill ask, the mover's part-payment base and the ageing predictor's set. None of
those obviously adds 1,250 cases or 719 true failures to a standalone 4,000-customer draw. The cause
is probably upstream, in `simulation/` payment or budget code that the reconciler does not watch.
That is a guess, and it is untested.

**What would settle it.** Run `couple_w2_11_d5` at 204b68cca and at 0690162cf6 with the same seed, and
bisect the commits between them on `truth_size`. After that, decide whether the new population IS
the row's population. If it is, re-take the row and land it, with the old and new figures side by
side.

The second row in the same rung, `tools/couple_value_based_pricing.py` (never_landed), ran and
**refused to write**: "the map does not declare B10_competitor_switching_response -> B4_competitor_field
(it says None). Writing the row would invent a coupling." That refusal is correct. The row needs a
twin declared on the map first, which is a map decision for the seat and not this re-take. Its
reading on 0690162cf6: price-belief gap 1.020 (company 0.2772 against no-skill 0.2718), which is
worse than the flat rule. The run was not fit to price: 195 of 1,022 accounts were at the highest
margin.

**Severity:** LATENT · **Lane:** B_commercial · **Epoch:** unassigned · **Atom:** `unminted`

# P1 at book level fails as registered, because the book logs the contracted rate and not the strike

Filed by the worker tick on 2 Dec 2026 under the delivery-lane direction
`grade-p1-book-level-then-delete-losses-switch`. The book is the weights book at 9942fd3f73
(`/var/tmp/se-weights-book/run_output.json`, longjob weights-book-9942fd3f7, losses on, weights
published). The pinned worktree had already been removed when this was written. The grader is
`/tmp/p1_grade_seat/grade.py` (not committed: a one-shot reader), run against that commit's code.

## The pre-registration, and what the book says

Pre-registered on 2 Dec, before the book existed: across ended electricity fixed terms with a
recorded company forward, the median of logged strike over recomputed strike is **1.000 ± 0.002**,
and **at least 95%** of terms fall in **0.98–1.02**.

| | registered | read |
|---|---|---|
| terms graded | all with a forward | 550 of 550 (none lacked a forward or a rate) |
| median ratio | 1.000 ± 0.002 | **1.0200** |
| share in 0.98–1.02 | ≥ 95% | **60.0%** (330/550) |

**P1 fails as registered.** Under the direction's rule the switch stays:
`COMPANY_PRICES_SETTLEMENT_LOSSES` has not been deleted.

## Why it fails: the instrument, not the switch

The term log carries the forward but not the strike. So the "logged strike" was read from
`rate_decomposition_log.unit_rate_original` where the chain moved the rate, and from
`account_state_log.unit_rate_gbp_per_mwh` otherwise. Both are the rate **after**
`company/interfaces/renewal_rate_chain.decide_renewal`. A first term won by the campaign is the
**quote** (`renewals.contracted_first_term`): a ladder forward plus opex, not the notice-date
forward the log records. Three causes, each named:

1. **B12's bad-debt allowance on resi terms.** In `run_phase2b.py`, a resi first term with no
   learned belief is priced on `company/pricing/default_belief.PRIOR_LOSS_RATE = 0.020`. On
   **161 terms, all 2016 starts, the ratio is exactly 1.0200 to 1e-9.** Each has its own forward.
   The two SME terms (C5, C6) carry no allowance and read **1.0000**. Later resi terms spread
   over 1.003–1.027, which is the learned belief replacing the prior.
2. **First terms struck at the campaign quote.** These are the PROS-* rows without a chain entry.
   Ratios run 1.07–1.36 because the quote's forward and opex line are not the logged forward.
3. **The chain's other writers.** Portfolio premium, recovery surcharge and the cap clamp are the
   rest of the spread, mostly 2017–2025.

**The mechanism holds where it can be read directly.** Through
`company.pricing.renewal_desk.quote_renewal`, at C1's and C5's logged inputs (2016-01-01,
F = 51.366, published policy 20.30, network resi 34.788 / SME 43.0), the door gives **114.0209 /
122.2329**. That is the recomputed on-strike to the penny. The off arm's median ratio is 1.0616,
with 3 of 550 terms in band. The exact 1+PRIOR identity on 161 terms with 161 different
forwards is only possible if the recorded forward is the one that reached each strike with
losses on. **This reading was made after the answer was known, and it is not a substitute grade.**
It is the evidence for the recommendation below.

## Part (2) of the direction: the represented book passes

`represented_book.represented_campaign_wins` = **373.0**, and the campaign's funnel wins
(`book_growth_campaign.json`, summed over `by_year[].funnel_wins`) = **373**.
`campaign_accounts_unmatched` = **[]**. `settled_households` = 254 = the campaign's settled `wins`.

## Recommendation

Stamp the pre-chain strike on each `term_margin_log` row (`unit_rate_struck_gbp_per_mwh`, the
`FixedRateStrike` value before the ceiling and chain), beside the forward a7068896be added. Then
re-register P1 on that field, unchanged in its band, and grade it on the next default book. If it
holds, delete the switch as the direction says. Until then the switch's off arm is a second code
path, and it costs one `if` in `energy_cost_per_metered_mwh` and one test file.

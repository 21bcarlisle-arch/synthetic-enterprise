**Severity:** RECORDED · **Lane:** 0 delivery · **Atom:** `C29_decisions_stop_being_lookup_tables` · **Direction item:** `grade-the-retention-netting-arms-on-the-vintage-belief` · **Triage:** `retention-money-goes-to-debtors-priced-as-payers`

# Result: on the vintage belief, the netting withdraws every `worsening`-arrears offer, and the payment band could not see it

Graded 2026-12-10 against `SEAT_PREREG_THE_RETENTION_GUARD_NETS_BAD_DEBT_2026-11-14.md` (beside this file),
with its predictions as fixed there and P5 at the 10 Dec widened bar. Arms: `/var/tmp/retnet1114/off.json`
and `net.json`, both at `e24a5725d2`, default book and seed, run serially 14:40–17:00Z, rc=0 each
(`/var/tmp/retnet1114/status`). Both `asdict` policies differ only in `retention_nets_bad_debt`. Offers
are matched on `(billing_account, event_date)`: 8 of `net`'s 8 offers are also in `off`, and none is new.
So the offer set shows no path divergence. Path divergence elsewhere: 2 of 142 guard keys and 5 renewal
rolls differ between the arms.

**The run predates D27.** `9c2148354` (D27 L2, the belief window no longer saturates) is not an
ancestor of `e24a5725d2`. Every belief read below is the one from before D27, and D27 moves it.
*Corrected 2026-12-10, same evening: this is wrong. `9c2148354` changes no code; it records the level. D27's
code is `00f8ca86b` (2 Dec, the run's `LivePaymentTriad` built at the organ's 90d window), and that IS
an ancestor of `e24a5725d2`. Every belief read below is the post-D27 belief. See the last section.*

## Two things the prereg did not know before the run

1. **The denominator shrank.** There are 142 guard rows and 20 offers, against 22 Oct's 240 and 113.
   Of the 142 rows, only 8 are POOR or CRITICAL, not the 28 the prereg wrote in. A guard verdict is
   not an offer. 57 `off` verdicts said offer, and the tier ladder made 20 of them, with
   `retention_offered` false on the other 37 rolls. I grade the verdicts and the offers separately below.
2. **The payment band is not the arrears state.** The cross-tab the 22 Oct grade lacked, over all
   142 `off` guard rows:

| band | `no_debt` | `in_arrears_steady` | `worsening` |
|---|---:|---:|---:|
| EXCELLENT | 76 | 0 | 0 |
| GOOD | 40 | 5 | 4 |
| FAIR | 2 | 1 | 6 |
| POOR | 1 | 1 | 0 |
| CRITICAL | 0 | 1 | 5 |

Only 5 of the 15 `worsening` legs are CRITICAL. FAIR and GOOD carry the other 10. A grade that counts
"debtors" by band misses two thirds of the legs the belief prices as debtors.

## What moved (net − off)

| | off | net | Δ |
|---|---:|---:|---:|
| Guard verdicts "offer" | 57 | 23 | −34 (32 matched withdrawn, 0 added) |
| Offers made (`retention_log`) | 20 | 8 | **−12 withdrawn, 0 added** |
| Retention spend | £1,300.79 | £945.10 | −£355.69 |
| Offers made on `worsening` legs | 6 | **0** | −6 |
| Guard verdicts "offer" on `worsening` legs | 12 | **0** | −12 |
| `total_net` | £386,177.62 | £385,358.21 | **−£819.41** |
| `total_bad_debt` | £101,198.67 | £100,931.18 | −£267.49 |
| `total_gross` | £1,370,582.00 | £1,367,657.21 | −£2,924.79 |
| Renewal departures; churned accounts | 81; 244 | 82; 245 | +1; +1 |

The 32 withdrawn verdicts, by band × arrears state: EXCELLENT·no_debt 12, GOOD·no_debt 5,
FAIR·no_debt 1, FAIR·worsening 6, GOOD·worsening 3, CRITICAL·worsening 3, GOOD·in_arrears_steady 2.
**The netting withdraws two kinds of offer.** The first kind is every `worsening` leg. Of the 6 withdrawn `worsening` offers, 5 read a belief of 11.5–18.4% and a charge of
£63–£148, against un-netted values of £43–£179. The sixth (SYN-2016-529, 2017) sits at the 2% prior. The second kind is 18
`no_debt` legs in 2017–18, where the belief is still the 2% prior and the headroom is thin, so a 2%
charge is enough to tip them. The 12 withdrawn offers split the same way: 6 `worsening` and 6
`no_debt`. Of the 6 `no_debt` offers, 4 sit at the 2% prior and 1 at 1.83%. The sixth (SYN-2016-009, 2019) has no
`net` guard row, because its path diverged.

## Predictions

| # | Predicted | Measured | Grade |
|---|---|---|---|
| P1 | 3–12 withdrawn (point 6); spend −£100 to −£700 | 12 withdrawn, 0 added; spend −£356 | **Held**, at the top edge. The churn_roll family re-draws offers too (since `a189c2824f`), so its floor applies. A shared-dice pair with 0 added offers shows none of it here |
| P2 | 0–4 POOR+CRITICAL among withdrawn verdicts; debtor share within 3 pts | 3 of 8 debtor rows withdrawn as verdicts, and 1 as an offer. Debtor share of verdicts 7.0% → 4.3% (−2.7 pts); of offers 5.0% → 0% (−5 pts) | **Held on its own band definition, with the offer share 2 pts outside.** It held because the band is the wrong lens, not because the netting spares debtors. By arrears state, 12 of 12 `worsening` verdicts were withdrawn |
| P3 | CRITICAL median belief 1.2–3.0%; GOOD and EXCELLENT 0.1–0.5% after 2019; none negative; CRITICAL > GOOD | CRITICAL 10.1% (n=6); after 2019, GOOD 1.23% and EXCELLENT 1.09%; 0 negative; CRITICAL > GOOD | **Refutation clause not met; all three ranges missed.** CRITICAL is about 4× the point, and payers are about 2–3× the top of the range |
| P3b | From 2023: `worsening` 5–8%, `in_arrears_steady` 0.8–1.6%, `no_debt` 0.1–0.4% | `worsening` 11.8% (n=4), `in_arrears_steady` 1.84% (n=5), `no_debt` 1.10% (n=30) | **Refuted, all three cells.** The guard reads a belief roughly 1.5–3× the 22 Oct vintage table, cell for cell |
| P4 | Departures and churned each 0 to +2 | +1, +1 | **Held**. Of the 12 households whose offer was withdrawn, 8 renewed and 4 churned. In `off`, 9 were retained and 3 churned despite the offer |
| P5 | `total_net` within ±£7,038 (widened); \|Δ bad debt\| < £500; re-read if \|Δ\| > £3,000 | −£819; −£267 | **Held at the widened bar, under the trigger.** Outside the original −£300 to +£500. As the 10 Dec note warned, the widened bar cannot refute anything the guard could plausibly do |
| P6 | Debtor bands, ex ante, +£0 to +£80 | +£67.5 (off −£67.5 → net £0). On `worsening` legs: +£236.4. On payer bands: +£214.6 | **Held** |
| P7 | +£100 to +£700 paid; cash flow, certainty and control 0 | £355.64 of withdrawn discount (£295.24 on households that stayed) | **Held on money.** The zeros are by construction and **not checked**: the arm JSON carries no payment-method record. The prereg said this would be checked, and it was not |
| R | Seed 61113: sign only | not run | **Owed.** It needs the instrument to take `seed_family`'s book switch |

**Why P3/P3b missed: I cannot yet say.** Three explanations fit. (a) The vintage table measured
realised loss per call, and the guard reads a posterior that still holds prior mass on small cells.
(b) The book at `e24a5725d2` is not the 22 Oct book: there are 142 guard rows, not 240. (c) The
window saturation that D27 fixed after this run inflated the belief. D27's own result moved its belief
figure by +0.394, in the same direction. *(Corrected: ancestry refutes (c), because the run already
carried D27's code. See the last section.)* The one-variable check is the same pair at a commit carrying
D27. **The conclusion below depends on this.** I rescaled the `net` arm's charge on the 12 `off`
`worsening` verdicts, using value − f × charge ≤ 0 as an approximation to the guard's test. At f = 1, that
test withdraws 9 of the 12, and the guard itself withdrew all 12. At f = 0.7 it withdraws 6. At f = 0.55,
which is about the vintage table's `worsening` cell, it withdraws 2. At f = 0.4 it withdraws 0. My prediction, written before the
re-run: if D27 brings `worsening` into 5–8%, netting withdraws **0–4** of the `worsening` verdicts, not 12.
The "netting already is the arrears rule" reading then fails.

## Accounted M3 vector, for the 12 households whose offer changed

- *Money, cost*: +£355.64 paid, the withdrawn discount. This is a transfer to the company, and no value is created (M2).
- *Money, cash flow*; *certainty*; *control*: 0 by construction (the offer is a unit-rate cut and moves no date or method). This is unchecked: see P7.
- *Time*: +1 switch. Household minutes per switch: `None`. This is a GAP, because no sourced constant exists.
- *Carbon*: `None`. The arm carries no kWh per changed account.
- *Weighted utility*: `None`. The hidden-weight instrument is not built.
- Per-account write-offs in the term after a withdrawn renewal: `None`. The arm JSON carries no
  `collections_journeys`, so P6 is graded ex ante only, as the prereg allowed.

## What it decides

- **The default stays off.** The prereg decides the valuation call "on P5 alone, and only if
  `total_net` does not fall". It fell by £819. Most of that fall is gross (−£2,925). The arm's own
  terms favour netting: −£356 spend and −£267 bad debt. So the fall is path divergence I cannot
  attribute, and one pair cannot say whether netting costs money. The rule says off, and it stays off.
- **The triage row's frame was wrong, and so is the G9 proposal the prereg queued.** The prereg said a
  held P2 would move the remedy to "an arrears-state rule: refuse an offer on a `worsening` leg unless
  the netted value clears the cost". On this belief, **the netting already does exactly that**: 12 of 12
  `worsening` verdicts were withdrawn. On this pre-D27 belief, the debtor transfer the row names *is*
  stopped when the switch is on. The sensitivity check above says that may not survive D27.
  The switch also withdraws 18 thin-headroom payer verdicts at the 2% prior. So what the director
  would be asked is narrower: should the guard net only on legs the company has resolved out of the
  prior? That proposal waits on the D27 re-run, because D27 changes the belief that both the
  `worsening` and the prior rows read. Asking now would ask him to decide on a belief that has
  already been superseded.
- **Next:** this pair re-run at an origin carrying D27, with the same instrument and P1–P7 re-stated
  before launch. R stays owed until the instrument takes the book switch. *(Corrected: this re-run was
  spent before it was drawn. See the last section.)*

The worktree `/var/tmp/retnet1114/wt` is unlocked and removed in the same turn as this record.

## Correction and disposition, 2026-12-10 evening: the D27 re-run is spent, and was never needed

Drawn as `rerun-the-retention-netting-pair-after-d27`. The premise check came before the
pre-registration, and the premise failed. No run was launched.

- **D27's code was already in the graded run.** `git show --stat 9c2148354` lists only design docs,
  the maturity map, a gate record and one finding; it changes no code. D27's code landed at `00f8ca86b`
  (2026-12-02, "the live triad scores the organ's own 90d company"), and
  `git merge-base --is-ancestor 00f8ca86b e24a5725d2` holds. The guard reads its belief from the
  run's own `LivePaymentTriad` (`simulation/run_phase2b.py`, `_ret_default_belief`), the object
  `00f8ca86b` changed. So the 12-of-12 result was measured on the post-D27 belief.
- **A re-run at origin would only reproduce the pair.** From `e24a5725d2` to `9ea17dd805`, the only
  changes under `company/`, `saas/`, `sim/`, `simulation/` and the arm are to
  `company/analytics/forward_clv.py`, `company/billing/billing_accuracy.py` and
  `saas/reporting/annual_report.py`. These are report-side: an EP1 ranking grade and D48's unread
  verdict. None of them is on the guard's path. A 140-minute pair would answer a question that
  ancestry already settles.
- **What this changes above.** Explanation (c) for the P3/P3b miss is refuted. The 1.5–3× gap
  between the guard's belief and the 22 Oct vintage table is (a), posterior mass on small cells, or
  (b), a different book, and I cannot yet say which. The rescaling check (f = 0.55 → 2 of 12) is now
  a hypothetical, with no pending event to bring it about. On the belief this code ships,
  **netting withdraws every `worsening`-arrears verdict, and in that sense it is the arrears rule.**
  The open question is the other kind it withdraws: 18 thin-headroom `no_debt` verdicts at the 2%
  prior. "Net only on legs the company has resolved out of the prior" no longer waits on anything.
- **My error, for the next session.** I read the L2 commit's title as the mechanism and did not ask
  which commit carried the code. Before claiming that a run predates a fix, check the ancestry of the
  commit that changed the code path, not the commit that moved the level.

## Disposition of the prior-only question, 2026-12-10 late

This does not go to the director. No ruling covers `retention_nets_bad_debt`: it is default-off, and
it stays default-off. **The exemption is rejected, on K2.** It would value 12 withdrawn legs at zero
bad debt. One of them is a `worsening` leg (SYN-2016-529, 2017-11-21) that sat at the prior only
because the cell was unresolved. The successor is a prior per arrears state. It needs a sourced
rate first (GAP), and its pre-registration is fixed by the per-leg break-even table, before any rate
is chosen. Both are in `docs/market_research/should_the_retention_guard_spare_legs_its_bad_debt_belief_has_not_resolved_2026-12-10.md`.
(a) against (b) is still unattributed. That page's Q3 is the arm that separates them.

**Severity:** LATENT · **Lane:** W2_customer_generator · **Work:** `household-utility-step-2-couple-renewal-shopping` (step 2 of 5)
**Knowledge:** `how-gb-households-weigh-their-needs` -- `docs/market_research/how_gb_households_weigh_their_needs_second_pass_2026-12-10.md` §9.11; design `docs/design/HOUSEHOLD_UTILITY_DRIVES_BEHAVIOUR_DESIGN_2026-12-10.md` §3 row 1, §8 step 2, §9 rows 1 and 4

# Pre-registration: step 2's first coupling, the busy month in the renewal barrier, written before it is built or run

*Written 2026-12-11. The K8 page §9.11 landed with this record. No coupling code exists yet, and nothing below has
been run.*

## Order of the runs (R5: one variable each, each against its uncoupled twin at the same seed)

- **Run A, the busy month (this record).** At each resi fixed-term end outside the FTC window,
  `rolls_active_renewal` gets the household's own held probability p0_h, shifted in logit by:
  - +δ(p0_h) when it is not busy;
  - +δ(p0_h) − τ when it is.

  Here τ = `TIME_PRESSURE_LOGIT_SHIFT` (1.181), and the share is `TIME_PRESSURE_MONTHLY_SHARE` (0.169), drawn
  monthly on its own substream. δ is solved per p0 so that the expected rate equals p0. The held baseline is
  unchanged by construction, so the coupling changes **who** acts this month and not **how many** (§9 row 1).
  Default off, behind one flag.
- **Run B, the type's slope (a later record).** Given that a household is active, its response to its price
  position is scaled by κ_t: 0 for captive (proposal, swept against the stock κ), 0.22-0.29 of the multi-attribute
  slope for bill-driven inert (§9.11). It is preregistered separately, after A is graded.
- **Run C, grading against the trials.** Through `contact_response`, compare the world's woken share by
  instrument with CMOL (0.024) and Collective Switch 1 (0.203). The hassle shift is carried in logit (1.8-2.2),
  never in £.

## Predictions for Run A, before it exists

On the live roster at the run seed, resi fixed-term ends outside 2021-10-01..2023-06-30, coupled against uncoupled:

- **P1, how many.** The active share moves by less than 0.5 points in absolute terms (mean held by construction, so
  only Monte Carlo noise is left). A larger move is a defect in δ, not a finding.
- **P2, who: the busy month.** Among the busy-month ends (about 16.9%), the active share is about 0.42× that of the
  rest. At the world's mean p0 of about 0.35, that is about 0.16 against 0.39 (§9.11 item 5). Pass if the ratio is in
  0.35-0.50.
- **P3, who: the type.** The busy state is independent of type, so each type's active share moves by less than 1
  point. A larger move means the substream is not independent.
- **P4, across renewals.** Renewal rolls are already independent per term, so the extra per-month variance raises
  the share of households active at **at least one** end in the window by less than 1 point. **I cannot yet say the
  sign with confidence**, and I predict a small rise.
- **P5, the value run.** No arm's verdict changes sign, because the active share is held. If one does, that is a
  finding about the verdict's sensitivity to *which* households renew, and it is reported, not tuned away.

## What would refute the design, not just the build

If P1 holds and P2 holds, but Run C later shows the coupled world's woken share by instrument no closer to the
trials than the uncoupled world's, then the busy state adds heterogeneity the trials do not see. It should then be
swept at its range ends (share 0.084-0.230; shift 0.50-1.27) before it is kept.

## Result, roll-level (added 2026-12-11, after the coupling was built; nothing above was edited)

**Built.** `renewal_engagement.busy_month_probability` / `held_mean_logit_shift`, behind
`household_segments.BUSY_MONTH_IN_RENEWAL_BARRIER` (default False). It reaches the three resi rolls on
one event: `renewals.py` electricity, `run_phase2b` gas schedule, `run_phase2b` departure branch via
`active_renewal_probability_at_a_decision`. `contact_response` and `coin_drawn_decision_set` pass no term
start and keep the held probability, which leaves them to Run C.

**What was run.** A roll-level probe, not the value run. It took the live roster's 473 resi households
and gave each an annual term end from its start month to 2025, outside the FTC window: 3,311 ends. Each
end was rolled coupled and uncoupled on the same seed (`/var/tmp/busy-month-probe/probe.py`). The real
schedule's term ends differ from these annual dates, so P4 and P5 still need the run.

| | prediction | measured | verdict |
|---|---|---|---|
| P1 | \|move\| < 0.5 pts | 34.85% -> 34.37%, -0.48 pts | holds, narrowly (busy share drawn 0.178 against 0.169) |
| P2 | busy/rest ratio 0.35-0.50 | 0.168 / 0.382 = 0.440 (uncoupled 0.343 / 0.350) | holds |
| P3 | each type moves < 1 pt | bill-driven inert -0.83, multi-attribute +0.14, **captive -1.26** | **fails as written** |
| P4 | small rise in households active at >= 1 end | 86.47% -> 86.26%, **-0.21 pts** | magnitude holds; **sign wrong** |

**P3, corrected beside the claim.** I set the 1-point bound without the bound the sample earns. Captive has 553 ends
and 19 flipped rolls, so one SE of its share move is 0.79 pts, and -1.26 is 1.6 SE. The direct test of
the property P3 was proxying is the busy share by type: 0.177 captive, 0.195 inert, 0.162 multi. All three
sit within about 1.5 binomial SE of 0.17. I read this as no evidence that the substream depends on type,
with P3's threshold the error. A re-test should bound by SE, not by a fixed point count.

**P4.** I wrote that I could not say the sign, and I predicted a rise. It fell. That is one draw and within noise.
The prediction stays as written.

**Still owed:** P4 on the real schedule, and P5 (no arm's verdict changes sign) on the value run with the flag
on against its twin. After that comes Run B, preregistered separately.

**Severity:** LATENT · **Lane:** D_billing_metering · **Epoch:** 4 · **Atom:** `D48_billing_accuracy_the_company_measures_what_it_billed_against_what_was_used` · **Direction item:** `d48-second-blind-expert-hour-on-the-c43e7d34dc-book`
**Knowledge:** unbilled-energy-and-revenue-assurance

# D48's figure reveal: the pre-registration holds, but the book leaves about a fifth as many dumb meters unread as the national figure implies, and the page counts that in the company's favour (2026-12-10)

**Fate:** ATOM. D48 stays at L2. The measure is right. The published comparison verdict is not
supported, because the world reads dumb meters more often than the national figure implies.
Evidence is ambiguous on whether this is a MAJOR (see "Why held"), and F11 settles ambiguity
against our own thesis.

This is the second half of the second blind Expert Hour. The first half was the blind battery,
recorded at 2026-12-03T06:09:08Z (`docs/observability/blind_review_ledger.jsonl`), together with the
code adjudication and the pre-registration, in
`docs/staging/done/SEAT_FINDING_D48_SECOND_EXPERT_HOUR_THE_BATTERY_IS_RECORDED_AND_A_NON_COMMUNICATING_SMART_METER_IS_COUNTED_SMART_2026-12-03.md`.
None of the figures below were read before that pre-registration was written.

## The book

- **Feed:** origin `site/data/billing_accuracy.json` at `4c8ec0c73c`, published 2026-12-10 05:50Z.
- **Source:** `run_output_c43e7d34dc_20261210T013805Z.json`. `git merge-base --is-ancestor 41edb5fcd5 c43e7d34dc` holds, so the book carries the 1 Dec exchange flip.
- **Snapshot month:** 2025-06.
- **Q1 is now answered by the split, not just narrowed.** The feed carries `split_by_smart_mode: true`, which gives three cells (smart, smart in traditional mode, traditional) and `could_not_be_read_remotely_share_of_accounts`. In every year, `accounts_mode_not_known` is 0 on both fuels.

## The pre-registration, graded

| # | predicted | published | verdict |
|---|---|---|---|
| P1 | elec 0.43–0.55 / gas 0.45–0.57 | 0.462 / 0.496 | HELD |
| P2 | elec traditional share of accounts, 2024: 0.33–0.48 | 0.405 | HELD |
| P3 | smart cell, every year: elec ≤ 0.09 / gas ≤ 0.20 | max 0.031 / 0.041 (communicating only, now that the split is three-way) | HELD |
| P4 | snapshot: elec ≤ 4% / gas ≤ 5%, **and** the 95% CI overlaps the median supplier's 5.2–5.6% | elec 2/182 = 1.1%, CI [0.3%, 3.9%]; gas 3/134 = 2.2%, CI [0.8%, 6.4%] | gas HELD. **Elec MISSED on the overlap clause.** |
| P5 | DD: share of accounts asked that lost some, 0.20–0.32 | 158/583 = 0.271, CI [0.237, 0.309] | HELD |

The refutation trigger did not fire: P1 is in range on both fuels and P2 is not above 0.48. So the
book carried the exchange as the flip pair did.

**Correction beside the claim.** P4's overlap clause was wrong when I wrote it. Its own basis,
1/189, has a Wilson interval of [0.09%, 2.9%], so that basis would also have failed the clause. I
should have caught that before filing it. Kept as written; the substance is below.

## The battery items that waited on figures

- **Q4 (sign of the true-up), MET.** The K1 graded net true-up is negative in 2022 and 2023 on both fuels: electricity −6.2% and −3.3%, gas −1.9% and −7.0%. Negative means overcharged. That is the direction expected when households cut use under the crisis prices. The book is not centred on zero: estimates over-bill on net (gas overcharge 543k kWh against undercharge 328k). The gas bias has a named cause on file: the gas shape is more seasonal than the world's (18 Nov finding).
- **Q6 (where the barred kWh sits), MET.** I traced this from the run's own bills (`read_true_up_barred_kwh`), keyed by `meter_kind_from_read_log`.
  - All 21 barred true-ups closed a run of at least 11 estimated bills.
  - 20 of them are on traditional meters.
  - 1 is on a smart meter in traditional mode (4.7 kWh).
  - None is on a communicating smart meter.
  - Gas: 2,548 of 2,710 barred kWh sit on runs longer than 12 bills.
- **Q11 (CI and n), PARTLY MET.** The feed publishes a Wilson interval with n. The snapshot is not broken out by meter type, and electricity falls below the reviewer's prior band of 3–10%. See below.
- **Q13 (accrual seasonality), NOT MET as asked, and the definition is declared on the page.**
  - Unbilled energy is zero at every month end, and has been since the held-bill release (zero in every book since `6fe7827ab2`).
  - The page states why: "every account here is billed to each month end". `unbilled_energy_and_revenue_assurance.md` (K1 row, 2026-10-20 update) carries the timing accrual as a GAP.
  - The reviewer's 0.75–1.5 months belongs to a supplier with off-calendar or quarterly billing.
  - MINOR. No new action.
- **Q17 (trend), MET.**
  - The estimated share falls 0.637 → 0.325 (elec) and 0.676 → 0.329 (gas) over 2016–2025.
  - It tracks `could_not_be_read_remotely_share_of_accounts`: 0.87 → 0.42 and 0.89 → 0.48.
  - Within traditional it stays flat at 0.65–0.75 on both fuels.
  - That level is above the reviewer's 30–60% prior. A monthly-billed dumb meter read about 3 times a year (the world's median below) bills about 75% of months on estimate, so I don't count that as a defect.

## The finding: the book leaves too few dumb meters unread for a year

- The national figure counts dumb meters plus smart meters in traditional mode as "could not be read remotely": 35.8% of domestic electricity meters and 45.3% of gas, at end 2024.
- The median supplier's 5.2–5.6% of accounts with no read bill in 12 months comes from that population. A communicating smart meter is read every month.
- So the national figure implies that about **15%** of remotely-unreadable electricity accounts go a year unread, and about **12%** on gas.
- **The book:** electricity has about 77 remotely-unreadable accounts in the snapshot (182 × 0.423), and at most 2 are unread, which is at most 2.6%. If the true rate were 15%, P(≤ 2) = 0.0004. At 10% it would be 0.014. Gas has about 64 such accounts with 3 unread, at most 4.7%, and P(≤ 3 | 12%) = 0.044.
- **The world's tail:**
  - 2024 traditional meter log entries: 404 actual against 1,490 estimated.
  - Across full-year traditional account-fuels, the median is 3 actual reads a year.
  - 10 of 116 had none (8.6%).
  - Every 21B.4 read visit already reads nothing (`q6_read_visit_access_failure_rate` is null, which is the no-access end).
  - So the thin tail is not generous visits. It comes from the reads the world draws without a visit.

**Correction (2026-12-10, later the same day, while building remedy 1): the 15% / 12% above is
wrong, and the finding's headline goes with it.** It divides the 2017 median (5.2–5.6%) by the
**end-2024** unreadable share. In H1 2017 smart meters were 10.6–30.7% of domestic electricity
meters (DESNZ end 2016 and end 2018), so the 2017 unreadable share lay between 69.3% and 100%. The
implied rate is **5.2–8.1%** for electricity and **5.2–7.8%** for gas, not 15% / 12%. Against that
band the book is not thin:
- electricity: 2 of 75 unreadable accounts unread, 95% CI [0.7%, 9.2%]. P(≤ 2 | 8.1%, n = 75) ≈ 0.05,
  and P(≤ 2 | 5.2%) ≈ 0.25.
- gas: 3 of 61, CI [1.7%, 13.5%].
- The world's own 2024 tail, 10 of 116 full-year traditional account-fuels with no actual read
  (8.6%), sits at the top of the band.

So the evidence for remedy 2 (a thin world tail) is gone. Remedy 1 still stands, for a different
reason: a pooled verdict credits the company with reads its smart meters supply, whatever the rate.
On the narrowed cell the honest verdict is "we cannot tell". The knowledge page carries the
derivation (`unbilled_energy_and_revenue_assurance.md` §2 K2, 2026-12-10). The original reasoning is
left as written above.

**What the page then says.** `_against_published` labels electricity "fewer unread accounts than the
median supplier". A reader takes that as the company's read performance. A revenue-assurance head
would not believe it from a book that is 40% dumb meters and whose read visits never succeed.

**Caveats, ranked by evidence:**
1. The median supplier is a median over suppliers, and the median supplier's book may hold a different share of unreadable meters than the national meter stock. This could move the implied rate, but not by 5×.
2. At n ≈ 77, the 2.6% is itself uncertain. The tail test above already allows for that.
3. The world's own read draw could be right and the published median could include accounts the snapshot excludes (under 12 months on supply). The 3 Dec adjudication (Q10) found the denominator rule matches.

**Attribution: I cannot yet say** whether the cause is the world's customer-read probability for dumb meters, the hard-to-read share (`HARD_TO_READ_MONTHLY_READ_RATE = 0.02`), or the composition gap in caveat 1. Two predictions, written before either check:
- (a) In the world's read draw, the share of remotely-unreadable account-years with zero actual reads will come out under 10% in every year from 2019 to 2025.
- (b) A published dumb-meter-only "no read in 12 months" figure, if one exists, will be 12% or more. If none exists, that is a GAP for the knowledge page, not a number to pick.

## Why held at L2

The 3 Dec rule for L3 is no confirmed MAJOR still live, and the reveal graded.
- **Graded:** 4 of 5 predictions held. Of the 5 figure items, Q4, Q6 and Q17 were met, Q11 partly, and Q13 not as asked (MINOR).
- **What is still live:** a published comparative verdict that credits the company with something the world supplies.

That is a world that cannot press back (CLAUDE.md, "fidelity is the precondition"). The evidence
is strong for electricity (p ≈ 0.0004 against the implied rate) but carries caveat 1, so it is
PLAUSIBLE rather than CONFIRMED. F11 resolves the ambiguity: hold.

**Remedies, cheapest first:**
1. **D48 (company side, cheap).** Narrow the verdict: publish the snapshot split by remotely-readable or not, and grade only the unreadable cell against the national-implied rate, with that rate's derivation stated. Or withhold the "fewer than" verdict until (a) and (b) are checked.
2. **W2_36 (world side).** Check prediction (a), research (b), and if the world's dumb-meter unread tail is thin, fix the world's read draw (knowledge page first, K8).

L3 follows once the verdict is either narrowed or supported.

**Next for D48:** remedy 1, then re-grade on the next published book.

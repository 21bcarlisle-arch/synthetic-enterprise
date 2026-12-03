**Severity:** LATENT · **Lane:** D_billing_metering · **Epoch:** 4 · **Atom:** `D48_billing_accuracy_the_company_measures_what_it_billed_against_what_was_used` · **Direction item:** `d48-second-blind-expert-hour-after-the-exchange-flip`
**Knowledge:** unbilled-energy-and-revenue-assurance

# D48's second blind Expert Hour: the battery is recorded before any figure, the code half is adjudicated, and one MAJOR is confirmed and live: the meter split counts a non-communicating smart meter as smart, then sets the result beside a national figure that counts it as traditional (2026-12-03)

**Fate (2026-12-03):** ATOM. D48 stays at L2. Its harden step now has two parts.
- **(a) Fix Q1** (below). This can be done now and does not wait on any run.
  **Done, by narrowing (2026-12-03, `d48-split-smart-meters-by-mode-q1`).** The mode does not
  cross the seam today, because the read log carries `meter_type` only. So the caption now says
  what each column counts, the DD sentence names Ombudsman Scenario A, and the knowledge page's
  §2 K2 corrects "a like count". The live claim is closed. The three-way split waits on the mode
  crossing the seam, and it is handed on as `d48-k2-three-way-split-by-smart-mode`.
- **(b) The figure reveal.** It waits on the first published `/capabilities/` feed that carries the 1 Dec flip, Monday 2026-12-07 at the earliest.

L3 needs both: no confirmed MAJOR that is still live, and the reveal graded against the pre-registration below.

## The premise, re-measured at draw (06:05Z)

- `run_output_latest.json` is `eed6b06e73`, and the flip commit `41edb5fcd` is its ancestor. So the item's FIRST CHECK passes.
- **But that check was a proxy, and the proxy has come apart from what it stood for.** The publisher held that book and the one before it under the weekly window. Each one's archived marker reads: "this week's figures reached origin 2026-12-02T14:34Z; the next publish opens Mon 2026-12-07 04:00 GMT".
- Origin's `site/data/billing_accuracy.json` is still `run_output_372beda92f_20261130T131841Z.json`, which is pre-flip (`41edb5fcd` is not its ancestor).
- The pass is on the PUBLISHED figures, so the figures half waits.
- The blind half does not depend on any figure, so it ran now.
- I did not read the unpublished `eed6b06e73` book, so it cannot have set the pre-registration below.

## How it was run

- **The restatement.** I wrote a new `restated` plain-words text, because the capability has changed since 14 Oct:
  - the accrual is built;
  - settlement is declared not done;
  - meters are exchanged at the national rate;
  - the DD line exists.

  The text is in the ledger record.
- **The packet** came from `tools/blind_review.py`, rendered clean with domain `billing`. The persona is the same as on 14 Oct, so the two passes compare.
- **The reviewer** was a fresh Opus instance with **0 tool uses**, shown only the packet.
- **The record.** Its priors, first doubt and battery were recorded with `--record` at **2026-12-03T06:09:08Z**, before any figure was shown. `--audit` reports 21 of 21 reviews with the blindfold intact, and the record carries `independence: false`. Same model family: this pass gives blindness, not independence.

**Its priors** (in the record) include:
- estimated share of billed kWh on a traditional meter: 30–60%;
- on a communicating smart meter: under 5%;
- across the book: falling from about 45% to 15–25% by 2025;
- barred share of undercharge: 1–5%;
- no read bill in 12 months: 3–10% overall.

**Its first doubt:** the capability is billing accuracy presented as revenue assurance, because the billed-against-settled leg is "not yet done". It also doubted the DD line.

## Adjudication of the 13 items the code answers (figures not yet shown)

| # | Item (DISQ = DISQUALIFYING) | Verdict | Evidence |
|---|---|---|---|
| 1 | Non-communicating smart: counted as smart or traditional? (DISQ) | **CONFIRMED, live** | See below. |
| 2 | A period that crosses an exchange: apportioned? (DISQ) | PLAUSIBLE, MINOR | `meter_in_force` gives the whole period to the meter on the wall at `period_end` (`simulation/meter_reads.py` `meter_in_force`). Billing is monthly, so at most one month per exchanged account is mis-assigned. Not apportioned. |
| 3 | Removal read at the exchange: a true-up; a missing removal read? (DISQ) | PLAUSIBLE, MINOR (world fidelity) | There is no removal-read event. The first read after the exchange is drawn as smart and ends the open estimated run, so the catch-up happens. The gas register carries straight across the meter change. That is a perfect removal read every time, and a missing or estimated removal read cannot arise. Route to W2_36. |
| 5 | 21BA: from the bill date, at fault only, from May 2018 (DISQ) | REFUTED as a defect | `company/billing/back_billing.py`: 365 days; domestic from 2018-05-01, microbusiness from 2018-11-01. Theft carries the 21BA.2(c) lift (`energy_theft_book.py`). Obstruction cannot arise, because read-access failure is a named GAP (`q6_read_visit_access_failure_rate`). Applying the cap everywhere errs toward barring more, which is the direction F11 allows. |
| 7 | DD shortfall on accurate bills counted as lost? (DISQ) | **REFUTED: the reviewer's rule is wrong** | Ombudsman Scenario A: a shortfall older than 12 months is barred "even with accurate bills"; a DD statement is not a demand (`back_billing_and_liability.md` §48, B6 row at l.129). The 14 Oct reviewer doubted the same thing. **A practitioner doubting it twice is the finding:** the page's first DD sentence says a statement is not a bill, but it does not name the rule's source. Fold that into (a). |
| 8 | What counts as "actual"; are failed or deemed reads excluded? (DISQ) | PLAUSIBLE | The world emits `actual` or `estimated`. A deemed switch read is handled apart (`meter_reads.py` around l.719). Customer-read validation failure is not modelled. Not traced further this turn. |
| 9 | Estimates from what a supplier holds, never true use (DISQ) | REFUTED as a defect | Estimates come from profile-shaped reads, EAC/AQ or TDCV (`unread_month_estimate.py`). Control: `test_world_truth_on_an_estimated_bill_does_not_move_the_measure`. |
| 10 | Snapshot denominator: under 12 months on supply excluded? (DISQ) | REFUTED as a defect | An account with fewer than 12 bills is `None` and leaves the snapshot (`billing_accuracy.py` `no_read_bill_in_last_12`). |
| 12 | Accrual grade partial while reads are outstanding (DISQ) | REFUTED as a defect | K1 year-end grades carry `never_read_runs` and `outstanding_bills` beside `graded_runs`. |
| 14 | Unbilled and unconfirmed estimates kept apart (DISQ) | REFUTED as a defect | "they count different bills and are never summed here" (module docstring). |
| 15 | Gas volume to kWh, the same both sides; imperial handled (DISQ) | REFUTED as a defect | The world converts kWh to volume at CV and CF, and the supplier converts back; hcf and m³ are both handled (`_gas_index`). The CV is one stand-in (G1 GAP). |
| 16 | Without settlement, how are unbilled supply points found? (SUPP) | Honest "cannot" | The real-world twin says K6 is a GAP. It is the same claim as 14 Oct's MAJOR #1, now narrowed to what is measured. |
| 18 | Unbarred positive true-ups billed and tracked? (SUPP) | Not adjudicated | This is the collections side, outside D48's file_scope. |

### Q1, the MAJOR

The world draws a smart meter's mode per account: `is_communicating` uses DESNZ Q4 2024's "not in smart mode" shares, 1.4 of 20.5 million electricity meters (6.8%) and 2.2 of 15.5 million gas meters (14.2%).

**The split counts a non-communicating smart meter as smart.** D48's split keys on meter type, not mode. A smart meter in traditional mode therefore bills estimates inside the "smart" cell. That is consistent with the smart cell's 2–6% estimated share on electricity and 8–16% on gas.

**The page then compares two different quantities.** The `/capabilities/` caption reads "Nationally X% of domestic meters could not be read remotely (DESNZ)" and sits beside the column "Accounts on a traditional meter". The national figure is dumb meters **plus** smart meters in traditional mode (`PUBLISHED_TRADITIONAL_SHARE_OF_DOMESTIC_METERS_END_2024`'s own comment says so). The book's column is dumb meters only.

**The size, at the flip pair's 2024 on arm:**

| fuel | traditional (book's column) | estimated "cannot be read remotely" | national |
|---|---:|---:|---:|
| electricity | 0.406 | about 0.45 | 0.358 |
| gas | 0.390 | about 0.48 | 0.453 |

This is arithmetic from the stated rates, not a read of any book. The comparison the caption invites understates the book's unreadable share by about 4 points on electricity and 9 points on gas.

**This is the "say what it is before you measure it" failure.**
- **Remedy (recommended): split three ways.** Smart communicating, smart in traditional mode, and traditional. A real supplier knows whether its smart meter is returning reads, so the mode is observable. Whether it crosses the seam today needs checking before any build (K8: amend W2_36's note §2 K2 first).
- **Cheaper alternative: narrow the claim.** Retitle the column as "dumb meters only", and state on the page that the national figure also counts smart meters in traditional mode.

Either remedy closes the live claim. Only the three-way split answers the reviewer's question.

## Pre-registration for the reveal (written before any post-flip published figure was read)

Graded on the first published `billing_accuracy.json` whose `source` producing commit has `41edb5fcd` as an ancestor. The basis is the flip pair's on arm (`SEAT_GRADE_THE_SMART_METER_EXCHANGE_FLIP_PAIR_FOR_D48_2026-12-01.md`), widened because the published book will come from a later commit.

| # | quantity | basis (pair on) | predicted |
|---|---|---:|---:|
| P1 | estimated share of billed kWh, decade, electricity / gas | 0.489 / 0.509 | 0.43–0.55 / 0.45–0.57 |
| P2 | traditional share of accounts, 2024, electricity | 0.406 | 0.33–0.48 |
| P3 | smart cell estimated share, every year, electricity / gas | 0.02–0.06 / 0.08–0.16 (prereg off) | ≤ 0.09 / ≤ 0.20 |
| P4 | snapshot with no read bill in 12 months, electricity / gas | 1/189 / 3/144 | ≤ 4% / ≤ 5%, and the CI overlaps the median supplier's 5.2–5.6% |
| P5 | DD money line: share of accounts asked that lost some | 155/602 = 0.257 | 0.20–0.32 |

**Battery items graded on figures at the reveal:** Q4 (sign of the true-up in 2022–23), Q6 (where the barred kWh sits), Q11 (CI and n), Q13 (accrual seasonality), Q17 (trend).

The reviewer's priors are its own and are not ranges for this book.

**Refutation.** If P1 is outside its range on either fuel, or P2 is above 0.48, the published book did not carry the exchange as the pair did. Trace that before grading anything else.

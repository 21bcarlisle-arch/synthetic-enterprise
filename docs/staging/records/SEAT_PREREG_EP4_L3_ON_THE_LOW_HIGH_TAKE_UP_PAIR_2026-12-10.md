**Severity:** RECORDED · **Lane:** 0 delivery · **Atom:** `EP4_collections_journey` · **Direction item:** `ep4-l3-graded-on-the-low-high-take-up-pair`

# Pre-registration: EP4's L3 graded on the shipped book at the register's low and high payment-behaviour rows

Written 2026-12-10, before either run. Base: origin `ed28db4ee4`. The two books are queued in the
same landing as this file. **No figure below was seen at low or high on this book.**

## Why, and under what authority

The 8 Dec Expert Hour (`fb6f558251`) held EP4 at L2. Its gate, B1, is that across 557 live journeys
no account on supply reaches a plan, a meter or an agency, because the shipped world answers every
plan offer None. No take-up rate is published. The director's row `outside-the-23-oct-ruling-this-does`
was answered YES by delegation on 10 Dec (`docs/staging/advisor/done/DIRECTOR_RULING_BY_DELEGATION_EP4_L3_MAY_BE_GRADED_ON_THE_LOW_HIGH_TAKE_UP_PAIR_2026-12-10.md`).
This applies his 11 Oct sensitivity rule to a level. **L3 claims only that the desk works across the
take-up range (take-up 0.32–0.53, break 0.45–0.65), never at any one rate.** The shipped world keeps
its `None` and its reason. The site must name the two books L3 rests on.

## The instrument

`tools/payment_behaviour_setting_book.py --setting low|high --out DIR`. It runs the **shipped
book** through the published run's own path (`tools.run_annual_report`'s `run_phase4c_on_phase2b`,
`extract_report_data`, `reconcile_and_stamp`), with the same founders, budget, seed and company.
The only change is that every payment-behaviour mechanism of
`docs/staging/done/WORLD_FREEZE_HOUSEHOLD_PAYMENT_BEHAVIOUR_2026-10-12.md` is set to the register's
row in `docs/market_research/assumption_toggles.yaml`. Those mechanisms are: plan offers (5
toggles), early contact, own-reasons cancellation with PPM take-up, DD4b shock, and the date change.
The shipped default is not touched: the module attributes are set only inside the run's own
process. The runner writes no `ledger_latest.json` and sends no run-complete message.

Artefacts:
- `/var/tmp/ep4-l3-pair/low/payment_behaviour_counts.json`
- `/var/tmp/ep4-l3-pair/high/payment_behaviour_counts.json`

Each sits beside its `run_output.json`.

**Comparison base: the shipped default book**, `docs/reports/run_output_latest.json` generated
2026-12-10T07:25Z at `390df04279`. It ran 5,072 s with a largest process of 5,014 MB. Its counts,
read with the same `journey_counts`: 583 journeys; exits 503 cured, 54 write-off, 26 open; 116 past
day 28 (the plan offer is made at day 28, the final notice at day 56); 173 first plan offers and 667
re-offers, all 840 unanswered; 49 final notices; 24 prepayment-or-agency rungs, all 24 withheld (no
safe-and-reasonably-practicable finding, SLC 27.6(a)(iii)); 0 PPMs offered; 264 agency remittances,
all on closed accounts. Bad debt is GBP 12,325.14 and net GBP 475,051.15.

**Step-1 counts the result is read against** (the freeze file, 40 founders, budget 0):

| Setting | Offers answered | Agreed | Completed | Broken own | Broken by shock | Running |
|---|---|---|---|---|---|---|
| Low | 42 | 12 (29%) | 7 | 4 | 1 | 0 |
| High (plans only) | 44 | 23 (52%) | 6 | 15 | 1 | 1 |

At the frozen-for-grading head, with every mechanism on, high gave 54 offers and 29 agreed: about
+25% more offers, from cancellations and returned DDs that opened more journeys. Freeze shares:
broken own or by shock was 42% of agreed at low and 69% at high; completed was 58% and 24%.

## How the predictions were made

The default book's 173 offered journeys carry 1 to 43 offers each. 110 carry one offer; 23 carry
ten or more. Each offer is answered yes at take-up p, and an agreement ends the journey's offers.
That gives about 85 agreed from about 266 answered at p = 0.32, and about 116 from about 218 at
p = 0.53. Two things act on top of that, and are not in the model:
- broken plans re-enter the ladder and are offered again;
- the other mechanisms add misses (high: DD4b failure uplift 3.0, cancellation share 0.10), which
  adds about a quarter more journeys at high, as at the freeze.

## Predictions

| Quantity | Low | High | Reasoning |
|---|---|---|---|
| Offers answered (yes + no) | ~280 (200–400) | ~300 (200–450) | model 266/218; high +25% from coupled misses; broken plans re-offered |
| Offers unanswered | 0 | 0 | every offer is answered with the toggle on |
| Agreed (world book) | ~90 (60–130) | ~150 (100–220) | model 85/116, high coupled |
| Agreed share of answered | 0.32 (0.26–0.38) | 0.53 (0.46–0.60) | lands at the toggle, as at step 1 |
| Completed | ~45 (25–70) | ~35 (15–60) | freeze cure shares 58% / 24%, fewer at low because the 2025 end truncates |
| Broken own + by income shock | ~38 (20–60) | ~100 (60–150) | 0.45 / 0.65 x affordability, plus shocks; freeze 42% / 69% |
| Running at the end | ~7 (1–20) | ~15 (3–35) | 46 vs 96 weeks to recover: high's plans are twice as long |
| Journeys | ~560 (500–650) | ~700 (580–900) | low: few added misses, broken plans reopen; high: DD4b and cancellations |
| Exit `arrangement` | ~85 (55–125) | ~140 (90–210) | the agreed plans whose journey ends on the agreement |
| Past day 28 | ~85 (55–120) | ~100 (60–150) | agreements at the day-28 offer remove the long tail; high adds misses |
| Final notice (day 56) | ~30 (15–50) | ~35 (15–60) | default 49, less the journeys agreed at 28 |
| Prepayment-or-agency rung reached | ~12 (4–25) | ~15 (4–35) | default 24, thinned by agreements |
| **PPM offered** | **0** | **0** | the rung is withheld without an S&RP finding (SLC 27.6(a)(iii)), and nothing in this pair creates one |
| **Agency on an account still supplied** | **0** | **0** | no live-account placement route exists; the 264 remittances are all closed-account placements |
| Bad debt vs 12,325.14 | ~12,100 (11,300–12,700) | ~12,900 (12,300–14,300) | freeze at 40 founders: low -21, high +68; about x9 on offers |
| Net vs 475,051.15 | moves against bad debt about 1 for 1 | same | revenue is unchanged except through cancellations |

**What would refute the design rather than the numbers:**
- an unanswered offer in either book;
- an agreed share outside 0.20–0.45 at low or 0.40–0.65 at high, which are wide enough for the counts;
- high's bad debt below low's;
- a broken plan whose debt never comes back to the desk: a broken repayment plan with no journey
  stage after the break while its debt is unpaid;
- a PPM fitted without a `prepayment_offered` stage, or an agency placement on a supplied account.

**A finding in advance, filed as a prediction.** If PPM offered and agency on supply are both 0 at
both ends, as predicted, B1's "meter or agency" leg is answered by the S&RP gate and by design, not
by the world's take-up. The grader must decide whether that is a correct desk under the 2023
involuntary-PPM code, or a missing branch.

## The grade

A blind collections-head Expert Hour (`.claude/skills/cold-eyes-walk/SKILL.md`) on BOTH books. The
persona is 15 years heading collections at a GB domestic supplier. Priors are written before
reading code, and the grader is not told these predictions. The L3 bar has five legs:
1. On both books, an account on supply reaches an agreed plan.
2. A broken plan returns the debt to the desk.
3. A kept plan cures.
4. The ladder past day 28 is sensible for a debt the household is paying.
5. No step reads as harassment (re-offers to an agreed account) or as forbearance withheld.

It passes only if it passes at BOTH ends. A pass at one end is a FAIL recorded with the end named.
The continuation `grade-ep4-l3-on-the-low-high-take-up-pair` is held on both artefacts.

## Run cost

Each book is the shipped book: about 85 min and about 5,000 MB largest process. Declared at 7,000 MB
and 100 min each, queued separately through `background.launch_long_job`.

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

---

## Results, written 2026-12-11 beside the predictions above, which are unedited

Both books ran at code `94462e3c5d` (the £0-plan fix that killed the first pair), base
`/var/tmp/ep4-l3-pair/{low,high}/`. The comparison default was generated at `390df04279`, 64 commits
earlier. **Every move against the default therefore has two causes, the setting and the code, and
this pair cannot separate them** (see bad debt below).

| Quantity | Predicted low | **Low** | Predicted high | **High** | Held? |
|---|---|---|---|---|---|
| Offers answered | ~280 (200–400) | **395** | ~300 (200–450) | **492** | low in, at the top; high OUT |
| Offers unanswered | 0 | **0** | 0 | **0** | held |
| Agreed | ~90 (60–130) | **121** | ~150 (100–220) | **248** | low in; high OUT |
| Agreed share | 0.32 (0.26–0.38) | **0.306** | 0.53 (0.46–0.60) | **0.504** | held |
| Completed | ~45 (25–70) | **62** | ~35 (15–60) | **69** | low in; high OUT |
| Broken own + shock | ~38 (20–60) | **54** (52+2) | ~100 (60–150) | **164** (157+7) | low in; high OUT |
| Running at end | ~7 (1–20) | **5** | ~15 (3–35) | **15** | held |
| Journeys | ~560 (500–650) | **648** | ~700 (580–900) | **828** | held, low at the edge |
| Exit `arrangement` | ~85 (55–125) | **121** | ~140 (90–210) | **248** | low in; high OUT |
| Past day 28 | ~85 (55–120) | **149** | ~100 (60–150) | **198** | OUT both |
| Final notice | ~30 (15–50) | **44** | ~35 (15–60) | **71** | low in; high OUT |
| Prepayment-or-agency rung | ~12 (4–25) | **42** | ~15 (4–35) | **61** | OUT both |
| **PPM offered** (journeys) | **0** | **21** (14 fitted) | **0** | **29** (13 fitted) | **REFUTED both** |
| **Agency on a supplied account** | **0** | **0** (187 remittances, all on written-off refs) | **0** | **0** (288, all on written-off refs) | held |
| Bad debt vs 12,325.14 | ~12,100 (11,300–12,700) | **6,217.96** | ~12,900 (12,300–14,300) | **11,866.80** | OUT both |
| Net vs 475,051.15 | ~1:1 against bad debt | **482,625.67** (+7,574.52 vs bad debt −6,107.18) | same | **478,986.15** (+3,935.00 vs −458.34) | low roughly; high not |

**The design refutations:** none fired. No unanswered offer; agreed shares 0.306 and 0.504 sit inside
0.20–0.45 and 0.40–0.65; high's bad debt is above low's; every `prepayment` exit has a
`prepayment_offered` stage before it (0 without, both books); no agency remittance is on a
non-written-off ref. Of the arrangement exits, 76 of 121 (low) and 175 of 248 (high) are followed by a
later journey on the same account: broken plans do come back to the desk (the leg is graded by the
Expert Hour below, not by this count).

**What was wrong in the prediction, corrected beside it.**
- *PPM offered 0*, and the base paragraph's "all 24 withheld (no safe-and-reasonably-practicable
  finding, SLC 27.6(a)(iii))": **wrong reason.** Read from the stage decisions, the default book's 24
  were all withheld on the gate's SLC 27.6/27.8 column, "no affordable arrangement has been offered
  and answered on this debt", not on S&RP. Once offers are answered, that column opens and the S&RP
  conversation runs; low withheld 31 on 27.8, 6 on an incomplete S&RP conversation, 2 on the 27A watch
  not yet known; high 48, 2, 1. So the "finding in advance" is spent: B1's "meter" leg is reached by
  the world's take-up, not closed by design.
- *Volumes at high* ran 25–75% above the ranges. The per-offer model under-counted the re-entry of
  broken plans: at high 164 of 248 plans broke, and each break reopens a journey that is offered again.
- *Past day 28 and the rung* were predicted to thin as agreements remove the long tail; they grew
  instead (149/198 vs 116; 42/61 vs 24). A broken plan's debt re-enters at its old age (one low
  journey opens with `missed_payment` and `prepayment_or_debt_agency` on the same day, 2017-04-24), so
  breaks feed the tail rather than drain it.
- *Bad debt* at low halved (6,218 vs 12,325) where a −2% move was predicted. **I cannot yet say why.**
  The setting and 64 commits of code moved together. The one-variable run is the default setting at
  `94462e3c5d`; it is handed on rather than run in this turn. Prediction for it, filed now: its bad
  debt lands between low's 6,218 and high's 11,867. Both books share the code, and they differ by
  5,649 on the setting alone, so the setting is not the small lever the 40-founder freeze suggested
  (−21 to +68); a default above 11,867 would put the halving on the setting, one near 6,218 on the code.

### The one-variable book, queued 2026-12-11 (no figure from it seen)

Queued as `longjob-ep4-l3-pair-default-at-94462e3c5` in a clean detached worktree at `94462e3c5d`
(`/var/tmp/ep4-l3-pair-wt2-default`), through that commit's own
`tools/payment_behaviour_setting_book.py`. The driver (`/var/tmp/ep4-default-at-94462e3c5d-driver/driver.py`)
changes one thing: it lets `--setting` take `default`. Before launch I checked that `apply_setting("default")`
leaves all five module attributes equal to their shipped values (`[True]*5`; `por.BASIS is PUBLISHED_BASIS`),
so this book is the shipped default at the pair's code. Artefact:
`/var/tmp/ep4-l3-pair/default/payment_behaviour_counts.json`.

The prediction is the one filed above, which is unchanged: bad debt between 6,218 and 11,867. Two
readings are added before the run. They follow from that prediction and are not new figures.
- **Code vs setting share.** (12,325.14 − default@94462e3c5d) is the code's share of the low move, and
  (default@94462e3c5d − 6,217.96) is the setting's. Both are read as differences of one-seed books, and
  no bound is claimed for them.
- **Sanity leg:** at the default setting every offer stays unanswered and the agreed count is 0, as in
  the 390df04279 book. If either is non-zero, the driver did not run the default and the book is void.

B1 (the EP4 L3 blockers, `ep4-a-meter-debt-leaves-the-credit-ladder`, `ep4-a-plan-covers-ongoing-use-k8`)
had not landed when this was queued, so this book answers the attribution at the pair's code only.
A post-B1 default/low pair is a separate step.

### The one-variable book, read 2026-12-11 (the prediction above is unedited)

Artefact `/var/tmp/ep4-l3-pair/default/payment_behaviour_counts.json` (setting `default`, code `94462e3c5d`,
written 16:40). `applied` shows every take-up and strength at its shipped value (take-up `None` with its gap).

- **Sanity leg: passes.** 0 answered yes, 0 answered no, 839 unanswered; world 0 accepted, 0 declined,
  0 agreed, 0 plans. The book is the default and stands.
- **Bad debt: £12,325.14. The prediction (6,218 to 11,867) is REFUTED**, by the branch the prediction
  itself named: "a default above 11,867 would put the halving on the setting".
- **Code share** (12,325.14 − 12,325.14) = **£0.00**. **Setting share** (12,325.14 − 6,217.96) = **£6,107.18**.
  The 64 commits between `390df04279` and `94462e3c5d` did not move this book: journeys 583, exits
  503/54/26, past day 28 116, offers 173 + 667, final notices 49, rung 24 (all withheld), 264 agency
  remittances, net £475,051.15. All are identical to the `390df04279` book. One count differs: 839
  offers are counted unanswered here, where the earlier prose said "all 840". That prose summed 173 + 667
  and did not read the unanswered count, so the comparison cannot show whether it was 839 there too.
- **So the halving at low is the setting, at this code and this seed.** Read it with care. The setting is
  a take-up rate with no published value (`take_up_rate=None`, gap named in `applied`). The £6,107 is what
  that unknown would be worth *if* it were 'low', and it is not evidence that plans cut bad debt by half.
- **What I did not predict:** both settings cut bad debt below the default, and low cuts it *more* than
  high (6,218 < 11,867 < 12,325). Bad debt does not rise or fall steadily with take-up. The counts point
  to a cause but do not prove it. High agrees twice as many plans as low (248 vs 121), and 157 of high's
  248 break on the household's own default (52 of 121 at low). Each break reopens a journey at its old age
  (above), so high keeps more debt exposed. Write-offs alone do not explain it: default 54, low 34, high
  27. I cannot yet say whether the break rate or the size of each write-off drives it. That needs one
  more single-variable book (high take-up with the keep rate held), and it should run after B1, not here.

This answers the attribution at the pair's code only. B1 (`ep4-a-meter-debt-leaves-the-credit-ladder`,
`ep4-a-plan-covers-ongoing-use-k8`) is unchanged by this read, and the post-B1 default/low pair stays
a separate step. Worktree `/var/tmp/ep4-l3-pair-wt2-default` removed after the read. Its only changes
were the run's own ledger writes, and the book's two artefacts were already in `/var/tmp/ep4-l3-pair/default/`.

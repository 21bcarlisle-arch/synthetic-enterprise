# Pre-registration: the ending-term arms against flat, six dice seeds, on a book after `c09847b7c`

**Written 2026-11-25 by the delivery seat (executor), claim
`preregister-the-ending-term-arms-against-flat-on-a-post-c09847b7c-book`. No arm of this run had
started when this was written, and no output of it exists.** This is the follow-on that §3 of
`SEAT_PREREG_THE_ENDING_TERM_BELIEF_ON_THE_COMING_BOOK_2026-11-22.md` fixed before its grade. The
grade (§5 there, landed `9c1b75713`) took the first branch: conditioned AUC 0.882 [0.840, 0.924],
paired against the live belief 0.487 [0.416, 0.564]. The switch-on rule (director, 23 Oct) needs
paired arms, and a standing book cannot supply them.

**Premise re-measured at draw.** All three commits the item cites are already on origin. That is
expected, because they are the inputs, not this work. No six-seed prereg for these arms existed in
`docs/staging/`, and no `/var/tmp/*` directory held their outputs. So the work was not spent.

## 0. What runs

- **Code.** One detached worktree, `/var/tmp/se-etarms-wt`. The driver creates it at whatever
  `origin/main` is once this file is there, so the run descends from `c09847b7c` and from this
  file's own landing (§0.2 needs that). Its HEAD sha is written to `/var/tmp/se-etarms-out/HEAD`
  before any arm starts. Every output's `producing_commit` has to equal it.
- **Arms.** `python3 -m tools.per_customer_switch_arms {flat,all_on_ending_term} OUT --dice-seed N`
  for **N = 2, 3, 4, 5, 6, 7**. That is 12 arm-runs, one at a time. Each one goes through
  `background.launch_long_job`, which holds it in a queue until the box has room. The driver is
  `/var/tmp/se-etarms-out/drive.sh`. Outputs go to `/var/tmp/se-etarms-out/s{N}/{arm}.{json,log,rc}`.
  The seed numbers are reused, but this is a different book, so none of these runs is pooled with
  §14 or with the 24 Oct re-take.
- **Cost** (the 24 Oct re-take's §5 arithmetic). Each arm-run took about 55 minutes and about 7 GB,
  so the run needs about 11 hours of box time and no money. Six seeds come from the departure gross
  seed SD of about £4,100: t = 2.571 gives a half-width of about £4,310, against the 24 Oct mean of
  £5,709. The household-net leg has an SD of about £2,150, giving a half-width of about £2,250
  against £2,852. Six seeds clear zero only if those means and spreads hold on this book. That is a
  hope, not a prediction (§2).
- **The grade.** `tools/grade_per_customer_switch_seeds.py`, which needs three arms. As on 24 Oct,
  the ending_term output also fills the save_odds slot, so **save_odds − ending_term is a placebo
  that must read £0.00 in every channel**. Output: `/var/tmp/se-etarms-out/grade.txt`.

### 0.1 What `all_on_ending_term − flat` is

This is the design of §14, and it is not the switch on its own. The arm turns on
`renewal_belief_by_ending_term` **and** the three per-customer switches
(`next_best_action_decides_at_renewal`, `next_best_action_shares_by_retention_rise`,
`save_offer_decides_per_household`). Today `CURRENT_POLICY` has all three set to `False`. Flat
differs from both in the retention offer and its framing. So a positive result shows that the
bundle beats flat. It does not show what the ending-term belief adds on its own. §3 handles this.

### 0.2 The grader now counts drift exits, and the departure definition changed in this commit

Before this commit the `departure` channel read `customer_events` only. The 22 Nov record's §5.3
item 4 showed what that misses: on `f2c6979d01`, all **252** drift exits are only in
`svt_departures`, and none appears in `customer_events`. So a household that drifted off the
standard variable product in one arm only was graded as `same_choice` or `other`. Its lost margin
was counted as money, but never as a departure.

This commit makes three changes to `reduce_run`:
- It writes each `svt_departures` row into the household's rows as `left`, so a difference in drift
  exits is a `departure`.
- It keeps those households apart as `drift_departure`, with their own gross and net. That figure
  sits inside `departure` and is not added to it.
- It **refuses** a run output that has no `svt_departures` key, because such an output would read
  as one in which nobody drifted.

The new test `test_a_drift_exit_in_one_arm_only_is_a_departure_and_is_counted_apart` fails when the
row write is removed (mutation run, 25 Nov). On `f2c6979d01` the reducer joins 246 of the 252
drift households to a `per_cid_pnl` line. The 6 without one carry £0 in any channel.

**Consequence.** "Departure" here means renewal departures **plus** drift exits. The 4 Oct and
24 Oct grades counted renewal departures only. Their figures stay comparable only as context, and
the item's own definition is the one that changed.

### 0.3 What the arms grade besides the company (22 Nov §5.4, stated as asked)

The departure money in these arms comes from the desk treating default-anniversary households as
low-risk. The conditioned multiplier for `default` is 0.027 on `f2c6979d01`. On that book:
- the world rolls no departure at a default anniversary (P10c);
- only 2 of 252 drift exits fall inside a desk state's 365-day window.

So a positive `departure` figure partly grades **the world's no-departure-at-default rule**, not
only the company's skill. Counting drift exits (§0.2) stops the arms from winning on a channel the
world has switched off while ignoring the channel it left open. It does not make P10c true. Whether
GB households on a default anniversary really do not leave at that moment is a fidelity question.
This run does not answer it. A positive result here is read **conditional on P10c** and is
published with that condition beside it.

## 1. Setup facts (read, not predicted)

- `CURRENT_POLICY` has all four fields `False` (read 25 Nov).
- `f2c6979d01`, a standing book with the switch off, has 252 `svt_departures`, 111 `churned`
  renewal events and 0 overlaps between them.

## 2. Predictions (no output of this run read)

| | prediction | confidence |
|---|---|---|
| **E0 placebo** | save_odds − ending_term reads £0.00 and 0 households in every channel, `drift_departure` included, on every seed. If it fails, the grade is void and the grader is read first | 99% |
| **E1 dice reach the world** | every pair of flat seeds differs by ≥ 20 in its (household, date) departure set, renewal `churned` ∪ `svt_departures`. A pair below 20 voids the later seed | 90% |
| **E2 code** | every output's `producing_commit` equals `/var/tmp/se-etarms-out/HEAD` and carries `svt_departures`. Any that does not is void | 95% |
| **E3 drift exits reach the channel** | `drift_departure` households ≥ 1 on at least 4 of 6 seeds | 60% |
| **E4 drift share** | \|mean `drift_departure` gross\| < 25% of \|mean `departure` gross\| | 65% |
| **E5 departure gross** | positive on ≥ 4 of 6 seeds (70%); 6-seed 95% interval above zero | 45% |
| **E5n departure household net** | 6-seed 95% interval above zero | 40% |
| **E6 money** | mean net ≥ 0 | 75% |
| **Rule met** (§3: E5 and E5n and E6 all hold) | | 35% |

Why the confidence in E5 is below what the 24 Oct arithmetic implies: that arithmetic assumes the
24 Oct mean and spread carry over. About a month of world and company commits has landed since
`ff8437814e`. The departure channel rested on 4–6 households per seed, and the four seeds ranged
from +£1,806 to +£11,442. Erring against the thesis is the safe direction (F11).

## 3. Decision rule (fixed now)

The rule is the 23 Oct ruling's, as restated in 24 Oct §3 and 22 Nov §3. The switch is proposed
only if **all three** hold:
- the 6-seed 95% interval of `departure` gross against flat is above zero;
- the same is true by household net;
- mean net against flat is ≥ 0.

If the legs disagree, the switch is not proposed and the disagreement is reported. A net carried by
`parity` or `same_choice` is a transfer (M2) and does not count.

**What a pass proposes, given §0.1 and §0.3.** The arm is a bundle, so a pass cannot switch on
`renewal_belief_by_ending_term` alone. A pass proposes the bundle's four fields together for
`CURRENT_POLICY`. It is published conditional on P10c, and it carries an owed one-variable follow-on:
`all_on` against `all_on_ending_term`, which measures what the belief adds to the per-customer
offers. Under ruling point 2, a pass is the machine's switch-on **of that bundle**. A failure leaves
the switch off with this grade as its reason (point 3). Predicted: **not met, 65%**.

**Not answered here.** The household side of the per-customer offers (parent record F5) is still a
GAP. P10c's fidelity is not answered either (§0.3).

## 4. Launch

The launch is queued as a costed run through `background.launch_long_job --detach --job
etarms-driver`, with the driver above. The driver checks `origin/main` for this file and **refuses**
if it is missing. Only then does it create the worktree and start the first arm. The grade is
written into §5 of this file by the seat continuation
`grade-the-ending-term-arms-against-flat-six-seeds`, which is gated on
`/var/tmp/se-etarms-out/grade.rc`.

## 5. VOID — stopped 2026-11-26T09:36Z, not graded

**Written by the delivery seat (executor), claim
`the-void-etarms-chain-is-stopped-and-the-rankq-regrade-launches-on-fixed-code`.** This run has no
grade and will not get one. The predictions in §3 stay as they were filed, unanswered.

**Why it is void, by `a189c2824`'s own rule.** The arms answer every offer through
`simulation.retention_offer.answer_retention_offer`. Before `a189c2824`, that module bound
`churn_roll_for_renewal` by name when it was imported. The floor's churn-roll redraw is a `setattr`
on `simulation.customer_events`, so it re-rolled the full-rate decision but not the offered one. An
offered leaver was answered on an independent die. `git diff e6be5fec8 a189c2824` changes
`simulation/retention_offer.py`, which now reads the roll through the module at call time, and
`simulation/run_phase2b.py`. The chain's worktree was created at **`e6be5fec8`**
(`/var/tmp/se-etarms-out/HEAD`), which is an ancestor of `a189c2824` and does not contain it. So in
every arm, seeds 2 to 6, every offer was answered on the un-redrawn die. Both arms carry the defect.
It does not cancel in the flat-minus-bundle difference either, because the arms make different
offers to different customers.

**What was stopped.** First the driver `longjob-etarms-driver` (`/var/tmp/se-etarms-out/drive.sh`),
so that it could not launch seed 7. Then the live `longjob-etarms-s6-flat` (launcher pid 1307726,
arm pid 1778750), about 36 minutes into its run. Both were stopped with `systemctl --user stop`,
and no etarms process remained afterwards. In the launch register
(`docs/observability/.launch_records.json`), both rows are settled `died` with
`result: stopped-deliberately`, and all ten `etarms-*` rows carry a `void` field that gives this
reason. `/var/tmp/se-etarms-out/VOID.txt` sits beside the outputs.

**Kept as evidence, not graded.** The completed outputs `s2` to `s5` (`flat.json`,
`all_on_ending_term.json`) and the partial `s6` log stay on disk. No arm of `s7` ran. The
continuation `grade-the-ending-term-arms-against-flat-six-seeds` is retired as **VOID**. Its gate
file `grade.rc` will never be written.

**What replaces it.** This comparison against flat is not re-run here. The director's ruled next
step comes first: the rankq-against-twin re-grade on a base that descends from `a189c2824` and from
focus 3's fix 0, using the regime-split predictions filed in `3e032230b`. The ending-term arms can
be re-preregistered on a fixed base after that.

## 6. Prediction filed after d031000d6, before the arms (2026-11-30)

**Written 2026-11-30 by the delivery seat (executor), claim
`the-ending-term-arms-are-predicted-before-they-run`.** No arm of the re-take had started. Its gate,
`/var/tmp/se-fix0-anchor-refit-landed.sha`, did not exist. I did not open the void `s2`–`s5` outputs
of §5. The input is the 372beda92f grade (`SEAT_RESULT_THE_RENEWAL_BELIEFS_ACROSS_BOTH_ENDING_TYPES_ON_372BEDA92F_2026-11-30.md`,
landed `d031000d6`): pooled conditioned − live AUC +0.448 [0.365, 0.531], within fix endings −0.009.
**§2 and §3 stand as filed.** This section adds to them and replaces nothing.

### 6.1 Which offers the conditioned belief moves (counted on 372beda92f, not on the arms)

The belief reaches an offer through one gate, `retention_considers_the_renewal`: belief > 0.30
(`RETENTION_THRESHOLD`; both the at-the-flips cut and the skip are off in `CURRENT_POLICY`).
Conditioning is `1 − (1 − p)^m`, and the 2019 multipliers are default 0.047, fixed 0.943 and
default-after-declined 0.989. Every multiplier is ≤ 1, so conditioning can only take a renewal
**out** of consideration. It can never bring one in. I counted the graded states against the 0.30
cut, live belief against conditioned (`/var/tmp/se-seat-etpred/cross.py`, through the grader's own
`_states`):

| type | states | leavers | considered live → conditioned | lose consideration | gain |
|---|---|---|---|---|---|
| default | 95 | 0 | 42 → 7 | **35, all stayers** | 0 |
| fixed | 71 | 39 | 16 → 16 (6 leavers) | 0 | **0** |
| default after declined fix | 4 | 0 | 1 → 1 | 0 | 0 |

**Correction to the item's own frame.** The item asked how many fix endings *gain* an offer.
The answer is none, by construction. The fixed multiplier is below 1, and the 33 fix-ending
leavers under the cut stay under it. What the belief does is stop considering 35 default-anniversary
stayers. Consideration is not an offer, though. Downstream there are still the cut sizing, the
market-beats-the-fix and can-buy gates, the B8 coin and the value test, and on this book only **23
offers** were made in all. Four of those fell in graded states: 3 fixed and 1 default. So the
offers the belief would actually remove are about **1 per run, at a default anniversary, to a
household that P10c says does not leave**.

### 6.2 What that predicts for `all_on_ending_term − flat` (per seed, six seeds)

Flat makes no targeted offer, so this difference is mostly **the bundle's** (§0.1). The belief's
own part is the ≈1 removed default offer: £0 of departure, and one offer's cost saved.
Denominator: about 2,000–2,600 household-years per run (608 billing accounts and 3,192
supply-point-years of terms on 372beda92f).

| | prediction (sign, range) | confidence |
|---|---|---|
| **P6.1 the belief's mechanism** | in the arm, no retention offer goes to a fix-ending renewal whose unconditioned belief is ≤ 0.30, and default-anniversary offers fall to ≤ 2 per run | 85% |
| **P6.2 departures, paired** | arm − flat is **negative** (fewer departures), −1 to −8 households per seed, with a mean near −3 (about −0.001 per household-year). Negative on ≥ 4 of 6 seeds | 60% |
| **P6.3 departure gross, GBP per household-year** | positive, mean **+£0.5 to +£4**. The 6-seed 95% interval spans zero | 55% (the interval spans zero; E5 gives 45% that it clears) |
| **P6.4 net, GBP per household-year** | mean **−£1 to +£2** | 70% |
| **P6.5 no default-type departure money** | no departure difference falls on a default-anniversary household inside its 365-day window, except through `drift_departure` | 80% |

### 6.3 What would refute it

- **The mechanism is refuted (P6.1)** if the arm's `retention_log` holds a fix-ending offer whose
  unconditioned belief is ≤ 0.30, or more than 2 default-anniversary offers per run. Either one
  means the belief reaches offers by a route other than the 0.30 cut, and §6.1's counting is wrong.
- **The thesis is refuted (P6.2, P6.3)** if arm − flat departures are **positive** (more
  departures) on ≥ 4 of 6 seeds, or the mean departure gross per household-year is below zero. The
  bundle would then lose departures against doing nothing.
- **P6.5 is refuted** by any departure money at a default anniversary outside drift. That would
  contradict P10c as the world applies it, and §0.3 would have to be read first.
- Under every outcome, a **pass of §3 says nothing about the belief alone**. The 35 states it
  removes carry no leaver, so its own departure effect is predicted at zero. Only the owed
  `all_on` vs `all_on_ending_term` follow-on measures it.

## 7. The re-take's base, recorded before launch (2026-12-02)

**Written 2026-12-02 about 22:30Z by the delivery seat (executor), claim
`the-ending-term-arms-re-run-on-a-base-that-notifies-occupant-svt-exits`.** No arm of the re-take had
started. Sections 2, 3 and 6 are unchanged and are what this run grades.

- **Base.** `9f19fe5a8850af4b66e7a14a7021ecefcef85c5f` (origin/main when the gate
  `/var/tmp/se-fix0-anchor-refit-landed.sha` = `030f1838c1` appeared at 22:24Z), pinned in a locked
  detached worktree `/var/tmp/se-etarms2-wt`. `git merge-base --is-ancestor` holds for `c4117de700`
  (occupant SVT exits notified), `a189c2824` (offers answered on the redrawn die) and `126ecbd7b1`
  (section 6). `tests/simulation/test_an_offer_is_answered_on_the_roll_the_floor_redrew.py` passes
  at that base (2 passed). Every output's `producing_commit` must equal it.
- **What is new against the void run.** The company is now notified of **36** occupant SVT exits it
  never saw before `c4117de700`. That figure was counted on the anchor8 capture
  (`SEAT_RESULT_THE_RENEWAL_BELIEF_RE_SCORED_ON_THE_SVT_DEPARTURES_2026-11-30.md`, R1; 2019: 6). It
  is context for reading the departure channel, not a prediction.
- **Order.** Section 6 was committed at `126ecbd7b1`, 2026-11-30T22:59:43Z. That precedes this
  section and every launch, and the driver refuses to run before this section is on origin.
- **Where it runs.** The driver is `/var/tmp/se-etarms2-out/drive.sh`, with the same arms, seeds
  (2-7), grader and placebo slot as section 0. Outputs go to `/var/tmp/se-etarms2-out/s{N}/`, and
  the grade to `/var/tmp/se-etarms2-out/grade.{txt,rc}`. None of the void `/var/tmp/se-etarms-out`
  outputs is pooled or graded.
- **Queued behind the refit re-grades.** `after_regrades.py` (beside the driver) holds the first
  arm while a rankq or A4 re-grade unit launched after the gate is live. It goes when both have run
  and exited, or 18 h after the gate if one never launched. Their continuations had expired unheld,
  so they are re-handed in the same turn.
- **How P6.1 is read.** `retention_log` rows carry the conditioned belief
  (`company_churn_estimate`) but no type and no unconditioned belief. The reader joins each offer to
  `desk_belief_log` on (account, term start) to get `ending_term_type`. Every multiplier is <= 1,
  so conditioned <= unconditioned. That makes a fix-ending offer above 0.30 conditioned also above
  0.30 unconditioned. Only an offer at <= 0.30 conditioned needs the year's multiplier inverted
  (`p = 1 - (1 - c)^(1/m)`), and the offer itself already refutes section 6.1's "one gate" reading.
- **Disclosed.** To confirm the arm output carries `retention_log` and `desk_belief_log`, I opened
  the void `s2/all_on_ending_term.json`'s key set and saw its offer count (37). No departure,
  money or flat-arm figure was read.

## 8. Reading frame from the rankq re-grade, filed before the grade (2026-12-05)

**Written 2026-12-05 by the delivery seat (executor), claim
`the-ending-term-against-flat-seeds-2-7-are-preregistered-on-the-refit-world`.** The item asked for a new
pre-registration that supersedes this one on the fixed base. **That premise is spent, and nothing here is superseded.**
§7 already pinned the re-take on `9f19fe5a88`. That commit descends from `030f1838c1` (`git merge-base --is-ancestor`
holds). The arm outputs on disk carry `world_identity.digest` = **`3f5d1f61f355e9a3`** (`s2/flat.json` and
`s4/flat.json`), which is the rankq re-grade's world. The run is live under `longjob-etarms2-driver`. At filing,
`s2` and `s3` are complete, `s4/flat` is complete, and `s4/all_on_ending_term` is queued for memory. **Disclosed:** to
confirm the base, I read only the digest field of those two outputs. I read no departure, money, offer or log figure from
any etarms2 output. §2, §3 and §6 stand as filed. This section adds the reading frame the rankq result
(`SEAT_RESULT_THE_RANKQ_REGRADE_ON_THE_REFIT_FIX0_WORLD_2026-12-05.md`, §6) owed this run. It changes no prediction
and no decision rule.

### 8.1 Volume or aim: this comparison is volume, by construction

Flat (`FLAT_SUPPLIER_POLICY`) makes **no** targeted retention offer (`tools/per_customer_switch_arms.py`: "flat makes
none"). So `all_on_ending_term − flat` is **offers against no offers**. It is a volume comparison, and nothing in it
measures aim. The rankq pair was different: rankq made 46% of the twin's offers (10.7% against 23.2% of asked renewals),
so neither volume nor aim was held fixed there. Here volume is the whole difference. The grade must therefore print:
- **Volume:** offers per arm per seed, and offers ÷ asked renewals. Flat's must read 0. A non-zero flat count voids the
  frame and is read first.
- **Aim, inside the arm only:** the offered households' mean percentile among the arm's stayers' conditioned beliefs, as
  `offered.py` read it for rankq (rankq 0.77, twin 0.31). Context, not a test: no flat counterpart exists.
- No sentence in the grade may say the bundle "aims better than flat". It can only say that offering beat, tied or lost
  to not offering.

### 8.2 Regimes read apart, never pooled

Dating follows the rankq grade's §3 rule, fixed now rather than at grading. Each household-seed belongs to the regime of
the **first** renewal at which the arms differ on whether an offer was made. Since flat makes none, that is the arm's
first offer to that household. Households with no such renewal form their own row. Rows sum to the whole. Regimes:
**1** pre-cap 2016–18, **2** cap era 2019–H1 2021, **3** crisis H2 2021–23, **4** after 2024.
- Regimes 1 and 2 are each signed on their own. Differing signs, or an interval through zero, read **"we cannot tell"**
  for that regime.
- Regimes 3 and 4 are printed **beside** them as counts and contributions. They are not signed into any thesis reading.
  Prior: on this world regime 3 had **0** offer-differing renewals in the rankq pair, and regime 4 had 6.
- The §3 decision rule is still graded on the whole, as filed. The regime rows say where it came from. They cannot
  rescue or sink it.

### 8.3 After 2024 is flagged

On `3f5d1f61f355e9a3`, regime 4's anchor is still the borrowed **20.817509**, never refit
(`docs/staging/SEAT_FINDING_THE_REGIME_4_ANCHOR_WAS_NEVER_REFIT_AND_THE_WORLD_STILL_LEAVES_TOO_OFTEN_AFTER_2024_2026-12-05.md`).
The world leaves too often after 2024. That inflates departures there, and so inflates the value of an offer there.
Every regime-4 row, and any departure or money figure dated after 1 Jan 2024, carries **"unrefit world"** beside it. If
more than a third of the whole departure-gross difference falls in regime 4, the grade must say so in its plain-English
paragraph. A pass of §3 that leans on regime 4 is reported as **conditional on that refit**, as well as on P10c (§0.3).

### 8.4 Money is a split, not a verdict (4 Dec steer)

`departure` gross, household net and net are splits of **company** money between supplier and household. None of them is
a value-created verdict (M2, M3). No current run scores retention in household utility, and the per-segment reading the
steer asks for has no carrier yet (`docs/staging/SEAT_FINDING_THE_MARGIN_STEERS_ASKS_HAVE_NO_CARRIER_2026-12-05.md`).
So a §3 pass proposes the bundle **as a money split that clears the 23 Oct rule**. It is not "value created", and the
grade's headline must use those words.

### 8.5 Priors carried in, for context only

From the rankq pair on the same world:
- rankq − twin was **−£0.148 per household-year (−0.509, +0.134)**, which reads "cannot tell";
- belief AUC was 0.695 for the choosing supplier and 0.270 for the flat-rule one;
- asked renewals fell ×0.62 against the void book.

So the household-year denominator here should sit near the rankq twin's **≈4,200 per seed**, not §6.2's 2,000–2,600.
§6.2's per-household-year ranges are left as filed, and the grade reports both denominators. A seed whose household-years
fall outside 3,000–5,500 is flagged, not voided.

**Reverse:** append-only record; delete this section.

## 9. Graded (2026-12-05)

Graded in `SEAT_RESULT_THE_ENDING_TERM_ARMS_AGAINST_FLAT_ON_THE_REFIT_WORLD_2026-12-05.md`. §3 **not met**: no seed moved
a single departure, and mean net was −£424.82 ± £171.51. The bundle stays off. E0-E2 held. E3, E5, E5n, E6 and P6.2
were refuted. P6.3 missed. P6.1, P6.4 and P6.5 held.

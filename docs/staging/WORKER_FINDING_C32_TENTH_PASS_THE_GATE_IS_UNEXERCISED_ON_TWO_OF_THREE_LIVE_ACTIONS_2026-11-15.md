**Severity:** LATENT · **Lane:** C_customer_ops · **Epoch:** 3 · **Atom:** `C32_one_obligation_one_vulnerability_scorer`

# The enforcement gate is unexercised on two of its three live actions, and its own-hold column is wired off (2026-11-15)

Found by C32's tenth blind pass, on a 2016 live run. The full record is
`docs/staging/records/WORKER_RESULT_C32_TENTH_EXPERT_HOUR_THE_GATE_IS_TESTED_IN_OPERATION_ON_ONE_ACTION_OF_THREE_2026-11-15.md`.

## What was measured

On `main(report_end="2016-12-31")`, `may_take` was asked 6 times, all on the Consent offer
(5 permitted, 1 refused). The debt objection never reached the gate: its one request stopped on
the 28-day filter. Meter recovery was never asked, because no meter moves while
`method_prepayment_offer_take_up_share` is 0.

## The classes, in order of what they block

1. **Unexercised in operation** (owner C32). The DEBT_OBJECTION and METER_RECOVERY legs have only
   unit evidence.
   - *Done means:* a probe that sets take-up on in-process, over a window that includes 2021-05-04
     onwards, logs both legs of both actions.
   - *Constraint:* the curriculum value is not changed.
2. **The own-hold column is wired off** (owner C32).
   - The live desk's `own_holds` is None, so `collections_journey.py:864` and `:946` always pass
     False.
   - `company/interfaces/transfer_objection.request_debt_objection` never passes `own_hold` to
     `decide_debt_objection`, which defaults it to False.
   - So a COVERED cell on all three routed rows can never refuse live.
   - *Either:* wire the register.
   - *Or:* mark the column unrouted, with the reason, as `UNROUTED_ACTIONS` does for actions.
3. **One debt meter per billing account** (owner W2 meter book, with C32's check (e)).
   - `simulation/plan_offer_response.py:238` recovers a dual-fuel account's debt at the electricity
     rate on one meter.
   - The knowledge page does not state this.
   - Owed: name it in commons §5 as a simplification, or key the meter book by supply point.
4. **Plan re-offers 2-5 days apart** (owner: the collections desk, D lane).
   - ACC-SYN-2016-012 had 12 plan offers in 2016, including 07-15/07-17 and 09-16/09-18.
   - The trigger reads "a further bill missed".
   - Hypothesis, not yet tested: per-fuel bills on one account each count as a miss.
   - Contact frequency is a conduct question (SLC 0, the treating-customers-fairly standard).
5. **An offer of nothing satisfies 27.8** (owner C32).
   - The CONSENT_PPM_OFFER check reads `arrangement_offered` as a boolean.
   - All 69 live offers carry `instalment_gbp: null` while the world's take-up is off.
   - *Fixed 2026-11-15 (worker tick):* the column now needs an offer the household answered
     (agreed or declined). An unanswered offer, or a desk with no seam, withholds the Consent offer
     on `NO_ARRANGEMENT_OFFERED`, which now names the reason (27.6(a)(ii), 27.8). Live on the
     shipped world, every Consent offer is withheld on this ground. The both-ways live control runs
     a second 2016 run with plan answers on in-process (`high` row; curriculum unchanged). This
     partly meets item 1 for the Consent action only. Commons s.5, "The 27.8 column reads an
     ANSWERED offer". GAP: how many unanswered attempts make an offer "made" is not read.
6. **No payment method on `EnforcementCase`** (owner C32). A Consent PPM offer cannot be refused
   because the account is already on prepayment.
7. **"Negative" printed over unanswered evidence** (owner C32). In `_suitability_check`, the refusal
   is correct but the reason misdescribes it.

Fixed in the same tick: the world's concealing count was taken before the journeys' end-of-run
advance (4 counted, 5 made). It now comes after the journeys, under a control.

NEXT: C32_one_obligation_one_vulnerability_scorer

## Class 2, pre-registered before the probe ran (delivery seat, 2026-11-16)

The probe is `main(report_end="2016-12-31")` on the shipped world, with `may_take` counted per
action, per verdict and per refusing ground. Nothing else is changed. The class-2 change does not
alter any live input, so the prediction holds both before and after it.

- **CONSENT_PPM_OFFER:** asked once or more. Every ask is refused. Each refusal names
  `slc_27_5_to_27_8_ability_to_pay`, because the item 5 fix means an unanswered offer is no 27.8
  offer and plan answers are off on the shipped world. 0 permitted.
- **DEBT_OBJECTION:** asked 0 times. Its one request stops on the 28-day filter before the gate.
- **METER_RECOVERY:** asked 0 times, because no meter moves while take-up is 0.
- **`own_hold_winter_moratorium`:** named in 0 refusals on every action.

**Result, beside the prediction** (`main(report_end="2016-12-31")`, origin `d28822a71e` plus this
change, which adds only a dict that no live path reads):

| action | predicted | printed |
|---|---|---|
| `consent_ppm_offer` | asked at least once, all refused on 27.8, 0 permitted | asked 6, refused 6, all naming `slc_27_5_to_27_8_ability_to_pay`; 1 also names `slc_27_6_a_iii_safe_and_practicable`; 0 permitted |
| `debt_objection_on_switching` | asked 0 | asked 0 |
| `recovery_through_the_meter` | asked 0 | asked 0 |
| the four unrouted actions and support | asked 0 (not stated before the run) | asked 0 |
| `own_hold_winter_moratorium` | named in 0 refusals | named in 0 |

The prediction held. The second ground on one Consent refusal is the S&RP finding, which the
prediction did not rule out. Live, the gate is now one-sided: no Consent offer is permitted on the
shipped world, so the permit leg in operation rests on item 5's second run (plan answers on,
in-process). The probe script is at `/tmp/c32p2/probe.py`; it is not kept.

## Class 2, closed as unrouted with its reason (delivery seat, 2026-11-16)

- **Does a real supplier keep a register of its own holds? Yes.** A dated or open-ended lock,
  with a reason, sits on the contract account, and the dunning run skips the account (SAP IS-U
  dunning lock).
- **What is missing here is the policy that places a hold.** No company decision writes a
  `MoratoriumRecord`. Wiring an empty register would read as live and refuse nothing. So
  `UNROUTED_GROUNDS` in `company/billing/winter_moratorium.py` lists `own_hold_winter_moratorium`
  with that reason, as `UNROUTED_ACTIONS` lists actions.
- **Knowledge first.** The commons page has a new s.5 note, "The own-hold column is unrouted".
  **GAP:** when a real supplier places a discretionary hold is not published.
- **Controls** (`tests/company/billing/test_an_unrouted_ground_has_no_writer.py`):
  1. A ground is listed unrouted exactly when no company code writes it. Mutation-proven both
     ways: the row deleted with no writer reds; a planted writer while still listed reds.
  2. The desk's meter-recovery route and `decide_debt_objection` each permit with no hold and
     refuse with a real register holding one. Mutation-proven: the desk passing `own_hold=False`
     reds.
- **No live input changed,** so no book moves. That keeps faith with "land after the D5-fixed
  book publishes": that book still changes one thing.
- `method_prepayment_offer_take_up_share` is not touched.

## Classes still open, with owners (2026-11-16)

| class | what | owner |
|---|---|---|
| 1 | DEBT_OBJECTION and METER_RECOVERY unexercised in operation (Consent half-met by item 5) | C32 |
| 3 | one debt meter per billing account, not on a knowledge page | W2 meter book, with C32 check (e) |
| 4 | plan re-offers 2-5 days apart | collections desk, D lane |
| 6 | no payment method on `EnforcementCase` | C32 |
| 7 | "negative" printed over unanswered evidence in `_suitability_check` | C32: **closed 2026-11-18**, below |

Closed: 2 (unrouted, above) and 5 (2026-11-15).

## Class 1, pre-registered before the probe ran (delivery seat, 2026-11-16)

The probe counts `may_take` per action, verdict and refusing ground on `main(report_end=E)`, with
two world settings switched to the register's `high` row in-process: `plan_offer_response.BASIS`
(plan take-up 0.53) and `payment_method_dynamics.STRENGTHS` (prepayment take-up 0.4). The
curriculum value is not touched. Two windows: E = 2016-12-31, and E = 2021-12-31, the first year
end after Breathing Space comes into force on 2021-05-04.

| action | 2016-12-31, predicted | 2021-12-31, predicted |
|---|---|---|
| `consent_ppm_offer` | asked; both permitted and refused (as item 5's control) | both |
| `recovery_through_the_meter` | asked at least once; all permitted (no Breathing Space before 2021, and I expect no 27A report this early) | asked; permitted at least once; refused at least once, on 27A or Breathing Space |
| `debt_objection_on_switching` | asked 0 (on the shipped world its one request stops on the 28-day filter) | asked at least once; permitted at least once; refused 0 (Breathing Space × a switch × debt over the de-minimis is rare) |
| `own_hold_winter_moratorium` | named in 0 refusals | named in 0 refusals |

If a leg is still not taken at 2021-12-31, it is a finding about how far the world reaches. I do not
lengthen the window until I find a leg.

**Result for 2016-12-31, beside the prediction** (origin `57158c97c5`; wall clock 42 min, CPU 4.7 min):

| action | predicted | printed |
|---|---|---|
| `consent_ppm_offer` | permitted and refused | asked 2: 1 permitted, 1 refused on `slc_27_5_to_27_8_ability_to_pay` |
| `recovery_through_the_meter` | asked at least once, all permitted | asked 1 (ACC-SYN-2016-005, on 2016-12-31): permitted |
| `debt_objection_on_switching` | asked 0 | asked 0 |
| `own_hold_winter_moratorium` | named in 0 refusals | named in 0 |

The prediction held. Meter recovery's PERMIT leg is now exercised in operation, on one account.
Its refuse leg and both debt-objection legs wait for the 2021-12-31 window, which is running. The
Consent rung is asked 2 times here, against 6 on the shipped world: once plans are answered, some
accounts cure before day 90. The probe script is at `/tmp/c32c1/probe.py`. It wraps
`winter_moratorium.may_take` and the name `transfer_objection_register` imported, and it is not
kept.

## Back on the queue, 2026-11-18 (worker tick)

This file was moved to `done/` in the working tree on 16 Nov 15:39 and never committed. Classes 1,
3, 4 and 6 were still open, so it is back at the staging root.

**The 2021-12-31 window did not finish.** `/tmp/c32c1/r2021.log` stops at simulated 2018-08-13,
last written 16 Nov 16:05. It wrote no `r2021.json`, and no process is running it. The 2016
window took 42 min wall clock for one year, so the 2021 window needs about four hours. It ran
while the memory governor reports its budget exhausted, so the likeliest cause is the run being
killed. That is not established: no record says what killed it. Class 1's refuse leg for meter
recovery and both debt-objection legs are still unexercised in operation. The probe
(`/tmp/c32c1/probe.py`) is intact. Relaunch it as a declared, waited-on run (`tools/wait_for.py`),
not as an untracked background job.

**Class 7, closed.** `_suitability_check` printed `NOT_SUITABLE` ("finding is negative") whenever
the in-effect S&RP record found the bar, including where every bar item was an unanswered
question. It now prints `SUITABILITY_UNANSWERED` in that case. It prints "negative" only where
something held or answered found the bar. The refusal and its ground are unchanged, so the live
gate refuses exactly what it refused before. Only the words differ. The evidence prefix
`UNANSWERED_EVIDENCE` now lives in `winter_moratorium` and the S&RP builder writes it, so the
gate and the builder cannot drift apart. The control is
`test_an_unanswered_conversation_is_refused_as_unanswered_not_as_negative`, mutation-proven both
ways: the gate always printing "negative" reds it, and the gate calling a real bar "unanswered"
reds it. The commons §5 S&RP paragraph is amended (K8).

| class | state |
|---|---|
| 1 | open: the 2021 window must be rerun |
| 3 | open (W2 meter book, with C32's check (e)) |
| 4 | open (D lane) |
| 6 | open (C32) |
| 7 | closed, 2026-11-18 |

## Class 1, the 2021 window relaunched as a declared job (worker, 2026-11-22)

The pre-registration above (2021-12-31 column) stands unchanged; this run reads it. The 16 Nov
attempt died untracked at simulated 2018-08-13. It is now a declared long job:
`longjob-c32-class1-window-2021`, launched 13:04:19Z 22 Nov (pid 629219), admitted at 18,844 of
23,010 MB with a declared peak of 6,200 MB (`background/sim_runner.py`: "a cycle peaks at ~6 GiB").
It runs the same probe (now kept at `/var/tmp/c32c1/probe.py`, not `/tmp`) on origin/main
`b9ca3a24c9` in a detached worktree `/var/tmp/c32c1-wt`, which the job removes when it ends.
Expected about five hours (42 min for 2016 alone). Artefact `/var/tmp/c32c1/r2021.json`; log
`/var/tmp/c32c1/r2021.log`. Re-ask with `python3 -m background.launch_liveness --check`.
Since the 2016 window, class 6 landed (8aa5aa350a, `already_on_prepayment` on the PPM actions), so
a second Consent offer on an account the desk already moved is now refused by name. The 2021
predictions did not rule that out, and it may add refusals on `consent_ppm_offer`.

| class | state |
|---|---|
| 1 | running: 2021 window, `longjob-c32-class1-window-2021` |
| 3 | open (W2 meter book, with C32's check (e)) |
| 4 | open (D lane) |
| 6 | closed, 8aa5aa350a |
| 7 | closed, 2026-11-18 |

## Class 1, the 2021-12-31 window, beside its prediction (worker, 2026-12-01)

`longjob-c32-class1-window-2021` finished on 22 Nov at 13:54Z (3,003 s), on origin/main
`b9ca3a24c9`. That is before 1d10593509 (no premise step after supply ended). The artefact is
`/var/tmp/c32c1/r2021.json`, read for the first time today. The pre-registration was unchanged.

| action | predicted | printed |
|---|---|---|
| `consent_ppm_offer` | both | asked 94: 51 permitted, 43 refused (31 on 27.5-27.8, 21 on 27.6(a)(iii); some on both) |
| `recovery_through_the_meter` | permitted ≥1, refused ≥1, on 27A or Breathing Space | asked 16: 2 permitted, 14 refused, all on `slc_27a_self_disconnection`; Breathing Space named 0 times |
| `debt_objection_on_switching` | asked ≥1, permitted ≥1, refused 0 | asked 1 (SYN-2016-206, 2018-04-25): permitted |
| `own_hold_winter_moratorium` | named in 0 | named in 0 |

**The prediction held on every row.** Class 1's done-means asked for both legs of both actions:
- **Meter recovery:** met.
- **Debt objection:** its refuse leg is still not taken in operation. As pre-registered, that is a
  finding about how far the world reaches, so the window is not lengthened. One objection request
  in six years is the binding fact. Breathing Space × a switch × debt over the de-minimis did not
  occur.

**New, and more important than the tally (class 8, owner C32 with the payment triad).** All 16
meter-recovery asks are dated **2021-12-31**, the run's last day. The 2016 window's one ask was
dated 2016-12-31 too. The desk asks the recovery row at every advance
(`collections_journey._read_meter_recoveries` → `_pause_recovery`). In the live run, though, an
account's journey is advanced only:
- by a `record_period` walk when one of its bills posts (`background/live_payment_triad.py:2137`), or
- by the `run_end` walk (`:2152`).

A refused ask pauses deductions only **after** the day it is asked. So all 14 27A refusals land
after every deduction the run counted has been posted as cash. **In operation, the gate decides the
meter row both ways, and its refusal changes nothing.**

Explanations, ranked by the evidence:
1. **Most likely: no bill is posted on these accounts after the move,** so no `record_period` walk
   comes back to them before `run_end`. Two things support it:
   - the desk's own docstring: "a household on a meter misses none, so nothing else would bring
     this desk back";
   - every ask in both windows sits on the report end.

   It is not yet tested. The test is to count `record_period` walks per moved account after its
   `moved_on`.
2. Walks do happen, but `advance` returns early (`through <= after`) because the Consent day's walk
   already passed `through`. This is less likely, because a later bill would move `through` forward.
3. The probe's wrapper missed mid-run asks. This is ruled out: the wrapper replaces
   `winter_moratorium.may_take`, the name `_pause_recovery` resolves through `_gate.may_take` at
   call time.

There is also a second oddity: 14 of 16 moved households are on the 27A watch at the end. That is
consistent with a watch counting interruptions over up to five years with no lapse. It is
unestablished, and it is worth reading once class 8's walk is fixed, because the refusal share
depends on when the question is asked.

*Done means for class 8:* a live run in which a moved meter's recovery row is asked on a date
before the run's end, and a 27A refusal pauses at least one deduction the run would otherwise
have posted. This needs a walk trigger for accounts on a meter, and that sits in
`background/live_payment_triad.py`, outside this atom's file_scope. It changes live books, so it
lands after a pre-registered prediction of which book columns move.

| class | state |
|---|---|
| 1 | meter recovery met (2 permitted, 14 refused); debt objection refuse leg not reached by the world in six years, recorded, not chased |
| 3 | open (W2 meter book, with C32's check (e)) |
| 4 | open (D lane) |
| 6 | closed, 8aa5aa350a |
| 7 | closed, 2026-11-18 |
| 8 | **open: the meter-recovery gate is asked only at run end, so its refusals pause nothing (C32, with the triad)** |

## Class 8, explanation 1 tested, and corrected (worker, 2026-12-01, later the same day)

Explanation 1 above was right that no bill posts after the move, but it gave the wrong reason. I read
the 2021 log (`/var/tmp/c32c1/r2021.log`), taking the last electricity term per account:

- **All 16 moved accounts had already left supply when their meter was moved.** Examples:
  - ACC-SYN-2016-005: its last term ends 2016-07-01 (CHURN-SVT); its Consent offer is 2016-10-26.
  - ACC-SYN-2016-028: last term ends 2019-07-01; Consent offer 2019-11-03.
  - Fourteen more, with the same shape. Fourteen of the sixteen show a `[CHURN]`/`[CHURN-SVT]`
    departure. Two (453, 484) end without a churn line.
- **The same holds for 47 of the 51 permitted Consent offers.** Their asks are dated after the
  account's last electricity term ended. Three of the 51 have no electricity term in the log.
  This is a proxy: the gate reads the company's own closure, not the log.

So the end-of-run asks are not a missing walk trigger. These are meters at premises the company no
longer supplied. 1d10593509 (23 Nov, after this run's `b9ca3a24c9`) now refuses that Consent offer
by name (`SUPPLY_ENDED`).

On a SUPPLIED moved account, the code already walks mid-run:
1. `record_period` keeps posting its bills, as PREPAYMENT (`on_meter`, `background/live_payment_triad.py:1563`).
2. Each bill walks the journey (`:2137`).
3. Each advance asks the meter row (`_read_meter_recoveries`).

**The proposed walk-trigger fix is withdrawn: its premise was the closed-account defect, already
fixed at its source.**

**Pre-registered before the run launched** (2021-12-31 window, the same probe, origin/main
`412e6fd7bf`, which contains 1d10593509):

| row | prediction | refutes |
|---|---|---|
| consent_ppm_offer permitted | 4 (0 to 10) | more than 15 |
| consent refused on the supply-ended ground | about 47 (30 to 70) | fewer than 20 |
| accounts asked recovery_through_the_meter | 1 (0 to 4) | more than 8 |
| any meter-row ask dated before 2021-12-31, given at least one account asked whose supply ran past its move | yes | every ask dated 2021-12-31 (then the walk-trigger defect is real after all) |

The runs diverge (the world answers the company's actions), which is why the ranges are wide.

The honest risk is in the third row. If the run asks the meter row on 0 accounts, class 8
dissolves, but class 1's meter leg goes back to *unexercised in operation*. The 2 permitted and
14 refused asks in the 2021 read were all on closed premises. **That read no longer counts as
operation of the gate on a live customer, and is withdrawn as class 1 evidence for the meter row.**

## Class 8, the queued 2021 run beside its pre-registration (worker, 2026-12-02)

`longjob-c32-class8-window-2021-after-supply-ended-fix` finished on 1 Dec at 19:17 (1,886 s), on
`412e6fd7bf`. The artefact is `/var/tmp/c32c8/r2021.json`. The pre-registration above was unchanged.

| row | predicted | printed | verdict |
|---|---|---|---|
| consent_ppm_offer permitted | 4 (0 to 10) | **1** (ACC-PROS-2020-0043, 2021-10-12) | held |
| consent refused on the supply-ended ground | about 47 (30 to 70); refuted below 20 | **14** | **refuted** |
| accounts asked recovery_through_the_meter | 1 (0 to 4) | **0** | held, at the end I named as the risk |
| any meter-row ask before 2021-12-31 | yes, given a supplied moved account | no ask at all, so its condition never held | not tested |

**Row 2 was wrong, and why matters more than the count.** I predicted that the same asks would be
made and now refused by name. They were not made at all. The old run asked `consent_ppm_offer`
94 times, on 75 accounts. This run asked 29 times, on 23 accounts. Only 3 of the old run's
51 permitted accounts were asked at all. The fall happened before the gate, not at it.

Explanations, ranked by the evidence:
1. **Most likely: 7527a2e36c, which landed between the two runs.** That change has the world net
   a switching leaver's final bill on any closure. A leaver in debit is now asked the face value
   plus its ledger debit, so that debt is collected, and no collections journey opens to offer
   Consent. Evidence: 1d10593509's own message says "7527 hid that one instance". Not yet tested.
   Testing it means a one-variable run with 7527's `closing` forced off, and the class does not
   need that run (below).
2. The worlds diverged under the 13 commits that touched billing, collections or the triad between
   `b9ca3a24c9` and `412e6fd7bf`. This cannot be separated from 1 without that run.

The new `account_still_supplied` column was exercised in operation: 14 refusals, each on a
distinct closed account, and each named. That is evidence for 1d10593509 that the old run could
not give.

**What this does to the classes:**
- **Class 8 dissolves.** Its premise was asks on closed premises. There are no meter-row asks
  now, closed or supplied.
- **Class 1's meter leg goes back to *unexercised in operation*. This is the risk the
  pre-registration named.** There was one permitted Consent offer on a supplied account in six
  years, and it moved no meter before the run's end. So the world does not reach the meter-recovery
  gate on a live customer. Like the debt objection's refuse leg, this is recorded as a finding
  about how far the world reaches, and it is not chased by lengthening the window.
- **For the next reader:** a book of this size makes one permitted Consent offer in six years,
  with take-up switched on at the register's `high` row. I have not checked that rate against
  published PPM-under-consent install volumes, so I cannot say whether it is low. If it is low,
  that is a world/D-lane question, not C32's.

| class | state |
|---|---|
| 1 | meter recovery **not reached by the world in operation** (2021, after 1d10593509: 0 asks); debt objection refuse leg not reached; both recorded, not chased |
| 3 | open (W2 meter book, with C32's check (e)) |
| 4 | open (D lane) |
| 6 | closed, 8aa5aa350a |
| 7 | closed, 2026-11-18 |
| 8 | **dissolved 2026-12-02**: no meter-row ask in the post-fix run; its premise was closed premises |

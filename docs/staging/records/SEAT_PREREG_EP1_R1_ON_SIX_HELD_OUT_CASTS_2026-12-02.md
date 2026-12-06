**Severity:** RECORDED · **Lane:** B_commercial · **Epoch:** 2 · **Atom:** `EP1_clv_three_horizon` · **Claim:** `atom-ep1-clv-three-horizon` (scheduled tick)

# Pre-registration: does R1 (the shock months set aside) still beat R0 at the 2022 cut on six casts it has never seen?

Filed 2026-12-02 before any of the six books below exists. Pinned commit `def2b9fdfc` (R1 built and
off; the instrument's R1 is the company's own `settled_year_margins_outside_shock`).

## A premise correction first

The atom's block_reason and `EP1_A_CRISIS_ROBUST_RATE_DESIGN_NOTE_2026-12-02.md` §4.3 asked for a
replication "on a world whose shock is shaped differently, from EP17's varied population draw".
**No such world exists, and none can.** EP17 varies the cast: dwellings, premises, spend
(`varied_population_draw_activation.json`, 212aad383e). It does not vary the price path. The
2016–2025 record is a wall ("2022 is a fact, not a scenario"), so every seed meets the same shock.
The six seeds R1 was graded on (61113–61118) were already EP17 draws.

What a legal replication can test is narrower: **whether R1's lift holds on casts that played no
part in choosing it.** It cannot test whether the window generalises to a differently shaped shock.
That stays an untested limit, and it is stated beside the switch whatever this run says. The company
never meets a second shock inside 2016–2025, so the limit bounds what the switch claims, not what it
does in this world.

## The test

- **Books:** seeds 61107–61112 (listed in the activation file, never read for EP1), `seed_family
  member --founders 40 --shape all_wins --policy value_arm`, two waves of three, the same arguments
  as the graded six. Driver `/var/tmp/ep1_held/drive.sh`, output `/var/tmp/se-ep1held/books`.
- **Read:** `/var/tmp/ep1_held/read.py`, written before the run. It is `r1.py`'s R1 block with the
  old-book comparison removed: within-segment Harrell's C − 0.5 against `realised_margin_gbp`,
  pairs pooled across books, 2,000-draw within-book account bootstrap, seed 0. The grading words
  (supported / refuted / cannot tell / degrades) are the 2026-12-01 pre-registration's.

## Blind predictions

| | prediction | confidence |
|---|---|---|
| **H1, the test.** R1 − R0 at 2022 | > 0, interval excludes 0 | ≈80% |
| H2. R1's own term at 2022 | > 0, interval excludes 0 | ≈60% |
| H3. R0 at 2022 (the reversal replicates) | < 0 | ≈60%; interval excluding 0 ≈35% |
| H4. books with R1 > R0 at 2022 | at least 5 of 6 | ≈70% |
| H5, control. R1 − R0 at 2023 | does not degrade | ≈75% |
| H6, sanity. 2020 | R1 = R0 on every account to six places | an instrument defect otherwise |
| H7. fallback share at 2022 | between 8% and 20% (12.9% on the graded six) | ≈65% |

## What each answer changes

- **H1 supported:** R1's lift is not an artefact of the six casts it was chosen on. The switch
  `EP1_SHOCK_MONTHS_SET_ASIDE_IN_THE_VALUATION` may be proposed for switch-on, with the
  shock-shape limit stated beside it and the director told (G9: it moves an input to pricing).
- **H1 cannot tell or refuted:** the switch stays off and the +0.152 is reported as a
  six-cast result that did not replicate.

## Deviation: the run was relaunched (2 Dec, 14:41Z, before any member finished)

The first launch (07:51Z, `systemd-run` of `drive.sh def2b9fdfc`) measured nothing. A bare
`systemd-run` holds no admission, so every member asked the box for itself. It priced itself on
the settlement budget `seed_family` patches to 1e9 customer-years, and so declared 998,567,889 MB
against a 23,010 MB box. Wave 1 queued 14,400 s and exited rc=1 with `QueueTimeout` at 11:52Z,
and wave 2 was due to die the same way at about 15:52Z. No book was written. The unit was stopped
at 14:40Z and its directory kept as evidence at `/var/tmp/se-ep1held.queue-dead-20261202`. The
prereg hash it pinned (`0286488f…`) is in that directory.

The relaunch differs in two things only, and neither touches the measurement:
- the worktree is `def2b9fdfc` plus the admission hunk (`simulation/run_phase2b.py`,
  `simulation/premise_population.py`, `background/resource_headroom.py`), as landed on main. A
  budget above the curve's measured range is now priced at the `sim_run` class weight (7,066 MB),
  and a weight above the whole box refuses at once;
- `drive.sh` is started through `background.launch_long_job` with a declared peak of 10,500 MB
  (3 × `MEMBER_PEAK_MB`), the route M7 took on 1 Dec. Its members therefore run inside an
  admitted holder.

Same seeds (61107-61112), founders, shape, policy, `read.py` and hypotheses. Not changed: the
admission price still ignores founders, so a 4,000-founder all_wins book is not priced on its own
size (a GAP, not this run's question).

## Deviation 2: the relaunch never ran, and was launched again (5 Dec, 18:5xZ)

The 14:41Z/20:19Z relaunch did not measure anything either. At 20:19:33Z `drive.sh` exited 2
("worktree is not at def2b9fdfc"; launch record `ep1-held-out-r1-relaunch-def2b9fdfc`, died). A
later attempt rebuilt the worktree and started wave 1 at 22:27:34Z from inside a bounded tick, and
the tick's teardown SIGKILLed it at 22:28 (worker-tick-log, DOOMED-AT-TEARDOWN). Its directory is
kept at `/var/tmp/se-ep1held.aborted-20261202T2227`; the three member logs hold only import
warnings. No book was written, and nothing relaunched it for three days.

On 5 Dec the same `drive.sh def2b9fdfc` was launched through `background.launch_long_job --detach`
as `ep1-held-out-r1-relaunch2-def2b9fdfc` (peak 10,500 MB, artefact
`/var/tmp/se-ep1held/readout.json`). The worktree `/var/tmp/se-ep1held-wt` is at def2b9fdfc with
only the admission hunk applied, as above. The job is queued behind
`longjob-ep1-a4-regrade-refit-fix0` (20,500 MB declared), because the box cannot hold both.
Seeds, arguments, `read.py` and hypotheses are unchanged. No book from any launch has been read.

## Result

*Appended below after the read. No line above is to be edited.*

### Read 2026-12-06 on the six held-out books: R1 replicates. All seven predictions hold, and H1 is supported

**Inputs.** Books `/var/tmp/se-ep1held/books/member_6110[7-9].json` and `member_6111[0-2].json`,
written 09:34–10:09Z 6 Dec by longjob `ep1-held-out-r1-relaunch2-def2b9fdfc`. Every member exited
rc 0, the readout rc 0, and `readout.err` is empty. Read with `/var/tmp/ep1_held/read.py`, unchanged
since 2 Dec 07:51Z, before this prereg's first commit at 07:54Z (sha256 `a977e19c…`). The output
is kept verbatim at `/var/tmp/ep1_held/grade_readout_20261206.txt`. The cross-check is the
readout's own `ep1_within_segment` R0 at 2022, −0.04226 [−0.0756, −0.0090] on 14,659 pairs. It
matches `read.py`'s R0 below to four places. Each per-book term below is a point estimate.
`read.py` bootstraps only the pooled terms.

| | prediction (as registered) | reading | n | grade |
|---|---|---|---|---|
| **H1, the test** | "R1 − R0 at 2022: > 0, interval excludes 0" (≈80%) | **+0.1680 [+0.1375, +0.1971]** | 553 accounts, 6 books | **supported** |
| H2 | "R1's own term at 2022: > 0, interval excludes 0" (≈60%) | **+0.1257 [+0.0920, +0.1602]** | 553 | **supported** |
| H3 | "R0 at 2022 (the reversal replicates): < 0" (≈60%; "interval excluding 0 ≈35%") | **−0.0423 [−0.0767, −0.0067]** | 553 | **held**. The stronger form, interval excluding 0, also held |
| H4 | "books with R1 > R0 at 2022: at least 5 of 6" (≈70%) | **6 of 6** (table below) | 84–103 per book | **held** |
| H5, control | "R1 − R0 at 2023: does not degrade" (≈75%) | +0.0126 [−0.0124, +0.0373]. R1 +0.1931 against R0 +0.1805 | 587 | **held**. It does not degrade, and it cannot tell whether R1 helps |
| H6, sanity | "2020: R1 = R0 on every account to six places" | 0 of 298 accounts differ. Both terms +0.1829 [+0.1354, +0.2288] | 298 | **holds**. The instrument is sound |
| H7 | "fallback share at 2022 between 8% and 20%" (≈65%) | **54 of 553 (9.8%)** | 553 | **held** |

Grading words as in the 2026-12-01 prereg. "Supported" means the predicted sign holds with the 95%
interval excluding 0. "Degrades" means a negative contrast whose interval excludes 0.

**Per seed** (within-segment C − 0.5, point estimates; n is the accounts graded in that book at that cut):

| seed | 2020 R0 = R1 (n) | 2022 R0 | 2022 R1 | 2022 R1 − R0 (n) | 2023 R0 | 2023 R1 | 2023 R1 − R0 (n) |
|---|---|---|---|---|---|---|---|
| 61107 | +0.1910 (54) | −0.0863 | +0.1138 | +0.2001 (86) | +0.1757 | +0.1609 | −0.0148 (99) |
| 61108 | +0.1993 (49) | −0.0773 | +0.1018 | +0.1791 (98) | +0.1767 | +0.2176 | +0.0409 (99) |
| 61109 | +0.1969 (46) | −0.0478 | +0.1427 | +0.1905 (103) | +0.2333 | +0.2067 | −0.0266 (103) |
| 61110 | +0.1737 (47) | +0.0418 | +0.1745 | +0.1327 (85) | +0.2125 | +0.1980 | −0.0145 (93) |
| 61111 | +0.1214 (53) | −0.0138 | +0.1405 | +0.1543 (84) | +0.1596 | +0.2223 | +0.0627 (93) |
| 61112 | +0.2277 (49) | −0.0603 | +0.0873 | +0.1476 (97) | +0.1214 | +0.1528 | +0.0314 (100) |

At 2022, R1 is above R0 in 6 of 6 books and above 0 in 6 of 6. The lowest is 61112 at +0.087.
R0 is below 0 in 5 of 6; 61110 is the exception at +0.042. At 2023 R1 is below R0 in 3 of 6
books, unregistered, and none of the per-book gaps is bootstrapped. That is what a pooled
"cannot tell" looks like book by book. It is not a degradation.

**What it says.** On six casts that played no part in choosing it, R1 lifts the 2022 term by
+0.168, against +0.152 on the six it was chosen on, and the intervals overlap. R1's own 2022 term is
+0.126, against +0.110 there. The reversal under R0 replicates and is stronger here. Its interval
now excludes 0, where the original read sat at −0.041 with no registered interval. R1's lift is not
an artefact of the six casts it was chosen on. Three limits stand beside it:
1. **The shock shape is untested** (the premise correction above). One price path, one shock. The
   result says R1 generalises across casts, not across shocks.
2. **The terms order the valued accounts, not the book.** This is P5 of the 2026-12-01 prereg, and
   this run does not re-measure it. `readout.json`'s `ep1_scope` repeats it: the accounts EP1
   scored realise more than those it left unvalued.
3. **Same world, same pinned code** (`def2b9fdfc` plus the admission hunk). This is a replication
   across casts, not across model versions. The R0 drift finding of 2 Dec is untouched.

**The money split (M2): this result is neither value created nor value transferred. It is a ranking
accuracy, and the books it stands on show transfer.** R1 was built and **off** in every one of these
books (`value_arm`). The Harrell's C terms say how well each rate orders the realised margin of
accounts the company already holds. Nothing in them moves a pound to or from a household. The
books' own split is the following (homes CSVs, all six seeds):
- **The company's side:** mean `net_value_gbp` is £229.50 per home over 2,373 homes (±£21.29, 95%).
  Per seed it runs from £196.13 (61111) to £273.46 (61109).
- **The household's side:** mean `household_saving_gbp` is **−£442.41** per home, over the 2,073
  homes with a fully rated saving (300 are `None` by construction). Per seed it runs from −£412.13
  to −£498.78. Every seed is negative. Against the published default tariff, these households paid
  more than the cap would have charged them.

On these books, then, the company's margin is **transfer, not creation**, under the value_arm
policy with R1 off. A better ranking of who earns margin would, if acted on, find the households
from which value is taken more accurately. It would not by itself create value for them. **The case
for switching R1 on therefore rests on the household side, and this run does not show that side.**
Any switch-on must be graded on household saving and on company margin together, with R1 on against
R1 off on the same casts. That is how it is worded in the G9 proposal raised with this grade. This
is F11 applied: erring against our own thesis is the safe direction.

**Action.** H1 is supported, so the G9 switch-on proposal for
`EP1_SHOCK_MONTHS_SET_ASIDE_IN_THE_VALUATION` is raised in `for_the_director`
(`outside-the-23-oct-ruling-the-prereg`). The concern gate first refused it under the 23 Oct ruling,
which lets the machine turn on a switch whose registered rule is met. It is raised as outside that
ruling because this prereg registered H1 as licensing a proposal, not a switch-on, and a met
ranking rule is not a met value rule (M2). **The switch is not
flipped.** The recommendation states the shock-shape limit and the M2 reading above beside it.

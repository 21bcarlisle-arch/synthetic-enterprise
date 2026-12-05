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

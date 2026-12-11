**Severity:** LATENT · **Lane:** B_commercial · **Epoch:** 2 · **Atom:** `EP1_clv_three_horizon` (L3 step 3, HARDEN) · **Claim:** `ep1-expert-hour-on-the-published-table`

# EP1 Expert Hour: the published report holds none of EP1's ranking evidence, and it prints two CLV estimators side by side without saying they differ (2026-12-10)

**Subject.** `docs/reports/ANNUAL_REPORT.md` from the c43e7d34dc run, published 2026-12-10 05:56. The
sections walked were "Customer Lifetime Value — Three Horizons (EP1)", "CLV Trajectory", "Forward
Value on Held-Back History (cut 2020)" and "Portfolio CLV Evolution". No site page renders EP1's
figures. The proof row (gap 1.405, 140 graded) and the map row carry no table.

**Method.** Cold-eyes walk (`.claude/skills/cold-eyes-walk`). A fresh Opus fork played a former
supplier CCO doing due diligence. It got a 9 KB excerpt of those sections and nothing else, wrote
its priors first, and then read the excerpt. I wrote my own read before its result came back and
reconciled the two afterwards. **Independence: false.** It is the same model family, so the
blindfold gives blindness, not independence.

## The question the item asked

*Does the published page say the 2022 term is flat, and that the 2020 mean fell 25% on c43e7d34dc?*

**No to both.** The whole-book I1 ranking appears on no published page: 2020 +0.138 [+0.109,
+0.167] n=671, 2022 −0.001 (flat), 2023 +0.179. It is published only in staging and on the map
row's `block_reason`. The report's one held-back section is a 2020 cut. It grades departure AUC
(per-customer 0.448 [0.368, 0.528]) and margin absolute error, and does not grade I1. The 2020
snapshot mean (£141.94 at 9.3%, 196 counted) sits in the run output and appears on no page. So does
its 25% fall from £189.04, which missed the filed 5–20% band. The blind reader's answer to "does the
page tell me how well the value estimate ranks customers, by year, with intervals" was **no**.

## Findings, with how each was adjudicated

| # | Finding | Mine / blind | Verdict | Disposition |
|---|---|---|---|---|
| F1 | EP1's ranking evidence (I1 by cut, with n and interval) is unpublished. The page's only grade is a departure AUC that reads as "no skill" | both | CONFIRMED | **fixed in code, not yet on the page**: the held-back section now prints "Value ranking (EP1, I1)", C − 0.5 with n, pairs and 95% interval at 2020/2022/2023, from the run's own book and said to be one run. `extract_report_data` computes it, because only there does the run still hold its records, so the published report carries it from the next publish. The code moved to `forward_clv.ep1_held_back_ranking`, and `tools.seed_family` stamps the six books through it. Control: `test_the_report_publishes_ep1s_value_ranking.py` |
| F2 | Two CLV estimators share one page without a bridge. EP1 shows 240 accounts, mean £529.67 at 12.3%. Legacy `clv_snapshots` (saas.clv_model) in Trajectory and Evolution shows 187, £697 for 2025, and 2020 £754 (n=153) against EP1's £141.94 (n=196). The three method sentences disagree | both | CONFIRMED | **fixed (bridged, not retired)**: CLV Trajectory and Portfolio CLV Evolution each name `saas.clv_model.build_clv` as their estimator and say it is not EP1's (`LEGACY_CLV_IS_NOT_EP1`). EP1's section points back to them (`EP1_CLV_BRIDGE`). Retiring them is still open: they are ungraded, and the bridge only stops them being read as EP1 |
| F3 | "Margin per settled year: **not stated by this run**", although every snapshot year states `outside_shock` (R1) | both | CONFIRMED, cause measured | **fixed here**: `_margin_basis_line` took `max()` over the producer's wrapper (`discount_rate`, `aggregate_horizon`, `years`) and landed on `"years"`. Its test fed a bare year map the producer never emits. The new test uses the producer's documented shape, and removing the fix turns it red |
| F4 | The switch-regime caveat is printed twice in the held-back section | both | CONFIRMED, cause measured | **fixed here**: the renderer hardcoded it, and `bt.limitations` already carries it whenever a move register exists. Without a register the hardcoded line contradicted "cannot be split". The control asserts once with a register and absent without |
| F5 | The caveat says the move term "is the part of the departure level that held across it", but this book's move miss is −0.060 [−0.119, −0.001], whose interval excludes 0 | blind | CONFIRMED | **fixed**: the constant now stops at the switch claim, and `move_term_clause` reads the move clause off the run's own move interval: held, did not hold, or untold. Every branch is reachable in `test_the_move_clause_says_held_only_when_this_books_interval_holds_zero` |
| F6 | First-year accounts value mostly negative: 29 of 53, median −£40, mean −£307, against renewed accounts at 9 of 187 negative, median £604. They are e630e6ae7f's newly valued population, valued on part-year margin | mine | MEASURED, not explained | **open**: it is the obvious candidate for the 2020 mean's 25% fall, but that fall is on another book and stays unattributed. Testing it needs the 2020 snapshot split by first-year versus renewed on one book |
| F7 | All 354 accounts counted "ceased" in the population line print as `no_margin_observed` in the by-account table | both | CONFIRMED (354 = 354) | **open**, minor: print the population's reason |
| F8 | "Value" is margin before cost to serve and bad debt, but that caveat appears only in the held-back section | blind | PLAUSIBLE, not verified for EP1's margin | open question: check what `margin_per_settled_year` nets before acting |
| F9 | The portfolio-cohort column is £124.54 on every row, with no aggregate and no explanation of how it relates to the £529.67 mean | blind | CONFIRMED | open, minor |
| F10 | Legacy 2022 forward CLV is −£1,126 per account and EP1's 2022 snapshot is −£385.59. Neither is graded on the page | blind | CONFIRMED | folds into F1: the flat 2022 I1 term is the grade, and it is unpublished |

## What this means for the level

The Expert Hour bar is "a veteran finds no major gaps". Two major gaps remain open, **F1 and F2**,
so **the level stays 2** and no move is recorded. The next step is to publish the whole-book I1 by
cut, with n and intervals, in the report's held-back section (F1), bridge or retire the legacy CLV
series (F2), and re-walk.

**Update, same day.** F1, F2 and F5 are now fixed in code (see the table). The re-walk is not done
yet. It has to read a report published after the fix, because the I1 table is computed from the
run's settled records, and the c43e7d34dc report predates it. Walking that report now would only
find F1 again. So the re-walk comes after the next publish, and the level stays 2 until then.

## What this review did NOT ask, and why

- Whether the margins are right against real tariffs and wholesale costs. That is the world lane's
  margin-realism work, and this walk covered presentation and EP1's claims.
- Whether the 9.3% and 12.3% rates are justified. They are sourced on 63f7faeba1's knowledge page
  and were not in scope here.
- Whether the six-book I1 grade leaks held-back information. `grade.py` was reviewed when the
  2026-12-08 prereg was filed, not again.
- Whether the 25% fall is first-year dilution (F6). It needs a one-book split, which is not run here.
- Site pages other than the report. None of them carries EP1's table.

The duplicated caveat (F4) also tells us something about the surface. The same check, "the section
renders the backtest's limitations", would have caught it. It passed for two months because it
asserted presence, not count.

## Re-walk, 2026-12-11: the item said "no new run, render locally". That cannot be done. The I1 table needs a run, and one is in flight (2026-12-11)

**What the item assumed.** That `saas/reporting/annual_report.py` could re-render the report from the
latest graded book with no new world run, and then the cold-eyes re-walk of
`SEAT_FINDING_EP1_EXPERT_HOUR_THE_PUBLISHED_TABLE_DOES_NOT_CARRY_THE_RANKING_2026-12-10.md` could
read it.

**What the tree says.** The render-only path cannot produce the I1 table. The table is
`report["ep1_held_back_ranking"]`, and `extract_report_data` computes it from
`run_output["phase2b"]["all_records"]` (`_ep1_held_back_ranking`). The reduced report data does not
keep those records. The commit that added it, ed28db4ee, says so itself: "the saved reduced run
carries no settled records". On 2026-12-11 01:08 I measured every `phase4c_report_data.json` and
`run_output_latest.json` under `/var/tmp/*` and the shared tree. **None of them carries
`ep1_held_back_ranking`**, because they were all written before ed28db4ee. No pickled full run
exists either. The one other source is a seed-family member's `ep1_ranking`, and that is from a
different book. Pasting it into the c43e7d34dc report data would give a report that mixes two books.
A walk of that report would be a walk of something nobody published, so I did not build it.

**Premise check, re-measured.** ed28db4ee (F1, F2, F5) and a6c9f1d45 (the discount-rate copies) are
both ancestors of origin/main, so the CODE the re-walk needs has landed. The re-walk itself has not
been done. The work is not spent. It is waiting on a run.

**Duplicate-claim check.** `stochastic-market-model-build-lands-from-d5b21a6528` overlaps with this
item only on `docs/design/maturity_map.yaml`. It is the stochastic market model, which is different
work, so no disposition was taken.

**What is running.** At origin/main 99a01b437c there is a full `tools.run_annual_report`, with the
same argv as the weekly publisher's `background/sim_runner.py` but no `--fast`. It runs in its own
worktree, `/var/tmp/ep1-rewalk-render`, under its own session (`/var/tmp/ep1-rewalk-out/launch.sh`).
It writes:

- `/var/tmp/ep1-rewalk-out/ANNUAL_REPORT.md`, which appears only after a successful render, by
  rename from `.partial`
- `/var/tmp/ep1-rewalk-out/run_output.json`, the reduced data, which carries `ep1_held_back_ranking`
- `/var/tmp/ep1-rewalk-out/FAILED` if the run fails, with the log in `run.log`

This publishes nothing. `docs/reports/` and the site are untouched, and the weekly publish stays
held to 14 Dec.

**Pre-registration (written before the report exists).** Here is my prediction for the re-walk,
check by check:

1. *A reader sees I1 by cut with its interval.* **Passes.** The renderer prints the "Value ranking
   (EP1, I1)" lines for 2020/2022/2023, with n, pairs and a 95% interval. I expect 2020 and 2023 to
   read "orders by what they went on to earn" and 2022 to read "cannot tell", as on the six-book
   family (2020 +0.138, 2022 −0.001, 2023 +0.179). This is one run, so the intervals will be wider
   than the family's.
2. *The legacy CLV series is bridged or retired.* **Passes as bridged.** `LEGACY_CLV_IS_NOT_EP1`
   sits under both legacy sections and `EP1_CLV_BRIDGE` sits under EP1's. My risk is that a blind
   reader still treats two estimators with different means as one figure. If that happens, the
   bridge is wording, not a fix, and that becomes the new finding.
3. *The move-term caveat carries the run's own interval.* **Passes**, through `move_term_clause`.
   Which branch it takes depends on this run's move interval, and I do not predict that.

If all three pass and the blind reader raises no new major gap, record L3 through
`tools/level_promotion_gate.py` and close the 12-10 finding. Otherwise, file the failing check and
close the old finding.

**Correction, 2026-12-11 04:10Z: that run never finished.** What removed it: the render was started
from inside a worker-tick invocation, in an UNLOCKED worktree. At 01:09:54 that invocation's
`ExecStopPost` ran `background/fork_salvage.py`, which salvaged the tree (`SALVAGED None -> d638420fba
(/var/tmp/ep1-rewalk-render)`, journal pid 1146218, "1 salvaged, 0 failed, of 183 worktrees") and
removed it. The `sh` died with the invocation's cgroup, so its `|| echo ... > FAILED` never ran, and
that is why no FAILED file exists. **Relaunched** as long job `ep1-rewalk-render` through
`background.launch_long_job` (`--detach`, queued), with the same `launch.sh`. It runs in a fresh
worktree at the same path, at origin/main ea53f33ddd, and that worktree is git-locked "held by
queued long job longjob-ep1-rewalk-render" until the job exits. It declares 12500 MB, so it waits in
`longjob-ep1-rewalk-render-queued` behind the EP5 after leg (pid 917850, not pre-empted),
phase-marks-f800 and ep4-l3-pair-high. Its register row is written when it is admitted. Queue log:
`/var/tmp/longjob-ep1-rewalk-render-queued.log`. Job log: `/var/tmp/ep1-rewalk-out/launch.log`.

**Next.** This was handed off to the delivery lane as `ep1-expert-hour-rewalk-walk`. The draw is held
until `/var/tmp/ep1-rewalk-out/ANNUAL_REPORT.md` exists. If `FAILED` appears instead, read
`run.log` and re-launch with the same script.

## Re-walk result, 2026-12-11 ~12:00Z: all three checks pass as predicted, and two major gaps remain, so the level stays 2

**Subject.** `/var/tmp/ep1-rewalk-out/ANNUAL_REPORT.md` is the full `tools.run_annual_report` render of
the relaunched long job. It was not published. Its sections are "Customer Lifetime Value — Three Horizons (EP1)"
(l.1589), "CLV Trajectory" (l.2217), "Forward Value on Held-Back History (cut 2020)" (l.2237) and
"Portfolio CLV Evolution" (l.6402). The blind reader got a 10.5 KB excerpt
(`/var/tmp/ep1-rewalk-out/walk_extract.md`, with per-account rows trimmed and marked) and nothing else.
Persona: a veteran UK energy-retail CFO, priors stated first. **Independence: false.**

**Scored against the pre-registration above:**

| Check | Predicted | Rendered | Score |
|---|---|---|---|
| 1. I1 by cut, n, 95% | passes; 2020 and 2023 order, 2022 cannot tell; wider than family | 2020 **+0.087 [+0.027, +0.147]**, n=192, 10,230 pairs, orders. 2022 **+0.013 [−0.042, +0.068]**, n=186, cannot tell. 2023 **+0.133 [+0.078, +0.188]**, n=203, orders | **HIT.** Both ranked cuts sit below the six-book family (+0.138, +0.179), and each family figure lies inside this run's interval |
| 2. Legacy series bridged | passes as bridged; risk: a blind reader merges them anyway | The "not this section's" line sits under EP1, and "Estimator: … NOT EP1's" sits under both legacy sections. The reader counted two estimators and assigned every figure correctly | **HIT**, with one residual: the reader flagged the word *Portfolio* in "Portfolio mean value per account £503.76" next to "Portfolio CLV Evolution … £695". A skimmer could merge those two. MINOR wording |
| 3. move_term_clause reads this run | passes; branch not predicted | Move row −0.051 [−0.110, +0.007]; the caveat says "held across the cut (… holds zero)", which matches the row | **HIT.** The reader's objection is to the branch wording: an interval that includes zero is "cannot tell", not "held". MINOR wording |

**What the blind reader raised, adjudicated against the code** (I consulted the builder context only after reading its findings):

- *"EP1 value is gross, not net; the CTS/bad-debt caveat appears only in the backtest."* (MAJOR)
  **REFUTED for EP1's headline.** EP1's margin is `settled_year_margins` over
  `CLV_MARGIN_BASIS = "net_of_all_costs_margin_gbp"` (`company/analytics/customer_value_view.py:444`,
  `saas/clv_model.py:66`). That closes F8 above. **But it exposes the real defect**: the I1 grade scores
  that net-of-all-costs value against the backtest's `realised_margin_gbp`, which is "settlement-record
  net before cost-to-serve and bad debt" (`company/analytics/forward_clv.py:1345`). The I1 term asks whether
  a net value orders accounts by GROSS held-back margin, and 2022 is where bad debt lives. That is
  the cut that cannot tell. **CONFIRMED, MAJOR.** Filed as the new finding below.
- *"The only comparator scores 0.5 by construction; the honest baseline is a persistence ranker
  (trailing margin)."* (MAJOR) **CONFIRMED as a gap in the evidence.** EP1's H2 is the account's own
  settled margin times a book-level survival sum. So I1 cannot yet separate "EP1 infers" from "past
  margin persists". Nothing on file has measured it (grep of staging and items: none). Filed below.
- *Excluding the shock months (R1) flatters value.* This is a ruled design, stated on the page, so it is
  not a walk finding. *Per-customer departure AUC 0.447 < flat*: this is already F1's context from the first walk.
  *The "Three Horizons" title prints one basis*: H1 and H3 are in the by-account table, so this is MINOR.

**Verdict.** The three checks this walk was scoped to all pass. F1, F2 and F5 are verified on a rendered
report, and F8 is refuted. The Expert Hour bar is "no major gaps", and the reader found two that survive
adjudication: the grade's basis mismatch and the missing persistence baseline. **The level stays 2. No
move is recorded.** This finding is closed and superseded by
`SEAT_FINDING_EP1_I1_GRADES_A_NET_VALUE_AGAINST_GROSS_MARGIN_AND_HAS_NO_PERSISTENCE_BASELINE_2026-12-11.md`.
F6, F7 and F9 (minor, open) are carried there.

**What this re-walk did NOT ask.** It did not ask whether ranking customers improves any decision
(M4's method). That needs an intervention test, not a C-statistic. It did not ask whether value is
created or transferred (M2), because the excerpt carries only the supplier's side. It did not ask about
the six-book pooled grade, which is not on this page. It also did not ask whether the legacy estimator
should be retired rather than bridged: the check was "a blind reader does not merge them", and that
held.

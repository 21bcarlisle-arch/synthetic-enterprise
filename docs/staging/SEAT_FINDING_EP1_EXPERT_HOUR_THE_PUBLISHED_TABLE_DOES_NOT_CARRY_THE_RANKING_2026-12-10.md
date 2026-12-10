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

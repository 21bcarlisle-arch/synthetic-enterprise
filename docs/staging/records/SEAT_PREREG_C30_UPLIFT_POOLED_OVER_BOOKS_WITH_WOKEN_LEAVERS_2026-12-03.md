**Severity:** RECORDED · **Lane:** B_commercial · **Epoch:** unassigned · **Atom:** `C30_advice_reaches_a_household`

# Pre-registration: C30 send-to-all against send-by-uplift, pooled over refit-world books where the letter wakes leavers (3 Dec 2026)

**Filed before any arm in it exists.** At filing time `/var/tmp/c30-woken-out/` holds no `ALL_*.json` or
`UPLIFT_*.json`. The arms are queued to wait on this record reaching origin (`--awaits` on the landed-signal
file below), so none can start before it. This continues
`SEAT_PREREG_C30_SEND_TO_ALL_AGAINST_SEND_BY_UPLIFT_ON_THE_REFIT_WORLD_2026-12-01.md`, whose P2 (selection) could not
be graded because the default book woke no leavers.

## For the director, in plain English

The first test of "choose who gets the default-tariff letter" could not say whether the choice was clever,
because on that book the letter made nobody leave. The question is whether the company holds the letter back
from the people it would push away. To answer it, you need people it pushes away, and enough of them to tell a
clever choice from a random one. The arithmetic below says about 24 of them at the least. A refit-world book
gives about 0 to 9. So this runs the same pair on six more books and adds them up. If six books are not enough,
it adds books until they are, up to twelve. If twelve are still not enough, the answer is that the letter
moves too few customers for targeting to matter on this world. That is a finding in its own right.

## What exists already (census, read 3 Dec 2026 from the run outputs on disk)

Woken leaver = a letter recipient whose row is `churned` with `departure_cause == "price_position"` (the grade's own
definition, `grade.py`). Reader: `python3 -I /var/tmp/c30-woken/census.py <json…>`, from `/tmp`.

| Run | World | Letters | Woken leavers |
|---|---|---|---|
| ALL, default book (`c30-uplift-out`) | refit, `030f1838c1` | 594 | **0** |
| TWIN, seed 61101, half held out | refit, `030f1838c1` | 302 | **4** (2016, 2021, 2022) |
| send-to-all, seeds 61101 / 61102 / 61103 (`at-9bb30c4de5`, B and C arms) | pre-refit | 747–807 | 7 / 7 / 8 |
| send-to-all, default book (`c30-arms-out` B, C) | pre-refit | 786–803 | 9 / 9 |

So the default book is the outlier on the refit world (0 of 594 letters woke a leaver, against 9 before the refit),
and seed 61101 still wakes about as many as it did before (4 in half a book). No refit-world send-to-all exists on
any seed but the default, which is why the census below is the first step.

## The minimum count (before any launch)

M4 = k/n − w, where n is the woken leavers in ALL, k is how many UPLIFT withheld, and w is the share of letters
UPLIFT withheld (M3). Under a random cut, k ~ Binomial(n, w). One-sided exact test at 5%, and power against a true
M4 of +0.20 (`python3 -I /var/tmp/c30-woken/power.py`):

| n | w = 0.50: critical M4 · power | w = 0.68: critical M4 · power |
|---|---|---|
| 8 | +0.38 · 0.26 | +0.32 · 0.36 |
| 16 | +0.25 · 0.45 | +0.26 · 0.41 |
| **24** | **+0.21 · 0.56** | **+0.19 · 0.68** |
| 32 | +0.19 · 0.64 | +0.16 · 0.82 |
| 40 | +0.15 · 0.81 | +0.14 · 0.90 |

**Minimum: n ≥ 24.** Below that, even a true M4 of +0.20 cannot clear the 5% line, so ±0.20 cannot be told
from a random cut. **Target n ≥ 32** (about 0.8 power at the w the first pair showed). A single refit book (0 to 9)
cannot reach the minimum, so the pair is **pooled over books**, not run on the best single book.

## Design

- **Base:** `030f1838c1f36d205bd856b876165a60e5c26e6d`, the base of the first pair, in a worktree at
  `/var/tmp/c30-woken-wt-030f1838c1`. It is not origin/main because origin has since moved the world: S6 (`81cc88dd5a`)
  redraws private renters' smart meters, and the weather store changed. Pinning the base keeps the TWIN evidence,
  the default-book pair and these books in one world. Driver: `/var/tmp/c30-uplift/arm.py`, unchanged.
- **Evidence:** the existing `/var/tmp/c30-uplift-out/TWIN.json` (seed 61101, `--holdout 0.5`). Seed 61101 is the
  evidence book, so it is not graded.
- **Stage 1, census = the ALL arms:** seeds **61102 to 61107**, no holdout, no evidence →
  `/var/tmp/c30-woken-out/ALL_<seed>.json`.
- **Stopping rule, fixed now:** if pooled woken leavers over the census books are ≥ 24, go to stage 2. If not, add
  ALL arms on seeds 61108 onward, one book at a time, until n ≥ 24 or twelve books in total. If twelve books
  give n < 24, P2 is **ungradeable at ±0.20 on this world**. That is written up as a finding, and stage 2 still
  runs so that M1 to M3 are measured.
- **Stage 2, UPLIFT arms:** on **every** census book, not only those with woken leavers. Choosing books by
  their ALL outcome would bias M1 to M3. Each arm uses `--evidence /var/tmp/c30-uplift-out/TWIN.json` →
  `UPLIFT_<seed>.json`. Each pair differs only in `svt_contact_uplift_evidence`.
- **Grader:** `python3 -I /var/tmp/c30-woken/grade_pooled.py /var/tmp/c30-woken-out`. Checked on 3 Dec against
  the first pair: it reproduces M1 −£542.1, M2 +£505.5 and M3 0.678 (403/594).

## Predictions

| | Measure | Predicted | Wrong if |
|---|---|---|---|
| **Q0** | Census: woken leavers per refit book, seeds 61102–61107 | mean **4** (0 to 9); pooled **24** (12 to 40) | Pooled under 12 (then the refit has made the letter's churn effect rare, and the default book is not the outlier) or over 48 |
| **P1** | M3 pooled | **0.65 (0.50 to 0.80)** | Under 0.40 or over 0.85 |
| **P2** | M4 pooled | **0.00 (−0.20 to +0.20)**. The prior leans negative: the rule withheld 14–50% of woken leavers against 49–59% of letters | **Above +0.20 with the exact tail ≤ 0.05: the rule selects, and the thesis has its first win.** Below −0.20 with the lower tail ≤ 0.05: it selects backwards |
| **P3** | M2 pooled, company | positive; **+£3k (+£0.5k to +£15k)** over six books | Not positive |
| **P4** | M1 pooled, household | negative; **−£3k (−£6k to −£1k)** over six books | Not negative |

**The reading each outcome earns (M2: transfer is not creation).** If P2 holds, the company's gain is mostly the
re-fixes it withheld, which households pay for. That is a transfer, so the thesis's targeting claim is **not
shown**, and the next question is what the twin knows, not how many books there are. If P2 is refuted upward,
the company keeps leavers ahead of re-fixers, and its gain beyond households' loss is created value. The leavers'
gain at a rival stays unrecorded (GAP, §7.5a), so H is not a total in either case.

## What the reader does

1. Check that every arm ran in `/var/tmp/c30-woken-wt-030f1838c1` at `030f1838c1` (`git -C … rev-parse HEAD`), and
   that every UPLIFT JSON names `TWIN.json` as its evidence.
2. Grade Q0 from the census before any UPLIFT result exists, and write it here.
3. Run `grade_pooled.py`. Publish the per-book lines and the pooled line. Grade P1 to P4 as `held` / `missed`,
   quoting each miss, and do not edit the table above.

**If a launch came first.** If any arm started before this record's commit reached origin, the pair is **void,
filed late**, and that is written here.

**Reverse:** nothing to reverse. This is a record; the switches it reads are default off.

## Q0 graded from the census (3 Dec 2026, 12:10Z, before any UPLIFT arm started)

Five of the six ALL arms are complete. Each unit `longjob-c30-woken-all-<seed>` exited with `Result=success`,
status 0. Seed 61106 was still running, started 11:50Z, when this section was written. Reader:
`python3 -I /var/tmp/c30-woken/census.py`, from `/tmp`.

| Seed | Letters | Woken leavers | Years |
|---|---|---|---|
| 61102 | 625 | 5 | 2019, 2020, 2021, 2024 |
| 61103 | 610 | 4 | 2016, 2017, 2021 |
| 61104 | 575 | 9 | 2016, 2017, 2019, 2021, 2023, 2024, 2025 |
| 61105 | 594 | 8 | 2016, 2017, 2021, 2025 |
| 61107 | 627 | 8 | 2016, 2017, 2020, 2021, 2024 |
| 61106 | — | *running* | — |
| **Pooled, five books** | 3,031 | **34** | |

**Q0: held on the pooled count, missed low on the per-book mean.** Pooled is already 34 against a prediction of 24
(range 12 to 40), and it is not under 12. Whether it ends over 48, the stated refutation, depends on 61106. That
would need 15 or more on one book; no refit book so far has given more than 9. The per-book mean is 6.8 against a
predicted 4. Every book woke at least 4, so the default book's 0 of 594 is the outlier, as the census table above
suspected, not the refit making the effect rare. The 61106 line is added when `ALL_61106.json` exists.

**Stopping rule, applied as written: pooled ≥ 24, so go to stage 2. No books from 61108 onward.** This is decided
whatever 61106 adds, because a count cannot fall. Pooled n is already above the target of 32.

**Base check (reader step 1), with a caveat.** The worktree's HEAD is not `030f1838c1`. It is `3acba032d6`: four
`SALVAGE(auto)` commits on top of it (09:29Z, 10:09Z, 11:01Z, 11:19Z), made while the ALL arms ran. Those commits
and the worktree's dirty files touch only `docs/context-handshake-latest.md` and four `docs/observability/` files,
which the run writes as records for later processes. No file under `sim/`, `simulation/`, `company/` or `saas/`,
and nothing in `arm.py`, differs from `030f1838c1`. So the code every arm runs is the base's. This is the drift
`6296a34bb2` now guards against (it git-locks a queued job's `--holds` worktree). The lock covers the UPLIFT chain
only while `uplift-61102` is alive, so the reader re-runs this check at grading time.

## Stage 2 launched (3 Dec 2026, 12:12Z)

Six UPLIFT arms, one per census book. That includes every book, not only the ones with woken leavers.
`arm.py uplift_<seed> /var/tmp/c30-woken-out/UPLIFT_<seed>.json --evidence /var/tmp/c30-uplift-out/TWIN.json`,
workdir and PYTHONPATH `/var/tmp/c30-woken-wt-030f1838c1`, `SE_POPULATION_SEED=<seed>`, peak 7,600 MB, about
75 minutes each. The guest holds one 7,600 MB arm at a time, so the arms run in a chain.
`uplift-61102` waits on `ALL_61106.json`, so the census is complete before any UPLIFT arm starts. Each later arm
waits on the one before it (`--awaits`, follow deadline 14 h). The last output, `UPLIFT_61107.json`, is expected
around 20:00Z. Then grade with `python3 -I /var/tmp/c30-woken/grade_pooled.py /var/tmp/c30-woken-out` (reader
steps 1 and 3).

## Graded (3 Dec 2026, 22:40Z): P1 to P4 all held; the uplift rule does not select

**Q0, completed.** `ALL_61106.json`: 634 letters, **8** woken leavers (2018, 2021, 2023, 2024). Pooled over six
books: 3,665 letters, **42** woken leavers. That is under 48, so **Q0 held**, and n clears the target of 32.
*Correction beside the 12:10Z section:* it says the per-book mean "missed low". The mean was **higher** than
predicted (now 7.0 against 4), and every book falls inside the predicted 0-to-9 range. Q0's stated refutation is
on the pooled count only.

**Reader checks.**
- All six units `longjob-c30-woken-uplift-6110{2..7}` show `Result=success`, `ExecMainStatus=0`.
- Every `UPLIFT_*.json` has `evidence /var/tmp/c30-uplift-out/TWIN.json`.
- **Base.** `/var/tmp/c30-woken-wt-030f1838c1` no longer exists; it was removed after the chain finished, so its
  HEAD cannot be read now. Its salvage commits are kept: `3acba032d6`, then `4b48f0c3f5` (20:08Z), then
  `8c5db5ec5f` (22:18Z, the minute `UPLIFT_61107.json` was written). Salvage commits record uncommitted work too.
  `git diff --name-only 030f1838c1 8c5db5ec5f` lists **five files, all under `docs/`**. So every arm ran the base's
  code, and the drift is the docs-only salvage already described above.

**Grader output** (`python3 -I /var/tmp/c30-woken/grade_pooled.py /var/tmp/c30-woken-out`, from `/tmp`):

```
61102: M1 -260.6  M2 +5844.2  withheld 431/625  woken withheld 5/5
61103: M1 -988.2  M2 +2521.2  withheld 415/610  woken withheld 3/4
61104: M1 -35.5  M2 -748.9  withheld 378/575  woken withheld 6/9
61105: M1 -681.2  M2 -518.4  withheld 414/594  woken withheld 3/8
61106: M1 -285.8  M2 +3790.9  withheld 435/634  woken withheld 6/8
61107: M1 -531.6  M2 +3895.9  withheld 417/627  woken withheld 7/8
POOLED M1 -2782.9  M2 +14785.0  M3 0.679 (2490/3665)
POOLED M4 +0.035 (30/42 woken withheld)  P(k>=30 | random cut) 0.382  P(k<=30 | random cut) 0.738
```

| | Predicted | Measured | Grade |
|---|---|---|---|
| **P1** M3 | 0.65 (0.50 to 0.80) | **0.679** (2,490 of 3,665) | **held** |
| **P2** M4 | 0.00 (−0.20 to +0.20) | **+0.035** (30 of 42; upper tail 0.38) | **held**: no selection, the thesis's first win is not shown |
| **P3** M2, company | +£3k (+£0.5k to +£15k) | **+£14,785** | **held**, at the top of the range |
| **P4** M1, household | −£3k (−£6k to −£1k) | **−£2,783** | **held** |

**What this earns, by the reading fixed before the run.** P2 held. With 42 woken leavers the test had about 0.9
power (the table above: 0.90 at n = 40, w = 0.68) against a true M4 of +0.20, and the rule withheld leavers at the same rate it withheld letters (71% against
68%). So the uplift rule is a random cut as far as leavers go. The company's +£14.8k comes alongside a household
loss of −£2.8k. By M2 that pair reads as **transfer**: re-fixes withheld, which households pay for. It is not
value created by targeting. The leavers' gain at a rival is unrecorded (GAP §7.5a), so neither figure is a total.

> **Correction, 4 Dec (director's steer, `docs/staging/advisor/DIRECTOR_STEER_MARGIN_FROM_FEWER_DISCOUNTS_IS_FINE_WHEN_THE_HOUSEHOLD_VALUES_LOW_HASSLE_AND_CAN_AFFORD_IT_2026-12-04.md`).**
> "Reads as transfer" is incomplete. A money split alone cannot say transfer: fewer re-fix discounts is a fair
> exchange for a household that weights low hassle and can afford it, and a rip-off for one that weights price
> or is under money pressure. The verdict is owed per segment of hidden weights and affordability, with the
> utility change and the reputation effect beside the money. This pooled run cannot give it: it records no
> utility and no grievance per segment. Until it is re-read that way, the +£14.8k / −£2.8k pair is a money
> split, not a verdict.

Two of the six books have a negative M2: 61104 at −£749 and 61105 at −£518. The per-book spread (−£0.7k to +£5.8k)
is wide against the pooled mean. With six books, that spread is the honest bound on P3, and P3 is a sign
prediction that holds on the pool, not on every book.

**Next question (not launched; usage is held to 0.3/h until the 7 Dec reset).** This is about what the twin knows,
not about adding books. `TWIN.json` is one half-book on seed 61101, and it held 4 woken leavers. An uplift model fitted
on 4 positives cannot tell leavers from re-fixers. The smallest run that answers this is the same six pairs with
evidence pooled from the six ALL books (42 positives). It waits for the reset and a fresh pre-registration.

> **Correction, 5 Dec (worker tick, measured):** the six ALL books can't serve as uplift evidence. Every row in
> `ALL_6110{2..7}.json` has `contact_arm` None, so none is `treated` or `holdout`. Those runs had no holdout.
> They also carry no `company_tenure_years`/`company_trailing_bill_gbp`, because the features are written only
> when a holdout or the sender reads them. `UpliftEvidence.decide` therefore finds no arm at any level and
> returns "no evidence by this date: send". Arms built from that evidence would re-run send-to-all, not test
> targeting. The 42 woken leavers are not positives for this model. The model compares stay shares between a
> coin-drawn treated arm and a coin-drawn holdout, per cell. It never fits woken leavers as labels, so
> "fitted on 4 positives" above is also the wrong frame.
>
> **What the twin actually gives** (`TWIN.json`, `holdout_accounts` at 12 months): treated 243 accounts, stay
> 0.963; holdout 258, stay 0.992. Whole-twin uplift is −2.9 pp, with SE 1.3 pp. Six such twins pooled would bring the
> whole-twin SE to about 0.54 pp. Per cell (3 bands × bill × tenure, about 12 occupied), that is about 1.9 pp,
> the same size as the effect. So pooling six twins sharpens the band and whole-twin levels, but a
> cell-level choice stays mostly noise.
>
> **The smallest run that answers "does more twin evidence make the rule select":** six half-holdout twin books
> (`--holdout 0.5`), on seeds disjoint from 61102..61107 so the evidence is out of sample, merged harness-side
> into one evidence file with each `customer_id` prefixed by its seed (`holdout_accounts` groups by id, and ids
> repeat across books). Then the same six UPLIFT arms on 61102..61107, graded against the ALL arms already on
> disk. That is 12 book-runs, about 15 h serial, and it waits for the 7 Dec reset and its own pre-registration.
> The prediction to file then, before any run: with evidence at about 0.5 pp whole-twin and about 1.9 pp per
> cell, the rule mostly falls back to the band and twin levels. A twin-level reading of −2.9 pp withholds
> almost every letter. M3 rises toward 1 and M4 stays inside ±0.20, which still shows no selection. If that
> holds, the binding limit is the cell design (§7.5c), not the amount of evidence.

> **Measured 7 Dec (worker tick), before the 12-run job was launched: the cell design binds now, on the one twin
> already on disk.** Probe: `UpliftEvidence(TWIN.json["svt_decisions"])`, with every account cut at the twin's own
> medians (`/var/tmp/c30-uplift-out/TWIN.json`, 501 accounts). The probe script is `/tmp/claude-c30probe/cells.py`
> and is not committed.
> - **4 cells are occupied, not the ~12 assumed above.** No payment record / none / none: 147 treated and 149 held
>   out, −2.1 pp. Pays, lower bill: 44/57, −2.3 pp. Pays, upper bill: 49/48, −6.1 pp. At risk: 3/3 and 0/1.
>   Every cell's tenure side is `upper` or `none`, and none is `lower`.
> - **296 of 501 (59%) carry no features at all.** These are accounts whose first default-tariff segment falls in
>   the year they were acquired: OCC (moved-in occupiers), PROS-YYYY in year YYYY, and SYN-2016 in 2016.
>   `contact_features` reads tenure and bill only off settled rows before the send, so a new account is "unknown"
>   where a real supplier knows two things. Its tenure is about 0, from its own account start. Its expected bill is
>   the quote's consumption (`how_a_supplier_shapes_an_estimate_for_an_unread_month.md` §10).
> - **The tenure split cannot fire.** Every other account is first sent at a fix end, so its tenure is a whole
>   number of years (0.999 ×173, 1.999 ×24, 2.998 ×7). The median is 0.999, and `_side` puts `>=` the cut upper,
>   so no account is ever `lower`. Giving new accounts tenure 0 would not fix this: the median would become 0, and
>   `>=` would again send everyone upper.
> - **Heterogeneity across the 4 cells: χ² 1.5 on 3 df** (each cell's uplift against the twin's −2.9 pp, at pooled
>   SEs). This is no evidence that the letter's effect differs between cells. Every point estimate is negative.
>
> **What this does to the run above.** Six pooled twins would shrink each SE by about √6. They cannot add cells the
> rule does not form, so the filed prediction (the rule withholds almost every letter, and M4 stays inside ±0.20)
> follows from the design, not from the amount of evidence. **The 12-run job is not launched.** The next step is the
> cell design, knowledge page first (contact page §7.5c). It has to say which features a supplier holds at a send:
> account start, quote consumption, and fix count or fix length rather than tenure in years. It also has to say how
> a split is made on a feature that clusters, which means a stated threshold, not a median with `>=`. Only after
> that is a run worth its 15 h.

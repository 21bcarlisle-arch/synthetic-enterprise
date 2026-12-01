# The value arm reads above its floor on 20261130a: what differs from rankq, and what the sign change can be attributed to (2026-12-01)

*Delivery seat, claim `the-value-arm-reads-above-its-floor-and-the-record-says-what-changed-since-rankq`.
Desk read, no run launched. Triage row: `the-value-arm-loses-to-the-flat-book-on-the-better-belief`
(`docs/direction/wrong_triage.yaml`).*

## 1. The differences between the two arms' configurations, written before either result file was opened

These come from the launch script (`/var/tmp/se-anchor15-arms/run.sh`, `anchor.patch`), the code at
each base commit, and `THE_VALUE_TEST_REDESIGN.md` §12g and its rank-at-q section. They do not come
from either JSON.

| # | Dimension | rankq (5cf54da43 graded it, 24 Nov) | 20261130a (cc0ff5486 recorded it, 1 Dec) |
|---|---|---|---|
| D1 | **Base commit** | `870201d1e7` + pinned patch `0cc0a709…` (cut012 port + rank switch, 4 files) in `/var/tmp/value-test-cut012` | `566af83888` + one-line anchor patch, in `/var/tmp/se-anchor15-arms-wt`. `870201d1e7` is **not** an ancestor of `566af83888`, and 1,133 commits on the latter are not in the former. |
| D2 | **World** | The world at `870201d1e7`: before Fix-0, which stopped the world re-asking one account at an offer and counting it twice, and before production went back to 400 supply points | After Fix-0 and the 400-point production. 2021 level anchor 15.249529 (7.733780 at base). Digest `9212f50d38a106b0` |
| D3 | **Book** | Seed **61118**, 1,027 accounts, 698 founders (`SE_POPULATION_SEED`) | `SE_POPULATION_SEED` unset, so **the default book** (1,049 accounts when measured at `870201d1e7`; the count on `566af83888` with 400 points is not taken here) |
| D4 | **Belief** | `renewal_belief_by_ending_term` **on** (A's better belief) | **Off.** It defaults to False at `566af83888`, and neither `run.sh` nor `tools/run_value_cycle_ab.py` turns it on |
| D5 | **Retention cut** | Rank-at-q gate, `retention_rank_at_share = 215/777`, with 0.30 during warm-up. Measured gate median 0.523 | The standing fixed 0.30 gate. No cut, no rank, and every §13–§15 retention switch at its False default |
| D6 | **What the arm is compared with** | **A separate twin run**: belief off and cut off, on the same book and dice. The measure is (rankq's value arm − its flat book) − (twin's value arm − its flat book), per household | **The level arm in the same run.** This is a flat book whose price level is matched to the value arm's. The measure is value arm − level arm |
| D7 | **Level matching** | None. The twin is the flat rules at their own level, so a volume or level gap stays inside the difference (offers 0.109 against 0.277) | Matched by construction. The level arm carries the value arm's level |
| D8 | **Churn seeds** | Pair 13131/14141, unused by any earlier run | The tool's default seed for the three-arm leg. Floor seeds 11111/22222/33333 |
| D9 | **Noise floor** | None was run. The bound is a 95% interval from 2,000 household resamples (seed 20261117) over the two churn seeds | `--redraw-mode all` floor over 3 seeds (redraws), plus the household interval the tool prints |
| D10 | **Grader** | `/var/tmp/vtn-driver/grade_rankq.py` (`86f84b177e1ca351…`): household unit, divided by the twin's control-arm household-years | `tools/run_value_cycle_ab`'s own `level_vs_selection` read, per household-year |
| D11 | **Out-of-sample status** | Book 61118 was chosen because the cut was not fitted on it | The default book, on which every earlier lever (the 0.30 cut, §12c's flips) was traced. In-sample |

**What the list already says.** These are not two readings of one instrument. All eleven rows
differ, and D4–D7 change *what is measured*, not only the conditions. rankq asks: *does the better
belief with a volume-set gate beat flat rules at flat rules' own volume?* 20261130a asks: *does the
standing belief's selection beat a flat book priced at the same level?* So a sign change between them is
not, by itself, a change in either answer.

## 2. The two arms side by side

*(Filled in after the list above was written.)*

### 2a. The two published reads, as each was published

| | rankq (24 Nov) | 20261130a (1 Dec) |
|---|---|---|
| Measure | rankq's (value − flat book) minus the twin run's (value − flat book) | value arm − level arm, in one run |
| Per household-year | **−£2.454 (−£4.762 to −£0.474)**, BELOW | **+£4.857 (−£0.14 to +£9.86)**, STRADDLE by households; ABOVE its redraw floor (2.90 / 3.70 / 4.30) |
| Value-arm retention offers / asks | 82 / 754 = **0.109** (twin 215 / 777 = 0.277) | **Not recorded.** `tools/run_value_cycle_ab`'s artefact has no `offers_by_arm_policy`, and `run.log` has no retention-offer line. Only s.12g's driver keeps the retention log. Nothing is put in its place. |
| Renewals retained (desk log, `left` false) | value 915, level 891, control 861 (two seeds) | value 300, level 275, control 284 (one seed) |
| Accounts at end | — | value 198, level 186, control 192 |

The 20261130a floor redraws **elasticity only** (`redraw_key: elasticity`, mode `all`). All three
redraws sit below the base read, and none crosses zero. It is not a churn-dice floor.

### 2b. The same instrument read on rankq's own files

The s.12g files carry a level arm too (`level_arm_net_by_account_gbp`), so 20261130a's measure can be
read on book 61118 at `870201d1e7`, for each configuration. Script
`/var/tmp/se-value-arm-record/choosing_leg.py`, output `choosing_leg.out` beside it. It uses
`grade_rankq.py`'s `load`/`hh`/`comb` unchanged, its divisor (the twin's control household-years), 2,000
household resamples, and seed 20261117.

| config (book 61118, 13131/14141) | value − control (whole advantage) | **value − level (20261130a's measure)** | offers / asks |
|---|---|---|---|
| **twin** (belief off, 0.30 gate: **20261130a's policy**) | +5.934 (+0.90 to +10.77) | **+0.055 (−2.88 to +3.23)** | 0.277 |
| A (belief on, 0.30) | +5.073 | +0.182 (−2.89 to +3.53) | 0.223 |
| cut (belief on, 0.12) | +5.795 | +0.470 (−2.52 to +3.65) | 0.282 |
| rankq (belief on, rank gate) | +3.480 | −0.317 (−3.44 to +3.03) | 0.109 |
| **20261130a** (default book, new world) | **+6.502** | **+4.857 (−0.14 to +9.86)** | not recorded |

## 3. What the evidence attributes the sign change to

**There are two moves, not one.**

1. **From −£2.45 to about zero: the instrument (D4–D7), established.** On rankq's own households, world
   and dice, the 20261130a measure reads −0.32 for rankq and +0.06 for the twin. rankq's BELOW is a
   *cross-run* loss: its value arm earns £3.43 less than the twin's (−5.63 to −1.39), at 0.109 offers
   against 0.277. Within each run, the value arm and its level-matched flat book are level on every
   configuration. So −2.45 and +4.86 are answers to different questions. The −2.45 was not overturned,
   and 20261130a says nothing about the better belief: D4 is off in it.
2. **From about +0.06 to +4.86 under the same policy and the same instrument: cannot yet say.** Four
   differences could carry it together: D1 code base, D2 world (Fix-0, 400 points, the 2021 anchor), D3
   book, and D8 seeds. What can be said is *where in the arithmetic* it sits. Value − control barely
   moves (+5.93 → +6.50). **The level arm's own gain over control is what collapses** (+5.88 → +1.65).
   The value arm did not get better. The flat book priced at the value arm's median (£46/MWh against
   the control's £2/MWh) got worse: it ended with 186 accounts against the control's 192, and with 256
   churned against 250. So the move is in how this world and book punish a flat £46, not in the
   selection.

**Prediction filed before any run (P-VA1).** I expect the world, not the book, to carry most of it.
Fix-0 changed what the world does at a priced renewal, and that is exactly where a flat level arm is
exposed. Value − level on book 61118 in the 20261130a world: **+£3.5 (+£0.5 to +£6.5)**.

### The one-variable pair that would settle it (pre-registered, not launched)

- **Run:** `tools.run_value_cycle_ab --level-arm` at `566af83888` + `anchor.patch` (the 20261130a tree,
  byte for byte), with **`SE_POPULATION_SEED=61118`** and nothing else changed. The book seed must pass
  `tools/book_seed_authorisation`; 61118 is EP17-listed.
- **Pair:** against 20261130a itself. Only D3, the book, differs.
- **Reading rule:** if value − level stays at or above +£3.0, the book does not carry the move, and the
  next single-variable pair is world-only: 20261130a's book and tree with the 2021 anchor and Fix-0
  reverted. If it falls under +£1.5, the book carries it. Between those, "cannot tell", and an
  elasticity-redraw floor on the new read comes next. D8 rides with D3 in this pair: churn dice are
  keyed on (account, term_start), and a new book redraws them anyway.
- **Cost:** one three-arm leg, about 4 h, with the floor-run peak memory declared by
  `run_value_cycle_ab`. It is queued behind the anchor9 capture. Nothing is launched by this record.

## 4. Standing caveats

- **Both result files predate W-A** (`a30305710b`, the drift off the default tariff carrying the payment
  gradient). Its direct effect on 2021 was measured at **+0.007pp** (15.573% → 15.580%, cc0ff5486).
  That is too small to move either reading, and it is stated rather than assumed away.
- 20261130a is one churn seed. Its floor bounds elasticity redraws, not churn dice.
- No level, headline or published page moves on this read.

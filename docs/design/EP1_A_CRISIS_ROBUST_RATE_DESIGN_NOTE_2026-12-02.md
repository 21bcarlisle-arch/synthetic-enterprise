# EP1: a rate that survives the shock. Design note before any build

**Atom:** `EP1_clv_three_horizon` (B_commercial, L2 → L3, `loop_stage: build`).
**Why this note exists:** the pre-registration
(`docs/staging/records/SEAT_PREREG_EP1_A_CRISIS_ROBUST_RATE_2026-12-01.md`) said that a rate that wins
on six books of one world goes to a design note the director can see first. It does not go straight
into EP1's production rate. This is that note. Nothing in `company/` changes with it.

## 1. What was measured

EP1 values an account by its own margin per settled year (`settled_year_margins`,
`company/analytics/customer_value_view.py:384`). Call that rate **R0**. Its held-back ranking term is
within-segment Harrell's C minus 0.5 against the realised margin, compared with the flat twin. It
was graded on the six `seed_family` books, seeds 61113 to 61118:

| cut | R0 as built | R1, the shock months set aside | R1 − R0 |
|---|---|---|---|
| 2020 (352 accounts) | +0.136 [+0.082, +0.190] | identical to six places (sanity) | 0 |
| 2022 (651) | −0.041 [−0.071, −0.010] | **+0.110 [+0.081, +0.139]** | **+0.152 [+0.126, +0.177]** |
| 2023 (688) | +0.188 | +0.203 | +0.015 [−0.010, +0.038] |

R1 is the same function, applied only to the records outside settlement months 2021-09 to 2023-03.
An account with no month outside that window falls back to R0 (12.9% of accounts at the 2022 cut).
R1 is above R0, and above zero, in all six books at 2022. It costs nothing at 2023. R3 carried the
2020 rate forward instead. It removed the reversal, but its own term could not be told from flat:
+0.030 [−0.004, +0.066].

## 2. What it does not establish

- **One world, six books.** All six seeds share one world. Whether R1 helps where the shock is
  shaped differently is untested, and the world has only one 2022.
- **P5 scopes every EP1 term, including R1's.** At 2020 the accounts EP1 left unvalued realise
  less, within segment, than the ones it scored: AUC − 0.5 = −0.068 [−0.118, −0.016], and about
  −0.2 at 2022 and 2023. So these terms measure how well EP1 orders the accounts it values, not how
  well it orders the book. This caveat is larger than the choice between R0 and R1, and it belongs
  beside any published EP1 term whichever rate is built.
- **R0 drifted between the two runs** (`e8aed6d01` against `c1cee268d`, by up to 0.0034 per book).
  The cause has not been attributed. Every R1 − R0 contrast above comes from one run, so the drift
  does not touch them.

## 3. The design question: where the window comes from

The window was fixed in the instrument (`tools/seed_family.py::EP1_SHOCK_MONTHS`), and the
instrument stands outside the company. In `company/` the same constant would be the company naming
the crisis from history. At a given cut it does no harm only if both of these hold:

- **The start (2021-09) is public by the first cut that sees it.** The supplier-failure wave was in
  the news as it happened (Oxera for Ofgem, Table 3.1). Before 2021-09 the window holds no months,
  so the constant does nothing.
- **The end (2023-03) is only used after it is history.** At a cut inside the window the rule drops
  every month from 2021-09 to the cut and never reads the end. After 2023-03, a supplier would have
  to have *decided* the shock was over. The cap fell from July 2023, so that is a judgement made in
  the moment, not a published date.

So a hard-coded window passes the epistemic wall at annual cuts, but only by argument. **GAP:** no
source read here says whether real suppliers set crisis-year margins aside when valuing customers.
`docs/market_research/clv_discount_rate_and_terminal_value_for_a_gb_supplier.md` §3 already records
the matching gap for the discount rate: no 2019–2022 cost of capital is published.

## 4. Recommendation (the seat's, acting on it unless the director says otherwise)

1. **Build R1 in `company/analytics/customer_value_view.py` behind a named switch that stays off**,
   following `EP1_DATED_DISCOUNT_RATE_IN_THE_STANDING_POLICY`. The published CLV carries R1 beside
   R0, and decisions take neither until the switch is flipped. The window is a stated belief with
   its sources, not a bare constant. The switch carries an origin under
   `test_a_domain_constant_carries_its_origin`.
2. **Publish P5 beside every EP1 ranking term now:** "graded on the scored accounts, which realise
   more than the unvalued ones". This applies whichever rate wins.
3. **Switch-on waits on a replication** on a world whose shock is shaped differently, from EP17's
   varied population draw, with its own pre-registration. Six books from one world do not support
   moving a pricing input (F11: erring against our own thesis is the safe direction).
   *Corrected 2026-12-02, same day: no world with a differently shaped shock exists. EP17 varies the
   cast, not the price path, and the 2016–2025 record is a wall. The graded six were already EP17
   draws. The replication that can run is R1 on six casts never read for EP1 (61107–61112),
   pre-registered in `SEAT_PREREG_EP1_R1_ON_SIX_HELD_OUT_CASTS_2026-12-02.md`. Whether the window
   generalises to another shock stays untested and is stated beside the switch.*
4. **Not recommended:** a regime detector learned from the company's own margins. It would need a
   threshold that nothing published establishes (K2/knowledge-first), and the pre-registration
   tried no other boundary.

This does not change anything the director has ruled, or any curriculum value. Under G9 it is build,
then tell him. It is written down first because the pre-registration promised it would be.

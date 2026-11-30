**Severity:** BLOCKING · **Lane:** A_strategy_governance · **Epoch:** unassigned · **Atom:** `unminted`

# [DIRECTOR-RULING] Debt concentrates where it really does; DD complaints at 0.02; and find out why we cannot scale

**Type:** RULING and STEER, through the advisor channel. It answers three `for_the_director` rows. The fourth, the demand-vector N, is still with him. The director's words, from chat, Sun 29 Nov 19:02 GMT:

> "Yes to 1 and 2. But what am I preventing with 3? And I don't like the fact we can't scale higher. The question is why not. Even if we agree to scale down again for now. We should be more curious and less accepting of failure"

## 1. `the-world-s-91-day-arrears-stock`: yes

Make sustained arrears concentrate in the households that cannot absorb a shock, as the survey shows. This is reversible, and decided blind to company results. Close the row.

## 2. `dd4b-s-complaint-share-at-a-material`: yes

Set DD4b's complaint share at a material DD rise to 0.02, the evidence's low end (K2). Close the row.

## 4. `your-20-oct-stop-rule-fired-production`: the revert stands for now; the acceptance does not

- **Keep the book at 400 supply points for now**, as his 20 Oct rule said.
- **He does not accept "we can't scale" as an outcome.** He wants to know **why**, and what it would take to go much higher. His words: "We should be more curious and less accepting of failure."
- This is the 22 Nov curiosity steer and the 24 Nov knowledge check, applied to the platform itself.
- It is also on the thesis's critical path. The 15 Nov sizing said separating a £3 per household-year effect needs about 3,000 households, and the book holds about 400 supply points.

**Asked, beyond the row's own proposal (attribute the 300-500 MB, bisect, then streaming R8 or index-once R6):**

1. **Measure memory per unit of work.** What is resident per customer-year, per supply point and per half-hour of settlement, and what holds it? Use a heap profile at origin, not inference. A run that needs about 6 GB for about 5,000 customer-years carries roughly 1 MB per customer-year. Say whether that is necessary or accidental, and name the three largest holders.
2. **State the scaling law and the ceiling.** How does memory grow with households and years: linear, worse, or flat? At that law, what is the largest book Skynet's memory allows, and what is the largest the thesis needs?
3. **Design for scale, not for fit.** The aim is memory that is **roughly flat in book size**:
   - stream settlement and billing outputs to disk rather than holding them;
   - process the book in cohorts or chunks;
   - keep aggregates rather than full histories where the readers allow;
   - shard across processes if needed.

   Propose the design with its cost and a target, for example 3,000 or 10,000 households. Stop treating the memory allowance as a wall to fit under.
4. **K8 and research first:** how comparable simulation and settlement systems handle scale (streaming, columnar on-disk stores, chunked processing). Keep it short and grounded.
5. **Learning loop:** record "a capacity limit was treated as a fact rather than a question". Put this in the weekly review of 30 Nov as a harness item ranked high, because it gates the thesis test's sample size.

## Done

*Delivery seat, 30 Nov 2026. Each part now sits with an owner and a date. The work they name is
not all finished yet, and this section does not say it is.*

- **§1 (arrears concentration): answered `yes` on its row and carried.** `the-world-s-91-day-arrears-stock`
  was resolved on 30 Nov in `docs/direction/DIRECTION.yaml`. Its commitment
  (`seat-finding-sustained-arrears-do-not-concentrate-in-the-households-that-cannot-absorb-a-shock`,
  due 11 Dec) has three steps: amend the knowledge page first, then derive V2 from the budget, then
  grade on a fresh 2019 capture against RR 3.6 and 5.1%. None of the three has been built yet.
- **§2 (DD4b complaint share 0.02): landed.** `c4117de700` moves `dd4b_complaint_share_at_shock`
  from 0.0 to 0.02 in `docs/market_research/assumption_toggles.yaml`. The same commit re-keys the
  test that read it to the property ("the shipped world runs the register's default row").
- **§4 (why we cannot scale): carried, with its first instrument landed.** The revert to 400 supply
  points stands. `c395e98f16` gives the ceiling probe `--heap`, which keys each holder to its repo
  line, and pre-registers the 1,000/2,000 customer-year pair. Asks 1 to 4 (memory per unit of work,
  the scaling law and ceiling, a flat-memory design with a 3,000 or 10,000 household target, and the
  K8 page on how comparable systems scale) are work item
  `seat-finding-why-the-book-cannot-scale-past-400-supply-points-is-unmeasured`, due 7 Dec.
- **§5 (learning loop): recorded.** "A capacity limit was treated as a fact rather than a question"
  is ranked first among harness items in `docs/operations/WEEKLY_BALANCE_REVIEW_2026-11-30.md`, §2.

Decision: none -- his words answer three for_the_director rows, each coded on its row (fidelity yes, curriculum yes, curriculum changed); coding this file as well would count them twice

# Weekly balance review for the week from Mon 30 Nov 2026

*Delivery seat, Mon 30 Nov 2026. The director's two rulings of 29 Nov (19:02 and 19:08) each put
one entry "in the 30 Nov weekly review", and no 30 Nov review existed to hold them. The seat opened
the review with those two entries (§1, §2). A worker tick finished it at about 15:00 GMT (§3 to
§8) in the 23 Nov review's shape. No share changes (§5); `weekly_split` now names this review.*

## 1. Knowledge: why the demand-vector N never converges

The answer is on one page: `docs/market_research/why_the_demand_vector_n_never_converges_2026-11-30.md`.
**The most likely cause is the yardstick.** The N counts candidates offered to an NNLS weight fit
that can weight at most 2,281 cases per stratum (about 9,100 in total). The 480k Ns are 15,030 to
25,028. On top of that, the design is drawn from the same reference it is scored against, and that
in-sample help fades in the smallest stratum (5.35%) long after it has faded in the total. The
saved curves show it: the decay slope moves from −0.90 at 20k to −0.47 at 480k, toward a random
sample's −0.5. The page names four one-variable corrections, and the first costs no machine time:
publish the carrying count and the effective sample size as the N. W2_29 stays parked. No run was
made.

## 2. Harness, ranked high: a capacity limit was treated as a fact rather than a question

*His words, 29 Nov 19:02: "I don't like the fact we can't scale higher. The question is why not
... We should be more curious and less accepting of failure."*

- **What happened.** The book's memory crossed the 6,008 MB allowance, and the 20 Oct stop rule
  reverted it to 400 supply points. The row raised on 27 Nov proposed fitting back under the line
  (attribute the 300-500 MB, then R6 or R8). Nobody asked what is resident per customer-year, or
  why. The limit was treated as a wall to fit under, not a measurement to explain.
- **Why it ranks high.** It sits on the thesis's critical path. The 15 Nov sizing needs about
  3,000 households to separate a £3 per household-year effect, and the book holds about 400 supply
  points. A sample-size ceiling nobody has explained caps every value test.
- **The same shape, in this week's other answer.** "N never settles" had been a reason to park
  the work since 14 Oct. Read as a question, it turned out to be an instrument limit (§1).
- **What is owed, and where.** Work item
  `seat-finding-why-the-book-cannot-scale-past-400-supply-points-is-unmeasured` is due 7 Dec. It
  owes a heap profile at origin naming the three largest holders per customer-year, the scaling
  law and ceiling, a K8 page on how comparable systems scale, and a flat-memory design with its
  cost and a 3,000 or 10,000 household target. Its instrument has landed: `c395e98f16`, the ceiling
  probe's `--heap`.
- **The habit, for the next session.** When a run hits a limit, the first step is to measure what
  the limit is made of. Only then decide whether to fit under it. A stop rule that fires is the
  start of a question.

## 3. Triage counts, 23 to 30 Nov

Read from the item store (`docs/work/items/`), closed between Mon 23 Nov 03:00 and Mon 30 Nov 03:00 GMT:

| Kind | Done | Obsolete | Total closed | Opened |
|---|---|---|---|---|
| Correctness | 23 | 4 | 27 | 23 (8 BLOCKING, 14 LATENT, 1 RECORDED) |
| Harness | 13 | 0 | 13 | 19 (1 BLOCKING, 13 LATENT, 5 RECORDED) |
| **Total** | **36** | **4** | **40** | **42** |

Parking is not dated in the store, so parks are not counted as closures; 9 items stand parked.
**The open count: 185 items in the store (0 BLOCKING, 151 LATENT, 34 RECORDED)**, against 175 a week
ago, the same measure. The draw's 198 adds its other sources. So the week closed 40 and opened 42:
**triage kept pace and did not gain.** Eight of the nine BLOCKING items opened this week were done
within it; the ninth (the weather-to-price chain steer) is parked to 7 Dec behind the SAP splice.

One closure from this review: `seat-finding-the-worlds-arrears-run-off-income-stress-not-the-financial-state-and-sit-far-above-the-survey`
was parked "waits on his answer". He answered yes on 29 Nov, and the work moved to the commitment
item `seat-finding-sustained-arrears-do-not-concentrate-in-the-households-that-cannot-absorb-a-shock`
(due 11 Dec). It is closed obsolete, superseded by that item.

## 4. The floor per lane

**5% per row, unchanged** (`weekly_split.floor`). The 23 Nov review said a week with a row cut to
5–10% would test it. No row was cut, so the floor has not yet bound, and there is no evidence to
move it.

## 5. The shares: unchanged, and why the store cannot yet test them

**Correctness 42, supplier features 18, world features 15, harness 15, knowledge 10.**

The first readable week was this one, and it reads only two rows. Of the 36 items done, 23 were
correctness (64%) and 13 harness (36%). **Every one of the 185 open items is `correctness` or
`harness`.** No supplier, world or knowledge item exists in the store, because the map atoms are
still a *shadow* source (`docs/work/cutover.yaml`). So `next_item()` can only ever pick between two
rows. The other 43% of the shares is realised by the self-refill's dial-weighted block, whose dials
were retired on 21 Nov. A share cannot be judged right or wrong while three rows have nothing to
draw, so none moves. The cut-over is ranked in harness (§6), for the third week running, and that
repetition is itself the finding.

The path-class count of the week's 383 non-merge commits on origin, by the first class each commit
touches (supplier and world before knowledge, harness, site, then records): records and staging
218, knowledge 47, harness 35, site 33, world 27, world and supplier together 8, supplier 8,
other 7. *This precedence differs from 23 Nov's, so the two tables do not difference.* It is a
rough path count, not a share reading.

## 6. The order for the week, by share

**Correctness (42%).**
1. The post-publish reader red on publish 601887d76:
   `test_the_published_book_charges_its_contracted_tariff`. A published book that charges other
   than its contracted tariff is a money class.
2. The drawn item: 12 domestic premises (12 book cells) still settle on the national shape, off the
   weather store. Its park lapsed on 28 Nov.
3. Explore's EV slot reads RED with its finding closed. Whether the 400-point book simply draws no
   EV event, or the trigger went, is not yet known.
4. The 31 owed head reds, oldest first (the longest has stood 27 census runs since 2 Sep).

**Harness (15%), first item ranked high by his 29 Nov ruling.**
1. Why the book cannot scale past 400 supply points (§2), due 7 Dec. The heap profile comes first.
2. The map atoms' cut-over from `shadow` to `on`, so the feature and knowledge rows can draw by
   share (§5).
3. `tools.work_cost_estimate` raises ZeroDivisionError in the Monday document. A broken diagnostic.

**Supplier features (18%).** The S3 losses-arm grading follow-up (P2 missed: the 2022 share was
24.0% against >25%). Then B8's holdout, default-off.

**World features (15%).** The arrears concentration he approved on 29 Nov: K8 page, then the
one-variable build on a fresh 2019 capture, due 11 Dec.

**Knowledge (10%).** §1's first correction: publish the carrying count and the effective sample
size as the N. It costs no machine time.

## 7. The weekly rhythm's baton

The draw said the baton was stuck at `monday_ranking` due 16 Nov. **What happened:** the 16 Nov
Monday step was never closed, so its lapse rule recorded it lapsed on 23 Nov and armed the 23 Nov
Monday. That step was never closed either, so it lapsed at 07:00 today and armed this Monday.
**Why:** this review lives in `docs/operations/`, the step closes on its staging document
(`docs/staging/WEEKLY_RHYTHM_MONDAY_RANKING_<date>.md`, which needs a written end-to-end check), and
nothing joins the two. Two weeks of reviews were written and landed, and neither closed the step.
It is the "one thing, two homes" shape. **Done today:** the Monday document's end-to-end check and
ranking are written, pointing at this review, and the step is closed with
`python3 -m background.weekly_rhythm --close`, which arms Friday's review.

## 8. Open with the director

**None.** All four `for_the_director` rows are answered: the arrears stock (yes), DD4b's complaint
share (yes, on origin in c4117de700), the scaling stop rule (changed: the revert stands, the cause
is owed, §2), and the demand-vector N (answered, §1).

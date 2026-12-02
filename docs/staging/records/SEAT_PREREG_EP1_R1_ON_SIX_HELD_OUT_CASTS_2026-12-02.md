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

## Result

*Appended below after the read. No line above is to be edited.*

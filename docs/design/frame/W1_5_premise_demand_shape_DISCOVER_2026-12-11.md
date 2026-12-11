# W1_5 premise demand shape: DISCOVER, 2026-12-11

**The question.** The atom's 2026-08-03 demotion said "its level rises when W1_12 lands". W1_11
and W1_12 are both now at 3/3. What does W1_5's own definition still lack on the path the run
actually settles?

W1_5's definition has two parts. (1) Each premise's half-hourly demand is a function of its local
weather, fabric, heating, occupancy and archetype, plus idiosyncratic noise. (2) The premises add
up to the country, an aggregation-consistency invariant that is mutation-tested.

## What the run settles today (read from code and log, not from the map)

- `simulation/run_phase2b.py` (around line 6023): a premise in `fabric_series_by_customer`
  settles on `fabric_shape_fn` (W1_11/W1_12's `premise_trace`). Every other premise settles on
  the legacy `_weather_adjusted_shape_fn` (`demand_model.build_demand_shape`, a rescaled class
  profile).
- `logs/verify_on_2017.log`, the latest run log that prints the switch: **131 fabric, 11
  legacy**. The 11 are 6 "no household record in the register", 3 half-hourly metered (real
  reads), and 2 non-domestic premises.
- `simulation/premise_demand.py` (W1_5's own L1→L2 module) is **not on the run path**. Only
  `tools/generate_premise_demand_data.py`, `company/pricing/weather_normalisation_belief.py`'s
  docstring, a seam docstring and tests read it. Its reconciliation invariant
  (`aggregate_reconciles`) therefore guards a path the book does not settle on.

So part (1) is met on 131 of the 142 premises in that run, by W1_12 rather than by
W1_5's module. The two-level suite (`tests/harness/test_premise_two_level.py`, 300 passed, 8
xfailed today) is the measurement of part (1).

## Part (2) is unbuilt on the fabric path

No aggregate-to-national check reads `premise_trace` output. `grep` over `simulation/`, `sim/` and
`tools/` for any reconciliation outside `premise_demand.py` returns nothing.

`background/fabric_gap_ledger.py`'s module docstring (TAUTOLOGY, point 3) says
"`smoothing_curve`'s large-N anchor is the published Elexon PC1 GAD shape". **The code does not
do that.** `smoothing_curve` computes aggregate peak÷mean at each N and never reads PC1. That
docstring sentence is corrected beside the claim in this commit.

## Measured: the drawn crowd against PC1

Probe (`/tmp/w15probe/probe.py`, run with `PYTHONPATH=.` from the repo root; its body is
reproduced below). It uses the two-level suite's own drawn population: 60 homes from
`premise_population.draw_premise_population(60, base_seed=17, as_of=2022-05-01)`,
`generate_premise_trace(seed=7)` on the real C1 weather, from 2022-01-01 to 2022-04-30. Each
day's aggregate electricity is normalised to shares and compared with that date's
`sim.profile_class_1.load_pc1_shape`.

**PC1 is independent of this generator.** `fgl.pc1_is_an_input_to(premise_trace_population)` is
False. It is Elexon load-research data from real unrestricted domestic meters, so this is not
the tautology the ledger warns about.

| crowd | n | daily r, median (p10) | share in the wrong half-hour, median (p90) | mean day: r, share misplaced |
|---|---|---|---|---|
| all drawn homes | 60 | 0.819 (0.712) | 0.101 (0.129) | 0.918, 0.078 |
| not electrically heated (PC1's population) | 57 | 0.907 (0.843) | 0.070 (0.082) | 0.965, 0.043 |

Read against PC1, the crowd's mean day is **low late in the evening** (22:00 share 0.0240 against
0.0277; 00:00 share 0.0121 against 0.0143). It is **high in the afternoon** (14:00 share 0.0235
against 0.0193). Night and the evening peak are close. The three electrically heated homes belong
to PC2 or another class, not PC1; they are why the all-homes row is worse, and that row is not a
fair comparison.

**What this does not establish.** There is no published band for how far a crowd of 57 should sit
from PC1, so the 4.3% is a measurement, not a verdict. PC1 is a class average built from a
load-research sample with its own error. A tolerance has to come from that sample's published
precision, or from re-dealing which homes are in the crowd to see how much the gap moves on
sampling alone. Until one exists, the cell is `AnchorStatus.NEED`, as the ledger's ANCHOR HONESTY
rule requires. One season of one weather site: summer and other sites are unmeasured.

## What this means for W1_5

- **Level.** Part (1) is on the run path for about 92% of the book, through W1_12. Part (2) is
  unbuilt there. That supports **L2, not L3**, and the record says so; this pass does not move
  the level. A level move belongs to the level gate, with its End-to-end clause.
- **The next build** (epoch-gated for this atom, so not written here) is one cell in
  `fabric_gap_ledger`, `L2.5_crowd_shape_against_PC1`. It takes the non-electrically-heated
  crowd's normalised aggregate and its distance to the date's PC1 shape, and must be shown to
  fire when one home's shape is cloned across the crowd. Its band stays NEED until the PC1
  sample precision is sourced; it must not be invented.
- **`premise_demand.py`** is now a parallel mechanism that the book does not settle on. Whether
  to retire it or repoint its invariant at the fabric path is a question for that build, not a
  silent deletion.

### Probe body

```python
W = pt.load_trace_weather("C1", start=dt.date(2022,1,1), end=dt.date(2022,4,30))
drawn = ppop.draw_premise_population(60, base_seed=17, as_of=dt.date(2022,5,1))
traces = [pt.generate_premise_trace(premise_id=p.premise_id, household=p.household, weather=W,
          seed=7, latitude_deg=fp.latitude_for_weather_site("C1")) for p in drawn]
# per day: agg = sum of homes' 48 half-hours; a = agg/sum(agg); p = PC1(date)/sum(PC1(date))
# r = pearson(a, p); misplaced = 0.5 * sum(|a - p|)
```
